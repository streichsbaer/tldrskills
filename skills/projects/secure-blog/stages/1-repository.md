# Stage 1: Repository

The repository holds the posts, the build and the deploy workflow. Anyone who can push to it can change the workflow and read the deploy token, so this stage makes sure only the person can, and that only GitHub's own actions run in it.

`OWNER/NAME` is the account and repository confirmed before you started. Each step is a job in the `github` skill; show it and ask first.

## Steps

1. **Create a repository**, private or public as they chose. Skip it for a repository that already exists.
2. **Lock down a repository**: branches deleted after merging, only GitHub's own actions pinned to commits, a read-only token for workflows, alerts for vulnerable dependencies.
3. **Protect the default branch**, for a public repository only.

## Human steps

- Two-factor login on GitHub, and no collaborators (the `github` skill's account security). If they want co-authors later, that's a different setup: a public repository with branch rules and a deploy environment.

## Done when

`python3 -I scripts/check_blog.py --github OWNER/NAME` (this skill's `scripts/`) shows no FAIL. "Repository secrets: none" is expected until stage 4.
