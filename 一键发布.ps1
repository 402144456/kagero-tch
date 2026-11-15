$ErrorActionPreference = 'Continue'
Write-Host "=== 影牢繁体汉化 v1.2 发布（Token 方式）===" -ForegroundColor Cyan

# 0) 找 gh
$ghExe = Get-ChildItem (Join-Path $PSScriptRoot "ghbin") -Recurse -Filter gh.exe -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty FullName
if (-not $ghExe) { Write-Host "找不到 gh.exe，请确认 ghbin\bin\gh.exe 存在" -ForegroundColor Red; Read-Host "按回车退出"; exit 1 }
Write-Host "[0/4] gh: $ghExe" -ForegroundColor Green

# 1) 已有登录就直接用，否则要 token
$user = (& $ghExe api user -q .login 2>$null)
if (-not $user) {
    Write-Host ""
    Write-Host "=== 请先生成 Token（只需一次）===" -ForegroundColor Yellow
    Start-Process "https://github.com/settings/tokens/new"
    Write-Host "1. 已自动打开网页（若没弹出，手动打开 https://github.com/settings/tokens/new）"
    Write-Host "2. Note 随便填（例如 tch），Expiration 选 90 days"
    Write-Host "3. 下面勾选： [x] repo   （其它不用勾）"
    Write-Host "4. 拉到最底点 Generate token"
    Write-Host "5. 复制以 ghp_ 开头的那串，粘贴到下面（粘贴时看不见是正常的）"
    Write-Host ""
    $tok = Read-Host "粘贴 token 后按回车"
    $tok = $tok.Trim()
    if ($tok.Length -lt 20) { Write-Host "token 太短，可能没复制完整" -ForegroundColor Red; Read-Host "按回车退出"; exit 1 }
    $tok | & $ghExe auth login --hostname github.com --git-protocol https --with-token
    $user = (& $ghExe api user -q .login 2>$null)
    if (-not $user) { Write-Host "登录失败：请检查 token 是否有 repo 权限" -ForegroundColor Red; Read-Host "按回车退出"; exit 1 }
}
Write-Host "[1/4] 已登录账号: $user" -ForegroundColor Green

# 2) 本地仓库
Set-Location $PSScriptRoot
if (-not (Test-Path ".git")) {
    git init -q
    git add .
    git -c user.name="tch" -c user.email="tch@local" commit -q -m "PCSG00565 繁体中文化 v1.2"
}
git remote remove origin 2>$null
Write-Host "[2/4] 本地仓库就绪" -ForegroundColor Green

# 3) 建仓库 + 推源码
Write-Host "[3/4] 创建仓库并推送源码 ..."
& $ghExe repo create "kagero-tch" --public --source=. --remote=origin --push
if ($LASTEXITCODE -ne 0) {
    git remote remove origin 2>$null
    git remote add origin "https://github.com/$user/kagero-tch.git"
    git push -u origin HEAD
}

# 4) 发 Release + 传包
$zipPath = "D:\金手指\影牢565繁體中文化_v1.2_發布包.zip"
if (-not (Test-Path $zipPath)) { $zipPath = "D:\金手指\影牢565繁體中文化_v1.2_修復崩潰.zip" }
Write-Host "[4/4] 上传附件（约 446MB，可能 5~30 分钟，别关窗口）: $zipPath" -ForegroundColor Yellow
& $ghExe release create v1.2 $zipPath --title "影牢 ～另一位公主～ 繁體中文化 v1.2（PCSG00565）" --notes-file "RELEASE_NOTES.md"
Write-Host ""
Write-Host "=== 完成 ===" -ForegroundColor Green
Write-Host "仓库:   https://github.com/$user/kagero-tch"
Write-Host "Release: https://github.com/$user/kagero-tch/releases/tag/v1.2"
Read-Host "按回车退出"
