# HW3 Baseline：遷移驗收紀錄（開發環境）

- Python compileall：src / tests / scripts 無語法錯誤。
- pytest -q：62 passed, 3 skipped（缺少 LangGraph；兩個測試模組及一個新增測試未執行）。
- 嘗試安裝 LangGraph / langchain-ollama，但目前環境套件索引未提供所需版本。
- CLI --inspect-only：成功讀取 14 筆 5 欄。
- 獨立 pandas ground truth：sum 11300；mean 807.1428571428571；Tech 6000；Tech 的 North 2800。
- 本機 Ollama 完整 Agent、LangGraph 整合與 Podman 實測：尚未完成。
- Self-Reflection、Result Verification、Self-Refine：尚未加入。
- 遷移版只允許指定模型及本機端點；若日後需換模型或調整 Podman 端點，須同步更新配置及兩組實驗條件。
- HW2 歷史資料與離線測試證據保留在 documents/，不應作為 HW3 實測數據。
