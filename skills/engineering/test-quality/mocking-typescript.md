# Mocking in TypeScript

## `jest.mock` factories are hoisted

`jest.mock(...)` calls are hoisted above imports by Babel/ts-jest, before any
local variables are initialized. A factory that reads a local variable as soon
as it runs throws `ReferenceError: Cannot access '...' before initialization`.
Read the variable later instead, inside a function that the test calls.

```typescript
const mockClient = { charge: jest.fn() };

// WRONG: reads `mockClient` when the factory runs, before it is initialized
jest.mock("./stripe-client", () => ({ client: mockClient }));

// RIGHT: reads `mockClient` only when the code under test calls StripeClient()
jest.mock("./stripe-client", () => ({ StripeClient: () => mockClient }));
```

Babel also refuses to compile a factory that names an outside variable, unless
the name starts with `mock`. The prefix only turns off that check: it doesn't
make an early read safe.

If the factory must read a local at once, use `jest.doMock`, which is not
hoisted, and load the code under test after it with `require` or `await import`.
