"""Test scripts/deploy_worker.py against a local fake of the Cloudflare API. No network, no token.

    python3 -I scripts/test_deploy_worker.py              run the checks
    python3 -I scripts/test_deploy_worker.py serve PORT LOG
        run only the fake API and log every request to LOG (one JSON object per line),
        to compare this script's requests with Wrangler's (CLOUDFLARE_API_BASE_URL).
"""

import base64
import json
import pathlib
import re
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import deploy_worker  # noqa: E402


def fake_jwt(**claims):
    def b64(obj):
        return base64.urlsafe_b64encode(json.dumps(obj).encode()).rstrip(b"=").decode()
    return f"{b64({'alg': 'none'})}.{b64({'exp': 4102444800, **claims})}.sig"


class FakeCloudflare:
    """Answers the calls a deploy makes and records each request."""

    def __init__(self, single_uploads=False, fail_first_upload=False, log_path=None, port=0):
        self.requests, self.single_uploads = [], single_uploads
        self.fail_first_upload, self.log_path = fail_first_upload, log_path
        self.session_jwt = fake_jwt(wrangler_single_asset_uploads=single_uploads)
        self.completion_jwt = fake_jwt(completion=True)
        self.pending = set()
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def handle_one(self):
                length = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(length)
                record = {"method": self.command, "path": self.path,
                          "auth": self.headers.get("Authorization", ""),
                          "type": self.headers.get("Content-Type", ""), "body": body}
                fake.requests.append(record)
                if fake.log_path:
                    with open(fake.log_path, "a") as log:
                        log.write(json.dumps({**record, "body": body.decode(errors="replace")}) + "\n")
                status, result = fake.respond(record)
                payload = json.dumps({"success": status < 400, "errors": [] if status < 400 else
                                      [{"code": 1, "message": "fake failure"}],
                                      "messages": [], "result": result}).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                if status == 503:
                    self.send_header("Retry-After", "0")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            do_GET = do_POST = do_PUT = do_PATCH = handle_one

        self.server = ThreadingHTTPServer(("127.0.0.1", port), Handler)

    @property
    def base(self):
        return f"http://127.0.0.1:{self.server.server_address[1]}/client/v4"

    def respond(self, r):
        path = r["path"].split("?")[0]
        if path.endswith("/assets-upload-session"):
            manifest = json.loads(r["body"])["manifest"]
            hashes = sorted({v["hash"] for v in manifest.values()})
            self.pending = set(hashes)
            return 200, {"jwt": self.session_jwt, "buckets": [hashes[i:i + 3] for i in range(0, len(hashes), 3)]}
        if "/workers/assets/upload" in path:
            if self.fail_first_upload:
                self.fail_first_upload = False
                return 503, None
            for h in re.findall(rb'name="([0-9a-f]{32})"', r["body"]) or [path.rsplit("/", 1)[1].encode()]:
                self.pending.discard(h.decode())
            return (201, {"jwt": self.completion_jwt}) if not self.pending else (200, {})
        if path.endswith("/versions"):
            return 200, {"id": "version-1", "resources": {"script": {"etag": "etag-1"}}}
        if path.endswith("/deployments") and r["method"] == "GET":
            return 200, {"deployments": []}
        if path.endswith("/deployments"):
            return 200, {"id": "deployment-1"}
        if "/workers/services/" in path:
            return 200, {"default_environment": {"script": {"tag": "t", "tags": [], "last_deployed_from": "wrangler"}}}
        if "/workers/workers/" in path:
            return 200, {"subdomain": {"enabled": False, "previews_enabled": False}}
        if path.endswith("/subdomain"):
            return 200, {"enabled": False, "previews_enabled": False}
        if path.endswith("/script-settings"):
            return 200, {}
        return 404, None

    def __enter__(self):
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        deploy_worker.API = self.base
        return self

    def __exit__(self, *exc):
        self.server.shutdown()


def make_site(root):
    (root / "site/assets").mkdir(parents=True)
    (root / "wrangler.jsonc").write_text(
        '// a comment\n{\n  "name": "test-worker", // inline\n  "account_id": "acct",\n'
        '  "compatibility_date": "2026-11-01",\n  /* block */\n  "assets": {"directory": "./site",\n'
        '    "not_found_handling": "404-page", "html_handling": "auto-trailing-slash"},\n'
        '  "workers_dev": false, "preview_urls": false\n}\n')
    files = {"index.html": b"<h1>hi</h1>", "404.html": b"nope", "assets/site.css": b"body{}",
             "assets/app.min.js": b"1", "assets/LICENSE": b"MIT", "feed.xml": b"<rss/>",
             "logo.png": bytes(range(256)), "copy.html": b"<h1>hi</h1>"}
    for rel, data in files.items():
        (root / "site" / rel).write_bytes(data)
    (root / "site/_headers").write_text("/*\n  X-Frame-Options: DENY\n")
    (root / "site/_redirects").write_text("/old /new 301\n")
    return files


def check(condition, message):
    if not condition:
        raise AssertionError(message)
    print("ok -", message)


def run_checks():
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        files = make_site(root)

        with FakeCloudflare(fail_first_upload=True) as fake:
            version = deploy_worker.deploy(root, token="api-token", log=lambda *_: None)
            calls = [(r["method"], r["path"].split("?")[0].replace("/client/v4", "")) for r in fake.requests]
            session, *uploads, versions, deployment = fake.requests

            check(version == "version-1", "returns the new version id")
            check(calls[0] == ("POST", "/accounts/acct/workers/scripts/test-worker/assets-upload-session"),
                  "starts with an upload session for the named Worker")
            manifest = json.loads(session["body"])["manifest"]
            check(set(manifest) == {"/" + p for p in files}, "manifest lists every file, not _headers or _redirects")
            check(all(re.fullmatch(r"[0-9a-f]{32}", v["hash"]) for v in manifest.values()), "hashes are 32 hex characters")
            check(manifest["/index.html"]["hash"] != manifest["/assets/LICENSE"]["hash"], "different files hash differently")
            check(manifest["/index.html"]["hash"] == manifest["/copy.html"]["hash"], "same bytes and extension hash the same")
            check(all(v["size"] == len(files[k[1:]]) for k, v in manifest.items()), "sizes are byte counts")
            check(session["auth"] == "Bearer api-token" and versions["auth"] == "Bearer api-token"
                  and deployment["auth"] == "Bearer api-token", "the API token is used for the API calls")
            check(all(u["auth"] == f"Bearer {fake.session_jwt}" for u in uploads), "uploads use the session key, never the token")
            check(uploads[0]["body"] == uploads[1]["body"], "a failed upload (503) is retried")

            sent = {}
            for u in uploads[1:]:
                for name, kind, data in re.findall(
                        rb'name="([0-9a-f]{32})"; filename="[0-9a-f]{32}"\r\nContent-Type: ([^\r]+)\r\n\r\n([^\r]*)\r\n', u["body"]):
                    sent[name.decode()] = (kind.decode(), base64.b64decode(data))
            check(set(sent) == {v["hash"] for v in manifest.values()}, "every needed file is uploaded once")
            by_path = {p: sent[v["hash"]] for p, v in manifest.items()}
            check(all(by_path["/" + p][1] == d for p, d in files.items()), "uploaded bytes match the files (base64)")
            check(by_path["/index.html"][0] == "text/html; charset=utf-8", "html gets text/html with charset")
            check(by_path["/logo.png"][0] == "image/png", "png gets image/png")
            check(by_path["/assets/LICENSE"][0] == "application/null", "a file without extension gets application/null")

            meta = json.loads(re.search(rb'name="metadata"\r\n\r\n(.*)\r\n--', versions["body"], re.S).group(1))
            check(calls[-2] == ("POST", "/accounts/acct/workers/scripts/test-worker/versions")
                  and "bindings_inherit=strict" in versions["path"], "creates a version, like Wrangler")
            check(meta["assets"]["jwt"] == fake.completion_jwt, "the version carries the completion key")
            check(meta["assets"]["config"] == {"html_handling": "auto-trailing-slash", "not_found_handling": "404-page",
                                               "_headers": "/*\n  X-Frame-Options: DENY\n", "_redirects": "/old /new 301\n"},
                  "settings, _headers and _redirects go with the version")
            check(meta["compatibility_date"] == "2026-11-01" and meta["compatibility_flags"] == [], "compatibility date and flags")
            body = json.loads(deployment["body"])
            check(body["versions"] == [{"version_id": "version-1", "percentage": 100}], "deploys the version to 100%")
            check(len(calls) == 3 + len(uploads), "no calls beyond session, uploads, version and deployment")

        with FakeCloudflare(single_uploads=True) as fake:
            deploy_worker.deploy(root, token="api-token", log=lambda *_: None)
            single = [r for r in fake.requests if "/workers/assets/upload/" in r["path"]]
            check(len(single) == len({v for v in files.values()}) and all(r["type"] for r in single),
                  "single-file upload mode: one request per file, raw bytes with their type")

        (root / "site/x.unknown").write_bytes(b"?")
        try:
            deploy_worker.collect(root / "site")
            check(False, "an unknown file type stops the deploy")
        except deploy_worker.DeployError:
            check(True, "an unknown file type stops the deploy")
    print("all checks passed")


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "serve":
        fake = FakeCloudflare(log_path=sys.argv[3], port=int(sys.argv[2]))
        print(f"fake API on {fake.base}", flush=True)
        fake.server.serve_forever()
    else:
        run_checks()
