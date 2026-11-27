# An existing site

Two cases. Find out which one this is.

## Securing a site that already runs this way

A static site already served by a Cloudflare Worker from a GitHub repository. GitHub Pages counts as another host: see the next case. Check first, then do only the stages that fix what fails:

1. Run stage 6's check against the domain and the repository.
2. Map each FAIL to its stage:
   - `github` lines: stage 1's settings.
   - `repo` lines: compare the workflow, `requirements.txt` and `scripts/` with `starter/`, and bring over what's missing.
   - `site` header lines: `starter/docs/_headers`, plus `starter/overrides/` and `starter/docs/assets/javascripts/` if the theme writes inline scripts.
   - `dns` and `domain` lines, and HSTS: stage 5.
3. Run the check again.

## Moving a site from another host

Take stock before changing anything. Nothing at the old host changes until the cut-over.

1. **The posts and their addresses.** Get the list of pages from the old site's `sitemap.xml`, or its source. With their own generator ([OWN-GENERATOR.md](OWN-GENERATOR.md)), the posts stay as they are; skip to step 3. With the starter, each post becomes a Markdown file in `docs/posts/`, with a `date` and a `slug` in its front matter, images beside it or in `docs/assets/images/`.
2. **Keep the old addresses.** Set the blog's `post_url_format` to match them where it can (`"{slug}"` for posts at `/<slug>/`), so links and search results keep working without a hop. Only addresses that can't stay go into `docs/_redirects`, one per line: `/old/address/ /new/address/ 301`.
3. **DNS records.** Write down every record at the current DNS provider; when that's the registrar, its skill (such as `namecheap`) reads them. The mail records (MX, SPF, DKIM, DMARC) must come along unchanged in stage 3. Mark the ones the move replaces:
   - a record pointing at the old host, such as a CNAME to `USER.github.io`. It goes in the cut-over, together with the old host's site: a record left pointing at a host that no longer serves the site can be claimed by someone else there.
   - placeholder A records and redirects from the old setup. On Cloudflare, redirects can be Redirect Rules or the older Page Rules; look in both.
4. **Content from other sites**: analytics, comments, embedded videos, fonts. The starter's security headers block them. Follow [OUTSIDE-CONTENT.md](OUTSIDE-CONTENT.md).
5. **What else uses the domain**: verification records (Google, OpenAI and the like), subdomains pointing elsewhere (an API, a shop), and pages other services link to, such as a privacy policy. These stay exactly as they are.

Then run the stages from 1, with the cut-over below in place of stage 4's merge. Changes to the usual stages:

- **Stage 1**: an existing repository keeps its history. Do the blog's changes on a branch, and merge only in the cut-over. The deploy runs from `main`: if the default branch has another name (`master`, `gh-pages`), rename it in the cut-over, before the merge (`gh api -X POST repos/OWNER/NAME/branches/OLD/rename -f new_name=main`). If the old site builds with GitHub Actions (its own workflow, or Pages), the actions limits can stop that build: apply them in the cut-over, right after the old host is off.
- **Stage 3**: if the domain is already on Cloudflare, skip adding it. Create the Worker, but leave the domain and the redirect to the cut-over.
- **Stage 4**: the token as usual; the merge happens in the cut-over.
- **Stage 6**: also open a few old addresses and check that they arrive at the right posts.

## The cut-over

The moment the site moves. Put it to the person as one plan with every step below, and start only on their yes. Each step's check passes before the next starts.

1. **Turn off the old host.** For GitHub Pages, first, so the merge doesn't publish there too: the `github` skill's "Turn off GitHub Pages". From here until step 3, the site may not answer: keep the steps together. Then whatever stage 1 held back: the default branch renamed to `main`, and the actions limits.
2. **Merge and deploy**: stage 4's merge and run watch. Check: the run passed, deploy included.
3. **Move the address to the Worker.** Delete the old records and redirects marked in the stock-take (step 3 above) for the address, then attach the domain (the `cloudflare` skill). Check: `curl -sI https://DOMAIN/` answers 200 with the blog.
4. **Redirect the other name**: delete its old record, then the `cloudflare` skill's redirect. Check: `https://OTHER-NAME/some/path` answers 301 to the same path on the address.
5. **Check the move**: the old addresses, the pages other services link to, and anything from other sites the person kept, in a browser.
6. **Make the repository private**, if they chose that and it was public: the `github` skill's "Make a repository private". Only now, after Pages is off.

Then stage 5 as usual.
