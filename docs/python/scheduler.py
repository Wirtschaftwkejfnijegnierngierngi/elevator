"""Decides which car answers each request. This is the heart of the project."""
import copy


def play_out(car, passenger=None):
    """Run a copy of the car until it is empty, with or without a new passenger.

    Returns (total waiting, seconds until the new passenger is picked up),
    or None if somebody would be left without a place.
    """
    ghost = car.make_copy()
    people = list(ghost.waiting)
    trial = None
    if passenger is not None:
        trial = copy.copy(passenger)
        people.append(trial)
        ghost.assign(trial, 0)

    now = 0
    while ghost.waiting or ghost.riding:
        if ghost.left_behind:
            return None
        now += 1
        ghost.step(now)
    if ghost.left_behind:
        return None

    total_waiting = sum(person.pickup_time for person in people)
    return total_waiting, trial.pickup_time if trial else None


def try_call(car, passenger):
    """What happens if this car takes the call? None means it has no free place."""
    with_call = play_out(car, passenger)
    if with_call is None:
        return None
    without_call = play_out(car)
    return {
        "distance": abs(car.floor - passenger.from_floor),
        "arrival": with_call[1],
        # the new caller's own wait PLUS the delay to everyone already waiting
        "added_wait": with_call[0] - without_call[0],
    }


def nearest_car(offer):
    """BASELINE 1: the closest car."""
    return offer["distance"]


def first_to_arrive(offer):
    """BASELINE 2: the quickest car for this caller, whoever else it delays."""
    return offer["arrival"]


def least_added_wait(offer):
    """OURS: the car that adds the least waiting for everybody."""
    return offer["added_wait"]


def choose_car(cars, costs):
    """GREEDY: take the cheapest car right now. None means every car is full."""
    best_car = None
    best_cost = None
    for car, cost in zip(cars, costs):
        if cost is None:
            continue
        if best_cost is None or cost < best_cost:
            best_cost = cost
            best_car = car
    return best_car
