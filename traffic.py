"""Random callers. Shared by the page and the benchmark."""
import random

FLOORS = 15
LOBBY = 1

# Chance that a new passenger appears in any given second
TRAFFIC = {"none": 0, "light": 0.05, "normal": 0.15, "peak": 0.40, "morning rush": 0.40}


def random_trip(kind, rng=random, floors=FLOORS):
    """In the morning rush, 85 of 100 people start at the lobby."""
    if kind == "morning rush" and rng.random() < 0.85:
        return LOBBY, rng.randint(LOBBY + 1, floors)
    from_floor, to_floor = rng.sample(range(1, floors + 1), 2)
    return from_floor, to_floor


def make_traffic(kind, seconds, seed):
    """Build a list of (time, from_floor, to_floor)."""
    rng = random.Random(seed)
    calls = []
    for second in range(seconds):
        if rng.random() < TRAFFIC[kind]:
            from_floor, to_floor = random_trip(kind, rng)
            calls.append((second, from_floor, to_floor))
    return calls
