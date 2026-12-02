"""Check a blog set up the secure-blog way: its domain, its pages, its repository and its GitHub settings.

Read-only. Uses only Python's standard library, plus the GitHub CLI (`gh`) if it's logged in.
Nothing is changed, and no token is read or printed.

Usage:
  python3 -I check_blog.py --domain example.com [--repo PATH] [--github OWNER/NAME]

  --domain  checks DNS (over HTTPS, through Cloudflare's public resolver), the domain's registration
            (public RDAP data, through rdap.org) and the live site, which it reaches at the addresses
            public DNS gives: this machine's DNS can lag behind a nameserver move.
  --repo    checks the local repository: workflows, pins and hashes.
  --github  checks the repository's settings on GitHub; taken from --repo's remote if left out.
            Skipped, never passed, when `gh` isn't installed or logged in.
  --preview URL  checks a local preview (make preview) instead of the live site: pages and headers only.
  --allow HOST   a host from another site the person agreed to; added to --repo's outside-hosts.txt.
                 Any other host a page loads from, or the CSP allows, fails.

Each line is PASS, WARN (works, could be tighter), FAIL (fix it) or SKIP (couldn't check).
Exits with 1 if anything failed.
"""

import argparse
import datetime
import fnmatch
import html.parser
import ipaddress
import json
import pathlib
import re
import shutil
import socket
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

RESULTS = []


def report(status, area, check, detail=""):
    RESULTS.append(status)
    print(f"{status:<5} {area:<7} {check}" + (f": {detail}" if detail else ""))


# ---------- DNS ----------

def dns(name, rtype):
    """Answer data and the resolver's DNSSEC flag (AD) for one query."""
    url = "https://cloudflare-dns.com/dns-query?" + urllib.parse.urlencode({"name": name, "type": rtype})
    request = urllib.request.Request(url, headers={"accept": "application/dns-json"})
    with urllib.request.urlopen(request, timeout=15) as response:
        answer = json.load(response)
    data = [a["data"].strip('"').replace('" "', "") for a in answer.get("Answer", [])
            if a.get("name", "").rstrip(".") == name.rstrip(".")]
    return data, answer.get("AD", False)


def registered(name):
    """False when DNS says the name doesn't exist (NXDOMAIN)."""
    url = "https://cloudflare-dns.com/dns-query?" + urllib.parse.urlencode({"name": name, "type": "SOA"})
    request = urllib.request.Request(url, headers={"accept": "application/dns-json"})
    with urllib.request.urlopen(request, timeout=15) as response:
        return json.load(response).get("Status") != 3


def check_dns(domain):
    try:
        mx, _ = dns(domain, "MX")
        txt, _ = dns(domain, "TXT")
        dmarc_txt, _ = dns("_dmarc." + domain, "TXT")
        caa, _ = dns(domain, "CAA")
        ds, _ = dns(domain, "DS")
        _, signed = dns(domain, "A")
    except (urllib.error.URLError, TimeoutError, ValueError) as error:
        report("SKIP", "dns", "DNS lookups", str(error))
        return

    sends_mail = any(record.split()[-1] != "." for record in mx)
    spf = [t for t in txt if t.lower().startswith("v=spf1")]
    if len(spf) != 1:
        report("FAIL", "dns", "SPF", f"{len(spf)} SPF records (needs exactly one)")
    elif not sends_mail and spf[0].lower() != "v=spf1 -all":
        report("FAIL", "dns", "SPF", f"no mail servers, so it should be 'v=spf1 -all', not '{spf[0]}'")
    elif spf[0].lower().endswith("-all"):
        report("PASS", "dns", "SPF", spf[0])
    elif spf[0].lower().endswith("~all"):
        report("WARN", "dns", "SPF", f"'{spf[0]}' only marks fakes as suspicious; '-all' rejects them")
    else:
        report("FAIL", "dns", "SPF", f"'{spf[0]}' doesn't end in -all")

    dmarc = [t for t in dmarc_txt if t.lower().startswith("v=dmarc1")]
    policy = re.search(r"\bp=(\w+)", dmarc[0]).group(1).lower() if dmarc and "p=" in dmarc[0] else None
    if policy == "reject":
        report("PASS", "dns", "DMARC", dmarc[0])
    elif policy == "quarantine" or (policy == "none" and sends_mail):
        report("WARN", "dns", "DMARC", f"p={policy}; p=reject once mail is known to pass")
    else:
        report("FAIL", "dns", "DMARC", f"no DMARC record with a policy at _dmarc.{domain}" if not policy
               else f"p={policy} lets fakes through")

    if dmarc:
        targets = sorted({address.split("!")[0].split("@")[-1].lower()
                          for address in re.findall(r"mailto:([^,;\s]+)", dmarc[0], re.I)})
        try:
            missing = [t for t in targets if not registered(t)]
        except (urllib.error.URLError, TimeoutError, ValueError) as error:
            report("SKIP", "dns", "DMARC report addresses", str(error))
        else:
            if missing:
                report("FAIL", "dns", "DMARC report addresses",
                       f"{', '.join(missing)} doesn't exist: whoever registers it gets the reports")
            elif targets:
                report("PASS", "dns", "DMARC report addresses", ", ".join(targets))

    issuers = [c for c in caa if " issue" in c or " issuewild" in c]
    report("PASS" if issuers else "FAIL", "dns", "CAA",
           f"{len(issuers)} records" if issuers else "none: any certificate authority may issue for the domain")

    if signed and ds:
        report("PASS", "dns", "DNSSEC", "signed and validated")
    elif ds:
        report("FAIL", "dns", "DNSSEC", "DS record at the registry but answers don't validate")
    else:
        report("FAIL", "dns", "DNSSEC", "not signed (no DS record at the registry)")


def check_registration(domain):
    """The registry's public record: who the registrar is, the transfer lock, and when the domain expires."""
    request = urllib.request.Request("https://rdap.org/domain/" + domain,
                                     headers={"accept": "application/rdap+json", "user-agent": "check_blog"})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            record = json.load(response)
    except (urllib.error.URLError, TimeoutError, ValueError) as error:
        report("SKIP", "domain", "registration (RDAP)", f"no public record for this ending: {error}")
        return

    registrar = next((item[3] for entity in record.get("entities", []) if "registrar" in entity.get("roles", [])
                      for item in entity.get("vcardArray", [None, []])[1] if item[0] == "fn"), None)
    status = [s.lower() for s in record.get("status", [])]
    locked = any(s in status for s in ("client transfer prohibited", "server transfer prohibited"))
    where = f" at {registrar}" if registrar else ""
    report("PASS" if locked else "WARN", "domain", "transfer lock",
           f"on{where}" if locked else f"off{where}: anyone with the registrar login can move the domain away; "
           "turn on the domain lock")

    expires = next((e["eventDate"][:10] for e in record.get("events", []) if e.get("eventAction") == "expiration"), None)
    if not expires:
        report("SKIP", "domain", "expiry", "the record has no expiry date")
        return
    days = (datetime.date.fromisoformat(expires) - datetime.date.today()).days
    report("PASS" if days > 30 else "WARN", "domain", "expiry",
           f"{expires} ({days} days)" + ("" if days > 30 else ": renew it, or turn on auto-renew"))


# ---------- The live site ----------

LOCAL_GETADDRINFO = socket.getaddrinfo


def public_addresses(name):
    """The IPv4 then IPv6 addresses public DNS gives for a name, following CNAMEs."""
    found = []
    for rtype, code in (("A", 1), ("AAAA", 28)):
        url = "https://cloudflare-dns.com/dns-query?" + urllib.parse.urlencode({"name": name, "type": rtype})
        request = urllib.request.Request(url, headers={"accept": "application/dns-json"})
        with urllib.request.urlopen(request, timeout=15) as response:
            answers = json.load(response).get("Answer", [])
        for answer in answers:
            if answer.get("type") == code:
                try:
                    found.append(str(ipaddress.ip_address(answer["data"])))
                except ValueError:
                    pass
    return found


def use_public_dns(names):
    """Connect to these names at the addresses public DNS gives. TLS still checks each name's certificate."""
    public = {}
    for name in names:
        try:
            addresses = public_addresses(name)
        except (urllib.error.URLError, TimeoutError, ValueError):
            continue
        if not addresses:
            continue
        public[name] = addresses
        try:
            local = {info[4][0] for info in LOCAL_GETADDRINFO(name, 443, proto=socket.IPPROTO_TCP)}
        except socket.gaierror:
            local = set()
        if not local & set(addresses):
            report("WARN", "site", f"this machine's DNS for {name}",
                   f"{', '.join(sorted(local)) or 'no answer'}, not {', '.join(addresses)}; "
                   "checked at the public addresses. It catches up on its own, usually within a day")

    def getaddrinfo(host, port, *args, **kwargs):
        if host in public:
            results = []
            for address in public[host]:
                try:
                    results += LOCAL_GETADDRINFO(address, port, *args, **kwargs)
                except socket.gaierror:
                    pass
            if results:
                return results
        return LOCAL_GETADDRINFO(host, port, *args, **kwargs)

    socket.getaddrinfo = getaddrinfo

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def fetch(url, follow=True):
    opener = urllib.request.build_opener() if follow else urllib.request.build_opener(NoRedirect)
    request = urllib.request.Request(url, headers={"user-agent": "check_blog/1"})
    try:
        response = opener.open(request, timeout=20)
        return response.status, response.headers, response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        return error.code, error.headers, error.read().decode("utf-8", "replace")


class PageParts(html.parser.HTMLParser):
    """Inline scripts, what a page loads, and where it links."""

    LOADS = {"script": "src", "iframe": "src", "img": "src", "source": "src", "video": "src", "audio": "src",
             "embed": "src", "object": "data"}

    def __init__(self):
        super().__init__()
        self.inline_scripts, self.loads, self.links = 0, [], []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "script" and "src" not in attrs and attrs.get("type") != "application/json":
            self.inline_scripts += 1
        if attrs.get(self.LOADS.get(tag, "")):
            self.loads.append(attrs[self.LOADS[tag]])
        if tag == "link" and attrs.get("href") and attrs.get("rel") in ("stylesheet", "icon", "preload", "modulepreload"):
            self.loads.append(attrs["href"])
        if tag == "a" and attrs.get("href"):
            self.links.append(attrs["href"])


def csp_directives(value):
    directives = {}
    for part in value.split(";"):
        words = part.split()
        if words:
            directives[words[0].lower()] = [w.lower() for w in words[1:]]
    return directives


def csp_hosts(csp):
    """Hosts from other sites that the policy lets pages load from (not who may frame them)."""
    hosts = set()
    for directive, sources in csp.items():
        if directive in ("frame-ancestors", "report-uri", "report-to", "sandbox", "upgrade-insecure-requests"):
            continue
        for source in sources:
            if source.startswith("'") or re.fullmatch(r"[a-z-]+:", source):
                continue
            hosts.add(re.sub(r"^[a-z]+://", "", source).split("/")[0])
    return hosts


def crawl(base):
    """Every HTML page reachable from the home page through links on the same site."""
    origin = urllib.parse.urlsplit(base).netloc
    pages, queue, seen = {}, [base + "/"], {base + "/"}
    while queue:
        url = queue.pop(0)
        status, headers, body = fetch(url)
        if "html" not in headers.get("content-type", ""):
            continue
        page = PageParts()
        page.feed(body)
        pages[url] = (status, headers, page)
        for link in page.links:
            target = urllib.parse.urlsplit(urllib.parse.urljoin(url, link))
            if target.netloc != origin or target.scheme not in ("http", "https"):
                continue
            if re.search(r"\.(?!html?$)[a-z0-9]+$", target.path):
                continue  # a file, not a page
            clean = urllib.parse.urlunsplit((target.scheme, target.netloc, target.path, "", ""))
            if clean not in seen:
                seen.add(clean)
                queue.append(clean)
    return pages


def check_site(domain, agreed, preview=None, headers_file=None):
    """The live site at https://domain, or a local preview: its pages, with the CSP from docs/_headers."""
    base = preview.rstrip("/") if preview else f"https://{domain}"
    try:
        if not preview:
            status, headers, _ = fetch(f"http://{domain}/", follow=False)
            location = headers.get("location", "")
            if status in (301, 308) and location.startswith(f"https://{domain}"):
                report("PASS", "site", "HTTP to HTTPS", f"{status} to {location}")
            else:
                report("FAIL", "site", "HTTP to HTTPS", f"{status} {location or '(no redirect)'}")

            other = domain.removeprefix("www.") if domain.startswith("www.") else "www." + domain
            try:
                status, headers, _ = fetch(f"https://{other}/check-blog/?q=1", follow=False)
                location = headers.get("location", "")
                good = status in (301, 308) and location == f"https://{domain}/check-blog/?q=1"
                report("PASS" if good else "FAIL", "site", f"{other} redirects to {domain}",
                       f"{status} {location or '(no redirect)'}" + ("" if good else "; should keep the path"))
            except (urllib.error.URLError, TimeoutError) as error:
                report("WARN", "site", f"{other} redirects to {domain}", f"no answer ({error}); readers typing it get an error")

        pages = crawl(base)
    except (urllib.error.URLError, TimeoutError) as error:
        report("SKIP", "site", "Fetching the site", str(error))
        return
    home = pages.get(base + "/")
    if not home or home[0] != 200:
        report("FAIL", "site", "Home page", f"status {home[0] if home else 'not HTML'}")
        return
    _, headers, _ = home

    if not preview:
        hsts = headers.get("strict-transport-security", "")
        age = int(re.search(r"max-age=(\d+)", hsts).group(1)) if "max-age=" in hsts else 0
        if age >= 31536000:
            report("PASS", "site", "HSTS", hsts)
        elif age > 0:
            report("WARN", "site", "HSTS", f"max-age={age}s; a year (31536000) is the usual minimum")
        else:
            report("FAIL", "site", "HSTS", "missing")

    if preview:
        policy = ""
        if headers_file and headers_file.exists():
            policy = next((line.split(":", 1)[1] for line in headers_file.read_text().splitlines()
                           if line.strip().lower().startswith("content-security-policy:")), "")
        csp = csp_directives(policy)
    else:
        csp = csp_directives(headers.get("content-security-policy", ""))
    scripts = csp.get("script-src", csp.get("default-src"))
    if scripts is None:
        report("FAIL", "site", "CSP", "no Content-Security-Policy, or it doesn't limit scripts")
    elif "'unsafe-inline'" in scripts or "'unsafe-eval'" in scripts or "*" in scripts or "https:" in scripts:
        report("FAIL", "site", "CSP", "scripts: " + " ".join(scripts))
    else:
        report("PASS", "site", "CSP", "scripts: " + " ".join(scripts))

    if preview:
        pages_only(pages, base, csp, agreed)
        return
    framing = "frame-ancestors" in csp or headers.get("x-frame-options", "").upper() in ("DENY", "SAMEORIGIN")
    report("PASS" if framing else "FAIL", "site", "No framing by other sites",
           "" if framing else "needs CSP frame-ancestors or X-Frame-Options")
    for name, wanted in (("x-content-type-options", "nosniff"), ("referrer-policy", None), ("permissions-policy", None)):
        value = headers.get(name, "")
        good = value.lower() == wanted if wanted else bool(value)
        report("PASS" if good else "FAIL", "site", name.title(), value or "missing")

    cookies = headers.get_all("set-cookie") or []
    report("PASS" if not cookies else "WARN", "site", "No cookies",
           "" if not cookies else f"{len(cookies)} Set-Cookie headers")

    pages_only(pages, base, csp, agreed)

    status, _, _ = fetch(f"{base}/check-blog-no-such-page/")
    report("PASS" if status == 404 else "WARN", "site", "Unknown pages return 404", f"status {status}")


def pages_only(pages, base, csp, agreed):
    report("PASS", "site", "Pages visited", str(len(pages)))
    inline = sorted(urllib.parse.urlsplit(url).path for url, (_, _, page) in pages.items() if page.inline_scripts)
    report("PASS" if not inline else "FAIL", "site", "No inline scripts", ", ".join(inline))

    origin = urllib.parse.urlsplit(base).netloc
    seen = {}
    for url, (_, _, page) in pages.items():
        for source in page.loads:
            host = urllib.parse.urlsplit(urllib.parse.urljoin(url, source)).netloc
            if host and host != origin:
                seen.setdefault(host, urllib.parse.urlsplit(url).path)
    for host in csp_hosts(csp):
        seen.setdefault(host, "the CSP")
    unagreed = sorted(h for h in seen if not any(fnmatch.fnmatch(h, a) or h == a for a in agreed))
    if unagreed:
        report("FAIL", "site", "Hosts from other sites",
               "not in outside-hosts.txt: " + ", ".join(f"{h} ({seen[h]})" for h in unagreed))
    else:
        report("PASS", "site", "Hosts from other sites",
               ("all agreed: " + ", ".join(sorted(seen))) if seen else "none")


def read_agreed(repo, extra):
    """Hosts the person agreed to: outside-hosts.txt in the repository, plus --allow."""
    agreed = set(extra or [])
    path = repo / "outside-hosts.txt" if repo else None
    if path and path.exists():
        for line in path.read_text().splitlines():
            line = line.split("#")[0].strip()
            if line:
                agreed.add(line.lower())
    return agreed


# ---------- The local repository ----------

def check_repo(repo):
    workflows = sorted((repo / ".github" / "workflows").glob("*.y*ml"))
    if not workflows:
        report("SKIP", "repo", "Workflows", "none in .github/workflows")
    for workflow in workflows:
        text, name = workflow.read_text(), workflow.name
        uses = re.findall(r"^\s*-?\s*uses:\s*([^\s#]+)", text, re.M)
        loose = [u for u in uses if not u.startswith("./") and not re.search(r"@[0-9a-f]{40}$", u)]
        report("PASS" if not loose else "FAIL", "repo", f"{name}: actions pinned to commits",
               f"{len(uses)} pinned" if not loose else ", ".join(loose))
        top = re.search(r"^permissions:\s*(.*(?:\n[ \t]+.*)*)", text, re.M)
        read_only = top and re.fullmatch(r"\s*(read-all|\{\}|contents:\s*read)\s*", top.group(1).strip() or "x")
        report("PASS" if read_only else "FAIL", "repo", f"{name}: read-only token by default",
               "" if read_only else "add a top-level 'permissions: contents: read'")
        target = re.search(r"^[^#\n]*\bpull_request_target\b", text, re.M)
        report("PASS" if not target else "FAIL", "repo", f"{name}: no pull_request_target",
               "" if not target else "runs fork code with the repository's secrets")
        checkouts = len(re.findall(r"uses:\s*actions/checkout@", text))
        kept = len(re.findall(r"persist-credentials:\s*false", text))
        if checkouts:
            report("PASS" if kept >= checkouts else "FAIL", "repo", f"{name}: checkout drops its token",
                   "" if kept >= checkouts else "set 'persist-credentials: false' on every checkout")

    requirements = repo / "requirements.txt"
    if requirements.exists():
        text = requirements.read_text()
        pins = re.findall(r"^[A-Za-z0-9_.\-\[\]]+==\S+", text, re.M)
        blocks = re.split(r"\n(?=[A-Za-z0-9_.\-])", text)
        unhashed = [b.split()[0] for b in blocks if re.match(r"[A-Za-z0-9_.\-]", b) and "--hash=" not in b]
        report("PASS" if pins and not unhashed else "FAIL", "repo", "requirements.txt pinned with hashes",
               f"{len(pins)} packages" if pins and not unhashed else ", ".join(unhashed) or "no pins")

    if (repo / "package.json").exists():
        has_lock = (repo / "package-lock.json").exists()
        report("PASS" if has_lock else "FAIL", "repo", "npm lock file", "" if has_lock else "no package-lock.json")
        npmrc = (repo / ".npmrc").read_text() if (repo / ".npmrc").exists() else ""
        quiet = re.search(r"^ignore-scripts\s*=\s*true", npmrc, re.M)
        report("PASS" if quiet else "WARN", "repo", "npm install scripts off",
               "" if quiet else "add 'ignore-scripts=true' to .npmrc")

    secrets = [p for p in ("wrangler.jsonc", "wrangler.toml", "mkdocs.yml", ".env")
               if (repo / p).exists() and re.search(r"(api[_-]?token|secret)\s*[:=]\s*[\"']?[A-Za-z0-9_\-]{20,}",
                                                    (repo / p).read_text(), re.I)]
    report("PASS" if not secrets else "FAIL", "repo", "No tokens in config files", ", ".join(secrets))


# ---------- GitHub settings ----------

def gh(*args):
    result = subprocess.run(["gh", "api", *args], capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip())
    return json.loads(result.stdout or "null")


def github_name(repo):
    try:
        url = subprocess.run(["git", "-C", str(repo), "remote", "get-url", "origin"],
                             capture_output=True, text=True, check=True).stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None
    match = re.search(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?$", url)
    return match.group(1) if match else None


def check_github(name):
    if not shutil.which("gh"):
        report("SKIP", "github", "GitHub settings", "the GitHub CLI (gh) isn't installed")
        return
    if subprocess.run(["gh", "auth", "status"], capture_output=True).returncode:
        report("SKIP", "github", "GitHub settings", "gh isn't logged in (gh auth login)")
        return
    try:
        info = gh(f"repos/{name}")
        user = gh("user")
    except RuntimeError as error:
        report("SKIP", "github", "GitHub settings", str(error))
        return
    owner = info["owner"]["login"]
    report("PASS", "github", "Visibility", info["visibility"] +
           ("" if info["private"] else ": drafts in the history are public too"))

    if user["login"] == owner:
        two_factor = user.get("two_factor_authentication")  # only shown to a login with the user scope
        if two_factor is None:
            report("SKIP", "github", "Two-factor login", "gh can't see it; look at github.com/settings/security")
        else:
            report("PASS" if two_factor else "FAIL", "github", "Two-factor login",
                   "" if two_factor else "turn it on: github.com/settings/security (a passkey is easiest)")

    try:
        people = [c["login"] for c in gh(f"repos/{name}/collaborators", "--paginate") if c["login"] != owner]
        report("PASS" if not people else "WARN", "github", "Only the owner can push",
               "" if not people else "also: " + ", ".join(people))
    except RuntimeError as error:
        report("SKIP", "github", "Collaborators", str(error))

    try:
        actions = gh(f"repos/{name}/actions/permissions")
        allowed = actions.get("allowed_actions")
        if allowed == "selected":
            selected = gh(f"repos/{name}/actions/permissions/selected-actions")
            narrow = selected.get("github_owned_allowed") and not selected.get("verified_allowed") \
                and not selected.get("patterns_allowed")
            report("PASS" if narrow else "WARN", "github", "Only GitHub's own actions allowed",
                   "" if narrow else json.dumps(selected))
        else:
            report("FAIL", "github", "Only GitHub's own actions allowed", f"allowed_actions={allowed}")
        pinned = actions.get("sha_pinning_required")
        report("PASS" if pinned else "FAIL", "github", "Actions must be pinned to commits",
               "" if pinned else "Settings > Actions > General > Require actions to be pinned to a full-length commit SHA")
        workflow = gh(f"repos/{name}/actions/permissions/workflow")
        read = workflow.get("default_workflow_permissions") == "read"
        report("PASS" if read else "FAIL", "github", "Workflow token read-only by default",
               "" if read else "Settings > Actions > General > Workflow permissions > Read")
        approve = workflow.get("can_approve_pull_request_reviews")
        report("PASS" if not approve else "FAIL", "github", "Workflows can't approve pull requests")
    except RuntimeError as error:
        report("SKIP", "github", "Actions settings", str(error))

    try:
        names = [s["name"] for s in gh(f"repos/{name}/actions/secrets").get("secrets", [])]
        report("PASS" if names == ["CLOUDFLARE_API_TOKEN"] else "WARN", "github", "Repository secrets",
               ", ".join(names) or "none")
    except RuntimeError as error:
        report("SKIP", "github", "Repository secrets", str(error))

    if not info["private"]:
        try:
            rules = gh(f"repos/{name}/rules/branches/{info['default_branch']}")
            report("PASS" if rules else "WARN", "github", "Default branch protected by a ruleset",
                   "" if rules else "public repositories get rulesets for free: block force pushes and deletion")
        except RuntimeError as error:
            report("SKIP", "github", "Rulesets", str(error))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--domain")
    parser.add_argument("--repo", type=pathlib.Path)
    parser.add_argument("--github")
    parser.add_argument("--preview", metavar="URL", help="check a local preview's pages and headers instead of the live site")
    parser.add_argument("--allow", action="append", metavar="HOST", help="a host from another site the person agreed to")
    args = parser.parse_args()
    if not (args.domain or args.repo or args.github):
        parser.error("give at least one of --domain, --repo, --github")

    if args.domain:
        domain = args.domain.lower().removeprefix("https://").removeprefix("http://").strip("/")
        agreed = read_agreed(args.repo, args.allow)
        if args.preview:
            check_site(domain, agreed, preview=args.preview,
                       headers_file=args.repo / "docs" / "_headers" if args.repo else None)
        else:
            check_dns(domain.removeprefix("www."))
            check_registration(domain.removeprefix("www."))
            apex = domain.removeprefix("www.")
            use_public_dns([apex, "www." + apex])
            check_site(domain, agreed)
    if args.repo:
        check_repo(args.repo.resolve())
    name = args.github or (github_name(args.repo) if args.repo else None)
    if name:
        check_github(name)
    elif args.repo:
        report("SKIP", "github", "GitHub settings", "no GitHub remote; pass --github OWNER/NAME")

    counts = {s: RESULTS.count(s) for s in ("PASS", "WARN", "FAIL", "SKIP")}
    print("\n" + ", ".join(f"{n} {s.lower()}" for s, n in counts.items()))
    return 1 if counts["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
