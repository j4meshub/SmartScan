# 公司 AI 的首次 UAT 联调

现场记录维护批准的 HTTPS Base URL、精确模型 ID 和数据使用政策。Provider 配置使用 `kind=custom_vlm`、`api_style=openai_chat`、`media_transfer_mode=inline_data_url`、`api_key_env=COMPANY_VISION_API_KEY`，signed URL 前缀列表为空。Base URL 保留 `/v1`，网关追加 `/chat/completions`。内部媒体授权和公司 Bearer Key 分别管理。

1. 核对基础 UAT 和资源门禁。宿主机可先匿名请求批准站点的模型列表。证书校验通过并收到 401，即可记录宿主机到认证入口可达。
2. 接受包含 Chat 回包修复的 AI Gateway 固定制品，审核实际部署配置、项目授权、数据政策和单任务费用上限。首轮限制并发为 1、自动重试为 0，仅使用合成图。将仓库外 Provider 定义提供给网关，确认真实模式。保持当前 HTTP H5 仅作 UAT。
3. **在启动 AI Profile 前，由共同使用人录入 Key。** 先把已审核的 `tools/enroll_uat_company_ai_key.py` 作为 root 管理的普通文件安装到 `/usr/local/libexec/smartscan/enroll_uat_company_ai_key.py`。普通用户不得修改程序或其父目录。这一步只在部署方案和制品获准后进行。登录自己的 SSH 终端：

   ```powershell
   ssh smartscan-server
   ```

   单独执行下面的命令，等 sudo 提示结束且出现“公司 AI Key（隐藏输入）”时，再从密码管理器粘贴：

   ```sh
   sudo /usr/bin/python3 -I /usr/local/libexec/smartscan/enroll_uat_company_ai_key.py
   ```

   程序只在交互终端首次创建 `/etc/smartscan/uat/company-ai-key.env`，所有者 root:root、模式 0600。已有文件时停止。中断后人工核对文件元数据；重新录入或轮换需单独处理。使用独立 Compose 叠加文件 `deploy/compose/docker-compose.uat-company-ai.yml`，只向 ai-gateway 注入该文件的值；要求 Compose 支持原样读取 env 文件（`format: raw`）。基础控制器目前不会自动采用该叠加文件。部署前以无密钥样例检查合并配置及资源总量，现场只检查字段存在性，禁止输出展开的 Compose 配置或容器环境。共享 runtime.env、H5 和 CPU/AI Worker 均不保存供应商 Key。
4. 从 AI Gateway 容器网络复核 DNS、TLS、认证和模型 ID。通过正常 UAT 项目授权提交一页高对比度合成图，选择标题提取，预期候选含 `SMARTSCAN 2026`。记录任务 ID 的脱敏引用、耗时、费用、候选及接受/导出结果。判定依据包含生产代码使用的 `response_format=json_schema`、正确的任务 ID 和结果版本。仅返回一句读图文本不足以通过任务门禁。
5. 对 401、403、模型不匹配、预算拒绝或输出校验失败，记录脱敏原因并停止首次试验。保留基础 CPU 流程和原始图，不输出图片字节、模型原始响应、内部媒体凭据或公司 Key。现有主机连通性与离线契约测试分别记录，直到真实任务回传前保持工作包进行中。
