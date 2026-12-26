"""Student bot: legal randomized placement + probability-based targeting."""
from __future__ import annotations
import random
from .core import SIZE, FLEET, Board

class MyBot:
    name = "MyBot"

    def __init__(self, seed=None):
        self.rng = random.Random(seed)

    def place_ships(self):
        """Place all ten ships without overlap or touching (even diagonally)."""
        board = Board()
        lengths = sorted(FLEET, reverse=True)

        def options(length):
            out = []
            for r in range(SIZE):
                for c in range(SIZE):
                    for dr, dc in ((0, 1), (1, 0)):
                        cells = [(r + i * dr, c + i * dc) for i in range(length)]
                        if all(board.inside(p) for p in cells) and board.can_place(cells):
                            out.append(cells)
            self.rng.shuffle(out)
            return out

        def search(index):
            if index == len(lengths):
                return True
            for cells in options(lengths[index]):
                board.place_ship(cells)
                if search(index + 1):
                    return True
                ship = board.ships.pop()
                board.occupied.difference_update(ship.cells)
            return False

        if not search(0):
            raise RuntimeError("Could not place fleet.")
        return board

    def choose_shot(self, view):
        """Choose the unknown cell covered by the most legal remaining-ship placements."""
        unknown = set(view.unknown_points())
        if not unknown:
            raise RuntimeError("No unknown cells remain.")
        hits = set(view.hits)
        misses = set(view.points_of("miss"))
        remaining = list(view.remaining_ships)
        scores = {p: 0.0 for p in unknown}

        # Generate every placement compatible with observations. Placements must
        # include all currently-hit cells belonging to the active target cluster.
        # The simpler global scoring remains useful even when several ships are hit.
        for length in remaining:
            for r in range(SIZE):
                for c in range(SIZE):
                    for dr, dc in ((0, 1), (1, 0)):
                        cells = [(r + i * dr, c + i * dc) for i in range(length)]
                        if not all(0 <= rr < SIZE and 0 <= cc < SIZE for rr, cc in cells):
                            continue
                        cellset = set(cells)
                        if cellset & misses:
                            continue
                        # A placement cannot explain a hit if it does not contain it;
                        # score only cells that could be part of a ship consistent
                        # with at least one observed hit, or any placement in hunt mode.
                        if hits and not (cellset & hits):
                            # Still allow other ships to be represented, but downweight.
                            weight = 0.15
                        else:
                            weight = 1.0
                        for p in cellset & unknown:
                            scores[p] += weight

        # When a hit exists, favor orthogonal neighbors to finish that ship.
        if hits:
            for r, c in hits:
                for p in ((r-1,c),(r+1,c),(r,c-1),(r,c+1)):
                    if p in scores:
                        scores[p] += 3.0

        best_score = max(scores.values())
        best = [p for p, score in scores.items() if score == best_score]
        # Random tie-break avoids a fixed predictable pattern.
        return self.rng.choice(best)
