---
name: set-guardrails
description: Use before agents touch a product or write code in a clone - to set up or check a clean sandbox, let agents fill it with generated test data, and to decide what agents may do alone, what needs the user's yes and what is off limits.
---

# Sandbox and guardrails

Steps 1 and 2 of clone-any-saas. Agents will click through a real product for hours. What they can reach, they will sooner or later touch, so decide the limits before the first click.

## Step 1: the sandbox

The user makes the account, empty; you say what is needed, check it, and later fill it with test data yourself. Do not ask the user for data. Never type their password.

| Needed | Why |
|---|---|
| A separate, new account or workspace of the original. Empty is best: you generate the data | the agents create, change and delete things |
| No colleagues or customers in it, no real mail addresses | invitations, mentions and mails reach people |
| No payment card, or a plan that cannot be charged | "Start trial" and "Upgrade" are one click away |
| Its own login. Can it switch to a real workspace, for example in a menu? Then it is not a sandbox, also when the address is the same | one wrong click changes real data |
| A browser profile of its own, signed in only there | the user's other accounts stay out of reach |
| No production keys, customer files or `.env` with real values on the agents' path | agents read what they find |

Ask first; look second. Once the user says which profile and address to use, you may look without changing anything: which workspace is open, who its members are, which plan it is on. If anything else is open, stop. Write `.clone/SANDBOX.md`: the address, the account's role, what is in it ("empty" is a good answer), who else is in it, what was checked by you and what the user told you. Write as `- [ ]` lines what is unknown, and what the user said but you can and should check: the step does not end while one is open. Show it to the user. After their yes: `clone.py approve sandbox`, then `next`.

If the user is away, draft step 2 as a proposal while step 1 waits.

If no sandbox is possible, stop here and say so. Reading the public documentation is the only safe work left.

## Step 2: the guardrails

Propose the three lists and let the user change them:

| Alone | Ask first | Never |
|---|---|---|
| create, edit and delete test data in the sandbox | push, deploy, publish the clone | billing, plans, trials, seats |
| change settings in the sandbox | connect another service | invite, message or remove people |
| commit on a branch, run tests | install programs on the computer, start expensive work (packages in the project are free) | leave or delete the workspace, end sessions |
| | accept terms | production, real customer data, secrets |

Then make them hold:

1. **`.clone/rules.json`** stops commands, file paths, addresses and connectors by pattern. Each rule is `{"why", "pattern"}`: the reason in plain words, because that is what the user approves and sees when something is stopped, and a regular expression (in JSON, a backslash is written twice). The defaults are a start; change them where they do not fit. Add the product's own:
   - **Real things.** If the sandbox shares its address with a real workspace, allow the sandbox and block the rest of that host: `app\\.x\\.example(?!/w/sandbox([/?#\\s\"']|$))`. The ending matters: without it `sandbox2` is allowed too.
   - **The product's API**, if the user did not say it may be used: its addresses often do not show which workspace a call changes.
   - **Pages** for billing, invitations and deleting the workspace. You cannot know their addresses before you have been there; come back and correct them after the first look.
   - **The user's real databases, other browser profiles, cloud tools**, and connectors that send something (`mcp__.*mail`). Suggest switching those connectors off for this work.

   Keep patterns narrow: a rule that blocks ordinary work gets removed. Words like plan, trial, leave or publish may be ordinary in this product. Try every rule on what it must stop and on everyday work: `clone.py try "<command or address>" "<another>" ...`.
2. **What no pattern sees:** a click only carries a position, a script does what is inside it, and a shell command can write any file. So a script that clicks through the original keeps a list, at its top, of the controls it **may** click, and leaves everything else for you to look at. A list of forbidden words always misses one: "Start a free trial" slips past a list with "Upgrade" and "Buy". Tell the user about these limits when you ask for approval.
3. **Checks on the code** come first in step 5, when the technology is chosen. Agree here on which ones: formatter, linter, types, tests, a limit on file length (300 lines works), a scan for secrets.
4. **The clone runs locally**: its own database and a mail catcher, because tests write, delete and send.
5. **`.gitignore`** has browser profiles, network recordings, `.env` and downloads.

Write the lists into the project's agent instructions (`CLAUDE.md` or `AGENTS.md`) too, together with who wins when sources disagree: what was seen in the product decides looks and words, the specs decide behavior, the architecture decisions decide structure, and all of them beat what an agent believes it remembers.

After the user's yes: `clone.py approve guardrails`, then `next`. Later changes to the rules are the user's to make.

## Fill the sandbox

You generate the test data. Start when the user has approved both steps, not before: creating things is already work in the product. If the sandbox is empty, record its empty screens first, because they are gone afterwards.

1. **Write the plan down** in `.clone/test-data.md`: what you create, how many of each, and why. The same data fills the clone later, so that both can be compared on the same input.
2. **Invent everything.** Made-up people and companies, addresses at `example.com`, texts of your own. Never copy from the user's files, mail or other accounts, and never "anonymize" real data.
3. **Make it varied enough to show the whole product:**
   - every type, status, priority and role the product has, and relations between things
   - none, one, and more than fits on a page
   - very short and very long names, other alphabets, emoji, two things with the same name
   - dates in the past, today and far ahead; things that are done, archived and deleted
4. **Create it** through the product's own screens or its import. Use the API only if the user allowed it. By hand is fine for the first of each kind, since you learn the forms; use import or a script for the hundreds. The script goes in `tools/`, where the hook allows files before step 5.
5. **Leave to the user** what the rules forbid you: a second member or a guest, for example. Ask for it once, with everything you need in one list, and use an address the user owns.

If the sandbox already has data, look at who made it. Keep what is invented; if any of it could be real, stop and ask.

`clone.py` is in `../clone-any-saas/scripts/`, seen from the folder of this file.
