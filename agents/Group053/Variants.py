from agents.Group053.MCTSAgent import MCTSAgent
from agents.Group053.Heuristic import evaluate_board, rollout_policy, evaluate_two_distance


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


class BridgeAndBFSMCTS(MCTSAgent):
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