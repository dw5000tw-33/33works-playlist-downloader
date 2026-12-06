# 33 Works Playlist Downloader｜系列影片下載器

一個連結，下載整個系列。貼上 YouTube 播放清單網址，取得打包好的影片 ZIP，方便將素材帶進本機剪輯流程。支援繁體中文與英文介面。這個工具面向一般使用者，並不限於教會見證影片。

One link, the whole video series. Paste a YouTube playlist URL and receive the available videos in a ZIP for your local editing workflow. The interface supports Traditional Chinese and English.

> **Project status / 專案狀態：** The Windows desktop bundle has been built. The web version is source code ready for hosting; **it is not live yet and a real playlist download has not been verified**. Windows 桌面版已打包；網頁版尚未上線，也尚未完成實際清單下載驗證。

## 網頁版（開發中）

`web/` 是「貼上一個播放清單，取得整批 ZIP」的網站原型。它包含中英雙語網頁、Python 下載服務及 Dockerfile；需要有足夠磁碟空間、網路流量與可持續運行的主機。**尚未部署為公開網站，也尚未完成真實播放清單下載測試**。GitHub Pages 只能放靜態頁面，無法完成影片抓取與打包。

本機開發：`pip install -r web/requirements.txt`，安裝 ffmpeg 後，在 `web/` 執行 `uvicorn server:app --reload`，開啟 `http://127.0.0.1:8000`。公開部署前須評估 8 GB 單次下載造成的儲存與流量成本，並增設使用者配額、防濫用、工作持久化及錯誤回報。

English: install `web/requirements.txt` and ffmpeg, run `uvicorn server:app --reload` from `web/`, then visit `http://127.0.0.1:8000`. A public deployment requires adequate storage, bandwidth, quotas and abuse controls. Do not deploy this prototype to a shared production server as-is.

## Windows 桌面版（已打包，保留）

供已取得影片使用許可的同工，在 Windows 電腦上把 YouTube 播放清單下載成可供本機 AI 剪輯的素材。程式碼可以放在 GitHub，下載的影片留在電腦的儲存資料夾。

## 使用方式

1. 到專案的 **Actions → Build Windows downloader**，開啟最近一次成功執行的紀錄，下載 `Windows-見證影片下載器` 成品並解壓縮。GitHub 可能要求先登入才能下載 Actions 成品。
2. 把解壓縮後的三個 `.exe` 放在同一個資料夾。雙擊 `TestimonyPlaylistDownloader.exe`。
3. 每行貼一個播放清單網址，選擇儲存位置，再按「開始批次下載」。
4. 從輸出資料夾讀取影片供 AI 剪輯。每部影片旁的 `.info.json` 保存來源資料；`downloaded.txt` 用來避免重複下載。請勿刪掉它。

如需從原始碼執行：安裝 [Python 3](https://www.python.org/downloads/windows/)（含 Python Launcher），下載專案 ZIP 並解壓縮，先雙擊 `install.bat`，再雙擊 `start.bat`。高畫質音畫合併須將 [ffmpeg](https://ffmpeg.org/download.html) 放在程式旁或加入 PATH；Actions 成品已包含它。

例如「病得醫治見証」：

`https://www.youtube.com/playlist?list=PLIj_LnxugHQ6HhUwjavneA7aKOzUGvLlS`

原始網址若為 `watch?v=...&list=...` 也能貼入，程式會擷取整個播放清單。下載可能受影片是否公開、網路連線、YouTube 限制及可用格式影響。先用一個清單測試，確認影片可播放且 AI 工具能讀取後再擴大使用。影片含見證者肖像及敘述時，請依教會取得的授權範圍剪輯與發布。
