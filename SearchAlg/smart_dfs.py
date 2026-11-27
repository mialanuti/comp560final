from board import Board
import json
from pathlib import Path
import time
import copy

print("Booting up Flow Free solver... ")


PROJECT_ROOT = Path(__file__).resolve().parent.parent
# puzzle_path = PROJECT_ROOT / "puzzles" / "OfficialFlowFree" / "classic_5x5.json"
puzzle_path = PROJECT_ROOT / "puzzles" / "OfficialFlowFree" / "classic_5x5_level10.json"
# puzzle_path = PROJECT_ROOT / "puzzles" / "test_3x3.json"


## load board
with open(puzzle_path, "r") as file:
    data = json.load(file)
board = Board(data)

## print initial board
print(board.to_string())

## solve : DFS. returns a tuple that is the solution state or None.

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


    # go around perimeter once starting, dragging an endpoint until it hits obstacle or its other endpoint
        # if other endpoint, then record that, continue
        # note that start point might be between two endpoints, should go +1 through and keep curr and back through loops
    # add the matched endpoints according to the below rules

    #[N, E, S, W][Right, left, forward, back][c,r]
    moves = [
        [[1,0],  [-1,0], [0,-1], [0,1]],
        [[0,1],  [0,-1], [1,0],  [-1,0]],
        [[-1,0], [1,0],  [0,1],  [0,-1]],
        [[0,-1], [0,1],  [-1,0], [1,0]],
    ]

    # the only case where theres two options for a flow for a pair is if the same endpoint is the only two on the perimeter
    only = True
    connected = 0
    filled = 0
    state2 = copy.deepcopy(state[2])
    state3 = state[3].copy()
    stuck = False
    back2 = [[] for _ in state[2]]
    back3 = [[] for _ in state[2]]
    start = [None, None]
    initx = None
    inity = None

    onceNoneConnected = False


    # runs a max of count + 1 times around the perimeter (+1 in case a match is straddling the start)
    for j in range(len(state[2]) + 1):

        # perims changes at the end of every lap, and the old start can now be a wall
        # reach start again is never impossible, because fills after reaching start
            #if came from start, there must be a way to return to start even if it's retracing steps.
        #what we do need to do is pick a fresh starting point once we complete a lap.
        if(start == [None, None]):
            start[0] = None
            start[1] = None
            for m in range(len(perims)):
                for n in range(len(perims[m])):
                    if(perims[m][n] == 0 and start == [None, None]):
                        #this should be new start
                        start[0] = m
                        start[1] = n
                              
            #if can't find empty spot, break and let dfs finish
            if(start == [None,None]):
                break
            
            initx = None
            inity = None
            curr = '.'
            back = []
            back2 = [[] for _ in state[2]]
            back3 = [[] for _ in state[2]]
        elif(start[0] == x and start[1] == y):
            #ended at start, so connected nothing bc found no endpoints
            break
        elif(initx == x and inity == y):
            #ended at init, stuff might've been connected
            if(perims[initx][inity] == 1):
                #old init now connected, need a new init so need empty spot for start?
                start[0] = None
                start[1] = None
                for m in range(len(perims)):
                    for n in range(len(perims[m])):
                        if(perims[m][n] == 0 and start == [None,None]):
                            #this should be new start
                            start[0] = m
                            start[1] = n
                  
                #if can't find empty spot, break and let dfs finish
                if(start[0]== None):
                    break

                initx = None
                inity = None
                curr = '.'
                back = []
                back2 = [[] for _ in state[2]]
                back3 = [[] for _ in state[2]]
            else:
                #can just keep same init, start can be init.
                start[0] = initx
                start[1] = inity
                #can keep curr and back if have something bc need to check if it finishes up at init where we stay
                temp = []
                if(curr != '.'):
                    temp = back2[curr-1].copy()
                back2 = [[] for _ in state[2]]
                if(curr != '.'):
                    back2[curr-1] = temp.copy()
                back3 = [[] for _ in state[2]]

        #heading i: 0=N, 1=E, 2=S, 3=W
        i = 1

        # begin one step behind start so the first move lands on it
        #todo start is in corner w left and top blocked, if down an option try. else right? but then it skips start hmm
        x = start[0] + moves[i][3][0]
        y = start[1] + moves[i][3][1]
        

        around = False
        steps = 0
        max_steps = 4 * len(perims) * len(perims[0]) + 8      # safety net, a lap never needs this many
        changed = False

        while not around:

            steps += 1
            if steps > max_steps:
                stuck = True
                break

            # wall follower: try left, straight, right, back and take the first cell that is
            # in bounds and not a wall. (the old rule only ever turned clockwise, so it could
            # not follow a boundary that bends the other way and got trapped in pockets)

            def oob(x,y):
                #returns true if out of bounds
                return (((x) >= len(perims)) or ((x) < 0) or ((y) >= len(perims[0])) or ((y) < 0))
        
            #MOVEMENT: move one square and update heading
            if (oob(x+moves[i][1][0],y+moves[i][1][1]) or (perims[x+moves[i][1][0]][y+moves[i][1][1]] == 1)):
                #wall on left, still following wall
                if ((not oob(x+moves[i][2][0],y+moves[i][2][1])) and perims[x+moves[i][2][0]][y+moves[i][2][1]] == 0):
                    #Can move forwards, do that.
                    x += moves[i][2][0]
                    y += moves[i][2][1]
                    #heading i stays same
                elif ((not oob(x+moves[i][0][0],y+moves[i][0][1])) and perims[x+moves[i][0][0]][y+moves[i][0][1]] == 0):
                    #Can't move forwards but can move right, do that.
                    x += moves[i][0][0]
                    y += moves[i][0][1]
                    i += 1
                    if(i > 3):
                        i = 0
                elif ((not oob(x+moves[i][3][0],y+moves[i][3][1])) and perims[x+moves[i][3][0]][y+moves[i][3][1]] == 0):
                    #Can't move right or forwards but can move backwards, do that
                    x += moves[i][3][0]
                    y += moves[i][3][1]
                    if(i < 2):
                        i += 2
                    else: 
                        i -= 2
                else:
                    #wacky edge case, 1 empty square. we will just return og.
                    stuck = True
                    break
            else:
                #wall not left, move left and turn to heading left
                x += moves[i][1][0]
                y += moves[i][1][1]
                i -= 1
                if(i < 0):
                    i = 3

            #finished movement, now we do checks for start
            # lap is over when walker is back in start. set initial if unset so far.
            if initx == None and inity == None:
                #start unset, still need to set
                if ((matrix[x][y] != '.') and (
                    (x == state[2][matrix[x][y]-1][0][0] and
                    y == state[2][matrix[x][y]-1][0][1])
                    or
                    (x == state[2][matrix[x][y]-1][1][0] and
                    y == state[2][matrix[x][y]-1][1][1])
                )):
                    #at an endpoint, so we set start here.
                    initx = x
                    inity = y
                    initi = i
                elif (start[0] == x and start[1] == y and steps > 1):
                    #back around without an endpoint, so return
                    around = True
            elif (initx == x and inity==y and initi==i and steps > 1):
                #at start
                around = True

            #if not around: #used to be if not around but i think this processing should happen every time? or does this cause init to be processed twice?
            if True:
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

            # else: used to be else but replaced after change on line 217 w/ no if not around
            if around:
                #LAP COMPLETED
                # work backwards making them == curr and updating perims accordingly
                for k in range(len(back2)):
                    if (len(back2[k]) > 0) and ((k+1) != curr):
                        if not (len(back3[k]) > 0):
                            # can't connect if two possible routes between the endpoints. note that back[0] is start and back[last] is final clockwise
                            # only can know if one of the endpoints is one away from a corner, todo
                                # find which side perim is on, could be diagonal only disregard, check +2 and -2 along perim to see if perims is 1, if it is, thats a corner
                                # even without this working the alg still works just not as well, will develop this part later
                                # so can only connect if no back3
                            for s in back2[k]:
                                if matrix[s[0]][s[1]] == '.':
                                    filled += 1
                                elif matrix[s[0]][s[1]] != k+1:
                                    #already filled by something else, perims failed. potentially impossible puzzle indicator
                                    return state
                                matrix[s[0]][s[1]] = k + 1
                                perims[s[0]][s[1]] = 1

                            state3.add(k)  # actually unnecessary bc it would add them in check for win too, but doesn't hurt
                            changed = True
                            onceNoneConnected = False

                            #todo delete this just for debugging
                            print("perims filled: ")
                            print(k+1)

                            # update flow endpoints to be adjacent in state2, one should be the second to last filled and one should be endpoint (last filled)
                            # with new check for win, they should both be the endpoint so both last filled
                            last_filled_x = back2[k][len(back2[k])-1][0]
                            last_filled_y = back2[k][len(back2[k])-1][1]
                            state2[k][0] = [last_filled_x, last_filled_y]
                            state2[k][1] = [last_filled_x, last_filled_y]

                if not changed:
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

            # not calling skip_perimeter_connections anymore, it can fill in paths that aren't in the real solution
            # (smallest case is a 3x3) and then the puzzle can't be solved. could still use the perimeter idea to order moves
            currper = skip_perimeter_connections(curr)
            #currper = curr

            if board.check_for_win(currper):
                print("Total states:", states_explored)
                print("Runtime:", time.time() - start_time)
                return currper

            for child in board.get_smart_children(currper):
                if get_state_key(child) not in visited:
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