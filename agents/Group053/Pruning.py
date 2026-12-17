from agents.Group053.Board import NEIGHBOR_OFFSETS, SIZE, EMPTY

def is_occupied(board, index):
    x = index//SIZE
    y = index%SIZE
    #board.getCellColour(x,y)
    if board.getCellColour(x,y) != EMPTY:
        return True
    else:
        return False

def is_near_stone(board, x,y):
    index = x * SIZE + y
    for neighbor in NEIGHBOR_OFFSETS[index]:
        if is_occupied(board, neighbor) == True:
            return True
        else:
            for second in NEIGHBOR_OFFSETS[neighbor]:
                if is_occupied(board, second) == True:
                    return True
    return False

def prune_moves(board, moves):
    found_stone = False
    for i in range(SIZE * SIZE):

        if is_occupied(board, i) == True:
            found_stone = True
            break
    if found_stone == False:
            return moves

    kept = []
    for (x,y) in moves:
        if is_near_stone(board, x, y) == True:
            kept.append((x,y))
    if kept == []:
        return moves
    else:
        return kept




