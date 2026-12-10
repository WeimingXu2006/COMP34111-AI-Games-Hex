#win block check
from src.Board import Board
from src.Colour import Colour
from agents.Group053.Heuristic import shortest_path_distance
from agents.Group053.Board import CustomBoard

def get_empty_cells(board):
    empty_cells = []
    for row in board.tiles:
        for tile in row:
            if tile.colour is None:
                empty_cells.append((tile.x, tile.y))
    return empty_cells

def find_winning_move(board: CustomBoard, colour: Colour):
    if shortest_path_distance(board, colour) != 1:
        return None

    for (x, y) in board.getEmptyCells():
        board.setTileColour(x, y, colour)
        won = shortest_path_distance(board, colour) == 0
        board.setTileColour(x, y, None)
        if won:
            return (x,y)

    return None

def win_move(board: CustomBoard, colour: Colour):
    move = find_winning_move(board, colour)
    if move is not None:
        return move
    opponent = Colour.opposite(colour)
    move = find_winning_move(board, opponent)
    if move is not None:
        return move
    return None