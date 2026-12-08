# Installs these skills and slash commands for every Claude Code session and folder (user level).
# Usage, from the cloned repo:  powershell -ExecutionPolicy Bypass -File .\install.ps1
# Existing files with the same names in ~/.claude are overwritten; other skills are left alone.
$ErrorActionPreference = 'Stop'
$here   = Split-Path -Parent $MyInvocation.MyCommand.Path
$claude = Join-Path $HOME '.claude'
$skills = Join-Path $claude 'skills'
$cmds   = Join-Path $claude 'commands'
New-Item -ItemType Directory -Force $skills, $cmds | Out-Null

Get-ChildItem (Join-Path $here 'skills') -Directory | ForEach-Object {
    Copy-Item $_.FullName -Destination $skills -Recurse -Force
}
Get-ChildItem (Join-Path $here 'commands') -Filter *.md | ForEach-Object {
    # Commands were written for a project folder; point them at the user-level skills instead.
    $text = (Get-Content $_.FullName -Raw -Encoding UTF8) -replace '`\.claude/skills/', '`~/.claude/skills/'
    [IO.File]::WriteAllText((Join-Path $cmds $_.Name), $text, (New-Object Text.UTF8Encoding $false))
}
$n = (Get-ChildItem (Join-Path $here 'skills') -Directory).Count
$c = (Get-ChildItem (Join-Path $here 'commands') -Filter *.md).Count
Write-Host "Installed $n skills to $skills and $c commands to $cmds. Restart Claude Code to load them."
