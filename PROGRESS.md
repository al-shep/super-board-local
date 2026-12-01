# Fork Progress

Last updated: 2026-12-01 by build session 1
Upstream base: 3.3.0 (d0b7d5a6850614ca809477c1af43d5d7da408726)
Active milestone: 0 Baseline

## Waiting on a human
- Pull request for Milestone 0 not opened: the build session has no push access to the fork (GitHub account not linked). Branch `fork/m0-baseline` exists only as a patch, since 2026-12-01
- Merge the Milestone 0 pull request once it is open, Alec, since 2026-12-01
- Turn on branch protection for `main` on the fork, Alec, since 2026-12-01
- Question: upstream has no `v3.3.0` tag (newest tag is `v3.1.2`) although `VERSION` says 3.3.0. Is "upstream release" for sync checks the `VERSION` file on `main`, or a tag? Since 2026-12-01

## Milestones
| # | Name | Status | Pull requests | Report |
| --- | --- | --- | --- | --- |
| 0 | Baseline | active (work done, pull request not opened) | none yet | reports/2026-12-01-milestone-0.md |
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

Nothing has been downloaded yet. Gitea and OpenCode are pinned in Milestones 3 and 6.

## To verify
- Gitea release binary download and checksum from the build session (only the download host's index page was reached), Milestone 3
- Whether a Docker daemon can be started in the build session (the client is installed, no daemon is running), Milestone 3 if it is needed
- All "to verify" items in `docs/fork/Fork Architecture.md`, Milestones 1 to 6

## Later
- Decide whether pull request bodies use upstream's marker blocks or the four-part format in the working rules. The two formats differ.

## Log
- 2026-12-01: Milestone 0. Baseline suite green on unmodified d0b7d5a (64 suites). Added ledger, report, docs mirror and CLAUDE.md pointer on branch `fork/m0-baseline`. Pull request not opened: no push access.
