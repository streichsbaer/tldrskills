# Stage 4: Deploy

From now on GitHub Actions deploys: every merge to `main` builds the site and sends it to the Worker with `scripts/deploy_worker.py`, which uses only Python's standard library. The deploy job is the only one that sees the token, runs only on `main`, and installs nothing.

## Steps

1. **The token**: the `cloudflare` skill's "Make a deploy token", named for the repository. It never goes into the chat. If the person asks you to make it to save time, say why not: a token you create comes back to you in plain text, stays in the conversation and its logs, and anyone who has it can replace the site.
2. **Into GitHub**: the `github` skill's "Set an Actions secret", named `CLOUDFLARE_API_TOKEN`.
3. **Check both, never the value**: the secret by name, and the token's permission and end date as the `cloudflare` skill describes. You give the end date back to the person at the end.
4. **Merge** the pull request from stage 2, on their yes, and follow the run once it shows up (a few seconds after the merge):

   ```bash
   gh pr merge setup --squash --delete-branch
   gh run watch "$(gh run list --branch main --limit 1 --json databaseId -q '.[0].databaseId')" --exit-status
   ```

   For a site being moved, this merge is part of the cut-over in [EXISTING.md](../EXISTING.md): run it from there, not on its own.

## Done when

- The run on `main` passed, with the deploy job included.
- `https://DOMAIN/` shows the blog with its posts listed, and a post opens at `https://DOMAIN/posts/SLUG/`.

For a site being moved: the secret and the token are checked; the merge and these two checks come in the cut-over.
