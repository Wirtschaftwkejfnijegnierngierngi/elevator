from benchmark import run
from building import Building
from elevator import CAPACITY, DOWN, UP, Elevator, Passenger
from scheduler import first_to_arrive, least_added_wait, nearest_car, try_call
from traffic import make_traffic


def person(from_floor, to_floor):
    return Passenger(0, from_floor, to_floor, 0)


def stops_made(car, seconds=200):
    """Run the car alone and list the floors where its doors open."""
    floors = []
    for now in range(1, seconds):
        before = car.door_timer
        car.step(now)
        if before == 0 and car.door_timer > 0:
            floors.append(car.floor)
    return floors


def test_picks_farther_car_when_near_car_is_moving_away():
    near = Elevator(1, 6)
    near.assign(person(6, 15), 0)
    far = Elevator(2, 1)
    caller = person(5, 9)
    assert try_call(near, caller)["distance"] < try_call(far, caller)["distance"]
    assert try_call(near, caller)["added_wait"] > try_call(far, caller)["added_wait"]


def test_counts_the_delay_to_people_already_waiting():
    busy = Elevator(1, 1)
    busy.assign(person(10, 15), 0)   # somebody on floor 10 is already waiting for this car
    idle = Elevator(2, 10)
    caller = person(5, 8)
    # The busy car arrives sooner, but stopping at 5 and 8 delays the person on 10 by 6 s
    assert try_call(busy, caller) == {"distance": 4, "arrival": 4, "added_wait": 10}
    assert try_call(idle, caller) == {"distance": 5, "arrival": 5, "added_wait": 5}


def test_going_up_ignores_people_going_down():
    car = Elevator(1, 1)
    car.assign(person(1, 10), 0)
    car.assign(person(5, 2), 0)   # wants to go DOWN, so 5 is skipped on the way up
    car.assign(person(6, 8), 0)   # wants to go UP
    assert stops_made(car) == [6, 8, 10, 5, 2]


def test_estimate_is_exact_when_nobody_else_calls():
    building = Building()
    for from_floor, to_floor in [(3, 12), (9, 1), (4, 15), (14, 2), (8, 9), (7, 3), (7, 12)]:
        passenger, offers = building.request(from_floor, to_floor)
    while building.is_busy():
        building.step()
    assert passenger.pickup_time - passenger.request_time == passenger.estimate


def test_ninth_person_gets_another_car():
    building = Building(car_count=2)
    cars_used = []
    for _ in range(CAPACITY + 1):
        passenger, offers = building.request(1, 10)
        cars_used.append(passenger.car_id)
    assert cars_used == [1] * CAPACITY + [2]


def test_nobody_is_lost_or_overloaded():
    for kind in ["peak", "morning rush"]:
        for cost in [nearest_car, first_to_arrive, least_added_wait]:
            calls = make_traffic(kind, 1800, seed=1)
            building = Building(cost_function=cost)
            while calls or building.is_busy():
                while calls and calls[0][0] == building.time:
                    building.request(*calls.pop(0)[1:])
                building.step()
                for car in building.cars:
                    assert len(car.riding) <= CAPACITY
                    assert len({p.direction for p in car.riding}) <= 1
            assert len(building.trip_times()) == len(building.passengers)


def test_crowd_bigger_than_every_car():
    building = Building()
    for _ in range(100):
        building.request(1, 15)
    while building.is_busy():
        building.step()
    assert len(building.trip_times()) == 100
    assert building.fullest == CAPACITY  # the limit was reached and never passed


def test_bad_requests_are_rejected():
    building = Building()
    for bad in [(0, 5), (3, 16), (4, 4)]:
        try:
            building.request(bad[0], bad[1])
            assert False, "should have failed"
        except ValueError:
            pass
