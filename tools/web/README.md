# ZERO-BEACON 校園影像定位網頁

[在手機或電腦開啟定位頁](https://jimmyhuhuhuhu.github.io/schoolmap/)

目前只支援已建圖的二樓環狀走廊。沿走廊斜拍，把近處門框與遠方轉角一起拍進去。拍完或選檔後會自動開始定位，點「數據」可以查看有效配對。照片與最近 30 次測試只暫存在這一頁，重整前可匯出 CSV。想離線使用可下載 [index.html](../../docs/index.html) 後用瀏覽器開啟。部分裝置需要 HTTPS 才能啟用相機。

## 從原始碼建置

在專案根目錄執行以下指令。測試環境為 Python 3.12、NumPy 2.3.5、OpenCV 4.12.0 及 Node.js 24。重建可用下列符合套件宣告的相依版本。不同平台與相依版本可能會改變近似搜尋結果。

```sh
python -m pip install numpy==2.2.6 opencv-python==4.12.0.88
python tools/web/build.py
node tools/web/test.cjs
python -m http.server 8000 --directory docs --bind 127.0.0.1
```

開啟 http://127.0.0.1:8000/ 。建置程式只從專案原有的 [V2 地圖包](../../records/v2/) 取出地標，建立分層 k-means 索引後包入網頁。正式版本使用 GitHub Pages 的 main 分支和 /docs 目錄。

## 檔案與判定方式

- [view.html](view.html) 與 [icons.json](icons.json) 定義操作介面及圖示。
- [app.js](app.js) 處理相機、圖片解碼、EXIF 等效焦距、Web Worker、紀錄及 CSV 匯出。沒有焦距時以多個候選焦距求解，可能影響結果。HEIC 解碼取決於瀏覽器支援。
- [vision.js](vision.js) 以 JavaScript 實作 SIFT、RootSIFT、近似最近鄰配對、P3P 抽樣和姿態細化。內點需要在相機前方且重投影誤差小於 3 px。至少 18 個內點、占配對 30% 且覆蓋 5% 畫面才通過。離走廊中心線超過 3.2 m 或相對高度超過 ±2.5 m 也會退回。這兩個範圍是原型設定，仍待校準。
- [map.js](map.js) 使用 V2 轉角座標，X 軸沿 AB。樓層圖中的房間、中庭與樹木是示意，標記為相機估計位置。
- [build.py](build.py) 產生可單檔使用的網頁。[test.cjs](test.cjs) 使用人工合成的配對和影像，檢查解算、空白、重複紋理、覆蓋不足及越界退回。

## 2026 年 12 月 30 日測試

使用 12 月 23 日拍攝的 30 張獨立測試照。Edge 在本機測試頁走相同的照片解碼、縮放和定位程式，17 張原始 JPG 有 10 張通過，13 張 HEIC 先在本機轉成長邊 768 px 的灰階 PNG，沒有 EXIF，13 張都通過。合計 23/30 回傳座標、7/30 退回。原生手機相機及直接 HEIC 選檔仍待實機驗證。這組結果無法用來比較手機型號，也不能當成公尺精度。

下一步是量測獨立拍攝點，加入樓層外和特徵不足的負樣本，統計實際誤差、誤接受率及延遲。請勿提交原始照片、影片或含個資的測試紀錄。
