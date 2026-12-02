# Stage 5: Domain

A few DNS records and settings that close the gaps around the blog: fake email from the domain, certificates from authorities nobody chose, forged DNS answers, plain-HTTP visits, and the domain being moved away. The values are below; how to make each change is in the `cloudflare` skill (its zone jobs) and the registrar's skill. Read what's there first, put the changes to the person as one list, and check each one afterwards.

## The changes

**Email records.** Replace any SPF or DMARC record already there; a domain must have only one of each. If the domain sends no email:

| Type | Name | Content |
|---|---|---|
| TXT | `@` | `v=spf1 -all` |
| TXT | `_dmarc` | `v=DMARC1; p=reject; sp=reject; adkim=s; aspf=s` |

If the domain does send email, keep the mail provider's SPF record and follow its guide for DKIM and DMARC. Start DMARC at `p=quarantine` and move to `p=reject` once the provider's mail passes.

An existing DMARC record may send reports somewhere (`rua=`, `ruf=`). Each address must be at a domain the person owns: reports go to whoever holds that domain, and a typo can point them at a domain anyone can register. Drop the address if nobody reads the reports.

**Certificate authorities**: the `cloudflare` skill's CAA record, `letsencrypt.org`.

**DNSSEC**: turned on at Cloudflare, then the DS record at the registrar. Ask before the DS record: a wrong value takes the domain offline. At Namecheap, go straight to the dashboard step in the `namecheap` skill: its MCP server has no DNSSEC tool.

**HTTPS**:

- Always Use HTTPS: on.
- HSTS: on, max age 12 months, subdomains included, No-Sniff on, Preload off unless they're sure. Check the subdomains answer over HTTPS first, as the `cloudflare` skill describes.
- Minimum TLS version: 1.2.
- Encryption mode Full (strict), if any other proxied record sends visitors on to a server elsewhere (an API, a shop). The Worker itself doesn't need it.

**The registrar**: two-factor login on the account, the domain lock, auto-renew, and privacy where the ending offers it.

## Steps

Run `python3 -I scripts/check_blog.py --domain DOMAIN --repo REPO` (this skill's `scripts/`; `--repo` brings in the agreed outside hosts) and go through the `dns`, `domain` and `site` lines with the person. Records can take a few minutes to show, and DNSSEC can take up to a day once the registrar has the DS record.

## Done when

The `dns`, `domain` and `site` lines show no FAIL, and the person has confirmed two-factor login at the registrar. If only DNSSEC is still waiting on the registrar, say so, go on to stage 6, and check it again there.
