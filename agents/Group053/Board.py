from src.Board import Board
from src.Tile import Tile
from src.Colour import Colour
from agents.Group053.UnionFind import UnionFind

SIZE = 11
CELLS = SIZE * SIZE
EMPTY = 0
RED = 1
BLUE = 2
TOP = CELLS + 1
BOTTOM = CELLS + 2
LEFT = CELLS + 3
RIGHT = CELLS + 4

NEIGHBOR_OFFSETS: list[list[int]] = []
for x in range(SIZE):
    for y in range(SIZE):
        offs = []
        for dx, dy in zip(Tile.I_DISPLACEMENTS, Tile.J_DISPLACEMENTS):
            nx, ny = x + dx, y + dy
            if 0 <= nx < SIZE and 0 <= ny < SIZE:
                offs.append(nx * SIZE + ny)
        NEIGHBOR_OFFSETS.append(offs)

class CustomBoard:
    def __init__(self, grid: list[int] | None = None):
        if grid:
            self.grid = grid
        else:
            self.grid = [EMPTY] * (SIZE * SIZE)

    def populateFromBoard(self, board: Board) -> None:
        tiles = board.tiles
        for x in range(SIZE):
            row = tiles[x]
            offset = x * SIZE
            for y in range(SIZE):
                cellColour = row[y].colour
                if cellColour == Colour.RED:
                    self.grid[offset + y] = RED
                elif cellColour == Colour.BLUE:
                    self.grid[offset + y] = BLUE

    def cloneBoard(self) -> "CustomBoard":
        return CustomBoard(self.grid[:])

    def setTileColour(self, x: int, y: int, colour: Colour | None) -> None:
        index = x * SIZE + y
        if colour == None:
            self.grid[index] = EMPTY
        elif colour == Colour.RED:
            self.grid[index] = RED
        elif colour == Colour.BLUE:
            self.grid[index] = BLUE

    def hasWon(self, colour: Colour) -> bool:
        uf = UnionFind(CELLS + 5)
        if colour == Colour.RED:
            target = RED
            start, end = TOP, BOTTOM
            for y in range(SIZE):
                if self.grid[y] == RED:
                    uf.union(y, TOP)
                bottomIndex = CELLS - y - 1
                if self.grid[bottomIndex] == RED:
                    uf.union(bottomIndex, BOTTOM)
        else:
            target = BLUE
            start, end = LEFT, RIGHT
            for x in range(SIZE):
                leftIndex = x * SIZE
                if self.grid[leftIndex] == BLUE:
                    uf.union(leftIndex, LEFT)
                rightIndex = x * SIZE + SIZE - 1
                if self.grid[rightIndex] == BLUE:
                    uf.union(rightIndex, RIGHT)

        for index in range(CELLS):
            if self.grid[index] == target:
                for neighbour in NEIGHBOR_OFFSETS[index]:
                    if neighbour > index and self.grid[neighbour] == target:
                        uf.union(index, neighbour)

        return uf.find(start) == uf.find(end) 

    def getEmptyCells(self) -> list[tuple[int, int]]:
        empty = []
        for index in range(CELLS):
            if self.grid[index] == EMPTY:
                empty.append((index // SIZE, index % SIZE))
        return empty

    def getCellColour(self, x: int, y: int) -> int:
        return self.grid[x * SIZE + y]