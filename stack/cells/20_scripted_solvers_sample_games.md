## Scripted solvers (sample games)

Each solver reads only the screenshot (numpy and PIL) and answers in milliseconds; each scores at or near 1.0 across
seeds in local 10-minute runs.

| File | Game |
|---|---|
| `dispatch.py` | Picks the solver for a game, or the fallback agent for any other game |
| `asteroid_capitalist.py` | Shooter: dodges by simulating the ship's physics, leads its shots, recognises and fits the boss |
| `blarglike.py` | Grid dungeon: reads the tiles and battery, plans flower catches over their random steps |
| `cavebots.py` | Seals the Core in a pocket whose attack stop cells stay on the grass, rebuilds the plug, flees a breach |
| `off_line.py` | Plans arrow-key moves around the falling squares, its speed rule checked against measured falls |
| `generic.py` | Fallback when no other agent is given (local runs) |
| `scripted_agent.py` | The scripted solvers alone, as an agent file for the smoke play |