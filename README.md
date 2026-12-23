# Elevator Scheduling System

Multi-elevator dispatch simulator that gives each call to the car adding the least total waiting time, not just the nearest one. Uses greedy scheduling, priority queues and the LOOK algorithm, with 8-person cars, a REST API, a live dashboard and benchmarks against two simpler schedulers. Built with Python and FastAPI.

![Two pixel-art towers with six elevators each. The left one always sends the nearest car, the right one uses this scheduler.](screenshot.png)

Both towers get exactly the same calls. The left one sends the nearest car. The right one uses this scheduler. Anyone with a red mark has waited 15 seconds or more, and the white arrow is the last call. "Inside" counts everyone still waiting or riding. It drops as people get out, and those on the ground floor walk out through the street door.

## Results

15 floors, 6 cars, 30 simulated runs of 30 minutes for each kind of traffic.

| Average wait | Nearest car | First to arrive | This scheduler |
|---|---|---|---|
| Light | 3.9 s | 2.5 s | **1.4 s** |
| Normal | 7.1 s | 2.8 s | **2.0 s** |
| Busy | 18.2 s | 5.1 s | **4.5 s** |
| Morning rush | 24.4 s | 4.8 s | **1.7 s** |

| | Nearest car | First to arrive | This scheduler |
|---|---|---|---|
| Longest wait, busy | 128 s | 79 s | **31 s** |
| 95% of people wait at most, busy | 64 s | 16 s | **12 s** |
| Average trip, call to exit, busy | 31.4 s | 17.5 s | **16.2 s** |
| Floors travelled per person, light | 7.0 | 7.0 | 11.3 |
| Floors travelled per person, busy | 5.1 | 5.5 | 6.8 |
| Floors travelled per person, morning rush | 3.7 | 3.7 | 7.9 |

**The cost:** shorter waits use more energy. Empty cars drive to where the next call is likely, so they travel about 60% further in light traffic and about twice as far in the morning rush.

**How close is it to the best possible?** `best_possible.py` knows every call in advance and keeps improving the plan until nothing helps. No real scheduler can know that much.

| Average wait, five-minute runs | This scheduler | Best plan found |
|---|---|---|
| Light | 1.2 s | 1.2 s |
| Normal | 1.9 s | 1.9 s |
| Busy | 4.0 s | 3.8 s |
| Morning rush | 1.4 s | 1.2 s |

This is the best plan the search found, not a proof that nothing better exists.

## Run it

**Windows:** double-click `start.bat`. **Linux or Mac:** `python3 run.py`

The first run installs FastAPI and Uvicorn into a private `.venv` folder, then the page opens in your browser. Keep the terminal window open while you use it.

    pip install -r requirements.txt
    python -m pytest            # 31 tests
    python benchmark.py         # the first two tables, about 5 minutes
    python best_possible.py     # the last table, about 5 minutes

## How each part of the stack is used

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
Browser  <--GET /status-----  main.py       the page redraws four times a second
```

### Python: the simulation

Time moves in steps of one second. On each step every car does one thing: keep its doors open, speed up, move one floor, or stop and let people out and in. Starting from rest costs an extra second, and doors stay open longer when more people use them.

### Priority queue: which stop comes next

Each car has two heaps from Python's `heapq`: stops on the way up (lowest first) and stops on the way down (highest first). `heapq` only gives the smallest number, so down stops are stored as negatives: floors 9 and 4 become -9 and -4, and -9 comes out first.

`next_stop()` empties one heap before switching to the other. That is the LOOK algorithm. A stop the car has already passed goes in the `later` list and waits for the next round.

### Greedy algorithm: which car gets the call

`try_call()` in `scheduler.py` plays the future twice on a copy of each car, once with the new caller and once without. The difference is the cost of saying yes:

- the caller's own wait, plus the delay to everyone already waiting for that car
- the time added to everyone's ride, which counts one tenth as much

`choose_car()` takes the lowest score. That is greedy: it takes the best choice for this call without knowing who will call next. A car with no free place, or one that is broken, is skipped.

Three rules in `building.py` make up for what a greedy choice cannot see:

| Rule | What it does | What it was worth |
|---|---|---|
| `reconsider_one_caller()` | Each second, checks whether one waiting caller would now be better off with another car | Longest wait in busy traffic: 54 s down to 31 s |
| `park_idle_cars()` | If at least half of recent calls start on one floor, empty cars wait there. Otherwise they spread out | Morning rush wait: 4.7 s down to 1.7 s. Light traffic: 2.4 s down to 1.4 s |
| `break_car()` | A broken car stops, and everyone waiting for it or inside it gets another car | Nobody is stranded |

### REST API: how the page talks to Python

| Request | What it does |
|---|---|
| `POST /requests` | One call in both towers: `{"from_floor": 7, "to_floor": 12}` |
| `POST /crowds` | A crowd calls at once: `{"kind": "home", "size": 20}`. `kind` is `home` or `lobby`, `size` is 1 to 100 |
| `PUT /cars/{id}` | Break a car or repair it: `{"in_service": false}` |
| `PUT /building` | Change the height: `{"floors": 8}`, from 5 to 15. Both towers are rebuilt and start again |
| `PUT /settings` | Traffic, speed and pause |
| `GET /status` | Everything the page shows, including the height in floors and metres |

- Wrong input gets error 400 or 422 with the reason. FastAPI writes the interactive docs at `/docs`.
- The page sends a random `X-Visitor` header, so every visitor has their own pair of towers.

## Deploy it

**Demo on GitHub Pages:** Settings > Pages > Deploy from a branch > `main` and `/docs`.
`docs/` has no server, so it runs these same Python files inside the browser with [Pyodide](https://pyodide.org). While Python loads, a JavaScript copy of the scheduler answers instead. The page says which one is running.

**Python server on Render:** New > Blueprint > pick this repository. `render.yaml` holds the settings.

After changing `static/` or a Python file, run `python build_demo.py` to update `docs/`.

## Files

| File | Job |
|---|---|
| `elevator.py` | One car: movement, doors, capacity, queues, breakdowns |
| `scheduler.py` | Scores each car and picks one |
| `building.py` | All cars and callers, swapping, parking |
| `traffic.py` | Random callers, including the morning rush |
| `main.py` | REST API |
| `benchmark.py`, `best_possible.py` | The results above |
| `test_elevator.py`, `test_api.py` | Tests for the simulation and the API |
| `test_browser_copy.py` | Checks that the JavaScript copy gives the same results as Python |
| `static/` | The page. `scene.js` draws the towers |
| `run.py`, `start.bat` | Launcher |

## Limits

- Callers enter their destination before boarding, as in destination-dispatch lifts.
- Moving a caller to another car assumes the building can tell them, for example on a screen.
- Each floor counts as 3 metres. The results above are for 15 floors.
- Energy is measured as floors travelled, not in kilowatt hours.
- Every person takes the same time to walk in, and nobody holds the door.

## License

MIT
