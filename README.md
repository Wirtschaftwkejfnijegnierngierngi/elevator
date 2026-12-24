# Elevator Scheduling System

Multi-elevator dispatch simulator that gives each call to the car adding the least total waiting time, not just the nearest one. Uses greedy scheduling, priority queues and the LOOK algorithm, with 8-person cars, a REST API, a live dashboard and benchmarks against two simpler schedulers. Built with Python and FastAPI.

**[Try it live](https://elevator-green.vercel.app)**

Made by **Rudraksha Singh Rathore** · [LinkedIn](https://www.linkedin.com/in/rudraksha-singh-076771434)

![Two pixel-art towers with six elevators each. The left one always sends the nearest car, the right one uses this scheduler.](screenshot.png)

Both towers get exactly the same calls. The left one sends the nearest car. The right one uses this scheduler. Anyone with a red mark has waited 15 seconds or more, and the white arrow is the last call. The three lights beside the shafts show where cars are due to stop: ▲ on a trip up, ▼ on a trip down, and below them the next round, after the car turns around. Green is always up and red is always down. "Inside" counts everyone still waiting or riding. It drops as people get out, and those on the ground floor walk out through the street door.

## Results

15 floors, 6 cars, 30 simulated runs of 30 minutes for each kind of traffic. ± is the 95% confidence margin. "This scheduler" is the whole system: the score, parking empty cars and moving callers. The other two only choose a car.

| Average wait | Nearest car | First to arrive | This scheduler |
|---|---|---|---|
| Light | 3.9 ±0.3 s | 2.5 ±0.1 s | **1.5 s** |
| Normal | 7.1 ±0.3 s | 2.8 ±0.1 s | **1.8 s** |
| Busy | 18.2 ±0.5 s | 5.1 ±0.1 s | **4.4 ±0.1 s** |
| Morning rush | 24.4 ±0.9 s | 4.8 ±0.1 s | **1.6 ±0.1 s** |

| Busy traffic | Nearest car | First to arrive | This scheduler |
|---|---|---|---|
| Longest wait | 128 s | 79 s | **38 s** |
| 95% of people wait at most | 64 s | 16 s | **12 s** |
| Average trip, call to exit | 31.4 s | 17.5 s | **15.9 s** |

### Is it the score, or the parking?

Mostly the parking. Here every rule gets the same parking and the same swapping, so only the choice of car differs (average wait / average trip, `python try_my_rule.py 30`):

| Traffic | Nearest car | First to arrive | Least added time | `my_rule.py` |
|---|---|---|---|---|
| Light | 2.0 / 11.7 s | 1.5 / 11.1 s | 1.5 / 11.1 s | 1.5 / 11.1 s |
| Normal | 3.5 / 13.4 s | 1.8 / 11.6 s | 1.8 / 11.5 s | 1.8 / 11.5 s |
| Busy | 11.0 / 23.5 s | 4.3 / 16.3 s | 4.4 / 15.9 s | **4.2 / 15.8 s** |
| Morning rush | 2.8 / 22.3 s | **1.1** / 20.1 s | 1.6 / **17.9 s** | 1.4 / 18.0 s |

Predicting the arrival time clearly beats distance. Counting the delay to other people hardly changes the wait, but it makes trips shorter: by 2 seconds in the morning rush. The page and all the other tables use least added time.

### What does one second less waiting cost in energy?

Short waits need cars that drive to a good place while empty, and that uses energy. The slider on the page sets how far away an empty car must be before it bothers to move. `tradeoff.py` measured each setting (average wait / floors travelled per person):

| Traffic | Save time | | | | Save energy |
|---|---|---|---|---|---|
| Light | 1.5 s / 10.1 | 1.7 s / 9.0 | 1.8 s / 8.4 | 2.0 s / 7.8 | 2.4 s / 7.0 |
| Normal | 1.8 s / 9.2 | 1.9 s / 8.5 | 2.0 s / 8.1 | 2.3 s / 7.4 | 2.7 s / 6.6 |
| Busy | 4.4 s / 6.6 | 4.4 s / 6.5 | 4.5 s / 6.4 | 4.5 s / 6.1 | 4.6 s / 5.7 |
| Morning rush | 1.6 s / 7.7 | 1.6 s / 7.5 | 1.6 s / 7.3 | 1.7 s / 6.9 | 4.7 s / 3.9 |

**In busy traffic, saving energy is almost free:** the cars are rarely empty, so 14% less travel costs only 0.2 s of waiting. In light traffic, 31% less travel costs almost a full second. So a building could switch to saving energy whenever it is busy, and almost nobody would notice.

### How close is it to the best possible?

`best_possible.py` knows every call in advance and keeps improving the plan until nothing helps. No real scheduler can know that much.

| Average wait, five-minute runs | This scheduler | Best plan found |
|---|---|---|
| Light | 1.4 s | 1.4 s |
| Normal | 1.7 s | 1.6 s |
| Busy | 3.8 s | 3.8 s |
| Morning rush | 1.2 s | 1.0 s |

This is the best plan the search found, not a proof that nothing better exists.

## Run it

**Windows:** double-click `start.bat`. **Linux or Mac:** `python3 run.py`

The first run installs FastAPI and Uvicorn into a private `.venv` folder, then the page opens in your browser. Keep the terminal window open while you use it.

    pip install -r requirements.txt
    python -m pytest            # 29 tests, one of them runs 200 random buildings
    python benchmark.py         # the first two tables
    python tradeoff.py          # the energy table and the chart on the page
    python best_possible.py     # the last table. Each of these takes a few minutes
    python try_my_rule.py       # race your own rule from my_rule.py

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

`next_stop()` empties one heap before switching to the other. That is the LOOK algorithm. A stop the car has already passed goes in the `later` list and waits. `rounds()` lists both parts for the page: the stops on this trip, and the next round after the car turns around.

### Greedy algorithm: which car gets the call

`try_call()` in `scheduler.py` plays the future twice on a copy of each car, once with the new caller and once without. The difference is the cost of saying yes:

- the caller's own wait, plus the delay to everyone already waiting for that car
- the time added to everyone's ride, which counts one tenth as much

`choose_car()` takes the lowest score. That is greedy: it takes the best choice for this call without knowing who will call next. A car with no free place, or one that is broken, is skipped.

Three rules in `building.py` make up for what a greedy choice cannot see:

| Rule | What it does | What it was worth |
|---|---|---|
| `reconsider_one_caller()` | Each second, checks whether one waiting caller would now be better off with another car | When three cars break and return in busy traffic: longest wait 48 s down to 36 s. On a calm day it makes no difference |
| `park_idle_cars()` | Empty cars wait where the next call is likely: all at one floor if half of recent calls start there, otherwise spread out | Morning rush wait: 4.7 s down to 1.6 s. Light traffic: 2.4 s down to 1.5 s |
| `break_car()` | A broken car stops, and everyone waiting for it or inside it gets another car | Nobody is stranded |

### REST API: how the page talks to Python

| Request | What it does |
|---|---|
| `POST /requests` | One call in both towers: `{"from_floor": 7, "to_floor": 12}` |
| `POST /crowds` | A crowd calls at once: `{"kind": "home", "size": 20}`. `kind` is `home` or `lobby`, `size` is 1 to 100 |
| `PUT /cars/{id}` | Break a car or repair it: `{"in_service": false}` |
| `PUT /building` | Change the height: `{"floors": 8}`, from 5 to 15. Floors come off the top, or go on, while everything keeps running |
| `PUT /settings` | Traffic, speed, pause and energy level (0 saves time, 4 saves energy) |
| `GET /status` | Everything the page shows, including the height in floors and metres |

- Wrong input gets error 400 or 422 with the reason. FastAPI writes the interactive docs at `/docs`.
- The page sends a random `X-Visitor` header, so every visitor has their own pair of towers.

## Deploy it

**Demo on GitHub Pages:** Settings > Pages > Deploy from a branch > `main` and `/docs`.
`docs/` has no server, so it runs these same Python files inside the browser with [Pyodide](https://pyodide.org). It takes a few seconds to start on the first visit.

**The same demo on Vercel:** Add New > Project > import this repository > Deploy. `vercel.json` makes Vercel serve `docs/`. Without it, Vercel would run `main.py` as a function, which cannot keep a simulation running in memory.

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
| `benchmark.py`, `tradeoff.py`, `best_possible.py` | The results above |
| `my_rule.py`, `try_my_rule.py` | Write a scheduling rule and race it against the others |
| `test_elevator.py`, `test_api.py` | Tests for the simulation and the API |
| `test_demo.py` | Checks that `docs/` is up to date |
| `static/` | The page. `scene.js` draws the towers |
| `run.py`, `start.bat` | Launcher |

## Design decisions

- **Cars have a limit, and you can see it.** Without one, sending 100 people proves nothing. Each car holds 8, says FULL, and refuses a call it has no room for.
- **People leave through the ground floor,** and the counter drops as they do, so you can see when a building is really empty.
- **The height can change.** A rule tuned for 15 floors should still work in 5. Press - and the top floor disappears while the cars keep running: people on it move to the new top floor, and anyone going there gets out at the top instead.
- **`my_rule.py` puts the new caller first.** Delays to people already waiting count half, a longer ride counts a tenth, and each floor of distance costs half a second, so a close car wins a near tie and saves energy.
- **The simulation shows, this file explains.** The page has no text about how it works.

## Limits

- Callers enter their destination before boarding, as in destination-dispatch lifts.
- Moving a caller to another car assumes the building can tell them, for example on a screen.
- Each floor counts as 3 metres. The results above are for 15 floors.
- Energy is measured as floors travelled, not in kilowatt hours.
- Every person takes the same time to walk in, and nobody holds the door.

## License

MIT
