# Task backlog

> Status: on hold. The skyfall cards were cancelled on 2026-12-24 (T07) and are not part of the [model-selection matrix](../plans/2026-12-24-model-selection.md#test-matrix), which uses RT-01..RT-06 in `scripts/fixtures/real-tasks/`.

Backlog of real coding tasks used to test local models with deterministic oracles (see [model validation](../guides/model-validation.md)). Each card describes one self-contained task on a real repository at a pinned commit.

The backlog starts with [PycKamil/skyfall](https://github.com/PycKamil/skyfall), a local-first macOS computer-use agent written in Swift (MIT). Its commits are small, focused, and already carry unit tests, which makes them good replay tasks.

## Layout

```
docs/backlog/
  README.md
  tasks/
    skyfall/
      SKY-001-whole-word-corrections.md
      SKY-002-single-instance.md
      SKY-003-page-in-front.md
      SKY-004-refuse-synthetic-confirm.md
      SKY-005-stop-during-pointer-glide.md
      SKY-006-ignore-escape-repeat.md
```

One card per file, named `<ID>-<slug>.md`. IDs are stable; the prefix is the repository (`SKY` for skyfall).

## Card format

Markdown with YAML frontmatter, so both humans and a future runner script can read it.

| Field | Required | Meaning |
| --- | --- | --- |
| `id` | yes | Stable task ID, e.g. `SKY-001`. |
| `title` | yes | One-line summary. |
| `repo` | yes | GitHub repository in `owner/name` form. |
| `base_commit` | yes | Full SHA the candidate checks out. |
| `reference_commit` | replay only | Full SHA of the real upstream solution. Grading only; never shown to the model. |
| `kind` | yes | `replay` (undo a real commit), `issue` (from a tracker issue), `feature` or `bugfix`. |
| `difficulty` | yes | `easy`, `medium` or `hard`. |
| `status` | yes | `draft`, `ready`, `done` or `dropped`. |
| `verified` | yes | `true` only after base fails and reference passes on the runner. |
| `language` | yes | Main language. |
| `targets` | no | Packages/targets expected to change. |
| `priority` | no | `P0`, `P1` or `P2`. |
| `estimated_minutes` | no | Rough human estimate for one attempt. |
| `tags` | no | Short lowercase tags. |
| `oracle` | yes | How pass/fail is decided (see below). |
| `expected_files` | no | Files the reference changed; for graders, not shown to the model. |
| `blocked_by` | no | Environment or dependency blocker. |

### Oracle fields

```yaml
oracle:
  type: swift-test
  apply: reference-test-diff   # extract hidden tests from the reference commit
  test_paths:                  # paths to take from reference_commit
    - swift/Tests/SkyfallCoreTests/WholeWordCorrectionTests.swift
  test_filter: WholeWordCorrectionTests
  timeout_minutes: 15
  max_diff_lines: 120
```

- `type`: how to run the check (`swift-test` for now).
- `apply`: `reference-test-diff` means the runner takes `git diff <base_commit> <reference_commit> -- <test_paths...>` from a trusted clone of the upstream repository and applies it to the candidate tree before running tests. `custom-tests` and `issue-tests` are reserved for future non-replay cards.
- `test_filter`: argument passed to `swift test --filter`.
- `timeout_minutes`: maximum time for the hidden test run.
- `max_diff_lines`: soft ceiling on the candidate diff; a larger diff is flagged for review rather than auto-failed.

### Card body

1. `## Prompt` — the exact text given to the model. It must be self-contained: repo context, desired behavior, and any public API names that hidden tests compile against. No solution hints, no commit hashes.
2. `## Oracle notes` — what the hidden tests check and how they run. Grader-only.
3. `## Why this task` — the skill it exercises and why it is a good test.
4. `## Environment` — prerequisites and known constraints on the runner.

Never give the model anything outside `## Prompt`: `reference_commit`, `expected_files`, oracle notes and tags are spoilers.

## Running a task (manual)

1. Create a clean checkout at `base_commit` with **no later history and no remote**, so the model cannot read the reference commit:

   ```sh
   git init skyfall-task && cd skyfall-task
   git fetch --depth 1 https://github.com/PycKamil/skyfall.git <base_commit>
   git checkout FETCH_HEAD
   git switch -c task
   ```

2. Give the model only the card's `## Prompt` inside that checkout, using the same agent and limits for every model.
3. Grade in a separate copy. Extract hidden tests from a trusted upstream clone (where `reference_commit` exists):

   ```sh
   git diff <base_commit> <reference_commit> -- <test_paths...> > hidden.patch
   git apply hidden.patch
   cd swift && swift test --filter "<test_filter>"
   ```

4. Record the trial in [real-tasks.md](../benchmarks/results/real-tasks.md) (pass/fail, wall time, tokens, model/config, raw trace path). Three trials per task.

## Status and verification

- `ready`: card, prompt, base commit and oracle are pinned.
- `verified`: on the runner, base + hidden tests fail and base + reference fix + hidden tests pass.
- `done`: model trials recorded.

All current skyfall cards are `ready` but `verified: false`. Skyfall's `swift/Package.swift` requires Swift tools 6.4 and macOS 27+. The Mac is on macOS 27.3.1 (23/12/2026), but its Swift toolchain was still 6.3.3 at the last check. They can be verified once Xcode 27+ (or a Swift 6.4 toolchain) is installed on the Mac.
