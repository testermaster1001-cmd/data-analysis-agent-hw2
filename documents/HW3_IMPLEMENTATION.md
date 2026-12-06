# HW3 實驗設計與技術說明

## 問題與初步證據

使用者提供的兩份真實 Instruct trace：平均營收 807.14，1/1 工具成功，19.9413 秒；多步驟任務 2/4 工具成功，34.3508 秒，LLM 遺漏 source_id，兩次排序失敗，卻回報 completed。使用者本機原 Baseline pytest 為 72 passed。這些是歷史 pilot，不是本版正式配對實驗。

## 技術

主要改善：State-aware Self-Reflection / Self-Refine。registry、必要來源參數、工具前置驗證、有限次反思修正、數值證據檢查。具體設計與限制參考 README。所有計算仍由原有 pandas 工具完成。沒有針對固定題目、固定 result_001 或答案寫死。

## 實驗

兩組相同開源模型、CSV、問題、工具運算、模型設定、8 次工具預算與執行環境。Baseline 使用原有工作流；Enhanced 使用完整改善套件（不是拆解單項貢獻的 ablation study）。10 題包含單步、分組排名、條件篩選、中間結果依賴、複合需求及缺失值。Ground Truth 使用獨立 pandas。主指標：Task Success Rate、Numerical Accuracy、Completeness；成本：Tool Success Rate、Latency、LLM Calls。評分標準與步驟參考 README。

## 報告待填

| 指標 | Before | After |
|---|---|---|
| Task Success Rate | 待實測 | 待實測 |
| Numerical Accuracy | 待實測 | 待實測 |
| Completeness | 待實測 | 待實測 |
| Tool Success Rate | 待實測 | 待實測 |
| Average Latency | 待實測 | 待實測 |
| Average LLM Calls | 待實測 | 待實測 |

用實際 trace 說明成功或失敗，討論成本、限制、反思誤判、來源語意不確定性及後續方向。歷史單步與多步 trace 只能作為初步問題分析，不能代替正式實驗。提交前附上程式碼、README、測試集、真實實驗結果與報告。
