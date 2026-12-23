---
id: SKY-004
title: Refuse clicks on Confirm and Allow that a program sent
repo: PycKamil/skyfall
base_commit: 77aa1bae45d7a5633ea861fe3c9aebf1146b39dc
reference_commit: b26bde329fa161cbbdd86bd3b7627c70f6bf914f
kind: replay
difficulty: medium
status: ready
verified: false
priority: P1
language: swift
estimated_minutes: 45
targets: [SkyfallCore, SkyfallApp, SkyfallSession]
tags: [security, cgevent, confirmation, appkit]
blocked_by: "Swift 6.4+ toolchain (Mac is on macOS 27.3.1 as of 23/12/2026; Swift version to confirm)"
oracle:
  type: swift-test
  apply: reference-test-diff
  test_paths:
    - swift/Tests/SkyfallSessionTests/LiveControlTests.swift
    - swift/Tests/SkyfallSessionTests/PermissionTests.swift
  test_filter: "LiveControlTests|PermissionTests"
  timeout_minutes: 25
  max_diff_lines: 220
expected_files:
  - swift/Sources/SkyfallApp/App.swift
  - swift/Sources/SkyfallApp/Views.swift
  - swift/Sources/SkyfallSession/LiveControl.swift
  - swift/Sources/SkyfallSession/LiveInput.swift
  - swift/Sources/SkyfallSession/RealSession.swift
---

## Prompt

Skyfall's Confirm and Allow buttons trust the CoreGraphics event source state to decide whether a click came from real hardware. A program can choose that state when it posts a synthetic click, so a program allowed to control the mouse could approve a risky step. macOS fills in the sender's process id itself (`eventSourceUnixProcessID`), so use it to verify hardware input.

Required changes:

- Extend `TapEvent` with `public var senderPid: Int64`.
  - Its existing `init` gains `senderPid: Int64 = 0` between `sourceStateID` and `keyCode`.
  - Add `public init(_ event: CGEvent, type: CGEventType)` that reads location, user data, source state, sender PID (`eventSourceUnixProcessID`), key code for key events, auto-repeat for key-down, and timestamp.
  - `isHardware` must now require `!isSkyfallEvent`, `sourceStateID == SKYFALL_HID_EVENT_SOURCE_STATE`, **and** `senderPid == 0`. A forged event with `senderPid != 0` must still count as physical takeover input.
- `CGEventTapMonitor` must build tap events with the new `TapEvent(_:type:)` initializer.
- `HardwareConfirmNSView` must use `TapEvent(_:type:)` to decide whether a mouse click or key press is hardware. When a mouse click is refused as non-hardware, call a new static callback `HardwareConfirmNSView.refused` instead of accepting the click. Remove the old `isHardware(_:)` helper and `LiveConfirmationGate.isSoftwareEvent(userData:sourceStateID:)`.
- Add `public func reportRefusedClick()` on `RealSession`: if there is an active request waiting for confirmation, send the status text `"That click came from a program. Use the mouse or trackpad itself."`. Wire `HardwareConfirmNSView.refused` to it in `AppDelegate`.

## Oracle notes

Hidden tests are the changes to `swift/Tests/SkyfallSessionTests/LiveControlTests.swift` and `swift/Tests/SkyfallSessionTests/PermissionTests.swift` from `reference_commit`:

- `LiveControlTests` adds `TapEvent(type: .leftMouseDown, senderPid: 4242)` and expects `!LiveConfirmationGate.isHardwareConfirmEvent(forged)` and `forged.isPhysicalTakeoverInput`.
- `PermissionTests` calls `reportConfirmingClick(TapEvent(type: .leftMouseDown, senderPid: 4242))` and expects the permission not to be granted.

Run `swift test --filter "LiveControlTests|PermissionTests"` from `swift/`.

## Why this task

Security-relevant change across three targets: event modeling, CoreGraphics interop, AppKit button handling, and session reporting. Good medium task for careful API compatibility in Swift.

## Environment

Needs Swift 6.4 / macOS 27 SDK per `swift/Package.swift`.
