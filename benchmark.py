"""Compare schedulers on identical traffic, then show what each upgrade adds."""
from statistics import mean, stdev

from building import Building
from scheduler import first_to_arrive, least_added_time, nearest_car
from traffic import FLOORS, make_traffic

CARS = 6
SECONDS = 1800   # 30 minutes of arrivals per run
RUNS = 30        # different random traffic patterns
KINDS = ["light", "normal", "peak", "morning rush"]
SCHEDULERS = {
    "nearest car": {"cost_function": nearest_car, "swaps": False, "park_beyond": None},
    "first to arrive": {"cost_function": first_to_arrive, "swaps": False, "park_beyond": None},
    "score only": {"cost_function": least_added_time, "swaps": False, "park_beyond": None},
    "score + parking": {"cost_function": least_added_time, "swaps": False},
    "my scheduler": {"cost_function": least_added_time, "swaps": True},
}


def play(calls, **options):
    """Run one building through a list of (time, from_floor, to_floor)."""
    building = Building(FLOORS, CARS, **options)
    next_index = 0
    while next_index < len(calls) or building.is_busy():
        while next_index < len(calls) and calls[next_index][0] == building.time:
            building.request(calls[next_index][1], calls[next_index][2])
            next_index += 1
        building.step()
    return building


def main():
    print(f"{'traffic':<14}{'scheduler':<17}{'wait':>12}{'95%':>6}{'longest':>9}{'trip':>7}{'floors/person':>15}")
    for kind in KINDS:
        for name, options in SCHEDULERS.items():
            waits, trips, travel, averages = [], [], [], []
            for seed in range(RUNS):
                building = play(make_traffic(kind, SECONDS, seed), **options)
                waits += building.wait_times()
                trips += building.trip_times()
                travel.append(building.floors_per_person())
                averages.append(mean(building.wait_times()))
            waits.sort()
            margin = 1.96 * stdev(averages) / RUNS ** 0.5  # 95% confidence, from run to run
            print(f"{kind:<14}{name:<17}{mean(waits):>6.1f} ±{margin:<4.1f}{waits[int(0.95 * len(waits))]:>6}"
                  f"{waits[-1]:>9}{mean(trips):>7.1f}{mean(travel):>15.1f}", flush=True)


if __name__ == "__main__":
    main()
