# meeting-recorder

錄音 → 本機轉逐字稿（[faster-whisper](https://github.com/SYSTRAN/faster-whisper)，音檔不上傳）→ 用 Claude Code 整理重點。

僅支援 Windows。

## 安裝

需要 [uv](https://docs.astral.sh/uv/)。

```powershell
uv sync
```

第一次轉逐字稿時會自動下載 whisper 模型（約 1.6GB）到 `models\`。

## 使用

```powershell
uv run meeting-recorder -t 店鋪叫貨討論
```

- `Enter` 停止、`P` 暫停/繼續；`Ctrl+C` 中斷也會保留已錄的部分
- 停止後自動轉逐字稿，產生 `meetings\<年>\<日期>_<標題>.wav / .txt / .md`
- 完成後在 Claude Code 說「整理會議 <檔名>」，依 [CLAUDE.md](CLAUDE.md) 的規則填好會議筆記

| 參數 | 說明 |
|---|---|
| `-t, --title` | 會議標題，用於檔名 |
| `-a, --audio <檔案>` | 不錄音，直接轉現有音檔（wav / mp3 / m4a） |
| `-l, --lang` | `zh`（預設）/ `en` / `auto` |
| `-m, --model` | whisper 模型，預設 `large-v3-turbo`；電腦較慢可改 `small` |

`meetings\`、`models\` 不會進 git。
