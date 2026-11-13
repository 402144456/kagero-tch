$ErrorActionPreference = 'Continue'
$ProgressPreference = 'SilentlyContinue'
Write-Host "=== 影牢繁体汉化 v1.2 一键发布 ===" -ForegroundColor Cyan
$ghDir = Join-Path $PSScriptRoot "ghbin"
$ghExe = Get-ChildItem $ghDir -Recurse -Filter gh.exe -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty FullName

if (-not $ghExe) {
    $ver = "2.104.0"
    $file = "gh_${ver}_windows_amd64.zip"
    $urls = @(
        "https://mirrors.tuna.tsinghua.edu.cn/github-release/cli/cli/v${ver}/${file}",
        "https://mirrors.ustc.edu.cn/github-release/cli/cli/v${ver}/${file}",
        "https://ghfast.top/https://github.com/cli/cli/releases/download/v${ver}/${file}",
        "https://ghproxy.net/https://github.com/cli/cli/releases/download/v${ver}/${file}",
        "https://github.com/cli/cli/releases/download/v${ver}/${file}"
    )
    $zip = Join-Path $PSScriptRoot "gh.zip"
    foreach ($u in $urls) {
        Write-Host "[1/4] 尝试: $u" -ForegroundColor Yellow
        Remove-Item $zip -ErrorAction SilentlyContinue
        & curl.exe -L --connect-timeout 8 --max-time 90 --retry 1 -o $zip $u 2>$null
        if ((Test-Path $zip) -and ((Get-Item $zip).Length -gt 10000000)) {
            Write-Host ("[1/4] 下载成功: {0:N1} MB" -f ((Get-Item $zip).Length/1MB)) -ForegroundColor Green
            break
        }
        Write-Host "[1/4] 该地址不可用，换下一个" -ForegroundColor DarkYellow
    }
    if (-not (Test-Path $zip) -or ((Get-Item $zip).Length -lt 10000000)) {
        Write-Host "全部镜像失败。请手动下载并解压：" -ForegroundColor Red
        Write-Host "  https://ghproxy.net/https://github.com/cli/cli/releases/download/v2.104.0/gh_2.104.0_windows_amd64.zip"
        Read-Host "按回车退出"
        exit 1
    }
    New-Item -ItemType Directory -Force $ghDir | Out-Null
    Expand-Archive $zip $ghDir -Force
    $ghExe = Get-ChildItem $ghDir -Recurse -Filter gh.exe | Select-Object -First 1 -ExpandProperty FullName
}
Write-Host "[1/4] gh 就绪: $ghExe" -ForegroundColor Green

& $ghExe auth status 2>$null | Out-Null
if ($LASTEXITCODE -ne 0) {
    Write-Host "[2/4] 即将打开浏览器，请点 Authorize（只需一次）" -ForegroundColor Yellow
    & $ghExe auth login --hostname github.com --git-protocol https --web
}
& $ghExe auth status

Set-Location $PSScriptRoot
if (-not (Test-Path ".git")) { git init -q; git add .; git -c user.name="tch" -c user.email="tch@local" commit -q -m "PCSG00565 繁体中文化 v1.2" }
$user = (& $ghExe api user -q .login)
Write-Host "[3/4] GitHub 账号: $user"
& $ghExe repo create kagero-tch --public --source=. --remote=origin --push
if ($LASTEXITCODE -ne 0) { git remote remove origin 2>$null; git remote add origin "https://github.com/$user/kagero-tch.git"; git push -u origin master 2>$null }

$zipPath = "D:\金手指\影牢565繁體中文化_v1.2_發布包.zip"
if (-not (Test-Path $zipPath)) { $zipPath = "D:\金手指\影牢565繁體中文化_v1.2_修復崩潰.zip" }
Write-Host "[4/4] 上传附件（约 446MB，请耐心等）: $zipPath" -ForegroundColor Yellow
& $ghExe release create v1.2 $zipPath --title "影牢 ～另一位公主～ 繁體中文化 v1.2（PCSG00565）" --notes-file "RELEASE_NOTES.md"
$url = & $ghExe release view v1.2 --json url -q .url
Write-Host ""
Write-Host "=== 发布完成 ===" -ForegroundColor Green
Write-Host "Release: $url"
Write-Host "仓库: https://github.com/$user/kagero-tch"
Read-Host "按回车退出"
