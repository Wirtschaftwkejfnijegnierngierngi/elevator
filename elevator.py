"""One elevator car.

It uses LOOK with direction: on the way up it only picks up people going up,
and on the way down only people going down.
"""
import copy
import heapq

DOOR_TIME = 3  # seconds the doors stay open at each stop
CAPACITY = 8   # people in one car

UP = 1
DOWN = -1
IDLE = 0


class Passenger:
    def __init__(self, passenger_id, from_floor, to_floor, request_time):
        self.id = passenger_id
        self.from_floor = from_floor
        self.to_floor = to_floor
        self.direction = UP if to_floor > from_floor else DOWN
        self.request_time = request_time
        self.pickup_time = None
        self.dropoff_time = None
        self.car_id = None      # which car was sent
        self.estimate = None    # seconds we expected it to take


class Elevator:
    def __init__(self, car_id, start_floor):
        self.id = car_id
        self.floor = start_floor
        self.sweep = IDLE        # the direction of the people it is serving
        self.moving = IDLE       # the direction it is physically travelling
        self.door_timer = 0
        self.up_stops = []       # min-heap: lowest floor comes out first
        self.down_stops = []     # heap of NEGATIVE floors: highest floor comes out first
        self.later = []          # stops it has already passed: served on the next round
        self.waiting = []        # passengers assigned to this car, not picked up yet
        self.riding = []         # passengers inside the car
        self.left_behind = []    # passengers who did not fit

    # ---------- the two priority queues ----------

    def push(self, floor, direction):
        if direction == UP and floor not in self.up_stops:
            heapq.heappush(self.up_stops, floor)
        if direction == DOWN and -floor not in self.down_stops:
            heapq.heappush(self.down_stops, -floor)

    def queue_for(self, direction):
        return self.up_stops if direction == UP else self.down_stops

    def first_in(self, direction):
        """The floor at the front of one queue."""
        return self.up_stops[0] if direction == UP else -self.down_stops[0]

    # ---------- taking calls ----------

    def is_going_back(self):
        """True when the car is travelling to the START of its sweep.

        Example: it is on floor 8 and going down to floor 2 to begin an upward trip.
        """
        if self.sweep == IDLE or not self.queue_for(self.sweep):
            return False
        return (self.first_in(self.sweep) - self.floor) * self.sweep < 0

    def assign(self, passenger, now):
        """Give this passenger to this car."""
        self.waiting.append(passenger)
        if self.sweep == IDLE:
            self.sweep = passenger.direction

        same_way = passenger.direction == self.sweep and not self.is_going_back()
        if passenger.from_floor == self.floor and same_way and len(self.riding) < CAPACITY:
            self.open_doors(now)  # the car is already here
        else:
            self.add_stop(passenger.from_floor, passenger.direction)

    def add_stop(self, floor, direction):
        is_ahead = (floor - self.floor) * self.sweep > 0
        if direction != self.sweep or is_ahead or self.is_going_back():
            self.push(floor, direction)
        elif floor not in self.later:
            self.later.append(floor)  # we have passed it: next round

    # ---------- moving ----------

    def next_stop(self):
        """LOOK: finish this direction, then turn around."""
        if self.sweep == IDLE:
            return None
        if not self.queue_for(self.sweep):
            for floor in self.later:
                self.push(floor, self.sweep)
            self.later = []
            if self.queue_for(-self.sweep):
                self.sweep = -self.sweep
            elif not self.queue_for(self.sweep):
                self.sweep = IDLE
                return None
        return self.first_in(self.sweep)

    def step(self, now):
        """Advance this car by one second."""
        if self.door_timer > 0:
            self.door_timer -= 1
            return

        target = self.next_stop()
        self.moving = IDLE
        if target is None:
            return
        if target != self.floor:
            self.moving = UP if target > self.floor else DOWN
            self.floor += self.moving
        if target == self.floor:
            heapq.heappop(self.queue_for(self.sweep))
            self.open_doors(now)

    def open_doors(self, now):
        """Let people out, then let people in until the car is full."""
        self.door_timer = DOOR_TIME

        still_riding = []
        for passenger in self.riding:
            if passenger.to_floor == self.floor:
                passenger.dropoff_time = now
            else:
                still_riding.append(passenger)
        self.riding = still_riding

        still_waiting = []
        for passenger in self.waiting:
            if passenger.from_floor != self.floor or passenger.direction != self.sweep:
                still_waiting.append(passenger)
            elif len(self.riding) < CAPACITY:
                passenger.pickup_time = now
                self.riding.append(passenger)
                self.add_stop(passenger.to_floor, passenger.direction)
            else:
                self.left_behind.append(passenger)
        self.waiting = still_waiting

        if self.floor in self.later:
            self.later.remove(self.floor)  # everyone here has been dealt with

    def make_copy(self):
        """A separate car in the same state, so we can test an idea on it."""
        ghost = copy.copy(self)
        ghost.up_stops = list(self.up_stops)
        ghost.down_stops = list(self.down_stops)
        ghost.later = list(self.later)
        ghost.waiting = [copy.copy(p) for p in self.waiting]
        ghost.riding = [copy.copy(p) for p in self.riding]
        ghost.left_behind = []
        return ghost
