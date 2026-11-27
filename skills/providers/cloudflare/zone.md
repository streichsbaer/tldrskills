# Cloudflare: the domain (zone)

`{zone_id}` is from `GET /zones?name=DOMAIN`. Read what's there before changing anything, and put the changes to the person as one list.

## Add a domain

Human steps, for a domain not bought at Cloudflare:

1. Dashboard > Add a domain > the domain > the Free plan.
2. Compare the records Cloudflare found with the ones at the current DNS provider. Mail records (MX, SPF, DKIM) must come along if the domain does email.
3. At the registrar, replace the nameservers with the two Cloudflare shows (the registrar's skill, such as `namecheap`). Ask first: it moves the whole domain.

Check: `dig +short NS DOMAIN @1.1.1.1` lists two `*.ns.cloudflare.com` names. Minutes to hours.

## DNS records

- **MCP**: `GET /zones/{zone_id}/dns_records` to read; `POST` to add, `PATCH` or `DELETE` on `/dns_records/{id}`.
- **Dashboard**: DNS > Records.

Redirects from an older setup can be Redirect Rules (Rules > Redirect Rules) or the older Page Rules (Rules > Page Rules): read both.

## Redirect one name to another

For example `www` to the bare domain, keeping the path and query.

1. A record for the name, so Cloudflare answers for it: Type AAAA, the name, address `100::`, Proxied. The address is never used. A record already on the name (a parking page, an old host) goes first: ask, then delete it.
2. A redirect rule, status 301, path and query kept:
   - **MCP**: a rule in the zone's `http_request_dynamic_redirect` phase, `PUT /zones/{zone_id}/rulesets/phases/http_request_dynamic_redirect/entrypoint`.
   - **Dashboard**: Rules > Redirect Rules > Create rule from template > "Redirect from WWW to root" (or the reverse).

Check: `curl -sI https://NAME/some/path?q=1` answers 301 to the same path and query on the other name.

## HTTPS settings

- **MCP**: `PATCH /zones/{zone_id}/settings/{setting}`: `always_use_https`, `min_tls_version`, `security_header` (HSTS), `ssl` (encryption mode).
- **Dashboard**: SSL/TLS > Edge Certificates for Always Use HTTPS, HSTS and Minimum TLS Version; SSL/TLS > Overview for the encryption mode.

HSTS for subdomains makes browsers refuse plain HTTP to every subdomain for as long as the max age. Before turning it on, check each subdomain in the records answers over HTTPS (`curl -sI https://NAME/`). Preload is hard to take back.

## Turn off Web Analytics

A domain added to Cloudflare can come with Web Analytics on, which puts a Cloudflare script (`beacon.min.js` from `static.cloudflareinsights.com`) into every page. A strict Content-Security-Policy blocks it, so it only adds errors in the browser console, and it sends visits to Cloudflare. The MCP sign-in in the skill can't change it: dashboard steps. Under Analytics & Logs > Web Analytics, find the site for the domain and turn it off, or turn off its automatic setup (look up the current path when you can browse; it moves).

Check: `curl -s https://DOMAIN/ | grep -c cloudflareinsights` prints `0`.

## DNSSEC

- **MCP**: `PATCH /zones/{zone_id}/dnssec` with status active; `GET` the same path for the DS values.
- **Dashboard**: DNS > Settings > DNSSEC > Enable.

For a domain bought at Cloudflare, that's all. Otherwise the DS record (key tag, algorithm, digest type, digest) goes in at the registrar, with the registrar's skill. Check: `curl -sL https://rdap.org/domain/DOMAIN` shows `"delegationSigned": true` (up to a day).

## CAA

One record limits which certificate authorities may issue for the domain: Type CAA, Name `@`, tag `issue`, value `letsencrypt.org`. Cloudflare then adds the other authorities it uses for the domain by itself.
