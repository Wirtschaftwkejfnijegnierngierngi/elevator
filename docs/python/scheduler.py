"""Decides which car answers each request. This is the heart of the project."""
import copy

RIDE_WEIGHT = 0.1  # one second of extra riding counts as a tenth of a second of waiting


def play_out(car, passenger=None):
    """Run a copy of the car until it is empty, with or without a new passenger.

    Returns None if somebody would be left without a place.
    """
    ghost = car.make_copy()
    trial = None
    if passenger is not None:
        trial = copy.copy(passenger)
        trial.pickup_time = None
    not_picked_up = ghost.waiting + ([trial] if trial else [])
    everyone = ghost.riding + not_picked_up
    if trial:
        ghost.assign(trial, 0)

    now = 0
    while ghost.waiting or ghost.riding:
        if ghost.left_behind:
            return None
        now += 1
        ghost.step(now)
    if ghost.left_behind:
        return None

    waiting = sum(p.pickup_time for p in not_picked_up)
    finished = sum(p.dropoff_time for p in everyone)
    return {
        "waiting": waiting,
        "riding": finished - waiting,
        "pickup": trial.pickup_time if trial else None,
    }


def try_call(car, passenger):
    """What happens if this car takes the call? None means it cannot."""
    if not car.in_service:
        return None
    with_call = play_out(car, passenger)
    if with_call is None:
        return None
    without_call = play_out(car)
    return {
        "distance": abs(car.floor - passenger.from_floor),
        "arrival": with_call["pickup"],
        # the new caller's own wait PLUS the delay to everyone already waiting
        "added_wait": with_call["waiting"] - without_call["waiting"],
        # the new caller's own ride PLUS the delay to everyone already riding
        "added_ride": with_call["riding"] - without_call["riding"],
    }


def nearest_car(offer):
    """BASELINE 1: the closest car."""
    return offer["distance"]


def first_to_arrive(offer):
    """BASELINE 2: the quickest car for this caller, whoever else it delays."""
    return offer["arrival"]


def least_added_time(offer):
    """OURS: the car that costs everybody the least time."""
    return offer["added_wait"] + RIDE_WEIGHT * offer["added_ride"]


def choose_car(cars, costs):
    """GREEDY: take the cheapest car right now. None means no car can take the call."""
    best_car = None
    best_cost = None
    for car, cost in zip(cars, costs):
        if cost is None:
            continue
        if best_cost is None or cost < best_cost:
            best_cost = cost
            best_car = car
    return best_car
