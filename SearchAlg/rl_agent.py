import random
from collections import defaultdict


def state_key(state):
    """this is like a snapshot of each board at a current point in time, with each additional move"""
    grid, _filled, tips, completed = state
    # below, we are converting each col of the grid into tuples bc tuples are not able to change
    return (tuple(tuple(col) for col in grid),
            #converts tips into tuples
            tuple(tuple(tuple(point) for point in pair) for pair in tips),
            #basically "traps" completed ones
            frozenset(completed))


def fresh_start(board):
    """when the AI finishes an attempt, it needs to reset the board but it keeps the q table scores"""
    return (board.get_tuple(), 0,
            [[list(point) for point in pair] for pair in board.get_data()], set())


def is_win(board, state):
    """this calls the check_for_win function."""
    grid, filled, tips, completed = state
    return bool(board.check_for_win((grid, filled, tips, set(completed))))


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


    def qvalue(self, state, child):
        #looks at a move and returns the score
        return self.q.get((state_key(state), state_key(child)), 0.0)

    def choose_child(self, state, children, explore=True):
        """chooses a move"""
        # below is how epsilon acc happens, if it is in the range of epsilon we will randomly choose
        if explore and self.rng.random() < self.epsilon:
            return self.rng.choice(children)
        choices = list(children)
        self.rng.shuffle(choices)  # this is a fair way to break equal q ties
        return max(choices, key=lambda child: self.qvalue(state, child))

    def train(self, episodes=1000, max_steps=250, verbose=True):
        """Play complete episodes; only AFTER each episode update Q using returns."""
        wins = 0
        for episode in range(1, episodes + 1):
            state = fresh_start(self.board)
            seen = {state_key(state)}
            history = []  # (state-action key, immediate reward)
            won = False
            for _ in range(max_steps):
                if is_win(self.board, state):
                    won = True
                    break
                choices = [child for child in self.board.get_children(state)
                           if state_key(child) not in seen]
                if not choices:
                    break
                child = self.choose_child(state, choices, explore=True)
                won = is_win(self.board, child)
                reward = 100.0 if won else 0.0
                history.append(((state_key(state), state_key(child)), reward))
                #make the board now the next state
                state = child
                seen.add(state_key(state))
                if won:
                    break
            #this is after the episode, so it checks if the episode is won
            if won:
                wins += 1
                # just helps track when the ai solver first succeeded
                if self.first_win_episode is None:
                    self.first_win_episode = episode
            #if the ai did not win, but it made at least one move, this function will do smth abt that failure
            elif history:
                # A failed episode incurs a terminal penalty on its final step.
                key, reward = history[-1]
                # the ai lost, so we give its last move a -20 penalty bc thats what 
                # led us to the loss but other moves will also be accounted for later in the code
                history[-1] = (key, reward - 20.0)

            #creates a list of 0.0 to track each move in history
            returns = [0.0] * len(history)
            #start reward calc at 0
            G = 0.0
            #go through all the moves the AI made, starting with the last move and working backward to first
            # we want to calculate how each earlier move was affected by what happened afterward
            for i in range(len(history) - 1, -1, -1):
                G = history[i][1] + self.gamma * G 
                returns[i] = G
            # connect score to move
            updated_this_episode = set()
            for (key, _reward), G in zip(history, returns):
                if key in updated_this_episode:
                    continue
                updated_this_episode.add(key)
                self.visit_counts[key] += 1
                count = self.visit_counts[key]
                #updates the q - table with what it learned from the above episode
                self.q[key] += (G - self.q[key]) / count

            #after each episode, this makes the AI less random
            self.epsilon = max(self.epsilon_min, self.epsilon * self.epsilon_decay)
            #prints updates in terminal every 100 episodes
            if verbose and (episode == 1 or episode % max(1, episodes // 10) == 0):
                print(f'Episode {episode}/{episodes}: {wins} training wins; epsilon={self.epsilon:.3f}')
        return wins


    def evaluate_greedy(self, max_steps=250):
        """this function checks whether the AI actually learned to solve flowfree after practicing"""
        state = fresh_start(self.board)
        seen = {state_key(state)}
        for steps in range(max_steps + 1):
            if is_win(self.board, state):
                return True, steps
            if steps == max_steps:
                break
            children = [c for c in self.board.get_children(state)
                        if state_key(c) not in seen]
            if not children:
                break
            #chooses highest q value bc explore is False
            state = self.choose_child(state, children, explore=False)
            seen.add(state_key(state))
        return False, steps
