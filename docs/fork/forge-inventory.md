# Forge inventory

*Every `gh` command the pack runs or tells an agent to run, with the Gitea answer for each. This is Milestone 1 of the "Build Plan". Measured on upstream 3.3.0 (commit d0b7d5a). Gitea answers were checked against the Gitea v1.27.3 API description. Items marked "to verify" have not been tested.*

- Everything below the marker line near the middle of this file is generated. Regenerate it with `python3 fork-tools/forge-inventory.py --write`.
- The Gitea answer for each command is hand-written in `fork-tools/forge-answers.json`.
- The machine-readable copy is `docs/fork/forge-inventory.json`.

## Design note

**The compatibility layer holds.** The list of `gh` commands is finite and regular enough for the design in "Fork Architecture": a `gh`-compatible command for Gitea, plus a Gitea code path in the few scripts that use GraphQL.

Why:

- **The pack itself runs 36 distinct commands** at 92 call sites in 20 files. That is the hard contract.
- **Those 36 split cleanly.** 17 are answered from Gitea REST endpoints that exist in 1.27.3. 6 are project board commands, answered from the status labels. 6 are GraphQL queries that get a Gitea path in their script. 7 only have a meaning on GitHub.
- **The other 209 call sites are text:** 14 in prompts and 195 in skill docs. They add 45 commands. 25 of those need nothing built (GitHub sign-in steps, family names, forbidden examples). 18 are ordinary commands the layer answers. 2 are one GraphQL mutation for review threads.
- **Nothing was found that the layer cannot express.** Every Gitea endpoint named in the answers below is in the 1.27.3 API description.

Three things differ from what "Fork Architecture" expected. None breaks the design. Each one moves some work.

1. **More files use GraphQL than the five it lists.** 16 call sites in 8 files. `super-board-deps.sh` and `super-board-status.py` need a Gitea path as well, and later `collect_prs.py` in super-collect. `super-board-setup.py` has six, all in `board-migrate`, which works on a GitHub Projects board. On Gitea that verb creates the status labels instead (Milestone 7). The two rate-limit scripts need no Gitea path: the layer answers `gh api rate_limit` with a fixed quota, and `super-board-gh-guard.sh` already keeps that answer when its GraphQL reading fails.
2. **Two thirds of the pack's calls are indirect.** Only 30 of the 92 are a plain `gh ...` command. 38 go through `super-board-github-read.py --kind <shape> -- <args>` and 24 through wrapper functions. The read helper still runs `gh` itself, so a `gh` placed first on `PATH` catches them all. But the helper checks the shape of every answer, and at least 19 of its 27 shapes are in use. So the layer's real contract is "these commands, in exactly these shapes". The shapes are in `validate()` in `scripts/super-board-github-read.py`.
3. **`--jq` is part of the contract.** 17 distinct filters are in use. `gh` has jq built in, so the layer must run each filter itself. `jq` is already a required tool, so the layer pipes its answer through it. No new dependency. To verify: that jq 1.7 and gh's built-in jq agree on these filters.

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
   - To verify: what Gitea answers when `head_commit_id` does not match, and when branch protection refuses. The API description lists 403, 404, 405, 409 and 423 without saying which is which.
   - Milestone 5. Own pull request, both founders.
2. **The evidence pair.** `gh pr view <PR> --json files,labels,body,additions,deletions,changedFiles`, then `gh pr diff <PR>`.
   - The read helper counts the files and the added and removed lines in the diff and compares them with the first answer. A mismatch halts the run.
   - Gitea: three endpoints (`pulls/{index}`, `pulls/{index}/files`, `pulls/{index}.diff`) that must agree line for line, including renames, binary files and file lists longer than one page.
   - The layer must not compute the counts from the diff. That would make the check compare the diff with itself.
   - Milestone 3, with a recorded fixture for each of those cases. If Gitea's own numbers disagree with its own diff, that is a founder decision.
3. **Draft pull requests.** `gh pr create --draft` and `gh pr ready <PR>`, in the lane docs.
   - In 1.27.3 a pull request has a `draft` field when read. The create and edit bodies have none.
   - To verify: that Gitea marks a draft by a title prefix, and that the prefix never reaches the squash commit subject. The gate passes the subject itself, which should keep it out.
   - Milestone 4.
4. **The approval reads.** Three calls in `scripts/super-board-approval.py`: a GraphQL snapshot of the pull request with its linked issues, the comments, and the collaborator permission.
   - Linked issues: Gitea has no such field. Proposal: read the closing words in the pull request body, with the parser upstream already uses for pull requests into a non-default branch.
   - Comments: a Gitea user has no account type, and the check needs `User` or `Bot`.
   - Permission: Gitea can answer `owner`, which the check does not accept.
   - Each of these changes what an approval means. Milestone 5. Own pull request, both founders.
5. **The board.** Four GraphQL call sites in `scripts/super-board-card.sh` (`move`, `status`, `item-id`, `ids`, `items`), and 21 `gh project` call sites that must see the same board.
   - `labels` mode: a column is the issue's `status/<Column>` label.
   - The ids the layer makes up for the board, the field, the options and the items must be stable, because scripts read an id in one call and pass it to the next.
   - `items` must return every card and say how many there are. The read helper checks the count.
   - Milestone 3 for reads, Milestone 4 for moves.

Next hardest: the dependency read in `scripts/super-board-deps.sh`. One GraphQL query returns every open issue with its labels and last eight comments, and the read helper checks the paging. On Gitea that is a list call plus a comments call per issue, rebuilt into the same pages. Milestone 3.

## Open questions

1. **Exclusive labels.** Does adding `status/Ready` through the API remove `status/Backlog` in the same call? If not, a move is "remove, then add" and the assignee claim covers the gap. Milestone 4.
2. **Draft pull requests.** How a draft is set and cleared through the API. Milestone 4.
3. **Close reason.** Gitea has no "not planned". `scripts/super-board-preflight.sh` counts a closed issue as finished work unless its `stateReason` is `NOT_PLANNED`. Proposal: the layer adds a label on `gh issue close --reason "not planned"` and reports `stateReason` from it. This adds a label to the board's vocabulary, so it needs a founder. Milestone 4.
4. **Review threads.** Gitea has `POST /repos/{owner}/{repo}/pulls/comments/{id}/resolve`. Open: how a lane lists unresolved threads on Gitea, and whether the id it gets is the id that endpoint takes. Milestone 4.
5. **`--search`.** Two forms are in the docs: `head:issue-<N>-*` and `<symptom> in:title,body`. The layer answers those two by filtering a list and refuses any other search. Milestone 3.
6. **Linked issues for approval.** Whether Gitea's closing words match GitHub's, and whether the issue timeline is a better source than the body. Milestone 5, both founders.
7. **Edited comments.** The approval check treats a comment as edited when `updated_at` differs from `created_at`. To verify on Gitea: an untouched comment keeps them equal, and an edit changes them. Milestone 5.
8. **Robot or person.** "Fork Architecture" proposes a configured list of robot logins. Still open: where the list lives and who may change it. Milestone 5, both founders.
9. **jq.** Whether jq 1.7 and gh's built-in jq agree on the 17 filters. Milestone 3.
10. **Skill docs.** Most of the 195 doc call sites keep working through the layer. The 11 onboarding commands need Gitea text in Milestone 7. Whether a skill doc gets one neutral text or a text per code host is not decided.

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
| `gh auth status` | 0 / 1 / 4 | no |  |  | shim | `GET /user` with the token. Lane docs ask agents to confirm it works, so it must answer. |
| `gh auth switch` | 0 / 0 / 3 | yes | -u |  | onboarding | No account switching: the owner and the robot each have their own token. |
| `gh issue` | 0 / 0 / 3 | no |  |  | docs-only | Nothing to build. Names the command family. |
| `gh issue close` | 0 / 0 / 2 | yes | --reason |  | shim | `PATCH /repos/{owner}/{repo}/issues/{index}` with `state: closed`. `--reason` has no Gitea field and is dropped. Open question 3. |
| `gh issue comment` | 5 / 0 / 9 | yes | --body -R |  | shim | `POST /repos/{owner}/{repo}/issues/{index}/comments`. |
| `gh issue create` | 2 / 0 / 3 | yes | --body-file --label --title -R |  | shim | `POST /repos/{owner}/{repo}/issues`. Label names are turned into ids first (`GET /repos/{owner}/{repo}/labels`). Prints the issue URL as gh does. |
| `gh issue delete` | 0 / 0 / 1 | yes |  |  | docs-only | Nothing to build. Listed in `status.md` as a command the status verb must never run. |
| `gh issue edit` | 9 / 1 / 19 | yes | --add-assignee --add-label --remove-assignee --remove-label --repo -R |  | shim | Assignees: `POST` and `DELETE /repos/{owner}/{repo}/issues/{index}/assignees`. Labels: `POST /repos/{owner}/{repo}/issues/{index}/labels` by name, `DELETE /repos/{owner}/{repo}/issues/{index}/labels/{id}` by id after a lookup. The claim lock is `--add-assignee`. Hardest command 3. |
| `gh issue list` | 1 / 0 / 6 | no | --assignee --json --limit --repo --state -l | body labels number stateReason title url | shim | `GET /repos/{owner}/{repo}/issues?type=issues` with `state`, `labels`, `assigned_by`, paged with `page` and `limit`. `stateReason` has no Gitea field: returned as null. Open question 3. |
| `gh issue view` | 8 / 3 / 8 | no | --jq --json --repo -R -q | assignees body comments labels number state title url | shim | `GET /repos/{owner}/{repo}/issues/{index}`, plus `GET /repos/{owner}/{repo}/issues/{index}/comments` when `comments` is asked for. State is upper-cased to `OPEN` or `CLOSED` as gh prints it. |
| `gh label create` | 4 / 0 / 4 | yes | --color --description --force --repo -R |  | shim | `POST /repos/{owner}/{repo}/labels`. `--force` becomes `PATCH /repos/{owner}/{repo}/labels/{id}` when the label exists. |
| `gh label delete` | 0 / 0 / 1 | yes |  |  | docs-only | Nothing to build. Listed in `status.md` as a command the status verb must never run. |
| `gh label edit` | 0 / 0 / 1 | yes |  |  | docs-only | Nothing to build. Listed in `status.md` as a command the status verb must never run. |
| `gh label list` | 0 / 0 / 1 | no |  |  | shim | `GET /repos/{owner}/{repo}/labels`. |
| `gh pr` | 0 / 0 / 3 | no |  |  | docs-only | Nothing to build. Names the command family. |
| `gh pr checks` | 0 / 0 / 1 | no |  |  | shim | `GET /repos/{owner}/{repo}/commits/{ref}/status` for the head commit. Only in the permission list in `run-workflow.md`. Gitea Actions results: to verify. |
| `gh pr comment` | 1 / 0 / 2 | yes | --body |  | shim | `POST /repos/{owner}/{repo}/issues/{index}/comments`. A pull request is an issue on Gitea too. |
| `gh pr create` | 0 / 0 / 6 | yes | --base --body-file --draft --head --label --title |  | shim | `POST /repos/{owner}/{repo}/pulls`. Label names are turned into ids first. `--draft`: the create and edit bodies have no draft field in 1.27.3. Open question 2. |
| `gh pr diff` | 1 / 1 / 1 | no | --repo |  | shim | `GET /repos/{owner}/{repo}/pulls/{index}.diff`. The read helper checks this diff against the counts from `pr view`. Hardest command 2. |
| `gh pr edit` | 0 / 0 / 2 | yes |  |  | shim | `PATCH /repos/{owner}/{repo}/pulls/{index}` for title, body and labels. Only in the permission list and a forbidden list. The pack edits bodies through `super-board-pr-body.sh`. |
| `gh pr list` | 5 / 0 / 4 | no | --jq --json --limit --repo --search --state | baseRefName body files headRefName headRefOid number title url | shim | `GET /repos/{owner}/{repo}/pulls?state=`. `merged` is `closed` filtered on `merged`. `files` costs one `GET /repos/{owner}/{repo}/pulls/{index}/files` per pull request. `--search` uses GitHub search words. Only the two forms in the docs are answered, by filtering. Open question 5. |
| `gh pr merge` | 1 / 2 / 8 | yes | --auto --body-file --delete-branch --match-head-commit --repo --squash --subject |  | shim | `POST /repos/{owner}/{repo}/pulls/{index}/merge` with `do: squash`, `head_commit_id`, `delete_branch_after_merge`, `merge_title_field`, `merge_message_field`. Safety gate, Milestone 5. `--auto` is refused. Hardest command 1. |
| `gh pr ready` | 0 / 0 / 5 | yes |  |  | shim | `PATCH /repos/{owner}/{repo}/pulls/{index}` to clear the draft mark. How the draft mark is set and cleared through the API: open question 2. |
| `gh pr view` | 4 / 3 / 12 | no | --jq --json --repo -q | additions baseRefName body changedFiles comments deletions files headRefName headRefOid labels mergeCommit state | shim | `GET /repos/{owner}/{repo}/pulls/{index}`, plus `/files` and the issue comments when asked for. Field names differ: `headRefOid` is `head.sha`, `mergeCommit.oid` is `merge_commit_sha`, `changedFiles` is `changed_files`, `files[].path` is `filename`. State is `MERGED` when `merged` is true. |
| `gh release create` | 0 / 0 / 1 | yes |  |  | docs-only | Nothing to build. Listed in `status.md` as a command the status verb must never run. |
| `gh repo create` | 0 / 0 / 1 | yes |  |  | onboarding | The repo is made in Gitea before onboarding starts. |
| `gh repo delete` | 0 / 0 / 1 | yes |  |  | docs-only | Nothing to build. Listed in `status.md` as a command the status verb must never run. |
| `gh repo edit` | 0 / 0 / 1 | yes |  |  | docs-only | Nothing to build. Listed in `status.md` as a command the status verb must never run. |
| `gh repo view` | 4 / 0 / 3 | no | --jq --json -q | defaultBranchRef nameWithOwner owner | shim | `GET /repos/{owner}/{repo}`. `nameWithOwner` is `full_name`, `defaultBranchRef.name` is `default_branch`. The repo comes from the board config, else from the git remote. |

## REST calls (`gh api <path>`)

| Command | Run / text / docs | Writes | Flags seen | `--json` fields | Handling | Gitea answer |
| --- | --- | --- | --- | --- | --- | --- |
| `gh api` | 0 / 0 / 4 | no | --input |  | docs-only | Nothing to build. Names `gh api` without a path, or as a permission pattern. |
| `gh api -X DELETE repos/{owner}/{repo}/issues/{n}/assignees` | 0 / 0 / 1 | yes | -X -f |  | shim | Same path on Gitea. Body `{"assignees": [...]}`. |
| `gh api -X DELETE repos/{owner}/{repo}/issues/{n}/labels/{n}` | 0 / 0 / 1 | yes | -X |  | shim | `DELETE /repos/{owner}/{repo}/issues/{index}/labels/{id}`. Gitea takes the label id here, the docs pass the name: looked up first. |
| `gh api rate_limit` | 5 / 0 / 4 | no | --jq |  | github-only | No such endpoint. The layer returns a fixed full quota in the shape `--kind quota` checks, so no guard ever sleeps. |
| `gh api repos/{owner}/{repo}` | 0 / 0 / 1 | no | --jq |  | shim | Same path on Gitea. `permissions.push` has the same name. |
| `gh api repos/{owner}/{repo}/collaborators/{n}/permission` | 1 / 0 / 0 | no |  |  | shim | Same path on Gitea. Safety gate, Milestone 5. Gitea answers `none`, `read`, `write`, `admin` or `owner`. `owner` is not in the set the approval check accepts, so it is mapped to `admin`. |
| `gh api repos/{owner}/{repo}/commits/{n}/check-runs` | 0 / 0 / 1 | no |  |  | shim | `GET /repos/{owner}/{repo}/commits/{ref}/status`, reshaped as check runs. Gitea Actions results: to verify. |
| `gh api repos/{owner}/{repo}/issues/{n}` | 0 / 0 / 2 | no | --jq |  | shim | Same path on Gitea. `body` has the same name. |
| `gh api repos/{owner}/{repo}/issues/{n}/comments` | 1 / 2 / 1 | no | --paginate --slurp |  | shim | Same path on Gitea. It returns every comment in one answer, so `--paginate --slurp` wraps it as one page. Safety gate, Milestone 5. A comment's `user` has no `type` on Gitea: the layer adds `User` or `Bot` from the configured robot logins. Hardest command 4. |
| `gh api repos/{owner}/{repo}/labels` | 1 / 0 / 0 | no | --paginate --slurp |  | shim | Same path on Gitea. The only caller is `board-migrate`. |
| `gh api repos/{owner}/{repo}/pulls/{n}` | 1 / 0 / 1 | no | --jq |  | shim | Same path on Gitea. `head.sha` and `body` have the same names. |
| `gh api repos/{owner}/{repo}/pulls/{n}/files` | 0 / 0 / 1 | no |  |  | shim | Same path on Gitea. `filename` has the same name. |
| `gh api repos/{owner}/{repo}/pulls?head&state` | 0 / 0 / 1 | no |  |  | shim | `GET /repos/{owner}/{repo}/pulls/{base}/{head}`, or the list filtered on the head branch. Gitea's list has no `head` filter. |
| `gh api user/repository_invitations` | 0 / 0 / 1 | no |  |  | onboarding | No invitations on Gitea: a collaborator is added directly. |
| `gh api users/{n}` | 0 / 0 / 1 | no | --jq |  | onboarding | Used to find a GitHub node id for the Projects board. Not needed. |
| `gh api -X PATCH repos/{owner}/{repo}/issues/comments/{n}` | 0 / 0 / 3 | yes | -F -X |  | shim | Same path on Gitea. |
| `gh api -X PATCH repos/{owner}/{repo}/issues/{n}` | 0 / 0 / 1 | yes | -X -f |  | shim | Same path on Gitea for `state`. `state_reason` has no Gitea field and is dropped. Open question 3. |
| `gh api -X PATCH repos/{owner}/{repo}/pulls/{n}` | 1 / 0 / 0 | yes | --input -X |  | shim | Same path on Gitea. The JSON body on standard input is passed through. |
| `gh api -X PATCH user/repository_invitations/{n}` | 0 / 0 / 1 | yes | -X |  | onboarding | No invitations on Gitea: a collaborator is added directly. |
| `gh api -X POST repos/{owner}/{repo}/issues/{n}/comments` | 0 / 0 / 2 | yes | -F -f |  | shim | Same path on Gitea. |
| `gh api -X POST repos/{owner}/{repo}/issues/{n}/labels` | 0 / 0 / 1 | yes | -f |  | shim | Same path on Gitea. Label names are accepted. |
| `gh api -X PUT repos/{owner}/{repo}/collaborators/{n}` | 0 / 0 / 1 | yes | -X -f |  | onboarding | Same path on Gitea. `permission=push` becomes `write`. |

## GraphQL (`gh api graphql`)

| Command | Run / text / docs | Writes | Flags seen | `--json` fields | Handling | Gitea answer |
| --- | --- | --- | --- | --- | --- | --- |
| `gh api graphql (query not shown)` | 0 / 0 / 7 | no |  |  | docs-only | The layer refuses GraphQL and names `super-board-card.sh` and the REST forms instead. The docs name `gh api graphql` without a query: budget notes and forbidden lists. |
| `gh api graphql (resolveReviewThread)` | 0 / 0 / 1 | no |  |  | native | `POST /repos/{owner}/{repo}/pulls/comments/{id}/resolve`. Same call as the mutation below, named without its query. |
| `gh api graphql mutation resolveReviewThread{thread}` | 0 / 0 / 1 | yes | -f |  | native | `POST /repos/{owner}/{repo}/pulls/comments/{id}/resolve`. The layer accepts this one mutation by name. An instruction to the build and QA lanes. How a lane finds the comment id on Gitea: open question 4. |
| `gh api graphql mutation updateProjectV2Collaborators{clientMutationId}` | 0 / 0 / 1 | yes | -f |  | onboarding | Adds the robot to the GitHub Projects board. Not needed: there is no board object. |
| `gh api graphql mutation updateProjectV2Field{projectV2Field}` | 1 / 0 / 0 | yes | --input |  | github-only | `board-migrate` sets the columns of a GitHub Projects board. On Gitea that verb creates the status labels instead (Milestone 7) and never reaches this call. |
| `gh api graphql mutation updateProjectV2ItemFieldValue{projectV2Item}` | 1 / 0 / 0 | yes | -f |  | native | `super-board-card.sh move`: set the exclusive `status/<Column>` label on the issue. Whether adding an exclusive label removes the old one in the same call: open question 1. |
| `gh api graphql query node{on Issue{labels}}` | 1 / 0 / 0 | no | --input |  | github-only | Part of `board-migrate`. Not reached on Gitea. |
| `gh api graphql query node{on ProjectV2Item{id updatedAt type fieldValueByName}}` | 2 / 0 / 0 | no | --input |  | github-only | Part of `board-migrate`. Not reached on Gitea. |
| `gh api graphql query node{on ProjectV2SingleSelectField{options}}` | 1 / 0 / 0 | no | --input |  | github-only | Part of `board-migrate`. Not reached on Gitea. |
| `gh api graphql query node{on ProjectV2{items}}` | 1 / 0 / 0 | no | --input |  | github-only | Part of `board-migrate`. Not reached on Gitea. |
| `gh api graphql query rateLimit{limit remaining used resetAt}` | 1 / 0 / 0 | no | -f |  | github-only | Refused. `super-board-gh-guard.sh` already keeps the REST reading when this call fails. |
| `gh api graphql query repositoryOwner{on ProjectV2Owner{projectV2}}` | 3 / 0 / 0 | no | --paginate --slurp -F -f |  | native | `super-board-card.sh ids` and `items`, and the status snapshot: `GET /repos/{owner}/{repo}/issues?type=issues&state=all`, paged, read by status label. Three call sites: two in `super-board-card.sh`, one in `super-board-status.py`. |
| `gh api graphql query repository{defaultBranchRef pullRequest}` | 1 / 0 / 0 | no | --paginate --slurp -F -f |  | native | `GET /repos/{owner}/{repo}/pulls/{index}` and `GET /repos/{owner}/{repo}` in the approval check. Linked issues come from the closing words in the pull request body. Safety gate, Milestone 5. Hardest command 4. |
| `gh api graphql query repository{issueOrPullRequest}` | 1 / 0 / 0 | no | -F -f |  | native | `super-board-card.sh status` and `item-id`: `GET /repos/{owner}/{repo}/issues/{index}`, read by status label. |
| `gh api graphql query repository{issues}` | 2 / 0 / 0 | no | --paginate --slurp -F -f |  | native | `GET /repos/{owner}/{repo}/issues?type=issues`, paged, plus the comments each issue needs, rebuilt into the page shape the read helper checks. Dependency graph and issue history. Hardest command 5. |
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
