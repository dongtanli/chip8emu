# display.py — Task List

## Module Overview

Renders the 64×32 CHIP-8 display buffer onto a 640×320 pygame Surface.
Uses `pygame.draw.rect` per pixel (x*10, y*10, 10, 10 blocks).
Optionally renders an error overlay as a separate surface blitted once.

**Public API (per detailed-design §4.6):**

```python
def render(screen: pygame.Surface, buf: list[list[bool]],
           error_msg: str) -> None: ...
```

**Depends On:** `contracts.py` (PIXEL_SCALE_FACTOR, COLOR_PALETTE_ON,
COLOR_PALETTE_OFF, RENDER_METHOD, RENDER_FORBIDDEN)

**FORBIDDEN:** `Surface.set_at`, `pygame.transform.scale`, numpy

---

## Task Checklist

### T1: `render()` — pixel drawing

- [ ] Accept `pygame.Surface` (640×320), `bool[64][32]` buffer, `str` error_msg
- [ ] Loop `for x in range(64): for y in range(32):`
- [ ] `color = COLOR_PALETTE_ON if buf[x][y] else COLOR_PALETTE_OFF`
- [ ] `pygame.draw.rect(screen, color, (x*10, y*10, 10, 10))`
- [ ] `pygame.display.flip()` at end

### T2: `render()` — error overlay

- [ ] If `error_msg` is non-empty, render text on a **separate** Surface
- [ ] Use `pygame.font.SysFont("consolas", 16)` (fallback to any monospace)
- [ ] Text in red (255,0,0) on black (0,0,0) background
- [ ] `screen.blit(text_surface, (10, 10))` — single blit, no extra draw calls

### T3: Enforce forbidden APIs

- [ ] Code does NOT import numpy
- [ ] Code does NOT call `surface.set_at()` or `pygame.transform.scale()`
- [ ] Validate via ruff/mypy: no smuggled forbidden calls

---

## Acceptance Criteria

- [ ] All pixels OFF → fully black screen (640×320)
- [ ] One pixel ON → single 10×10 green rect at correct (x*10, y*10) position
- [ ] Full buffer toggle → 2048 rect calls (verify via mock/spy in test)
- [ ] Error message → red text at top-left, rest of screen renders normally
- [ ] ruff check + format pass
- [ ] mypy strict pass
