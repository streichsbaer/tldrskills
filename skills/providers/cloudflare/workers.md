# Cloudflare: Workers

`{account_id}` is from `GET /accounts`. The Worker's name is the calling skill's.

## Create a Worker

1. Check the name is free: `GET /accounts/{account_id}/workers/scripts` lists the Workers already there. Leave those alone.
2. Create it with a placeholder until the real code arrives:
   - **MCP**: `PUT /accounts/{account_id}/workers/scripts/{name}` with a one-line module that answers "Coming soon".
   - **Wrangler**: `deploy` in a folder with a `wrangler.jsonc`. It creates the Worker with the real files at once.
   - **Dashboard**: Workers & Pages > Create > Worker > start from Hello World. Name it exactly. Deploy.

## Attach a domain

The Worker answers on the domain, and Cloudflare makes its certificate. A DNS record already on that name has to go first: deleting it is the moment traffic moves, so ask.

- **MCP**: `PUT /accounts/{account_id}/workers/domains` with the hostname, the Worker's name and the zone ID.
- **Wrangler**: a `routes` entry `{ "pattern": "DOMAIN", "custom_domain": true }` in `wrangler.jsonc`, then `deploy`.
- **Dashboard**: the Worker > Settings > Domains & Routes > Add > Custom domain.

Check: `curl -sI https://DOMAIN/` answers from the Worker.

## Turn off workers.dev and Preview URLs

So the Worker answers only on its own domain.

- **MCP**: `POST /accounts/{account_id}/workers/scripts/{name}/subdomain` with both off.
- **Wrangler**: `"workers_dev": false` and `"preview_urls": false` in `wrangler.jsonc`, then `deploy`.
- **Dashboard**: the Worker > Settings > Domains & Routes, both toggles off.

## Make a deploy token

Human steps. The token goes from the dashboard into the place that uses it (for GitHub Actions, the `github` skill's "Set an Actions secret"), never into the chat.

1. My Profile > API Tokens > Create Token > Create Custom Token. This link opens the form with the name and permission filled in (put in the name and account ID):
   `https://dash.cloudflare.com/profile/api-tokens?permissionGroupKeys=%5B%7B%22key%22%3A%22workers_scripts%22%2C%22type%22%3A%22edit%22%7D%5D&name=NAME%20deploy&accountId=ACCOUNT_ID`
2. Permissions: Account, Workers Scripts, Edit. Nothing else.
3. Account Resources: Include, their account.
4. Client IP Address Filtering: empty when GitHub's machines use it, since their addresses change.
5. TTL: today to one year from today. A calendar reminder a week before the end.
6. Continue to summary: only Workers Scripts, Edit, on their one account. Create Token, then the copy button.

Check, never the value: ask the person to read the token's summary back to you (only Workers Scripts, Edit, on their one account, and the end date), since the MCP sign-in can't read tokens. The first deploy in GitHub Actions shows that it works.
