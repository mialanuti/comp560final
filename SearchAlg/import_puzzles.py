import argparse
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SOURCE_URL = "https://github.com/HoustonWeHaveABug/FlowFree/blob/master/puzzles/"

## turns the .txt puzzles from github.com/HoustonWeHaveABug/FlowFree (GPL v3) into our json format
## only the puzzle data is copied, each json keeps a link to the original file in its description
## their format: first line is "count width height", then one "(x, y) (x, y)" line per color
##
## usage:
##   git clone https://github.com/HoustonWeHaveABug/FlowFree.git ~/scratch/FlowFree
##   python3 SearchAlg/import_puzzles.py ~/scratch/FlowFree/puzzles --max-size 12


def read_txt(path):
    lines = []
    with open(path, "r") as file:
        for line in file:
            if line.strip() != "":
                lines.append(line.strip())

    count, width, height = [int(v) for v in lines[0].split()]
    data = []
    for line in lines[1:]:
        nums = line.replace("(", " ").replace(")", " ").replace(",", " ").split()
        x1, y1, x2, y2 = [int(v) for v in nums]
        data.append([[x1, y1], [x2, y2]])
    return count, width, height, data


def check(count, width, height, data):
    ## returns a reason the puzzle is bad, or None if it's fine
    if len(data) != count:
        return "says " + str(count) + " colors but has " + str(len(data))
    seen = set()
    for pair in data:
        for x, y in pair:
            if x < 0 or y < 0 or x >= width or y >= height:
                return "dot (" + str(x) + ", " + str(y) + ") is off the board"
            if (x, y) in seen:
                return "two dots on (" + str(x) + ", " + str(y) + ")"
            seen.add((x, y))
    return None


def write_json(path, description, count, width, height, data):
    ## same layout as the other puzzle files
    rows = []
    for pair in data:
        rows.append("        [[" + str(pair[0][0]) + "," + str(pair[0][1]) + "],[" + str(pair[1][0]) + "," + str(pair[1][1]) + "]]")
    text = "{\n"
    text += '    "description"   : ' + json.dumps(description) + ",\n"
    text += '    "count"  : ' + str(count) + ",\n"
    text += '    "width"  : ' + str(width) + ",\n"
    text += '    "height" : ' + str(height) + ",\n"
    text += '    "data" : [\n' + ",\n".join(rows) + "\n    ]\n\n}"
    with open(path, "w") as file:
        file.write(text)


def main():
    parser = argparse.ArgumentParser(description="convert HoustonWeHaveABug FlowFree .txt puzzles to our json format")
    parser.add_argument("source", type=Path, help="the puzzles folder from the cloned repo")
    parser.add_argument("--out", type=Path, default=PROJECT_ROOT / "puzzles" / "houston")
    parser.add_argument("--min-size", type=int, default=1, help="skip puzzles with a side smaller than this")
    parser.add_argument("--max-size", type=int, default=12, help="skip puzzles with a side bigger than this")
    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    imported = 0
    skipped = 0
    for path in sorted(args.source.glob("*.txt")):
        try:
            count, width, height, data = read_txt(path)
        except (ValueError, IndexError):
            print("skip", path.name, "(couldn't read it)")
            skipped += 1
            continue

        problem = check(count, width, height, data)
        if problem is not None:
            print("skip", path.name, "(" + problem + ")")
            skipped += 1
            continue
        if min(width, height) < args.min_size or max(width, height) > args.max_size:
            skipped += 1
            continue

        description = SOURCE_URL + path.name
        write_json(args.out / (path.stem + ".json"), description, count, width, height, data)
        imported += 1
        print("imported", path.name, str(width) + "x" + str(height), count, "colors")

    print("\nimported", imported, "puzzles to", args.out, "(skipped", str(skipped) + ")")


if __name__ == "__main__":
    main()
