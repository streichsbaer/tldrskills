"""Deploy site/ to the Cloudflare Worker, using only Python's standard library.

It does what `wrangler deploy` does for this assets-only Worker, in four API calls:

1. Send Cloudflare the list of files and their hashes; it answers with the files it
   doesn't have yet and a short-lived upload key.
2. Upload those files in the batches Cloudflare asks for, with that key (not the API token).
3. Create a new Worker version: the settings from wrangler.jsonc, plus _headers and _redirects.
4. Send all traffic to that version.

If any step fails, the deploy stops and the current version keeps serving the site.
Settings that live in the dashboard (custom domain, workers.dev, logging) are left alone.

Usage:  CLOUDFLARE_API_TOKEN=... python3 -I scripts/deploy_worker.py
Tests:  python3 -I scripts/test_deploy_worker.py  (runs it against a local fake API)
"""

import base64
import hashlib
import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.request
import uuid

ROOT = pathlib.Path(__file__).resolve().parent.parent
API = os.environ.get("CLOUDFLARE_API_BASE_URL", "https://api.cloudflare.com/client/v4").rstrip("/")

# Content types per extension, as Wrangler sends them (the `mime` package it uses).
# A fixed table: Python's mimetypes module differs between operating systems.
# A file without an extension gets "application/null": served with no Content-Type.
# An unknown extension stops the deploy, so a new file type is added here on purpose.
CONTENT_TYPES = {
    "html": "text/html", "css": "text/css", "js": "text/javascript", "mjs": "text/javascript",
    "txt": "text/plain", "md": "text/markdown", "csv": "text/csv",
    "json": "application/json", "map": "application/json", "xml": "application/xml",
    "xsl": "application/xml", "webmanifest": "application/manifest+json",
    "pdf": "application/pdf", "wasm": "application/wasm",
    "png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "gif": "image/gif",
    "webp": "image/webp", "avif": "image/avif", "svg": "image/svg+xml",
    "ico": "image/vnd.microsoft.icon",
    "woff": "font/woff", "woff2": "font/woff2", "ttf": "font/ttf", "otf": "font/otf",
}
# Read from the root of the site and sent with the version, not uploaded as files.
CONFIG_FILES = {"_headers", "_redirects"}
MAX_FILE_BYTES = 25 * 1024 * 1024
MAX_FILES = 20_000


class DeployError(Exception):
    pass


def read_jsonc(path):
    """Parse JSON with // and /* */ comments (wrangler.jsonc), leaving strings untouched."""
    text, out, i, in_string = path.read_text(), [], 0, False
    while i < len(text):
        c = text[i]
        if in_string:
            out.append(c)
            if c == "\\":
                out.append(text[i + 1])
                i += 1
            elif c == '"':
                in_string = False
        elif c == '"':
            in_string = True
            out.append(c)
        elif text.startswith("//", i):
            i = text.find("\n", i) - 1 if "\n" in text[i:] else len(text)
        elif text.startswith("/*", i):
            i = text.index("*/", i) + 1
        else:
            out.append(c)
        i += 1
    return json.loads("".join(out))


def extension(name):
    return name.rsplit(".", 1)[1] if "." in name.lstrip(".") else ""


def content_type(name):
    ext = extension(name).lower()
    if not ext:
        return "application/null"
    if ext not in CONTENT_TYPES:
        raise DeployError(f"Unknown file type .{ext} ({name}): add it to CONTENT_TYPES.")
    kind = CONTENT_TYPES[ext]
    return kind + "; charset=utf-8" if kind.startswith("text/") else kind


def asset_hash(data, name):
    """32 hex characters of SHA-256 over the base64 content plus the extension.

    Wrangler uses BLAKE3 over the same input; Cloudflare's docs ask only for a
    32-character hex hash and use SHA-256 in their own example."""
    return hashlib.sha256(base64.b64encode(data) + extension(name).encode()).hexdigest()[:32]


def collect(site):
    """Map '/relative/path' -> file details, the way Wrangler builds its manifest."""
    if (site / "_worker.js").exists():
        raise DeployError("site/_worker.js exists: this Worker serves files only.")
    files = {}
    for path in sorted(site.rglob("*")):
        rel = path.relative_to(site).as_posix()
        if path.is_dir() or rel in CONFIG_FILES or rel == ".assetsignore":
            continue
        if path.is_symlink():
            raise DeployError(f"{rel} is a symlink; refusing to follow it.")
        data = path.read_bytes()
        if len(data) > MAX_FILE_BYTES:
            raise DeployError(f"{rel} is over 25 MiB.")
        files["/" + rel] = {"data": data, "hash": asset_hash(data, path.name),
                            "type": content_type(path.name)}
    if not files:
        raise DeployError(f"{site} has no files to deploy.")
    if len(files) > MAX_FILES:
        raise DeployError(f"{len(files)} files; a Worker version holds at most {MAX_FILES}.")
    return files


def call(method, url, token, body=None, content_type_header=None, attempts=3):
    """One Cloudflare API call; retries network errors, 429 and 5xx. Returns (status, result)."""
    headers = {"Authorization": f"Bearer {token}"}
    if content_type_header:
        headers["Content-Type"] = content_type_header
    for attempt in range(1, attempts + 1):
        request = urllib.request.Request(url, data=body, method=method, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                status, payload = response.status, json.load(response)
        except urllib.error.HTTPError as error:
            status, raw = error.code, error.read()
            if (status == 429 or status >= 500) and attempt < attempts:
                time.sleep(int(error.headers.get("Retry-After") or 2 ** attempt))
                continue
            try:
                messages = [e.get("message", "") for e in json.loads(raw).get("errors", [])]
            except ValueError:
                messages = [raw[:200].decode(errors="replace")]
            raise DeployError(f"{method} {url} failed with HTTP {status}: {'; '.join(messages)}")
        except urllib.error.URLError as error:
            if attempt < attempts:
                time.sleep(2 ** attempt)
                continue
            raise DeployError(f"{method} {url} failed: {error.reason}")
        if not payload.get("success", False):
            raise DeployError(f"{method} {url}: {payload.get('errors')}")
        return status, payload.get("result")


def multipart(parts):
    """Encode [(field name, filename or None, content type or None, bytes)] as form data."""
    boundary = uuid.uuid4().hex
    body = bytearray()
    for name, filename, kind, data in parts:
        body += f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"".encode()
        if filename:
            body += f"; filename=\"{filename}\"".encode()
        body += b"\r\n"
        if kind:
            body += f"Content-Type: {kind}\r\n".encode()
        body += b"\r\n" + data + b"\r\n"
    body += f"--{boundary}--\r\n".encode()
    return bytes(body), f"multipart/form-data; boundary={boundary}"


def jwt_payload(jwt):
    part = jwt.split(".")[1]
    return json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)))


def upload(files, account, jwt, buckets):
    """Upload the files Cloudflare asked for. Returns the completion key."""
    by_hash = {f["hash"]: f for f in files.values()}
    completion = jwt
    if not buckets:
        return completion
    if jwt_payload(jwt).get("wrangler_single_asset_uploads"):
        # Cloudflare can ask for one request per file, with the raw bytes.
        for wanted in (h for bucket in buckets for h in bucket):
            f = by_hash[wanted]
            status, result = call("POST", f"{API}/accounts/{account}/workers/assets/upload/{wanted}",
                                  jwt, f["data"], f["type"], attempts=5)
            if result and result.get("jwt"):
                completion = result["jwt"]
        return completion
    for bucket in buckets:
        body, kind = multipart([(h, h, by_hash[h]["type"], base64.b64encode(by_hash[h]["data"]))
                                for h in bucket])
        status, result = call("POST", f"{API}/accounts/{account}/workers/assets/upload?base64=true",
                              jwt, body, kind, attempts=5)
        if status == 201 and result and result.get("jwt"):
            completion = result["jwt"]
    return completion


def deploy(root=ROOT, token=None, log=print):
    token = token or os.environ.get("CLOUDFLARE_API_TOKEN")
    if not token:
        raise DeployError("CLOUDFLARE_API_TOKEN is not set.")
    config = read_jsonc(root / "wrangler.jsonc")
    name, account = config["name"], config["account_id"]
    assets = config.get("assets", {})
    site = (root / assets.get("directory", "./site")).resolve()
    files = collect(site)
    base = f"{API}/accounts/{account}/workers/scripts/{name}"

    manifest = {path: {"hash": f["hash"], "size": len(f["data"])} for path, f in files.items()}
    _, session = call("POST", f"{base}/assets-upload-session", token,
                      json.dumps({"manifest": manifest}).encode(), "application/json")
    needed = sum(len(b) for b in session.get("buckets") or [])
    log(f"{len(files)} files, {needed} to upload")
    completion = upload(files, account, session["jwt"], session.get("buckets") or [])

    asset_config = {k: assets[k] for k in ("html_handling", "not_found_handling", "run_worker_first")
                    if k in assets}
    for config_file in sorted(CONFIG_FILES):
        if (site / config_file).is_file():
            asset_config[config_file] = (site / config_file).read_text()
    metadata = {"assets": {"jwt": completion, "config": asset_config},
                "compatibility_date": config["compatibility_date"],
                "compatibility_flags": config.get("compatibility_flags", [])}
    body, kind = multipart([("metadata", None, None, json.dumps(metadata).encode())])
    _, version = call("POST", f"{base}/versions?bindings_inherit=strict", token, body, kind)
    log(f"version {version['id']} created")

    deployment = {"strategy": "percentage",
                  "versions": [{"version_id": version["id"], "percentage": 100}],
                  "annotations": {},
                  # As Wrangler sends it: live connections move to the new version within 5 minutes.
                  "code_update_strategy": {"mode": "deferred", "max_delay": 300}}
    call("POST", f"{base}/deployments", token, json.dumps(deployment).encode(), "application/json")
    log(f"deployed {name}: version {version['id']} serves 100% of traffic")
    return version["id"]


if __name__ == "__main__":
    try:
        deploy()
    except DeployError as error:
        sys.exit(f"Deploy failed: {error}")
