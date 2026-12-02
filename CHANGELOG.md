# Changelog

What changed in the skills, newest first. Each entry names the skills it touches, so you can tell whether an update matters to you.

## 2026-12-02

- **agentwire-setup**: new, in a new Agent tools group. Sets up AgentWire 0.3.1: the release, `agentwire` on the PATH and its skill in every coding agent on the machine, each on your yes. Then hands over to AgentWire's own skill.
- **secure-blog**: the starter stops with a clear message when Python is older than 3.12. `check_blog.py` reaches the site at the addresses public DNS gives, and warns when this machine's DNS lags behind. Stage 5 sends Namecheap's DS record straight to the dashboard step.

## 2026-11-27

First public version.

- **secure-blog**: a new blog, a move from another host (with the cut-over as one approved plan), or securing an existing setup. Choice of the Zensical starter or your own static site generator (untried).
- **setup-tools**: looks at what's installed and how before proposing anything.
- **github**, **cloudflare**, **namecheap**: provider skills, each with its roles, how to connect and sign in, and its jobs. Cloudflare and Namecheap list the exact sign-in permissions to grant, what each is for, and the risk.
- **secure-blog**, **cloudflare**: turn off Cloudflare Web Analytics, which otherwise adds a script to every page.
