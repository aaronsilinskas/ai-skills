---
name: code-quality
description: "Quality bar for production source: readability, right-sized optimization, public-API discipline, type coverage. Use to review a file or function against this bar; code-review owns reviewing a branch's diff."
argument-hint: "file or function to review"
---

# Code Quality

The quality bar for implementation code. Tests have `test-quality`, comments have `comments-backpressure`, and module shape has `codebase-design`.

The project's own standards files, glossary and ADRs extend this bar and override it on any conflict.

## Extract Every Copy

When code extracts or shares a helper, search for near-copies of its body left in place, and flag each one. The extraction is unfinished until every copy calls the helper: a copy left behind drifts, and the next fix to the helper misses it.

## Type Coverage

Type hints (or the language's equivalent) are required for all function and method parameters and return values. Use narrowly-scoped exceptions only when a concrete constraint makes precise typing impractical, and even then annotate with the best available fallback and note *why* precise typing isn't possible at that location.

## Embedded Targets

The guidance above is general. Call the Skill tool with "embedded-python" when the target is embedded: CircuitPython, MicroPython, or a hot path on constrained hardware, even when the user doesn't name the platform.

## Checklist

- [ ] The project's standards files, glossary and relevant ADRs read and applied
- [ ] Readability preserved; optimizations confined to where a real constraint demands them
- [ ] No reaching into another module's private state. Only the public interface is used, or a deliberate interface expansion.
- [ ] Every near-copy of an extracted or shared helper calls the helper
- [ ] All function/method parameters and return types annotated (except documented, justified edge cases)
- [ ] `embedded-python` applied when the target is embedded
