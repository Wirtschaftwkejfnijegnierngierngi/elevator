"""Is it the rule, or the help around it? Two tables, a few minutes in all.

1. Every rule gets the same help (parking empty cars, moving callers), so only the rule differs.
2. Three cars break for five minutes in busy traffic, with and without moving callers.
"""
from statistics import mean

from benchmark import CARS, KINDS, RUNS, SECONDS, play
from building import Building
from scheduler import caller_first, first_to_arrive, least_added_time, nearest_car
from traffic import FLOORS, make_traffic

RULES = {"nearest car": nearest_car, "first to arrive": first_to_arrive,
         "least added time": least_added_time, "my scheduler": caller_first}
BREAK_AT, REPAIR_AT = 600, 900


def compare_rules():
    print(f"{'wait / trip (s)':<16}" + "".join(f"{name:>18}" for name in RULES))
    for kind in KINDS:
        row = f"{kind:<16}"
        for rule in RULES.values():
            waits, trips = [], []
            for seed in range(RUNS):
                building = play(make_traffic(kind, SECONDS, seed), cost_function=rule)
                waits += building.wait_times()
                trips += building.trip_times()
            row += f"{mean(waits):>11.1f} /{mean(trips):>5.1f}"
        print(row, flush=True)


def play_with_breakdowns(calls, swaps):
    building = Building(FLOORS, CARS, swaps=swaps)
    calls = list(calls)
    while calls or building.is_busy() or building.time <= REPAIR_AT:
        while calls and calls[0][0] == building.time:
            building.request(*calls.pop(0)[1:3])
        for car_id in [1, 2, 3]:
            if building.time == BREAK_AT:
                building.break_car(car_id)
            if building.time == REPAIR_AT:
                building.repair_car(car_id)
        building.step()
    return building.wait_times()


def compare_breakdowns():
    print("\nthree cars break      average   longest (mean of the runs)")
    for swaps in [False, True]:
        runs = [play_with_breakdowns(make_traffic("peak", SECONDS, seed), swaps) for seed in range(RUNS)]
        name = "callers can move" if swaps else "callers stay"
        print(f"{name:<18}{mean(mean(r) for r in runs):>9.1f} s{mean(max(r) for r in runs):>8.0f} s", flush=True)


if __name__ == "__main__":
    compare_rules()
    compare_breakdowns()
