import argparse
import csv
import json
import time
from pathlib import Path

from board import Board
from rl_mult_puzzle_agent import MonteCarloAgent, fresh_start, is_win, state_key

#can either use ordinary dfs or dfs guided by monte carlo q vals
def dfs(board, agent=None, max_expanded=100000):
    stack = [fresh_start(board)]
    visited = set()
    expanded = 0
    start = time.perf_counter()
    while stack and expanded < max_expanded:
        state = stack.pop()
        key = state_key(state)
        if key in visited:
            continue
        visited.add(key)
        expanded += 1
        if is_win(board, state):
            return state, expanded, time.perf_counter() - start
        children = [c for c in board.get_children(state)
                    if state_key(c) not in visited]
        if agent is not None:
            children.sort(key=lambda c: agent.qvalue(state, c))
        stack.extend(children)
    return None, expanded, time.perf_counter() - start

#loads the flow free puzzle
def load_board(path):
    with path.open(encoding='utf-8') as f:
        return Board(json.load(f))


def main():
    parser = argparse.ArgumentParser(
        description='Feature-based first-visit Monte Carlo RL on Flow Free'
    )
    parser.add_argument('puzzle', type=Path,
                        help='Evaluation puzzle (do not include in --train-puzzles for a held-out test)')
    parser.add_argument('--train-puzzles', type=Path, nargs='+',
                        help='Training puzzle files; defaults to the evaluation puzzle')
    parser.add_argument('--episodes', type=int, default=1000)
    parser.add_argument('--max-steps', type=int, default=250)
    parser.add_argument('--max-expanded', type=int, default=100000)
    parser.add_argument('--seed', type=int, default=None)
    parser.add_argument('--skip-baseline', action='store_true')
    parser.add_argument('--show-moves', action='store_true',
                        help='Print each board from the learned greedy trajectory')
    parser.add_argument('--stats-csv', type=Path, default=None,
                        help='Optional file to save per-episode training statistics')
    args = parser.parse_args()

    if args.episodes < 1 or args.max_steps < 1 or args.max_expanded < 1:
        parser.error('episodes, max-steps, and max-expanded must all be positive')

    #loads and prints puzzle in terminal
    board = load_board(args.puzzle)
    print(board.to_string())

    train_paths = args.train_puzzles or [args.puzzle]
    if args.train_puzzles:
        test_abs = args.puzzle.resolve()
        if any(p.resolve() == test_abs for p in train_paths):
            parser.error('The held-out test puzzle is in --train-puzzles. '
                         'Remove it to make the test genuinely unseen.')
    train_boards = [load_board(path) for path in train_paths]
    print(f'Training on {len(train_boards)} puzzle(s); '
          f'evaluating on: {board.description}')

    if not args.skip_baseline:
        result, states, seconds = dfs(board, max_expanded=args.max_expanded)
        print(f'\nPlain DFS: {"solved" if result else "not solved within limit"}; '
              f'{states} states; {seconds:.3f} sec')

    agent = MonteCarloAgent(board, seed=args.seed)
    start = time.perf_counter()
    wins = agent.train(args.episodes, max_steps=args.max_steps, boards=train_boards)
    train_seconds = time.perf_counter() - start
    print(f'\nMC training wins: {wins}/{args.episodes} (NOT test accuracy)')
    print("\nTraining performance by puzzle:")

    for puzzle_name, attempts in agent.puzzle_attempts.items():
        puzzle_wins = agent.puzzle_wins[puzzle_name]
        win_rate = 100 * puzzle_wins / attempts

        print(
            f"{puzzle_name}: "
            f"{puzzle_wins}/{attempts} wins "
            f"({win_rate:.1f}%)"
        )
    print(f'First winning episode: {agent.first_win_episode}')
    print(f'Learned move-feature values: {len(agent.q)}')
    print(f'Training runtime: {train_seconds:.3f} sec')

    #greedy timing
    greedy_start = time.perf_counter()

    greedy_won, moves, path = agent.evaluate_greedy(
        args.max_steps, return_path=True
    )

    greedy_seconds = time.perf_counter() - greedy_start

    print(f'MC alone, exploration OFF: {"solved" if greedy_won else "not solved"} '
        f'in {moves} moves (evaluation puzzle); '
        f'{greedy_seconds:.6f} sec')
    
    greedy_wins = 0
    tests = 100

    for _ in range(tests):
        solved, moves = agent.evaluate_greedy(args.max_steps)

        if solved:
            greedy_wins += 1

    print(f"Greedy evaluation: {greedy_wins}/{tests} wins")

    if args.show_moves:
        for i, state in enumerate(path):
            print(f'\nGreedy move {i}:')
            print(board.to_string(state[0]))

    result, states, seconds = dfs(board, agent=agent,
                                  max_expanded=args.max_expanded)
    print(f'MC-value-guided DFS: {"solved" if result else "not solved within limit"}; '
          f'{states} states; {seconds:.3f} sec (search only)')
    if result:
        print('\nSolution grid:\n' + board.to_string(result[0]))


if __name__ == '__main__':
    main()
