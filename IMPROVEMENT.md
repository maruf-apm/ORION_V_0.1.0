## Backlog (v0.1.1+)
- [ ] Make logging level configurable via app.yaml (`logging.level`).
      Needs two-phase setup: basic logging first, reconfigure after config loads.
      Remember the `if root.handlers: return` guard in setup_logging().
- [ ] Add extra="forbid" to GenerationConfig (done? tick when verified)


# ORION Improvements

## Fix soon (v0.1.1)
- [ ] Move terminal.py from inference/ to interfaces/ (done in Lesson 4)
- [ ] Remove unused imports; add `ruff` and `pyright` as dev tools
- [ ] Handle Ctrl+C while waiting for the model (cancel the turn, keep the chat alive)
- [ ] Fix typos (system prompt double space, docstrings)
- [ ] Verify extra="forbid" on GenerationConfig with the `temprature` typo test
- [ ] Add return annotation `-> "InferenceClient"` on __enter__

## Usability (v0.1.2)
- [ ] Logging level configurable via app.yaml (two-phase logging setup;
      beware the `if root.handlers: return` guard)
- [ ] Startup banner and clearer /help
- [ ] Handle <think>...</think> output from Qwen3 deliberately (hide / store / show)
- [ ] Streaming responses (show tokens as they arrive)
- [ ] Better conversation management (list, rename, delete)

## Reliability (v0.1.3)
- [ ] Retry with backoff for transient network errors
- [ ] Context-length management (trim or summarize old messages)
- [ ] Separate InferenceTimeoutError / InferenceConnectionError subclasses
- [ ] Unit tests with fake HTTP transport; integration tests for the database
- [ ] Verify database consistency after failed turns

## Later
- [ ] Remote OpenAI-compatible provider (Lesson 9)
- [ ] Tool calling and agent loop (Phase 2)
