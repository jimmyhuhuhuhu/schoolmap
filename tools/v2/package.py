import json,os,sys,zipfile,shutil
from pathlib import Path
import numpy as np
os.chdir(Path(__file__).resolve().parent)
r=Path(sys.argv[1]);kit=r/'kit';out=Path('../outputs')
stat=json.loads((kit/'stats.json').read_text());m=json.loads((kit/'scale.json').read_text())
trials=json.loads((kit/'trials.json').read_text());n=sum(int(v['accepted']) for k,v in trials.items() if k!='blank')
clips=stat['clips'];total=sum(x['total'] for x in clips.values())
test=[v['vs_interpolation_m'] for v in trials.values() if 'vs_interpolation_m' in v]
raw=np.load(r/'data.npz')
source=json.loads((kit/'frames.json').read_text())
keys=set(raw['names'])
same=len(keys & set(json.loads(Path('map/list.json').read_text())))
extra=len(keys)-same
text=f"""# ZERO-BEACON V2｜四圈走廊影像建圖

本機實驗紀錄　·　2026-12-19　·　四支直式 iPhone 14 Pro 影片

主模型已定位 **{stat['images']} / {total} 張影格（{stat['images']/total:.1%}）**，共 {stat['points']:,} 個三維點。平均重投影誤差 {stat['mean_error_px']:.3f} 像素，按 432 × 768 工作影像計算。這項誤差描述三維點投回影像時與觀測的差距，無法換算成現場人員的定位誤差。

## 四圈完整度

| 影片 | 已定位 / 抽取 | 比例 | 已定位影格最大時間間隔 | 首末相機中心距離估計 | 首末共視三維點 |
| --- | ---: | ---: | ---: | ---: | ---: |
"""
for k,c in clips.items():
 text+=f"| {k} | {c['registered']} / {c['total']} | {c['registered']/c['total']:.1%} | {c['max_gap_s']:.2f} s | {c['end_gap']*m['scale']:.2f} m | {c['end_shared']} |\n"
text+=f"""
起點與終點未實測為同一點。首末距離同時包含實際走位、抽幀時差與建圖漂移。圖中相鄰拍攝時間差達 1.55 秒或共視三維點不足 5 個時，軌跡線會斷開。

初次 474 張的最大連通模型登錄 336 張。補抽 155 張並按時間重配後，原本的 474 張中有 {same} 張登錄，新增影格有 {extra} 張登錄。只計算最終同一座標系內的結果，未把不同子模型相加。

## 幾何檢查

把 9848 最初行走的長邊方向定為正 X。沿四邊直走段分別擬合直線，各片依時間間隔加權、每片總權重相同，再按垂直殘差穩健調整權重。以相鄰直線交會處近似走廊中心線轉角。將 A 設為原點、AB 設為 36.75 m，對全部相機與點雲套用同一個旋轉、平移和等比例縮放。Z 的零點為相機中心高度中位數，並非地板。

| 邊 | 估計長度 | 實測長寬基準 | 估計減基準 |
| --- | ---: | ---: | ---: |
| AB | 36.75 m | 36.75 m | 校準用 |
"""
for j,l in enumerate(['BC','CD','DA'],1):
 ref=[36.75,11.46][j%2];val=m['edge_lengths'][j]
 text+=f'| {l} | {val:.2f} m | {ref:.2f} m | {val-ref:+.2f} m |\n'
text+='\nA、B、C、D 四角依序約為 '+'、'.join(f'{x:.1f}°' for x in m['angles'])+'。\n'
text+=f"""
兩條長邊擬合方向偏離平行約 {abs(180-m['angles'][1]-m['angles'][2]):.2f}°。只有一組實測長寬，對邊以相同尺寸為參考。走位可能偏離中心線，尤其 BC 端四圈軌跡皆呈弧形，B、C 兩點對擬合區間較敏感。這裡未使用長方形硬校正，邊長差異只反映以軌跡推估的整體形狀。就算每邊都接近實測，也無法推論定位達 1 m。

9846 在 8.25–8.44 秒之間的估計移動速度約為 2.86 m/s，高於該圈中位數 1.05 m/s。這是優先複查的局部異常，可能受取樣時間、轉彎或姿態估計影響，未手動刪改。

## 單張影像定位試跑

從 9845、9846、9847 各取 4 張未用於建圖的畫面，預先選擇與抽取時間至少相差 0.36 秒的影格。12 張中有 **{n} 張**通過特徵匹配和 PnP 幾何檢查。純灰圖控制組{'被拒絕' if not trials['blank']['accepted'] else '被接受，需檢查'}。
"""
if test:text+=f"""
其中有 {len(test)} 張可和前後已定位相機中心的時間內插值比較，三維距離中位數為 {np.median(test):.2f} m，最大值為 {max(test):.2f} m。測試與建圖來自相同錄影，時間內插位置也取自相同模型，僅能檢查相容性。沒有獨立真值，無法判斷真實命中率或定位誤差。
"""
text+="""
下一次現場測試可在兩條長邊、兩條短邊及轉角各取獨立照片，記下鏡頭中心 XYZ。先保留一組控制點校準世界座標，另用不參與校準的測點回報定位成功率、水平位置誤差與 1 m 內比例。

## 模型與操作

- 影像來源為 9845、9846 的 4K 約 30 fps 與 9847、9848 的 1080p 約 60 fps。轉正後統一縮放。以壓縮關鍵影格為主，在重疊不足區段補取每秒 2 至 4 張。時間標記為抽樣估值，受原始畫格時間與解碼取樣影響。
- 建圖使用 OpenCV RootSIFT、FLANN、USAC_MAGSAC 基礎矩陣篩選、PyCOLMAP 增量式 SfM 與光束法平差。每種模式共享一組 SIMPLE_RADIAL 內參，主點固定於畫面中央。相機內參由影片估計。
- sparse 內為公尺比例的 COLMAP 稀疏模型，corridor.ply 可匯入 CloudCompare 或 Blender。trajectory.csv 含鏡頭中心與方向，frames.json 保存本輪取樣時間，scale.json 含相似變換、擬合時段與轉角，stats.json 的 distance 和 end_gap 為變換前相對單位，乘上 scale 即為公尺估值。
- landmarks.npz 由觀測至少 3 次且重投影誤差低於 2 像素的三維點製作。locate.py 讀取相同鏡頭與相同錄影模式的直式 9:16 影格，特徵最近鄰比值須小於 0.78，至少 18 個內點、內點率 30%、凸包覆蓋畫面 5%。這些門檻只供原型試跑。trials.json 記錄試跑結果。
- 在解壓目錄安裝 NumPy 與 opencv-python 後，可執行下列指令。照片模式或不同鏡頭需要另作標定。這份模型含校內空間與特徵資訊，請留在授權環境。

~~~sh
python locate.py example.jpg --mode 4k30
python locate.py example.jpg --mode 1080p60
~~~
"""
(kit/'README.md').write_text(text,encoding='utf8')
for n in ['ZERO-BEACON-3D.html','ZERO-BEACON-Plan.png']:shutil.copyfile(out/n,kit/n)
target=out/'ZERO-BEACON-V2-Map.zip'
with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
 for f in sorted(kit.rglob('*')):
  if f.is_file() and '__pycache__' not in str(f):z.write(f,f.relative_to(kit))
with zipfile.ZipFile(target) as z:
 assert z.testzip() is None and 'sparse/images.bin' in z.namelist()
 print(z.namelist(),target.stat().st_size)
print(text[:1600])
