# 公司 AI 的首次 UAT 联调

现场记录维护批准的 HTTPS Base URL、精确模型 ID 和数据使用政策。Provider 配置使用 `kind=custom_vlm`、`api_style=openai_chat`、`media_transfer_mode=inline_data_url`、`api_key_env=COMPANY_VISION_API_KEY`，signed URL 前缀列表为空。Base URL 保留 `/v1`，网关追加 `/chat/completions`。内部媒体授权和公司 Bearer Key 分别管理。

1. 核对基础 UAT 和资源门禁。宿主机可先匿名请求批准站点的模型列表。证书校验通过并收到 401，即可记录宿主机到认证入口可达。
2. 接受包含 Chat 回包修复及内部零费用策略的 AI Gateway 固定制品。公司自托管联调使用 `company-uat-trial`，两项金额均为 0，并发为 1、自动重试为 0。将 `deploy/compose/company-ai-provider.json.template` 的地址和模型占位符替换成批准的精确值，序列化为单行 JSON 数组，写入仓库外 `company-ai-provider.env` 的 `SMARTSCAN_AI_PROVIDERS` 字段。文件按 root:root 0600 安装。只对合成图所在项目授权，在 H5 选择“复杂 OCR”。首次任务受理即占用一次试验名额，数据库记录令进程重启、Worker 再次领任务及跨日均无法重复调用。失败时先检查脱敏证据。
3. **在启动 AI Profile 前，由共同使用人录入 Key。** 先把已审核的 `tools/enroll_uat_company_ai_key.py` 作为 root 管理的普通文件安装到 `/usr/local/libexec/smartscan/enroll_uat_company_ai_key.py`。普通用户不得修改程序或其父目录。这一步只在部署方案和制品获准后进行。登录自己的 SSH 终端：

   ```powershell
   ssh smartscan-server
   ```

   单独执行下面的命令，等 sudo 提示结束且出现“公司 AI Key（隐藏输入）”时，再从密码管理器粘贴：

   ```sh
   sudo /usr/bin/python3 -I /usr/local/libexec/smartscan/enroll_uat_company_ai_key.py
   ```

   程序原子发布专用目录 `/etc/smartscan/uat/company-ai`（root:root 0700）。`key.env` 存放公司 Key，`internal.env` 存放服务器本地随机生成的内部认证令牌，两者均为 root:root 0600。已存在旧版单文件、正式目录或暂存残留时停止。Compose 叠加文件只给 ai-gateway 注入公司 Key，内部令牌仅供 API、AI Worker 和 AI Gateway；网关的临时存储使用现有 16 MiB tmpfs。Compose 需要支持 `env_file.format: raw`。基础控制器目前只支持 Worker 或 Web 的单镜像增量并要求基础模式下 AI 服务关闭。实际激活还需支持公司 AI 的固定部署路径、只更新必要服务及相应的回滚验证。禁止输出展开后的现场配置。
4. 从 AI Gateway 容器网络复核 DNS、TLS、认证和模型 ID。只对合成测试项目开放 AI，核对待处理队列，在 H5 单次提交“复杂 OCR”（`complex_ocr` 对应唯一的 `ocr_formula`）。默认的“推荐增强”会发起多项任务。预期返回的版面文字候选含 `SMARTSCAN 2026`；记录脱敏任务引用、耗时、零金额、候选及接受/导出结果。判定依据包含生产代码使用的 `response_format=json_schema`、正确的任务 ID 和结果版本。
5. 对 401、403、模型不匹配、预算拒绝或输出校验失败，记录脱敏原因并停止首次试验。保留基础 CPU 流程和原始图，不输出图片字节、模型原始响应、内部媒体凭据或公司 Key。现有主机连通性与离线契约测试分别记录，直到真实任务回传前保持工作包进行中。
