# kimi-hud

**中文** | [English](README_EN.md)

[Kimi Code CLI](https://www.kimi.com/code/docs/en/) 的常驻用量 HUD（claude-hud 风格外挂面板）。

A persistent usage HUD for Kimi Code CLI — a [claude-hud](https://github.com/jarrodwatts/claude-hud)-style side panel.

## 背景

Kimi Code TUI 没有 statusline 配置口（claude-hud 依赖的那种），所以本工具走外挂路线：
在独立终端 pane 里实时渲染**当前活跃会话**的用量面板，数据源为会话事实源
`~/.kimi-code/sessions/*/*/agents/main/wire.jsonl`，随会话滚动刷新（~1.5s）。

- 纯 Python stdlib，零依赖，单文件
- 面板内容：模型别名 / context 进度条 + 百分比 / 累计 tokens（fresh · cache · out）/ 轮次 + step 数 / 本轮 recap（assistant 最新输出首行，逐轮自动滚动）
- 自动跟随全机最活跃的 kimi 会话；也可钉住指定会话

## 用法

```bash
# 跟随最活跃会话（建议在 iTerm/tmux split pane 里常驻）
python3 kimi_hud.py

# 打一帧就退出（可配合 watch）
python3 kimi_hud.py --once

# 钉住某个会话
python3 kimi_hud.py --session <id前缀>
```

无需安装；`KIMI_CODE_HOME` 环境变量会被尊重（默认读 `~/.kimi-code`）。

## 边界（诚实披露）

- **账户配额 / 燃料包余额在服务端**，本地文件没有，HUD 不显示；那块请用 TUI 内置 `/usage`。
- Context 窗口大小取 `llm.request.maxTokens` 的全程最大值近似（该字段是「剩余窗口」语义，随会话推进变小）。
- Recap 是确定性提取（最后一轮 assistant 文本首行），不是 LLM 二次总结。

## License

MIT
