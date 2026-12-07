# 33 Works Playlist Downloader｜系列影片下載器

一個連結，下載整個系列。工具在自己的電腦開啟中英雙語操作頁面；貼上 YouTube 播放清單網址，影片直接儲存在本機資料夾，方便剪輯。

One link, the whole video series. Run the tool on your own computer, open its bilingual page in your browser, paste a YouTube playlist URL, and save videos locally.

> **Project status / 專案狀態：** Python source is available. The local page and API have passed basic checks; **a real playlist download has not yet been verified**. Python 原始碼已提供，本機頁面與操作接口通過基本檢查；尚未完成實際播放清單下載驗證。

## Windows 使用方式

1. 安裝 [Python 3](https://www.python.org/downloads/windows/)；安裝時勾選「Add Python to PATH」。
2. 在 GitHub 專案點 **Code → Download ZIP**，解壓縮到電腦。**請保留 `local_app.py` 與 `web/public/index.html` 的資料夾結構。**
3. 在解壓後的資料夾開啟 PowerShell，依序執行：

   ```powershell
   py -3 -m pip install -r requirements.txt
   py -3 local_app.py
   ```

4. 瀏覽器會開啟本機工作面板。貼上含 `list=` 的播放清單網址，按「讀取清單」預覽影片標題；選擇儲存資料夾後按「下載整個系列」。面板右側顯示進度，左側顯示清單，適合直接錄製操作示範。用完請點「結束工具」。下次執行相同清單會略過已下載影片。

面板會在這台電腦記住最近使用的播放清單、當時的儲存資料夾與日期；點選紀錄可帶回清單網址。紀錄保存在使用者電腦，不會上傳到 GitHub。面板下方提供免費使用說明、LINE 官方回饋入口與自由支持連結。

這個頁面只在你的電腦啟動，不是公開網站；影片也直接儲存在你的電腦。`requirements.txt` 會安裝 yt-dlp 與所需的 FFmpeg 套件；首次安裝需要網路。請不要只下載單獨的 `.py`，操作頁面的 HTML 也必須一起保留。

### 讀取清單失敗時

面板現在會顯示 yt-dlp 回報的具體錯誤。若清單在瀏覽器能播放，先在專案資料夾開啟 PowerShell，執行 `py -3 -m pip install -U yt-dlp`，關閉並重新啟動 `py -3 local_app.py`。若仍失敗，請保留面板中的完整錯誤文字；在瀏覽器登入 YouTube 不代表 Python 工具能取得相同權限。

## English instructions

1. Install [Python 3](https://www.python.org/downloads/windows/) and enable **Add Python to PATH**.
2. Download this repository with **Code → Download ZIP**, then extract it. Keep `local_app.py` and `web/public/index.html` in their original locations.
3. Open PowerShell in the extracted folder. Run `py -3 -m pip install -r requirements.txt`, then `py -3 local_app.py`.
4. In the local dashboard, paste a playlist URL containing `list=`, select **Preview playlist**, choose a save folder, then select **Download the series**. The playlist stays visible beside the download progress. Use **Exit tool** when finished.

The tool downloads to your own computer. A later run skips videos already recorded in `downloaded.txt`. Some videos may be unavailable due to access or format restrictions.

If preview fails, read the detailed extractor error in the dashboard. Update yt-dlp with `py -3 -m pip install -U yt-dlp` in PowerShell, then restart `py -3 local_app.py`. Browser sign-in does not automatically grant access to the Python tool.

Recent playlists, save locations and dates are stored on your computer. The dashboard also offers feedback and optional support links; the tool remains free to use.

例如「病得醫治見証」：

`https://www.youtube.com/playlist?list=PLIj_LnxugHQ6HhUwjavneA7aKOzUGvLlS`

原始網址若為 `watch?v=...&list=...` 也能貼入，程式會擷取整個播放清單。下載可能受影片是否公開、網路連線、YouTube 限制及可用格式影響。請先用一個清單測試，確認影片可播放且剪輯工具能讀取後再擴大使用；僅下載有權使用的影片。
