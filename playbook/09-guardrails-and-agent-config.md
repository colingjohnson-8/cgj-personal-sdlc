# 09 — Guardrails & Agent Config

An agent follows instructions most of the time. Guardrails handle the rest. This chapter separates **enforced** guardrails (deterministic; the agent can't skip them) from **cooperative** ones (instructions it usually follows), and says which to use when.

A worked example for one harness lives in [`examples/claude-code/`](examples/claude-code/README.md). The concepts apply to any agent that supports permission rules and pre-execution hooks.

## 1. Cooperative vs enforced

| | Cooperative | Enforced |
|---|---|---|
| **Form** | Instructions file (`AGENTS.md`, `CLAUDE.md`, a system prompt), checklists, conventions | Permission rules, pre-execution hooks, git hooks, branch protection, CI gates |
| **Fails when** | Context gets long, instructions conflict, the agent rationalizes | Rarely; it's code |
| **Use for** | Judgment, style, process, explaining *why* | Anything catastrophic, irreversible, or security-relevant |

**Rule:** if breaking a rule once would be a disaster (deleting a home directory, pushing to `main`, leaking a credential), enforce it. Don't rely on instructions. Be honest in your docs about which rules are which; a "rule" that is really a suggestion breeds false confidence.

## 2. Permission model: deny > ask > allow

Most agent harnesses evaluate tool permissions in three lists:

- **deny:** never allowed. Checked first; it wins over everything.
- **ask:** pause for a human.
- **allow:** proceed without asking.

**The trap: a broad `ask` beats a specific `allow`.** If `ask` contains `rm -rf *` and `allow` contains `rm -rf /tmp/scratch/*`, many harnesses still prompt for the scratch delete. Precedence goes by list, not by specificity, so the narrow allow never takes effect. Design around it:

- Put catastrophic targets in **deny** (precise patterns: `/`, `~`, `$HOME`, the repo root).
- Put the blessed scratch path in **allow**.
- Leave the middle to the harness's default judgment or an explicit narrow `ask`, never a broad one.

### What to deny

- **Catastrophic deletes:** `rm -rf` of `/`, `~`, `$HOME`, `/Users` or `/home`, the repo root.
- **Privilege and disk tools:** `sudo`, `dd`, `mkfs`, `chmod 777`.
- **Secret reads:** `.env*`, private keys (`*.pem`, `id_rsa*`), `~/.ssh/**`, cloud credential directories (`~/.aws/**`, `~/.config/gcloud/**`), `~/.kube/config`, `~/.docker/config.json`, `.netrc`, `.npmrc`, infrastructure state and variable files (`*.tfstate`, `*.tfvars`).
- **Large generated directories** (dependency folders, build output). These aren't dangerous, but reading them wastes context.

### What to allow

- Read-only tools and read-only git commands (`status`, `log`, `diff`, `show`).
- Cleanup inside **one** blessed scratch directory (e.g. `/tmp/<agent>-scratch/`).

### What to ask

- Destructive data operations (drop, truncate, bulk delete), deploys to shared environments, anything outward-facing (sending messages, publishing).

## 3. Pre-execution blocking hooks

A hook that inspects each command *before* it runs, and blocks it deterministically:

- Force-push to a protected branch.
- `rm -rf` on a catastrophic target.
- SQL `DELETE` or `UPDATE` without a `WHERE` clause; `DROP TABLE` or `DROP DATABASE`.
- A hardcoded credential pattern in a command or file write.

Design notes:

- **Exit with a reason** the agent can read ("blocked: force-push to main"), so it can change course rather than retry.
- **Skip output-only commands** (`echo`, `printf`, heredocs written to a docs file) to avoid false positives on text that merely *mentions* a dangerous command.
- **Keep the patterns few and precise.** A noisy blocker gets disabled.

Example: [`examples/claude-code/hooks/block-destructive.py`](examples/claude-code/hooks/block-destructive.py).

## 4. Advisory lint hooks

A softer hook runs *after* each file write and reports findings back to the agent. Use it for known traps that take judgment to fix:

- **It can't undo the write.** A post-write hook (Claude Code's `PostToolUse`) runs once the file is already on disk. Its strongest response is to tell the agent "fix this before you move on." If a pattern must never reach disk at all, check the proposed content in a *pre*-write hook (`PreToolUse` on the write tools), as the example blocking hook's secrets check (§3) does for hardcoded credentials.
- **Each rule cites the lesson it enforces** ("see lessons/swallowed-errors.md"). The warning teaches, and the rule can be traced back to its source.
- **Severity tiers:** `CRITICAL` (the agent must respond before its next step), `WARNING` (show prominently), `INFO` (mention). Promote a rule when it keeps getting ignored and keeps causing harm.
- **Turn recurring incidents into lint rules.** When the same trap shows up twice, write the pattern (see [ch. 11](11-learning-loop.md)).

Example: [`examples/claude-code/hooks/advisory-lint.example.py`](examples/claude-code/hooks/advisory-lint.example.py).

## 5. Git-level guardrails

These work whatever the agent or harness:

- **Server-side branch protection** on `main`: require a PR, require review, block force-push.
- **Client-side [`pre-push`](scripts/pre-push) hook:** blocks pushes to protected branches, non-fast-forward pushes, badly named branches, and (optionally) edits to frozen-zone paths from the [ownership map](templates/ownership-map.example.json).
- **Commit the hook, then bootstrap every clone.** Keep it in a tracked directory (e.g. `.githooks/`) and point git at it with `git config core.hooksPath .githooks`. That setting lives in the clone's local `.git/config`: every worktree of that clone shares it, but a fresh clone starts without it, and so does a CI runner or a cloud agent's checkout. Put the line in your setup step (a `make setup` target, a `scripts/bootstrap.sh`, the README's first-run section, and [`AGENTS.md`](templates/AGENTS.md)) and have the session preflight (§6) warn when `git config core.hooksPath` is empty. The `playbook.*` settings are clone-local too, so set them in the same step.

## 6. Session-start preflight

At the start of each session, have the agent (or a hook) print:

- Current directory, repo top level, branch, and whether it's a worktree.
- Whether the base is current (`git rev-list --count HEAD..origin/main`).
- Whether the git hooks are wired up in this clone (`git config core.hooksPath` is non-empty).
- The active target environment, if any CLI has a default target set.

Most wrong-place and wrong-target mistakes are visible in those lines.

## 7. Secrets hygiene

- **Tracked config + untracked local override.** Commit a config file with placeholders and an `include` of a local file (e.g. `.env.local`, `config.local.*`, `.zshrc.local`) that's listed in `.gitignore`.
- **Never paste a secret, or even a partial one, into docs**, including in a "grep for this leaked key" example. Use a pattern (`sk-[A-Za-z0-9]{20,}`), not a prefix of the real key.
- **Rotate on exposure.** Deleting the commit doesn't un-leak the key.

## 8. Scratch and temp hygiene

- Give agents **one** scratch directory for throwaway files, and allow cleanup there without prompting.
- **Report before deleting** anything outside it. List the files, sizes, and owners, and ask.
- Keep cleanup on its own line. **Don't chain `rm -rf … && deploy`**: if the cleanup pattern is wrong, it takes the deploy down with it, and the reverse ordering can hide a failed cleanup.

---

## Why

> **The allow that never fired.** A broad `ask` rule on `rm -rf` was added for safety, alongside a narrow `allow` for the scratch directory. Every scratch cleanup still prompted, because `ask` took precedence over `allow` whatever the specificity. People learned to click "yes" without reading, which defeated the point. The fix replaced the broad `ask` with precise `deny` rules for catastrophic targets, kept the scratch `allow`, and left the middle to the harness's judgment.

> **A pre-push hook that checked nothing.** An early pre-push script had a "force-push check" that compared a variable to itself, and it never read the refs git passes on stdin. It ran on every push and blocked nothing. The negative control (try a force-push, expect a block) would have shown it on day one. See [ch. 06 §4](06-definition-of-done.md).

## Checklist

- [ ] Catastrophic actions are **enforced** (deny rules, hooks, branch protection), not just instructed.
- [ ] Permission lists designed around deny > ask > allow; no broad `ask` shadowing a narrow `allow`.
- [ ] Secret paths denied; one scratch dir allowed.
- [ ] Blocking hook installed and **negative-tested** (it actually blocks).
- [ ] Advisory lint rules cite their lessons and have severity tiers.
- [ ] Server-side branch protection + client-side pre-push hook, with `core.hooksPath` set by a setup step in every clone.
- [ ] Post-write lint treated as "fix it next", not as prevention.
- [ ] Session preflight prints dir, branch, base freshness, and target environment.
- [ ] No secrets or partial secrets in tracked files.
