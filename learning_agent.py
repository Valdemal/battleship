# enhanced_learning_agent.py
import random
from typing import Tuple

from board import Board, Cell
from enhanced_layout_generator import FixedLayoutGenerator
from server_message import *


class EnhancedLearningAgent:
    def __init__(self, name: str = "EnhancedLearningAgent", layout_algorithm: str = "smart"):
        self.name = name
        self.layout_algorithm = layout_algorithm
        self.layout_generator = FixedLayoutGenerator()

        # Attack strategy components
        self.probability_map = [[1.0 for _ in range(10)] for _ in range(10)]
        self.hit_streak = []
        self.shot_history = set()
        self.game_history = []
        self.last_results = []

        # Learning parameters
        self.exploration_rate = 0.3
        self.game_phase = 'early'

    def generate_layout(self) -> Layout:
        """Generate layout using selected algorithm"""
        return self.layout_generator.generate_layout(self.layout_algorithm)

    def get_next_move(self, board: Board) -> Position:
        """Choose next move using improved strategy"""
        # Update game phase
        total_moves = len(self.game_history)
        if total_moves < 15:
            self.game_phase = 'early'
        elif total_moves < 40:
            self.game_phase = 'mid'
        else:
            self.game_phase = 'late'

        # Hunt around hits first
        hunt_move = self._hunt_around_hits(board)
        if hunt_move:
            return hunt_move

        # Then use probability-based search
        if random.random() < self.exploration_rate and self.game_phase != 'late':
            return self._explore_strategically(board)
        else:
            return self._exploit_knowledge(board)

    def _hunt_around_hits(self, board: Board) -> Optional[Position]:
        """Look for cells around known hits"""
        for hit_pos in self.hit_streak:
            row, col = self._position_to_indices(hit_pos)

            for dr, dc in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
                r, c = row + dr, col + dc
                if 0 <= r < 10 and 0 <= c < 10:
                    pos = self._indices_to_position(r, c)
                    pos_key = f"{pos.column}{pos.row}"

                    if (board.get(pos) == Cell.EMPTY and
                            pos_key not in self.shot_history):
                        return pos
        return None

    def _explore_strategically(self, board: Board) -> Position:
        """Explore with pattern-based strategy"""
        # Checkerboard pattern for early game
        for r in range(10):
            for c in range((r % 2), 10, 2):
                pos = self._indices_to_position(r, c)
                pos_key = f"{pos.column}{pos.row}"
                if (board.get(pos) == Cell.EMPTY and
                        pos_key not in self.shot_history and
                        self.probability_map[r][c] > 0):
                    return pos

        return self._exploit_knowledge(board)

    def _exploit_knowledge(self, board: Board) -> Position:
        """Exploit current knowledge with improved scoring"""
        candidates = []

        for r in range(10):
            for c in range(10):
                pos = self._indices_to_position(r, c)
                pos_key = f"{pos.column}{pos.row}"

                if (board.get(pos) == Cell.EMPTY and
                        pos_key not in self.shot_history and
                        self.probability_map[r][c] > 0):
                    score = self._calculate_cell_score(r, c)
                    candidates.append((pos, score))

        if candidates:
            candidates.sort(key=lambda x: x[1], reverse=True)
            return candidates[0][0]

        # Fallback: any unexplored cell
        for r in range(10):
            for c in range(10):
                pos = self._indices_to_position(r, c)
                pos_key = f"{pos.column}{pos.row}"
                if board.get(pos) == Cell.EMPTY and pos_key not in self.shot_history:
                    return pos

        return Position(column="A", row=1)

    def _calculate_cell_score(self, row: int, col: int) -> float:
        """Calculate enhanced score for cell"""
        score = self.probability_map[row][col]

        # Bonus for cells near hits
        for dr, dc in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
            r, c = row + dr, col + dc
            if 0 <= r < 10 and 0 <= c < 10 and self.probability_map[r][c] > 1.5:
                score += 0.5

        return score

    def update_knowledge(self, position: Position, result: ShotResult):
        """Update agent's knowledge based on shot result"""
        row, col = self._position_to_indices(position)
        pos_key = f"{position.column}{position.row}"
        self.shot_history.add(pos_key)

        if result == ShotResult.MISS:
            self.probability_map[row][col] = 0

        elif result == ShotResult.HIT:
            self.probability_map[row][col] = 0
            self.hit_streak.append(position)

            # Increase probability in adjacent cells
            for dr, dc in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
                r, c = row + dr, col + dc
                if 0 <= r < 10 and 0 <= c < 10 and self.probability_map[r][c] > 0:
                    self.probability_map[r][c] += 0.8

        elif result == ShotResult.KILL:
            self.probability_map[row][col] = 0

            # Remove hits from streak and mark surrounding area
            self.hit_streak = [hit for hit in self.hit_streak
                               if self._position_to_indices(hit) != (row, col)]

            for dr in [-1, 0, 1]:
                for dc in [-1, 0, 1]:
                    r, c = row + dr, col + dc
                    if 0 <= r < 10 and 0 <= c < 10:
                        self.probability_map[r][c] = max(0, self.probability_map[r][c] - 0.5)

    def learn_from_experience(self, game_result: str, opponent_layout: Optional[Layout] = None,
                              survival_rate: float = 0.0, current_layout: Optional[Layout] = None):
        """Learn from completed game including layout performance"""
        # Learn from layout performance
        if current_layout:
            self.layout_generator.learn_from_game(current_layout, game_result, survival_rate)

        # Adjust exploration rate based on performance
        if game_result == "WIN":
            self.exploration_rate = max(0.1, self.exploration_rate * 0.9)
        else:
            self.exploration_rate = min(0.5, self.exploration_rate * 1.1)

        # Reset for next game but keep some learning
        self.probability_map = [[1.0 for _ in range(10)] for _ in range(10)]
        self.hit_streak = []
        self.game_history = []
        self.last_results = []
        # Note: shot_history is kept to avoid repeating patterns

    def get_learning_stats(self) -> Dict:
        """Get learning statistics"""
        return self.layout_generator.get_stats()

    @staticmethod
    def _position_to_indices(position: Position) -> tuple:
        row = position.row - 1
        col = ord(position.column.upper()) - ord('A')
        return row, col

    @staticmethod
    def _indices_to_position(row: int, col: int) -> Position:
        return Position(column=chr(ord('A') + col), row=row + 1)


class EnhancedLearningAgentClient:
    def __init__(self, layout_algorithm: str = "smart"):
        self.agent = EnhancedLearningAgent(layout_algorithm=layout_algorithm)
        self.current_layout = None

    def process_server_response(self, message: ServerMessage, last_move: Optional[Position],
                                boards: Tuple[Board, Board]):
        """Process server response and update agent's knowledge"""
        if (message.type == ServerMessageType.TURN_REQUEST and hasattr(message, 'last_shot_result')
                and message.last_shot_result and last_move):
            self.agent.update_knowledge(last_move, message.last_shot_result)
            self.agent.last_results.append(message.last_shot_result)
            self.agent.game_history.append(('our_move', last_move, message.last_shot_result))

        if hasattr(message, 'opponent_move') and message.opponent_move:
            self.agent.game_history.append(('opponent_move', message.opponent_move, None))

    def get_next_move(self, board: Board) -> Position:
        """Get next move from learning agent"""
        return self.agent.get_next_move(board)

    def generate_layout(self) -> Layout:
        """Generate a layout using the selected algorithm"""
        self.current_layout = self.agent.generate_layout()
        return self.current_layout

    def game_over(self, game_result: str, opponent_layout: Optional[Layout] = None):
        """Handle game end and trigger learning"""
        # Calculate survival rate (how many of our ships survived)
        survival_rate = self._calculate_survival_rate()
        self.agent.learn_from_experience(game_result, opponent_layout, survival_rate, self.current_layout)

    @staticmethod
    def _calculate_survival_rate() -> float:
        """Calculate what percentage of our ships survived"""
        # This would need access to the final board state
        # For now, return a default value
        return 0.5

    def get_stats(self) -> Dict:
        """Get agent learning statistics"""
        return self.agent.get_learning_stats()
