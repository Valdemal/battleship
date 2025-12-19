import socket
import threading

from board import *
from server_message import *

HOST = 'localhost'
PORT = 9001

TIMEOUT = 10


class Exception(Exception):
    def __init__(self):
        super().__init__("")


class Room(threading.Thread):
    @classmethod
    def _get_name(cls, address):
        return f"{address[0]}:{address[1]}"

    def __init__(self, first_client, first_client_address, second_client, second_client_address):
        super().__init__(daemon=True)

        self._clients = (first_client, second_client)
        self._addresses = (first_client_address, second_client_address)
        self._names = (
            Room._get_name(first_client_address),
            Room._get_name(second_client_address)
        )

    def win(self, turn, layouts, last_turn_results, last_moves):
        opponent_turn = 1 - turn
        client = self._clients[turn]
        opponent = self._clients[opponent_turn]

        print(f"Победил {self._names[opponent_turn]}")
        print()

        try:
            client.sendall(GameOver(
                game_result=GameResult.WIN,
                opponent_layout=layouts[opponent_turn],
                last_shot_result=last_turn_results[turn],
                opponent_move=last_moves[turn]
            ).json().encode())
        except:
            pass

        try:
            opponent.sendall(GameOver(
                game_result=GameResult.LOOSE,
                opponent_layout=layouts[turn],
                last_shot_result=last_turn_results[opponent_turn],
                opponent_move=last_moves[turn]
            ).json().encode())
        except:
            pass

    def loose(self, turn, layouts, last_turn_results, last_moves):
        self.win(1 - turn, layouts, last_turn_results, last_moves)

    def run(self):
        layouts = (None, None)
        last_turn_results = [None, None]
        last_moves = [None, None]

        try:
            self._clients[0].sendall(LayoutRequest(
                address=self._addresses[1][0],
                port=self._addresses[1][1]
            ).json().encode())
            first_client_layout = Layout.parse_raw(self._clients[0].recv(1024))
            first_client_board = Board(self._names[0], first_client_layout)
        except:
            self.loose(0, layouts, last_turn_results, last_moves)
            return

        try:
            self._clients[1].sendall(LayoutRequest(
                address=self._addresses[0][0],
                port=self._addresses[0][1]
            ).json().encode())
            second_client_layout = Layout.parse_raw(self._clients[1].recv(1024))
            second_client_board = Board(self._names[1], second_client_layout)
        except:
            self.loose(1, layouts, last_turn_results, last_moves)
            return

        layouts = (first_client_layout, second_client_layout)
        boards = (first_client_board, second_client_board)

        turn = 0
        while True:
            opponent_turn = 1 - turn
            client = self._clients[turn]
            opponent = self._clients[opponent_turn]

            try:
                client.sendall(TurnRequest(
                    last_shot_result=last_turn_results[turn],
                    opponent_move=last_moves[opponent_turn]
                ).json().encode())
                last_moves[turn] = Position.parse_raw(client.recv(1024).decode())

                opponent_board = boards[opponent_turn]
                last_turn_results[turn] = opponent_board.shot(last_moves[turn])
            except:
                self.loose(turn, layouts, last_turn_results, last_moves)
                return

            Board.print_boards(boards)
            print()

            if opponent_board.is_win():
                self.win(turn, layouts, last_turn_results, last_moves)
                return

            turn = opponent_turn

def main():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server_socket:
        server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_socket.bind((HOST, PORT))
        server_socket.listen()

        print(f"Запущен сервер {HOST}:{PORT}")
        print()

        first_client_socket = None
        first_client_address = None

        while True:
            client_socket, client_address = server_socket.accept()
            print(f"Подключился клиент {client_address[0]}:{client_address[1]}")
            print()

            if first_client_socket is None:
                first_client_socket = client_socket
                first_client_address = client_address
                continue

            Room(first_client_socket, first_client_address, client_socket, client_address).start()

            first_client_socket = None
            first_client_address = None

if __name__ == '__main__':
    main()