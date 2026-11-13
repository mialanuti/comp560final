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
    visited = {}

    stack.append(board.get_matrix())

    while len(stack) != 0:
        curr = stack.pop()

        if curr not in visited:
            visited.append(curr)
            board.check_for_win(curr)

            for child in board.getChildren(curr):
                if child not in visited:
                    stack.append(child)



## return solution
print("\n Solution: \n\n")
## todo print solution here