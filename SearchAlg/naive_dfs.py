from board import Board
import json
from pathlib import Path
import time


PROJECT_ROOT = Path(__file__).resolve().parent.parent

## solve : initial strategy, DFS. returns (solution state or None, states explored, seconds)

def dfs(board, max_expanded=None, verbose=True):

    stack = []
    visited = set()
    states_explored = 0
    start_time = time.perf_counter()

    ##todo we don't actually need og starting points here bc theyre in board
    ##stack will have:tuple, depth, og starting points, flow starting points, completed flows set
    stack.append((board.get_tuple(),0,board.get_data(),set()))

    while len(stack) != 0:
        ## stop if we hit the cap (counts as unsolved)
        if max_expanded is not None and states_explored >= max_expanded:
            break

        curr = stack.pop()

        if curr[0] not in visited:
            states_explored += 1

            if verbose and states_explored % 10000 == 0:
                print("States explored:", states_explored)
                print("Time:", round(time.perf_counter() - start_time, 2))

            visited.add(curr[0])
            if board.check_for_win(curr):
                return curr, states_explored, time.perf_counter() - start_time

            for child in board.get_children(curr):
                if child[0] not in visited:
                    stack.append(child)

    return None, states_explored, time.perf_counter() - start_time


if __name__ == "__main__":
    print("Booting up Flow Free solver... ")

    puzzle_path = PROJECT_ROOT / "puzzles" / "OfficialFlowFree" / "classic_5x5.json"

    ## load board
    with open(puzzle_path, "r") as file:
        data = json.load(file)
    board = Board(data)

    ## print initial board
    print(board.to_string())

    solution, states, seconds = dfs(board)
    print("Total states:", states)
    print("Runtime:", seconds)

    ## return solution
    print("\n Solution: \n\n")
    if solution is None:
        print("no solution found")
    else:
        print(board.to_string(solution[0]))
