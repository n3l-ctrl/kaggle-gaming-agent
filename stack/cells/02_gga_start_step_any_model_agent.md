# GGA: start step + any model agent + scripted sample-game solvers

Each game goes to exactly one agent.
The four sample games go to Tong Hui Kang's scripted pixel solvers ([GGA Public Solver](https://www.kaggle.com/code/huikang/gga-public-solver)).
Every other game goes to our start step (it clicks through title screens in code), then to the model agent in `MODEL_AGENT`.
The model agent here is nihilisticneuralnet's QwenFN planner/actor ([GGA: QwenFN agent](https://www.kaggle.com/code/nihilisticneuralnet/gga-qwenfn-agent)) on dfranzen's Qwen3.8-Flash-Next serving stack, unchanged.
