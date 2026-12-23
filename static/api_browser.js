// The hosted demo has no server. It runs the project's own Python files inside the browser
// (worker.js). Until those have loaded, the JavaScript copy in engine.js answers instead.
const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/", PACKAGES = ["fastapi"];
const PYTHON_FILES = ["elevator.py", "scheduler.py", "building.py", "traffic.py", "main.py"];
const FILE_ENDING = "";
const engineName = document.getElementById("engine");
let python = null, nextId = 1;
const replies = {};

function request(method, path, body) {
  if (!python) return Promise.resolve(standIn(method, path, body));
  return new Promise(resolve => {
    replies[nextId] = resolve;
    python.postMessage({id: nextId++, method, path, body: body ? JSON.stringify(body) : ""});
  });
}

// ---------- the stand-in: does what the Simulation class in main.py does ----------
let buildings, floors = FLOORS;
let settings = {traffic: "peak", speed: 1, paused: false}, followed = null, crowd = null, beat = 0;

function addCall(from, to) {
  const result = {from_floor: from, to_floor: to};
  for (const name in buildings) {
    const {passenger, offers} = buildings[name].request(from, to);
    result.id = passenger.id;
    result[name] = {car: passenger.car, estimate: passenger.estimate, options: offers.map(o => o && {
      arrival: o.arrival, delay: o.addedWait - o.arrival, ride: o.addedRide, score: Math.round(buildings[name].costFunction(o) * 10) / 10})};
  }
  return result;
}
function tick() {
  if (Math.random() < TRAFFIC[settings.traffic]) addCall(...randomTrip(settings.traffic, floors));
  for (const name in buildings) buildings[name].step();
}
const waited = (building, p) => (p.pickupTime ?? building.time) - p.requestTime;
function buildingInfo(building) {
  const waits = building.waitTimes(), group = crowd && building.passengers.slice(crowd.first_id - 1, crowd.first_id - 1 + crowd.size);
  const waiting = [...building.unassigned, ...building.cars.flatMap(car => car.waiting)].sort((a, b) => a.id - b.id);
  return {
    cars: building.cars.map(car => ({
      id: car.id, floor: car.floor, moving: car.moving, doors_open: car.doorTimer > 0, in_service: car.inService, riders: car.riding.map(p => p.id),
      up_queue: [...car.upStops.items].sort((a, b) => a - b), down_queue: car.downStops.items.map(s => -s).sort((a, b) => b - a), later: [...car.later].sort((a, b) => a - b),
    })),
    waiting: waiting.map(p => ({id: p.id, floor: p.from, waited: waited(building, p)})),
    average: waits.length ? sum(waits) / waits.length : 0, travel: building.floorsPerPerson(), capacity: CAPACITY,
    fullest: building.fullest, swaps: building.swapCount, no_place: building.unassigned.length, inside: building.peopleInside(), gone: building.peopleGone(),
    crowd: group && {left: group.filter(p => p.dropoffTime === null).length, seconds: Math.max(...group.map(p => (p.dropoffTime ?? building.time) - p.requestTime))},
  };
}
function getStatus() {
  const call = {...followed}, info = {};
  for (const name in buildings) {
    const p = buildings[name].passengers[followed.id - 1];
    info[name] = buildingInfo(buildings[name]);
    call[name] = {...followed[name], now: p.car, waited: p.pickupTime === null ? null : waited(buildings[name], p)};
  }
  return {settings, height: {floors, metres: buildings.ours.height()}, crowd, call, buildings: info};
}
function standIn(method, path, body) {
  let status = method === "POST" ? 201 : 200, reply = null;
  if (path === "/status") reply = getStatus();
  if (path === "/settings") reply = settings = body;
  if (path === "/building") { build(body.floors); reply = {floors, metres: buildings.ours.height()}; }
  if (path === "/requests") reply = followed = addCall(body.from_floor, body.to_floor);
  if (path === "/crowds") {
    reply = crowd = {kind: body.kind, size: body.size, first_id: buildings.ours.passengers.length + 1};
    for (let i = 0; i < body.size; i++) {
      const floor = 2 + Math.floor(Math.random() * (floors - 1));
      if (body.kind === "home") addCall(floor, LOBBY); else addCall(LOBBY, floor);
    }
  }
  if (path.startsWith("/cars/")) {
    const car = Number(path.split("/")[2]);
    for (const name in buildings) body.in_service ? buildings[name].repairCar(car) : buildings[name].breakCar(car);
    reply = {car, in_service: body.in_service};
  }
  return {status, body: JSON.stringify(reply)};
}
function build(newFloors) {
  floors = newFloors;
  buildings = {nearest: new Building({costFunction: nearestCar, swaps: false, parking: false, floors}), ours: new Building({floors})};
  crowd = null;
  for (let i = 0; i < 300; i++) tick();
  followed = addCall(...randomTrip("peak", floors));
}
build(FLOORS);
const clock = setInterval(() => { if (++beat % (4 / settings.speed) === 0 && !settings.paused) tick(); }, 250);

// ---------- moving over to Python ----------
async function startPython() {
  engineName.textContent = "JavaScript copy, loading Python";
  const failed = () => { engineName.textContent = "JavaScript copy, Python did not load"; };
  try {
    const files = {};
    for (const name of PYTHON_FILES) {
      const reply = await fetch("python/" + name + FILE_ENDING);
      if (!reply.ok) throw new Error(name);
      files[name] = await reply.text();
    }
    const worker = new Worker("worker.js", {type: "module"});
    worker.onerror = failed;
    worker.onmessage = ({data}) => {
      if (data.failed) return console.warn(data.failed), failed();
      if (data.ready) return switchToPython(worker, data.ready);
      replies[data.id]({status: data.status, body: data.body});
      delete replies[data.id];
    };
    worker.postMessage({start: {pyodide: PYODIDE, packages: PACKAGES, files}});
  } catch { failed(); }
}
function switchToPython(worker, version) {
  // Not in the middle of somebody's race or breakdown
  const busy = Object.values(buildings).some(b => b.cars.some(c => !c.inService) || (crowd && buildingInfo(b).crowd.left));
  if (busy) return setTimeout(switchToPython, 500, worker, version);
  clearInterval(clock);
  python = worker;
  document.getElementById("message").textContent = "";
  engineName.textContent = version;
  request("PUT", "/settings", settings);
  if (floors !== FLOORS) request("PUT", "/building", {floors});
}
startPython();
