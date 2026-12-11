# Fiction Studio Working Standard (`shared/working-standard.md`)

Mandatory operating rules for every skill and subagent in **`story-studio`**.

---

## 1. Language Boundary (`[[CLAUDE]]` & `[[12-user-profile]]`)

1. **System & schema documents (`01_Origine/`):** English.
2. **Conversation with Aurel:** Vietnamese (`Mình` ↔ `Aurel` / `bạn`).
3. **Fiction project notes & chapters (`05_Evasion/01_Oeuvre/`):**
   - Prose chapters (`type: chapter`) are written in the target literary language of the project (Vietnamese or Chinese/Japanese as specified in the project's `02_Story_Bible/style/targets.md`).
   - Entity notes, outlines, and summaries inside `05_Evasion/01_Oeuvre/` preserve bilingual terms and original character/skill aliases (`aliases:`) so cross-language search (`vault_index.py --query ... -f`) resolves every name.

---

## 2. Provenance & Evidence Precedence (`[[03-precedence]]`)

1. **Every `type: fact` or canon claim requires provenance:**
   ```yaml
   canon_layer: fic_explicit   # or official_canon, author_confirmed, project_locked, etc.
   source:
     type: fic_text            # fic_text | author_comment | franchise_canon | fandom_wiki | user_input | inference
     ref: "ch12, §3 — quoted passage or event"
   authority: original_author  # original_author | franchise | fandom | user | ai
   confidence: 0.95            # authority: ai can NEVER have confidence: 1.0
   ```
2. **Distinguish `planned` from `occurred` (`[[CLAUDE]]` Invariant 7):**
   - Outlines (`type: chapter_plan`, `status: planned`) and draft chapters (`status: draft`) are **not** canon history.
   - Only events from committed chapters (`state_committed: true`, or `status: final`; their events `status: occurred`) update character state or pay off hooks (`[[07-state]]` §6). `final` is kept for a story Aurel declares complete; a chapter's `revision_stage` (`ai_draft` → `read` → `rough_edited` → `retouched`, raised only by Aurel) says how far the prose has come, not whether it is story history (§5).

---

## 3. Reading Ledger Law for Long Sources (`[[reading-ledger-rule]]`)

When extracting entities, tropes, or canon from a multi-chapter source:
- Maintain the reading ledger in the source note (`01_Project-canon/sources/<source>.md`, coverage section; `sources/_MOC.md` when one source spans several notes) recording exact chapter ranges read (`executed` / `inspected`), word counts, and extracted notes.
- Never claim "read all chapters" if only a sample or grep search was run.
- **Web novel sites (wikicv.org, convert sites and similar):** read one chapter at a time with a pause between pages. Open the table of contents, then only the chapters needed; to search by keyword, ask Aurel which chapters first. Never fetch dozens of chapters in a row from the browser: on 2026-11-17 a scan of about 70 parts got Aurel's own IP blocked by wikicv.org (Cloudflare 1006). These sites block bots, and the block falls on Aurel's IP. *(Moved here from session memory on 2026-11-23, Aurel: story rules load only for story work.)*

---

## 4. Two-Gate Fiction Writing Protocol (`[[session-handbook]]` & `[[09-gates]]`)

1. **Gate 1 — Pre-Drafting (`plan_gate.py` + Aurel Approval):**
   - Run `plan_gate.py --project <CODE>` before outlining (the earlier stages are in place), complete the `chapter_plan` (`type: chapter_plan`), dispatch `xuong-kiem` (`review-plan`), and **wait for Aurel to approve the outline** before writing chapter prose (`write-chapter`).
   - In a project whose own notes record that Aurel dropped chapter plans, the approved arc outline and a chapter brief take the plan's place; the condition and the brief are in `write-chapter` §1. Every other project needs the plan.
2. **Gate 2 — Pre-Finalization (`chapter_gate.py` + `xuong-kiem` + Aurel Sign-off):**
   - Run `chapter_gate.py <chapter.md>` (it measures style targets, banned phrases and broken output, repeats with `--corpus`, and runs `style_metrics`, `ai_tells_check` and `pov_leak_check`), and dispatch `xuong-kiem` (`check-continuity`, `check-style`). The main session checks the returned findings (§5) and writes them and the fixes into `ch<NN>-review.md` beside the chapter; `state_apply.py` refuses to apply without it.
   - Apply `state_apply.py` (which marks the chapter `state_committed: true`; `status` stays) **only** after Aurel approves the chapter and the gates pass: `exit 0`, or `exit 1` with every named line read, recorded and approved as `[[09-gates]]` §2 (Seam 2) says.
3. **One exception to "Aurel approves" (Aurel, 2026-10-25), inside a queue only:** when a project's queue has `config.auto_approve` on, `giao_viec.py auto` may approve the plan stop and the commit stop of a chapter by itself — only if the review step recorded its count of serious findings, the fix step left 0 of them, and the measured gate passed (`plan_gate` for the plan; for the commit, `chapter_gate.py` run again at that moment with exit `0` and nothing of it waived, `min_length` included, and a `state_apply` dry run that names no missing note and touches no secret). The recorded basis gives these numbers. Every such approval is listed for Aurel to look at afterwards (`seen`). The arc gate, and anything outside a queue, always waits for Aurel.

---

## 5. Audit Findings Carry a Quotation (0.19.0, `[[plugin-benchmark-20261124]]` S1)

An auditor can report a line that the text does not contain. A finding therefore counts only with the
words it is about. This binds `xuong-kiem`, the main session when it audits, and the GPT beta read of
`viet-ba-model`.

1. **Format.** One JSON block carries all findings of a report; a clean report is `{"items": []}`.
   ```json
   {"items": [
     {"severity": "FAIL", "category": "pov",
      "quote": "the sentence as it stands in the chapter",
      "problem": "what is wrong with it",
      "against": {"file": "05_Evasion/01_Oeuvre/…/secrets/x.md", "quote": "the words it contradicts"}}
   ]}
   ```
   - `severity`: `FAIL` (nặng: must be settled before finalization) · `WARN` (vừa) · `NOTE` (nhẹ).
   - `category`, from this list only: `pov` · `timeline` · `state` (injuries, objects, clothes, positions) · `address` ·
     `branch` · `canon` · `hook` · `missing` · `logic` · `repetition` · `style` · `voice` · `dialogue` · `language` ·
     `pacing` · `structure` (plans). The meaning of each is in `finding_check.py`.
   - `quote`: copied from the audited file, in its own language, never translated or retold. `[...]` stands for a
     left-out stretch. At least six Han characters or four words; two words are enough for `style`, `voice`,
     `dialogue` and `language`.
   - `against`: the other side of a contradiction, as file and words. Give it whenever the claim is that the text
     disagrees with a note, an earlier chapter or itself.
   - `missing`: what the plan demands and the chapter lacks cannot be quoted from the chapter. Quote the plan in
     `against` instead.
2. **Check**, from `D:\AureLysn`:
   ```bash
   python 01_Origine/04_Tools/VaultTool/Validation/finding_check.py --target <chapter.md> <findings.json | ->
   ```
   Exit `0` every finding is proven, `1` at least one is not, `2` nothing readable. White space never counts;
   quotation marks, dashes and full-width forms may differ. The auditor runs it on its own block (`-` reads stdin)
   and corrects what it misquoted. The caller runs it again on the block it received, before any change to the
   chapter: after a fix the quoted line is gone.
3. **Unproven findings** are neither errors nor nothing. The main session decides each one: right, then it adds the
   quotation; wrong, then it refutes it in the review note with the reason. An undecided unproven `FAIL` is still open:
   it counts in `giao_viec.py done --nang` and it stops `finalize-chapter`.
4. **Record.** `--md` prints the two tables (proven, unproven) for `ch<NN>-review.md`.
