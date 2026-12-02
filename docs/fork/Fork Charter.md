# Fork Charter

*What the super-board fork is for, what it includes and what it leaves out. Written November 26, 2026 against super-board v3.3.0 (last upstream commit October 29, 2026). Companion to "Fork Architecture" and "Build Plan".*

## Purpose

Pulsar wants AI agents to build its software while the founders write specs and review pull requests. Super-board already provides the board, the three lanes and the merge gate. It does not fit Pulsar's lab as shipped, because the lab keeps code on a self-hosted Gitea server, keeps the agent VM off the internet, and plans to move models onto local Intel GPUs.

The fork closes that gap. When it is done, the same board can run in three ways:

| Setup | Code host | Agent host | Models |
| --- | --- | --- | --- |
| Upstream default | GitHub | Claude Code | Claude |
| Upstream alternative | GitHub | Codex CLI | OpenAI |
| **New** | **Gitea** or GitHub | **OpenCode** | Anything behind the LiteLLM gateway: Claude, OpenAI or local |

## In scope

1. **Gitea as a code host.** Issues, labels, comments, pull requests, the pinned merge, the approval check and the board itself.
2. **OpenCode as an agent host.** A lane backend, a wave dispatcher, and a way to start a run without Claude Code.
3. **Model routing by config.** Each difficulty tier maps to a model name the board owner sets, normally a gateway alias.
4. **Installer, onboarding and setup checks** for the two additions.
5. **Tests and docs** for everything added.

## Out of scope

- Pulsar's own workflow add-ons: the Signal bridge, the acceptance-test lock, the reference library search tool. Those are decided in the Pulsar project and built after the fork works.
- Other code hosts (GitLab, Forgejo) and other agent hosts (Hermes).
- Changing how lanes judge work: evidence rules, confidence thresholds, merge policy defaults.
- Deploying anything. Upstream has no deploy step and the fork adds none.
- Making local models good at this work. The fork makes a local model usable. Whether a given model is reliable enough is measured in the last milestones, not promised.

## Definition of done

- A board on Gitea 1.27 or later moves a card from Ready to Done through build, QA and review with the OpenCode host, using a model reached through LiteLLM.
- The same repo's upstream test suite passes unchanged, and GitHub with Claude Code or Codex behaves as before.
- Every merge-gate outcome and every approval rule has a test on both code hosts.
- A setup runbook exists that Alec can follow on the lab server.

## Upstream policy

- **Stay mergeable.** Prefer new files and small hooks into existing ones over edits spread across many files.
- **Sync on a schedule.** Check upstream for a new release at the start of every milestone. Merge it before starting new work, in its own pull request.
- **Keep upstreamable work separable.** The OpenCode backend and the Gitea layer each stay in their own commits so they can be offered upstream. Upstream's host doc already lists OpenCode as "not supported yet", so that part may be welcome.
- **Offering work upstream is Alec's decision,** made at the last milestone.

## Licence

- Upstream is MIT, copyright Eric Tech. MIT permits private and commercial forks. The copyright notice and licence text must stay in every copy.
- The fork also installs third-party skill packs that upstream fetches from other authors. Check each pack's licence before copying it into the fork.
- If the fork is ever published, pick a name that does not suggest it is the official project.
- This is information, not legal advice. Ask the startup attorney before publishing or selling anything built on it.

## Where it lives

- **During the build:** a fork on GitHub. The build sessions attach to it there, and upstream sync is simplest there.
- **After the last milestone:** mirrored to Pulsar's Gitea, where it can run on itself.
- The repo never holds Pulsar secrets, customer data or lab addresses beyond placeholders.

## Limits to be honest about

- **It will not be fully hands-off.** Humans merge every pull request, and two milestones need the lab server.
- **Phase 1 has no local model that can code.** Pulsar's local models today are 12B and 9B utility models. The local-model trial waits for the Phase 2 cards (planned Q1 2027).
- **OpenCode's sandbox is weaker than upstream wants.** Upstream recorded that OpenCode v2.0.22 did not enforce its own "no writes outside the repo" setting. Unattended OpenCode runs are allowed only inside the lab's isolated agent VM and container.
- **Cost and duration are not estimated here.** Long high-effort build sessions use a lot of plan or API budget. The first milestone report should say what it used so the rest can be budgeted.

## Decisions still open for the founders

- The fork's name, and whether the GitHub repo is private or public.
- Whether Pulsar adopts the fork for the CRM. That is decided in the Pulsar project after the lab test.
- Whether to offer the OpenCode backend and Gitea layer upstream.
- A usage budget per milestone.
