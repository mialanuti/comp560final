import sys
import json
import time
from pathlib import Path
import pygame
from board import Board

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PUZZLE_DIR = PROJECT_ROOT / "puzzles"
CUSTOM_DIR = PUZZLE_DIR / "custom"

WINDOW_WIDTH = 600
BOARD_SIZE = 560
TOP = 70
BOTTOM = 130
WINDOW_HEIGHT = TOP + BOARD_SIZE + BOTTOM

BACKGROUND = (20, 20, 24)
GRID_LINE = (70, 70, 80)
TEXT = (230, 230, 230)
DIM_TEXT = (150, 150, 160)
BUTTON = (55, 55, 65)
BUTTON_HOVER = (85, 85, 100)
COLORS = [
    (230, 60, 60), (60, 120, 230), (60, 190, 90), (240, 200, 50),
    (240, 140, 40), (60, 210, 210), (200, 70, 200), (150, 90, 40),
    (140, 140, 240), (240, 130, 170), (130, 200, 60), (200, 200, 200),
    (100, 60, 160), (40, 140, 120), (180, 40, 90), (120, 120, 120)
]

## nodes expanded per second while the solver animates
SPEEDS = [1, 3, 10, 30, 100, 300, 1000, 5000]

MIN_SIZE = 2
MAX_SIZE = 14

moves = [(0,1),(0,-1),(1,0),(-1,0)]

PLAY_HELP = "draw paths with the mouse, or press solve"
EDIT_HELP = "click two cells to place a pair, click a dot to remove its pair"


## load puzzles

def load_puzzles():
    return sorted(PUZZLE_DIR.rglob("*.json"))

def load_board(path):
    with open(path, "r") as file:
        data = json.load(file)
    return Board(data)

def get_terminals(board):
    terminals = {}
    for c in range(board.count):
        for end in board.data[c]:
            terminals[(end[0], end[1])] = c+1
    return terminals

def empty_paths(board):
    paths = {}
    for c in range(board.count):
        paths[c+1] = []
    return paths

def color_of(color):
    return COLORS[(color-1) % len(COLORS)]

def has_smart(board):
    ## get_smart_children is only on the branches that have it
    return hasattr(board, "get_smart_children")


## manual play

def paths_to_matrix(board, paths):
    matrix = board.get_matrix()
    for color in paths:
        for x, y in paths[color]:
            matrix[x][y] = color
    return matrix

def is_complete(board, path, color):
    if len(path) < 2:
        return False
    start = board.data[color-1][0]
    end = board.data[color-1][1]
    ends = [(start[0], start[1]), (end[0], end[1])]
    return path[-1] in ends and path[-1] != path[0]

def check_manual_win(board, paths):
    for color in paths:
        if not is_complete(board, paths[color], color):
            return False
    matrix = paths_to_matrix(board, paths)
    for x in range(board.width):
        for y in range(board.height):
            if matrix[x][y] == '.':
                return False
    return True

def find_in_paths(paths, cell):
    for color in paths:
        if cell in paths[color]:
            return color, paths[color].index(cell)
    return None, -1

def mouse_down(terminals, paths, cell):
    ## start a new path from a terminal, or keep drawing from a cell in a path
    if cell in terminals:
        color = terminals[cell]
        paths[color] = [cell]
        return color
    color, k = find_in_paths(paths, cell)
    if color is not None:
        paths[color] = paths[color][:k+1]
        return color
    return None

def mouse_drag(board, terminals, paths, drawing, cell):
    path = paths[drawing]
    if len(path) == 0 or cell == path[-1]:
        return
    last = path[-1]
    if abs(cell[0] - last[0]) + abs(cell[1] - last[1]) != 1:
        return

    ## going back over the path undoes it
    if cell in path:
        paths[drawing] = path[:path.index(cell)+1]
        return

    if is_complete(board, path, drawing):
        return
    if cell in terminals and terminals[cell] != drawing:
        return

    ## drawing over another color cuts that path
    other, k = find_in_paths(paths, cell)
    if other is not None:
        paths[other] = paths[other][:k]

    path.append(cell)


## puzzle editor

def edit_click(pairs, cell):
    ## pairs is a list of [dot, dot] and the last one can have only one dot so far
    for k in range(len(pairs)):
        if cell in pairs[k]:
            pairs.pop(k)
            return
    if len(pairs) > 0 and len(pairs[-1]) == 1:
        pairs[-1].append(cell)
    else:
        pairs.append([cell])

def resize_pairs(pairs, width, height):
    kept = []
    for pair in pairs:
        inside = True
        for x, y in pair:
            if x >= width or y >= height:
                inside = False
        if inside:
            kept.append(pair)
    return kept

def pairs_to_data(pairs, width, height, description):
    data = []
    for pair in pairs:
        data.append([[pair[0][0], pair[0][1]], [pair[1][0], pair[1][1]]])
    return {"description": description, "count": len(data), "width": width, "height": height, "data": data}

def edit_problem(pairs):
    if len(pairs) == 0:
        return "place at least one pair of dots"
    if len(pairs[-1]) == 1:
        return "the last dot needs a partner"
    return None

def edit_board(pairs, width, height):
    ## a board just for drawing the editor, the last dot may not have a partner yet
    data = []
    for pair in pairs:
        if len(pair) == 2:
            data.append([[pair[0][0], pair[0][1]], [pair[1][0], pair[1][1]]])
        else:
            data.append([[pair[0][0], pair[0][1]], [pair[0][0], pair[0][1]]])
    return Board({"description": "new puzzle " + str(width) + "x" + str(height), "count": len(data), "width": width, "height": height, "data": data})

def save_puzzle(data):
    CUSTOM_DIR.mkdir(parents=True, exist_ok=True)
    n = 1
    path = CUSTOM_DIR / ("custom_" + str(data["width"]) + "x" + str(data["height"]) + "_" + str(n) + ".json")
    while path.exists():
        n += 1
        path = CUSTOM_DIR / ("custom_" + str(data["width"]) + "x" + str(data["height"]) + "_" + str(n) + ".json")
    ## same layout as the other puzzle files
    rows = []
    for pair in data["data"]:
        rows.append("        [[" + str(pair[0][0]) + "," + str(pair[0][1]) + "],[" + str(pair[1][0]) + "," + str(pair[1][1]) + "]]")
    text = "{\n"
    text += '    "description"   : ' + json.dumps(data["description"]) + ",\n"
    text += '    "count"  : ' + str(data["count"]) + ",\n"
    text += '    "width"  : ' + str(data["width"]) + ",\n"
    text += '    "height" : ' + str(data["height"]) + ",\n"
    text += '    "data" : [\n' + ",\n".join(rows) + "\n    ]\n\n}"
    with open(path, "w") as file:
        file.write(text)
    return path


## solver

def get_state_key(state):
    ## same as smart_dfs: two states can share a grid but have different ends or finished colors
    flows = []
    for flow in state[2]:
        flows.append((tuple(flow[0]), tuple(flow[1])))
    return (state[0], tuple(flows), frozenset(state[3]))

def dfs_steps(board, smart):
    ## same dfs as search.py / smart_dfs.py but yields every state so the ui can draw it
    ## state is (tuple, cells filled in, flow endpoints, completed flows set)
    stack = []
    visited = set()
    nodes = 0

    stack.append((board.get_tuple(), 0, board.get_data(), set()))

    while len(stack) != 0:
        curr = stack.pop()
        key = get_state_key(curr)

        if key not in visited:
            visited.add(key)
            nodes += 1
            if board.check_for_win(curr):
                yield curr, nodes, "solved"
                return
            yield curr, nodes, "searching"

            if smart:
                children = board.get_smart_children(curr)
            else:
                children = board.get_children(curr)
            for child in children:
                if get_state_key(child) not in visited:
                    stack.append(child)

    yield None, nodes, "no solution found"


## drawing

def get_layout(board):
    cell = min(BOARD_SIZE // board.width, BOARD_SIZE // board.height)
    left = (WINDOW_WIDTH - cell * board.width) // 2
    top = TOP + (BOARD_SIZE - cell * board.height) // 2
    return cell, left, top

def cell_center(layout, cell):
    size, left, top = layout
    return (left + cell[0] * size + size // 2, top + cell[1] * size + size // 2)

def cell_at(board, layout, pos):
    size, left, top = layout
    if pos[0] < left or pos[1] < top:
        return None
    x = (pos[0] - left) // size
    y = (pos[1] - top) // size
    if x >= board.width or y >= board.height:
        return None
    return (x, y)

def path_links(paths):
    links = []
    for color in paths:
        path = paths[color]
        for k in range(len(path) - 1):
            links.append((path[k], path[k+1], color))
    return links

def grid_links(board, state):
    ## solver states are just grids so connect neighbors with the same color
    links = []
    for x in range(board.width):
        for y in range(board.height):
            color = state[x][y]
            if color == '.':
                continue
            if x+1 < board.width and state[x+1][y] == color:
                links.append(((x, y), (x+1, y), color))
            if y+1 < board.height and state[x][y+1] == color:
                links.append(((x, y), (x, y+1), color))
    return links

def draw_board(screen, board, layout, matrix, links, terminals):
    size, left, top = layout

    for x in range(board.width):
        for y in range(board.height):
            rect = pygame.Rect(left + x * size, top + y * size, size, size)
            color = matrix[x][y]
            if color != '.':
                r, g, b = color_of(color)
                pygame.draw.rect(screen, (r // 4, g // 4, b // 4), rect)
            pygame.draw.rect(screen, GRID_LINE, rect, 1)

    width = max(4, size // 3)
    for a, b, color in links:
        pygame.draw.line(screen, color_of(color), cell_center(layout, a), cell_center(layout, b), width)
    for a, b, color in links:
        pygame.draw.circle(screen, color_of(color), cell_center(layout, a), width // 2)
        pygame.draw.circle(screen, color_of(color), cell_center(layout, b), width // 2)

    for cell in terminals:
        pygame.draw.circle(screen, color_of(terminals[cell]), cell_center(layout, cell), int(size * 0.38))

def make_buttons(rows):
    buttons = []
    gap = 10
    y = TOP + BOARD_SIZE + 15
    for row in rows:
        width = (WINDOW_WIDTH - gap * (len(row) + 1)) // len(row)
        for k in range(len(row)):
            label, action = row[k]
            rect = pygame.Rect(gap + k * (width + gap), y, width, 44)
            buttons.append((rect, label, action))
        y += 54
    return buttons

def get_buttons(mode, solving, paused, smart):
    if mode == "edit":
        return make_buttons([
            [("width -", "w-"), ("width +", "w+"), ("height -", "h-"), ("height +", "h+")],
            [("clear", "clear"), ("save", "save"), ("play", "play")]
        ])

    if not solving:
        solve_label = "solve"
    elif paused:
        solve_label = "resume"
    else:
        solve_label = "pause"
    if smart:
        solver_label = "solver: smart"
    else:
        solver_label = "solver: naive"
    return make_buttons([
        [("reset", "reset"), (solve_label, "solve"), ("slower", "slower"), ("faster", "faster")],
        [("next puzzle", "next"), (solver_label, "solver"), ("new puzzle", "new")]
    ])

def draw_buttons(screen, font, buttons):
    mouse = pygame.mouse.get_pos()
    for rect, label, action in buttons:
        if rect.collidepoint(mouse):
            pygame.draw.rect(screen, BUTTON_HOVER, rect, border_radius=8)
        else:
            pygame.draw.rect(screen, BUTTON, rect, border_radius=8)
        text = font.render(label, True, TEXT)
        screen.blit(text, text.get_rect(center=rect.center))

def draw_text(screen, font, small_font, title, line):
    screen.blit(font.render(title, True, TEXT), (20, 12))
    screen.blit(small_font.render(line, True, DIM_TEXT), (20, 42))


## main loop

def main():
    puzzles = load_puzzles()
    puzzle_index = 0
    if len(sys.argv) > 1:
        path = Path(sys.argv[1]).resolve()
        if path not in puzzles:
            puzzles.append(path)
        puzzle_index = puzzles.index(path)
    if len(puzzles) == 0:
        print("no puzzles found in " + str(PUZZLE_DIR))
        return

    pygame.init()
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption("flow solver demo")
    font = pygame.font.Font(None, 30)
    small_font = pygame.font.Font(None, 24)
    clock = pygame.time.Clock()

    board = load_board(puzzles[puzzle_index])
    terminals = get_terminals(board)
    layout = get_layout(board)
    paths = empty_paths(board)
    drawing = None
    status = PLAY_HELP

    mode = "play"
    pairs = []
    edit_width = board.width
    edit_height = board.height

    smart = has_smart(board)
    solver = None
    solver_state = None
    paused = False
    speed = 3
    steps = 0.0
    nodes = 0
    solve_time = 0.0
    result = "searching"

    running = True
    while running:
        dt = clock.tick(60) / 1000
        if mode == "edit":
            shown = edit_board(pairs, edit_width, edit_height)
        else:
            shown = board
        shown_layout = get_layout(shown)
        buttons = get_buttons(mode, solver is not None, paused, smart)

        action = None
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif mode == "play":
                    if event.key == pygame.K_r:
                        action = "reset"
                    elif event.key == pygame.K_s or event.key == pygame.K_SPACE:
                        action = "solve"
                    elif event.key == pygame.K_MINUS:
                        action = "slower"
                    elif event.key == pygame.K_EQUALS or event.key == pygame.K_PLUS:
                        action = "faster"
                    elif event.key == pygame.K_n:
                        action = "next"
                    elif event.key == pygame.K_m:
                        action = "solver"
                    elif event.key == pygame.K_e:
                        action = "new"

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for rect, label, button_action in buttons:
                    if rect.collidepoint(event.pos):
                        action = button_action
                cell = cell_at(shown, shown_layout, event.pos)
                if cell is not None and mode == "edit":
                    edit_click(pairs, cell)
                    status = EDIT_HELP
                elif cell is not None and solver is None:
                    if solver_state is not None:
                        solver_state = None
                        paths = empty_paths(board)
                    drawing = mouse_down(terminals, paths, cell)

            elif event.type == pygame.MOUSEMOTION and drawing is not None:
                cell = cell_at(board, layout, event.pos)
                if cell is not None:
                    mouse_drag(board, terminals, paths, drawing, cell)

            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                if drawing is not None:
                    drawing = None
                    if check_manual_win(board, paths):
                        status = "solved!"
                    else:
                        status = PLAY_HELP

        ## play mode buttons and keys
        new_board = None
        if action == "reset":
            paths = empty_paths(board)
            solver = None
            solver_state = None
            paused = False
            status = PLAY_HELP
        elif action == "solve":
            if solver is None:
                paths = empty_paths(board)
                drawing = None
                solver = dfs_steps(board, smart)
                solver_state = board.get_tuple(board.get_matrix())
                paused = False
                steps = 0.0
                nodes = 0
                solve_time = 0.0
            else:
                paused = not paused
        elif action == "slower":
            speed = max(0, speed - 1)
        elif action == "faster":
            speed = min(len(SPEEDS) - 1, speed + 1)
        elif action == "solver":
            if solver is not None:
                status = "stop the solver before switching (reset)"
            elif not has_smart(board):
                status = "this branch has no get_smart_children yet"
            else:
                smart = not smart
        elif action == "next":
            puzzle_index = (puzzle_index + 1) % len(puzzles)
            new_board = load_board(puzzles[puzzle_index])
        elif action == "new":
            mode = "edit"
            pairs = []
            edit_width = board.width
            edit_height = board.height
            solver = None
            solver_state = None
            drawing = None
            status = EDIT_HELP

        ## edit mode buttons
        elif action == "w-" or action == "w+" or action == "h-" or action == "h+":
            if action == "w-":
                edit_width = max(MIN_SIZE, edit_width - 1)
            elif action == "w+":
                edit_width = min(MAX_SIZE, edit_width + 1)
            elif action == "h-":
                edit_height = max(MIN_SIZE, edit_height - 1)
            else:
                edit_height = min(MAX_SIZE, edit_height + 1)
            pairs = resize_pairs(pairs, edit_width, edit_height)
        elif action == "clear":
            pairs = []
            status = EDIT_HELP
        elif action == "save" or action == "play":
            problem = edit_problem(pairs)
            if problem is not None:
                status = problem
            else:
                description = "custom " + str(edit_width) + "x" + str(edit_height)
                data = pairs_to_data(pairs, edit_width, edit_height, description)
                if action == "save":
                    path = save_puzzle(data)
                    puzzles.append(path)
                    puzzle_index = len(puzzles) - 1
                    status = "saved to puzzles/custom/" + path.name
                else:
                    status = PLAY_HELP
                new_board = Board(data)
                mode = "play"

        if new_board is not None:
            board = new_board
            terminals = get_terminals(board)
            layout = get_layout(board)
            paths = empty_paths(board)
            drawing = None
            solver = None
            solver_state = None
            paused = False
            if action == "next":
                status = PLAY_HELP

        ## step the solver
        if solver is not None and not paused:
            steps += SPEEDS[speed] * dt
            while steps >= 1 and solver is not None:
                steps -= 1
                start = time.perf_counter()
                state, nodes, result = next(solver)
                solve_time += time.perf_counter() - start
                if state is not None:
                    solver_state = state[0]
                if result == "no solution found":
                    ## don't leave the last dead end on screen, it looks like an answer
                    solver_state = board.get_tuple(board.get_matrix())
                if result != "searching":
                    solver = None

        ## text
        if mode == "edit":
            title = shown.description
            line = status
        else:
            title = board.description
            if solver is not None or solver_state is not None:
                if smart:
                    name = "smart dfs"
                else:
                    name = "naive dfs"
                if solver is not None:
                    result = "searching"
                line = name + " " + result + ": " + str(nodes) + " nodes, " + str(round(solve_time, 2)) + "s"
                line += "   speed: " + str(SPEEDS[speed]) + " nodes/s"
            else:
                line = status

        ## draw
        screen.fill(BACKGROUND)
        if mode == "edit":
            draw_board(screen, shown, shown_layout, shown.get_matrix(), [], get_terminals(shown))
        elif solver_state is not None:
            draw_board(screen, board, layout, solver_state, grid_links(board, solver_state), terminals)
        else:
            draw_board(screen, board, layout, paths_to_matrix(board, paths), path_links(paths), terminals)
        draw_text(screen, font, small_font, title, line)
        draw_buttons(screen, font, get_buttons(mode, solver is not None, paused, smart))
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
