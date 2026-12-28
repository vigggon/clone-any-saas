---
name: clone-any-saas
description: Use when asked to clone, rebuild or replace an existing SaaS product or app with coding agents, to continue such a clone, or to ask what comes next in it.
---

# Clone any SaaS

Eight steps, one skill each. A small script knows the step, what ends it and which skill comes next.

| Step | Skill | It ends when |
|---|---|---|
| 1 Build a safe sandbox | set-guardrails | the sandbox is described and the user approved it |
| 2 Set the guardrails | set-guardrails | the rules are written and the user approved them |
| 3 Document before you code | document-any-product | every screen is recorded or skipped with a reason, every feature has a reviewed spec |
| 4 Decide what to skip | decide-what-to-skip | the user approved the list |
| 5 Build in parallel | build-in-parallel | every kept feature is built, a test names it, and the clone was compared with the original |
| 6 Test with personas | find-fix-repeat | together with step 7 |
| 7 Repeat until it is quiet | find-fix-repeat | the user's stop rule is met |
| 8 Test by hand | this one, below | the user says it is good |

## Start or go on

`<this folder>` is the folder that holds this file.

Run `python <this folder>/scripts/clone.py` with one of these, in the clone's own, empty git repository:

| Command | What it does |
|---|---|
| `start` | makes `.clone/` with the first step and default rules |
| `status` | where it stands and what is left |
| `next` | goes to the next step; refuses while something is left |
| `approve sandbox` | records the user's yes; also `guardrails`, `skip`, `manual` |
| `set areas board` | steps 3 to 5 for this area only; `set areas all` ends that |

1. Run `status`; if there is no clone here, run `start`.
2. Use the skill it names. Come back when `status` says "finished", and run `next`.
3. Commit `.clone/` with the work.

Ask two things with the first questions: what the clone is for, and whether they may do this (their own account, the product's terms, and their own name, logo and texts in what they ship). If they are unsure about the terms, say that this is for them to settle.

**Approval.** Run `approve` only after the user has seen that step's result and said yes in their own words. A yes to one step is not a yes to the next, and "get as far as you can" is not a yes to any. In a tool without the hooks nothing but you guards this.

**The user is away.** Prepare what needs no yes, such as a draft of the rules, marked as a proposal. Then stop, and leave one message with every question in it.

**They want to see something early.** Documenting a whole product takes long, so say so at the start and offer one area first: `set areas board`, and steps 3 to 5 cover that area only. When it is built, run `back document`, set the next area and go round again; the skip list is agreed for each area. Steps 6 to 8 come when the areas the user wants are there.

## What the hooks do

In Claude Code and Codex the plugin's hooks run by themselves:
- **Session start:** says which step this is and which skill to use.
- **Before a tool runs:** blocks what `.clone/rules.json` never allows, asks the user where it says ask, and blocks files outside the documents before step 5. It does not see what a shell command writes: that part is on you.
- **When you stop:** if the step is finished, sends you on to the next one, once.

When a hook blocks something, do not look for another way to do the same thing. Tell the user what was blocked and why. In a tool without these hooks, run `status` at the start of every session and keep to `.clone/rules.json` yourself.

## Step 8: the user tests by hand

You cannot do this step. Start the product for the user, give them the address and a test account, and suggest three places where the testers found most. Ask them to click around and tell you everything that feels wrong, also when they cannot say why.

Then turn what they found into new rounds:
1. Write each finding down as they said it and find the **kind** of problem behind it: "the date was wrong after midnight" is about time zones everywhere, not one date.
2. Run `clone.py back test`. It asks for as many new clean rounds as the stop rule says.
3. In find-fix-repeat, put the findings in the next round's `summary` and write personas who live with that kind of problem.

If a finding shows that the documents were wrong, correct them first. When the user finds nothing more, run `approve manual` and `next`.
