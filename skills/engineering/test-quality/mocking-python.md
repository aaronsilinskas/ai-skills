# Mocking in Python

## Typing fakes

When a type checker covers the tests, a fake handed to production code must
type-check as the real thing. Each case below has one pattern, so the tests
type-check without a test-only `Protocol` or a stray `cast`:

- **A fake of a class the project owns subclasses the real base**, overriding
  only what the test needs. When the base's signature changes, the checker
  flags the fake, but only if its overrides are annotated: mypy skips
  unannotated ones unless it runs with `--strict`. Don't `cast` it, and don't
  add a production `Protocol` for the test's sake.
- **A fake of a third-party type gets one typed cast helper**, beside the fake.
  The helper is the only place the fake is passed off as the real type, and
  call sites use it. For a module that exists only as type stubs, so the test
  can't import it, name the type as a string:

  ```python
  def as_serial(fake: FakeSerial) -> "serial.Serial":
      return cast("serial.Serial", fake)
  ```

  When the test also asserts on the fake's own state, keep the fake-typed name
  and cast only at the handoff: `Transport(as_serial(port))`, then
  `assert port.written == ...`. The checker doesn't check that the fake has
  the real type's shape, so a missing method fails at runtime instead.
- **Narrow a union or `Optional` with `assert`**: `assert x is not None` or
  `assert isinstance(x, T)`, not `cast` or `# type: ignore`. A wrong variant
  then fails with a clear assertion instead of an `AttributeError`.

Tests run on CPython, so they import `cast` and `TYPE_CHECKING` from `typing`,
even when the code under test defines its own for a runtime that lacks
`typing`.
