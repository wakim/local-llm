---
id: SKY-001
title: Match speech corrections on whole words only
repo: PycKamil/skyfall
base_commit: 8692d9034f9b28beae083e099f9c04b66bc38686
reference_commit: 61081810f7197a6e8bdcf4aee8794fb2b82c91ef
kind: replay
difficulty: easy
status: ready
verified: false
priority: P1
language: swift
estimated_minutes: 20
targets: [SkyfallCore]
tags: [text, normalization, unit-tests]
blocked_by: "Swift 6.4+ toolchain (Mac is on macOS 27.3.1 as of 23/12/2026; Swift version to confirm)"
oracle:
  type: swift-test
  apply: reference-test-diff
  test_paths:
    - swift/Tests/SkyfallCoreTests/WholeWordCorrectionTests.swift
  test_filter: WholeWordCorrectionTests
  timeout_minutes: 15
  max_diff_lines: 120
expected_files:
  - swift/Sources/SkyfallCore/CustomWords.swift
---

## Prompt

User-configured speech corrections in Skyfall are applied with `CustomWords.apply(_:user:)`. Today they do a plain case-insensitive substring replacement, so a correction from "no" to "Notes" also rewrites "now" or "nono".

Fix corrections so a replacement only happens when the matched text forms a whole word in the sentence:

- A match is accepted only if the character immediately before it (if any) and the character immediately after it (if any) do not join it into a longer word.
- Letters, digits and accented letters are word characters; whitespace, punctuation and apostrophes separate words. For example, with `"get hub": "GitHub"`, `"open Get Hub's page"` becomes `"open GitHub's page"`, while `"open get hubs"` and `"forget hub"` stay unchanged. With `"no": "Notes"`, `"Say no now, no."` becomes `"Say Notes now, Notes."`.
- Correction keys can contain non-letter characters (e.g. `"c++"`); they still match as standalone tokens: `"open c++ docs"` with `"c++": "Swift"` becomes `"open Swift docs"`.
- Scripts that write words without spaces (for example Korean Hangul) have no word boundary between their letters, so a correction still applies next to them: `"깃헙을 열어"` with `"깃헙": "GitHub"` becomes `"GitHub을 열어"`.
- Accented characters are part of a word: with `"caf": "x"`, `"play café"` stays unchanged.
- Case-insensitive matching, replacing every occurrence, and existing built-in corrections must keep working.

Keep the change limited to the correction logic; no UI or settings changes are needed.

## Oracle notes

Hidden test file: `swift/Tests/SkyfallCoreTests/WholeWordCorrectionTests.swift` from `reference_commit`. It calls `CustomWords.apply(_:user:)` with the cases above plus built-in corrections (`archive.org` -> `arxiv.org`, while `internet archive at archive.org` stays as written). Run `swift test --filter WholeWordCorrectionTests` from `swift/`.

## Why this task

Small, self-contained text-normalization task with many edge cases (Unicode scripts, apostrophes, symbols, built-ins). Good easy task to validate Swift editing and unit-test iteration with fast feedback.

## Environment

Needs Swift 6.4 / macOS 27 SDK per `swift/Package.swift`. No model or runtime dylibs are needed for this test target.
