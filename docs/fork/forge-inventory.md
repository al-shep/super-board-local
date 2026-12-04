# Forge inventory

*Every `gh` command the pack runs or tells an agent to run, with the Gitea answer for each. This is Milestone 1 of the "Build Plan". Measured on upstream 3.3.0 (commit d0b7d5a). Gitea answers were checked against the Gitea v1.27.3 API description, and on December 3, 2026 against a running Gitea 1.27.3. Items marked "to verify" have not been tested.*

- Everything below the marker line near the middle of this file is generated. Regenerate it with `python3 fork-tools/forge-inventory.py --write`.
- The Gitea answer for each command is hand-written in `fork-tools/forge-answers.json`. A "Live:" part says what the running Gitea showed.
- The machine-readable copy is `docs/fork/forge-inventory.json`.

## Design note

**The compatibility layer holds.** The list of `gh` commands is finite and regular enough for the design in "Fork Architecture": a `gh`-compatible command for Gitea, plus a Gitea code path in the few scripts that use GraphQL.

Why:

- **The pack itself runs 36 distinct commands** at 92 call sites in 20 files. That is the hard contract.
- **Those 36 split cleanly.** 17 are answered from Gitea REST endpoints that exist in 1.27.3. 6 are project board commands, answered from the status labels. 6 are GraphQL queries that get a Gitea path in their script. 7 only have a meaning on GitHub.
- **The other 209 call sites are text:** 14 in prompts and 195 in skill docs. They add 45 commands. 25 of those need nothing built (GitHub sign-in steps, family names, forbidden examples). 18 are ordinary commands the layer answers. 2 are one GraphQL mutation for review threads.
- **Nothing was found that the layer cannot express.** Every Gitea endpoint named in the answers below is in the 1.27.3 API description.

The live check on December 3, 2026 did not change that. It confirmed the answers it could test and corrected two. One of the two is a new problem for Milestone 5: who may read a permission. See "What the live check showed".

Three things differ from what "Fork Architecture" expected. None breaks the design. Each one moves some work.

1. **More files use GraphQL than the five it lists.** 16 call sites in 8 files. `super-board-deps.sh` and `super-board-status.py` need a Gitea path as well, and later `collect_prs.py` in super-collect. `super-board-setup.py` has six, all in `board-migrate`, which works on a GitHub Projects board. On Gitea that verb creates the status labels instead (Milestone 7). The two rate-limit scripts need no Gitea path: the layer answers `gh api rate_limit` with a fixed quota, and `super-board-gh-guard.sh` already keeps that answer when its GraphQL reading fails.
2. **Two thirds of the pack's calls are indirect.** Only 30 of the 92 are a plain `gh ...` command. 38 go through `super-board-github-read.py --kind <shape> -- <args>` and 24 through wrapper functions. The read helper still runs `gh` itself, so a `gh` placed first on `PATH` catches them all. But the helper checks the shape of every answer, and at least 19 of its 27 shapes are in use. So the layer's real contract is "these commands, in exactly these shapes". The shapes are in `validate()` in `scripts/super-board-github-read.py`.
3. **`--jq` is part of the contract.** 17 distinct filters are in use. `gh` has jq built in, so the layer must run each filter itself. `jq` is already a required tool, so the layer pipes its answer through it. No new dependency. To verify: that jq 1.7 and gh's built-in jq agree on these filters.

## What the live check showed

*Run on December 3, 2026 against a throwaway Gitea 1.27.3: the official release binary with its checksum verified, a SQLite database, invented accounts and repos, 127.0.0.1 only. A fact about a command is also in the "Live:" part of that command's answer. The probe scripts and their raw output are kept outside the repo, with the owner's progress reports.*

Confirmed:

- **Paths.** All 14 REST paths that the answers call "the same" answer on Gitea.
- **The pinned merge.** A wrong head commit answers HTTP 409 and merges nothing. An approved, pinned squash merge works. It reads back as merged, with the subject the caller passed and the head branch deleted.
- **The evidence pair.** The read helper's own check accepted Gitea's diff against Gitea's counts in every case tried, up to 122 files, a 3,000-line file and a 12,000-character line.
- **Exclusive labels.** Adding a `status/*` label removes the previous one in the same call. Open question 1 is answered.
- **Drafts.** A `WIP:` or `[WIP]` title prefix is the draft switch. Open question 2 is answered.
- **Comments.** One answer held all 60 comments of a test issue. An untouched comment keeps `updated_at` equal to `created_at`. Open question 7 is answered.
- **Closing words.** Gitea's nine closing words are the same as GitHub's, and the issue timeline records the link. Open question 6 is answered in part.
- **Review threads.** Resolving works, and an unresolved thread can be found. Open question 4 is answered.

Corrected:

- **Reading a permission.** A write collaborator may ask only about itself. So the robot's token cannot check the person who approved. Open question 11.
- **Creating a label.** Gitea accepts two labels with the same name. The layer must look the name up first.
- **The rate limit answer** (found on re-reading "Fork Architecture", not by the live check). It said no guard ever sleeps. "Fork Architecture" asks for a polite fixed pause. The answer now leaves that to Milestone 3.
- **Two cross-references** (found on re-reading). The answers for `gh issue edit` and for the open-issues query named the wrong "hardest command".

New:

- **A second robot can approve.** With one required approval and no whitelist, a second robot account with write access approved the first robot's pull request, and the merge went through. An approvals whitelist that names only people stopped it. Open question 12.
- **Bot accounts.** Gitea 1.27.3 can create an account of type "bot". It has no password and is absent from user search and from the admin's user list. The API shows no difference between a bot and a person. Open question 13.
- **"Please try again later".** Gitea answers a merge with HTTP 405 and this text while it is still checking the pull request. The layer must wait and ask again, not report a refusal.
- **Own approval.** Gitea refuses an approval of one's own pull request (HTTP 422). A read-only account's approval does not count.
- **Direct push.** A push to the protected `main` by a write collaborator is refused.

Not tested:

- Whether `jq` and `gh`'s built-in jq agree. `jq` 1.7 compiles all 17 filters.
- CODEOWNERS, Gitea Actions results and required status checks.
- Repos owned by an organisation, and team permissions. Every test used a repo owned by one account.
- Anything on GitHub. The session never ran a real `gh` call.

## Gitea answer by group

**Plain commands** (`gh issue`, `gh pr`, `gh label`, `gh repo`, `gh auth`).

- The layer turns each one into Gitea REST calls and prints what `gh` would print.
- The work is in the field names. `gh --json` uses its own names (`headRefOid`, `mergeCommit`, `changedFiles`, `nameWithOwner`). Gitea's REST uses others (`head.sha`, `merge_commit_sha`, `changed_files`, `full_name`). The table of fields asked for, below, is the full list to map.
- Gitea wants label ids in some places where `gh` takes names. The layer looks them up.

**REST calls** (`gh api <path>`).

- 14 of the 21 paths are the same path on Gitea. Its REST API follows GitHub's for issues, comments, labels, pull requests and collaborators. The layer fills in `{owner}` and `{repo}` as `gh` does and passes the call through.
- 7 are not: the rate limit, check runs, finding a pull request by its head branch, removing a label by name, a user's node id, and repository invitations (two calls).

**GraphQL** (`gh api graphql`).

- The layer refuses GraphQL, as "Fork Architecture" says. A query cannot be translated in general.
- Six query shapes get a Gitea path where they are used: the board (three shapes in `super-board-card.sh`, one of them also in `super-board-status.py`), the approval snapshot, the open-issues read for dependencies and issue history, and the merged pull request search in super-collect.
- One mutation is accepted by name, because skill docs tell lanes to run it: resolving a review thread.
- The rest is GitHub-only: `board-migrate` and the GraphQL rate limit.

**Project board commands** (`gh project`).

- Gitea 1.27.3 has no board API. In the API description, issues carry a `projects` field, but there is no endpoint for columns.
- In `labels` mode the layer acts as one board per repo with one Status field. Its options are the seven `status/<Column>` labels.
- The same six commands are run by five scripts (`super-board-run.sh`, `super-board-setup.py`, the two filing scripts and `super-collect-file.sh`). Answering them in the layer keeps those scripts unchanged.

## The five hardest commands

1. **The pinned merge.** `gh pr merge <PR> --squash --delete-branch --match-head-commit <sha>` in `scripts/super-board-merge-gate.sh`.
   - Gitea: `POST /repos/{owner}/{repo}/pulls/{index}/merge` with `do: squash`, `head_commit_id` and `delete_branch_after_merge`.
   - The gate trusts only the exit status, then reads the pull request back. So the layer must exit non-zero unless Gitea confirmed the merge, and must report the squash commit as `mergeCommit.oid`.
   - Checked live: a wrong `head_commit_id` answers HTTP 409 `head out of date`. A refusal answers HTTP 405 with its reason. `Please try again later` is also HTTP 405 and only means Gitea is still checking.
   - Milestone 5. Own pull request, both founders.
2. **The evidence pair.** `gh pr view <PR> --json files,labels,body,additions,deletions,changedFiles`, then `gh pr diff <PR>`.
   - The read helper counts the files and the added and removed lines in the diff and compares them with the first answer. A mismatch halts the run.
   - Gitea: three endpoints (`pulls/{index}`, `pulls/{index}/files`, `pulls/{index}.diff`) that must agree line for line, including renames, binary files and file lists longer than one page.
   - The layer must not compute the counts from the diff. That would make the check compare the diff with itself.
   - Checked live: the read helper's own check accepted every case tried, including renames, binary files, 122 files and a 12,000-character line.
   - Milestone 3, with a recorded fixture for each of those cases. If Gitea's own numbers ever disagree with its own diff, that is a founder decision.
3. **Draft pull requests.** `gh pr create --draft` and `gh pr ready <PR>`, in the lane docs.
   - In 1.27.3 a pull request has a `draft` field when read. The create and edit bodies have none.
   - Checked live: the draft switch is a `WIP:` or `[WIP]` title prefix. `draft` in a body is ignored. A draft cannot be merged (HTTP 405).
   - So the prefix is gone from the title before any merge. Checked live: when the caller passes a subject, as the gate's `--subject` does, the squash commit carries exactly that subject.
   - The layer must add the prefix on the way in and hide it on the way out, so the pack never sees it.
   - Milestone 4.
4. **The approval reads.** Three calls in `scripts/super-board-approval.py`: a GraphQL snapshot of the pull request with its linked issues, the comments, and the collaborator permission.
   - Linked issues: Gitea has no such field. Proposal: read the closing words in the pull request body, with the parser upstream already uses for pull requests into a non-default branch.
   - Comments: a Gitea user has no account type, and the check needs `User` or `Bot`.
   - Permission: Gitea can answer `owner`, which the check does not accept.
   - Checked live: comments and closing words behave as hoped. The permission read does not: with the robot's token Gitea answers HTTP 403 for any account but the robot's own. Open question 11.
   - Each of these changes what an approval means. Milestone 5. Own pull request, both founders.
5. **The board.** Four GraphQL call sites in `scripts/super-board-card.sh` (`move`, `status`, `item-id`, `ids`, `items`), and 21 `gh project` call sites that must see the same board.
   - `labels` mode: a column is the issue's `status/<Column>` label.
   - Checked live: adding an exclusive status label removes the previous one in the same call. The labels must be created with the exclusive flag.
   - The ids the layer makes up for the board, the field, the options and the items must be stable, because scripts read an id in one call and pass it to the next.
   - `items` must return every card and say how many there are. The read helper checks the count.
   - Milestone 3 for reads, Milestone 4 for moves.

Next hardest: the dependency read in `scripts/super-board-deps.sh`. One GraphQL query returns every open issue with its labels and last eight comments, and the read helper checks the paging. On Gitea that is a list call plus a comments call per issue, rebuilt into the same pages. Milestone 3.

## Open questions

1. **Exclusive labels.** Answered by the live check: adding `status/Ready` through the API removes `status/Backlog` in the same call, when the labels carry the exclusive flag.
2. **Draft pull requests.** Answered by the live check: a `WIP:` or `[WIP]` title prefix. The prefixes are a server setting (`WORK_IN_PROGRESS_PREFIXES`; the test used the defaults), so the layer reads `draft` back. Milestone 4.
3. **Close reason.** Gitea has no "not planned". `scripts/super-board-preflight.sh` counts a closed issue as finished work unless its `stateReason` is `NOT_PLANNED`. Proposal: the layer adds a label on `gh issue close --reason "not planned"` and reports `stateReason` from it. This adds a label to the board's vocabulary, so it needs a founder. Milestone 4.
4. **Review threads.** Answered by the live check: an unresolved thread is a review comment whose `resolver` is null, and that comment's id is the id to resolve. Milestone 4 builds it.
5. **`--search`.** Two forms are in the docs: `head:issue-<N>-*` and `<symptom> in:title,body`. The layer answers those two and refuses any other search. Checked live: Gitea's `q` finds a word in a title or a body. For the head pattern the layer filters the list itself, because Gitea ignores `head`. Milestone 3.
6. **Linked issues for approval.** Answered in part by the live check: the nine closing words match, and the issue's timeline confirms a closing link. The words are a server setting too, and the timeline shows what this server decided. Still for both founders: whether "closing words in the body, confirmed on the timeline" is what "linked" should mean. Milestone 5.
7. **Edited comments.** Answered by the live check: an untouched comment keeps `updated_at` equal to `created_at`, an edit changes it, and a reaction does not.
8. **Robot or person.** "Fork Architecture" proposes a configured list of robot logins. Still open: where the list lives and who may change it. Milestone 5, both founders.
9. **jq.** `jq` 1.7 compiles all 17 filters. Whether it and gh's built-in jq give the same output is still to verify. Milestone 3.
10. **Skill docs.** Most of the 195 doc call sites keep working through the layer. The 11 onboarding commands need Gitea text in Milestone 7. Whether a skill doc gets one neutral text or a text per code host is not decided.
11. **Who may read a permission.** New from the live check. The approval check asks for the approver's permission, and with the robot's token Gitea answers HTTP 403. Two ways out: read `GET /repos/{owner}/{repo}/assignees`, which listed exactly the accounts with write access or more in both test repos and which the robot may read, or give the check a second token that belongs to an admin. The first needs no new credential. Milestone 5, both founders.
12. **Approvals whitelist.** New from the live check. Without a whitelist that names the people who may approve, two robot accounts can approve each other's pull requests. This is a rule for the lab's branch protection (Milestone 8), and the Milestone 5 parity test should prove it.
13. **Bot-type accounts.** New from the live check. Whether the lab's robot should be an account of type "bot". The API does not show the type, so the list of robot logins is needed either way.

## What the scanner does not see

- **Other folders.** The "Build Plan" names four. Outside them, `.github/scripts/publish-release.sh` runs `gh release create` (Milestone 10) and `get.sh` checks that `gh` is installed (Milestone 7).
- **Calls built at run time.** Three lines in the read helper pass on whatever arguments their caller gave. They are listed under `skipped` in the JSON copy.
- **Commands an agent invents.** The layer refuses anything not in this list and prints the supported commands.

## How this file stays true

- `tests/test_forge_inventory.py` runs `python3 fork-tools/forge-inventory.py --check` in the offline suite.
- The check fails when a `gh` call changed and the tables were not regenerated, when a command has no Gitea answer, and when a line looks like a `gh` command but was not parsed.
- After an upstream sync: run `--write`, then answer every command marked **missing**.

<!-- forge-inventory:begin (generated by fork-tools/forge-inventory.py --write; do not edit by hand) -->

## Counts

Upstream `VERSION` 3.3.0. 121 files read in `scripts/`, `hooks/`, `workflows/`, `skills/`. 301 call sites, 81 distinct commands.

| Group | Run by the pack | Prompt text | Skill docs | Total | Distinct commands |
| --- | --: | --: | --: | --: | --: |
| Plain commands | 45 | 11 | 126 | 182 | 32 |
| REST calls (`gh api <path>`) | 10 | 2 | 29 | 41 | 22 |
| GraphQL (`gh api graphql`) | 16 | 0 | 11 | 27 | 17 |
| Project board commands (`gh project`) | 21 | 1 | 29 | 51 | 10 |
| **Total** | 92 | 14 | 195 | 301 | 81 |

Lines that name `gh` and are not call sites: arguments come from the caller (3), comment (43), docstring (12), error message (2), log message (1), not a command (58), wrapper definition (22). Each one is listed in the JSON copy under `skipped`.

## How each command is handled on Gitea

- **shim:** The gh-compatible command answers it from Gitea's REST API in gh's output shape. Reads are built in Milestone 3, writes in Milestone 4, the merge and approval reads in Milestone 5.
- **labels:** The gh-compatible command answers it from the status labels, acting as one board with one Status field. Gitea 1.27.3 has no board API.
- **native:** A Gitea code path written for this one call, because it is GraphQL. The gh-compatible command refuses every other GraphQL query.
- **github-only:** Only has a meaning on GitHub. On a Gitea board the layer gives a fixed harmless answer or refuses, and the caller already copes.
- **onboarding:** A GitHub sign-in or setup step in the docs. Gitea gets its own onboarding text in Milestone 7.
- **docs-only:** A doc names it as a family of commands, a permission pattern or a forbidden example. Nothing to build.

## Plain commands

| Command | Run / text / docs | Writes | Flags seen | `--json` fields | Handling | Gitea answer |
| --- | --- | --- | --- | --- | --- | --- |
| `gh auth` | 0 / 0 / 3 | no |  |  | docs-only | Nothing to build. Names the command family. |
| `gh auth login` | 0 / 0 / 4 | yes | --with-token |  | onboarding | No sign-in on Gitea: the token is read from the environment variable the board config names. |
| `gh auth refresh` | 0 / 0 / 3 | yes | -s |  | onboarding | No token scopes to refresh: a Gitea token gets its scopes when it is made. |
| `gh auth status` | 0 / 1 / 4 | no |  |  | shim | `GET /user` with the token. Lane docs ask agents to confirm it works, so it must answer. **Live:** Answers with the account of the token, for a person and for a bot-type account. |
| `gh auth switch` | 0 / 0 / 3 | yes | -u |  | onboarding | No account switching: the owner and the robot each have their own token. |
| `gh issue` | 0 / 0 / 3 | no |  |  | docs-only | Nothing to build. Names the command family. |
| `gh issue close` | 0 / 0 / 2 | yes | --reason |  | shim | `PATCH /repos/{owner}/{repo}/issues/{index}` with `state: closed`. `--reason` has no Gitea field and is dropped. Open question 3. **Live:** A `state_reason` in the body is accepted and ignored. The answer has no such field. |
| `gh issue comment` | 5 / 0 / 9 | yes | --body -R |  | shim | `POST /repos/{owner}/{repo}/issues/{index}/comments`. |
| `gh issue create` | 2 / 0 / 3 | yes | --body-file --label --title -R |  | shim | `POST /repos/{owner}/{repo}/issues`. Label names are turned into ids first (`GET /repos/{owner}/{repo}/labels`). Prints the issue URL as gh does. **Live:** A label name in the body is refused (HTTP 422), so the lookup is needed. |
| `gh issue delete` | 0 / 0 / 1 | yes |  |  | docs-only | Nothing to build. Listed in `status.md` as a command the status verb must never run. |
| `gh issue edit` | 9 / 1 / 19 | yes | --add-assignee --add-label --remove-assignee --remove-label --repo -R |  | shim | Assignees: `POST` and `DELETE /repos/{owner}/{repo}/issues/{index}/assignees`. Labels: `POST /repos/{owner}/{repo}/issues/{index}/labels` by name, `DELETE /repos/{owner}/{repo}/issues/{index}/labels/{id}` by id after a lookup. The claim lock is `--add-assignee` followed by a read-back. **Live:** Two accounts that add themselves both end up assigned, so the read-back decides, as on GitHub. A label name is accepted when adding. When removing it answers HTTP 404: the id is needed. |
| `gh issue list` | 1 / 0 / 6 | no | --assignee --json --limit --repo --state -l | body labels number stateReason title url | shim | `GET /repos/{owner}/{repo}/issues?type=issues` with `state`, `labels`, `assigned_by`, paged with `page` and `limit`. `stateReason` has no Gitea field: returned as null. Open question 3. **Live:** Without `type=issues` the list includes pull requests. `labels`, `assigned_by`, `state`, `limit` and `page` work. `X-Total-Count` gives the total. |
| `gh issue view` | 8 / 3 / 8 | no | --jq --json --repo -R -q | assignees body comments labels number state title url | shim | `GET /repos/{owner}/{repo}/issues/{index}`, plus `GET /repos/{owner}/{repo}/issues/{index}/comments` when `comments` is asked for. State is upper-cased to `OPEN` or `CLOSED` as gh prints it. **Live:** An issue has no `state_reason`. Its `comments` field is a count, so the bodies need the second call. |
| `gh label create` | 4 / 0 / 4 | yes | --color --description --force --repo -R |  | shim | A lookup by name first. Then `POST /repos/{owner}/{repo}/labels` when the label is new, or `PATCH /repos/{owner}/{repo}/labels/{id}` when it exists and `--force` is given. **Live:** Gitea accepts a second label with the same name (HTTP 201), so the lookup is needed every time. The colour is accepted with or without `#`. |
| `gh label delete` | 0 / 0 / 1 | yes |  |  | docs-only | Nothing to build. Listed in `status.md` as a command the status verb must never run. |
| `gh label edit` | 0 / 0 / 1 | yes |  |  | docs-only | Nothing to build. Listed in `status.md` as a command the status verb must never run. |
| `gh label list` | 0 / 0 / 1 | no |  |  | shim | `GET /repos/{owner}/{repo}/labels`. **Live:** Each label carries its `exclusive` flag. |
| `gh pr` | 0 / 0 / 3 | no |  |  | docs-only | Nothing to build. Names the command family. |
| `gh pr checks` | 0 / 0 / 1 | no |  |  | shim | `GET /repos/{owner}/{repo}/commits/{ref}/status` for the head commit. Only in the permission list in `run-workflow.md`. Gitea Actions results: to verify. **Live:** With no checks the combined state is `pending`. One `success` status makes it `success`. |
| `gh pr comment` | 1 / 0 / 2 | yes | --body |  | shim | `POST /repos/{owner}/{repo}/issues/{index}/comments`. A pull request is an issue on Gitea too. **Live:** A comment posted through the issue path lands on the pull request (HTTP 201). |
| `gh pr create` | 0 / 0 / 6 | yes | --base --body-file --draft --head --label --title |  | shim | `POST /repos/{owner}/{repo}/pulls`. Label names are turned into ids first. `--draft` becomes a `WIP: ` title prefix. The layer must hide the prefix again when it reports the title. The prefixes are a server setting, so the layer reads `draft` back. **Live:** `draft` in the body is ignored. A title that starts with `WIP:` or `[WIP]`, in any letter case, reads back as `draft: true`. `Draft:` does not. A label name is refused (HTTP 422). |
| `gh pr diff` | 1 / 1 / 1 | no | --repo |  | shim | `GET /repos/{owner}/{repo}/pulls/{index}.diff`. The read helper checks this diff against the counts from `pr view`. Hardest command 2. **Live:** The read helper's own check accepted Gitea's diff against Gitea's counts for an edit, a rename, a rename with edits, a deletion, binary files, a mode change, an empty file, 65 and 122 files, a 3,000-line file and a 12,000-character line. |
| `gh pr edit` | 0 / 0 / 2 | yes |  |  | shim | `PATCH /repos/{owner}/{repo}/pulls/{index}` for title, body and labels. Only in the permission list and a forbidden list. The pack edits bodies through `super-board-pr-body.sh`. **Live:** Title and body changes work. The answer is HTTP 201. |
| `gh pr list` | 5 / 0 / 4 | no | --jq --json --limit --repo --search --state | baseRefName body files headRefName headRefOid number title url | shim | `GET /repos/{owner}/{repo}/pulls?state=`. `merged` is `closed` filtered on `merged`. `files` costs one `GET /repos/{owner}/{repo}/pulls/{index}/files` per pull request. `--search` uses GitHub search words. Only the two forms in the docs are answered, by filtering. Open question 5. **Live:** `state=closed` returns merged and unmerged pull requests, each with `merged`. `GET /repos/{owner}/{repo}/issues?type=pulls&q=<word>` finds a word in the title or the body. |
| `gh pr merge` | 1 / 2 / 8 | yes | --auto --body-file --delete-branch --match-head-commit --repo --squash --subject |  | shim | `POST /repos/{owner}/{repo}/pulls/{index}/merge` with `do: squash`, `head_commit_id`, `delete_branch_after_merge`, `merge_title_field`, `merge_message_field`. Safety gate, Milestone 5. `--auto` is refused. Hardest command 1. **Live:** A wrong `head_commit_id` answers HTTP 409 `head out of date` and merges nothing. A refusal answers HTTP 405 with its reason: not enough approvals, work in progress, user not allowed, already merged. `Please try again later` is also HTTP 405 and means Gitea is still checking the pull request. After a merge the pull request reads back `merged: true` with a 40-character `merge_commit_sha`, the subject on `main` is the one passed in, and the head branch is gone. |
| `gh pr ready` | 0 / 0 / 5 | yes |  |  | shim | `PATCH /repos/{owner}/{repo}/pulls/{index}` with the title minus its `WIP: ` prefix. The draft state lives in the title. **Live:** Removing the prefix flips `draft` to false. Sending `draft` in the body does nothing. |
| `gh pr view` | 4 / 3 / 12 | no | --jq --json --repo -q | additions baseRefName body changedFiles comments deletions files headRefName headRefOid labels mergeCommit state | shim | `GET /repos/{owner}/{repo}/pulls/{index}`, plus `/files` and the issue comments when asked for. Field names differ: `headRefOid` is `head.sha`, `mergeCommit.oid` is `merge_commit_sha`, `changedFiles` is `changed_files`, `files[].path` is `filename`. State is `MERGED` when `merged` is true. **Live:** The counts are there as soon as the pull request exists. `merge_commit_sha` is null until the merge. The file list comes 30 to a page, 50 at most. |
| `gh release create` | 0 / 0 / 1 | yes |  |  | docs-only | Nothing to build. Listed in `status.md` as a command the status verb must never run. |
| `gh repo create` | 0 / 0 / 1 | yes |  |  | onboarding | The repo is made in Gitea before onboarding starts. |
| `gh repo delete` | 0 / 0 / 1 | yes |  |  | docs-only | Nothing to build. Listed in `status.md` as a command the status verb must never run. |
| `gh repo edit` | 0 / 0 / 1 | yes |  |  | docs-only | Nothing to build. Listed in `status.md` as a command the status verb must never run. |
| `gh repo view` | 4 / 0 / 3 | no | --jq --json -q | defaultBranchRef nameWithOwner owner | shim | `GET /repos/{owner}/{repo}`. `nameWithOwner` is `full_name`, `defaultBranchRef.name` is `default_branch`. The repo comes from the board config, else from the git remote. **Live:** `full_name`, `default_branch`, `owner.login` and `permissions.push` are all there. |

## REST calls (`gh api <path>`)

| Command | Run / text / docs | Writes | Flags seen | `--json` fields | Handling | Gitea answer |
| --- | --- | --- | --- | --- | --- | --- |
| `gh api` | 0 / 0 / 4 | no | --input |  | docs-only | Nothing to build. Names `gh api` without a path, or as a permission pattern. |
| `gh api -X DELETE repos/{owner}/{repo}/issues/{n}/assignees` | 0 / 0 / 1 | yes | -X -f |  | shim | Same path on Gitea. Body `{"assignees": [...]}`. **Live:** Answers HTTP 200 with the assignees that remain. |
| `gh api -X DELETE repos/{owner}/{repo}/issues/{n}/labels/{n}` | 0 / 0 / 1 | yes | -X |  | shim | `DELETE /repos/{owner}/{repo}/issues/{index}/labels/{id}`. Gitea takes the label id here, the docs pass the name: looked up first. **Live:** A name answers HTTP 404. The id answers HTTP 204. |
| `gh api rate_limit` | 5 / 0 / 4 | no | --jq |  | github-only | No such endpoint. The layer answers in the shape `--kind quota` checks. "Fork Architecture" asks for a polite fixed pause on Gitea. Where that pause lives is decided in Milestone 3. **Live:** `GET /rate_limit` answers HTTP 404. |
| `gh api repos/{owner}/{repo}` | 0 / 0 / 1 | no | --jq |  | shim | Same path on Gitea. `permissions.push` has the same name. **Live:** `permissions.push` is true for a write collaborator. |
| `gh api repos/{owner}/{repo}/collaborators/{n}/permission` | 1 / 0 / 0 | no |  |  | shim | Same path on Gitea, but only the owner, a repo admin or a site admin may ask about another account. Safety gate, Milestone 5. The robot must not be a repo admin, so its token cannot ask about the person who approved. Open question 11. Gitea can also answer `owner`, which the approval check does not accept: mapped to `admin`. **Live:** Answers seen: `owner`, `admin`, `write`, `read`, `none`. A write collaborator who asks about another account gets HTTP 403. In both test repos `GET /repos/{owner}/{repo}/assignees` listed exactly the accounts with write access or more, and a write collaborator may read it. |
| `gh api repos/{owner}/{repo}/commits/{n}/check-runs` | 0 / 0 / 1 | no |  |  | shim | `GET /repos/{owner}/{repo}/commits/{ref}/status`, reshaped as check runs. Gitea Actions results: to verify. **Live:** The GitHub path answers HTTP 404. `GET /repos/{owner}/{repo}/commits/{sha}/status` works. |
| `gh api repos/{owner}/{repo}/issues/{n}` | 0 / 0 / 2 | no | --jq |  | shim | Same path on Gitea. `body` has the same name. **Live:** Answers for an issue number and for a pull request number. A pull request's answer carries a `pull_request` object with `merged` and `draft`. `comments` is a count. There is no `state_reason`. |
| `gh api repos/{owner}/{repo}/issues/{n}/comments` | 1 / 2 / 1 | no | --paginate --slurp |  | shim | Same path on Gitea. It returns every comment in one answer, so `--paginate --slurp` wraps it as one page. Safety gate, Milestone 5. A comment's `user` has no `type` on Gitea: the layer adds `User` or `Bot` from the configured robot logins. Hardest command 4. **Live:** All 60 comments of a test issue came back in one answer. `limit` and `page` were ignored. `created_at` equals `updated_at` until the body is edited. A reaction does not change `updated_at`. `user` has no `type`, also for a bot-type account. |
| `gh api repos/{owner}/{repo}/labels` | 1 / 0 / 0 | no | --paginate --slurp |  | shim | Same path on Gitea. The only caller is `board-migrate`. **Live:** All 10 labels of the test repo came back in one answer. `limit=3` returned 3, with `X-Total-Count: 10` and no `Link` header. |
| `gh api repos/{owner}/{repo}/pulls/{n}` | 1 / 0 / 1 | no | --jq |  | shim | Same path on Gitea. `head.sha` and `body` have the same names. **Live:** `head.sha`, `head.ref`, `base.ref`, `body` and `draft` are there. |
| `gh api repos/{owner}/{repo}/pulls/{n}/files` | 0 / 0 / 1 | no |  |  | shim | Same path on Gitea. `filename` has the same name. **Live:** 30 files to a page, 50 at most even when more are asked for. `X-Total-Count` gives the total. A 122-file pull request listed all 122. |
| `gh api repos/{owner}/{repo}/pulls?head&state` | 0 / 0 / 1 | no |  |  | shim | `GET /repos/{owner}/{repo}/pulls/{base}/{head}`, or the list filtered on the head branch. Gitea's list has no `head` filter. **Live:** Gitea ignores `head` and answers with every pull request, so the call must not be passed through. `GET /repos/{owner}/{repo}/pulls/main/<branch>` found the right one. |
| `gh api user/repository_invitations` | 0 / 0 / 1 | no |  |  | onboarding | No invitations on Gitea: a collaborator is added directly. **Live:** Answers HTTP 404. |
| `gh api users/{n}` | 0 / 0 / 1 | no | --jq |  | onboarding | Used to find a GitHub node id for the Projects board. Not needed. |
| `gh api -X PATCH repos/{owner}/{repo}/issues/comments/{n}` | 0 / 0 / 3 | yes | -F -X |  | shim | Same path on Gitea. **Live:** Works. `updated_at` moves. |
| `gh api -X PATCH repos/{owner}/{repo}/issues/{n}` | 0 / 0 / 1 | yes | -X -f |  | shim | Same path on Gitea for `state`. `state_reason` has no Gitea field and is dropped. Open question 3. **Live:** Answers HTTP 201. `state_reason` is ignored. |
| `gh api -X PATCH repos/{owner}/{repo}/pulls/{n}` | 1 / 0 / 0 | yes | --input -X |  | shim | Same path on Gitea. The JSON body on standard input is passed through. **Live:** Answers HTTP 201. |
| `gh api -X PATCH user/repository_invitations/{n}` | 0 / 0 / 1 | yes | -X |  | onboarding | No invitations on Gitea: a collaborator is added directly. |
| `gh api -X POST repos/{owner}/{repo}/issues/{n}/comments` | 0 / 0 / 2 | yes | -F -f |  | shim | Same path on Gitea. **Live:** Answers HTTP 201. |
| `gh api -X POST repos/{owner}/{repo}/issues/{n}/labels` | 0 / 0 / 1 | yes | -f |  | shim | Same path on Gitea. Label names are accepted. **Live:** Names are accepted. Adding an exclusive label removes the other label in its scope. |
| `gh api -X PUT repos/{owner}/{repo}/collaborators/{n}` | 0 / 0 / 1 | yes | -X -f |  | onboarding | Same path on Gitea. `permission=push` must become `write`. **Live:** `push` is refused (HTTP 500, `Invalid access mode`). `write` answers HTTP 204. |

## GraphQL (`gh api graphql`)

| Command | Run / text / docs | Writes | Flags seen | `--json` fields | Handling | Gitea answer |
| --- | --- | --- | --- | --- | --- | --- |
| `gh api graphql (query not shown)` | 0 / 0 / 7 | no |  |  | docs-only | The layer refuses GraphQL and names `super-board-card.sh` and the REST forms instead. The docs name `gh api graphql` without a query: budget notes and forbidden lists. **Live:** Gitea has no GraphQL endpoint: `/api/graphql` answers HTTP 405 and `/api/v1/graphql` HTTP 404. |
| `gh api graphql (resolveReviewThread)` | 0 / 0 / 1 | no |  |  | native | `POST /repos/{owner}/{repo}/pulls/comments/{id}/resolve`. Same call as the mutation below, named without its query. |
| `gh api graphql mutation resolveReviewThread{thread}` | 0 / 0 / 1 | yes | -f |  | native | `POST /repos/{owner}/{repo}/pulls/comments/{id}/resolve`. The layer accepts this one mutation by name. An instruction to the build and QA lanes. The id to pass is the review comment's id. **Live:** Resolving answers HTTP 204 and sets the comment's `resolver`. An unresolved thread is a review comment whose `resolver` is null. There is no single list: read `pulls/{index}/reviews`, then each review's `comments`. |
| `gh api graphql mutation updateProjectV2Collaborators{clientMutationId}` | 0 / 0 / 1 | yes | -f |  | onboarding | Adds the robot to the GitHub Projects board. Not needed: there is no board object. |
| `gh api graphql mutation updateProjectV2Field{projectV2Field}` | 1 / 0 / 0 | yes | --input |  | github-only | `board-migrate` sets the columns of a GitHub Projects board. On Gitea that verb creates the status labels instead (Milestone 7) and never reaches this call. |
| `gh api graphql mutation updateProjectV2ItemFieldValue{projectV2Item}` | 1 / 0 / 0 | yes | -f |  | native | `super-board-card.sh move`: set the exclusive `status/<Column>` label on the issue. The status labels must be created with the exclusive flag. **Live:** Adding an exclusive `status/*` label, by name or by id, removes the previous one in the same call. Without the exclusive flag both labels stay. |
| `gh api graphql query node{on Issue{labels}}` | 1 / 0 / 0 | no | --input |  | github-only | Part of `board-migrate`. Not reached on Gitea. |
| `gh api graphql query node{on ProjectV2Item{id updatedAt type fieldValueByName}}` | 2 / 0 / 0 | no | --input |  | github-only | Part of `board-migrate`. Not reached on Gitea. |
| `gh api graphql query node{on ProjectV2SingleSelectField{options}}` | 1 / 0 / 0 | no | --input |  | github-only | Part of `board-migrate`. Not reached on Gitea. |
| `gh api graphql query node{on ProjectV2{items}}` | 1 / 0 / 0 | no | --input |  | github-only | Part of `board-migrate`. Not reached on Gitea. |
| `gh api graphql query rateLimit{limit remaining used resetAt}` | 1 / 0 / 0 | no | -f |  | github-only | Refused. `super-board-gh-guard.sh` already keeps the REST reading when this call fails. |
| `gh api graphql query repositoryOwner{on ProjectV2Owner{projectV2}}` | 3 / 0 / 0 | no | --paginate --slurp -F -f |  | native | `super-board-card.sh ids` and `items`, and the status snapshot: `GET /repos/{owner}/{repo}/issues?type=issues&state=all`, paged, read by status label. Three call sites: two in `super-board-card.sh`, one in `super-board-status.py`. **Live:** `GET /repos/{owner}/{repo}/projects` answers HTTP 404: there is no board API. The issue list pages with `limit` and `page`. |
| `gh api graphql query repository{defaultBranchRef pullRequest}` | 1 / 0 / 0 | no | --paginate --slurp -F -f |  | native | `GET /repos/{owner}/{repo}/pulls/{index}` and `GET /repos/{owner}/{repo}` in the approval check. Linked issues: the closing words in the pull request body name the candidates, and each one is confirmed on that issue's timeline. Safety gate, Milestone 5. Hardest command 4. **Live:** All nine closing words (`close`, `closes`, `closed`, `fix`, `fixes`, `fixed`, `resolve`, `resolves`, `resolved`) put a `pull_ref` entry with `ref_action: closes` on the issue's timeline as soon as the pull request exists. `refs` and `see` give `ref_action: none`. The merge then closes the issue. |
| `gh api graphql query repository{issueOrPullRequest}` | 1 / 0 / 0 | no | -F -f |  | native | `super-board-card.sh status` and `item-id`: `GET /repos/{owner}/{repo}/issues/{index}`, read by status label. **Live:** The issue path also answers for a pull request number, with a `pull_request` object. |
| `gh api graphql query repository{issues}` | 2 / 0 / 0 | no | --paginate --slurp -F -f |  | native | `GET /repos/{owner}/{repo}/issues?type=issues`, paged, plus the comments each issue needs, rebuilt into the page shape the read helper checks. Dependency graph and issue history. Next hardest after the five. **Live:** A repo-wide comment list exists too (`GET /repos/{owner}/{repo}/issues/comments`), 30 to a page with `X-Total-Count`. |
| `gh api graphql query search{pageInfo nodes}` | 1 / 0 / 0 | no | -F -f |  | native | `GET /repos/{owner}/{repo}/pulls?state=closed` with reviews and comments. The `prs` source of super-collect. Not on the path of a board run and in no milestone yet: until it is built the source reports itself unavailable on Gitea. |
| `gh api graphql query viewer{login}` | 0 / 0 / 1 | no | -f |  | onboarding | `GET /user`. A connection check in `onboard.md`. |

## Project board commands (`gh project`)

| Command | Run / text / docs | Writes | Flags seen | `--json` fields | Handling | Gitea answer |
| --- | --- | --- | --- | --- | --- | --- |
| `gh project` | 0 / 1 / 3 | no |  |  | docs-only | Nothing to build. Names the command family. |
| `gh project create` | 0 / 0 / 2 | yes | --owner --title |  | onboarding | No board to create. Onboarding creates the seven status labels instead (Milestone 7). |
| `gh project field-list` | 5 / 0 / 2 | no | --format --owner |  | labels | A Status field whose options are the seven status labels, in the shape `--kind fields` checks. |
| `gh project item-add` | 3 / 0 / 0 | yes | --format --jq --owner --url |  | labels | Gives the issue `status/Backlog` when it has no status label, and prints an item id. |
| `gh project item-create` | 0 / 0 / 1 | yes |  |  | docs-only | Nothing to build. Listed in `status.md` as a command the status verb must never run. |
| `gh project item-delete` | 0 / 0 / 1 | yes |  |  | docs-only | Nothing to build. Listed in `status.md` as a command the status verb must never run. |
| `gh project item-edit` | 5 / 0 / 3 | yes | --field-id --id --project-id --single-select-option-id |  | labels | Sets the status label that the option id names. Item, field and option ids are made up by the layer and must stay stable between calls. |
| `gh project item-list` | 1 / 0 / 11 | no | --format --limit --owner |  | labels | Issues with their status label, in the shape `--kind items` checks. The docs tell agents to prefer `super-board-card.sh items`. |
| `gh project list` | 2 / 0 / 2 | no | --format --limit --owner |  | labels | One board per repo, in the shape `--kind projects` checks. |
| `gh project view` | 5 / 0 / 4 | no | --format --jq --owner |  | labels | The one board and its made-up id, in the shape `--kind project` checks. |

## Call sites: run by the pack

| Where | Through | Command |
| --- | --- | --- |
| `hooks/cleanup-wt.py:184` | gh() | `gh pr list --state open --limit 200 --json number,headRefName,baseRefName` |
| `hooks/cleanup-wt.py:187` | gh() | `gh pr list --state merged --limit 300 --json headRefName,headRefOid` |
| `scripts/super-board-approval.py:153` | read(), read helper | `gh api repos/{self.repo}/collaborators/{login}/permission` |
| `scripts/super-board-approval.py:158` | read(), read helper | `gh api --paginate --slurp repos/{self.repo}/issues/{number}/comments?per_page=100` |
| `scripts/super-board-approval.py:179` | read(), read helper | `gh api graphql --paginate --slurp -f query=query($owner:String!,$repo:String!,$pr:Int!,$endCursor:String){ repository(owner:$owner,name:$repo){defaul…` |
| `scripts/super-board-card.sh:113` | gh_read(), read helper, --kind json | `gh api graphql -f query='query($owner:String!,$number:Int!){ repositoryOwner(login:$owner){ ... on ProjectV2Owner { projectV2(number:$number){ id fie…` |
| `scripts/super-board-card.sh:129` | gh_read(), read helper, --kind json | `gh api graphql -f query='query($owner:String!,$name:String!,$issue:Int!){ repository(owner:$owner,name:$name){ issueOrPullRequest(number:$issue){ ...…` |
| `scripts/super-board-card.sh:154` | gh | `gh api graphql -f query='mutation($p:ID!,$i:ID!,$f:ID!,$o:String!){ updateProjectV2ItemFieldValue(input:{projectId:$p,itemId:$i,fieldId:$f,value:{sin…` |
| `scripts/super-board-card.sh:178` | gh_read(), read helper, --kind json | `gh api graphql --paginate --slurp -f query='query($owner:String!,$number:Int!,$endCursor:String){ repositoryOwner(login:$owner){ ... on ProjectV2Owne…` |
| `scripts/super-board-deps.sh:84` | read helper, --kind issues | `gh api graphql --paginate --slurp -f query=' query($owner:String!,$repo:String!,$endCursor:String){ repository(owner:$owner,name:$repo){ issues(state…` |
| `scripts/super-board-gh-guard.sh:40` | gh | `gh api graphql -f query='query{rateLimit{limit remaining used resetAt}}'` |
| `scripts/super-board-gh-guard.sh:53` | sb_gh_required_read(), read helper, --kind quota | `gh api rate_limit` |
| `scripts/super-board-gh-guard.sh:78` | gh | `gh api rate_limit` |
| `scripts/super-board-github-read.py:399` | read() | `gh api rate_limit` |
| `scripts/super-board-github-read.py:409` | read() | `gh api graphql --paginate --slurp -f query=query($owner:String!,$repo:String!,$endCursor:String){repository(owner:$owner,name:$repo){issues(first:100…` |
| `scripts/super-board-merge-gate.sh:209` | read helper, --kind head | `gh pr view "$PR" ${REPO:+--repo "$REPO"} --json headRefName,headRefOid -q '.headRefName + " " + .headRefOid'` |
| `scripts/super-board-merge-gate.sh:214` | read helper, --kind merge-state | `gh pr view "$PR" ${REPO:+--repo "$REPO"} --json state,mergeCommit,headRefOid` |
| `scripts/super-board-merge-gate.sh:239` | read helper, --kind metadata | `gh pr view "$PR" ${REPO:+--repo "$REPO"} --json labels,files,additions,deletions,changedFiles,body` |
| `scripts/super-board-merge-gate.sh:240` | read helper, --kind diff | `gh pr diff "$PR" ${REPO:+--repo "$REPO"}` |
| `scripts/super-board-merge-gate.sh:329` | read helper, --kind metadata | `gh pr view "$PR" ${REPO:+--repo "$REPO"} --json labels,files,additions,deletions,changedFiles,body` |
| `scripts/super-board-merge-gate.sh:349` | gh | `gh pr merge "$PR" ${REPO:+--repo "$REPO"} --squash --delete-branch ${SUBJECT:+--subject "$SUBJECT"} ${MSG_FILE:+--body-file "$MSG_FILE"} --match-head…` |
| `scripts/super-board-pr-body.sh:82` | read helper, --kind body | `gh api "repos/{owner}/{repo}/pulls/$PR" --jq '{headRefOid: .head.sha, body: (.body // "")}'` |
| `scripts/super-board-pr-body.sh:163` | gh | `gh api -X PATCH "repos/{owner}/{repo}/pulls/$PR" --input -` |
| `scripts/super-board-preflight.sh:72` | read helper, --kind prs-merged | `gh pr list --repo "$REPO" --state merged --limit 100 --json number,title,body,url` |
| `scripts/super-board-preflight.sh:73` | read helper, --kind prs-open | `gh pr list --repo "$REPO" --state open --limit 100 --json number,title,body,url,headRefName,files` |
| `scripts/super-board-preflight.sh:74` | read helper, --kind issues-closed | `gh issue list --repo "$REPO" --state closed --limit 100 --json number,title,body,stateReason` |
| `scripts/super-board-preflight.sh:80` | read helper, --kind issue | `gh issue view "$n" --repo "$REPO" --json number,title,body` |
| `scripts/super-board-run.sh:143` | read helper, --kind fields | `gh project field-list "$PROJECT_NUMBER" --owner "$PROJECT_OWNER" --format json` |
| `scripts/super-board-run.sh:168` | gh_write_once() | `gh project item-edit --id "$item_id" --project-id "$project_id" --field-id "$STATUS_FIELD_ID" --single-select-option-id "$opt_id"` |
| `scripts/super-board-run.sh:176` | read helper, --kind project | `gh project view "$PROJECT_NUMBER" --owner "$PROJECT_OWNER" --format json` |
| `scripts/super-board-run.sh:186` | read helper, --kind state | `gh issue view "$1" --json state -q '.state'` |
| `scripts/super-board-run.sh:223` | gh_write_once() | `gh issue edit "$issue" --remove-assignee "$BOT_LOGIN"` |
| `scripts/super-board-run.sh:276` | read helper, --kind quota | `gh api rate_limit` |
| `scripts/super-board-run.sh:300` | gh_write_once() | `gh issue edit "$issue" --add-assignee "$BOT_LOGIN"` |
| `scripts/super-board-run.sh:403` | gh_write_once() | `gh issue edit "$issue" --remove-assignee "$BOT_LOGIN"` |
| `scripts/super-board-run.sh:482` | gh_write_once() | `gh issue edit "$issue" --remove-assignee "$BOT_LOGIN"` |
| `scripts/super-board-run.sh:552` | gh_write_once() | `gh issue edit "$issue" --remove-assignee "$BOT_LOGIN"` |
| `scripts/super-board-run.sh:555` | gh_write_once() | `gh issue comment "$issue" --body "[orchestrator] [report] ↩️ back to Ready · stranded in Building Did: found no live worker; the last run stopped mid…` |
| `scripts/super-board-setup.py:573` | gh_json() | `gh project field-list <number> --owner <owner> --format json` |
| `scripts/super-board-setup.py:578` | gh_json() | `gh project list --owner <owner> --format json --limit 50` |
| `scripts/super-board-setup.py:653` | node_query() | `gh api graphql --input - <<< '{"query": "query($id:ID!,$after:String){node(id:$id){... on Issue{ labels(first:100,after:$after){totalCount pageInfo{h…` |
| `scripts/super-board-setup.py:682` | node_query() | `gh api graphql --input - <<< '{"query": "query($id:ID!,$after:String){node(id:$id){... on ProjectV2{ items(first:100,after:$after){totalCount pageInf…` |
| `scripts/super-board-setup.py:709` | node_query() | `gh api graphql --input - <<< '{"query": "query($id:ID!){node(id:$id){... on ProjectV2SingleSelectField{options{id name color description}}}}", ...}'` |
| `scripts/super-board-setup.py:786` | gh_json() | `gh project view <number> --owner <owner> --format json` |
| `scripts/super-board-setup.py:877` | gh_json() | `gh api repos/{repo}/labels?per_page=100 --paginate --slurp` |
| `scripts/super-board-setup.py:892` | subprocess | `gh label create <name> --repo <repo> --color <color> --description <desc>` |
| `scripts/super-board-setup.py:909` | subprocess | `gh issue edit <issue['number']> --repo <issue['repo']> --add-label <','.join(sorted(added))> --remove-label <','.join(sorted(removed))>` |
| `scripts/super-board-setup.py:941` | gql() | `gh api graphql --input - <<< '{"query": "mutation($id:ID!,$opts:[ProjectV2SingleSelectFieldOptionInput!]!){updateProjectV2Field(input:{fieldId:$id,si…` |
| `scripts/super-board-setup.py:960` | node_query() | `gh api graphql --input - <<< '{"query": "query($id:ID!){node(id:$id){... on ProjectV2Item{ id updatedAt type status:fieldValueByName(name:"Status"){ …` |
| `scripts/super-board-setup.py:970` | subprocess | `gh project item-edit --id <key> --project-id <pid> --field-id <fid> --single-select-option-id <ids[want.lower()]>` |
| `scripts/super-board-setup.py:972` | node_query() | `gh api graphql --input - <<< '{"query": "query($id:ID!){node(id:$id){... on ProjectV2Item{ id updatedAt type status:fieldValueByName(name:"Status"){ …` |
| `scripts/super-board-skills-ready.py:435` | read_issue(), read helper, --kind issue | `gh issue view <number> --json number,title,body` |
| `scripts/super-board-skills-ready.py:440` | read_issue(), read helper, --kind json | `gh issue view <number> --json labels` |
| `scripts/super-board-status.py:529` | gh() | `gh api graphql -f query= query($owner:String!, $number:Int!, $after:String) { repositoryOwner(login:$owner) { ... on ProjectV2Owner { projectV2(numbe…` |
| `scripts/super-board-status.py:574` | gh() | `gh issue view <n> --json comments` |
| `scripts/super-board-stop.sh:85` | gh | `gh pr list --state open --json number,headRefName --jq ".[] \| select(.headRefName \| startswith(\"issue-${issue}-\")) \| .number"` |
| `scripts/super-board-stop.sh:109` | gh | `gh issue comment "$issue" --body "$body"` |
| `scripts/super-board-stop.sh:114` | gh | `gh pr comment "$pr" --body "$body"` |
| `scripts/super-board-stop.sh:123` | gh | `gh issue edit "$issue" --remove-assignee "$BOT_LOGIN"` |
| `scripts/super-board-stop.sh:125` | gh | `gh issue edit "$issue" --remove-label "$label"` |
| `scripts/super-board-throttle.sh:44` | gh | `gh api rate_limit` |
| `scripts/super-qa-file-bug.sh:153` | read helper, --kind scalar | `gh repo view --json owner -q .owner.login` |
| `scripts/super-qa-file-bug.sh:158` | read helper, --kind projects | `gh project list --owner "$OWNER" --format json` |
| `scripts/super-qa-file-bug.sh:168` | read helper, --kind scalar | `gh repo view --json nameWithOwner --jq .nameWithOwner` |
| `scripts/super-qa-file-bug.sh:177` | gh | `gh issue comment "$EXISTING" "${REPO_FLAG[@]}" --body "Seen again${ITER:+ on iteration ${ITER}}. ${BODY_RAW}"` |
| `scripts/super-qa-file-bug.sh:244` | gh | `gh label create "$l" "${REPO_FLAG[@]}" --color D93F0B --force` |
| `scripts/super-qa-file-bug.sh:250` | gh | `gh issue create "${REPO_FLAG[@]}" --title "$FULL_TITLE" --body-file "$BODY_TMP" "${LABEL_ARGS[@]}"` |
| `scripts/super-qa-file-bug.sh:260` | gh | `gh project item-add "$NUMBER" --owner "$OWNER" --url "$ISSUE_URL" --format json --jq '.id'` |
| `scripts/super-qa-file-bug.sh:261` | read helper, --kind scalar | `gh project view "$NUMBER" --owner "$OWNER" --format json --jq '.id'` |
| `scripts/super-qa-file-bug.sh:262` | read helper, --kind fields | `gh project field-list "$NUMBER" --owner "$OWNER" --format json` |
| `scripts/super-qa-file-bug.sh:283` | gh | `gh project item-edit --id "$item_id" --project-id "$project_id" --field-id "$field_id" --single-select-option-id "$option_id"` |
| `scripts/super-review-file-refactor.sh:86` | read helper, --kind scalar | `gh repo view --json nameWithOwner --jq .nameWithOwner` |
| `scripts/super-review-file-refactor.sh:95` | gh | `gh issue comment "$EXISTING" "${REPO_FLAG[@]}" --body "Seen again during review${PR:+ of #${PR}}. $(cat "$BODY_FILE")"` |
| `scripts/super-review-file-refactor.sh:177` | gh | `gh label create "$l" "${REPO_FLAG[@]}" --color BFD4F2 --force` |
| `scripts/super-review-file-refactor.sh:191` | gh | `gh issue create "${REPO_FLAG[@]}" --title "♻️ [refactor] ${SCOPE:-code}: ${TITLE}" --body-file "$BODY_TMP" "${LABEL_ARGS[@]}"` |
| `scripts/super-review-file-refactor.sh:214` | gh | `gh project item-add "$NUMBER" --owner "$OWNER" --url "$ISSUE_URL" --format json --jq '.id'` |
| `scripts/super-review-file-refactor.sh:215` | read helper, --kind scalar | `gh project view "$NUMBER" --owner "$OWNER" --format json --jq '.id'` |
| `scripts/super-review-file-refactor.sh:216` | read helper, --kind fields | `gh project field-list "$NUMBER" --owner "$OWNER" --format json` |
| `scripts/super-review-file-refactor.sh:244` | gh | `gh project item-edit --id "$item_id" --project-id "$project_id" --field-id "$field_id" --single-select-option-id "$option_id"` |
| `skills/super-build/scripts/super-build-dispatch.sh:100` | read helper, --kind issue | `gh issue view "$N" --json number,title,body` |
| `skills/super-build/scripts/super-build-dispatch.sh:105` | read helper, --kind json | `gh issue view "$N" --json labels` |
| `skills/super-collect/scripts/collect_prs.py:90` | gh_graphql() | `gh api graphql -f query= query($q: String!, $cursor: String) { search(query: $q, type: ISSUE, first: 25, after: $cursor) { pageInfo { hasNextPage end…` |
| `skills/super-collect/scripts/super-collect-file.sh:103` | read helper, --kind scalar | `gh repo view --json nameWithOwner --jq .nameWithOwner` |
| `skills/super-collect/scripts/super-collect-file.sh:144` | read helper, --kind fields | `gh project field-list "$NUMBER" --owner "$OWNER" --format json` |
| `skills/super-collect/scripts/super-collect-file.sh:155` | gh | `gh project item-add "$NUMBER" --owner "$OWNER" --url "$1" --format json --jq '.id'` |
| `skills/super-collect/scripts/super-collect-file.sh:157` | gh | `gh project view "$NUMBER" --owner "$OWNER" --format json --jq '.id'` |
| `skills/super-collect/scripts/super-collect-file.sh:161` | gh | `gh project item-edit --id "$item_id" --project-id "$project_id" --field-id "$field_id" --single-select-option-id "$option_id"` |
| `skills/super-collect/scripts/super-collect-file.sh:169` | gh | `gh label create "$l" ${REPO_FLAG[@]+"${REPO_FLAG[@]}"} --color 5319E7 --force` |
| `skills/super-collect/scripts/super-collect-file.sh:173` | gh | `gh issue edit "$n" ${REPO_FLAG[@]+"${REPO_FLAG[@]}"} --add-label "$l"` |
| `skills/super-collect/scripts/super-collect-file.sh:181` | read helper, --kind scalar | `gh issue view "$ADOPT" ${REPO_FLAG[@]+"${REPO_FLAG[@]}"} --json url --jq .url` |
| `skills/super-collect/scripts/super-collect-file.sh:182` | read helper, --kind items | `gh project item-list "$NUMBER" --owner "$OWNER" --format json --limit 500` |
| `skills/super-collect/scripts/super-collect-file.sh:216` | gh | `gh issue comment "$OPEN_HIT" ${REPO_FLAG[@]+"${REPO_FLAG[@]}"} --body "Seen again by super-collect (${SOURCE}). $(cat "$BODY_FILE")"` |

## Call sites: prompt text

| Where | Through | Command |
| --- | --- | --- |
| `scripts/super-board-codex-wave.sh:143` | read helper, --kind issue | `gh issue view {card['number']} --json number,title,body` |
| `scripts/super-board-codex-wave.sh:144` | read helper, --kind comments | `gh api repos/{{owner}}/{{repo}}/issues/{card['number']}/comments --paginate --slurp` |
| `scripts/super-board-github-read.py:319` | read helper, --kind diff | `gh pr diff <N>` |
| `scripts/super-board-lane.sh:193` | gh | `gh pr merge` |
| `skills/super-board/references/config-schema.json:19` | gh | `gh project` |
| `skills/super-board/references/config-schema.json:121` | gh | `gh pr merge` |
| `skills/super-board/references/config-schema.json:430` | gh | `gh auth status` |
| `workflows/super-board-wave.js:46` | read helper, --kind issue | `gh issue view <N> --json number,title,body` |
| `workflows/super-board-wave.js:47` | read helper, --kind comments | `gh api repos/{owner}/{repo}/issues/<N>/comments --paginate --slurp` |
| `workflows/super-board-wave.js:49` | read helper, --kind head | `gh pr view <N> --json headRefName,headRefOid --jq '"\\(.headRefName) \\(.headRefOid)"'` |
| `workflows/super-board-wave.js:50` | read helper, --kind body | `gh pr view <N> --json body,headRefOid` |
| `workflows/super-board-wave.js:51` | read helper, --kind metadata | `gh pr view <N> --json files,labels,body,additions,deletions,changedFiles` |
| `workflows/super-board-wave.js:52` | read helper, --kind state | `gh issue view <N> --json state --jq .state` |
| `workflows/super-board-wave.js:302` | gh | `gh issue edit ${card.number} --add-label <kind>` |

## Call sites: skill docs

| Command | Where |
| --- | --- |
| `gh auth` | `skills/super-board/references/run.md`: 66; `skills/super-board/references/stop.md`: 27, 105 |
| `gh auth login` | `skills/super-board/references/onboard.md`: 210; `skills/super-board/references/second-account.md`: 61, 62, 71 |
| `gh auth refresh` | `skills/super-board/references/onboard.md`: 212, 463; `skills/super-board/references/run.md`: 66 |
| `gh auth status` | `skills/super-board/references/onboard.md`: 198, 209; `skills/super-board/references/second-account.md`: 85; `skills/super-build/SKILL.md`: 43 |
| `gh auth switch` | `skills/super-board/references/second-account.md`: 31, 82, 107 |
| `gh issue` | `skills/super-board/references/onboard.md`: 218, 299; `skills/super-board/references/second-account.md`: 9 |
| `gh issue close` | `skills/super-board/references/block-template.md`: 75; `skills/super-build/references/worker-preamble.md`: 91 |
| `gh issue comment` | `skills/super-board/references/lint.md`: 10; `skills/super-board/references/rate-limit-etiquette.md`: 20; `skills/super-board/references/run-workflow.md`: 330; `skills/super-board/references/stop.md`: 105; `skills/super-build/SKILL.md`: 107, 138, 148, 154, 161 |
| `gh issue create` | `skills/super-board/references/status.md`: 422; `skills/super-qa/SKILL.md`: 192; `skills/super-qa/references/iteration-preamble.md`: 595 |
| `gh issue delete` | `skills/super-board/references/status.md`: 424 |
| `gh issue edit` | `skills/super-board/references/lint.md`: 9; `skills/super-board/references/rate-limit-etiquette.md`: 20; `skills/super-board/references/run-workflow.md`: 125, 240, 267, 330; `skills/super-board/references/run.md`: 612, 616, 623, 630, 785; `skills/super-board/references/status.md`: 420; `skills/super-board/references/stop.md`: 48; `skills/super-build/SKILL.md`: 102, 137, 147, 153, 160; `skills/super-qa/references/iteration-preamble.md`: 667 |
| `gh issue list` | `skills/super-board/references/status.md`: 375, 435; `skills/super-build/SKILL.md`: 205; `skills/super-collect/SKILL.md`: 65; `skills/super-qa/SKILL.md`: 189; `skills/super-qa/references/iteration-preamble.md`: 597 |
| `gh issue view` | `skills/super-board/references/rate-limit-etiquette.md`: 19; `skills/super-board/references/run-workflow.md`: 186, 241, 330; `skills/super-board/references/status.md`: 378, 435; `skills/super-build/SKILL.md`: 75, 118 |
| `gh label create` | `skills/super-board/references/status.md`: 423; `skills/super-build/SKILL.md`: 87, 88, 89 |
| `gh label delete` | `skills/super-board/references/status.md`: 425 |
| `gh label edit` | `skills/super-board/references/status.md`: 421 |
| `gh label list` | `skills/super-board/references/onboard.md`: 499 |
| `gh pr` | `skills/super-board/references/onboard.md`: 218, 299; `skills/super-board/references/second-account.md`: 9 |
| `gh pr checks` | `skills/super-board/references/run-workflow.md`: 331 |
| `gh pr comment` | `skills/super-board/references/rate-limit-etiquette.md`: 20; `skills/super-board/references/run-workflow.md`: 331 |
| `gh pr create` | `skills/super-board/references/run-workflow.md`: 332; `skills/super-board/references/status.md`: 422; `skills/super-build/SKILL.md`: 136, 146; `skills/super-qa/references/iteration-preamble.md`: 312; `skills/ui-refine-loop/SKILL.md`: 90 |
| `gh pr diff` | `skills/super-board/references/run-workflow.md`: 331 |
| `gh pr edit` | `skills/super-board/references/run-workflow.md`: 349; `skills/super-board/references/status.md`: 421 |
| `gh pr list` | `skills/super-board/references/rate-limit-etiquette.md`: 19; `skills/super-board/references/status.md`: 436; `skills/super-board/references/stop.md`: 41; `skills/super-collect/SKILL.md`: 145 |
| `gh pr merge` | `skills/super-board/references/agents-md-block.md`: 13; `skills/super-board/references/onboard.md`: 323; `skills/super-board/references/run-workflow.md`: 374, 387, 394; `skills/super-board/references/run.md`: 450, 459, 468 |
| `gh pr ready` | `skills/super-board/references/rate-limit-etiquette.md`: 20; `skills/super-board/references/run-workflow.md`: 332; `skills/super-board/references/run.md`: 457; `skills/super-review/SKILL.md`: 346, 349 |
| `gh pr view` | `skills/pr-security-review/SKILL.md`: 4, 17; `skills/super-board/references/rate-limit-etiquette.md`: 19; `skills/super-board/references/run-workflow.md`: 331; `skills/super-board/references/run.md`: 399, 463, 470; `skills/super-board/references/status.md`: 436; `skills/super-qa/SKILL.md`: 520; `skills/super-review/SKILL.md`: 198, 352, 383 |
| `gh release create` | `skills/super-board/references/status.md`: 423 |
| `gh repo create` | `skills/super-board/references/onboard.md`: 215 |
| `gh repo delete` | `skills/super-board/references/status.md`: 425 |
| `gh repo edit` | `skills/super-board/references/status.md`: 421 |
| `gh repo view` | `skills/git-sync/SKILL.md`: 79; `skills/super-build/SKILL.md`: 32; `skills/super-qa/SKILL.md`: 59 |
| `gh api` | `skills/super-board/references/pr-author-notes.md`: 48; `skills/super-board/references/rate-limit-etiquette.md`: 23; `skills/super-board/references/run-workflow.md`: 333; `skills/super-board/references/run.md`: 592 |
| `gh api -X DELETE repos/{owner}/{repo}/issues/{n}/assignees` | `skills/super-board/references/run-workflow.md`: 143 |
| `gh api -X DELETE repos/{owner}/{repo}/issues/{n}/labels/{n}` | `skills/super-board/references/rate-limit-etiquette.md`: 38 |
| `gh api rate_limit` | `skills/super-board/references/run-workflow.md`: 138; `skills/super-board/references/run.md`: 75; `skills/super-board/references/second-account.md`: 88, 106 |
| `gh api repos/{owner}/{repo}` | `skills/super-board/references/second-account.md`: 86 |
| `gh api repos/{owner}/{repo}/commits/{n}/check-runs` | `skills/super-board/references/rate-limit-etiquette.md`: 41 |
| `gh api repos/{owner}/{repo}/issues/{n}` | `skills/super-board/references/rate-limit-etiquette.md`: 39; `skills/super-build/SKILL.md`: 62 |
| `gh api repos/{owner}/{repo}/issues/{n}/comments` | `skills/super-board/references/rate-limit-etiquette.md`: 37 |
| `gh api repos/{owner}/{repo}/pulls/{n}` | `skills/super-board/references/rate-limit-etiquette.md`: 40 |
| `gh api repos/{owner}/{repo}/pulls/{n}/files` | `skills/super-board/references/rate-limit-etiquette.md`: 41 |
| `gh api repos/{owner}/{repo}/pulls?head&state` | `skills/super-board/references/rate-limit-etiquette.md`: 42 |
| `gh api user/repository_invitations` | `skills/super-board/references/second-account.md`: 83 |
| `gh api users/{n}` | `skills/super-board/references/second-account.md`: 38 |
| `gh api -X PATCH repos/{owner}/{repo}/issues/comments/{n}` | `skills/super-board/references/rate-limit-etiquette.md`: 36; `skills/super-board/references/run.md`: 429; `skills/super-review/SKILL.md`: 203 |
| `gh api -X PATCH repos/{owner}/{repo}/issues/{n}` | `skills/super-board/references/rate-limit-etiquette.md`: 43 |
| `gh api -X PATCH user/repository_invitations/{n}` | `skills/super-board/references/second-account.md`: 84 |
| `gh api -X POST repos/{owner}/{repo}/issues/{n}/comments` | `skills/super-board/references/rate-limit-etiquette.md`: 35; `skills/super-board/references/run-workflow.md`: 142 |
| `gh api -X POST repos/{owner}/{repo}/issues/{n}/labels` | `skills/super-board/references/rate-limit-etiquette.md`: 38 |
| `gh api -X PUT repos/{owner}/{repo}/collaborators/{n}` | `skills/super-board/references/second-account.md`: 32 |
| `gh api graphql (query not shown)` | `skills/super-board/references/rate-limit-etiquette.md`: 81; `skills/super-board/references/run.md`: 246, 416, 775; `skills/super-board/references/status.md`: 368, 428, 437 |
| `gh api graphql (resolveReviewThread)` | `skills/super-qa/SKILL.md`: 712 |
| `gh api graphql mutation resolveReviewThread{thread}` | `skills/super-build/SKILL.md`: 268 |
| `gh api graphql mutation updateProjectV2Collaborators{clientMutationId}` | `skills/super-board/references/second-account.md`: 40 |
| `gh api graphql query viewer{login}` | `skills/super-board/references/onboard.md`: 350 |
| `gh project` | `skills/super-board/references/onboard.md`: 218, 299; `skills/super-board/references/second-account.md`: 9 |
| `gh project create` | `skills/super-board/references/onboard.md`: 249, 465 |
| `gh project field-list` | `skills/super-board/references/onboard.md`: 498; `skills/super-board/references/rate-limit-etiquette.md`: 17 |
| `gh project item-create` | `skills/super-board/references/status.md`: 423 |
| `gh project item-delete` | `skills/super-board/references/status.md`: 424 |
| `gh project item-edit` | `skills/super-board/references/run-workflow.md`: 332; `skills/super-board/references/status.md`: 376, 420 |
| `gh project item-list` | `skills/super-board/references/rate-limit-etiquette.md`: 16, 29, 71; `skills/super-board/references/run-workflow.md`: 333; `skills/super-board/references/status.md`: 374, 434; `skills/super-build/SKILL.md`: 20, 59; `skills/super-collect/SKILL.md`: 51; `skills/super-qa/SKILL.md`: 644; `skills/super-review/SKILL.md`: 297 |
| `gh project list` | `skills/super-build/SKILL.md`: 32; `skills/super-qa/SKILL.md`: 57 |
| `gh project view` | `skills/super-board/references/rate-limit-etiquette.md`: 18; `skills/super-board/references/second-account.md`: 39, 87; `skills/super-board/references/status.md`: 434 |

<!-- forge-inventory:end -->
