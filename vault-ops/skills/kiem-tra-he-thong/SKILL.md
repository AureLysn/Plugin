---
name: kiem-tra-he-thong
description: "Run the AureLysn Vault verification gate suite (vault_doctor, vault_index, claim_check, asset_scan) in the tree being checked (D:\\AureLysn, or before a commit there the root repository's worktree under D:\\AureLysn-wt) and interpret exit codes 0/1/2. Use when checking vault health ('kiểm tra hệ thống', 'chạy doctor', 'dựng lại index', 'kiểm tra cổng') or before committing."
---

# `kiem-tra-he-thong` — Vault Verification Gate Suite

## 1. Preconditions & Authoritative Schema

- Authoritative specification: `[[09-gates]]`, `[[index-inclusion-rules]]`, `[[command-reference]]`.
- This skill is the home of the vault's pre-commit gates: `git-guard` `nhanh-va-commit` §2 points here instead of repeating the commands.
- Run each gate in the tree it is to check, from that tree's root: `D:\AureLysn`, or, before a commit there, the root repository's worktree under `D:\AureLysn-wt\` (Step 1); a worktree of `05_Evasion/` or `04_Portfolio/` is no vault root, and its gates run from `D:\AureLysn` after the merge (`git-guard` `git-an-toan` §4.1). `vault_index.py`, `vault_doctor.py` and `claim_check.py` take their root from their own location (the first folder above them that holds `CLAUDE.md`), so `python 01_Origine/04_Tools/...` checks the tree the shell stands in, and a session's shell can return to its start folder between commands: put `cd <tree root> &&` in front of the command, or call the script by its full path. Never chain `cd <subfolder> && ...` and never pipe a gate into `tail`/`head` without `pipefail` (`chan_exit_sau_ong.py`).

---

## 2. Gate Execution Sequence

### Step 1 — Rebuild or Verify the Two-Root Search Index
When notes have been added, renamed, or edited, rebuild the index first. In the main tree (`D:\AureLysn`), both roots:
```bash
python 01_Origine/04_Tools/VaultTool/Core/vault_index.py --build --include-fiction
```
**In a worktree** the nested repositories `05_Evasion/` and `04_Portfolio/` are absent unless they are checked out there. Notes are committed only from a worktree under `D:\AureLysn-wt\` (`git-guard` `git-an-toan` §4.1; D2 of `[[vault-audit-20261124]]`, 2026-12-04). Here a note is any `.md` file, a plugin's included: in an app worktree (`.claude\worktrees\`), which holds no nested checkouts, the stale-index hook blocks a commit with a staged `.md` file of the root outright since 0.12.0, and its message says to move the work to `D:\AureLysn-wt\`. Since 0.12.0 (option (c) of D2) `vault_index.py` keeps the committed rows of an absent nested repository: without the checkouts, `--build` writes the same `vault-index.json` as the main tree would and `--check` compares only the notes of the root repository (executed 2026-12-06 in a clone without them). Rebuild with `--build` alone in a worktree, because `--include-fiction` would rewrite the fiction index of a nested checkout. The checkouts (`git-an-toan` §4.2) are still what lets `vault_doctor` resolve the links into them; without them it reports those links as broken, so compare its errors with the pre-flight run. Threshold: `[[09-gates]]` §1.1.

To verify without writing:
```bash
python 01_Origine/04_Tools/VaultTool/Core/vault_index.py --check
```

### Step 2 — Run `vault_doctor.py` (Notes & Templates)
Check all indexed notes (Root 1 + Root 2), the hook rules of `01_Origine/05_Meta/Rules/hook/` (`[[hook-rule-format]]`; after changing one, `chay_luat.py --check` also times its regexes) and all note templates in `01_Origine/04_Tools/Templates/`:
```bash
python 01_Origine/04_Tools/VaultTool/Core/vault_doctor.py --include-fiction
python 01_Origine/04_Tools/VaultTool/Core/vault_doctor.py --templates
```

### Step 3 — Run `claim_check.py` (Paths, Root 1 Isolation & Agents)
Verify storage paths in `[[stores]]`, Root 1 = `0` fiction notes, and subagent/skill references against `[[13-agent-routing]]`:
```bash
python 01_Origine/04_Tools/VaultTool/Validation/claim_check.py --no-scan
```
*(Omit `--no-scan` when performing a full multi-drive duplicate-root scan.)*

### Step 4 — Run `asset_scan.py --check` (When Sidecar Notes Changed)
```bash
python 01_Origine/04_Tools/VaultTool/Organization/asset_scan.py --check
```

---

## 3. Exit Code Handling & Handoff

- `0` = Clean (`Pass`)
- `1` = Non-blocking `Warning` (inspect to confirm no new warning was introduced)
- `2` = Blocking `Error` (**STOP** — fix and re-run before reporting completion, see `[[CLAUDE]]` §2; the threshold, with its worktree row, is `[[09-gates]]` §1.1)
- Label all reported counts as `executed` (`[[CLAUDE]]` Invariant 11) and include `- Used: kiem-tra-he-thong` in the handoff block.
