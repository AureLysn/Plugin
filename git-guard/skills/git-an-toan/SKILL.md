---
name: git-an-toan
description: "Safe Git rules across all repositories (AureLysn Vault, Portfolio, and Subsystems): pre-flight checks, .git/index.lock handling, worktree isolation, and forbidden commands. Use before running any Git command that mutates state (commit, branch, checkout, reset, stash, worktree) or when user mentions 'git', 'worktree', 'index.lock', or 'nhánh'."
---

# `git-an-toan` — Safe Git Rules Across All Repositories

## 1. Pre-Flight Inspection (Read Before Mutating)

Before running any Git command that modifies the working tree or history, run a single read-only check:

```bash
git status --short --branch
git worktree list
```

1. **Check for `.git/index.lock`:**
   - Never run two mutating Git commands in parallel (`git add`, `git commit`, `git checkout`).
   - If `.git/index.lock` exists, check whether another Git process or session is active before removing it (see `git-cuu-ho`).
2. **Verify current branch and working tree:**
   - On the main trees of the vault (`D:\AureLysn`, `D:\AureLysn\05_Evasion`, `D:\AureLysn\04_Portfolio`), the checked-out branch must remain `main` so Obsidian and concurrent sessions always read the canonical state.
   - Never run `git checkout <branch>`, `git switch`, or `gh pr checkout` directly on one of those three trees or in a subfolder of `D:\AureLysn` (blocked by `chan_checkout_cay_chinh.py`; subfolders since 0.12.0).
3. **Every repository works by branch → PR (Aurel, 2026-11-14).** Six repositories, with the visibility that `gh repo list AureLysn` reported on 2026-11-28 (`gh repo view --json visibility` gives it for the current one):
   - The vault is three repositories with a GitHub remote each: the root `D:\AureLysn` (`AureLysn/Aurelysn`, **private**), `05_Evasion/` (`AureLysn/Evasion`, **public**) and `04_Portfolio/` (`AureLysn/Portfolio`, **public**, including the website code in `Portfolio_Web/`).
   - The apps `Atelier` (`AureLysn/Atelier`, **private**) and `AureLysnOS` (`AureLysn/AurelysnOS`, **private**) are repositories of their own.
   - `AureLysn/Plugin` (**public**) has no folder of its own: each plugin release copies `01_Origine/03_Systems/Plugin/` into it from a fresh clone (`[[_SYSTEMS-MOC]]` §4.3).

   The same rule holds in all six: no commit on `main`; work on a branch in a worktree (§4; for `AureLysn/Plugin`, in the fresh clone), open a PR and merge it (`pr-va-merge`), then pull `main` into the main tree. A fix batch of `[[vault-audit-20261124]]` stops once its PR is open and merges only on Aurel's OK of that PR (`[[session-handoff-workflow]]` step 7). A push to one of the three public repositories publishes what it adds, so `pr-va-merge` §1 step 4 scans it first.
4. **Push once, at the close of the session** (Aurel, 2026-11-14): commit while working, then push the branch and open the PR when the handoff is written and the gates have passed — not after each commit. The vault's full end-of-session order is in `[[session-handoff-workflow]]`. In `05_Evasion/`, `library.db` is ignored and never committed (it left the history on 2026-11-30, `TD-022`); third-party book text (passages of published works, a store's files) is not committed to a public repository either: the scan of `pr-va-merge` §1 step 4 looks for it.

---

## 2. Commands Blocked by `PreToolUse` Hooks

| Forbidden Action | Hook | Required Alternative |
|---|---|---|
| `git mv` on `.md` notes | `chan_git_mv.py` | Rename inside Obsidian, or update all inbound wikilinks, add the old stem to `aliases:`, and run `vault_doctor.py` (`[[CLAUDE]]` Invariant 10) |
| `sed -i` / `sed --in-place` | `chan_sed_i.py` | Use `Edit` for single files or `vaultlib.write_keep_eol()` in Python (`[[ai-tool-and-environment-quirks]]`) |
| Temp scripts in `$TEMP` / `/tmp` | `chan_nhap_temp.py` | Put reusable scripts in `01_Origine/04_Tools/VaultTool/` or run `python -c "..."` |
| `<gate> \| tail; echo $?` | `chan_exit_sau_ong.py` | Run the gate without piping, or use `set -o pipefail` / `${PIPESTATUS[0]}` |
| Branch switch on `D:\AureLysn` (any subfolder outside `.claude/worktrees/`, since 0.12.0), `05_Evasion` or `04_Portfolio` | `chan_checkout_cay_chinh.py` | Create an external worktree (`D:\AureLysn-wt\<slug>`). A single-file restore (`git checkout -- <file>`, `git restore <file>`) asks since 0.12.0 (§3) |
| `git add -A` / `--all` / `.` / `./` / `:/` / `*` | `chan_git_pha_huy.py` | Stage files by path (`nhanh-va-commit` §3) |
| A push to a public repository (`AureLysn/Evasion`, `Portfolio`, `Plugin`), `gh repo create --public`, `gh repo edit --visibility public`, and a commit on `main` in a main tree (asks, since 0.11.0: D3 of `[[vault-audit-20261124]]`) | `chan_git_pha_huy.py` | Push to a public remote only after the disclosure scan of `pr-va-merge` §1 step 4 and Aurel's choice; commit on a branch in a worktree (§4). Already public: `git-cuu-ho` Case 6 |
| Permanent delete in the vault, a worktree or a store, or a recursive delete outside the scratchpad, temp and cache folders (asks) | `chan_xoa_vinh_vien.py` | Move to `_to_delete/<YYYY-MM-DD>/`, or work in the session scratchpad; delete only after Aurel confirms in the prompt |
| Editing `CLAUDE.md`, a `hooks.json`, `.claude/settings*.json`, a plugin manifest, an installed plugin or a hook rule note (asks) | `chan_sua_rao_chan.py` | Change guardrails only as a task Aurel gave; she confirms in the prompt |

---

## 3. Commands Requiring Explicit User Confirmation

Never execute any of the following without Aurel's explicit confirmation in the current turn. `chan_git_pha_huy.py` turns the Git items into a permission prompt on Claude Code (a block on other hosts), so the prompt is where Aurel confirms:
- `git reset --hard`, `git checkout -- .`, `git restore .`, `git clean -fd`
- `git checkout [<rev>] -- <path>` and `git restore <path>` on a single file (`[[12-user-profile]]` §3.1; asks since 0.12.0, AV-176)
- `git push --force` or `git push --force-with-lease`
- `git branch -D <branch>` on unmerged branches
- `git stash drop` or `git stash clear` (a dropped stash is very hard to get back)
- `git worktree remove --force` (it deletes the worktree's uncommitted changes; without `--force` Git refuses a dirty worktree, which is the safe default used by `pr-va-merge`), and `git worktree remove` on a worktree that still holds nested checkouts (§4.2): Git deletes those without `--force`, uncommitted files included (executed 2026-11-24)
- `rm` on any vault note or storage file (move to `_to_delete/<YYYY-MM-DD>/` instead — `[[CLAUDE]]` Invariant 3); since 0.8.0 `chan_xoa_vinh_vien.py` turns it into a permission prompt as well

---

## 4. Worktree Isolation (`git worktree`)

This is how every change is made (§1.3). The main tree stays on `main`; the branch lives in a worktree:
1. **Two locations; notes are committed from the first only** (Aurel, 2026-11-28; narrowed on 2026-12-04 by D2 of `[[vault-audit-20261124]]`):
   - `D:\AureLysn-wt\<branch-slug>`, outside the vault folder, for a worktree that a session creates itself, and the only place for a branch that will commit notes (step 2). For the root repository:
     ```bash
     git -C D:/AureLysn worktree add D:/AureLysn-wt/<slug> -b <type>/<slug> main
     ```
     The paths are absolute and the branch starts from `main`, so the command does the same from any folder, an app worktree included, whose own branch may lag behind `main`. For a branch that already exists, leave out `-b` and give the branch alone in place of `<type>/<slug> main`. For `05_Evasion/` or `04_Portfolio/`, prefix the slug with the repository so the names do not collide:
     ```bash
     git -C D:/AureLysn/05_Evasion worktree add D:/AureLysn-wt/evasion-<slug> -b <type>/<slug> main
     git -C D:/AureLysn/04_Portfolio worktree add D:/AureLysn-wt/portfolio-<slug> -b <type>/<slug> main
     ```
     A worktree of `05_Evasion/` or `04_Portfolio/` is not inside a vault root, so the vault tools need `--root` (or `AURELYSN_VAULT`) there; the gates are run from `D:\AureLysn` after the merge is pulled.
   - `D:\AureLysn\.claude\worktrees\<name>`, where the Claude Code desktop app creates a session's worktree of the root repository (step 3). A session opened in `05_Evasion/` or `04_Portfolio/` gets its worktree in that repository's own `.claude\worktrees\`, which its `.gitignore` also ignores (one in `05_Evasion/` on 2026-12-04). The app may clean such a worktree up with everything in it, gitignored nested checkouts and their uncommitted files included (AV-173 of `[[vault-audit-20261124]]`), so it serves only work that commits no notes and never holds nested checkouts. Here a note is any `.md` file, a plugin's `SKILL.md` or `README.md` included: when one is staged, the stale-index hook of `vault-ops` blocks the commit. Until `vault-ops` 0.12.0 it did so because the index check failed in a worktree without the nested checkouts (executed 2026-12-04); since 0.12.0 the index check passes there (option (c) of D2, below) and the hook blocks a staged `.md` file of the root in `.claude\worktrees\` outright, whatever the index says. In an app worktree cut from a `main` older than 0.11.1 the first lines of the message, printed by that worktree's own `vault_index.py --check`, may still say to add the checkouts: follow the hook's own lines after them. A session that starts there and has notes to commit makes a worktree of its own under `D:\AureLysn-wt\` (the command above, then step 2) before its first edit, and edits and commits there. Edits already made in the app worktree move as a patch: there, `git add -N <new files>` and `git diff HEAD --output=<patch> -- <paths>`, with the patch kept in the task's folder under `D:\AureLysn-wt\` (`[[ai-tool-and-environment-quirks]]` §5); `--output` writes the patch as Git makes it from any shell, where a PowerShell `>` would re-encode it and break Vietnamese text. In the new worktree, `git apply --3way <patch>`, which stages what it applies and keeps what `main` has changed since. Where both changed the same lines it exits 1 and leaves conflict markers, `main`'s side first, in a file marked unmerged: resolve them before the commit (both cases tried on a scratch repository on 2026-12-04, and `--output` with Vietnamese text on 2026-12-05).

   Neither location bloats the zip snapshots or the vault's file scans: the first is outside the vault folder; for the second, `snapshot.ps1` leaves out `.claude\worktrees`, `.vaultignore` lists `.claude/`, and a tool that walks the disk itself must skip it (`[[ai-tool-and-environment-quirks]]` §3, item 5).
2. **The two nested repositories in a worktree are optional.** Until `vault-ops` 0.12.0 a branch that commits notes needed them inside its worktree, because the stale-index hook rebuilt the index from disk and without them the notes of `04_Portfolio/` and `05_Evasion/` looked deleted (`[[plugin-benchmark-20261124]]` V9). Since 0.12.0 (2026-12-06, option (c) of D2 of `[[vault-audit-20261124]]`, AV-173) `vault_index.py` keeps the committed rows of a nested repository that is absent, so `--build` and `--check` need neither checkout. Add them, as detached checkouts and only in a worktree under `D:\AureLysn-wt\` (step 1), when the work reads those repositories or wants `vault_doctor` to resolve the links into them; without them, compare the doctor's errors with the pre-flight run (`[[09-gates]]` §1.1):
   ```bash
   git -C D:/AureLysn/04_Portfolio worktree add --detach <worktree>/04_Portfolio
   git -C D:/AureLysn/05_Evasion worktree add --detach <worktree>/05_Evasion
   ```
   They are there to be read: change those two repositories in a worktree of their own (step 1), and rebuild the index without `--include-fiction`, which would rewrite the fiction index of the nested checkout. Remove both before the outer worktree (`pr-va-merge` §3).
3. **Before the first commit in a worktree, check where you are with commands, not by reading files** (G10 of `[[plugin-benchmark-git-system-20261123]]`):
   ```bash
   git rev-parse --path-format=absolute --show-toplevel --git-dir --git-common-dir
   git -C <main tree> check-ignore -v .claude/worktrees
   ```
   The first command prints the top folder of the tree, then two paths: the same folder in a main tree, from any of its subfolders (`D:/AureLysn/.git`), where nothing is committed (§1.3), and two different ones in a linked worktree (`D:/AureLysn/.git/worktrees/<name>` and `D:/AureLysn/.git`). The last path names the repository: `D:/AureLysn/.git` for the root, `D:/AureLysn/05_Evasion/.git` or `D:/AureLysn/04_Portfolio/.git` for a nested one. A linked worktree whose top folder is under `D:/AureLysn-wt/` is one that a session made; one under `.claude/worktrees/` is an app worktree, where no notes are committed (step 1). The fresh clone of `AureLysn/Plugin` under `D:/AureLysn-wt/` (§1.3) is no worktree: like a main tree it prints its own `.git` twice, and it is the one such tree where a branch is committed. Run the second command in the main tree of that repository (`D:/AureLysn`, `D:/AureLysn/05_Evasion` or `D:/AureLysn/04_Portfolio`): it must exit 0 and name that repository's `.gitignore` line `.claude/` (lines 16, 7 and 3), so the repository does not track the worktrees that the Claude Code desktop app creates inside its `.claude/worktrees/<name>` (both commands executed 2026-12-04). `.vaultignore` lists `.claude/` too, which no Git command checks: read it. In an app worktree, give the app's `claude/<name>` branch a name of the vault's form before the first commit (`nhanh-va-commit` §1).
4. After the branch is merged into `main` by its PR (`pr-va-merge`), remove the worktree and delete the merged branch (`pr-va-merge` §3 steps 4–5).

---

## 5. Line Endings (`LF` vs `CRLF`)

The vault `.gitattributes` declares `text eol=lf` for `*.md`, `*.py`, `*.yaml`, `*.yml`, `*.json` and `*.txt` (`[[09-gates]]` §4): Git stores these with `LF` and converts a `CRLF` copy when it is staged. `*.db`, `*.epub`, `*.zip`, `*.bin` and `*.bak-*` are `binary`; `*.orig` is `-text` (bytes kept as they are). Other repositories may have no such file (`[[ai-tool-and-environment-quirks]]`):
- Always check `git diff --stat` before committing.
- In the vault, a tool that wrote `CRLF` into one of the six text types shows as the warning `CRLF will be replaced by LF`, not as a large diff. The file on disk is still wrong: write it back with `LF` via `vaultlib.write_keep_eol()`.
- In a repository without that declaration, or for a file type it does not list, a 5-line edit that shows a 200-line diff means the tool flipped line endings (`LF` ↔ `CRLF`). Restore and re-apply preserving the original line endings (`git-cuu-ho` Case 2).
