#!/usr/bin/env python3
"""kimi-hud — Kimi Code 常驻用量 HUD（claude-hud 风格，外挂面板）。

原理：Kimi Code TUI 无 statusline 配置口，本脚本在独立终端 pane 中
实时渲染「当前活跃会话」的用量面板，数据源为
~/.kimi-code/sessions/*/*/agents/main/wire.jsonl（事实源，随会话滚动）。

用法：
  python3 ~/.kimi-code/hud/kimi_hud.py            # 跟随最活跃会话
  python3 ~/.kimi-code/hud/kimi_hud.py --once     # 打一帧就退出（可配合 watch）
  python3 ~/.kimi-code/hud/kimi_hud.py --session <id前缀>   # 钉住某会话
Ctrl-C 退出。stdlib-only，无依赖。
"""
import json
import os
import sys
import time
import glob
import argparse

HOME = os.path.expanduser(os.environ.get("KIMI_CODE_HOME", "~/.kimi-code"))
SESSIONS = os.path.join(HOME, "sessions")
REFRESH_S = 1.5

# ---------- ANSI ----------
RST = "\033[0m"
DIM = "\033[2m"
BOLD = "\033[1m"
CYAN = "\033[36m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
RED = "\033[31m"
CLEAR_HOME = "\033[2J\033[H"
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"


def fmt_tokens(n):
    if n >= 1_000_000:
        return f"{n/1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n/1_000:.1f}k"
    return str(n)


def bar(pct, width=18):
    pct = max(0.0, min(1.0, pct))
    fill = int(round(pct * width))
    color = GREEN if pct < 0.6 else (YELLOW if pct < 0.85 else RED)
    return f"{color}{'█' * fill}{'░' * (width - fill)}{RST}"


def find_wire(session_prefix=None):
    """返回 (wire_path, session_dir)；默认取 mtime 最新的 main agent wire。"""
    pat = os.path.join(SESSIONS, "*", f"session_{session_prefix}*"
                       if session_prefix else "session_*",
                       "agents", "main", "wire.jsonl")
    cands = [p for p in glob.glob(pat) if os.path.isfile(p)]
    if not cands:
        return None, None
    best = max(cands, key=os.path.getmtime)
    return best, os.path.dirname(os.path.dirname(os.path.dirname(best)))


def parse_session(wire_path, session_dir):
    st = {
        "title": "", "cwd": "", "model": "-", "model_alias": "-",
        "max_ctx": 0, "turns": 0, "steps": 0,
        "in_fresh": 0, "in_cache": 0, "out": 0,
        "last_ctx": 0, "recap": "", "bg_tasks": 0,
    }
    # state.json: 标题 + workDir
    try:
        with open(os.path.join(session_dir, "state.json")) as f:
            sj = json.load(f)
        st["title"] = sj.get("title", "")
        st["cwd"] = sj.get("workDir", "")
    except Exception:
        pass

    seen_usage = set()
    last_text_by_turn = {}
    cur_text = {}
    try:
        f = open(wire_path, "r", errors="replace")
    except OSError:
        return st
    with f:
        for line in f:
            if '"type"' not in line:
                continue
            try:
                d = json.loads(line)
            except ValueError:
                continue
            t = d.get("type")
            if t == "llm.request":
                st["model"] = d.get("model", st["model"])
                st["model_alias"] = d.get("modelAlias", st["model_alias"])
                # maxTokens 是「剩余窗口」语义，随会话推进变小；
                # 取全程最大值近似模型上下文窗口
                mt = d.get("maxTokens") or 0
                if mt > st["max_ctx"]:
                    st["max_ctx"] = mt
            elif t == "usage.record":
                key = d.get("time")
                if key in seen_usage:
                    continue
                seen_usage.add(key)
                u = d.get("usage", {})
                fresh = u.get("inputOther", 0) + u.get("inputCacheCreation", 0)
                st["in_fresh"] += fresh
                st["in_cache"] += u.get("inputCacheRead", 0)
                st["out"] += u.get("output", 0)
                st["last_ctx"] = fresh + u.get("inputCacheRead", 0)
            elif t == "turn.prompt":
                st["turns"] += 1
            elif t == "context.append_loop_event":
                ev = d.get("event", {})
                et = ev.get("type")
                if et == "step.begin":
                    st["steps"] += 1
                elif et == "content.part":
                    part = ev.get("part", {})
                    tid = ev.get("turnId", "?")
                    if part.get("type") == "text" and part.get("text"):
                        cur_text.setdefault(tid, []).append(part["text"])
                        last_text_by_turn[tid] = cur_text[tid]
    # recap = 最后一个 turn 的 assistant 文本首个非空行
    if last_text_by_turn:
        last_tid = sorted(last_text_by_turn.keys(), key=str)[-1]
        full = "".join(last_text_by_turn[last_tid])
        for ln in full.splitlines():
            ln = ln.strip().lstrip("#*-•> ").strip()
            if ln:
                st["recap"] = ln.replace("**", "").replace("`", "")[:140]
                break
    return st


def render(st, session_id, mtime):
    pct = (st["last_ctx"] / st["max_ctx"]) if st["max_ctx"] else 0
    total_in = st["in_fresh"] + st["in_cache"]
    lines = []
    lines.append(f"{BOLD}{CYAN}▍Kimi HUD{RST}  {DIM}{session_id}{RST}")
    title = st["title"][:60] or "(untitled)"
    lines.append(f" {BOLD}{title}{RST}")
    lines.append(f" {DIM}{st['cwd']}{RST}")
    lines.append("")
    lines.append(f" {BOLD}Model{RST}   {st['model_alias']}  {DIM}effort 见 TUI{RST}")
    lines.append(f" {BOLD}Context{RST} {bar(pct)} {fmt_tokens(st['last_ctx'])}"
                 f" / {fmt_tokens(st['max_ctx'])}  {pct*100:.1f}%")
    lines.append(f" {BOLD}Tokens{RST}  in {fmt_tokens(total_in)}"
                 f" {DIM}(fresh {fmt_tokens(st['in_fresh'])} · cache {fmt_tokens(st['in_cache'])}){RST}"
                 f"  out {fmt_tokens(st['out'])}")
    lines.append(f" {BOLD}Turns{RST}   {st['turns']}  {DIM}· {st['steps']} steps{RST}")
    lines.append("")
    recap = st["recap"] or "(等待本轮 assistant 输出…)"
    lines.append(f" {BOLD}Recap{RST}   {recap}")
    lines.append("")
    lines.append(f" {DIM}updated {time.strftime('%H:%M:%S', time.localtime(mtime))}"
                 f" · 跟随最活跃会话 · Ctrl-C 退出{RST}")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true", help="渲染一帧后退出")
    ap.add_argument("--session", help="钉住 session id 前缀")
    args = ap.parse_args()

    def frame():
        wire, sdir = find_wire(args.session)
        if not wire:
            return f"{YELLOW}未找到会话 wire.jsonl（先启动一个 kimi 会话）{RST}"
        st = parse_session(wire, sdir)
        sid = os.path.basename(sdir).replace("session_", "")[:8]
        return render(st, sid, os.path.getmtime(wire))

    if args.once:
        print(frame())
        return

    sys.stdout.write(HIDE_CURSOR)
    sys.stdout.flush()
    last_sig = None
    try:
        while True:
            wire, _ = find_wire(args.session)
            sig = (wire, os.path.getmtime(wire)) if wire else None
            if sig != last_sig:
                last_sig = sig
                sys.stdout.write(CLEAR_HOME + frame() + "\n")
                sys.stdout.flush()
            time.sleep(REFRESH_S)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(SHOW_CURSOR + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
