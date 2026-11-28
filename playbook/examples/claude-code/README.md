# Worked example: Claude Code

This folder is one concrete implementation of [chapter 09](../../09-guardrails-and-agent-config.md) for one agent harness, Claude Code. The concepts carry over to any harness that has permission lists and pre-execution hooks. Only the file formats differ.

| File | Implements | Chapter |
|---|---|---|
| [`settings.example.json`](settings.example.json) | Permission lists (deny / ask / allow) and hook wiring | 09 §2 |
| [`hooks/block-destructive.py`](hooks/block-destructive.py) + [`hooks/guard_checks/`](hooks/guard_checks/) | Deterministic pre-execution blocker: a small dispatcher plus one module per check | 09 §3 |
| [`hooks/advisory-lint.example.py`](hooks/advisory-lint.example.py) | Write-time lint that cites lessons, with severity tiers | 09 §4, 11 §5 |

Harness file formats and rule syntax change over time. Check your harness's current documentation before relying on any detail here.

## Install (per project)

```bash
mkdir -p .claude/hooks
cp examples/claude-code/hooks/block-destructive.py .claude/hooks/
cp -R examples/claude-code/hooks/guard_checks .claude/hooks/                           # the dispatcher imports these
cp examples/claude-code/hooks/advisory-lint.example.py .claude/hooks/advisory-lint.py   # after adapting its RULES
cp examples/claude-code/settings.example.json .claude/settings.json                    # or merge into an existing one
python3 .claude/hooks/block-destructive.py --self-test                                  # prove it blocks before you trust it
python3 .claude/hooks/advisory-lint.py --self-test
```

`$CLAUDE_PROJECT_DIR` in the hook commands is set by the harness to the project root. For machine-wide guardrails, put the same content in your user-level settings file and use absolute hook paths.

## `settings.example.json`

JSON has no comments, so the reasoning lives here.

- **deny** is checked first and wins over everything. It contains:
  - catastrophic `rm -rf` targets;
  - privilege and disk tools;
  - secret files;
  - large generated directories (to save context, not because they're dangerous).
- **ask** holds outward-facing and destructive operations: pushes, merges, publishes, infrastructure apply/destroy, and bulk deletes. None of these patterns overlaps an `allow` pattern. That avoids the trap in ch. 09 §2, where a broad `ask` silently overrides a narrow `allow`.
- **allow** holds read-only tools, read-only git, and cleanup inside **one** scratch directory, `/tmp/agent-scratch/`. Rename it to suit, but keep it to one.

**Deny patterns aren't a security boundary on their own.**

- The `rm -rf` deny rules are **exact matches** on purpose. A prefix rule like `rm -rf /:*` would also match `rm -rf /tmp/anything` and block every scratch cleanup.
- Exact matches are easy to get around by accident: `rm -fr /`, extra spaces, `cd / && rm -rf .`.
- That's why `block-destructive.py` exists. It parses the command, so flag order, wrappers like `sudo` or `env`, a preceding `cd`, and the repo root are all covered.
- The scratch `allow` is a prefix match too, so a path with `..` segments can escape it. The hook is the backstop: it resolves each `rm` target to a real path before comparing it with the catastrophic list.
- The `Read(./.env)` deny rules cover only the harness's Read tool. They don't see `cat .env` run through the shell. The hook's `secrets.py` check is the backstop there: it blocks the common file-printing programs when they're given a `.env` file.

## `hooks/block-destructive.py`

It reads the tool call as JSON on stdin and exits **2** with a reason on stderr to block it. The harness shows the reason to the agent, so the agent can change course instead of retrying.

`block-destructive.py` is a short dispatcher. It passes the command to `guard_checks/normalize.py`, which splits it into simple commands. Splitting handles newlines, `#` comments, `( … )`, wrappers such as `sudo -u X`, `env` and `timeout`, `bash -c '…'`, and a preceding `cd`. Each check is its own module, listed in `ENABLED`:

| Module | Blocks |
|---|---|
| `git_push.py` | force-push to `main` or `master` (set your own with `PLAYBOOK_PROTECTED`), including `git push -f` and `HEAD` when the current branch is protected |
| `rm_rf.py` | `rm -rf` on `/`, `~`, `$HOME`, `/Users`, `/home`, the repo root, or any directory above them |
| `sql.py` | SQL `DELETE` or `UPDATE` without a `WHERE`; `DROP TABLE` / `DATABASE` / `SCHEMA`; `TRUNCATE` |
| `secrets.py` | hardcoded credentials in commands and in file writes; shell reads of `.env` files |

To drop a check, remove it from `ENABLED`. To add one, copy a module. Each exports `check(cmds, ctx)` and its own `CASES`, so you can adopt one check at a time.

What gets skipped, to keep false positives down:

- The SQL check ignores commands that only print or search text: `echo`, `printf`, `grep`, `rg`, and commit and tag messages.
- It also ignores heredocs written with `cat > file`. Without that, the agent couldn't write documentation that mentions a dangerous statement.
- The credential check doesn't skip anything. A real key in a commit message or a doc is a leak too.

It's a best-effort tripwire for honest mistakes, **not a security boundary**. No pattern list can parse every shell construct, so keep the git-side guardrails behind it ([ch. 09 §5](../../09-guardrails-and-agent-config.md)). If a check itself crashes, the hook blocks (fails closed). Input that isn't JSON exits 1, which shows an error but allows the call.

To test it yourself:

```bash
python3 hooks/block-destructive.py --self-test        # every module's CASES; prints failures and N/N passed
echo '{"tool_name":"Bash","tool_input":{"command":"git push -f origin main"}}' \
  | python3 hooks/block-destructive.py; echo "exit=$?" # expect: exit=2 and a reason
```

When you add a pattern, add a case for it to that module's `CASES`: one input that must be blocked and one near-miss that must be allowed.

The file's docstring describes an alternative to exit 2: print a JSON permission decision. That form can also return "ask" (pause for a human) instead of "deny".

## `hooks/advisory-lint.example.py`

This hook runs after each file write. It re-reads the file and applies a short rule list. Each rule has:

- a **severity**: `CRITICAL` blocks, so the agent must respond before moving on; `WARNING` and `INFO` add context the agent sees. A PostToolUse "block" can't undo anything: the file is already written. It only forces the agent to deal with the finding next;
- the **lesson** it enforces, as a path into your lessons store ([ch. 11](../../11-learning-loop.md)).

The bundled rules are examples drawn from this playbook: focused tests, errors swallowed into a boolean, green for unresolved states, internal enum names in UI text, and cleanup chained to a deploy. Replace them with your own recurring traps. When the same mistake shows up twice, it earns a rule.

```bash
python3 hooks/advisory-lint.example.py --self-test
python3 hooks/advisory-lint.example.py --check src/**/*.ts   # lint files directly: exit 0 clean, 1 warn, 2 critical, 3 unreadable
```

## Porting to another harness

Any harness with a pre-execution hook can run `block-destructive.py`. It needs three things:

1. The tool call on stdin as JSON (adapt `check()` to your harness's field names).
2. A non-zero exit, or a structured "deny" response, to block.
3. The block reason passed back to the agent.

If your harness has no hooks, the git-level guardrails in [`scripts/pre-push`](../../scripts/pre-push) and server-side branch protection still apply to every agent ([ch. 09 §5](../../09-guardrails-and-agent-config.md)).
