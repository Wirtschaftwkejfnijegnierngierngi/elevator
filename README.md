# Elevator Scheduling System

Multi-elevator dispatch simulator that gives each call to the car adding the least total waiting time, not just the nearest one. Uses greedy scheduling, priority queues and the LOOK algorithm, with 8-person cars, a REST API, a live dashboard and benchmarks against two simpler schedulers. Built with Python and FastAPI.

## Run it

**Windows:** double-click `start.bat`.

**Linux or Mac:** `python3 run.py`

The first run installs FastAPI and Uvicorn into a private `.venv` folder, then the
control panel opens in your browser. Keep the terminal window open while you use it.

    python benchmark.py      # compare with the nearest-car baseline
    python -m pytest         # run the tests (pip install pytest first)

## Deploy it

Push the contents of this folder to GitHub, with `main.py` at the top level.

**Live demo (GitHub Pages):** Settings > Pages > Deploy from a branch > `main` and `/docs`.
`docs/index.html` is a JavaScript copy of the scheduler, so it needs no server.

**Python API (Render):** New > Blueprint > pick the repository. `render.yaml` holds the settings.

## How each part of the stack is implemented

### The path of one call

```
Browser  --POST /requests-->  main.py       REST API: checks the input
                                 |
                              building.py   creates the passenger, asks every car
                                 |
                              scheduler.py  greedy: scores six cars, picks the lowest
                                 |
                              elevator.py   priority queue: adds the stop to that car
                                 |
Browser  <--GET /status-----  main.py       page redraws four times a second
```

### 1. Python: the simulation

Three classes hold everything: `Passenger` and `Elevator` in `elevator.py`, and `Building` in
`building.py`. Time moves in steps of one second. On each step every car does one thing: keep its
doors open, move one floor, or stop and let people out and in.

`run_clock()` in `main.py` is an `asyncio` task that calls that step while the API keeps
answering requests.

### 2. Priority queue: which stop comes next

Each car has two heaps from Python's built-in `heapq`:

| Heap | Holds | Comes out first |
|---|---|---|
| `up_stops` | stops on the way up | lowest floor |
| `down_stops` | stops on the way down | highest floor |

`heapq` only gives the smallest number, so down stops are stored as negatives. Floors 9 and 4
become -9 and -4, and -9 comes out first.

```python
def push(self, floor, direction):
    if direction == UP and floor not in self.up_stops:
        heapq.heappush(self.up_stops, floor)
    if direction == DOWN and -floor not in self.down_stops:
        heapq.heappush(self.down_stops, -floor)
```

`next_stop()` empties one heap before switching to the other. That is the LOOK algorithm: finish
this direction, then turn around. A stop the car has already passed goes in the `later` list
and joins the heap on the next round.

Cost: adding or removing a stop in a heap is O(log n). The duplicate check (`not in`) is O(n),
which is fine because a heap never holds more than 15 floors.

### 3. Greedy algorithm: which car gets the call

`try_call()` in `scheduler.py` plays the future twice on a copy of the car, once with the new
caller and once without:

```python
"added_wait": with_call[0] - without_call[0]
```

That difference is the caller's own wait plus the delay to everyone already waiting for that car.
`choose_car()` then takes the lowest score:

```python
if best_cost is None or cost < best_cost:
    best_cost = cost
    best_car = car
```

It is greedy because it takes the best choice for this call and never goes back to change it.
It does not guarantee the best result overall, since it cannot know who will call next.

Example: a car on floor 1 is on its way to someone on floor 10. A new caller on floor 5 wants
floor 8. The car would reach them in 4 seconds, but stopping at 5 and 8 delays the person on
floor 10 by 6, so its score is 10. An idle car on floor 10 takes 5 seconds and delays nobody, so
its score is 5 and it gets the call.

### 4. REST API: how the page talks to Python

`main.py` uses FastAPI. Each address is one Python function:

| Request | Function | What it does |
|---|---|---|
| `POST /requests` | `create_request()` | Call an elevator: `{"from_floor": 7, "to_floor": 12}` |
| `POST /requests/random?count=10` | `create_random_requests()` | Send random calls at once |
| `GET /status` | `status()` | Cars, queues, active requests and wait times |
| `PUT /settings` | `change_settings()` | Traffic, speed and pause |

- `FloorRequest` is a Pydantic model, so text sent instead of a number is rejected with error 422.
- A floor outside 1 to 15, or the same floor twice, returns error 400 with the reason.
- FastAPI writes the interactive docs at `/docs` by itself.

### The page

`static/` is plain HTML, CSS and JavaScript. It makes no scheduling decisions: it only draws what
`GET /status` returns. The exception is `docs/index.html`, the GitHub Pages demo. It has no
server, so it carries a JavaScript copy of the same scheduler.

## The rules in short

1. **A call comes in.** `scheduler.py` tests it on a copy of each car.
2. **Full cars are skipped.** If saying yes would leave anyone without a place, that car is ruled out, so the ninth person gets another car.
3. **Greedy choice.** Each car is scored by the extra waiting it would cause: the caller's own wait, plus the delay to everyone already waiting for that car. The lowest score wins.
4. **Priority queues.** Each car keeps two heaps: stops going up (lowest first) and stops going down (highest first). Stops it has already passed wait for the next round.
5. **LOOK with direction.** On the way up a car only picks up people going up, and the reverse.

| File | Job |
|---|---|
| `elevator.py` | One car: movement, doors, capacity, queues |
| `scheduler.py` | Cost functions and car choice |
| `building.py` | All cars, passengers and the clock |
| `traffic.py` | Random callers, including the morning rush |
| `benchmark.py` | Compares three schedulers, saves the results for the panel |
| `main.py` | REST API |
| `run.py`, `start.bat` | Launcher |
| `static/` | Control panel page |
| `docs/index.html` | JavaScript copy for GitHub Pages |

To show a "Code" link at the top, paste your GitHub address into `CODE_URL` in
`static/app.js` and `docs/index.html`.

## Results

15 floors, 6 cars, 8 people per car. 30 runs of 30 minutes per traffic level, with identical
calls sent to all three schedulers. In the morning rush, 85% of callers start at the lobby.

**Average wait, seconds**

| Traffic | Nearest car | First to arrive | This scheduler |
|---|---|---|---|
| Light | 2.7 | 1.8 | 1.7 |
| Normal | 5.0 | 1.9 | 1.9 |
| Peak | 11.1 | 3.2 | 2.9 |
| Morning rush | 17.8 | 4.4 | 4.3 |

**Longest wait, seconds**

| Traffic | Nearest car | First to arrive | This scheduler |
|---|---|---|---|
| Light | 38 | 25 | 14 |
| Normal | 61 | 33 | 14 |
| Peak | 96 | 65 | 31 |
| Morning rush | 71 | 55 | 31 |

**Average trip, call to exit, seconds**

| Traffic | Nearest car | First to arrive | This scheduler |
|---|---|---|---|
| Light | 11.4 | 10.4 | 10.4 |
| Normal | 14.1 | 10.8 | 10.7 |
| Peak | 21.9 | 13.5 | 13.0 |
| Morning rush | 35.8 | 22.7 | 22.5 |

"First to arrive" was the earlier version of this scheduler. It picked the quickest car for each
new caller and ignored the people it delayed. All three schedulers skip full cars.

## Simplifications

- Cars move one floor per second with no acceleration.
- Doors stay open for 3 seconds however many people get in.
- Callers enter their destination before boarding, as in destination-dispatch lifts.
- The score counts waiting, not the delay to people already riding.
- Once assigned, a caller keeps the same car.
- Idle cars stay where they stopped instead of returning to the lobby.
