---
name: setup-tools
description: Check which command-line tools and MCP servers a task needs are already there, propose the simplest way to add what's missing for this machine and this coding agent, and change nothing without the person's yes. Use when another skill lists tools or MCP servers it needs, or before running git, python3, make, uv or node on someone's machine for the first time.
---

# Setup tools

The calling skill names the tools and MCP servers it needs. Check only those. Installing software and changing the agent's settings are the person's call: look first, propose, and change things only on their yes.

## Steps

1. **Find the system**: `uname -s`. On Windows, work inside WSL; without it, the person installs it first (`wsl --install` in an administrator PowerShell, then a restart).
2. **Look at what's there.** For each tool: `command -v TOOL` and its version. Also look for the installers they already use: `brew --version`, `mise --version`, `asdf --version`. Where a tool lives says how they install things:

   | Path contains | Installed with |
   |---|---|
   | `/opt/homebrew`, `/usr/local/Cellar`, `/home/linuxbrew` | Homebrew |
   | `mise` | mise |
   | `.asdf` | asdf |
   | `.nvm`, `.pyenv` | nvm, pyenv |
   | `/usr/bin` | the system |

3. **Report in one short list**: each tool found (version, how it's installed), missing, or too old.
4. **Propose one way for what's missing**, then wait for a yes or their own way:
   - They already manage this kind of tool with mise or asdf: use it, for example `mise use -g node@22`.
   - Otherwise the system's package manager, installed for the whole machine: Homebrew on macOS, apt on Debian and Ubuntu.
   - For someone new to this, keep it to one command per tool and a few words on what the tool is for. If they'll want different versions per project later, mention mise once; don't push it.

   Install commands change. When you can browse, check the tool's own install page before proposing; when you can't, use the table and say so.
5. **Check again.**

Done when: every tool asked for passes its check. Report the versions in one short list.

## Tools

| Tool | For | Check | Passes when | Homebrew (macOS) | apt (Debian, Ubuntu) | mise |
|---|---|---|---|---|---|---|
| git | keeping versions of files | `git --version` | any version | `xcode-select --install` | `sudo apt install git` | (use the system's) |
| python3 | running Python scripts | `python3 --version` | 3.10 or newer | `brew install python` | `sudo apt install python3 python3-venv` | `mise use -g python@3.13` |
| make | short names for longer commands | `make --version` | any version | `xcode-select --install` | `sudo apt install make` | (use the system's) |
| uv | installing Python packages | `uv --version` | any version | `brew install uv` | see docs.astral.sh/uv | `mise use -g uv` |
| node | running JavaScript tools | `node --version` | the version the calling skill names | `brew install node` | see nodejs.org/en/download | `mise use -g node@22` |

On macOS without Homebrew: Homebrew from brew.sh, or each tool's own installer from its website. Ask which they'd rather have.

Tools that belong to a service (`gh` for GitHub, Wrangler for Cloudflare) are in that service's skill, with how to sign in.

## MCP servers

A provider skill gives the server's name, its address, and what to grant when signing in. Connect them before any other work: some agents only see a new server in a new session, and a restart in the middle loses the work in progress.

1. **Check first**: if a read-only tool of that server answers, it's connected. Stop there.
2. **Find the agent you're running in**, and add the server its way. Adding it changes the agent's settings: show how, and ask.

   | Agent | Add a remote server | Sign in |
   |---|---|---|
   | Claude Code | `claude mcp add --transport http --scope user NAME URL` | `/mcp`, then the server |
   | The Claude app | Settings > Connectors > Add custom connector, with the URL | the connector's Connect button |
   | Codex: the ChatGPT desktop app, CLI and IDE extension (they share `~/.codex/config.toml`) | the app: Settings > MCP servers > Add server, a name, Streamable HTTP, the URL, Save, Restart. The CLI: `codex mcp add NAME --url URL` | the app: Authenticate next to the server. The CLI: `codex mcp login NAME` |
   | Any other | look up its docs for adding a remote MCP server | as its docs say |

   Agents change how they do this. When you can browse, check the agent's current docs first; when you can't, use the table, say so, and check each screen with the person.
3. **The person signs in** at the provider, in the browser, and grants what the provider skill names. You never see a password or token.
4. **Check again** with the read-only tool. If it still doesn't answer, the agent may need a new session or thread: say so, and pick up from here there. If connecting doesn't work out, the provider skill's other ways (a command-line tool or dashboard steps) do the same jobs.
