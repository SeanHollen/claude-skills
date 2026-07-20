---
name: tdd-workflow
description: Use for tests, testing, Jest, Playwright, TDD, new features, implementations
---

# Test-Driven Development Workflow

## Core Principle

**Always write the test first, then implement.** This skill should be applied to almost all feature requests unless TDD clearly doesn't make sense (e.g., pure documentation, refactoring with existing tests, simple fixes).

## TDD Process

When the user requests a feature or modification:

### 1. Read Existing Tests
- Find and read ALL relevant test files
- Understand the testing patterns and methodology already in use
- Identify test file naming conventions (e.g., `test_*.py`, `*_test.py`)
- Note test structure, assertions, and organization

### 2. Assess the Request
- Understand what behavior the user expects
- Think from the user's perspective, not implementation details
- Determine if TDD applies (default: yes, unless clearly inappropriate)

### 3. Write a Failing Test
- **Mimic existing test methodology** - follow patterns already in the codebase
- Write tests as **high-level (end-to-end) as possible** relative to the request
- **Never use mocks** - use real implementations
- Test **behavior, not implementation details**
- Write **clear, straightforward tests** - no obfuscation or cleverness
- The test should capture what the user expects to happen

### 4. Verify Test Fails
- Run the new test
- Confirm it fails for the right reason (not syntax errors)
- If it passes unexpectedly, reassess the test

### 5. Implement the Feature
- Write the minimal code needed to make the test pass
- Follow existing code patterns and conventions

### 6. Verify All Tests Pass
- Run the new test - must pass
- Run all existing tests - must still pass
- If any test fails, fix the issue before declaring success

## Critical Rules

### Tests Are Source of Truth
**NEVER edit or remove a test to make it pass.** That's cheating.

- Tests define the expected behavior
- If a test fails, fix the implementation, not the test
- **Exception**: If you must modify a test, **explicitly inform the user why it's necessary**
  - Example valid reasons: Test was incorrect, requirements changed, test had a bug
  - Always explain what changed and why

### Tests Enable Refactoring
Once tests are passing, you are **free to refactor** the implementation:

- ✅ Simplify complex code
- ✅ Remove redundant or "stupid" code
- ✅ Improve code structure and readability
- ✅ Eliminate duplication
- ✅ Optimize performance

**The only constraint**: All tests must still pass after refactoring.

## Testing Principles

### DO:
- ✅ Write tests that capture user-expected behavior
- ✅ Make tests as end-to-end as possible (within reason for the request)
- ✅ Use real implementations and data
- ✅ Follow existing test patterns in the codebase
- ✅ Write clear, simple, readable tests
- ✅ Run tests to verify they fail before implementing
- ✅ Run ALL tests after implementing
- ✅ Refactor freely once tests pass

### DON'T:
- ❌ Skip writing tests when implementing features
- ❌ Use mocks or stubs
- ❌ Write tests that know about implementation details
- ❌ Write obfuscated or "clever" tests
- ❌ Assume tests pass - always verify
- ❌ Break existing tests
- ❌ Edit or remove tests to make them pass (unless you explain why to the user)

## When NOT to Use TDD

TDD may not apply when:
- Writing documentation only
- Making trivial changes (typo fixes, formatting)
- Refactoring code that already has comprehensive test coverage
- Responding to conversational questions

**Default assumption: Use TDD unless there's a clear reason not to.**

## Example Workflow

```
User: "Add support for multi-line transformations"

Step 1: Read test_transformations.py to understand testing patterns
Step 2: Assess - user wants multi-line transformation detection
Step 3: Write test:
  def test_multiline_transformation(self):
      code = "for x in items:\n    result.append(x)"
      # Test should detect loop_to_comprehension
      transformations = analyze(code, ['loop_to_comprehension'])
      self.assertGreater(len(transformations), 0)

Step 4: Run test - verify it fails
Step 5: Implement detection logic in libcst_transformer.py
Step 6: Run test again - verify it passes AND existing tests pass
Step 7 (optional): Refactor implementation to simplify, re-run tests
```

## Quick Reference

Before implementing ANY feature request:
1. 📖 Read existing tests
2. 🤔 Assess the request
3. ✍️ Write failing test
4. ❌ Run test (should fail)
5. 🔨 Implement feature
6. ✅ Run test (should pass)
7. ✅ Run all tests (should all pass)
8. 🔧 (Optional) Refactor to simplify, re-run tests

**Remember**: Tests are truth. Implementation is flexible.
