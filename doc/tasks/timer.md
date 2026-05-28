# timer.py — Task List

## Module Overview

Drift-resistant 60 Hz timer decrement using wall-clock time.
Decrements `delay_timer` and `sound_timer` based on accumulated
elapsed milliseconds, not frame count.

**Public API (per detailed-design §4.5):**

```python
def tick(state: EmulatorState, now_ms: float, last_ms: float) -> float: ...
```

**Depends On:** `contracts.py` (TIMER_DECREMENT_HZ)

**Note:** Returns corrected `last_ms` (float). Caller must store the
return value.  Python float is immutable — `+=` inside the function
would not propagate to the caller.

---

## Task Checklist

### T1: `tick()` — drift-compensated decrement

- [ ] Accept `state`, `now_ms` (float), `last_ms` (float)
- [ ] `elapsed = now_ms - last_ms`
- [ ] `interval = 1000.0 / TIMER_DECREMENT_HZ` (~16.67 ms)
- [ ] `ticks = max(0, int(elapsed // interval))`
- [ ] Loop `ticks` times:
  - [ ] `if state.delay_timer > 0: state.delay_timer -= 1`
  - [ ] `if state.sound_timer > 0: state.sound_timer -= 1`
- [ ] Return `last_ms + ticks * interval` (float); caller stores result

### T2: Boundary conditions

- [ ] `elapsed = 0` → zero ticks, no decrement
- [ ] `elapsed = 16` → zero ticks (below threshold)
- [ ] `elapsed = 17` → one tick
- [ ] `elapsed = 50` → three ticks
- [ ] Timer at 0 stays at 0 (no wraparound)

### T3: Caller integration

- [ ] `now_ms` must come from `time.perf_counter() * 1000`
- [ ] `last_ms` must persist across frames in emulator's main loop
- [ ] `tick()` does NOT call `time.perf_counter()` itself — timestamps are injected

---

## Acceptance Criteria

- [ ] 16 ms elapsed → 0 ticks (below 16.67 ms threshold)
- [ ] 17 ms elapsed → 1 tick → delay_timer: 5 → 4
- [ ] 50 ms elapsed → 3 ticks → sound_timer: 3 → 0
- [ ] Multiple frames accumulate: frame1=10ms (0 ticks), frame2=10ms (1 tick)
- [ ] Timer at 0 never goes negative
- [ ] ruff check + format pass
- [ ] mypy strict pass
