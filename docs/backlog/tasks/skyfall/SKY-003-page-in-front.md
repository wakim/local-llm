---
id: SKY-003
title: Keep the page an agent opens in front
repo: PycKamil/skyfall
base_commit: b6893e9da9b7c0e16c455b5164959dec4c28b88f
reference_commit: d2a113a713a489c34ab183d18d4faed55594aa91
kind: replay
difficulty: medium
status: ready
verified: false
priority: P2
language: swift
estimated_minutes: 40
targets: [SkyfallApp, SkyfallSession]
tags: [agents, focus, appkit, session]
blocked_by: "Swift 6.4+ toolchain (Mac is on macOS 27.3.1 as of 23/12/2026; Swift version to confirm)"
oracle:
  type: swift-test
  apply: reference-test-diff
  test_paths:
    - swift/Tests/SkyfallAppTests/TypingTests.swift
    - swift/Tests/SkyfallSessionTests/AgentTests.swift
  test_filter: "TypingTests|AgentTests"
  timeout_minutes: 20
  max_diff_lines: 180
expected_files:
  - swift/Sources/SkyfallApp/App.swift
  - swift/Sources/SkyfallSession/AgentTask.swift
  - swift/Sources/SkyfallSession/RealSession.swift
---

## Prompt

When Skyfall's typing field closes, it reactivates the app that was in front when the field opened. An agent step also closes the field, so if a browser has just come to the front with a page, the field can put that browser straight back behind the earlier app.

Fix this in three related places:

1. `RequestFieldController` must only hand keyboard focus back to the previous app if that app is still the frontmost app. Add and use:
   `static func takesKeyboardBack(_ previous: NSRunningApplication?, front: NSRunningApplication?) -> Bool`
   It is `true` only when `previous` is non-nil and equals `front`.
2. Give the keyboard back **before** an agent step starts, not while it runs, without stealing focus from a field the user opened over a paused request:
   - Add `public var willStartAgentStep: (@Sendable () async -> Void)?` to `RealSession`.
   - `await willStartAgentStep?()` before the step's input/events are posted.
   - In `AppDelegate`, set it to hide the request field when the field is key and the user is not typing over a request.
3. After an agent step that opens a URL, if the browser that handled the URL is running but is not the current target (another app is in front), tell the agent in the reply that the page is in that browser and it must `open` that browser before continuing. Update the agent's remembered place to that browser so its next key press is refused until it does.

Existing behavior must keep working: closing the field normally still restores focus to the app that was frontmost before, and the keyboard still returns through the existing callback.

## Oracle notes

Hidden tests are the changes to `swift/Tests/SkyfallAppTests/TypingTests.swift` and `swift/Tests/SkyfallSessionTests/AgentTests.swift` from `reference_commit`:

- `TypingTests.theFieldDoesNotBringBackAnAppThatIsNoLongerInFront` checks `RequestFieldController.takesKeyboardBack(_:front:)` for same app, different app, and nil previous.
- `AgentTests.keyboardFirst` checks that `willStartAgentStep` runs before any event is posted and that the keyboard callback is invoked.

Run `swift test --filter "TypingTests|AgentTests"` from `swift/`. AgentTests uses simulated apps; no real model needed.

## Why this task

Multi-file cross-layer change (AppKit controller, session callback, agent logic) with subtle ordering requirements. Good medium task for testing reasoning about focus and async boundaries.

## Environment

Needs Swift 6.4 / macOS 27 SDK per `swift/Package.swift`.
