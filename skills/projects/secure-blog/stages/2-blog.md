# Stage 2: Blog

The starter in this skill's `starter/` folder is a working blog: Zensical with its stock theme, one sample post, security headers, a pinned build, and a workflow that builds every pull request and deploys `main`. Copy it whole; each file is commented where it matters.

## Steps

1. Copy the starter into the repository, hidden files included:

   ```bash
   cp -R STARTER/. REPO/
   ```

2. Replace every value marked `CHANGE`:
   - `mkdocs.yml`: `site_name`, `site_author`, `site_description`, and `site_url` (`https://` + the domain + `/`).
   - `wrangler.jsonc`: `name` (the repository name is a good Worker name) and the `routes` pattern (the address chosen before you started). `account_id` waits for stage 3.

3. Ask whether to keep the sample post (`docs/posts/hello-world.md`) as a template or replace it with a first post of their own.

4. Build and preview:

   ```bash
   make install
   make build
   make preview
   ```

   `make build` must finish with no warnings: it's strict, and the same build runs in GitHub Actions.

5. Check the built pages against the security headers. Serve `site/` as it is (the preview server adds a script of its own), then run this skill's check on it:

   ```bash
   python3 -m http.server --bind 127.0.0.1 --directory site 8001
   python3 -I scripts/check_blog.py --domain DOMAIN --repo REPO --preview http://127.0.0.1:8001
   ```

   It reads the Content-Security-Policy from `docs/_headers`, visits every page, and fails on inline scripts and on hosts from other sites not in `outside-hosts.txt`.

6. Commit and open a pull request. Push only after the person says so. The first commit on `main` is empty, so the deploy job doesn't run before stage 4 gives it a token; the blog itself arrives through a pull request, the same way every post will:

   ```bash
   git commit --allow-empty -m "Start the blog"
   git push -u origin main
   git switch -c setup
   git add -A
   git commit -m "Add the blog"
   git push -u origin setup
   gh pr create --fill
   ```

## Human steps

- Open http://127.0.0.1:8000 while `make preview` runs, and look around: the home page, the post, the light/dark switch, the search.

## Done when

- `make build` finished with no warnings, and the `site` lines of the check show no FAIL.
- The person has seen the preview.
- `gh pr checks --watch` shows the build passing and the deploy job skipped.
