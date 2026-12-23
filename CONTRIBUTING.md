# 如何維護與上傳節點

一次可驗收的工作就算一個節點，例如建出地圖、完成一批有對照的定位測試，或整理好可交接的文件。**完成一個就提交並上傳 GitHub，確認遠端收到後再回報。** 實驗未達目標也可以是完成的節點，紀錄要寫明失敗的條件與下一步。

## 一個節點的做法

1. 在[進度表](docs/project/progress.md)寫清本次想回答的問題和完成條件。查看倉庫狀態，保留同組成員的未提交變更。
2. 實作、執行相應檢查並整理可公開的證據。實驗紀錄寫明日期、資料來源、方法、分母、結果與限制。回到進度表更新「完成什麼」及「下一步」。
3. 檢查即將送出的檔案清單與差異，只加入本節點需要的檔案。筆記本先清除執行輸出。示意圖要目視檢查，避免帶入可辨識的人臉或原始畫面。
4. 執行下方的上傳前檢查並修正問題，建立說明本次成果的 Git 提交，推送到本專案的 `origin/main`。比對遠端 `refs/heads/main` 與本機提交 SHA，並附上遠端提交連結。若遠端已有他人更新，先整合並重新驗證，保留對方的提交。推送未成功時，明確回報「僅本機提交」。

在專案根目錄執行以下檢查。`check_repo.py` 讀取 Git 暫存區，請先以 `git add` 選入本節點的變更。它會檢查相對檔案連結、JSON、筆記本輸出和常見的本機檔案格式。圖片內容及外部網址需另外確認。

```sh
git diff --cached --stat
git diff --cached --check
python tools/maintenance/check_repo.py
python -m unittest discover -s tests -v
```

完成提交後，用下列指令推送並核對。最後兩行應顯示同一個提交 SHA。

```sh
git push origin main
git rev-parse HEAD
git ls-remote origin refs/heads/main
```

## 新檔案放哪裡

| 檔案 | 放置位置 |
| --- | --- |
| 目前階段、已完成節點和待辦 | [docs/project/](docs/project/) |
| 每次實驗的方法、結果與限制 | [docs/experiments/](docs/experiments/)，沿用編號及主題檔名 |
| 能重複使用的操作步驟 | [docs/guides/](docs/guides/) |
| 可公開的版本化數據、參數和示意圖 | [records/](records/) |
| 可在 Colab 操作的筆記本 | [notebooks/](notebooks/) |
| 本機執行、可重現的程式 | [tools/](tools/) |
| 上傳前的檢查工具及其測試 | [tools/maintenance/](tools/maintenance/) · [tests/](tests/) |
| 原片、實拍照片、特徵資料庫、完整模型、完整離線檢視器 | 本次公開的 [V2 地圖包與檢視器](records/v2/) 除外，其餘留在本機。專案根目錄的 `.gitignore` 提供常用格式的防誤加設定。 |

已分享的舊實驗連結保留入口，內容只在新位置維護。每次節點回報說明這次完成什麼、怎麼驗證，以及接下來先做什麼。
