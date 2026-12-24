"""Answers to the hard questions about the results, measured. A few minutes in all.

1. Is the difference between the rules real, or luck?
2. How long does one decision take?
3. What if callers only press up or down?
4. Would other weights change the result?
5. What happens to the longest wait on a bad day?
"""
import random
import time
from statistics import mean, stdev

import scheduler
from benchmark import KINDS, RUNS, SECONDS, play
from building import Building
from compare_rules import RULES, play_with_breakdowns
from scheduler import caller_first
from traffic import FLOORS, make_traffic, random_trip


def average_waits(kind="peak", **options):
    """The average wait of each run. The same seed always gives the same callers."""
    return [mean(play(make_traffic(kind, SECONDS, seed), **options).wait_times()) for seed in range(RUNS)]


def is_it_luck():
    print("1. busy traffic, every rule on the same 30 runs: how much longer than my scheduler?")
    ours = average_waits()
    for name, rule in RULES.items():
        if rule is caller_first:
            continue
        gaps = [other - own for other, own in zip(average_waits(cost_function=rule), ours)]
        margin = 1.96 * stdev(gaps) / RUNS ** 0.5
        print(f"   {name:<18}{mean(gaps):>6.2f} s ±{margin:.2f}, mine was better in {sum(g > 0 for g in gaps)} of {RUNS}", flush=True)


def decision_time():
    building, seconds = Building(FLOORS), []
    calls = make_traffic("peak", SECONDS, 0)
    while calls or building.is_busy():
        while calls and calls[0][0] == building.time:
            start = time.perf_counter()
            building.request(*calls.pop(0)[1:])
            seconds.append(time.perf_counter() - start)
        building.step()
    print(f"2. one decision, six cars: {1000 * mean(seconds):.2f} ms on average, {1000 * max(seconds):.1f} ms at most", flush=True)


def only_buttons():
    print("3. average wait: callers press their floor / only up or down")
    for kind in KINDS:
        print(f"   {kind:<14}{mean(average_waits(kind)):>5.1f} s /{mean(average_waits(kind, buttons=True)):>5.1f} s", flush=True)


def other_weights():
    print("4. busy traffic with another weight")
    for name in ["DELAY_WEIGHT", "RIDE_WEIGHT", "DISTANCE_WEIGHT", "LONG_WAIT_WEIGHT"]:
        normal = getattr(scheduler, name)
        for weight in [0, normal, 2 * normal]:
            setattr(scheduler, name, weight)
            print(f"   {name:<18}{weight:<5}{mean(average_waits()):.2f} s", flush=True)
        setattr(scheduler, name, normal)


def crowd_day(seed):
    """Sixty people go home at the same moment in busy traffic."""
    rng = random.Random(seed)
    calls = make_traffic("peak", 600, seed) + [(200, rng.randint(2, FLOORS), 1) for _ in range(60)]
    return sorted(calls, key=lambda call: call[0])


def too_busy_day(seed):
    """Almost twice the callers of busy traffic, for a quarter of an hour."""
    rng = random.Random(seed)
    return [(second, *random_trip("peak", rng)) for second in range(900) if rng.random() < 0.7]


def bad_days():
    print("5. longest wait, mean of the runs / worst run: without and with the extra cost after 20 s")
    days = {
        "busy": lambda seed: play(make_traffic("peak", SECONDS, seed)).wait_times(),
        "three cars break": lambda seed: play_with_breakdowns(make_traffic("peak", SECONDS, seed), swaps=True),
        "crowd of 60": lambda seed: play(crowd_day(seed)).wait_times(),
        "too many callers": lambda seed: play(too_busy_day(seed)).wait_times(),
    }
    normal = scheduler.LONG_WAIT_WEIGHT
    for name, day in days.items():
        cells = []
        for weight in [0, normal]:
            scheduler.LONG_WAIT_WEIGHT = weight
            runs = [day(seed) for seed in range(100, 100 + RUNS)]  # not the runs the weight was chosen on
            cells.append(f"{mean(max(r) for r in runs):>5.0f} /{max(max(r) for r in runs):>4} s (average {mean(mean(r) for r in runs):.1f})")
        print(f"   {name:<18}{cells[0]}   {cells[1]}", flush=True)


if __name__ == "__main__":
    is_it_luck()
    decision_time()
    only_buttons()
    other_weights()
    bad_days()
