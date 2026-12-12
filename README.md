# PROJECT ZERO-BEACON · 校園走廊影像定位

用走廊本身的視覺特徵估計相機位置，無須增設定位基地台。

**目前在學習單 2-4-2 原型驗證階段。** 兩圈影片已建成三維地圖，預留影格可以回傳相對 XYZ。下一個實驗節點是現場量測與公尺座標校正。能否定位在 **1 公尺內**，仍待獨立拍攝的照片驗證。

**[目前進度與下一步](docs/project/progress.md)**　·　[現場量測指南](docs/guides/field-measurement.md)　·　[節點上傳方式](CONTRIBUTING.md)

## 已經做到什麼

| 成果 | 目前證據 |
| --- | --- |
| [兩圈影片建圖](docs/experiments/01-video-mapping.md) | 219 張建圖影格中有 215 張估出相機位置，重建出 31,249 個三維特徵點。98.2% 是建圖影格註冊率。 |
| [單張影像定位](docs/experiments/02-held-out-localization.md) | 同一趟拍攝中預留的 10 張影格，有 9 張回傳 XYZ。這 10 張的處理時間中位數為 1.89 秒。另測 1 張純灰圖，系統拒絕定位。 |
| [環狀走廊對齊](docs/experiments/03-rectangular-loop.md) | 原始兩條長邊偏離平行約 20°。依已知長方形配置對齊影片 A 的四段路徑，保留原始雙圈模型供比對。 |
| [3D 特徵點檢視器](docs/guides/feature-points.md) | 在本機點選或依 COLMAP 點號搜尋，查看原始或對齊座標系中的 X、Y、Z、觀測次數與重投影誤差。 |

![上圖是依現場形狀分段對齊的結果，下圖保留原始路徑](records/v1/rectangular-fit.png)

## 去哪裡找檔案

| 我要做什麼 | 位置 |
| --- | --- |
| 查目前階段、未完成項目與驗收方式 | [專案進度](docs/project/progress.md) |
| 了解某次實驗做了什麼、有哪些限制 | [實驗紀錄](docs/experiments/) |
| 到現場量測、拍校正照與測試照 | [操作指南](docs/guides/) |
| 核對公開數據、圖表與設定 | [結果索引](records/README.md) |
| 在 Colab 建圖或跑照片定位 | [兩份筆記本](notebooks/) |
| 在本機重現定位、檢查或幾何對齊 | [Python 工具](tools/) |

## 開始執行

- **用兩支影片建圖**。開啟 [Colab 影片建圖筆記本](https://colab.research.google.com/github/jimmyhuhuhuhu/schoolmap/blob/main/notebooks/ZERO-BEACON-Video-Colab.ipynb)，核對鏡頭與畫面方向後抽幀並建圖。本機檢查可執行以下指令，輸入目錄須包含 `sparse/` 和 `registration.csv`。

  ```sh
  python -m pip install -r requirements.txt
  python tools/check_map.py path/to/unpacked_model --out review
  ```

- **用實拍照片驗證 HLoc**。先按[指南](docs/guides/field-measurement.md)準備建圖照、校正座標與獨立測試照，再開啟 [Colab 照片定位筆記本](https://colab.research.google.com/github/jimmyhuhuhuhu/schoolmap/blob/main/notebooks/ZERO-BEACON-Colab.ipynb)。這條流程會從照片另建地圖。影片實驗的 9 / 10 來自 SIFT 與 PyCOLMAP。

公開倉庫只收錄程式、文件、可公開的實驗摘要和示意圖。原始影片、實拍影格、查詢照片、特徵索引、完整模型與離線 3D 檔留在本機。
