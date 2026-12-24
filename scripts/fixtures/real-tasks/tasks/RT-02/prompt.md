Implement `parse_line(line)` and `summarize(lines)` in `src/logparse.py`.

Log format: `2026-03-20T12:00:00Z [INFO] Some message`
- `parse_line` returns `{"level": <str>, "message": <str>}` for a valid line, or `None` if the
  line does not start with an ISO-8601 UTC timestamp (`YYYY-MM-DDTHH:MM:SSZ`), a space,
  `[LEVEL]` where LEVEL is one of DEBUG/INFO/WARN/ERROR, a space, and a non-empty message.
  Strip trailing whitespace/newlines from the message.
- `summarize(lines)` ignores None results and returns
  `{"counts": {level: int, ...}, "top_messages": [(message, count), ...]}`
  with `counts` containing only levels that occurred, and `top_messages` the 3 most frequent
  messages sorted by descending count then ascending message text (lexicographic).
- Stdlib only; do not change function signatures.
