# Fork Progress

Last updated: 2026-12-02 by build session 1
Upstream base: 3.3.0 (d0b7d5a6850614ca809477c1af43d5d7da408726)
Active milestone: 1 Inventory and contract (not started)

## Waiting on a human
- Nothing.

## Milestones
| # | Name | Status | Pull requests | Report |
| --- | --- | --- | --- | --- |
| 0 | Baseline | done | #1 | reports/2026-12-01-milestone-0.md |
| 1 | Inventory and contract | not started | | |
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
- Confirm the fork matches upstream 3.3.0 or newer: compare `main` with upstream `main` by commit hash.
- Run `bash tests/run-safety.sh` on unmodified code and record the final line and duration.
- Add `PROGRESS.md`, `reports/`, the `docs/fork/` mirror and the `CLAUDE.md` pointer, then re-run the suite.
- Record tool versions and what later milestones are missing.

## Pinned versions
| Tool | Version | Checked how |
| --- | --- | --- |
| Upstream super-board | 3.3.0, commit d0b7d5a | `VERSION` file and `git rev-parse` on fork and upstream `main` |

Upstream release rule (decided 2026-12-02, delegated by Alec, change it if you disagree): a release is the `VERSION` file on upstream `main`, because upstream bumps `VERSION` in a reviewed commit and tags later (3.3.0 is untagged; newest tag is `v3.1.2`). The sync check at the start of each milestone reads upstream `main`'s tip commit, its `VERSION`, and its tags. A higher `VERSION` or a newer tag means a sync pull request before new work. A new tip commit with the same `VERSION` is recorded here and merged only if a founder says so.

Branch protection on `main` (set 2026-12-02): pull request required, no required approvals (one founder cannot approve their own pull request), force pushes and deletions blocked, administrators not forced. No required status checks yet.

Nothing has been downloaded yet. Gitea and OpenCode are pinned in Milestones 3 and 6.

## To verify
- Gitea release binary download and checksum from the build session (only the download host's index page was reached), Milestone 3
- Whether a Docker daemon can be started in the build session (the client is installed, no daemon is running), Milestone 3 if it is needed
- All "to verify" items in `docs/fork/Fork Architecture.md`, Milestones 1 to 6

## Later
- Decide whether pull request bodies use upstream's marker blocks or the four-part format in the working rules. The two formats differ.

## Log
- 2026-12-01: Milestone 0. Baseline suite green on unmodified d0b7d5a (64 suites). Added ledger, report, docs mirror and CLAUDE.md pointer. Opened pull request #1.
- 2026-12-02: Alec turned the open questions over to the build session: branch protection set on `main`, upstream release rule recorded above, pull request #1 merged by the session at his request (working rule 12 normally leaves merging to him).
