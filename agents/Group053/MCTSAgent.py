from random import shuffle, choice
from concurrent import futures
from threading import Lock
from time import time
from src.AgentBase import AgentBase
from src.Board import Board
from src.Colour import Colour
from src.Move import Move
from agents.Group053.MCTSNode import MCTSNode
from agents.Group053.Tactics import win_move
from agents.Group053.Tactics import win_move, get_empty_cells
from agents.Group053.Heuristic import evaluate_board, rollout_policy, CACHE_STATS
from agents.Group053.Board import CustomBoard

#note should split up main body into more methods

#can inherit from this and change simulate playout
class MCTSAgent(AgentBase):
    def __init__(self, colour: Colour):
        super().__init__(colour)
        #swap map from https://www.hexwiki.net/index.php/Openings_on_11_x_11
        self.swapList = [
            (0, 0), (0, 1), (0, 2), (0, 3), (0, 4), (0, 5), (0, 6), (0, 7), (0, 8), (0, 9),
            (1, 0), (1, 1), (1, 2), (1, 3), (1, 4), (1, 5), (1, 6), (1, 7), (1, 8),
            (2, 0), (2, 10),
            (8, 0), (8, 10),
            (9, 2), (9, 3), (9, 4), (9, 5), (9, 6), (9, 7), (9, 8), (9, 9), (9, 10),
            (10, 1), (10, 2), (10, 3), (10, 4), (10, 5), (10, 6), (10, 7), (10, 8), (10, 9), (10, 10)
        ]
        self.emptyCells = {(x, y) for x in range(0, 11) for y in range(0, 11)}
        #need to find a good value for timePerMove
        #could maybe have it change as the game progresses
        self.remainingTime = 290.0 # 10s buffer just in case
        self.minMoveTime = 0.5
        self.maxMoveTime = 10.0
        self.rootNode: MCTSNode | None = None
        self.startMove = Move(1, 2)
        self.numCores = 4
        self.lock = Lock()
        self.c = 1.4
        self.k = 1.0

    def make_move(self, turn: int, board: Board, opp_move: Move | None) -> Move:
        moveStartTime = time()
        #update emptyCells with opponent move
        if opp_move is not None:
            self.emptyCells.discard((opp_move.x, opp_move.y))
        #hardcoded starting move
        if turn == 1:
            self.emptyCells.discard((self.startMove.x, self.startMove.y))
            self.rootNode = MCTSNode(
                move=self.startMove,
                parent=None,
                colour=self.colour,
                untriedMoves=list(self.emptyCells)
            )
            return self.startMove
        #checks opponent move against a list of swaps
        if turn == 2:
            oppMovePos = (opp_move.x, opp_move.y)
            if oppMovePos not in self.swapList:
                self.rootNode = MCTSNode(
                    move=opp_move,
                    parent=None,
                    colour=self.colour,
                    untriedMoves=list(self.emptyCells)
                )
                return Move(-1, -1)
            
        simulatedBoard = CustomBoard()
        simulatedBoard.populateFromBoard(board)

        result = win_move(simulatedBoard, self.colour)
        if result != None:
            x, y = result
            self.emptyCells.discard((x,y))
            self.rootNode = None
            return Move(x,y)

        #handles if opponent swapped
        if opp_move.x == -1 and opp_move.y == -1:
            self.rootNode = None
        #advances root node based on opponent's move
        if self.rootNode is not None and opp_move is not None and opp_move.x != -1:
            matchingChild = None
            for child in self.rootNode.children:
                if child.move.x == opp_move.x and child.move.y == opp_move.y:
                    matchingChild = child
                    break
            if matchingChild is not None:
                self.rootNode = matchingChild
                self.rootNode.parent = None
            else:
                self.rootNode = None
        #ensure root node exists
        if self.rootNode is None:
            self.rootNode = MCTSNode(
                move=opp_move,
                parent=None,
                colour=Colour.opposite(self.colour),
                #untriedMoves=list(self.emptyCells)
                untriedMoves=self.filter_moves(simulatedBoard, list(self.emptyCells))

            )
        #could add moves to bypass using mcts
        #e.g. forced win after connecting bridges
        #could potentially force connect a bridge, if opponent blocked one side
        #though would need to be careful, as may be more important to block something else

        totalNumSimulations = 0

        moveBudget = self.get_move_budget(turn)

        with futures.ThreadPoolExecutor(max_workers=self.numCores) as executor:
            sims = [executor.submit(self.simulationBody, timeLimit=moveStartTime + moveBudget, board=simulatedBoard) for _ in range(self.numCores)]
            for future in futures.as_completed(sims):
                totalNumSimulations += future.result()
        
        #saves num of simulations to a log
        #with open("simulations.log", "a") as f:
        #    total = CACHE_STATS["hits"] + CACHE_STATS["misses"]
        #    hit_rate = (CACHE_STATS["hits"] / total * 100) if total else 0.0
        #    f.write(
        #        f"Turn: {turn}, Simulations: {totalNumSimulations}, Cores: {self.numCores}, "
        #        f"CacheHitRate: {hit_rate:.1f}%, Time: {time() - moveStartTime:.2f}s\n"
        #    )
        if not self.rootNode.children:
            x,y = self.emptyCells.pop()
            self.rootNode = None
            return Move(x,y)

        #return best move(node that is visited the most)
        bestNode = max(self.rootNode.children, key= lambda c: c.visits)
        bestMove = bestNode.move
        self.rootNode = bestNode
        self.rootNode.parent = None
        self.emptyCells.discard((bestMove.x, bestMove.y))
        self.remainingTime = max(0.0, self.remainingTime - (time() - moveStartTime))
        #with open("simulations.log", "a") as f:
        #    f.write(f"Visits: {bestNode.visits}\n")
        return bestMove

    def simulationBody(self, timeLimit: int, board: CustomBoard) -> int:
        #to count how many simulations ran
        numSimulations = 0
        while time() < timeLimit:
            simulatedBoard = board.cloneBoard()
            #selection
            with self.lock:
                node = self.rootNode
                if node.isLoss:
                    return numSimulations
                while node.isFullyExplored() and node.children: 
                    node = node.selectBestChild(c=self.c, k=self.k)
                    simulatedBoard.setTileColour(node.move.x, node.move.y, node.colour)
            #expansion
            with self.lock:
                if node.untriedMoves:
                    x, y = node.untriedMoves.pop()
                    nextColour = Colour.opposite(node.colour)
                    simulatedBoard.setTileColour(x, y, nextColour)

                    h = self.evaluate_node(simulatedBoard, nextColour)
                    remainingMoves = self.filter_moves(simulatedBoard, simulatedBoard.getEmptyCells())
                    childNode = MCTSNode(
                        move=Move(x, y),
                        parent=node,
                        colour=nextColour,
                        untriedMoves=remainingMoves,
                        heuristic=h,
                    )
                    node.children.append(childNode)
                    node = childNode

            #simulation
            last_move = (node.move.x, node.move.y) if node.move is not None else None
            #could try to increment by less for longer games
            winner, isWin = self.simulatePlayout(simulatedBoard, Colour.opposite(node.colour), last_move=last_move)
            #backpropagation
            with self.lock:
                if isWin:
                    node.cullSiblings()
                    #with open("culling.log", "a") as f:
                    #    f.write(f"{node.move}: is Win\n")
                while node is not None:
                    isWin = node.checkChildrenLoss()
                    if isWin:
                        node.cullSiblings()
                        #with open("culling.log", "a") as f:
                        #    f.write(f"{node.move}: is Win because children are all loss\n")
                    node.visits += 1
                    if winner == node.colour:
                        node.wins += 1
                    node = node.parent
            numSimulations += 1
        return numSimulations
    
    def get_move_budget(self, turn: int) -> float:
        # Estimate remaining moves for our side
        est_moves_left = max(8, len(self.emptyCells) // 3)
        base_budget = self.remainingTime / est_moves_left

        # Spend more in the early/midgame, less in the endgame
        if turn <= 25:
            budget = base_budget * 1.25
        else:
            budget = base_budget * 0.85

        # Never spend more than 20% of what's left on a single move
        safe_cap = min(self.maxMoveTime, self.remainingTime * 0.2)
        return max(self.minMoveTime, min(budget, safe_cap))

    def filter_moves(self, board, moves):
        return moves

    def evaluate_node(self, board: CustomBoard, colour: Colour) -> float:
        return 0

    def pick_rollout_move(
        self,
        board: CustomBoard,
        empty_cells: set[tuple[int, int]],
        last_move: tuple[int, int] | None,
        colour: Colour,
    ) -> tuple[int, int]:
        """Default: pure random rollout."""
        return choice(tuple(empty_cells))

    def simulatePlayout(self, board: CustomBoard, startColour: Colour, last_move: tuple[int, int] | None = None) -> tuple[Colour, bool]:
        oppColour = Colour.opposite(startColour)                
        if board.hasWon(oppColour):
            return (oppColour, True)

        emptyCells = set(board.getEmptyCells()) # use set for faster removals

        colour = startColour
        while emptyCells:
            x, y = self.pick_rollout_move(board, emptyCells, last_move, colour)
            emptyCells.remove((x, y))
            board.setTileColour(x, y, colour)
            last_move = (x, y)
            colour = Colour.opposite(colour)

        return (Colour.RED, False) if board.hasWon(Colour.RED) else (Colour.BLUE, False)
