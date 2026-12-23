"""How close is the scheduler to the best possible result?

A real scheduler decides each call without knowing the next one. This script cheats: it
knows every call in advance, and keeps changing which car takes which call for as long as
the total waiting time goes down. No real scheduler can be expected to match that.

It is the best answer FOUND, not a proof: an even better one could exist.
"""
import random

from benchmark import play
from building import Building
from traffic import FLOORS, make_traffic

SECONDS = 300   # five minutes of calls: the search is slow
RUNS = 6
KINDS = ["light", "normal", "peak", "morning rush"]


class FixedPlan(Building):
    """A building that follows a list saying which car takes each call."""

    def __init__(self, plan):
        super().__init__(FLOORS, swaps=False, parking=True)
        self.plan = plan

    def find_car_for(self, passenger):
        car = self.cars[self.plan[passenger.id - 1]]
        passenger.car_id = car.id
        car.assign(passenger, self.time)


def total_wait(calls, plan):
    building = FixedPlan(plan)
    next_index = 0
    while next_index < len(calls) or building.is_busy():
        while next_index < len(calls) and calls[next_index][0] == building.time:
            building.request(calls[next_index][1], calls[next_index][2])
            next_index += 1
        building.step()
    return sum(building.wait_times())


def search(calls, plan, rng):
    """Change one call at a time and keep every change that helps, until none does."""
    best = total_wait(calls, plan)
    improved = True
    while improved:
        improved = False
        moves = [(call, car) for call in range(len(calls)) for car in range(6)]
        rng.shuffle(moves)
        for call, car in moves:
            old_car = plan[call]
            if car == old_car:
                continue
            plan[call] = car
            result = total_wait(calls, plan)
            if result < best:
                best = result
                improved = True
            else:
                plan[call] = old_car
    return best


def main():
    print(f"{'traffic':<14}{'my scheduler':>13}{'best found':>12}")
    for kind in KINDS:
        ours = best = people = 0
        for seed in range(1000, 1000 + RUNS):
            calls = make_traffic(kind, SECONDS, seed)
            building = play(calls)
            ours += sum(building.wait_times())
            people += len(calls)
            start = [p.car_id - 1 for p in building.passengers]  # begin from our own answer
            best += min(search(calls, start, random.Random(seed)), sum(building.wait_times()))
        print(f"{kind:<14}{ours / people:>12.1f}s{best / people:>11.1f}s", flush=True)


if __name__ == "__main__":
    main()
