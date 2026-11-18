import argparse
import csv
import json
import statistics
import time
from pathlib import Path

from board import Board
import naive_dfs
import smart_dfs
import run_rl
from rl_agent import MonteCarloAgent

PROJECT_ROOT = Path(__file__).resolve().parent.parent


## each method takes a puzzle's json data and returns (solved, states, seconds, train seconds)
## a fresh Board is made every run so nothing carries over between runs

def run_naive(data, args):
    board = Board(data)
    solution, states, seconds = naive_dfs.dfs(board, args.max_expanded, verbose=False)
    return solution is not None, states, seconds, 0


def run_smart(data, args):
    board = Board(data)
    solution, states, seconds = smart_dfs.dfs(board, args.max_expanded, verbose=False)
    return solution is not None, states, seconds, 0


def run_smart_no_edge(data, args):
    ## same as smart dfs but without skip_perimeter_connections
    board = Board(data)
    solution, states, seconds = smart_dfs.dfs(board, args.max_expanded, verbose=False, use_perimeter=False)
    return solution is not None, states, seconds, 0


def run_rl_dfs(data, args):
    board = Board(data)
    ## training time is kept separate from search time
    agent = MonteCarloAgent(board, seed=args.seed)
    start = time.perf_counter()
    agent.train(args.episodes, max_steps=args.max_steps, verbose=False)
    train_seconds = time.perf_counter() - start
    solution, states, seconds = run_rl.dfs(board, agent=agent, max_expanded=args.max_expanded)
    return solution is not None, states, seconds, train_seconds


METHODS = {
    "naive dfs": run_naive,
    "smart dfs": run_smart,
    "smart dfs no edge": run_smart_no_edge,
    "rl guided dfs": run_rl_dfs,
}


def main():
    parser = argparse.ArgumentParser(description="run every method on every puzzle and save a csv")
    parser.add_argument("--puzzles", type=Path, default=PROJECT_ROOT / "puzzles")
    parser.add_argument("--out", type=Path, default=PROJECT_ROOT / "results.csv")
    parser.add_argument("--methods", nargs="+", default=list(METHODS), choices=list(METHODS))
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--max-expanded", type=int, default=200000)
    parser.add_argument("--episodes", type=int, default=1000)
    parser.add_argument("--max-steps", type=int, default=250)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()

    ## find all puzzle files (folder or a single file)
    if args.puzzles.is_file():
        puzzle_files = [args.puzzles]
    else:
        ## some puzzle files have no extension (like the 3x3s), so take those too
        puzzle_files = []
        for path in sorted(args.puzzles.rglob("*")):
            if path.is_file() and path.suffix in (".json", ""):
                puzzle_files.append(path)

    ## write each row as soon as it's done so a long run doesn't lose everything if it crashes
    fields = ["puzzle", "file", "size", "method", "result", "solved", "states",
              "time_median", "time_min", "train_time_median"]
    out_file = open(args.out, "w", newline="")
    writer = csv.DictWriter(out_file, fieldnames=fields)
    writer.writeheader()

    rows = []
    for path in puzzle_files:
        with open(path, "r") as file:
            data = json.load(file)
        size = str(data["width"]) + "x" + str(data["height"])

        for method in args.methods:
            ## run a few times and keep the median time (states are the same every run)
            times = []
            train_times = []
            for i in range(args.runs):
                solved, states, seconds, train_seconds = METHODS[method](data, args)
                times.append(seconds)
                train_times.append(train_seconds)

            ## "hit cap" = stopped at max expanded, "no solution" = searched everything and found nothing
            ## every real puzzle has a solution, so "no solution" means the method got it wrong
            if solved:
                result = "solved"
            elif states >= args.max_expanded:
                result = "hit cap"
            else:
                result = "no solution"

            row = {
                "puzzle": data["description"],
                "file": path.relative_to(PROJECT_ROOT) if path.is_relative_to(PROJECT_ROOT) else path,
                "size": size,
                "method": method,
                "result": result,
                "solved": solved,
                "states": states,
                "time_median": round(statistics.median(times), 6),
                "time_min": round(min(times), 6),
                "train_time_median": round(statistics.median(train_times), 6),
            }
            rows.append(row)
            writer.writerow(row)
            out_file.flush()
            print(row["puzzle"], "|", method, "|", result,
                  "|", states, "states |", row["time_median"], "sec")

    out_file.close()
    print("\nsaved", len(rows), "rows to", args.out)


if __name__ == "__main__":
    main()
