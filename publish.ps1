param([string]$Repo = "kagero-tch", [string]$Tag = "v1.2", [string]$Zip = "D:\金手指\影牢565繁體中文化_v1.2_發布包.zip")
$ErrorActionPreference = 'Stop'
gh --version | Out-Null
gh auth status
if (-not (Test-Path $Zip)) { throw "zip 不存在: $Zip" }
Set-Location $PSScriptRoot
git init -q
git add .
git -c user.name="tch" -c user.email="tch@local" commit -q -m "PCSG00565 繁體中文化 v1.2：工程檔案 + 腳本"
gh repo create $Repo --public --source=. --remote=origin --push
gh release create $Tag $Zip --title "影牢 ～另一位公主～ 繁體中文化 v1.2（PCSG00565）" --notes-file "RELEASE_NOTES.md"
Write-Host "完成：" (gh release view $Tag --json url -q .url)
