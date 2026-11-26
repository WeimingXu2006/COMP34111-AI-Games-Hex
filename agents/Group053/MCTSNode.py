from random import shuffle
from math import sqrt, log

from src.Colour import Colour
from src.Move import Move

class MCTSNode:
    def __init__(self, move: Move, parent: 'MCTSNode | None', colour: Colour, untriedMoves: list[tuple[int, int]]):
        self.move = move
        self.parent = parent
        self.colour = colour
        self.children: list['MCTSNode'] = []
        self.visits = 0
        self.wins = 0
        self.untriedMoves = untriedMoves
        shuffle(self.untriedMoves)

    #try different values of c
    #could potentially try to cull some branches
    def selectBestChild(self, c: float = 1.4) -> 'MCTSNode':
        childWeights = [
            (child.wins / (child.visits + 1e-6)) +
            c * sqrt(log(self.visits + 1) / (child.visits + 1e-6))
            for child in self.children
        ]
        return self.children[childWeights.index(max(childWeights))]

    def isFullyExplored(self) -> bool:
        return len(self.untriedMoves) == 0