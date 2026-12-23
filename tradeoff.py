"""What does one second less waiting cost in energy?

Tries every energy level in every kind of traffic, and saves the answers for the page.
"""
import json
from pathlib import Path
from statistics import mean

from benchmark import KINDS, RUNS, SCHEDULERS, SECONDS, play
from building import ENERGY_LEVELS
from traffic import make_traffic


def measure(kind, **options):
    waits, travel = [], []
    for seed in range(RUNS):
        building = play(make_traffic(kind, SECONDS, seed), **options)
        waits += building.wait_times()
        travel.append(building.floors_per_person())
    return {"wait": round(mean(waits), 2), "floors": round(mean(travel), 2)}


def main():
    result = {}
    for kind in KINDS:
        levels = [measure(kind, park_beyond=level) for level in ENERGY_LEVELS]
        result[kind] = {"levels": levels, "nearest": measure(kind, **SCHEDULERS["nearest car"])}
        print(f"{kind:<14}" + "".join(f"{r['wait']:>7.1f} s /{r['floors']:>5.1f}" for r in levels), flush=True)
    path = Path(__file__).parent / "static" / "tradeoff.json"
    path.write_text(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
