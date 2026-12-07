#!/usr/bin/env python3
"""PreToolUse hook (Bash): block branch switching (`git checkout <branch>`, `git switch`, `gh pr checkout`)
on a main tree of the vault (`D:\\AureLysn`, and the nested repositories `05_Evasion` and `04_Portfolio`).

Why: The main vault tree stays on `main` while Obsidian is open. Switching branches on the main
tree mutates files under Obsidian and collides with concurrent sessions. Parallel branch work must
use an external `git worktree` (see `git-an-toan`).
Single-file restoration (`git checkout -- <path>`, `git checkout HEAD -- <path>`) is not a branch switch;
since 0.12.0 `chan_git_pha_huy` asks Aurel before it (AV-176). A folder inside a main tree counts as
the main tree, and global options before the subcommand are read (0.12.0, AV-175).

Exit 0 = allow, 2 = block.
"""

from __future__ import annotations

import json
import os
import posixpath
import re
import sys
from pathlib import Path

try:
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

try:
    from tach_lenh import shell_of, unreadable, variants  # shared reading and fail mode (0.8.0)
except Exception:  # helper missing: raw command only; GIT_GUARD_STRICT still honoured
    import os as _os

    def variants(cmd: str, shell: str | None = None) -> list[str]:
        return [cmd]

    def shell_of(data: object) -> str | None:
        return None

    def unreadable(reason: str, default: int = 0) -> int:
        strict = _os.environ.get("GIT_GUARD_STRICT", "").strip().lower() in ("1", "true", "yes", "on")
        return 2 if strict else default

CAY_CHINH = {"d:/aurelysn", "d:/aurelysn/05_evasion", "d:/aurelysn/04_portfolio"}

HEREDOC = re.compile(r"<<-?\s*['\"]?(\w+)['\"]?.*?\n\1\b", re.S)
QUOTED = re.compile(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'')


def norm_path(p: str) -> str:
    s = p.strip().strip('"').strip("'").replace("\\", "/")
    m = re.match(r"^/([a-zA-Z])/(.*)$", s)
    if m:
        s = f"{m.group(1)}:/{m.group(2)}"
    return s.rstrip("/").lower()


def is_cay_chinh(p: str) -> bool:
    """A main tree, or a folder inside one (0.12.0, AV-175: `cd 01_Origine` used to pass).
    The app's worktrees under `.claude/worktrees/` are not part of the main tree."""
    n = posixpath.normpath(norm_path(p)) if p else ""
    if n in CAY_CHINH:
        return True
    return n.startswith("d:/aurelysn/") and "/.claude/worktrees/" not in n + "/"


def join_dir(base: str, new: str) -> str:
    """`cd <new>` from `base`: a relative `new` is joined to `base` (0.12.0, AV-175)."""
    n = norm_path(new)
    if re.match(r"^[a-z]:/", n) or n.startswith("/") or not base:
        return new
    return norm_path(base) + "/" + n


SPLIT_SEG = re.compile(r"(?:;|&&|\|\||&|\n)+")
CD_CMD = re.compile(r"^\s*(?:cd|pushd|Set-Location|sl)\s+(?:/d\s+)?(\"[^\"]+\"|'[^']+'|\S+)", re.I)
# 0.12.0 (AV-175): other global options may come before `-C` or the subcommand.
GLOBAL_OPT = r"(?:-c\s+\S+\s+|--(?:git-dir|work-tree|namespace)(?:=\S+|\s+\S+)\s+|--?[\w-]+(?:=\S+)?\s+)"
GIT_C = re.compile(r"\bgit\s+" + GLOBAL_OPT + r"*-C\s+(\"[^\"]+\"|'[^']+'|\S+)")

# Branch-switching commands:
# 1. `gh pr checkout`
GH_PR_CO = re.compile(r"\bgh\s+pr\s+checkout\b")
# 2. `git switch` (always switches branches)
GIT_SWITCH = re.compile(r"\bgit\s+(?:-C\s+\S+\s+|" + GLOBAL_OPT + r")*switch\b")
# 3. `git checkout` WITHOUT `--` path separator
GIT_CHECKOUT = re.compile(r"\bgit\s+(?:-C\s+(?:\"[^\"]+\"|'[^']+'|\S+)\s+|" + GLOBAL_OPT + r")*checkout\b([^\n;|&]*)")


def checkout_is_file_restore(tail: str) -> bool:
    """`git checkout -- file` or `git checkout HEAD -- file` restores files without switching branches."""
    tokens = tail.strip().split()
    if "--" in tokens:
        idx = tokens.index("--")
        before = tokens[:idx]
        # Reject branch creation flags before `--`
        if any(t in ("-b", "-B", "--orphan", "-t", "--track") for t in before):
            return False
        return True
    if any(t in ("-h", "--help", "-p", "--patch") for t in tokens):
        return True
    return False


def check(cmd: str, cwd: str) -> str | None:
    stripped = HEREDOC.sub("", cmd)
    cur_dir = cwd

    for seg in SPLIT_SEG.split(stripped):
        seg_clean = QUOTED.sub('""', seg)
        m_cd = CD_CMD.match(seg.strip())
        if m_cd:
            cur_dir = join_dir(cur_dir, m_cd.group(1))
            continue

        target_dir = cur_dir
        m_c = GIT_C.search(seg)
        if m_c:
            target_dir = join_dir(cur_dir, m_c.group(1))

        if not is_cay_chinh(target_dir):
            continue

        blocked = False
        if GH_PR_CO.search(seg_clean) or GIT_SWITCH.search(seg_clean):
            blocked = True
        else:
            # seg_clean, not seg: a quoted string that only MENTIONS `git checkout <x>` (a commit
            # message) is not a command. This case failed its own test until 2026-11-14.
            for m_co in GIT_CHECKOUT.finditer(seg_clean):
                if not checkout_is_file_restore(m_co.group(1)):
                    blocked = True
                    break

        if blocked:
            # Absolute commands from `main`, as `git-an-toan` §4.1 gives them (0.10.0, wording only):
            # the relative `../AureLysn-wt/<tên>` run from `05_Evasion/` made the worktree inside the vault.
            # 2026-12-05: the full `04_Portfolio` command and the form for a branch that exists.
            return (
                "CHẶN: không đổi nhánh (`git checkout <nhánh>` / `git switch` / `gh pr checkout`)\n"
                "  ngay trên cây chính của vault (`D:\\AureLysn`, `05_Evasion`, `04_Portfolio`).\n"
                "  Cây chính phải đứng ở `main` vì Obsidian và các phiên khác đang đọc trực tiếp.\n"
                "  Cách đúng:\n"
                "    - Làm nhánh riêng trong một worktree dưới `D:/AureLysn-wt/`, đường dẫn tuyệt đối,\n"
                "      cắt từ `main` (`git-an-toan` §4.1):\n"
                "        git -C D:/AureLysn worktree add D:/AureLysn-wt/<tên> -b <nhánh> main\n"
                "        git -C D:/AureLysn/05_Evasion worktree add D:/AureLysn-wt/evasion-<tên> -b <nhánh> main\n"
                "        git -C D:/AureLysn/04_Portfolio worktree add D:/AureLysn-wt/portfolio-<tên> -b <nhánh> main\n"
                "      (nhánh đã có: bỏ `-b`, thay `<nhánh> main` bằng `<nhánh>`).\n"
                "    - Khôi phục 1 file: `git checkout -- <đường-dẫn-file>` (có `--`); từ 0.12.0 hook\n"
                "      `chan_git_pha_huy` hỏi Aurel trước (12-user-profile §3.1)."
            )
    return None


def main() -> int:
    try:
        data = json.loads(sys.stdin.buffer.read().decode("utf-8-sig", "replace"))
    except Exception:
        return unreadable("stdin không phải JSON")
    ti = (data.get("tool_input") or data.get("toolInput")) if isinstance(data, dict) else None
    if not isinstance(ti, dict):
        return unreadable("không có tool_input")
    cmd = ti.get("command") or ti.get("CommandLine") or ""
    if not isinstance(cmd, str):
        return unreadable("command không phải chuỗi")
    cwd = data.get("cwd") or data.get("currentWorkingDirectory") or os.getcwd()
    try:
        msg = None
        for v in variants(cmd, shell_of(data)):
            msg = check(v, cwd)
            if msg:
                break
    except Exception as e:
        return unreadable(f"lỗi khi kiểm: {type(e).__name__}: {e}", default=1)
    if msg:
        print(msg, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
