# Laptop setup (Windows 11)

How to rebuild this machine's dev setup. Repos live in `C:\Users\colin\dev\`, **not** Google Drive:
Drive sync can corrupt `.git`.

## Installed (2026-11-27)

| Tool | Version | Install |
|---|---|---|
| Git for Windows | 2.56.1 | `winget install --id Git.Git -e --source winget` |
| GitHub CLI | 2.106.0 | `winget install --id GitHub.cli -e --source winget` |
| Claude Code | native | `irm https://claude.ai/install.ps1 \| iex` |
| Python | 3.14.7 | Python install manager. Use `python`; there is no `python3` on PATH. |
| Node.js LTS | 26.13.1 | `winget install --id OpenJS.NodeJS.LTS -e --source winget` |
| VS Code | — | `winget install --id Microsoft.VisualStudioCode -e --source winget` |

VS Code extensions: `anthropic.claude-code`, `GitHub.vscode-pull-request-github`, `ms-python.python`, `ms-toolsai.jupyter`.

Skipped for now: LLVM/CMake, MiKTeX, the CAD/FEA tools.

## One-time configuration

```powershell
gh auth login          # HTTPS, browser; say yes to "authenticate Git"
gh auth setup-git
git config --global user.name  "<github login>"
git config --global user.email "<id>+<login>@users.noreply.github.com"   # keeps real email out of commits
git config --global init.defaultBranch main
git config --global pull.ff only
git config --global fetch.prune true
git config --global core.autocrlf false    # .gitattributes in each repo sets eol=lf
```

User-level Claude Code guardrails: copy `user-claude/settings.json` to `~/.claude/settings.json`,
merging with what's already there. Then check them with `/permissions`, and test one deny rule against a fake `.env`.

GitHub account settings: under Settings → Emails, turn on "Keep my email addresses private" and
"Block command line pushes that expose my email".
