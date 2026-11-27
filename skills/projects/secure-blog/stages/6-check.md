# Stage 6: Check

One read-only script checks everything the earlier stages set up: the domain's DNS, the live pages and their headers, the repository's workflows and pins, and its settings on GitHub.

## Steps

1. Run it from this skill's folder:

   ```bash
   python3 -I scripts/check_blog.py --domain DOMAIN --repo REPO
   ```

   It reads the GitHub repository from REPO's remote, and uses the person's `gh` login for the settings. Without a login those lines are SKIP. It visits every page it can reach from the home page, and fails on any host from another site that isn't in REPO's `outside-hosts.txt` (see [OUTSIDE-CONTENT.md](../OUTSIDE-CONTENT.md)).

2. For each FAIL, say in a sentence what it leaves open and fix it: yourself if it's in the repository, with human steps if it's a setting.
3. For each WARN and SKIP, say what it means; the person decides whether to fix or accept it.
4. Run it again after any fix.

## Done when

No FAIL left, and the person has heard and decided on every WARN and SKIP. Keep the final output: it's the report you give them at the end.

The person can run the same command any time later, for example after changing the theme or adding a script to the site.
