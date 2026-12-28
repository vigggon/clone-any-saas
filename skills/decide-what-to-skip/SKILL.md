---
name: decide-what-to-skip
description: Use when a product has been documented and the user has to decide which features a clone leaves out, or when an agent wants to build something that nobody decided on.
---

# Decide what to skip

Step 4 of clone-any-saas. What is not written down as skipped gets built: agents see it in the documents and assume it was forgotten.

## 1. Know what the clone is for

Ask who uses it and what for, if you do not know; that decides most of the list. Write their conditions down as rules, such as "contacts nothing on the internet". A rule also decides about features they never mentioned.

## 2. Propose, by group

Look first at what clones rarely need: billing and plans, the vendor's own marketing and onboarding, AI features, single sign-on, integrations with niche services, administration for thousands of people, anything that contacts other servers, and settings that only serve something you skip.

Give the user one table: group, number of features, what a person loses, what it saves, your recommendation. Say plainly when something is part of the product's core. "It is hard" is never the reason.

Turn every assumption about how they work into a question ("Do your programs log in when they send mail?"), and add the questions from `DECISIONS.md` that the skips do not settle.

## 3. Follow each skip to its ends

- **Half wanted?** Split the feature: the wanted half keeps its id, the other gets a new one.
- **Where else does it show?** Skipping "customers" also means no customer filter, column, menu entry, API field and import. A button for something that does not exist is worse than no button.
- **Hold the user's rules against what stays.** "Contacts nothing on the internet" also hits pictures in a mail and a check for new versions.

## 4. Write it where the builders read

Builders read the specs, not the list. In all three places:

1. **The feature list:** priority `leave-out` and a reason. Quote the user where they said it; otherwise write that it is your suggestion.
2. **Every spec that stays but loses something:** under "Left out", which criteria, buttons, columns, fields, routes and options are not built, and one line at the top that points there. Leave the criteria themselves alone: they describe the original.
3. **The project's agent instructions** (`CLAUDE.md` or `AGENTS.md`): "Features marked leave-out are not built, not stubbed and not shown. What a spec lists under Left out counts over the rest of the spec."

Every feature that stays gets built, also a `could`; it only comes last. "Later" is not a decision.

## 5. Get the yes

Until the user has agreed, the list is marked as a proposal in the agent instructions, and nothing is built. If they are away, leave one message with the table and the questions, and stop. After their yes: remove the mark everywhere, also in the specs and in `DECISIONS.md`, or a builder stops there; `clone.py approve skip`, then `next`.

If the user changes their mind while building, change the lists first, then the code. If an agent finds something that is in neither list, it was never documented: record it and ask, do not build it.

`clone.py` is in `../clone-any-saas/scripts/`, seen from the folder of this file.
