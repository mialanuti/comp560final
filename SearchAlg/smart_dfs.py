from board import Board
import json
from pathlib import Path
import time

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
    matrix = [list(row) for row in state]
    perims = []

    #0 for non, 1 for wall
    for i in len(matrix):
        col = []
        for j in len(matrix[i]):
            if(matrix[i][j] in state[3]):
                col.append(1)
            else:
                col.append(0)
        perims.append(col)

    # go around perimeter once each direction starting , dragging an endpoint until it hits obstacle or its other endpoint
        # if other endpoint, then record that, continue
        # start in upper right, however remember there might not be an upper right
    # add the matched endpoints according to the below rules
    # the only case where theres two options is if the same endpoint is the only two on the perimeter
    
    x=0
    y=0

    while(perims[x][y]==1):
        x+=1
        y+=1

    first = True
    # the only case where theres two options is if the same endpoint is the only two on the perimeter
    only = True
    dir = [[1,0],[0,-1],[-1,0],[0,1]]
    curr = matrix[x][y]
    i = 0

    #travel clockwise
    while((x != 0 and y != 0) or first):
        first = False

        x += dir[i][0]
        y += dir[i][1]

        if(perims[x][y] == 1):
            x -= dir[i][0]
            y -= dir[i][1]

            i += 1
            if(i == 4): i = 0
        if(matrix[x][y] != '.'):
            if(x == state[2][curr-1][0][0] and y == state[2][curr-1][0][1]) or (x == state[2][curr-1][1][0] and y == state[2][curr-1][1][1]):
                #matches the endpoint
                 # todo if only match so far, keep going around see if you get back to it, if so no perimeter can be changed unless one point one away from corner in which case do that direction, return state[0]
                    
                # todo work backwords making them == curr and updating perims accordingly
                
                curr = '.'
            else:
                if(x == state[2][matrix[x][y]-1][0][0] and y == state[2][matrix[x][y]-1][0][1]) or (x == state[2][matrix[x][y]-1][1][0] and y == state[2][matrix[x][y]-1][1][1]):
                    #checks if its an endpoint
                    curr = matrix[x][y]
                else:
                    curr = '.'
    
    # convert final back to tuple
    return board.get_tuple(matrix)

def dfs(board):

    stack = []
    visited = set()
    states_explored = 0
    start_time = time.time()

    ##stack will have:tuple, depth, flow starting points, completed flows set
    stack.append((board.get_tuple(),0,board.get_data(),set()))

    while len(stack) != 0:
        curr = stack.pop()

        if curr[0] not in visited:
            states_explored += 1

            if states_explored % 10000 == 0:
                print("States explored:", states_explored)
                print("Time:", round(time.time() - start_time, 2))
            
            visited.add(curr[0])
            if board.check_for_win(curr):
                print("Total states:", states_explored)
                print("Runtime:", time.time() - start_time)
                return curr

            for child in board.get_children(skip_perimeter_connections(curr)):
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