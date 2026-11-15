$ErrorActionPreference = 'Continue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
Write-Host "=== 影牢 v1.2 一键发布到 Gitee ===" -ForegroundColor Cyan
Write-Host ""
Write-Host "你需要先做一件事（只一次）：" -ForegroundColor Yellow
Start-Process "https://gitee.com/profile/personal_access_tokens"
Write-Host "  1) 网页里点「生成新令牌」"
Write-Host "  2) 描述随便填，权限把 projects 和 releases 都勾上"
Write-Host "  3) 提交后复制那串令牌"
Write-Host ""
$owner = (Read-Host "你的 Gitee 用户名（登录名）").Trim()
$tok   = (Read-Host "粘贴令牌后回车").Trim()
if (-not $owner -or $tok.Length -lt 10) { Write-Host "用户名或令牌为空" -ForegroundColor Red; Read-Host "回车退出"; exit 1 }

$hdr = @{ "Content-Type" = "application/x-www-form-urlencoded" }
# 1) 建仓库（已存在则忽略）
try {
    Invoke-RestMethod -Uri "https://gitee.com/api/v5/user/repos" -Method Post -Headers $hdr `
        -Body @{ access_token=$tok; name="kagero-tch"; path="kagero-tch"; private="false"; auto_init="false" } | Out-Null
    Write-Host "[1/4] 仓库已创建" -ForegroundColor Green
} catch { Write-Host "[1/4] 仓库已存在或创建失败，继续" -ForegroundColor DarkYellow }

# 2) 推源码
Set-Location $PSScriptRoot
if (-not (Test-Path ".git")) { git init -q; git add .; git -c user.name="tch" -c user.email="tch@local" commit -q -m "PCSG00565 繁体中文化 v1.2" }
git remote remove gitee 2>$null
git remote add gitee "https://${owner}:${tok}@gitee.com/${owner}/kagero-tch.git"
git push -f -u gitee HEAD
Write-Host "[2/4] 源码已推送" -ForegroundColor Green

# 3) 建发行版
$body = @{ access_token=$tok; tag_name="v1.2"; name="影牢 ～另一位公主～ 繁體中文化 v1.2（PCSG00565）"; body=(Get-Content "RELEASE_NOTES.md" -Raw); target_commitish="master" }
$rel = $null
try { $rel = Invoke-RestMethod -Uri "https://gitee.com/api/v5/repos/$owner/kagero-tch/releases" -Method Post -Headers $hdr -Body $body } catch { Write-Host ("建发行版失败: " + $_.Exception.Message) -ForegroundColor Red }
if ($rel) { Write-Host ("[3/4] 发行版已创建 id=" + $rel.id) -ForegroundColor Green }

# 4) 传附件
if ($rel) {
    $files = Get-ChildItem "D:\金手指\_gitee" -File | Sort-Object Name
    foreach ($f in $files) {
        Write-Host ("[4/4] 上传 " + $f.Name + "  " + [math]::Round($f.Length/1MB,1) + " MB ...")
        & curl.exe -s -F "file=@$($f.FullName)" "https://gitee.com/api/v5/repos/$owner/kagero-tch/releases/$($rel.id)/attach_files?access_token=$tok" | Out-Null
        Write-Host "      完成" -ForegroundColor Green
    }
}
Write-Host ""
Write-Host "=== 完成 ===" -ForegroundColor Green
Write-Host "仓库:    https://gitee.com/$owner/kagero-tch"
Write-Host "发行版:  https://gitee.com/$owner/kagero-tch/releases/tag/v1.2"
Read-Host "按回车退出"
