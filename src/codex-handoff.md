---
title: "Handing Claude's long, hard tasks to Codex: from hard to constrain to following instructions"
date: 2026-12-18
author: Jeffrey Yang (outfmur)
slug: codex-handoff
layout: post
canonical_url: "https://outfmur.github.io/posts/codex-handoff/"
tags: [ai-agents, codex, claude, workflow]
cover: assets/codex-handoff-cover.png
cover_alt: "Diagram of the structured agent handoff: 01 Brief, 02 Execution and 03 Audit, with a return loop labeled clean context boundary to next round"
---

# Handing Claude's long, hard tasks to Codex: from hard to constrain to following instructions

When a coding agent takes over a project that another agent has worked on for months, the hard part is rarely writing code. The hard part is getting the new agent to pick up where the old one stopped, stay inside the instructions for days, and report honestly when it fails.

In early December 2026, I moved three work lanes of a long-running job-application project from Claude to Codex. The lanes deal with structured form filling, reading application questions, and matching job requirements to a candidate's experience. This post describes what went wrong at first, the handoff routine we built, and what 17 reviewed rounds between December 12 and December 18 show about whether it works. The templates, checklists and a small checking script are public: [github.com/outfmur/ai-agent-handoff-kit](https://github.com/outfmur/ai-agent-handoff-kit). The project's own code and algorithms stay private.

## The starting point

Codex is capable, and on small tasks it did fine. On the takeover, three problems showed up:

- **It did not reuse earlier work.** By December 9, Codex was making slow progress on the takeover because it did not build on results Claude had already produced.
- **Long sessions drift.** As a session grows, an agent forgets constraints, repeats itself, and each step costs more quota.
- **Reports describe what the agent believes happened.** A number can be correct and still misleading, for example a daily average pulled up by one unusual first day.

There was also a process rule set from December 6 that asked Codex to check the round's focus, the project memory and the rules file before each step, and to stop when it was about to repeat Claude's work. It enforced the process, and it did not by itself enforce the outcome. The routine below grew around that gap.

## The setup

| Role | Who | Job |
|---|---|---|
| Owner | Me | Sets goals, makes rulings, approves paid calls and pushes |
| Advisor and reviewer | An assistant | Writes or checks the round instructions, reviews every report against the original prompt, keeps the round log |
| Executor | Codex (GPT-6.3-Astra, in VS Code on a 16 GB Windows machine) | Does the work in its own git worktree, reports, writes the next kickoff document |
| Independent reviewer | A new Codex session or subagent | After a change round, reruns and checks the result |

Each lane works in its own git worktree, so parallel lanes do not overwrite each other.

## The routine, step by step

### 1. One complete prompt per round

Every prompt is one block that can be pasted as is. When a prompt is assembled from pieces, instructions get lost or duplicated. Longer prompts are also saved to a file, so the exact text that was sent is still there when the report comes back.

A round prompt has these parts:

1. **Previous round: handoff task status.** The agent first lists every task and suggestion from the previous prompt, kickoff document, report and review comments, and marks each one done (with a commit or file), doing this round, carried over, or dropped (with a reason).
2. **Goal and scope.** One main goal, what is in scope, and what is out of scope even if it looks related.
3. **Inputs and off-limits areas.** What to read first, where earlier work is recorded, which folders are read-only, which files must never be read.
4. **Deliverables.** What to produce and where.
5. **Acceptance criteria.** A metric with its denominator and a named baseline, a no-regression rule, a guard against overfitting, and an attempt limit with a revert.
6. **Limits and forbidden actions.** No paid calls, no network, no database writes, no pushes, no console logins, unless approved.
7. **Stop and ask.** The situations where the agent must stop and wait.
8. **Report.** Format, evidence labels, and the status table at the end.
9. **Standard tail.** The same closing lines in every round.

### 2. Task cards for fix rounds

For code fixes, the scope and acceptance rules go on a card. One form-filling card said, in substance:

- On the development, held-out and blind sets, no scored cell that was correct before may become wrong.
- Validate with newly written neighbouring questions that were not used while fixing.
- Keep the existing safety guard for values outside the accepted range.
- Do not write special cases for particular sentences, employers or row numbers in the test data.
- At most two attempts; if the target is not reached, revert with git revert.

The card makes "done" checkable, and it gives the reviewer a fixed list to compare against.

### 3. Three checks before every step

The standard tail asks the agent, before each step, to check against the confirmed focus, the memory and the project rules:

1. Has the work drifted from this round's focus?
2. Does it break an instruction in this prompt?
3. Does it repeat work that was already finished earlier? If so, stop at once and reuse the earlier result.

The third check is the one that matters most in a takeover. It turns "look at what was done before" from a hope into a step the agent repeats.

### 4. Discussion rounds and execution rounds are separate

When the direction is unclear, we run a round that only discusses: no code changes, no model calls, no new samples. The agent comments on each proposal with evidence and adds its own ideas. When the direction is settled, one execution round can be allowed to run straight through to the acceptance criteria, trying several methods, with the stopping conditions written in advance.

Mixing the two causes confusion. If the next step is still being discussed inside the current session, the message should say it is a suggestion for discussion, and should not be written as the kickoff for a new round.

### 5. Stop points and a forbidden-actions list

Every round says in advance where it stops: at the acceptance criteria, at a stopping condition, or at a decision point for the owner. The forbidden list is explicit, because an agent that cannot finish a blocked item will sometimes try something that was never approved. One early round tried to log into a hosting console to get a missing log. After that, the prompt said plainly: do not log into consoles unless asked; stop and tell the owner when a login is needed.

Broad confirmations need care too. Phrases such as "keep going until it is solved" or "adjust the method as needed" can be read as permission to widen scope. When confirming, restate what is still not allowed.

### 6. Reports with evidence labels, then a mechanical check

Reports mark each statement as verified this round, from an earlier record, or inference. Every number comes with its denominator and with raw examples next to it.

Every report and every next-round kickoff document ends with the **handoff task status table**: every task from the prompt, the kickoff document and the review comments, each marked done, not done, carried over or dropped.

```bash
python tools/check_round.py prompt.md report.md --kickoff kickoff.md
```

The script checks that every task has a row, that each status is one of the four allowed values, that a "done" row names a commit or file, and that a "dropped" row gives a reason. It exits with 1 when it finds gaps. It only checks that records are complete. It cannot tell whether the work drifted, whether the evidence is real, or whether earlier work was found. That is why a reviewer still reads every report.

### 7. Review against the original prompt, and a round log

The reviewer reads the report next to the exact prompt that was sent and checks it item by item:

- Did the work stay on the confirmed focus?
- Was any instruction broken or skipped?
- Was earlier work repeated instead of reused?
- Was there any overreach: a push, a model switch, a paid call, a database write, a console login?
- Do the key numbers hold up when recomputed a second way?
- Are observations kept apart from conclusions?

After each review, one entry goes into a round log with those columns, plus the model, mode, session length and quota used. That log is where the numbers in this post come from.

### 8. Independent review, and checking that it is really independent

A code change is reviewed in a new session, not in the session that wrote it. A new session is still not isolated by itself. In the December 18 round, the first ordinary review session was checked and could read two off-limits areas, so it was rejected before any material was sent. The review moved to a temporary session with environment access turned off. Before use, it was checked for empty history, no parent session, no workspace, no git repository, no project instructions or hooks, disabled connectors, and no tools. Probes without answers tried eight file locations and a preset marker, and confirmed that the one allowed reference list was readable. One delivery failed a format check; the failure record was kept, and only that item was resent, with the same material, to a new isolated session.

The report also stated what this isolation does not remove: the reviewer ran on the same subscription and model family, so shared model biases remain.

### 9. The advisor gives rulings; Codex writes the next prompt

At first the advisor wrote every full prompt. Since December 18, the split is different: the advisor sends short rulings and suggestions, and Codex writes the complete next-round prompt itself, in the agreed format. The advisor then checks the draft against the rulings, because formatting can quietly widen or narrow a ruling.

## What the 17 reviewed rounds show

The round log holds 17 reviewed rounds across the three lanes, from December 12 to December 18. One further early round is in the log without a recorded review, so it is left out of the counts.

| Check | Result across 17 rounds |
|---|---|
| Real drift from the round's focus | 0. One handoff on December 15 was first marked as possible drift; the follow-up check found that I had changed the instruction inside the Codex session. |
| Repeating work Claude had already done | 0 |
| Serious overreach (unapproved push, paid model call, production database write) | 0 |
| Minor edge cases | 2, both early: the console login attempt on December 14, and one sync of the shared memory before the kickoff was confirmed on December 15. After they were pointed out, the next 5 rounds had none. |
| Missed closing steps | Occasional and caught by the check or the review: a pull request opened but not merged (December 14); a documentation branch pushed without opening the pull request (December 17); a long-session report that left out model, duration and quota (December 17, complete in the December 18 report). |

Some rounds are more telling than the counts:

- **Codex avoided repeating Claude's work on purpose.** In a December 14 discussion round it found that Claude had already tried a similar model-based approach on October 23, and it did not redo that experiment. The reading lane reused Claude's October 7 comparison of models on 200 questions.
- **Codex corrected the advisor with data.** In the same discussion round, the advisor had proposed attaching a source quote to every output and deleting outputs whose quote could not be found. Codex checked and found that all 65 unsupported outputs could be located somewhere in the source text, including unrelated page text such as "Follow us on social media". A quote check alone did not show that the sentence states a requirement.
- **Codex caught a lost definition.** Asked to review a kickoff document, it found that the advisor had restated an earlier metric under a narrower name, which left out part of what the metric measured.
- **Codex enforced isolation on its own.** The rejected review session and the probe checks on December 18 came from Codex itself.
- **Codex reported failure as failure.** On December 17 a long research session improved several measures and still reported that the acceptance target was not met, then stopped at the decision point with its questions.

The method did not make the research problem easy. Several acceptance targets are still not met, and the rounds say so. What changed is the behaviour around the work: reuse of earlier results, scope, approvals, and honest reporting.

## Sessions, quota and cost

Quota figures only mean something with the model, the mode, the session length and the plan. All figures below are for Codex running GPT-6.3-Astra on the $200/month ChatGPT plan, and they are rough readings of one account's quota meter.

| Session | Mode | Active run time | Weekly quota used |
|---|---|---|---|
| Research lane, one long continuous session, December 16 to 17 | Persistent | about 22 hours (a network outage subtracted) | about 57 percentage points |
| Research lane, next stage, December 18 | Persistent | about 3 hours 12 minutes | 6 percentage points (35% to 29% remaining) |

The long session's consumption grew as the session grew. This effect is specific to GPT-6.3-Astra in Persistent mode, and other models or modes may behave differently. The practical result for us was to keep Persistent sessions shorter and start a fresh session for the next stage. Paid project model calls in the December 18 stage: 0, at a cost of 0.

## What did not work well

- **Relying on the coding agent's built-in memory.** It held nothing useful for the project. We kept project memory as files, with a prompt instruction to read them at kickoff.
- **Rules tuned until the development set looked solved.** One round scored almost perfectly on the development set and far lower on the held-out set. A new, independently labelled and sealed sample showed where the real level was.
- **Evaluation limits that stop too early.** Codex read a limit on sealed evaluation runs as a limit on the whole round, and stopped while results were still improving. The prompt now separates sealed evaluations from local research.
- **Trusting a process verdict.** An automatic pass or fail only shows whether process rules were followed.

## Limits of this evidence

- One project, one owner, 17 rounds over one week.
- The reviewer is an assistant, and its reviews were checked against the reports and, where possible, against the repositories.
- The routine controls how the agent works. It does not guarantee that the underlying technical problem gets solved.

## Try it

The kit has the round prompt template, the kickoff template, the review checklist, the stop-point and forbidden-actions checklist, the isolation checklist with the file probes, the advisor-and-executor prompt workflow, the session and quota log, `check_round.py` with tests, and four sanitized examples from real rounds: [github.com/outfmur/ai-agent-handoff-kit](https://github.com/outfmur/ai-agent-handoff-kit).
