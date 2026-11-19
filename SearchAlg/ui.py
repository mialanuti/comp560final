import sys
import json
import time
from pathlib import Path
import pygame
from board import Board

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PUZZLE_DIR = PROJECT_ROOT / "puzzles"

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

SPEEDS = [1, 3, 10, 30, 100, 300, 1000, 5000]

moves = [(0,1),(0,-1),(1,0),(-1,0)]

PLAY_HELP = "draw paths with the mouse, or press solve"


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
    return hasattr(board, "get_smart_children")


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

    if cell in path:
        paths[drawing] = path[:path.index(cell)+1]
        return

    if is_complete(board, path, drawing):
        return
    if cell in terminals and terminals[cell] != drawing:
        return

    other, k = find_in_paths(paths, cell)
    if other is not None:
        paths[other] = paths[other][:k]

    path.append(cell)


def get_state_key(state):
    flows = []
    for flow in state[2]:
        flows.append((tuple(flow[0]), tuple(flow[1])))
    return (state[0], tuple(flows), frozenset(state[3]))

def dfs_steps(board, smart):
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

def get_buttons(solving, paused, smart):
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
        [("previous puzzle", "prev"), (solver_label, "solver"), ("next puzzle", "next")]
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
        buttons = get_buttons(solver is not None, paused, smart)

        action = None
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_r:
                    action = "reset"
                elif event.key == pygame.K_s or event.key == pygame.K_SPACE:
                    action = "solve"
                elif event.key == pygame.K_MINUS:
                    action = "slower"
                elif event.key == pygame.K_EQUALS or event.key == pygame.K_PLUS:
                    action = "faster"
                elif event.key == pygame.K_n or event.key == pygame.K_RIGHT:
                    action = "next"
                elif event.key == pygame.K_p or event.key == pygame.K_LEFT:
                    action = "prev"
                elif event.key == pygame.K_m:
                    action = "solver"

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for rect, label, button_action in buttons:
                    if rect.collidepoint(event.pos):
                        action = button_action
                cell = cell_at(board, layout, event.pos)
                if cell is not None and solver is None:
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
        elif action == "next" or action == "prev":
            if action == "next":
                puzzle_index = (puzzle_index + 1) % len(puzzles)
            else:
                puzzle_index = (puzzle_index - 1) % len(puzzles)
            new_board = load_board(puzzles[puzzle_index])

        if new_board is not None:
            board = new_board
            terminals = get_terminals(board)
            layout = get_layout(board)
            paths = empty_paths(board)
            drawing = None
            solver = None
            solver_state = None
            paused = False
            status = PLAY_HELP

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
                    solver_state = board.get_tuple(board.get_matrix())
                if result != "searching":
                    solver = None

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

        screen.fill(BACKGROUND)
        if solver_state is not None:
            draw_board(screen, board, layout, solver_state, grid_links(board, solver_state), terminals)
        else:
            draw_board(screen, board, layout, paths_to_matrix(board, paths), path_links(paths), terminals)
        draw_text(screen, font, small_font, title, line)
        draw_buttons(screen, font, get_buttons(solver is not None, paused, smart))
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
