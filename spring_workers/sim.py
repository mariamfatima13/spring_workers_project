from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import List, Optional, Tuple


@dataclass(frozen=True)
class Fruit:
    id: int
    kind: str = "fruit"

    def __str__(self) -> str:
        return f"{self.kind}#{self.id}"


class Tree:
    """Thread-safe fruit source."""

    def __init__(self, fruits: List[Fruit]):
        self._lock = threading.Lock()
        self._fruits: List[Fruit] = fruits[:]  # remaining
        self._initial_count = len(fruits)

    @property
    def initial_count(self) -> int:
        return self._initial_count

    def pick_one(self) -> Optional[Fruit]:
        """Remove and return one fruit, or None if empty."""
        with self._lock:
            if not self._fruits:
                return None
            return self._fruits.pop()

    def remaining(self) -> int:
        with self._lock:
            return len(self._fruits)

    def is_empty(self) -> bool:
        return self.remaining() == 0


@dataclass
class Crate:
    capacity: int
    items: List[Fruit] = field(default_factory=list)

    def is_full(self) -> bool:
        return len(self.items) >= self.capacity

    def is_empty(self) -> bool:
        return len(self.items) == 0

    def add(self, fruit: Fruit) -> None:
        if self.is_full():
            raise RuntimeError("Attempted to add fruit to a full crate")
        self.items.append(fruit)


@dataclass
class LogEntry:
    t_ms: int
    actor: str
    action: str
    detail: str

    def __str__(self) -> str:
        return f"[{self.t_ms:>6} ms] {self.actor:<10} {self.action:<18} {self.detail}"


class EventLog:
    def __init__(self):
        self._lock = threading.Lock()
        self._t0 = time.perf_counter()
        self._entries: List[LogEntry] = []

    def add(self, actor: str, action: str, detail: str) -> None:
        with self._lock:
            t_ms = int((time.perf_counter() - self._t0) * 1000)
            self._entries.append(LogEntry(t_ms=t_ms, actor=actor, action=action, detail=detail))

    def entries(self) -> List[LogEntry]:
        with self._lock:
            return list(self._entries)


@dataclass
class SimulationResult:
    truck: List[Crate]
    log: List[LogEntry]


class SpringWorkersSimulator:
    """
    Simulates N pickers and 1 loader working in parallel.

    Rules implemented from the statement:
    - Pickers pick fruit from the tree (each fruit only once).
    - Pickers place fruit into the current shared crate until it is full.
    - When the crate is full, a picker tells the loader (via condition notify).
    - Pickers wait until a new crate is furnished.
    - Loader loads full crates into the truck, then provides a new empty crate.
    - When the tree is empty, the loader loads any partially filled crate (if present) and finishes.
    """

    def __init__(
        self,
        *,
        fruit_count: int,
        picker_count: int,
        crate_capacity: int,
        seed: int = 1,
        fruit_kind: str = "fruit",
        quiet: bool = False,
    ):
        if fruit_count < 0:
            raise ValueError("fruit_count must be >= 0")
        if picker_count <= 0:
            raise ValueError("picker_count must be >= 1")
        if crate_capacity <= 0:
            raise ValueError("crate_capacity must be >= 1")

        # Create deterministic fruit set
        fruits = [Fruit(id=i + 1, kind=fruit_kind) for i in range(fruit_count)]
        # Shuffle deterministically to make concurrency schedules less trivial
        import random
        rnd = random.Random(seed)
        rnd.shuffle(fruits)

        self.tree = Tree(fruits)
        self.picker_count = picker_count
        self.crate_capacity = crate_capacity
        self.seed = seed
        self.quiet = quiet

        self.log = EventLog()

        self._cond = threading.Condition()
        self._current_crate = Crate(capacity=crate_capacity)
        self._truck: List[Crate] = []

        # Tracks how many pickers are done (tree empty for them).
        self._pickers_done = 0

    def _log(self, actor: str, action: str, detail: str) -> None:
        self.log.add(actor, action, detail)
        if not self.quiet:
            print(str(self.log.entries()[-1]), flush=True)

    def _picker(self, idx: int) -> None:
        actor = f"picker-{idx}"

        while True:
            fruit = self.tree.pick_one()
            if fruit is None:
                with self._cond:
                    self._pickers_done += 1
                    self._log(actor, "tree_empty", f"done={self._pickers_done}/{self.picker_count}")
                    self._cond.notify_all()
                return

            self._log(actor, "picked", str(fruit))

            with self._cond:
                while self._current_crate.is_full():
                    self._log(actor, "wait_new_crate", f"crate full, remaining={self.tree.remaining()}")
                    self._cond.wait()

                self._current_crate.add(fruit)
                self._log(
                    actor,
                    "placed_in_crate",
                    f"{fruit} (crate {len(self._current_crate.items)}/{self._current_crate.capacity})",
                )

                if self._current_crate.is_full():
                    self._log(actor, "crate_full_signal", "notifying loader")
                    self._cond.notify_all()
                else:
                    # Still useful to wake loader in case we are at end and need partial load.
                    if self.tree.is_empty():
                        self._cond.notify_all()

    def _loader(self) -> None:
        actor = "loader"

        while True:
            with self._cond:
                # Wait until a crate becomes full, or all pickers finish and we need to handle partial.
                while (
                    not self._current_crate.is_full()
                    and not (self.tree.is_empty() and self._pickers_done == self.picker_count)
                ):
                    self._cond.wait()

                # If crate is full, load it and provide a new one.
                if self._current_crate.is_full():
                    loaded = self._current_crate
                    self._truck.append(loaded)
                    self._log(actor, "loaded_full_crate", f"items={len(loaded.items)} total_crates={len(self._truck)}")
                    self._current_crate = Crate(capacity=self.crate_capacity)
                    self._log(actor, "new_crate_furnished", f"capacity={self.crate_capacity}")
                    self._cond.notify_all()
                    continue

                # If work is done, load partial crate if it has items, then finish.
                if self.tree.is_empty() and self._pickers_done == self.picker_count:
                    if not self._current_crate.is_empty():
                        loaded = self._current_crate
                        self._truck.append(loaded)
                        self._log(
                            actor,
                            "loaded_partial_crate",
                            f"items={len(loaded.items)} total_crates={len(self._truck)}",
                        )
                        self._current_crate = Crate(capacity=self.crate_capacity)
                        self._cond.notify_all()

                    self._log(actor, "finished", "tree bare, exiting")
                    return

    def run(self) -> SimulationResult:
        self._log("main", "start", f"pickers={self.picker_count} fruits={self.tree.initial_count} crate={self.crate_capacity}")

        loader_t = threading.Thread(target=self._loader, name="loader", daemon=True)
        picker_ts = [
            threading.Thread(target=self._picker, args=(i + 1,), name=f"picker-{i+1}", daemon=True)
            for i in range(self.picker_count)
        ]

        loader_t.start()
        for t in picker_ts:
            t.start()

        for t in picker_ts:
            t.join()
        loader_t.join()

        self._log("main", "end", f"crates_in_truck={len(self._truck)}")

        return SimulationResult(truck=list(self._truck), log=self.log.entries())


def run_simulation(
    *,
    fruit_count: int,
    picker_count: int,
    crate_capacity: int,
    seed: int = 1,
    quiet: bool = False,
) -> SimulationResult:
    sim = SpringWorkersSimulator(
        fruit_count=fruit_count,
        picker_count=picker_count,
        crate_capacity=crate_capacity,
        seed=seed,
        quiet=quiet,
    )
    return sim.run()
