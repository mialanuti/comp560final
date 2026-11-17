import copy

class Board:

    def __init__(self, data):
        self.description = data["description"]
        self.count = data["count"]
        self.width = data["width"]
        self.height = data["height"]
        self.data = data["data"]

    def get_data(self):
        return self.data

    def get_matrix(self, data = None, count = None, width = None, height = None):
        if data is None:
            data = self.data
        if count is None:
            count = self.count
        if width is None:
            width = self.width
        if height is None:
            height = self.height
        matrix = []
        for i in range(width):
            column = []
            for j in range(height):
                column.append('.')
            matrix.append(column)
        for i in range(count):
            startx = data[i][0][0]
            starty = data[i][0][1]
            endx = data[i][1][0]
            endy = data[i][1][1]
            matrix[startx][starty] = i+1
            matrix[endx][endy] = i+1
        return matrix

    def get_tuple(self, matrix=None):
        if matrix is None:
            matrix = self.get_matrix()
        columns = []
        for column in matrix:
            columns.append(tuple(column))
        return tuple(columns)

    def to_string(self, tuple=None):
        t = tuple
        if tuple is None:
            t = self.get_tuple()
        ret = self.description + "\n\n"

        for j in range(self.height):
            row = ""
            for i in range(self.width):
                row += str(t[i][j]) + " "
            ret += row + "\n"

        return ret

    def check_for_win(self, state):

        moves = [(0,1),(0,-1),(1,0),(-1,0)]
        
        if(state[1] != (self.width * self.height - (self.count * 2))):
            return False
        flows = state[2]
        for i in range(self.count):
            #win if flow0 xy = flow1 xy or flow0xy = initial1xy or flow1xy = initial0xy
            #loss if flow0 xy != flow1 xy and flow0xy != initial1xy and flow1xy != initial0xy
            #need to check adjaceny instead tho
            this = False

            # get_smart_children finishes a color by moving its end onto the other dot, so both ends are the same cell
            if list(flows[i][0]) == list(flows[i][1]):
                this = True

            for j in range(len(moves)):
                fx = flows[i][0][0] + moves[j][0]
                fy = flows[i][0][1] + moves[j][1]
                #check boundaries
                if (0 <= fx and fx < self.width and 0<=fy and fy<self.height):
                    #check if first flow makes this move if it's at second flow (bc all moves don't need to also check other way)
                    if ((fx == flows[i][1][0]) and (fy == flows[i][1][1])):
                        this = True
                        state[3].add(i)
            
            if not this:
                return False
            
        return True

    # def check_for_win_og(self, state):
    #     moves = [(0,1),(0,-1),(1,0),(-1,0)]

    #     for i in range(self.width):
    #         for j in range(self.height):
    #             if state[i][j] == '.':
    #                 return False

    #     for c in range(self.count):
    #         color = c+1
    #         startx = self.data[c][0][0]
    #         starty = self.data[c][0][1]
    #         endx = self.data[c][1][0]
    #         endy = self.data[c][1][1]

    #         total = 0
    #         for i in range(self.width):
    #             for j in range(self.height):
    #                 if state[i][j] == color:
    #                     total += 1

    #         seen = set()
    #         seen.add((startx, starty))
    #         queue = [(startx, starty)]
    #         while len(queue) != 0:
    #             x, y = queue.pop()
    #             for dx, dy in moves:
    #                 nx = x + dx
    #                 ny = y + dy
    #                 if nx < 0 or ny < 0 or nx >= self.width or ny >= self.height:
    #                     continue
    #                 if state[nx][ny] == color and (nx, ny) not in seen:
    #                     seen.add((nx, ny))
    #                     queue.append((nx, ny))

    #         if (endx, endy) not in seen or len(seen) != total:
    #             return False

    #     return True


    #this is O(R+C) time eek
    def set_cell(self, grid: tuple[tuple, ...], r: int, c: int, val) -> tuple[tuple, ...]:
        new_row = grid[r][:c] + (val,) + grid[r][c + 1:]
        return grid[:r] + (new_row,) + grid[r + 1:]

    #time complexity NOT great i fear
    #need to make optimized version, that sorts by most optimal move
    def get_children(self, state):
        ##todo
        moves = [(0,1),(0,-1),(1,0),(-1,0)]
        kids = []

        for i in range(self.count):
            if i not in state[3]:
                #for each color, check both its flow endpoints, see if they can travel a valid direction, and if so, add to kids
                for k in range(2):
                    for j in range(4):
                        nx = state[2][i][k][0] + moves[j][0]
                        ny = state[2][i][k][1] + moves[j][1]
                        #check boundaries
                        if 0 <= nx and nx < self.width and 0 <= ny and ny < self.height:
                            if state[0][nx][ny] == '.' :
                                #valid move
                                new = self.set_cell(state[0], nx, ny, (i+1))

                                #edit flow, same flow but [i][k] = [og+moves][og+moves]
                                newflow = copy.deepcopy(state[2])
                                newflow[i][k][0] = nx
                                newflow[i][k][1] = ny
                                kids.append((new, state[1]+1, newflow, state[3].copy()))

        return kids

    # helper functions for get smart children
    def count_options(self, grid, flows, i):
        moves = [(0,1),(0,-1),(1,0),(-1,0)]
        options = 0
        for k in range(2):
            x, y = flows[i][k]
            for dx, dy in moves:
                nx, ny = x + dx, y + dy
                if 0 <= nx < self.width and 0 <= ny < self.height and grid[nx][ny] == '.':
                    options += 1
        return options


    def score(self, child, i):
        grid, depth, flows, done = child
        # if the move connects the dots => given highest score +inf
        if i in done:
            return float('inf')
        (ax, ay), (bx, by) = flows[i]
        dist = abs(ax - bx) + abs(ay - by)
        options = self.count_options(grid, flows, i)
        # calculate cost with manhattan distance + number of options of available
        # sign reversed so that lowest cost = first to get popped off the stack
        return -(self.W_DIST * dist + self.W_MOVES * options)



    def get_smart_children(self, state):
        # flows[i][0] is the end that moves, flows[i][1] stays on the other dot
        # a color is finished when its moving end steps onto its other dot
        # growing from one end only means we don't reach the same board in a bunch of different orders
        moves = [(0,1),(0,-1),(1,0),(-1,0)]
        grid, filled, flows, done = state

        best = None
        best_moves = None
        for i in range(self.count):
            if i in done:
                continue
            options = []
            x, y = flows[i][0]
            for dx, dy in moves:
                nx, ny = x + dx, y + dy
                if 0 <= nx < self.width and 0 <= ny < self.height:
                    if grid[nx][ny] == '.' or [nx, ny] == list(flows[i][1]):
                        options.append((nx, ny))

            # some color is stuck so this whole state is dead (h = infinity), no point searching under it
            if len(options) == 0:
                return []

            # only branch on the color with the fewest moves (most constrained)
            # if it has 1 move this is a forced move and we don't branch at all
            if best is None or len(options) < len(best_moves):
                best = i
                best_moves = options

        if best is None:
            return []

        smart_kids = []
        for nx, ny in best_moves:
            newflow = copy.deepcopy(flows)
            newflow[best][0] = [nx, ny]
            newdone = done.copy()
            if [nx, ny] == list(flows[best][1]):
                # stepped onto its own other dot, color is done and no new cell got filled
                newdone.add(best)
                smart_kids.append((grid, filled, newflow, newdone))
            else:
                new = self.set_cell(grid, nx, ny, (best+1))
                smart_kids.append((new, filled+1, newflow, newdone))

<<<<<<< HEAD
        for i in range(self.count):
            if i in state[3]:
                continue                            
            for k in range(2):
                for dx, dy in moves:
                    nx = state[2][i][k][0] + dx
                    ny = state[2][i][k][1] + dy
                    if not (0 <= nx < self.width and 0 <= ny < self.height):
                        continue                          
                    if state[0][nx][ny] != '.':
                        continue                    

                    new = self.set_cell(state[0], nx, ny, i + 1)
                    newflow = copy.deepcopy(state[2])
                    newflow[i][k][0] = nx
                    newflow[i][k][1] = ny

                    done = state[3].copy()
                    (ax, ay), (bx, by) = newflow[i]
                    if abs(ax - bx) + abs(ay - by) == 1:
                        done.add(i)                     
                    elif self.count_options(new, newflow, i) == 0:
                        continue                     

                    child = (new, state[1] + 1, newflow, done)
                    smart_kids.append((self.score(child, i), child))

        smart_kids.sort(key=lambda pair: pair[0])         
        return smart_kids



        
=======
        # dfs pops from the end so finishing a color gets tried first
        smart_kids.sort(key=lambda kid: len(kid[3]))
        return smart_kids
>>>>>>> b561939a252a3e337eb68b69abb687a1caa4d754
