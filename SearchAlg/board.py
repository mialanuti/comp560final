class Board:

    def __init__(self, data):
        self.description = data["description"]
        self.count = data["count"]
        self.width = data["width"]
        self.height = data["height"]
        self.data = data["data"]

    def get_matrix(self):
        matrix = []
        for i in range(self.width):
            column = []
            for j in range(self.height):
                column.append('.')
            matrix.append(column)
        for i in range(self.count):
            startx = self.data[i][0][0]
            starty = self.data[i][0][1]
            endx = self.data[i][1][0]
            endy = self.data[i][1][1]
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

    def to_string(self):
        matrix = self.get_matrix()
        ret = self.description + "\n\n"

        for j in range(self.height):
            row = ""
            for i in range(self.width):
                row += str(matrix[i][j]) + " "
            ret += row + "\n"

        return ret

    def check_for_win(self, state):
        moves = [(0,1),(0,-1),(1,0),(-1,0)]

        for i in range(self.width):
            for j in range(self.height):
                if state[i][j] == '.':
                    return False

        for c in range(self.count):
            color = c+1
            startx = self.data[c][0][0]
            starty = self.data[c][0][1]
            endx = self.data[c][1][0]
            endy = self.data[c][1][1]

            total = 0
            for i in range(self.width):
                for j in range(self.height):
                    if state[i][j] == color:
                        total += 1

            seen = set()
            seen.add((startx, starty))
            queue = [(startx, starty)]
            while len(queue) != 0:
                x, y = queue.pop()
                for dx, dy in moves:
                    nx = x + dx
                    ny = y + dy
                    if nx < 0 or ny < 0 or nx >= self.width or ny >= self.height:
                        continue
                    if state[nx][ny] == color and (nx, ny) not in seen:
                        seen.add((nx, ny))
                        queue.append((nx, ny))

            if (endx, endy) not in seen or len(seen) != total:
                return False

        return True

    def get_children(self, state):
        ##todo
        moves = [(0,1),(0,-1),(1,0),(-1,0)]
        return []