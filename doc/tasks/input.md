# input.py — Task List

## Module Overview

Maps 16 PC keyboard keys to CHIP-8 hex keypad indices.
Provides non-blocking key-down/key-up handlers with 100 ms debounce.

**Public API (per detailed-design §4.7):**

```python
def handle_keydown(pygame_key: int, key_state: list[bool]) -> None: ...
def handle_keyup(pygame_key: int, key_state: list[bool]) -> None: ...
```

**Depends On:** `contracts.py` (KEYPAD_SIZE, KEY_REPEAT_GUARD_MS)

**Key Mapping:**

```
PC Key:  1  2  3  4    Q  W  E  R    A  S  D  F    Z  X  C  V
CHIP-8:  1  2  3  C    4  5  6  D    7  8  9  E    A  0  B  F
```

---

## Task Checklist

### T1: `KEY_MAP` — pc → chip-8 lookup table

- [ ] Define as module-level `dict[int, int]`
- [ ] Map 16 `pygame.K_*` constants to CHIP-8 indices 0x0–0xF
- [ ] Exact mapping per detailed-design §3.3 table

### T2: `handle_keydown()` — key press

- [ ] Look up `pygame_key` in `KEY_MAP`; return if not found
- [ ] `now = time.perf_counter() * 1000` (milliseconds)
- [ ] Check `_last_press_time[chip8_key]`; skip if `now - last < KEY_REPEAT_GUARD_MS`
- [ ] Set `key_state[chip8_key] = True`
- [ ] Update `_last_press_time[chip8_key] = now`

### T3: `handle_keyup()` — key release

- [ ] Look up `pygame_key` in `KEY_MAP`; return if not found
- [ ] Set `key_state[chip8_key] = False`

### T4: `_last_press_time` — module-level debounce state

- [ ] `dict[int, float]` — key → last press timestamp in ms
- [ ] Thread-safe not required (single-threaded pygame event loop)

---

## Acceptance Criteria

- [ ] Press `1` → `key_state[0x1]` = True
- [ ] Press `V` → `key_state[0xF]` = True
- [ ] Press non-game key (e.g. `T`) → no effect
- [ ] Rapid press within 100 ms → blocked (key_state unchanged)
- [ ] Press after 101 ms → accepted
- [ ] Release `1` → `key_state[0x1]` = False
- [ ] ruff check + format pass
- [ ] mypy strict pass
