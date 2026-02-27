from __future__ import annotations

import argparse
import math
from spring_workers.sim import run_simulation


def main() -> int:
    p = argparse.ArgumentParser(description="Spring Workers concurrency simulation")
    p.add_argument("--fruits", type=int, default=23, help="Number of fruits on the tree")
    p.add_argument("--pickers", type=int, default=3, help="Number of picker processes (threads)")
    p.add_argument("--crate", type=int, default=6, help="Crate capacity (slots)")
    p.add_argument("--seed", type=int, default=1, help="Random seed (deterministic)")
    p.add_argument("--quiet", action="store_true", help="Do not print the event log")
    args = p.parse_args()

    result = run_simulation(
        fruit_count=args.fruits,
        picker_count=args.pickers,
        crate_capacity=args.crate,
        seed=args.seed,
        quiet=args.quiet,
    )

    total_loaded = sum(len(c.items) for c in result.truck)
    expected_crates = 0 if args.fruits == 0 else math.ceil(args.fruits / args.crate)

    print("")
    print("Summary")
    print(f"  Fruits requested: {args.fruits}")
    print(f"  Fruits loaded:    {total_loaded}")
    print(f"  Crates in truck:  {len(result.truck)} (expected {expected_crates})")

    if total_loaded != args.fruits:
        raise SystemExit("ERROR: mismatch between picked and loaded fruits")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
