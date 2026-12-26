# 知页 · SeekDB 课程知识库与个人书桌

在本机选课、读讲义、查证笔记。学生可以选一句存疑的话，交给 Pi 找出处，核对原页后再决定是否采用。教师发布课件、查看名单和课程统计。个人书桌支持收件、目录副本、批注和带出处的草稿。

**Windows x64 · Python 3.12 · Node.js 22.19 或更高版本。** 默认只用 SeekDB 和原文检索，启动不需要模型、云端密钥或单独的数据库服务。课堂使用合成数据，适合在可信的本机演示。请勿映射公网或在共用机器存放敏感材料。

[配置、模型与故障排查](docs/配置与运行.md) · [现场操作与自动测试](docs/现场验证.md) · [当前建表 SQL](v2/schema.sql) · [课堂关系图](v2/ui/er.png)

## 从零启动

在仓库根目录打开 PowerShell，依次运行以下命令。`py` 不可用时可换成本机 Python 3.12 的命令。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r studio\requirements-win.txt
npm ci --prefix studio --ignore-scripts --no-audit --no-fund
if (!(Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
```

在 `.env` 给 `ZHIYE_DEMO_PASSWORD` 填写独立的 12 至 100 位随机密码，保存后关闭记事本。首次建库用它初始化四个虚构课堂身份。建议用密码管理器生成，仅用于本机演示。密钥字段留空即可。

```powershell
.\启动知页.cmd
```

浏览器打开 [本机书桌](http://127.0.0.1:17890/)。选「学生甲」，输入演示密码。进入「现场验收」可逐步查看退选课、三种 SQL、表关系、角色隔离、事务冲突、讲义检索与笔记批阅。等 PDF 解析完成，输入 `BCNF` 即可核对第 2 页。登录与切换演示身份都需要密码。

- `.\启动知页.cmd --no-browser` 只启动服务。终端按 Ctrl+C 停止。数据保留在 `.preview/`。
- `.\打开个人书桌.cmd` 使用本机一次性票据打开个人空间。`.\关联目录.cmd` 在服务停止后登记一个仅含合成材料的目录。
- `.env.example` 是无密钥配置模板。不要提交 `.env`、登录链接、MCP 配置、运行目录、模型、浏览器资料或验收截图。

## 项目结构

| 路径 | 用途 |
| --- | --- |
| [v2/app.py](v2/app.py) 和 [v2/ui](v2/ui) | Flask 回环服务与静态前端，无前端构建步骤 |
| [v2/core.py](v2/core.py)、[v2/exhibit.py](v2/exhibit.py) | 事务、可见性、资料版本及限定的课堂 SQL |
| [v2/review.py](v2/review.py)、[v2/assistant.py](v2/assistant.py) | 检索、证据核对、提案与撤销 |
| [studio](studio) | Pi 依赖、模型清单、资源检查、解析与推理辅助模块 |
| [docs/verify.cjs](docs/verify.cjs) | 仅访问独立测试实例的 Chrome 验收脚本 |

图标数据 [icons.json](studio/ui/icons.json) 随附 [Lucide ISC 与 Feather MIT 许可](studio/ui/LICENSE.lucide)。模型权重未随仓库分发，使用前请核对上游授权。

## 初版数据库实验

原有 `demo.py`、`sql/`、根目录 `requirements.txt`、[阶段性实验报告](docs/阶段性实验报告.docx) 和 [初版数据库设计](docs/数据库设计.md) 仍可用于复习五表实验。切勿把旧建表脚本导入新版。两套入口各自建库，不会自动迁移资料。

```powershell
.\.venv\Scripts\python.exe demo.py
```

初版在临时目录创建 SeekDB，用手工三维向量验证课程统计、同学笔记隔离和退课后不可见。新版文本向量为可选的 512 维 BGE，配置方法见[运行指南](docs/配置与运行.md)。


## 许可 / License

本项目原创软件代码及项目作者有权授权的文档采用 [MIT + NO CLAUDE License (MITNC-1.0)](./LICENSE)（LicenseRef-MITNC-1.0）。该许可为源码可用许可，并非 OSI 认可的开源许可证。第三方依赖、图标、各自许可的模型权重及第三方课程材料、模板不因本许可获得额外授权；其原版权声明和适用许可保持不变。许可文本基于 [The Shop MITNC-1.0](https://github.com/the-shop/mitnc/blob/main/versions/MITNC-1.0/LICENSE)。
