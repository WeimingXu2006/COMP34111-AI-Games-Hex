from collections import deque
import math
import random
import heapq
from src.Board import Board
from src.Colour import Colour
from src.Tile import Tile
from agents.Group053.Board import CustomBoard

SIZE = 11
CELLS = SIZE * SIZE
EMPTY = 0
RED = 1
BLUE = 2
MAX_CACHE_SIZE = 200000
_TWO_DIST_CACHE: dict[int, float] = {}
_BFS_CACHE: dict[int, float] = {}
CACHE_STATS = {"hits": 0, "misses": 0}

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

def _build_empty_graph(board: CustomBoard, colour: Colour):
    """
    Precomputes friendly stone components so empty cells connected through
    friendly stones are treated as direct neighbors (0-cost).
    Returns: (already_won, start_cells, end_cells, empty_neighbors)
    """
    grid = board.grid
    target = RED if colour == Colour.RED else BLUE
    dx = Tile.I_DISPLACEMENTS
    dy = Tile.J_DISPLACEMENTS

    comp_id = [[-1] * SIZE for _ in range(SIZE)]
    comp_empty: list[set[tuple[int, int]]] = []
    comp_touches_start: list[bool] = []
    comp_touches_end: list[bool] = []

    cid = 0
    for x in range(SIZE):
        for y in range(SIZE):
            if grid[x * SIZE + y] == target and comp_id[x][y] == -1:
                stack = [(x, y)]
                comp_id[x][y] = cid
                border_empty = set()
                t_start = False
                t_end = False

                while stack:
                    cx, cy = stack.pop()
                    if (target == RED and cx == 0) or (target == BLUE and cy == 0):
                        t_start = True
                    if (target == RED and cx == SIZE - 1) or (target == BLUE and cy == SIZE - 1):
                        t_end = True

                    for i in range(6):
                        nx, ny = cx + dx[i], cy + dy[i]
                        if not in_bounds(nx, ny):
                            continue
                        nc = grid[nx * SIZE + ny]
                        if nc == target and comp_id[nx][ny] == -1:
                            comp_id[nx][ny] = cid
                            stack.append((nx, ny))
                        elif nc == EMPTY:
                            border_empty.add((nx, ny))

                if t_start and t_end:
                    return True, set(), set(), {}

                comp_empty.append(border_empty)
                comp_touches_start.append(t_start)
                comp_touches_end.append(t_end)
                cid += 1

    start_cells: set[tuple[int, int]] = set()
    end_cells: set[tuple[int, int]] = set()
    empty_neighbors: dict[tuple[int, int], set[tuple[int, int]]] = {}

    for x in range(SIZE):
        for y in range(SIZE):
            if grid[x * SIZE + y] != EMPTY:
                continue
            pos = (x, y)
            nbrs = set()

            if (target == RED and x == 0) or (target == BLUE and y == 0):
                start_cells.add(pos)
            if (target == RED and x == SIZE - 1) or (target == BLUE and y == SIZE - 1):
                end_cells.add(pos)

            for i in range(6):
                nx, ny = x + dx[i], y + dy[i]
                if not in_bounds(nx, ny):
                    continue
                nc = grid[nx * SIZE + ny]
                if nc == EMPTY:
                    nbrs.add((nx, ny))
                elif nc == target:
                    c = comp_id[nx][ny]
                    nbrs.update(comp_empty[c])
                    if comp_touches_start[c]:
                        start_cells.add(pos)
                    if comp_touches_end[c]:
                        end_cells.add(pos)

            nbrs.discard(pos)
            empty_neighbors[pos] = nbrs

    return False, start_cells, end_cells, empty_neighbors

def _two_distance_from_edge(
    seed_cells: set[tuple[int, int]],
    empty_neighbors: dict[tuple[int, int], set[tuple[int, int]]],
) -> dict[tuple[int, int], int]:
    """Dijkstra pass where a cell is finalized only on its 2nd-shortest path."""
    dist: dict[tuple[int, int], int] = {}
    seen_count: dict[tuple[int, int], int] = {}
    pq: list[tuple[int, tuple[int, int]]] = []

    for cell in seed_cells:
        heapq.heappush(pq, (1, cell))

    while pq:
        d, cell = heapq.heappop(pq)
        if cell in dist:
            continue
        dist[cell] = d

        for nbr in empty_neighbors[cell]:
            if nbr in dist:
                continue
            count = seen_count.get(nbr, 0) + 1
            seen_count[nbr] = count
            if count == 2:
                heapq.heappush(pq, (d + 1, nbr))

    return dist

def two_distance_score(board: Board, colour: Colour) -> int:
    """
    Two-way Two-Distance: runs from both edges and finds the minimum
    combined potential (d_start + d_end - 1) across all empty cells.
    """
    already_won, start_cells, end_cells, empty_neighbors = _build_empty_graph(board, colour)
    if already_won:
        return 0

    d_start = _two_distance_from_edge(start_cells, empty_neighbors)
    d_end = _two_distance_from_edge(end_cells, empty_neighbors)

    best = 999
    for cell in empty_neighbors:
        if cell in d_start and cell in d_end:
            pot = d_start[cell] + d_end[cell] - 1
            if pot < best:
                best = pot
    return best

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
    """Returns a cached heuristic score in [0.0, 1.0] using 0-1 BFS."""
    h = board.zobrist_hash
    red_score = _BFS_CACHE.get(h)

    if red_score is not None:
        CACHE_STATS["hits"] += 1
        return red_score if colour == Colour.RED else 1.0 - red_score

    CACHE_STATS["misses"] += 1
    red_dist = shortest_path_distance(board, Colour.RED)
    blue_dist = shortest_path_distance(board, Colour.BLUE)

    if red_dist == 0:
        red_score = 1.0
    elif blue_dist == 0:
        red_score = 0.0
    else:
        red_score = 1.0 / (1.0 + math.exp(-0.5 * (blue_dist - red_dist)))

    if len(_BFS_CACHE) >= MAX_CACHE_SIZE:
        _BFS_CACHE.clear()
    _BFS_CACHE[h] = red_score

    return red_score if colour == Colour.RED else 1.0 - red_score

def evaluate_two_distance(board: CustomBoard, colour: Colour) -> float:
    """Returns a cached heuristic score in [0.0, 1.0] using Two-Way Two-Distance."""
    h = board.zobrist_hash
    red_score = _TWO_DIST_CACHE.get(h)

    if red_score is not None:
        CACHE_STATS["hits"] += 1
        return red_score if colour == Colour.RED else 1.0 - red_score

    CACHE_STATS["misses"] += 1
    red_dist = two_distance_score(board, Colour.RED)
    blue_dist = two_distance_score(board, Colour.BLUE)

    if red_dist == 0:
        red_score = 1.0
    elif blue_dist == 0:
        red_score = 0.0
    else:
        red_score = 1.0 / (1.0 + math.exp(-0.5 * (blue_dist - red_dist)))

    if len(_TWO_DIST_CACHE) >= MAX_CACHE_SIZE:
        _TWO_DIST_CACHE.clear()
    _TWO_DIST_CACHE[h] = red_score

    return red_score if colour == Colour.RED else 1.0 - red_score