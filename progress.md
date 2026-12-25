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

## 2026-12-25 - Task: 发布知页本机工作台、合成课堂与配置指南
### What was done
- 保留早期五表实验，增加本机课程与个人资料工作台、引用批阅、可撤销版本和统一现场验收入口。
- 用本机环境提供演示密码及可选服务配置，默认停用模型与云端，独立测试端口和目录不读取普通实例配置。
- 提供无密钥安装说明、可选能力说明和可复现的合成课堂测试。

### Testing
- Windows x64、Python 3.12、Node.js 26。全新虚拟环境安装基础包，`pip check` 通过，`npm ci` 安装 88 个依赖。原 `demo.py` 统计与隔离断言通过。
- 运行 `启动知页.cmd --no-browser`，验证 17890 的健康状态和课堂登录。空密码返回 403，临时生成的演示密码返回 200。
- 对 17891 的全新独立测试库运行 `node docs/verify.cjs` 和 `node docs/verify.cjs mobile`。1440 和 390 像素通过，360 像素下书桌与 Pi 无横向溢出，减少动态效果检查通过。
- 复核退选前后记录、三个查询、学生和教师越权 403、重复选课 409、禁用公开搜索 503、PDF 第 2 页引用、退回、采用及撤销后的正文和版本摘要。
- 复查发布文件与三种二进制文档或图片，检查依赖源、忽略范围、脚本语法、差异和环境模板。未连接云服务、模型权重、外部 MCP 客户端或真实资料目录。未进行真机、多机并发或媒体推理测试。

### Notes
- `.env.example` 提供未填写密码和密钥、默认停用模型的环境变量模板。
- `.gitattributes` 固定启动脚本换行并保护文档与图片字节。
- `.gitignore` 排除运行库、会话、访问凭据、模型、依赖与测试产物。
- `README.md` 说明两个版本的入口和首次安装步骤。
- `docs/verify.cjs` 使用独立测试实例验证课堂和移动端流程。
- `docs/演示资料/关系规范化与函数依赖.pdf` 提供可核对页码与引用的两页合成讲义。
- `docs/现场验证.md` 给出现场操作与可复现的验收命令。
- `docs/配置与运行.md` 说明密钥、模型、数据库、迁移边界和故障排查。
- `studio/common.py` 集中本机模型目录和资源检查。
- `studio/embedding.py` 按批次编码查询和文档文本。
- `studio/extract.py` 提供 OCR、解码和声音提取辅助函数。
- `studio/gpu.py` 读取可用显存并判断推理资源。
- `studio/moss.py` 封装可选本机转写调用。
- `studio/package-lock.json` 锁定公开 npm 包的版本、下载地址和完整性摘要。
- `studio/package.json` 声明 Pi 运行依赖及浏览器测试依赖。
- `studio/prepare_models.py` 按选择下载模型并核对文件摘要。
- `studio/pressure.py` 读取本机进程资源计数。
- `studio/providers.py` 仅在显式配置后向固定服务提交获准的请求。
- `studio/requirements-media.txt` 列出可选媒体处理依赖。
- `studio/requirements-text.txt` 列出可选中文向量依赖。
- `studio/requirements-win.txt` 固定基础运行环境的 Python 依赖。
- `studio/ui/LICENSE.lucide` 保留图标上游的许可与署名。
- `studio/ui/icons.json` 提供工作台使用的图标路径。
- `studio/vision.py` 提供图片和搜索文本的本机向量编码。
- `studio/weights.json` 记录公开模型的相对路径和校验值。
- `v2/annotations.py` 保存资料批注与显式偏好。
- `v2/app.py` 提供本机页面、业务入口与独立测试状态。
- `v2/assistant.py` 在用户授权范围内安排 Pi 取证及会话回读。
- `v2/citation.py` 复核用户选用的讲义原句。
- `v2/core.py` 初始化合成课堂、作用域和资料版本事务。
- `v2/discovery.py` 解析查询条件并支持原文或位置查找。
- `v2/exhibit.py` 限定课堂演示使用的三类只读 SQL。
- `v2/jobs.py` 控制索引队列的领取、资源门槛和结果发布。
- `v2/link_folder.py` 在停服后确认登记本机目录。
- `v2/mcp_stdio.py` 将受限资料工具提供给本地 stdio 客户端。
- `v2/media.py` 记录画面、声音、转写和原图证据。
- `v2/personal.py` 支持带引用的个人成果并限定本机整理。
- `v2/pi.mjs` 在本地工具策略下执行有限次查证。
- `v2/plan.mjs` 按已确认的任务执行逐步工具决策。
- `v2/planner.py` 约束规划的资料范围、时限、推理调用和结果。
- `v2/review.py` 实现授权检索、提案预览、采用与撤销。
- `v2/schema.sql` 定义工作台关系表、索引与向量字段。
- `v2/supplement.py` 为旧讲义与目录条目按需补充文本。
- `v2/sync.py` 跟踪登记目录与本机副本的变化。
- `v2/tools_v2.py` 管理工具授权范围、期限和撤销。
- `v2/ui/app.js` 负责页面状态、交互调度与对话框。
- `v2/ui/desk.js` 提供需密码的课堂入口、书桌与课程视图。
- `v2/ui/er.png` 展示九张课堂核心表的关系。
- `v2/ui/index.html` 提供前端入口与本机静态资源引用。
- `v2/ui/live.js` 引导七步现场验证与角色重新登录。
- `v2/ui/manage.js` 支持收件、目录、偏好和工具授权操作。
- `v2/ui/mark.svg` 提供知页标志。
- `v2/ui/paper.css` 实现响应式排版和减少动效模式。
- `v2/ui/pi.js` 提供查证、生成确认和批阅交互。
- `v2/ui/reader.js` 支持原件阅读、原文定位与选区批注。
- `v2/ui/tide.js` 提供书桌页面的动态视觉效果。
- `v2/webfind.py` 在确认后执行单独输入的公开搜索。
- `v2/worker.py` 隔离单批解析和向量计算。
- `关联目录.cmd` 提供普通库目录登记入口。
- `启动知页.cmd` 从仓库本地虚拟环境启动课堂。
- `打开个人书桌.cmd` 通过本机临时票据打开个人空间。
- `progress.md` 追加本次交付与复测记录。
- 回滚点为 `fb76b3f`。停止新服务并保管本机实例后，运行 `git switch --detach fb76b3f` 可回到初版，运行 `git switch feat/zhiye-workspace` 可返回本次分支。
