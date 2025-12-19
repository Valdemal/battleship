import json
import multiprocessing
import click
import time
from datetime import datetime
from typing import List, Dict
import server, good_client

from journal import print_game_table

def run_single_game(alg1: str, alg2: str, game_id: int) -> Dict:
    """Run a single game between two agents using the existing server"""
    print(f"Game {game_id}: {alg1} vs {alg2}")

    server_process = multiprocessing.Process(target=server.main, daemon=True)
    server_process.start()
    time.sleep(1)

    client1_process = multiprocessing.Process(target=good_client.run_client, args=[alg1, 9002], daemon=True)
    client1_process.start()
    client2_process = multiprocessing.Process(target=good_client.run_client, args=[alg2, 9003], daemon=True)
    client2_process.start()

    client1_process.join(timeout=30)
    client2_process.join(timeout=30)

    server_process.terminate()
    server_process.join(timeout=5)

def run_tournament(alg1: str, alg2: str, num_games: int) -> List[Dict]:
    """Run multiple games between two algorithms"""
    for game_id in range(1, num_games + 1):
        run_single_game(alg1, alg2, game_id)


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


@click.command()
@click.option('--alg1', 
              type=click.Choice(['random', 'smart', 'learned']),
              default='smart',
              show_default=True,
              help='First algorithm')
@click.option('--alg2',
              type=click.Choice(['random', 'smart', 'learned']),
              default='random',
              show_default=True,
              help='Second algorithm')
@click.option('--games',
              type=click.IntRange(min=1),
              default=10,
              show_default=True,
              help='Number of games to play')
@click.option('--output',
              type=click.Path(writable=True),
              help='Output filename for results')
def main(alg1, alg2, games, output):
    multiprocessing.set_start_method('spawn')

    click.secho(f"Starting tournament: {alg1} vs {alg2} for {games} games", fg='green')
    click.echo("Using existing server-client architecture...")

    start_time = time.time()
    run_tournament(alg1, alg2, games)
    end_time = time.time()

    click.secho(f"\nTournament completed in {end_time - start_time:.1f} seconds\n", fg='green')
    print_game_table()

if __name__ == '__main__':
    main()
