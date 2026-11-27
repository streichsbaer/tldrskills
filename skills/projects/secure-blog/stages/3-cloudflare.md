# Stage 3: Cloudflare

Cloudflare answers for the domain and runs the Worker that serves the blog's files. The Workers free plan serves static files at no cost.

Each step is a job in the `cloudflare` skill, done through its MCP server, Wrangler or dashboard steps, whichever was agreed before you started.

## Steps

1. **The domain on Cloudflare.** Already there if it was bought at Cloudflare; otherwise the `cloudflare` skill's "Add a domain", with the nameserver switch done through the registrar's skill.
2. **The account ID** into `wrangler.jsonc`. It isn't a secret: from the MCP server, or the person reads it from Workers & Pages in the dashboard.
3. **Create a Worker** named as `name` in `wrangler.jsonc`. With the MCP server or the dashboard it starts as a placeholder; the first deploy in stage 4 replaces it with the blog. With Wrangler, `make build` first: its `deploy` uploads `site/` and does steps 4 and 5 from `wrangler.jsonc` at once. For a site being moved, empty `routes` in `wrangler.jsonc` before that `deploy`, so the domain stays where it is until the cut-over.
4. **Attach a domain**: the address chosen before you started. For a site being moved, skip this here: it happens in the cut-over ([EXISTING.md](../EXISTING.md)).
5. **Turn off `workers.dev` and Preview URLs.**
6. **Redirect one name to another**: the other name (`www`, or the bare domain if the address is `www`) to the address, keeping the path and query. For a site being moved, this too waits for the cut-over.
7. **Turn off Web Analytics**, so Cloudflare adds no script to the pages.

## Done when

- `curl -sI https://DOMAIN/` answers 200 from Cloudflare: the blog (Wrangler) or the placeholder.
- `curl -sI https://OTHER-NAME/some/path` answers 301 to the same path on the address.
- `curl -s https://DOMAIN/ | grep -c cloudflareinsights` prints `0`.
- With Wrangler: the person has run `logout`.

For a site being moved, only the Worker exists so far, with `workers.dev` and Preview URLs off; the two address checks come in the cut-over.
