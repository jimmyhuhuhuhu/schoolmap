# 公開實驗結果

## V2 四圈建圖

[完整地圖與操作](v2/) · [平面圖](v2/ZERO-BEACON-Plan.png) · [實驗過程](../docs/experiments/04-four-laps.md) · [程式](../tools/v2/)

## V1 雙圈建圖

[`v1/`](v1/) 收錄第一次校園影片實驗的公開結果。先看下表找檔案，再到[實驗紀錄](../docs/experiments/)查方法。影片、逐張實拍照片與完整模型只存本機。

| 想知道什麼 | 檔案 | 怎麼讀 |
| --- | --- | --- |
| 兩圈有多少影格、共同三維點和註冊影格 | [summary.json](v1/summary.json) | `registered` 分影片列出主模型註冊張數，`cross_tracks` 是兩圈都有觀測的三維點數。 |
| 原始路徑在哪裡中斷 | [continuity.csv](v1/continuity.csv) · [plan.png](v1/plan.png) | 一列是一張建圖影格。`registered` 表示估出位置，`link_prev` 表示與同片上一張通過連線檢查。 |
| 預留影格有沒有回傳座標、花多久 | [localization.csv](v1/localization.csv) | `accepted` 是是否回傳，`seconds` 是本機單張耗時。計算實拍結果時排除 `control=True` 的純灰圖。 |
| 長方形是怎麼對齊的 | [corners.json](v1/corners.json) · [rectangular-fit.png](v1/rectangular-fit.png) | 前者為人工選定的影片 A 路段端點，後者比較原始及分段對齊結果。兩個座標系要分開解讀。 |

同一版的補充檢查可放在現有目錄，並在相應實驗紀錄說明。日後更換資料集或主要模型時，另建版本目錄，比較時保留這次的基準。
