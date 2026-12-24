"""REST API and live page. Start with: python run.py"""
import asyncio
import random
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from building import ENERGY_LEVELS, Building
from elevator import CAPACITY, UP
from scheduler import nearest_car
from traffic import TRAFFIC, random_trip

STATIC = Path(__file__).parent / "static"
CROWD_LIMIT = 100
LOWEST, TALLEST = 5, 15   # floors a building can have
WARM_UP = 300        # seconds simulated before a visitor sees the page
MAX_VISITORS = 40    # the visitor who has been away longest is dropped first
AWAY_AFTER = 60      # stop the clock for visitors who have not asked for this many seconds


class FloorRequest(BaseModel):
    from_floor: int
    to_floor: int


class Crowd(BaseModel):
    kind: Literal["home", "lobby"]
    size: int = Field(20, ge=1, le=CROWD_LIMIT)  # outside this range the API replies 422


class Settings(BaseModel):
    traffic: Literal["none", "light", "normal", "peak", "morning rush"]
    speed: Literal[1, 2, 4]
    paused: bool
    energy: int = Field(0, ge=0, lt=len(ENERGY_LEVELS))  # 0 saves time, the highest saves energy
    same_help: bool = True  # the nearest-car tower also parks empty cars and moves callers
    buttons: bool = False   # callers press up or down, so their floor is unknown until they get in


class Height(BaseModel):
    floors: int = Field(ge=LOWEST, le=TALLEST)


class CarService(BaseModel):
    in_service: bool


class Simulation:
    """One visitor's own pair of buildings. Both always get exactly the same calls."""

    def __init__(self, floors=TALLEST, settings=None):
        self.floors = floors
        self.buildings = {
            "nearest": Building(floors, cost_function=nearest_car, swaps=False, park_beyond=None),
            "ours": Building(floors),
        }
        self.change_settings(settings or Settings(traffic="peak", speed=1, paused=False))
        self.followed = None  # the call explained on the page
        self.crowd = None     # the latest group of people sent together
        self.last_seen = time.monotonic()
        for _ in range(WARM_UP):
            self.tick()
        self.follow_random_call()

    def change_settings(self, settings):
        self.settings = settings
        nearest, ours = self.buildings["nearest"], self.buildings["ours"]
        ours.park_beyond = ENERGY_LEVELS[settings.energy]
        nearest.park_beyond = ours.park_beyond if settings.same_help else None
        nearest.swaps = settings.same_help
        nearest.buttons = ours.buttons = settings.buttons

    def change_height(self, floors):
        self.floors = floors
        for building in self.buildings.values():
            building.change_height(floors)
        if max(self.followed["from_floor"], self.followed["to_floor"]) > floors:
            self.follow_random_call()  # the call on the page used a floor that is gone
        return {"floors": floors, "metres": self.buildings["ours"].height()}

    def tick(self):
        """One simulated second."""
        if random.random() < TRAFFIC[self.settings.traffic]:
            self.add_call(*random_trip(self.settings.traffic, floors=self.floors))
        for building in self.buildings.values():
            building.step()

    def add_call(self, from_floor, to_floor):
        """Send one call to both buildings and report what each one decided."""
        result = {"from_floor": from_floor, "to_floor": to_floor}
        for name, building in self.buildings.items():
            passenger, offers = building.request(from_floor, to_floor)
            result["id"] = passenger.id  # the same number in both buildings
            result[name] = {"car": passenger.car_id, "estimate": passenger.estimate}
            # what each car would have cost. None means it could not take the call
            result[name]["options"] = [
                offer and {
                    "arrival": offer["arrival"],
                    "distance": offer["distance"],
                    "delay": offer["added_wait"] - offer["arrival"],
                    "ride": offer["added_ride"],
                    "long": offer["added_long"],
                    "score": round(building.cost_function(offer), 1),
                }
                for offer in offers
            ]
        return result

    def follow_random_call(self):
        self.followed = self.add_call(*random_trip("peak", floors=self.floors))

    def add_crowd(self, kind, size):
        first_id = len(self.buildings["ours"].passengers) + 1
        for _ in range(size):
            floor = random.randint(2, self.floors)
            if kind == "home":
                self.add_call(floor, 1)
            else:
                self.add_call(1, floor)
        self.crowd = {"kind": kind, "size": size, "first_id": first_id}
        return self.crowd

    def status(self):
        call = None
        if self.followed:
            call = dict(self.followed)
            for name, building in self.buildings.items():
                passenger = building.passengers[call["id"] - 1]
                picked_up = passenger.pickup_time is not None
                call[name] = {
                    **self.followed[name],
                    "now": passenger.car_id,  # differs from "car" if the caller was moved
                    "waited": waited(building, passenger) if picked_up else None,
                }
        return {
            "settings": self.settings.model_dump(),
            "height": {"floors": self.floors, "metres": self.buildings["ours"].height()},
            "crowd": self.crowd,
            "call": call,
            "buildings": {name: self.building_info(b) for name, b in self.buildings.items()},
        }

    def building_info(self, building):
        waits = building.wait_times()
        waiting = list(building.unassigned)
        cars = []
        for car in building.cars:
            waiting += car.waiting
            this_round, next_round = car.rounds()
            cars.append({
                "id": car.id,
                "floor": car.floor,
                "moving": car.moving,
                "doors_open": car.door_timer > 0,
                "in_service": car.in_service,
                "riders": [p.id for p in car.riding],
                # its stops in the order they will be served
                "this_round": [{"floor": floor, "up": direction == UP} for floor, direction in this_round],
                "next_round": [{"floor": floor, "up": direction == UP} for floor, direction in next_round],
            })
        waiting.sort(key=lambda p: p.id)
        return {
            "cars": cars,
            "waiting": [{"id": p.id, "floor": p.from_floor, "waited": waited(building, p)} for p in waiting],
            "average": round(sum(waits) / len(waits), 1) if waits else 0,
            "travel": round(building.floors_per_person(), 1),
            "capacity": CAPACITY,
            "fullest": building.fullest,
            "swaps": building.swap_count,
            "no_place": len(building.unassigned),
            "inside": building.people_inside(),
            "gone": building.people_gone(),
            "crowd": self.crowd_progress(building) if self.crowd else None,
        }

    def crowd_progress(self, building):
        """How many of the crowd have not arrived yet, and how long the last one took."""
        first = self.crowd["first_id"] - 1
        people = building.passengers[first:first + self.crowd["size"]]
        return {
            "left": sum(p.dropoff_time is None for p in people),
            "seconds": max((building.time if p.dropoff_time is None else p.dropoff_time) - p.request_time
                           for p in people),
        }


def waited(building, passenger):
    end = building.time if passenger.pickup_time is None else passenger.pickup_time
    return end - passenger.request_time


# ---------- one simulation per visitor ----------

simulations = {}


def simulation_for(visitor):
    """The page sends a random X-Visitor id, so nobody can pause anybody else's building."""
    if visitor not in simulations:
        if len(simulations) >= MAX_VISITORS:
            del simulations[min(simulations, key=lambda v: simulations[v].last_seen)]
        simulations[visitor] = Simulation()
    simulations[visitor].last_seen = time.monotonic()
    return simulations[visitor]


async def run_clock():
    """Four beats a second. A simulation at speed 1 moves on every fourth beat."""
    beat = 0
    while True:
        await asyncio.sleep(0.25)
        beat += 1
        for simulation in list(simulations.values()):
            is_here = time.monotonic() - simulation.last_seen < AWAY_AFTER
            is_its_beat = beat % (4 // simulation.settings.speed) == 0
            if is_here and is_its_beat and not simulation.settings.paused:
                simulation.tick()


@asynccontextmanager
async def lifespan(app):
    clock = asyncio.create_task(run_clock())
    yield
    clock.cancel()


app = FastAPI(title="Elevator Scheduling System", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC), name="static")
Visitor = Header("shared", alias="X-Visitor", max_length=40)


@app.get("/", include_in_schema=False)
async def page():
    return FileResponse(STATIC / "index.html")


@app.post("/requests", status_code=201)
async def create_request(body: FloorRequest, visitor: str = Visitor):
    """Call an elevator in both buildings."""
    simulation = simulation_for(visitor)
    try:
        simulation.followed = simulation.add_call(body.from_floor, body.to_floor)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    return simulation.followed


@app.post("/crowds", status_code=201)
async def create_crowd(body: Crowd, visitor: str = Visitor):
    """A crowd calls at the same moment: all going home, or all arriving."""
    return simulation_for(visitor).add_crowd(body.kind, body.size)


@app.put("/cars/{car_id}")
async def change_car(car_id: int, body: CarService, visitor: str = Visitor):
    """Break a car, or put it back in service. It happens in both buildings."""
    simulation = simulation_for(visitor)
    if car_id < 1 or car_id > len(simulation.buildings["ours"].cars):
        raise HTTPException(status_code=404, detail="There is no such car")
    for building in simulation.buildings.values():
        if body.in_service:
            building.repair_car(car_id)
        else:
            building.break_car(car_id)
    return {"car": car_id, "in_service": body.in_service}


@app.put("/building")
async def change_height(body: Height, visitor: str = Visitor):
    """Take floors off the top of both buildings, or add them, while everything keeps running."""
    return simulation_for(visitor).change_height(body.floors)


@app.put("/settings")
async def change_settings(body: Settings, visitor: str = Visitor):
    """Change traffic, speed, pause or the energy level. Changing the help or the buttons starts both towers again."""
    simulation = simulation_for(visitor)
    old = simulation.settings
    if (body.same_help, body.buttons) == (old.same_help, old.buttons):
        simulation.change_settings(body)
    else:
        simulations[visitor] = Simulation(simulation.floors, body)
    return body


@app.get("/status")
async def status(visitor: str = Visitor):
    """Everything the page shows."""
    return simulation_for(visitor).status()
