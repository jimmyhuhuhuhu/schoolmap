# 查看特徵點的三維位置

用瀏覽器開啟本機成果資料夾中的 **ZERO-BEACON-Feature-Points.html**。模型資料已內嵌，直接開啟即可使用。

1. 在點雲上點選一個點，橘色圓圈會標出位置。右側顯示該點的 COLMAP 點號和 X、Y、Z。拖曳可旋轉，滾輪或加減按鈕可縮放，按住 Shift 拖曳可平移。
2. 想再次查看同一點，在「依 COLMAP 點號查詢」輸入點號。按「查詢」會將其移至畫面中央。「複製 XYZ」可取得完整精度的三個座標。
3. 切換「原始模型」或「長方形對齊」比較同一點。兩種視圖使用各自的相對座標系，公尺尺度待現場校正。只有原始模型收錄的點，從對齊版搜尋時會自動切回原始模型。
4. 「顯示全點」可查看包含遠處特徵在內的整個範圍。「斜視」或「俯視」可回到主要點雲。

「觀測次數」和「重投影誤差」讀自原始 COLMAP 特徵軌跡，誤差單位為像素。對齊版另顯示在四段走廊中的路段編號。

## 從模型重新產生

在專案根目錄執行下列指令。輸入為已解壓的模型資料夾，內含 `sparse/`。若資料夾同時包含 `aligned/display_points.npz`，檢視器會提供對齊視圖。

```sh
python -m pip install -r requirements.txt
python tools/point_viewer/export.py path/to/model --out path/to/local/ZERO-BEACON-Feature-Points.html
```

[檢視器原始碼](../../tools/point_viewer/) · [對齊方法](../experiments/03-rectangular-loop.md)
