---
name: embedded-python
description: "Embedded Python rules for microcontrollers. Use when writing or reviewing CircuitPython or MicroPython, or code for constrained hardware where allocations and GC pauses matter, such as per-frame loops, even when the platform isn't named."
argument-hint: "file or function to write or review"
---

# Embedded Python (CircuitPython / MicroPython)

Rules for Python on microcontrollers and other constrained hardware, where GC pauses, allocations and CPU limits matter. Where they conflict with the general `code-quality` bar, these win. On a hot path they also win over `codebase-design`'s "return results, don't produce side effects": mutate state in place, and test it by asserting the public state after the call. Cold paths keep following `codebase-design`.

## Hot Path Definition

A hot path is any code that executes many times per second in a tight loop, where even small per-iteration costs compound into GC pressure or visible stutter. Common examples include:

- Animation update loops that run every frame (e.g., 30-60 times per second)
- Per-pixel sampling functions that run for every pixel on every frame

Everything else (construction, one-time initialization) is a cold path and can use normal Python patterns freely.

## Memory Rules (Hot Paths)

**Never allocate inside a hot path** unless genuinely unavoidable:

```python
# Bad: allocates a list every frame
def update(self, state, timer):
    values = [x * 2 for x in self.buffer]  # comprehension allocates

# Good: mutate in place
def update(self, state, timer):
    for i in range(len(self.buffer)):
        self.buffer[i] = self.buffer[i] * 2
```

Specific patterns to avoid in hot paths:

- List/dict/set literals or comprehensions
- `lambda` or closure creation
- Object instantiation (`Foo(...)`)
- String formatting (`f"..."`, `"".join(...)`)
- Exception raising for control flow

## Loop Rules (Hot Paths)

Always use plain `for` loops. List comprehensions and generator expressions allocate:

```python
# Bad
total = sum(x for x in buffer)

# Good
total = 0.0
for i in range(len(buffer)):
    total += buffer[i]
```

Keep branch logic minimal inside loops. Pre-compute bounds and constants outside the loop:

```python
# Pre-compute outside the loop
inv_span = 1.0 / span
lower = padding
upper = 1.0 - padding

# Lean inner loop
for i in range(pixel_count):
    pos = i / pixel_count
    if pos < lower or pos > upper:
        out[i] = 0.0
    else:
        out[i] = shape_func((pos - lower) * inv_span)
```

## Floating Point Rules

Avoid repeated expensive computations. Hoist constants out of loops and cache `math.*` calls:

```python
# Bad: recomputes tau every pixel
def shape(position):
    return math.sin(freq * position * 2.0 * math.pi)

# Good: capture tau once at definition time
tau = 2.0 * math.pi
def shape(position):
    return math.sin(freq * position * tau)
```

Prefer multiply over divide when the denominator is fixed. In hot paths, always use `x * x` instead of `x ** 2`. The `**` operator has meaningful overhead on embedded devices even with compile-time constant exponents.

## CircuitPython and MicroPython Compatibility

This skill targets the **latest stable releases** of CircuitPython and MicroPython. Flag a feature as unavailable only when those releases lack it.

Minimize and isolate CircuitPython-specific dependencies so the same code can run on MicroPython and other environments. Avoid scattering platform-specific imports or calls throughout modules; contain them at the boundary.

**Built-in generic subscripts are supported:**

`list[X]`, `dict[K, V]`, `tuple[X, ...]`, and `X | Y` union syntax work at runtime in latest releases. Use them freely in annotations, with no string quoting or import guard needed.

**Guard `typing` and `collections.abc` imports with `TYPE_CHECKING`:**

Advanced `typing` constructs and `collections.abc` abstractions are still absent or incomplete. Import them for the type checker only, under a module-level `TYPE_CHECKING = False`. This is the one sanctioned form:

```python
from __future__ import annotations

TYPE_CHECKING = False
if TYPE_CHECKING:
    from collections.abc import Callable
    from typing import Any
```

Define `TYPE_CHECKING` in the module rather than importing it, since `typing` is absent on the device. The device skips the block and never attempts the import, while type checkers treat the name as true and check the guarded imports. A `try:` around these imports is not used, because it still attempts the import on every boot.

Guarded names appear only inside annotations, since they are unbound at runtime. A module whose annotations name one starts with `from __future__ import annotations`. CircuitPython and MicroPython never evaluate annotations, but CPython before 3.14 evaluates them eagerly, so host-side tests would hit an unbound name. CircuitPython builds `__future__` in; on MicroPython, install it from micropython-lib (`mip install __future__`).

**Break long strings with an explicit `+`:**

mpy-cross rejects adjacent string literals split across lines, so a long string written that way fails to compile for the board even though CPython accepts it. Join the pieces with `+` inside parentheses instead:

```python
raise ValueError(
    f"audio pin {name} is not a pin on this board; "
    + "name one of the board pins listed in the config"
)
```

A linter can enforce this: ruff's ISC002 with `allow-multiline = false` rejects the split form.

**Module count matters.** Import cost is paid at startup on-device. Keep related logic in the same file rather than splitting into many small modules when startup latency is a concern.

**Still unavailable on latest CircuitPython / MicroPython:**

- `dataclasses`
- `collections.defaultdict`, `functools`, `itertools`
- `typing.TypeVar`, `typing.TypeAlias`, `typing.Protocol`, `typing.Generic`
- `collections.abc` (most abstractions including `Callable`)
- Large standard library modules

**Generics are checker-only subclasses:**

The device can't run `Generic`, so put the one implementation in a plain runtime class. Under `if TYPE_CHECKING:`, declare the generic as a subclass of it that re-declares only the signatures naming the type parameter. Under `else:`, bind the public name to the runtime class:

```python
class _SlotBase:
    def __call__(self, state: State) -> object: ...  # the real body


if TYPE_CHECKING:
    from typing import Generic, TypeVar

    T = TypeVar("T")

    class Slot(_SlotBase, Generic[T]):
        def __call__(self, state: State) -> T: ...

else:
    Slot = _SlotBase
```

Never put the implementation under `else:`. Type checkers treat that branch as unreachable and don't check it, so the real code would go unchecked.

**Annotate hardware handles with their stub type:**

Annotate a handle (a pin, bus, `pulseio.PulseIn`, `rp2pio.StateMachine`, a driver object) with its stub type, never `object`, so the checker sees what is called on it. Import the type under `if TYPE_CHECKING:`, so the device pays nothing at runtime:

```python
TYPE_CHECKING = False
if TYPE_CHECKING:
    import pulseio


class PulseReader:
    def __init__(self, pulsein: pulseio.PulseIn) -> None: ...
```

Quote the annotation when the module has no `from __future__ import annotations`. A port that only passes a handle through, without using it, types it with a checker-only `Any` alias declared under `if TYPE_CHECKING:`, which each adapter narrows to the real type.

Prefer explicit, simple data structures (`list`, `dict`, plain classes with `__slots__`) over convenience wrappers.

## Type Hint Exceptions

Embedded targets often hit the concrete constraints behind the exceptions in `code-quality`'s Type Coverage section, for example:

- Board/runtime-provided objects that have incomplete or incorrect stubs
- CircuitPython-specific APIs where stub types conflict with known runtime behavior
- Dynamic callback/plugin-style call sites where strict callable signatures are not representable without harming portability

**Stub defects:** when a library's stubs (such as `circuitpython-stubs`) are wrong about a call the firmware accepts, or incomplete, lacking a pin, board attribute or other name the firmware provides, file an issue upstream first, giving the binding's source file and line, the wrong or missing signature or name with its correction, and evidence that the firmware accepts the call or provides the name. Then suppress the error at the call site with a scoped ignore (`# type: ignore[code]`, or `# pyright: ignore[rule]`) and a reason comment that links that issue:

```python
# Stub defect: the stubs mark WaveFile's buffer required, but the firmware
# treats it as optional. https://github.com/adafruit/circuitpython/issues/<n>
wave = audiocore.WaveFile(f)  # type: ignore[call-arg]
```

The link makes the ignore honest and lets it go once the fixed stubs ship: the version bump that brings them reports the ignore as unused, so it is removed. Never patch or shadow the stub with a local copy, which hides the defect from upstream and drifts from every later stub release. An ignore for a stub defect with no linked upstream issue fails review.

## Class-Level Constants

Annotate all class-level constants with `Final` to prevent accidental reassignment. Omit the type parameter, since Pylance infers it from the assigned value:

```python
from __future__ import annotations

TYPE_CHECKING = False
if TYPE_CHECKING:
    from typing import Final

class MyConfig:
    MAX_PIXELS: Final = 117
    DEFAULT_BRIGHTNESS: Final = 0x33
```

`Final` is part of the standard `typing` module and is respected by Pylance, mypy, and Pyrefly. The import goes under the `TYPE_CHECKING` guard described above. Write the annotation bare, as above.

## State Object Lifecycle

Initialize state once and mutate in place on every subsequent frame. Use a guard to distinguish first-run from update:

```python
def update(self, state, timer):
    if state is None:
        state = _Data(self.buffer_count)  # allocate once
    # mutate in place, no allocation
    state.phase = (state.phase + 1) % self.period
    return state
```

## `__slots__` for State Objects

Use `__slots__` on objects that are created per-instance and live for the duration of the animation. This lowers per-instance memory and speeds attribute access:

```python
class _Data:
    __slots__ = ("offset", "buffer", "phase")

    def __init__(self, buffer_count: int):
        self.offset = 0.0
        self.buffer = [0.0] * buffer_count
        self.phase = 0
```

## Checklist

- [ ] No list/dict/set allocation inside hot-path loops
- [ ] No comprehensions in hot paths, only plain `for` loops
- [ ] No exceptions used for control flow
- [ ] Constants and math calls hoisted outside inner loops
- [ ] State objects initialized once via a guard, mutated in place on subsequent frames
- [ ] `__slots__` used on long-lived per-instance state objects
- [ ] `typing` and `collections.abc` imports only under `TYPE_CHECKING = False` / `if TYPE_CHECKING:`, never in a `try:` (advanced constructs such as `TypeVar`, `Protocol` and `Callable` are still absent from latest releases)
- [ ] Modules whose annotations name a guarded import start with `from __future__ import annotations`
- [ ] Class-level constants annotated with `Final` (unquoted, no type parameter; import under `if TYPE_CHECKING:`)
- [ ] No imports from unavailable stdlib modules
- [ ] Long strings joined with `+` inside parentheses, never adjacent literals split across lines
- [ ] Generics declared only under `if TYPE_CHECKING:` as subclasses of a runtime class; no implementation under `else:`
- [ ] Hardware handles annotated with their stub type, imported under `if TYPE_CHECKING:`, never `object`
- [ ] Every stub-defect ignore is scoped to its error code and links an upstream issue; no local copy of a stub
