# Instructions for Claude

## Skills and plugins always go in this repo

Cloud sessions run in a temporary container, so anything installed only on
the machine (user/global scope) is lost when the session ends.

- **Skills:** install at project scope so they land in `.claude/skills/`
  (e.g. `npx skills add <repo> --skill <name> -a claude-code -y`, without
  `-g`). Review the skill's files and scan it with
  `skillspector scan <skill-dir> --no-llm` (check flagged findings in
  context; many are false positives), then commit them together with
  `skills-lock.json` and push.
- **Plugins:** add the plugin's marketplace to `extraKnownMarketplaces` and
  the plugin to `enabledPlugins` in `.claude/settings.json`, then commit and
  push.
- **Tools that must be installed or started each session** (e.g. OmniRoute,
  the claude-mem worker) go in `.claude/hooks/session-start.sh`.

## Load skills and plugins only on request

New chats load only general tools: the caveman/token skills, graphify, claude-mem and OmniRoute.
Every other skill waits in `.claude/skill-library/`; every other plugin is set to `false` in
`.claude/settings.json` `enabledPlugins`. When the user asks for one, load it:
`scripts/skill load <name>` (skills, works in the same session) or flip the plugin to `true`
(plugins, needs a restart). Commit only if the user wants it on by default. New skills installed
with `npx skills add` go to the library unless they are general.

## Replies

Keep replies to the user short and simple: plain words, a few lines, no long reports.
Reply in ultracave mode by default, every session, from the first reply: follow
`.claude/skills/ultracave/SKILL.md` (caveman at maximum compression). Stays on until the user
says "stop caveman" or "normal mode".

## Use the cheapest model that can do the job

Main thread (Opus): planning, judgment, creative writing, hard debugging, talking to the user.
Delegate the rest to the helpers in `.claude/agents`: `cavecrew-investigator` (Haiku, find/read),
`runner` (Haiku, run builds/renders/checks), `copywriter` (Haiku, titles/descriptions/captions),
`cavecrew-builder` (Sonnet, known 1-2 file edits), `cavecrew-reviewer` (Sonnet, diff review).
Other subagents default to Sonnet. On the server, `free-llm` sends plain text jobs to free models
(see `~/.claude/CLAUDE.md` there); never send secrets or private data to it.
On the server, OmniRoute (http://127.0.0.1:20128) stays on, and every plain-text job that needs no
tools and no private data goes to `free-llm`: summaries, rewrites, titles/descriptions/captions,
translations, brainstorm lists, first-draft scripts, classification, log digests. If it is down,
use the Haiku helpers.

## Video and short scripts

Every time a video or short script is asked for:
1. Ask the user if they want to give images or videos for inspiration, before sending the script prompt.
2. Send this prompt, blanks filled: "write a script for a '<short or video>' about '<video idea>',
   pick a style from the various skills installed and then, based on the chosen style, describe the
   scenes as if I was the vfx artist that had to make the short and you were the writer trying to
   really get me to create exactly what you imagined, so animations, details explained the fullest
   to the tiniest detail in every scene, lighting, camera angle, sfx. And make sure the script
   follows the marketing rules and skills so that we can make it viral"
3. Make a test render.
4. A supervisor agent compares the test render with the user's images/videos (watch frames, not
   just the transcript) and scores closeness out of 10. No inspiration given: score against the script.
5. Above 8/10: approve and run the real render. Otherwise fix from the supervisor notes and test again.

## Don't re-read history

When checking another session or a log, read only the newest reply or the lines needed
(`list_events` with `kinds` and a small `limit`; `tail`, not `cat`), unless the user asks for the
full history. Don't poll sessions on a loop. Start a fresh chat or `/compact` when the topic changes.

## graphify

This project has a knowledge graph at graphify-out/ with god nodes, community structure, and cross-file relationships.

Rules:
- When graphify-out/graph.json exists, run `graphify query "<question>"` before your first grep, search or source-file read for a codebase question, and put this rule in every subagent prompt that explores code. Read raw files only for lines the graph or an earlier read already located. Use `graphify path "<A>" "<B>"` for relationships and `graphify explain "<concept>"` for focused concepts. These return a scoped subgraph, usually much smaller than GRAPH_REPORT.md or raw grep output.
- If graphify-out/wiki/index.md exists, use it for broad navigation instead of raw source browsing.
- Read graphify-out/GRAPH_REPORT.md only for broad architecture review or when query/path/explain do not surface enough context.
- After modifying code, run `graphify update .` to keep the graph current (AST-only, no API cost).
- A committed graphify-out/graph.json is rewritten whole on every build, so a large diff to it in a pull request is expected. Do not flag it as churn or suggest skipping the graph rebuild or its hooks.

## Where to push

All changes go to the `claude/neesmo-product` branch (the owner's standing rule). If a session works on
another branch, merge or fast-forward its work into `claude/neesmo-product` and push there too.
