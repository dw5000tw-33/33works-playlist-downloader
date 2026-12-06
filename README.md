# 見證影片播放清單下載器

供已取得影片使用許可的同工，在 Windows 電腦上把 YouTube 播放清單下載成可供本機 AI 剪輯的素材。程式碼可以放在 GitHub，下載的影片留在電腦的儲存資料夾。

## 使用方式

1. 在區長的 Windows 電腦安裝 [Python 3](https://www.python.org/downloads/windows/)；安裝時啟用 Python Launcher (`py`)。
2. 下載本專案 ZIP 並解壓縮；雙擊 `install.bat` 安裝 [yt-dlp](https://github.com/yt-dlp/yt-dlp)。
3. 建議再安裝 [ffmpeg](https://ffmpeg.org/download.html) 並加入 PATH，以合併高畫質影片與音訊。沒有 ffmpeg 時，部分影片可能只能取得單一格式或合併失敗。
4. 雙擊 `start.bat`，每行貼一個播放清單網址，選擇儲存位置，再按「開始批次下載」。
5. 從輸出資料夾讀取影片供 AI 剪輯。每部影片旁的 `.info.json` 保存來源資料；`downloaded.txt` 用來避免重複下載。請勿刪掉它。

例如「病得醫治見証」：

`https://www.youtube.com/playlist?list=PLIj_LnxugHQ6HhUwjavneA7aKOzUGvLlS`

原始網址若為 `watch?v=...&list=...` 也能貼入，程式會擷取整個播放清單。下載可能受影片是否公開、網路連線、YouTube 限制及可用格式影響。先用一個清單測試，確認影片可播放且 AI 工具能讀取後再擴大使用。影片含見證者肖像及敘述時，請依教會取得的授權範圍剪輯與發布。
