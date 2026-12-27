# 项目协作约定
开始前先读 STATUS.md、BRIEF.md、DECISIONS.md、preferences.json 和 SOP.md。若当前在工具包根目录，先以 qa.py init 新建独立项目。只读本轮涉及的素材与报告，沿用用户已确认的选择。用户最新指示优先。
1. 把用户口述整理为目标、改变范围、保持不变项、验收证据。能自主判断的直接处理。
2. 先验证最容易返工的片段。依照 DEPENDENCIES.csv 确定连带产物，复用未变的源文件。
3. 在本地用本工具包的 qa.py 执行对应检查。报告保存在项目 reports/版本名。REVIEW 按位置查证，FAIL 修复后复测，不能把未运行的检查写成通过。
4. 输出到新的 releases/版本名。补写 STATUS、DECISIONS、CHANGES、METRICS。回复只给成品、变化、未消除风险与必要的决策。
5. 未批准发布或外传时仅在项目中处理。真实个人采样、密钥、临时缓存不得进入交付包。
