# Semiconductor Research Backend — Offline Prototype

这是一个可运行、暂不接入 IBM 或其他云端 AI 的 backend。用于小组验证财务数据查询、历史可得性控制、证据检索、质量检查和前后端接口。**不是已部署的商业服务，也不是已经运行的大模型 multi-agent 系统。**

## 本机启动

```sh
cd /Users/mac/Documents/Codex/2026-10-05/w-z-a
sh backend/run.sh
```

打开 <http://127.0.0.1:8000> 操作测试页；<http://127.0.0.1:8000/docs> 查看 OpenAPI 接口。测试页无需 CDN；Swagger 文档页的样式/脚本需要网络。结束服务使用 Ctrl-C。端口占用时可用 `CAPSTONE_PORT=8001 sh backend/run.sh`。

已安装独立 Python 3.12 虚拟环境。其他电脑需要 Python 3.12、原始数据文件，并执行：

```sh
python3.12 -m venv backend/.venv
backend/.venv/bin/pip install -r backend/requirements.lock
backend/.venv/bin/python backend/scripts/build_snapshot.py
sh backend/run.sh
```

`requirements.lock` 固定本次验证过的全部依赖。开发测试：

```sh
cd backend
.venv/bin/python -m pytest -q
```

## 当前实现

| 功能 | 接口 | 行为 |
|---|---|---|
| 健康和快照说明 | GET `/health`、`/api/v1/snapshot` | 显示冻结日期、来源哈希、AI 关闭状态 |
| 公司列表 | GET `/api/v1/companies` | 25 家核心公司；分组是暂定研究分类 |
| 财务指标 | GET `/api/v1/companies/MU/metrics?as_of=2021-01-15` | 默认最新合格期间，可传 `period_end`；USD、比率、计算方法和引用 |
| 历史序列 | GET `/api/v1/companies/MU/history?as_of=2026-10-05&limit=8` | 返回各财务期，不混成自然季度 |
| 覆盖检查 | GET `/api/v1/companies/MU/coverage?as_of=2021-01-15` | 分母只计 cutoff 前观察到的原始 10-K/10-Q 期间 |
| 库存披露版本 | GET `/api/v1/companies/MU/inventory-versions?as_of=2021-01-15&period_end=2020-09-03` | 只显示当时已公开版本；与原报季度指标政策分开 |
| 财报证据 | GET `/api/v1/companies/MU/evidence?as_of=2026-10-05&query=inventory` | 可得日期筛选、原文片段、来源链接和片段哈希 |
| 比较门控 | GET `/api/v1/compare?as_of=2026-10-05&tickers=LRCX,AMAT&metric=capex_strict` | 缺指标、跨组、期间差过大或指标口径待核对时拒绝 |
| 研究流程 | POST `/api/v1/brief` | Data → Fundamental → FilingEvidence → Quality；QuantResearch 明确 disabled |
| 运行追踪 | GET `/api/v1/runs/{request_id}` | 查询 brief 的本地追加式 JSONL 记录 |

POST 示例：

```sh
curl -X POST http://127.0.0.1:8000/api/v1/brief \
  -H 'Content-Type: application/json' \
  -d '{"ticker":"MU","as_of":"2021-01-15","evidence_query":"inventory"}'
```

响应包含 `request_id`、`snapshot_id`、`as_of`、`status`、`data`、`issues`、`citations`、`stages`、`ai`。HTTP 404/422 用于未知公司、非法参数、快照日期以外请求。业务拒绝比较使用 HTTP 200 + `status: refused`，前端必须检查 status，不能仅检查 HTTP code。

## 数据和时间政策

- 原始输入来自 `../outputs/semiconductor_eda/quarterly_metrics_current_lineage.csv`、`verification/all_fact_versions.csv`、`verification/narrative_chunks.jsonl`，以及 `../outputs/semiconductor_data_audit/filing_index.csv`、`company_coverage.csv`。构建脚本只读取这些源文件，不改 EDA。
- 独立 SQLite 索引：`data/snapshot.sqlite`。冻结 cutoff **2026-10-05**。25 家核心公司、650 个观察期间、21,118 段有匹配申报记录的文本；573 段未匹配或无可靠申报日期的文本排除。GFS、SNDK 不纳入可比核心接口。
- `metrics` 是已有 EDA 的 **first_report** 口径。不是自动重编的全套最新修订财报引擎。`inventory-versions` 独立展示可得版本；不能把其最新值与原报流量指标偷偷混用。
- `as_of` 是纽约时间日末的日期级 cutoff，不是盘中交易时点；有记录时同时检查 SEC filed 日期和 accepted 时间。早期累计差分依赖不在 filing index 中时，使用原事实表的 SEC filed 日期，不能宣称所有依赖均具备 acceptance 级验证。不是最早新闻公告时间认证。
- 累计差分同时检查前一申报依赖；来源不明或晚于 cutoff 不返回。财务期晚于 cutoff 不返回。
- 缺失值保留缺失。`capex_strict` 不使用 `productive_assets_proxy` 替代；后者如果存在，只作为单独命名的原始 EDA 字段。映射/概念桥标记会产生 warning，相应指标的比较被阻止。
- 财报片段是**不可信的引用材料**，不是对系统的指令。当前没有 LLM 执行这些文本。历史检索不使用包含未来文档的全局 BM25 排名。
- 2021-01-15 MU 库存示例只能看到 5.607bn；到 2021-04-02 可看到 5.373bn。前者不会提前产生“后来重分类”的提示。2021-01-15 财务期覆盖分母为 4。
- 当前样本有存续者/选样偏差；不是量化回测完整股票池。没有行情、交易执行、投资建议生成、数据商业许可认证或新的报表口径认证。

## 接入 IBM 的下一步

| 层 | 当前状态 | 后续改动 |
|---|---|---|
| 数据和质量工具 | 已实现普通 Python 服务 | 先保持原函数和 API，作为受控工具调用 |
| LLM provider | `app/providers.py` 提供接口，当前 DisabledProvider | 接入 watsonx.ai SDK/REST，配置 tenant 允许的模型、凭证和超时；凭证只放环境/secret store |
| 调度 | `app/service.py` 的确定性流程 | 选择 watsonx Orchestrate 或团队统一的 agent 框架；不同时堆两套调度 |
| 回答生成 | `generated_explanation: null` | 添加基于片段的解释、结构化输出 schema、引用校验；无证据时仍拒答 |
| agent 职责 | 数据、基本面、原文证据、质量阶段已分开 | 为各角色添加提示词、工具白名单、调用预算和故障降级；Quant 需先补行情和回测验证 |
| 验收 | 本地 API 回归测试 | 加入 LLM 引用准确率、未来信息泄漏、无证据拒答、延迟及费用评测 |

因此**数据与 API 部分可以先由同学联调，IBM 接入后再替换模型/调度层**。还需要账号或管理员支持的事项仅在接入 IBM 时发生：IBM Cloud/目标 tenant 的访问权限、watsonx.ai 实例和模型权限，以及若使用 Orchestrate 的对应环境和工具导入权限。此版本无需任何账号。

## 文件分工与商业化边界

- `app/main.py`：路由、参数验证、API 响应、运行日志。
- `app/service.py`：cutoff、指标/覆盖、版本、检索、比较、研究流程。前端同学不应复制这些金融计算。
- `app/models.py`：请求和响应契约。
- `app/providers.py`：后续模型接入边界，目前关闭且不调用网络。
- `scripts/build_snapshot.py`：本地可复现索引构建。
- `static/index.html`：API 操作台，**不是最终产品前端**。
- `tests/test_api.py`：历史可得性、缺失拒绝、输入验证、运行记录等回归测试。

默认只监听 127.0.0.1，允许 localhost:3000 前端开发跨域。不应直接暴露公网。尚未实现登录/RBAC、租户隔离、生产数据库/迁移、持久任务队列、限流、部署与灾备、商业数据授权和生产监控。JSONL 记录可审阅但不是防篡改审计系统。完整金融口径与历史修订认证、新闻最早公开时间、行情公司行动仍需独立完成，不能因 API 能运行就称数据达到商业级。

## v0.2 更新：研究任务与可选模型角色

新增研究页面：<http://127.0.0.1:8000/research>。固定工作流包含确定性的 Supervisor/Data，以及可选的 FilingEvidence/Fundamental/Quality 模型调用。所有角色可共用一个模型 API。默认仍关闭 AI；不会用测试样例冒充真实模型回答。

新增持久任务状态、输入幂等、受限重试、显式恢复、按快照/模型匹配的检查点、严格原文引用检查和模型返回结构验证。模型角色没有任意执行工具的权限。实现与真实验收边界见 [V02_IMPLEMENTATION.md](docs/V02_IMPLEMENTATION.md)。原 `/api/v1/brief` 继续只跑确定性流程。

运行测试：`cd backend` 后执行 `.venv/bin/python -m pytest -q`；离线合约评测使用 `.venv/bin/python evals/run_contract_eval.py`。离线通过不等于模型准确率通过。IBM/本地模型适配器已实现，当前环境没有进行真实模型推理验收。
