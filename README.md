# 33 Works Playlist Downloader｜系列影片下載器

一個連結，下載整個系列。工具在自己的電腦開啟中英雙語操作頁面；貼上 YouTube 播放清單網址，影片直接儲存在本機資料夾，方便剪輯。

One link, the whole video series. Run the tool on your own computer, open its bilingual page in your browser, paste a YouTube playlist URL, and save videos locally.

> **Project status / 專案狀態：** The browser-based local Windows tool is being packaged; **a real playlist download has not yet been verified**. 本機網頁版正在打包；尚未完成實際清單下載驗證。

## 使用者下載方式 / For Windows users

1. 到 **Actions → Build Windows downloader** 找到成功的執行紀錄，下載成品並解壓縮。
2. 將三個 `.exe` 放在同一個資料夾，雙擊 `33WorksPlaylistDownloader.exe`；工具會在瀏覽器開啟**本機頁面**。
3. 選資料夾，貼上整個播放清單的網址，按「下載整個系列」。影片由你的電腦下載，保留在你選的資料夾；下次同清單會略過完成的影片。

English: download the Windows bundle from Actions, extract all three `.exe` files together, and open `33WorksPlaylistDownloader.exe`. A local browser page opens; choose a folder, paste a playlist URL, and start downloading.

## 公開伺服器原型（暫不部署）

`web/server.py` 與 Dockerfile 是早期由伺服器下載並提供 ZIP 的原型，**不作為目前產品使用，也不部署**。目前主要產品是 `local_app.py`：頁面雖在瀏覽器顯示，下載仍完全由使用者自己的電腦進行。GitHub Pages 只能放靜態頁面，無法完成下載工作。

開發者若要從原始碼啟動目前的本機網頁：安裝 Python 3 與 yt-dlp，備妥 ffmpeg，執行 `python local_app.py`。公開伺服器原型不能直接用於正式網站，還需要處理容量、流量、配額與防濫用。

## 舊版桌面視窗（保留原始碼）

`app.py` 是最初的視窗版原型；正式方向改為本機瀏覽器操作頁面。

例如「病得醫治見証」：

`https://www.youtube.com/playlist?list=PLIj_LnxugHQ6HhUwjavneA7aKOzUGvLlS`

原始網址若為 `watch?v=...&list=...` 也能貼入，程式會擷取整個播放清單。下載可能受影片是否公開、網路連線、YouTube 限制及可用格式影響。請先用一個清單測試，確認影片可播放且剪輯工具能讀取後再擴大使用；僅下載有權使用的影片。
