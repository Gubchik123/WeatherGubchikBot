---
name: next
description: Pick up the next task of WeatherGubchikBot from docs/tasks/README.md, confirm with the user that they've read it, then start working on it. Use on /next or when the user says "следующая", "далі", "погнали дальше", "бери наступну таску".
---

# Next task (WeatherGubchikBot)

## 1. Find the task

Read `docs/tasks/README.md`.

- A task is already 🟨 → that's the one (continue it). Say so.
- Otherwise → the first ⬜ task (by «Порядок») in the current stage's table.
- The task has no file yet («файл задачі ще не створено») → write `docs/tasks/<name>.md` first (Мета, Що буде зроблено, Відкриті питання, Готово, коли) from the code, link it in the table, then go to step 2.
- Current stage fully ✅ → mark the stage ✅ in the roadmap, take the next stage. No task table → propose tasks (names + one line each), wait for approval, create them, continue from step 1.
- The user named a task (`/next async-db`) — take that one, but warn if earlier tasks in the order are not done.

## 2. Confirm before starting — ⚠️ mandatory

**Never start coding before explicit confirmation.**

1. Read the task file.
2. Show a short summary (in Russian): goal, what will be done (3–6 bullets), new env vars / dependencies, open questions.
3. Ask: «Ты читал файл задачи [<name>](docs/tasks/<name>.md)? Есть правки или ответы на открытые вопросы? Начинаю после твоего ок.»
4. **Stop and wait.** Corrections → update the task file first, then ask again if the changes are significant.

## 3. Work

1. Set the task to 🟨 in the README table.
2. Implement following `CLAUDE.md`.
   - Small (1–3 files) — do it yourself.
   - Big and the plan is settled — hand it to the **`coder`** agent with the plan written out in full (it doesn't see this conversation: files, behaviour, texts, edge cases, what not to touch).
3. A decision made along the way → `docs/decisions.md`.
4. `python -m py_compile` the changed files and `bash checks/run.sh` (add a scenario check for new behaviour); parsing refactor — `checks/parse_snapshot.py` before / after.
5. **Review:** run the **`reviewer`** agent on the uncommitted changes (anything beyond a one-line edit). 🔴 / 🟡 → fix (yourself or back to `coder`), review again — at most 2 rounds; what's left — tell the developer.
6. Check the «Готово, коли» criteria; say honestly which were verified and which need the developer (test bot, prod DB).

## 4. Finish

- **When the developer closes the task** («закрываем таску», «ок», «все ок» at the end) → set ✅ and commit right away following [commit/SKILL.md](../commit/SKILL.md). Otherwise — suggest `/commit`.
- **A closed task's file is deleted** (in the same commit as ✅): first move what's worth keeping — decisions → `docs/decisions.md`, how it works → `.claude/docs/project.md` / `CLAUDE.md`; drop the link from its README row (keep the row), repoint links (`grep -rn "tasks/<name>"`).
- Name the next task in one line — but don't start it.
