---
name: document-any-product
description: Use when an existing product, app or service must be documented completely enough to build it or test it from the documents - before a clone or rewrite, when a system has no documentation, or when asked to map, spec or inventory every feature of a product.
---

# Document any product

Step 3 of clone-any-saas; also works alone. The documents do two jobs: people build from them without seeing the product, and later the build is tested against them. So every claim must be findable, and what is missing must be visible.

Agents already describe screens well. What goes wrong is this:

| Goes wrong | What this skill does about it |
|---|---|
| "About 90% complete" is a feeling | every screen is a row in a list; the script counts what nobody opened |
| "Observed unless marked" covers a whole page, and some of it was never tried | every criterion names its own evidence |
| The writer checks their own text | another agent tries to refute it |
| The product's oddities are quietly improved | what it does is written down; what to change is a separate decision |
| Prose that cannot be handed out, skipped or tested | features with ids, used by every later step |

## Before you start

- **Where may you click?** Use `.clone/SANDBOX.md` and `.clone/rules.json` if they exist (skill set-guardrails). Otherwise settle it with the user: which account, what may be changed, what is off limits. The user signs in, not you.
- **How deep?** Say what it costs: one agent per area, plus reviewers, and hours for a large product. Offer to do one area first. If the time runs out, leave the rest as `todo` and say so with the script's numbers; do not make it look finished.
- **Which version and plan** of the product. Write it down with the date. The public documentation often describes a newer version than the one in front of you.

`<this folder>` is the folder that holds this file; the documents live in `docs/product`. The top of the script describes the lists.

```
python <this folder>/scripts/check.py --dir docs/product init
python <this folder>/scripts/check.py --dir docs/product check          all the time
python <this folder>/scripts/check.py --dir docs/product check --done   the work ends when this passes
```

## 1. List every surface

A surface is anything a person or program can meet: page, tab, dialog, menu, settings page, mail it sends, API group, command, file it exports. Put each in `surfaces.tsv` as `todo` **before** describing any of them. Collect from all of these, because each one misses something:

- every link and menu, followed until nothing new appears
- the command menu, the keyboard shortcut list, the settings search
- the public help, the changelog, the API description or schema
- what appears only in a state: empty, filled, loading, failed, offline, first visit, no permission

Fill the product with sample data that you generate yourself (set-guardrails says how, under "Fill the sandbox"). An empty product hides half its controls. Record the empty states before you do.

## 2. Record what is there

One folder per surface: `evidence/<surface>/` with `record.md` and a screenshot. A surface without a screen (command, API, mail, protocol) gets the exact input and output instead. Generate tables of API fields and options from the product's own schema or help text. Let a script dump the visible texts, sizes and colors, and open every menu and dropdown; prose from memory loses labels and defaults. The script clicks only what is on its list of allowed controls.

Record: address, every control with its exact label, options and default, what each one did when used, the texts of messages and errors, keyboard shortcuts, and the look at desktop and phone width.

Then play through what a page view cannot show, in `evidence/scenarios/`: create, change, undo, delete, restore; two windows open at once; as each role you have; wrong and very long input; time zones and day limits. Write steps and results.

Public documentation goes to `evidence/public/` in your own words with the address. Never copy it.

- **The script saved a page?** Look at the first screenshots. A sign-in page or a half-loaded one looks like success to a script.
- **No error where one belongs?** Browser tools close alert boxes silently: make the script record them.
- **It needs another setup?** Start one if you can (another configuration, a second account, a local test server). Only then skip it.
- **Skipped** always has a reason, such as "needs a paid plan". "No time" is not a reason; that is `todo`.
- **Real people's names and addresses** are replaced before anything is committed, also in screenshots.

## 3. List the features

`features/<area>.tsv`, one file per area so that agents do not collide. A feature is something a person can want or do without, such as "Rename a label from its menu". Give each an id (`F-LBL-004`), its sources and a priority: must, should, could. If it was not seen and not documented, it is not a feature. If you believe it must exist, it is an open question.

Every recorded surface must be used by a feature. When `check` says that one is not, either you missed a feature or the surface has nothing on it.

If the user already knows what they do not want, mark it `leave-out` with their reason and write no spec for it.

## 4. Write the specs

`specs/<area>/<nn>-<topic>.md`, from [spec-template.md](spec-template.md). The area's name is the same in `surfaces.tsv`, `features/`, `specs/` and `reviews/`. One agent per area, and give each the same template and rules. Every criterion is one testable sentence and ends with how it is known:

```
- **AC-1** Given three selected rows When Delete is pressed Then they are gone at once, without a question (seen: evidence/scenarios/delete.md)
- **AC-2** Given an owner When they archive a label Then it stays on old items (docs: evidence/public/labels.md)
- **AC-3** Given two people saving at once Then the last one wins (guess: nobody tried it)
```

- **seen**: somebody did exactly this and the file says what happened. Seeing the menu entry "Archive" is not seeing what Archive does.
- **docs**: the product's own documentation says so.
- **guess**: neither. Allowed, but honest, and also listed under Open questions.

Write what the product does, also when it is odd or wrong. Suggestions to do better go to `DECISIONS.md` as questions for the user, never into a criterion.

When sources disagree, what was seen beats the documentation; note both.

## 5. Let somebody else refute it

`check` sees that the evidence exists, not that it says the same as the criterion. In one trial it passed with 0 problems while seven criteria were wrong. Only a reader finds that.

For each area, a fresh agent that wrote none of it gets the specs, the evidence and the sandbox, and this task: *for every criterion, open the evidence it cites and decide whether it says that much. Then repeat in the product those you can. Open the screenshots and look for controls that no spec mentions.* Give each reviewer their own copy of the product, or say what each may change. It writes `reviews/<area>.md` with counts and changes: supported, says more than the evidence, not supported, contradicted.

Expect many that say too much. In one review of 180 criteria, 69 did, mostly because a button had been seen but never pressed. Each is tried now, or changed to `docs` or `guess`. The reviewer looks at the changed ones once more: corrections bring new mistakes. Then run `check.py ... reviewed <area>`, which moves the features on. A criterion that changes later is reported until it has been looked at again. If you have no other agents, do the review in a new session and say that it is weaker.

## 6. Finish

`check --done` passes. Then take `sample 20` and check those by hand against the product. If more than one is wrong, the review of that area is not finished.

Tell the user, with the script's numbers and not an estimate: surfaces recorded and skipped, features, criteria seen, from documentation and guessed, what the review changed, and the open questions that need them.

In a clone, `python <this folder>/../clone-any-saas/scripts/clone.py next` leads on to decide-what-to-skip.
