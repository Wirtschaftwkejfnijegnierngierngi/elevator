import random

from building import ENERGY_LEVELS, Building
from elevator import CAPACITY, DOWN, UP, Elevator, Passenger
from scheduler import caller_first, first_to_arrive, least_added_time, nearest_car, try_call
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
    # The busy car arrives sooner, but stopping at 5 and 8 keeps the person on 10 waiting
    assert try_call(busy, caller)["arrival"] < try_call(idle, caller)["arrival"]
    assert try_call(busy, caller)["added_wait"] > try_call(idle, caller)["added_wait"]


def test_counts_the_delay_to_people_already_riding():
    car = Elevator(1, 1)
    car.assign(person(1, 15), 0)     # already inside, going to 15
    for now in range(1, 6):
        car.step(now)
    alone = try_call(Elevator(2, 1), person(5, 8))
    with_rider = try_call(car, person(5, 8))
    assert with_rider["added_ride"] > alone["added_ride"]


def test_doors_take_longer_for_more_people():
    small, big = Elevator(1, 1), Elevator(2, 1)
    small.assign(person(1, 9), 0)
    for _ in range(8):
        big.waiting.append(person(1, 9))
    big.sweep = UP
    big.open_doors(0)
    assert big.door_timer > small.door_timer


def test_starting_from_rest_costs_time():
    car = Elevator(1, 1)
    car.assign(person(4, 9), 0)
    seconds = 0
    while car.floor != 4:
        seconds += 1
        car.step(seconds)
    assert seconds == 3 + 1          # three floors, plus one second to get going


def test_broken_car_gives_its_passengers_away():
    building = Building(car_count=2)
    for _ in range(5):
        building.request(1, 10)
    for _ in range(6):
        building.step()
    broken = building.passengers[0].car_id
    building.break_car(broken)
    floor = building.cars[broken - 1].floor
    while building.is_busy():
        building.step()
    assert building.cars[broken - 1].floor == floor          # it never moved again
    assert len(building.trip_times()) == 5                   # everyone still arrived
    building.repair_car(broken)
    assert building.cars[broken - 1].in_service


def test_waiting_caller_moves_to_a_better_car():
    building = Building(car_count=2, park_beyond=None)
    building.break_car(2)
    caller, _ = building.request(15, 1)   # only car 1, on floor 1, can come
    assert caller.car_id == 1
    building.repair_car(2)                # car 2 is standing on floor 15
    for _ in range(3):
        building.step()
    assert caller.car_id == 2 and building.swap_count == 1


def test_idle_cars_wait_at_a_busy_floor():
    building = Building()
    for _ in range(30):
        building.request(1, 9)
        for _ in range(8):
            building.step()
    for _ in range(80):
        building.step()
    assert [car.floor for car in building.cars] == [1] * 6


def test_going_up_ignores_people_going_down():
    car = Elevator(1, 1)
    car.assign(person(1, 10), 0)
    car.assign(person(5, 2), 0)   # wants to go DOWN, so 5 is skipped on the way up
    car.assign(person(6, 8), 0)   # wants to go UP
    assert stops_made(car) == [6, 8, 10, 5, 2]


def test_estimate_is_exact_when_nobody_else_calls():
    building = Building(swaps=False, park_beyond=None)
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
        for cost in [nearest_car, first_to_arrive, least_added_time, caller_first]:
            calls = make_traffic(kind, 900, seed=1)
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


def test_idle_cars_spread_out_when_no_floor_is_busy():
    building = Building()
    for floor in [15, 14, 13]:
        building.request(floor, 1)
    while building.is_busy():
        building.step()
    for _ in range(40):
        building.step()
    for floor in range(1, 16):       # wherever the next call comes from, a car is close
        assert min(abs(car.floor - floor) for car in building.cars) <= 3


def test_saving_energy_keeps_idle_cars_still():
    building = Building(park_beyond=None)
    building.request(1, 15)
    while building.is_busy():
        building.step()
    floors = [car.floor for car in building.cars]
    for _ in range(60):
        building.step()
    assert [car.floor for car in building.cars] == floors


def test_random_chaos():
    """200 random buildings with calls, breakdowns, repairs and floors coming and going."""
    for seed in range(200):
        rng = random.Random(seed)
        building = Building(floors=rng.randint(5, 15), car_count=rng.randint(1, 6),
                            park_beyond=rng.choice(ENERGY_LEVELS), swaps=rng.random() < 0.5,
                            buttons=seed % 2 == 1)
        for _ in range(150):
            if rng.random() < rng.choice([0.1, 0.5, 0.9]):
                building.request(*rng.sample(range(1, building.floors + 1), 2))
            if rng.random() < 0.02:
                building.break_car(rng.randint(1, len(building.cars)))
            if rng.random() < 0.04:
                building.repair_car(rng.randint(1, len(building.cars)))
            if rng.random() < 0.05:
                building.change_height(rng.randint(5, 15))
            building.step()
            for car in building.cars:
                assert 1 <= car.floor <= building.floors
                assert len(car.riding) <= CAPACITY
                assert len({p.direction for p in car.riding}) <= 1
            arrived = sum(p.dropoff_time is not None for p in building.passengers)
            assert building.people_inside() + arrived == len(building.passengers)
        for car in building.cars:
            building.repair_car(car.id)
        while building.is_busy():
            building.step()
        assert len(building.trip_times()) == len(building.passengers)   # nobody is ever lost


def test_counter_drops_as_people_leave():
    building = Building()
    for floor in range(2, 12):
        building.request(floor, 1)       # ten people going home
    assert building.people_inside() == 10
    previous = 10
    while building.is_busy():
        building.step()
        assert building.people_inside() + building.people_gone() == 10
        assert building.people_inside() <= previous
        previous = building.people_inside()
    assert building.people_inside() == 0 and building.people_gone() == 10


def test_bad_requests_are_rejected():
    building = Building()
    for bad in [(0, 5), (3, 16), (4, 4)]:
        try:
            building.request(bad[0], bad[1])
            assert False, "should have failed"
        except ValueError:
            pass


def test_rounds_are_in_the_order_the_car_serves_them():
    car = Elevator(1, 5)
    car.sweep = UP
    for floor, direction in [(9, UP), (7, UP), (4, DOWN), (8, DOWN), (3, UP)]:
        car.add_stop(floor, direction)
    this_round, next_round = car.rounds()
    assert this_round == [(7, UP), (9, UP)]
    # it turns around for 8 and 4, then comes back up for 3, which it had already passed
    assert next_round == [(8, DOWN), (4, DOWN), (3, UP)]


def test_a_floor_can_disappear():
    building = Building(floors=15, car_count=1, park_beyond=None)
    car = building.cars[0]
    leaving, arriving, nowhere = [building.request(*trip)[0] for trip in [(14, 2), (3, 15), (12, 15)]]
    building.change_height(10)
    assert (leaving.from_floor, leaving.to_floor) == (10, 2)    # waits on the new top floor
    assert (arriving.from_floor, arriving.to_floor) == (3, 10)  # gets out at the new top floor
    assert nowhere.dropoff_time is not None                     # both of its floors are gone
    while building.is_busy():
        building.step()
        assert car.floor <= 10
    assert leaving.dropoff_time and arriving.dropoff_time


def test_a_car_above_the_new_top_floor():
    building = Building(floors=15, car_count=1, park_beyond=None)
    car = building.cars[0]
    car.floor = 13
    passenger, _ = building.request(13, 15)
    assert passenger in car.riding
    building.change_height(9)
    assert car.floor == 9 and not car.riding and passenger.dropoff_time is not None


def test_caller_first_makes_the_choices_it_was_built_on():
    def offer(distance, arrival, delay_to_others, added_ride):
        return {"distance": distance, "arrival": arrival, "added_wait": arrival + delay_to_others, "added_ride": added_ride,
                "added_long": 0}

    # 10 s faster for the caller beats 5 s more waiting for three others
    assert caller_first(offer(3, 4, 15, 0)) < caller_first(offer(3, 14, 0, 0))
    # 7 s faster for the caller beats a 5 s longer ride for four people
    assert caller_first(offer(3, 5, 0, 20)) < caller_first(offer(3, 12, 0, 0))
    # 1 s slower is fine if the car is four floors closer
    assert caller_first(offer(2, 8, 0, 0)) < caller_first(offer(6, 7, 0, 0))


def test_people_who_waited_long_count_extra():
    """The same detour costs more once somebody has already waited 20 seconds."""
    car = Elevator(1, 1)
    car.assign(Passenger(1, 10, 15, 0), 0)
    caller = Passenger(2, 5, 8, 30)
    early, late = try_call(car, caller, now=0), try_call(car, caller, now=30)
    assert early["added_wait"] == late["added_wait"]
    assert early["added_long"] == 0
    assert late["added_long"] == late["added_wait"] - late["arrival"] > 0  # every second of delay is over the limit
    assert caller_first(late) == caller_first(early) + late["added_long"]


def test_up_and_down_buttons_hide_the_floor():
    """With buttons the choice of car may not depend on a floor the caller has not told anybody."""
    def cars_sent(to_floor):
        building = Building(buttons=True)
        for from_floor, to in [(2, 9), (13, 4), (6, 12), (11, 3)]:
            building.request(from_floor, to)
            building.step()
        passenger, offers = building.request(5, to_floor)
        return passenger.car_id, offers

    assert cars_sent(6) == cars_sent(15) == cars_sent(10)
    for top in range(5, 16):
        for start in range(1, top + 1):
            for end in {1, top} - {start}:
                guest = Passenger(1, start, end, 0)
                guest.top = top
                assert 1 <= guest.planned_floor <= top
                assert (guest.planned_floor - start) * guest.direction > 0  # the right way
