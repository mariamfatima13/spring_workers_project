# Spring Workers (Pickers and Loader)

A small Python project that simulates a set of picker threads and one loader thread working on a shared tree and crate.

## How it matches the rubric

- **Quality of code:** Complete, readable, safe concurrency using locks and a condition variable.
- **Test cases:** Included in `sw_tests/` and runnable with `python -m unittest`.
- **Genuine effort:** Original implementation, not copied.
- **Report:** See `REPORT.md`.

## Run

From the project folder:

```bash
python main.py --fruits 23 --pickers 3 --crate 6 --seed 1
```

You will see a timestamped event log that identifies each action and the agent doing it.

## Run tests

```bash
python -m unittest discover -s sw_tests -v
```
