# V2 四圈走廊地圖

[下載完整 ZIP](https://github.com/jimmyhuhuhuhu/schoolmap/raw/refs/heads/main/records/v2/ZERO-BEACON-V2-Map.zip) · [建圖與誤差分析](../../docs/experiments/04-four-laps.md) · [程式與操作步驟](../../tools/v2/)

解壓後直接用瀏覽器開啟 `ZERO-BEACON-3D.html`。拖曳旋轉、滾輪縮放，也可以分別開關四圈軌跡和特徵點。要看完整點雲，可在 CloudCompare 或 Blender 匯入 `corridor.ply`。COLMAP 可直接讀取 `sparse/`。

![四圈走廊軌跡與實測參考框](ZERO-BEACON-Plan.png)

| 階段 | 可查閱的資料 | 用途 |
| --- | --- | --- |
| 初檢 | [錄影檢查](ZERO-BEACON-Video-QC.md) · [9845](qc9845.json) · [9846](qc9846.json) · [9847](qc9847.json) · [9848](qc9848.json) | 每列為取樣秒數、特徵數、與下一張配對的內點數。最後一張沒有下一張。 |
| 建圖 | [第一次設定](run1-params.json) · [補幀後設定](run3-params.json) · [影格時間](frames.json) · [模型統計](stats.json) | 設定檔的快照目錄改用相對路徑。統計檔中的距離仍需乘上比例。 |
| 公尺換算 | [尺度與轉角](scale.json) · [相機位置與朝向](trajectory.csv) | AB 是比例基準，Z 以鏡頭中心高度中位數為零。 |
| 預留影格定位 | [逐張結果](trials.json) · [定位程式](../../tools/v2/locate.py) | 12 張取自建圖影片，另有 1 張純灰控制圖。時間內插只能檢查同一模型內的一致性。 |

## 使用定位特徵

在解壓後的目錄執行以下指令，將 example.jpg 換成同鏡頭、同錄影模式的直式 9:16 影格。1080p 60 fps 請改用 `--mode 1080p60`。

```sh
python -m pip install numpy opencv-python
python locate.py example.jpg --mode 4k30
```

`landmarks.npz` 含 32,111 筆三維地標與 128 維描述子。2026 年 12 月 23 日重新載入模型，核對地標座標，重跑 12 張預留影格和 1 張純灰圖。12 張都通過，純灰圖被拒絕。另測試 3D 檢視器的旋轉、縮放、重設和圖層切換。

原始 ZIP 保留 12 月 19 日的實驗記錄及當時的使用說明。公開版本不含校園原始錄影、實拍影格或查詢照片。

**完整 ZIP 的 SHA-256**

```text
55f4ee2782ebe445c4104bc4ddd94ce86dbc351a012d2383aa880d84892840c0
```
