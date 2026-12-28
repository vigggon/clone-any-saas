# clone-any-saas

A plugin that takes coding agents through cloning a SaaS product, from an empty repository to a tested product.

| Step | Who | What happens |
|---|---|---|
| 1. Build a safe sandbox | you + `set-guardrails` | You make an empty account. Agents check it and fill it with made-up data. No production access, real customer data or secrets. |
| 2. Set the guardrails | `set-guardrails` | You decide what agents may do alone, what needs your yes and what is off limits. |
| 3. Document before you code | `document-any-product` | Every screen and feature is written down before any code. The clone is built and tested from this. |
| 4. Decide what to skip | `decide-what-to-skip` | What you don't need is written down with the reason, so nobody builds it. |
| 5. Build in parallel | `build-in-parallel` | Each agent has its own area and copy of the code, and starts with a failing test. The result is compared with the original. |
| 6. Test with personas | `find-fix-repeat` | New personas use the product like real people in every round. |
| 7. Repeat until it's quiet | `find-fix-repeat` | Fix, retest, change the personas. You choose when it stops. |
| 8. Test by hand | you | Click around and tell the agent what you find. It starts new rounds that focus on it. |

The `clone-any-saas` skill starts the process and knows the current step.

## Install

**Claude Code**

```
/plugin marketplace add vigggon/clone-any-saas
/plugin install clone-any-saas@clone-any-saas
```

**Codex**

```
codex plugin marketplace add vigggon/clone-any-saas
codex plugin add clone-any-saas@clone-any-saas
```

**Antigravity**

```
agy plugin install https://github.com/vigggon/clone-any-saas
```

**Cursor / Grok Build:** import `https://github.com/vigggon/clone-any-saas` from GitHub under plugins.

Then, in a new, empty git repository: `Clone <product> with clone-any-saas`

Needs Python 3.9 or newer, and Git Bash on Windows. Installing is only verified in Claude Code; please open an issue if it fails elsewhere.

## Hooks

Hooks connect the steps. They tell the agent which step it is on, enforce your rules, block product code before step 5 and lead on to the next skill. They do nothing in projects without a `.clone` folder.

They run in Claude Code, and in Codex once you trust them with `/hooks`. In Antigravity, Cursor and Grok Build the skills tell the agent to run the same script itself.

The rules catch mistakes, but they are not a wall. The sandbox is what really protects you.

## Before you use it

- **May you?** Check the product's terms, use your own account, and ship under your own name, logo and texts.
- **It costs a lot of tokens.** A large product takes many agents over days. The skills ask before the expensive parts.

`find-fix-repeat` is also a [plugin of its own](https://github.com/vigggon/find-fix-repeat), for products that already exist.

MIT licensed.
