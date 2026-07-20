# kimi-hud

Kimi Code CLI 常驻用量 HUD（claude-hud 风格外挂面板）。单文件 `kimi_hud.py`，stdlib-only。

- 数据源：`~/.kimi-code/sessions/*/*/agents/main/wire.jsonl`（不调用任何 API）
- 本机部署形态：`~/.kimi-code/hud/kimi_hud.py` 是指向本 repo 真身的软链，改代码即生效
- 无测试套件；验收 = `python3 kimi_hud.py --once` 能正确解析当前活跃会话并渲染面板
- 详见 README.md
