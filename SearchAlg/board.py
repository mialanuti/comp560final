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

    def to_string(self):
        matrix = self.get_matrix()
        ret = self.description + "\n\n"

        for j in range(self.height):
            row = ""
            for i in range(self.width):
                row += str(matrix[i][j]) + " "
            ret += row + "\n"

        return ret

    def check_for_win(self, matrix):
        ##todo
        return True

    def get_children(self, matrix):
        ##todo
        moves = [(0,1),(0,-1),(1,0),(-1,0)]
        return [self.board]