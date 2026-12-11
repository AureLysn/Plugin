---
name: finalize-chapter
description: "Commit a chapter's state after Gate 2 passes and Aurel approves: generate and apply its state delta via state_apply.py, mark it state_committed: true, and update the search index; also declare a whole story complete (status: final on every chapter). Use when accepting a finished chapter ('chốt chương', 'finalize-chapter', 'commit state', 'cập nhật trạng thái sau chương')."
---

# `finalize-chapter` — Chapter Finalization & World State Commit

> **Core Law (`[[07-state]]` & `[[09-gates]]`):**
> *Never update character states or pay off narrative hooks while a chapter is in draft.*
> State mutation occurs **only** when a chapter commits its state (`state_committed: true`, `[[07-state]]` §6) with explicit sign-off from Aurel. `status: final` is kept for a story Aurel declares complete (§3 below).
> The authoritative sequence is `[[07-state]]` §3; the steps below carry it out and must not contradict it.

---

## 1. Preconditions Before Finalization

1. Chapter prose in `<Project>/04_Manuscript/chapters/<arc>/ch<NN>/ch<NN>-chapter.md` is complete.
2. `chapter_gate.py --full` passed clean (`exit 0`), without `--skip`; a part Aurel waived is named in `ch<NN>-review.md` with Aurel's reason, and Aurel approves that commit (`[[09-gates]]` §2). At exit `1`, each line it names (a missed target, an AI-tell warning, a POV place to read, a secret it cannot check) goes to Aurel with the review, as `[[09-gates]]` §2 (Seam 2) says; what was read and what Aurel accepts is recorded in `ch<NN>-review.md`. Exit `2` never goes further.
3. `xuong-kiem` (or main session) ran `check-continuity` and `check-style`; the **main session** ran `finding_check.py` on the returned block and wrote its tables and what was done about each finding into `ch<NN>-review.md` beside the chapter (`xuong-kiem` may not write). No proven `FAIL` is open, and every unproven finding is decided (`shared/working-standard.md` §5). `state_apply.py --apply` refuses a chapter folder without a `*review*.md`; `--exempt-review` is used only when Aurel says the review is waived.
4. **Aurel explicitly approved finalization** (or the queue did, within the limits of `shared/working-standard.md` §4).

---

## 2. Six-Step Finalization Sequence

1. **Extract Proposed Delta (`<Project>/04_Manuscript/chapters/<arc>/ch<NN>/delta.yaml`):**
   Propose state transitions with explicit chapter citations (`source.ref`):
   - Characters: status changes, injuries, location changes
   - Relationships: relationship level or address shifts
   - Hooks: `open` → `partially_paid` | `paid_off` (referencing hook IDs)
   - Secrets: `known_by` / `suspected_by` additions (`known_by_add`; a list written over several lines or as a block goes to "CAN SUA TAY": add the name by hand)
   - Timeline: event timestamp and summary
   - `state_apply` writes only secrets, hooks, arcs and questions; characters, relationships, timeline, new entities and any key under `changes:` that it does not know go to "CAN SUA TAY"
2. **Preview via `state_apply.py` (Dry Run):**
   ```bash
   python 01_Origine/04_Tools/VaultTool/Tracking/state_apply.py <path-to-chNN-delta.yaml>
   ```
   Present the printed table of changes to Aurel for confirmation.
3. **Apply State Changes:**
   ```bash
   python 01_Origine/04_Tools/VaultTool/Tracking/state_apply.py <path-to-chNN-delta.yaml> --apply --yes
   ```
4. **Check the Commit Mark:**
   `state_apply --apply` writes `state_committed: true`, `state_committed_at: YYYY-MM-DD` and `last_updated` into the chapter named by the delta's `chapter:` (it prints the path). If it could not find the chapter note, write them by hand. If it says the delta was only partly applied (a note not found, an entry it could not write), do not mark the chapter: fix and apply the rest first (`[[07-state]]` §6). Leave `status` as it is (`draft` or `review`), and do not raise `revision_stage`: only Aurel does (`[[07-state]]` §5–§6).
5. **Create Chapter Summary:**
   Create `<Project>/04_Manuscript/chapters/<arc>/ch<NN>/ch<NN>-tong-ket.md` (the name the 25 existing chapter summaries carry) from `01_Origine/04_Tools/Templates/writing/Chapter-Summary-Note.md`.
6. **Rebuild Index & Run Gates:**
   ```bash
   python 01_Origine/04_Tools/VaultTool/Core/vault_index.py --build --include-fiction
   python 01_Origine/04_Tools/VaultTool/Core/vault_doctor.py --include-fiction
   python 01_Origine/04_Tools/VaultTool/Reporting/project_table.py
   ```
   The index command is the main tree's; in a worktree leave out `--include-fiction` (`[[session-handoff-workflow]]` step 5).
- Include `- Used: finalize-chapter` in the handoff block.

---

## 3. Declaring a Story Complete (`status: final`)

Only on Aurel's word that the whole story is finished (`[[07-state]]` §6, decision D-c):
1. List the chapters of the project; every one must be committed (`state_committed: true`, or already `final`). Stop and name any that is not.
2. Set `status: final` and `last_updated` on each chapter, and `status: completed` on the arcs and the project note.
3. Run `vault_index.py --build --include-fiction` and `vault_doctor.py --include-fiction`. In a worktree, as in step 6 above.
