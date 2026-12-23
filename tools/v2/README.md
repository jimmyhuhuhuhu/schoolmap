# 四圈建圖實驗程式

這裡保留 2026 年 12 月 19 日使用的腳本。只想查看地圖或試跑定位，可直接下載[完整地圖包](../../records/v2/)，不必重新建圖。另有[照片與影片兩份 Colab 筆記本](../../notebooks/v2/)，屬於另一套實驗流程。

## 當時的操作順序

| 步驟 | 腳本 | 輸入與結果 |
| --- | --- | --- |
| 1. 初檢 | [qc.py](qc.py)、[sample.py](sample.py)、[sample45.py](sample45.py) | 用 FFprobe 取得關鍵影格時間，對照相鄰配對和不同抽幀頻率。詳見[影片初檢](../../records/v2/ZERO-BEACON-Video-QC.md)。 |
| 2. 第一次建圖 | [features.py](features.py)、[pairs.py](pairs.py)、[extra.py](extra.py)、[solve.py](solve.py) | 先處理 417 張，再補到 474 張。合併配對後有 1,757 組通過檢查，最大模型註冊 336 張。 |
| 3. 找中斷處 | [diagnose.py](diagnose.py)、[links.py](links.py)、[missing.py](missing.py) | 檢查共視特徵、三張影格間的連續性與未註冊時段。 |
| 4. 補幀 | [more.py](more.py)、[extend.py](extend.py) | 補入 155 張，新增 920 組配對。從第一次的主模型繼續重建，最終註冊 629 張。 |
| 5. 換算公尺 | [analyze.py](analyze.py)、[measure.py](measure.py) | 在平面上擬合四段直線，依 AB 的實測長度做等比例轉換。 |
| 6. 匯出與驗證 | [export.py](export.py)、[locate.py](locate.py)、[report.py](report.py)、[viewer.tpl](viewer.tpl)、[test-viewer.cjs](test-viewer.cjs)、[package.py](package.py) | 匯出 COLMAP 模型、點雲和定位特徵，測試預留影格，產生平面圖、互動檢視器與 ZIP。 |

## 執行環境與限制

本機使用 Python 3.12、PyCOLMAP 3.13.0、NumPy 2.3.5、OpenCV 4.12.0 和 Pillow。平面圖使用 Windows 微軟正黑體，檢視器測試使用 Node.js。

這些腳本依賴當時的抽幀資料夾和執行順序。原始影片與中間影格沒有隨附，所以從零重建需要自行準備素材。請另建實驗目錄，在裡面建立 work 和 outputs 兩個子目錄，將本資料夾的腳本複製進 work。只使用自己產生的 pickle 快取。

初檢從實驗目錄執行，需先備妥 work 下的影片片段、時間表與轉正後的影格。其餘建圖腳本大多會切換到腳本目錄，檔名和時間區間對應原來四支影片。以下記錄已有第一輪配對及補幀影格時的主要指令。請在乾淨的實驗目錄執行，以免沿用舊的資料庫。

```sh
python work/solve.py run1 joint.pkl
python work/more.py
python work/extend.py run1 run3
python work/analyze.py run3/models/0 final
python work/measure.py final
python work/export.py run3/models/0 final
python work/report.py final
node work/test-viewer.cjs
python work/package.py final
```

若只驗證 3D 操作，把解壓得到的 ZERO-BEACON-3D.html 放在實驗目錄下的 outputs，執行上方的 Node.js 指令即可。
