<#
.SYNOPSIS
  Create a new GitHub repo with the personal SDLC guardrails already in place.

.DESCRIPTION
  1. Creates the GitHub repo (with a README so main exists) and clones it into -Root.
  2. Creates branch chore/initial-import from a freshly fetched origin/main.
  3. Copies guardrails from this SDLC repo (pre-push hook, Claude guard hook + settings,
     PR template, .gitattributes) and the files in project-template/.
  4. Wires core.hooksPath and playbook.branchPattern, then runs the guard self-test.
  5. Adds the protect-main ruleset (works on public repos; private repos need GitHub Pro).
  6. Commits with explicit paths. It does NOT push: you push and open the first PR.

  Refuses (and changes nothing) if the folder or the GitHub repo already exists.

.EXAMPLE
  .\scripts\new-project.ps1 -Name student-dashboard -Private -Description "Personal course dashboard"
#>
[CmdletBinding()]
param(
  [Parameter(Mandatory = $true)][string]$Name,
  [switch]$Private,
  [string]$Description = "",
  [string]$Root = (Join-Path $env:USERPROFILE "dev")
)

$ErrorActionPreference = "Stop"
$Sdlc = Split-Path -Parent $PSScriptRoot            # this SDLC repo
$Target = Join-Path $Root $Name
$BranchPattern = '^(feat|fix|docs|chore|refactor|test|spike)/[a-z0-9._-]+$'

function Stop-WithError([string]$msg) { Write-Host "new-project: $msg" -ForegroundColor Red; exit 1 }
function Test-Native {
  # Run a native command quietly and return $true if it exited 0. (PowerShell 5.1 turns
  # redirected native stderr into errors under -ErrorAction Stop, so relax it here.)
  param([string]$Exe, [string[]]$Arguments)
  $old = $ErrorActionPreference; $ErrorActionPreference = "Continue"
  try { & $Exe @Arguments *> $null; return ($LASTEXITCODE -eq 0) } finally { $ErrorActionPreference = $old }
}
function Invoke-Native {
  # Run a native command; stop if it fails.
  param([string]$Exe, [string[]]$Arguments)
  & $Exe @Arguments
  if ($LASTEXITCODE -ne 0) { Stop-WithError "'$Exe $($Arguments -join ' ')' failed (exit $LASTEXITCODE)" }
}

# ---- preflight --------------------------------------------------------------
# -cnotmatch: PowerShell's -notmatch ignores case, which let "Bad_Name" through (lessons L4).
if ($Name -cnotmatch '^[a-z0-9][a-z0-9._-]*$') { Stop-WithError "name must be lowercase letters, digits, . _ - (got '$Name')" }
if (Test-Path $Target) { Stop-WithError "$Target already exists" }
if ($Target -like "*My Drive*" -or $Target -like "*Google Drive*") { Stop-WithError "repos must not live on Google Drive" }
if (-not (Test-Path (Join-Path $Sdlc ".githooks\pre-push"))) { Stop-WithError "can't find the SDLC repo at $Sdlc" }
if (-not (Test-Native gh @("auth", "status"))) { Stop-WithError "gh is not logged in (run: gh auth login)" }
$Owner = (& gh api user --jq .login).Trim()
if (Test-Native gh @("repo", "view", "$Owner/$Name")) { Stop-WithError "GitHub repo $Owner/$Name already exists" }

# ---- 1. create + clone ------------------------------------------------------
New-Item -ItemType Directory -Force $Root | Out-Null
$visibility = if ($Private) { "--private" } else { "--public" }
Push-Location $Root
try {
  $createArgs = @("repo", "create", $Name, $visibility, "--add-readme", "--clone")
  if ($Description) { $createArgs += @("--description", $Description) }
  Invoke-Native gh $createArgs
} finally { Pop-Location }

Set-Location $Target

# ---- 2. branch from fresh origin/main -----------------------------------------
Invoke-Native git @("fetch", "origin", "--prune")
Invoke-Native git @("switch", "-c", "chore/initial-import", "origin/main")

# ---- 3. copy guardrails + template -------------------------------------------
$copies = @(
  @{ From = ".githooks\pre-push";                   To = ".githooks\pre-push" },
  @{ From = ".claude\hooks\block-destructive.py";   To = ".claude\hooks\block-destructive.py" },
  @{ From = ".claude\settings.json";                To = ".claude\settings.json" },
  @{ From = ".github\pull_request_template.md";     To = ".github\pull_request_template.md" },
  @{ From = ".gitattributes";                       To = ".gitattributes" },
  @{ From = "project-template\CLAUDE.md";           To = "CLAUDE.md" },
  @{ From = "project-template\.gitignore";          To = ".gitignore" },
  @{ From = "project-template\docs\REVERT.md";      To = "docs\REVERT.md" }
)
foreach ($c in $copies) {
  $dest = Join-Path $Target $c.To
  New-Item -ItemType Directory -Force (Split-Path -Parent $dest) | Out-Null
  Copy-Item (Join-Path $Sdlc $c.From) $dest
}
$guardSrc = Join-Path $Sdlc ".claude\hooks\guard_checks"
$guardDst = Join-Path $Target ".claude\hooks\guard_checks"
New-Item -ItemType Directory -Force $guardDst | Out-Null
Get-ChildItem $guardSrc -Filter *.py | ForEach-Object { Copy-Item $_.FullName (Join-Path $guardDst $_.Name) }

# .env.example is generated here (placeholder values only).
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
[IO.File]::WriteAllText((Join-Path $Target ".env.example"),
  "# Copy to .env (never committed) and fill in real values.`n# EXAMPLE_API_KEY=replace-me`n", $utf8NoBom)

# Fill placeholders in CLAUDE.md and REVERT.md (LF line endings, no BOM).
foreach ($f in @("CLAUDE.md", "docs\REVERT.md")) {
  $p = Join-Path $Target $f
  $text = [IO.File]::ReadAllText($p)
  $desc = if ($Description) { $Description } else { "<one paragraph: what this project is>" }
  $text = $text.Replace("__NAME__", $Name).Replace("__DESCRIPTION__", $desc)
  [IO.File]::WriteAllText($p, $text, $utf8NoBom)
}

# ---- 4. wire hooks + self-test -----------------------------------------------
Invoke-Native git @("config", "core.hooksPath", ".githooks")
Invoke-Native git @("config", "playbook.branchPattern", $BranchPattern)
$selfTest = & python ".claude\hooks\block-destructive.py" --self-test | Select-Object -Last 1
if ($LASTEXITCODE -ne 0) { Stop-WithError "guard self-test failed: $selfTest" }
# Python leaves __pycache__ behind; .gitignore covers it.
Write-Host "guard self-test: $selfTest"

# ---- 5. protect main ---------------------------------------------------------
$rulesetFile = Join-Path $Sdlc "setup\ruleset-protect-main.json"
if (Test-Native gh @("api", "-X", "POST", "repos/$Owner/$Name/rulesets", "--input", $rulesetFile)) {
  Write-Host "ruleset protect-main: active on $Owner/$Name"
} else {
  Write-Host "WARNING: could not add the protect-main ruleset (private repos need GitHub Pro)." -ForegroundColor Yellow
  Write-Host "         The local pre-push hook still blocks pushes to main. Re-run after upgrading:" -ForegroundColor Yellow
  Write-Host "         gh api -X POST repos/$Owner/$Name/rulesets --input `"$Sdlc\setup\ruleset-protect-main.json`"" -ForegroundColor Yellow
}

# ---- 6. commit (explicit paths) ----------------------------------------------
$paths = @(".githooks/pre-push", ".claude/hooks/block-destructive.py", ".claude/hooks/guard_checks",
           ".claude/settings.json", ".github/pull_request_template.md", ".gitattributes", ".gitignore",
           ".env.example", "CLAUDE.md", "docs/REVERT.md")
Invoke-Native git (@("add", "--") + $paths)
Invoke-Native git @("update-index", "--chmod=+x", ".githooks/pre-push")
$branch = (& git rev-parse --abbrev-ref HEAD).Trim()
if ($branch -ne "chore/initial-import") { Stop-WithError "expected branch chore/initial-import, on '$branch'" }
Invoke-Native git @("commit", "-q", "-m", "chore: add SDLC guardrails and project template")

Write-Host ""
Write-Host "Done: $Target on branch chore/initial-import (not pushed)." -ForegroundColor Green
Write-Host "Next:"
Write-Host "  1. Fill in the <placeholders> in CLAUDE.md (Commands, Data & state)"
Write-Host "  2. git push -u origin HEAD; gh pr create --fill"
Write-Host "  3. Review the diff, then squash-merge"
