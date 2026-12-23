# Tool-calling validation

Per-engine notes from validating structured tool calls against the OpenAI-compatible endpoint (`http://127.0.0.1:8000/v1`).

Method: one `tools` entry (`get_weather`, a JSON schema with `city` required and a `units` enum), `temperature 0`, and one request per `tool_choice` value (`auto`, `required`), followed by a second turn that feeds the tool result back. A prompt that needs no tool checks that `auto` stays silent.

## Splash 1.9.1 + Inkling 2 Mini MLX 4-bit (2026-12-23)

| Case | Result |
| --- | --- |
| `tool_choice: auto`, weather question | `finish_reason=tool_calls`, one call: `get_weather({"city":"Sao Paulo","units":"metric"})` |
| `tool_choice: required`, same question | `finish_reason=tool_calls`, same structured call |
| Tool result fed back | final answer `Sao Paulo: 24 °C, partly cloudy`, `finish_reason=stop` |
| `tool_choice: auto`, "Say hello in one word" | `finish_reason=stop`, no `tool_calls`, content `Hello` |

Verdict: structured `tool_calls` work in both modes, the arguments are valid JSON matching the schema, and `auto` only calls a tool when the prompt needs one.

## Splash 1.9.1 + Muse Glimmer 1.5 (2026-12-23)

| Case | Result |
| --- | --- |
| `tool_choice: auto`, weather question | `finish_reason=tool_calls`, one call: `get_weather({"city":"Sao Paulo","units":"metric"})`, with a short content preamble |
| `tool_choice: required`, same question | `finish_reason=tool_calls`, same structured call |
| Tool result fed back | final answer `The weather in Sao Paulo is 24 °C and partly cloudy.`, `finish_reason=stop` |
| `tool_choice: auto`, "Say hello in one word" | `finish_reason=stop`, no `tool_calls`, content `Hello` |

Verdict: structured `tool_calls` work in both modes, the arguments are valid JSON matching the schema, and `auto` only calls a tool when the prompt needs one.
