from collections import deque
import math
import random
from src.Board import Board
from src.Colour import Colour
from src.Tile import Tile
from agents.Group053.Board import CustomBoard

SIZE = 11
CELLS = SIZE * SIZE
EMPTY = 0
RED = 1
BLUE = 2

def in_bounds(x: int, y: int) -> bool:
    return 0 <= x < SIZE and 0 <= y < SIZE



# Rollout Strategy
def bridge_defense_move(
    board: CustomBoard, last_move: tuple[int, int] | None, colour: Colour
) -> tuple[int, int] | None:
    """
    If the opponent's last_move intruded on one of `colour`'s 2-bridges,
    return the empty (x, y) cell that completes the bridge.
    """
    if last_move is None:
        return None

    x, y = last_move
    if colour == Colour.RED:
        target = RED
    elif colour == Colour.BLUE:
        target = BLUE
    dx = Tile.I_DISPLACEMENTS
    dy = Tile.J_DISPLACEMENTS

    for i in range(6):
        x1, y1 = x + dx[i], y + dy[i]
        xm, ym = x + dx[(i + 1) % 6], y + dy[(i + 1) % 6]
        x2, y2 = x + dx[(i + 2) % 6], y + dy[(i + 2) % 6]

        if in_bounds(x1, y1) and in_bounds(xm, ym) and in_bounds(x2, y2):
            if (
                board.getCellColour(x1, y1) == target
                and board.getCellColour(x2, y2) == target
                and board.getCellColour(xm, ym) == EMPTY
            ):
                return (xm, ym)
    return None


def rollout_policy(
    board: CustomBoard,
    empty_cells: set[tuple[int, int]],
    last_move: tuple[int, int] | None,
    colour: Colour,
) -> tuple[int, int]:
    """Defend threatened 2-bridges immediately; otherwise pick a random empty cell."""
    save = bridge_defense_move(board, last_move, colour)
    if save is not None and save in empty_cells:
        return save
    return random.choice(tuple(empty_cells))

# Static evaluation using 0-1 BFS Shortest Path
def shortest_path_distance(board: CustomBoard, colour: Colour) -> int:
    """
    Minimum number of empty tiles `colour` needs to connect its two edges.
    """
    dist = [[999] * SIZE for _ in range(SIZE)]
    dq = deque()
    dx = Tile.I_DISPLACEMENTS
    dy = Tile.J_DISPLACEMENTS

    if colour == Colour.RED:
        target = RED
    elif colour == Colour.BLUE:
        target = BLUE

    for i in range(SIZE):
        x, y = (0, i) if target == RED else (i, 0)
        cell_colour = board.getCellColour(x, y)
        if cell_colour == target:
            dist[x][y] = 0
            dq.appendleft((x, y))
        elif cell_colour == EMPTY:
            dist[x][y] = 1
            dq.append((x, y))

    while dq:
        x, y = dq.popleft()
        d = dist[x][y]

        if (target == RED and x == SIZE - 1) or (
            target == BLUE and y == SIZE - 1
        ):
            return d

        for idx in range(6):
            nx, ny = x + dx[idx], y + dy[idx]
            if not in_bounds(nx, ny):
                continue
            cell_colour = board.getCellColour(nx, ny)
            if cell_colour == target:
                if d < dist[nx][ny]:
                    dist[nx][ny] = d
                    dq.appendleft((nx, ny))
            elif cell_colour == EMPTY:
                if d + 1 < dist[nx][ny]:
                    dist[nx][ny] = d + 1
                    dq.append((nx, ny))

    return 999


def evaluate_board(board: CustomBoard, colour: Colour) -> float:
    """Returns a heuristic score in [0.0, 1.0] from `colour`'s perspective."""
    opp = Colour.opposite(colour)
    my_dist = shortest_path_distance(board, colour)
    opp_dist = shortest_path_distance(board, opp)

    if my_dist == 0:
        return 1.0
    if opp_dist == 0:
        return 0.0

    diff = opp_dist - my_dist
    return 1.0 / (1.0 + math.exp(-0.5 * diff))