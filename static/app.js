// Draws what the simulation reports. All scheduling happens elsewhere (scheduler.py).
const PAGE = {floors: 15, cars: 6, readmeUrl: ""};  // readmeUrl: paste your GitHub link to show a README link
const NAMES = {nearest: "Nearest car", ours: "My scheduler"};
const $ = id => document.getElementById(id);
const add = (parent, tag, cls = "", text = "") => {
  const node = document.createElement(tag);
  node.className = cls;
  node.textContent = text;
  parent.append(node);
  return node;
};
const shape = (parent, tag, attributes = {}, text = "") => {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const name in attributes) node.setAttribute(name, attributes[name]);
  node.textContent = text;
  parent.append(node);
  return node;
};

// ---------- the two buildings ----------
// The drawing is 400 wide: floor numbers, then people waiting, then six shafts.
const TOP = 22, STOREY = 28, LOBBY = 44, SHAFTS = 156, SHAFT = 40;
const base = floor => floor === 1 ? TOP + 14 * STOREY + LOBBY : TOP + (16 - floor) * STOREY;  // y of the floor you stand on

const COLOUR = {wall: "#1b2840", shaft: "#121c2f", line: "#465878", outline: "#8c9dba", car: "#e6ecf5", ink: "#121c2f", light: "#e6ecf5", empty: "#8c9dba", red: "#ff5340"};
// Light at first, fully red after 20 seconds
const waitColour = waited => `color-mix(in srgb, ${COLOUR.red} ${Math.round(Math.min(1, Math.max(0, (waited - 4) / 16)) * 100)}%, ${COLOUR.light})`;
function person(parent, x, y, colour) {
  const g = shape(parent, "g", {fill: colour, transform: `translate(${x} ${y})`});
  shape(g, "circle", {cx: 0, cy: -15.5, r: 3});
  shape(g, "path", {d: "M-3.4 0V-8.5a3 3 0 0 1 6.8 0V0H.8V-4h-1.6V0z"});
  return g;
}

function buildHouse(key) {
  const house = add($("street"), "div", "house");
  add(house, "h2", "", NAMES[key]);
  const line = add(house, "p"), now = add(line, "b"), past = add(line, "span");
  const limits = add(house, "p"), load = add(limits, "span"), full = add(limits, "span");
  const svg = shape(house, "svg", {viewBox: "0 0 400 460", preserveAspectRatio: "xMidYMax meet", role: "img", "aria-label": `Building using the rule: ${NAMES[key]}`});
  shape(svg, "rect", {x: 1, y: TOP, width: 398, height: 460 - TOP, fill: COLOUR.wall, stroke: COLOUR.outline, "stroke-width": 2});
  for (let i = 0; i < PAGE.cars; i++) {
    shape(svg, "text", {x: SHAFTS + i * SHAFT + 19, y: TOP - 6, "text-anchor": "middle"}, i + 1);
    shape(svg, "rect", {x: SHAFTS + i * SHAFT + 1, y: TOP + 1, width: 36, height: 458 - TOP, fill: COLOUR.shaft});
  }
  for (let f = 1; f <= PAGE.floors; f++) {
    if (f > 1) shape(svg, "path", {d: `M2 ${base(f)}H${SHAFTS}`, stroke: COLOUR.line, "stroke-width": 1});
    shape(svg, "text", {x: 22, y: base(f) - 7, "text-anchor": "end", class: "num"}, f);
  }
  const people = shape(svg, "g"), cars = [];
  for (let i = 0; i < PAGE.cars; i++) {
    const car = shape(svg, "g", {class: "car"});
    shape(car, "rect", {x: SHAFTS + i * SHAFT + 3, y: -25, width: 32, height: 24, fill: COLOUR.car, stroke: COLOUR.car, "stroke-width": 1.5});
    cars.push({car, x: SHAFTS + i * SHAFT + 19, inside: shape(car, "g")});
  }
  return {now, past, load, full, people, cars};
}
const houses = {nearest: buildHouse("nearest"), ours: buildHouse("ours")};

function drawHouse(house, info, yourId) {
  const n = info.waiting.length;
  house.now.textContent = n + (n === 1 ? " person waiting" : " people waiting");
  house.past.textContent = `average wait ${Number(info.average).toFixed(1)} s`;

  house.load.textContent = `fullest car ${info.fullest} of ${info.capacity}`;
  house.full.textContent = info.no_place ? `${info.no_place} with no car free` : "";

  house.people.replaceChildren();
  for (let f = 1; f <= PAGE.floors; f++) {
    const queue = info.waiting.filter(p => p.floor === f), room = f === 1 ? 24 : 12;
    queue.slice(0, room).forEach((p, i) => {
      const back = i >= 12;  // the lobby is tall enough for a second row
      const x = 148 - (i % 12) * 9.5 - (back ? 4 : 0), y = base(f) - (back ? 20 : 1);
      person(house.people, x, y, waitColour(p.waited));
      if (p.id === yourId) shape(house.people, "path", {d: `M${x - 4} ${y - 25}h8l-4 5z`, fill: COLOUR.light});
    });
    if (queue.length > room) shape(house.people, "text", {x: 28, y: base(f) - 7}, "+" + (queue.length - room));
  }

  info.cars.forEach((car, i) => {
    const {car: group, x, inside} = house.cars[i];
    group.style.transform = `translateY(${base(car.floor)}px)`;
    inside.replaceChildren();
    for (let k = 0; k < info.capacity; k++) {  // every place in the car: filled, or an empty ring
      const cx = x - 9.5 + (k % 4) * 6.3, cy = k < 4 ? -8 : -17, taken = k < car.riders.length;
      shape(inside, "circle", {cx, cy, r: taken ? 2.7 : 2, fill: taken ? COLOUR.ink : "none", stroke: taken ? "none" : COLOUR.empty, "stroke-width": 0.8});
    }
    if (car.riders.length === info.capacity) shape(inside, "text", {x, y: car.floor === PAGE.floors ? 11 : -29, "text-anchor": "middle", class: "full"}, "FULL");
    if (car.riders.includes(yourId)) shape(inside, "path", {d: `M${x - 4} -33h8l-4 5z`, fill: COLOUR.light});
    if (car.doors_open) {
      for (const side of [-15, 12]) shape(inside, "rect", {x: x + side, y: -24, width: 3, height: 22, fill: COLOUR.line});
    } else {
      shape(inside, "path", {d: `M${x} -24.5v23`, stroke: COLOUR.line, "stroke-width": 1});
      if (car.moving) shape(inside, "path", {d: car.moving > 0 ? `M${x - 5} -28h10l-5 -6z` : `M${x - 5} 2h10l-5 6z`, fill: COLOUR.outline});
    }
  });
}

// ---------- the words ----------
function crowdMessage(status) {
  const {nearest, ours} = status.buildings, size = status.crowd.size;
  const who = status.crowd.kind === "home" ? "Going home" : "At the lobby";
  const done = b => b.crowd.picked_up === size;
  if (!done(nearest) || !done(ours)) {
    const part = (key, b) => done(b) ? `${NAMES[key]} picked up all ${size} in ${b.crowd.slowest} s` : `${NAMES[key]} ${b.crowd.picked_up} of ${size}`;
    return `${who}: ${part("nearest", nearest)}, ${part("ours", ours)}.`;
  }
  const a = nearest.crowd.slowest, b = ours.crowd.slowest;
  if (a === b) return `A tie: both picked up all ${size} in ${a} s.`;
  const [first, second] = b < a ? ["ours", "nearest"] : ["nearest", "ours"];
  return `${NAMES[first]} picked up all ${size} in ${Math.min(a, b)} s. ${NAMES[second]} took ${Math.max(a, b)} s.`;
}

function drawCall(call) {
  const {nearest, ours} = call;
  $("calltitle").textContent = `Last call: floor ${call.from_floor} to ${call.to_floor}`;
  const result = (key, choice) => {
    const car = choice.car === null ? "no free place" : "car " + choice.car;
    const time = choice.waited !== null ? `picked up after ${choice.waited} s` : choice.estimate === null ? "waiting" : `due in ${choice.estimate} s`;
    return `${NAMES[key]}: ${car}, ${time}.`;
  };
  $("callresult").textContent = `${result("nearest", nearest)} ${result("ours", ours)}`;
  $("optioncars").replaceChildren();
  add($("optioncars"), "th", "", "Car");
  ours.options.forEach((_, i) => add($("optioncars"), "th", i + 1 === ours.car ? "sent" : "", i + 1));
  $("options").replaceChildren();
  for (const [label, value] of [["Arrives in", o => o.arrival], ["Delays others by", o => o.delay], ["Total", o => o.arrival + o.delay]]) {
    const row = add($("options"), "tr");
    add(row, "th", "", label);
    ours.options.forEach((o, i) => add(row, "td", i + 1 === ours.car ? "sent" : "", o ? value(o) + " s" : "full"));
  }
}

let latest;
function draw(status) {
  latest = status;
  document.documentElement.style.setProperty("--second", 1 / status.settings.speed + "s");
  const yourId = status.call && status.call.id;
  for (const key in houses) drawHouse(houses[key], status.buildings[key], yourId);
  if (status.crowd) $("message").textContent = crowdMessage(status);
  if (status.call) drawCall(status.call);

  $("stops").replaceChildren();
  for (const car of status.buildings.ours.cars) {
    const row = add($("stops"), "tr");
    for (const cell of [car.id, car.up_queue.join(", "), car.down_queue.join(", "), car.later.join(", ")]) add(row, "td", "", cell);
  }
  $("pause").textContent = status.settings.paused ? "Resume" : "Pause";
  if (document.activeElement !== $("traffic")) $("traffic").value = status.settings.traffic;
  if (document.activeElement !== $("speed")) $("speed").value = status.settings.speed;
}

// ---------- talking to the simulation ----------
/* API */
async function request(method, path, body) {
  const reply = await fetch(path, {method, headers: {"Content-Type": "application/json"}, body: body && JSON.stringify(body)});
  return {status: reply.status, body: await reply.text()};
}
$("engine").textContent = "Python server, FastAPI";
/* END API */

// The last few API requests, newest first. GET /status repeats, so it is only counted.
const log = [];
let polls = 0;
function drawLog() {
  $("log").replaceChildren();
  for (const {method, path, sent, status, body} of log) {
    const row = add($("log"), "tr");
    add(row, "td", "", `${method} ${path}`);
    add(row, "td", "", sent);
    add(row, "td", "", status);
    add(row, "td", "reply", body);
  }
  $("polls").textContent = `GET /status ${polls}`;
}
async function send(method, path, body) {
  const reply = await request(method, path, body);
  log.unshift({method, path, sent: JSON.stringify(body), status: reply.status, body: reply.body});
  log.splice(5);
  await refresh();
}
let asking = false;
async function refresh() {
  if (asking) return;  // the last question is still being answered
  asking = true;
  try {
    const reply = await request("GET", "/status");
    polls++;
    draw(JSON.parse(reply.body));
    drawLog();
  } catch {
    $("message").textContent = "The server has stopped.";
  }
  asking = false;
}

// ---------- buttons ----------
const saveSettings = paused => send("PUT", "/settings", {traffic: $("traffic").value, speed: Number($("speed").value), paused});
$("crowd").onsubmit = e => {
  e.preventDefault();
  send("POST", "/crowds", {kind: e.submitter ? e.submitter.value : "home", size: Number($("size").value)});
};
$("form").onsubmit = async e => {
  e.preventDefault();
  const same = $("from").value === $("to").value;
  $("to").setCustomValidity(same ? "Choose a different floor" : "");
  if (same) return $("to").reportValidity();
  await send("POST", "/requests", {from_floor: Number($("from").value), to_floor: Number($("to").value)});
};
$("from").oninput = $("to").oninput = () => $("to").setCustomValidity("");
$("traffic").onchange = $("speed").onchange = () => saveSettings(latest.settings.paused);
$("pause").onclick = () => saveSettings(!latest.settings.paused);

const shades = shape($("shades"), "svg", {viewBox: "0 0 60 26", "aria-hidden": "true"});
[0, 8, 12, 16, 20].forEach((waited, i) => person(shades, 8 + i * 11, 23, waitColour(waited)));
add($("shades"), "span", "", "Red: waiting too long. ▼ Last call.");
if (PAGE.readmeUrl) { $("readme").hidden = false; $("readme").href = PAGE.readmeUrl; }
refresh();
setInterval(refresh, 250);
