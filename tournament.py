# simple_tournament.py
import argparse
import json
import subprocess
import sys
import time
from datetime import datetime
from typing import List, Dict

from journal import print_game_table


def run_single_game(alg1: str, alg2: str, game_id: int, server_port: int = 9001) -> Dict:
    """Run a single game between two agents using the existing server"""
    print(f"Game {game_id}: {alg1} vs {alg2}")

    # Start the server
    server_process = subprocess.Popen(
        [sys.executable, "server.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    # Wait for server to start
    time.sleep(2)

    # Start two clients
    client1_process = subprocess.Popen(
        [sys.executable, "good_client.py", "--algorithm", alg1],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    client2_process = subprocess.Popen(
        [sys.executable, "good_client.py", "--algorithm", alg2],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    # Wait for game to complete
    client1_output, client1_error = client1_process.communicate()
    client2_output, client2_error = client2_process.communicate()

    # Parse results from client outputs
    result = parse_game_result(client1_output, client2_output, alg1, alg2, game_id)

    # Clean up
    server_process.terminate()
    server_process.wait()

    return result


def parse_game_result(output1: str, output2: str, alg1: str, alg2: str, game_id: int) -> Dict:
    """Parse the game result from client outputs"""
    result = {
        'game_id': game_id,
        'algorithm1': alg1,
        'algorithm2': alg2,
        'winner': None,
        'moves': 0,
        'client1_output': output1,
        'client2_output': output2
    }

    # Parse winner from outputs
    if "Victory!" in output1:
        result['winner'] = alg1
    elif "Victory!" in output2:
        result['winner'] = alg2
    elif "Defeat" in output1:
        result['winner'] = alg2
    elif "Defeat" in output2:
        result['winner'] = alg1

    # Count moves (approximate)
    moves1 = output1.count("Agent's move:")
    moves2 = output2.count("Agent's move:")
    result['moves'] = max(moves1, moves2)

    return result


def run_tournament(alg1: str, alg2: str, num_games: int) -> List[Dict]:
    """Run multiple games between two algorithms"""
    results = []

    for game_id in range(1, num_games + 1):
        try:
            result = run_single_game(alg1, alg2, game_id)
            results.append(result)

            # Print progress
            wins_alg1 = sum(1 for r in results if r['winner'] == alg1)
            wins_alg2 = sum(1 for r in results if r['winner'] == alg2)
            print(f"Progress: {alg1} {wins_alg1}/{game_id} vs {alg2} {wins_alg2}/{game_id}")

        except Exception as e:
            print(f"Game {game_id} failed: {e}")
            results.append({
                'game_id': game_id,
                'algorithm1': alg1,
                'algorithm2': alg2,
                'winner': 'error',
                'moves': 0,
                'error': str(e)
            })

        # Small delay between games
        time.sleep(1)

    return results


def print_tournament_summary(results: List[Dict], alg1: str, alg2: str):
    """Print tournament summary"""
    print("\n" + "=" * 60)
    print("TOURNAMENT SUMMARY")
    print("=" * 60)

    total_games = len(results)
    wins_alg1 = sum(1 for r in results if r['winner'] == alg1)
    wins_alg2 = sum(1 for r in results if r['winner'] == alg2)
    errors = sum(1 for r in results if r['winner'] == 'error')

    win_rate1 = wins_alg1 / total_games if total_games > 0 else 0
    win_rate2 = wins_alg2 / total_games if total_games > 0 else 0

    print(f"Total Games: {total_games}")
    print(f"{alg1}: {wins_alg1} wins ({win_rate1:.1%})")
    print(f"{alg2}: {wins_alg2} wins ({win_rate2:.1%})")
    print(f"Errors: {errors}")

    # Average moves
    successful_games = [r for r in results if r['winner'] in [alg1, alg2]]
    if successful_games:
        avg_moves = sum(r['moves'] for r in successful_games) / len(successful_games)
        print(f"Average moves per game: {avg_moves:.1f}")

    # Win rate progression
    print(f"\nWin Rate Progression:")
    chunk_size = max(1, total_games // 5)
    for i in range(0, total_games, chunk_size):
        chunk = results[i:i + chunk_size]
        chunk_wins1 = sum(1 for r in chunk if r['winner'] == alg1)
        chunk_wins2 = sum(1 for r in chunk if r['winner'] == alg2)
        chunk_total = len([r for r in chunk if r['winner'] in [alg1, alg2]])

        if chunk_total > 0:
            rate1 = chunk_wins1 / chunk_total
            rate2 = chunk_wins2 / chunk_total
            print(
                f"Games {i + 1}-{i + len(chunk)}: {alg1} {chunk_wins1}/{chunk_total} ({rate1:.0%}) vs {alg2} {chunk_wins2}/{chunk_total} ({rate2:.0%})")


def save_results(results: List[Dict], filename: str = None):
    """Save tournament results to file"""
    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"tournament_results_{timestamp}.json"

    output = {
        'timestamp': datetime.now().isoformat(),
        'results': results,
        'summary': {
            'total_games': len(results),
            'algorithm1': results[0]['algorithm1'] if results else '',
            'algorithm2': results[0]['algorithm2'] if results else '',
            'wins_alg1': sum(1 for r in results if r['winner'] == results[0]['algorithm1']) if results else 0,
            'wins_alg2': sum(1 for r in results if r['winner'] == results[0]['algorithm2']) if results else 0,
        }
    }

    with open(filename, 'w') as f:
        json.dump(output, f, indent=2)

    print(f"Results saved to: {filename}")
    return filename


def main():
    parser = argparse.ArgumentParser(description='Run Sea Battle Tournament via Server')
    parser.add_argument('--alg1', choices=['random', 'smart', 'learned'],
                        default='random', help='First algorithm')
    parser.add_argument('--alg2', choices=['random', 'smart', 'learned'],
                        default='random', help='Second algorithm')
    parser.add_argument('--games', type=int, default=1, help='Number of games to play')
    parser.add_argument('--output', help='Output filename for results')

    args = parser.parse_args()

    print(f"Starting tournament: {args.alg1} vs {args.alg2} for {args.games} games")
    print("Using existing server-client architecture...")

    start_time = time.time()
    results = run_tournament(args.alg1, args.alg2, args.games)
    end_time = time.time()

    print_tournament_summary(results, args.alg1, args.alg2)
    save_results(results, args.output)

    print(f"\nTournament completed in {end_time - start_time:.1f} seconds\n")
    print_game_table()


if __name__ == "__main__":
    main()
