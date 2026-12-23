// Buttons, tables and words. The towers are drawn in scene.js; all scheduling happens elsewhere.
const TITLES = {nearest: "Nearest car", ours: "My scheduler"};
const $ = id => document.getElementById(id);
const add = (parent, tag, cls = "", text = "") => {
  const node = document.createElement(tag);
  node.className = cls;
  node.textContent = text;
  parent.append(node);
  return node;
};

const signs = {};
for (const key in TITLES) {
  const sign = $("sign-" + key);
  add(sign, "b", "", TITLES[key]);
  signs[key] = {waiting: add(sign, "span"), average: add(sign, "span", "small"), load: add(sign, "span", "small")};
}
const breakers = [];
for (let i = 1; i <= 6; i++) {
  const button = add($("breakers"), "button", "", i);
  button.type = "button";
  button.setAttribute("aria-label", "Break or repair car " + i);
  button.onclick = () => toggleCar(i);
  breakers.push(button);
}

function drawSigns(buildings) {
  for (const key in signs) {
    const b = buildings[key], n = b.waiting.length;
    signs[key].waiting.textContent = `${n} waiting`;
    signs[key].average.textContent = `average wait ${Number(b.average).toFixed(1)} s`;
    signs[key].load.textContent = b.no_place ? `${b.no_place} with no car` : `fullest ${b.fullest} of ${b.capacity}`;
  }
}

function crowdMessage({buildings: {nearest, ours}, crowd: {size}}) {
  const done = b => b.crowd.picked_up === size;
  if (!done(nearest) || !done(ours)) {
    const part = (key, b) => `${TITLES[key]} ${done(b) ? `done in ${b.crowd.slowest} s` : `${b.crowd.picked_up} of ${size}`}`;
    return `Picked up: ${part("nearest", nearest)}, ${part("ours", ours)}`;
  }
  const a = nearest.crowd.slowest, b = ours.crowd.slowest;
  if (a === b) return `A tie: all ${size} picked up in ${a} s`;
  const [first, second] = b < a ? ["ours", "nearest"] : ["nearest", "ours"];
  return `${TITLES[first]} picked up all ${size} in ${Math.min(a, b)} s. ${TITLES[second]} took ${Math.max(a, b)} s`;
}

function drawCall({from_floor, to_floor, nearest, ours}) {
  $("calltitle").textContent = `Last call: floor ${from_floor} to ${to_floor}`;
  const result = (key, c) => {
    const car = c.now === null ? "no car free" : c.car !== null && c.now !== c.car ? `car ${c.car}, then moved to car ${c.now}` : `car ${c.now}`;
    const time = c.waited !== null ? `picked up after ${c.waited} s` : c.now === null ? "waiting" : "on its way";
    return `${TITLES[key]}: ${car}, ${time}.`;
  };
  $("callresult").textContent = `${result("nearest", nearest)} ${result("ours", ours)}`;
  $("optioncars").replaceChildren();
  add($("optioncars"), "th", "", "Car");
  ours.options.forEach((_, i) => add($("optioncars"), "th", i + 1 === ours.car ? "sent" : "", i + 1));
  $("options").replaceChildren();
  const rows = [["Arrives in", o => o.arrival + " s"], ["Delays people waiting", o => o.delay + " s"], ["Adds to rides", o => o.ride + " s"], ["Score, lowest wins", o => o.score.toFixed(1)]];
  for (const [label, value] of rows) {
    const row = add($("options"), "tr");
    add(row, "th", "", label);
    ours.options.forEach((o, i) => add(row, "td", i + 1 === ours.car ? "sent" : "", o ? value(o) : "no"));
  }
}

let latest;
function draw(status) {
  latest = status;
  const {settings, buildings, crowd, call} = status;
  Scene.update(buildings, call && call.id, settings.paused ? 0 : settings.speed);
  drawSigns(buildings);
  if (crowd) $("message").textContent = crowdMessage(status);
  if (call) drawCall(call);
  buildings.ours.cars.forEach((car, i) => breakers[i].setAttribute("aria-pressed", !car.in_service));

  $("stops").replaceChildren();
  for (const car of buildings.ours.cars) {
    const row = add($("stops"), "tr");
    for (const cell of [car.id, car.up_queue.join(", "), car.down_queue.join(", "), car.later.join(", ")]) add(row, "td", "", cell);
  }
  $("sofar").replaceChildren();
  for (const key in TITLES) {
    const row = add($("sofar"), "tr"), b = buildings[key];
    add(row, "th", "", TITLES[key]);
    for (const cell of [Number(b.average).toFixed(1) + " s", Number(b.travel).toFixed(1), b.swaps]) add(row, "td", "", cell);
  }
  $("pause").textContent = settings.paused ? "Resume" : "Pause";
  if (document.activeElement !== $("traffic")) $("traffic").value = settings.traffic;
  if (document.activeElement !== $("speed")) $("speed").value = settings.speed;
}

// ---------- requests ----------
const log = [];
function drawLog() {
  $("log").replaceChildren();
  for (const cells of log) {
    const row = add($("log"), "tr");
    for (const cell of cells) add(row, "td", "", cell);
  }
}
async function send(method, path, body) {
  const reply = await request(method, path, body);
  log.unshift([`${method} ${path}`, JSON.stringify(body), reply.status, reply.body]);
  log.splice(5);
  drawLog();
  await refresh();
}
let asking = false;
async function refresh() {
  if (asking) return;  // the last question is still being answered
  asking = true;
  try {
    draw(JSON.parse((await request("GET", "/status")).body));
  } catch (error) {
    console.error(error);
    $("message").textContent = "The server has stopped";
  }
  asking = false;
}

// ---------- buttons ----------
const saveSettings = paused => send("PUT", "/settings", {traffic: $("traffic").value, speed: Number($("speed").value), paused});
const toggleCar = id => send("PUT", "/cars/" + id, {in_service: !latest.buildings.ours.cars[id - 1].in_service});
Scene.onCarClick(toggleCar);
$("crowd").onsubmit = e => {
  e.preventDefault();
  send("POST", "/crowds", {kind: e.submitter ? e.submitter.value : "home", size: Number($("size").value)});
};
$("one").onsubmit = e => {
  e.preventDefault();
  const same = $("from").value === $("to").value;
  $("to").setCustomValidity(same ? "Choose a different floor" : "");
  if (same) return $("to").reportValidity();
  send("POST", "/requests", {from_floor: Number($("from").value), to_floor: Number($("to").value)});
};
$("from").oninput = $("to").oninput = () => $("to").setCustomValidity("");
$("traffic").onchange = $("speed").onchange = () => saveSettings(latest.settings.paused);
$("pause").onclick = () => saveSettings(!latest.settings.paused);

refresh();
setInterval(refresh, 250);
