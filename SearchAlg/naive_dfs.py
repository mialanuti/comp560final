from board import Board
import json
from pathlib import Path
import time

print("Booting up Flow Free solver... ")


PROJECT_ROOT = Path(__file__).resolve().parent.parent
puzzle_path = PROJECT_ROOT / "puzzles" / "OfficialFlowFree" / "classic_5x5_level10.json"
# puzzle_path = PROJECT_ROOT / "puzzles" / "test_3x3.json"

## load board
with open(puzzle_path, "r") as file:
    data = json.load(file)
board = Board(data)

## print initial board
print(board.to_string())

## solve : initial strategy, DFS. returns a tuple that is the solution state or None.

def dfs(board):

    stack = []
    visited = set()
    states_explored = 0
    start_time = time.time()

    ##todo we don't actually need og starting points here bc theyre in board
    ##stack will have:tuple, depth, og starting points, flow starting points, completed flows set
    stack.append((board.get_tuple(),0,board.get_data(),set()))

    while len(stack) != 0:
        curr = stack.pop()

        if curr[0] not in visited:
            states_explored += 1

            if states_explored % 10000 == 0:
                print("States explored:", states_explored)
                print("Time:", round(time.time() - start_time, 2))

            
            if(states_explored >= 100000):
                return None
            
            visited.add(curr[0])
            if board.naive_check_for_win(curr):
                print("Total states:", states_explored)
                print("Runtime:", time.time() - start_time)
                return curr

            for child in board.get_children(curr):
                if child[0] not in visited:
                    stack.append(child)

    print("Total states:", states_explored)
    print("Runtime:", time.time() - start_time)

    return None

solution = dfs(board)

## return solution
print("\n Solution: \n\n")
if solution is None:
    print("no solution found")
else:
    print(board.to_string(solution[0]))