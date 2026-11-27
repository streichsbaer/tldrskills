# Testing

A step goes into a skill once it has run for real. This file lists each path, when it last ran, and where. When a check finds a step that no longer matches the provider, fix the skill and the date here together.

## Fresh-machine check

Every few months, and after a provider changes something the skills use:

1. A clean machine or VM (a macOS VM, or a Linux one), with only the coding agent installed.
2. Install the skills as the README says.
3. Give the agent a plain request, without naming a skill: "set up a secure blog for SPARE-DOMAIN", or "move SITE off its current host".
4. Note where it stalls, asks something it shouldn't, or follows a step that no longer matches the screen or API.
5. Update the skill and the table below.

## Paths

| Skill | Path | Last ran | Where | Result |
|---|---|---|---|---|
| setup-tools | looking at what's installed, proposing an install | not yet | | |
| setup-tools | checks for git, gh, python3, make | 2026-11-24 | Claude Code, macOS | passed (all present) |
| setup-tools | connecting an MCP server in Claude Code (`claude mcp add`) | not yet | | |
| setup-tools | connecting an MCP server in the ChatGPT desktop app (Codex) | 2026-11-26 | Codex, macOS | passed, after the sign-in permissions were spelled out |
| setup-tools | connecting an MCP server in the Claude app | not yet | | |
| README | pointing an agent at the folder without installing | not yet | | |
| README | linking into `~/.agents/skills` for Codex | not yet | | |
| github | connect: `gh auth status` | 2026-11-24 | Claude Code, macOS | passed |
| github | create a repository | 2026-11-26 | Codex, macOS | passed |
| github | lock down a repository | 2026-11-24 | Claude Code, macOS, existing public repository | passed |
| github | protect the default branch (public) | not yet | | |
| secure-blog | renaming the default branch to `main` in a move, `gh run watch` with the run ID | not yet | | |
| github | set an Actions secret with `pbpaste` | 2026-11-24 | macOS | passed |
| github | turn off Pages, make private | 2026-11-24 | Claude Code | passed |
| cloudflare | connect: MCP server via Cloudflare's Claude Code plugin | 2026-11-24 | Claude Code, macOS | passed |
| cloudflare | Workers jobs through the MCP server | 2026-11-24 | Claude Code | passed |
| cloudflare | Workers jobs through Wrangler | not yet | | |
| cloudflare | Workers jobs through the dashboard | not yet | | |
| cloudflare | deploy token from the pre-filled link | 2026-11-26 | Codex, macOS | passed: the first deploy worked. The MCP sign-in couldn't read the token back, so the skill now asks the person to read its summary; that step hasn't run yet |
| cloudflare | zone jobs through the MCP server: records, redirect, settings, DNSSEC, CAA | 2026-11-24 | Claude Code | passed |
| cloudflare | add a domain (nameservers) | 2026-11-26 | Codex, macOS | passed |
| cloudflare | zone jobs through the dashboard | not yet | | |
| cloudflare | the `cf` CLI | not covered | | |
| namecheap | read records, switch nameservers (MCP) | 2026-11-26 | Codex, macOS | passed |
| namecheap | buy a domain (MCP) | not yet | | |
| namecheap | DS record (dashboard) | 2026-11-26 | Codex, through the browser | passed (the MCP server has no DNSSEC tool) |
| namecheap | lock, auto-renew, privacy, two-factor (dashboard) | not yet | | lock seen on in the public record |
| secure-blog | a move from GitHub Pages, stages 1-6 and the cut-over | 2026-11-24 | fresh Claude Code session, macOS | passed: 32 pass, 0 fail |
| secure-blog | a new blog on a new repository, stages 1-6 | 2026-11-26 | Codex, macOS | passed: 32 pass, 0 fail, 1 skip (two-factor, checked by hand) |
| secure-blog | their own static site generator (OWN-GENERATOR.md) | not yet | | |
| secure-blog | securing an existing setup | 2026-11-23 | thoughtson.ai | passed |
| secure-blog | check_blog.py on a public repository (branch rules line) | not yet | | |
