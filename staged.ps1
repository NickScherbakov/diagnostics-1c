param([Parameter(Mandatory)][string]$Module)
git --literal-pathspecs ls-files --error-unmatch -- "$Module" | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Module absent from index or Git error' }
Write-Output 'Staged'
git --literal-pathspecs diff --cached --name-status -- "$Module"
if ($LASTEXITCODE -ne 0) { throw 'Cannot read index' }
Write-Output 'Unstaged'
git --literal-pathspecs diff --name-status -- "$Module"
if ($LASTEXITCODE -ne 0) { throw 'Cannot compare working tree' }
