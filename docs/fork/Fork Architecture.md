# Fork Architecture

*How upstream super-board is wired to GitHub and its agent hosts, and the design for adding Gitea, OpenCode and config-driven model routing. Written November 26, 2026 from a read of super-board v3.3.0 (commit d0b7d5a), the Gitea 1.27.3 API description and OpenCode's docs. Counts were measured on that commit. Items marked "to verify" have not been tested. Companion to "Fork Charter" and "Build Plan".*

## Upstream at a glance

| Part | Files | Lines | What it is |
| --- | --- | --- | --- |
| `scripts/` | 31 | 8,341 | Dispatcher, board, merge gate, approval, setup. Bash and Python standard library |
| `skills/` | 77 | 12,486 | The lane instructions agents read: build, QA, review, board, collect |
| `hooks/` | 11 | 1,773 | Guard hooks and worktree cleanup |
| `workflows/` | 2 | 702 | The Claude Code workflow script that runs a wave |
| `tests/` | 88 | 11,193 | Offline suites, run by `bash tests/run-safety.sh` |
| `evals/` | 52 | 1,124 | Paid agent evaluations, not part of the offline gate |

- State lives on the code host: board columns, issue assignees (the claim lock), labels, comments and pull requests. Nothing important lives in the agent's session.
- Upstream's own tests already replace `gh` with a fake on `PATH`. That is the seam this design uses.

## Where GitHub is wired in

18 of the 44 script, hook and workflow files call the `gh` command, in 53 places. The skill files mention `gh` commands about 200 more times as instructions to agents (about 150 of them in the `super-board` skill).

| Kind of use | Where | Notes |
| --- | --- | --- |
| Board reads and moves | `super-board-card.sh` | The single choke point: verbs `move`, `status`, `item-id`, `ids`, `items`. Uses GraphQL |
| Board listing | `wave-plan.sh`, `run.sh`, `status.py`, `super-board-wave.js` | `gh project item-list` and `field-list` |
| Filing new cards | `super-qa-file-bug.sh`, `super-review-file-refactor.sh` | `gh issue create`, `label create`, `project item-add`, `item-edit` |
| Required reads | `super-board-github-read.py` | Bounded retries, exit 79 halts the run. One GraphQL query |
| Approval check | `super-board-approval.py` | Comments, collaborator permission, one GraphQL query |
| Merge | `super-board-merge-gate.sh` | `gh pr merge --squash --delete-branch --match-head-commit` |
| Merge policy | `super-board-merge-policy.py` | `gh pr view`, `gh pr diff` |
| PR body blocks | `super-board-pr-body.sh` | `gh pr view`, `gh pr edit`, `gh api` |
| Dependencies | `super-board-deps.sh` | `gh issue list`, `gh issue view` |
| Stop and cleanup | `super-board-stop.sh` | Issue and PR comments, issue edits |
| Rate limits | `super-board-gh-guard.sh`, `super-board-throttle.sh` | GitHub's hourly quotas |
| Claim lock | `super-board-wave.js` | `gh issue edit` to set the assignee |

## Design for Gitea

### The approach: a compatibility layer, not a rewrite

1. **A forge setting.** New config key `forge.type` with values `github` (default) and `gitea`. A small script, `super-board-forge.sh`, prints the active forge, the same way `super-board-host.sh` prints the agent host.
2. **A `gh`-compatible command for Gitea.** A new Python script that accepts the exact `gh` commands the pack uses and answers them from Gitea's REST API in `gh`'s output shape. On a Gitea board the installer puts it first on the lanes' `PATH` under the name `gh`. On a GitHub board nothing changes and the real `gh` runs.
3. **Native Gitea branches only where GraphQL is used.** `super-board-card.sh`, `super-board-github-read.py`, `super-board-approval.py` and the two rate-limit scripts get a Gitea code path, because a GraphQL query cannot be translated in general.
4. **A loud failure for anything else.** A `gh` command the layer does not support exits non-zero and prints the supported list. It never guesses.

Why this approach:

- Scripts and skill text stay almost untouched, so upstream releases keep merging.
- Agents know `gh` well and reach for it. Keeping that command working avoids a class of mistakes.
- The contract is finite: it is the inventory of `gh` commands made in Milestone 1.

The alternative, a forge-neutral command plus a rewrite of every call site and skill file, was rejected because it changes about 250 places and makes every upstream merge a conflict. Milestone 1 must confirm the inventory is small enough for the chosen approach. If it is not, that is a human gate.

### Gitea mapping

Checked against the Gitea v1.27.3 API description (the newest stable tag found on November 26, 2026).

| Need | GitHub today | Gitea 1.27.3 |
| --- | --- | --- |
| Board columns | Projects v2 Status field | **No board API.** Use exclusive scoped labels: `status/Backlog`, `status/Ready`, `status/Building`, `status/QA`, `status/Review`, `status/Blocked`, `status/Done` |
| List the board | `gh project item-list` | List issues with their status label |
| Claim lock | Issue assignee | Issue assignee. Same idea |
| Issues, labels, comments | `gh issue`, REST | REST endpoints exist |
| Dependencies | `## Blocked by` list in the issue body | Same text. Gitea also has a native dependencies API, not needed |
| Pull request read, edit, diff | `gh pr view`, `edit`, `diff` | REST endpoints exist, including a `.diff` endpoint |
| Draft pull request | Draft flag | The pull request object has a `draft` field. How to set and clear it through the API: to verify |
| Pinned merge | `--match-head-commit` | The merge request body takes `head_commit_id`. Behaviour on a mismatch: to verify |
| Squash and delete branch | `--squash --delete-branch` | `do: squash` and `delete_branch_after_merge` |
| Who may approve | Collaborator permission lookup, account type | The same permission endpoint exists. The user object has no account-type field, so the layer must supply one |
| Human wall on merges | Branch protection, CODEOWNERS | Branch protection API has required approvals, dismissal of stale approvals and required status checks. CODEOWNERS behaviour: to verify |
| CI results | Status checks | Commit status API exists. Gitea Actions: to verify |
| Rate limits | 5,000 points an hour | No equivalent quota. The guards become a polite fixed pause |

Board notes:

- Gitea's development branch already has a full board API (34 endpoints, including moving an issue between columns), but it is not in 1.27.3. Design the board code with two modes, `labels` now and `project` later, behind the same five `card.sh` verbs.
- In `labels` mode the founders do not get a drag-and-drop board. They move a card by changing its status label, which works in Gitea's web page on a phone.
- To verify: that adding an exclusive label through the API removes the previous one in the same scope. If it does not, a move is "remove, then add", and the assignee lock covers the gap.

## Design for OpenCode

### What upstream already has

- `super-board-host.sh` already detects OpenCode (`OPENCODE=1`) and the config accepts `"host": "opencode"`. A run then halts, because no lane backend exists.
- `install.sh` already links the pack into an `.opencode/` folder when asked (`--hosts opencode`).
- `scripts/super-board-lane.sh` runs one headless lane on a non-Claude host. Each host is one class in its `BACKENDS` table with these members: `name`, `label`, `LADDERS`, `capture_stdout`, `command(run)` and `final_message(run, stdout)`. Codex is the only class today. Everything else in the file (input checks, readiness gates, the lane prompt, the result schema and its validation, signal handling) is shared.
- `scripts/super-board-codex-wave.sh` dispatches a whole wave of Codex lanes and returns the same summary shape the Claude workflow returns.
- Non-Claude hosts default to "every pull request waits for a human" unless the config says otherwise.

### What to build

1. **An `OpenCode` class in `BACKENDS`.** Its `command` builds a non-interactive OpenCode run in the card's repo with the lane prompt, and its `final_message` returns the lane's result JSON. The shared code already validates that JSON against the lane schema.
2. **A wave dispatcher that takes a backend.** Generalise `super-board-codex-wave.sh` the way upstream generalised the lane script, keeping the Codex script as a thin shim so its tests still pass.
3. **A run loop that needs no Claude session.** Plan a wave, claim, dispatch, reconcile, repeat, started from a plain shell. The planner (`super-board-wave-plan.sh`) is already a script. A scripted loop suits local models better than asking a small model to orchestrate.
4. **A permission profile.** Writes limited to the repo, its git directories and temp folders, matching what the Codex class grants.
5. **The same refusals as Codex:** no review or merge unless the run owner chose this backend explicitly, and no fallback use unless the config opts in.

### OpenCode facts and unknowns

- OpenCode's docs say it discovers skills in `.claude/skills` and `.agents/skills` as well as `.opencode/skills`, and loads one through a `skill` tool. The pack's skills should be found without conversion. To verify with the pack's real skills.
- OpenCode reaches any OpenAI-compatible endpoint through a custom provider with a base URL. LiteLLM is such an endpoint, and LiteLLM publishes an OpenCode setup page.
- OpenCode's permission rules have an `external_directory` action. Upstream recorded that v2.0.22 did not enforce a deny on it. Re-test on the version you pin. Until it holds, unattended OpenCode runs are allowed only inside an isolated VM or container.
- **Version puzzle:** upstream tested "OpenCode v2.0.22" and the docs describe a "V2" permission format, but the `opencode-ai` npm package's latest version was 1.19.6 on November 26, 2026, with no 2.x published there. Find out how V2 is distributed, pin one version, and record it before writing the backend.
- The non-interactive flags (`opencode run --help`), how to get a clean final message, and whether a JSON schema can be enforced are not in the docs page that was checked. Read them from the pinned version.

## Model routing

- Upstream hard-codes a ladder per host: tier (`low`, `medium`, `high`) by card difficulty (`low`, `medium`, `high`) gives a model name. Claude's ladder uses `haiku`, `sonnet`, `opus`. Codex's uses OpenAI model names.
- The OpenCode backend reads its ladder from the board config. Values are whatever OpenCode calls the model, normally a LiteLLM alias such as Pulsar's `fast` and `main`.
- A single `opencode.model` setting overrides the ladder, as `codex.model` does today.
- The cheap "router" that grades each card also takes its model from config.
- Claude and OpenAI stay reachable three ways: the Claude Code host, the Codex host, or OpenCode through the gateway.

## Config additions (untested sketch)

```json
{
  "forge": {
    "type": "gitea",
    "url": "https://<gitea host>",
    "repo": "<owner>/<repo>",
    "board": "labels",
    "token_env": "SUPER_BOARD_GITEA_TOKEN"
  },
  "host": "opencode",
  "opencode": {
    "model": null,
    "router_model": "<provider>/fast",
    "ladder": {
      "low":    { "low": "<provider>/fast", "medium": "<provider>/fast", "high": "<provider>/main" },
      "medium": { "low": "<provider>/fast", "medium": "<provider>/main", "high": "<provider>/main" },
      "high":   { "low": "<provider>/main", "medium": "<provider>/main", "high": "<provider>/main" }
    }
  }
}
```

- Key names are proposals. Milestone 2 fixes them and updates upstream's `config-schema.json`.
- The token is read from an environment variable and never written to the config, logs or comments.

## Security notes

- The Gitea layer is new code on the path of every merge and approval. Its merge and approval parts are safety gates under the working rules.
- The approval check must keep its meaning on Gitea: only a human account with write access can approve, and the approval is tied to one commit. Gitea has no account-type field, so decide how a robot account is told apart from a person (for example, a configured list of robot logins) and test it.
- A robot account must never be able to satisfy branch protection on its own pull request.
- Guard hooks are wired through Claude Code's settings file. OpenCode has its own permission system and may not run those hooks. List which guards have an OpenCode equivalent and which do not. Do not claim a guard exists where it does not.

## Known unknowns

1. Whether the `gh` inventory is small and regular enough for the compatibility layer.
2. Exclusive-label behaviour through Gitea's API.
3. Gitea's merge response when `head_commit_id` does not match.
4. How draft pull requests are set through Gitea's API.
5. Which OpenCode version to pin and its non-interactive behaviour.
6. Whether OpenCode can return a schema-valid final message reliably, or whether the backend must extract and validate it.
7. Whether the lane skills, written for Claude, work on other models. This is measured in the lab milestones, not designed away.
