"""Race the rule in my_rule.py against the others.

Every rule gets the same help here (parking empty cars, moving callers), so only the rule differs.
python try_my_rule.py takes about 30 seconds. python try_my_rule.py 30 repeats the table in the README.
"""
import sys
from statistics import mean

from benchmark import KINDS, play
from my_rule import my_rule
from scheduler import first_to_arrive, least_added_time, nearest_car
from traffic import make_traffic

RULES = {"nearest car": nearest_car, "first to arrive": first_to_arrive,
         "least added time": least_added_time, "my rule": my_rule}


def main(runs):
    print(f"{'wait / trip (s)':<16}" + "".join(f"{name:>18}" for name in RULES))
    for kind in KINDS:
        row = f"{kind:<16}"
        for rule in RULES.values():
            waits, trips = [], []
            for seed in range(runs):
                building = play(make_traffic(kind, 1800, seed), cost_function=rule)
                waits += building.wait_times()
                trips += building.trip_times()
            row += f"{mean(waits):>11.1f} /{mean(trips):>5.1f}"
        print(row, flush=True)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 6)
