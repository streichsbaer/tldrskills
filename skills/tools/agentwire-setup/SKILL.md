---
name: agentwire-setup
description: Set up AgentWire so coding agents can list, read and message each other's sessions, and report on them, across Claude Code, Codex, Pi and Antigravity, on this machine or another one over SSH - the command on the PATH and its skill in every agent here. Use when the person wants their agents to see or message other agent sessions and `agentwire` is missing, older than 0.3.1, or not set up for all their agents.
---

# AgentWire setup

[AgentWire](https://github.com/streichsbaer/agentwire) is one Python file with no dependencies, and it comes with its own `agentwire` skill for day-to-day use. This skill sets it up on this machine: the release in a folder, `agentwire` on the PATH, and its skill in every coding agent installed here. Then it hands over.

Each step changes something only after the person's yes. Show what will change first, in plain words.

## Steps

1. **Look first.**
   - Run `command -v agentwire && agentwire --version`.
   - Have the `setup-tools` skill check for `python3` 3.9 or newer, and `git`.
   - If 0.3.1 or newer is already there, skip to step 3 with that clone, so every agent still gets the skill.
2. **Get the release.** Propose a folder (default `~/code/agentwire`). On a yes:

   ```bash
   git clone --branch v0.3.1 https://github.com/streichsbaer/agentwire.git ~/code/agentwire
   ```

3. **Show the plan.** In the clone, run:

   ```bash
   ./agentwire install-skill --dry-run --symlink --link-bin --json
   ```

   From the result, tell the person:
   - each agent found (`detected`) and why (`reasons`);
   - where its skill would go (`results[].target`) and the status:
     - `would_install`: new;
     - `unchanged`: already current;
     - `conflict`: an older copy is there.
   - where the command would go (`bin_link.path`), and whether that folder is on the PATH (`bin_link.on_path`);
   - every line in `warnings`, word for word.

   Leave out an agent they don't want with `--agent`, for example `--agent claude,codex`.
4. **Install.** On a yes, run the same command without `--dry-run`. With `--symlink`, each agent's skill links to the clone, so checking out a newer tag updates them all. If the person wants copies instead, drop `--symlink` only together with an `--agent` list that leaves out `codex` or `agents`: Codex reads both skill folders and would load two copies. If any target showed `conflict`, add `--force` only after the person agrees to replace the older copy.
5. **Put it on the PATH.** If `on_path` was false, propose adding `export PATH="$HOME/.local/bin:$PATH"` (the folder of `bin_link.path`) to the profile of the shell they use (`echo $SHELL`), and add it only on a yes. AgentWire never edits shell files itself. A new terminal picks the line up.
6. **Check it works.**
   - Run `agentwire --version` and `agentwire list --limit 5`.
   - Report how many sessions it found for each agent, and nothing from inside them.
   - Tell the person to restart any agent that was already running, so it loads the new skill.
7. **Hand over.** From here on, follow the `agentwire` skill. Tell the person what sending needs:
   - Codex: the `codex` CLI.
   - Pi: [pi-mesh](https://github.com/streichsbaer/pi-mesh), and only for sessions it manages.
   - Antigravity: the AgentWire Bridge sidecar (`agentwire install-antigravity-sidecar`), when sending from outside Antigravity.
   - Claude Code: reading only.

   Also tell them reports need nothing extra: they can ask any agent for a daily, weekly, monthly or custom report of what they worked on.

## Done when

- `agentwire --version` shows 0.3.1 or newer in a new terminal.
- Every agent the person chose has the `agentwire` skill: a second dry run shows `unchanged` for each.
- `agentwire list` shows this machine's sessions.
- The person knows which agents they can send messages to.

## Updating

To update, fetch and check out a newer tag in the clone: `git -C ~/code/agentwire fetch --tags`, then `git -C ~/code/agentwire checkout <tag>`. The command and the linked skills follow. The [release notes](https://github.com/streichsbaer/agentwire/releases) say what changed.

## Privacy

Session transcripts can hold secrets and private conversations. While setting up, report counts, never content. AgentWire reads transcripts only on the machine that holds them, or through the person's own SSH connection, and sends them nowhere else.
