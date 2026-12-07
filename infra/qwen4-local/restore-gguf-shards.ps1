# 把「合并过的」Qwen4 GGUF 切回两个分片
#
# 背景：Qwen4 的两个分片不是同一个文件的字节切片，是两个独立的 GGUF：
#   分片 1 = 911 个张量（主干 + MoE + 小的 ple_* 层），长度 24,719,106,144
#   分片 2 = 只有 1 个张量 per_layer_token_embd.weight（engram 表），长度 11,520,258,240
# llama.cpp 靠 `-00001-of-00002` 这个文件名去自动找下一片。
# 合并成一个文件后，它找不到那个 engram 张量，加载会失败。
#
# 如果合并用的是纯二进制拼接（copy /b、cat、FileStream），按边界切回来就行，
# 不用重下 36 GB。
#
# 用法：
#   powershell -ExecutionPolicy Bypass -File restore-gguf-shards.ps1 -Merged "C:\...\合并.gguf" -OutDir "C:\models\qwen4"

param(
    [string]$Merged,
    [string]$OutDir
)

$ErrorActionPreference = 'Stop'

if (-not $Merged) { $Merged = Read-Host "合并后的 .gguf 完整路径" }
if (-not (Test-Path $Merged)) { throw "找不到文件：$Merged" }
if (-not $OutDir) { $OutDir = Split-Path $Merged -Parent }
if (-not (Test-Path $OutDir)) { New-Item -ItemType Directory -Path $OutDir | Out-Null }

$PART1 = 24719106144
$PART2 = 11520258240
$TOTAL = $PART1 + $PART2

$actual = (Get-Item $Merged).Length
Write-Host ""
Write-Host "源文件 ：$Merged"
Write-Host "实际大小：$actual 字节"
Write-Host "预期大小：$TOTAL 字节"
if ($actual -ne $TOTAL) {
    Write-Warning "大小对不上，可能不是纯二进制拼接（或者当初就没下完）。仍按边界切，切完必须核对。"
}
Write-Host ""

$n1 = Join-Path $OutDir "Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf"
$n2 = Join-Path $OutDir "Qwen4-35B-A3B-UD-Q4_K_XL-00002-of-00002.gguf"

function Copy-Range {
    param($Src, $Dst, $Offset, $Length)
    $in = [IO.File]::OpenRead($Src)
    try {
        $in.Position = $Offset
        $out = [IO.File]::Create($Dst)
        try {
            $buf = New-Object byte[] (8MB)
            $left = $Length
            while ($left -gt 0) {
                $n = [Math]::Min($buf.Length, $left)
                $r = $in.Read($buf, 0, $n)
                if ($r -le 0) { throw "提前读到文件末尾，还差 $left 字节" }
                $out.Write($buf, 0, $r)
                $left -= $r
            }
        } finally { $out.Close() }
    } finally { $in.Close() }
}

Write-Host "切分片 1（24.7 GB）..."
Copy-Range $Merged $n1 0 $PART1
Write-Host "切分片 2（11.5 GB）..."
Copy-Range $Merged $n2 $PART1 $PART2

$s1 = (Get-Item $n1).Length
$s2 = (Get-Item $n2).Length

Write-Host ""
Write-Host "完成："
Write-Host ("  {0}  {1} 字节  {2}" -f (Split-Path $n1 -Leaf), $s1, $(if ($s1 -eq $PART1) { "OK" } else { "!! 应为 $PART1" }))
Write-Host ("  {0}  {1} 字节  {2}" -f (Split-Path $n2 -Leaf), $s2, $(if ($s2 -eq $PART2) { "OK" } else { "!! 应为 $PART2" }))
Write-Host ""
Write-Host "下一步：用记事本打开 run-qwen4.bat，把 MODEL 改成上面的分片 1 路径，然后双击。"
Write-Host "原来的合并文件确认无误后再删。"
