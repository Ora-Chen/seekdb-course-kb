## 2026-12-06 - Task: 编写阶段性实验报告

### What was done
围绕实验 1 和题目 2，完成项目题目、需求分析、核心功能设计、数据库规划与系统定义、开发工具与框架五项内容。

### Testing
用 Word 打开并导出 A4 单页，检查了全部五节的排版。重新读取 DOCX 段落，标题、正文和标点合计 774 个非空白字符。

### Notes
- `docs/阶段性实验报告.docx` 增加供课程平台提交的阶段报告。
- `progress.md` 记录本次报告编写和验证。
- 回滚点：首个提交以标签 `stage-report` 标记，在新目录执行 `git clone --branch stage-report <仓库地址>` 可取得此阶段版本。

## 2026-12-06 - Task: 建立并验证课程知识库初始仓库

### What was done
建立五表关系模型、虚构课程样例、课程统计和受选课与资料归属限制的向量查询。提供初版运行入口、ER 图、验收用例和后续功能范围。

### Testing
在 64 位 Windows、Python 3.12.9 的新虚拟环境按 requirements.txt 安装依赖，运行 `python demo.py`，退出码为 0。数据库系统和信息检索的选课人数分别为 2 和 0，两门课的公共资料各为 1。学生甲得到分块 1001、1002，学生乙得到 1003、1001。两人的查询都排除了旧版分块；学生甲查询未选课程以及退课后查询原课程均为空，学生乙仍有两条结果。DOCX 与交付副本的 SHA-256 相同。模型问答和 Web 登录尚待实现与验证。

### Notes
- `README.md` 提供本阶段功能说明、依赖安装命令及预期结果。
- `docs/数据库设计.md` 记录 ER 图、关系约束、选课事务设计和验收样例。
- `sql/01_schema.sql` 建立五张业务表与相应约束、索引。
- `sql/02_seed.sql` 填入两门课程、两名学生、教师资料及私有分块。
- `sql/course_summary.sql` 分别统计选课人数和教师公共资料数量。
- `sql/search_chunks.sql` 对本课程可见的当前版本分块按向量距离排序。
- `demo.py` 启动临时实例，运行统计与检索，并检查实际结果。
- `requirements.txt` 固定经验证的 SeekDB 和 PyMySQL 版本。
- `.gitignore` 排除本地环境、缓存和 Word 临时文件。
- `progress.md` 追加本轮建设和验证记录。
- 回滚点：`git switch --detach stage-report` 可查看初版建设前仅含报告的版本，`git switch main` 返回当前分支。
