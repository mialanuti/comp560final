from board import Board
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
puzzle_path = PROJECT_ROOT / "puzzles" / "OfficialFlowFree" / "mania_6x6.json"

## load board
with open(puzzle_path, "r") as file:
    data = json.load(file)
board = Board(data)

## print initial board
print(board.to_string())

## solve : initial strategy, DFS

def dfs(board):

    stack = []
    visited = set()

    stack.append(board.get_tuple())

    while len(stack) != 0:
        curr = stack.pop()

        if curr not in visited:
            visited.add(curr)
            if board.check_for_win(curr):
                return curr

            for child in board.get_children(curr):
                if child not in visited:
                    stack.append(child)

    return None

solution = dfs(board)

## return solution
print("\n Solution: \n\n")
if solution is None:
    print("no solution found")
else:
    for j in range(board.height):
        row = ""
        for i in range(board.width):
            row += str(solution[i][j]) + " "
        print(row)