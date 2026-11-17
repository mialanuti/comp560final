import argparse
import json
import time
from pathlib import Path

from board import Board
from rl_agent import MonteCarloAgent, fresh_start, is_win, state_key


def dfs(board, agent=None, max_expanded=100000):
    stack = [fresh_start(board)]
    visited = set()
    expanded = 0
    start = time.perf_counter()
    while stack and expanded < max_expanded:
        state = stack.pop()
        key = state_key(state) #creates an identifier so that the DFS can recognize the current board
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
        stack.extend(children) # this allows the dfs to backtrack
    return None, expanded, time.perf_counter() - start


def main():
    parser = argparse.ArgumentParser(description='Monte Carlo RL on the existing Flow Free Board class')
    parser.add_argument('puzzle', type=Path)
    parser.add_argument('--episodes', type=int, default=1000)
    parser.add_argument('--max-steps', type=int, default=250)
    parser.add_argument('--max-expanded', type=int, default=100000)
    parser.add_argument('--seed', type=int, default=None)
    parser.add_argument('--skip-baseline', action='store_true')
    args = parser.parse_args()
    if args.episodes < 1 or args.max_steps < 1 or args.max_expanded < 1:
        parser.error('episodes, max-steps, and max-expanded must all be positive')
        #loads puzzle
    with args.puzzle.open(encoding='utf-8') as f:
        board = Board(json.load(f))
    # displays the startinf puzzle as a string
    print(board.to_string())

    if not args.skip_baseline:
        result, states, seconds = dfs(board, max_expanded=args.max_expanded)
        print(f'\nPlain DFS: {"solved" if result else "not solved within limit"}; '
              f'{states} states; {seconds:.3f} sec')

    agent = MonteCarloAgent(board, seed=args.seed)
    start = time.perf_counter()
    #starts MC training
    wins = agent.train(args.episodes, max_steps=args.max_steps)
    train_seconds = time.perf_counter() - start
    print(f'\nMC training wins: {wins}/{args.episodes} (NOT test accuracy)')
    print(f'First winning episode: {agent.first_win_episode}')
    print(f'Learned state-action values: {len(agent.q)}')
    print(f'Training runtime: {train_seconds:.3f} sec')
    greedy_won, moves = agent.evaluate_greedy(args.max_steps)
    print(f'MC alone, exploration OFF: {"solved" if greedy_won else "not solved"} '
          f'in {moves} moves (same puzzle)')
    result, states, seconds = dfs(board, agent=agent, max_expanded=args.max_expanded)
    print(f'MC-value-guided DFS: {"solved" if result else "not solved within limit"}; '
          f'{states} states; {seconds:.3f} sec (search only)')
    if result:
        print('\nSolution grid:\n' + board.to_string(result[0]))


if __name__ == '__main__':
    main()
