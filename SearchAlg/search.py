from board import Board
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
puzzle_path = PROJECT_ROOT / "puzzles" / "OfficialFlowFree" / "mania_6x6.json"

## load board
with open(puzzle_path, "r") as file:
    data = json.load(file)
board = Board(data)

print(board.to_string())

## solve

## return solution