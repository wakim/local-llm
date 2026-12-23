---
id: SKY-006
title: Ignore held Escape key repeats when stopping a request
repo: PycKamil/skyfall
base_commit: 5814c71890ef36c8efbbbbd902f933e4252ff789
reference_commit: 1a5bb86b6e993d0603872fc603beb7f4dab82914
kind: replay
difficulty: easy
status: ready
verified: false
priority: P2
language: swift
estimated_minutes: 25
targets: [SkyfallApp, SkyfallSession]
tags: [input, keyboard, cgevent, appkit]
blocked_by: "Swift 6.4+ toolchain (Mac is on macOS 27.3.1 as of 23/12/2026; Swift version to confirm)"
oracle:
  type: swift-test
  apply: reference-test-diff
  test_paths:
    - swift/Tests/SkyfallSessionTests/LiveControlTests.swift
  test_filter: LiveControlTests
  timeout_minutes: 20
  max_diff_lines: 160
expected_files:
  - swift/Sources/SkyfallApp/App.swift
  - swift/Sources/SkyfallSession/LiveInput.swift
  - swift/Sources/SkyfallSession/RealSession.swift
---

## Prompt

Pressing Esc closes Skyfall's text field over a paused request. If the user holds Esc a little longer, the key-repeat events reach the app in front and are treated as another Esc, which stops the request. Only a new press should stop a request; key repeats must be ignored.

Implement:

- Add `public var isRepeat: Bool` to `TapEvent`, defaulting to `false` in its initializer (place the parameter after `keyCode` and before `timestampMs`, preserving all existing defaults).
- In `CGEventTapMonitor`, set `isRepeat` from `keyboardEventAutorepeat` for key-down events (nonzero means repeat).
- In `RealSession`'s physical-key handling for Escape, stop the request only when `!event.isRepeat`; repeats must not call `globalStop()` even when the text field has just closed.
- In `AppDelegate`'s global and local event monitors for the Esc key, ignore key-down events where `event.isARepeat` is true.

Do not change hold-to-talk handling or ordinary single-press Esc behavior.

## Oracle notes

Hidden test is the change to `swift/Tests/SkyfallSessionTests/LiveControlTests.swift` from `reference_commit`: `heldEscape` pauses a request by typing, presses Esc, closes the field, fires three repeat key-down events (`isRepeat: true`) and expects the request to stay paused; a fresh physical Esc press then cancels it. Run `swift test --filter LiveControlTests` from `swift/`.

## Why this task

Small, focused bug fix across event modeling and two targets. Fast easy task that checks careful default-parameter API changes in Swift.

## Environment

Needs Swift 6.4 / macOS 27 SDK per `swift/Package.swift`.
