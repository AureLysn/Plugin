#!/usr/bin/env python3
"""Unit tests for nhac_ban_giao.py (SessionStart / PreCompact, plugin-benchmark-20261124 V1).

A fake vault (CLAUDE.md + 01_Origine/ + the handoff note) is one Git repository with one extra
worktree. Each case checks the exit code (always 0) and words the output must or must not hold.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HOOK = Path(__file__).with_name("nhac_ban_giao.py")
HANDOFF = "06_Station/01_Daily_Logs/session-handoff.md"
COMMITTED = "2026-01-02 03:04"          # no file of the test can have this time on disk


def make_vault(tmp: Path) -> Path:
    vault = tmp / "vault"
    (vault / "01_Origine").mkdir(parents=True)
    (vault / "06_Station/01_Daily_Logs").mkdir(parents=True)
    (vault / "CLAUDE.md").write_text("# CLAUDE\n", encoding="utf-8")
    (vault / "06_Station/01_Daily_Logs/session-handoff.md").write_text("# handoff\nNỘI-DUNG-RIÊNG\n", encoding="utf-8")
    (vault / "01_Origine/note.md").write_text("x\n", encoding="utf-8")
    env = {**os.environ, "GIT_AUTHOR_DATE": COMMITTED + ":00", "GIT_COMMITTER_DATE": COMMITTED + ":00"}
    for args in (["init", "-q", "-b", "main"], ["config", "user.email", "t@example.com"], ["config", "user.name", "T"],
                 ["add", "CLAUDE.md", "06_Station", "01_Origine"], ["commit", "-q", "-m", "init"],
                 ["worktree", "add", "-q", str(tmp / "wt-x"), "-b", "fix/x"]):
        subprocess.run(["git", *args], cwd=str(vault), check=True, capture_output=True, env=env)
    (vault / "dirty.md").write_text("x\n", encoding="utf-8")
    return vault


def start(cwd: Path, source: str = "startup") -> str:
    _, out = run({"hook_event_name": "SessionStart", "source": source, "cwd": str(cwd)})
    return json.loads(out)["hookSpecificOutput"]["additionalContext"] if out.strip() else ""


def run(payload: object) -> tuple[int, str]:
    text = payload if isinstance(payload, str) else json.dumps(payload)
    r = subprocess.run([sys.executable, str(HOOK)], input=text, capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="test_nhac_ban_giao_"))
    results: list[tuple[str, bool]] = []
    try:
        vault = make_vault(tmp)
        code, out = run({"hook_event_name": "SessionStart", "source": "startup", "cwd": str(vault)})
        ctx = json.loads(out)["hookSpecificOutput"]["additionalContext"] if out.strip() else ""
        results.append(("SessionStart: exit 0 và có JSON additionalContext", code == 0 and bool(ctx)))
        results.append(("SessionStart: nêu nhánh main và số file chưa commit", "nhánh `main`" in ctx and "1 file chưa commit" in ctx))
        results.append(("SessionStart: nêu worktree khác", "wt-x" in ctx and "[fix/x]" in ctx))
        results.append(("SessionStart: trỏ tới session-handoff", "[[session-handoff]]" in ctx))
        results.append(("SessionStart: không chép nội dung note", "NỘI-DUNG-RIÊNG" not in ctx))
        results.append(("SessionStart startup: không có lời nhắc sau tóm tắt", "vừa được tóm tắt" not in ctx))

        results.append(("SessionStart: không có luật hook thì không nhắc luật", "Luật hook" not in ctx))

        # 0.14.0 (N8): the time of the last commit, not the checkout time of the file.
        results.append(("bàn giao: giờ của commit cuối, không phải giờ của file",
                        f"commit lần cuối {COMMITTED}" in ctx and "có sửa đổi chưa commit" not in ctx))
        wt = tmp / "wt-x"
        ctx = start(wt)
        results.append(("bàn giao trong worktree: vẫn là giờ của commit cuối", f"commit lần cuối {COMMITTED}" in ctx))
        (wt / HANDOFF).write_text("# handoff sửa\n", encoding="utf-8")
        results.append(("bàn giao đang sửa: nói là chưa commit", "có sửa đổi chưa commit" in start(wt)))
        subprocess.run(["git", "clone", "-q", "--depth", "1", vault.as_uri(), str(tmp / "nong")], check=True, capture_output=True)
        ctx = start(tmp / "nong")
        results.append(("bản clone nông: trỏ tới bàn giao nhưng không đoán giờ",
                        "[[session-handoff]]" in ctx and "commit lần cuối" not in ctx))

        # 0.14.0 (N2): the nested repositories that this tree lacks.
        results.append(("cây chính thiếu repo lồng: nói không thấy trên máy", "`05_Evasion/`" in ctx and "không thấy trên máy này" in ctx))
        nested = ("05_Evasion", "04_Portfolio", "01_Origine/03_Systems/Atelier", "01_Origine/03_Systems/AureLysnOS")
        for n in nested:
            (vault / n).mkdir(parents=True)
        ctx = start(wt)
        line = next((ln for ln in ctx.splitlines() if "Repo lồng vắng" in ln), "")
        results.append(("worktree: nêu đủ bốn repo lồng vắng và cây chính để đọc",
                        all(f"`{n}/`" in line for n in nested) and f"đọc ở `{vault}`" in line
                        and "không thấy trên máy này" not in line and "không có nghĩa là không tồn tại" in line))
        results.append(("cây chính có đủ: không nhắc repo lồng", "Repo lồng" not in start(vault)))
        (wt / "05_Evasion").mkdir()
        line = next((ln for ln in start(wt).splitlines() if "Repo lồng vắng" in ln), "")
        results.append(("worktree có sẵn một repo lồng: chỉ nêu những repo còn thiếu",
                        "05_Evasion" not in line and "`04_Portfolio/`" in line))
        rules = vault / "01_Origine/05_Meta/Rules/hook"
        rules.mkdir(parents=True)
        (rules / "luat-hong.md").write_text("---\ntype: rule\nstatus: active\n---\n\n# x\n", encoding="utf-8")
        code, out = run({"hook_event_name": "SessionStart", "source": "startup", "cwd": str(vault)})
        ctx = json.loads(out)["hookSpecificOutput"]["additionalContext"] if out.strip() else ""
        results.append(("SessionStart: nêu tên luật hook hỏng", "Luật hook có lỗi" in ctx and "`luat-hong`" in ctx))
        shutil.rmtree(rules)

        code, out = run({"hook_event_name": "SessionStart", "source": "compact", "cwd": str(vault / "01_Origine")})
        ctx = json.loads(out)["hookSpecificOutput"]["additionalContext"] if out.strip() else ""
        results.append(("SessionStart compact: có lời nhắc đọc lại handoff", code == 0 and "vừa được tóm tắt" in ctx))

        code, out = run({"hook_event_name": "PreCompact", "trigger": "auto", "cwd": str(vault)})
        results.append(("PreCompact: exit 0, dặn giữ lại và nhắc ban-giao",
                        code == 0 and "giữ lại" in out and "`ban-giao`" in out and "nhánh `main`" in out))
        results.append(("PreCompact: không quá 1.500 ký tự", len(out.strip()) <= 1500))
        # 0.11.0: how the session closes depends on its type.
        results.append(("PreCompact: phiên hệ thống chạy ban-giao, cập nhật session-handoff",
                        "phiên hệ thống: chạy skill vault-ops `ban-giao` để cập nhật [[session-handoff]]" in out))
        results.append(("PreCompact: phiên project ghi vào overview và viec-mo, không vào session-handoff",
                        "phiên project:" in out and "truyện: `05_Management/viec-mo.md`" in out
                        and "không ghi vào [[session-handoff]]" in out))
        results.append(("PreCompact: project thiết kế chỉ ghi note tổng quan (HT-055)",
                        "project thiết kế không có, chỉ ghi note tổng quan" in out))
        sys.path.insert(0, str(HOOK.parent))
        import nhac_ban_giao as nbg
        long_text = nbg.precompact_text(["- " + "x" * 3000])
        results.append(("PreCompact: trạng thái dài bị cắt, lời nhắc cuối vẫn đủ",
                        len(long_text) <= nbg.LIMIT and long_text.endswith(nbg.PRECOMPACT_TAIL)
                        and "…" in long_text))
        results.append(("PreCompact: trạng thái ngắn không bị cắt",
                        nbg.precompact_text(["- a"]) == f"{nbg.PRECOMPACT_HEAD}\n- a\n{nbg.PRECOMPACT_TAIL}"))

        long_text = nbg.fit("đầu", ["- " + "x" * 3000], ["- luật hỏng", nbg.RESUME_NOTE])
        results.append(("SessionStart: danh sách dài bị cắt, lời nhắc cuối vẫn đủ",
                        len(long_text) <= nbg.LIMIT and long_text.endswith("- luật hỏng\n" + nbg.RESUME_NOTE)))

        outside = tmp / "outside"
        outside.mkdir()
        code, out = run({"hook_event_name": "SessionStart", "source": "startup", "cwd": str(outside)})
        results.append(("ngoài vault: im lặng, exit 0", code == 0 and not out.strip()))

        code, out = run("{khong phai json")
        results.append(("JSON hỏng: im lặng, exit 0 (không bao giờ chặn)", code == 0 and not out.strip()))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    failed = 0
    for label, ok in results:
        failed += not ok
        print(f"  [{'OK  ' if ok else 'FAIL'}] {label}")
    print(f"\n{len(results) - failed}/{len(results)} ca đúng.")
    return 2 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
