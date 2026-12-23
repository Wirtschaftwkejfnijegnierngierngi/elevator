"""The building: owns all the cars, the callers and the clock."""
from elevator import Elevator, Passenger
from scheduler import choose_car, least_added_wait, try_call


class Building:
    def __init__(self, floors=15, car_count=6, cost_function=least_added_wait):
        self.floors = floors
        self.cost_function = cost_function
        self.time = 0
        self.passengers = []
        self.unassigned = []  # callers waiting for a car with a free place
        self.fullest = 0      # most people ever seen in one car
        self.cars = []
        for i in range(car_count):
            # Spread the cars out evenly at the start
            start_floor = 1 + i * (floors - 1) // max(1, car_count - 1)
            self.cars.append(Elevator(i + 1, start_floor))

    def request(self, from_floor, to_floor):
        """A passenger calls. Returns the passenger and what each car offered."""
        if from_floor < 1 or from_floor > self.floors:
            raise ValueError("from_floor is outside the building")
        if to_floor < 1 or to_floor > self.floors:
            raise ValueError("to_floor is outside the building")
        if from_floor == to_floor:
            raise ValueError("from_floor and to_floor must be different")

        passenger = Passenger(len(self.passengers) + 1, from_floor, to_floor, self.time)
        self.passengers.append(passenger)
        offers = self.find_car_for(passenger)
        return passenger, offers

    def find_car_for(self, passenger):
        offers = [try_call(car, passenger) for car in self.cars]
        costs = [None if offer is None else self.cost_function(offer) for offer in offers]
        car = choose_car(self.cars, costs)
        if car is None:
            passenger.car_id = None
            self.unassigned.append(passenger)
        else:
            passenger.car_id = car.id
            passenger.estimate = offers[car.id - 1]["arrival"]
            car.assign(passenger, self.time)
        return offers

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
