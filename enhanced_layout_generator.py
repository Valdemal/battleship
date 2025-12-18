# fixed_layout_generator.py
import random
from typing import List, Dict

from board import Board
from layout import Layout, Ship, Direction
from position import Position


class FixedLayoutGenerator:
    """Layout generator with multiple algorithms and learning capability"""

    def __init__(self):
        self.learned_layouts = []  # Stores successful layouts
        self.placement_stats = self._init_placement_stats()

    @staticmethod
    def _init_placement_stats() -> Dict:
        """Initialize statistics for ship placement learning"""
        return {
            'four_deck_positions': [],
            'three_deck_positions': [],
            'two_deck_positions': [],
            'single_deck_positions': [],
            'successful_games': 0,
            'total_games': 0
        }

    def generate_layout(self, algorithm: str = "random") -> Layout:
        """Generate layout using specified algorithm with guaranteed validation"""
        if algorithm == "random":
            layout = self._generate_random()
        elif algorithm == "smart":
            layout = self._generate_smart()
        elif algorithm == "learned":
            layout = self._generate_learned()
        else:
            layout = self._generate_random()

        # Always validate the layout
        if self.validate_layout(layout):
            return layout
        else:
            # Fallback to guaranteed valid layout
            return self._get_guaranteed_valid_layout()

    def _generate_random(self) -> Layout:
        """Pure random placement with validation"""
        while True:  # Try multiple times
            try:
                board = [[0 for _ in range(10)] for _ in range(10)]

                four_deck = [self._place_ship(board, 4)]
                three_deck = [self._place_ship(board, 3) for _ in range(2)]
                two_deck = [self._place_ship(board, 2) for _ in range(3)]
                single_deck = [self._place_ship(board, 1) for _ in range(4)]

                layout = Layout(
                    four_deck=four_deck,
                    three_deck=three_deck,
                    two_deck=two_deck,
                    single_deck=single_deck
                )

                if self.validate_layout(layout):
                    return layout
            except Exception:
                continue

    def _generate_smart(self) -> Layout:
        """Smart placement: big ships on edges, small ships scattered - with validation"""
        while True:
            try:
                board = [[0 for _ in range(10)] for _ in range(10)]

                # Place 4-deck ship on edges (higher probability)
                four_deck = [self._place_ship_smart(board, 4, prefer_edges=True)]

                # Place 3-deck ships on edges
                three_deck = [self._place_ship_smart(board, 3, prefer_edges=True) for _ in range(2)]

                # Place 2-deck ships mixed
                two_deck = [self._place_ship_smart(board, 2, prefer_edges=False) for _ in range(3)]

                # Place 1-deck ships in center/middle areas
                single_deck = [self._place_ship_smart(board, 1, prefer_edges=False) for _ in range(4)]

                layout = Layout(
                    four_deck=four_deck,
                    three_deck=three_deck,
                    two_deck=two_deck,
                    single_deck=single_deck
                )

                if self.validate_layout(layout):
                    return layout
            except Exception:
                continue

    def _generate_learned(self) -> Layout:
        """Generate layout based on learned successful patterns"""
        # Use learned layouts if available and valid
        if self.learned_layouts and random.random() < 0.3:
            for layout in random.sample(self.learned_layouts, len(self.learned_layouts)):
                if self.validate_layout(layout):
                    return layout

        # Otherwise use pattern-based generation
        while True:
            try:
                layout = self._generate_pattern_based()
                if self.validate_layout(layout):
                    return layout
            except Exception:
                continue

    def _generate_pattern_based(self) -> Layout:
        """Generate layout based on statistical patterns from successful games"""
        board = [[0 for _ in range(10)] for _ in range(10)]

        # Use learned preferences for each ship type
        four_deck = [self._place_ship_learned(board, 4, 'four_deck_positions')]
        three_deck = [self._place_ship_learned(board, 3, 'three_deck_positions') for _ in range(2)]
        two_deck = [self._place_ship_learned(board, 2, 'two_deck_positions') for _ in range(3)]
        single_deck = [self._place_ship_learned(board, 1, 'single_deck_positions') for _ in range(4)]

        return Layout(
            four_deck=four_deck,
            three_deck=three_deck,
            two_deck=two_deck,
            single_deck=single_deck
        )

    def _place_ship(self, board: List[List[int]], length: int) -> Ship:
        """Place ship randomly with validation"""
        while True:
            row = random.randint(0, 9)
            col = random.randint(0, 9)
            direction = random.choice([Direction.RIGHT, Direction.DOWN])

            if self._can_place_ship(board, row, col, direction, length):
                self._mark_ship_area(board, row, col, direction, length)
                position = Position(column=chr(ord('A') + col), row=row + 1)
                return Ship(position=position, direction=direction)

    def _place_ship_smart(self, board: List[List[int]], length: int, prefer_edges: bool) -> Ship:
        """Place ship with smart positioning preferences"""
        candidates = []

        for row in range(10):
            for col in range(10):
                for direction in [Direction.RIGHT, Direction.DOWN]:
                    if self._can_place_ship(board, row, col, direction, length):
                        score = self._calculate_placement_score(row, col, direction, length, prefer_edges)
                        candidates.append((row, col, direction, score))

        if candidates:
            # Weighted random selection based on score
            candidates.sort(key=lambda x: x[3], reverse=True)
            top_candidates = candidates[:max(3, len(candidates) // 3)]
            row, col, direction, _ = random.choice(top_candidates)
            self._mark_ship_area(board, row, col, direction, length)
            position = Position(column=chr(ord('A') + col), row=row + 1)
            return Ship(position=position, direction=direction)

        return self._place_ship(board, length)  # Fallback to random

    def _place_ship_learned(self, board: List[List[int]], length: int, position_type: str) -> Ship:
        """Place ship based on learned successful positions"""
        learned_positions = self.placement_stats[position_type]

        if learned_positions:
            # Try learned positions first
            for (row, col, direction) in random.sample(learned_positions, min(5, len(learned_positions))):
                if self._can_place_ship(board, row, col, direction, length):
                    self._mark_ship_area(board, row, col, direction, length)
                    position = Position(column=chr(ord('A') + col), row=row + 1)
                    return Ship(position=position, direction=direction)

        # Fallback to smart placement
        prefer_edges = length >= 3
        return self._place_ship_smart(board, length, prefer_edges)

    @staticmethod
    def _calculate_placement_score(row: int, col: int, direction: Direction, length: int,
                                   prefer_edges: bool) -> float:
        """Calculate score for ship placement position"""
        score = 0.0

        # Edge preference scoring
        if prefer_edges:
            # Big ships prefer edges
            edge_distance = min(row, 9 - row, col, 9 - col)
            score += (9 - edge_distance) * 2.0
        else:
            # Small ships prefer center
            center_distance = abs(row - 4.5) + abs(col - 4.5)
            score += (9 - center_distance) * 1.5

        # Direction diversity bonus
        if direction == Direction.RIGHT:
            score += 0.5

        # Avoid very edges for some ships
        if length <= 2 and (row in [0, 9] or col in [0, 9]):
            score -= 3.0

        return score

    @staticmethod
    def _can_place_ship(board: List[List[int]], row: int, col: int, direction: Direction, length: int) -> bool:
        """Check if ship can be placed with proper spacing"""
        if direction == Direction.RIGHT:
            if col + length > 10:
                return False
            # Check the ship area
            for c in range(col, col + length):
                if board[row][c] != 0:
                    return False
        else:  # DOWN
            if row + length > 10:
                return False
            # Check the ship area
            for r in range(row, row + length):
                if board[r][col] != 0:
                    return False
        return True

    @staticmethod
    def _mark_ship_area(board: List[List[int]], row: int, col: int, direction: Direction, length: int):
        """Mark ship position and buffer area"""
        if direction == Direction.RIGHT:
            for c in range(col, col + length):
                board[row][c] = 1
            for r in range(max(0, row - 1), min(10, row + 2)):
                for c in range(max(0, col - 1), min(10, col + length + 1)):
                    if board[r][c] == 0:
                        board[r][c] = 2
        else:  # DOWN
            for r in range(row, row + length):
                board[r][col] = 1
            for r in range(max(0, row - 1), min(10, row + length + 1)):
                for c in range(max(0, col - 1), min(10, col + 2)):
                    if board[r][c] == 0:
                        board[r][c] = 2

    @staticmethod
    def _get_guaranteed_valid_layout() -> Layout:
        """Return a layout that's guaranteed to be valid"""
        return Layout(
            four_deck=[
                Ship(position=Position(column="B", row=2), direction=Direction.DOWN)
            ],
            three_deck=[
                Ship(position=Position(column="F", row=2), direction=Direction.DOWN),
                Ship(position=Position(column="J", row=2), direction=Direction.DOWN)
            ],
            two_deck=[
                Ship(position=Position(column="C", row=8), direction=Direction.RIGHT),
                Ship(position=Position(column="F", row=8), direction=Direction.RIGHT),
                Ship(position=Position(column="I", row=8), direction=Direction.RIGHT)
            ],
            single_deck=[
                Ship(position=Position(column="A", row=5), direction=Direction.RIGHT),
                Ship(position=Position(column="D", row=5), direction=Direction.RIGHT),
                Ship(position=Position(column="G", row=5), direction=Direction.RIGHT),
                Ship(position=Position(column="J", row=5), direction=Direction.RIGHT)
            ]
        )

    @staticmethod
    def validate_layout(layout: Layout) -> bool:
        """Test if layout is valid by creating a Board"""
        try:
            test_board = Board("validation", layout)
            return True
        except Exception:
            return False

    def learn_from_game(self, layout: Layout, game_result: str, survival_rate: float):
        """Learn from game results to improve future layouts"""
        self.placement_stats['total_games'] += 1

        if game_result == "WIN" or survival_rate > 0.7:
            self.placement_stats['successful_games'] += 1

            # Store successful layout (only if valid)
            if self.validate_layout(layout) and len(self.learned_layouts) < 10:
                self.learned_layouts.append(layout)

            # Learn ship positions from successful layout
            self._extract_ship_positions(layout)

    def _extract_ship_positions(self, layout: Layout):
        """Extract and store successful ship positions"""
        # Process 4-deck ships
        for ship in layout.four_deck:
            row, col = self._position_to_indices(ship.position)
            self.placement_stats['four_deck_positions'].append((row, col, ship.direction))

        # Process 3-deck ships
        for ship in layout.three_deck:
            row, col = self._position_to_indices(ship.position)
            self.placement_stats['three_deck_positions'].append((row, col, ship.direction))

        # Process 2-deck ships
        for ship in layout.two_deck:
            row, col = self._position_to_indices(ship.position)
            self.placement_stats['two_deck_positions'].append((row, col, ship.direction))

        # Process 1-deck ships
        for ship in layout.single_deck:
            row, col = self._position_to_indices(ship.position)
            self.placement_stats['single_deck_positions'].append((row, col, ship.direction))

        # Keep only recent positions (limit storage)
        for key in ['four_deck_positions', 'three_deck_positions', 'two_deck_positions', 'single_deck_positions']:
            if len(self.placement_stats[key]) > 20:
                self.placement_stats[key] = self.placement_stats[key][-20:]

    @staticmethod
    def _position_to_indices(position: Position) -> tuple:
        """Convert Position to (row, column) indices"""
        row = position.row - 1
        col = ord(position.column.upper()) - ord('A')
        return row, col

    def get_stats(self) -> Dict:
        """Get current learning statistics"""
        success_rate = (self.placement_stats['successful_games'] /
                        self.placement_stats['total_games'] if self.placement_stats['total_games'] > 0 else 0)

        return {
            'total_games': self.placement_stats['total_games'],
            'successful_games': self.placement_stats['successful_games'],
            'success_rate': success_rate,
            'learned_layouts': len(self.learned_layouts),
            'four_deck_positions': len(self.placement_stats['four_deck_positions']),
            'three_deck_positions': len(self.placement_stats['three_deck_positions']),
            'two_deck_positions': len(self.placement_stats['two_deck_positions']),
            'single_deck_positions': len(self.placement_stats['single_deck_positions'])
        }
