"""Run Battleship bot tournaments."""
import argparse
from battleship.core import RandomBot, HuntBot, ParityBot, play_game
from battleship.my_bot import MyBot

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--games", type=int, default=100)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--bot", default="MyBot")
    args = parser.parse_args()
    opponents = [RandomBot, HuntBot, ParityBot]
    for index, opponent_cls in enumerate(opponents):
        wins, shots = 0, []
        for i in range(args.games):
            student = MyBot(seed=args.seed + i)
            opponent = opponent_cls(seed=args.seed + 100000 + i)
            winner, winning_shots, _ = play_game(student, opponent, args.seed + index * 1000000 + i)
            if winner == 0:
                wins += 1
                shots.append(winning_shots)
        rate = 100.0 * wins / args.games
        avg = sum(shots) / len(shots) if shots else 0
        print(f"vs {opponent_cls.name}: wins={wins}/{args.games} ({rate:.1f}%), "
              f"average shots in wins={avg:.1f}")
if __name__ == "__main__":
    main()
