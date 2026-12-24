# Elevator Scheduling System

Multi-elevator dispatch simulator that weighs who a car helps against who it delays, instead of just sending the nearest one. Uses greedy scheduling, priority queues and the LOOK algorithm, with 8-person cars, a REST API, a live dashboard and benchmarks against simpler schedulers. Built with Python and FastAPI.

**[Try it live](https://elevator-green.vercel.app)**

Made by **Rudraksha Singh Rathore** · [LinkedIn](https://www.linkedin.com/in/rudraksha-singh-076771434)

![Two pixel-art towers with six elevators each. The left one always sends the nearest car, the right one uses this scheduler.](screenshot.png)

Both towers get exactly the same calls and the same help: empty cars park where the next call is likely, and waiting callers can be moved to a better car. So only the choice of car differs. The left one sends the nearest car, the right one uses this scheduler. **Nearest car gets: no help** shows the plain version instead, and starts both towers again. Anyone with a red mark has waited 15 seconds or more, and the white arrow is the last call. The three lights beside the shafts show where cars are due to stop: ▲ on a trip up, ▼ on a trip down, and below them the next round, after the car turns around. Green is always up and red is always down. "Inside" counts everyone still waiting or riding. It drops as people get out, and those on the ground floor walk out through the street door.

## Results

15 floors, 6 cars, 30 simulated runs of 30 minutes for each kind of traffic. ± is the 95% confidence margin. "This scheduler" is the whole system: the score, parking empty cars and moving callers. The other two only choose a car.

| Average wait | Nearest car | First to arrive | This scheduler |
|---|---|---|---|
| Light | 3.9 ±0.3 s | 2.5 ±0.1 s | **1.5 ±0.1 s** |
| Normal | 7.1 ±0.3 s | 2.8 ±0.1 s | **1.8 s** |
| Busy | 18.2 ±0.5 s | 5.1 ±0.1 s | **4.3 ±0.1 s** |
| Morning rush | 24.4 ±0.9 s | 4.8 ±0.1 s | **1.5 ±0.1 s** |

| Busy traffic | Nearest car | First to arrive | This scheduler |
|---|---|---|---|
| Longest wait | 128 s | 79 s | **28 s** |
| 95% of people wait at most | 64 s | 16 s | **12 s** |
| Average trip, call to exit | 31.4 s | 17.5 s | **15.9 s** |

### Is it the score, or the parking?

Mostly the parking. Here every rule gets the same parking and the same swapping, so only the choice of car differs (average wait / average trip, `compare_rules.py`):

| Traffic | Nearest car | First to arrive | Least added time | This scheduler |
|---|---|---|---|---|
| Light | 2.0 / 11.7 s | 1.5 / 11.1 s | 1.5 / 11.1 s | 1.5 / 11.1 s |
| Normal | 3.5 / 13.4 s | 1.8 / 11.6 s | 1.8 / 11.5 s | 1.8 / 11.5 s |
| Busy | 11.0 / 23.5 s | 4.3 / 16.3 s | 4.4 / 15.9 s | 4.3 / 15.9 s |
| Morning rush | 2.8 / 22.3 s | **1.1** / 20.1 s | 1.6 / **17.9 s** | 1.5 / 18.0 s |

Predicting the arrival time clearly beats distance. Thinking about other people hardly changes the wait, but it makes trips shorter: by 2 seconds in the morning rush, where "first to arrive" still has the shortest wait.

### The hard questions, measured

`check_claims.py` answers these. Busy traffic unless it says otherwise.

**Is it luck?** Every rule got the same 30 runs. Nearest car waits 6.7 ±0.2 s longer, in all 30 runs. First to arrive waits 0.06 ±0.08 s longer, which is a tie. What this rule adds is shorter trips and shorter waits on a bad day, not a shorter average wait.

**Can somebody wait forever?** After 20 seconds every further second of waiting costs extra, so it gets harder and harder to pass the same person over. This makes the worst waits shorter and leaves the average alone. It is not a promise: with a crowd or broken cars there may be no car to send.

| Longest wait, average of 30 runs | Without the extra cost | With it |
|---|---|---|
| Busy | 26 s | **24 s** |
| Three cars break | 65 s | **59 s** |
| 60 people call at once | 74 s | **68 s** |
| Almost twice the callers | 44 s | **39 s** |

A strict version was tried first: no car may delay somebody who has waited long. It made things worse. With three broken cars the longest wait more than doubled, because every car was refusing calls.

**Does it need to know the floor in advance?** No. With **Callers press: up or down** the scheduler guesses a trip halfway to the end of the building until the caller is inside. The average wait stays the same to a tenth of a second in all four kinds of traffic.

**Where do the weights come from?** The weights for delay, riding and distance come from choosing between two cars in three examples, not from a search. The extra cost after 20 seconds came from testing. In busy traffic, doubling any of them, or setting it to 0, moves the average wait by less than 0.2 s.

**How long does one decision take?** 0.2 ms on average for six cars, on the machine that made these tables.

### What does one second less waiting cost in energy?

Short waits need cars that drive to a good place while empty, and that uses energy. The slider on the page sets how far away an empty car must be before it bothers to move. `tradeoff.py` measured each setting (average wait / floors travelled per person):

| Traffic | Save time | | | | Save energy |
|---|---|---|---|---|---|
| Light | 1.5 s / 10.0 | 1.7 s / 9.0 | 1.8 s / 8.4 | 2.0 s / 7.8 | 2.5 s / 7.0 |
| Normal | 1.8 s / 9.1 | 1.9 s / 8.4 | 2.1 s / 8.0 | 2.3 s / 7.3 | 2.8 s / 6.5 |
| Busy | 4.3 s / 6.5 | 4.3 s / 6.3 | 4.3 s / 6.2 | 4.4 s / 5.9 | 4.6 s / 5.4 |
| Morning rush | 1.5 s / 7.5 | 1.5 s / 7.4 | 1.5 s / 7.2 | 1.6 s / 6.8 | 5.0 s / 3.7 |

**Going almost all the way is cheap, the last step is not.** One step before the end, light traffic uses 22% less travel for half a second of waiting, and busy traffic 9% less for a tenth of a second. If empty cars never move at all, the average wait in the morning rush jumps from 1.6 s to 5.0 s.

### How close is it to the best possible?

`best_possible.py` knows every call in advance and keeps improving the plan until nothing helps. No real scheduler can know that much.

| Average wait, five-minute runs | This scheduler | Best plan found |
|---|---|---|
| Light | 1.4 s | 1.4 s |
| Normal | 1.7 s | 1.7 s |
| Busy | 3.8 s | 3.8 s |
| Morning rush | 1.3 s | 1.1 s |

This is the best plan the search found, not a proof that nothing better exists.

## Run it

**Windows:** double-click `start.bat`. **Linux or Mac:** `python3 run.py`

The first run installs FastAPI and Uvicorn into a private `.venv` folder, then the page opens in your browser. Keep the terminal window open while you use it.

    pip install -r requirements.txt
    python -m pytest            # 34 tests, one of them runs 200 random buildings
    python benchmark.py         # the first two tables
    python tradeoff.py          # the energy table and the chart on the page
    python best_possible.py     # the last table. Each of these takes a few minutes
    python compare_rules.py     # the same help for every rule, and the breakdowns
    python check_claims.py      # the hard questions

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

- the new caller's own wait counts in full
- a delay to people already waiting for that car counts half
- a longer ride counts a tenth, because standing outside is worse than riding
- each floor of distance costs half a second, so a close car wins a near tie and saves energy
- every second that anybody waits beyond 20 counts one second extra

`choose_car()` takes the lowest score. That is greedy: it takes the best choice for this call without knowing who will call next. A car with no free place, or one that is broken, is skipped.

Three rules in `building.py` make up for what a greedy choice cannot see:

| Rule | What it does | What it was worth |
|---|---|---|
| `reconsider_one_caller()` | Each second, checks whether one waiting caller would now be better off with another car | When three cars break for five minutes in busy traffic: longest wait 82 s down to 54 s, average 7.2 s down to 6.6 s. On a calm day it makes no difference |
| `park_idle_cars()` | Empty cars wait where the next call is likely: all at one floor if half of recent calls start there, otherwise spread out | Morning rush wait: 5.0 s down to 1.5 s. Light traffic: 2.5 s down to 1.5 s |
| `break_car()` | A broken car stops, and everyone waiting for it or inside it gets another car | Nobody is stranded |

### REST API: how the page talks to Python

| Request | What it does |
|---|---|
| `POST /requests` | One call in both towers: `{"from_floor": 7, "to_floor": 12}` |
| `POST /crowds` | A crowd calls at once: `{"kind": "home", "size": 20}`. `kind` is `home` or `lobby`, `size` is 1 to 100 |
| `PUT /cars/{id}` | Break a car or repair it: `{"in_service": false}` |
| `PUT /building` | Change the height: `{"floors": 8}`, from 5 to 15. Floors come off the top, or go on, while everything keeps running |
| `PUT /settings` | Traffic, speed, pause, energy level (0 saves time, 4 saves energy), and `same_help`: whether the nearest-car tower also parks and moves callers, and `buttons`: callers only press up or down |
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
| `benchmark.py`, `compare_rules.py`, `check_claims.py`, `tradeoff.py`, `best_possible.py` | The results above |
| `test_elevator.py`, `test_api.py` | Tests for the simulation and the API. GitHub also starts `start.bat` on Windows after every push |
| `test_demo.py` | Checks that `docs/` is up to date |
| `static/` | The page. `scene.js` draws the towers, `sounds.js` makes the sounds |
| `run.py`, `start.bat` | Launcher |
| `docs/`, `build_demo.py` | The online copy, and the script that builds it |
| `vercel.json`, `render.yaml` | Settings for hosting |
| `requirements.txt` | The packages to install |
| `.github/workflows/tests.yml` | Runs the tests on Ubuntu and Windows after every push |

## Design decisions

- **Cars have a limit, and you can see it.** Without one, sending 100 people proves nothing. Each car holds 8, says FULL, and refuses a call it has no room for.
- **People leave through the ground floor,** and the counter drops as they do, so you can see when a building is really empty.
- **The height can change.** A rule tuned for 15 floors should still work in 5. Press - and the top floor disappears while the cars keep running: people on it move to the new top floor, and anyone going there gets out at the top instead.
- **The new caller comes first.** A rule that only adds up everybody's time was tried before this one. It did slightly worse in busy traffic, so the others count, but less. The difference is small.
- **The simulation shows, this file explains.** The page has no text about how it works.

## Limits

- Nobody is promised a longest wait. A long wait costs more and more, but when every car is full people still have to wait.
- Moving a caller to another car assumes the building can tell them, for example on a screen.
- Each floor counts as 3 metres. The results above are for 15 floors.
- Energy is measured as floors travelled, not in kilowatt hours.
- Every person takes the same time to walk in, and nobody holds the door.

## License

MIT
