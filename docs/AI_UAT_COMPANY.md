# 公司 AI 的首次 UAT 联调

现场记录维护批准的 HTTPS Base URL、精确模型 ID 和数据使用政策。Provider 配置使用 `kind=custom_vlm`、`api_style=openai_chat`、`media_transfer_mode=inline_data_url`、`api_key_env=COMPANY_VISION_API_KEY`，signed URL 前缀列表为空。Base URL 保留 `/v1`，网关追加 `/chat/completions`。内部媒体授权和公司 Bearer Key 分别管理。

1. 核对基础 UAT 和资源门禁。宿主机可先匿名请求批准站点的模型列表。证书校验通过并收到 401，即可记录宿主机到认证入口可达。
2. 接受包含 Chat 回包修复及内部零费用策略的 AI Gateway 固定制品。公司自托管联调使用 `company-uat-trial`，两项金额均为 0，并发为 1、自动重试为 0。将 `deploy/compose/company-ai-provider.json.template` 的地址和模型占位符替换成批准的精确值，序列化为单行 JSON 数组，写入仓库外 `company-ai-provider.env` 的 `SMARTSCAN_AI_PROVIDERS` 字段。文件按 root:root 0600 安装。只对合成图所在普通文档项目授权。每分钟允许 3 次推理，让一次 H5 推荐增强依次完成三个子任务。失败时先检查脱敏证据。
3. **在启动 AI Profile 前，由共同使用人录入 Key。** 先把已审核的 `tools/enroll_uat_company_ai_key.py` 作为 root 管理的普通文件安装到 `/usr/local/libexec/smartscan/enroll_uat_company_ai_key.py`。普通用户不得修改程序或其父目录。这一步只在部署方案和制品获准后进行。登录自己的 SSH 终端：

   ```powershell
   ssh smartscan-server
   ```

   单独执行下面的命令，等 sudo 提示结束且出现“公司 AI Key（隐藏输入）”时，再从密码管理器粘贴：

   ```sh
   sudo /usr/bin/python3 -I /usr/local/libexec/smartscan/enroll_uat_company_ai_key.py
   ```

   程序原子发布专用目录 `/etc/smartscan/uat/company-ai`（root:root 0700）。`key.env` 存放公司 Key，`internal.env` 存放服务器本地随机生成的内部认证令牌，两者均为 root:root 0600。已存在旧版单文件、正式目录或暂存残留时停止。Compose 叠加文件只给 ai-gateway 注入公司 Key，内部令牌仅供 API、AI Worker 和 AI Gateway；网关的临时存储使用现有 16 MiB tmpfs。Compose 需要支持 `env_file.format: raw`。基础控制器目前只支持 Worker 或 Web 的单镜像增量并要求基础模式下 AI 服务关闭。实际激活还需支持公司 AI 的固定部署路径、只更新必要服务及相应的回滚验证。禁止输出展开后的现场配置。
4. 从 AI Gateway 容器网络复核 DNS、TLS、认证和模型 ID。只对合成测试项目开放 AI，核对待处理队列，在 H5 提交一次“推荐增强”，核对分类、方向和标题三个子任务的结果。标题必须匹配下文固定样本。记录脱敏任务引用、耗时、零金额、候选及接受/导出结果。判定依据包含生产代码使用的 `response_format=json_schema`、正确的任务 ID 和结果版本。
5. 对 401、403、模型不匹配、预算拒绝或输出校验失败，记录脱敏原因并停止首次试验。保留基础 CPU 流程和原始图，不输出图片字节、模型原始响应、内部媒体凭据或公司 Key。现有主机连通性与离线契约测试分别记录，直到真实任务回传前保持工作包进行中。

## 已接受的网关及部署顺序

首次制品已完成导入，现场启动因缺少 Alembic 迁移文件而退出。该制品保留为历史接受记录。替代制品必须用原始默认进程启动，在只读根、有界 tmpfs、关闭自动迁移的条件下核对临时 PostgreSQL 版本并通过 HTTP 健康检查。CI 使用隔离网络和合成 Provider，真实公司认证与结果回传另作现场验证。替代镜像、归档与映射须重新接受，已录入的 Key 继续保留。

共同使用人已通过 D-139 接受主线提交 `c210bf9fde5db4333960f2e68e6421a0bd5ad80f` 产生的修复镜像。运行 48747996504 的映射原始字节保存在 `deploy/releases/company-ai-trial-map.json`。首次接受的映射见 D-138 及提交 `523d15d711679800c4c44a8200a4cee816c1a83c`。

1. 在独立普通用户目录 `~/smartscan-company-ai-trial-3b3a2617c8ce` 暂存固定归档、映射、校验工具和 Compose 叠加文件，目录权限 0700，文件权限 0600。只读动作 `verify` 校验固定归档，旧目录保留。
2. 复用已安装的 Provider 配置和已录入的 Key。新叠加文件以 root:root 0644 独立安装到 `/usr/local/libexec/smartscan/docker-compose.uat-company-ai-3b3a2617c8ce.yml`，在启动前核对文件摘要。旧叠加文件保留供核对。
3. 获准导入后，普通部署用户以同一工具的 `import` 动作导入或复用精确本地 Tag。工具向 Docker 传入已经密封并核验过的同一份字节，复用统一控制器的 Docker 29 身份校验。冲突 Tag 拒绝继续。
4. 单独启用联调时，固定 Compose 项目为 `smartscan-uat`，依次加载原 `deploy.env`、`local-images.env`、基础 Compose 和已安装的公司 AI 叠加文件。先以 `--profile ai up -d --pull never --no-deps ai-gateway` 只启动内部网关，验证其健康、精确模型 ID 和认证。确认队列与资源后以同一叠加配置定向更新 API，检查 API 健康与共享入口。首次联调按下节运行单任务 Worker。
5. 撤销试验时先停止领取 AI 任务，核对在途任务后停止 AI Worker 和网关。如果 API 已切换，则只用基础 Compose 恢复 API 并复查健康和入口。保留旧镜像、归档和数据库，基础 UAT 状态机不重跑。

## 固定合成图业务验收

1. 从仓库 OCR 冒烟样本原始字节取得合成 PNG，大小 2603 字节，SHA-256 为 `d52709bfd19d3d12640c0dcffc99046a39e0c12ec98373bce4e2225dffdb38f6`。在 H5 以项目所有者身份创建普通文档 `SmartScan-AI-2026`，仅上传原始 PNG，等 CPU 生成第一个基础版本。
2. 在“AI 智能建议”中阅读传输说明，为此项目启用 AI，选“通用智能建议”并点击一次“获取当前页智能建议”。保留排队状态，避免重复提交或编辑页面。
3. 通过同一 Compose 项目以 `run -T --no-deps --pull never worker-ai python -B -` 将已审核的 `tools/company_ai_synthetic_job.py` 原始字节从标准输入交给非 root Worker。复用已接受的 Worker 镜像及只读业务挂载。脚本验证单页、所有者授权、原图和基础结果哈希、版本、任务种类和首次领取条件。若另一任务的过期回收被触发则回滚领取事务。
4. 单任务进程在一次处理后退出。核对真实 Provider、三个子任务结果、合成标题、尝试数、耗时与内部记账。上述 2603 字节 PNG 的完整文字为 `SMARTSCAN OCR 2026`，至少一个标题候选须忽略大小写与空白后全文相等。Windows 直连使用的 4877 字节样本与此不同。
5. 脚本在任务提交结果后独立判断验收条件。退出码非零时保留现场，先只读核对任务状态、调用次数和标题匹配标志。如果已有候选，不重复提交或再次运行 Worker。接受候选与导出由项目所有者通过 H5 确认。
6. 当方向为 0° 且只应用标题等建议时，图像仍为原版本。此时无需切换预览。只有已接受的建议来源版本与当前图像版本不同时，才显示“查看基础版本”。选择它之后才显示“返回当前版本”。

### 重复提交与排队

查看已有结果时使用“刷新建议状态”。新版 H5 对当前页同版、同类型的待决定或已接受建议再次请求时要求确认。若发生误点，先暂停领取，不重复运行首次脚本。具备取消入口的 Web 部署后，由项目所有者选中同一页和同一分析类型，确认新任务仍在排队，再选择“取消排队”。该动作只针对本次任务，原建议和导出保留。如任务已开始，取消不能撤回已经发出的请求。应复核取消状态和调用次数，再决定是否允许后续推理。

### 联调期间更新 Web

1. 候选清单 `uat-2026-12-14-web-ai-suggestions.json` 以 R5 为基线，基础六镜像中的网关与现场临时叠加的公司网关分开管理。离线 CI 使用关闭 AI 的基础模式。候选通过后仍需共同使用人明确接受 Web、归档与清单。
2. 现场切换须另行授权。停止领取，复核无在途推理及排队清单，保留历史候选和导出。按前文撤销试验的流程恢复基础模式，复核入口和 CPU 服务。不能跳过控制器的 AI 服务关闭检查，不能为清队列而启动常驻 Worker。
3. 用已接受的离线资产只更新 Web 和代理，复验共享入口。控制器会使旧版共享入口与人工验收标记失效，保留历史记录。新版本须独立复核，不复写旧回执。项目所有者可通过已有任务接口取消排队，此接口不要求启用 AI。复核排队和调用次数后再决定是否恢复联调。
