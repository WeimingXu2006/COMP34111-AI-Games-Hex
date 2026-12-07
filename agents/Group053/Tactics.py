#win block check
from src.Board import Board
from src.Colour import Colour
from agents.Group053.Heuristic import shortest_path_distance

def get_empty_cells(board):
    empty_cells = []
    for row in board.tiles:
        for tile in row:
            if tile.colour is None:
                empty_cells.append((tile.x, tile.y))
    return empty_cells

def find_winning_move(board, colour):
    if shortest_path_distance(board, colour) != 1:
        return None

    tiles = board.tiles
    for (x, y) in get_empty_cells(board):
        tiles[x][y].colour = colour
        won = shortest_path_distance(board, colour) == 0
        board.tiles[x][y].colour = None
        if won:
            return (x,y)

    return None

def win_move(board, colour):
    move = find_winning_move(board, colour)
    if move is not None:
        return move
    opponent = Colour.opposite(colour)
    move = find_winning_move(board, opponent)
    if move is not None:
        return move
    return None