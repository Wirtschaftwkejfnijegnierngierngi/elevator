"""Tests for the REST API."""
import pytest
from fastapi.testclient import TestClient

import main
from main import app


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_call_an_elevator(client):
    reply = client.post("/requests", json={"from_floor": 7, "to_floor": 12})
    assert reply.status_code == 201
    assert reply.json()["ours"]["car"] in range(1, 7)
    assert len(reply.json()["ours"]["options"]) == 6


def test_bad_floors_are_rejected(client):
    assert client.post("/requests", json={"from_floor": 3, "to_floor": 3}).status_code == 400
    assert client.post("/requests", json={"from_floor": 3, "to_floor": 16}).status_code == 400
    assert client.post("/requests", json={"from_floor": "abc", "to_floor": 3}).status_code == 422


def test_crowd_limit(client):
    assert client.post("/crowds", json={"kind": "home", "size": 100}).status_code == 201
    assert client.post("/crowds", json={"kind": "home", "size": 101}).status_code == 422
    assert client.post("/crowds", json={"kind": "home", "size": 0}).status_code == 422


def test_break_and_repair_a_car(client):
    assert client.put("/cars/2", json={"in_service": False}).status_code == 200
    for building in client.get("/status").json()["buildings"].values():
        assert building["cars"][1]["in_service"] is False
        assert building["cars"][1]["riders"] == []
    client.put("/cars/2", json={"in_service": True})
    assert client.get("/status").json()["buildings"]["ours"]["cars"][1]["in_service"] is True
    assert client.put("/cars/7", json={"in_service": False}).status_code == 404


def test_check_and_change_the_height(client):
    assert client.get("/status").json()["height"] == {"floors": 15, "metres": 45}
    assert client.put("/building", json={"floors": 8}).json() == {"floors": 8, "metres": 24}
    assert client.get("/status").json()["height"]["floors"] == 8
    assert client.post("/requests", json={"from_floor": 9, "to_floor": 1}).status_code == 400
    assert client.post("/requests", json={"from_floor": 8, "to_floor": 1}).status_code == 201
    for floors in [4, 16]:
        assert client.put("/building", json={"floors": floors}).status_code == 422
    client.put("/building", json={"floors": 15})


def test_energy_level(client):
    settings = {"traffic": "peak", "speed": 1, "paused": False}
    assert client.put("/settings", json={**settings, "energy": 4}).status_code == 200
    assert client.get("/status").json()["settings"]["energy"] == 4
    assert client.put("/settings", json={**settings, "energy": 5}).status_code == 422
    client.put("/settings", json=settings)


def test_visitors_do_not_share_a_building(client):
    paused = {"traffic": "none", "speed": 1, "paused": True}
    client.put("/settings", json=paused, headers={"X-Visitor": "anna"})
    assert client.get("/status", headers={"X-Visitor": "anna"}).json()["settings"]["paused"] is True
    assert client.get("/status", headers={"X-Visitor": "ben"}).json()["settings"]["paused"] is False


def test_nearest_car_can_get_the_same_help(client):
    settings = {"traffic": "none", "speed": 1, "paused": False}
    me = {"X-Visitor": "help"}
    client.put("/settings", json=settings, headers=me)
    assert client.get("/status", headers=me).json()["settings"]["same_help"] is True
    nearest = main.simulations["help"].buildings["nearest"]
    assert nearest.swaps and nearest.park_beyond == 2
    client.put("/settings", json={**settings, "same_help": False}, headers=me)
    plain = main.simulations["help"].buildings["nearest"]
    assert plain is not nearest and not plain.swaps and plain.park_beyond is None


def test_callers_can_use_up_and_down_buttons(client):
    settings = {"traffic": "none", "speed": 1, "paused": False, "buttons": True}
    me = {"X-Visitor": "buttons"}
    client.put("/settings", json=settings, headers=me)
    assert all(b.buttons for b in main.simulations["buttons"].buildings.values())
    client.post("/requests", json={"from_floor": 3, "to_floor": 9}, headers=me)
    assert main.simulations["buttons"].buildings["ours"].passengers[-1].top == 15
