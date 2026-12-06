# Data Analysis Agent — HW3：狀態感知、自我反思與結果驗證

延續 HW2 Planning + ReAct + LangGraph + pandas。HW3 只使用 Ollama 本機公開權重模型，正式比較同一 Qwen3-4B-Instruct-2507、同一資料與參數下的 baseline / enhanced。原有 HW2 雲端 trace 僅是歷史文件，不納入 HW3 實驗。未在此打包環境執行真實 Ollama 或 Podman；正式結果須由本機實測產生。

## 1. 環境與模型

- Python 3.11+（容器 3.12）、Ollama、Podman。
- `qwen3:4b-instruct-2507-q4_K_M`，Apache 2.0 公開權重：https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507 、https://ollama.com/library/qwen3:4b-instruct-2507-q4_K_M
- temperature=0、num_ctx=4096、num_predict=512、MAX_TOOL_CALLS=8、timeout=90、retries=0。兩組共用；不使用商業模型 API 或 API key。
- `baseline` 保留原先工具預設 source_id、規劃/決策/完成狀態；模型設定與簡潔 Prompt 根據最後一次對話重建。若使用者本機的 `prompts.py` 等檔案與本版不同，應先比對並保留已驗證版本的基礎設定，再凍結兩組共同設定。歷史 pilot 不是本版正式重跑結果。

## 2. Windows 快速驗收

保持 Ollama 運行；正式測試前可停止現有 server，再在專用 PowerShell 執行 `$env:OLLAMA_NO_CLOUD="1"; ollama serve`。另一個 PowerShell 中執行（根目錄）：

```powershell
ollama list
Invoke-RestMethod http://127.0.0.1:11434/api/tags
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m src.main --mode enhanced --csv data/sample_sales.csv --question "請計算 Revenue 欄位的平均值。" --trace-file logs/enhanced_mean.json
.\.venv\Scripts\python.exe -m src.main --mode enhanced --csv data/sample_sales.csv --question "找出總營收最高的商品類別，並說明該類別在哪個地區營收最高。" --trace-file logs/enhanced_multistep.json
.\.venv\Scripts\python.exe scripts/audit_trace.py logs/enhanced_multistep.json
```

也可直接使用先前 Baseline 已裝好套件的 Python 解譯器絕對路徑（工作目錄仍為新版根目錄），不用複製或搬移 venv。期望值為 807.14；Tech 6000、North 2800。實測結果不保證成功。`completed` 仍須獨立核對。

## 3. 改善實作

- Enhanced 將 `source_id` 宣告為必填；動態 registry 列出真實 DataFrame 的 ID、欄位及筆數。若模型仍省略來源，只有唯一結構相容表格時才自動補齊；多候選或明示錯誤來源不擅自選擇。
- 執行前檢查來源、欄位、已失敗呼叫；Pydantic 和既有 pandas 工具負責參數格式、型態與運算限制。錯誤 Observation 提供具體來源資訊，回到 ReAct 重新決策。Trace 記錄 original_args、effective_args、repair。
- Final draft 由同一 LLM 以 JSON 審查完整性、分析邏輯及證據；程式檢查 evidence ID 是否為成功 Observation，以及草稿中的數字是否能在引用工具結果中找到（小數容許按顯示精度四捨五入）。至多 3 次審查、2 次草稿修正；未通過則 `unverified`，確實缺少資訊則 `needs_clarification`。既有工具預算共用，不因修正重置。
- 數值檢查是 membership，不是完整語意證明：可能接受相同但意義不同的數值，也可能拒絕合理衍生數值或格式；LLM 審查亦可能誤判。大型資料預覽與 4096 context 可能限制審查。正式評估獨立人工核對。唯一欄位匹配亦不代表語意一定正確。
- `tests/test_enhancement.py` 為純 Python/pandas 機制測試；`tests/test_enhanced_graph.py` 為 ScriptedLLM 離線整合測試，非真實模型成功率。其餘保留原測試。

## 4. 正式 Podman 執行（課程要求）

Ollama 在 Windows 端；容器內的 Agent 使用 `host.containers.internal:11434`。先確認 Podman machine 已啟動，建置並測試連線：

```powershell
podman machine start
podman build -t data-analysis-agent:hw3 -f Containerfile .
podman run --rm --entrypoint python data-analysis-agent:hw3 -c "import urllib.request; print(urllib.request.urlopen('http://host.containers.internal:11434/api/tags',timeout=10).read().decode())"
```

若 connection refused，先檢查 Windows Ollama 監聽與 Podman 網路。預設 127.0.0.1 可能無法由容器連線；依實際環境限制監聽介面與 Windows 防火牆，只允許 Podman/本機，勿直接公開 Ollama 無認證 API 或關閉防火牆。

```powershell
New-Item -ItemType Directory -Force logs | Out-Null
podman run --rm --env-file .env -e OLLAMA_BASE_URL=http://host.containers.internal:11434 -v "${PWD}/logs:/app/logs" data-analysis-agent:hw3 --mode enhanced --csv data/sample_sales.csv --question "找出總營收最高的商品類別，並說明該類別在哪個地區營收最高。" --trace-file logs/podman_enhanced.json
```

容器離線測試（可選）：

```powershell
podman build -t data-analysis-agent:hw3-test -f Containerfile.test .
podman run --rm data-analysis-agent:hw3-test
```

## 5. Before/After 10 案例實驗

`data/test_cases.json` 由 `python -m scripts.generate_ground_truth` 用獨立 pandas 運算生成；不會傳給 Agent，只有問題和資料集。正式 T07 問題特別明確要求兩個營收數值，與舊 pilot 措辭有少許差異，兩組須重跑，不混用歷史數據。

先在本機測試兩題：

```powershell
.\.venv\Scripts\python.exe -m scripts.run_experiment --mode both --case T01 T07 --out logs/smoke
```

正式實驗建議在 Podman 跑（20 次真實本機模型任務，依 case 交替模式順序）：

```powershell
podman run --rm --env-file .env -e OLLAMA_BASE_URL=http://host.containers.internal:11434 -v "${PWD}/logs:/app/logs" --entrypoint python data-analysis-agent:hw3 -m scripts.run_experiment --mode both --out logs/formal
```

本機除錯也可用 `python -m scripts.run_experiment --mode both --out logs/formal_local`。不要將本機和容器測量混在同一批。中途可停止並以相同參數、相同 out 路徑續跑（已有 trace 不重跑）；修改程式、設定或資料後使用新目錄。不要把缺少 trace 的環境故障當成模型能力差異，先修復並續跑。重新實驗時應凍結程式、模型及執行環境。

輸出：每案例 JSON Trace、`comparison.csv`、`results.json`、`manifest.json`、`summary_provisional.json`、`review.csv`。

**自動分數是初步字串/數值匹配，不能辨識所有語意、排名順序、錯誤關聯及矛盾答案。** 請逐題核對 `review.csv` 與 `data/test_cases.json`、Trace：`task_success` 只在正確完整且 completed 為 1；`numerical_correct` 是正確對應的必要數值數；`subtasks_correct` 是數值與語意均正確的子需求數；缺答算錯；平均數容許 0.01。修改三個分數，並在人工完成核對後把 `reviewed` 改成 `yes`。最後執行：

```powershell
.\.venv\Scripts\python.exe -m scripts.summarize_review logs/formal
```

產生 `summary_reviewed.json`，作為報告使用。至少 10 個完整配對案例；不保證改善一定有效，應誠實分析退步、額外 LLM calls 和 latency。歷史 pilot 檔案保留於 `documents/evidence/hw3_pilot/`，不納入正式十題結果。
