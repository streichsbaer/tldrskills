---
name: namecheap
description: Work on Namecheap through its MCP server or dashboard steps - buy a domain, read DNS records, switch nameservers, add a DNSSEC DS record, lock the domain, auto-renew, privacy. Use for registrar or DNS work on a domain registered at Namecheap, or when another skill hands over a Namecheap job.
---

# Namecheap

Roles: registrar, and DNS while the domain uses Namecheap's own nameservers.

Namecheap's dashboard changes. When you can browse, check namecheap.com/support/knowledgebase before a step you're unsure of. When you can't, go with what you know, say so, and check each screen with the person.

## Connect

Namecheap's MCP server, `https://mcp.namecheap.com/mcp`, reads and changes DNS records, switches nameservers, and lists or buys domains. It has no tool for DNSSEC, the domain lock, auto-renew or privacy: those are dashboard steps.

Connect it the way the `setup-tools` skill describes for the agent in use: name `namecheap`, address `https://mcp.namecheap.com/mcp`. Check: its `domains_list` tool lists the person's domains. Signing in happens at Namecheap, and what the server can do depends on what's granted:

| Permission | Scopes | Used for |
|---|---|---|
| Sign-in | `openid`, `offline_access`, `mcp.namecheap.com` | who they are, and staying signed in |
| Read | `mcp.namecheap.com.read` | listing domains, reading DNS records |
| Write | `mcp.namecheap.com.write` | switching nameservers, changing records |

Read is enough to look; a move needs write. A tool they didn't grant doesn't show up, so if the list has only read tools, sign in again with write. Where the agent's login takes scopes, pass them; in Codex:

```bash
codex mcp login namecheap --scopes openid,offline_access,mcp.namecheap.com,mcp.namecheap.com.read,mcp.namecheap.com.write
```

Elsewhere, the person chooses read and write on Namecheap's consent screen.

Before the person grants write, tell them plainly: it covers every domain in the account, and includes tools that change a domain at once or spend money, such as registering a domain or changing its contacts. You'll use it for this domain only, never register or buy anything through it (buying goes through a checkout link they open), and show each sensitive call first. The sign-in lasts until they remove the server or revoke it at Namecheap. If they'd rather not grant write, every job below has dashboard steps. If they ask what a permission is for, answer from the table.

Without the MCP server, every job below is dashboard steps at namecheap.com: the person clicks, you give the clicks one per line and check the result from outside (`dig`, the public record).

Namecheap marks some tools as sensitive writes: they spend money or change the domain at once. Show the person each such call and make it on their yes.

## Jobs

**Read the DNS records**: `dns_records_get`. It works only while the domain uses Namecheap's own nameservers, which is the case before a move. Also look at Mail Settings (Domain List > Manage > Advanced DNS > Mail Settings): Namecheap's free email forwarding works only on its own nameservers, so it stops when they change. Ask the person before the switch. If they want to keep forwarding, the new DNS provider may offer it (Cloudflare calls it Email Routing): look up its current steps.

**Switch nameservers**: `domain_set_nameservers`, custom, with the two names the new DNS provider shows. A sensitive write: it moves the whole domain, so the records must be at the new provider first. Dashboard: Domain List > Manage > Nameservers > Custom DNS, both names, the green check. Check: `dig +short NS DOMAIN @1.1.1.1` lists the new names (minutes to hours).

**Add a DS record**, dashboard only: Domain List > Manage > Advanced DNS > DNSSEC, turn it on, add the DS record with the four values from the DNS provider (Key Tag, Algorithm, Digest Type, Digest), save with the check mark. The section shows only while the domain uses custom nameservers. A wrong value takes the domain offline: copy the values exactly and ask first. Check: `curl -sL https://rdap.org/domain/DOMAIN` shows `"delegationSigned": true` (up to a day).

**Secure the account and the domain**, dashboard only:

- Two-factor login: Profile > Security > Two-Factor Authentication.
- The domain lock: Domain List > Manage > Sharing & Transfer > Transfer Out > Domain Lock: Lock.
- Auto-renew and Domain Privacy: Domain List > Manage > Domain tab, both on.

Check: the public record (`curl -sL https://rdap.org/domain/DOMAIN`) has `client transfer prohibited` in `status`, and an `expiration` event more than a month away.

**Buy a domain**: `domains_check_availability`, then `domain_purchase_link` for a checkout link the person opens and pays on. It charges nothing by itself.
