# 桌面「會議錄音」捷徑執行的腳本：問標題 → 錄音 → 轉逐字稿 → 開啟資料夾
$ErrorActionPreference = 'Stop'
$Host.UI.RawUI.WindowTitle = '會議錄音'
Set-Location -LiteralPath $PSScriptRoot

$uv = (Get-Command uv -ErrorAction SilentlyContinue).Source
if (-not $uv) {
    $uv = Join-Path $env:LOCALAPPDATA 'Microsoft\WinGet\Packages\astral-sh.uv_Microsoft.Winget.Source_8wekyb3d8bbwe\uv.exe'
}
if (-not (Test-Path -LiteralPath $uv)) {
    Write-Host '找不到 uv，請先安裝 uv。' -ForegroundColor Red
    Read-Host '按 Enter 關閉'
    exit 1
}

Write-Host '=== 會議錄音 ===' -ForegroundColor Cyan
$title = (Read-Host '會議標題（直接按 Enter 用 meeting）').Trim()
if (-not $title) { $title = 'meeting' }
# 檔名不能有 \ / : * ? " < > |
$title = $title -replace '[\\/:*?"<>|]', '_'

Write-Host ''
Write-Host '[Enter] 停止錄音   [P] 暫停/繼續' -ForegroundColor Yellow
Write-Host ''

& $uv run meeting-recorder -t $title
$code = $LASTEXITCODE

Write-Host ''
if ($code -eq 0) {
    Write-Host '完成！檔案在 meetings 資料夾。' -ForegroundColor Green
    Start-Process explorer.exe (Join-Path $PSScriptRoot ('meetings\' + (Get-Date -Format yyyy)))
} else {
    Write-Host "執行失敗（代碼 $code），請把上面的訊息給 Claude 看。" -ForegroundColor Red
}
Read-Host '按 Enter 關閉'
