#!/usr/bin/env python3
"""Unit tests for chan_checkout_cay_chinh.py (`0` = allow, `2` = block)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HOOK = Path(__file__).with_name("chan_checkout_cay_chinh.py")

CASES = [
    ("git checkout -b feat/test", "D:\\AureLysn", 2, "checkout -b trên cây chính D:\\AureLysn"),
    ("git switch main", "/d/AureLysn", 2, "git switch trên đường dẫn MSYS /d/AureLysn"),
    ("git checkout -b feat/test", "D:\\AureLysn\\05_Evasion", 2, "checkout -b trên cây chính của kho Evasion"),
    ("git -C D:/AureLysn/04_Portfolio switch feat/x", "D:\\Other", 2, "git -C trỏ vào cây chính của kho Portfolio"),
    ("gh pr checkout 42", "D:\\AureLysn", 2, "gh pr checkout trên cây chính"),
    ("git -C D:/AureLysn checkout feat/x", "D:\\Other", 2, "git -C trỏ vào cây chính"),
    ("cd D:/AureLysn && git checkout feat/x", "D:\\Other", 2, "cd vào cây chính rồi checkout"),
    ("git checkout -- CLAUDE.md", "D:\\AureLysn", 0, "khôi phục 1 file có -- được phép"),
    ("for b in a b; do git checkout $b; done", "D:/AureLysn", 2, "trong vòng lặp một dòng (N7)"),
    ("git \\\n switch main", "D:/AureLysn", 2, "nối dòng (N7)"),
    ('git commit -m "dòng 1\ngit checkout main là cấm"', "D:/AureLysn", 0, "chuỗi nhiều dòng (N7)"),
    ("git status # rồi git switch main", "D:/AureLysn", 0, "chú thích (N7)"),
    ("git checkout HEAD -- 01_Origine/a.md", "D:\\AureLysn", 0, "checkout HEAD -- file được phép"),
    ("git checkout -b feat/test", "D:\\AureLysn-wt\\test", 0, "checkout trong worktree ngoài được phép"),
    ("cd D:/AureLysn-wt/test && git checkout -b feat/x", "D:\\AureLysn", 0, "cd sang worktree rồi checkout được phép"),
    ('git commit -m "không chạy git checkout main"', "D:\\AureLysn", 0, "nhắc trong commit message"),
    # wrapped (plugin-benchmark-20261124 N1; allowed until 0.8.0)
    ('bash -c "git checkout main"', "D:\\AureLysn", 2, "bọc trong bash -c trên cây chính"),
    ('powershell -Command "git switch main"', "D:\\AureLysn", 2, "bọc trong powershell -Command"),
    ('cd D:/AureLysn && bash -c "git checkout feat/x"', "D:\\Other", 2, "cd vào cây chính rồi bash -c"),
    ('bash -c "git checkout -b feat/x"', "D:\\AureLysn-wt\\test", 0, "bash -c trong worktree ngoài được phép"),
    ('git commit -m "đừng chạy bash -c \'git checkout main\'"', "D:\\AureLysn", 0, "bash -c chỉ nhắc trong commit message"),
    # 0.12.0 (AV-175): subfolders, relative paths, global options
    ("cd 01_Origine && git switch feat/x", "D:\\AureLysn", 2, "cd tương đối vào thư mục con của cây chính"),
    ("git switch feat/x", "D:\\AureLysn\\01_Origine", 2, "cwd là thư mục con của cây chính"),
    ("git -C D:/AureLysn/01_Origine switch feat/x", "D:\\Other", 2, "git -C thư mục con của cây chính"),
    ("git --no-pager -C D:/AureLysn checkout feat/x", "D:\\Other", 2, "tuỳ chọn chung trước -C"),
    ("git -c core.x=y checkout feat/x", "D:\\AureLysn", 2, "git -c trước checkout"),
    ("git switch feat/x", "D:\\AureLysn\\.claude\\worktrees\\abc", 0, "worktree của app không phải cây chính"),
    ("cd ../AureLysn-wt/x && git switch feat/x", "D:\\AureLysn", 0, "cd tương đối ra worktree ngoài"),
]


def run(cmd: str, cwd: str) -> int:
    payload = json.dumps({
        "tool_name": "Bash",
        "cwd": cwd,
        "tool_input": {"command": cmd},
    })
    r = subprocess.run([sys.executable, str(HOOK)], input=payload,
                       capture_output=True, text=True, encoding="utf-8")
    return r.returncode


def main() -> int:
    failed = 0
    for cmd, cwd, want, desc in CASES:
        got = run(cmd, cwd)
        ok = got == want
        failed += not ok
        print(f"  [{'OK  ' if ok else 'FAIL'}] ({got}=={want}) {desc}")
    print(f"\n{len(CASES) - failed}/{len(CASES)} ca đúng.")
    return 2 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
