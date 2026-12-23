// The scheduler in JavaScript, for the hosted demo while Python loads.
// It must behave exactly like the Python files: test_browser_copy.py checks that it does.

const FLOORS = 15, CARS = 6, CAPACITY = 8, LOBBY = 1;
const DOOR_TIME = 2, PEOPLE_PER_SECOND = 2, START_TIME = 1;
const RIDE_WEIGHT = 0.1, SWAP_GAIN = 5, RECENT_CALLS = 30, BUSY_SHARE = 0.5, FLOOR_HEIGHT = 3;
const UP = 1, DOWN = -1, IDLE = 0;

// ---------- priority queue: smallest number comes out first ----------
class MinHeap {
  constructor(items = []) { this.items = items; }
  peek() { return this.items[0]; }
  size() { return this.items.length; }
  has(value) { return this.items.includes(value); }
  push(value) {
    this.items.push(value);
    let i = this.items.length - 1;
    while (i > 0) {
      const parent = Math.floor((i - 1) / 2);
      if (this.items[parent] <= this.items[i]) break;
      this.swap(i, parent);
      i = parent;
    }
  }
  pop() {
    const smallest = this.items[0];
    const last = this.items.pop();
    if (this.items.length > 0) {
      this.items[0] = last;
      let i = 0;
      while (true) {
        const left = 2 * i + 1, right = 2 * i + 2;
        let best = i;
        if (left < this.items.length && this.items[left] < this.items[best]) best = left;
        if (right < this.items.length && this.items[right] < this.items[best]) best = right;
        if (best === i) break;
        this.swap(i, best);
        i = best;
      }
    }
    return smallest;
  }
  swap(a, b) { const t = this.items[a]; this.items[a] = this.items[b]; this.items[b] = t; }
}

// ---------- elevator.py ----------
const directionOf = p => p.to > p.from ? UP : DOWN;

class Elevator {
  constructor(id, floor) {
    Object.assign(this, {id, floor, sweep: IDLE, moving: IDLE, doorTimer: 0, startTimer: 0, inService: true, parkFloor: null,
      upStops: new MinHeap(), downStops: new MinHeap(), later: [], waiting: [], riding: [], leftBehind: [], floorsTravelled: 0, starts: 0});
  }
  queueFor(direction) { return direction === UP ? this.upStops : this.downStops; }
  firstIn(direction) { return direction === UP ? this.upStops.peek() : -this.downStops.peek(); }
  push(floor, direction) {
    const queue = this.queueFor(direction), value = direction === UP ? floor : -floor;
    if (!queue.has(value)) queue.push(value);
  }
  isGoingBack() {
    if (this.sweep === IDLE || !this.queueFor(this.sweep).size()) return false;
    return (this.firstIn(this.sweep) - this.floor) * this.sweep < 0;
  }
  assign(p, now) {
    this.waiting.push(p);
    if (this.sweep === IDLE) this.sweep = directionOf(p);
    const sameWay = directionOf(p) === this.sweep && !this.isGoingBack();
    const isStandingHere = p.from === this.floor && this.moving === IDLE;
    if (isStandingHere && sameWay && this.riding.length < CAPACITY) this.openDoors(now);
    else this.addStop(p.from, directionOf(p));
  }
  addStop(floor, direction) {
    const isAhead = (floor - this.floor) * this.sweep > 0;
    if (direction !== this.sweep || isAhead || this.isGoingBack()) this.push(floor, direction);
    else if (!this.later.includes(floor)) this.later.push(floor);
  }
  remove(passenger) {
    this.waiting.splice(this.waiting.indexOf(passenger), 1);
    const wasGoingBack = this.isGoingBack();
    this.upStops = new MinHeap(); this.downStops = new MinHeap(); this.later = [];
    const stops = [...this.riding.map(p => [p.to, directionOf(p)]), ...this.waiting.map(p => [p.from, directionOf(p)])];
    for (const [floor, direction] of stops) {
      if (wasGoingBack) this.push(floor, direction); else this.addStop(floor, direction);
    }
    if (!stops.length && this.doorTimer === 0) this.sweep = IDLE;
  }
  nextStop() {
    if (this.sweep === IDLE) return null;
    if (!this.queueFor(this.sweep).size()) {
      for (const floor of this.later) this.push(floor, this.sweep);
      this.later = [];
      if (this.queueFor(-this.sweep).size()) this.sweep = -this.sweep;
      else if (!this.queueFor(this.sweep).size()) { this.sweep = IDLE; return null; }
    }
    return this.firstIn(this.sweep);
  }
  step(now) {
    if (!this.inService) return;
    if (this.doorTimer > 0) { this.doorTimer--; return; }
    let target = this.nextStop();
    const isParking = target === null && this.parkFloor !== null;
    if (isParking) target = this.parkFloor;
    if (target === null) { this.moving = IDLE; return; }
    if (target !== this.floor) this.driveTowards(target);
    if (target === this.floor) {
      this.moving = IDLE;
      if (isParking) return;
      this.queueFor(this.sweep).pop();
      this.openDoors(now);
    }
  }
  driveTowards(target) {
    const direction = target > this.floor ? UP : DOWN;
    if (this.moving !== direction) { this.moving = direction; this.startTimer = START_TIME; this.starts++; }
    if (this.startTimer > 0) { this.startTimer--; return; }
    this.floor += direction;
    this.floorsTravelled++;
  }
  openDoors(now) {
    let moved = 0;
    const stillRiding = [], stillWaiting = [];
    for (const p of this.riding) {
      if (p.to === this.floor) { p.dropoffTime = now; moved++; } else stillRiding.push(p);
    }
    this.riding = stillRiding;
    for (const p of this.waiting) {
      if (p.from !== this.floor || directionOf(p) !== this.sweep) stillWaiting.push(p);
      else if (this.riding.length < CAPACITY) {
        p.pickupTime = now;
        moved++;
        this.riding.push(p);
        this.addStop(p.to, directionOf(p));
      } else this.leftBehind.push(p);
    }
    this.waiting = stillWaiting;
    this.later = this.later.filter(f => f !== this.floor);
    this.doorTimer = Math.max(this.doorTimer, DOOR_TIME + Math.ceil(moved / PEOPLE_PER_SECOND));
  }
  breakDown(now) {
    const stranded = [...this.waiting];
    for (const p of this.riding) {
      if (p.to === this.floor) p.dropoffTime = now;
      else { p.from = this.floor; p.pickupTime = null; stranded.push(p); }
    }
    Object.assign(this, {waiting: [], riding: [], upStops: new MinHeap(), downStops: new MinHeap(), later: [],
      sweep: IDLE, moving: IDLE, doorTimer: 0, parkFloor: null, inService: false});
    return stranded;
  }
  makeCopy() {
    const ghost = Object.assign(Object.create(Elevator.prototype), this);
    ghost.upStops = new MinHeap([...this.upStops.items]);
    ghost.downStops = new MinHeap([...this.downStops.items]);
    ghost.later = [...this.later];
    ghost.waiting = this.waiting.map(p => ({...p}));
    ghost.riding = this.riding.map(p => ({...p}));
    ghost.leftBehind = [];
    return ghost;
  }
}

// ---------- scheduler.py ----------
const sum = list => list.reduce((a, b) => a + b, 0);
function playOut(car, passenger = null) {
  const ghost = car.makeCopy(), trial = passenger && {...passenger, pickupTime: null};
  const notPickedUp = trial ? [...ghost.waiting, trial] : [...ghost.waiting];
  const everyone = [...ghost.riding, ...notPickedUp];
  if (trial) ghost.assign(trial, 0);
  let now = 0;
  while (ghost.waiting.length || ghost.riding.length) {
    if (ghost.leftBehind.length) return null;
    ghost.step(++now);
  }
  if (ghost.leftBehind.length) return null;
  const waiting = sum(notPickedUp.map(p => p.pickupTime));
  return {waiting, riding: sum(everyone.map(p => p.dropoffTime)) - waiting, pickup: trial && trial.pickupTime};
}
function tryCall(car, passenger) {
  if (!car.inService) return null;
  const withCall = playOut(car, passenger);
  if (!withCall) return null;
  const without = playOut(car);
  return {distance: Math.abs(car.floor - passenger.from), arrival: withCall.pickup,
    addedWait: withCall.waiting - without.waiting, addedRide: withCall.riding - without.riding};
}
const nearestCar = offer => offer.distance;
const leastAddedTime = offer => offer.addedWait + RIDE_WEIGHT * offer.addedRide;
function chooseCar(cars, costs) {
  let best = null;
  costs.forEach((cost, i) => { if (cost !== null && (best === null || cost < costs[best])) best = i; });
  return best === null ? null : cars[best];
}

// ---------- building.py ----------
class Building {
  constructor({costFunction = leastAddedTime, swaps = true, parking = true, floors = FLOORS} = {}) {
    Object.assign(this, {floors, costFunction, swaps, parking, time: 0, passengers: [], unassigned: [], recent: [], fullest: 0, swapCount: 0, nextCheck: 0, cars: []});
    for (let i = 0; i < CARS; i++) this.cars.push(new Elevator(i + 1, this.homeFloor(i)));
  }
  homeFloor(index) { return 1 + Math.floor(index * (this.floors - 1) / (CARS - 1)); }
  request(from, to) {
    const passenger = {id: this.passengers.length + 1, from, to, requestTime: this.time, pickupTime: null, dropoffTime: null, car: null, estimate: null};
    this.passengers.push(passenger);
    this.recent.push(from);
    if (this.recent.length > RECENT_CALLS) this.recent.shift();
    return {passenger, offers: this.findCarFor(passenger)};
  }
  cost(offer) { return offer && this.costFunction(offer); }
  findCarFor(passenger) {
    const offers = this.cars.map(car => tryCall(car, passenger));
    const car = chooseCar(this.cars, offers.map(offer => this.cost(offer)));
    if (car) this.give(passenger, car, offers[car.id - 1]);
    else { passenger.car = null; this.unassigned.push(passenger); }
    return offers;
  }
  give(passenger, car, offer) {
    passenger.car = car.id;
    passenger.estimate = this.time - passenger.requestTime + offer.arrival;
    car.assign(passenger, this.time);
  }
  step() {
    this.time++;
    const retry = this.unassigned;
    this.unassigned = [];
    for (const car of this.cars) {
      car.step(this.time);
      this.fullest = Math.max(this.fullest, car.riding.length);
      retry.push(...car.leftBehind);
      car.leftBehind = [];
    }
    for (const passenger of retry) this.findCarFor(passenger);
    if (this.swaps) this.reconsiderOneCaller();
    if (this.parking) this.parkIdleCars();
  }
  reconsiderOneCaller() {
    const waiting = this.cars.flatMap(car => car.waiting.map(p => [p, car]));
    if (!waiting.length) return;
    this.nextCheck++;
    const [passenger, oldCar] = waiting[this.nextCheck % waiting.length];
    const without = oldCar.makeCopy();
    without.remove(without.waiting.find(p => p.id === passenger.id));
    const staying = tryCall(without, passenger);
    if (!staying) return;
    const offers = this.cars.map(car => car === oldCar ? null : tryCall(car, passenger));
    const newCar = chooseCar(this.cars, offers.map(offer => this.cost(offer)));
    if (!newCar) return;
    const offer = offers[newCar.id - 1];
    if (this.cost(offer) + SWAP_GAIN <= this.cost(staying)) {
      oldCar.remove(passenger);
      this.give(passenger, newCar, offer);
      this.swapCount++;
    }
  }
  parkIdleCars() {
    let busyFloor = null;
    if (this.recent.length === RECENT_CALLS) {
      for (let f = 1; f <= this.floors; f++) {
        if (busyFloor === null && this.recent.filter(x => x === f).length >= BUSY_SHARE * RECENT_CALLS) busyFloor = f;
      }
    }
    this.cars.forEach((car, i) => { car.parkFloor = busyFloor || this.homeFloor(i); });
  }
  breakCar(id) {
    const car = this.cars[id - 1];
    if (car.inService) for (const passenger of car.breakDown(this.time)) this.findCarFor(passenger);
  }
  repairCar(id) { this.cars[id - 1].inService = true; }
  height() { return this.floors * FLOOR_HEIGHT; }
  peopleInside() { return this.unassigned.length + sum(this.cars.map(c => c.waiting.length + c.riding.length)); }
  peopleGone() { return this.passengers.filter(p => p.to === LOBBY && p.dropoffTime !== null).length; }
  isBusy() { return this.unassigned.length > 0 || this.cars.some(c => c.waiting.length || c.riding.length); }
  waitTimes() { return this.passengers.filter(p => p.pickupTime !== null).map(p => p.pickupTime - p.requestTime); }
  tripTimes() { return this.passengers.filter(p => p.dropoffTime !== null).map(p => p.dropoffTime - p.requestTime); }
  floorsPerPerson() { return sum(this.cars.map(c => c.floorsTravelled)) / Math.max(1, this.tripTimes().length); }
}

// ---------- traffic.py ----------
const TRAFFIC = {none: 0, light: 0.05, normal: 0.15, peak: 0.4, "morning rush": 0.4};
function randomTrip(kind, floors = FLOORS) {
  if (kind === "morning rush" && Math.random() < 0.85) return [LOBBY, 2 + Math.floor(Math.random() * (floors - 1))];
  const from = 1 + Math.floor(Math.random() * floors);
  let to = 1 + Math.floor(Math.random() * (floors - 1));
  if (to >= from) to++;
  return [from, to];
}

if (typeof module !== "undefined") module.exports = {Building, nearestCar};
