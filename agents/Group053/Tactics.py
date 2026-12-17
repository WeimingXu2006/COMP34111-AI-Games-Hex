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

# def win_move(board: CustomBoard, colour: Colour):
#     move = find_winning_move(board, colour)
#     if move is not None:
#         return move
#     opponent = Colour.opposite(colour)
#     move = find_winning_move(board, opponent)
#     if move is not None:
#         return move
#     return None

def count_winning_moves(board, colour):
    if shortest_path_distance(board, colour) != 1:
        return 0
    counter = 0
    for (x,y) in board.getEmptyCells():
        board.setTileColour(x,y, colour)
        if shortest_path_distance(board, colour) == 0:
            counter += 1
        board.setTileColour(x, y, None)
        if counter == 2:
            return 2
    return counter

def find_double_threat(board, colour):
    if shortest_path_distance(board, colour) != 2:
        return None
    for (x,y) in board.getEmptyCells():
        board.setTileColour(x,y, colour)
        if shortest_path_distance(board, colour) != 1:
            board.setTileColour(x,y, None)
            continue
        else :
            result = count_winning_moves(board, colour)
            board.setTileColour(x,y, None)
        if result >= 2:
            return (x,y)
    return None

def win_move(board, colour):
    opponent = Colour.opposite(colour)
    move = find_winning_move(board, colour)
    if move is not None:
        return move
    move = find_winning_move(board, opponent)
    if move is not None:
        return move
    move = find_double_threat(board, colour)
    if move is not None:
        return move
    move = find_double_threat(board, opponent)
    if move is not None:
        return move
    return None


