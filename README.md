# tldrskills

Skills for coding agents, free to use. Browse them, and copy the prompt for each, at [tldrskills.com](https://tldrskills.com/).

## The skills

**Projects**: build something end to end.

| Skill | What it does |
|---|---|
| [secure-blog](skills/projects/secure-blog/SKILL.md) | A blog that costs nothing to run and gives attackers little to work with: GitHub, Zensical (or your own static site generator) and a Cloudflare Worker. New blogs, moves from another host, and checks of an existing one. |

**Providers**: how to connect to a service, sign in, and do its jobs. Project skills hand work to them.

| Skill | Roles |
|---|---|
| [github](skills/providers/github/SKILL.md) | code hosting, GitHub Actions |
| [cloudflare](skills/providers/cloudflare/SKILL.md) | DNS, hosting (Workers), registrar |
| [namecheap](skills/providers/namecheap/SKILL.md) | registrar, DNS |

**Shared**: used by the others.

| Skill | What it does |
|---|---|
| [setup-tools](skills/shared/setup-tools/SKILL.md) | Looks at which command-line tools are installed and how, and proposes the simplest way to add the missing ones. |

**Agent tools**: for people who run several coding agents. Each sets up a tool that has its own repository and its own skill: the tool on your PATH, and its skill in every coding agent on the machine, each step on your yes.

| Skill | What it does |
|---|---|
| [agentwire-setup](skills/tools/agentwire-setup/SKILL.md) | Sets up [AgentWire](https://github.com/streichsbaer/agentwire), so your agents can list, read and message each other's sessions, and write you daily, weekly or custom reports of what you worked on, across Claude Code, Codex, Pi and Antigravity, on this machine or another one over SSH. |

Skills call each other by name: `secure-blog` uses `setup-tools`, `github` and `cloudflare`, and the provider skill for the domain's registrar if there is one. Install them together.

## Use it without installing

Point your coding agent at this folder, from the folder you want to work in:

> Read README.md in /path/to/tldrskills and use its skills to set up a secure blog for example.com.

**For agents reading this:** each skill is a folder with a `SKILL.md`, under `skills/projects/`, `skills/providers/`, `skills/shared/` or `skills/tools/`. When a skill names another skill, such as the `github` skill, read `skills/*/github/SKILL.md` in this folder and follow it there. Paths inside a skill, such as `scripts/` or `stages/`, are relative to that skill's folder. Start with the project skill that fits the request.

## Install

An installer that sets these up for your coding agent, connects the MCP servers they use, and keeps them updated, is on the way. Until then, clone the repository and link each skill into your agent's skills folder:

```bash
git clone https://github.com/streichsbaer/tldrskills.git
```

Claude Code:

```bash
ln -s "$PWD/tldrskills/skills/"*/* ~/.claude/skills/
```

Codex (the ChatGPT desktop app, CLI and IDE extension):

```bash
mkdir -p ~/.agents/skills && ln -s "$PWD/tldrskills/skills/"*/* ~/.agents/skills/
```

`git pull` in the clone updates them. [CHANGELOG.md](CHANGELOG.md) says what changed. The skills connect the MCP servers they need when you first use them, and ask before changing your agent's settings.

Then ask your agent for what you want, for example "set up a secure blog for example.com".

[TESTING.md](TESTING.md) lists which paths have run, and when.

## License

[MIT](LICENSE). Ideas for new skills are welcome as [issues](https://github.com/streichsbaer/tldrskills/issues).
