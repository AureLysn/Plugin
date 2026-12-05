---
name: nhanh-va-commit
description: "Branch naming (every repository works by branch and PR), explicit file staging, running the repository's own gates before a commit, and atomic commits. Use when creating a branch, staging changes, or committing work ('commit', 'tạo nhánh', 'lưu vào git')."
---

# `nhanh-va-commit` — Branching, Pre-Commit Gates & Atomic Commits

## 1. Branch Naming Convention

**All six repositories** (the vault root, `05_Evasion/`, `04_Portfolio/`, `Atelier`, `AureLysnOS` and `AureLysn/Plugin`): no commit on `main`; every change is made on a branch and returns through a PR (`git-an-toan` §1.3, Aurel 2026-11-14).

When creating a branch (in a worktree for the three vault repositories, under `D:\AureLysn-wt\` for a branch that will commit notes, `git-an-toan` §4.1; in the fresh clone for `AureLysn/Plugin`; directly in the app repositories):
- Format: `<type>/<short-kebab-slug>`
  - `feat/<slug>` — new feature, project, or subsystem capability
  - `fix/<slug>` — bug fix, broken link repair, or gate fix
  - `docs/<slug>` — documentation, MOC, schema, or rule update
  - `chore/<slug>` — tooling, index rebuild, or storage maintenance
- A branch that the Claude Code desktop app created with its worktree is named `claude/<name>` (`git-an-toan` §4.1). Rename it before its first commit, naming the old branch (AV-130 of `[[vault-audit-20261124]]`):
  ```bash
  git branch -m claude/<name> <type>/<slug>
  ```
  With the old name given, the command renames that branch only, from whatever tree it runs in; the one-argument form `git branch -m <type>/<slug>` renames the branch checked out where it runs, `main` in a main tree, and no hook stops it (executed 2026-12-04). An app worktree that is detached has no branch: create one there with `git switch -c <type>/<slug>`, which the hooks allow in a worktree and block in the three main trees. A `claude/<name>` branch that is already pushed or has a PR keeps its name: a local rename would leave the branch and its PR on GitHub under the old name. Whether a rename disturbs the app's own link to its session was not tested.

---

## 2. Pre-Commit Verification Gates

Before creating a commit, run the repository's own verification gates and stop on a red gate (`exit 2`). This plugin does not define the gates; each repository does:

- **AureLysn Vault** (root holds `CLAUDE.md` and `01_Origine/`): the gate list, order and exit codes live in the `vault-ops` skill `kiem-tra-he-thong` (index rebuild last, then `vault_doctor`, then `claim_check`). The `vault-ops` hook `chan_commit_index_cu.py` blocks a commit whose staged notes are newer than the index.
- **`05_Evasion/` and `04_Portfolio/`**: the same `kiem-tra-he-thong` gates, run from `D:\AureLysn` after the merge is pulled (`git-an-toan` §4.1).
- **App repositories** (`Atelier`, `AureLysnOS`): the test or build command named in the repository's own `README` or `CLAUDE.md`. If none is named, say so in the commit report instead of inventing one.

---

## 3. Explicit Staging & Diff Inspection

1. **Never use `git add -A` or `git add .` blindly:**
   Stage only the specific files belonging to the current task:
   ```bash
   git add <file1> <file2> 01_Origine/05_Meta/Index/vault-index.json
   ```
   A step that changed many files (a vault-wide rename, an audit fix) stages the folders it worked in, by path, and leaves the rest of the tree alone:
   ```bash
   git add 01_Origine/03_Systems/Plugin 01_Origine/05_Meta/Index/vault-index.json
   ```
   Files another process keeps changing (the apps' `*.db`, `*.db-wal`, `*.db-shm`) are staged only when the step is about them.
2. **Inspect `git diff --cached --stat`:**
   - Confirm no untracked scratch files, `.env` secrets (`[[14-safety]]`), or `.test_claim_check_dang_chay` markers are staged.
   - Confirm line counts match the actual edit scope (catching accidental `LF`/`CRLF` flips).

---

## 4. Commit Message Format

Write concise Vietnamese or English commit messages stating **what changed and why**:

```bash
git commit -m "<type>(<scope>): <concise summary of what changed>"
```

After committing, run `git status --short` (`executed`) to confirm the staged changes were recorded cleanly.
