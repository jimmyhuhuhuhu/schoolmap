# PROJECT ZERO-BEACON · 走廊影像定位

用相機拍到的建築特徵建立三維地圖，再測試一張新照片能否找回鏡頭的 XYZ 座標。第一階段先檢查兩支反向繞行影片能否建立共用地圖。

## 為什麼走廊看起來是歪的？

現場是長方形環狀走廊。原始模型中，影片 A 的兩條長邊偏離平行約 20°。我們依已知的四個轉角分段對齊，保留原始模型以便比對。**圖中的長方形是加入的條件，尚未驗證實際尺寸。**

![四段走廊的對齊結果及原始雙圈路徑](records/v1/rectangular-fit.png)

[查看轉角依據、限制與重現步驟](docs/experiment-03.md)

## 第一次實拍建圖

兩支 4K 影片共取出 219 張影格。COLMAP 在同一個模型中估出了 215 張的相機位置，重建 31,249 個三維特徵點，其中 1,118 個點能在兩支影片中找到。相機路徑仍有局部漂移，完整的走廊形狀和公尺尺度有待驗證。

| 影片 | 片長 | 註冊影格 | 註冊率 |
| --- | ---: | ---: | ---: |
| A | 158.39 秒 | 127 / 127 | 100.0% |
| B | 114.55 秒 | 88 / 92 | 95.7% |
| 合計 | 272.94 秒 | 215 / 219 | 98.2% |

**98.2% 只代表建圖影格的註冊率。** 新照片能否定位、定位誤差是否小於 1 公尺、回應是否快於 3 秒，都需要分開測試。

[閱讀原型驗證紀錄](docs/experiment-01.md) · [查看逐格檢查表](records/v1/continuity.csv) · [查看俯視圖](records/v1/plan.png)

## 預留影格定位測試

同兩支影片另取 10 張未用於建圖的影格，9 張通過幾何檢查並回傳相對 XYZ。1 張實拍影格因特徵過度集中而被拒絕，空白對照圖也被拒絕。10 張實拍影格的處理時間中位數為 1.89 秒。拍攝環境相同且未量測座標，仍需另拍照片驗證實際誤差。

[定位測試方法與限制](docs/experiment-02.md) · [逐張測試數據](records/v1/localization.csv)

## 如何執行

1. 在 [Colab 開啟影片建圖筆記本](https://colab.research.google.com/github/jimmyhuhuhuhu/schoolmap/blob/main/notebooks/ZERO-BEACON-Video-Colab.ipynb)。使用有權處理的兩段影片，先核對畫面方向、投影和鏡頭格式，再執行抽幀及建圖。
2. 下載並解壓建圖結果。在本機執行下列指令，檢查相鄰影格能否連成可信的路徑。輸入目錄須含 `sparse/` 及 `registration.csv`。

   ```sh
   python -m pip install -r requirements.txt
   python tools/check_map.py path/to/unpacked_model --out review
   ```

3. 依照[量測指南](docs/field-guide.md)另外採集有座標的建圖照、校正點與測試照，使用 [HLoc 照片定位筆記本](https://colab.research.google.com/github/jimmyhuhuhuhu/schoolmap/blob/main/notebooks/ZERO-BEACON-Colab.ipynb)量測公尺誤差及延遲。這份筆記本會以照片另外建圖，無法直接讀取上一步的 SIFT 地圖。

## 資料範圍

公開版本包含程式、無影像的統計表和相對座標示意圖。原始影片、實拍影格、特徵資料庫和完整三維模型保留在本機。分享自行執行過的筆記本前，請清除含原始畫面的輸出。
