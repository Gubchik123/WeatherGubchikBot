---
name: progress
description: Show where WeatherGubchikBot is now — current roadmap stage, task in progress, what's done, what's next, uncommitted changes. Read-only. Use on /progress or when the user asks "статус", "где мы", "что сейчас", "на какой задаче", "что сделано".
---

# Progress (WeatherGubchikBot)

Read-only: nothing is edited, nothing is started.

## Steps

1. Read `docs/tasks/README.md`: roadmap → current stage (first not ✅); its task table → tasks by status.
2. `git status --short` and `git log --oneline -5`.
3. Reply (in Russian, short):

```
📍 Этап N — <name> (✅ X из Y задач)

🟨 В работе: <task> — <one line from table>
✅ Готово: <task>, <task>
⏭ Следующая: <task> — <one line>   (/next — начать)

📝 Не закоммичено: <short summary or "ничего">
❓ Открытые вопросы текущей/следующей задачи: <from the task file's «Відкриті питання», if any>
```

- Nothing 🟨 — say so and show the next ⬜ task.
- Stage fully ✅ — say so and name the next stage.
- Don't dump whole task files — one line per task.
