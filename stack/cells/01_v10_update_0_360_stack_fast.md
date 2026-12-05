> **v10 Update (0.360 Stack + Fast SM120 Cache):** Incorporates the verified **0.360** v2 stack ([kozykappa/lb-0-327-generalist-gaming-agent](https://www.kaggle.com/code/kozykappa/lb-0-327-generalist-gaming-agent): game-area crop, 1.5s program commit window, off-by-one input attribution fix, `ACT_SECONDS=0.25`) combined with our public prebuilt SGLang + SM120 cache (`ozertuu/gga-sglang-cache-builder`) for ~6.5 min startup.

# GGA: Qwen3.8-Flash-Next stack, v2 (game-area crop, program commit, correct input feedback)

Built on the 0.339 public notebook (credits below); the sample-game solvers, the start step, the model server and
the background coach are unchanged. The sample games already score near the cap, so every change targets the
hidden games, which are also the whole private leaderboard.

| Change | Why |
|---|---|
| **Input feedback credited to the right command** | A reply takes effect at the next observation's grid point, so the screen change seen there was caused by the *previous* program. The old agent credited it to the command it had just sent: the "screen change" log, the "these inputs did nothing" warnings and the loop detector were all one reply off. |
| **Programs finish their timed part** (up to 1.5 s) | Replies come every ~0.4 s and each one replaced the running program, so anything the model planned after ~0.4 s ("move, then jump", "click, then buy") never ran. Now the agent replies `skip` while the timed part runs and asks the model again just before it ends; an open-ended final hold still gets replaced at once. A big screen change (game over, new level) cuts the wait. |
| **Game-area crop** | Many jam games draw a fixed-size canvas in the middle of a flat-coloured page (3 of the 4 sample games do). The model now sees just the game area, at native size or enlarged (up to 3x), instead of a shrunken copy inside the page, with fewer image tokens. Its 0-999 coordinates are mapped back onto that area. Off when the page around the game is not one flat colour. |
| **Prompt facts** | Programs run to their end; in grid / turn-based games one tap is one move (a held key moves once). |
| Actor slot 0.45 → 0.25 s, failed/empty reply repeats the last program that moved the screen, actor timeout 15 s, coach every 15 s | from the previous version (0.327) |

Inputs: competition data, `dfranzen/pennyroyal-v253`, `dfranzen/intel-qwen3.8-flash-next-w4a16-autoround`, `dfranzen/albucino-qwen3-8-flash-next-drafter`. RTX Pro 6000, internet off. No Gemma.

---

# GGA 0.326: a start step, Qwen3.8-Flash-Next with a background coach, sample-game solvers, and what we measured

This version scored **0.326** on the public board (our submission 58885568, 2026-11-25).
Earlier versions of this notebook: 0.138 and 0.142 (Gemma 4 31B + our start step), 0.317 (the same + the sample-game solvers).

Each game goes to exactly one agent:
- the four sample games: **Tong Hui Kang's scripted pixel solvers** ([GGA Public Solver](https://www.kaggle.com/code/huikang/gga-public-solver), copied unchanged), picked by `obs.info["game_id"]` or the brief;
- every other game: **our start step** (pixel perception + the inputs the brief names, until the game leaves its opening screen) in front of the **QwenFN agent** by parthenos ([GGA: QwenFN agent](https://www.kaggle.com/code/nihilisticneuralnet/gga-qwenfn-agent)), with **lightningv08's background coach** ([0.294 | Qwen3.8-Flash-Next 125B + Background Coach](https://www.kaggle.com/code/lightningv08/0-294-qwen3-8-flash-next-125b-background-coach)): the planner runs on a background thread, one request at a time, and replies older than 12 s of game time are dropped.
The model slot is one line (`MODEL_AGENT = QwenAgent`): any class with `step(obs, tools)`, `last_action` and `thought_s` fits.

**Read this before copying it:** the public board's 16 games include the 4 sample games; the private board (the final rank) has none of them.
The solvers lift only the public board and are worth nothing on the final rank.
Board reads of the same code differ by about 0.01 (0.314-0.325 for one stack, 0.138-0.145 for another), so 0.326 vs 0.318 (the same stack without the coach) is not yet a measured gain.

## Measured (2026-11-25)

| Change | Result |
|---|---|
| Gemma 4 31B + start step, rerun | board 0.138, 0.142 |
| + Tong Hui Kang's sample-game solvers | board 0.317 |
| Start step + QwenFN + solvers | board 0.318 (huikang's QwenFN + solvers without the start step: 0.314-0.325) |
| + lightningv08's background coach (this version) | board **0.326** |
| Start step on vs off, small Gemma (e4b) locally, 11 jam games, 2 min, 2 repeats | +0.18 capped mean (0.604 / 0.610 vs 0.365 / 0.496): the start step does work on games other than the sample games |
| RULES examples with X, Y instead of 500, 500 | board 0.097: null (a local small-Gemma test had said +0.14) |
| A perfect scripted off_line player with every action delayed after its frame | local 0.825 at 0 s, 0.259 at 0.4 s, 0.118 at 1.25 s: on real-time games reply latency costs most of the score |
| A smaller model for speed (Gemma 4 26B-A4B, 0.46 s vs 0.87 s per reply) | board 0.036 vs 0.091 for the 31B: faster is not better |
| Reading the score from a crop the model points at | local 54% exact vs 62% on the full frame: null |
| A restart handler that learns game-over screens and replays the start input | local 0.547 vs 0.547 (6 seeds, 7 games): null |
| A "think mode" when the game waits for input | detector fails: 37% of real-time games classed as waiting |
| A learned "game not running" classifier from cheap frame features (52 games, leave-one-game-out) | 0.785 accuracy vs 0.739 for "always playing": fails the 90% bar |
| Re-aiming the model's click target on the newest frame (1.25 s reply delay) | local 0.156 vs 0.177 without it: null |

It is a complete agent: save a version, then submit it.
