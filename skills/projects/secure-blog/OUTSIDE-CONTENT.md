# Content from other sites

The starter's security headers let pages load only from the blog's own domain. Analytics, embedded videos, comments, web fonts and widgets all come from other sites, so each one needs the headers widened for it. That's the person's decision, one service at a time, made knowing what it costs.

## Steps

1. **Find every one.** For a site being moved: its pages' `<script>`, `<iframe>`, `<img>` and `<link rel="stylesheet">` from other hosts, and any analytics ID in its config. For a new blog: what the person asks to add.
2. **Ask about each one, in a single list.** Per service: what it does for them, what it costs, and the choice: keep it, replace it with a plain link, or drop it.
   - A **script** (analytics, chat widgets, comments) runs with the same power as the blog's own code, on every page it's on. If that service is hacked or changes its script, it can change the blog's pages.
   - An **embed** (`<iframe>`: videos, maps) runs boxed in its own frame. It sees visits to the page it's on, and can't touch the page.
   - Analytics usually sets cookies. In some countries that needs a consent banner: say so, and leave that decision to the person.
3. **For each kept service**, add the hosts it needs to `docs/_headers`, only to the directives it needs, with a comment naming the service. Add the same hosts to `outside-hosts.txt` in the repository root, one per line, with the service as a `#` comment. The check in stage 6 fails on any host from another site that isn't in that file.
4. **Inline snippets become files.** Services hand out `<script>` snippets to paste into pages. Put the code in `docs/assets/javascripts/` and load it with `<script src=...>`. The build fails on inline scripts.

Done when: every service found has the person's answer, and `check_blog.py` lists each kept host as agreed and finds no others.

## Common services

| Service | Kind | `docs/_headers` additions | `outside-hosts.txt` |
|---|---|---|---|
| Google Analytics 4 | script | `script-src https://www.googletagmanager.com`; `connect-src https://*.google-analytics.com https://*.analytics.google.com https://*.googletagmanager.com`; `img-src https://*.google-analytics.com https://*.googletagmanager.com` | the same five |
| Loom | embed | `frame-src https://www.loom.com` | `www.loom.com` |
| YouTube | embed | `frame-src https://www.youtube-nocookie.com` (use this host in the embed: no cookies until play) | `www.youtube-nocookie.com` |
| Vimeo | embed | `frame-src https://player.vimeo.com` | `player.vimeo.com` |

Google Analytics in Zensical: set `extra.analytics` (`provider: google`, `property: G-...`) in `mkdocs.yml`. The starter already loads the theme's analytics code from a file (`overrides/partials/integrations/analytics.html`, `docs/assets/javascripts/analytics.js`).

For anything not in the table, take the hosts from the service's own documentation on Content Security Policy, and check them in the browser's console: blocked requests are reported there.
