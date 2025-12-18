# tournament_client.py
import argparse
import socket

from board import *
from learning_agent import EnhancedLearningAgentClient
from server_message import *

HOST = 'localhost'
PORT = 9001


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--algorithm', choices=['random', 'smart', 'learned'],
                        default='smart', help='Layout algorithm')
    args = parser.parse_args()

    agent_client = EnhancedLearningAgentClient(layout_algorithm=args.algorithm)

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server_socket:
            server_socket.connect((HOST, PORT))

            message = ServerMessage.parse_raw(server_socket.recv(1024).decode())
            if message.type == ServerMessageType.LAYOUT_REQUEST:
                opponent_name = f"{message.address}:{message.port}"
            elif message.type == ServerMessageType.GAME_OVER:
                agent_client.game_over(message.game_result)
                return

            layout = agent_client.generate_layout()
            server_socket.sendall(layout.json().encode())

            self_board = Board("self", layout)
            opponent_board = Board(opponent_name)
            boards = (opponent_board, self_board)

            last_move = None
            while True:
                message = ServerMessage.parse_raw(server_socket.recv(1024).decode())

                if message.type == ServerMessageType.TURN_REQUEST:
                    agent_client.process_server_response(message, last_move, boards)

                    if message.last_shot_result is not None and last_move:
                        match message.last_shot_result:
                            case ShotResult.MISS:
                                boards[0].set(last_move, Cell.MISS)
                            case ShotResult.HIT:
                                boards[0].set(last_move, Cell.HIT)
                            case ShotResult.KILL:
                                boards[0].set(last_move, Cell.HIT)

                    if message.opponent_move is not None:
                        boards[1].shot(message.opponent_move)

                    last_move = agent_client.get_next_move(boards[0])
                    server_socket.sendall(last_move.json().encode())

                elif message.type == ServerMessageType.GAME_OVER:
                    if message.last_shot_result and last_move:
                        agent_client.process_server_response(message, last_move, boards)

                    print("Game Over - ", end="")
                    if message.game_result == GameResult.WIN:
                        print("Victory!")
                    else:
                        print("Defeat")

                    agent_client.game_over(message.game_result)
                    break

    except Exception as e:
        print(f"Client error: {e}")


if __name__ == "__main__":
    main()
