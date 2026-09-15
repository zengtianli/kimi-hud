# kimi-hud

[中文](README.md) | **English**

A persistent usage HUD for [Kimi Code CLI](https://www.kimi.com/code/docs/en/) (an external panel in the style of claude-hud).

A persistent usage HUD for Kimi Code CLI — a [claude-hud](https://github.com/jarrodwatts/claude-hud)-style side panel.

## Background

Kimi Code TUI has no statusline configuration interface of the kind claude-hud relies on, so this tool runs externally:
it renders a live usage panel for the **currently active session** in a separate terminal pane, using the session's authoritative source,
`~/.kimi-code/sessions/*/*/agents/main/wire.jsonl`, refreshing as the session advances (~1.5s).

- Pure Python stdlib, zero dependencies, one file
- Panel contents: model alias / context progress bar and percentage / cumulative tokens (fresh · cache · out) / turn and step counts / current-turn recap (the first line of the assistant's latest output, automatically advancing each turn)
- Automatically follows the most active kimi session on the machine; can also pin a specific session

## Usage

```bash
# 跟随最活跃会话（建议在 iTerm/tmux split pane 里常驻）
python3 kimi_hud.py

# 打一帧就退出（可配合 watch）
python3 kimi_hud.py --once

# 钉住某个会话
python3 kimi_hud.py --session <id前缀>
```

No installation required. Respects the `KIMI_CODE_HOME` environment variable; reads `~/.kimi-code` by default.

## Limitations

- **Account quota and fuel-package balance live on the server**, not in local files, so the HUD does not display them. Use the TUI's built-in `/usage` for those.
- Context-window size is approximated by the largest observed `llm.request.maxTokens` across the session; this field represents the remaining window and decreases as the session progresses.
- Recaps are extracted deterministically (the first line of assistant text in the latest turn), not summarized again by an LLM.

## License

MIT
