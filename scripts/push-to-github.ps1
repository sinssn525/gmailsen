# 在已执行 gh auth login 后运行此脚本，创建远程仓库并推送
$ErrorActionPreference = "Stop"
Set-Location (Resolve-Path (Join-Path $PSScriptRoot ".."))
if (-not (Test-Path ".git")) { throw "Not a git repository: $PWD" }

$status = gh auth status 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "请先登录 GitHub："
    gh auth login
}

$remote = git remote get-url origin 2>$null
if (-not $remote) {
    git remote add origin https://github.com/sinssn525/Ryan-CC.git
}

$repos = gh repo view sinssn525/Ryan-CC 2>&1
if ($LASTEXITCODE -ne 0) {
    gh repo create Ryan-CC --public --source=. --remote=origin --description "Vocabulary test tools"
} else {
    Write-Host "远程仓库已存在，直接推送..."
}

git push -u origin main
Write-Host "完成: https://github.com/sinssn525/Ryan-CC"
