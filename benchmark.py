"""Compare our scheduler with two simpler ones on identical traffic.
"""
from building import Building
from scheduler import first_to_arrive, least_added_wait, nearest_car
from traffic import FLOORS, make_traffic

CARS = 6
SECONDS = 1800   # 30 minutes of arrivals per run
RUNS = 30        # different random traffic patterns
KINDS = ["light", "normal", "peak", "morning rush"]
SCHEDULERS = {"nearest": nearest_car, "first": first_to_arrive, "ours": least_added_wait}


def run(calls, cost_function):
    """Play the calls through one scheduler. Returns (wait times, trip times)."""
    building = Building(FLOORS, CARS, cost_function)
    next_index = 0
    while next_index < len(calls) or building.is_busy():
        while next_index < len(calls) and calls[next_index][0] == building.time:
            building.request(calls[next_index][1], calls[next_index][2])
            next_index += 1
        building.step()
    return building.wait_times(), building.trip_times()


def summarise(waits, trips):
    return {
        "wait": round(sum(waits) / len(waits), 1),
        "longest": max(waits),
        "trip": round(sum(trips) / len(trips), 1),
    }


def main():
    print(f"{'traffic':<14}{'scheduler':<10}{'wait':>8}{'longest':>9}{'trip':>8}")
    for kind in KINDS:
        for name, cost_function in SCHEDULERS.items():
            waits, trips = [], []
            for seed in range(RUNS):
                new_waits, new_trips = run(make_traffic(kind, SECONDS, seed), cost_function)
                waits += new_waits
                trips += new_trips
            r = summarise(waits, trips)
            print(f"{kind:<14}{name:<10}{r['wait']:>8}{r['longest']:>9}{r['trip']:>8}", flush=True)


if __name__ == "__main__":
    main()
