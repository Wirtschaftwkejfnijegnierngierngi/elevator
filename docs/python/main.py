"""REST API and live page. Start with: python run.py"""
import asyncio
import random
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from building import Building
from elevator import CAPACITY
from scheduler import nearest_car
from traffic import TRAFFIC, random_trip

STATIC = Path(__file__).parent / "static"
CROWD_LIMIT = 100

# Two buildings that always get exactly the same calls
buildings = {"nearest": Building(cost_function=nearest_car), "ours": Building()}
settings = {"traffic": "peak", "speed": 1, "paused": False}
followed = None  # the call explained on the page
crowd = None     # the latest group of people sent together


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


def add_call(from_floor, to_floor):
    """Send one call to both buildings and report what each one decided."""
    result = {"from_floor": from_floor, "to_floor": to_floor}
    for name, building in buildings.items():
        passenger, offers = building.request(from_floor, to_floor)
        result["id"] = passenger.id  # the same number in both buildings
        result[name] = {"car": passenger.car_id, "estimate": passenger.estimate}
        # what each car would have cost. None means it had no free place
        result[name]["options"] = [
            offer and {"arrival": offer["arrival"], "delay": offer["added_wait"] - offer["arrival"]}
            for offer in offers
        ]
    return result


def tick():
    """One simulated second."""
    if random.random() < TRAFFIC[settings["traffic"]]:
        add_call(*random_trip(settings["traffic"]))
    for building in buildings.values():
        building.step()


def warm_up():
    """Start with ten busy minutes, and find a call where the two buildings disagreed."""
    global followed
    for _ in range(600):
        if random.random() < TRAFFIC["peak"]:
            call = add_call(*random_trip("peak"))
            slow, quick = call["nearest"]["estimate"], call["ours"]["estimate"]
            if slow and quick and slow > quick + 5:
                followed = call
        for building in buildings.values():
            building.step()


async def run_clock():
    while True:
        await asyncio.sleep(1 / settings["speed"])
        if not settings["paused"]:
            tick()


@asynccontextmanager
async def lifespan(app):
    warm_up()
    clock = asyncio.create_task(run_clock())
    yield
    clock.cancel()


app = FastAPI(title="Elevator Scheduling System", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.get("/", include_in_schema=False)
async def page():
    return FileResponse(STATIC / "index.html")


@app.post("/requests", status_code=201)
async def create_request(body: FloorRequest):
    """Call an elevator in both buildings."""
    global followed
    try:
        followed = add_call(body.from_floor, body.to_floor)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    return followed


@app.post("/crowds", status_code=201)
async def create_crowd(body: Crowd):
    """A crowd calls at the same moment: all going home, or all arriving."""
    global crowd
    first_id = len(buildings["ours"].passengers) + 1
    for _ in range(body.size):
        floor = random.randint(2, 15)
        if body.kind == "home":
            add_call(floor, 1)
        else:
            add_call(1, floor)
    crowd = {"kind": body.kind, "size": body.size, "first_id": first_id}
    return crowd


@app.put("/settings")
async def change_settings(body: Settings):
    """Change traffic, speed or pause."""
    settings.update(body.model_dump())
    return settings


def waited(building, passenger):
    end = building.time if passenger.pickup_time is None else passenger.pickup_time
    return end - passenger.request_time


def crowd_progress(building):
    """How many of the crowd are in a car, and how long the last one waited."""
    first = crowd["first_id"] - 1
    people = building.passengers[first:first + crowd["size"]]
    return {
        "picked_up": sum(p.pickup_time is not None for p in people),
        "slowest": max(waited(building, p) for p in people),
    }


def building_info(building):
    waits = building.wait_times()
    waiting = list(building.unassigned)
    cars = []
    for car in building.cars:
        waiting += car.waiting
        cars.append({
            "id": car.id,
            "floor": car.floor,
            "moving": car.moving if car.door_timer == 0 else 0,
            "doors_open": car.door_timer > 0,
            "riders": [p.id for p in car.riding],
            # the two priority queues, in the order they will be served
            "up_queue": sorted(car.up_stops),
            "down_queue": sorted([-stop for stop in car.down_stops], reverse=True),
            "later": sorted(car.later),
        })
    waiting.sort(key=lambda p: p.id)
    return {
        "cars": cars,
        "waiting": [{"id": p.id, "floor": p.from_floor, "waited": waited(building, p)} for p in waiting],
        "average": round(sum(waits) / len(waits), 1) if waits else 0,
        "longest": max(waits) if waits else 0,
        "capacity": CAPACITY,
        "fullest": building.fullest,
        "no_place": len(building.unassigned),
        "crowd": crowd_progress(building) if crowd else None,
    }


@app.get("/status")
async def status():
    """Everything the page shows."""
    call = None
    if followed:
        call = dict(followed)
        for name, building in buildings.items():
            passenger = building.passengers[followed["id"] - 1]
            picked_up = passenger.pickup_time is not None
            call[name] = {**followed[name], "waited": waited(building, passenger) if picked_up else None}
    return {
        "settings": settings,
        "crowd": crowd,
        "call": call,
        "buildings": {name: building_info(building) for name, building in buildings.items()},
    }
