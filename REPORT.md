# Report: Spring Workers Simulation

## Problem recap in simple words

We have many pickers and one loader working at the same time.
Pickers take fruit from a shared tree and put it into a shared crate.
When the crate is full, the loader moves it to the truck and gives a new empty crate.
At the end, if there is a partially filled crate, the loader also moves it to the truck.

## Shared resources and correctness

Shared resources:

- The **tree** (where fruits are taken from)
- The **current crate** (where pickers place fruits)
- The **truck** (where the loader stores loaded crates)

Correctness requirements:

- Each fruit can be picked only once
- Crate capacity is never exceeded
- A new crate is furnished only after the previous crate is loaded
- When the tree is empty, the loader loads any partially filled crate and finishes

## Synchronization used

- The tree uses a simple **lock** for safe removal of fruits.
- The crate and loader coordination uses a **condition variable**:
  - Pickers wait when the crate is full
  - A picker notifies the loader when the crate becomes full
  - The loader notifies pickers when a new crate is furnished
  - The loader also wakes up when all pickers are done so it can load the last partial crate

## Output format

Every action is logged with:

- time since start in milliseconds
- actor name (picker-1, picker-2, loader, main)
- action name (picked, placed_in_crate, loaded_full_crate, etc)
- extra details

This makes it easy to see mutual exclusion and ordering.

## Limitations

This is a simulation using threads. It models the required behavior faithfully, but it does not try to optimize performance.
