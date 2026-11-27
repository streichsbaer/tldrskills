# Their own static site generator

Not tried in a real run yet. Tell the person so before starting, and check each step's result yourself.

Everything except stage 2 stays as it is. The build is theirs; the hosting, headers, deploy and checks are the starter's. In place of stage 2:

1. **Bring over the starter's hosting parts**, nothing else: `.github/workflows/deploy-blog.yaml`, `.github/dependabot.yml`, `scripts/deploy_worker.py`, `scripts/test_deploy_worker.py`, `wrangler.jsonc`, and `docs/_headers`.
2. **Put `_headers` where the generator copies files to the site's root unchanged**: `static/` in Hugo, `public/` in Astro and Eleventy's passthrough copy, the project root in Jekyll (listed under `include` in `_config.yml`, since Jekyll skips names starting with `_`). After a build it must sit at the top of the output folder.
3. **Pin the build.** The generator and everything it installs at exact versions, with a lock file: `package-lock.json` installed with `npm ci --ignore-scripts`; `Gemfile.lock`; Hugo as a fixed release checked against its published checksum. Look up the generator's current install docs.
4. **Change the workflow's build job only**: replace the Python and Zensical steps with the pinned install and build, actions pinned to commits as the rest are. Keep the inline-script check, pointed at the output folder. Upload the output folder as the artifact named `site`, so the deploy job, which downloads it to `site/`, stays unchanged.
5. **Build, and check the result** the way stage 2 does: serve the output folder and run `check_blog.py --preview`. Expect inline scripts from the theme: move each into a file under the generator's static folder, as the starter's `overrides/` does for Zensical. Content from other sites goes through [OUTSIDE-CONTENT.md](OUTSIDE-CONTENT.md).
6. **Commit and open the pull request** as stage 2 does.

Done when: the pinned build passes locally and on the pull request, the check shows no FAIL on the pages, and the person has seen the preview.
