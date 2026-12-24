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
    signs[key].waiting.textContent = `${n} waiting, ${b.inside} inside`;
    signs[key].average.textContent = `average wait ${Number(b.average).toFixed(1)} s`;
    signs[key].load.textContent = b.no_place ? `${b.no_place} with no car` : `fullest ${b.fullest} of ${b.capacity}`;
  }
}

function crowdMessage({buildings: {nearest, ours}, crowd: {kind, size}}) {
  const home = kind === "home", a = nearest.crowd, b = ours.crowd;
  if (a.left || b.left) {
    const part = (key, c) => `${TITLES[key]} ${c.left ? c.left : `none after ${c.seconds} s`}`;
    return `${home ? "Still inside" : "Still on the way up"}: ${part("nearest", a)}, ${part("ours", b)}`;
  }
  const done = home ? `got all ${size} out` : `took all ${size} up`;
  if (a.seconds === b.seconds) return `A tie: both ${done} in ${a.seconds} s`;
  const [first, second] = b.seconds < a.seconds ? ["ours", "nearest"] : ["nearest", "ours"];
  return `${TITLES[first]} ${done} in ${Math.min(a.seconds, b.seconds)} s. ${TITLES[second]} needed ${Math.max(a.seconds, b.seconds)} s`;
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
  const rows = [["Floors away", o => o.distance], ["Arrives in", o => o.arrival + " s"], ["Delays people waiting", o => o.delay + " s"], ["Adds to rides", o => o.ride + " s"], ["Waits over 20 s", o => o.long + " s"], ["Score, lowest wins", o => o.score.toFixed(1)]];
  for (const [label, value] of rows) {
    const row = add($("options"), "tr");
    add(row, "th", "", label);
    ours.options.forEach((o, i) => add(row, "td", i + 1 === ours.car ? "sent" : "", o ? value(o) : "no"));
  }
}

// What empty cars do at each energy level
const PARKING = ["Empty cars move 3+ floors", "Empty cars move 4+ floors", "Empty cars move 5+ floors", "Empty cars move 7+ floors", "Empty cars stay put"];

// The floors going one way, in that way's colour
function addStops(cell, stops, up, arrow = "") {
  const floors = stops.filter(stop => stop.up === up).map(stop => stop.floor);
  if (floors.length) add(cell, "span", up ? "up" : "down", arrow + floors.join(", "));
}

// Sounds for things that happen by themselves: a full car, the end of a race, the car for the visitor's own call.
let fullCars = new Set(), racing = false, calledAfter = null, rung = new Set();
function listen({buildings, crowd, call}) {
  const now = new Set();
  for (const key in buildings) buildings[key].cars.forEach((car, i) => { if (car.riders.length >= buildings[key].capacity) now.add(key + i); });
  if ([...now].some(car => !fullCars.has(car))) Sounds.full();
  fullCars = now;

  const bothBusy = crowd && buildings.nearest.crowd.left > 0 && buildings.ours.crowd.left > 0;
  if (racing && crowd && !bothBusy) Sounds.finish();
  racing = bothBusy;

  if (calledAfter === null || !call || call.id === calledAfter) return;
  for (const [key, pitch] of [["nearest", 660], ["ours", 880]]) {
    if (call[key].waited === null || rung.has(key)) continue;
    rung.add(key);
    Sounds.ding(pitch);
  }
  if (rung.size === 2) calledAfter = null;
}

let latest, demo = null, touched = false;
function draw(status) {
  const previous = latest && latest.settings;
  latest = status;
  const {settings, buildings, crowd, call, height} = status;
  if (previous && (previous.same_help !== settings.same_help || previous.buttons !== settings.buttons)) Scene.restart();
  Scene.update(buildings, call && call.id, settings.paused ? 0 : settings.speed, height.floors);
  drawSigns(buildings);
  listen(status);
  $("message").textContent = crowd ? crowdMessage(status) : "";
  document.body.classList.remove("starting");
  if (!demo) demo = setTimeout(playDemo, 2500);
  $("metres").textContent = `${height.metres} m tall`;
  $("floors").textContent = height.floors;
  $("lower").disabled = height.floors <= 5;
  $("taller").disabled = height.floors >= 15;
  for (const id of ["from", "to"]) {
    $(id).max = height.floors;
    if (Number($(id).value) > height.floors) $(id).value = id === "to" ? height.floors : 1;
  }
  if (call) drawCall(call);
  buildings.ours.cars.forEach((car, i) => breakers[i].setAttribute("aria-pressed", !car.in_service));

  drawTradeoff(settings);
  if (document.activeElement !== $("energy")) $("energy").value = settings.energy;
  if (document.activeElement !== $("help")) $("help").value = settings.same_help ? "same" : "none";
  if (document.activeElement !== $("buttons")) $("buttons").value = settings.buttons ? "updown" : "floor";
  $("parking").textContent = PARKING[settings.energy];

  $("stops").replaceChildren();
  for (const car of buildings.ours.cars) {
    const row = add($("stops"), "tr");
    add(row, "td", "", car.id);
    const up = add(row, "td"), down = add(row, "td"), next = add(row, "td");
    addStops(up, car.this_round, true);
    addStops(down, car.this_round, false);
    addStops(next, car.next_round, true, "▲ ");
    addStops(next, car.next_round, false, "▼ ");
    for (const cell of [up, down, next]) if (!cell.hasChildNodes()) add(cell, "span", "none", "-");
  }
  $("sofar").replaceChildren();
  for (const key in TITLES) {
    const row = add($("sofar"), "tr"), b = buildings[key];
    add(row, "th", "", TITLES[key]);
    for (const cell of [Number(b.average).toFixed(1) + " s", Number(b.travel).toFixed(1), b.swaps, b.gone]) add(row, "td", "", cell);
  }
  $("pause").textContent = settings.paused ? "Resume" : "Pause";
  if (document.activeElement !== $("traffic")) $("traffic").value = settings.traffic;
  if (document.activeElement !== $("speed")) $("speed").value = settings.speed;
}

// ---------- time against energy: measured by tradeoff.py ----------
let tradeoff = null, drawn = "";
const TRAFFIC_NAMES = {none: "light", light: "light", normal: "normal", peak: "peak", "morning rush": "morning rush"};
const WORDS = {light: "quiet", normal: "normal", peak: "busy", "morning rush": "morning rush"};
function drawTradeoff({traffic, energy, same_help, buttons}) {
  const kind = TRAFFIC_NAMES[traffic], width = $("chart").clientWidth, key = [kind, energy, same_help, buttons, width].join();
  if (!tradeoff || key === drawn) return;
  drawn = key;
  const {levels} = tradeoff[kind], now = levels[energy], nearest = same_help ? tradeoff[kind].nearest_helped[energy] : tradeoff[kind].nearest;
  $("tradetitle").textContent = `Time against energy, ${WORDS[kind]} traffic`;
  $("tradenote").textContent = `This setting: ${now.wait.toFixed(1)} s average wait, ${now.floors.toFixed(1)} floors travelled per person. Nearest car: ${nearest.wait.toFixed(1)} s, ${nearest.floors.toFixed(1)} floors.${buttons ? " Measured with callers who press their floor." : ""}`;
  $("chart").replaceChildren();
  const make = (tag, attributes, text = "") => {
    const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const name in attributes) node.setAttribute(name, attributes[name]);
    node.textContent = text;
    return node;
  };
  const height = 250, svg = make("svg", {viewBox: `0 0 ${width} ${height}`, role: "img", "aria-label": "Average wait against floors travelled for the five energy settings"});
  const left = 54, bottom = height - 48, floors = levels.map(l => l.floors), waits = levels.map(l => l.wait);
  const lowF = Math.floor(Math.min(...floors)), highF = Math.max(lowF + 1, Math.ceil(Math.max(...floors))), topW = Math.ceil(Math.max(...waits) + 0.5);
  const x = f => left + 20 + (f - lowF) / (highF - lowF) * (width - left - 70), y = w => bottom - w / topW * (bottom - 26);
  for (let w = 0; w <= topW; w++) {
    svg.append(make("path", {d: `M${left} ${y(w)}H${width}`, stroke: "#4d3338", "stroke-width": w ? 1 : 2}));
    svg.append(make("text", {x: left - 8, y: y(w) + 6, "text-anchor": "end", class: "quiet"}, w + " s"));
  }
  for (let f = lowF; f <= highF; f++) svg.append(make("text", {x: x(f), y: bottom + 20, "text-anchor": "middle", class: "quiet"}, f));
  svg.append(make("text", {x: width, y: height - 6, "text-anchor": "end", class: "quiet"}, "floors travelled per person"));
  svg.append(make("text", {x: 0, y: 14, class: "quiet"}, "average wait"));
  svg.append(make("path", {d: "M" + levels.map(l => `${x(l.floors)} ${y(l.wait)}`).join("L"), fill: "none", stroke: "#b8a08c", "stroke-width": 2}));
  levels.forEach((l, i) => {
    const on = i === energy, size = on ? 16 : 10;
    const dot = make("rect", {x: x(l.floors) - size / 2, y: y(l.wait) - size / 2, width: size, height: size, fill: on ? "#f0b449" : "#b8a08c", stroke: "#2b1a22", "stroke-width": 2});
    dot.append(make("title", {}, `${l.wait.toFixed(1)} s, ${l.floors.toFixed(1)} floors`));
    svg.append(dot);
    if (on) svg.append(make("text", {x: x(l.floors), y: y(l.wait) - 16, "text-anchor": "middle"}, l.wait.toFixed(1) + " s"));
  });
  $("chart").append(svg);
}
fetch(document.querySelector("link[rel=stylesheet]").href.replace("style.css", "tradeoff.json")).then(r => r.json()).then(data => { tradeoff = data; });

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
    $("message").textContent = latest ? "The server has stopped" : "Python could not start. Check your connection and reload the page";
  }
  asking = false;
}

// ---------- buttons ----------
const saveSettings = paused => send("PUT", "/settings", {traffic: $("traffic").value, speed: Number($("speed").value), energy: Number($("energy").value), same_help: $("help").value === "same", buttons: $("buttons").value === "updown", paused});
const toggleCar = id => {
  const works = latest.buildings.ours.cars[id - 1].in_service;
  Sounds.wake().then(works ? Sounds.broken : Sounds.repaired);
  send("PUT", "/cars/" + id, {in_service: !works});
};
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
  calledAfter = latest.call ? latest.call.id : 0;
  rung = new Set();
  send("POST", "/requests", {from_floor: Number($("from").value), to_floor: Number($("to").value)});
};
$("lower").onclick = () => { Sounds.wake().then(Sounds.smash); send("PUT", "/building", {floors: latest.height.floors - 1}); };
$("taller").onclick = () => { Sounds.wake().then(Sounds.build); send("PUT", "/building", {floors: latest.height.floors + 1}); };
$("from").oninput = $("to").oninput = () => $("to").setCustomValidity("");
$("traffic").onchange = $("speed").onchange = $("energy").onchange = $("help").onchange = $("buttons").onchange = () => saveSettings(latest.settings.paused);
$("sound").onclick = () => { $("sound").textContent = Sounds.toggle() ? "Sound on" : "Sound off"; };
$("pause").onclick = () => saveSettings(!latest.settings.paused);

// A visitor who does nothing still sees a race: 20 people go home by themselves, once.
addEventListener("pointerdown", () => { touched = true; Sounds.wake(); }, {capture: true});
addEventListener("keydown", () => { touched = true; Sounds.wake(); }, {capture: true});
function playDemo() {
  if (!touched && !latest.crowd) send("POST", "/crowds", {kind: "home", size: 20});
}

document.body.classList.add("starting");
refresh();
setInterval(refresh, 250);
