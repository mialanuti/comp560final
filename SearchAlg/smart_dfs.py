
from board import Board
import json
from pathlib import Path
import time
import copy

print("Booting up Flow Free solver... ")


PROJECT_ROOT = Path(__file__).resolve().parent.parent
puzzle_path = PROJECT_ROOT / "puzzles" / "OfficialFlowFree" / "classic_5x5.json"

## load board
with open(puzzle_path, "r") as file:
    data = json.load(file)
board = Board(data)

## print initial board
print(board.to_string())

## solve : DFS. returns a tuple that is the solution state or None.

##todo
def skip_perimeter_connections(state):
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

    print(board.to_string(perims))

    # go around perimeter once each direction starting, dragging an endpoint until it hits obstacle or its other endpoint
        # if other endpoint, then record that, continue
        # start in upper right, however remember there might not be an upper right
    # add the matched endpoints according to the below rules

    x = 0
    y = 0

    while True:
        # diagonal is full, leave it to DFS to solve rest
        if x >= len(perims) or y >= len(perims[0]):
            return state

        if perims[x][y] == 0:
            break

        x += 1
        y += 1

    start = [x, y]
    # move left one so now first loop starts at the actual start
    x -= 1

    # the only case where theres two options is if the same endpoint is the only two on the perimeter
    only = True
    back = []
    back2 = []
    back3 = []

    for j in range(len(state[2])):
        back2.append([])
        back3.append([])

    dir = [[1,0], [0,1], [-1,0], [0,-1]]
    curr = '.'
    # need to add checks if curr i is endpoint, or just move left one here
    i = 0
    connected = 0
    filled = 0
    state2 = copy.deepcopy(state[2])
    state3 = state[3].copy()

    # runs a max of count + 1 times around the perimeter (+1 in case a match is straddling the start)
    for j in range(len(state[2]) + 1):
        around = False
        first = True

        while not around:
            x += dir[i][0]
            y += dir[i][1]

            while True:

                # Check bounds before accessing perims[x][y]
                if (0 <= x < len(perims) and 0 <= y < len(perims[0])):
                    if perims[x][y] != 1:
                        break

                # Backtrack to previous position
                x -= dir[i][0]
                y -= dir[i][1]

                # Change direction
                i = i + 1
                if i == 4:
                    i = 0

                # Move in the new direction
                x += dir[i][0]
                y += dir[i][1]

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
                    back.append([x, y])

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

            if x == start[0] and y == start[1]:
                if first:
                    first = False
                else:
                    # if back
                    around = True

                    # work backwards making them == curr and updating perims accordingly
                    for k in range(len(back2)):
                        if len(back2[k]) > 0:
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
                                last_filled_x = back2[k][len(back2[k])-1][0]
                                last_filled_y = back2[k][len(back2[k])-1][1]
                                state2[k][0] = [last_filled_x, last_filled_y]
                                state2[k][1] = [
                                    back2[k][len(back2[k])-2][0],
                                    back2[k][len(back2[k])-2][1]
                                ]

                    if connected == 0:
                        # if didn't connect anything
                        return (
                            board.get_tuple(matrix),
                            state[1] + filled,
                            state2,
                            state3
                        )

                    connected = 0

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


def dfs(board):

    stack = []
    visited = set()
    states_explored = 0
    start_time = time.time()

    ## stack will have: tuple, cells filled in, flow starting points, completed flows set
    stack.append((board.get_tuple(), 0, board.get_data(), set()))

    while len(stack) != 0:
        curr = stack.pop()
        curr_key = get_state_key(curr)

        if curr_key not in visited:
            visited.add(curr_key)
            states_explored += 1

            if states_explored % 10000 == 0:
                print("States explored:", states_explored)
                print("Time:", round(time.time() - start_time, 2))

            if board.check_for_win(curr):
                print("Total states:", states_explored)
                print("Runtime:", time.time() - start_time)
                return curr

            for child in board.get_children(skip_perimeter_connections(curr)):
                if get_state_key(child) not in visited:
                    stack.append(child)

    print("Total states:", states_explored)
    print("Runtime:", time.time() - start_time)

    return None


# solution = dfs(board)

# ## return solution
# print("\n Solution: \n\n")
# if solution is None:
#     print("no solution found")
# else:
#     print(board.to_string(solution[0]))


test = skip_perimeter_connections(
    (board.get_tuple(), 0, board.get_data(), set())
)

print("Original:")
print(board.to_string())

print("After perimeter pruning:")
print(board.to_string(test[0]))

print("Cells filled:", test[1])
print("Completed:", test[3])
print("Endpoints:", test[2])
