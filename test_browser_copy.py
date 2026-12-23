"""static/engine.js is a JavaScript copy of the scheduler. This checks it gives the same results."""
import json
import random
import shutil
import subprocess
from pathlib import Path

import pytest

from building import Building
from scheduler import nearest_car
from traffic import make_traffic

ENGINE = Path(__file__).parent / "static" / "engine.js"
RUN_IN_NODE = """
const {Building, nearestCar} = require(process.argv[1]);
const {events, simple, floors} = JSON.parse(require("fs").readFileSync(0));
const b = new Building(simple ? {costFunction: nearestCar, swaps: false, parking: false, floors} : {floors});
for (let i = 0; i < events.length || b.isBusy();) {
  while (i < events.length && events[i][0] === b.time) {
    const [, kind, x, y] = events[i++];
    if (kind === "call") b.request(x, y); else if (kind === "break") b.breakCar(x); else b.repairCar(x);
  }
  b.step();
}
console.log(JSON.stringify([b.waitTimes(), b.tripTimes(), b.cars.map(c => c.floorsTravelled), b.swapCount]));
"""


def make_events(kind, seed, floors):
    """Random calls, plus three cars that break down and are repaired later."""
    events = [[t, "call", a, b] for t, a, b in make_traffic(kind, 600, seed) if max(a, b) <= floors]
    rng = random.Random(seed)
    for car in rng.sample(range(1, 7), 3):
        start = rng.randint(50, 300)
        events += [[start, "break", car, 0], [start + rng.randint(30, 200), "repair", car, 0]]
    return sorted(events, key=lambda event: event[0])


def run_in_python(events, simple, floors):
    options = {"cost_function": nearest_car, "swaps": False, "parking": False} if simple else {}
    building = Building(floors, **options)
    i = 0
    while i < len(events) or building.is_busy():
        while i < len(events) and events[i][0] == building.time:
            _, kind, x, y = events[i]
            i += 1
            if kind == "call":
                building.request(x, y)
            elif kind == "break":
                building.break_car(x)
            else:
                building.repair_car(x)
        building.step()
    travelled = [car.floors_travelled for car in building.cars]
    return [building.wait_times(), building.trip_times(), travelled, building.swap_count]


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is not installed")
@pytest.mark.parametrize("simple", [True, False])
@pytest.mark.parametrize("kind", ["light", "normal", "peak", "morning rush"])
def test_both_copies_give_the_same_result(kind, simple):
    for seed, floors in [(0, 15), (1, 15), (2, 15), (3, 8), (4, 8)]:
        events = make_events(kind, seed, floors)
        reply = subprocess.run(
            ["node", "-e", RUN_IN_NODE, str(ENGINE)],
            input=json.dumps({"events": events, "simple": simple, "floors": floors}),
            capture_output=True, text=True, check=True,
        )
        assert json.loads(reply.stdout) == run_in_python(events, simple, floors)


def test_demo_is_up_to_date():
    """docs/ is a built copy. If this fails, run: python build_demo.py"""
    root = Path(__file__).parent
    for name in ["elevator.py", "scheduler.py", "building.py", "traffic.py", "main.py"]:
        assert (root / "docs" / "python" / name).read_text() == (root / name).read_text()
    for name in ["engine.js", "scene.js", "app.js", "style.css", "worker.js", "api_browser.js"]:
        assert (root / "docs" / name).read_text() == (root / "static" / name).read_text()
