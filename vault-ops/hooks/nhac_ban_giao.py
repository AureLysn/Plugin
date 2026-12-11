#!/usr/bin/env python3
"""SessionStart and PreCompact hook: keep the handoff in view across a fresh start or a
compaction (vault-ops 0.10.0; plugin-benchmark-20261124 V1, which closes G7 and G8).

SessionStart (`startup`, `resume`, `clear`, `compact`): adds a short context block — the
vault's branch and count of uncommitted files, the nested repositories that are absent here
and where to read them (0.14.0), a pointer to the `session-handoff` note with the time of its
last commit (0.14.0; until then the file time, which in a worktree is the checkout time), and
the other worktrees. After `compact` or `resume` it also says to re-read the handoff and
`git status` before editing on. It names the hook rules of the vault that `chay_luat.py --check`
would report (most of them are not run).
PreCompact: prints what the compaction summary has to keep (branch and worktree in use,
files changed but not committed, what is done and not done with executed / inspected /
assumed labels, questions waiting for Aurel) and how the session closes, by session type
(0.11.0): a System Session runs `ban-giao` and updates `session-handoff`; a project session
records its state in its project overview and its `viec-mo` where it has one (a design project
has none, 0.14.0), never in `session-handoff`.

Pointers only, never note content, so the lane rules of CLAUDE.md Invariant 6 hold. It never
blocks: any error prints nothing and exits 0. Output is capped at 1,500 characters. Outside
the vault (no `CLAUDE.md` next to `01_Origine/` above the working directory) it is silent.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

LIMIT = 1500
HANDOFF = Path("06_Station/01_Daily_Logs/session-handoff.md")
# Repositories of their own that the root repository ignores, so a worktree of the root does not
# hold them (_VAULT-MOC, Apps; N2 of session-navigation-review-20261211).
NESTED = ("05_Evasion", "04_Portfolio", "01_Origine/03_Systems/Atelier", "01_Origine/03_Systems/AureLysnOS")

PRECOMPACT_HEAD = (
    "[vault-ops] Khi tóm tắt ngữ cảnh, giữ lại:\n"
    "- nhánh và worktree đang làm, commit đã tạo và đã push hay chưa;\n"
    "- file đã sửa nhưng chưa commit;\n"
    "- việc đã xong và chưa xong, kèm nhãn executed / inspected / assumed;\n"
    "- câu hỏi đang chờ Aurel và quyết định Aurel đã đưa trong phiên.\n"
    "Trạng thái lúc tóm tắt:"
)
# By session type (0.11.0; the "Project session" row of session-handoff-workflow): only System
# Sessions update the handoff (Aurel, 2026-11-23).
PRECOMPACT_TAIL = (
    "Trước khi kết thúc phiên ([[session-handoff-workflow]]):\n"
    "- phiên hệ thống: chạy skill vault-ops `ban-giao` để cập nhật [[session-handoff]];\n"
    "- phiên project: ghi trạng thái vào note tổng quan của project và note việc mở của nó (truyện: "
    "`05_Management/viec-mo.md`; portfolio: [[viec-mo-portfolio]]; project thiết kế không có, chỉ ghi note "
    "tổng quan), không ghi vào [[session-handoff]] hay [[open-items-dashboard]]."
)
RESUME_NOTE = ("- Ngữ cảnh vừa được tóm tắt hoặc mở lại: đọc lại handoff và chạy `git status` / "
               "`git worktree list` trước khi sửa tiếp; đừng dựa vào trí nhớ về file đã sửa.")


def find_vault(start: Path) -> Path | None:
    for c in [start, *start.parents]:
        if (c / "CLAUDE.md").is_file() and (c / "01_Origine").is_dir():
            return c
    return None


def git(args: list[str], cwd: Path) -> str | None:
    try:
        r = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=5)
    except Exception:
        return None
    return r.stdout if r.returncode == 0 else None


def same(a: Path | str, b: Path | str) -> bool:
    return Path(a).resolve().as_posix().lower() == Path(b).resolve().as_posix().lower()


def worktrees(vault: Path) -> list[tuple[str, str]]:
    """(path, branch) of every worktree, the main tree first (the order of `git worktree list`)."""
    out = git(["worktree", "list", "--porcelain"], vault) or ""
    found: list[tuple[str, str]] = []
    for block in out.strip().split("\n\n"):
        path, branch = "", "detached"
        for line in block.splitlines():
            if line.startswith("worktree "):
                path = line[9:].strip()
            elif line.startswith("branch "):
                branch = line[7:].strip().removeprefix("refs/heads/")
        if path:
            found.append((path, branch))
    return found


def absent_line(vault: Path, trees: list[tuple[str, str]]) -> str | None:
    """Names the nested repositories that are absent at `vault`, and the main tree that holds them."""
    absent = [n for n in NESTED if not (vault / n).is_dir()]
    if not absent:
        return None
    main = Path(trees[0][0]) if trees and not same(trees[0][0], vault) else None
    there = [n for n in absent if main and (main / n).is_dir()]
    nowhere = [n for n in absent if n not in there]
    parts = []
    if there:
        parts.append(f"{', '.join(f'`{n}/`' for n in there)}: đọc ở `{main}`")
    if nowhere:
        parts.append(f"{', '.join(f'`{n}/`' for n in nowhere)}: không thấy trên máy này")
    return ("- Repo lồng vắng ở cây này: " + "; ".join(parts)
            + ". Tìm không thấy ở đây không có nghĩa là không tồn tại.")


def handoff_line(vault: Path) -> str | None:
    """Pointer to the handoff with its last commit, never the file time: a checkout rewrites that.
    A shallow clone gives no date, since its oldest commit would stand for every older one."""
    if not (vault / HANDOFF).is_file():
        return None
    path = HANDOFF.as_posix()
    stamp = ""
    if (git(["rev-parse", "--is-shallow-repository"], vault) or "").strip() == "false":
        stamp = (git(["log", "-1", "--format=%ad", "--date=format-local:%Y-%m-%d %H:%M", "--", path], vault) or "").strip()
    note = f", commit lần cuối {stamp}" if stamp else ""
    if (git(["status", "--porcelain", "--", path], vault) or "").strip():
        note += ", có sửa đổi chưa commit"
    return f"- Bàn giao gần nhất: [[session-handoff]] (`{path}`{note})."


def state_lines(vault: Path) -> list[str]:
    lines: list[str] = []
    branch = git(["rev-parse", "--abbrev-ref", "HEAD"], vault)
    if branch is not None:
        status = git(["status", "--porcelain", "--untracked-files=all"], vault) or ""
        n = len([ln for ln in status.splitlines() if ln.strip()])
        lines.append(f"- `{vault}`: nhánh `{branch.strip()}`, " + (f"{n} file chưa commit" if n else "không có thay đổi chưa commit"))
    trees = worktrees(vault)
    lines += [ln for ln in (absent_line(vault, trees), handoff_line(vault)) if ln]
    # Last, so that a long list is what the length limit cuts.
    others = [t for t in trees if not same(t[0], vault)]
    if others:
        shown = ", ".join(f"`{p}` [{b}]" for p, b in others[:5])
        more = f" và {len(others) - 5} worktree nữa" if len(others) > 5 else ""
        lines.append(f"- Worktree khác: {shown}{more}")
    return lines


def fit(head: str, lines: list[str], tail: list[str]) -> str:
    """Head, state lines and tail within LIMIT. A long state list is cut, never the tail (0.11.0
    for PreCompact, 0.14.0 for SessionStart)."""
    end = "".join("\n" + t for t in tail)
    body = "\n".join([head, *lines])
    room = LIMIT - len(end)
    if len(body) > room:
        body = body[:max(room - 1, 0)] + "…"
    return (body + end)[:LIMIT]


def precompact_text(lines: list[str]) -> str:
    return fit(PRECOMPACT_HEAD, lines, [PRECOMPACT_TAIL])


def broken_rules(vault: Path) -> list[str]:
    """One line naming the hook rules that `chay_luat.py --check` would report."""
    try:
        from chay_luat import RULES_REL, broken, main_tree
        tree = main_tree(str(vault))
        names = broken(tree) if tree and (tree / RULES_REL).is_dir() else []
    except Exception:
        return []
    if not names:
        return []
    more = f" và {len(names) - 8} luật nữa" if len(names) > 8 else ""
    return [f"- Luật hook có lỗi, có thể không chạy: {', '.join(f'`{n}`' for n in names[:8])}{more}. "
            "Xem lỗi: `python 01_Origine/03_Systems/Plugin/vault-ops/hooks/chay_luat.py --check`."]


def main() -> int:
    try:
        data = json.loads(sys.stdin.buffer.read().decode("utf-8-sig", "replace"))
        event = data.get("hook_event_name") or ""
        cwd = Path(data.get("cwd") or os.getcwd())
        vault = find_vault(cwd.resolve())
        if vault is None:
            return 0
        lines = state_lines(vault)
        if event == "PreCompact":
            print(precompact_text(lines))
        elif event == "SessionStart":
            source = str(data.get("source") or "startup")
            tail = broken_rules(vault) + ([RESUME_NOTE] if source in ("compact", "resume") else [])
            context = fit(f"[vault-ops] Trạng thái lúc mở phiên ({source}):", lines, tail)
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart",
                                                     "additionalContext": context}}, ensure_ascii=False))
    except Exception:
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
