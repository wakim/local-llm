---
id: SKY-005
title: Do not click after a stop while the pointer is still moving
repo: PycKamil/skyfall
base_commit: a67b492ade302337f014a4322dc86ddbcbe1a814
reference_commit: e2747c6afd276813b0fdc256c44420e3b12e6a56
kind: replay
difficulty: hard
status: ready
verified: false
priority: P2
language: swift
estimated_minutes: 60
targets: [SkyfallSession]
tags: [concurrency, cancellation, input, live-loop]
blocked_by: "Swift 6.4+ toolchain (Mac is on macOS 27.3.1 as of 23/12/2026; Swift version to confirm)"
oracle:
  type: swift-test
  apply: reference-test-diff
  test_paths:
    - swift/Tests/SkyfallSessionTests/LiveControlTests.swift
    - swift/Tests/SkyfallSessionTests/LiveLoopTests.swift
  test_filter: "LiveControlTests|LiveLoopTests"
  timeout_minutes: 30
  max_diff_lines: 260
expected_files:
  - swift/Sources/SkyfallSession/LiveInput.swift
  - swift/Sources/SkyfallSession/RealSession.swift
---

## Prompt

Before clicking, Skyfall glides the pointer to its target over several short steps (about 80 ms). A stop or a user takeover during that glide is only checked after the action, so the click still lands. The same timing gap exists for typing after clicking a field and for opening a URL after the browser has started.

Fix the live action path so a stop or takeover interrupts a step before it completes:

1. In `LiveInputController`, let pointer movement and clicking observe a cancellation predicate:
   - `@discardableResult public func easeMouseTo(_ point: CGPoint, while goesOn: () -> Bool = { true }) -> Bool`
   - `@discardableResult public func click(at point: CGPoint, while goesOn: () -> Bool = { true }) -> Bool`
   - Keep existing call sites source-compatible through the default argument. With a fake poster, return whether `goesOn()` still holds. With the real poster, stop between glide steps when `goesOn()` becomes false and return `false`; `click` must not post mouse down/up when the glide is interrupted.
2. In `RealSession`, extend `LivePostResult` with an `interrupted` flag and a static `.interrupted` value. Pass the request's execution generation into `performLiveAction`, build a `goesOn` check that is false when the request is cancelled, paused, or superseded by a newer generation, and:
   - skip the actual click, text typing or URL open when interrupted during the glide/after the field click;
   - treat an interrupted step as `.stopped` when cancelled, `.paused` when paused, or `.superseded` when the generation changed; do not advance the plan index or action count, so Resume performs the step again.
3. Do not change the user-facing semantics of normal steps.

## Oracle notes

Hidden tests are the changes to `swift/Tests/SkyfallSessionTests/LiveControlTests.swift` and `swift/Tests/SkyfallSessionTests/LiveLoopTests.swift` from `reference_commit`.

- `LiveControlTests` extends `RecordingPoster` with an `onMove` hook, adds `stopDuringPointerMovement` (stop during glide -> no mouseDown, response `.cancelled`) and `takeoverDuringPointerMovement` (physical takeover during glide -> no click, paused; Resume -> one click and `.completed`).
- `LiveLoopTests` gates the fake model so the spoken-stop test does not race the first click.

Run `swift test --filter "LiveControlTests|LiveLoopTests"` from `swift/`.

## Why this task

Hard concurrency and timing task: cancellation tokens, generation counters, async actor boundaries and test doubles. Strong discriminator for models doing agentic coding on real code.

## Environment

Needs Swift 6.4 / macOS 27 SDK per `swift/Package.swift`. Uses the fixture harness; no real model or screen access required for the hidden tests.
