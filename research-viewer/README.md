# 離線單一會話研究閱讀器

只處理經帳號本人合法匯出的單一私人會話 JSON。此功能不取得密鑰、不解密、不讀取微信程序記憶體，也不連線、不上傳。公開 GitHub 僅放程式碼，勿提交資料。

1. 以既有合法匯出流程取得指定會話的 JSON，確認發送者與時間。
2. 在本機用 `python tools/pack_research_session.py --input /path/to/export.json --session EXACT_SESSION_ID --output /path/outside/repo/new-folder` 打包。
3. 手機或電腦可直接開啟 `conversation.html`（含私密資料，不須網路）；也可開啟通用 `index.html` 後選取 `conversation.json`。向 AI 提供單一會話 JSON 或 TXT 即可，勿提供密鑰或全帳號資料庫。
4. `manifest.json` 提供筆數、發送方向、日期範圍與 SHA-256。完整同步必須另外核對微信，不因打包成功即視為完整。

輸出未加密。關閉網頁或清空畫面不會刪除原始檔；請妥善保管。僅保留文字及訊息類型標記，不包含語音或圖片二進位。文字本身仍可能含敏感個資。

驗證：`python tools/check_research_bundle.py`（合成資料）。
