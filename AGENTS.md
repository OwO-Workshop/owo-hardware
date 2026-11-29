# UWU-terminal

## Agent skills

### Issue tracker

GitHub Issues via `gh` CLI (`constdecimalserrno/uwu-terminal`). See `docs/agents/issue-tracker.md`.

### Triage labels

Default five-role vocabulary (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`). See `docs/agents/triage-labels.md`.

### Domain docs

Single-context (`GLOSSARY.md` + `docs/adr/` at repo root). See `docs/agents/domain.md`.

## Subagent execution policy

- **Charter (main chat):** Strictly for planning, design decisions, creating/updating tickets, and orchestrating subagents — never do implementation, prototyping, or research directly.
- **Unit of work:** Every unit of work must be executed by a subagent.
- **Prototypes:** Each prototype must have its own dedicated subagent (`1 prototype = 1 subagent`).
- **Research:** Each research topic or question must have its own dedicated subagent (`1 research track = 1 subagent`).
