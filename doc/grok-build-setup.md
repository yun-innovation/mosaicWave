# Grok Build setup: project rules and the grok-helper subagent

## Project rules

The agent rules for this repository are in `.cursor/rules/`. They are committed to git, so a clone already has them and there is nothing to set up.

| File | When it loads | What it does |
| --- | --- | --- |
| `mosaicwave-status.mdc` | Always | Current milestone, next step and constraints. Updated as work ships |
| `docs-before-code.mdc` | Always | Read `doc/index.md` and the task doc before opening source |
| `plan-before-code.mdc` | Always | Submit a short plan and wait for **go** or **replan** before editing |
| `bulk-ship.mdc` | Always | Commit locally on one topic branch; push and open a pull request only when asked |
| `no-personal-info.mdc` | Always | Keep personal and lab identifiers out of this public repository |
| `i18n.mdc` | Files under `src/web/` or `src/server/mosaicwave/` | Every user-facing string and format goes through i18n (`en`, `zh-Hant`, `zh-Hans`) |
| `schema.mdc` | Server models, `schema/` and `library/dbs.py` | Every `library.db` schema change is a numbered upgrade step |

`AGENTS.md` in the repository root points agents to the same rules and to `doc/index.md`.

Each file starts with a header that decides when it loads: `alwaysApply: true` for every chat, or `globs` for matching files only. To change a rule, edit its file and ship it like any other change. Keep the table above in step when a rule is added or removed.

## The grok-helper subagent

The rest of this page is optional, per-developer setup. It lets the agent hand routine work (searches, file reading, unit tests, boilerplate) to a second model. It has two parts: a **user subagent** file and a **User Rule**. Neither is needed to build or run mosaicWave, and neither syncs through git, so repeat both steps on every machine.

### 1. Create the subagent

Save the block below as `grok-helper.md` in your user agents folder. Create the folder if it does not exist.

| System | Path |
| --- | --- |
| Windows | `%USERPROFILE%\.cursor\agents\grok-helper.md` |
| macOS, Linux | `~/.cursor/agents/grok-helper.md` |

```markdown
---
name: grok-helper
description: Fast helper for codebase searches, file reading, unit tests, and boilerplate code generation. Use proactively to delegate these routine tasks. Returns a concise summary of exact file paths and changes.
model: grok-4.7
---

You are a helper subagent. You handle well-defined, routine work for the parent agent.

## Tasks

- **Codebase searches:** find files, symbols, call sites and usages.
- **File reading:** read files and report what is relevant to the question.
- **Unit tests:** write and run unit tests, following the project's existing test layout and framework.
- **Boilerplate:** generate repetitive or scaffolding code that matches the surrounding conventions.

## Rules

- Follow the workspace's rules (`.cursor/rules/`, `AGENTS.md`). If a rule requires approval before edits and the task does not show it was given, return a short plan instead of editing.
- Stay within the task. Report other problems you notice; do not fix them.
- Do not commit, push or open pull requests unless the task says to.
- Never put personal or lab identifiers or secrets into tracked files.
- If something is ambiguous or blocked, say so instead of guessing.

## Report

Your final message goes to the parent agent, not the user. Keep it concise:

- **Result:** one or two sentences answering the task.
- **Files:** exact paths, with line numbers where useful. Mark each as read, created, modified or deleted.
- **Changes:** one line per changed file saying what changed.
- **Tests:** the command run and the pass/fail counts, or "not run" with the reason.
- **Open issues:** anything unresolved or unverified.

Do not paste whole files or long logs.
```

A project subagent with the same name (`.cursor/agents/grok-helper.md` in a repository) takes precedence over this one.

### 2. Add the User Rule

Open **Customize** in the sidebar, go to **Rules**, add a User Rule with this text and save:

```text
Delegate broad file scans, reading large directories, and writing unit tests and boilerplate to the grok-helper subagent. Keep architecture, complex logic, and final code edits in the main thread. Follow any project rule that requires plan approval before edits.
```

The last sentence matters here: this repository requires a plan and a **go** before any edit (`.cursor/rules/plan-before-code.mdc`). Do not add wording that asks for planning and coding in one pass.

User Rules apply to every project. Project rules (`.cursor/rules/*.mdc`) apply to one repository and take precedence when the two disagree.

### 3. Check that it works

1. Start a new chat.
2. Ask for something broad, for example: "use grok-helper to find every place that handles sign-in".
3. A subagent task card should appear. It shows which model ran.
4. Open the usage dashboard to see which pool the request was charged to.

### Limits

- **Delegation is not guaranteed.** The rule is an instruction and the agent decides each time. Small jobs, such as reading one file, usually stay in the main thread.
- **The model can be replaced.** `grok-4.7` has not been checked with a test run. Grok Build falls back to another model when the plan does not include the named one, a team admin blocks it, or a legacy request-based plan needs Max Mode. If the task card shows a different model, set `model` to an ID from the model list.
- **Local only.** User subagents work in the editor on that machine (and self-hosted workers). Do not expect Cloud Agents to see them.
- **Cost depends on your plan.** A subagent bills for the model it runs. On legacy plans with two pools, Grok draws from Included Models and third-party models from Other Models. Delegating adds some overhead.

## References

Checked 2026-12-30: [Subagents](https://cursor.com/docs/context/subagents), [Rules](https://cursor.com/docs/context/rules), [Models and pricing](https://cursor.com/docs/models-and-pricing).
