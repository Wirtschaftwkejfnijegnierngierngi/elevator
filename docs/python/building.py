"""The building: owns all the cars, the callers and the clock."""
from collections import deque

from elevator import IDLE, Elevator, Passenger
from scheduler import caller_first, choose_car, try_call

# An idle car only moves to a better waiting place if it is further away than this many
# floors. Small numbers save time, big numbers save energy. None: idle cars never move.
ENERGY_LEVELS = [2, 3, 4, 6, None]

SWAP_GAIN = 5       # only move a caller to another car if it saves at least this many seconds
RECENT_CALLS = 30   # how many calls the parking rule looks back at
FLOOR_HEIGHT = 3    # metres
BUSY_SHARE = 0.5    # a floor is "busy" when this share of recent calls start there


class Building:
    def __init__(self, floors=15, car_count=6, cost_function=caller_first,
                 swaps=True, park_beyond=ENERGY_LEVELS[0], buttons=False):
        self.floors = floors
        self.cost_function = cost_function
        self.swaps = swaps        # may a waiting caller be given a better car?
        self.park_beyond = park_beyond  # see ENERGY_LEVELS
        self.buttons = buttons    # True: callers press up or down, and choose a floor inside the car
        self.time = 0
        self.passengers = []
        self.unassigned = []      # callers waiting for a car with a free place
        self.recent = deque(maxlen=RECENT_CALLS)  # floors of the latest calls
        self.fullest = 0          # most people ever seen in one car
        self.swap_count = 0
        self.next_check = 0
        self.cars = []
        for i in range(car_count):
            self.cars.append(Elevator(i + 1, self.home_floor(i, car_count)))

    def home_floor(self, index, car_count):
        """Spread the cars evenly. With 15 floors and 6 cars: 1, 3, 6, 9, 12, 15."""
        return 1 + index * (self.floors - 1) // max(1, car_count - 1)

    # ---------- calls ----------

    def request(self, from_floor, to_floor):
        """A passenger calls. Returns the passenger and what each car offered."""
        if from_floor < 1 or from_floor > self.floors:
            raise ValueError("from_floor is outside the building")
        if to_floor < 1 or to_floor > self.floors:
            raise ValueError("to_floor is outside the building")
        if from_floor == to_floor:
            raise ValueError("from_floor and to_floor must be different")

        passenger = Passenger(len(self.passengers) + 1, from_floor, to_floor, self.time)
        passenger.top = self.floors if self.buttons else None
        self.passengers.append(passenger)
        self.recent.append(from_floor)
        offers = self.find_car_for(passenger)
        return passenger, offers

    def cost(self, offer):
        return None if offer is None else self.cost_function(offer)

    def find_car_for(self, passenger):
        offers = [try_call(car, passenger, self.time) for car in self.cars]
        car = choose_car(self.cars, [self.cost(offer) for offer in offers])
        if car is None:
            passenger.car_id = None
            self.unassigned.append(passenger)
        else:
            self.give(passenger, car, offers[car.id - 1])
        return offers

    def give(self, passenger, car, offer):
        passenger.car_id = car.id
        passenger.estimate = self.time - passenger.request_time + offer["arrival"]
        car.assign(passenger, self.time)

    # ---------- the clock ----------

    def step(self):
        """Move time forward by one second."""
        self.time += 1
        retry = self.unassigned
        self.unassigned = []
        for car in self.cars:
            car.step(self.time)
            self.fullest = max(self.fullest, len(car.riding))
            retry += car.left_behind
            car.left_behind = []
        for passenger in retry:
            self.find_car_for(passenger)
        if self.swaps:
            self.reconsider_one_caller()
        self.park_idle_cars()

    def reconsider_one_caller(self):
        """Each second, check one waiting caller: would another car now be better?"""
        waiting = [(p, car) for car in self.cars for p in car.waiting]
        if not waiting:
            return
        self.next_check += 1
        passenger, old_car = waiting[self.next_check % len(waiting)]

        without = old_car.make_copy()
        without.remove(next(p for p in without.waiting if p.id == passenger.id))
        staying = try_call(without, passenger, self.time)
        if staying is None:
            return
        offers = [None if car is old_car else try_call(car, passenger, self.time) for car in self.cars]
        new_car = choose_car(self.cars, [self.cost(offer) for offer in offers])
        if new_car is None:
            return
        offer = offers[new_car.id - 1]
        if self.cost(offer) + SWAP_GAIN <= self.cost(staying):
            old_car.remove(passenger)
            self.give(passenger, new_car, offer)
            self.swap_count += 1

    def park_idle_cars(self):
        """Idle cars wait where the next call is likely.

        If most recent calls start on one floor, they all wait there. Otherwise they
        spread out: the lowest idle car takes the lowest place, and so on up.
        """
        for car in self.cars:
            if not car.is_idle():
                car.park_floor = None
        if self.park_beyond is None:
            return

        idle_cars = sorted([car for car in self.cars if car.is_idle()], key=lambda car: car.floor)
        busy_floor = self.find_busy_floor()
        for index, car in enumerate(idle_cars):
            place = busy_floor or self.waiting_place(index, len(idle_cars))
            is_driving = car.park_floor is not None and car.floor != car.park_floor
            if is_driving and abs(car.park_floor - place) <= self.park_beyond:
                continue  # close enough: do not keep changing direction
            car.park_floor = place if abs(car.floor - place) > self.park_beyond else None

    def find_busy_floor(self):
        if len(self.recent) < RECENT_CALLS:
            return None
        floor = max(set(self.recent), key=self.recent.count)
        return floor if self.recent.count(floor) >= BUSY_SHARE * RECENT_CALLS else None

    def waiting_place(self, index, car_count):
        """The middle of each equal slice of the building. Two cars in 15 floors: 4 and 11."""
        return int(1.5 + (index + 0.5) * (self.floors - 1) / car_count)

    # ---------- floors ----------

    def change_height(self, floors):
        """Add floors on top, or take them away. Everybody else carries on."""
        self.floors = floors
        for car in self.cars:
            car.stay_below(floors, self.time)
        for passenger in self.unassigned:
            passenger.move_below(floors)
            passenger.finish_if_there(self.time)
        self.unassigned = [p for p in self.unassigned if p.dropoff_time is None]
        self.recent = deque((min(floor, floors) for floor in self.recent), maxlen=RECENT_CALLS)

    # ---------- breakdowns ----------

    def break_car(self, car_id):
        """Take one car out of service. Its passengers are given other cars."""
        car = self.cars[car_id - 1]
        if car.in_service:
            for passenger in car.break_down(self.time):
                self.find_car_for(passenger)

    def repair_car(self, car_id):
        self.cars[car_id - 1].in_service = True

    # ---------- measuring ----------

    def height(self):
        """Height of the building in metres."""
        return self.floors * FLOOR_HEIGHT

    def people_inside(self):
        """Everyone still waiting or riding. It drops each time somebody gets out."""
        return len(self.unassigned) + sum(len(car.waiting) + len(car.riding) for car in self.cars)

    def people_gone(self):
        """Everyone who got out on the ground floor and left by the street door."""
        return sum(p.to_floor == 1 and p.dropoff_time is not None for p in self.passengers)

    def is_busy(self):
        if self.unassigned:
            return True
        for car in self.cars:
            if car.waiting or car.riding:
                return True
        return False

    def wait_times(self):
        """Seconds from calling to getting in."""
        return [p.pickup_time - p.request_time for p in self.passengers
                if p.pickup_time is not None]

    def trip_times(self):
        """Seconds from calling to getting out."""
        return [p.dropoff_time - p.request_time for p in self.passengers
                if p.dropoff_time is not None]

    def floors_per_person(self):
        """Energy measure: how far the cars travel for each person delivered."""
        delivered = sum(p.dropoff_time is not None for p in self.passengers)
        return sum(car.floors_travelled for car in self.cars) / max(1, delivered)
