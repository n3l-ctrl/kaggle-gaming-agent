# GGA: Qwen3.8-Flash-Next planner/actor agent

Planner/actor agent served by **Qwen3.8-Flash-Next** (125B MoE, 6B active) through the Pennyroyal SGLang fork
(v2.5.3) with the albucino MTP drafter. This is the stack from dfranzen's ARC-AGI-3 milestone-2 solution (built
on Tufa Labs' Duck harness); its install and launch code is reused unchanged except for sizing and the interpreter.

**Startup:** the server installs and loads in the background while Chromium installs. The serve cell waits for it
until 12.5 min after notebook start, then serves regardless (limit: 15 min); until the model answers, the agent
plays cheap scripted probes. If the server dies mid-run it is relaunched (up to twice). Log: `/kaggle/working/serve.log`.
