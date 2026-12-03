# Flow Free Solver

COMP 560 final project by Mia Lanuti, Neha Bharadwaj, Luisa Tanure, and Maya Sivakumar.

This project contains a playable Flow Free interface, naive and smart depth-first search (DFS) solvers, and an experimental Monte Carlo reinforcement-learning (RL) solver.

## Setup

Use Python 3 and install the dependency from the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

On macOS or Linux, activate the environment with `source .venv/bin/activate` instead.

## Run the demo

Start the Pygame interface from the repository root:

```bash
python SearchAlg/ui.py
```

The interface loads a puzzle JSON from `puzzles/` (and its subfolders). To open a particular puzzle directly, pass its path:

```bash
python SearchAlg/ui.py puzzles/OfficialFlowFree/classic_5x5_level9.json
```

In play mode, draw paths between matching dots with the mouse. Use **solve** to animate the search, **pause/resume** to control it, **faster/slower** to adjust the animation, **reset** to clear the current solution, **next puzzle** to switch puzzles, and **solver: smart/naive** to choose the search strategy. **New puzzle** opens the editor; place pairs by clicking two cells, then choose **play** or **save**. Saved puzzles go in `puzzles/custom/`.

## Run the DFS solvers

From the repository root:

```bash
python SearchAlg/naive_dfs.py
python SearchAlg/smart_dfs.py
```

Both scripts currently load `classic_5x5_level10.json`. To run a different puzzle, edit the `puzzle_path` assignment near the top of the corresponding script and point it to another JSON under `puzzles/`. The solvers print the number of explored states, runtime, and a solution grid (or report that no solution was found). The naive solver has a 100,000-state limit.

## Run the RL experiment

The available RL runner accepts one puzzle per invocation:

```bash
python SearchAlg/run_rl.py puzzles/OfficialFlowFree/classic_5x5_level9.json --episodes 1000 --seed 42
```

It trains a Monte Carlo agent on that same puzzle, then reports its training wins, a greedy attempt on the same puzzle, and DFS guided by the learned values. By default it also runs plain DFS first. Add `--skip-baseline` to omit that baseline, or use `--max-steps` and `--max-expanded` to change the run limits. Run `python SearchAlg/run_rl.py --help` for the available options.

**RL reproduction note:** `run_rl.py` does not accept a separate training-puzzle set and test puzzle. The old placeholder command for `run_rl_mult_puzzle.py` refers to a file that is not in this repository. The current agent starts with an empty value table on each run and does not save a trained model, so this implementation does not reproduce a multi-puzzle train/test experiment as written.

## Puzzles and models

Puzzle inputs are JSON files in [`puzzles/`](puzzles/): the `OfficialFlowFree` folder contains the project's transcriptions of Flow Free levels, and `custom/` contains custom examples. The level puzzles were taken from the Flow Free mobile game by Big Duck Games; see the [Google Play listing](https://play.google.com/store/apps/details?id=com.bigduckgames.flow). The repository includes no game assets.

The DFS solvers use no trained model. The RL runner learns state-action values in memory during each invocation; no pretrained or saved model is included.
