"""Core rules and simulation engine for a 10x10 Battleship game."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Set, Tuple
import random

Point = Tuple[int, int]
SIZE = 10
FLEET = [4, 3, 3, 2, 2, 2, 1, 1, 1, 1]

@dataclass
class Ship:
    cells: Set[Point]
    hits: Set[Point]

    @property
    def sunk(self) -> bool:
        return self.cells <= self.hits

class Board:
    def __init__(self):
        self.ships: List[Ship] = []
        self.occupied: Set[Point] = set()
        self.shots: Set[Point] = set()

    @staticmethod
    def inside(p: Point) -> bool:
        r, c = p
        return 0 <= r < SIZE and 0 <= c < SIZE

    def can_place(self, cells: Iterable[Point]) -> bool:
        cells = set(cells)
        if not cells or any(not self.inside(p) for p in cells):
            return False
        if self.occupied & cells:
            return False
        # Ships may not touch, including diagonally.
        for r, c in cells:
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    q = (r + dr, c + dc)
                    if q in self.occupied:
                        return False
        return True

    def place_ship(self, cells: Iterable[Point]) -> None:
        cells = set(cells)
        if not self.can_place(cells):
            raise ValueError(f"Invalid ship placement: {sorted(cells)}")
        rows = {r for r, _ in cells}
        cols = {c for _, c in cells}
        if len(rows) != 1 and len(cols) != 1:
            raise ValueError("A ship must be straight.")
        ordered = sorted(cells)
        if len(rows) == 1:
            cs = sorted(c for _, c in cells)
            if cs != list(range(cs[0], cs[0] + len(cs))):
                raise ValueError("Ship cells must be contiguous.")
        else:
            rs = sorted(r for r, _ in cells)
            if rs != list(range(rs[0], rs[0] + len(rs))):
                raise ValueError("Ship cells must be contiguous.")
        self.ships.append(Ship(cells, set()))
        self.occupied |= cells

    def shoot(self, p: Point) -> str:
        if not self.inside(p) or p in self.shots:
            raise ValueError("Shot is outside the board or was already made.")
        self.shots.add(p)
        for ship in self.ships:
            if p in ship.cells:
                ship.hits.add(p)
                return "sunk" if ship.sunk else "hit"
        return "miss"

    @property
    def all_sunk(self) -> bool:
        return all(s.sunk for s in self.ships)

    def view(self) -> "PlayerView":
        return PlayerView(self)

class PlayerView:
    """Information visible to a shooter; opponent ship locations are hidden."""
    def __init__(self, board: Board):
        self._board = board

    def state(self, point: Point) -> str:
        if point not in self._board.shots:
            return "unknown"
        for ship in self._board.ships:
            if point in ship.hits:
                return "sunk" if ship.sunk else "hit"
        return "miss"

    def points_of(self, state: str) -> List[Point]:
        return [(r, c) for r in range(SIZE) for c in range(SIZE)
                if self.state((r, c)) == state]

    def unknown_points(self) -> List[Point]:
        return self.points_of("unknown")

    @property
    def remaining_ships(self) -> List[int]:
        return sorted([len(s.cells) for s in self._board.ships if not s.sunk], reverse=True)

    @property
    def shots_fired(self) -> int:
        return len(self._board.shots)

    @property
    def hits(self) -> List[Point]:
        # Only hits on ships that have not yet sunk should guide targeting.
        return self.points_of("hit")

def make_random_board(rng: random.Random) -> Board:
    board = Board()
    # Randomized backtracking makes a valid fleet reliably.
    ships = sorted(FLEET, reverse=True)
    def candidates(length: int):
        result = []
        for r in range(SIZE):
            for c in range(SIZE):
                for dr, dc in ((0, 1), (1, 0)):
                    cells = [(r + i * dr, c + i * dc) for i in range(length)]
                    if all(board.inside(p) for p in cells) and board.can_place(cells):
                        result.append(cells)
        rng.shuffle(result)
        return result
    def backtrack(i: int) -> bool:
        if i == len(ships):
            return True
        for cells in candidates(ships[i]):
            board.place_ship(cells)
            if backtrack(i + 1):
                return True
            ship = board.ships.pop()
            board.occupied -= ship.cells
        return False
    if not backtrack(0):
        raise RuntimeError("Could not generate a valid fleet.")
    return board

class RandomBot:
    name = "RandomBot"
    def __init__(self, seed=None): self.rng = random.Random(seed)
    def place_ships(self): return make_random_board(self.rng)
    def choose_shot(self, view): return self.rng.choice(view.unknown_points())

class HuntBot(RandomBot):
    name = "HuntBot"
    def choose_shot(self, view):
        unknown = view.unknown_points()
        hits = view.hits
        # If there is a known unsunk hit, search its orthogonal neighbors.
        for r, c in hits:
            for q in ((r-1,c),(r+1,c),(r,c-1),(r,c+1)):
                if 0 <= q[0] < SIZE and 0 <= q[1] < SIZE and q in unknown:
                    return q
        return self.rng.choice(unknown)

class ParityBot(RandomBot):
    name = "ParityBot"
    def choose_shot(self, view):
        unknown = view.unknown_points()
        candidates = [p for p in unknown if (p[0] + p[1]) % 2 == 0]
        return self.rng.choice(candidates or unknown)

def play_game(bot_a, bot_b, seed=0, max_turns=200):
    rng = random.Random(seed)
    board_a = bot_a.place_ships()
    board_b = bot_b.place_ships()
    shots = [0, 0]
    # Alternating turns. A hit grants another shot.
    current = 0
    bots = [bot_a, bot_b]
    targets = [board_b, board_a]
    while not board_a.all_sunk and not board_b.all_sunk and sum(shots) < max_turns * 2:
        view = targets[current].view()
        p = bots[current].choose_shot(view)
        result = targets[current].shoot(p)
        shots[current] += 1
        if result == "miss":
            current = 1 - current
    winner = 0 if board_b.all_sunk else 1
    return winner, shots[winner], shots
