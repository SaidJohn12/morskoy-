import unittest
from battleship.core import Board, make_random_board, FLEET
from battleship.my_bot import MyBot

class BattleshipTests(unittest.TestCase):
    def test_random_board_is_legal_and_has_correct_fleet(self):
        b = make_random_board(__import__("random").Random(10))
        self.assertEqual(sorted([len(s.cells) for s in b.ships], reverse=True), sorted(FLEET, reverse=True))
        self.assertEqual(len(b.occupied), sum(FLEET))
        for i, a in enumerate(b.ships):
            for other in b.ships[i+1:]:
                for r,c in a.cells:
                    for dr in (-1,0,1):
                        for dc in (-1,0,1):
                            self.assertNotIn((r+dr,c+dc), other.cells)

    def test_mybot_placement(self):
        b = MyBot(3).place_ships()
        self.assertEqual(len(b.ships), 10)
        self.assertEqual(len(b.occupied), 20)

    def test_no_repeat_shots(self):
        b = MyBot(4).place_ships()
        p = next(iter(b.occupied))
        self.assertIn(b.shoot(p), ("hit", "sunk"))
        with self.assertRaises(ValueError):
            b.shoot(p)

if __name__ == "__main__":
    unittest.main()
