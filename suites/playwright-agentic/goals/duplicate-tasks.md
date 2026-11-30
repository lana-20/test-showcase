---
feature: Tasks
bug: duplicate-task
---
# The task board refuses a duplicate that differs only in case

1. Sign in as demo / tide-pass. You land on the task board.
2. Add the task "Root-cause the timeout".
3. Add the task "root-cause the TIMEOUT".

Expected:
- The second task is refused with a message that it is already on the list.
- The board holds exactly one task.
