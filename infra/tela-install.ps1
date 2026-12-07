# tela 安装脚本（Windows / D:\tela）
# 用法：在 GPU 机上开 PowerShell（普通用户即可），粘贴执行
$ErrorActionPreference = "Stop"
$root = "D:\tela"
New-Item -ItemType Directory -Force -Path $root | Out-Null

# 1) 找最新 Windows 发布包
$rel = Invoke-RestMethod "https://api.github.com/repos/sfumato-ai/tela/releases/latest"
$asset = $rel.assets | Where-Object { $_.name -match "windows" } | Select-Object -First 1
if (-not $asset) { throw "latest release 里没有 windows 资产：$($rel.name)" }
Write-Host "release: $($rel.tag_name) / $($asset.name)"

# 2) 下载 + 解压
$zip = Join-Path $root $asset.name
if (-not (Test-Path $zip)) { Invoke-WebRequest -Uri $asset.browser_download_url -OutFile $zip }
Expand-Archive -Path $zip -DestinationPath $root -Force

# 3) 定位可执行文件
$exe = Get-ChildItem -Path $root -Recurse -Filter "tela.exe" | Select-Object -First 1
if (-not $exe) { throw "解压后没找到 tela.exe" }
Write-Host "tela.exe: $($exe.FullName)"

# 4) 环境变量（用户级，永久）
[Environment]::SetEnvironmentVariable("TELA_MODELS", "$root\models", "User")
[Environment]::SetEnvironmentVariable("COMFYUI_MODELS", "D:\Comfy_UI\ComfyUI", "User")
$env:TELA_MODELS = "$root\models"
$env:COMFYUI_MODELS = "D:\Comfy_UI\ComfyUI"
New-Item -ItemType Directory -Force -Path "$root\models" | Out-Null

# 5) 自检
& $exe.FullName doctor

Write-Host ""
Write-Host "下一步（手动）："
Write-Host "  cd $root"
Write-Host "  .\tela.exe --help"
