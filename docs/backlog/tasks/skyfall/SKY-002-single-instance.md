---
id: SKY-002
title: Run one Skyfall at a time
repo: PycKamil/skyfall
base_commit: 9dd813428286163e500e2190dabb97528a4c1344
reference_commit: 669164564e7517e87af487a6a090535adc8a7d67
kind: replay
difficulty: medium
status: ready
verified: false
priority: P1
language: swift
estimated_minutes: 45
targets: [SkyfallApp]
tags: [app-lifecycle, file-locking, concurrency, testing]
blocked_by: "Swift 6.4+ toolchain (Mac is on macOS 27.3.1 as of 23/12/2026; Swift version to confirm)"
oracle:
  type: swift-test
  apply: reference-test-diff
  test_paths:
    - swift/Tests/SkyfallAppTests/SingleCopyTests.swift
  test_filter: SingleCopyTests
  timeout_minutes: 20
  max_diff_lines: 260
expected_files:
  - swift/Sources/SkyfallApp/SingleCopy.swift
  - swift/Sources/SkyfallApp/App.swift
---

## Prompt

Skyfall is a menu-bar app. Launching a second copy today leaves two apps that both listen and click, and the newcomer takes the agents' socket from the first. Add single-instance protection to the `SkyfallApp` target.

Behavior:

- The first copy claims a per-user lock file at `~/Library/Application Support/Skyfall/running.lock`, holds it until the process exits, and writes its PID into it. The OS must release the lock if the app crashes.
- `claim()` returns `true` for the first copy and keeps returning `true` on later calls from the same instance. A second instance's `claim()` returns `false`, and `other` reports the first copy's PID. Once the first copy is released or deallocated, a waiting instance can claim.
- A relaunched or updated copy may start while the old copy is still quitting. `claim(within:)` retries roughly every 100 ms until it succeeds or the duration elapses.
- Versions up to 0.2.7 hold no lock. Detect an already-running copy of the same bundle identifier that started earlier than this process; only an older copy counts, so two copies never both give way. Finding the process start time must be real (process info), not simulated.
- If the lock file cannot be opened or created, fail open (allow the copy to run) instead of leaving the user with no app.
- `giveWay() -> Never` writes a short explanation to stderr saying Skyfall is already running (naming the other copy's path when known), shows an `NSAlert` when opened by a person (`getppid() == 1`), and exits with status 1.
- Wire it into `AppDelegate.applicationDidFinishLaunching`: demo, focus-test and autopilot runs bypass the lock; a normal launch claims synchronously if possible, otherwise waits asynchronously up to 5 seconds and starts if it gets the lock, calling `giveWay()` if it does not.

Hidden tests compile against this exact API in module `SkyfallApp` (`@testable import SkyfallApp`):

- `@MainActor final class SingleCopy`
- `static let shared`
- `init(url: URL = SingleCopy.defaultURL, olderCopy: @escaping () -> pid_t? = SingleCopy.runningOlderCopy)`
- `nonisolated static var defaultURL: URL`
- `func claim() -> Bool`
- `func claim(within limit: Duration) async -> Bool`
- `var other: pid_t? { get }`
- `func giveWay() -> Never`
- `nonisolated static func startTime(of pid: pid_t) -> Double?` returning Unix seconds

## Oracle notes

Hidden test file: `swift/Tests/SkyfallAppTests/SingleCopyTests.swift` from `reference_commit`. It checks the second copy gives way and reports the first PID, that a waiting copy claims after the first is released, that the injected `olderCopy` path counts and clears, and that `startTime(of:)` returns sane values for the current and parent process. Run `swift test --filter SingleCopyTests` from `swift/`.

## Why this task

Exercises Swift concurrency (`@MainActor`, `Duration`), POSIX file locking, AppKit process APIs, and testable dependency injection, all in one focused feature with a small seam.

## Environment

Needs Swift 6.4 / macOS 27 SDK per `swift/Package.swift`. Unit test only; no model or runtime dylibs required.
