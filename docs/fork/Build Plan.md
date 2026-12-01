# Build Plan

*The milestones for the super-board fork, in order. Each has one goal, a finish line, the proof required and a human gate. Written November 26, 2026. Sizes are rough estimates: S is a session, M is a few, L is many. Companion to "Fork Architecture", "Agent Working Rules" and "Test Plan".*

## How to use this plan

- Work one milestone at a time, in order. Do not start one until the one before it is merged.
- A milestone is usually several small pull requests. Keep each under about 400 changed lines, not counting tests and fixtures.
- A milestone is done when its finish line is met, its proof is in the report, and Alec has merged the last pull request.
- If a finish line turns out to be wrong or impossible, stop and say so. Do not redefine it yourself.

| # | Milestone | Size | Runs where | Human gate |
| --- | --- | --- | --- | --- |
| 0 | Baseline | S | Build session | Merge |
| 1 | Inventory and contract | S | Build session | Design check, merge |
| 2 | Forge setting | S | Build session | Merge |
| 3 | Gitea read path | M | Build session | Merge |
| 4 | Gitea write path | M | Build session | Merge |
| 5 | Gitea merge and approval | M | Build session | **Both founders review** |
| 6 | OpenCode lane backend | L | Build session | **Both founders review** |
| 7 | Run loop, installer, onboarding | M | Build session | Merge |
| 8 | Lab end-to-end | M | Pulsar lab | Alec runs it |
| 9 | Local model trial | S | Pulsar lab | Parked until Phase 2 hardware |
| 10 | Release and move home | S | Both | Founder decisions |

## Milestone 0: Baseline

**Goal:** prove the untouched fork is healthy and set up the build's bookkeeping.

- Confirm the fork matches upstream v3.3.0 or newer. Record the commit.
- Run `bash tests/run-safety.sh`. Record how many suites pass and how long it takes.
- Add `PROGRESS.md`, a `reports/` folder and a `docs/fork/` folder holding a copy of the project docs.
- Add a short pointer at the end of the repo's agent notes (`CLAUDE.md`) to `docs/fork/Agent Working Rules.md`, so every session loads the rules. Keep it to a few lines so upstream merges stay clean.
- List anything in the session that the later milestones need and do not have (Docker, network reach to Gitea's download host, npm).

**Finish line:** the baseline report exists and the offline suite is green on unmodified code.
**Proof:** the suite's final line, the commit hash, tool versions.
**Human gate:** Alec merges. He also turns on branch protection for `main` on the fork.

## Milestone 1: Inventory and contract

**Goal:** know every way the pack talks to GitHub, and confirm the design.

- Generate, by script, a list of every `gh` command in `scripts/`, `hooks/`, `workflows/` and `skills/`: the command, its flags, the JSON fields and filters it asks for, and the file and line.
- Group them: plain commands, REST calls, GraphQL queries, project board commands.
- Write `docs/fork/forge-inventory.md` and a machine-readable copy. Commit the script so the list can be regenerated after an upstream sync.
- Write the Gitea answer for each group, with open questions.
- No behaviour change in this milestone.

**Finish line:** the inventory covers every call site the script finds, and a short design note says "the compatibility layer holds" or "it does not, because".
**Proof:** counts by group, the five hardest commands and how each will be handled.
**Human gate:** if the note says the design does not hold, stop for a decision. Otherwise merge.

## Milestone 2: Forge setting

**Goal:** the pack knows which code host a board uses, and GitHub boards are untouched.

- Add `forge` to the config schema, and `super-board-forge.sh` to report it.
- Setup checks accept `gitea` and report clearly what is not built yet.
- A Gitea board started now halts with a clear message, as OpenCode does upstream.

**Finish line:** all existing suites pass unchanged, plus new suites for the setting and the halt.
**Proof:** suite counts before and after.
**Human gate:** merge.

## Milestone 3: Gitea read path

**Goal:** every read the pack needs works against Gitea.

- Build the Gitea client (Python standard library) and the `gh`-compatible command for the read commands in the inventory.
- Add the Gitea path to `super-board-card.sh` for `status`, `items`, `ids` and `item-id` in `labels` mode.
- Add the Gitea path to `super-board-github-read.py`, keeping its retry and halt rules.
- Build the seeding script that creates a throwaway Gitea with a repo, labels, issues and a pull request.

**Finish line:** each read in the inventory returns the same shape from Gitea as from the GitHub fixtures.
**Proof:** offline suites on recorded fixtures, and the live suite against a throwaway Gitea 1.27.3.
**Human gate:** merge.

## Milestone 4: Gitea write path

**Goal:** every write except merging works against Gitea.

- Card moves, assignee claims and releases, comments, labels, new issues, pull request creation and body-block edits, stop and cleanup.
- Settle the exclusive-label and draft pull request questions by testing them.
- Writes are never retried blindly, matching upstream's rule.

**Finish line:** a scripted card lifecycle (Backlog to Review, with a claim, comments and a pull request) runs against a throwaway Gitea and leaves the expected state.
**Proof:** the live suite's output and the final board listing.
**Human gate:** merge.

## Milestone 5: Gitea merge and approval

**Goal:** the merge gate and the approval check mean exactly the same thing on Gitea.

- Pinned squash merge with branch deletion.
- Every merge-gate exit code upstream defines, reproduced on Gitea with a test each.
- The approval flow: the pinned request, the `done` reply, the permission check, and telling a robot account from a person.
- A merge refused by branch protection ends as upstream's "blocked" outcome.

**Finish line:** a parity table lists every gate outcome and approval rule with a passing test on both code hosts.
**Proof:** the parity table, and a test showing a robot account cannot approve or merge its own pull request.
**Human gate:** safety-gate change. Both founders review before merge.

## Milestone 6: OpenCode lane backend

**Goal:** one lane runs headless on OpenCode with a model chosen by config.

- First, settle the version puzzle in "Fork Architecture", pin a version and record its non-interactive flags.
- Add the `OpenCode` class to `BACKENDS`, the config ladder, and the permission profile.
- Generalise the wave dispatcher to take a backend.
- Add a fake OpenCode for tests, the way upstream has a fake Codex.
- Re-test the "writes outside the repo" problem and record the result.
- List which guard hooks apply under OpenCode and which do not.

**Finish line:** the Codex suites still pass, and matching OpenCode suites pass against the fake.
**Proof:** suite output, the pinned version, the sandbox test result, the guard list.
**Human gate:** safety-relevant. Both founders review before merge.

## Milestone 7: Run loop, installer, onboarding

**Goal:** someone with only a shell, Gitea and OpenCode can install the pack and start a run.

- A scripted run loop: plan, claim, dispatch, reconcile, repeat.
- Installer and onboarding for the Gitea and OpenCode choices, including creating the status labels and checking the token.
- Update upstream's host doc and add a matching code-host doc. Upstream has a test that checks the host doc, so keep it passing.

**Finish line:** on a throwaway Gitea with fake agent lanes, a fresh install drains a three-card board to Done with no manual step except the simulated human approval.
**Proof:** the run log and final board listing.
**Human gate:** merge.

## Milestone 8: Lab end-to-end

**Goal:** the real thing works once on Pulsar's lab.

- Needs, from the Pulsar project: the services VM with Gitea, the LiteLLM gateway, the agent VM and container, and a robot account.
- Run three small cards on a throwaway repo with OpenCode using a cloud model through the gateway.
- Write the runbook `docs/setup/Fork Lab Setup.md` from what was actually done.
- The builder writes the steps and the checks. Alec runs them and pastes results back.

**Finish line:** three cards reach Done with real agent lanes, human approval in Gitea, and a merge through the gate.
**Proof:** card links, the cost of the run, time per card, every place a human had to step in.
**Human gate:** Alec runs it. The result goes to the Pulsar project as a report.

## Milestone 9: Local model trial

**Goal:** measure, on real hardware, whether a local model can run a lane.

- Parked until Pulsar's Phase 2 cards are installed.
- Repeat Milestone 8 with the gateway's fast alias pointing at the local model, on the cheapest tier only.
- Record tool-call failures, invalid lane results and bounce counts.

**Finish line:** a written verdict per lane: usable, usable with limits, or not usable, with the numbers behind it.
**Human gate:** the verdict goes to the Pulsar project. Adoption is decided there.

## Milestone 10: Release and move home

**Goal:** a versioned fork that lives on Pulsar's Gitea.

- Propose a version scheme that upstream's version tests accept. Write release notes.
- Mirror the repo to Gitea. From then on the fork can run on itself, with the working rules for doing so.
- Prepare, but do not send, the upstream offer for the OpenCode backend and the Gitea layer.

**Finish line:** a tagged release Alec created, and a mirror that passes the offline suite.
**Human gate:** Alec tags and publishes. The upstream offer and the public or private choice are founder decisions.

## Upstream sync

At the start of every milestone, check upstream for a new release. If there is one:

1. Merge it in its own pull request before any new work.
2. Regenerate the inventory from Milestone 1 and list new or changed `gh` commands.
3. Add any new command to the Gitea layer, or record it as unsupported with a reason.
