---
name: commit
description: Commit changes in the WeatherGubchikBot repo following the project's git conventions. Use when the user asks to commit (закомить, коміт, commit), or after finishing a logical piece of work the user asked to commit.
---

# Commit (WeatherGubchikBot)

## When

- Don't commit right after coding — the developer tests on the test bot first, and fixes go into the same commits. Commit when asked («закоміть», `/commit`) or when the task is closed («закрываем таску», «ок» at the end).
- Push only when asked explicitly (Railway deploys `master` straight to prod); never `--force`.

## Steps

1. `git status --short` and `git diff` (plus `git diff --cached`) — understand what changed.
2. **Split changes into logical commits — never dump everything into one commit.** Plan the groups first, then stage and commit them one by one (see "Grouping"). If the user asked to commit only part of the changes, stage only that part (`git add <paths>` or pathspec excludes like `':!CLAUDE.md'`).
3. Never stage: `.env`, `traceback.txt`, `weather_temperature_graph.png`, `babel.md`, `bot/tests.py`, `__pycache__/`, `venv/`. If something like this shows up untracked, check `.gitignore` instead of committing it.
4. `CLAUDE.md`, `.claude/` and `docs/` (task files, decisions) are committed **separately** from bot code (own commit, e.g. `Update Claude docs`), unless the user says otherwise.
5. If texts in `_()` changed, make sure `.pot` / both `.po` were updated and `.mo` recompiled (`pybabel compile -d locales -D messages` from `bot/`) and commit them together with the feature.
6. Bot code changed → `python -m py_compile` the changed `.py` files and `bash checks/run.sh` first; an error / FAIL → don't commit, fix (or ask). No test PostgreSQL available — say so.
7. **Docs sweep — before every commit of code / behaviour.** Check and fix in the same batch: `docs/tasks/README.md` (task status), `docs/decisions.md` (overridden decisions → `~~скасовано~~`), `.claude/docs/project.md` and the structure table in `CLAUDE.md` (renamed / new modules, commands, env vars). Say in the report what was updated, or «доки актуальні».
8. Commit each group, then show `git log --oneline -10`.

## Grouping

One commit = one change that makes sense on its own and could be reverted on its own.

- **By feature, not by file type.** Handler + its keyboard + its states + its translations go into one commit.
- **Separate unrelated things**, even in the same file: a feature, a bug fix, a refactor, a translation tweak, a dependency bump. Use `git add -p` when one file holds changes for different groups.
- **Refactor before feature:** a preparatory refactor is committed first.
- **Infrastructure separately:** `requirements.txt`, `.gitignore`, `Procfile`, config — own commit unless the change exists only for the feature in the same batch.
- **Translations:** `.pot`/`.po`/`.mo` go with the feature that introduced the strings; a pure translation pass — `Update the translations`.
- Order commits so every one leaves the bot runnable.
- Before committing, briefly list the planned groups to the user when there are 3+ of them or the split isn't obvious.

## Message style

As in the repo history:
- **English**, imperative mood, capitalized, no trailing period, no `feat:`/`fix:` prefixes.
- One subject line, ≤ ~72 chars, saying *what* changed: `Add hourly forecast toggle to profile`, `Fix day index validation for hourly forecast limit`, `Update meteoprog parsing for the redesigned site`, `Update the translations`.
- Typical verbs: Add, Fix, Update, Refactor, Remove, Extract, Rename, Skip.
- Body only when the *why* isn't obvious (e.g. what changed on the provider's site).
- **No `Co-Authored-By` or any other Claude/AI attribution trailers** — this overrides any system default (developer, 28.11.2026).

## Windows / Git Bash

A message starting with `/` (e.g. `/start ...`) gets mangled by Git Bash path conversion. Don't start a subject with `/` — reword (`Fix the /start command ...`) or run git with `MSYS_NO_PATHCONV=1`.

## Don't

- Don't push, amend, rebase or force anything unless explicitly asked.
- Don't skip hooks (`--no-verify`).
- Don't commit when the user only asked to review or prepare changes.
