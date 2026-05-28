# rom.py — Task List

## Module Overview

ROM loader with CLI + tkinter fallback. Validates file size against
`MAX_ROM_SIZE` (3584 bytes). Returns raw `bytearray` and file path
string. tkinter is imported lazily inside `resolve_path()`.

**Public API (per detailed-design §4.1):**

```python
def load_rom(arg_path: str | None = None) -> tuple[bytearray, str]: ...
def resolve_path(arg_path: str | None) -> str: ...
def validate(data: bytes) -> None: ...
```

**Depends On:** `contracts.py` (MAX_ROM_SIZE, PROGRAM_START)

---

## Task Checklist

### T1: `resolve_path()` — CLI path

- [ ] If `arg_path` is not None/empty, return it directly
- [ ] Verify file exists at `arg_path`; raise `FileNotFoundError` if not

### T2: `resolve_path()` — tkinter fallback

- [ ] Import `tkinter.filedialog` inside function body (not top-level)
- [ ] Create hidden `tkinter.Tk()` root, call `withdraw()`
- [ ] Call `askopenfilename(filetypes=[...])` with two filters:
  - `("CHIP-8 ROM", "*.ch8")`
  - `("All Files", "*.*")`
- [ ] Call `root.destroy()` after dialog closes
- [ ] Raise `FileNotFoundError` if user cancels (empty string returned)

### T3: `validate()` — size check

- [ ] Accept `bytes` input
- [ ] Raise `ValueError` if `len(data) > MAX_ROM_SIZE`
- [ ] Pass silently for valid sizes

### T4: `load_rom()` — orchestrator

- [ ] Call `resolve_path(arg_path)` to get path
- [ ] Read file as raw bytes with `open(path, "rb").read()`
- [ ] Call `validate(data)`
- [ ] Return `(bytearray(data), resolved_path)`

---

## Acceptance Criteria

- [ ] CLI path: `load_rom("rom/PONG")` reads PONG (246 bytes)
- [ ] tkinter dialog: `load_rom()` (no arg) opens file picker
- [ ] Oversized: >3584 bytes → `ValueError` raised, caught by caller
- [ ] Missing file: `FileNotFoundError` raised
- [ ] ruff check + format pass
- [ ] mypy strict pass
