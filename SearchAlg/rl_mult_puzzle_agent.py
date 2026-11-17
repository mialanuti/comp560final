import random
from collections import defaultdict, deque


DIRECTIONS = ((0, 1), (0, -1), (1, 0), (-1, 0))


#this function checks if there a group of empty squares that none of my unfinished colored paths can reach
#this doesnt account for same colors connecting, just that there is a CHANCE for a color to connect
#the connect function accounts for this difference
def count_stranded_regions(board, state):

    grid, filled, tips, completed = state

    visited = set()
    stranded = 0

    directions = [(0, 1), (0, -1), (1, 0), (-1, 0)]

    #we will put locations of unfinished endpoints in this set
    active_tips = set()

    #this adds all active tips to active tips set
    for i in range(board.count):
        if i not in completed:
            for point in tips[i]:
                active_tips.add(tuple(point))
    #finds empty square that hasnt been visited yet
    for x in range(board.width):
        for y in range(board.height):

            if grid[x][y] != '.' or (x, y) in visited:
                #jumps to next iteration
                continue
            #creates queue and puts x,y in it
            queue = deque([(x, y)])
            visited.add((x, y))

            #starts with the assumption that it will not be reachable from its endpoint and that it IS stranded
            reachable_from_tip = False

            while queue:
                #removes first or leftmost element from queue and sets each coordinate to cx, cy
                cx, cy = queue.popleft()

                #this loop finds the neighboring four directions 
                for dx, dy in directions:
                    nx, ny = cx + dx, cy + dy
                    
                    #makes sure neighbors are in bounds
                    if not (0 <= nx < board.width and
                            0 <= ny < board.height):
                        continue

                    #this means at least one unfinished colored endpoint touching this empty region was found
                    if (nx, ny) in active_tips:
                        reachable_from_tip = True
                    #adds neighbor squares to queue to be examined
                    if (grid[nx][ny] == '.' and
                            (nx, ny) not in visited):
                        visited.add((nx, ny))
                        queue.append((nx, ny))

            if not reachable_from_tip:
                stranded += 1

    return stranded


def state_key(state):
    """this is like a snapshot of each board at a current point in time, with each additional move"""
    grid, _filled, tips, completed = state
    return (tuple(tuple(col) for col in grid),
            tuple(tuple(tuple(point) for point in pair) for pair in tips),
            frozenset(completed))


def fresh_start(board):
    """when the AI finishes an attempt, it needs to reset the board but it keeps the q table scores"""
    return (board.get_tuple(), 0,
            [[list(point) for point in pair] for pair in board.get_data()], set())


def is_win(board, state):
    """this calls the check_for_win function."""
    grid, filled, tips, completed = state
    return bool(board.check_for_win((grid, filled, tips, set(completed))))

#can a color reach its endpoint in a given state
def can_connect(board, state, color):
    grid, _filled, tips, completed = state
    
    if color in completed:
        return True

    start = tuple(tips[color][0])
    end = tuple(tips[color][1])
    #puts first colored endpoint in queue
    queue = deque([start])
    visited = {start}

    while queue:
        x, y = queue.popleft()
        if (x, y) == end:
            return True
        for dx, dy in DIRECTIONS:
            nx, ny = x + dx, y + dy
            nxt = (nx, ny)
            if not (0 <= nx < board.width and 0 <= ny < board.height):
                continue
            if nxt in visited:
                continue
            if nxt == end or grid[nx][ny] == '.':
                visited.add(nxt)
                queue.append(nxt)
    return False



def count_trapped_colors(board, state):

    grid, filled, tips, completed = state
    trapped = 0

    directions = [(0, 1), (0, -1), (1, 0), (-1, 0)]

    for i in range(board.count):
        if i in completed:
            continue

        a, b = tips[i]

        distance = abs(a[0] - b[0]) + abs(a[1] - b[1])

        if distance <= 1:
            continue

        has_move = False

        for x, y in (a, b):
            for dx, dy in directions:
                nx, ny = x + dx, y + dy

                if 0 <= nx < board.width and 0 <= ny < board.height:
                    if grid[nx][ny] == '.':
                        has_move = True
                        break

            if has_move:
                break

        if not has_move:
            trapped += 1

    return trapped


def move_features(board, state, child):

    grid, _filled, tips, completed = state
    new_grid, new_filled, new_tips, new_completed = child

    #figures out the color that is being extended
    moving_color = next(
        (i for i in range(board.count) if tips[i] != new_tips[i]), None
    )
    if moving_color is None:
        raise ValueError('Child did not move an endpoint; check Board.get_children().')

    old_a, old_b = tips[moving_color]
    new_a, new_b = new_tips[moving_color]
    #rl cares about difference bc sometimes getting endpoints closer can be useful
    old_distance = abs(old_a[0] - old_b[0]) + abs(old_a[1] - old_b[1])
    new_distance = abs(new_a[0] - new_b[0]) + abs(new_a[1] - new_b[1])
    distance_change = old_distance - new_distance

    #records how many adjacent empty squares there are
    # can learn whether moves that leave more or fewer options tend to be successful.
    adjacent_empty = set()
    for x, y in new_tips[moving_color]:
        for dx, dy in DIRECTIONS:
            nx, ny = x + dx, y + dy
            if 0 <= nx < board.width and 0 <= ny < board.height:
                if new_grid[nx][ny] == '.':
                    adjacent_empty.add((nx, ny))
    #caps at 4, tells how many available moves there are
    available_moves = min(4, len(adjacent_empty))

    #checking if a move blocks a connection
    newly_blocked = 0
    for color in range(board.count):
        if color in completed or color in new_completed:
            continue
        if can_connect(board, state, color) and not can_connect(board, child, color):
            newly_blocked += 1

    #checks if a color is connected
    adjacent_pair = int(old_distance > 1 and new_distance == 1)

    #finds the square that changed color when the move happened
    changed_cells = [
        (x, y)
        for x in range(board.width)
        for y in range(board.height)
        if grid[x][y] != new_grid[x][y]
    ]
    
    #sees if at least one of the changed squares is on the outside edge
    perimeter = int(any(
        x in (0, board.width - 1) or y in (0, board.height - 1)
        for x, y in changed_cells
    ))

    total_empty = max(1, board.width * board.height - 2 * board.count)
    #divides moves into progress stages
    progress = min(3, (4 * new_filled) // total_empty)


    trapped_before = count_trapped_colors(board, state)
    trapped_after = count_trapped_colors(board, child)
    #tells agent how many more trapped colors were created after a move
    newly_trapped = max(0, trapped_after - trapped_before)

    stranded_before = count_stranded_regions(board, state)
    stranded_after = count_stranded_regions(board, child)
    # tells agent that this move created one additional inaccessible empty region
    newly_stranded = max(0, stranded_after - stranded_before)

    #returns a tuple w these values which is then used in the q learning
    return (distance_change, min(4, available_moves),
    min(2, newly_blocked),
            adjacent_pair, perimeter, progress,min(2, newly_trapped),   
    min(2, newly_stranded))


class MonteCarloAgent:
    # gamma -> keep 95% of the reward each time we look one move further back
    # epsilon -> controls how often the AI chooses a random move instead of using what it has learned
    # epsilon_decay -> tells the AI how quickly to become less random
    # we don't set the sequence of random choices yet
    def __init__(self, board, gamma=0.95, epsilon=1.0,
                 epsilon_min=0.05, epsilon_decay=0.995, seed=None):
        self.board = board
        self.gamma = gamma
        self.epsilon = epsilon
        self.epsilon_min = epsilon_min
        self.epsilon_decay = epsilon_decay
        # chooses the next move
        self.rng = random.Random(seed)
        # this is basically the AI's notebook for move scores
        self.q = defaultdict(float)
        #will remember how many times we've updated a move's score
        self.visit_counts = defaultdict(int)
        self.first_win_episode = None
        self.training_stats = []

    def qvalue(self, state, child):
        #looks at a move and returns the score
        return self.q.get(move_features(self.board, state, child), 0.0)

    
    def choose_child(self, state, children, explore=True):
        """chooses a move"""
        # below is how epsilon acc happens, if it is in the range of epsilon we will randomly choose
        if explore and self.rng.random() < self.epsilon:
            return self.rng.choice(children)

        choices = list(children)

        if explore:
            self.rng.shuffle(choices) # this is a fair way to break equal q ties

        scores = [self.qvalue(state, child) for child in choices]
        best_q = max(scores)

        best_children = [
            child for child, score in zip(choices, scores)
            if abs(score - best_q) < 1e-9
        ]

        #returns move w safest option if there are two equal high q's
        if len(best_children) == 1:
            return best_children[0]

        return min(
            best_children,
            key=lambda child: (
                move_features(self.board, state, child)[2], 
                move_features(self.board, state, child)[7], 
                move_features(self.board, state, child)[6],  
            )
        )

    #agent plays episodes and updates learned move values from the rewards it experiences.
    # follows this general order:
    # 1), start a puzzle, 2)choose moves using epsilom-greedy, 3)record rewards for each move
    #4), end epi after winning or getting stuck, 5) calculate returns and update the q-table, 6) repeat, keeping what was learned
    def train(self, episodes=1000, max_steps=250, verbose=True, boards=None):
        """Play complete episodes; only AFTER each episode update Q using returns. Across multiple boards"""
        boards = list(boards) if boards is not None else [self.board]
        if not boards:
            raise ValueError('At least one training puzzle is required.')

        original_board = self.board
        wins = 0
        puzzle_wins = defaultdict(int)
        puzzle_attempts = defaultdict(int)
        try:
            for episode in range(1, episodes + 1):
                #each puzzle gets 1000 attempts, chooses the puzzle
                self.board = boards[(episode - 1) % len(boards)]

                puzzle_name = self.board.description
                puzzle_attempts[puzzle_name] += 1

                state = fresh_start(self.board)
                seen = {state_key(state)}
                history = []  # (state-action key, immediate reward)
                won = False
                #where the game actually starts
                for _ in range(max_steps):
                    if is_win(self.board, state):
                        won = True
                        break
                    children = [
                        child for child in self.board.get_children(state)
                        if state_key(child) not in seen
                    ]
                    if not children:
                        break #doesnt backtrack during training

                    child = self.choose_child(state, children, explore=True)
                    won = is_win(self.board, child)
                    features = move_features(self.board, state, child)
                    reward = 100.0 if won else 0.0

                    #penalize blocking other colors 
                    reward -= 10.0 * features[2]

                    #reward newly adjacent endpoints
                    if features[3] == 1 and not won:
                        reward += 2.0
                    history.append((features, reward))
                    #make the board now the next state
                    state = child
                    seen.add(state_key(state))
                    if won:
                        break
                #this is after the episode, so it checks if the episode is won
                if won:
                    wins += 1
                    # just helps track when the ai solver first succeeded
                    puzzle_wins[puzzle_name] += 1
                    if self.first_win_episode is None:
                        self.first_win_episode = episode
                elif history:
                    # decrease from last move bc it didnt contribute to win
                    key, reward = history[-1]
                    history[-1] = (key, reward - 20.0)

                #this is the core learning algorithm
                #early actions receive credit for outcomes that happen later
                returns = [0.0] * len(history)
                G = 0.0
                #loops backward through the code and assigns q values based on gamma
                for i in range(len(history) - 1, -1, -1):
                    G = history[i][1] + self.gamma * G
                    returns[i] = G

                #updates its notebook, for ex if it learns that move A is better than it prev thought
                updated_this_episode = set()
                for (key, _reward), G in zip(history, returns):
                    if key in updated_this_episode:
                        continue
                    updated_this_episode.add(key)
                    self.visit_counts[key] += 1
                    count = self.visit_counts[key]
                    self.q[key] += (G - self.q[key]) / count

                self.epsilon = max(self.epsilon_min,
                                   self.epsilon * self.epsilon_decay)
                self.training_stats.append({
                    'episode': episode,
                    'puzzle': self.board.description,
                    'won': won,
                    'moves': len(history),
                    'epsilon': self.epsilon,
                })
                if verbose and (episode == 1 or episode % max(1, episodes // 10) == 0):
                    print(f'Episode {episode}/{episodes}: '
                          f'{wins} training wins; epsilon={self.epsilon:.3f}')
        finally:
            self.board = original_board
            self.puzzle_wins = puzzle_wins
            self.puzzle_attempts = puzzle_attempts

        return wins

    #testing after training
    def evaluate_greedy(self, max_steps=250, return_path=False):
        """No-exploration test; optional path for demo (starts with initial state)."""
        state = fresh_start(self.board)
        seen = {state_key(state)}
        path = [state]
        for steps in range(max_steps + 1):
            if is_win(self.board, state):
                return (True, steps, path) if return_path else (True, steps)
            if steps == max_steps:
                break
            
            children = [
                c for c in self.board.get_children(state)
                if state_key(c) not in seen
            ]

            if not children:
                break

            safe_children = []

            #safety check for children
            for child in children:
                colors_can_connect = all(
                    can_connect(self.board, child, i)
                    for i in range(self.board.count)
                )

                no_stranded_regions = (
                    count_stranded_regions(self.board, child) == 0
                )

                if colors_can_connect and no_stranded_regions:
                    safe_children.append(child)

            if safe_children:
                children = safe_children

            state = self.choose_child(state, children, explore=False)

            seen.add(state_key(state))
            path.append(state)
        return (False, steps, path) if return_path else (False, steps)
