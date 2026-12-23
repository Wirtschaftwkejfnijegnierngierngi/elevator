"""Race the rule in my_rule.py against the others. Takes about 20 seconds."""
from statistics import mean

from benchmark import KINDS, play
from my_rule import my_rule
from scheduler import least_added_time, nearest_car
from traffic import make_traffic

RUNS = 6
RULES = {"nearest car": nearest_car, "my rule": my_rule, "least added time": least_added_time}


def main():
    print(f"{'average wait':<16}" + "".join(f"{name:>18}" for name in RULES))
    for kind in KINDS:
        row = f"{kind:<16}"
        for rule in RULES.values():
            waits = []
            for seed in range(RUNS):
                waits += play(make_traffic(kind, 1800, seed), cost_function=rule).wait_times()
            row += f"{mean(waits):>16.1f} s"
        print(row)


if __name__ == "__main__":
    main()
