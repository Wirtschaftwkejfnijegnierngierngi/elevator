// Draws the two towers. Everything is painted in big "art pixels" on a small canvas,
// which the browser then enlarges without smoothing.

const Scene = (() => {
  const FLOOR = 15, LOBBY = 24, SHAFT = 14, WALL = 3, TALLEST = 15, CARS = 6;
  const ROOF = 8, STREET = 10;
  const PATIENCE = 15;  // seconds before somebody gets annoyed

  const SKY = ["#1a1020", "#22132a", "#301932", "#452138", "#60303d", "#7d413f", "#9a5842"];
  const WALLS = ["#4a4038", "#3f4440", "#50403a", "#444049", "#4b4632"];
  const SKIN = ["#f0c39a", "#d99f73", "#b97a50", "#8d5836", "#5f3a26"];
  const HAIR = ["#2a1a17", "#5b3320", "#a8662c", "#d9b25c", "#8d8a86"];
  const SHIRT = ["#4f9d8f", "#c9c2ae", "#7f8fd0", "#d58a3f", "#8c5f9c", "#6fa355", "#c76f8b", "#4c7fa6"];
  const TROUSERS = ["#2b2a38", "#4a3a2c", "#3a4658", "#5a4a55"];
  const RED = "#ff4b38";
  const GLYPHS = {
    0: [7, 5, 5, 5, 7], 1: [2, 6, 2, 2, 7], 2: [7, 1, 7, 4, 7], 3: [7, 1, 7, 1, 7], 4: [5, 5, 7, 1, 1], 5: [7, 4, 7, 1, 7],
    6: [7, 4, 7, 5, 7], 7: [7, 1, 1, 1, 1], 8: [7, 5, 7, 5, 7], 9: [7, 5, 7, 1, 7], F: [7, 4, 6, 4, 4], U: [5, 5, 5, 5, 7], L: [4, 4, 4, 4, 7],
  };

  const canvas = document.getElementById("canvas"), view = canvas.getContext("2d");
  const backdrop = document.createElement("canvas");
  const towers = {};
  let floors = TALLEST;  // a lower building leaves more sky above it
  let paint = view, scale = 2, width = 0, height = 0, room = 70, sky = 30, speed = 1, onCar = () => {};

  const box = (x, y, w, h, colour) => { paint.fillStyle = colour; paint.fillRect(Math.round(x), Math.round(y), w, h); };
  const pick = (list, n) => list[Math.abs(n) % list.length];
  const noise = n => { const x = Math.sin(n * 127.1 + 11.7) * 43758.5453; return x - Math.floor(x); };  // same "random" every time
  function write(text, x, y, colour) {
    for (const letter of String(text)) {
      GLYPHS[letter].forEach((bits, row) => { for (let i = 0; i < 3; i++) if (bits & (4 >> i)) box(x + i, y + row, 1, 1, colour); });
      x += 4;
    }
  }
  // y of the ground people stand on. Works between floors too, for moving cars.
  const ground = floor => sky + ROOF + (floor >= 2 ? (16 - floor) * FLOOR : 14 * FLOOR + (2 - floor) * LOBBY) - 1;

  const towerTop = () => ground(floors) - (FLOOR - 1);

  // ---------- things that never move ----------
  function drawBackdrop() {
    paint = backdrop.getContext("2d");
    const bottom = height - STREET, band = Math.ceil(bottom / SKY.length);
    SKY.forEach((colour, i) => {
      box(0, i * band, width, band, colour);
      if (i) for (let x = 0; x < width; x++) { if (x % 2) box(x, i * band, 1, 1, SKY[i - 1]); if (x % 4 === 0) box(x, i * band + 2, 1, 1, SKY[i - 1]); }
    });
    for (let i = 0; i < width / 9; i++) box(noise(i) * width, noise(i + 500) * bottom * 0.4, 1, 1, i % 3 ? "#8b6a72" : "#f3e3c8");
    for (let x = -4, i = 0; x < width; i++) {  // the city behind
      const w = 14 + noise(i + 40) * 22 | 0, h = 40 + noise(i + 80) * 95 | 0;
      box(x, bottom - h, w, h, i % 2 ? "#2a1830" : "#24142b");
      for (let wy = bottom - h + 4; wy < bottom - 6; wy += 6) for (let wx = x + 3; wx < x + w - 3; wx += 5) if (noise(wx * 3 + wy * 7) > 0.72) box(wx, wy, 2, 3, "#b5733c");
      x += w + 1;
    }
    box(0, bottom, width, STREET, "#1c1418");
    box(0, bottom, width, 2, "#57433f");
    for (let x = 6; x < width; x += 18) box(x, bottom + 6, 8, 1, "#8a6b4a");
    for (const key in towers) drawTower(towers[key].x);
    paint = view;
  }
  function drawTower(x) {
    const top = towerTop(), HEIGHT = ground(1) + 1 - top, inside = room + CARS * SHAFT, w = inside + 2 * WALL;
    box(x - 2, top - 3, w + 4, 3, "#8f4e42"); box(x - 2, top - 3, w + 4, 1, "#b87058");
    box(x + 8, top - 8, 12, 5, "#4a2e30"); box(x + 10, top - 10, 8, 2, "#6b4540");           // water tank
    box(x + w - 14, top - 9, 1, 6, "#8a6b5e"); box(x + w - 17, top - 8, 7, 1, "#8a6b5e");    // aerial
    box(x, top, w, HEIGHT, "#6e3a35");
    for (let y = top; y < top + HEIGHT; y += 3) for (const side of [x, x + w - WALL]) box(side + (y / 3 % 2 | 0), y, 2, 1, "#8f4e42");
    for (let f = 1; f <= floors; f++) {
      const base = ground(f), h = (f === 1 ? LOBBY : FLOOR) - 1, left = x + WALL;
      box(left, base - h + 1, room, h, f === 1 ? "#5a4636" : pick(WALLS, f * 3));
      box(left, base - h + 1, room, 1, "#00000033");
      box(left, base + 1, room, 1, "#1c1214");
      if (f === 1) drawLobby(left, base); else drawRoom(left, base, f);
      paint.globalAlpha = 0.45;  // push the furniture back, so people stand out
      box(left, base - h + 2, room, h - 1, f === 1 ? "#4a3a2e" : "#2e2626");
      paint.globalAlpha = 1;
      write(f, left + 2, base - (f === 1 ? 20 : 11), "#c9ad88");
    }
    for (let i = 0; i < CARS; i++) {
      const sx = x + WALL + room + i * SHAFT;
      box(sx, top, SHAFT, HEIGHT, "#130d14"); box(sx, top, 1, HEIGHT, "#4a3038");
      for (let f = 2; f <= floors; f++) { box(sx, ground(f) + 1, SHAFT, 1, "#6b4e48"); box(sx, ground(f) + 2, SHAFT, 1, "#33232a"); }  // landings to walk on
    }
  }
  function drawRoom(x, base, f) {
    for (let slot = 0, px = 14; px < room - 16; slot++, px += 19) {
      const what = Math.floor(noise(f * 13 + slot * 5) * 7), at = x + px;
      if (what === 0 || what === 6) { box(at, base - 11, 9, 7, "#2b1a2d"); box(at + 1, base - 10, 7, 5, "#5a2f40"); box(at + 4, base - 10, 1, 5, "#2b1a2d"); }  // window
      if (what === 1) { box(at + 2, base - 1, 4, 2, "#8c4a35"); box(at + 1, base - 6, 6, 4, "#4f7a48"); box(at + 3, base - 8, 2, 2, "#6b9a58"); }            // plant
      if (what === 2) { box(at + 3, base - 7, 1, 8, "#2a1c1c"); box(at + 1, base - 9, 5, 2, "#f0b449"); box(at, base - 7, 7, 1, "#8a6a3c"); }                // lamp
      if (what === 3) { box(at, base - 4, 11, 1, "#8a5a38"); box(at + 1, base - 3, 1, 4, "#5f3b26"); box(at + 9, base - 3, 1, 4, "#5f3b26"); box(at + 4, base - 7, 4, 3, "#6f9aa0"); }  // desk
      if (what === 4) { box(at, base - 10, 9, 11, "#5f3b26"); for (let i = 0; i < 6; i++) box(at + 1 + (i % 3) * 3 - (i % 3 > 1 ? 1 : 0), base - 9 + (i > 2 ? 5 : 0), 2, 4, pick(SHIRT, f + i)); }  // books
      if (what === 5) { box(at, base - 5, 12, 3, "#7d4a5c"); box(at - 1, base - 3, 14, 3, "#955a6e"); box(at, base, 1, 1, "#2a1c1c"); box(at + 11, base, 1, 1, "#2a1c1c"); }  // sofa
    }
  }
  function drawLobby(x, base) {
    box(x, base - 1, room, 2, "#7a5c40");
    box(x + 1, base - 13, 2, 14, "#2b1a2d");                                                  // street door
    box(x + 12, base - 7, 16, 8, "#6b4030"); box(x + 11, base - 8, 18, 1, "#b87c4c");         // reception desk
    box(x + 18, base - 12, 3, 4, SKIN[1]); box(x + 18, base - 13, 3, 1, HAIR[0]);
    for (let lx = 20; lx < room - 6; lx += 24) { box(x + lx, base - 22, 1, 4, "#2a1c1c"); box(x + lx - 2, base - 18, 5, 2, "#f0b449"); }
    if (room > 90) { box(x + room - 14, base - 1, 5, 2, "#8c4a35"); box(x + room - 15, base - 10, 7, 9, "#4f7a48"); box(x + room - 13, base - 12, 3, 3, "#6b9a58"); }
  }

  // ---------- people ----------
  function drawPerson(p, x, base, now) {
    const walking = p.x !== p.target, annoyed = p.waited >= PATIENCE && p.state === "queue";
    const step = walking && Math.floor(now / 110 + p.id) % 2, hop = annoyed && !walking && Math.floor(now / 160 + p.id) % 6 === 0 ? 1 : 0;
    const y = base - 9 - hop, faceLeft = p.target < p.x;
    box(x, y, 4, 1, pick(HAIR, p.id * 7)); box(faceLeft ? x + 3 : x, y + 1, 1, 1, pick(HAIR, p.id * 7));
    box(faceLeft ? x : x + 1, y + 1, 3, 2, annoyed ? "#e0604a" : pick(SKIN, p.id * 3));
    box(faceLeft ? x : x + 3, y + 1, 1, 1, "#1c1214");
    box(x, y + 3, 4, 4, pick(SHIRT, p.id * 5));
    const legs = pick(TROUSERS, p.id * 11);
    box(x, y + 7, 4, 1, legs);
    box(x + (step ? 1 : 0), y + 8, 1, 2 + hop, legs); box(x + (step ? 2 : 3), y + 8, 1, 2 + hop, legs);
    if (annoyed) { box(x + 1, y - 5, 2, 3, RED); box(x + 1, y - 1, 2, 1, RED); }
  }
  function movePeople(tower, seconds) {
    for (const [id, p] of tower.people) {
      const reach = seconds * (p.floor === 1 ? 34 + room / 3 : 34) * speed;  // nobody dawdles in the lobby
      p.x = Math.abs(p.target - p.x) <= reach ? p.target : p.x + Math.sign(p.target - p.x) * reach;
      if (p.x === p.target && p.state !== "queue") tower.people.delete(id);  // got in, or went home
    }
  }
  function updatePeople(tower, info, first) {
    const waiting = new Set(), nowRiding = new Map();
    info.cars.forEach((car, i) => car.riders.forEach(id => nowRiding.set(id, i)));
    for (let f = 1; f <= floors; f++) {
      const queue = info.waiting.filter(p => p.floor === f), gap = Math.min(6, (room - 23) / queue.length);
      queue.forEach((p, i) => {
        waiting.add(p.id);
        const target = Math.round(room - 11 - i * gap);
        let person = tower.people.get(p.id);
        if (!person || person.state !== "queue") {
          const cameFrom = tower.riding.has(p.id) ? room + tower.riding.get(p.id) * SHAFT + 5 : first ? target : f === 1 ? 2 : Math.max(4, target - 50);  // the lobby fills from the street
          person = {id: p.id, x: cameFrom, state: "queue"};
          tower.people.set(p.id, person);
        }
        Object.assign(person, {floor: f, target, waited: p.waited});
      });
    }
    for (const [id, p] of tower.people) {
      if (p.state !== "queue" || waiting.has(id)) continue;
      if (nowRiding.has(id)) Object.assign(p, {state: "boarding", target: room + nowRiding.get(id) * SHAFT + 5});
      else tower.people.delete(id);
    }
    for (const [id, i] of tower.riding) {  // was in a car, now is not: walks off home
      if (!nowRiding.has(id) && !waiting.has(id)) tower.people.set(id, {id, x: room + i * SHAFT + 5, target: info.cars[i].floor === 1 ? -2 : Math.max(2, room - 60), floor: info.cars[i].floor, state: "leaving", waited: 0});
    }
    tower.riding = nowRiding;
  }

  // ---------- cars ----------
  function drawCar(tower, car, i, now, yours) {
    const x = tower.x + WALL + room + i * SHAFT + 1, base = ground(car.at), top = base - 12, w = SHAFT - 2;
    box(x + 5, towerTop(), 1, Math.max(0, top - towerTop()), "#6b5a5e");
    box(x, top, w, 13, car.in_service ? "#b98b3c" : "#4a4046");
    box(x + 1, top + 1, w - 2, 11, car.in_service ? "#ffe2a0" : "#1c1418");
    car.riders.forEach((id, k) => {  // eight places: four in front, four behind
      const px = x + 1 + (k % 4) * 2.5, py = k < 4 ? base - 6 : base - 10;
      box(px, py, 2, 1, pick(HAIR, id * 7)); box(px, py + 1, 2, 1, pick(SKIN, id * 3)); box(px, py + 2, 2, k < 4 ? 4 : 2, pick(SHIRT, id * 5));
    });
    const shut = Math.round((1 - car.door) * 3);
    if (car.in_service && shut) { box(x + 1, top + 1, shut, 11, "#9c8f86"); box(x + w - 1 - shut, top + 1, shut, 11, "#9c8f86"); }
    if (!car.in_service) {
      for (let k = 0; k < 8; k++) { box(x + 2 + k, top + 2 + k, 1, 1, "#8a6b5e"); box(x + 9 - k, top + 2 + k, 1, 1, "#8a6b5e"); }
      if (Math.floor(now / 400) % 2) box(x + 4, top - 2, 4, 2, RED);
    }
    if (car.riders.length === 8) write("FULL", x - 1, car.at > floors - 0.5 ? base + 3 : top - 6, "#f3e3c8");
    if (yours && car.riders.includes(yours)) marker(x + 5, top - 3);
  }
  const marker = (x, y) => { box(x - 1, y - 2, 5, 1, "#fff"); box(x, y - 1, 3, 1, "#fff"); box(x + 1, y, 1, 1, "#fff"); };

  // Three lights beside the shafts on every floor: a car is due going up, going down, or on its next round.
  // The third light has two halves, green and red, for the way that car will be going
  function drawLights(tower) {
    const x = tower.x + WALL + room - 5;
    const due = (round, up) => new Set(tower.cars.flatMap(car => car[round].filter(stop => stop.up === up).map(stop => stop.floor)));
    const up = due("this_round", true), down = due("this_round", false), nextUp = due("next_round", true), nextDown = due("next_round", false);
    for (let f = 1; f <= floors; f++) {
      const y = ground(f) - 12;
      box(x, y, 5, 12, "#130d14");
      const green = up.has(f) ? "#7ddb7a" : "#2b4530", red = down.has(f) ? "#ff5a48" : "#552a28";
      box(x + 2, y + 1, 1, 1, green); box(x + 1, y + 2, 3, 2, green);
      box(x + 1, y + 5, 3, 2, red); box(x + 2, y + 7, 1, 1, red);
      box(x + 1, y + 9, 3, 2, "#4a4143");
      if (nextUp.has(f)) box(x + 1, y + 9, nextDown.has(f) ? 1 : 3, 2, "#7ddb7a");
      if (nextDown.has(f)) box(x + (nextUp.has(f) ? 3 : 1), y + 9, nextUp.has(f) ? 1 : 3, 2, "#ff5a48");
    }
  }

  // The street door swings open when somebody is at it
  function drawDoor(tower) {
    const open = [...tower.people.values()].some(p => p.floor === 1 && p.x < 9 && p.x !== p.target);
    const x = tower.x + WALL + 1, base = ground(1);
    box(x, base - 13, open ? 4 : 2, 14, open ? "#ffe2a0" : "#8a5a38");
    if (open) box(x + 3, base - 13, 1, 14, "#8a5a38");
  }

  // ---------- floors that were just taken away ----------
  let rubble = [];
  function knockDown(floor) {
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    for (const key in towers) {
      for (let i = 0; i < 46; i++) {
        rubble.push({x: towers[key].x + Math.random() * (room + CARS * SHAFT + 2 * WALL), y: ground(floor) - Math.random() * FLOOR, size: 1 + Math.floor(Math.random() * 3),
          sideways: (Math.random() - 0.5) * 46, down: -Math.random() * 34, left: 0.5 + Math.random() * 0.6, colour: pick(["#6e3a35", "#8f4e42", "#b87058", "#50403a", "#ffe2a0"], i)});
      }
    }
  }
  function drawRubble(seconds) {
    rubble = rubble.filter(piece => (piece.left -= seconds) > 0);
    for (const piece of rubble) {
      piece.down += 190 * seconds;
      piece.x += piece.sideways * seconds;
      piece.y += piece.down * seconds;
      box(piece.x, piece.y, piece.size, piece.size, piece.colour);
    }
  }
  function changeHeight(newFloors) {
    const old = floors;
    floors = newFloors;
    drawBackdrop();
    for (let f = floors + 1; f <= old; f++) knockDown(f);
    for (const key in towers) {
      const tower = towers[key];
      if (tower.cars) for (const car of tower.cars) car.at = Math.min(car.at, floors);
      for (const [id, p] of tower.people) if (p.floor > floors && p.state !== "queue") tower.people.delete(id);
    }
  }

  // ---------- the loop ----------
  let last = 0;
  function frame(now) {
    const seconds = Math.min(0.1, (now - last) / 1000);
    last = now;
    view.drawImage(backdrop, 0, 0);
    for (const key in towers) {
      const tower = towers[key];
      if (!tower.cars) continue;
      tower.cars.forEach((car, i) => {
        const gap = car.floor - car.at, reach = seconds * 1.15 * speed;
        car.at = Math.abs(gap) <= reach || Math.abs(gap) > 4 ? car.floor : car.at + Math.sign(gap) * reach;
        const door = car.doors_open && car.at === car.floor ? 1 : 0;
        car.door += Math.max(-seconds * 4 * speed, Math.min(seconds * 4 * speed, door - car.door));
        drawCar(tower, car, i, now, tower.yours);
      });
      movePeople(tower, seconds);
      drawDoor(tower);
      drawLights(tower);
      for (const p of tower.people.values()) {
        const x = tower.x + WALL + Math.round(p.x);
        drawPerson(p, x, ground(p.floor), now);
        if (p.id === tower.yours && p.state === "queue") marker(x, ground(p.floor) - 12);
      }
    }
    drawRubble(seconds);
    requestAnimationFrame(frame);
  }

  function resize() {
    const dots = window.devicePixelRatio || 1, wide = canvas.parentElement.clientWidth;
    const tall = Math.max(590, innerHeight - 176);  // never so small that people turn into dots
    scale = Math.max(1, Math.floor(Math.min(wide * dots / 348, tall * dots / 282)));
    width = Math.ceil(wide * dots / scale);
    room = Math.max(66, Math.min(190, Math.floor((width - 30) / 2) - CARS * SHAFT - 2 * WALL));
    sky = Math.ceil((innerWidth <= 560 ? 92 : 56) * dots / scale);
    height = sky + ROOF + (TALLEST - 1) * FLOOR + LOBBY + STREET;
    for (const c of [canvas, backdrop]) { c.width = width; c.height = height; }
    canvas.style.width = width * scale / dots + "px";
    canvas.style.height = height * scale / dots + "px";
    const w = room + CARS * SHAFT + 2 * WALL, space = Math.floor((width - 2 * w) / 3);
    ["nearest", "ours"].forEach((key, i) => {
      towers[key] = towers[key] || {people: new Map(), riding: new Map(), cars: null};
      towers[key].x = space + i * (w + space);
      towers[key].people.clear();
      towers[key].redrawn = true;
      const sign = document.getElementById("sign-" + key);
      sign.style.left = towers[key].x * scale / dots + "px";
      sign.style.width = w * scale / dots + "px";
    });
    drawBackdrop();
  }

  function carAt(event) {
    const dots = window.devicePixelRatio || 1, at = event.offsetX * dots / scale;
    for (const key in towers) {
      const i = Math.floor((at - towers[key].x - WALL - room) / SHAFT);
      if (i >= 0 && i < CARS && event.offsetY * dots / scale > sky) return i + 1;
    }
    return null;
  }
  canvas.onclick = event => { const car = carAt(event); if (car) onCar(car); };
  canvas.onmousemove = event => { canvas.style.cursor = carAt(event) ? "pointer" : ""; };
  addEventListener("resize", resize);
  resize();
  requestAnimationFrame(frame);

  return {
    onCarClick(action) { onCar = action; },
    restart() {
      for (const key in towers) {
        towers[key].cars = null;
        towers[key].riding.clear();
        towers[key].people.clear();
      }
    },
    update(buildings, yours, newSpeed, newFloors) {
      speed = newSpeed;
      if (newFloors !== floors) changeHeight(newFloors);
      for (const key in towers) {
        const tower = towers[key], first = !tower.cars || tower.redrawn;
        tower.redrawn = false;
        tower.cars = buildings[key].cars.map((car, i) => ({...car, at: first ? car.floor : tower.cars[i].at, door: first ? 0 : tower.cars[i].door}));
        tower.yours = yours;
        updatePeople(tower, buildings[key], first);
      }
    },
  };
})();
