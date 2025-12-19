import socket
import click

from board import *
from journal import run_win_to_journal
from learning_agent import EnhancedLearningAgentClient  # Your existing agent
from server_message import *

HOST = 'localhost'
PORT = 9001


def safe_recv(sock, buffer_size=1024):
    """Safely receive and decode data with error handling"""
    try:
        data = sock.recv(buffer_size)
        if not data:
            print("NO DATA")
            return None  # Connection closed
        return data.decode('utf-8')
    except (ConnectionResetError, ConnectionAbortedError, socket.timeout) as e:
        print(e)
        return None
    except UnicodeDecodeError:
        print("Warning: Received invalid data from server")
        return None


def safe_parse_message(raw_data):
    """Safely parse server message with error handling"""
    if not raw_data:
        return None

    try:
        return ServerMessage.parse_raw(raw_data)
    except json.JSONDecodeError as e:
        print(f"JSON parsing error: {e}")
        print(f"Raw data received: {raw_data[:100]}...")  # Log first 100 chars
        return None
    except Exception as e:
        print(f"Message parsing error: {e}")
        return None

def run_client(algorithm: str, clientport: int):
    agent_client = EnhancedLearningAgentClient(algorithm)

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server_socket:
            server_socket.bind((HOST, clientport))
            server_socket.connect((HOST, PORT))
            # server_socket.settimeout(10.0)  # Add timeout to prevent hanging
            print("Connected to server")
            print()

            # Initial message handling
            raw_data = safe_recv(server_socket)
            if not raw_data:
                print("Server disconnected immediately")
                return

            message = safe_parse_message(raw_data)
            if not message:
                print("Failed to parse initial server message")
                return

            match message.type:
                case ServerMessageType.LAYOUT_REQUEST:
                    opponent_name = f"{message.address}:{message.port}"
                    print(f"Opponent: {opponent_name}")
                    print()
                case ServerMessageType.GAME_OVER:
                    agent_client.game_over(message.game_result, getattr(message, 'opponent_layout', None))
                    return
                case _:
                    print(f"Unexpected initial message type: {message.type}")
                    return

            # Generate layout and send to server
            layout = agent_client.generate_layout()
            try:
                server_socket.sendall(layout.json().encode())
            except (BrokenPipeError, ConnectionResetError):
                print("Server disconnected during layout submission")
                return

            # Initialize boards
            self_board = Board("self", layout)
            opponent_board = Board(opponent_name)
            boards = (opponent_board, self_board)
            Board.print_boards(boards)
            print()

            last_move = None
            game_active = True

            while game_active:
                # Receive message with error handling
                raw_data = safe_recv(server_socket)
                if not raw_data:
                    print("Server disconnected during game")
                    break

                message = safe_parse_message(raw_data)
                if not message:
                    print("Failed to parse server message, ending game")
                    break

                match message.type:
                    case ServerMessageType.TURN_REQUEST:
                        try:
                            agent_client.process_server_response(message, last_move, boards)

                            # Update board display
                            if (hasattr(message, 'last_shot_result') and
                                    message.last_shot_result and last_move):
                                match message.last_shot_result:
                                    case ShotResult.MISS:
                                        print("Miss")
                                        boards[0].set(last_move, Cell.MISS)
                                    case ShotResult.HIT:
                                        print("Hit")
                                        boards[0].set(last_move, Cell.HIT)
                                    case ShotResult.KILL:
                                        print("Kill")
                                        boards[0].set(last_move, Cell.HIT)

                            if (hasattr(message, 'opponent_move') and
                                    message.opponent_move):
                                print(f"Opponent's move: {message.opponent_move.column}{message.opponent_move.row}")
                                try:
                                    boards[1].shot(message.opponent_move)
                                except MoveRepeatsException:
                                    print("Warning: Server sent duplicate move")

                            Board.print_boards(boards)
                            print()

                            # Get next move from agent
                            last_move = agent_client.get_next_move(boards[0])
                            print(f"Agent's move: {last_move.column}{last_move.row}")

                            # Send move with error handling
                            try:
                                server_socket.sendall(last_move.json().encode())
                            except (BrokenPipeError, ConnectionResetError):
                                print("Server disconnected during move submission")
                                game_active = False

                        except Exception as e:
                            print(f"Error during turn processing: {e}")
                            game_active = False

                    case ServerMessageType.GAME_OVER:
                        print("\nRECIEVED END OF GAME MESSAGE\n")
                        try:
                            if (hasattr(message, 'last_shot_result') and
                                    message.last_shot_result and last_move):
                                agent_client.process_server_response(message, last_move, boards)

                            print("Game Over - ", end="")
                            if message.game_result == GameResult.WIN:
                                print("Victory!")
                                run_win_to_journal(f"{HOST}:{clientport}")
                                agent_client.game_over("WIN", getattr(message, 'opponent_layout', None))
                            else:
                                print("Defeat")
                                agent_client.game_over("LOSE", getattr(message, 'opponent_layout', None))

                            if (hasattr(message, 'opponent_layout') and
                                    message.opponent_layout and opponent_board is not None):
                                real_opponent_board = Board(opponent_board.get_name(), message.opponent_layout)
                                for row_index in range(10):
                                    for column_index in range(10):
                                        position = Position(column=chr(ord("A") + column_index), row=row_index + 1)
                                        if opponent_board.get(position) != Cell.EMPTY:
                                            real_opponent_board.set(position, opponent_board.get(position))
                                print("Final opponent board:")
                                real_opponent_board.print()
                        except Exception as e:
                            print(f"Error during game over processing: {e}")

                        break

    except socket.timeout:
        print("Connection timeout - server not responding")
    except ConnectionRefusedError:
        print("Could not connect to server - make sure it's running")
    except Exception as e:
        print(f"Unexpected error: {e}")

    print("Client shutting down")

@click.command()
@click.option('--algorithm', '-a',
              type=click.Choice(['random', 'smart', 'learned']),
              default='smart',
              show_default=True,
              help='Layout algorithm to use')
@click.option('--clientport', '-c',
              type=int,
              help='Client port number')
def main(algorithm: str, clientport: int):
    run_client(algorithm, clientport)

if __name__ == '__main__':
    main()
