import csv
import re
import subprocess
import sys
from datetime import datetime

GAMES_PER_SIDE = 10 

# Format: (Display Name, "module.path ClassName")
MATCHUPS = [
    (
        ("TwoDistance", "agents.Group053.Variants TwoDistanceMCTS"),
        ("BFS", "agents.Group053.Variants BFSMCTS"),
    ),
    (
        ("TwoDistance", "agents.Group053.Variants TwoDistanceMCTS"),
        ("TwoDistanceFallback", "agents.Group053.Variants TwoDistanceFallback"),
    ),
]

OUTPUT_CSV = "benchmark_results.csv"


def run_game(p1_cmd: str, p2_cmd: str) -> tuple[str, float]:
    """Runs a single Hex.py match and returns (winner_colour, duration_sec)."""
    cmd = [sys.executable, "../../Hex.py", "-p1", p1_cmd, "-p2", p2_cmd]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    output = proc.stdout + "\n" + proc.stderr

    # Parse winner from Hex.py output
    winner_match = re.search(r"winner,(Red|Blue),WIN", output)
    winner = winner_match.group(1) if winner_match else "ERROR"

    # Parse game duration
    time_match = re.search(r"Total Game Time:\s*([\d.]+)s", output)
    duration = float(time_match.group(1)) if time_match else 0.0

    if winner == "ERROR":
        print("  [!] Game failed or output could not be parsed:")
        print(output[-400:])

    return winner, duration


def main():
    rows = []
    print(f"Starting benchmark ({GAMES_PER_SIDE * 2} games per matchup)...\n")

    for (name_a, cmd_a), (name_b, cmd_b) in MATCHUPS:
        stats = {
            name_a: {"wins": 0, "red_wins": 0, "blue_wins": 0},
            name_b: {"wins": 0, "red_wins": 0, "blue_wins": 0},
            "errors": 0,
            "total_time": 0.0,
        }

        print(f"=== {name_a} vs {name_b} ===")
        total_games = GAMES_PER_SIDE * 2

        for g in range(1, total_games + 1):
            # Alternate who plays red and blue 
            if g % 2 == 1:
                red_name, red_cmd = name_a, cmd_a
                blue_name, blue_cmd = name_b, cmd_b
            else:
                red_name, red_cmd = name_b, cmd_b
                blue_name, blue_cmd = name_a, cmd_a

            winner_colour, duration = run_game(red_cmd, blue_cmd)
            stats["total_time"] += duration

            if winner_colour == "Red":
                winner_name = red_name
                stats[red_name]["wins"] += 1
                stats[red_name]["red_wins"] += 1
            elif winner_colour == "Blue":
                winner_name = blue_name
                stats[blue_name]["wins"] += 1
                stats[blue_name]["blue_wins"] += 1
            else:
                winner_name = "ERROR"
                stats["errors"] += 1

            print(
                f"  Game {g}/{total_games} | Red: {red_name} vs Blue: {blue_name} "
                f"-> Winner: {winner_name} ({winner_colour}) [{duration:.1f}s]"
            )

            rows.append({
                "timestamp": datetime.now().isoformat(timespec="seconds"),
                "matchup": f"{name_a} vs {name_b}",
                "game": g,
                "red": red_name,
                "blue": blue_name,
                "winner": winner_name,
                "winner_colour": winner_colour,
                "duration_s": round(duration, 2),
            })

        valid_games = total_games - stats["errors"]
        win_rate_a = (stats[name_a]["wins"] / valid_games * 100) if valid_games else 0.0
        avg_time = stats["total_time"] / total_games

        print(
            f"\n  Result: {name_a} {stats[name_a]['wins']} - {stats[name_b]['wins']} {name_b} "
            f"({name_a} win rate: {win_rate_a:.1f}% | Avg game: {avg_time:.1f}s)\n"
        )

    # Save all game logs to CSV
    with open(OUTPUT_CSV, "w", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "timestamp", "matchup", "game", "red", "blue",
                "winner", "winner_colour", "duration_s"
            ],
        )
        writer.writeheader()
        writer.writerows(rows)

    print(f"Saved detailed results to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()