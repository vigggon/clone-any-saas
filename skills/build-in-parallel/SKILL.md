---
name: build-in-parallel
description: Use when a documented product is to be built by several agents at the same time - splitting the work into areas, giving each agent its own copy of the code, and merging without collisions.
---

# Build in parallel

Step 5 of clone-any-saas. Each agent owns an area and has its own copy of the code. The feature list is the work queue; the specs say when something is right.

## 1. First alone, then together

Agree on the technology with the user, if they have not chosen it (away: propose, and wait). Then set up the checks before the first feature: formatter, linter, types, tests, a limit on file length, a scan for secrets. They run in a hook or in CI, and each has been seen failing once.

One agent builds the base: project setup, data model and migrations, sign-in, the shell with navigation, shared components, the test setup, **one feature all the way through** as the example the others copy, and the interfaces that more than one area needs, such as a route that two pages call. Splitting before that gives five versions of the same button.

Write the choices that everybody must share as short architecture decisions (stack, data access, errors, state, how live updates work). Compare the specs with the base before splitting: what does the plan assume that the code does differently? Correct the plan.

## 2. Split by files, not by features

3 areas for some twenty features, at most 6, each with the folders it owns and the feature ids it builds. Files everybody needs (routes, menu, translations, schema) are shared: add lines, never reorder or reformat. If two areas constantly change the same file, they are one area. Give all features of one spec to one agent where you can: documents collide as easily as code.

Reserve per agent before the start: a git worktree and branch, a database, ports, a range of migration numbers, a range of decision numbers. Otherwise two agents take the same next number. A fresh worktree has no installed packages.

## 3. The brief

Fresh agents know nothing. Each brief has:

```
You build <area> in <worktree>, branch <name>. Database <x>, ports <y>, migrations <from-to>.
You own: <folders>. Shared, add lines only: <files>.
Features: <ids>, all from docs/product. Read their specs and the evidence they cite before you write.
What was seen in the product decides looks and words, the spec decides behavior, the decisions decide structure.
Test first: write the test, see it fail, make it pass. Its name starts with the feature and criterion: "F-LBL-003 AC-2: ...".
Something the spec does not say: choose the simplest thing, write it in the spec's Open questions as a guess, go on.
Nothing on screen without a working function behind it. Features marked leave-out, and what a spec lists under Left out, are not built or shown.
Works in the running product, not only in its test: change its status in features/<area>.tsv to built. Only that word.
Run only the tests of what you touched, plus format, lint and types. Do not push.
Servers you start listen on 127.0.0.1 only, so that the firewall does not ask the user. Stop them and delete your scratch files. Something wrong in another area: report it, do not fix it.
Done by <time>; then stop and say what is left.
Report: features finished by id, test results in numbers, what you left and why, shared files you changed.
```

The usual gap is a feature that is written and tested but that nothing calls.

## 4. Merge

One branch at a time, the most depended-on first. After each merge: format, lint, types and the touched tests. After the last one: every test, and start the product and use one feature of every area. Agents tested against stand-ins for each other, so write the tests that cross areas now. Resolve a conflict by keeping both sides' intent and rerun both sides' tests. Then give out the next features, on worktrees brought up to date.

Tell the user after each wave how many features are built out of how many (`clone.py status` counts), and what is waiting on them. Remove the worktrees after the last one.

## 5. Compare with the original

Tests written from the documents cannot find what the documents missed. So give the clone and the original in the sandbox the same input, starting with the data in `.clone/test-data.md`, and compare what comes out: every API call with the same data, and every screen side by side in the same state. Use awkward input: empty, very long, other scripts, special characters, several time zones, wrong values. Script it, so that it can be repeated, and take out what must differ, such as ids and times. The original is only used within the rules.

Judge each difference: skipped on purpose, better in the clone (the user decides), or missed. A missed one goes into the spec first, then test and code. Write in `.clone/COMPARED.md` what was compared, how many answers were the same, and each open difference as `- [ ]`. If the original can no longer be used, compare with the evidence and say so there.

## 6. Finished

`clone.py status` lists every kept feature that is not built or that no test names, and what is open in the comparison (`clone.py set tests <folders>` if the tests are not in `tests`). A test that only carries the name proves nothing: commit, break the code on purpose in a few places in every area, and see that a test fails each time. Give the tests a time limit, for broken code can hang. When nothing is left: `clone.py next`.

`clone.py` is in `../clone-any-saas/scripts/`, seen from the folder of this file.
