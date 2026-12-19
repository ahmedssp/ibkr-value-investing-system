# Handoff Approvals Patch — 2026-12-19

**Project:** IBKR Value Investing System (Master Plan v4.4)
**Purpose:** records the user's approvals of 2026-12-19 and the state verified in this session. It is a **patch to merge** into `AGENT_HANDOFF.md` and `PROJECT_STATUS.md`. Those two files, `GIT_MIGRATION_PLAN.md`, `MIGRATION_SOURCE_MANIFEST.sha256`, and `IMPLEMENTATION_GAP_ANALYSIS.md` were **not available** in the session that wrote this patch, so none of them was edited or recreated.
**Authority order:** user's latest message > Master Plan v4.4 (and approved addenda) > verified evidence > handoff files. Where an older handoff or the continuity protocol conflicts with the approvals below, the approvals win.

---

## 1. User-approved decisions (2026-12-19)

- `GIT_MIGRATION_PLAN.md` is approved.
- A **private GitHub repository** is the primary store; **Google Drive is backup/archive**.
- Repository name: `ibkr-value-investing-system`; private; no collaborators.
- The nested audit folder is flattened in the repository.
- The `.skill` file and `draft/` stay in Drive only.
- The NVDA DCF study never enters the repository and is never opened.
- Drive backups: **new files only**, inside a new folder `_git_backups/`. The user must confirm **before the first Drive write**. Existing Drive files are never modified or moved.
- Treat the Drive copies as the baseline. The local project folder, `generic_filter_test(1).csv`, and the old source plans are not available now and must not block work.

## 2. Not done / not authorized

- The repository has not been created and nothing has been migrated.
- **Phase 1 has NOT started and is NOT authorized.**
- Phase 0 is awaiting the user's acceptance.
- No Drive write has been confirmed or made.

## 3. Safety boundaries (unchanged)

- Paper only, `127.0.0.1:7497`; never `7496`. No order code of any kind.
- IBKR-only company and financial data (Option A). Missing data stays `UNRESOLVED` / `NOT_AVAILABLE` / `DISABLED_BY_IBKR`.
- No change to TWS settings, API permissions, or subscriptions.
- No GitHub token in chat.

## 4. State verified in this session (read-only)

Source: Google Drive folder `1s-el_kBJcljA-6HvSwvlS9mFFZAM7JzX`, listed 2026-12-19. File sizes were compared; **no SHA-256 was recomputed**.

| Location | Non-folder files | Notes |
|---|---:|---|
| Folder root | 5 | `IBKR_AGENT_HANDOFF_AND_CONTINUITY.md` (18,036 B), `00_START_HERE.md` (4,175 B), `ibkr-v4-4-builder.skill` (35,281 B), `IBKR_Master_Plan_v4_4_Merged.md` (54,166 B), `V4_ENVIRONMENT_AND_ENTITLEMENT_ADDENDUM.md` (11,050 B) |
| `draft/` | 4 | Stray `SKILL.md` (8,127 B), the NVDA study, and the **older** plan (53,680 B) and addendum (11,023 B) |
| `ibkr_generic_filters_test/` | 7 | Script, README, `run_test.bat`, and four output files under `output/generic_filter_test_20261216_150916/` |
| `ibkr_api_capability_audit/` (nested twice) | 12 | Script, README, `run_audit.bat`, `requirements.txt`, and eight output files under `output/ibkr_audit_20261216_141253/` |
| **Total** | **28** | Matches the "28 Drive hashes" count the user gave |

- The root plan, addendum, `00_START_HERE.md`, and `.skill` have the same byte sizes as the current versions made in this project (54,166 / 11,050 / 4,175 / 35,281). Same size is a strong hint, not proof of identical content.
- Evidence file sizes match the originals: `generic_filter_test.csv` 96,281; `scanner_parameters.xml` 1,835,070; `filter_metadata.json` 6,541.

## 5. Discrepancies and blockers

1. **Missing inputs:** `GIT_MIGRATION_PLAN.md`, `MIGRATION_SOURCE_MANIFEST.sha256`, `AGENT_HANDOFF.md`, `PROJECT_STATUS.md`, and `IMPLEMENTATION_GAP_ANALYSIS.md` were neither uploaded nor found by title in Drive. Only `IBKR_AGENT_HANDOFF_AND_CONTINUITY.md` (a different, procedural file) exists. Step 2 of section 6 of the Git plan and the 28-hash re-verification cannot proceed until the manifest and plan are provided.
2. **Conflicting storage rule:** the Drive file `IBKR_AGENT_HANDOFF_AND_CONTINUITY.md` ends with a section saying Google Drive is the *primary* store and that agents should save and update files in Drive. The approved decision above (Git primary; Drive backup with new files only after confirmation) overrides it. Update that file's last section when the user permits changes.
3. **Stale copies:** the plan and addendum in `draft/` are older versions. Use the root files.
4. **Hash re-verification method:** the Drive connector returns file text, not bytes the sandbox can hash, and the 1.8 MB XML is too large to pass through chat. Hashes must be checked from a downloaded copy of the Drive folder (for example `Get-FileHash <file> -Algorithm SHA256` in PowerShell against the manifest) or by uploading the manifest and files to a session that can hash them.

## 6. Paste-ready blocks

### For `PROJECT_STATUS.md` — Decisions

```markdown
### User approvals — 2026-12-19
- Git migration plan approved. Private GitHub repo `ibkr-value-investing-system` is primary; Google Drive is backup/archive.
- Repo private, no collaborators. Nested audit folder flattened. `.skill` and `draft/` stay in Drive only. NVDA DCF study never in the repo and never opened.
- Drive backups: new files only, in `_git_backups/`; user confirms before the first Drive write; existing Drive files never modified or moved.
- Not available now (do not block on them): local project folder, `generic_filter_test(1).csv`, old source plans.
- Status: repository NOT created; nothing migrated; Phase 0 awaiting acceptance; Phase 1 NOT started and NOT authorized.
```

### For `AGENT_HANDOFF.md` — sections 5 and 6

```markdown
#### User-approved decisions
- Git migration plan approved (2026-12-19, user message). Private GitHub repo `ibkr-value-investing-system` is primary; Drive is backup/archive in `_git_backups/` (new files only, confirm before first write).
- This overrides any older text saying Drive is the primary store.

## 6. Approval and Safety Gate
- Actions explicitly authorized: read-only review; preparing migration deliverables as downloads.
- Actions not authorized: starting Phase 1; creating the repository or pushing; any Drive write before the user confirms; modifying or moving existing Drive files; opening the NVDA DCF study; TWS API runs; any TWS or subscription change.
- Approval needed before next step: yes — user confirmation before the first Drive write; user acceptance of Phase 0 before Phase 1.
- Next action type: read-only (re-verify the 28 hashes once the manifest is provided).
```

## 7. Next actions (blocked on inputs)

1. User provides `GIT_MIGRATION_PLAN.md` and `MIGRATION_SOURCE_MANIFEST.sha256` (and, if available, `AGENT_HANDOFF.md`, `PROJECT_STATUS.md`, `IMPLEMENTATION_GAP_ANALYSIS.md`).
2. Re-verify the 28 hashes, then follow section 6 of the Git plan starting at step 2.
3. Merge the blocks in section 6 into the two real files.
