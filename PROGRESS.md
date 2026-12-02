# Fork Progress

Last updated: 2026-12-02 by build session 2
Upstream base: 3.3.0 (d0b7d5a6850614ca809477c1af43d5d7da408726)
Active milestone: 1 Inventory and contract (pull request open, waiting for merge)

## Waiting on a human
- Review and merge pull request #2 (Milestone 1). Blocks Milestone 2. Since 2026-12-02.
- Founder answer on the close-reason label: `docs/fork/forge-inventory.md`, open question 3. Blocks Milestone 4 only. Since 2026-12-02.
- Both founders on what an approval reads on Gitea: `docs/fork/forge-inventory.md`, open questions 6 and 8. Blocks Milestone 5 only. Since 2026-12-02.

## Milestones
| # | Name | Status | Pull requests | Report |
| --- | --- | --- | --- | --- |
| 0 | Baseline | done | #1 | reports/2026-12-01-milestone-0.md |
| 1 | Inventory and contract | active, pull request open | #2 | reports/2026-12-02-milestone-1.md |
| 2 | Forge setting | not started | | |
| 3 | Gitea read path | not started | | |
| 4 | Gitea write path | not started | | |
| 5 | Gitea merge and approval | not started | | |
| 6 | OpenCode lane backend | not started | | |
| 7 | Run loop, installer, onboarding | not started | | |
| 8 | Lab end-to-end | not started | | |
| 9 | Local model trial | not started (parked) | | |
| 10 | Release and move home | not started | | |

## This session's plan
- Upstream sync check: tip commit, `VERSION` and tags against the recorded base.
- Write a script that lists every `gh` command in `scripts/`, `hooks/`, `workflows/` and `skills/`, with tests that fail without it.
- Generate `docs/fork/forge-inventory.md` and a JSON copy, write the Gitea answer for every command and the design note.
- Prove it: the script's `--check`, the new suite, and `bash tests/run-safety.sh` before and after.
- No behaviour change to the pack.

## Pinned versions
| Tool | Version | Checked how |
| --- | --- | --- |
| Upstream super-board | 3.3.0, commit d0b7d5a | `VERSION` file and `git rev-parse` on fork and upstream `main` |
| Gitea API description | v1.27.3, commit 146cc3eec57174711eac0e0a0c7b38670c6e3922 | `git ls-remote --tags` on go-gitea/gitea, then a sparse checkout of `templates/swagger/` at the tag. Read as data in a scratch folder. Nothing run. No published checksum for a single file. |
| Python for the inventory check | 3.11.18, 3.12.3, 3.13.18 | `python3 fork-tools/forge-inventory.py --check` gives the same result on all three |

Upstream release rule (decided 2026-12-02, delegated by Alec, change it if you disagree): a release is the `VERSION` file on upstream `main`, because upstream bumps `VERSION` in a reviewed commit and tags later (3.3.0 is untagged; newest tag is `v3.1.2`). The sync check at the start of each milestone reads upstream `main`'s tip commit, its `VERSION`, and its tags. A higher `VERSION` or a newer tag means a sync pull request before new work. A new tip commit with the same `VERSION` is recorded here and merged only if a founder says so.

Branch protection on `main` (set 2026-12-02): pull request required, no required approvals (one founder cannot approve their own pull request), force pushes and deletions blocked, administrators not forced. No required status checks yet.

No program has been downloaded yet. Gitea and OpenCode binaries are pinned in Milestones 3 and 6. No tag newer than v1.27.3 exists on go-gitea/gitea except `v1.28.0-dev` (checked 2026-12-02).

## To verify
- The ten open questions in `docs/fork/forge-inventory.md`, each with the milestone that tests it (3, 4, 5 or 7)
- The inventory script on Python 3.9 and 3.10 (not installed in the build session), Milestone 2
- Gitea release binary download and checksum from the build session (only the download host's index page was reached), Milestone 3
- Whether a Docker daemon can be started in the build session (the client is installed, no daemon is running), Milestone 3 if it is needed
- All "to verify" items in `docs/fork/Fork Architecture.md`, Milestones 1 to 6

## Later
- A Gitea path for `skills/super-collect/scripts/collect_prs.py` (the `prs` source). It is in no milestone.
- Whether skill docs get one neutral text or a text per code host (`docs/fork/forge-inventory.md`, open question 10).
- `gh` use outside the four scanned folders: `.github/scripts/publish-release.sh` (Milestone 10) and the tool check in `get.sh` (Milestone 7).
- "Fork Architecture" needs three small corrections (see the Milestone 1 report, Surprises). Proposed changes go to Alec first.
- Decide whether pull request bodies use upstream's marker blocks or the four-part format in the working rules. The two formats differ.

## Log
- 2026-12-01: Milestone 0. Baseline suite green on unmodified d0b7d5a (64 suites). Added ledger, report, docs mirror and CLAUDE.md pointer. Opened pull request #1.
- 2026-12-02: Alec turned the open questions over to the build session: branch protection set on `main`, upstream release rule recorded above, pull request #1 merged by the session at his request (working rule 12 normally leaves merging to him).
- 2026-12-02: Milestone 1. Upstream unchanged (tip d0b7d5a, `VERSION` 3.3.0, newest tag v3.1.2): no sync. Added the inventory script, its suite (65 suites now), `docs/fork/forge-inventory.md` and `.json`, and the Gitea answers. Design note: the compatibility layer holds. Opened pull request #2.
