import os
import pickle
from collections import Counter

JOURNAL_FILE_NAME = "journal.json"


def run_win_to_journal(client_name):
    journal = get_journal()
    journal[client_name] += 1

    with open(JOURNAL_FILE_NAME, 'wb') as f:
        pickle.dump(journal, f)


def get_journal():
    if not os.path.exists(JOURNAL_FILE_NAME) or os.path.getsize(JOURNAL_FILE_NAME) == 0:
        return Counter()
    else:
        with open(JOURNAL_FILE_NAME, 'rb') as f:
            return Counter(pickle.load(f))


def print_game_table():
    for address, wins_count in get_journal().items():
        print(address.rjust(15) + '|' + str(wins_count).rjust(10))
