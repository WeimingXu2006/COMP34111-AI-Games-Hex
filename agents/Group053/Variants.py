from random import shuffle

from agents.Group053.MCTSAgent import MCTSAgent
from agents.Group053.Heuristic import evaluate_board, rollout_policy, evaluate_two_distance
from src.Colour import Colour
from agents.Group053.Pruning import prune_moves


"Used for comparing heuristics against each other."
"""For example: python3 Hex.py \
  -p1 "agents.Group053.Variants BridgeOnlyMCTS" \
  -p2 "agents.Group053.Variants BridgeAndBFSMCTS
"""

class PureMCTS(MCTSAgent):
    """Baseline: random rollouts, no static evaluator."""
    pass


class BridgeOnlyMCTS(MCTSAgent):
    """Save the bridge rollouts only."""
    def pick_rollout_move(self, board, empty_cells, last_move, colour):
        return rollout_policy(board, empty_cells, last_move, colour)

class PrunedMCTS(BridgeOnlyMCTS):
    def filter_moves(self,board,moves):
        return prune_moves(board, moves)
class BFSMCTS(MCTSAgent):
    """Save the bridge rollouts + 0-1 BFS progressive bias."""
    def evaluate_node(self, board, colour):
        return evaluate_board(board, colour)

    def pick_rollout_move(self, board, empty_cells, last_move, colour):
        return rollout_policy(board, empty_cells, last_move, colour)

class TwoDistanceMCTS(MCTSAgent):
    """Save the bridge rollouts + Two-Way Two-Distance progressive bias."""
    def evaluate_node(self, board, colour):
        return evaluate_two_distance(board, colour)

    def pick_rollout_move(self, board, empty_cells, last_move, colour):
        return rollout_policy(board, empty_cells, last_move, colour)

class TwoDistanceFallback(MCTSAgent):
    """Two Way Two Distance that falls back to BFS when time is low."""
    def evaluate_node(self, board, colour):
        if self.remainingTime < 45.0:
            return evaluate_board(board, colour)
        return evaluate_two_distance(board, colour)
    
    def pick_rollout_move(self, board, empty_cells, last_move, colour):
        return rollout_policy(board, empty_cells, last_move, colour)

class FasterRandomMCTS(MCTSAgent):
    def simulatePlayout(self, board, startColour, last_move = None):
        oppColour = Colour.opposite(startColour)
        
        if board.hasWon(oppColour):
            return (oppColour, True)

        emptyCells = board.getEmptyCells()
        shuffle(emptyCells)
        for x, y in emptyCells[:len(emptyCells)//2]:
            board.setTileColour(x, y, oppColour)

        return (oppColour, False) if board.hasWon(oppColour) else (startColour, False)
