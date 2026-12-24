"""Decides which car answers each request. This is the heart of the project."""
import copy

# What one second for the new caller is worth compared with everything else
DELAY_WEIGHT = 0.5     # a second of delay to somebody already waiting
RIDE_WEIGHT = 0.1      # a second of extra riding: better than standing outside
DISTANCE_WEIGHT = 0.5  # a floor of distance: a close car wins a near tie and saves energy

LONG_WAIT = 20         # after this many seconds a wait is long, and each further second costs extra
LONG_WAIT_WEIGHT = 1   # so nobody can be passed over again and again for free


def play_out(car, passenger=None, now=0):
    """Run a copy of the car until it is empty, with or without a new passenger.

    `now` is the time in the building, to know how long everyone has waited already.

    Returns None if somebody would be left without a place.
    """
    ghost = car.make_copy()
    trial = None
    if passenger is not None:
        trial = copy.copy(passenger)
        trial.pickup_time = None
    not_picked_up = ghost.waiting + ([trial] if trial else [])
    everyone = ghost.riding + not_picked_up
    for person in not_picked_up:
        person.to_floor = person.planned_floor  # may be a guess
    if trial:
        ghost.assign(trial, 0)

    seconds = 0
    while ghost.waiting or ghost.riding:
        if ghost.left_behind:
            return None
        seconds += 1
        ghost.step(seconds)
    if ghost.left_behind:
        return None

    waiting = sum(p.pickup_time for p in not_picked_up)
    finished = sum(p.dropoff_time for p in everyone)
    return {
        "waiting": waiting,
        "riding": finished - waiting,
        "long": sum(max(0, now - p.request_time + p.pickup_time - LONG_WAIT) for p in not_picked_up),
        "pickup": trial.pickup_time if trial else None,
    }


def try_call(car, passenger, now=0):
    """What happens if this car takes the call? None means it cannot."""
    if not car.in_service:
        return None
    with_call = play_out(car, passenger, now)
    if with_call is None:
        return None
    without_call = play_out(car, now=now)
    return {
        "distance": abs(car.floor - passenger.from_floor),
        "arrival": with_call["pickup"],
        # the new caller's own wait PLUS the delay to everyone already waiting
        "added_wait": with_call["waiting"] - without_call["waiting"],
        # the new caller's own ride PLUS the delay to everyone already riding
        "added_ride": with_call["riding"] - without_call["riding"],
        # seconds of waiting beyond LONG_WAIT, for anybody
        "added_long": with_call["long"] - without_call["long"],
    }


def nearest_car(offer):
    """BASELINE 1: the closest car."""
    return offer["distance"]


def first_to_arrive(offer):
    """BASELINE 2: the quickest car for this caller, whoever else it delays."""
    return offer["arrival"]


def least_added_time(offer):
    """BASELINE 3: the car that costs everybody the least time, nobody first."""
    return offer["added_wait"] + RIDE_WEIGHT * offer["added_ride"]


def caller_first(offer):
    """OURS: the new caller comes first, but the others still count."""
    delay_to_others = offer["added_wait"] - offer["arrival"]
    return (offer["arrival"]
            + DELAY_WEIGHT * delay_to_others
            + RIDE_WEIGHT * offer["added_ride"]
            + DISTANCE_WEIGHT * offer["distance"]
            + LONG_WAIT_WEIGHT * offer["added_long"])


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
