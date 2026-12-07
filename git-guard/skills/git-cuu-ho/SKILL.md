---
name: git-cuu-ho
description: "Diagnose and recover from Git faults without losing work: stale index.lock, CRLF/LF full-file diffs, commits on the wrong branch, merge conflicts on vault-index.json, recovering lost commits via reflog, or something that should not be public already on a public repository. Use when a Git command fails, git status shows unexpected state, or a leak to a public remote is found."
---

# `git-cuu-ho` — Git Fault Diagnosis & Safe Recovery

> **Golden Rule:** Never run `git reset --hard`, `git checkout -- .`, or `git clean -fd` to "fix" a Git error. Diagnose first with read-only commands so zero work is lost.

---

## Case 1 — `fatal: Unable to create '.../.git/index.lock': File exists`

1. Check if another `git` process is still running:
   ```bash
   ps aux | grep git
   ```
2. If no `git` process is running, the lock file is stale from a timed-out or interrupted command. Remove only the lock file:
   ```bash
   rm -f .git/index.lock
   ```
   *(For a worktree, check `<repo>/.git/worktrees/<name>/index.lock`.)*

---

## Case 2 — A Small Edit Produces a Full-File Diff (`LF` ↔ `CRLF` Flip)

**Where it happens:** a repository whose `.gitattributes` does not normalise the file's type. In the vault, `*.md`, `*.py`, `*.yaml`, `*.yml`, `*.json` and `*.txt` are `text eol=lf`, so a `CRLF` copy of one of them shows as the warning `CRLF will be replaced by LF` and not as a diff; for those, skip step 1 and write the file back with `V.LF` (`git-an-toan` §5).

**Symptom:** `git diff --stat` shows hundreds of lines changed on a file where only a few lines were edited (`[[ai-tool-and-environment-quirks]]`).
1. Confirm whether the diff is whitespace/line-ending noise:
   ```bash
   git diff -w <path>
   ```
2. Normalize the file back to the line-ending style recorded in `HEAD` using `vaultlib.write_keep_eol()`:
   ```bash
   python -c "from pathlib import Path; import sys; sys.path.insert(0, '01_Origine/04_Tools/VaultTool/Core'); import vaultlib as V; p = Path('<path>'); head_eol = V.CRLF if b'\r\n' in __import__('subprocess').check_output(['git', 'show', 'HEAD:<path>']) else V.LF; V.write_keep_eol(p, p.read_text(encoding='utf-8'), head_eol)"
   ```
3. Re-check `git diff --stat <path>` — only the intended lines should remain.

---

## Case 3 — Merge Conflict on Generated Index Files (`vault-index.json`)

**Symptom:** Merging `main` conflicts on `01_Origine/05_Meta/Index/vault-index.json` or `index.json`.
- **Never** resolve JSON index conflicts by hand. Accept either side, then rebuild deterministically from the merged notes, with the command for the place (`[[session-handoff-workflow]]` step 5). In a worktree with nested checkouts (`git-an-toan` §4.2), where a merge of `main` into a branch happens, rebuild root 1 alone and never add `--include-fiction`, which would rewrite the fiction index of the nested checkout:
  ```bash
  python 01_Origine/04_Tools/VaultTool/Core/vault_index.py --build
  git add 01_Origine/05_Meta/Index/vault-index.json
  ```
  In the main tree (`D:\AureLysn`) the same rebuild covers both roots: `vault_index.py --build --include-fiction`.

---

## Case 4 — Committed on `main` Instead of a Feature Branch

This case applies to every repository: none of them commits on `main` (`git-an-toan` §1.3).

If commits were made on local `main` before pushing:
1. Create a branch pointing at the current `HEAD` so the commits are preserved:
   ```bash
   git branch <type>/<slug> HEAD
   ```
2. Ask Aurel before resetting local `main` back to `origin/main`.

---

## Case 5 — Recovering a Lost Commit or Dropped Stash (`reflog`)

1. Inspect the reflog to locate the commit hash:
   ```bash
   git reflog -n 20
   ```
2. Inspect the commit contents read-only (`git show --stat <hash>`) and create a recovery branch (`git branch rescue/<slug> <hash>`). Restoring single files with `git checkout <hash> -- <path>` overwrites the working copy: ask Aurel first (`[[12-user-profile]]` §3.1; since 0.12.0 the hook asks too).

---

## Case 6 — Something That Should Not Be Public Is Already on a Public Repository

The playbook of decision D5 of `[[vault-audit-20261124]]` (AV-124, 2026-12-06), drawn from `TD-022`,
`TD-023` and `[[evasion-history-check-20261130]]`. A disclosure cannot be taken back, only narrowed: every
step past 1 and 2 is Aurel's decision (`[[14-safety]]` §2, `CLAUDE.md` §2), and history rewrites are
destructive. Work in a fresh clone or worktree, never in the main tree.

1. **Stop and measure, read-only.** Name what leaked (path, kind: personal data, local paths, a client's
   material, third-party text, credentials), where it is (current tree, history only, pull-request refs,
   PR titles and bodies, cached views) and since when: `git log --all --oneline -- <path>`,
   `git ls-files <path>`, `gh api repos/<owner>/<repo>/contents/<path>`. A credential is revoked or
   rotated first, before anything else.
2. **Put the options to Aurel** with what each leaves behind:
   - **Untrack and ignore** (`git rm --cached <path>`, a `.gitignore` line, one PR): the file leaves the
     tip; every earlier commit still serves it.
   - **Keep the file local-only** (`[[index-inclusion-rules]]` §5): when the note must stay on Aurel's disk.
   - **Rewrite the history** of that path (`git filter-branch --index-filter` or `git filter-repo` in a
     fresh clone, then `git push --force-with-lease` per branch, which the destructive-Git hook asks
     about): compare commit counts, authors, dates and messages before and after; check that each
     rewritten commit differs from its old one by the removed paths only; check `gh api` returns 404 for
     them. Merge commits lose GitHub's signature. Move every local checkout to the new history and keep
     the old one only on local `archive/*` branches, which are **never pushed**.
   - **Ask GitHub Support** to remove cached views and the refs of closed pull requests: until it acts,
     the old commits stay downloadable through those refs, whatever the rewrite did. Only Aurel can send it.
   - **Edit what lives outside Git:** PR titles and bodies, and each description's edit history (deleted
     per revision by an account with write access).
3. **Record** the leak and each step in an open item (`[[open-items-dashboard]]` for the system, the
   project's `viec-mo` otherwise), with the commands and their checks labelled (`CLAUDE.md` §1, invariant 11).
4. **Prevent the next one:** the disclosure scan of `pr-va-merge` §1 step 4 runs before every push to a
   public remote, and since `git-guard` 0.11.0 the hook asks Aurel before such a push (D3).

---

## Case 7 — Every Command or Edit Is Blocked by a Hook Error (`onFailure: block`)

Since `git-guard` 0.12.0 and `vault-ops` 0.13.0 (AV-194 of `[[vault-audit-20261124]]`) a `PreToolUse` hook
that crashes, times out, cannot start `python` or exits with a code other than 0 and 2 blocks the call. If
`python` itself is broken, every Bash and PowerShell call (and, with `vault-ops`, every file edit) is
blocked, the repair commands included.

1. Read the hook error in the blocked call: it names the hook and the failure.
2. Ask Aurel to disable the plugin whose hook fails, with `/plugin` (Claude Code's plugin menu), and to
   restart the session; nothing in the repository needs to change.
3. Repair `python` (or the hook) with the plugin off, run the plugin's test suites, then ask Aurel to
   enable it again. Record the outage in `[[ai-tool-and-environment-quirks]]`.
