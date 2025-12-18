from layout import *

board_offset = 2


class Cell(Enum):
    EMPTY = "  "
    DECK = "[]"
    MISS = "<>"
    HIT = "=="


class ShotResult(Enum):
    MISS = "MISS"
    HIT = "HIT"
    KILL = "KILL"


class InvalidShipPositionException(Exception):
    def __init__(self):
        super().__init__("Неправильное расположение корабля")


class MoveRepeatsException(Exception):
    def __init__(self):
        super().__init__("Такой ход уже был сделан")


class OutOfBoundsException(Exception):
    def __init__(self):
        super().__init__("Ход за границами доски")


class Board:
    @classmethod
    def _concat_row(cls, out, i, row_str, min_len):
        out[i] += row_str + " " * max(0, min_len - len(row_str))

    @classmethod
    def _concat_board(cls, out, board):
        row_len = 2 + 2 * 10
        name_len = len(board._name)
        min_len = max(row_len, name_len)

        Board._concat_row(out, 0, board._name, min_len)
        Board._concat_row(out, 1, "  A B C D E F G H I J", min_len)
        for i in range(10):
            row = board._board[i]
            row_str = f"{i + 1:2}"
            for cell in row:
                row_str += cell.value
            Board._concat_row(out, i + 2, row_str, min_len)

    @classmethod
    def print_boards(cls, boards):
        out = ["" for _ in range(12)]
        for i in range(len(boards)):
            if i != 0:
                for j in range(len(out)):
                    out[j] += " " * board_offset
            Board._concat_board(out, boards[i])
        for line in out:
            print(line)

    @staticmethod
    def _get_row_index(position):
        return position.row - 1

    @staticmethod
    def _get_column_index(position):
        return ord(position.column.upper()) - ord("A")

    @staticmethod
    def _check_position(row_index, column_index):
        if 0 > row_index >= 10 or 0 > column_index >= 10:
            raise OutOfBoundsException()

    def _is_free_area(self, row_index, column_index, direction, length):
        self._check_position(row_index, column_index)
        self._check_position(
            row_index + direction[0] * length,
            column_index + direction[1] * length
        )

        start_row = max(0, row_index - 1)
        end_row = min(row_index + direction[0] * length + 1, 9)
        start_column = max(0, column_index - 1)
        end_column = min(column_index + direction[1] * length + 1, 9)

        for i in range(start_row, end_row + 1):
            for j in range(start_column, end_column + 1):
                if self._board[i][j] != Cell.EMPTY:
                    return False
        return True

    def _place_ship(self, ship, length):
        position = ship.position
        direction = direction_offsets[ship.direction]

        row_index = self._get_row_index(position)
        column_index = self._get_column_index(position)

        if not self._is_free_area(row_index, column_index, direction, length):
            raise InvalidShipPositionException()

        for i in range(length):
            self._board[row_index][column_index] = Cell.DECK
            row_index += direction[0]
            column_index += direction[1]

    def _place_ships(self, ships, length):
        for ship in ships:
            self._place_ship(ship, length)

    def __init__(self, name, layout=None):
        self._name = name
        self._board = [[Cell.EMPTY for _ in range(10)] for _ in range(10)]

        if layout is not None:
            self._place_ships(layout.four_deck, 4)
            self._place_ships(layout.three_deck, 3)
            self._place_ships(layout.two_deck, 2)
            self._place_ships(layout.single_deck, 1)

    def get_name(self):
        return self._name

    def get(self, position):
        row_index = self._get_row_index(position)
        column_index = self._get_column_index(position)

        return self._board[row_index][column_index]

    def set(self, position, cell):
        row_index = self._get_row_index(position)
        column_index = self._get_column_index(position)

        self._check_position(row_index, column_index)

        self._board[row_index][column_index] = cell

    def _is_kill(self, row_index, column_index):
        for dr, dc in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            r, c = row_index + dr, column_index + dc
            while 0 <= r < 10 and 0 <= c < 10 and self._board[r][c] == Cell.HIT:
                r, c = r + dr, c + dc
            if 0 <= r < 10 and 0 <= c < 10 and self._board[r][c] == Cell.DECK:
                return False
        return True

    def shot(self, position):
        row_index = self._get_row_index(position)
        column_index = self._get_column_index(position)

        self._check_position(row_index, column_index)

        match self._board[row_index][column_index]:
            case Cell.EMPTY:
                self._board[row_index][column_index] = Cell.MISS
                return ShotResult.MISS
            case Cell.DECK:
                self._board[row_index][column_index] = Cell.HIT

                if self._is_kill(row_index, column_index):
                    return ShotResult.KILL
                else:
                    return ShotResult.HIT
            case _:
                raise MoveRepeatsException()

    def is_win(self):
        for row in self._board:
            for cell in row:
                if cell == Cell.DECK:
                    return False
        return True

    def print(self):
        Board.print_boards((self,))
