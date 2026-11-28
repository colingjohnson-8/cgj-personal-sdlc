# 10 — Tooling Principles

The tools named below are **examples**. Each row states a principle. If your stack has a different tool that meets it, use that tool.

## 1. Principle → example tools

| Principle | Why it matters with agents | Example tools |
|---|---|---|
| **Ignore-aware search** | Agents search constantly. Skipping `.gitignore`d and build directories keeps results relevant and context small. | `rg` (ripgrep), `fd` |
| **Structure-aware search and diff** | Matching on syntax, not text, finds real call sites and ignores reformatting noise in reviews. | `ast-grep`, `difftastic` |
| **Structured-data tools over regex** | Parse JSON/YAML/TOML with a parser; regex over structured data breaks on the first nested field. Choose tools that preserve comments when editing config. | `jq`, `yq`, `gron` |
| **Lint scripts before running them** | Shell scripts are where agents make quoting and `set -e` mistakes. Catching them takes seconds. | `shellcheck` |
| **Measure, don't guess** | Performance claims need a baseline and statistics, not one timed run. | `hyperfine`, language profilers |
| **A static-analysis gate per language** | Every language in the repo has a lint/type gate wired into one `check` command. Scaffold one if it's missing. | ESLint, ruff, mypy, `go vet`, clippy |
| **Mutation testing where it pays** | Finds tests that execute code without checking it ([ch. 07 §7](07-testing.md)). **Offer it; don't add it silently.** | Stryker, PIT, mutmut, cargo-mutants |
| **Fail-closed end-to-end tests** | A browser test that can't find its element must fail, not skip. Short-lived browser sessions are more robust than one long one. | Playwright, Cypress |
| **A programmable API client when you need real control flow** | For multi-step data shaping or chained API calls, a script with a proper client beats a pile of one-off CLI calls. **Reuse an existing authenticated session; never guess the target.** | The platform's official SDK |
| **Output compression for agent context** | Verbose command output burns the agent's context window. Filter or summarize noisy commands (test runners, package managers, logs). | Output-filtering CLI proxies, `--quiet` flags, `head`/`tail` |

## 2. Git configuration worth sharing

```ini
# ~/.gitconfig (or an included file)
[merge]
    conflictstyle = zdiff3      # show the common ancestor in conflict hunks
[diff]
    colorMoved = default        # moved lines show as moved, not delete+add
[fetch]
    prune = true                # drop deleted remote branches on every fetch
[pull]
    ff = only                   # never create surprise merge commits on pull
[include]
    path = ~/.gitconfig.local   # untracked: name, email, signing key, tokens
```

## 3. Dotfiles and installers

- **Tracked config + untracked local override** for shells, editors, and git: the tracked file `include`s or `source`s a `*.local` file that's gitignored. Machine-specific values and secrets go in the local file.
- **Idempotent installers with `--dry-run`.** Running the installer twice changes nothing the second time, and `--dry-run` prints what it would link, copy, or overwrite. Back up anything it would replace.
- **Verify after install.** Re-run a check that the tools and links resolve (a missing binary or a dangling symlink should fail loudly).

## 4. Choosing and adding tools

- **Prefer tools already in the repo's toolchain** before adding new ones.
- **Adding a dev dependency is an *Ask first* constraint** ([ch. 01](01-planning-and-spec.md)): propose it, with the reason and the cost (install size, CI time).
- **Pin versions** in the repo (lockfiles, tool-version files) so agents and CI run the same thing.
- **Don't let a tool quietly corrupt output.** Environment variables like forced-color settings can inject escape codes into machine-readable output. When a script parses another tool's output, set `NO_COLOR=1` / `FORCE_COLOR=0` (or the tool's own flag) explicitly.

---

## Why

> **The color code in the JSON.** A web app spawned a CLI with `--json` and parsed its output. The app's own process had a force-color environment variable set for its logging, the child inherited it, and the CLI wrapped its JSON in ANSI color codes. Parsing failed, and the error was swallowed. Setting `NO_COLOR=1` and `FORCE_COLOR=0` on every child process that emits machine-readable output fixed it everywhere.

## Checklist

- [ ] Search and diff tools respect ignore files and syntax.
- [ ] Structured data edited with parsers, not regex.
- [ ] Every script linted; every language has a static-analysis gate.
- [ ] Performance claims measured with a baseline.
- [ ] Mutation testing offered (not silently added) where tier A/B logic exists.
- [ ] Git config shares `zdiff3`, `colorMoved`, `prune`, `ff=only`, and a local include.
- [ ] Child processes that emit machine output run with color disabled.
