---
name: strict-ts-lint
description: Use when setting up or porting the strict TypeScript / React lint + format + typecheck pipeline ("npm run check") into a new repo. Includes the custom no-restricted-syntax bans (no Omit, no .then, no try/finally, no IIFE-in-JSX, no window.confirm/alert/prompt, no await import) developed in the nullmega-languages project.
---

# Strict TS / React lint + check pipeline

A single `npm run check` command that runs the full pipeline:

```
oxlint <dir>/ && oxfmt --write <dir>/ && tsc --noEmit && eslint <dir>/ --max-warnings 0 && vitest run
```

This is fast (`oxlint`/`oxfmt` are Rust, gate on cheap checks first) and catches lint, format, types, and tests in one shot. Failures stop the chain so the user sees the earliest cause.

## When to invoke this skill

- The user is starting a new TS/React repo and asks for "the usual setup" or "lint + check" or similar.
- The user mentions porting the lint config from another project.
- The user wants to "tighten up" or "lock down" code quality in an existing repo and asks for opinions on what to enforce.
- Any time you'd otherwise hand-roll an `eslint.config.js` for a TS/React project.

If the user only asks for ESLint (without the format/typecheck/test pipeline), still recommend the full `check` chain — the value comes from running them together.

## What to install

```
npm i -D \
  @eslint/js typescript-eslint eslint-plugin-react-hooks eslint-plugin-unicorn \
  eslint oxlint oxfmt vitest typescript
```

Add to `package.json` scripts (adjust the directory if it isn't `src/`):

```json
"check": "oxlint --react-plugin src/ && oxfmt --write src/ && tsc --noEmit && eslint src/ --max-warnings 0 && vitest run",
"test": "vitest run"
```

Drop in `eslint.config.js` (copy verbatim from `eslint.config.js` next to this file). Adjust the `files: ["src/**/*.ts", "src/**/*.tsx"]` glob in the second block if the source directory differs.

## The custom rules — why each ban exists

These are the lessons-learned bans built into `no-restricted-syntax`. Don't drop any of them without thinking; each has a real bug or workflow it prevents.

| Pattern banned | Why | What to do instead |
|---|---|---|
| `await import()` | Dynamic imports tank tree-shaking and create runtime split-point bugs that are invisible in tests. | Static `import` at the top of the file. |
| `.then()` chains | Mixing `.then` and `async/await` produces unreadable control flow and traps where return values silently get unwrapped or rewrapped. | `await` everywhere. For fire-and-forget: `void (async () => { ... })()`. |
| `try { } finally { }` | The finally block runs in both paths anyway; statements after the try/catch are clearer and don't trip linters that don't know about finally. | Put cleanup after the try/catch block. |
| `Omit<>` (type ref and extends) | `Omit<>` silently fails to narrow when the base type changes (typo'd key still typechecks). Refactors don't catch it. | Define an explicit base type that other types `extends`. |
| IIFE inside `JSXExpressionContainer` | `{(() => { … })()}` blocks defeat React's render predictability, fail strict-mode hooks check, and are usually masking a missing helper component. | Extract a named component, or compute the value above the `return` statement. |
| `window.confirm/alert/prompt` and bare `confirm/alert/prompt` globals | Native browser dialogs can't be styled, break test infra, ignore i18n, and break visual consistency. | Use an in-app modal component (e.g. `ConfirmModal`). |

Plus the standard quality-of-life rules: `@typescript-eslint/no-unused-vars` (with `_`-prefix exception), `@typescript-eslint/consistent-type-imports`, `@typescript-eslint/no-floating-promises`, `@typescript-eslint/no-misused-promises` (with `checksVoidReturn.attributes: false` for React onClick patterns), `unicorn/no-nested-ternary`.

## Complementary CLAUDE.md rules

The lint config is one half of the contract; the project's `CLAUDE.md` is the other half. When dropping this skill into a new repo, also propose adding to `CLAUDE.md`:

- **Use zod at every external boundary.** No hand-rolled `typeof x === "string"` validators. Hand-rolled validators rot silently when shapes drift.
- **Don't comment TypeScript interface fields** unless the role is genuinely ambiguous from the name. Comments rot faster than code.
- **Comments are a code smell.** If you reach for a paragraph comment to explain *why*, ask whether the structure is wrong first.
- **`useEffect` is forbidden** unless there's no other option. Event-driven logic belongs in event handlers. Exceptions: document-level listeners, setTimeout chains, browser-side observers — anything where the JSX has no equivalent.
- **Use `undefined` not `null`** for absent/optional values, except when an existing API forces `null`.
- **Use `<Button>` not `<button>`** for actions. Native `<button>` waits for mouseup before firing (~100ms feel-lag). The wrapper fires on mousedown + Enter/Space.
- **Reuse exported types** instead of redeclaring inline unions.
- **One-off scripts live in `scripts/`** as self-contained IIFEs that open IDB directly — not as files paste-able into chat.
- **Tests written BEFORE the change they verify.** Run the test, confirm it FAILS, then change source. After-the-fact tests are tautologies that prove nothing.
- **Delete invalidated tests** when the behavior they were guarding is gone — don't rename them and flip the assertion.
- **Integration tests, not unit tests, are the regression layer.** A unit test on the function you just edited is a tautology.

These behavioral rules are the reason the lint config works in practice — they're what stops people from importing patterns the lint can't statically catch.

## File layout

```
.
├── eslint.config.js     # copy from this skill
├── package.json         # add the `check` and `test` scripts
└── CLAUDE.md            # propose the complementary rules above
```

## Running

After install, the user should be able to run `npm run check` from a fresh checkout and have it complete cleanly (with the natural caveat that an empty project may not have anything to lint or test yet).

## Telemetry of what fails

If the user runs `npm run check` and one of the rules fires:

- **Format failures**: `oxfmt --write` auto-fixes. Re-run.
- **`oxlint` failures**: usually a quick fix the message describes.
- **`tsc` failures**: type errors — fix the code, don't disable strictness.
- **`eslint` failures**: this is where the custom no-restricted-syntax bans surface. The message tells the user what to do instead — follow it.
- **Test failures**: actual test failures. Don't add `it.skip` to make them pass.

Never `--no-verify`, `// eslint-disable`, `@ts-ignore`, or `expect.anything()` your way out of a real failure surfaced by this pipeline. The whole point is to catch the things they hide.
