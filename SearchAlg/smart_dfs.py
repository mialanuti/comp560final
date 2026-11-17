from board import Board
import json
from pathlib import Path
import time
import copy

PROJECT_ROOT = Path(__file__).resolve().parent.parent

## solve : DFS. returns (solution state or None, states explored, seconds)

def skip_perimeter_connections(board, state):
    matrix = [list(row) for row in state[0]]
    perims = []

    # 0 for non, 1 for wall
    for x in range(len(matrix)):
        column = []
        for y in range(len(matrix[x])):
            if matrix[x][y] != '.' and matrix[x][y] - 1 in state[3]:
                column.append(1)
            else:
                column.append(0)
        perims.append(column)


    # go around perimeter once starting, dragging an endpoint until it hits obstacle or its other endpoint
        # if other endpoint, then record that, continue
        # note that start point might be between two endpoints, should go +1 through and keep curr and back through loops
    # add the matched endpoints according to the below rules

    W = len(perims)
    H = len(perims[0])

    dir = [[1,0], [0,1], [-1,0], [0,-1]]

    # border cells in clockwise order. the number is the heading that keeps the outside wall
    # on the walker's LEFT (top row -> right, right column -> down, bottom row -> left, left column -> up)
    ring = (
        [(x, 0, 0) for x in range(W)] +
        [(W - 1, y, 1) for y in range(1, H)] +
        [(x, H - 1, 2) for x in range(W - 2, -1, -1)] +
        [(0, y, 3) for y in range(H - 2, 0, -1)]
    )

    # the only case where theres two options for a flow for a pair is if the same endpoint is the only two on the perimeter
    only = True
    connected = 0
    filled = 0
    state2 = copy.deepcopy(state[2])
    state3 = state[3].copy()
    stuck = False
    back2 = [[] for _ in state[2]]
    back3 = [[] for _ in state[2]]
    start = None


    # runs a max of count + 1 times around the perimeter (+1 in case a match is straddling the start)
    for j in range(len(state[2]) + 1):

        # perims changes at the end of every lap, and the old start can now be a wall
        # (which made "reach start again" impossible), so pick the start fresh each lap
        if(start != None) and (perims[start[0]][start[1]] == 0):
                #old start still works
                #clear back 2 except for if curr is a value
                temp = []
                if(curr != '.'):
                    temp = back2[curr-1].copy()
                back2 = [[] for _ in state[2]]
                if(curr != '.'):
                    back2[curr-1] = temp.copy()
                back3 = [[] for _ in state[2]]
        else: 
            start = None
            
            for rx, ry, ri in ring:
                if perims[rx][ry] == 0:
                    start = [rx, ry]
                    i = ri
                    break

            if start is None:
                # border is full, leave it to DFS to solve rest
                break

            curr = '.'
            back = []
            back2 = [[] for _ in state[2]]
            back3 = [[] for _ in state[2]]

        # begin one step behind start so the first move lands on it
        x = start[0] - dir[i][0]
        y = start[1] - dir[i][1]

        connected = 0
        around = False
        steps = 0
        ref = None
        max_steps = 4 * W * H + 8      # safety net, a lap never needs this many
        onceNoneConnected = False

        while not around:
            steps += 1
            if steps > max_steps:
                stuck = True
                break

            # wall follower: try left, straight, right, back and take the first cell that is
            # in bounds and not a wall. (the old rule only ever turned clockwise, so it could
            # not follow a boundary that bends the other way and got trapped in pockets)
            for t in (3, 0, 1, 2):
                d = (i + t) % 4
                nx = x + dir[d][0]
                ny = y + dir[d][1]
                if 0 <= nx < W and 0 <= ny < H and perims[nx][ny] != 1:
                    x, y, i = nx, ny, d
                    break

            # lap is over when the walker is back in the state (cell + heading) it was in after
            # its first real step. start itself is processed at the beginning and at the end.
            if steps == 2:
                ref = (x, y, i)
            elif steps > 2 and (x, y, i) == ref:
                around = True

            if not around:

                if curr == '.' and matrix[x][y] != '.':
                    if (
                        (x == state[2][matrix[x][y]-1][0][0] and
                         y == state[2][matrix[x][y]-1][0][1])
                        or
                        (x == state[2][matrix[x][y]-1][1][0] and
                         y == state[2][matrix[x][y]-1][1][1])
                    ):
                        # checks if its an endpoint
                        curr = matrix[x][y]
                        back = [[x, y]]

                elif curr != '.' and matrix[x][y] != '.':
                    if (
                        (x == state[2][curr-1][0][0] and
                         y == state[2][curr-1][0][1])
                        or
                        (x == state[2][curr-1][1][0] and
                         y == state[2][curr-1][1][1])
                    ):
                        # matches the endpoint
                        path = back + [[x, y]]

                        if len({(c[0], c[1]) for c in path}) != len(path):
                            # the boundary went into a dead end and came back out, so there is no
                            # simple path along it. don't connect, restart from this endpoint
                            back = [[x, y]]
                        else:
                            back = path

                            if len(back2[curr-1]) != 0:
                                back3[curr-1] = back.copy()
                            else:
                                back2[curr-1] = back.copy()

                            back = []
                            connected += 1

                    else:
                        if (
                            (x == state[2][matrix[x][y]-1][0][0] and
                             y == state[2][matrix[x][y]-1][0][1])
                            or
                            (x == state[2][matrix[x][y]-1][1][0] and
                             y == state[2][matrix[x][y]-1][1][1])
                        ):
                            # checks if its an endpoint
                            curr = matrix[x][y]
                            back = [[x, y]]
                        else:
                            curr = '.'
                            back = []

                else:
                    if curr != '.':
                        back.append([x, y])

            else:
                # work backwards making them == curr and updating perims accordingly
                for k in range(len(back2)):
                    if (len(back2[k]) > 0) and ((k+1) != curr):
                        if len(back3[k]) > 0:
                            # two possible routes between the endpoints. note that back[0] is start and back[last] is final clockwise
                            # only can know if one of the endpoints is one away from a corner, todo
                                # find which side perim is on, could be diagonal only disregard, check +2 and -2 along perim to see if perims is 1, if it is, thats a corner
                                # even without this working the alg still works just not as well, will develop this part later
                                # if can't connect them, connected -2
                            connected -= 2

                        else:
                            for s in back2[k]:
                                if matrix[s[0]][s[1]] == '.':
                                    filled += 1
                                matrix[s[0]][s[1]] = k + 1
                                perims[s[0]][s[1]] = 1

                            state3.add(k)  # actually unnecessary bc it would add them in check for win too, but doesn't hurt

                            # update flow endpoints to be adjacent in state2, one should be the second to last filled and one should be endpoint (last filled)
                            # with new check for win, they should both be the endpoint so both last filled
                            last_filled_x = back2[k][len(back2[k])-1][0]
                            last_filled_y = back2[k][len(back2[k])-1][1]
                            state2[k][0] = [last_filled_x, last_filled_y]
                            state2[k][1] = [last_filled_x, last_filled_y]

                if connected == 0:
                    # if didn't connect anything, twice in a row, should return
                    if(onceNoneConnected):
                        return (
                            board.get_tuple(matrix),
                            state[1] + filled,
                            state2,
                            state3
                        )
                    else: 
                        onceNoneConnected = True

                connected = 0

        if stuck:
            break

    # convert final back to tuple
    return (
        board.get_tuple(matrix),
        state[1] + filled,
        state2,
        state3
    )


def get_state_key(state):
    return (
        state[0],
        tuple(
            tuple(tuple(endpoint) for endpoint in flow)
            for flow in state[2]
        ),
        frozenset(state[3])
    )


def dfs(board, max_expanded=None, verbose=True):

    stack = []
    visited = set()
    states_explored = 0
    start_time = time.perf_counter()

    ## stack will have: tuple, cells filled in, flow starting points, completed flows set
    stack.append((board.get_tuple(), 0, board.get_data(), set()))

    while len(stack) != 0:
        ## stop if we hit the cap (counts as unsolved)
        if max_expanded is not None and states_explored >= max_expanded:
            break

        curr = stack.pop()
        curr_key = get_state_key(curr)

        if curr_key not in visited:
            visited.add(curr_key)
            states_explored += 1

            if verbose and states_explored % 10000 == 0:
                print("States explored:", states_explored)
                print("Time:", round(time.perf_counter() - start_time, 2))

            # not calling skip_perimeter_connections anymore, it can fill in paths that aren't in the real solution
            # (smallest case is a 3x3) and then the puzzle can't be solved. could still use the perimeter idea to order moves
            currper = skip_perimeter_connections(board, curr)
            #currper = curr

            if board.check_for_win(currper):
                return currper, states_explored, time.perf_counter() - start_time

            for child in board.get_smart_children(currper):
                if get_state_key(child) not in visited:
                    stack.append(child)

    return None, states_explored, time.perf_counter() - start_time


if __name__ == "__main__":
    print("Booting up Flow Free solver... ")

    # puzzle_path = PROJECT_ROOT / "puzzles" / "OfficialFlowFree" / "classic_5x5.json"
    puzzle_path = PROJECT_ROOT / "puzzles" / "OfficialFlowFree" / "mania_6x6.json"
    # puzzle_path = PROJECT_ROOT / "puzzles" / "test_3x3.json"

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