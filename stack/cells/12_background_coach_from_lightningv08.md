## Background coach (from lightningv08)

The planner ("coach") runs in the background, as in lightningv08's notebook
[0.294 Qwen3.8-Flash-Next 125B background coach](https://www.kaggle.com/code/lightningv08/0-294-qwen3-8-flash-next-125b-background-coach).
Only one coach request is outstanding at a time; the actor keeps acting on every step while it runs.
A coach reply goes into the actor's notes; the actor still sees the current frame, so a stale menu hint meets a fresh screen.
A reply that lands more than 12 s of game time after its request started is discarded.
The coach's own ACT line is not executed.
Everything else in this notebook is gga-qwen-start unchanged.
