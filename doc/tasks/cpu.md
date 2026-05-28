# cpu.py — Task List

## Module Overview

Fetch-decode-execute loop implementing 35 CHIP-8 instructions.
Masks opcodes from 16-bit big-endian words. Mutates `EmulatorState`
in-place. CHIP-48/Super modern quirks applied to shift and load/store
instructions.

**Public API (per detailed-design §4.3):**

```python
def execute(state: EmulatorState, cycles: int) -> None: ...
```

**Depends On:** `contracts.py` (Opcode, InstructionFormat, FONT_START,
FONT_SET_BYTE_HEIGHT, DRAW_RULE, VF_COLLISION_RULE, INSTRUCTION_ENDIAN)

**Quirks (per proposal §5):**
- `8XY6`/`8XYE`: shift Vx in place, ignore Vy
- `FX55`/`FX65`: do NOT increment I
- `BNNN`: use V0 as offset

---

## Task Checklist

### T1: `fetch()` — opcode reading

- [ ] `opcode = (state.memory[state.PC] << 8) | state.memory[state.PC + 1]`
- [ ] `state.PC += 2`
- [ ] Validate PC stays in [0x000, 0xFFF]; raise `IndexError` if out of range

### T2: `decode_and_execute()` — top-level dispatch

- [ ] Match on `opcode & 0xF000` → 16 base categories
- [ ] `0x0000` sub-match → `0x00E0` (CLS), `0x00EE` (RET)
- [ ] Unknown opcode → raise `ValueError(f"Unknown opcode {opcode:#06X}")`

### T3: Arithmetic/Logic opcodes (8XY0–8XYE)

- [ ] `8XY0` LD Vx, Vy — Vx = Vy
- [ ] `8XY1` OR — Vx |= Vy
- [ ] `8XY2` AND — Vx &= Vy
- [ ] `8XY3` XOR — Vx ^= Vy
- [ ] `8XY4` ADD — Vx += Vy; VF = 1 if carry else 0; Vx &= 0xFF
- [ ] `8XY5` SUB — VF = 1 if Vx > Vy else 0; Vx -= Vy; Vx &= 0xFF
- [ ] `8XY6` SHR (modern) — VF = Vx & 1; Vx >>= 1
- [ ] `8XY7` SUBN — VF = 1 if Vy > Vx else 0; Vx = Vy - Vx; Vx &= 0xFF
- [ ] `8XYE` SHL (modern) — VF = (Vx >> 7) & 1; Vx = (Vx << 1) & 0xFF

### T4: Flow control opcodes

- [ ] `1NNN` JP — PC = NNN
- [ ] `2NNN` CALL — stack[SP] = PC; SP += 1; PC = NNN; raise RuntimeError if SP >= 16
- [ ] `00EE` RET — SP -= 1; PC = stack[SP]; raise RuntimeError if SP < 0
- [ ] `BNNN` JP V0 (modern) — PC = NNN + V[0]

### T5: Skip opcodes

- [ ] `3XNN` SE Vx, byte — if Vx == NN: PC += 2
- [ ] `4XNN` SNE Vx, byte — if Vx != NN: PC += 2
- [ ] `5XY0` SE Vx, Vy — if Vx == Vy: PC += 2
- [ ] `9XY0` SNE Vx, Vy — if Vx != Vy: PC += 2

### T6: Register/memory opcodes

- [ ] `6XNN` LD Vx, byte — Vx = NN
- [ ] `7XNN` ADD Vx, byte — Vx = (Vx + NN) & 0xFF
- [ ] `ANNN` LD I, addr — I = NNN

### T7: DRW — sprite drawing (DXYN)

- [ ] VF = 0
- [ ] For each row 0..n-1: read `memory[I + row]`
- [ ] For each col 0..7: if bit set, XOR pixel at `((Vx+col)%64, (Vy+row)%32)`
- [ ] If pixel flips from 1→0: VF = 1
- [ ] Modifies `state.display_buffer` directly

### T8: Timer/Key opcodes

- [ ] `FX07` LD Vx, DT — Vx = delay_timer
- [ ] `FX15` LD DT, Vx — delay_timer = Vx
- [ ] `FX18` LD ST, Vx — sound_timer = Vx
- [ ] `FX0A` LD Vx, K — set `state.wait_key = True`, `state.wait_key_reg = X`; do NOT advance PC

### T9: Memory access opcodes

- [ ] `FX1E` ADD I, Vx — I += Vx
- [ ] `FX29` LD F, Vx — I = FONT_START + Vx * FONT_SET_BYTE_HEIGHT
- [ ] `FX33` LD B, Vx — BCD(Vx) → memory[I], memory[I+1], memory[I+2]
- [ ] `FX55` LD [I], Vx (modern) — copy V[0..x] to memory[I..I+x]; I unchanged
- [ ] `FX65` LD Vx, [I] (modern) — copy memory[I..I+x] to V[0..x]; I unchanged

### T10: Key detection opcodes

- [ ] `EX9E` SKP Vx — if key_state[Vx] is True: PC += 2
- [ ] `EXA1` SKNP Vx — if key_state[Vx] is False: PC += 2

### T11: Random

- [ ] `CXNN` RND Vx, byte — Vx = random.randint(0, 255) & NN

### T12: `execute()` — batch loop

- [ ] Loop `cycles` times: fetch → decode_and_execute
- [ ] After each instruction, check PC bounds; raise `IndexError` if OOB
- [ ] Stack overflow (SP >= 16) → raise `RuntimeError`

---

## Acceptance Criteria

- [ ] All 35 opcodes listed in detailed-design §4.3 table implemented
- [ ] Each opcode unit-tested with known initial state → known final state
- [ ] CLS clears display_buffer (all False); DRW sets correct pixels
- [ ] `8XY6`/`8XYE` shift Vx in place (modern quirk)
- [ ] `FX55`/`FX65` do NOT increment I (modern quirk)
- [ ] Unknown opcode raises `ValueError`
- [ ] Stack overflow raises `RuntimeError`
- [ ] ruff check + format pass
- [ ] mypy strict pass
