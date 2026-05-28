# audio.py — Task List

## Module Overview

Generates a 1000 Hz square-wave beep via `pygame.mixer.Sound`.
Plays on loop when `sound_timer > 0`; stops when `sound_timer == 0`.
Sound object is a module-level singleton created lazily on first update.

**Public API (per detailed-design §4.8):**

```python
def update(sound_timer: int) -> None: ...
```

**Depends On:** `contracts.py` (AUDIO_SAMPLE_RATE, AUDIO_BUFFER_FRAMES,
SOUND_ACTIVE_WHEN)

---

## Task Checklist

### T1: `_generate_beep()` — waveform synthesis

- [ ] `import struct` inside function
- [ ] Sample rate: `AUDIO_SAMPLE_RATE` (44100 Hz)
- [ ] Frequency: 1000 Hz
- [ ] Duration: 0.1s → 4400 samples (100 complete periods at 44 samples/period, period-aligned)
- [ ] Waveform: square wave (positive amplitude 32767 → negative -32768)
- [ ] Pack each sample as `struct.pack("<h", amplitude)`
- [ ] Return `pygame.mixer.Sound(buffer=...)`

### T2: `update()` — play/stop logic

- [ ] On first call: `pygame.mixer.init(frequency=44100, size=-16, channels=1, buffer=2)`
- [ ] On first call: generate and cache `_sound` singleton
- [ ] `sound_timer > 0 and not _playing` → `_sound.play(-1)` (loop)
- [ ] `sound_timer == 0 and _playing` → `_sound.stop()`
- [ ] Track `_playing` bool to avoid redundant play/stop calls

### T3: Module-level state isolation

- [ ] `_sound: pygame.mixer.Sound | None = None` — singleton
- [ ] `_playing: bool = False` — playback flag
- [ ] No global state leakage; testable by resetting `_playing` flag

---

## Acceptance Criteria

- [ ] `update(5)` → beep starts playing (loop mode)
- [ ] `update(5)` again → no redundant API call (already playing)
- [ ] `update(0)` → beep stops
- [ ] `update(0)` again → no redundant API call (already stopped)
- [ ] `update(3)` → `update(0)` → `update(2)` → starts, stops, starts
- [ ] Beep tone ≈ 1000 Hz (verify via mock or spectrum analysis)
- [ ] ruff check + format pass
- [ ] mypy strict pass
