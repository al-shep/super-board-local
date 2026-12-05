# Fork Progress

Last updated: 2026-12-04 by build session 4
Upstream base: 3.3.0 (d0b7d5a6850614ca809477c1af43d5d7da408726)
Active milestone: 2 Forge setting (not started)

## Waiting on a human
- Review and merge pull request #3 (the Gitea answers checked against a running Gitea 1.27.3). Blocks Milestone 2. Since 2026-12-03.
- Review and merge pull request #4 (the `docs/fork/` copy of the updated "Fork Architecture"). Blocks nothing. It shares no file with #3, so either can go first. Since 2026-12-04.
- Founder answer on the close-reason label: `docs/fork/forge-inventory.md`, open question 3. Blocks Milestone 4 only. Since 2026-12-02.
- Both founders on what an approval reads on Gitea: `docs/fork/forge-inventory.md`, open questions 6, 8 and 11. Question 11 is new: the robot's token cannot read the approver's permission. Blocks Milestone 5 only. Since 2026-12-02.
- The lab's branch protection needs an approvals whitelist that names only people. "Fork Architecture" requires it since 2026-12-04 (security notes), and the Pulsar project sets it up with the lab (`docs/fork/forge-inventory.md`, open question 12). Blocks Milestone 8 only. Since 2026-12-03.
- A question for Alec: may the live probe scripts go into the repo before Milestone 3 starts `tests-live/`? Until he answers they stay outside the repo (see "Later"). Blocks nothing. Since 2026-12-03.
- A question for Alec: turn on GitHub Actions for the fork? It enables three workflows: the checks, the public map pages and the release. Blocks nothing. Since 2026-12-03.
- A question for Alec: "Agent Working Rules" says the builder never merges (rule 12) and that Alec updates a project doc himself (last paragraph). The project instructions allow a merge after a report and his permission, and he has asked the session to merge #1 and #2 and to apply the "Fork Architecture" changes. Reword the rules to match? Blocks nothing. Since 2026-12-03.

## Milestones
| # | Name | Status | Pull requests | Report |
| --- | --- | --- | --- | --- |
| 0 | Baseline | done | #1 | reports/2026-12-01-milestone-0.md |
| 1 | Inventory and contract | done | #2, #3, #4 | reports/2026-12-02-milestone-1.md, reports/2026-12-03-milestone-1.md |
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
- Done: applied the 15 "Fork Architecture" changes Alec approved on 2026-12-04 to the doc in his folder. Proof: a script took every text from the proposal and checked that each new text appears once and each replaced text is gone. His copy's sha256 starts b17df12a.
- Done: refreshed `docs/fork/Fork Architecture.md` in pull request #4, byte for byte. Proof: the same sha256, and the offline suite.
- Next session: if #3 is merged, start Milestone 2 with the upstream sync check.

## Pinned versions
| Tool | Version | Checked how |
| --- | --- | --- |
| Upstream super-board | 3.3.0, commit d0b7d5a | `VERSION` file and `git rev-parse` on fork and upstream `main` |
| Gitea API description | v1.27.3, commit 146cc3eec57174711eac0e0a0c7b38670c6e3922 | `git ls-remote --tags` on go-gitea/gitea, then a sparse checkout of `templates/swagger/` at the tag. Read as data in a scratch folder. Nothing run. No published checksum for a single file. |
| Python for the inventory check | 3.9.25, 3.10.20, 3.11.18, 3.12.3, 3.13.18 | `python3 fork-tools/forge-inventory.py --check` gives the same result on all five. The whole offline suite passes on 3.9.25, 3.10.20 and 3.13.18 |
| CPython 3.9.25 and 3.10.20 (test only) | python-build-standalone 20251031 and 20260718 | Installed by uv 0.11.32, which checks each download against its recorded checksum. Kept in a scratch folder |
| Gitea (test only) | 1.27.3, `gitea-1.27.3-linux-amd64`, 126,007,248 bytes | From the go-gitea/gitea release on GitHub. `sha256sum -c` against the published `.sha256`: OK (4da93c2c10b6980c359bcb86d5573ebfd7770e2e151756534edee24c8c12d971, the same value dl.gitea.com publishes). Run only in a scratch folder, as a normal user, on 127.0.0.1. Deleted at the end of the session |
| jq | 1.7 | `jq --version`. Compiles all 17 `--jq` filters in the inventory |

Upstream release rule (decided 2026-12-02, delegated by Alec, change it if you disagree): a release is the `VERSION` file on upstream `main`, because upstream bumps `VERSION` in a reviewed commit and tags later (3.3.0 is untagged; newest tag is `v3.1.2`). The sync check at the start of each milestone reads upstream `main`'s tip commit, its `VERSION`, and its tags. A higher `VERSION` or a newer tag means a sync pull request before new work. A new tip commit with the same `VERSION` is recorded here and merged only if a founder says so.

Branch protection on `main` (set 2026-12-02): pull request required, no required approvals (one founder cannot approve their own pull request), force pushes and deletions blocked, administrators not forced. No required status checks yet.

The Gitea binary above was downloaded on 2026-12-03 for the live check Alec asked for. Milestone 3 downloads it again for the live suite. OpenCode is pinned in Milestone 6. No tag newer than v1.27.3 exists on go-gitea/gitea except `v1.28.0-dev` (checked 2026-12-02).

## To verify
- The questions still open in `docs/fork/forge-inventory.md`: 3, 5, 6 and 8 to 13. Questions 1, 2, 4 and 7 were answered by the live check on 2026-12-03
- What the live check did not cover: `jq` against gh's built-in jq (Milestone 3), CODEOWNERS, Gitea Actions results, required status checks, organisation-owned repos and team permissions (Milestone 5)
- The upstream workflow on GitHub Actions. It has never run on the fork: turning it on is a repo setting
- Whether a Docker daemon can be started in the build session (the client is installed, no daemon is running), Milestone 3 if it is needed
- All "to verify" items in `docs/fork/Fork Architecture.md`, Milestones 1 to 6

## Later
- A Gitea path for `skills/super-collect/scripts/collect_prs.py` (the `prs` source). It is in no milestone.
- Whether skill docs get one neutral text or a text per code host (`docs/fork/forge-inventory.md`, open question 10).
- `gh` use outside the four scanned folders: `.github/scripts/publish-release.sh` (Milestone 10) and the tool check in `get.sh` (Milestone 7).
- "Build Plan" (Milestones 4, 5 and 8) and "Test Plan" (the seeding script, and what the live suite covers) repeat points the live check settled: drafts and exclusive labels are answered, and a second robot account must not be able to approve. Propose wording to Alec. Change nothing before he agrees.
- The live probe scripts (`probe.py` to `probe4.py`) and their output are in the owner's `progress reports/2026-12-03-gitea-probe/` folder, not in the repo. "Test Plan" puts the live suite in `tests-live/` from Milestone 3: they become its start then.
- Decide whether pull request bodies use upstream's marker blocks or the four-part format in the working rules. The two formats differ.

## Log
- 2026-12-01: Milestone 0. Baseline suite green on unmodified d0b7d5a (64 suites). Added ledger, report, docs mirror and CLAUDE.md pointer. Opened pull request #1.
- 2026-12-02: Alec turned the open questions over to the build session: branch protection set on `main`, upstream release rule recorded above, pull request #1 merged by the session at his request (working rule 12 normally leaves merging to him).
- 2026-12-02: Milestone 1. Upstream unchanged (tip d0b7d5a, `VERSION` 3.3.0, newest tag v3.1.2): no sync. Added the inventory script, its suite (65 suites now), `docs/fork/forge-inventory.md` and `.json`, and the Gitea answers. Design note: the compatibility layer holds. Opened pull request #2.
- 2026-12-03: Alec approved the merge of pull request #2 and the session merged it at his request (working rule 12 normally leaves merging to him). The checks he asked for: the offline suite passes on Python 3.9.25 and 3.10.20 (65 suites each); the inventory suite fails as designed when a `gh` call changes and passes again after `--write`; the Gitea answers were tried on a throwaway Gitea 1.27.3 (44 of the 81 answers now carry a live fact, two were corrected, open questions 1, 2, 4 and 7 answered, 11 to 13 added). Opened pull request #3. Sent Alec the proposed "Fork Architecture" wording: not applied.
- 2026-12-04: Upstream unchanged (tip d0b7d5a). Alec approved all 15 "Fork Architecture" changes and asked the session to apply them ("Agent Working Rules" leaves the doc edit to him). Applied in his folder and opened pull request #4 for the `docs/fork/` copy.
