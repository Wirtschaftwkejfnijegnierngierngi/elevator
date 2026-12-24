"""One elevator car.

It uses LOOK with direction: on the way up it only picks up people going up,
and on the way down only people going down.
"""
import copy
import heapq

DOOR_TIME = 2         # seconds to open and close the doors
PEOPLE_PER_SECOND = 2 # people who can walk in or out each second
START_TIME = 1        # extra seconds to speed up from rest and slow down again
CAPACITY = 8          # people in one car

UP = 1
DOWN = -1
IDLE = 0


class Passenger:
    def __init__(self, passenger_id, from_floor, to_floor, request_time):
        self.id = passenger_id
        self.from_floor = from_floor
        self.to_floor = to_floor
        self.request_time = request_time
        self.pickup_time = None
        self.dropoff_time = None
        self.car_id = None      # which car was sent
        self.estimate = None    # seconds we expected it to take
        self.top = None         # set when the caller only pressed up or down: the highest floor

    @property
    def direction(self):
        return UP if self.to_floor > self.from_floor else DOWN

    @property
    def planned_floor(self):
        """Where the scheduler thinks this caller is going.

        A caller who only pressed up or down has not said, so it guesses: halfway to the end.
        """
        if self.top is None:
            return self.to_floor
        end = self.top if self.direction == UP else 1
        return self.from_floor + (end - self.from_floor + self.direction) // 2

    def move_below(self, top):
        if self.top is not None:
            self.top = top
        self.from_floor = min(self.from_floor, top)
        self.to_floor = min(self.to_floor, top)

    def finish_if_there(self, now):
        """Both floors are gone, so there is nowhere left to ride to."""
        if self.from_floor == self.to_floor:
            self.dropoff_time = now
            self.car_id = None


class Elevator:
    def __init__(self, car_id, start_floor):
        self.id = car_id
        self.floor = start_floor
        self.sweep = IDLE        # the direction of the people it is serving
        self.moving = IDLE       # the direction it is physically travelling
        self.door_timer = 0
        self.start_timer = 0     # counts down while the car gets up to speed
        self.in_service = True
        self.park_floor = None   # where to wait when there is nothing to do
        self.up_stops = []       # min-heap: lowest floor comes out first
        self.down_stops = []     # heap of NEGATIVE floors: highest floor comes out first
        self.later = []          # stops it has already passed: served on the next round
        self.waiting = []        # passengers assigned to this car, not picked up yet
        self.riding = []         # passengers inside the car
        self.left_behind = []    # passengers who did not fit
        self.floors_travelled = 0
        self.starts = 0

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

    def is_idle(self):
        return self.in_service and self.door_timer == 0 and not self.waiting and not self.riding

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
        is_standing_here = passenger.from_floor == self.floor and self.moving == IDLE
        if is_standing_here and same_way and len(self.riding) < CAPACITY:
            self.open_doors(now)
        else:
            self.add_stop(passenger.from_floor, passenger.direction)

    def add_stop(self, floor, direction):
        is_ahead = (floor - self.floor) * self.sweep > 0
        if direction != self.sweep or is_ahead or self.is_going_back():
            self.push(floor, direction)
        elif floor not in self.later:
            self.later.append(floor)  # we have passed it: next round

    def remove(self, passenger):
        """Take a waiting passenger off this car and plan its stops again."""
        self.waiting.remove(passenger)
        self.plan_again(push_all=self.is_going_back())

    def plan_again(self, push_all):
        """Empty the queues and add every stop again. push_all: none of them is behind us."""
        self.up_stops, self.down_stops, self.later = [], [], []
        stops = [(p.to_floor, p.direction) for p in self.riding]
        stops += [(p.from_floor, p.direction) for p in self.waiting]
        for floor, direction in stops:
            if push_all:
                self.push(floor, direction)
            else:
                self.add_stop(floor, direction)
        if not stops and self.door_timer == 0:
            self.sweep = IDLE

    def rounds(self):
        """Every stop in the order it will be served, as (floor, direction).

        Returns two lists: this round, and the next one after the car turns around.
        """
        now, after = self.sweep, -self.sweep
        if not self.queue_for(now):
            now, after = after, now  # nothing left this way: it is about to turn
        this_round = [(abs(stop), now) for stop in sorted(self.queue_for(now))]
        next_round = [(abs(stop), after) for stop in sorted(self.queue_for(after))]
        next_round += [(floor, self.sweep) for floor in sorted(self.later, key=lambda f: f * self.sweep)]
        if not this_round:
            return next_round, []
        return this_round, next_round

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
        if not self.in_service:
            return
        if self.door_timer > 0:
            self.door_timer -= 1
            return

        target = self.next_stop()
        is_parking = target is None and self.park_floor is not None
        if is_parking:
            target = self.park_floor
        if target is None:
            self.moving = IDLE
            return

        if target != self.floor:
            self.drive_towards(target)
        if target == self.floor:
            self.moving = IDLE
            if is_parking:
                return  # nobody is getting in: keep the doors shut
            heapq.heappop(self.queue_for(self.sweep))
            self.open_doors(now)

    def drive_towards(self, target):
        direction = UP if target > self.floor else DOWN
        if self.moving != direction:  # starting from rest, or turning around
            self.moving = direction
            self.start_timer = START_TIME
            self.starts += 1
        if self.start_timer > 0:
            self.start_timer -= 1
            return
        self.floor += direction
        self.floors_travelled += 1

    def open_doors(self, now):
        """Let people out, then let people in until the car is full."""
        moved = 0
        still_riding = []
        for passenger in self.riding:
            if passenger.to_floor == self.floor:
                passenger.dropoff_time = now
                moved += 1
            else:
                still_riding.append(passenger)
        self.riding = still_riding

        still_waiting = []
        for passenger in self.waiting:
            if passenger.from_floor != self.floor or passenger.direction != self.sweep:
                still_waiting.append(passenger)
            elif len(self.riding) < CAPACITY:
                passenger.pickup_time = now
                moved += 1
                self.riding.append(passenger)
                self.add_stop(passenger.to_floor, passenger.direction)
            else:
                self.left_behind.append(passenger)
        self.waiting = still_waiting

        if self.floor in self.later:
            self.later.remove(self.floor)  # everyone here has been dealt with

        walking_time = (moved + PEOPLE_PER_SECOND - 1) // PEOPLE_PER_SECOND  # rounded up
        self.door_timer = max(self.door_timer, DOOR_TIME + walking_time)

    # ---------- the building gets lower ----------

    def stay_below(self, top, now):
        """Floors above `top` are gone. Everyone who was there, or going there, uses `top`."""
        was_going_back = self.is_going_back()
        self.floor = min(self.floor, top)
        self.park_floor = None
        for passenger in self.riding + self.waiting:
            passenger.move_below(top)
        for passenger in self.riding:
            if passenger.to_floor == self.floor:
                passenger.dropoff_time = now
        for passenger in self.waiting:
            passenger.finish_if_there(now)
        self.riding = [p for p in self.riding if p.dropoff_time is None]
        self.waiting = [p for p in self.waiting if p.dropoff_time is None]
        at_the_top = self.floor == top and self.sweep == DOWN  # so every stop is ahead
        self.plan_again(push_all=was_going_back or at_the_top)

    # ---------- breaking down ----------

    def break_down(self, now):
        """Stop where it is and empty the car. Returns everyone who needs another car."""
        stranded = list(self.waiting)
        for passenger in self.riding:
            if passenger.to_floor == self.floor:
                passenger.dropoff_time = now
            else:  # climbs out here and has to wait again
                passenger.from_floor = self.floor
                passenger.pickup_time = None
                stranded.append(passenger)
        self.waiting, self.riding = [], []
        self.up_stops, self.down_stops, self.later = [], [], []
        self.sweep = self.moving = IDLE
        self.door_timer = 0
        self.park_floor = None
        self.in_service = False
        return stranded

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
