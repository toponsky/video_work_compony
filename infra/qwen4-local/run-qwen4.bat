@echo off
chcp 65001 >nul
REM ============================================================
REM  Qwen4-35B-A3B 启动脚本  (RTX 5090 32GB)
REM  改下面两行路径，然后双击本文件。
REM  起服务后浏览器开 http://127.0.0.1:8080 ，OpenAI 兼容接口在 /v1
REM ============================================================

set "LLAMA_BIN=C:\llama.cpp\llama-server.exe"
set "MODEL=C:\models\Qwen4-35B-A3B-GGUF\Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf"

if not exist "%LLAMA_BIN%" (
  echo [错误] 找不到 llama-server.exe：%LLAMA_BIN%
  echo        去 https://github.com/ggml-org/llama.cpp/releases 下 b12969 之后的 win-cuda 包
  pause & exit /b 1
)
if not exist "%MODEL%" (
  echo [错误] 找不到模型分片：%MODEL%
  echo        只指第一个分片 -00001-of-00002，同目录要有 -00002-of-00002
  pause & exit /b 1
)

echo.
echo [1/2] 先让 ComfyUI 卸载显存（失败不影响，继续）
curl -s -X POST http://192.168.178.104:8188/free -H "Content-Type: application/json" -d "{\"unload_models\":true,\"free_memory\":true}"
echo.

echo [2/2] 启动 llama-server :8080
echo    显存预期 24.7 GB 上卡 + engram 11.5 GB 走内存
echo.
"%LLAMA_BIN%" ^
  -m "%MODEL%" ^
  --spec-type draft-mtp --spec-draft-n-max 2 ^
  --load-mode mmap --lazy-mode on -ot per_layer_token_embd=CPU ^
  -c 32768 -ngl 99 ^
  --host 0.0.0.0 --port 8080 ^
  --temp 1.0 --top-p 0.95 --top-k 20 --min-p 0.0 ^
  --jinja

echo.
echo llama-server 已退出（代码 %ERRORLEVEL%）
echo 常见原因：
echo   显存不足   -^> 换 UD-IQ4_XS，或把 -c 降到 16384
echo   缺 DLL     -^> cudart 包没解压到同一目录
pause
