# SmartScan 长任务进度

更新时间：2026-12-28

## 当前断点

| 项目 | 当前值 |
|---|---|
| 当前里程碑 | M8 公司 AI 自助 UAT 与可靠性，M9 可信 HTTPS 等待外部条件 |
| 当前工作包 | `AI-UAT-003E` 页码网关增量与双页回传 |
| 工作包状态 | D-146 固定候选已接受，网关切换和双页验收分别记录 |
| 当前分支 | `codex/ai-uat-003e-page-gateway-release` |
| 最后验证基线 | 切换前为 D-144 Web 与网关，D-145 能力已启用，八容器巡检通过，队列空闲 |
| 上一工作包 | PR #165 合并，网关单独交付运行 49705833659 通过 |
| 下一现场步骤 | 校验固定离线归档，单独切换网关并复查，用户主动提交合成双页。不得自动重发失败任务 |

## 当前工作包进展

- 2026-12-28，负责人接受[页码网关及叠加配置](AI_UAT_COMPANY.md#d-146-页码网关增量)。固定原始映射，测试证明与 D-144 的差异仅限网关，Web、其余基础镜像和配置契约保持不变。切换前网关策略、心跳和队列通过。尚未以新版本验证真实页码。
- 专项 17 项通过、2 项跳过。Ruff 和格式通过。全量 Python 789 项通过、47 项跳过，覆盖率 88.23%。本机默认库未到最新迁移，隔离空库首次记录输出遇到终端编码问题，改用退出码后完整升级及漂移复核均通过。未变更现场数据库。
- PR #166 首次构建 Web 时 Alpine 已提供 BusyBox 1.37.0-r35，旧的 r32 约束无法满足。同步固定 busybox、busybox-binsh、ssl_client 三个包及 CI 实装版本检查，保留漏洞扫描。只修复后续构建，不替换 D-144 Web 或 D-146 网关。

## AI-UAT-003D 页码返回格式与网关单独交付

- 2026-12-16，负责人启用 D-145，网关已声明 OCR，限额与叠加文件不变。跨页 PNG 一次上传生成左右两页。两次主动提交存在排队重叠，常驻 Worker 各领取一次。两页均完成分类、方向和标题，第 4 步实际调用耗时分别 8422、10889 毫秒，均被 `provider_output_schema` 拒绝。无重试、零内部金额、熔断关闭。与旧配置在请求规划阶段拒绝的 66% 分开记录。未保留模型原文，不能从此错误推断具体字段。
- 仅对 Chat 页码任务补齐完整八字段要求，约束不确定时的空值及证据来源。保留原有结果验证，使用固定拒绝类别。公司候选工作流增加仅更新网关模式，沿用 D-144 Web 证据。单测覆盖阿拉伯和罗马页码、无页码、不确定、字段不符、任务身份与仅生成网关。结构化、网络、可靠性及交付专项 150 项通过、2 项跳过，补充交付测试后该组 8 项通过、2 项跳过。Ruff 和格式通过。未将测试替身作为真实页码成功证据。

## AI-UAT-003C 扫书与复杂 OCR 能力

- 2026-12-16，原单行合成图在扫书模式没有可信书脊，CPU 返回 `spine_not_confident`，保留一页。推荐进度 66% 失败，分类、方向与标题各一次成功，标题匹配，页码没有对应外部调用。现场能力只有分类和文档理解，网关把页码和复杂 OCR 映射到缺失的 `ocr`。本地用同配置复现 `provider_capability_missing`，不是限流。
- 独立常驻模板只增加 `ocr`，用当前网关生产加载器比较新旧生效字段。仅在无排队与在途调用时暂存非密钥声明。没有重发旧任务、调整频率或替换镜像。配置生效和真实推理分别验收。
- 首次联调模板保留，常驻测试改为按 H5 的扫书任务列表构造真实请求计划。旧配置拒绝页码和复杂 OCR，新配置两者可规划。新增合成跨页样本，生产拆页算法和本机隔离 API 验证单次上传建立左右两页。专项 74 和 26 项通过，Ruff 与格式通过。未用规划结果冒充推理成功。

## AI-UAT-003B 常驻运行策略复核

- 2026-12-16，复核 D-144 切换。新网关已离线导入并核验身份，受限控制器已登记 Web。负责人切回基础模式后，控制器仅一次续接，保留 PostgreSQL、API、双 CPU Worker 身份。额外只读 HTTP 检查首次因函数名覆盖模块失败，修正后核对脚本字节与来源一致，未重复切换。旧绑定和人工记录原样归档。共享入口复验通过，下一项为 `basic_uat_verified`，不得复用旧版人工结论。
- 负责人恢复常驻 AI，复核八个服务、叠加文件摘要、网络和健康。三名 Worker 心跳新鲜、重启为零，网关符合每分钟 12 次、并发 1、零费用和 Provider 不重试。AI Worker 退避基数为 61 秒。首页资源与 API 200，未认证能力接口 401，内部媒体 404。首检无新模型请求、无积压，熔断冷却到期。
- 负责人在 H5 主动提交固定 2603 字节合成 PNG，常驻进程只领取一次。排队 623 毫秒，处理 29418 毫秒，端到端 30041 毫秒。分类、方向、标题各一次成功，标题匹配，三个结果均有真实 Provider 证据。任务达到 100%，负责人确认 H5 已显示建议。熔断关闭，未重放旧图或手工触发推理。
- 巡检增加两个容器内只返回布尔结果的策略检查。首次组合复查遇到负 1 秒心跳，随后实测为 792 毫秒。原查询使用事务开始时间，改用读取聚合时刻并保留未来心跳告警。复查三名 Worker 心跳为 0、4、1 秒，零积压、零重启，巡检通过。24 小时计数保留旧版三次失败。
- Ruff、格式通过，策略专项 44 项通过、2 项跳过，首轮全量 779 项通过、47 项跳过，覆盖率 88.21%。增加采样时刻回归后巡检 8 项通过。首轮 Android 两项均在 Robolectric 下载依赖时抛出 MavenArtifactFetcher IOException，未跳过测试。

## AI-UAT-003A 制品准备

- 2026-12-15，共同使用人接受 [D-144 固定制品](AI_UAT_COMPANY.md)。下载运行 `49496256440` 的制品 `16857769061`，校验 ZIP、清单、来源、平台、配置、Web 14 层与网关 13 层的压缩和解压摘要。保留五个不变镜像的原始映射记录。两份归档与五份配套文件在服务器普通用户独立目录通过摘要、类型、权限及单硬链接检查。未读取 Key。
- 验证时 PowerShell 未展开文件通配符，改用精确测试路径。公司 AI、离线镜像和统一控制器专项 101 项通过、10 项跳过，Ruff 和格式通过。制品接受与暂存不代表 35% 失败已在现场修复。

## OPS-003 巡检与隔离演练

- 2026-12-15，PR #160 首次 Android Robolectric 下载 Maven 依赖失败，单项重跑通过后合并。主线镜像供应链及离线候选验证通过。只核对小型审核资料，未拉取镜像或部署。
- `OPS-003` 现场首次检查发现无健康探针容器的 Docker 模板字段缺失，改用可选索引读取。复查八个服务重启计数均为 0，三名 Worker 心跳均在 10 秒内，到期、退避、失效租约均为 0。网关健康，熔断为 `probe_due`，巡检明确提示关注。CPU 和内存上限合计 7.35 vCPU、13504 MiB，共享卷余量高于预警线。未修改共享监控。
- `POC-006` 本机独立临时 SQLite、真实 ASGI 路由和合成图单轮演练，首次未预置浏览数据，补充四个浏览账号各一页后复跑。16 个会话登录、12 次上传和 4 次下载通过，新增任务均在两秒内可见，无缺失或隔离告警。仅到排队，未运行 Worker 或模型，未测 30 分钟及资源峰值，容量门禁保持未通过。
- 修正 Ruff 字典写法后，检查与格式通过。监控和负载专项 26 项、巡检 4 项通过。全量 Python 775 项通过、47 项跳过，覆盖率 88.21%。

## AI-UAT-003 现场与修复记录

- 2026-12-15，真实任务由常驻 Worker 自动领取，分类成功 1 次，方向检测 3 次均为 `provider_output_rejected`，熔断打开。未见限流、OOM 或重启。历史证据不足以判断拒绝子类型。未读取图片、模型回答、凭据或重放任务。
- 先验证空闲和固定身份，再在线调整 AI Worker 重启策略，与两名 CPU Worker 一致。其余服务不变。D-143 新增网关固定脱敏分类和不可重试响应，叠加配置限定每分钟 12 次、单并发及队列 61 秒退避。H5 更新排队、等待重试、失败和留存提示。未执行数据库迁移。
- 首次连续扫书测试发现限流抛错回滚拒绝状态，导致并发名额未释放。改为拒绝事务提交后抛错，复测 12 次放行、第 13 次拒绝、61 秒后恢复。Python 全量 768 项通过、47 项跳过，覆盖率 88.18%。追加候选和续接测试后两组专项分别 8 项通过、2 项跳过和 7 项通过。H5 单测 55 项、Chromium 14 项通过。Ruff、格式、语法与隔离迁移漂移通过。未模拟或代填现场成功。

## AI-UAT-002 初次启用记录

- 2026-12-15，D-142 将可信 HTTPS 前的自助 AI、稳定性、监控与隔离负载演练、离线固定集评估前移。未降低移动真机、实时相机、企微或正式生产的 HTTPS 门禁。
- 现场最初为基础模式，无已授权项目或待处理任务。复核已安装两份 Compose、D-139/D-140 组合及四份镜像运行身份。普通会话无权读取受保护的配置，静默检查要求本人 sudo。共同使用人完成启动，原 Key 复用，未运行迁移、未修改共享 Nginx。
- 启动后核对网关 Provider 就绪 1，AI Worker 运行常驻入口并持续发送心跳。AI Worker 只连接 data，业务目录只读。网关仅连接 data 和 egress，两者无宿主端口。八个容器重启次数均为 0，全部只读根、PID 有限、日志按 10m × 3 轮转，CPU 合计 7.35 vCPU，内存上限合计 13,504 MiB。回环和共享入口健康返回 200，内部媒体入口 404，未登录访问能力接口 401。
- 复核时已启用项目数及待处理 AI 任务均为 0，累计 3 次调用仍是历史单任务。测试替身覆盖常驻循环下先取消、再连续主动提交两次、幂等、候选回传和空闲心跳，不替代常驻真实推理验收。
- 新测试首次因单独替换测试存储根导致基础页未就绪。复用套件隔离存储、单独隔离队列数据库后通过。Python 全量 759 项通过、47 项跳过，覆盖率 88.19%。H5 单测 55 项、Chromium 13 项通过。Windows 浏览器用例完成后本地静态测试服务未退出，仅结束本次测试进程，Playwright 正常返回。Ruff、格式、脚本语法、隔离迁移漂移检查通过，无运行代码、接口、双语文案、迁移、制品或控制器变更。

## AI-UAT-001 历史记录

- 2026-12-15，负责人确认公司自建 AI 的受控 UAT 政策，仓库外记录摘要见 D-141。未改变 Provider、处理方式或范围且授权有效时不重复询问。保留项目级授权和独立运行门禁。
- 本机验证 D-140 相对 R5 只改变 Web，D-139 试验映射仍绑定原基线。首次只读探针合并读取 Web 可选字段时报格式错误。拆分读取后确认镜像默认用户字段为空，沿用控制器核对四份归档、Docker 29 描述符及完整层链，全部匹配。
- 在 UAT 主机使用已验收 Web、Worker 和网关镜像进行隔离联调。Worker 内 API 源码与部署 API 对应提交的应用目录一致。网关缺少凭据时真实返回一次 503。授权撤销、基础预览及 JPG/PDF 完整和分段下载均通过。详见[故障降级验收](AI_UAT_COMPANY.md)。未设置公司 Key、调用外部模型或修改业务数据库。
- 隔离副本均已退出，原六个容器身份未变。入口与 API 200、静态 Range 206、内部媒体入口 404，历史首单仍为 3 次调用、累计 31,785 毫秒、内部记账 0，误点任务仍为 0 次。AI 网关和 AI Worker 保持关闭。
- 增加 D-139/D-140 组合约束和 Worker 客户端的超时、连接中断、502、503、409 回归测试，核对授权撤销、失败码、预览与导出。AI 专项 145 项通过、2 项跳过，计划与部署测试 8 项通过。首次格式检查提示一处换行，修正后 Ruff、格式、隔离库迁移漂移及差异检查通过。完整矩阵见本分支 PR。未改变运行代码、接口、迁移、客户端双语文案或现有部署映射。

- 2026-12-15，共同使用人确认新版 Web 全部复测正常，覆盖登录、创建项目、上传、CPU 处理、智能扫描、连续扫书、预览、JPG 和 PDF 导出下载、PDF 非空可复制 OCR 文本及困难倾斜图保留原图。Range 使用本次发布已验证的共享入口 206 证据。试卷净化、实时相机、企微和正式移动端网络安全不在本次验收范围内。
- 以当前发布、OCR 冒烟和共享入口三份证据生成独立人工记录，核对本地与服务器摘要一致，保留 R5 旧记录。受限 `verify-uat` 一次通过。外层脚本误要求成功响应包含附加字段，未自动执行后续查询。单独执行一次只读 `status` 确认 19 项已完成，未重试验收。未查看业务文件、读取密钥或再次调用模型。
- 现场复核时数据库、API、主 Web 和回环代理健康，两个 CPU Worker 运行，AI 网关与 AI Worker 关闭。控制器完成状态仅覆盖基础 HTTP UAT。现场故障降级仍无实测证据。
- 本地执行计划、部署方案、合成任务、AI 业务与可靠性、人工验收和控制器测试共 113 项通过、8 项跳过。`git diff --check` 通过。此次仅更新文档，无接口、数据库迁移、双语 UI 或运行配置变更。

- 2026-12-15，项目所有者确认已取消排队。只读复核固定合成页的第二条建议和关联任务均为 `canceled`，领取次数和模型调用均为 0。没有排队、处理中或待重试的 AI 任务，合成页无有效媒体授权。首条建议仍为 `accepted`，标题应用记录保留，调用总数仍为 3。图像仍为 v1，接受后生成的非空 PDF 记录仍为 `ready`。未读取文件正文或重新下载。
- API、数据库、Web 与代理健康，双 CPU Worker 心跳新鲜。网关和 AI Worker 保持停止。控制器状态与本次发布绑定匹配，取消动作不代替新版人工验收。
- 本地模拟不可重试超时，验证基础预览字节不变、JPG 和 PDF 仍可导出与完整下载、Range 返回 206，且没有再次调用模拟网关。AI 业务、降级、可靠性、媒体授权与验收证据专项 39 项通过，Ruff、格式及隔离临时库迁移漂移检查通过。未对现场网关注入故障。

- 2026-12-15，共同使用人已接受 D-140 固定 Web、离线归档及清单。主线按需运行 [49432629430](https://github.com/j4meshub/SmartScan/actions/runs/49432629430) 通过。下载遇到 TLS 查询中断及传输缓慢，沿用原运行的同一制品，从 11 MiB 继续分段下载。GitHub 压缩包和归档分别校验，上传后复核四份文件及候选入口，无部分文件。其余五项与 R5 一致。
- `accept-release` 已登记增量。非交互暂停网关要求密码，共同使用人恢复基础模式。复核 API 不再使用 AI 叠加配置、网关和 AI Worker 均未运行。未读取或轮换 Key。仅一次 `resume-basic-uat` 完成切换，入口复验前后数据库、API 和两个 CPU Worker 容器身份一致，未重复迁移或推理。
- 首次附加 HTTP 探针存在 Python 名称冲突，修正只读探针后核对静态文件与来源提交逐字节一致。旧绑定与人工证据无覆盖归档到 R5 目录，摘要未变。控制器 `verify-uat` 通过共享入口验证，重定向 308、首页与 API 200、Range 206、内部指标 404，回环端口边界保持。新绑定已生成，尚未写入人工通过状态。
- 部署后只读复核合成任务为已接受 1 条、排队 1 条，调用分别为 3 次和 0 次。H5 单元测试 55 项、Chromium 13 项、AI 业务与合成页测试 9 项通过。新增浏览器用例模拟已授权项目在 AI 关闭时取消第二条任务，确认无重提且旧建议与导出入口保留。该用例不代表用户已取消现场任务。

- 2026-12-14，PR #153 合并提交 `d138dd9193f27ce80bfefae995d3ef08cb4ca4bb` 的主线镜像供应链运行 `49245877257` 通过。Web 固定源为 `ghcr.io/j4meshub/smartscan-web@sha256:63e6ae0f1327ad3784ec76839d93439a7d66f6d0fdb3b48d35acc42a6ec6ce7e`。候选 `uat-2026-12-14-web-ai-suggestions.json` 的 LF SHA-256 为 `74d07422902951c3f227ab149927064a534303b61a500bed3c56d6d3356e13c9`。基线为已接受 R5，只有 Web 变化。离线工具计划解析及 Ruff 通过，控制器与离线专项 94 项通过、8 项跳过。归档摘要以该候选 PR 的 Linux 验证结果为准，未自动接受或部署。
- 现场只读复查确认 Web 与代理都在使用 R5，共享入口及 API 健康请求返回 200，AI Worker 运行数为 0。公司网关仍按试验配置运行，基础模式控制器不允许在该状态下直接热更新，详见 `AI_UAT_COMPANY.md`。
- 候选 PR #154 首次 CI 的 API 作业失败，本地复现联调映射核验错误。旧测试和网关候选生成器隐式读取最新 Web 清单，混淆了待审版本和已接受的 R5。改为验证联调映射固定摘要，在已审核谱系中按基线摘要唯一匹配，再复核五项来源。候选替代基线或基线重复均拒绝，未更改任何已接受映射。联调与离线专项复跑 23 项通过、2 项跳过。

- 2026-12-14，固定合成页首次建议状态为 `accepted`，项目标题建议已应用，方向为 0°，图像仍是 v1。接受后生成一份非空、状态为 `ready` 的 PDF，用户确认下载正常。未读取导出正文。此例没有不同图像版本可切换，跨版本预览仅有自动化测试证据。
- 用户误点后产生第二条同类型、同版本的 `queued` 任务，复查时该任务模型调用 0 次，首单仍为 3 次。单任务 AI Worker 已退出。未自动取消或再次领取。原 HTTP 页面仍需更新，前两项修正见 PR #151、#152。
- H5 对同页同版本同类型的未决定或已接受建议增加重提确认，说明图像未换版的情况。取消排队复用现有所有者接口。55 项 H5 单测、12 项 Chromium 用例和 9 项 AI 业务与合成页测试通过。浏览器用例模拟了排队与取消，没有在真实项目中执行取消。

- 2026-12-14，固定合成页任务已达到 `candidate_ready`。真实公司 Provider、Chat 协议及精确模型标识三项均匹配。分类、方向、标题各成功调用 1 次，分别为 10240、9149、12396 毫秒，累计 31785 毫秒，预留和记账金额均为 0。该耗时只统计模型调用。
- 首次单任务脚本退出码 1，未发生 OOM。验收误用了另一张 Windows 直连样本的标题。复核仓库 PNG 和现场固定任务，标题与图中完整文字 `SMARTSCAN OCR 2026` 一致。脚本改为只忽略大小写和空白的全文匹配。新增六例中有三例在旧实现复现误判，修正后专项测试 7 项通过。未重跑推理，不将只读复核记成原脚本成功。
- Ruff、格式、接口兼容和 AI Schema 检查通过。本机默认 SQLite 未升级，首次漂移检查被拒绝，使用隔离临时库完成升级后无漂移。Windows 全量测试首轮两项控制器用例失败，单测复跑及未改代码的全套复跑均通过，未确定首次失败原因。最终 751 项通过、47 项跳过，覆盖率 87.79%。

- 2026-12-14，HTTP 下点击“获取当前页智能建议”出现 `secure_random_unavailable`。现场确认合成项目有 1 张已授权的首版页面，检查时增强任务和模型调用均为 0。旧版 AI 幂等键只接受 `crypto.randomUUID`，浏览器在构造请求头时中止。H5 登录设备标识、上传和 AI 请求统一复用安全 UUIDv4 函数；缺少原生 UUID 时使用 `getRandomValues`，两者都缺失则拒绝。
- 新增单测在旧实现复现失败，修复后 H5 单测 54 项通过。首次并行浏览器运行未正常收尾，单进程重跑 11 项通过。Chromium 覆盖缺少原生 UUID 时的授权、单次 POST 和幂等键格式，接口响应使用测试数据。现网旧版通过临时 SSH 回环入口只读核对 H5、请求标识生成与 API 健康；业务推理仍待验证。

- 共同使用人通过本机回环入口提交后，现场只读核对合成页首版推荐增强任务 1 条，全部待处理 AI 任务共 1 条，公司模型调用 0 次，API 健康。原 HTTP 入口仍在使用旧 Web。
- 2026-12-14，修复网关运行身份匹配，健康 HTTP 200，真实 Provider 就绪 1 个。容器内带认证的模型列表请求成功，精确模型 ID 匹配，用时 3719 毫秒。首次联调预检中已授权项目、待处理 AI 任务、在途 CPU 任务均为 0，基础服务在运行，共享盘可用约 287 GiB。非交互 sudo 在执行 API 切换前要求密码。
- 首轮单任务入口只认固定样本和所有者授权，按任务 ID 调用已部署 Worker 的领取和处理函数。测试覆盖真实合成 PNG 上传与 CPU 处理、错误摘要、无关任务、重复领取及模拟候选不能通过真实验收。公司模型的图片推理、费用明细、接受和导出以实际任务证据为准。

- PR #148 已合并。固定运行 48747996504 在 Docker 29 上对修复归档验证默认进程、临时 PostgreSQL 0024 和真实健康 HTTP 200。用户授权固定网关替换及模型认证检查。真实模型列表结果须以现场为准。

- 已接受的网关离线归档和 Docker 29 运行时身份验证通过。现场以默认命令启动后约 13 秒退出，退出码为 0，重启次数 0，未发生 OOM。脱敏堆栈在 `ensure_database_current → head_revision` 抛出 Alembic `CommandError`，镜像缺少迁移脚本目录。健康和公司模型认证均未通过现场验证，AI Worker 未启动。
- 修复在网关最终镜像内随源码复制 Alembic 配置和版本链，并固定共享模块从 `/app` 加载。合并前镜像和待接受离线归档各用默认 CMD 对接由固定 Ops 镜像迁移到 `20261022_0024` 的临时 PostgreSQL。验收检查真实 HTTP 200、provider 模式和就绪数量；使用合成配置和隔离网络。

- D-138 固定此次接受的公司网关，Compose 的可选叠加文件引用精确本地 Tag。离线工具复用既有控制器内容与运行时身份校验，基础发布和现场基础 UAT 历史保持独立。

- PR #145 已合并。旧网关要求正数预算，且以正数费用统计限流次数。公司自托管试验支持同时显式将日上限与单次金额置零，并按开始的尝试统计限流。按用户调整，一次 H5 提交可运行多个子任务。普通文档推荐增强依次执行分类、方向、标题，每分钟允许 3 次。无需迁移。独立按需工作流生成并验证精确主线网关归档，候选与活动基础发布分别维护。

- 用户在 Windows 以 Bearer 认证查询模型列表，再向 Chat Completions 发送 4877 字节的合成 PNG。图片以 `image_url` 内联，返回 `SMARTSCAN 2026`。该次测试覆盖读图，SmartScan 的严格结构化响应仍待公司代理实测。
- UAT 主机身份复核通过。从宿主机直连批准的 HTTPS 网关，请求模型列表且不带认证，DNS 成功、TLS 校验结果为 0、HTTP 401，总耗时 2.45 秒。未启用 AI Profile，容器出站、任务授权、候选回传及用户接受尚待现场验证。
- 网关现有发送路径能生成 Chat 多模态请求，原返回路径把整个 Chat 响应作为任务 JSON 校验。本次补充单一完整 assistant 消息的解包和原有任务绑定校验。密钥隔离与验收顺序见[公司 AI 首次联调](AI_UAT_COMPANY.md)。

- PR #145 首次 CI 发现旧的顺序测试把 AI-UAT-001 永久固定在“未开始”。测试改为核对真实依赖，保留 HTTPS、企微和生产安全边界断言。针对计划和录入的本机测试 4 项通过，Linux root 专项由 CI 执行。

## OPS-001T 历史验证

- `OPS-001T`现场诊断确认两个CPU Worker历史退出均为`exit=137`和`OOMKilled=true`，固定2 GiB上限；日志仅有正常租约/OCR记录，没有应用异常栈。单实例恢复后在真实待处理任务中达到`1.999 GiB / 2 GiB`（99.97%），形成可重复的内存门禁证据。
- 现场以可逆方式只调整两个固定Worker：内存3 GiB、总memory+swap 4 GiB、`on-failure:3`，随后顺序启动。两个实例均running、`OOMKilled=false`、`RestartCount=0`，空闲内存约373 MiB和289 MiB；未修改镜像、数据库、迁移、网络、Nginx或其他项目对象。
- `/mnt/data`最新可用约458 GiB（88%已用），同日早先只有约111 GiB；SmartScan 50 GiB loop在创建时已完整物理预分配且未扩容，镜像、可写层和轮转日志也不足以解释数百GiB波动。因此共享盘压力不归因于SmartScan，未执行任何`prune`或共租户清理。
- UAT父盘门禁改为固定200 GiB硬余量并设置250 GiB预警：完整预分配前按“50 GiB + 200 GiB”检查，运行态直接检查200 GiB。loop内部2 GiB/15%及70/85/95阈值保持不变，生产容量决策不随之降低。
- 自动化结果：资源/预检/控制器专项`127 passed, 8 skipped`；全量Python`731 passed, 45 skipped`，覆盖率87.74%；Ruff检查及204个Python文件格式检查通过；全新临时数据库完整升级到`20261022_0024`后迁移漂移为`No new upgrade operations detected`；UAT配置校验器成功解析新Compose并确认无Secret输出。H5 Node单元测试53项通过，Playwright 10个用例全部显示通过；本机Windows在用例完成后WebServer退出阶段未自行结束，人工终止等待进程，交由PR Linux CI复核命令退出状态。
- PR #143首轮离线作业按旧行为重新扫描未变化的已激活R5 Web归档，并再次检出D-132已经记录的BusyBox可修复High。该结果没有被忽略或改级；流水线改为仅在候选发布清单字节变化或人工`workflow_dispatch`时扫描变化归档，Compose/控制器改动仍执行六归档内容链、Docker 29、传统daemon、真实OCR和完全离线状态机。新构建镜像继续由容器供应链工作流逐次执行严格Critical及可修复High/Critical扫描。
- PR #143第二轮Docker 29状态机正确读取到新Compose，但CI运行态断言仍硬编码Worker旧2 GiB值并失败；断言同步为3 GiB内存、4 GiB memory+swap、`on-failure:3`和OCR线程2，继续由真实容器而非仅静态YAML证明资源契约。
- PR #143第三轮进一步发现Compose只声明3 GiB内存而没有持久化现场已应用的4 GiB memory+swap上限；Docker 29真实inspect因此按门禁失败。Compose、校验器和漂移测试现同时固定`memswap_limit: 4g`，避免未来重建丢失运行态保护。
- PR #143最终轮全部适用检查通过：常规CI的API、Web、容器、Android和iOS成功；五镜像、可审计PostgreSQL供应链成功；离线工作流的Windows/Linux单测、Docker 29/containerd、独立传统daemon、真实OCR和完全离线状态机成功。变化归档漏洞步骤因候选清单字节未变化而按D-136跳过，新构建镜像仍通过容器供应链两类漏洞门禁。
- PR #143已合并为`2c93805b223fc7b5aa92d46ab38a4ebadf260afb`。共同使用人随后完成人工root资产升级；只读复核确认包装器、Python控制器、原生校验器和Compose摘要分别为`e71aaca1…5200`、`71892c85…33c9`、`242a53d9…d551`和`fa4e6713…67e`，与合并产物逐字一致。
- 最终现场复核确认两个CPU Worker均为running、`OOMKilled=false`、`RestartCount=0`，各自固定3 GiB内存、4 GiB memory+swap和`on-failure:3`；采样内存约381 MiB和297 MiB，PID均约65。`/mnt/data`可用`456,295,755,776`字节，继续高于250 GiB预警线。控制器状态完整包含`basic_uat_verified`、`next_required=complete`且`status=passed`，OPS-001T正式完成。

- 2026-12-10通过唯一SSH别名完成只读复核。主机身份匹配，控制器完整包含`basic_uat_verified`且`next_required=complete`；50 GiB loop、模型和配置验证通过，真实AI、企微和短信仍关闭。本次未修改服务器。
- 公开DNS名称在服务器上解析到公网地址并通过8077访问同一SmartScan入口；8077监听全部IPv4/IPv6接口，18082仍只监听回环。因此现有HTTP不是“仅内网/VPN”，但公网可达不等于正式生产安全验收。
- PostgreSQL、API、主Web和loopback-proxy健康；两个CPU Worker于2026-12-03在2 GiB内存上限下被OOM终止，`restart=no`且未自动恢复。历史UAT证据保留，但当前不具备新增处理或AI负载条件。
- `/mnt/data`总量`3,778,757,402,624`字节，既定15%门槛约`566,813,610,394`字节；05:47 UTC复核只剩`111,038,271,488`字节（97%已用），且相邻两次只读采样间继续减少约1.85 GB。inode仅使用2%，问题是数据块持续增长。Docker根位于该共享盘，任何定位和恢复操作必须由共同使用人确认精确对象；禁止AI自行执行prune或删除共享镜像、容器、卷和构建缓存。
- 用户决定先恢复运行态，再在现有HTTP H5上跑通公司真实AI；HTTPS延后到Android/iOS真机测试、企微真实登录和正式生产之前。HTTP阶段只使用测试账号和获授权的非敏感数据，不修改Secure OAuth Cookie或移动端HTTPS强制规则。
- PR #142首次镜像验证使用最新漏洞库发现固定Web基础层的`busybox`、`busybox-binsh`和`ssl_client 1.37.0-r31`存在同一可修复High；修复版本为`1.37.0-r32`。门禁未被忽略或降级，运行镜像改为精确安装并独立核验三个`r32`包；该PR不发布、不接受也不部署新Web候选，服务器保持未修改。
- 同一PR的全新Python环境解析到FastAPI/Pydantic/Starlette新组合后，OpenAPI精确快照发生漂移，而已有本机验证环境仍通过。这不是业务接口变更；为避免CI、镜像与开发机随发布时间生成不同契约，仓库把已验证的`FastAPI 0.146.0`、`Pydantic 2.14.1`、`pydantic-settings 2.16.0`、`Starlette 1.9.0`和`HTTPX 0.28.1`精确固定。未来升级必须单独审查OpenAPI差异并更新客户端兼容证据。
- PR #142代码头`d959995`的两套API、Web、Android、iOS和容器作业，以及五个应用镜像、可审计PostgreSQL镜像和真实OCR模型供应链检查全部通过；仅main发布作业按PR边界条件跳过。GOV-006完成自审，本PR未发布镜像、未替换UAT候选且未修改服务器。

- 共同使用人于2026-12-02确认当前活动发布的登录、创建项目、图片上传、CPU处理、智能扫描、连续扫书、预览、JPG导出和PDF导出均正常；PDF含可复制的非空OCR文本。困难倾斜图片保守标记`document_edges_not_found`且原图未丢失；试卷净化尚未产品化，不作为基础UAT阻塞项。JPG/PDF完整下载正常。
- 当前`shared_entry_verified`已经包含活动发布下的固定Range证据，本工作包复用其摘要，不再次请求或读取下载正文。HTTP入口仍不验收实时相机、企业微信或正式移动端网络安全。
- 现有控制器要求人工证据绑定活动发布、OCR冒烟和共享入口三份`root:root 0600`文件摘要，但部署用户无法读取且控制器没有非敏感导出。这是完成门禁的集成缺口；不得猜测摘要、放宽root文件权限或要求AI读取管理员密码。
- OPS-001S让既有`verify-uat`在人工证据缺失时生成部署用户`0600`的固定非敏感绑定；生成器以规范JSON产生发布绑定的隐私保护人工确认摘要。首页200仍不能完成基础UAT，证据漂移或任意占位摘要均失败关闭。本工作包不修改数据库、容器、网络、Nginx、镜像、发布映射或sudoers。
- OPS-001S本地验证：控制器与证据生成专项`85 passed, 8 skipped`；全量Python最终`724 passed, 45 skipped`且覆盖率`87.74%`；Ruff检查和198个Python文件格式检查通过，H5 Node单元`53 passed`、Chromium E2E`10 passed`。独立空SQLite完整升级至`20261022_0024`后迁移漂移为零。Windows本机没有Docker CLI，Compose真实解析和Linux权限门禁由PR CI执行，不冒充本地通过。
- OPS-001S合并并完成两项控制器人工升级后，目标服务器一次`verify-uat`生成非敏感绑定，返回release ID `smartscan-uat-2026-12-02-web-openssl-fix`、绑定SHA-256 `dd9d8801…32e5`和`next_required=basic_uat_evidence`；既有Range证据被复用，没有重新读取下载正文。
- 首次Windows本地人工证据生成在上传前发现返回摘要与实际文件摘要不一致：低级`os.open`仍经过文本模式换行转换，把规范LF改为CRLF。该文件没有上传，服务器没有执行第二次`verify-uat`，也没有记录`basic_uat_verified`。OPS-001S2改用二进制独占创建，并以实际落盘字节复核SHA-256；回归测试同时锁定无CRLF和返回摘要等于实际文件摘要。
- PR #140的19项检查最终为16项成功、3项条件跳过、0失败并合并为`4776652`。修复后的人工证据为2,013字节、LF规范字节，SHA-256 `76b16992…8dd6`与本机及服务器逐字一致；固定`.part`经摘要复核后原子改名为部署用户`0600`文件，没有覆盖已有对象。
- 目标服务器唯一一次最终`verify-uat`返回`step=basic_uat_verified,status=passed,already_complete=false`。随后唯一一次`status`确认completed完整包含`basic_uat_verified`、`next_required=complete`、`secrets_included=false`；root回执是`root:root 0600`普通单硬链接文件，AI未读取其正文、管理员密码、用户文件或Secret。OPS-001正式完成。

- PR #136原本仅记录R4脱敏部署证据，但最新Web供应链重建以新漏洞库发现`libcrypto3/libssl3 3.5.9-r1`共2个可修复High，修复版本为`3.5.9-r2`，因此按硬门禁失败关闭。R4上传与只读组功能修复仍已真实部署；新安全证据不被忽略，也不把已部署digest自动替换成后续构建。
- OPS-001R5首次按扫描器最低修复线精确请求`3.5.9-r2`时，Alpine 3.24仓库已只提供`3.5.10-r0`，构建按精确版本门禁失败关闭。修复不改用无界升级，而把`libcrypto3`和`libssl3`固定到实际可解析且更高的`3.5.10-r0`，与既有`libxml2 2.13.9-r5`一起由容器内独立版本检查保护。后续仍须重新生成SBOM、SLSA、零Critical/零可修复High证据及固定digest、归档和六镜像清单。
- PR #136校正精确版本后19项检查全部通过并合并为`6f3fa6558f938f0da3a791d7bbc66937565ed60d`；main的18项构建、扫描和发布检查全部通过。新Web源固定digest为`sha256:c87580d99441003b8131c6a2bf9dfb0ff2fa5206d2794d4ae0b1f1668a13a882`，来源提交、SBOM和SLSA由同一供应链绑定。新候选清单`uat-2026-12-02-web-openssl-fix.json`以R4已激活清单为唯一基线，只改变Web，LF SHA-256为`10273aa8ba5917ef57f15507ce1b64a4b966cfa82f2bef762f3236ac939e87e3`；归档及运行时内容链等待本候选PR Linux CI生成。
- PR #137首轮Docker 29离线状态机以`release_lineage_manifest_digest_mismatch`失败关闭。候选归档生成、离线复核、两类漏洞扫描和真实OCR均已先行通过；失败来自CI夹具只铺设一层历史清单，无法表达合法的“R5→R4→R3→安全Web→Worker→初始”摘要链，控制器按设计拒绝而没有放宽内容门禁。
- 离线工具现从仓库审核清单集合按每层`base_release_id`与`base_release_manifest_sha256`解析完整祖先链；CI逐层复制固定原始清单字节，拒绝重复release ID、循环、深度超限和摘要漂移。控制器、服务器协议、归档内容、发布清单和已激活现场均不改变。首轮Android失败发生在Gradle外部制品抓取层，待本修复推送后由同一CI重新确认。
- PR #137修复后23项检查全部通过，Android外部制品抓取也在新一轮正常完成。新Web `linux/amd64` manifest为`sha256:8dfb5e54…26ce`，Config/运行时image ID为`sha256:89d54cb9…a30c`，14个压缩Layer和14个RootFS diff ID逐项绑定；归档`smartscan-web-c87580d99441-linux-amd64.docker.tar`为`31,846,400`字节、SHA-256 `ec390c5387f6d359af614c9f40fe3ee3588b33f4936741ec95782e3bb7f4a8b0`，六归档合计`995,880,960`字节。严格Critical、可修复High/Critical、Docker 29/containerd、传统隔离daemon、真实OCR、X-Accel/Range、回环入口、AI关闭及无Registry均通过；清单LF SHA-256继续为`10273aa8…e3`。这些证据只使候选具备提交用户接受的条件。
- 共同使用人于2026-12-02明确接受R5固定Web、归档和六镜像清单。PR #137合并为`9b567a897423f41258a1ac51bb7d4855d113300f`后，main按需运行`46801032605`重新生成同一归档并通过全部离线门禁；本机下载、内容链复核和仓库外publish网络确认均通过，固定工具只上传Web变化制品及候选入口。
- 控制器一次幂等`accept-release`登记`smartscan-uat-2026-12-02-web-openssl-fix`；一次`resume-basic-uat`只替换主Web和loopback-proxy，停在`verify-uat`。一次`verify-uat`恢复`shared_entry_verified`，最终`next_required=basic_uat_verified`。现场Web与代理均使用`smartscan-uat-web:sha256-c87580d99441`且健康，PostgreSQL、API、双Worker保持原容器，18082与8077均返回200；没有重复迁移、修改Nginx、网络或其他五镜像，也没有写入人工UAT结果。

- 人工UAT再次上传后，浏览器上传页正常关闭。服务器脱敏日志证明三组请求均完成`项目201 → 上传会话201 → 分片200 → 完成202`，固定业务目录中存在API/Worker创建的页面文件；因此不得把项目页403描述为上传失败、空项目或文件丢失。
- 主Web对页面内容的内部发送稳定返回403，错误为`openat(...): Permission denied`。现场权限为数据根`10001:10001 0750`、文件`10001:10001 0644`，而Nginx worker为`101:101`且无补充组；根因是目录遍历权限，不涉及API鉴权、数据库、Worker处理、共享8077或回环代理。
- OPS-001R4只在Web镜像建立固定GID 10001的`smartscan-data`组，并使主Web worker固定为`101:10001`。业务数据仍只读挂载；loopback-proxy继续显式`101:101`、无数据挂载和Secret，不获得该读取能力。CI以真实`0750/10001:10001`目录完成X-Accel完整读取、Range、内部直访阻断及进程身份验证。
- OPS-001R4本地门禁：Ruff检查与195个Python文件格式检查通过；全量Python`717 passed, 45 skipped`且覆盖率`87.74%`；H5 Node单元`53 passed`、Chromium E2E`10 passed`；独立临时SQLite完成全链升级至`20261022_0024`且迁移漂移为零。Windows本机没有Docker运行时，真实镜像组、Nginx进程身份和`0750`X-Accel读取等待PR Linux CI验证，不冒充本地通过。
- PR #134全部适用检查通过并合并为`d7d3e3444a0ff981b38e7570b540584a3cc3d99d`；主线Web供应链已发布源固定digest`sha256:556a320a…7e75`并绑定同一来源提交。新清单`uat-2026-12-01-web-file-read-fix.json`以LF摘要`4c9da640…a390`的当前活动HTTP上传修复清单为基线，只改变Web；离线归档、平台内容链、双Docker和漏洞证据正在候选PR生成，尚未得到用户接受或部署。
- OPS-001R4候选PR #135首轮离线作业在Docker 29导入前由`release_lineage_manifest_digest_mismatch`失败关闭。候选归档生成、离线复核和两类漏洞扫描均已通过；失败来自CI现场夹具只铺设“初始→Worker→当前基线→候选”，遗漏当前基线所引用的上一Web清单层。修复按`ROOT_RELEASE_MANIFEST`补齐固定摘要绑定的中间清单，不改控制器、服务器协议或内容门禁，并以专项`93 passed, 8 skipped`回归保护连续发布谱系。
- 第二轮离线作业在夹具导入时发现对中间历史清单执行了超出工具直接解析窗口的冗余`load_release()`；该调用在进入Docker前以`base_release_id_invalid`失败关闭。夹具改为只复制仓库固定原始清单字节，由控制器在完整谱系状态机中逐层核对摘要；未绕过或重复实现控制器校验。
- PR #135最终运行`46618798375`全部通过：候选归档生成与离线复核、严格Critical、可修复High/Critical、Docker 29/containerd、独立无网络传统daemon、真实OCR、回环入口、连续增量发布状态机及`pull_policy: never`均通过。新Web平台manifest为`sha256:7757dfe2…d42e`，Config/image ID为`sha256:5b675f3d…98f9`，14个Layer与14个diff ID逐项绑定；归档为`29,255,680`字节、SHA-256 `361f6052…3c34`，六归档总计`993,290,240`字节。候选清单LF SHA-256为`3e6e9d81…4600`，仍未被用户接受、下载或部署。
- 共同使用人于2026-12-02明确接受OPS-001R4固定Web、归档和六镜像清单。按需运行`46781470203`从main合并提交`66e9a30b`重新生成相同制品并全部通过；本机工具完成断点下载、内容链复核和固定上传，服务器端Web归档为`29,255,680`字节、SHA-256 `361f6052…3c34`，清单与候选入口均为`3e6e9d81…4600`，全部`0600`单硬链接且无`.part`残留。
- 统一控制器一次`accept-release`返回`incremental_release_accepted`；一次`resume-basic-uat`完成新Web离线导入、内容身份验证与原子激活，并停在`verify-uat`。一次`verify-uat`重新记录`shared_entry_verified`，最终completed完整恢复至共享入口门禁，next为`basic_uat_verified`。没有重复迁移、修改Nginx、启动AI、替换其他五镜像或删除旧发布证据。

- PR #131全部适用CI通过并合并为`6e5e3ba8f67426cba30e6fb80269583b3027858c`；服务器随后只升级两个控制器文件，状态仍完整保留至`shared_entry_verified`。首次且唯一一次新候选`accept-release`以`archive_missing`失败关闭，没有导入镜像、切换活动映射、重启服务或改动Nginx。
- 只读诊断证明所有制品均未丢失：当前活动Web归档位于其固定发布目录，五个初始归档继续位于上传根目录，当前Worker归档位于更早的`2026-11-26-worker-fix`固定目录且大小/摘要正确。原控制器仅能解析“当前服务变化目录”或“上传根目录”，无法表达连续增量发布中未变化服务的历史来源。
- OPS-001R3按固定`base_release_id`与`base_release_manifest_sha256`有限追溯发布谱系；每层清单仍要求部署用户0600单硬链接、目录0700且release ID受限，初始`1.0`清单只允许既有根目录兼容路径。路径穿越、循环、深度超限、摘要漂移、服务集合或镜像对象漂移均失败关闭；不复制、移动或放宽归档门禁。
- OPS-001R3本地验证：控制器专项最终`73 passed, 8 skipped`；全量Python`715 passed, 45 skipped`且覆盖率`87.74%`；H5 `53 passed`、Chromium E2E `10 passed`；Ruff检查和201个Python文件格式检查通过。独立空SQLite完成全链升级至`20261022_0024`后迁移漂移为零。本机没有Docker CLI，Compose和双Docker运行时门禁由PR Linux CI执行，不冒充本地通过。
- PR #132早期Linux CI依次暴露并保留三项覆盖改进证据：候选目录未模拟服务器`0700`权限、夹具未布置真实连续谱系、导入阶段仍使用根目录归档而不是已解析谱系归档。修复后根目录保持已激活Web基线，历史目录完整表达“初始平铺→Worker增量→Web增量→当前候选”；`docker load`与静态/runtime身份验证统一使用同一个按摘要解析的归档。提交`91d05105`的20项GitHub检查全部通过，包含Docker 29/containerd、独立无网络传统daemon、完整迁移前后状态机、供应链、Web、Android和iOS门禁。
- PR #132已压缩合并为`1c934d87bb5a16275de36af0c81b665b2c64611e`。共同使用人只升级由该合并提交Git对象导出的包装器与Python控制器；安装摘要与仓库固定值一致，首条`status`完整保留原有状态。
- 升级后固定候选`smartscan-uat-2026-12-01-http-upload-fix`一次`accept-release`通过；唯一一次`resume-basic-uat`完成谱系归档解析、Web受控激活并停在入口复验。一次`verify-uat`重新通过共享入口，最终状态完整包含`core_verified/ocr_smoke_verified/nginx_activated/shared_entry_verified`，下一项为`basic_uat_verified`。没有重复迁移、修改Nginx、启动AI或写入人工UAT结果。

- 用户已接受Web源digest`ef4c01…cff89`、大小`29,255,680`字节且SHA-256为`034939…9448`的离线归档，以及LF SHA-256为`4c9da6…a390`的六镜像候选清单。按需Actions运行`46563038379`全部通过，仓库工具完成本机内容链复核并通过固定`.part`/摘要/原子改名协议上传Web归档、映射、清单及既有publish网络确认；该阶段服务器尚未导入或激活新Web，后续激活结果见本节OPS-001R3现场结论。
- 部署前只读检查确认现场仍为`core_verified/ocr_smoke_verified/nginx_activated/shared_entry_verified`，PostgreSQL、API、双Worker、主Web和loopback-proxy健康，18082与共享8077均返回200，四张SmartScan网络端点符合既定拓扑。现有控制器组合约束导致该成熟断点无法接受普通Web发布：`accept-release`只接受未验证核心或安全停机，`stop-core`又正确拒绝已激活共享Nginx。OPS-001R2在不放宽内容门禁的前提下增加`live_verified`断点，成功热更新后保留核心和Nginx状态，仅使旧Web绑定的共享入口/基础UAT证据失效并要求`verify-uat`重验。
- OPS-001R2本地门禁：专项控制器/离线/validators共97项通过；全量Python为711通过、45项环境相关跳过，覆盖率87.74%；H5 53项单元和10项Chromium E2E通过；独立临时数据库从空库升级至`20261022_0024`后迁移漂移检查通过。本机未安装Docker CLI，Compose与真实Docker闭环不冒充本地通过，等待GitHub Linux CI执行。
- OPS-001Q已通过固定状态机完成`nginx_activated`和`shared_entry_verified`：`/smartscan`为308、H5/静态资源/API/Range均通过，既有8077路由未被覆盖，18082继续只监听回环，核心服务保持健康。该自动入口证据没有写入`basic_uat_verified`。
- 首次人工基础UAT中，用户成功登录并新建项目；选择图片上传时界面返回`globalThis.crypto.randomUUID is not a function`。调用顺序证明项目已创建，但幂等键尚未生成、上传会话和页面均未创建，所以项目为空；这不是文件丢失或Worker处理失败，也不能记录为上传通过。
- OPS-001R保留原生Web Crypto优先路径；HTTP IP环境缺少`randomUUID`时只使用`getRandomValues`生成带正确版本/变体位的UUIDv4，缺少`subtle.digest`时使用本地SHA-256。随机数和文件摘要现在先于项目创建完成，任一本地前置条件失败都不会再留下空项目。标准`abc`和百万字节向量、原生优先、完整项目→上传→分片→完成链路均已加入测试；不存在`Math.random`或跳过文件/分片摘要的降级。
- PR #129全部适用门禁通过并合并为`e0e7db432009030568b78a6cefc5176dd49f2f7c`；首次iOS作业只在固定XcodeGen下载遇到外部HTTP 618，失败作业重跑后Simulator编译与单元测试通过。main的CI、可审计PostgreSQL和五镜像供应链随后全部通过。新Web源digest为`sha256:ef4c01c0f97e11f65ec6ea6576c15ee02799e6d65b9f769e032165e53b0cff89`，来源提交、SBOM、SLSA、全Critical与可修复High/Critical门禁均已绑定；它仍只是待验证候选，不自动替换现场发布。
- 新候选清单`uat-2026-12-01-http-upload-fix.json`只替换Web，继续复用现有PostgreSQL、API、Worker、AI Gateway和Ops固定digest与归档；清单LF字节SHA-256为`4c9da64028a0ab2a006e980739db08ec6b9160710f22761f2ea8251f8945a390`。离线归档大小、摘要和双Docker闭环仍由本分支CI生成，用户明确接受前不得下载到服务器、导入或激活。
- PR #130首轮离线门禁失败关闭：Windows checkout把未声明属性的新旧发布JSON转为CRLF，固定基线摘要因此拒绝；Linux归档作业则证明连续Web增量缺少当前活动Web归档的固定基线证据。修复将全部`deploy/releases/*.json`强制为LF，并逐字固定已接受活动Web归档的`29,255,680`字节和SHA-256 `5fd398…6a36`；没有改写清单摘要、放宽归档校验或切换来源。
- PR #130第二轮已通过Windows/Ubuntu清单与控制器测试并成功生成候选和基线归档；Docker闭环在CI辅助脚本仍硬编码前一代Worker/Web目录处失败关闭。辅助脚本现改为只从审核清单链解析候选与直接基线release ID，不再绑定某次发布目录；这只修复CI装配，不改变归档、控制器或服务器发布协议。
- PR #130第三轮全部适用门禁通过。新Web的`linux/amd64` manifest为`sha256:be06a2d4…9743`，Config/运行时image ID为`sha256:bbc9e0ea…a3db`，包含13个压缩Layer和13个RootFS diff ID；离线归档`smartscan-web-ef4c01c0f97e-linux-amd64.docker.tar`为`29,255,680`字节、SHA-256 `0349391f…9448`，六归档总计`993,290,240`字节。Docker 29/containerd和传统隔离daemon均完成混合发布、真实OCR、18082、非回环拒绝、AI关闭及无Registry闭环；两类归档漏洞扫描均通过。
- 该修复会改变Web镜像，必须按已冻结的普通增量发布协议形成新固定digest、离线归档和只替换Web的六镜像清单；现有服务器、数据库、网络、Nginx和活动发布在用户接受新候选前保持不变。
- 本地验证：H5 Node单元测试`53 passed`，Playwright Chromium子路径与工作区E2E `10 passed`，UAT治理/变更方案专项`8 passed`，Ruff检查与195个Python文件格式检查通过；独立空SQLite完整升级至`20261022_0024`后迁移漂移为零。全量Python首次为`705 passed, 45 skipped`，唯一失败是Windows临时目录上既有Nginx回滚测试的原子替换偶发`PermissionError`，该用例独立重跑通过；PR #129的Linux、多平台与供应链门禁最终全部通过。
- OPS-001Q开发开始时，目标服务器已完成固定合成PNG的真实OCR冒烟并推进到`ocr_smoke_verified`，随后`stage-nginx`成功且固定snippet暂存件通过权限和摘要检查；当时活动8077配置尚未修改。该历史断点已由本节首条记录的后续激活结果取代。
- 既有控制器依赖人工预装`nginx-activation.json`和`nginx-8077-server.updated.conf`，现场缺少两文件，因此OPS-001Q改为由控制器读取且只读取固定`/etc/nginx/sites-available/fastapi_8077.conf`，拒绝已有SmartScan路径或多个8077 server块，并确定性插入唯一固定include。原始、更新后、模板、目标权限和既有入口基线摘要写入root:root 0600激活计划，正文不出现在脱敏输出。
- 激活只写固定server配置与固定snippet，先保存root:root 0600精确备份，再执行`nginx -t`和reload。激活命令失败会恢复备份；激活后的共享入口、API、静态资源、Range、指标拒绝、既有入口或核心健康任一失败，也会使用同一固定备份回滚、再次test/reload并撤销运行时状态，绝不restart或触碰其他location。
- 状态机支持三类安全续接：重复执行已完成步骤只复核；失败回滚留下的正确备份可复用；配置/reload已落盘但状态写入前进程中断时，在固定摘要全部匹配后重新test/reload并续记。链接、硬链接、异常权限、摘要漂移、路径注入、18082/核心异常均失败关闭。
- 本地验证：控制器与治理专项`72 passed, 8 skipped`，全量Python`706 passed, 45 skipped`且覆盖率`87.74%`，Ruff检查与195个Python文件格式检查通过；独立空SQLite完整升级至`20261022_0024`后迁移漂移为零，H5 Node单元测试`48 passed`，发布校验与OpenAPI兼容检查通过。本机未安装Docker CLI和Playwright可执行文件，Compose、浏览器E2E、真实root权限与Nginx状态机由PR Linux CI补齐，不把本机缺少运行时误记为通过。
- PR #128首轮CI发现POSIX硬链接错误码断言和非可执行Python CI脚本shebang两项平台兼容问题；修复没有放宽门禁。最终主CI、Android、iOS、Web、容器、五镜像供应链、可审计PostgreSQL及UAT六镜像双运行时离线门禁全部通过；新增Linux作业以真实root所有权和权限完成`nginx_staged → nginx_activated`资产生成与状态验证。

- OPS-001P2开始时，现场替代安全Web发布已完成恢复并通过`core_started/core_verified`；当时尚无目标服务器真实OCR推理证据且共享Nginx未stage/activate。该历史不删除、不改写；后续真实冒烟与`nginx_staged`通过事实由OPS-001P2/OPS-001Q单独记录。
- OPS-001P2复用现有`verify-core`授权。在已有`core_verified`时，命令不重建或重启核心，只以活动Worker不可变Tag运行固定名称一次性容器：`network none`、只读根、零capability、无env-file/Secret、模型只读挂载和有界资源。固定合成PNG SHA-256为`d52709…38f6`，调用生产`PaddleOcrEngine`与`PP-OCRv6-small-v1`，规范化结果必须包含`SMARTSCAN`和`2026`。
- 新状态顺序为`core_verified → ocr_smoke_verified → nginx_staged`；OCR失败不推进状态，也不抹除既有`core_verified`。`stop-core`会使运行时相关的OCR门禁一并失效，恢复后必须重新冒烟。
- `verify-uat`语义已纠正：8077首页、API前缀、静态资源和Range检查只记录`shared_entry_verified`。`basic_uat_verified`还必须取得部署用户0600人工证据，绑定当前发布、共享入口证据与OCR冒烟证据摘要，并逐项确认登录、项目、上传、CPU处理、OCR非空、预览、JPG/PDF和Range。控制器不读取管理员密码，HTTP明确不覆盖实时相机、企微和正式移动安全。
- 本地验证：Ruff与格式检查通过；全量Python `689 passed, 44 skipped`、覆盖率`87.74%`；控制器专项`51 passed, 7 skipped`；H5 Node测试`48 passed`；空库完整升级与迁移漂移检查通过。Windows未安装Playwright可执行文件且无Docker CLI，浏览器E2E、传统daemon及Docker 29/containerd真实模型路径由PR CI执行，不把本地缺少运行时误记为测试通过。

- 用户决定采用“专用publish网络 + 最小非root loopback-proxy”。主Web继续只连接internal edge且不发布端口；代理复用Web镜像，不挂载业务数据、不读取Secret，只连接edge和publish并发布`127.0.0.1:18082`。publish网络理论上具有出站路径，这是基础UAT明确接受的有限风险，不能描述为绝对无出站。
- 旧Web在128核宿主机使用`worker_processes auto`，产生128个Worker进程并达到PID/内存硬上限；Docker 29的仅internal网络未形成HostConfig所声明的回环监听。根因属于Web运行资源与入口拓扑兼容，不是API、Worker、数据库或OCR故障。
- 用户曾接受OPS-001P首个Web digest、归档和六镜像清单，但部署前最新按需流水线发现`libxml2 2.13.9-r1`的7个可修复High；接受已于2026-11-30正式撤回。该候选、归档摘要和清单摘要只保留为历史接受/撤回证据，通用离线工具和Actions均拒绝继续交付，不把新漏洞证据伪装成任务遗漏。
- PR #123在固定Docker Official Images的Alpine 3.24基础后，最新扫描又证明基础层`libxml2 2.13.9-r3`仍有要求`r4/r5`的可修复High；最终镜像精确升级并验证`2.13.9-r5`。主线发布的替代Web源digest为`sha256:b231fa0446dc74353c1ff4b91c7794b2714474c01a2e72c8456f82c744838dcc`，来源提交`1d1114f6a5e0f92535cf806405d572fac30b0b91`，SBOM和SLSA来源证明已生成。新六镜像候选清单`uat-2026-11-30-web-security-fix.json`只替换Web，LF字节SHA-256为`08fa4b151c8a73c8a97322f02fc87321daddb155dff3e1ce52b4c078202d3591`；离线归档与双运行时闭环已完成，仅等待用户重新接受。
- PR #124离线运行`46343172948`生成`smartscan-web-b231fa0446dc-linux-amd64.docker.tar`：`29,255,680`字节，SHA-256 `5fd39852173415fe2e623b093fe3a0a30072cb53ea24234751ddf9a07a136a36`。`linux/amd64`manifest为`sha256:e830cb7ad14885cfb532c70f25cf758bd3e3ee84cbf34655ef9cf24948769622`，Config为`sha256:a74d41a7134e53a002e7bbac2a5eaf15dbad21a3aa28ad364402e9b5789f9bfe`，含13个Layer及13个RootFS diff ID；六归档合计`993,290,240`字节。Docker 29/containerd和传统隔离daemon都从`core_started`未验证断点完成`stop-core → 候选接受 → 离线恢复 → core_verified`，PostgreSQL/0024不重置，真实OCR、回环18082、非回环拒绝、AI关闭、无Registry访问和Nginx前停止均通过。
- 用户于2026-11-30正式接受上述替代Web、归档、六镜像清单和loopback-proxy理论出站风险。随后无sudo现场审计确认服务器仍安装OPS-001N时代Compose，不能把“相对OPS-001P未变化”误记为“已安装”；最终升级必须同时包含包装器、Python控制器和含代理/publish网络的Compose。validators已相同，sudoers普通用户不可读且本轮不以sudo绕过。
- 首次自动下载按设计失败关闭：工作流上传通用`changed-image` Artifact，而下载器仍查找服务专用名称；没有下载、上传或部署错误制品。当前分支改为先用发布映射Artifact逐个匹配已接受清单摘要，再下载变化归档，并把固定`publish-network.json`纳入字段、CIDR、风险确认、`.part`续传、摘要和原子上传门禁。
- 旧控制器`stop-core`虽停止服务，但会保留`core_started`完成标记且不形成可验证恢复断点，因此失败关闭后没有在服务器执行。OPS-001P1要求先验证核心全部停止和PostgreSQL健康，再记录活动发布/映射/身份摘要与`20261022_0024`；重复调用幂等，部分停止不得推进状态。新Web从该断点恢复并完整健康后才提交活动证据和清除断点。
- OPS-001P将Nginx固定为单Worker，增加同镜像非root代理、第四张仓库外固定CIDR网络、Docker 29真实回环/非回环门禁，以及只替换Web的增量发布。`stop-core`已审计为保留PostgreSQL、迁移、活动发布、离线归档和回滚证据，只停止API、两个Worker、Web和代理；等待修复期间建议停止核心，但本工作包不执行。
- OPS-001P完成后冻结UAT网络拓扑和`smartscan-uatctl`普通发布接口。候选清单改由固定部署用户0600上传入口交付；普通发布只更新已接受清单、固定digest和离线归档，不升级控制器、不新增执行器。只有协议或安全缺陷才允许再次人工升级控制器。
- 本地最终验证通过：Ruff检查、194个Python文件格式检查、全量Python `677 passed, 44 skipped`（覆盖率87.74%）、H5 `48 passed`与JavaScript语法检查；独立空SQLite完成全迁移链后漂移检查返回`No new upgrade operations detected`。本机没有Docker CLI，Compose解析、真实root/sudo和Docker 29/containerd exact mixed release由GitHub Linux CI完成，不把本机缺少Docker记为门禁通过。
- PR #121已合并为`58c9b9976c7eb14d32de1ef3efba4e0727a95c35`。容器供应链运行`45938076811`发布新Web固定digest `sha256:0dbcea47325a8c87362a3a180004e7d4ff384efddf6de08d710d7e14c6226db0`；SBOM、SLSA来源证明、严格全Critical=0及可修复High/Critical=0均通过。该digest不会被后续文档构建自动替换。
- 新Web的`linux/amd64`manifest为`sha256:736a773974a866d13d33dd8d1336d5f657641ac013d3d5034361da2c3bf4120e`，Config为`sha256:5ac426b2ca563678de923900d4e8a623466f11966afbb42f2f9802a5ac2a831e`，包含13个压缩Layer和13个RootFS diff ID。独立离线归档`smartscan-web-0dbcea47325a-linux-amd64.docker.tar`为`27,863,040`字节、SHA-256 `d8a81f1b6bdb34a461417997fe58b9b55109f4ae691f421f218768a52e32dda3`。
- 只替换Web的候选清单`uat-2026-11-27-web-loopback.json`按LF字节计算SHA-256为`d8b364800e899c884a6eabe2a540cc7e251b31a53b9fe9acf8219dad5fa5c797`；其余PostgreSQL、API、Worker、AI Gateway和Ops的源digest、本地不可变Tag及归档摘要逐项保持不变。六归档总大小为`991,897,600`字节。
- PR #122最终技术头`b499b629786214c9b1cca461a141ebb9e55b4e1d`的CI运行`45941385967`、离线发布运行`45941385982`、容器供应链运行`45941386034`和PostgreSQL审计运行`45941386020`全部成功。Docker 29/containerd与传统隔离daemon都完成旧核心断点、候选接受、单Web离线导入、publish网络、loopback-proxy、`127.0.0.1:18082`、非回环不可达、主Web无默认路由、代理无Secret/数据挂载、双Worker新鲜心跳、真实OCR、AI关闭及无Registry访问，并停在`stage-nginx`人工门禁。
- CPU Worker没有Docker `HEALTHCHECK`；其就绪契约已纠正为容器处于running且数据库存在两条120秒内的新鲜心跳。API、主Web和loopback-proxy继续要求Docker Health为healthy，没有放宽应用健康门禁。OPS-001P仓库阶段未连接或修改`smartscan-server`，未自动接受候选，也没有停止当前旧核心。

- OPS-001N控制器、Compose与候选清单已由共同使用人人工安装，候选清单真实状态为`root:root 0644`且SHA-256正确。用户授权的首次且唯一一次增量`accept-release`返回`fixed_json_mode_invalid:uat-2026-11-26-worker-fix.json`；状态机未前进，新Worker未导入、活动发布未切换、核心服务未启动，PostgreSQL继续健康。
- 根因是包装器固定要求候选清单`0644`，而Python `_load_json()`把所有JSON无条件当作内部`0600`文件。OPS-001O将权限改为有限命名策略：公开root资产`0644`、候选清单专用root`0644`、内部root状态`0600`和部署用户上传证据`0600`；调用方不能传入任意模式或所有者。
- 新权限表覆盖包装器、控制器、validators、Compose、Nginx模板、候选/活动/历史发布、镜像身份、状态、部署证据、env、管理员密码、模型和数据目录。候选清单只接受精确`0644`，内部敏感JSON仍严格拒绝`0644`。PR #120真实Linux作业已用root文件和实际sudo环境验证正确/错误权限、所有者、链接、类型及摘要；Docker 29/containerd与传统daemon均完成增量接受、Worker导入、身份、原子激活、核心健康、18082、AI关闭和Nginx前停止。
- 本地专项为`56 passed, 6 skipped`，跳过项仅为Windows不具备的POSIX真实权限语义；全量Python为`667 passed, 43 skipped`、覆盖率`87.74%`，Ruff检查与200个Python文件格式检查通过。默认迁移漂移首次命中未升级的本机旧SQLite而失败；改用独立空SQLite完成全链升级后返回`No new upgrade operations detected`并已删除临时库。本机没有Docker CLI；PR #120首个代码头已由Ubuntu Runner补齐真实root/sudo、Compose及双Docker运行时证据，四组流水线全部通过。

- OPS-001M控制器与Compose人工升级后，用户单独授权的`run-migrations`已成功完成：空SmartScan UAT数据库完整达到`20261022_0024`，`alembic_version`、`public.ai_media_grants`和PostgreSQL健康均通过，没有生产数据或唯一副本数据。现场状态已记录`migrations_completed`，下一门禁为`core_started`；本工作包不重跑迁移。
- 主线`13022cfa`产生的首个运行库修复Worker `sha256:4e1e7532…`被PR #115新增的严格全Critical门禁检出Debian `libxml2`的`CVE-2026-6653`，因此该digest及原候选清单SHA-256只保留为拒绝证据，不得提交用户接受或进入UAT。
- PR #116把Worker收敛为最小GLVND运行库并清除Mesa/LLVM/`libxml2`，主线`ed832ccd`发布的零Critical候选随后在exact mixed release中暴露`libgomp.so.1`缺失，两个CPU Worker均失败退出，因此同样没有提交用户接受。该失败证明供应链导入检查必须覆盖OpenMP动态库和真实服务启动。
- PR #117显式安装`libgomp1`，并在无网络、只读根、有界`/tmp`、零capability和`no-new-privileges`约束下加载libGL、GLib与libgomp后再导入`cv2`和`paddleocr`。中文squash合并主线`cb6599bf75da44f5f9b1a0e4e48f866b8db501b1`，容器供应链运行`45750089308`通过并发布Worker源digest`sha256:9957b27924b0eb7ba6819c917a7b32ee2869a8b0bd560f2199f03e3232f3a742`，SBOM、SLSA及两类漏洞门禁齐备。
- 新Worker的`linux/amd64`manifest为`sha256:4ff5d0ffbfc3b4b0728b673043a511035ea682bd70e149ad023470620305b1d3`，Config为`sha256:59616bcf09ea5d7b7538c521471ad393847a320781e1d18892bf92bf0ba8130f`，Config.User为`smartscan`，完整内容链包含十二个压缩Layer及十二个RootFS diff ID。候选清单LF原始字节SHA-256为`8debb3d83867d05e6eb6d885a9153a5b5dd20a244411e3ec2fbe6f77038f6003`；新Worker独立归档大小为`573480960`字节、SHA-256为`33bc7ed9ba28811f8abe12ff4edad7f4634834df8a452a8b56bd9325c0d8b2e7`。
- PR #115代码头`9758e47`的首轮Docker 29/containerd exact mixed release已证明两个新CPU Worker保持运行，`libgomp`缺失不再出现；但固定旧API镜像以四个Uvicorn进程启动空UAT时，子进程启动失败，状态机按预期未写入`core_started`。固定API lifespan仍包含“查询后创建唯一超级管理员”的启动副作用，尚无多进程原子契约；基础UAT因此先固定单API进程，镜像digest保持不变，两个CPU Worker数量不变。失败诊断扩展为固定服务、最多300行、Secret脱敏且不保存原始日志，下一轮exact mixed release必须复核该配置。
- 技术验证头`903a7d9e20651a17becac4f632a24982b9b0306f`的工作流运行`45759198125`、作业`139704933686`已同时通过Docker 29/containerd与传统隔离daemon。两条路径都完成六镜像exact mixed release、`20261022_0024`幂等迁移验证、单API、两个CPU Worker、内部Web、真实OCR非空结果、AI关闭和无Registry访问；固定端口绑定仍为`127.0.0.1:18082`，隔离CI通过固定edge地址执行HTTP闭环，生产控制器的真实回环门禁没有放宽。
- 增量发布清单只允许Worker变化；PostgreSQL、API、AI Gateway、Web和Ops的源digest、本地不可变Tag及既有归档大小/SHA-256逐项锁定不变。六归档exact mixed release总大小为`991539200`字节。用户于2026-11-26明确接受Worker源digest`sha256:9957b279…3a742`、`573480960`字节归档及其SHA-256`33bc7ed9…b2e7`、候选清单SHA-256`8debb3d8…f6003`和对应六镜像映射；该决定不授权本机下载、服务器上传、控制器升级、镜像导入、活动映射切换、核心服务或Nginx。
- 接受记录合并后，按需工作流`45764657887`在主线接受提交`0f930955`上重新生成同一固定映射，Ubuntu/Windows离线工具、严格漏洞门禁、Docker 29/containerd与传统daemon exact mixed release均通过。通用工具以`.part`续传并独立`verify`确认六镜像映射、十二个Worker Layer与十二个RootFS diff ID、`linux/amd64`、来源提交、Config和`10001:10001`身份契约全部一致；本次增量目录只下载变化的Worker归档，没有选择后续digest或可变Tag。
- 新Worker归档在本机和服务器均为`573480960`字节、SHA-256 `33bc7ed9…b2e7`。固定候选目录只含Worker归档、`release-map.json`和候选清单，三文件均为部署用户所有、0600、普通文件、单硬链接且无`.part`；服务器端摘要与本机逐字一致。本阶段没有执行Docker导入、Tag、容器、状态机、迁移、应用或Nginx操作。
- OPS-001N四项控制器升级资产曾从接受提交Git对象按LF原始字节导出，并以普通用户暂存到固定升级目录。目录为部署用户所有、0700且只含包装器、控制器、UAT Compose和候选清单；四文件均为0600、普通文件、单硬链接、摘要匹配且无`.part`。该阶段没有使用sudo或替换已安装资产；随后四项资产已由用户人工安装并核验，validators与sudoers保持不变。
- 通用离线工具只为变化的Worker下载、校验和上传Artifact；CI额外重建旧Worker以真实模拟“旧六镜像完成迁移→接受单Worker候选→只导入新Worker→原子激活→启动核心”的现场断点。新Worker归档和发布映射在用户接受前不会下载到本机、上传服务器或导入UAT。
- 统一控制器保留旧发布、旧Worker Tag、旧映射、旧`local-images.env`和旧身份文件。只有新归档、内容链、Docker 29/containerd运行时身份及`10001:10001`全部通过，且data目录所有权仍兼容时才切换活动发布；失败恢复旧活动文件且不重置存储、模型、网络、数据库、迁移和已完成状态。核心已启动时拒绝增量接受。
- exact mixed release CI固定使用旧PostgreSQL/API/AI Gateway/Web/Ops与新Worker，要求完全离线、`pull_policy: never`、已在0024的数据库不重复迁移、两CPU Worker、真实OCR上传任务、18082健康和AI Profile关闭；共享Nginx不参与。仓库开发期间没有连接或修改`smartscan-server`。

- OPS-001L已通过PR #113合并并完成服务器人工升级。统一控制器真实续接完成六镜像离线导入、Docker 29/containerd结构化身份、无网络UID/GID探测、`image-identities.json`、目录所有权、PostgreSQL启动和健康验证，随后在不可逆迁移门禁停止。
- 用户明确接受新建空UAT无备份及迁移失败保留现场的风险后，首次且唯一一次`run-migrations`失败。诊断确认失败发生在Python模块导入阶段：`get_settings()`尝试创建storage root并命中只读根；迁移尚未连接数据库，`public`表为0、`alembic_version`不存在、没有任何revision提交，PostgreSQL保持健康，API、Worker、Web和Nginx均未启动。
- OPS-001M只在固定`migrate`服务的现有32 MiB `/tmp` tmpfs内设置`SMARTSCAN_STORAGE_ROOT=/tmp/smartscan-data`，继续保持只读根、不挂载真实业务data、不扩大tmpfs且不改变其他服务。迁移容器不持久化原始日志；控制器保存不含原始输出和Secret的固定错误码、异常类型及退出码，失败不推进状态。
- Docker 29/containerd专项CI扩展为：真实OCR模型、迁移前等待门禁、空库完整升级至`20261022_0024`、schema/0024对象验证、重复调用幂等、第二次续接启动API/两个CPU Worker/Web、18082健康，并在共享Nginx激活前停止。仓库开发期间不连接或修改`smartscan-server`。
- PR #114首次Docker 29真实运行已证明迁移容器保持只读根、仅使用32 MiB `/tmp`、没有业务文件挂载，空库完整达到`20261022_0024`且PostgreSQL健康；第二次续接中API和内部Web健康，但两个CPU Worker均以`ImportError: libGL.so.1`退出。该结果属于已接受Worker镜像的运行依赖缺失，不是迁移或服务器现场故障；旧候选保持未通过核心启动门禁，禁止通过宿主机库挂载或放宽健康检查绕过。
- Worker镜像构建现显式安装`libgl1`和提供`libgthread-2.0.so.0`的`libglib2.0-0t64`运行库；PaddleX的`HOME`只定向到Worker现有有界`/tmp`。供应链CI在无网络、只读根、32 MiB `/tmp`、零capability条件下实际导入`cv2`和`paddleocr`。主线产生新digest前，CI只把旧候选验证到迁移完成并固定复现运行库阻塞；不得把仓库修复冒充为当前UAT候选已可启动。
- 本地验证已通过：Ruff检查与格式检查、全量Python `666 passed, 37 skipped`（覆盖率87.74%）；本机迁移漂移命令因现有本地SQLite未升级到head而失败，没有冒充为通过。Windows本机没有Docker；迁移和Docker门禁由干净GitHub Linux CI完整通过。
- PR #114最终技术验证头`43fb16e`的四组流水线全部通过：CI #813、UAT六镜像离线交付 #33、容器镜像供应链 #155、可审计PostgreSQL #110。Docker 29/containerd与传统daemon均真实完成空库迁移到`20261022_0024`并验证最新对象、PostgreSQL健康和既有Worker候选阻塞；新Worker构建在无网络、只读根、有界`/tmp`、零capability下导入`cv2`与`paddleocr`，SBOM和漏洞门禁同步通过。该历史时点尚无获接受的新Worker，后续已由OPS-001N完成候选定版与用户接受。

- OPS-001K三项资产已由共同使用人人工升级并核验；原生模型、配置和发布接受随后全部通过。现场真实状态为`completed=[preflight,storage_verified,models_verified,config_verified,release_accepted]`、`next_required=images_imported`。
- 第一次且唯一一次`resume-basic-uat`在导入首个PostgreSQL归档后返回`imported_image_id_mismatch:postgres`。后五镜像、UID/GID探测、`image-identities.json`、所有权、PostgreSQL启动、迁移、核心服务和Nginx均未执行；现场没有重试、清理、改Tag或编辑状态文件。
- 只读诊断确认Docker Engine 29.0.2/API 1.52使用`overlayfs`和`io.containerd.snapshotter.v1`。PostgreSQL归档大小与SHA-256、接受的源digest、`linux/amd64`平台manifest、Config digest、十个压缩Layer及RootFS diff IDs全部一致，本地不可变Tag唯一且平台、用户、revision均符合发布映射。
- 传统daemon把Config digest作为Image ID；Docker 29 containerd image store把同一归档转换为Docker schema2 manifest并以其digest作为本地Image ID/Descriptor。按固定字段顺序重算所得descriptor摘要和1883字节大小与现场逐字一致，根因归类为B，不属于Tag错绑、归档篡改或证据不足。
- OPS-001L保留完整源内容链验证，并新增运行时Descriptor重算、摘要正规化、唯一Tag、RootFS、平台、Config.User及OCI标签联合校验。已存在且内容完全一致的PostgreSQL Tag可安全续接，不重复`docker load`；任何Config、Layer、Descriptor或Tag差异仍失败关闭。
- GitHub离线工作流同时运行传统全断网独立daemon和固定Docker 29.0.2 containerd image store。Docker 29路径使用不可用本机代理失败关闭Registry访问，身份探测仍为`--network none`；传统daemon使用独立containerd namespace避免两条路径交叉命中缓存。
- PR #113首轮Docker 29 CI已完成六镜像导入和联合身份验证，但因测试内层dockerd与containerd位于不同网络命名空间，在UID/GID探测时失败。追加修正仅调整CI运行时编排，不改控制器、镜像契约或服务器状态。
- 修正后的PR #113技术验证头共22项检查：失败0。Docker 29/containerd与传统全断网daemon均真实完成六归档导入、Tag/身份、无网络UID/GID探测、身份文件、所有权和PostgreSQL健康，返回`next_required=run-migrations`。本地全量Python为`650 passed, 37 skipped`，覆盖率87.74%；Ruff检查与格式检查通过。
- 本工作包现场阶段只执行了固定对象的只读诊断，没有再次导入镜像、创建容器、修改Tag、清理缓存、改变状态、读取Secret、启动数据库、迁移或修改Nginx。

- OPS-001J已合并并由共同使用人人工升级。现场随后实际确认`completed`包含`preflight`，并成功执行原生存储验证，状态写入`storage_verified`。旧OCR执行器的验证本身成功，但输出为带合法空格的JSON；统一控制器使用紧耦合字符串片段判断，误报`model_verify_failed`，没有记录`models_verified`。
- 当前现场状态预计为`completed=[preflight,storage_verified]`且下一项为`models_verified`，但这是基于状态写入顺序的源码推断；OPS-001K升级后仍必须以真实`status`确认，不能把推断冒充现场证据。镜像、身份文件、所有权、PostgreSQL、迁移、核心服务和Nginx均未执行。
- OPS-001K新增内聚只读验证模块，存储、模型和配置均返回结构化Python结果；正常部署路径不再调用旧loop/OCR/部署准备执行器，也不解析stdout或执行双层sudo。旧执行器和sudoers保持原字节，继续供低频初始化、修复和维护。
- 严格输入处理拒绝重复JSON键、尾随内容、非UTF-8、超大输入、错误类型、链接、额外文件、摘要和权限漂移；合法JSON空格、缩进和字段顺序不影响结果。Secret只验证存在性、权限及长度/格式，值不输出。
- Linux隔离daemon CI从当前`preflight+storage_verified`断点续接，要求真实完成模型/配置验证、发布接受、六归档导入、本地不可变Tag/image ID、无网络UID/GID探测、身份文件、所有权和PostgreSQL健康，并在`run-migrations`前停止；同时保留无Registry访问和不影响哨兵网络的断言。
- 本工作包仓库开发期间不连接或修改`smartscan-server`，不重试`verify-models`，不导入镜像、不改状态、不启动数据库、不迁移也不修改Nginx。
- 本地专项最终为`50 passed`；全量Python为`648 passed, 37 skipped`，覆盖率87.74%，Ruff检查和格式检查通过。首次迁移漂移检查命中未升级的本机旧开发库而按预期失败；改用独立空SQLite完成全部迁移后，漂移结果为`No new upgrade operations detected`。Windows没有Docker，未把本机缺少Docker记录为通过。
- PR #112技术验证头`d050443`共27项检查：22项直接成功、4项按工作流条件跳过、汇总门禁成功，失败为0。Ubuntu作业在无外部接口的独立daemon中从`completed=[preflight,storage_verified]`续接，真实完成六归档导入、固定Tag/image ID、无网络UID/GID探测、身份文件、所有权及PostgreSQL健康，并在`run-migrations`前返回`waiting_confirmation`；iOS Simulator、Android、Web、API、迁移和容器门禁同步通过。
- CI迭代保留了三项真实修复证据：上传归档夹具改为普通部署用户所有；静态Compose映射显式包含仍默认关闭的固定`ai` profile以覆盖全部六镜像；PostgreSQL已经通过`pg_isready`后，后置证据有限等待Docker健康状态从`starting`收敛到`healthy`。三项均未放宽生产摘要、身份、离线、AI关闭或迁移确认门禁。

- 用户已明确接受PR #106、主线`d41be181`、发布清单摘要和六个归档的精确大小/摘要；该接受不允许后续构建、Tag或新digest替换。真实main工作树已从干净状态以`--ff-only`同步到该提交，远程仍只有GitHub `origin`，本机可用空间约18.5 GiB。
- 按需工作流`45354251007`只在`d41be181`上运行，Ubuntu/Windows专项、六归档生成、传统daemon完全断网导入、身份探测、Compose禁止拉取和7组Artifact上传全部成功。Artifact与发布映射仍绑定用户接受的六个归档，没有更换来源或digest。
- 首次执行固定`download`在第一个Artifact的GitHub 302跳转处失败，未下载归档正文；根因是Python 3.11的`urllib.request.Request`不公开`method`属性，而工具重建受限跳转请求时读取了该属性。修复改用标准`get_method()`，保留跨域移除Authorization和重定向域名白名单，并增加真实302形态的回归测试；没有切换来源或放宽摘要门禁。
- PR #107全部适用CI通过并合并为`2e6234c`。真实续传从1 MiB增长到约61 MiB，再续传至完成PostgreSQL归档并通过校验；进入API后连接再次停在1 MiB。两次停滞均只中断原客户端并保留`.part`，没有重触发Actions、切换Artifact、覆盖完成归档或删除现场。
- 分块续传修复把每个Artifact约束为8 MiB固定Range，逐块核对`206`、`Content-Range`、总长度和可选`Content-Length`，精确读取后主动关闭连接；完成前只写`.part`，全部字节到齐才原子改名。已有完成zip或部分文件均按固定大小处理，错误范围、截断、超长或符号链接继续失败关闭。
- PR #108全部适用CI通过并合并为`69b6f05`。同一固定下载会话从既有断点续接，最终六个归档、发布清单和映射均完成；独立`verify/status`通过，六归档合计917,084,160字节，目录无`.part`，Git工作区保持干净。
- 首次执行固定`upload`在服务器写入前返回脱敏`command_failed:ssh`。只读复核确认可信主机身份不变且固定上传目录仍不存在；根因是Windows OpenSSH会重新拼接`ssh host sh -c <脚本>`的远端参数，导致脚本未作为一个`-c`参数传递。修复把每个受限远端操作作为单一OpenSSH远端命令参数，继续固定服务器、路径、摘要和原子改名，不增加自定义命令能力。
- PR #109共22项检查全部通过并合并为`14bb724`。合并后的固定工具只连接唯一SSH别名，成功上传六归档和两份发布元数据；服务器侧逐文件大小及SHA-256与接受映射一致，固定目录为部署用户所有、0700，八个文件均为普通文件、0600、硬链接数1，未遗留`.part`或异常文件。
- OPS-001I制品准备阶段从接受提交`d41be181`的Git对象导出六个安装资产，避免Windows换行改变摘要；随后共同使用人已人工安装并验证统一控制器。该次安装没有导入镜像、生成身份、启动数据库/应用、迁移或修改Nginx。
- 用户决定停止服务器直接`docker pull`路线，`OPS-001H`按真实失败证据标记为被替代。当前六个已接受源digest保持不变；新方案不使用Tag、镜像站或代理，也不清理daemon可能保留的部分Layer缓存。
- 新增审核发布清单、通用离线工具、六个独立Docker image archive工作流和源index/manifest→`linux/amd64` manifest→config/layer→归档SHA→image ID→本地不可变Tag映射。首轮CI证明纯OCI layout只被主Runner的新镜像存储接受、传统独立daemon以缺少`manifest.json`拒绝；归档因此改为兼容Docker load且内嵌原Registry证据的格式。Compose改用独立`local-images.env`及`pull_policy: never`，不伪造离线导入后不会保留的Registry RepoDigest。
- PR专项最终在无外部接口的独立Docker daemon中逐一导入六个归档，全部本地Tag与预期image ID一致，受限UID/GID探测成功；八个Compose服务均解析为本地不可变Tag和`pull_policy: never`。六归档合计917,084,160字节（874.60 MiB），精确逐件摘要已获用户接受并完成本机下载、服务器普通用户上传和摘要复核；尚未执行服务器`docker load`。
- 最终代码头`23632cd`的PR六组工作流全部成功：常规CI完成API全量测试、迁移漂移、Web、Android、固定Xcode iOS和容器门禁；离线交付作业再次完成六归档生成、传统daemon完全断网导入、固定image ID/本地Tag、UID/GID探测及Compose离线解析；PostgreSQL、OCR模型、OCR Layer和五应用镜像供应链检查亦全部通过。
- PR验证依次暴露并修复三类交付兼容问题：关键root资产新增LF约束并改用规范字节摘要；纯OCI layout被传统daemon拒绝后改为内嵌原Registry证据的Docker image archive；Compose验证改为固定运行夹具和结构化JSON断言。最后一次通用Linux Ruff还发现Windows创建的带shebang工具缺少Git可执行位，现固定为`100755`。所有失败均保留原因，没有放宽digest、完全断网、身份探测或禁止拉取门禁。
- 新增一次性安装的`smartscan-uatctl`状态机和精确sudoers。控制器验证既有loop、OCR和配置结果；固定完成发布接受、导入、无网络UID/GID探测、身份记录、所有权、数据库和核心服务续接，并在不可逆迁移及共享Nginx激活前停止等待单独确认。删除、清理、`prune`、`down -v`和任意shell不在授权范围。
- 为保持现场信任链，旧`smartscan-uat-config`及其执行器没有修改；离线映射和所有权验证完全由新控制器承担。首次专项发现的旧辅助工具摘要回归已修复，最终UAT/治理专项`94 passed, 5 skipped`。
- Ruff检查及192个Python文件格式通过；最终全量Python为`628 passed, 37 skipped`、覆盖率87.74%。迁移漂移首次误用了本机未升级旧SQLite而失败，改用独立空库执行upgrade后drift通过且临时库已删除。Windows本机没有Docker CLI，Compose真实解析、六镜像归档/load和Linux权限证据由PR Runner补齐，不能在本地伪记为通过。
- OPS-001J本轮不连接`smartscan-server`，不重试pull、不导入镜像、不创建临时容器、不改变三张网络、不执行所有权、不启动数据库/应用、不迁移也不修改Nginx。

- OPS-001H拉取前通过唯一SSH别名核对可信主机身份、Docker 29.0.2读取权限、三张固定网络契约和零端点、18082空闲及共租户状态。Docker根文件系统约690.2 GiB可用；容器90个、运行57个、无unhealthy或restarting。六个接受的精确引用均未完整存在于本地缓存。
- 严格按顺序只对第一个PostgreSQL固定digest发起一次`docker pull`。原始SSH执行会话持续保留并轮询，期间只读确认服务器仅有1个匹配pull客户端；没有因为工具yield或长时间无输出发起第二个pull。
- 多数Layer曾进入`Download complete`或`Pull complete`，约12分钟后唯一会话以`failed to copy: ... connection reset by peer`和exit code 1结束。仓库仅记录错误类别，不保存远端CDN或服务器完整地址。API、Worker、AI Gateway、Web和Ops均未尝试。
- 失败后只读确认匹配pull客户端进程数为0，PostgreSQL精确RepoDigest仍未成像，其余五个接受引用也仍未缓存。Docker聚合镜像大小在显示精度内无变化，但可能存在daemon管理的部分Layer缓存；没有删除、重试、登录、代理、镜像站、清理或`prune`。
- 三张SmartScan网络仍为零端点，现有容器总数、运行数和健康状态未变，18082仍空闲，Docker根文件系统仍约690.2 GiB可用。本轮没有创建/启动容器、读取Secret或环境变量、生成`image-identities.json`、执行所有权/数据库/迁移/Compose/Nginx操作。
- 文档/UAT专项为`16 passed, 4 skipped`；Ruff检查和189个Python文件格式通过；全量Python为`606 passed, 37 skipped`、覆盖率87.74%。跳过项仍为既有PostgreSQL、Docker或Linux执行器外部门禁，不能替代本轮真实GHCR传输失败证据。
- OPS-001G创建前再次通过唯一SSH别名核对可信主机身份；loop `status/verify`、OCR `verify/status`全部通过。8077仍有监听，19个可读Nginx配置文件中没有`/smartscan/` location或18082上游引用，18082保持空闲。
- 现场只读快照为Docker网络27张、IPv4 IPAM 25个、IPv4路由85条、策略规则3条、接口IPv4前缀28个和可见VPN类接口1个。三张仓库外固定`/28`名称与CIDR均不存在，彼此互不重叠，并与全部Docker IPAM、主机路由、策略路由、接口网段及当前VPN可见路由无冲突。
- 创建前`/mnt/data`约690.2 GiB可用，高于约527.9 GiB安全余量；inode空闲98.3%，128逻辑CPU、约396.9 GiB可用内存、8 GiB Swap中约5.6 GiB空闲、15分钟负载约9.86。容器90个、运行57个、无unhealthy或restarting，未触发共租户停止阈值。
- 只创建`smartscan-uat-data`、`smartscan-uat-edge`、`smartscan-uat-egress`三张固定本地bridge网络；data与edge为internal，egress为非internal受控出站。每张网络的仓库外CIDR/网关、Compose项目/逻辑网络标签及SmartScan环境/管理标签均逐字通过，端点数均为0。
- 创建后网络总数从27增至30；容器总数、运行数、健康状态均未变化，18082仍空闲。没有修改或连接既有网络，没有拉取镜像、创建容器、读取Secret、执行所有权/数据库/迁移/Compose/Nginx操作，也没有使用`prune`。
- 文档/UAT专项首次为`1 failed, 15 passed, 4 skipped`，唯一失败是既有测试要求保留“loop存储门禁已通过，应用部署未执行”的精确兼容语句；补回该历史结论后为`16 passed, 4 skipped`，没有放宽网络或部署门禁。Ruff检查和189个Python文件格式通过；全量Python为`606 passed, 37 skipped`、覆盖率87.74%，跳过项仍为既有PostgreSQL、Docker或Linux执行器外部门禁。
- OCR-002D离线链路已按独立授权完成本机下载、固定路径SCP、安全`stage/verify`和最终`install/verify`；目标服务器模型安装器当前为`installed=true,status=passed`，版本`PP-OCRv6-small-v1`。上传Layer与暂存树仍完整，未执行删除、替换或清理。OCR-002服务器模型安装门禁正式通过。
- OPS-001E重新通过唯一SSH别名核对可信主机身份。loop受限执行器`status/verify`、OCR模型`verify/status`均通过；50 GiB完整预分配、ext4、挂载、autoclear、systemd和至少48 GiB可用空间保持正常。
- 本轮现场Docker网络27张、IPv4子网25个、IPv4路由84条、策略规则3条、可见VPN接口1个；三张仓库外候选`/28`彼此独立且与现场IPAM、路由和接口前缀无冲突。8077仍有监听和两个配置指令，19个可读Nginx配置文件中未发现`/smartscan/`或18082引用；18082空闲。普通用户执行`nginx -T`因配置打开权限失败，未使用sudo，改由只读解析全部可访问include完成最小冲突核验。
- `/mnt/data`当前约690.4 GiB可用，高于约527.9 GiB安全余量，inode空闲98.3%；宿主机128逻辑CPU、约399.3 GiB可用内存、8 GiB Swap中约5.6 GiB空闲，15分钟负载约9.78。当前容器90个、运行57个、无unhealthy或restarting；相比上次仅容器总数增加2、资源数值小幅波动，未触发停止阈值。
- 仓库现有工具只能采集/校验快照或消费已安装输入，不能安全生成三份仓库外文件。依照用户门禁，没有手写JSON；新增`prepare-bootstrap`固定生成路径和Windows内存SSH启动器，真实CIDR只经标准输入进入远端进程，不出现在Git、命令参数或摘要输出。原始IPAM/路由快照只驻留内存。
- 修复合并后，固定生成器在`/home/szhzx/smartscan-uat-config-bootstrap`原子创建三份仓库外证据。目录为`szhzx`所有、0700且仅含固定文件；三文件均为`szhzx`所有、0600、普通文件、非符号链接、硬链接数1。`deployment-input.json`为2755字节、SHA-256 `bb5cc5e469d27f349f20c4eb59de15c6ebf0eecdae49252ffbe36c33d689b6bf`；`preflight-summary.json`为1016字节、SHA-256 `745daec3acbc7b72ee61716f65bac5b58daabf72132dd320648796fc3c7f19e1`；`loop-storage-evidence.json`为1088字节、SHA-256 `732aae782aed973ae424a3d23e8271fcd0214f4a18e3771dae0434045f259e4f`。独立只读复核确认schema和关键状态通过，未输出正文或内部地址。
- 三份证据已由共同使用人以`root:root 0600`安装到固定配置根，并在自己的终端复核SHA-256与OPS-001E接受值逐字一致；AI未读取证据正文。随后初始`status`确认`deploy.env`、`runtime.env`、`shared-host-allocation.json`、`bootstrap-admin-password`和`image-identities.json`均不存在。
- OPS-001E专项最终`52 passed, 5 skipped`，跳过项仅为Windows不具备的POSIX权限、Bash或`visudo`路径；全量Python`606 passed, 37 skipped`、覆盖率87.74%，Ruff检查、189个Python文件格式和迁移漂移全部通过。本机没有Docker CLI，Compose真实解析与Linux权限/原子输出由PR Ubuntu Runner补证，不得据本机缺失伪记为通过。
- PR #100全部适用CI通过并合并为`796ac37`。合并后的首次调用因标准输入关闭被安全拒绝；携带固定标准输入的第二次调用又在写文件前发现现场保留网段包含系统回环或链路本地前缀，并被既有可分配私网规则拒绝。没有手写或降低门禁；修复仅从脱敏`reserved_cidrs`排除不可分配的回环/链路本地前缀，现场冲突检查仍使用完整IPAM、路由和接口快照。回归专项`10 passed, 1 skipped`。
- 修复PR #101全部适用CI通过并合并为`b45f031`；第三次运行生成成功，生成器摘要为`d6bda54ffed220f9589b386442651bb6002c8ccc385618fd15917da4d4f6333f`。OPS-001E据此完成；脱敏结果PR #102随后合并为`5a3ed14`。
- OPS-001F中，普通用户可见元数据确认三份root证据均为普通文件、非符号链接、`root:root 0600`、硬链接数1且大小符合；通用`sudo -n sha256sum`按sudoers边界被拒绝后没有绕过，共同使用人在自己的终端完成精确摘要复核。新的受限`status`再次确认四个配置输出与镜像身份文件均不存在。
- `generate-config`只执行一次并返回`result=generated,status=passed`；数据库、应用、手机号保护、指标和引导管理员共七类Secret均在目标服务器本地随机生成，仅返回存在性和长度，`value_printed=false`。独立`verify-config`一次通过：六个固定镜像引用、OCR版本/六文件/来源/许可证、Secret长度和短信/企微/真实AI关闭状态均符合契约。
- 最终`status`确认`deploy.env`、`runtime.env`、`shared-host-allocation.json`和`bootstrap-admin-password`均为文件，`image-identities.json`仍缺失。前三者与密码交付文件均为普通文件、0600、硬链接数1；部署与运行环境及密码文件属于`szhzx:szhzx`，资源确认属于`root:root`。本轮未读取密码或环境文件正文，未执行`apply-ownership`、Docker、数据库、迁移、容器或Nginx操作。

- 服务器人工执行已接受平台子digest的pull后，在唯一Layer约376.8 KB处收到`connection reset by peer`；结合OCR-002C的1 MiB Range仅约19.1 KB/s，确认直接Docker拉取路线停止。Docker可能保留部分缓存，本工作包不清理、不删除且不执行`prune`。
- OCR-002D固定同一供应链index、`linux/amd64`manifest、config、唯一Layer及来源提交；离线传输下载的是原始26,534,130字节Layer，大小或SHA-256变化立即失败，禁止重新打包后冒用原Layer摘要。
- Windows工具只接受`download/verify`，令牌仅驻留内存，HTTPS重定向限制到GHCR批准域名；支持固定`.part`与Range续传，完成后校验OCI描述符、config平台/来源、gzip/tar、精确大小和摘要，再原子改名。下载目录已被Git忽略。
- 新受限暂存器只允许固定`stage/verify/status`，验证上传文件所有者、0600权限、大小、摘要和安全tar成员；拒绝路径穿越、链接、设备、FIFO、重复/额外文件、超过4 GiB及已有/部分状态。成功树为`root:root`、目录0755、文件0444，并复用现有模型安装器清单验证；失败保留现场且无删除能力。
- 本地专项最终`28 passed, 8 skipped`，跳过项为Windows不具备的POSIX所有权、符号链接、Bash/visudo和真实Layer环境；全量Python`596 passed, 36 skipped`、覆盖率87.74%，Ruff检查、191个Python文件格式及迁移漂移全部通过。真实26,534,130字节Layer下载、安全暂存和既有安装器集成由PR Ubuntu Runner补证，真实文件不会提交仓库。
- PR #99首轮真实Layer作业在读取config Blob后报`config_digest_mismatch`：GHCR重定向后的Blob/CDN响应不保证保留Registry的`Docker-Content-Digest`头。修复为“响应头存在时必须匹配，同时始终对1877字节正文计算固定SHA-256”，并保留平台、来源提交和精确大小检查；这是传输语义兼容修复，不是放宽config身份门禁。
- 第二轮真实Layer已完整下载并两次离线复核通过：26,534,130字节和`fdae8d…aebfb`均一致；随后在启动端到端暂存测试前发现该独立作业未安装`pytest`。修复为与单元作业一致地安装仓库开发测试依赖，不改变Layer、暂存器或安装器契约。
- 第三轮Ubuntu真实Layer端到端验证已通过；Windows作业仅在`--help`把中文说明写入被捕获的非UTF-8控制台时触发`UnicodeEncodeError`。下载器现显式把标准输出/错误配置为UTF-8并使用替换型错误处理，保证Windows管道和PowerShell可运行；协议、摘要和文件门禁未改变。
- PR #99代码头`ca291a5`最终共有20项成功、4项因PR不发布规则跳过、0项失败；三项OCR-002D专用作业全部成功。真实Layer作业完成原始26,534,130字节下载、离线复核、安全暂存和既有`install/verify`契约集成，并在作业结束清理临时文件；没有发布或替换任何模型digest。
- 本工作包未连接或修改`smartscan-server`，未下载真实模型到仓库，未上传、提取、安装模型，也未执行Docker、sudo、Secret、数据库、网络、容器或Nginx操作。

- 在OPS-001C目录准备阶段，用户已人工安装执行器、配置工具和sudoers，并单独授权完成`prepare-directories`；当时配置、Secret、引导密码和镜像身份文件均不存在。该历史状态已由本页前述OPS-001F配置生成事实更新，Docker、数据库和Nginx仍未修改。
- OCR-002确认真实后端为PaddleOCR 3.7.0、PaddlePaddle 3.3.1的`paddle_static` CPU推理，只使用`PP-OCRv6_small_det/rec`，不需要方向分类模型。官方BCE归档与PaddlePaddle官方模型仓库固定提交的六个推理文件逐字节一致，不需要格式转换。
- 来源锁固定PaddleOCR `v3.7.0`完整提交、两个官方归档URL/大小/SHA-256、官方模型仓库提交和六个文件摘要。上游项目及两份官方模型卡均为Apache-2.0；制品保留完整许可证和第三方来源声明，来源或摘要变化时许可结论失效。
- 新增独立`scratch` OCI制品`ghcr.io/j4meshub/smartscan-ocr-models`，PR只组装、验证、真实CPU测试、SBOM和扫描而不发布，main才发布。发布digest不会自动获接受或写入UAT配置；首次可见性仍由用户人工决定。
- 新增固定对象模型安装执行器，只允许`install/verify/status`，不含Docker、联网、删除、替换、Secret、数据库或Nginx。安装只接受固定暂存目录和空目标目录；失败保留证据，任何清理/替换需新授权。本轮未连接或修改服务器。
- 本机真实CPU首轮在初始化阶段发现PaddleOCR默认期望`PP-OCRv6_medium_det`，证明仅传本地small目录并不足够；Worker现显式传入small检测/识别模型名。第二轮在Windows oneDNN执行器遇到PIR属性不支持，现显式`enable_mkldnn=False`，没有更换权重或回退Mock。修复后简体中文、英文和中英混排三样本均通过，单进程含初始化耗时分别约6.23秒、25.08秒和7.54秒，两个独立CPU进程并发读取同一模型各约6.35秒且结果非空；Windows不提供`ru_maxrss`，峰值内存由PR Ubuntu证据补齐。模型字节31,481,281，含许可/来源证据的包约31,498,107字节。
- 本地最终专项`19 passed, 1 skipped`，跳过项仅为Windows符号链接权限；全量Python`576 passed, 29 skipped`、覆盖率87.74%，Ruff检查和184个Python文件格式、迁移漂移、差异空白检查全部通过。29项跳过仍是既有PostgreSQL/Docker/Linux执行器门禁；新安装器的Linux身份、Bash/sudoers、真实Ubuntu CPU峰值内存、OCI、SBOM和漏洞扫描由PR Runner补证。
- PR #90首轮OCR专用作业在安装运行时阶段失败：2026-11-20的`ubuntu-latest`默认Python已变为3.14，而PaddlePaddle 3.3.1没有该版本wheel。模型归档组装和样本摘要此前均已通过；修复为使用固定完整SHA的官方`actions/setup-python`显式选择3.11，不放宽依赖版本、真实推理或制品门禁。
- 第二轮已完成Python 3.11依赖安装和三张真实样本，但Linux双Worker阶段长时间无进展；定位为Paddle线程池初始化后使用Linux默认`fork`的不安全进程模型。并发验收显式改为`spawn`两个独立进程，与本机Windows成功路径一致；没有减少Worker数量、样本或验证范围。
- PR #90最终代码头`f4f7039`的OCR模型供应链运行`44713910091`成功：官方归档、清单、许可证和样本摘要均通过；Linux真实CPU结果为简体中文1行3.90秒、英文146行32.33秒、中英混排37行8.03秒，单进程峰值约970,956 KiB。两个spawn Worker并发结果均为1行，分别2.68秒和2.64秒，单进程峰值同量级；低于每个CPU Worker 2 GiB上限。scratch OCI构建、SPDX、High/Critical扫描、in-toto映射和证据Artifact均成功，PR发布作业按规则跳过。其余常规CI、五应用镜像、可审计PostgreSQL、Android及固定Xcode iOS Simulator全部成功，无失败；本轮仍未发布模型Package或修改服务器。
- PR #90合并后main运行`44716740224`曾发布候选`ghcr.io/j4meshub/smartscan-ocr-models@sha256:77d67ee84526c46bdbee7143cb0b9cbc959159c5afc7a86eaf8ccb2bdfbf3441`。该候选从未接受或部署；它保留为历史证据，不得自动替换UAT配置。
- main在Windows重新检出后暴露新安装资产未受`.gitattributes`强制LF的问题，`core.autocrlf`会改变人工SHA-256和执行器内固定摘要。PR #91为三份root资产固定LF、刷新规范化摘要，并为模型工作流增加精确路径过滤；21项检查无失败，合并提交为`9be7b7c366f568d82a19341e072a3144ddd025a2`。这是跨平台制品完整性修复，未连接服务器。
- 合并后的main运行`44722932514`全部成功，发布时生成未接受候选`ghcr.io/j4meshub/smartscan-ocr-models@sha256:0fc7f95eb14f18996c6f22d71b4873b28e79ea0afde8a66ddea6b6c095740c13`。匿名manifest请求返回200且`Docker-Content-Digest`逐字一致；媒体类型为OCI image index，包含`linux/amd64`运行manifest`sha256:7c5dccfc9b5cb3175718344b913d0993b13ad489835fbdbc4204e11f658a15f7`和独立证明manifest。运行配置标签的来源提交为`9be7b7c366f568d82a19341e072a3144ddd025a2`。Package已可匿名读取，无需修改可见性；后续接受事实见下一条及D-096。
- 2026-11-23用户明确接受上述`0fc7f9…40c13`为UAT唯一模型候选，并拒绝历史`77d67e…3441`及后续自动digest；接受不授权拉取、暂存、提取、安装或Worker启动。三个受限安装资产已由共同使用人人工核对摘要、root所有权、权限及sudoers语法并完成安装。
- 同日仅通过SSH别名完成服务器只读核验：主机身份仍为可信基线；受限执行器唯一sudo命令`status`返回`installed=false,status=empty`。服务器DNS和TLS 1.3成功，匿名Registry令牌、OCI index、`linux/amd64`运行manifest及配置均返回200，Registry摘要与接受值逐字一致，来源提交为`9be7b7c…25a2`。制品仅一个压缩层`26,534,130`字节，远低于4 GiB；目标目录仍为空。未执行Docker、安装、文件写入、Secret、数据库、网络、Nginx或服务启动。
- 后续单独授权的固定digest拉取阶段再次核对可信主机身份，Docker 29.0.2可读；拉取前精确digest不在缓存、运行容器为0，Docker根目录所在文件系统可用约743.5 GB，根文件系统可用约168.9 GB。唯一写操作`docker pull ghcr.io/j4meshub/smartscan-ocr-models@sha256:0fc7f9…40c13`由daemon返回`failed to resolve reference ... not found`。按门禁立即停止，没有重试、Tag、替代digest、登录、容器、提取、安装、删除或prune，也没有执行拉取后`status`；可能的部分缓存保持原状，等待独立诊断决策。
- `OCR-002A`只读诊断确认顶层index有2个descriptor：`linux/amd64`运行descriptor为OCI manifest、大小482字节，另有1个`unknown/unknown`证明descriptor。顶层仅在`application/vnd.oci.image.index.v1+json`协商下HEAD/GET返回200；OCI manifest、Docker manifest list和Docker schema2单独Accept均返回404。平台子manifest仅在OCI manifest Accept下返回200，Docker schema2 Accept返回404，因此归类为C类媒体协商差异。
- 平台子manifest、config和唯一layer实际完整：config `c63449…e480d`为OCI config、1877字节；layer `fdae8d…aebfb`为OCI gzip layer、26,534,130字节。两者HEAD均返回200、`Docker-Content-Digest`逐字一致。不存在config/layer缺失，不归类为B。
- Docker白名单诊断：Engine/API为29.0.2/1.52，context为`default`，存储驱动`overlayfs`，DriverStatus确认containerd image store；Registry mirror数量0，当前用户Docker配置文件不存在，精确顶层引用未缓存且相关容器0。聚合空间为镜像514.7 GB、容器16.66 GB、本地卷298.6 GB、Build Cache 136.7 GB；未读取无关对象明细。唯一受限sudo命令`status`仍返回`installed=false,status=empty`。
- 结论优先采用平台子manifest兼容方案而不是继续使用已失败的顶层index：只有用户正式接受`sha256:7c5dcc…a15f7`并单独授权后，才允许执行一次完整子digest拉取。顶层digest继续作为供应链index/证明关联证据，不得自动改写为平台部署引用；若子digest仍失败，再建设Docker schema2兼容制品并产生新候选。
- 用户随后精确接受`linux/amd64`子manifest `sha256:7c5dcc…a15f7`，并把顶层`0fc7f9…40c13`、config `c63449…e480d`、layer `fdae8d…aebfb`和来源提交`9be7b7c…25a2`固定为关联证据；历史候选、Tag及后续自动digest仍不接受。
- `OCR-002B`拉取前现场检查确认可信主机身份、Docker 29.0.2/API 1.52、`overlayfs`、约743.5 GB可用空间、精确子digest未缓存且关联容器为0。但精确命令`sudo -n /usr/local/libexec/smartscan/smartscan-uat-ocr-model status`返回“需要密码”，无法重新证明目标仍为空。按用户门禁立即停止，未执行唯一授权的`docker pull`，也未登录、重试、创建容器、提取、安装、清理或修改服务器。
- 共同使用人随后人工恢复并验证固定sudoers：root所有权/权限、固定摘要、单文件及完整visudo、`sudo -l`和清除认证缓存后的NOPASSWD均通过；新的拉取前`status`实时返回`installed=false,status=empty`。这取代上一条中的当前sudo阻塞，但保留其当时失败关闭事实。
- 新的独立授权只调用一次精确子digest pull。Docker已成功解析平台manifest并输出唯一layer `fdae8d…aebfb: Pulling fs layer`，但没有返回成功摘要或明确daemon错误；随后在数分钟观察窗口内，精确引用多次只读inspect仍返回本地镜像不存在。没有再次调用pull，也没有Tag、顶层index、登录、容器、提取、安装、镜像删除或prune。当前归类为“layer传输未完成”，不能记录为成功或直接断言制品损坏。
- `OCR-002C`现场复核确认原始pull客户端进程已不存在，精确子digest仍未缓存、关联容器为0，Docker聚合空间无异常，受限`status`仍为`installed=false,status=empty`。因此不属于仍在运行的D类。
- 匿名固定layer HEAD返回200，`Content-Length=26,534,130`、`Docker-Content-Digest=fdae8d…aebfb`完全一致，耗时2.049秒且无重定向。1 MiB Range GET正确返回206、实际读取1,048,576字节、仅1次HTTPS重定向且Range未被忽略，但耗时54.900秒、平均19,099.9 B/s；未保存正文或输出令牌/签名URL。
- 结论为B类：Manifest/Registry元数据和权限正常，Blob/CDN链路可达但传输严重受限。按用户门禁不再尝试Docker pull；下一步必须单独评估公司网络路径或可审计离线固定制品传输，不能用Tag、替代digest或未校验文件绕过。

- 新增计划安装到`/usr/local/libexec/smartscan/smartscan-uat-deployment-preparation`的root执行器，只接受无额外参数的`prepare-directories`、`generate-config`、`verify-config`、`apply-ownership`和`status`；sudoers只授予这五条完整命令，不包含Docker、Nginx、数据库、网络、通用shell、`systemctl`、`prune`或删除能力。
- 配置工具固定六个用户已接受digest，拒绝`latest/main`、后续自动digest和未接受的PostgreSQL制品；真实内部入口/CIDR只从root拥有的仓库外固定输入读取。数据库、应用、手机号保护、引导管理员和指标Secret均在目标主机随机生成，输出只包含字段存在性/长度和脱敏摘要。
- 未来固定目录为`postgres`、`data`、`models/ocr`和`/etc/smartscan/uat`。最终所有权必须在六镜像拉取后用`image-identities.json`核验：PostgreSQL强制70:70，API与Worker必须证明共享数字UID/GID；源码Dockerfile中的10001意图和Web未声明`USER`都不能替代实际digest证据。
- 生产模式普通注册需要短信挑战，而基础UAT关闭短信，因此首次启动使用随机`SMARTSCAN_SUPERADMIN_PASSWORD`创建`admin`并强制改密。初始值只写0600交付文件和运行配置，禁止AI读取、终端回显或进入Git/聊天/日志。
- CPU Worker会在进入任务循环前校验真实OCR模型包。当前已有用户接受的固定模型digest、来源/许可快照和完整SHA-256清单，但目标目录仍为空；在固定digest拉取、暂存提取、受限安装和`verify`通过前，`verify-config`与CPU Worker继续失败关闭。空目录、Mock或联网下载不得替代该门禁。
- 修正既有UAT容量配置冲突：宿主机预分配后15%/200 GiB余量继续由loop执行器和现场预检保证；应用实际看到50 GiB loop，内部配置改为2 GiB绝对余量、15%比例及32 GiB业务配额，避免错误的200 GiB门禁让所有上传永久失败。
- 本轮没有连接`smartscan-server`，没有安装执行器、创建目录或Secret，也没有调用sudo、Docker、数据库、网络、Nginx或迁移。
- 本地专项最终`48 passed, 4 skipped`，4项仅需Linux Bash/`visudo`/POSIX权限并由PR Ubuntu Runner补证；全量Python`562 passed, 26 skipped`、覆盖率87.79%。Ruff检查和180个Python文件格式、迁移漂移、H5 JavaScript语法、Node单元`48 passed`、Chromium子路径E2E`9 passed`及差异空白检查均通过。本机未安装Docker CLI；Compose真实解析与Linux执行器/sudoers门禁已由PR CI补证并通过，现有Python UAT解析器覆盖固定digest、资源总量、只读根、tmpfs、日志和网络契约。
- PR #89首轮API作业发现3项Linux失败：测试显式注入Runner UID时，`verify()`仍查询只存在于目标服务器的固定用户，触发`getpwnam`失败。修复后测试注入身份不再查询目标主机用户，真实执行路径仍按固定用户名解析UID/GID；配置工具及执行器固定摘要同步更新，没有放宽主机、身份或权限门禁。
- 修复代码头`5f7c0e7`的常规CI `44694859302`中API、Web、Android、固定Xcode 16.4 iOS Simulator和容器五项全部成功；容器供应链`44694859282`五镜像验证成功，可审计PostgreSQL运行`44694859373`成功。PR场景没有发布或替换任何UAT镜像，服务器仍未连接或修改。

- 用户明确接受`ghcr.io/j4meshub/smartscan-postgres@sha256:94758173bbe1975014751a2e2855a22e0e554e8df996e4d6303bcf386cdae6d0`作为基础UAT候选；文档提交产生的`sha256:e54319a0ae69c22731599fb942500e942e5ba03d34c32406a3d747bffcefd04b`明确不接受，不能自动替换。
- 仅通过SSH别名`smartscan-server`核对可信主机身份后，目标服务器对PostgreSQL和五个SmartScan固定digest的匿名manifest请求均返回成功且摘要逐字一致。PostgreSQL为OCI image manifest，配置元数据证明`linux/amd64`、`USER 70:70`和PostgreSQL 17.12；未下载镜像层、未登录Registry或改变镜像缓存。
- 受限执行器仅运行`status`和`verify`，两者均通过：50 GiB完整物理预分配、ext4、label、约48.9 GiB可用空间、autoclear及systemd enabled/active保持正常。没有运行`create`、`recreate-empty`或`stop`。
- 8077仍由现有Nginx结构监听，未发现`/smartscan/`或18082既有代理；`127.0.0.1:18082`空闲且19081未使用。三张仓库外固定候选网络彼此独立，并与现场Docker IPAM、全部主机/策略/VPN可见路由和接口前缀无冲突。
- 共享盘在loop已分配后仍约有693 GiB可用，高于约528 GiB安全余量；inode、128逻辑CPU、约406 GiB当前可用内存、15分钟负载及现有容器健康状态均通过门禁。本轮未读取容器环境变量、Secret、业务数据或完整inspect，也未修改服务器、仓库外配置、Docker、Nginx或网络。
- 本地专项首次为`1 failed, 69 passed, 16 skipped`，原因是更新部署说明时把上游Alpine固定digest简写，触发来源可追溯契约；恢复完整digest后专项为`70 passed, 16 skipped`。全量Python为`550 passed, 23 skipped`、覆盖率`87.79%`，Ruff检查、177个Python文件格式、迁移漂移和差异空白检查均通过。跳过项仍为既有PostgreSQL/Docker/Linux执行器外部门禁，本轮真实受限执行器与Registry只读证据已单独记录。
- PR #87首个完整头`eaacece`的19项检查为16项成功、3项按PR规则跳过发布，失败与待运行均为0；API、Web、Android、iOS、容器、五镜像验证和可审计PostgreSQL门禁全部通过。自审确认没有服务器写入、敏感信息、精确内部网络或越权部署步骤进入提交。
- 用户已明确接受`2adbf4f`对应API、Worker、AI Gateway、Web和Ops五个固定digest为UAT候选，`OPS-001C`转为完成；接受不授权拉取或部署，后续digest不得自动替换。
- PR #84的`OPS-REG-003/003A`保留严格扫描失败证据且不合并：bookworm、trixie、当前17和Alpine官方原样候选均未通过。`OPS-REG-003B`固定以Alpine候选为构建起点，升级系统包、删除gosu并以`70:70`运行。
- 新门禁组合Trivy全量High/Critical、上游gosu发布制品逐字节核验、二进制govulncheck/符号证据、最终SBOM、精确VEX和数据库生命周期兼容性。VEX只允许声明`CVE-2025-68121`因最终组件不存在而不受影响，不能豁免其他发现。
- 本轮不连接或修改服务器，不拉取服务器镜像，不创建网络、Secret、迁移、容器或Nginx配置；PR验证通过前不发布GHCR镜像。
- 本地专项最终`42 passed`；全量Python`549 passed, 23 skipped`、覆盖率`87.79%`，Ruff检查、177个Python文件格式、迁移漂移、H5 JavaScript与`48 passed` Node单元测试、工作流YAML和差异空白检查通过。23项跳过仍是既有PostgreSQL/Docker及Linux执行器外部门禁；本机没有Docker/Bash，真实镜像构建、二进制审计、Compose解析和数据库生命周期测试由PR的Ubuntu Runner补证。
- PR #85首轮可审计PostgreSQL运行`44666113997`在gosu摘要与上游字节一致后失败：`govulncheck -json`输出是多个可缩进JSON对象连续组成的流，解析器错误地假设每行一个完整对象。现改用`JSONDecoder.raw_decode`逐对象解析并增加回归测试；未忽略任何发现、退出状态或符号证据，也未降低漏洞门禁。
- 第二轮`44666698352`的扫描门禁得到High/Critical为0，gosu二进制与上游1.20摘要一致；govulncheck只报告目标Go标准库模块版本，没有目标`crypto/tls`符号，`go tool nm`也未发现受影响符号。但数据库生命周期脚本在`chown 70:70`后由普通Runner执行`chmod`失败，而缺少`pipefail`的`tee`管道错误地让作业显示成功且证据文件为空。该绿灯按失败处理：改为受控Runner sudo设置/清理临时目录，显式`set -euo pipefail`，并要求非空证据和`result=passed`；未把假阳性计入验收。
- 第三轮`44667604147`证明假阳性已被阻断，但生命周期脚本在约2秒内无输出退出，现有日志不足以判断具体失败检查。新增不读取环境变量和容器inspect的阶段标识；失败时只输出阶段、行号、退出码和临时PostgreSQL容器末尾100行日志，继续失败关闭并避免记录密码。
- 第四轮`44668166767`由脱敏阶段证据定位到`run_smartscan_migrations`：Ops镜像已有`ENTRYPOINT ["python"]`，测试又重复传入`python`，实际形成`python python -m ...`。修正为只传`-m ... upgrade`；同时把PostgreSQL socket tmpfs固定为`uid/gid 70`和`mode=3775`，避免非root entrypoint对root拥有的socket目录产生权限警告。该修复不跳过迁移或放宽只读/tmpfs门禁。
- 第五轮`44668876577`在`wait_for_health`失败：测试只用`pg_isready`会误认Docker Official Image执行初始化脚本时的临时PostgreSQL进程，随后该临时进程按设计关闭，导致最终检查竞态失败。临时容器现增加与Compose一致的Docker healthcheck，并同时要求PID 1已经切换为最终`postgres`进程、健康状态为`healthy`且`pg_isready`成功；重启后复用同一严格检查，不以端口短暂可用代替最终服务健康。
- 第六轮`44669532896`已通过最终进程健康检查，随后在`run_smartscan_migrations`被SmartScan生产配置门禁拒绝：临时迁移容器未提供强密钥、手机号保护、超级管理员和OCR配置。验证脚本现于受控临时目录随机生成权限`0600`的迁移env文件，启用生产模式、禁用Mock并满足全部生产安全校验；文件随CI临时目录清理，固定秘密不会进入仓库、命令行或日志。迁移仍使用真实生产配置门禁，不降级到development。
- 第七轮`44670089211`已越过生产配置校验，但initdb夹具预先创建的UTF-8探针表触发了SmartScan对未知旧数据库基线的拒绝保护。initdb脚本改为执行无持久对象的UTF-8往返断言；空库完成真实迁移后才创建中文数据探针，随后继续验证重启、`pg_dump/pg_restore`和基础备份。旧库保护未被跳过或放宽。
- 第八轮可审计PostgreSQL运行`44670537202`成功：上游gosu与1.20发布制品逐字节一致，二进制govulncheck对`CVE-2025-68121`只有模块级命中且受影响`crypto/tls`符号为0；最终SBOM含47个组件且不含gosu，Trivy High/Critical、Critical和可修复High/Critical均为0。精确VEX绑定单一CVE、最终本地镜像摘要、源提交、证据摘要、复核日期、90天有效期及失效条件。UID/GID 70、UTF-8中文、initdb、生产配置空库迁移、最终健康、重启持久化、dump/restore、basebackup/verifybackup及只读根/tmpfs全部通过。该PR阶段不发布镜像；当时合并后固定digest仍待独立核验和用户接受，现已由`OPS-001D`完成。
- PR #85最终头`a561dde`的19项检查为16项成功、3项按PR规则跳过发布，失败和待运行均为0；中文squash合并提交为`264520c`。主线运行`44673210889`成功发布`ghcr.io/j4meshub/smartscan-postgres@sha256:94758173bbe1975014751a2e2855a22e0e554e8df996e4d6303bcf386cdae6d0`，同提交的CI与容器供应链运行也全部成功。
- 发布证据再次确认：来源提交为完整`264520cc451f144166e2e77e8dee79eef8b142d5`，上游固定digest为`526f86...d84f32`，最终SBOM含47个组件且不含gosu，Trivy High/Critical为0，发布VEX精确绑定最终GHCR digest，SLSA attestation为1条，全部数据库生命周期标记为`passed`。发布当时匿名manifest已返回HTTP 200且没有修改Package可见性；现用户接受与服务器核验均完成，镜像仍未拉取或部署。
- PR #84已留下中文替代说明并关闭，`merged=false`；其官方原样镜像扫描失败证据继续保留，关闭不表示曾经通过。

- 用户已接受OPS-001B存储验收：`recreate-empty`一次成功，两次独立`verify`通过；50 GiB后备文件完整物理预分配且不再稀疏，ext4、label、reserved block、`rw,nosuid,nodev,noatime`、唯一loop、autoclear、systemd和共享盘安全余量全部通过。SmartScan应用从未启动，没有触碰其他服务或项目；原始服务器输出和真实loop设备名不进入仓库。
- 历史Docker Hub阻塞仍保留为供应链背景，但已由可审计GHCR PostgreSQL候选解除UAT镜像获取前置条件；目标服务器已完成该GHCR固定digest的匿名manifest与`linux/amd64`核验。此结论不授权拉取或部署。
- 主线提交`2adbf4f3a000a0fc57aa76b1bff0faa5b99b2697`的容器供应链运行`44488695512`成功。五个公开GHCR OCI index从目标服务器匿名查询均返回HTTP 200、digest完全一致并包含`linux/amd64`；服务器未登录或拉取镜像。
- 五个镜像的OCI配置revision均为完整`2adbf4f`，SPDX 2.3 SBOM和SLSA provenance逐一存在且主体digest/源提交一致。Trivy以`ignore-unfixed: true`扫描High/Critical并成功，日志显示被扫描目标为Clean，因此可修复High/Critical为0；不把不可修复项误记为已证明不存在。
- Web的`/smartscan/`与`/smartscan/api`实现、单元测试和Chromium E2E通过；Ops来源提交包含loop计划/证据、只读根文件系统、有界tmpfs、50/48 GiB预算、8 vCPU/16 GiB整栈和UAT Compose校验。五个精确候选见`2ADBF4F_CONTAINER_VERIFICATION.md`，在用户接受前不得自动替换现有仓库外配置。
- Docker Hub阻塞改由独立`OPS-REG-003`处理：GitHub Actions按Docker Official Image固定digest复制完整多平台manifest到公开GHCR，并保留上游digest、`17` tag对应、平台、SBOM、漏洞和自定义in-toto映射；不得伪造为SmartScan构建或Docker官方签名。
- 仓库专项最终为`49 passed, 16 skipped`，全量Python为`539 passed, 23 skipped`、覆盖率87.79%；Ruff检查、175个Python文件格式、迁移漂移和差异空白检查通过。23项跳过为既有7项外部门禁及16项Linux执行器动态测试；后者已由PR #82 Ubuntu门禁补证。本工作包没有业务API、数据库或客户端协议变更。

以下保留OPS-001B的完成证据：

- 2026-11-19现场执行`create`返回成功并曾通过内部验证，稍后独立`verify`以`reason=backing_sparse`失败；逻辑大小仍为50 GiB，ext4、`smartscan-uat` label、`rw,nosuid,nodev,noatime`、autoclear及systemd enabled/active均正常，文件系统可用约48.899 GiB且应用从未启动。现场保持挂载，未执行`stop`、删除、重格式化或其他越界操作。
- 根因按现场证据定为ext4格式化兼容：原`-E nodiscard`仍保留lazy inode table和lazy journal初始化，首次挂载后的后台初始化会使底层完整预分配文件重新出现空洞。OPS-001B固定增加`lazy_itable_init=0,lazy_journal_init=0`，不降低`backing_sparse`门禁、不允许稀疏文件，也不缩小50 GiB目标。
- 新增`recreate-empty`设计：只允许固定后备文件确为50 GiB且稀疏、固定挂载/loop/ext4/label/systemd全部正确、权限正确、除空`lost+found`外无任何内容且共享盘余量仍充足时执行；停止固定mount并确认loop释放后，只重建固定空UAT后备文件，再完整验证。任何业务文件或异常立即失败关闭。
- OPS-001A已由PR #81合并并由用户人工安装；本工作包是现场新证据触发的兼容修复，不是原任务遗漏。本轮不连接服务器，不授权真实重建，也不触碰Docker、网络、Secret、迁移、容器或Nginx。
- 本地专项为`19 passed, 16 skipped`，其中16项需要Linux Bash/`visudo`，由GitHub Ubuntu Runner补证。全量回归首次仅1项失败，原因是旧文档契约仍要求“待授权、未执行”，与已经发生的loop创建事实冲突；测试改为要求“loop已创建但应用未部署”、`backing_sparse`和`recreate-empty`失败关闭证据，没有恢复失效描述或放宽安全门禁。修复后全量`538 passed, 23 skipped`、覆盖率87.79%，Ruff检查、175个Python文件格式、迁移漂移和差异空白检查通过；23项跳过为既有7项外部门禁及新增16项Linux执行器门禁。

以下保留OPS-001A的完成证据：

- 新增计划安装到`/usr/local/libexec/smartscan/smartscan-uat-loop-storage`的root执行器，只接受无额外参数的`create/verify/status/stop`；固定目标主机、`SUDO_USER`、`SUDO_COMMAND`、后备文件、挂载点、50 GiB大小和systemd单元，拒绝任意资源参数及通用命令。
- sudoers模板只列四个精确命令参数，不授予`sudo bash`、`sudo sh`、通配符、额外参数或通用`systemctl`；安装前人工核对执行器SHA-256，安装后由root拥有且普通用户不可写。执行器运行时继续核对自身安装路径/权限以及mount单元固定摘要。
- `create`只允许全新状态或已经完整验证的SmartScan文件系统；预分配前重新计算15%/200 GiB共享盘余量。`verify`检查50 GiB非稀疏、ext4、label、reserved block、至少48 GiB可用、挂载参数、唯一loop映射和autoclear；`stop`保留后备文件；`status`只输出脱敏状态。
- 新增一次性人工安装说明：共同使用人在自己的SSH终端审核文件、摘要和sudoers后输入密码安装，AI不得请求、读取、保存或传递sudo密码。本工作包不连接服务器，也不授权loop创建、Docker、Nginx、网络、Secret、数据库、迁移或应用部署。
- 2026-11-19最终只读预检已经在本工作包之前完成：50 GiB后仍高于共享盘安全线约214.86 GiB，三张候选网络无冲突、18082空闲、8077结构未变；五个`1b93e23` GHCR digest匿名核验成功。服务器访问`auth.docker.io`超时，PostgreSQL manifest未完成服务器侧核验，继续独立阻塞完整应用部署。
- Windows本地专项最终为`46 passed, 7 skipped`；7项跳过是需要Linux Bash/`visudo`的语法和真实状态机测试，已由GitHub Ubuntu Runner覆盖。首次全量回归出现24项UAT配置失败，根因是Windows `core.autocrlf`让CI夹具的原始字节摘要与仓库LF摘要不一致；没有放宽生产校验，只在`ci_fixture`模式规范CRLF为LF，并为执行器、sudoers、mount模板和loop证据夹具固定LF。修复后全量`536 passed, 14 skipped`、覆盖率87.79%，Ruff检查、175个Python文件格式、迁移漂移和差异空白检查通过；其中14项为既有7项外部门禁加新增7项Linux门禁。
- PR #81首轮Ubuntu API作业执行了Windows跳过的门禁，发现Runner的sudo构建不支持命令digest语法、`!set_home`选项不可用，且测试路径替换会递归替换临时目录。未跳过或放宽四命令边界：sudoers改为平台支持的四组精确命令，执行器SHA继续用于人工安装核验并依靠root所有权防篡改；测试改为单次路径替换。
- 第二轮Ubuntu API作业中`visudo`及其余动态门禁通过，仅幂等创建测试发现`umask 077`下由`install -d`隐式创建的SmartScan父目录可能为0700，而执行器契约要求0755。修复为显式先以root/0755创建并校验固定父目录，再创建挂载点；未降低权限或跳过测试。
- 最终头提交`bddc55e`的PR CI运行`44473946418`与分支CI运行`44473939617`中API、Web、Android、iOS和容器作业全部成功；容器供应链运行`44473946447`的五个镜像验证全部成功，PR场景的发布与清单汇总按设计跳过。Ubuntu API作业实际执行并通过Bash语法、`visudo`、幂等、异常对象、空间不足、模板摘要不符、停止保留数据和参数注入测试。

以下保留PR #80已经完成的loop/只读容器仓库证据；其中“等待Actions”和旧分支描述已由上方当前断点取代：

- UAT不再使用project quota，改为完整预分配、非稀疏的50 GiB专用后备文件，ext4 reserved block为0，由依赖`/mnt/data`的systemd mount单元以`loop,nodev,nosuid,noatime`挂载；不改`/etc/fstab`、共享盘挂载或现有loop对象。
- 50 GiB纠正为数据库/WAL 12 GiB、业务文件32 GiB、OCR模型4 GiB、ext4元数据与运行余量2 GiB。前3项数据预算为48 GiB；实际可用不足时只下调业务预算。Docker镜像和位于共享Docker根目录的`10m×3`日志不计入loop，八容器日志理论上限约240 MiB。
- Compose八个服务根文件系统只读，所有tmpfs精确限额；PostgreSQL socket从named volume改为16 MiB tmpfs，只有数据目录持久写入loop。校验器拒绝稀疏/错误大小、挂载或autoclear错误、数据预算超限、日志无轮转、无界可写层和缺少systemd依赖/回滚。
- `f38dd4f`五个GHCR镜像均核对来源提交、`linux/amd64`、SBOM和漏洞门禁；Web支持`/smartscan/api`，Ops支持资源确认1.2，但缺本次loop证据和只读/tmpfs契约，故保持未接受、禁止部署。精确digest见`F38DD4F_CONTAINER_VERIFICATION.md`。
- PostgreSQL固定digest已由用户接受为拟部署候选；本轮未拉取，部署窗口仍须核对RepoDigest、平台、17版本和实际UID/GID。
- 已增加仅供评审的systemd单元、loop创建后证据schema、计划/证据校验器、精确创建/验证/停止/回滚草案和授权清单；本轮未连接服务器、未使用sudo，也未创建任何服务器对象。
- 当前本地门禁：OPS-001/loop专项`63 passed`；全量Python`533 passed, 7 skipped`、覆盖率87.79%；Ruff检查和174个Python文件格式、迁移漂移、H5语法、Node单元`48 passed`、Chromium子路径E2E`9 passed`及差异空白检查通过。首次全量回归仅1项失败，原因是文档测试要求保留“新主线镜像不得自动替换”原文；补回明确门禁后全量通过，没有放宽行为。7项跳过仍是既有PostgreSQL/Docker外部环境门禁。本机无Docker CLI，Compose真实解析留给PR容器CI补证。

- 公司没有专职运维；用户作为共享服务器共同使用人，有权确认SmartScan网络、端口、目录和资源。仓库已将外部运维审批替换为共同使用人确认，同时保留现场冲突检查、参数记录、验证和回滚。
- OPS-000完成条件重新定版：2026-11-17现场预检、2026-11-18的8077/18082只读复核、共同使用人资源决策、失败关闭确认模板和自动测试全部完成后即为完成；部署当天状态变化由OPS-001重新采集，不再反向阻塞OPS-000。
- UAT入口固定为8077的`/smartscan/`，外部API为`/smartscan/api/v1/...`，上游仅`127.0.0.1:18082`。PostgreSQL、Worker和AI Gateway不发布端口，不申请19081。仓库新增只含SmartScan路径的Nginx include模板，但本工作包不安装或reload。
- UAT改为50 GiB硬上限、整栈8 vCPU/16 GiB；初期生产改为100 GiB和整栈8 vCPU/16 GiB。新增部署级70%提示、85%受控清理建议和95%停止写入保护；保留共享盘15%或200 GiB安全余量。
- UAT不要求Alertmanager、Node Exporter、独立指标端口或异机备份。应用健康和指标继续保留；监控可选现有Prometheus/Grafana或有记录的人工检查。UAT数据允许丢弃和重建，Compose已移除无异机目标的WAL归档。
- H5新增基路径解析：非本机部署从`document.baseURI`推导同路径`api`，本机一键试用继续使用`http://localhost:8000`。静态资源仍为相对路径，Hash路由不需要API或FastAPI `root_path`改动。
- 首轮专项测试发现1项失败，原因是测试仍匹配旧“资源审批”错误文案；更新为“资源确认”后重跑通过。最终专项为治理/UAT/预检/容量`56 passed`、H5 Node单元`48 passed`、Chromium E2E`9 passed`；全量Python`512 passed, 7 skipped`、覆盖率87.79%，Ruff、171个Python文件格式、迁移漂移、JavaScript语法和差异空白检查通过。7项跳过仍是既有PostgreSQL/Docker外部环境门禁。本机无Docker CLI，UAT Compose动态解析由PR容器CI补证。
- GOV-005 首个中文提交为`f58ee9a`，已推送并创建 [PR #77](https://github.com/j4meshub/SmartScan/pull/77)。GitHub Actions 必须以最终代码头全部通过后才能把本工作包标记为完成。
- PR #77 代码头`7e26283`的push常规CI`44264887308`与PR常规CI`44264897160`均完成API、Web、Android、固定Xcode 16.4 iOS Simulator和容器五项检查；容器作业实际解析开发、UAT、staging、监控及备份Compose，并执行既有容器集成门禁。PR镜像运行`44264897129`的API、Worker、AI Gateway、Web和Ops五项验证全部通过，发布与中文镜像清单步骤按PR规则跳过，没有生成、发布或替换UAT候选镜像。
- PR #77合并后的最终一致性复核发现`POC-006`仍引用已完成的OPS-000审批和不再阻塞基础UAT的OPS-003完整监控接入；最小修复 [PR #78](https://github.com/j4meshub/SmartScan/pull/78) 将依赖改为OPS-001基础UAT与OPS-005共租户窗口，并增加活动计划回归断言。该残留是文档依赖错误，不影响已验证的UAT模板、代码或服务器状态。

## 历史证据摘要

以下条目按发生时状态保留。涉及100/500 GiB、19081、外部运维审批、强制HTTPS/监控/异机备份的旧断点已由D-085取代，不是当前执行门禁。

- 用户已完成 SSH 别名、可信主机密钥和 ssh-agent 配置，并授权仅对 `smartscan-server` 执行不使用 `sudo` 的只读预检。2026-11-17 现场身份复核为目标主机、预期登录用户和普通用户 UID 1000，当前用户具备 Docker 只读权限；没有读取私钥、口令、Secret、容器环境或业务数据。
- 只读快照覆盖 Ubuntu/内核、CPU/内存/Swap、磁盘/inode、Docker 版本与 83 个容器状态、27 个网络的固定 IPAM和 67 个端点、路由/策略路由/接口/监听及监控组件。原始快照只保存在本机临时目录，SHA-256 为 `62f23cae8e1e6f410719a9f1dbfbb8f9c39d841307f0948a75a6890a8e42430f`，未进入仓库。
- 与 2026-10-12 历史快照相比，运行容器仍为 57、网络仍为 27，停止容器由 38 减至 26；根盘使用率从 73%升至 81%，`/mnt/data` 从 63%升至 77%。UAT 100 GiB 分配后仍满足 15%/200 GiB保留线，生产 500 GiB 当前不满足，因此生产存储申请需扩容或重评。
- 仓库外生成三张互不重叠 `/28` 网络候选和回环高位端口候选，候选文件 SHA-256 为 `149795180c8c9fcdf52b84cd8c42a15a0c78686b8211a48d7b84c8279cf65e28`。原示例端口 `18081` 已被占用；候选仍必须由公司 IPAM、VPN/路由和端口负责人审批，不能凭本机未冲突自行使用。
- 现场检测到 Prometheus、Grafana，但未检测到本机 Alertmanager 或 Node Exporter。预检审批模型已增加 `local`/`external` 告警模式、告警工单和主机指标来源引用；这不是自动放宽，缺少外部工单时仍失败关闭，未经批准不得部署新的主机代理。
- 目标服务器对 GHCR 的 DNS 与 TLS 1.3 验证成功；主线 `0961cc3` 的 API、Worker、AI Gateway、Web、Ops 五个公开 digest 均通过匿名 `HEAD manifest` 返回 200 且响应 digest 一致。没有 `docker login`、`docker pull` 或镜像缓存变化，镜像接受不构成部署授权。
- 首次现场采集发现 GNU `df` 不允许把 `-P/-T/-i` 与 `--output` 组合；修正为显式输出字段并新增回归断言。网络归一化同时增加端点计数，不保存容器环境、挂载、Secret 或完整 inspect。详见 `docs/OPS000_PREFLIGHT_REPORT_20261117.md`。
- 本轮本地门禁最终通过：OPS-000 专项 `19 passed`；全量 Python `503 passed, 7 skipped`，应用代码覆盖率 `87.79%`；Ruff、170 个 Python 文件格式、迁移漂移和差异空白检查通过。7 项跳过仍是既有 PostgreSQL/Docker 外部环境门禁，没有把现场审批或部署标记为通过。
- PR #75 已中文 squash 合并为 `0961cc3`；主线常规 CI `43181981415` 与容器供应链 `43181981447` 均成功，后者发布了本轮已接受的五个新 digest。此前“等待 PR #75 合并”和“新 Ops digest 未确认”的断点已经失效并完成纠正。

- GOV-004 已由 [PR #73](https://github.com/j4meshub/SmartScan/pull/73) 中文 squash 合并为 `6faebee`；GitHub 是唯一 SCM，原 GitLab 流水线已删除，提交身份和历史未修改。
- OPS-REG-002 已由 [PR #74](https://github.com/j4meshub/SmartScan/pull/74) 中文 squash 合并为 `0be3225`。主线容器供应链运行 `42991426483` 成功发布 API、Worker、AI Gateway、Web 和 Ops 五个镜像，常规主线 CI `42991426472` 的 API、Web、Android、固定 Xcode 16.4 iOS Simulator和容器检查全部通过。
- 五个 GHCR Package 的初始 OCI 来源与提交标签已核对；2026-11-12 接受的首批 digest 已被主线 `0961cc3` 的 2026-11-17 UAT 候选基线取代。两次公开状态都不授权服务器自动部署。
- OPS-001 新增 `smartscan-uat` 独立 Compose：数据只允许位于 `/mnt/data/smartscan/uat`，三张网络显式使用审批 CIDR/网关，全部服务禁用自动重启并设置 CPU、内存、PID 与日志轮转限制；迁移使用固定 Ops 镜像，AI 保持显式 Profile。
- 新校验器把部署参数绑定到仓库外 OPS-000 资源审批和脱敏证据摘要，拒绝自动网段、审批不一致、80/443、旧 `/srv` 路径、错误 GHCR 仓库、可变镜像、现场构建、重复 Node Exporter、宿主机敏感挂载和超配。CI 夹具不代表真实主机通过。
- OPS-001 专项首次 `13 passed, 1 failed`：失败用例没有实际破坏 Compose 网段字段，同时直接脚本执行的导入路径不兼容；修正测试变异和脚本导入并增加公网监听拒绝用例后，专项 `15 passed`、关联回归 `57 passed, 1 skipped`。全量 Python `502 passed, 7 skipped`、覆盖率 `87.79%`，Ruff、170 个 Python 文件格式、迁移漂移和差异空白检查均通过。PR #75 合并后，新 Ops digest 已完成供应链门禁和用户接受，但仍未获准在服务器执行。
- PR #75 代码头 `b18faf8` 的常规 CI `43177827990` 与容器供应链 `43177827931` 均通过；中文 squash 合并为 `0961cc3` 后，主线常规 CI `43181981415` 与发布运行 `43181981447` 再次成功。

- GitHub 保持唯一代码仓库与版本事实来源；不新增公司 remote、不修改当前提交身份、不重写历史。原 `OPS-REG-001` 明确放弃并由 `OPS-REG-002` 替代，公司 GitLab 导入移入稳定版本后的 `SCM-001`，不再是当前依赖。
- Android 正式分发自动化延期到稳定版本后重新选型；APK 签名、版本递增、上一稳定版本、签名更新清单和保守回滚的通用安全能力继续保留。
- AI-013 已由 [PR #72](https://github.com/j4meshub/SmartScan/pull/72) 中文 squash 合并为 `84913a7`；仓库实现与代码头 CI 已完成，公司真实 Provider 的协议、删除/过期、费用、延迟和数据政策仍保持人工门禁。
- 已删除根 GitLab 流水线和 Android 发布模板；Android 草稿校验不再依赖托管平台文件，通用实包、签名、版本和频道校验保持不变。专项 `15 passed`，Ruff 与 166 个 Python 文件格式检查通过；全量 Python `482 passed, 7 skipped`，覆盖率 `87.79%`，差异空白检查通过。远程仓库仍只有 GitHub `origin`，未修改 Git 身份或历史。
- PR #73 首个代码头 `21f6055` 的 push 工作流 `42979913872` 与 PR 工作流 `42980180718` 中，API、Web、Android、固定 Xcode 16.4 iOS Simulator 和容器共 10 项全部通过；该证据不代表 GHCR 已发布，也不解除 OPS-000 真实宿主机门禁。

- AI 网关新增 `inline_data_url`、`multipart`、`files_api` 和兼容 `signed_url` 四种部署级传输模式；默认主动模式不把 SmartScan 媒体 URL 或授权令牌发送给 Provider，公司 Provider 失败时不会自动切换外部供应商。
- 新增不公开的内部媒体客户端与 `/v1/internal/ai-media`：使用部署级 Bearer Token 加单页授权，拒绝重定向，并再次校验 MIME、大小和 SHA-256。共享 Nginx 对该路径固定返回 `404`。
- Files API 使用固定 `/files` 上传和删除路径，业务请求使用受限文件 ID；成功或业务请求失败都会在 `finally` 删除临时文件，删除失败使调用失败，证据不保存远端文件 ID。上传响应无法取得文件 ID时仍需由真实 Provider 的过期政策兜底并人工验收。
- 本机一键试用默认真实模式改用 `inline_data_url`，旧配置只有显式媒体基址时兼容推断为 `signed_url`；Key 继续只进入 AI 网关进程。UAT Compose 已补充内部媒体地址和 API 健康依赖。
- 当前本地门禁通过：Ruff 检查与 166 个 Python 文件格式、迁移漂移和差异空白检查通过；主动上传、Provider 注册、网络安全、可靠性、安全媒体、通用文档、本机试用及 UAT 配置专项 `153 passed, 1 skipped`；全量 Python `482 passed, 7 skipped`，覆盖率 `87.79%`。首次全量回归有 1 项失败：新增测试直接调用完整生产校验但未提供与本工作包无关的生产 Secret；移除错误夹具后相关 40 项及原全量命令通过，没有跳过测试或放宽安全断言。本机没有 Docker CLI，Compose 动态解析和镜像构建留给 PR 容器 CI 补证。
- PR #72 代码头 `bc3797a` 的 push 工作流 `42763761963` 与 PR 工作流 `42763767674` 中，API、Web、Android、固定 Xcode 16.4 iOS Simulator 和容器共 10 项全部通过；两套容器作业均解析开发/UAT Compose 并实际构建 AI Gateway 与专用 Worker 镜像。该证据不解除公司真实 Provider 与 AI-012 人工门禁。
- `OPS-000` 已由 [PR #71](https://github.com/j4meshub/SmartScan/pull/71) 中文 squash 合并为 `1980408`；最终代码头两套 API、Web、Android、固定 Xcode 16.4 iOS Simulator 和容器共 10 项 CI 全部通过。真实主机快照、资源审批与人工复核未取得，工作包继续保持“等待人工验收”。

- `GOV-003` 已由 [PR #70](https://github.com/j4meshub/SmartScan/pull/70) 中文 squash 合并为 `b5fc592`；最终代码头的 push 与 PR 工作流中，API、Web、Android、固定 Xcode 16.4 iOS Simulator 和容器共 10 项全部通过。
- 新增 `tools/shared_host_preflight.py`：现场采集仅执行固定只读命令，裁剪 Docker 容器和网络信息，不读取容器环境、挂载内容或 Secret；原始快照必须写入新的绝对路径，使用 `0600` 权限且拒绝覆盖。
- 离线校验要求 24 小时内快照、匹配主机、三组固定私有 CIDR/网关、全部 Docker IPAM/主机路由/公司保留网段无重叠、端口与绑定地址可用、`/mnt/data/smartscan/uat` 配额及容量/inode余量、CPU/内存/15 分钟负载余量、内部 HTTPS、Prometheus/Grafana、经审批的本机或外部告警链路、主机指标来源和异机备份引用。
- 新增失败关闭资源审批模板；模板保留显式占位、端口 `0` 和未确认硬限制，不能被误用为可部署配置。真实 CIDR、端口、域名、审批人和端点继续只存在于仓库外证据，不进入公开仓库或 PR。
- 校验输出只包含输入 SHA-256、时间、环境、项目名和检查项，不包含 CIDR、域名或端口。自动化通过只能证明规则可运行，不能替代公司运维在真实宿主机采集、审批和人工复核。
- OPS-000 最终本地门禁通过：Ruff 检查、164 个 Python 文件格式检查、迁移漂移和差异空白检查通过；专项 `18 passed`，全量 Python `471 passed, 7 skipped`，覆盖率 `87.81%`。首次定向失败源于测试夹具中的广域保留网段覆盖合法网络，修正夹具后重跑通过；没有降低校验规则。
- OPS-000 首个中文提交为 `433e5e4`，已推送并创建 [PR #71](https://github.com/j4meshub/SmartScan/pull/71)；GitHub Actions 证据如下，真实宿主机现场门禁仍保持未通过。
- PR #71 代码头 `fb29291` 的 push 工作流 `42753053080` 与 PR 工作流 `42753046403` 中，API、Web、Android、固定 Xcode 16.4 iOS Simulator 和容器共 10 项全部通过；本证据不解除真实宿主机、资源审批或备份端点门禁。

- `IOS-AI-001` 已由 [PR #68](https://github.com/j4meshub/SmartScan/pull/68) 合并到主线，中文 squash 提交为 `a15b78e`；最终 push `39819386309` 与 PR `39819397176` 的 API、Web、Android、固定 Xcode 16.4 iOS Simulator 和容器共十项全部通过。
- 此前已复核的 M8 外部门禁仍成立：`AI-010` 依赖固定数据集阻塞的 `EXAM-002/003`，`AI-011` 依赖 BOOK-002 真实书籍固定集和真机门禁；`AI-012` 现在还增加 `AI-013` 公司 Provider 主动上传依赖。`AI-013` 与共享主机仓库适配可以在固定数据集到位前继续推进。
- 新增 `M8_AI_EXTERNAL_GATES.md`，固定试卷、扫书、七类 AI 评估、真实 Provider 和三端导出的输入、证据与解锁顺序。Mock、合成样本、静态检查和模拟器不能替代真实质量、费用、隐私或真机门禁。

- iOS 已在既有 `URLSessionSmartScanAPI`、`WorkspaceRepository`、`WorkspaceStore` 和 SwiftUI 项目工作区接入能力查询、项目开关、页面候选创建/列表及接受/放弃；请求继续复用 Bearer/设备会话，不直连内部网关，也不保存 Provider Key 或部署连接信息。
- 客户端只解析分类、方向、标题、页码、公式、表格和版面文字；最多 40 个复杂块、每表 200 个单元格、每条 512 字符，非法置信度和未知类型不会进入 UI。响应中的 `provider_id`、`model`、`evidence` 等部署字段由解码模型直接忽略。
- SwiftUI 固定展示数据传输说明，用户同意后才可开启项目 AI；支持通用建议/复杂 OCR、运行态轮询、候选置信度、接受/放弃、过期禁用及来源基础版本回看。Mock 持续显示“模拟 AI”，复杂 OCR 明确不修改图片像素，AI 错误与基础编辑/导出状态隔离。
- 新增接口、仓储输入边界、候选收敛、状态纯函数与幂等键 XCTest；中英文资源同步补齐。Windows 本机发布草稿校验、iOS 仓库专项 `21 passed` 与差异空白检查通过；真实 Swift 编译和 XCTest 使用 GitHub 固定 Xcode 16.4 macOS Runner。
- 最初 push `39814804619` 在 GitHub Actions 服务退化期间长期无 Runner 后因代码头更新取消。首个完整 PR 运行 `39816054595` 已成功编译全部新增 Swift，但幂等键测试发现 `CharacterSet.alphanumerics` 会把中文保留到 HTTP 请求头；没有放宽断言，而是把允许集改为显式 ASCII 字母、数字和 `_.:-`。修复提交 `5bea9b1` 的 push `39817688932` 与 PR `39817698321` 两套 API/Web/Android/iOS/容器共十项检查全部通过。
- AND-AI-001 已由 [PR #67](https://github.com/j4meshub/SmartScan/pull/67) 合并到主线，中文 squash 提交为 `449b4ac`；最终 push `39808869360` 五项通过，PR 运行 `39808877949` 在重新执行受影响的 iOS 作业后五项全部通过。

- Android `SmartScanApi` 新增能力、项目设置、页面候选创建/列表和接受/放弃接口；版本化页面下载支持来源基础版本只读预览。所有请求继续复用现有 Bearer/设备头拦截器，移动端不建立或保存部署连接配置。
- 仓储把不可信候选收敛为分类、方向、标题、页码、公式、表格和版面七类有限字段，最多读取 40 个复杂块、每表 200 个单元格、每条 512 字符。网络 DTO 不解析部署证据；UI 在不确定网络失败后复用同一幂等键，成功后才轮换。
- Compose 项目工作区先展示固定传输说明，用户显式同意后才开启；支持通用建议/复杂 OCR、运行态轮询、候选对比、接受/放弃、过期禁用和基础/当前版本切换。模拟模式持续标注，复杂 OCR 明确不修改像素；AI 不可用只影响面板，已开启项目仍可关闭，基础编辑/导出保持可用。
- 新增网络契约、仓储边界、工作区纯状态与 Robolectric Compose UI 测试；双语资源 XML、Android 发布配置和差异空白检查通过。本机没有 JDK、Gradle 或 Android SDK，首个 push `39798801780` 通过 GitHub 固定工具链发现新增字段插入构造参数中间的源兼容失败；将字段移至末尾后，运行 `39799346910` 的 Android 单元测试、应用编译、Lint 与无密钥 Release 构建通过。
- UI 测试首轮用普通测试线程变量观察回调，在运行 `39801949016`、`39802790442` 中失败；改成 Compose 可观察状态后进一步确认底部按钮虽在语义树中但被固定测试视口裁剪。最终测试夹具复现真实页面滚动容器，点击前滚入视口，并修正当前 Compose 版本的成员扩展导入兼容；运行 `39806456299` 的 Android 全门禁通过。分支重放到最新 `main` 后，PR #67 运行 `39807710368` 的五项检查全部通过，没有删除 UI 交互断言或放宽业务门禁。
- AI-009 的 PR #66 曾因 GitHub Actions 状态回写事故保持 `unstable`；实际作业成功且保护状态恢复为 `clean` 后才合并，中文 squash 提交为 `744334b`。AND-AI-001 随后用 `rebase --onto` 只重放自身提交，并以 `--force-with-lease` 更新远端，未绕过保护规则。

- AI-009 已让专用 AI Worker 消费 `complex_ocr` 的 `ocr_formula`，请求公式、表格和版面三类块并使用 4096 输出上限；仍复用稳定子任务 ID、内部检查点、安全媒体、租约重试和失败降级。候选完成前后均不修改页面或导出。
- 用户接受仍绑定当前活动版本的候选时，API 会再次校验结构化块，把归一化坐标映射到源图片像素并写入版本绑定 OCR 详情；PDF 仅在此后采用文字层。专项验证活动版本、`PageResult` 数量及图片 SHA-256 全部不变，非法存储候选返回 `422` 且不修改页面。
- H5 增加通用建议/公式与复杂版面 OCR 类型选择，按类型隔离当前候选，并展示长度受限的公式、表格和版面文字；中英文、键盘名称、Provider 字段隐藏和 axe 继续受测试保护。本机 Mock 返回明确含“模拟”标识的三类可重复块，不读取媒体或计入真实验收。
- 本机一键试用实际启动 API、AI 网关、AI Worker、CPU Worker 和 H5，在固定 `demo` 账号下完成“项目授权→Mock `complex_ocr`→公式/表格/版面候选→接受→PDF 文字层导出”；证据为 `execution_mode=mock`、三类块齐全、活动图片版本不变、OCR `ready`、导出采用一页文字层。随后停止全部五个托管进程并保留隔离数据。
- 完整本地门禁通过：Ruff 与 162 个 Python 文件格式、iOS/Android 发布草稿、两套 AI Schema、OpenAPI 当前/上一代兼容、迁移漂移、H5/管理后台 JavaScript 语法和差异空白均通过；Python `453 passed, 7 skipped`、覆盖率 `87.81%`，H5 单元 `45 passed`，Chromium E2E/axe `8 passed`。一次联合回归先因误写不存在的 `tests/test_ai_media_security.py` 而未收集测试，纠正为实际 `tests/test_ai_secure_media.py` 后相关 `160 passed`；7 项跳过仍是既有 PostgreSQL/Docker/真实主机外部门禁。
- 代码提交 `0d601d5` 的 PR 工作流 `39792248750` 已完成 API、Web、Android、固定 Xcode 16.4 iOS Simulator 和容器五项检查，全部通过。重复 push 工作流 `39792163156` 的 API/Web/Android/容器通过，iOS 每个内部步骤均成功但 Check Run 汇总较晚收敛；没有用该重复运行替代 PR 五项门禁。当前证据提交只更新中文状态文档，仍需在同一 PR 完成 CI 后合并。

- H5-AI-001 已由 [PR #64](https://github.com/j4meshub/SmartScan/pull/64) 合并到主线，中文 squash 提交为 `725e0ad`；最终 push `39773633246` 与 PR `39773639990` 的 API、Web、Android、固定 Xcode 16.4 iOS Simulator 和容器共 10 项全部通过。
- DEVX-002 将既有中文启动器扩展为一次启动 API、AI 网关、AI Worker、CPU Worker 和 H5。默认 Provider 是不读取媒体、不访问外网的确定性 Mock，七类任务都通过现有结构化结果校验；能力接口、H5 双语徽标和持久化证据明确区分 `mock` 与 `provider`，生产环境禁止 Mock。
- 可选真实模式从被 Git 忽略的 `.smartscan-trial/ai-provider.local.json` 读取 OpenAI Chat/Responses 配置。启动器拒绝非 HTTPS/IP 地址、未知字段、过宽或非受控私网；Key 只注入 AI 网关进程，不写入运行配置、状态、日志或客户端。该工作包当时仍把签名 HTTPS 媒体可达性作为门禁，现已由 AI-013 的默认主动上传取代。
- 真实本机编排确认五个托管角色均运行，并使用自动创建的 `demo` 账号完成“项目授权→Mock AI 候选→用户接受”；候选证据为 `mock`。停止命令关闭全部五个角色并保留试用数据。专项 Python/OpenAPI `136 passed`；最终仓库级 Python `450 passed, 7 skipped`、覆盖率 `87.82%`，H5 单元 `44 passed`，Chromium E2E/axe `7 passed`；Ruff、162 个 Python 文件格式、迁移漂移、OpenAPI 当前/上一代兼容、两套 AI Schema、H5/管理后台 JavaScript 语法和差异空白均通过。首次全量回归只因 AI 网关健康响应新增脱敏 `execution_mode` 而旧精确字典断言失败，补齐契约断言后原命令全量通过；7 项跳过仍为既有 PostgreSQL/Docker/真实主机外部门禁。
- DEVX-002 代码提交为 `b2696c0`。首次 push `39779325414` 的 API/Web/Android/容器成功，但 iOS Simulator 长时间不收敛；同提交 PR `39779395427` 五项全部成功。取消请求同样未及时收敛后，强制取消旧 push，并以中文空提交 `59fe5e6` 原样重触发，没有修改或跳过测试。新代码头 push `39781073863` 与 PR `39781082752` 的 API、Web、Android、固定 Xcode 16.4 iOS Simulator 和容器共 10 项全部通过。

- AI-008 已由 [PR #63](https://github.com/j4meshub/SmartScan/pull/63) 合并到主线，中文 squash 提交为 `5ebee7f`；最终 push `39768108559` 与 PR `39768115196` 的 API、Web、Android、固定 Xcode 16.4 iOS Simulator 和容器共 10 项全部通过。
- H5 项目工作区新增固定传输说明与项目级 AI 开关；能力未配置时不能开启或发起建议，但页面编辑、基础预览和导出保持可用。每次建议使用安全随机幂等键并绑定当前活动页面版本，页面切换后只展示同页状态。
- 分类、方向、标题和页码候选以业务字段和置信度对比，不读取或显示 Provider ID、模型、URL 或 Key。用户可以接受或放弃仍有效的候选；接受导致确定性旋转生成新版本时，可在来源基础版本和当前版本之间只读回看，不把普通文档伪装成 AI 图像。
- H5 中英文词条、键盘焦点、ARIA 状态区和移动端布局已补齐。本地 `node --check` 通过，H5 单元测试 `44 passed`；Chromium E2E/axe `6 passed`，覆盖授权、建议、候选对比、接受、放弃、基础版本回看和 AI 不可用降级。仓库级 Python `431 passed, 7 skipped`、覆盖率 `87.76%`；Ruff、161 个 Python 文件格式、迁移漂移、OpenAPI 当前/上一代兼容、两套 AI Schema、Android/iOS 发布草稿、H5/管理后台 JavaScript 语法及差异空白均通过。7 项跳过仍是既有 PostgreSQL/Docker/真实主机外部门禁。代码头 push `39771891339` 与 PR `39771941635` 的 API、Web、Android、固定 Xcode 16.4 iOS Simulator 和容器共 10 项全部通过。

- AI-007 已由 [PR #62](https://github.com/j4meshub/SmartScan/pull/62) 合并到主线，中文 squash 提交为 `8ba83d4`；最终 push `39762220996` 与 PR `39762226150` 的 API、Web、Android、固定 Xcode 16.4 iOS Simulator 和容器共 10 项全部通过。
- AI-008 新增独立 `worker-ai` 服务，只在 `ai` Profile 中启动并领取 `ai_enhancement`。`recommended` 请求按稳定子任务 ID 调用分类、方向、标题和书籍页码 Schema；每个完成结果按任务类型写入内部检查点，租约重试会跳过已完成项，处理中检查点不通过公共 API 暴露。
- Worker 重新核对项目授权、页面活动版本、媒体 SHA-256、网关任务身份和脱敏证据；部署配置用媒体前缀 SHA-256 与网关注册表绑定。非法证据、未配置、超时、网关离线或永久错误只结束可选任务，基础页面、预览与导出不受影响。
- 四类输出均先成为候选，不在 Worker 阶段修改页面或项目。用户接受仍有效的候选后，方向通过现有确定性旋转生成新页面版本，标题写入 `suggested_name` 而不覆盖用户标题，书籍页码写入与活动结果版本绑定的证据；分类保留为用户已接受的结构化证据，不自动切换整个项目模式。
- 本地完整门禁已通过：Ruff 与 161 个 Python 文件格式、迁移升级/漂移/版本、OpenAPI 当前/上一代兼容、两套 AI Schema、H5/管理后台 JavaScript 语法和差异空白均通过；Python `431 passed, 7 skipped`，覆盖率 `87.76%`；H5 `40 passed`。7 项跳过均为既有 PostgreSQL/Docker/真实主机外部门禁；当前 Windows 未安装 Docker CLI，新增 AI Profile 的动态 Compose 解析和镜像构建已由 PR 容器 CI 补证。AI-008 在合并前仍保持进行中。
- 自审发现首个 CI 仅解析新增 AI Worker，却只构建 AI 网关镜像；没有用 Compose 解析替代镜像门禁。提交 `a366f05` 将容器步骤扩展为同时构建 `ai-gateway` 与 `worker-ai`。最终代码头 push `39767143470` 与 PR `39767150166` 的 API、Web、Android、固定 Xcode 16.4 iOS Simulator 和容器共 10 项全部通过；两套容器作业均实际完成 AI 网关与专用 Worker 镜像构建。

- AI-006 已由 [PR #61](https://github.com/j4meshub/SmartScan/pull/61) 合并到主线，中文 squash 提交为 `ad61afb`；项目授权、版本绑定候选、任务取消/重试、接受/放弃、IDOR 和删除解绑成为 AI-007 的已验证基线。
- AI-007 新增迁移 `20261022_0024` 和 `ai_media_grants`：令牌由 `token_urlsafe(32)` 生成，数据库只存 SHA-256 摘要，并绑定单一增强任务、项目、页面、页面结果与源版本。读取会重验项目授权、任务状态、页面版本、路径、大小和哈希；关闭授权、换版、失败、取消及删除均撤销或清除。
- AI 网关在配置内部令牌后保护全部 `/v1/*` 接口，生产环境缺失令牌时失败关闭；Worker 网关客户端固定使用部署级 URL、Provider ID 与 Secret，禁止重定向并屏蔽上游正文。业务 API 和客户端均不接受或返回 Provider 配置、媒体令牌与内部网络信息，网关仍无公网 Nginx 路由。
- 新增 AI 专用领取入口，使用 `optional_enhancing` 租约并同步业务状态；基础 Worker 继续拒绝 `ai_enhancement`。AI-007 只建立安全执行边界，七类任务参数、候选汇总和确定性应用仍归 AI-008～AI-011，不把传输客户端误报为用户可用闭环。
- 完整本地门禁通过：Ruff 与 158 个 Python 文件格式、AI Schema、OpenAPI 当前/上一代兼容、空库升级、迁移漂移/版本检查和差异空白均通过；Python `422 passed, 7 skipped`，覆盖率 `87.64%`；H5 `40 passed`，H5/管理后台 JavaScript 语法通过。7 项跳过均为既有 PostgreSQL/Docker/真实主机外部门禁；本机没有 Docker CLI，Compose/Nginx 动态验证留给 GitHub 容器检查，静态测试已确认网关无公网端口且媒体桥不记录令牌路径。
- 补充专项明确验证项目删除和账号删除都会清除媒体授权，Provider 调用只允许关联处理中的同页同版本业务任务。PR 首个容器运行发现 Nginx `map` 正则量词花括号被解析为块起始；未绕过容器门禁，提交 `bbde50b` 移除该歧义并保留 API 长度失败关闭。修复后的 push `39760674288` 与 PR `39760681719` 中 API、Web、Android、固定 Xcode 16.4 iOS Simulator 和容器共 10 项全部通过。

- 新增迁移 `20261022_0023`：项目保存 AI 开关、传输说明版本、授权人和授权时间；增强任务关联所有者、项目、页面、源结果版本、统一处理作业、结构化候选、模型证据和 Provider 聚合调用。页面结果新增可空源版本与来源证据，旧库默认保持 AI 关闭。
- 新增能力查询、项目 AI 设置、页面增强创建/列表和候选接受/放弃 API。创建必须使用当前页面版本和 16～100 位受限幂等键；未授权、跨用户、旧源版本、模式不匹配和键重用冲突均失败关闭并保留审计。
- `ai_enhancement` 已进入现有任务取消/重试边界，但基础 Worker 在 AI-007 前显式拒绝领取。页面新版本会使排队、处理或待确认候选过期并取消对应作业；接受只保存用户选择，不提前执行 AI-008 的标题、方向或页面确定性修改。
- 项目/账号删除会清除候选内容并显式解绑保留的脱敏 Provider 聚合记录；账号合并会迁移任务所有者、项目授权人和候选接受人。新增 IDOR、幂等、Worker 隔离、版本竞争、接受/放弃、删除解绑、空库/旧库迁移及回滚测试。
- 本地完整门禁通过：Ruff、154 个 Python 文件格式、迁移升级/漂移/版本、OpenAPI 当前/上一代兼容、两套 AI Schema 和差异空白均通过；Python `417 passed, 7 skipped`，覆盖率 `88.28%`；H5 `40 passed`，管理后台与 H5 JavaScript 语法通过。7 项跳过均为缺少本机 PostgreSQL/Docker/真实主机条件的既有外部门禁。
- 初次代码头的 push 工作流 `39750466182` 五项通过，但 PR 工作流 `39750474176` 的 iOS Simulator 在同一测试步骤长时间不更新，普通取消和强制取消均未收敛。未把相同提交的另一套绿灯替代该门禁；中文空提交 `df641d0` 原样重触发后，push `39752340384` 与 PR `39752345039` 的 API、Web、Android、iOS 和容器共 10 项全部通过。

- 已确认 M8 原计划缺少从 AI 网关到扫描业务的调用者、用户/项目/页面关联、候选版本持久化、接受流程和三端 UI；现有 H5“增强”仅为确定性本地图像滤镜，不是外部 AI。
- 修正版保持 `AI-001～AI-004` 完成、`AI-005` 等待人工验收，将 M8 总体恢复为进行中；M4～M6 明确为外部 AI 关闭时的三端核心产品，AI 产品能力由 M8 新工作包承接。
- 已锁定部署级共享 Provider、项目级显式授权、候选永不自动覆盖、H5 先验证后补齐原生端以及本机 Mock 默认/真实配置可选。个人 BYOK 和管理后台动态修改 Key 不在当前范围。
- `GOV-002` 只修订治理和架构事实，不实现数据库、接口或客户端行为；后续实现从 `AI-006` 独立分支开始。
- 本地 Markdown 链接、差异空白、Ruff 和 150 个 Python 文件格式检查通过；全量 Python `414 passed, 7 skipped`，覆盖率 `88.42%`。PR #60 初始代码头两套 API、Web、Android、iOS 和容器检查共 10 项全部通过。

- 新增根目录中文启动器 `SmartScan本机试用.cmd` 和 `tools/local_trial.py`：首次运行自动创建 `.venv`、安装 `dev,vision` 依赖，后台启动只监听回环地址的 API、CPU Worker 与 H5，并自动创建固定 `demo` 账号；后续启动根据依赖指纹复用环境。
- 试用数据库、扫描文件、运行密钥、PID 状态和日志全部隔离在 `.smartscan-trial/`。停止按 PID 与命令行双重核对后关闭三个进程并保留数据；清理要求中文二次确认、验证精确目录后只删除试用区，明确保留 `.venv`。
- 真实首次启动发现 CORS 复杂字段必须使用 JSON 数组，并发现 Python 3.14/Windows 不支持 `os.kill(pid, 0)` 的存活探测；分别改为 JSON 编码和 Windows 只读进程句柄检查，没有放宽 PID 复用防护。
- 本机端到端已验证自动安装、API/H5 就绪、自动注册、真实登录、停止后 `8000/8080` 端口关闭、数据保留重启、再次登录和清理后仅保留 `.venv`。专项 `6 passed`；仓库级 Python `414 passed, 7 skipped`，覆盖率 `88.42%`，Ruff、150 个 Python 文件格式和差异空白检查通过。
- PR #59 代码头 `25001f4` 的工作流 `39711732455` 已完成 API、Web、Android、固定 Xcode 16.4 iOS Simulator 和容器五项检查，全部通过；DEVX-001 完成后恢复固定数据集、公司服务器和签名发布等外部门禁断点。

- 新增只允许人工触发的 `iOS 正式发布` 工作流：要求 `main` 历史上的受保护 `ios-vX.Y.Z-build.N` 标签、`ios-release` Environment 审批和实际 Xcode 26+ 证据；默认 `validate-only`，只有显式选择 `upload-testflight` 才产生 Apple 外部副作用。
- 正式参数由 Environment Variables 注入，P12、描述文件、App Store Connect `.p8` 与审核账号由 Secrets 注入。脚本使用临时钥匙串，完成发行签名、Archive、IPA 导出和清理；不把正式值写回 `project.yml`，Artifact 也不保存 IPA 或密钥材料。
- 新增实包校验器，核对 Bundle、版本、构建号、Team、精确 App ID、发行身份、描述文件类型/有效期、后台任务标识、三个 HTTPS 地址、Archive/IPA 描述文件一致性、`codesign`、Xcode 门禁、IPA SHA-256 与大小。合成归档及发布准备专项 `21 passed`；全量 Python `408 passed, 7 skipped`、覆盖率 `88.42%`，H5 `40 passed`、Chromium E2E/axe `3 passed`。Ruff、148 个 Python 文件格式、迁移漂移、OpenAPI 当前/上一代兼容、AI Schema、Android/iOS 发布草稿、JavaScript 语法和差异检查均通过。本机没有 Bash/Xcode，Shell 语法和真实 Simulator 由 GitHub Runner 补证。
- 首次推送的发布工作流运行 `39682892179` 在解析阶段失败且没有启动作业：作业级 `env` 不能读取 `runner.temp`。没有删除报告门禁或改用仓库目录；修复提交 `c79f89b` 将路径限定在归档步骤，并以官方 actionlint 复验两个工作流零报错。
- 修复后的 push 工作流 `39683400628` 与 PR 工作流 `39683405368` 共十项全部通过：API 在 PostgreSQL 17 完成全量回归并由 Ubuntu Bash 校验归档脚本语法，Web 完成 Chromium E2E，Android 完成单元/Lint/Release 组装，iOS 在固定 Xcode 16.4 Simulator 编译和测试，容器恢复回环同步通过。正式 `macos-26` 签名工作流仍需真实 Environment、受保护标签、截图和 Secret，因此没有被普通 CI 或合成制品冒充执行。
- REL-002 已由 PR #57 合并到主线，中文 squash 提交为 `c61fceb`；最终文档头 push 工作流 `39684567201` 与 PR 工作流 `39684574041` 共十项全部通过，合并后的主分支工作流 `39685863787` 五项再次全部通过。GitHub API 已确认仓库为公开状态，公开 Runner 已恢复，不再把额度作为当前阻塞项。
- REL-001 原 GitLab 发布草稿已由 PR #56 合并到主线，中文 squash 提交为 `c070826`；主分支工作流 `39679501026` 的 API、Web、Android、iOS 和容器五项全部通过。该记录只证明当时仓库草稿与通用安全校验通过，未执行真实 GitLab 发布；其平台专用部分已被 GOV-004 取代。

以下保留已合并 REL-001 的历史证据；GitLab 专用方案现已失效，不再作为当前执行步骤：

- Android `versionCode`/`versionName` 改为流水线属性注入；正式 APK keystore 仅从四个完整环境变量装配，部分配置直接失败。正式签名启用 APK Signature Scheme v2/v3，不把 keystore、密码或私钥写入仓库。
- GitLab 仅允许受保护的 `android-vX.Y.Z` 标签进入正式流水线。构建前检查生产 HTTPS API、同源 Pages 清单/签名地址和 P-256 公钥；构建后以 `apkanalyzer`、`apksigner` 和流式 SHA-256 检查实包，并要求至少一个同包名、同证书、低版本的上一稳定 APK。
- 每个版本的 APK、原始清单、独立签名和脱敏报告上传到不可变 Generic Package 路径，Pages 只发布已复验的 `latest.json` 与 `.sig`。人工回滚作业只能原样恢复与旧 APK 匹配的已签名频道；已升级设备必须用更高 `versionCode` 前滚修复。
- 发布校验专项 `15 passed`；全量 Python `402 passed, 7 skipped`、覆盖率 `88.42%`，H5 `40 passed`、Chromium E2E/axe `3 passed`。Ruff、146 个 Python 文件格式、迁移漂移、OpenAPI 当前/上一代兼容、AI Schema、iOS/Android 发布草稿、JavaScript 语法、GitLab YAML 解析和差异检查均通过。测试使用伪 APK 元数据与临时 ECDSA 密钥，只证明失败关闭逻辑；正式 GitLab 项目、固定构建镜像、受保护变量、无凭据下载、上一稳定真包和目标真机升级仍待人工验收。
- 代码头 push 工作流 `39676941097` 与 PR 工作流 `39677124080` 的 API、Web、Android、iOS 和容器共十项全部通过。Android Runner 实际完成现有单元/Lint 和新增无密钥 Release 变体组装，API 在 PostgreSQL 17 完成全量回归与发布草稿门禁，固定 Xcode 16.4 Simulator、Chromium 和备份恢复容器回环同步通过。
- OPS-004 已由 PR #55 合并到主线，中文 squash 提交为 `73a8019`；主分支工作流 `39671462319` 五项全部通过。真实异机仓库、定时任务、告警、RPO/RTO 和恢复清理仍保持人工门禁。

以下保留已合并 OPS-003 的近期证据：

- OPS-003 已由 PR #54 合并到主线，中文 squash 提交为 `87f04a9`；主分支工作流 `39662004298` 的 API、Web、Android、iOS 和容器五项全部通过，公开仓库 Runner 已恢复。

- 新上传按磁盘固定预留、最小可用比例、全局未接收上传预留和用户目录实际占用失败关闭；完整组装额外预留一份整文件，队列高水位拒绝完成但保留可重试上传。兼容单页上传、书籍缺页补扫和单侧重拍同样在写盘前执行磁盘、用户配额和队列门禁；下载、取消与清理不被新写入保护阻断。
- Worker 在清理任务之后检查磁盘再领取任务；PostgreSQL 用户级 advisory lock 与任务行锁共同限制每用户活跃 CPU 任务，避免两个 Worker 各自放行。迁移 `0022` 保存不含用户数据的空闲/忙碌心跳，任务租约仍是处理真实性来源。
- 新增默认关闭且不进入 OpenAPI 的 `/internal/metrics`，要求独立 Bearer Token；API 多进程请求/延迟、上传、数据库、队列、Worker、磁盘、审计、页面复核和 AI 指标均避免用户与对象高基数标签。公网 Nginx 不代理该路径。
- 新增显式 `monitoring` Profile：固定 digest 的 Prometheus、Alertmanager 和只读 Node Exporter 均不发布主机端口；渲染器核对运行配置与 Token 文件、HTTPS Webhook、安全目录和拒绝覆盖。CI 使用固定版本官方 `promtool`、`amtool` 校验配置与规则，并解析组合 Compose。
- OPS-003 容量、指标、任务和书籍联合回归 `40 passed`；最终全量 Python `382 passed, 7 skipped`，应用代码覆盖率 `88.48%`；H5 `40 passed`、Chromium E2E/axe `3 passed`。Ruff、138 个 Python 文件格式、迁移版本/漂移、OpenAPI 当前/上一代兼容、AI Schema、iOS 发布草稿、JavaScript 语法和差异检查均通过。
- 首次专项运行因本机缺少已声明的 `prometheus-client` 无法收集；安装项目依赖后继续。开发中先后发现 SQLite 心跳时区断言、既有项目创建状态码预期，以及一次容量调用误插入分片完成路径，均按真实语义修正并重跑，没有放宽生产门禁。自审补齐数据库和容量快照同时失败时指标仍可抓取，以及三条旧直接写入入口不得绕过保护的回归。
- 首轮代码头的 push `39656023475` 与 PR `39656089448` 容器作业发现渲染器按脚本执行时无法导入同目录校验模块，提交 `215744c` 增加双入口导入和真实子进程回归。第二轮发现官方镜像入口把工具名误当服务参数，提交 `3f23151` 显式选择 `/bin/promtool` 与 `/bin/amtool`。第三轮证明 `0600` 配置不能由不同 UID 读取，提交 `f9eee16` 让 CI 工具使用 Runner 非 root 文件所有者，并保留真实镜像 UID/GID 人工门禁。第四轮 `promtool` 进一步发现缺少生产路径 Token 挂载，代码头 `f061acb` 补齐只读 Token；均未删除或放宽配置、安全与语法校验。
- 代码头 push 工作流 `39657570069` 第 2 次运行与 PR 工作流 `39657579124` 的 API、Web、Android、iOS 和容器共十项全部通过：API 在 PostgreSQL 17 完成全量回归与迁移，容器作业实际运行 `promtool`/`amtool`、解析 monitoring Compose，并复验既有 Nginx/TLS 链路；Android 和固定 Xcode 16.4 Simulator 同步通过。push 首次运行仅 iOS 状态长期未收敛，同提交 PR iOS 已成功；原样重跑后五项全部成功，未将运行中状态冒充通过。
- 本机没有 Docker、Android SDK 或 Xcode；上述真实环境由 GitHub Runner 补证。公司服务器仍不可用，真实通知、故障注入、运行 UID/GID、阈值和 15 天保留未被本地夹具或 CI 标记为通过。

以下保留已合并 OPS-002 的近期证据：

- 新增主机 TLS Nginx 模板与失败关闭渲染器：只代理 staging 回环端口，启用 TLS 1.2/1.3、HTTP/2、短期 HSTS、认证限频、不含查询字符串的日志及上传/下载流式代理。
- 新增 TLS 材料离线校验：要求精确 staging SAN、证书/私钥匹配、当前有效且至少 14 天剩余、非 SHA-1/MD5 签名摘要和私钥 `0600`；安全摘要不包含私钥或证书正文。
- 容器 Nginx 启用 `sendfile`、公平分块、符号链接阻断和压缩类型边界；认证限频从错误保留 `/api` 前缀的正则 location 改为 `$uri` 空键映射，普通 API 不计数且 FastAPI 继续收到 `/v1/...`。
- 新增隔离容器集成链路：假 API 只产生 `X-Accel-Redirect`，真实 Web 镜像验证内部路径直访 `404`、完整下载、内部头不泄露、附件/ETag/私有缓存以及单区间 `206 Content-Range`。
- 新增 BBR 只读 procfs 快照、启用前后比较和按原值生成回滚配置；工具不执行 `modprobe`、`sysctl`、覆盖或删除。只有同一内核、BBR 可用/生效且 qdisc 为 `fq` 时才允许进入真实网络对照，核心验收始终保持未完成。
- OPS-002 Python 专项当前 `12 passed, 1 skipped`；全量 Python `369 passed, 7 skipped`，应用代码覆盖率 `88.67%`；H5 `40 passed`、Chromium E2E/axe `3 passed`。Ruff、131 个 Python 文件格式、迁移漂移、OpenAPI 当前/上一代兼容、iOS 发布草稿、JavaScript 语法和差异检查均通过。
- 首轮提交的 push 工作流 `39642978300` 与 PR 工作流 `39642987687` 仅容器作业失败：真实 Nginx 为内部文件自动生成了基于修改时间和大小的 ETag，覆盖 API 提供的 SHA-256 强 ETag。没有放宽校验，修复提交 `91fbf61` 在内部文件 location 关闭自动 ETag 并显式转发上游强 ETag。
- 修复后的 push 工作流 `39643470449` 与 PR 工作流 `39643479528` 共 10 项全部通过：容器作业完成证书生成与校验、TLS 边缘配置渲染、真实 `nginx -t`、内部路径直访 `404`、完整下载和单区间 `206`；API 在 PostgreSQL 17 运行全量回归，Web、Android 和固定 Xcode 16.4 iOS Simulator 同步通过。公开仓库 Runner 已恢复，没有额度阻塞。
- 本机没有 Docker，Nginx/TLS 与 internal/Range 的容器证据来自 GitHub Runner。真实域名、可信证书、ACME 续期、防火墙、公网/手机链路、大文件和 BBR 前后指标没有被合成夹具或 CI 标记为通过。

以下保留已合并 OPS-001 的近期证据：

> 下列 `/srv/smartscan/staging`、自动网络和独占式入口仅是 PR #52 的历史实现证据，已由 `GOV-003` 和 `D-076` 判定为不能直接部署；后续由共享主机 `OPS-001` 改造，不得当作当前目标配置。

- 新增独立 staging Compose：目标服务器只拉取固定 digest 镜像，不含 `build`，不挂载仓库源码；PostgreSQL、API 和 Worker 使用独立数据网络，Nginx 只在主机回环独立端口暴露 Web 入口。
- PostgreSQL、业务数据和 OCR 模型必须位于 `/srv/smartscan/staging/` 下互不重叠的主机目录；严格模式可在 Linux 目标主机拒绝缺失目录、符号链接和解析后越界。
- 部署与运行 Secret 使用仓库外 `0600` 文件；应用继续使用 `SMARTSCAN_ENV=production`，显式迁移、基础 OCR 开启，短信、企业微信和外部 AI 在基线中关闭。
- 校验器拒绝生产式项目名、保留域名、特权/生产端口、可变或占位镜像、目录复用、仓库内 Secret、密码错配、自动迁移、开发验证码、Mock 服务和 CORS 错配；安全摘要不回显 Secret。
- staging 专项在 Windows 为 `19 passed, 1 skipped`，并使用真实应用 `Settings` 加载生产模式运行夹具；全量 Python `357 passed, 6 skipped`，应用代码覆盖率 `88.67%`；H5 `40 passed`、Chromium E2E/axe `3 passed`。Ruff、格式、迁移漂移、API 兼容、JavaScript 语法和差异检查通过。本机没有 Docker，Compose 真实解析、Web 镜像构建以及 Android/iOS 回归由 GitHub Runner 补证。
- 首轮 push API 作业 `39634646303` 在 Linux 暴露严格测试的临时 Secret 文件仍为默认 `0644`，校验器按设计拒绝；没有放宽安全规则，修复为测试写入后显式设置 `0600`，并新增 POSIX 宽权限拒绝反例。修复提交 `31441eb` 的 push 工作流 `39635214962` 与 PR 工作流 `39635223887` 共 10 项全部通过：API 在 PostgreSQL 17/Linux 完成全量测试与权限反例，容器作业实际解析两份 Compose 并构建 staging Web 镜像，Web、Android 和固定 Xcode 16.4 iOS Simulator 均通过。
- 公司服务器、真实域名、镜像仓库与 digest、主机目录、Secret、模型、迁移和核心流程没有被本地夹具或 CI 标记为通过；OPS-001 保持“等待人工验收”。

以下保留已合并 AI-005 的近期证据：

- 新增默认离线的多系统评估器，用同一数据集比较基础 OCR、专业 OCR、公共 VLM 和自定义 VLM；评估器只导入本地运行 JSON，不自动启用 Provider 或发送媒体。
- 固定清单强制授权、脱敏、许可、同意依据、按 `source_group` 切分、文件与任务媒体 SHA-256/尺寸一致。运行结果必须完整覆盖 test 集，并固定模型、框架、提示词、适配器、配置、价格和数据政策版本。
- 七类结构化任务分别计算准确率和无依据声明，统一报告幻觉率、结构化成功率、P50/P95 延迟、平均/总成本及逐任务指标；阈值必须在清单中保存批准人与记录，不臆造 v1.4 未规定的通用数值。四类系统缺少任一类型时只能生成局部报告，总门禁固定关闭。
- JSON 和中文 Markdown 报告不包含图片、原始路径、原始模型输出、任务/页面 ID、媒体 URL、令牌或密钥。真实数据集目录、实际运行结果和报告均已加入 Git 忽略。
- 当前 AI 固定评估专项 `11 passed`；全量 Python `338 passed, 5 skipped`，应用代码覆盖率 `88.67%`；H5 `40 passed`、Chromium E2E/axe `3 passed`。Ruff、123 个 Python 文件格式、AI 任务/评估 Schema 快照、OpenAPI 当前/上一代兼容、迁移升级/漂移、iOS 发布草稿、JavaScript 语法和差异检查均通过。本机没有 PostgreSQL 17、Android、Xcode 或 Docker，相关环境由 GitHub Runner 补证。
- 代码提交 `745d6d1` 的 PR 工作流 `39621101031` 五项全部通过，已在 PostgreSQL 17、Chromium、Android、Xcode 16.4 Simulator 和 Docker 环境补证。push 工作流 `39620899771` 的 API、Web、Android 和容器通过；iOS 完整日志显示编译、全部 Swift 单测和清理通过，但 GitHub 状态长时间未从 `in_progress` 收敛，取消接口称其已不在运行而重跑接口称其仍在运行。该平台状态异常不冒充绿色结论，最终文档头会触发新一轮两套工作流验证。
- 文档头提交 `e4f0f44` 重新触发 push 工作流 `39626063110` 与 PR 工作流 `39626069371`；API、Web、Android、iOS 和容器共 10 项全部通过，公开仓库 Runner 已完成最终补证。

以下保留已合并 AI-004 的近期证据：

- Provider 新增可配置网络超时、最多一次重试、独立并发/滚动一分钟频率/UTC 日费用上限、连续失败阈值和熔断冷却期；日限额必须覆盖一次最坏调用，金额以整数微美元计算。
- 熔断状态、半开单探针、360 秒调用租约、出站尝试和保守费用证据保存在 PostgreSQL。事务级 Provider advisory lock 防止两个 Uvicorn Worker 同时越过并发或费用门禁；进程崩溃后的过期租约会释放槽位并记录失败。
- `408`、`429`、`5xx`、DNS、超时和传输故障最多重试一次；凭据拒绝或未付费立即熔断。媒体摘要、SSRF 或响应安全门禁等本地错误不污染供应商连续失败；只有进入 HTTPS 发送阶段的尝试才计入费用和每分钟请求数。
- 脱敏数据库证据、JSON 运行日志和内部运行状态只记录 Provider、任务类型、随机调用 ID、稳定错误、次数、耗时、字节数和保守费用，不保存用户/任务/页面 ID、媒体 URL/令牌、密钥或模型原文。
- Alembic `0021` 新增三张 AI 可靠性表；AI 网关在开发环境自动迁移、生产仅检查版本，并等待 Compose `migrate` 完成后启动。AI/迁移专项 `141 passed`，覆盖一次重试、立即/阈值熔断、半开恢复、租约、并发、频率、费用、日志脱敏和迁移升降级。
- 首次全量门禁为 `323 passed, 5 skipped, 1 failed`：Alembic `fileConfig` 在同一进程执行迁移后禁用了已存在的 AI 可靠性 logger，导致专项单独通过但完整应用链路丢失脱敏日志。修正为 `disable_existing_loggers=False` 并增加回归测试；自审又补齐“重试被限频时仍累计原供应商失败”和“本地门禁拒绝不占半开探针”后，全量 Python `327 passed, 5 skipped`、覆盖率 `88.63%`。Ruff、119 个 Python 文件格式、迁移升级/漂移/版本和差异检查通过；H5 `40 passed`、Chromium E2E/axe `3 passed`，JavaScript 语法通过。
- 本机没有 Docker、Android SDK、XcodeGen 或 Xcode；PostgreSQL 17 迁移、Compose 解析/AI 网关镜像、Android 和 iOS 已由 PR 的真实 GitHub Runner 补证，没有以本地 SQLite 或静态检查替代。
- 提交 `1d7eb72` 的 push 工作流 `39611742874` 与 PR 工作流 `39611817771` 共 10 项全部通过：API 在 PostgreSQL 17 完成全量测试、`0021` 升降级和漂移检查；容器作业成功解析 Compose 并构建连接数据库的 AI 网关镜像；Web、Android 和固定 Xcode 16.4 iOS Simulator 编译/测试均通过。公开仓库 Runner 已恢复，没有再出现额度阻塞。

以下保留已合并 AI-003 的近期证据：

- Provider 和媒体目标不再接受调用方完整 URL：Provider 地址与任务路径来自启动配置，媒体只从最多 16 个固定 HTTPS 前缀中选择并追加不少于 128 位的不透明令牌。地址拒绝 IP 字面量、非 443 端口、凭据、查询、片段、转义和歧义路径。
- 每次调用解析 Provider 与媒体域名的全部 A/AAAA 结果，默认只接受公网；自定义 VLM 可显式声明窄范围受控网段。混合公网/私网、回环、链路本地、元数据、多播和保留地址失败关闭。
- HTTPS 套接字直接连接已验证 IP，TLS SNI、证书主机名和 Host 使用原始域名，关闭代理隧道和二次 DNS；任何 `3xx` 都拒绝，不跟随下一跳。
- 媒体引用核对 SHA-256、MIME、声明字节数和 30 秒～24 小时有效窗口；请求/响应按 Provider 限制，响应只接受有限、未压缩、非空的 `application/json`。网络证据不回显域名、IP、令牌、媒体 URL 或密钥。
- Compose AI 网关容器改为只读、删除全部 capabilities、启用 `no-new-privileges` 和受限临时目录；网关仍使用显式 `ai` Profile 且不经 Nginx 暴露。
- 初版专项首次运行 `92 passed`、4 项失败：两项旧 Provider 夹具缺少新增媒体前缀，一项 TLS 假上下文缺少标准属性，一项测试把 `SecretStr` 的掩码当成原令牌提交。修正夹具并完成安全自审反例后，AI-001～AI-003 联合专项 `107 passed`；没有放宽安全规则或跳过测试。
- 当前本地全量 Python `310 passed, 5 skipped`，应用代码覆盖率 `88.60%`；H5 `40 passed`、Chromium E2E/axe `3 passed`。Ruff、116 个 Python 文件格式、AI Schema 快照、OpenAPI 当前/上一代兼容、迁移升级/漂移/版本、JavaScript 语法、iOS 发布草稿和差异检查均通过。当前 Windows 没有 Docker，Compose 语义与加固后的 AI 网关镜像由 PR CI 补证。
- 提交 `26b9063` 的 push 工作流 `39602627492` 与 PR 工作流 `39602693538` 共 10 项全部通过：API 在 PostgreSQL 17 环境完成全量测试、迁移和 AI Schema 快照检查，Web 完成 Chromium E2E，Android 完成 Gradle 测试/编译/Lint，iOS 完成固定 XcodeGen、Xcode 16.4 Simulator 编译与单测；两套容器作业均成功解析加固后的 Compose 并实际构建 AI 网关镜像。

以下保留已合并 AI-001 的近期证据：

- AI-001 使用 `SMARTSCAN_AI_PROVIDERS` JSON 在启动时构建不可变注册表；专业 OCR、OpenAI Chat/Responses-compatible 和自定义协议分别选择明确适配器，重复 ID、危险字段和启用但缺少必要配置会启动失败。
- 默认三类 Provider 全部关闭；密钥只以环境变量名引用。脱敏状态只报告是否存在凭据，不返回引用名称或值；关闭的 Provider 拒绝读取密钥，缺少凭据的启用项保持不可用。
- AI 网关作为 Compose `ai` Profile 独立运行，不被 Nginx 暴露，API、Worker、H5、Android、iOS 和导出链路均不依赖它。配置检查不联网、不发送媒体。
- AI-001 当时只提供结构 HTTPS 校验，不把它描述成完整 SSRF 防护；DNS 重绑定、连接固定、重定向和媒体域名策略现由 AI-003 独立实现并验证。
- 当前本地证据：AI Provider 专项 `14 passed`；全量 Python `217 passed, 5 skipped`，应用代码覆盖率 `88.85%`；H5 `40 passed`、Chromium E2E/axe `3 passed`；Ruff、格式、OpenAPI 当前/上一代兼容、迁移升级/漂移/版本、JavaScript 语法、iOS 发布草稿和差异检查均通过。本机没有 Docker，Compose 语义和 AI 网关镜像构建已由 GitHub Runner 补证。
- 提交 `df18491` 的 push 工作流 `39588619030` 与 PR 工作流 `39588671467` 共 10 项全部通过：API 使用 PostgreSQL 17 完成全量测试和迁移，Web 完成浏览器 E2E，Android 完成 Gradle 测试/编译/Lint，iOS 完成固定 XcodeGen、Xcode 16.4 Simulator 编译与单测；两套容器作业均成功解析 Compose 并实际构建 AI 网关镜像。公开仓库 Runner 未再出现额度阻塞。

以下保留已合并 BOOK-003 的近期证据：

- BOOK-003 新增常见页码区域 OCR 证据和本地图像 dHash；阿拉伯/规范罗马页码、候选冲突、无页码和置信原因均与活动处理版本绑定，页面编辑会使旧证据失效，不以内部页序伪装印刷页码。
- 完整性报告从当前逻辑页动态计算缺页、重复、同号异内容冲突、倒序、缺侧、质量复核和补扫页码不匹配；人工决策单独保存，可确认不存在、保留两页、排除重复或重新打开。排除只影响成册快照，不删除原图。
- 新增缺页补扫接口和版本化 PDF 成册：补扫保存新不可变原图并重新进入 Worker；完全相同快照幂等复用，内容或选项变化生成下一修订并链接上一导出。
- H5、Android 和 iOS 已增加双语问题清单、印刷页码、补扫/决策/完成成册入口；OpenAPI 修订为 `2026-10-21.2`，三端消费矩阵保留增量兼容。
- 当前本地证据：全量 Python `203 passed, 5 skipped`，应用代码覆盖率 `88.55%`；H5 `40 passed`、Chromium E2E/axe `3 passed`；Ruff、格式、OpenAPI 当前/上一代兼容、迁移升级/漂移/版本、JavaScript 语法、iOS 发布草稿和差异检查均通过。
- 首轮 Runner 发现 PostgreSQL 布尔字段不能用整数 `1` 回填，以及 Android 跨模块可空属性不能直接智能转换；提交 `1ce99a6` 改用标准布尔字面量并先收窄局部值，迁移/书籍专项 `28 passed`。修复后的 push 工作流 `39583092124` 与 PR 工作流 `39583100067` 共 10 项全部通过：API 含 PostgreSQL 17 迁移与并发测试，Android 完成 Gradle 测试、应用编译与 Lint，iOS 完成固定 XcodeGen、Xcode 16.4 Simulator 编译和 Swift 单元测试。
- 固定数据集不少于 5 本书、1000 个逻辑页面和 300 次双页取景，重复阻止率 `>=98%`、明显连续缺页检出率 `>=95%`、目标真机与大书容量仍为人工门禁；自动化通过不代表真实指标通过。

以下保留已合并 BOOK-002 的近期证据：

- BOOK-002 已把 POC 双页拆分接入 Worker：一次不可变物理原图可生成左右两个逻辑页，按项目持久化的 `reading_order` 排列；左右侧分别保存派生源图、拆分置信度和去弯曲前后评分，并独立执行质量、OCR 和结果版本处理。
- 低置信拆分只保留 `single` 页面，写入 `book_split_review` 并要求复核；不创建虚假另一侧。正常拆分在同一事务中顺延后续页号，子任务只处理既有逻辑源图，不重复拆分。
- 单侧重拍接口创建新逻辑页和新不可变原图，旧页记录唯一替代关系。默认页面列表与 JPG/PDF 导出过滤旧页；旧原图和历史结果仍可按 ID 追溯。普通用户、管理员跨用户操作统一 `404` 并写拒绝审计。
- H5、Android 和 iOS 已增加左右/单页标识与“重拍当前侧”入口，上传后只切换当前逻辑页。OpenAPI 增量修订为 `2026-10-21.1`，三端消费矩阵登记新操作，上一代客户端可忽略新增字段。
- Alembic `0019` 对旧书籍页回填 `legacy`，其他页回填 `disabled`；升级、降级和 ORM 漂移专项已通过。账号合并与项目删除已纳入逻辑派生源图，避免路径残留或文件泄漏。
- 当前本地结果：全量 Python `194 passed, 5 skipped`，应用代码覆盖率 `88.79%`；H5 `38 passed`、Chromium E2E/axe `3 passed`、iOS 工程/发布静态契约 `15 passed`，Ruff、格式、OpenAPI 兼容、迁移升级/漂移/版本、JavaScript 语法和差异检查均通过。迁移门禁首次因本地库停在 `0018` 失败，执行正式升级到 `0019` 后重跑通过；H5 E2E 首次发现重拍文件输入缺少无障碍名称，补齐中英文 `aria-label` 后重跑通过。
- Windows 没有 Gradle、Android SDK、XcodeGen 或 Xcode；提交 `fe8e6cc` 的 GitHub Actions push 工作流 `39572682283` 已由真实 Runner 完整通过，API、Web、容器、Android 和 iOS 共 5 项成功。Android 完成 Gradle 测试、应用编译与 Lint，iOS 完成固定 XcodeGen 工程生成、Xcode 16.4 Simulator 编译和 Swift 单元测试，未以静态检查替代。
- 至少 5 本书、1000 个逻辑页面、300 次双页取景、正确拆分率 `>=95%`、顺序正确率 `>=99%` 以及目标真机仍为人工门禁；合成图片和 Simulator 不能替代。

以下保留已合并 BOOK-001 的近期证据：

- BOOK-001 已在 Android、iOS 和 H5 建立同一条件状态机：必须先检测翻页，再通过连续稳定、清晰度、曝光、边界、书脊和遮挡检查；无固定倒计时且手动快门始终可用。
- Android CameraX 与 iOS AVFoundation 使用连续亮度帧计算运动、中心书脊和保守暗区比例；自动与手动拍摄复用不可变原图保存路径，只有原图保存并进入队列后才重新等待下一页。
- PR #44 的两套 10 项 CI 全部通过并已合并；真实书籍固定集与目标真机保持等待人工验收。

以下保留已合并 EXAM-001 的近期证据：

- EXAM-001 已把 POC 规则扩展为 Worker 本地 CPU 分类链路；支持规则与可选轻量模型固定权重融合，模型异常回退规则。显式试卷模式记录用户意图，扫书模式关闭分类。
- 分类概率、置信区间、建议、结构化信号和分类器版本与活动页面结果版本绑定；旋转、裁切或滤镜生成新版本后旧分类失效。OCR 原文不复制到分类证据。
- 新增当前版本建议取消接口，只有所有者可操作；过期版本返回 `409`，跨用户和管理员统一 `404` 并记录拒绝审计。用户取消与机器证据分离且同版本幂等。
- H5、Android 和 iOS 均以兼容可选字段显示高/中置信建议并可“暂不使用”；旧服务端缺少字段时维持普通页面。当前 OpenAPI 修订为 `2026-10-21.0`，三端消费矩阵已登记新操作。
- Alembic `0018` 对既有页面回填 `legacy`，升级、模型漂移和版本检查通过；回滚只移除新增分类列与约束。
- 本地 Ruff 与格式检查、OpenAPI 当前/上一代兼容、全量 Python `187 passed, 5 skipped`、覆盖率超过 `88%`、H5 `34 passed`、Chromium E2E/axe `3 passed`、iOS 配置与发布契约 `21 passed`、前端语法和差异检查通过。Windows 没有 Gradle、Android SDK 和 Xcode，Android 编译/Lint与 iOS Simulator 必须由 GitHub Runner 提供证据。
- 当前无不少于 300 页的授权固定数据集，召回率 `>=95%`、普通文档误报率、置信分布和性能报告仍为人工门禁；自动化通过后不得宣称真实指标已通过。
- 提交 `e2122ec` 的推送与 PR 两套 Actions 共 10 项全部通过；Android 完成网络/仓储/工作区测试、应用编译与 Lint，iOS 完成 XcodeGen 工程生成、Xcode 16.4 Simulator 编译和全部 Swift 单元测试。公开仓库 Runner 已恢复，之前的额度阻塞未复现。

以下保留已完成 IOS-006 的近期证据：

- IOS-006 已建立双语 App Store 元数据、审核说明、iPhone/iPad 截图场景清单、隐私披露草稿和 TestFlight/App Review 操作规程；所有正式身份、签名与审核账号仅以环境变量名称引用。
- 新增 `PrivacyInfo.xcprivacy`，声明手机号、用户 ID、设备 ID、扫描照片和其他用户内容用于应用功能且不跟踪；应用账户页只在注入有效公网 HTTPS 地址时显示隐私政策与支持入口。
- `tools/validate_ios_release.py` 提供草稿与 `--release` 两级门禁。草稿检查可在普通 CI 运行；正式门禁拒绝 `.invalid`、开发 Bundle ID、空截图以及缺失的签名/审核账号环境变量，并且不会读取或打印 Secret 值。
- 当前固定 Xcode 16.4 只用于既有 Simulator 可复现回归；Apple 2026 上传要求已单独记录为 Xcode 26 或更高版本，Archive 时必须再次核对，不改写现有测试基线冒充上传工具链。
- 本地通过 Ruff/格式、发布草稿校验、全量 Python `177 passed, 5 skipped`、覆盖率 `88.28%`、API 兼容、迁移升级/漂移、H5 `33 passed`、Chromium E2E/axe `3 passed`、管理后台语法和差异检查。Windows 不能提供 Swift 编译证据。
- 仓库改为公开后重新触发 PR #41 的两套失败工作流，attempt 2 均获得真实 Runner；API、Web、Android、iOS 与容器共 10 项检查全部通过，PR #41 已以中文 squash 提交 `af6fab7` 合并。IOS-006 已从旧堆叠基线重基到该主线提交。
- PR #42 的推送与拉取请求两套工作流共 10 项检查全部通过；两个 iOS 作业都完成固定 XcodeGen 工程生成、Xcode 16.4 Simulator 编译、隐私清单打包和全部 Swift 单元测试。正式 Xcode 26+ Archive、签名、真实截图、审核账号、真机和 TestFlight 未被自动测试替代。
- 最终纯文档提交的拉取请求 iOS 作业暴露 Runner 设备集偶发为空：Xcode 仅列出通用占位目标，固定设备名以退出码 70 失败，代码编译尚未开始。CI 改为复用可用设备或从当前 Xcode Runtime 创建临时 iPhone 16 Pro，按 UDID 测试并定向清理；不通过重跑掩盖环境脆弱性。

- IOS-004 已由 PR #40 squash 合并到主线，中文提交为 `33f6754`；最终文档头两套 API、Web、Android、iOS 与容器共 10 项 CI 检查通过。
- IOS-005 新增项目/页面工作区，支持完整页序上移下移、活动版本预览、90 度旋转、四角归一化调整、四档滤镜和页面复核；编辑继续调用服务端版本化接口，不覆盖原图。
- 导出支持 JPG/PDF、三档质量和可选 OCR 文本层，恢复既有导出并刷新状态。制品通过鉴权端点下载到当前用户摘要目录，流式校验精确字节数与 SHA-256 后才允许 PDFKit 预览或系统 Share Sheet 分享，失败会删除临时文件。
- 账号删除要求 E.164 手机号、独立 `account_deletion` 短信挑战和完全匹配的用户名；服务端接受并撤销会话后，本机按用户清除项目缓存、捕获原图、上传队列和下载文件。未登录取消流程使用独立 `account_deletion_cancel` 挑战，不把重新登录误作取消。
- 新增页面/导出/账号删除请求契约、非法页序与四角、下载大小/摘要、离线项目缓存、用户分区清理和删除/取消流程测试。
- 本地通过 Ruff/格式、iOS 配置契约 `10 passed`、全量 Python `172 passed, 5 skipped`、覆盖率 `88.28%`、迁移漂移、H5 `33 passed`、Chromium E2E/axe `3 passed`、管理后台语法、双语资源键和差异检查。Windows 没有 XcodeGen、Swift、Xcode、Gradle 和 Docker；Swift 编译、PDFKit 链接和 Simulator 测试必须等待 macOS CI。
- PR #41 最初的推送与 PR 两套工作流因私有仓库账户付款/额度问题未分配 Runner；仓库改为公开后执行 attempt 2，10 项作业全部通过并完成合并。该历史保留为外部 CI 故障证据，不再是当前阻塞。
- 账单阻塞期间继续静态自审，提交 `c148d77` 补齐 `WorkspaceStore` 的 Combine 导入、统一 SwiftUI 条件样式类型，并让账号删除在 `401` 时只刷新一次再重试；本地 iOS 契约仍为 `10 passed`。

- IOS-003 已由 PR #39 合并到主线，中文 squash 提交为 `5977b44`；最终文档头两套 API、Web、Android、iOS 与容器共 10 项 CI 检查通过。
- IOS-004 使用按用户摘要分区的版本化 JSON 队列，原图只允许来自当前用户私有捕获目录；队列原子写入并使用首次解锁后的完整文件保护，重复捕获 ID 幂等忽略。
- 上传处理器创建服务端项目与上传会话，流式计算整图 SHA-256；恢复时只跳过服务端 `received_chunks` 明确确认的分片，逐片校验哈希回执，完成响应丢失后通过已完成上传与 `page_id` 幂等收敛。
- `401` 只尝试一次现有刷新令牌流程；断网、`408`、`429` 和 `5xx` 保持幂等键等待重试，上传会话过期才轮换幂等键。登录用户与队列所有者不一致时暂停，禁止跨账号接管。
- `BGProcessingTask` 仅在系统授予执行时间且网络可用时恢复队列，过期会取消当前任务并保留可重入状态；不宣称后台任务会按固定时间执行。
- 拍照成功后先保存不可变原图，再持久化入队并触发前台处理/后台调度；界面区分“已保存并入队”和“原图已保存但入队失败”。
- 新增队列持久化、跨用户拒绝、上传过期轮换、服务端确认分片、完成收敛、单次刷新、断网证据保留、错误回执拒绝和账号隔离测试。
- 本地通过 Ruff/格式、iOS 契约 `8 passed`、全量 Python `170 passed, 5 skipped`、覆盖率 `88.28%`、迁移漂移、H5 `33 passed`、Chromium E2E/axe `3 passed`、管理后台语法和差异检查。Windows 没有 XcodeGen、Swift、Xcode、Gradle 和 Docker；Swift 编译与 Simulator 测试必须等待 macOS CI，不能把契约测试记为编译通过。
- 提交 `74b9aff` 的推送与 PR 两套 API、Web、Android、iOS 和容器共 10 项检查全部通过；两个 iOS 作业均完成固定 XcodeGen 工程生成、Xcode 16.4 Simulator 编译和全部 Swift 单元测试。

- IOS-002 已由 PR #38 合并到主线，中文 squash 提交为 `2944430`；最终文档头两套 API、Web、Android、iOS 与容器共 10 项 CI 检查通过。
- IOS-003 三个首页模式已进入同一 AVFoundation 后摄拍摄页，包含权限、预览、点按对焦、曝光补偿、手动快门和连续拍摄状态机；质量警告不禁用快门。
- 视频帧每 250 毫秒抽样亮度、梯度清晰度和高光比例，Vision 同时提供文档矩形与置信度；阈值只生成提示，不声称替代服务端复核或真实样本校准。
- 拍照使用 `fileDataRepresentation()` 的 JPEG 原始数据，不进行裁切或增强；原图与 JSON 方向/尺寸/质量/矩形证据成对写入当前用户摘要目录，任一写入失败都会清理残留。
- 新增相机用途双语说明、状态机、质量指标、方向映射、用户隔离原图存储测试和 iOS 工程安全契约；本地通过 Ruff/格式、iOS 契约 `7 passed`、全量 Python `169 passed, 5 skipped`、覆盖率 `88.28%`、API 兼容、迁移升级/漂移、H5 `33 passed`、Chromium E2E/axe `3 passed`、管理后台语法和差异检查。
- 首轮提交 `d19c7ee` 的 macOS 编译发现多语句计算属性缺少显式返回；修复同时改用 iOS 17 的 `videoRotationAngle` API，避免继续依赖已弃用的 `AVCaptureVideoOrientation`。
- 修复提交 `2449395` 的推送与 PR 两套 API、Web、Android、iOS 和容器共 10 项检查全部通过；两个 iOS 作业均完成工程生成、Xcode 16.4 Simulator 编译和全部 Swift 单元测试。

- IOS-001 已由 PR #37 合并到主线，中文 squash 提交为 `4cc0a18`；最终代码头两套 API、Web、Android、iOS 与容器共 10 项 CI 检查通过。
- IOS-002 已接入注册、短信挑战、本地登录、`/v1/me` 会话恢复、一次性刷新令牌轮换和退出；接口字段与现有 H5/Android 客户端保持一致。
- 访问令牌、刷新令牌和稳定设备 ID 保存到 iOS Keychain，使用 `AfterFirstUnlockThisDeviceOnly`，设备 ID 与可清除的会话项分离。
- API 客户端默认使用不可解析的 `https://api.invalid/`，只接受 HTTPS 或显式回环 HTTP；统一发送设备 ID、百分号编码设备名和 `ios` 平台头，认证请求才附带 Bearer 令牌。
- 项目缓存按用户 ID 的 SHA-256 目录分区，退出时即使服务端不可达也清除当前用户会话和缓存，不清除其他用户数据。
- SwiftUI 增加中英文登录/注册界面、短信挑战状态、会话恢复和本地退出提示；当前尚未加入企业微信入口，该能力不在 IOS-002 交付范围。
- 新增身份模型、Keychain、API 请求头/错误、刷新恢复、注销失败清理和用户缓存隔离单元测试；本地通过 Ruff/格式、iOS 工程契约 `5 passed`、全量 Python `167 passed, 5 skipped`、覆盖率 `88.28%`、API 兼容、迁移升级/漂移、H5 `33 passed`、Chromium E2E/axe `3 passed`、管理后台语法和差异检查。
- 首轮提交 `8dbad86` 已在两套 macOS 作业成功完成 Swift 编译；Simulator 仅有请求体断言失败。`URLProtocol` 接收的上传体可能转换为 `httpBodyStream`，测试读取逻辑同时支持 `httpBody` 与流后重跑，不修改产品请求协议。
- 修复提交 `284da8e` 的推送与 PR 两套 API、Web、Android、iOS 和容器共 10 项检查全部通过；两个 iOS 作业均完成工程生成、Xcode 16.4 Simulator 编译和全部 Swift 单元测试。

- AND-006 已由 PR #36 合并到主线，中文 squash 提交为 `4709c61`；最终文档头两套 API、Web、容器与 Android 共 8 项 CI 检查通过。
- IOS-001 使用 `project.yml` 作为唯一工程规范，固定 XcodeGen `2.46.0` 官方发布 ZIP 与 SHA-256；生成的 `.xcodeproj` 和本地工具目录不提交。
- GitHub CI 新增 `macos-15` 作业并显式选择 Xcode 16.4，不依赖 `macos-latest` 默认版本；使用无签名 iPhone 16 Pro Simulator 执行应用编译和单元测试。
- 新增应用/测试 Target、共享 Scheme、iOS 17 最低版本和开发占位 Bundle ID；正式 Bundle ID、Team 与签名参数未冻结且不进入当前配置。
- 首页扫描模式抽成稳定枚举并增加单元测试；所有可见首页文案补齐英文和简体中文资源。
- 本地通过 Ruff/格式、iOS 配置契约 `4 passed`、全量 Python `166 passed, 5 skipped`、覆盖率 `88.28%`、API 兼容、迁移升级/漂移、H5 `33 passed`、Chromium E2E/axe `3 passed`、管理后台语法和差异检查。Windows 无法运行 XcodeGen、Xcode 与 Simulator，必须等待 macOS CI，不能把 YAML 契约测试记为 Swift 编译通过。
- 首轮提交 `915ee44` 的 iOS CI 在哈希校验通过后发现官方 ZIP 顶层为包含 `bin` 与 `share` 的目录，脚本误把目录当作单一可执行文件。提交 `51b182c` 保留完整发布目录并补充结构契约测试，不绕过摘要或版本门禁。
- `51b182c` 的推送与 PR 两套 API、Web、Android、iOS、容器共 10 项检查全部通过；两个 iOS 作业均完成工程生成、Xcode 16.4 Simulator 编译和 Swift 单元测试。

- AND-005 已由 PR #35 合并到主线，中文 squash 提交为 `649b441`；最终头两套 API、Web、容器与 Android 共 8 项 CI 检查通过。
- AND-006 新增 `:core:update` 纯 JVM 模块，使用固定 ECDSA P-256 公钥和 SHA-256 验证原始清单字节，篡改后在解析和下载前拒绝；该算法覆盖 Android API 26 起的目标系统。
- 已校验清单版本、应用包名、版本号、最低支持版本、HTTPS APK 地址、APK SHA-256 和 APK 签名证书摘要格式；APK 文件哈希使用流式读取和定时安全比较。
- 提交 `8b98466` 的推送 CI 4 项全部通过，包含新增更新核心单元测试及既有 Android 编译/Lint 门禁。
- 新增 `:feature:update`，只在完整安全配置下启用；禁止重定向和带凭据、查询、片段的固定 URL，限制清单、签名与 APK 响应大小。
- APK 下载到应用私有临时文件并校验精确大小、SHA-256、包名、版本和发布/已安装证书，提交后在打开系统安装器前再次校验；应用不执行静默安装。
- 设置页提供每日自动检查、手动检查、下载和明确安装动作；未知来源权限缺失时只打开本应用授权页，异常时返回稳定拒绝结果。
- 新增 Python 清单生成器，使用独立 ECDSA P-256 私钥签署规范 JSON；正式私钥、APK keystore、带令牌地址和真实发布清单不得进入仓库。
- 本地通过 Ruff/格式、`162 passed, 5 skipped`、覆盖率 `88.28%`、API 兼容、迁移升级/漂移、H5 `33 passed`、Chromium E2E/axe `3 passed`、管理后台语法、双语资源键和差异检查。当前机器没有 Gradle、JDK/Android SDK 与 Docker 命令，这些本地缺项已由 GitHub CI 覆盖。
- 完整实现首轮提交 `c36b42c` 的 API、Web 与容器通过；Android 编译发现 `:core:update` 的公开构造签名暴露 `Json` 类型但依赖仍为内部实现。提交 `4676b90` 将该依赖改为 API 边界，不跳过测试。
- `4676b90` 的推送与 PR 两套 API、Web、容器和 Android 共 8 项检查全部通过；Android 完成核心/更新功能/Robolectric/应用测试、应用编译和 `lintDebug`。
- 正式分发渠道、更新域名、正式公钥和签名材料尚未冻结，继续作为稳定版本后的外部门禁；默认配置不得指向任何真实发布源。

- AND-004 已由 PR #34 合并到主线，中文 squash 提交为 `9b19932`；最终头的 API、Web、容器与 Android 共 8 项 CI 检查通过。
- 新增 `:feature:workspace`，接入项目/页面恢复、完整页序、旋转、四角/滤镜编辑、复核、PDF/JPG 导出和分享入口。
- 页面预览与导出均使用带会话的流式下载；导出制品校验长度与 SHA-256 后才原子落入分享目录，失败会删除临时文件。
- `FileProvider` 只开放 `cache/exports/`，分享前再次检查 canonical 父目录，页面预览、令牌和私有真实路径不会交给第三方应用。
- 设置页接入完整手机号、强验证短信和用户名确认的账号删除申请；登录页接入冷静期撤销。
- 服务端接受删除后，客户端按用户取消上传链、清理该用户私有原图和 Room 队列；清理失败会提示通过系统设置清除应用存储，不静默宣称成功。
- 新增网络契约、仓储下载、表单、页序和 Room 用户隔离测试；Android 编译、Lint、模拟器与真机结果尚未产生。

`AND-005` 计划门禁：

```text
python -m ruff format --check .
python -m ruff check .
python -m pytest --cov=services --cov-report=term-missing -q
python tools/api_compatibility.py
python -m services.api.app.migrations upgrade
python -m services.api.app.migrations drift
python -m services.api.app.migrations check
npm --prefix apps/h5 ci
npm --prefix apps/h5 test
npm --prefix apps/h5 run test:e2e
gradle -p apps/android :core:network:test :core:security:testDebugUnitTest :core:upload:test :data:repository:test :data:local:testDebugUnitTest :feature:capture:testDebugUnitTest :feature:sync:testDebugUnitTest :feature:workspace:testDebugUnitTest :app:testDebugUnitTest :app:lintDebug
git diff --check
```

本地结果：137 个 Python 文件格式与 Ruff、OpenAPI 当前/上一代客户端兼容、迁移升级/漂移/版本、CI YAML、14 个 Android XML、应用与工作区双语资源键和差异检查通过；后端 `156 passed, 5 skipped`，应用代码覆盖率 `88.28%`；H5 `33 passed`，Chromium E2E/axe `3 passed`，管理后台 JavaScript 语法通过。本机未安装 JDK、Gradle 与 Android SDK，因此 Android 编译、单元测试和 Lint 将由固定 GitHub CI 环境验证；该限制不替代模拟器和真机人工验收。

首轮推送提交 `0fd95b0` 的 API、Web 与容器 CI 通过；Android 仓储测试发现落盘防冲突前缀被错误暴露为用户下载文件名。修复将安全存储名与展示名分离，继续保留制品 ID 前缀避免缓存覆盖，分享界面使用服务端原始文件名。

第二轮提交 `9c56f77` 的 API、Web 与容器 CI 通过；Android 编译发现新增可选展示名参数插入了既有位置参数中间，使页面预览调用的空哈希被错误绑定为非空展示名。修复把可选展示名移到参数列表末尾，保持既有位置调用兼容。

第三轮提交 `9491c24` 的 API、Web 与容器 CI 通过，仓储测试已越过此前失败；Android 编译发现 Compose `RowScope.weight` 被显式导入时解析到同文件内部属性。移除该错误导入，让 `Row` 作用域直接解析公开成员扩展，不改变布局行为。

第四轮最终代码头 `9f1755f` 的两套 API、Web、容器与 Android 共 8 项检查全部通过。Android 完成网络/仓储/Room/同步/工作区/应用单元测试、应用编译和 `lintDebug`；真实目标应用分享、删除与运行中 Worker 并发、真实短信撤销、动态字体、TalkBack 和目标真机仍保留人工验收，不以 CI 结果替代。

## 已完成前置工作包证据

- AND-003 已由 PR #33 合并到主线，中文 squash 提交为 `b238992`；三模式 CameraX 预览、点按对焦、曝光补偿、质量提示、手动快门和原图保护已完成。
- 新增 `:core:upload` 队列协议与 `:feature:sync` WorkManager/续传模块；应用捕获成功只有在原图持久化入队后才显示成功。
- Room 从 v1 升级到 v2，新增用户分区的本地上传项目与页面队列；显式迁移保留已有项目缓存，不使用破坏性重建。
- 同一本地项目使用 WorkManager 唯一工作链和联网约束；登录恢复会重新调度当前用户队列，换用户不会处理其他用户原图。
- 原图流式计算 SHA-256，创建上传会话后只跳过服务端 `received_chunks` 确认的分片；每个二进制分片携带并校验独立哈希回执。
- 断网、超时、`408`、`429` 和 `5xx` 保持幂等键并指数退避；上传过期才轮换幂等键；完成响应丢失可由服务端 `page_id` 收敛。
- `401` 先复用一次性刷新令牌流程，刷新失败进入等待登录；本地文件缺失、分片计划或回执不一致进入不可安全重试的失败状态。
- 入队仅接受应用私有 `files/captures/originals` 的 canonical 路径，拒绝外部路径和目录穿越；成功上传不删除原图。

`AND-004` 计划门禁：

```text
python -m ruff format --check .
python -m ruff check .
python -m pytest --cov=services --cov-report=term-missing -q
python tools/api_compatibility.py
python -m services.api.app.migrations upgrade
python -m services.api.app.migrations drift
python -m services.api.app.migrations check
npm --prefix apps/h5 ci
npm --prefix apps/h5 test
npm --prefix apps/h5 run test:e2e
gradle -p apps/android :core:network:test :core:security:testDebugUnitTest :core:upload:test :data:repository:test :data:local:testDebugUnitTest :feature:capture:testDebugUnitTest :feature:sync:testDebugUnitTest :app:testDebugUnitTest :app:lintDebug
git diff --check
```

Android 门禁将验证 Room v1→v2 迁移、队列用户隔离、服务端确认分片恢复、断网重试幂等键、过期轮换、二进制请求契约、WorkManager/应用编译和 Lint。本机未安装 Android 工具链，模拟器、真机网络切换和 staging 服务端重启继续保留人工验收。

本地结果：95 个 Python 文件格式与 Ruff、OpenAPI 客户端兼容、迁移模型漂移、CI YAML、Android XML、兼容策略 JSON 和差异检查通过；后端 `156 passed, 5 skipped`，应用代码覆盖率 `88.28%`；H5 `33 passed`，Chromium E2E/axe `3 passed`。本机未安装 Docker、JDK、Gradle 与 Android SDK，因此 Compose 配置以及 Android 的 Room/Robolectric、续传处理器、应用编译和 Lint 交由 PR CI 验证；缺少本机工具链不是产品门禁通过证据。

首轮推送提交 `78e5b94` 的 API、Web 与容器 CI 通过；Android 编译发现既有仓储测试的 `ScanApi` Fake 未实现本工作包新增的项目创建与上传方法。修复补齐测试替身的完整接口边界，保持未使用的方法显式失败，等待第二轮验证。

第二轮提交 `483fef9` 的 API、Web 与容器 CI 通过；Android 编译继续发现 suspend 成员函数引用不能直接传给 `let`，以及跨模块可空属性不能依赖智能类型转换。修复改为显式分支调用并在完成态收窄 `page_id`，同时消除测试替身属性对 Kotlin `error` 函数的名称遮蔽，等待后续验证。

后续提交 `ac5fbc3` 已越过主代码编译，Android 单元测试编译发现 `PageDto` 的公开字段暴露 `JsonElement`，但 `:core:network` 将其依赖声明为内部实现。修复把序列化 JSON 调整为 API 依赖，使公开 DTO 的完整类型在消费模块可解析，等待下一轮验证。

提交 `8b11f39` 已进入应用编译和 Room/Robolectric 执行阶段：应用模块需要显式声明其实际消费的 `:core:upload` 类型；新增 Room 测试未绑定 Robolectric Runner，导致 Android Application 上下文未初始化。修复补齐模块依赖和两类 Room 测试 Runner，不用跳过测试或改成破坏性迁移。

提交 `a6dffeb` 的 API、Web、容器与 Android CI 全部通过；Android 完整执行 Room v1→v2 迁移、用户隔离队列、续传处理器、既有模块与应用单元测试、应用编译和 `lintDebug`。PR #34 已创建，真实弱网、进程强杀、服务端重启和大文件门禁仍等待目标设备与 staging，未被 CI 结果替代。

- AND-002 已由 PR #32 合并到主线，中文 squash 提交为 `60bac1e`；认证仓储、Keystore 会话、Room 用户分区缓存、Compose 登录注册与退出清理已完成。
- 新增 `:feature:capture`，将 CameraX 生命周期、状态机、质量提示和原图捕获从 `:app` 分离；模块不依赖认证、网络或仓储。
- 首页智能扫描、试卷净化和连续扫书入口已传入明确的 `CaptureMode`，三种模式共用后摄预览，底部导航在相机内隐藏。
- CameraX 使用 `KEEP_ONLY_LATEST` 在独立线程分析 Y 平面；最多每 250 毫秒更新亮度、相邻抽样差和极亮比例提示，不阻塞预览。
- 用户可点按预览触发 AF/AE、使用设备支持范围内的曝光补偿，并在相机就绪后手动快门；没有倒计时或自动拍摄。
- 原图写入应用私有 `files/captures/originals`，文件名不含用户信息；低质量只提示不禁拍，保存失败不创建成功状态。
- 连续扫书自动快门仍属于 `BOOK-001`，上传和后台恢复仍属于 `AND-004`，当前不以占位逻辑宣称完成。

`AND-003` 计划门禁：

```text
python -m ruff format --check .
python -m ruff check .
python -m pytest --cov=services --cov-report=term-missing -q
python tools/api_compatibility.py
python -m services.api.app.migrations upgrade
python -m services.api.app.migrations drift
python -m services.api.app.migrations check
npm --prefix apps/h5 ci
npm --prefix apps/h5 test
npm --prefix apps/h5 run test:e2e
gradle -p apps/android :core:network:test :core:security:testDebugUnitTest :data:repository:test :data:local:testDebugUnitTest :feature:capture:testDebugUnitTest :app:testDebugUnitTest :app:lintDebug
git diff --check
```

本机已通过差异检查、Android Manifest/双语资源 XML 解析和中英文资源键一致性检查。本机未安装 JDK、Gradle 与 Android SDK，CameraX/Compose 编译、拍摄状态机与质量评估单元测试、应用单元测试和 Lint 等待 GitHub CI；模拟器和真机不因 CI 通过而自动验收。

首轮推送 CI 的 API、Web 和容器门禁通过；Android 编译发现 `:app` 移除旧 Room 依赖后仍直接调用 `Room.databaseBuilder`。修复把数据库创建工厂收回 `:data:local`，应用层只调用 `SmartScanDatabase.open`，不把 Room API 再泄漏回应用模块，等待重跑验证。

第二轮 Android 编译确认返回 `SmartScanDatabase` 仍会让应用编译器解析其 `RoomDatabase` 父类。修复进一步把公开工厂返回类型收窄为 `UserScopedCache`，数据库与 DAO 类型完全停留在 `:data:local`，应用层不再感知 Room，等待第三轮验证。

第三轮提交 `302dc89` 的 API、Web、容器和 Android CI 已全部通过，PR #33 已创建。Android 在固定 JDK 17、Gradle 8.9 与 SDK 35 环境执行 187 个任务，完成拍摄状态机/质量评估、既有模块与应用单元测试、应用编译和 `lintDebug`，`BUILD SUCCESSFUL`；该结果不替代 CameraX 真机验收。

- AND-001 已由 PR #31 合并到主线，中文 squash 提交为 `41bf07d`；领域、网络、仓储与应用模块、Compose 导航、HTTPS 配置和 Android CI 基线已完成。
- AND-002 已核对并接入服务端注册、登录、刷新、注销与 `/v1/me` 契约。
- 注册、登录、验证码申请、启动恢复、一次性刷新与注销已进入认证仓储和 Compose 产品入口；认证失败不保留半完成会话。
- Keystore 使用 AES-GCM 信封加密会话；损坏密文自清理，令牌不进入 Room、URL 或日志。
- Room 项目缓存使用 `(owner_user_id, id)` 复合主键，所有访问显式传入用户 ID；远端失败只回退当前用户缓存。
- 远端注销失败仍清理加密会话与当前用户缓存，本地两项清理互不跳过。
- H5-005 已由 PR #30 合并到主线，中文 squash 提交为 `6d20db5`；M4 桌面自动化门禁完成，真实企微、短信、相机、弱网、系统分享和屏幕阅读器继续保留人工验收。
- Android 工程已拆分 `:core:model`、`:core:network`、`:data:repository` 和 `:app`，依赖方向保持从应用到仓储/网络再到领域模型。
- Compose 已建立首页、项目和设置三个稳定导航入口；项目与设置业务页由后续工作包接入，不以占位界面宣称功能完成。
- Retrofit/OkHttp 客户端已建模项目、页面、任务和导出读取接口，项目仓储完成 DTO 到领域模型映射及稳定错误分类。
- 远端 API 根地址强制 HTTPS，禁止凭据、查询与片段；HTTP 仅能在测试显式允许回环地址。默认使用不可解析的 `.invalid` 域名，不携带真实令牌。
- `MockWebServer` 验证项目请求路径、设备头、Bearer 头和新增可选字段兼容；兼容矩阵只登记已进入仓储产品链路的项目列表接口。
- 提交前自审发现通用 `data/` 忽略规则误伤 Android 仓储模块，已增加仅针对 `apps/android/data` 的例外并核对实现提交包含全部 34 个预期文件。

`AND-002` 计划门禁：

```text
python -m ruff format --check .
python -m ruff check .
python -m pytest --cov=services --cov-report=term-missing -q
python tools/api_compatibility.py
python -m services.api.app.migrations upgrade
python -m services.api.app.migrations drift
python -m services.api.app.migrations check
npm --prefix apps/h5 ci
npm --prefix apps/h5 test
npm --prefix apps/h5 run test:e2e
gradle -p apps/android :core:network:test :core:security:testDebugUnitTest :data:repository:test :data:local:testDebugUnitTest :app:testDebugUnitTest :app:lintDebug
git diff --check
```

本机结果：`156 passed, 5 skipped`，应用代码覆盖率 `88.28%`；134 个 Python 文件格式、Ruff、OpenAPI 兼容、迁移升级/漂移/版本、H5 `33 passed`、Chromium E2E 与 axe `3 passed`、JavaScript 语法、配置解析、密钥模式和差异检查均通过。5 项 PostgreSQL 专属测试及 Android 编译、Room/Robolectric、应用单元测试和 Lint 等待 PR CI；本机未安装 JDK、Gradle 与 Android SDK。

首轮推送 CI 的 API、Web 和容器门禁通过；Android 在 `:data:local:kaptDebugKotlin` 暴露 Room 2.6.1 只能读取 Kotlin 2.0 元数据、无法处理工程 Kotlin 2.1 元数据的问题。修复统一升级 Room runtime、KTX、compiler 和 testing 到 2.7.2，保留全部 Android 测试与 Lint 门禁。修复提交 `f435d3b` 的 API、Web、容器与 Android CI 已全部通过，PR #32 已创建；Android 使用固定 JDK 17、Gradle 8.9 与 SDK 35 完成 network/security/repository/local/app 单元测试和 `lintDebug`。

`AND-001` 计划门禁：

```text
python -m ruff format --check .
python -m ruff check .
python -m pytest --cov=services --cov-report=term-missing -q
python tools/api_compatibility.py
python -m services.api.app.migrations upgrade
python -m services.api.app.migrations drift
python -m services.api.app.migrations check
node --check apps/h5/app.js
node --check apps/h5/auth-client.js
node --check apps/h5/camera.js
node --check apps/h5/i18n.js
node --check apps/h5/page-editor.js
node --check apps/h5/project-files.js
node --check apps/h5/resumable-upload.js
node --check apps/admin-web/app.js
npm --prefix apps/h5 ci
npm --prefix apps/h5 test
npm --prefix apps/h5 run test:e2e
gradle -p apps/android :core:network:test :data:repository:test :app:testDebugUnitTest :app:lintDebug
git diff --check
```

本机结果：`156 passed, 5 skipped`，应用代码覆盖率 `88.28%`；133 个 Python 文件格式、Ruff、OpenAPI 兼容、迁移升级/漂移/版本、H5 `33 passed`、Chromium E2E 与 axe `3 passed`、JavaScript 语法、CI YAML、Android Manifest、兼容策略 JSON、密钥模式和差异检查均通过。5 项 PostgreSQL 专属测试及 Android 编译等待 PR CI 复核。本机未安装 JDK、Gradle 与 Android SDK，Android JVM 单元测试、应用单元测试和 Lint 将由固定 JDK 17、Gradle 8.9 与 Android 35 SDK 的 GitHub CI 执行；这不等同于模拟器或真机验收。

PR #31 最终代码提交 `a2fb25a` 的两套 CI 全部通过：PostgreSQL 17 环境 `161 passed`、应用代码覆盖率 `88.54%`；Web 的 33 项单元测试和 3 项 Chromium E2E/axe、容器门禁均通过；Android 使用 JDK 17、Gradle 8.9 与 Android 35 SDK 完成网络/仓储 JVM 单元测试、应用单元测试和 `lintDebug`，Gradle `BUILD SUCCESSFUL`。前两轮分别暴露废弃 SDK `tools` 包和 `sdkmanager` 路径问题；进入编译后依次发现仓储直接依赖缺失及相机硬件声明问题，均按模块边界和文件上传兜底的真实语义修复后重跑，没有跳过测试或关闭 Lint。模拟器和真机仍是后续人工门禁。

`H5-005` 本地结果：`156 passed, 5 skipped`，应用代码覆盖率 `88.28%`；132 个 Python 文件格式、Ruff、OpenAPI 兼容、迁移升级/漂移/版本、H5 `33 passed`、Chromium E2E 与 axe `3 passed`、JavaScript 语法和差异检查均通过。PR #30 CI 在 PostgreSQL 17 环境 `161 passed`，覆盖率 `88.54%`；Web 的 33 项单元测试和 3 项 Chromium E2E/axe、容器门禁全部通过。

`H5-004` 本地结果：`156 passed, 5 skipped`，覆盖率 `88.28%`，H5 `29 passed`。PR #29 CI 在 PostgreSQL 17 环境 `161 passed`，覆盖率 `88.54%`；Web 与容器门禁全部通过。

`H5-003` 本地结果：`156 passed, 5 skipped`，应用代码覆盖率 `88.28%`；H5 `25 passed`，OpenAPI、迁移、JavaScript 和差异检查通过。PR #28 CI 在 PostgreSQL 17 环境 `161 passed`，覆盖率 `88.54%`；Web 与容器门禁全部通过。

- API-001 已由 PR #25 合并到主线，中文 squash 提交为 `4a76fb9`；当前与上一代契约继续由 CI 双门禁保护。
- H5 登录请求现在发送稳定设备标识，获得短期访问令牌和单次轮换刷新令牌；并发 `401` 共用一次刷新，失败后清理会话。
- 凭据只原子保存在标签页 `sessionStorage`，设备 ID 单独保存在 `localStorage`；旧版长期访问令牌键会被清理。
- 企业微信授权、回调、可信手机号直接登录、缺手机号短信绑定、冲突错误和安全退出已接入双语界面。
- 企微回调增量返回完整设备会话，契约修订为 `2026-10-20.2`；H5 实际消费的认证操作已登记到兼容矩阵。
- Mock 和自动测试只证明本地契约；真实企微租户、真实短信、HTTPS Cookie 与 Android 企业微信内置浏览器保持人工验收。

`H5-001` 本地门禁：

```text
python -m ruff format --check .
python -m ruff check .
python -m pytest --cov=services --cov-report=term-missing -q
python tools/api_compatibility.py
python -m services.api.app.migrations upgrade
python -m services.api.app.migrations drift
python -m services.api.app.migrations check
node --check apps/h5/app.js
node --check apps/h5/auth-client.js
node --check apps/h5/camera.js
node --check apps/h5/resumable-upload.js
node --check apps/admin-web/app.js
npm test  # apps/h5
git diff --check
```

本地结果：`152 passed, 5 skipped`，应用代码覆盖率 `88.29%`；128 个 Python 文件格式、Ruff、当前/上一代 OpenAPI 兼容检查、迁移升级/漂移/版本、H5 `17 passed`、JavaScript 语法和差异检查均通过。5 项 PostgreSQL 专属测试按本地环境预期跳过，等待 PR CI 复核。

PR #26 CI 结果：PostgreSQL 17 环境 `157 passed`，应用代码覆盖率 `88.56%`；H5 `17 passed`，OpenAPI 兼容、数据库漂移、Web 和容器门禁均通过。该结果不替代真实企微租户、短信、HTTPS Cookie 或 Android 企业微信内置浏览器验收。

- FILE-001 已由 PR #24 合并到主线，中文 squash 提交为 `d8025b8`；生产 TLS、大文件并发、磁盘满和备份恢复继续保留 OPS staging 门禁。
- API-001 使用 `openapi.json` 固定当前运行时契约，并以独立 `openapi-baseline.json` 固定仍受支持的上一代客户端基线。
- 机器可读兼容策略只登记 H5 和管理后台当前实际消费的 `operationId`；Android/iOS 仍是骨架，不虚报已接通接口。
- 兼容检查允许新增端点和可选字段，禁止删除旧能力、增加必填项、修改类型/引用/枚举或静默缩短支持窗口。
- 弃用必须同时更新 OpenAPI 与策略，提供替代方案并保留至少 90 天；当前没有登记弃用。
- API 响应新增 `X-SmartScan-API-Version` 和契约修订号；当前 GitHub Actions 显式运行兼容检查器。

`API-001` 本地门禁：

```text
python -m ruff format --check .
python -m ruff check .
python -m pytest --cov=services --cov-report=term-missing -q
python tools/api_compatibility.py
python -m services.api.app.migrations upgrade
python -m services.api.app.migrations drift
python -m services.api.app.migrations check
npm test  # apps/h5
node --check apps/h5/app.js
node --check apps/h5/camera.js
node --check apps/h5/resumable-upload.js
node --check apps/admin-web/app.js
git diff --check
```

本地结果：`152 passed, 5 skipped`，应用代码覆盖率 `88.28%`；127 个 Python 文件格式、Ruff、当前/上一代 OpenAPI 兼容检查、删除端点/新增必填字段/枚举变化反例、运行时精确快照、版本响应头、迁移升级/漂移/版本、H5 `8 passed`、JavaScript 语法和差异检查均通过。5 项 PostgreSQL 专属测试按本地环境预期跳过，等待 PR CI 复核。

PR #25 CI 结果：PostgreSQL 17 环境 `157 passed`，应用代码覆盖率 `88.55%`；OpenAPI 当前契约兼容上一代客户端基线，数据库未检测到遗漏迁移，Web 与容器门禁均通过。

`FILE-001` 本地门禁：

```text
python -m ruff format --check .
python -m ruff check .
python -m pytest --cov=services --cov-report=term-missing -q
python -m services.api.app.migrations upgrade
python -m services.api.app.migrations drift
python -m services.api.app.migrations check
npm test  # apps/h5
node --check apps/h5/app.js
node --check apps/h5/camera.js
node --check apps/h5/resumable-upload.js
node --check apps/admin-web/app.js
python -c "解析 Compose 并断言 X-Accel 前缀与 Nginx 只读存储卷"
git diff --check
```

本地结果：`149 passed, 5 skipped`，应用代码覆盖率 `88.23%`；124 个 Python 文件格式、Ruff、`0017` 空库/旧版本升级与降级、上传取消降级映射、模型漂移、迁移版本、OpenAPI 快照、H5 `8 passed`、JavaScript 语法、Compose X-Accel 映射和差异检查均通过。5 项 PostgreSQL 专属测试按本地环境预期跳过，等待 PR CI 的 PostgreSQL 17 服务复核；本机无 Docker，完整 `docker compose config` 由 PR CI 执行。

PR #24 CI 结果：PostgreSQL 17 环境 `154 passed`，应用代码覆盖率 `88.49%`；API、Web/H5 和 Compose/容器 3 项全部通过，迁移模型漂移为 `No new upgrade operations detected`。该绿灯证明 `0017` 原生枚举转换、PostgreSQL 项目清理状态、Nginx 配置和只读存储卷通过，不替代真实 TLS、大文件 Range 并发、磁盘满或备份恢复验收。

上一工作包完成摘要：

`EXPORT-001` 本地门禁：

```text
python -m ruff format --check .
python -m ruff check .
python -m pytest --cov=services --cov-report=term-missing -q
python -m services.api.app.migrations upgrade
python -m services.api.app.migrations drift
python -m services.api.app.migrations check
npm test  # apps/h5
node --check apps/h5/app.js
node --check apps/h5/camera.js
node --check apps/h5/resumable-upload.js
node --check apps/admin-web/app.js
git diff --check
```

本地结果：`143 passed, 5 skipped`，应用代码覆盖率 `88.46%`；118 个 Python 文件格式、Ruff、`0016` 空库升级与降级、模型漂移、迁移版本、OpenAPI 快照、H5 `8 passed`、JavaScript 语法和差异检查均通过。5 项 PostgreSQL 专属测试按本地环境预期跳过，等待 PR CI 的 PostgreSQL 17 服务复核。首次 Web 命令误在仓库根目录执行，因根目录无 `package.json` 返回 `ENOENT`；切换到 `apps/h5` 后同一测试命令 8 项全部通过，这不是产品回归。

PR #23 CI 结果：PostgreSQL 17 环境 `148 passed`，应用代码覆盖率 `88.75%`；API、Web/H5 和 Compose/容器 3 项全部通过，迁移模型漂移为 `No new upgrade operations detected`。该绿灯证明 `0016` 在 PostgreSQL、ReportLab 依赖安装、导出契约和容器配置下通过；不替代真实 PDF 视觉、超大项目内存峰值或真实中文文本复制验收。

上一工作包完成摘要：

- JOB-001 已由 PR #21 合并到主线，合并提交为 `1f5094b`。
- OCR-001 使用固定 `paddleocr==3.7.0`、`paddlepaddle==3.3.1` 的 CPU 本地适配器；模型包从只读目录加载并按版本与全部文件 SHA-256 校验，生产启动禁止关闭或首次请求联网下载。
- 已实现 0°、90°、180°、270° 四方向识别与置信/版式融合，每次推理后续租；非零方向没有明确优势时保持 0°，自动方向只作用于处理图，原图继续不可变。
- `0015` 已增加与活动页面结果版本关联的 OCR 全文、行框、模型、置信度、方向和状态；手动旋转会使旧 OCR 失效，旧 `ocr_text` 兼容迁移为 `legacy`。
- 标题候选过滤手机号、18 位证件号、页码、非法字符、重复扩展名和 Windows 保留名；建议名称不覆盖用户标题，无可信标题时按 locale 回退日期名称。
- 已覆盖离线模型适配参数/结果解析、清单篡改、方向阈值、敏感标题、Worker 失败重试、原图保留、页面 IDOR/管理员审计、迁移降级和 OpenAPI 增量契约。

`OCR-001` 提交前全量检查：

```text
python -m ruff format --check .
python -m ruff check .
python -m pytest --cov=services --cov-report=term-missing -q
python -m services.api.app.migrations upgrade
python -m services.api.app.migrations drift
python -m services.api.app.migrations check
npm test  # apps/h5
node --check apps/h5/app.js
node --check apps/h5/camera.js
node --check apps/h5/resumable-upload.js
node --check apps/admin-web/app.js
git diff --check
```

本地结果：`140 passed, 5 skipped`，应用代码覆盖率 `88.80%`；114 个 Python 文件格式、Ruff、`0015` 空库/旧版本升级与降级、模型漂移、迁移版本、OpenAPI 快照、H5 `8 passed`、JavaScript 语法、Compose YAML/只读挂载解析和差异检查均通过。5 项 PostgreSQL 专属测试按本地环境预期跳过，等待 PR CI 的 PostgreSQL 17 服务复核。本机未安装 Docker，`docker compose config` 等待 PR CI 执行；本地 PyYAML 已验证锚点展开前的 YAML 结构与 OCR 只读挂载。

首次聚焦门禁曾发现全角中文冒号未清理、一个布尔表达式和未使用变量问题；补齐全角非法字符后重跑为 `31 passed`。首次全量门禁的唯一失败是新增测试误把既有审计成功值断言成 `success`，保持仓库统一的 `allowed` 契约后，OCR 专项 `3 passed`、最终全量 `140 passed`。失败均已定位修复，没有放宽方向、隐私、权限或迁移断言。

真实 PP-OCRv6 模型包、已授权固定数据集、文字方向正确率 `≥98%`、CPU 耗时/内存和双 Worker 容量仍等待人工验收；自动化假引擎和适配器契约绿灯不得替代这些外部门禁。

PR #22 CI 结果：PostgreSQL 17 环境 `145 passed`，应用代码覆盖率 `89.11%`；两组 API、Web/H5 和 Compose/容器检查共 6 项全部通过，迁移模型漂移为 `No new upgrade operations detected`。该绿灯证明 `0015` 可在 PostgreSQL 升级、离线适配契约、四方向规则、敏感命名、页面权限和 Compose 只读模型挂载通过，不代表真实模型质量、容量或发布模型包已经验收。

上一工作包完成摘要：

- `0014` 已把旧作业状态兼容迁移为排队、基础处理、基础就绪、可选增强、就绪、分级失败和取消，并新增租约、心跳、退避、阶段时间戳和结果版本关联。
- Worker 现在通过随机租约令牌领取及续租；过期抢占、取消和重试都会使旧令牌失效，写结果时再次锁行校验，页面结果与作业终态在同一事务提交。
- 已新增所有者作业详情、取消和手动重试接口；管理员只读遵循既有角色矩阵，跨用户修改统一返回 `404` 并写审计。
- 已覆盖租约过期恢复、旧 Worker 拒绝、指数退避、最终失败、取消竞态、单结果幂等、接口 IDOR、旧库迁移/降级和 PostgreSQL 双 Worker 单次领取。

`JOB-001` 提交前全量检查：

```text
python -m ruff format --check .
python -m ruff check .
python -m pytest --cov=services --cov-report=term-missing -q
python -m services.api.app.migrations upgrade
python -m services.api.app.migrations drift
python -m services.api.app.migrations check
npm test  # apps/h5
node --check apps/h5/app.js
node --check apps/h5/camera.js
node --check apps/h5/resumable-upload.js
node --check apps/admin-web/app.js
git diff --check
```

本地结果：`125 passed, 5 skipped`，应用代码覆盖率 `88.66%`；108 个 Python 文件格式、Ruff、`0014` 空库/旧版本升级与降级、模型漂移、迁移版本、OpenAPI 快照、H5 `8 passed`、JavaScript 语法和差异检查均通过。5 项 PostgreSQL 专属测试按本地环境预期跳过，等待 PR CI 的 PostgreSQL 17 服务复核。

首次聚焦回归曾出现 2 项失败：一项测试未先升级隔离数据库，另一项仍断言 `0013` 中间态；补齐测试数据库升级并按 `0014` 终态断言后重跑为 `31 passed`。随后发现 PostgreSQL 专项测试 import 排序问题，修复后 Ruff 与全量门禁通过。这些失败均为测试装配问题，未通过放宽业务断言规避。

PR #21 CI 结果：PostgreSQL 17 环境 `130 passed`，应用代码覆盖率 `89.00%`；两组 API、Web/H5 和 Compose/容器检查共 6 项全部通过，迁移模型漂移为 `No new upgrade operations detected`。该绿灯证明 `0014` PostgreSQL 枚举迁移、双 Worker 单次领取、崩溃恢复语义和回归门禁通过，不代表真实进程强杀、磁盘满或目标服务器多 Worker 压力已经验收。

`SCAN-001` 提交前全量检查：

```text
python -m ruff format --check .
python -m ruff check .
python -m pytest --cov=services --cov-report=term-missing -q
python -m services.api.app.migrations upgrade
python -m services.api.app.migrations drift
python -m services.api.app.migrations check
npm test  # apps/h5
node --check apps/h5/app.js
node --check apps/h5/camera.js
node --check apps/h5/resumable-upload.js
node --check apps/admin-web/app.js
git diff --check
```

本地结果：`121 passed, 4 skipped`，应用代码覆盖率 `88.57%`；104 个 Python 文件格式、Ruff、`0013` 空库/旧版本升级与降级测试、模型漂移、迁移版本、OpenAPI 快照、H5 `8 passed`、JavaScript 语法和差异检查均通过。4 项 PostgreSQL 专属测试按本地环境预期跳过，等待 PR CI 的 PostgreSQL 17 服务复核。

PR #20 CI 结果：PostgreSQL 17 环境 `125 passed`，应用代码覆盖率 `88.63%`；两组 API、Web/H5 和 Compose/容器检查共 6 项全部通过。该绿灯证明页面版本、复核语义和 `0013` 迁移可在隔离 PostgreSQL 上运行，不代表真实相机质量、授权固定数据集或生产存储门禁已经通过。

`ADMIN-001` 提交前全量检查：

```text
python -m ruff check .
python -m pytest --cov=services --cov-report=term-missing -q
python -m services.api.app.migrations upgrade
python -m services.api.app.migrations drift
python -m services.api.app.migrations check
npm test  # apps/h5
git diff --check
```

本地结果：`117 passed, 4 skipped`，应用代码覆盖率 `87.75%`；Ruff、迁移向前升级至 `0012`、模型漂移、迁移版本、OpenAPI 快照、H5 `8 passed` 和差异检查均通过。4 项 PostgreSQL 专属测试按本地环境预期跳过，等待 PR CI 的 PostgreSQL 17 服务复核。

PR #19 CI 结果：PostgreSQL 17 环境 `121 passed`，应用代码覆盖率 `87.75%`；两组 API、Web/H5 和 Compose/容器检查共 6 项全部通过。该绿灯证明管理权限、审计和迁移可在隔离 PostgreSQL 上运行，不代表生产备份恢复或真实 staging 门禁已经通过。

`ACC-002` 提交前 Python 与迁移检查：

```text
python -m ruff check services migrations tests tools
python -m ruff format --check services migrations tests tools
python -m pytest --cov=services --cov-report=term --cov-fail-under=77 -q
python -m services.api.app.migrations upgrade
python -m services.api.app.migrations drift
python -m services.api.app.migrations check
```

本地结果：`89 passed, 2 skipped`，应用代码覆盖率 `87.18%`；Ruff、54 个 Python 文件格式、迁移升级/漂移/版本、H5 `8 passed`、JavaScript 语法和差异检查均通过。手机号保护专项 32 项通过；两项 PostgreSQL 专属测试按本地环境预期跳过，等待 PR CI 的 PostgreSQL 17 服务复核。

PR #13 CI 结果：PostgreSQL 17 环境 `91 passed`，应用代码覆盖率 `87.18%`；Ruff、54 个 Python 文件格式、迁移升级/漂移、H5 `8 passed`、Web 与 Compose/容器检查全部通过。该绿灯证明加密结构、命名枚举和迁移可以在隔离 PostgreSQL 上运行，不代表真实 Secret 管理、备份恢复或生产轮换演练已经通过。

`ACC-001` 提交前全量检查：

```text
python -m ruff check services migrations tests tools
python -m ruff format --check services migrations tests tools
python -m pytest --cov=services --cov-report=term --cov-fail-under=77 -q
python -m services.api.app.migrations upgrade
python -m services.api.app.migrations drift
python -m services.api.app.migrations check
node --check apps/h5/app.js
node --check apps/h5/camera.js
node --check apps/h5/resumable-upload.js
node --test apps/h5/tests/*.test.js
node --check apps/admin-web/app.js
git diff --check
```

本地结果：`80 passed, 2 skipped`，应用代码覆盖率 `87.24%`；Ruff、50 个 Python 文件格式、迁移升级/漂移/版本、H5 `8 passed`、JavaScript 语法和差异检查均通过。两项 PostgreSQL 专属测试按本地环境预期跳过，等待 PR CI 的 PostgreSQL 17 服务复核。

PR #12 CI 结果：PostgreSQL 17 环境 `82 passed`，应用代码覆盖率 `87.24%`；Ruff、50 个 Python 文件格式、迁移升级/漂移、H5 `8 passed`、Web 与 Compose/容器检查全部通过。该绿灯证明统一身份拆分及迁移在隔离 PostgreSQL 上可运行，不代表真实短信、企业微信租户或生产备份回滚门禁已经通过。

## 已执行验证

`POC-006` 提交前全量检查：

```text
python -m ruff check services migrations tests tools
python -m ruff format --check services migrations tests tools
python -m pytest --cov=services --cov-report=term-missing --cov-fail-under=77
python -m services.api.app.migrations drift
python -m services.api.app.migrations check
node --check apps/h5/app.js
node --check apps/h5/camera.js
node --check apps/h5/resumable-upload.js
node --test apps/h5/tests/*.test.js
node --check apps/admin-web/app.js
git diff --check
```

本地结果：`75 passed, 2 skipped`，应用代码覆盖率 `85.50%`；Ruff、47 个 Python 文件格式、迁移漂移、当前数据库版本、H5 `8 passed`、JavaScript 语法和差异检查均通过。两项 PostgreSQL 专属测试按本地环境预期跳过，当前 Windows 未安装 Docker；两者由 PR CI 复核。目标服务器不可用，未运行 30 分钟正式负载。

PR #11 CI 结果：PostgreSQL 17 环境 `77 passed`，应用代码覆盖率 `85.50%`；Ruff、47 个 Python 文件格式、迁移升级/漂移、Web、H5 `8 passed` 和 Compose/容器检查全部通过。该绿灯验证负载工具，不代表 8 vCPU/16 GB 目标服务器已通过 30 分钟容量门禁。

`POC-005` 提交前全量检查：

```text
python -m ruff check services migrations tests tools
python -m ruff format --check services migrations tests tools
python -m pytest --cov=services --cov-report=term-missing --cov-fail-under=77
python -m services.api.app.migrations drift
python -m services.api.app.migrations check
node --check apps/h5/app.js
node --check apps/h5/camera.js
node --check apps/h5/resumable-upload.js
node --test apps/h5/tests/*.test.js
node --check apps/admin-web/app.js
git diff --check
```

本地结果：`64 passed, 2 skipped`，覆盖率 `85.50%`；Ruff、45 个 Python 文件格式、迁移漂移、当前数据库版本、H5 `8 passed`、JavaScript 语法和差异检查均通过。两项 PostgreSQL 专属测试按本地环境预期跳过，当前 Windows 未安装 Docker；两者由 PR CI 复核。

PR #10 CI 结果：PostgreSQL 17 环境 `66 passed`，覆盖率 `85.50%`；Ruff、45 个 Python 文件格式、迁移升级/漂移、Web、H5 `8 passed` 和 Compose/容器检查全部通过。真实书籍固定集不存在，自动化绿灯只证明几何策略和回退可重复，不代表拆分率、顺序或文字去弯曲质量达到 v1.4 指标。

`POC-004` 提交前全量检查：

```text
python -m ruff check services migrations tests tools
python -m ruff format --check services migrations tests tools
python -m pytest --cov=services --cov-report=term-missing --cov-fail-under=77
python -m services.api.app.migrations drift
python -m services.api.app.migrations check
node --check apps/h5/app.js
node --check apps/h5/camera.js
node --check apps/h5/resumable-upload.js
node --test apps/h5/tests/*.test.js
node --check apps/admin-web/app.js
git diff --check
```

本地结果：`53 passed, 2 skipped`，覆盖率 `84.35%`；Ruff、43 个 Python 文件格式、迁移漂移、当前数据库版本、H5 `8 passed`、JavaScript 语法和差异检查均通过。两项 PostgreSQL 专属测试按本地环境预期跳过，当前 Windows 未安装 Docker；两者由 PR CI 复核。

PR #9 CI 结果：PostgreSQL 17 环境 `55 passed`，覆盖率 `84.35%`；Ruff、43 个 Python 文件格式、迁移升级/漂移、Web、H5 `8 passed` 和 Compose/容器检查全部通过。真实试卷固定集不存在，自动化绿灯只证明保守边界和回退逻辑可重复，不代表试卷检出召回率或印刷内容保持率达到 v1.4 指标。

`POC-003` 专项检查已执行：

```text
python -m ruff check services/worker/app/vision.py services/worker/tests/test_vision.py tools/evaluate_perspective.py tests/test_perspective_evaluation.py
python -m ruff format --check services/worker/app/vision.py services/worker/tests/test_vision.py tools/evaluate_perspective.py tests/test_perspective_evaluation.py
python -m pytest services/worker/tests/test_vision.py tests/test_perspective_evaluation.py -q
```

专项结果：Ruff 与格式检查通过，透视处理和评估器 `8 passed`。

提交前全量检查已执行：

```text
python -m ruff check services migrations tests tools
python -m ruff format --check services migrations tests tools
python -m pytest --cov=services --cov-report=term-missing --cov-fail-under=77
python -m services.api.app.migrations drift
python -m services.api.app.migrations check
node --check apps/h5/app.js
node --check apps/h5/camera.js
node --check apps/h5/resumable-upload.js
node --test apps/h5/tests/*.test.js
node --check apps/admin-web/app.js
git diff --check
```

本地结果：`41 passed, 2 skipped`，覆盖率 `82.81%`；Ruff、格式、迁移漂移、当前数据库版本、H5 `8 passed`、JavaScript 语法和差异检查均通过。两项 PostgreSQL 专属测试按本地环境预期跳过。当前 Windows 未安装 Docker。

PR #8 CI 结果：PostgreSQL 17 环境 `43 passed`，覆盖率 `82.81%`；Ruff、格式、迁移升级/漂移、Web、H5 `8 passed` 及 Compose/容器检查全部通过。真实数据集不存在，因此自动化绿灯只证明评估框架可运行，不代表文档透视真实可用率已达到 `95%`。

最近已验证的合并基线仍为 POC-002 PR #7：

```text
python -m ruff check services migrations tests
python -m ruff format --check services migrations tests
python -m pytest --cov=services --cov-report=term-missing --cov-fail-under=77
python -m services.api.app.migrations drift
python -m services.api.app.migrations check
node --check apps/h5/app.js
node --check apps/h5/camera.js
node --check apps/h5/resumable-upload.js
node --test apps/h5/tests/*.test.js
node --check apps/admin-web/app.js
docker compose --env-file .env.example -f deploy/compose/docker-compose.yml config
git diff --check
```

验证结果：

- Ruff 与格式检查通过，39 个 Python 文件纳入检查。
- H5 相机与弱网专项自动测试 `8 passed`。
- 全量本地测试 `36 passed, 2 skipped`，应用代码覆盖率 `82.80%`，达到 `77%` 门禁。
- 本地跳过的两项 PostgreSQL 测试已由 PR CI 的 PostgreSQL 17 服务执行并通过。
- Alembic 元数据漂移检查通过：`No new upgrade operations detected`。
- 当前本地数据库版本检查通过。
- H5 应用、相机模块、续传模块和管理后台 JavaScript 语法检查通过。
- `git diff --check` 通过。
- 当前 Windows 未安装 Docker；PR CI 的 Compose 语义检查已通过。
- PR CI 通过：PostgreSQL 环境 `38 passed`、覆盖率 `82.80%`，Node.js 22 环境 H5 `8 passed`，Web 与 Compose/容器检查全部通过。

## 外部阻塞

| 门禁 | 状态 | 解除条件 |
|---|---|---|
| 公司 staging 与目标主机负载 | 阻塞 | 提供可隔离的数据库、数据目录和域名/端口 |
| 企业微信真实身份与手机号 | 等待人工验收 | 提供 CorpId、AgentId、Secret、可信域名及测试成员权限 |
| H5 真机与真实弱网 | 等待人工验收 | 提供至少 3 款 Android 手机、2 个企业微信版本、Wi-Fi/4G/5G 切换、系统分享目标和屏幕阅读器条件 |
| 文档透视真实样本 | 等待人工验收 | 提供已授权、脱敏且具有人工期望标注的固定文档照片集 |
| 真实短信 | 等待人工验收 | 冻结供应商、签名、模板、密钥和限频参数 |
| Android 正式签名分发 | 未开始 | 开发期仅使用本地或 CI 测试 APK；稳定版本后重新选择正式分发渠道，再配置受保护签名资产、下载域名和上一稳定 APK，并完成目标真机升级、数据保留与回滚/前滚演练 |
| Android CameraX 真机 | 等待人工验收 | 提供目标设备，验证权限、后摄、方向、对焦、曝光、质量阈值、中断恢复和连续原图完整性 |
| Android 离线续传真机 | 等待人工验收 | 在目标设备和 staging 验证 Wi-Fi/蜂窝切换、飞行模式、进程强杀、令牌过期、服务端重启、大文件和磁盘不足 |
| iOS 真机与 App Store | 等待人工验收 | 冻结 Team、Bundle ID、地区、隐私与支持 URL，并使用 Mac 完成门禁 |

外部阻塞不会阻止 Mock、契约、算法、客户端和本地部署工作；模拟结果不得把上述门禁改为“完成”。

## 已完成证据

| 工作包/基线 | 提交 | 验证摘要 |
|---|---|---|
| 初始平台基线 | `f35b742` | 初始 API、Worker、客户端骨架、CI 与部署布局 |
| 中文文档规范 | `13903b3` | 中文说明文档和提交规范 |
| 分片上传与断点续传 | `38df17a` | 7 项测试通过；分片、哈希、幂等和隔离 |
| 文档透视校正 POC | `1d5a9d6` | 10 项测试通过；OpenCV 透视和保守回退 |
| 长任务治理 | `dde779e` | Ruff、格式、10 项 Pytest、H5、后台及 Compose CI 通过；PR #1 已合并 |
| 版本化数据库迁移 | `91ff720` | 本地 15 项通过；PR CI 17 项通过且 PostgreSQL 测试无跳过；PR #2 已合并 |
| API 路由职责拆分 | `f711e47` | 入口缩减至 56 行；PR CI 19 项通过且覆盖率 81%；PR #3 已合并 |
| 隔离测试与契约基线 | `11d0a1c` | PR CI 21 项通过、覆盖率 77.67%；隔离、快照与漂移门禁通过；PR #4 已合并 |
| 现有资源越权矩阵 | `1b0e3dd` | PR CI 25 项通过、覆盖率 80.97%；角色、IDOR、审计、Web 与 Compose/容器检查通过；PR #5 已合并 |
| 企业微信可信身份 POC | `a766af5` | PR CI 38 项通过、覆盖率 82.80%；适配器、Mock、账号决策、Web 与 Compose/容器检查通过；PR #6 已合并，真实租户待人工验收 |
| H5 相机与弱网 POC | `fd82c30` | PR CI API 38 项、H5 8 项通过，覆盖率 82.80%；相机兜底、续传、Web 与 Compose/容器检查通过；PR #7 已合并，真机弱网待人工验收 |
| 文档透视评估框架 | `2371cd7` | PR CI 43 项通过、覆盖率 82.81%；授权清单、指标、性能报告、Web 与 Compose/容器检查通过；PR #8 已合并，真实数据集指标待人工验收 |
| 基础试卷净化 POC | `6ff0f2a` | PR CI 55 项通过、覆盖率 84.35%；三级建议、保守净化、原图回退、Web 与 Compose/容器检查通过；PR #9 已合并，真实试卷指标待人工验收 |
| 双页拆分与去弯曲 POC | `6a6301a` | PR CI 66 项通过、覆盖率 85.50%；非中心书脊、阅读顺序、去弯曲回退、Web 与 Compose/容器检查通过；PR #10 已合并，真实书籍指标待人工验收 |
| 16 用户混合负载工具 | `4fa566a` | PR CI 77 项通过、覆盖率 85.50%；16 会话 Mock、目标防护、资源门禁、Web 与 Compose/容器检查通过；PR #11 已合并，目标服务器 30 分钟正式容量仍阻塞 |
| 统一身份模型 | `d097a17` | PR CI 82 项通过、覆盖率 87.24%；用户主体、登录身份、已验证手机号、旧库回填、降级、Web 与 Compose/容器检查通过；PR #12 已合并 |
| 手机号数据保护 | `9041001` | PR CI 91 项通过、覆盖率 87.18%；AES-GCM、版本化 HMAC、旧数据状态、轮换、迁移、Web 与 Compose/容器检查通过；PR #13 已合并 |
| 短信验证码服务 | `4a1e8fc` | PR CI 96 项通过、覆盖率 87.53%；一次性挑战、尝试上限、并发限频、Provider、迁移、Web 与 Compose/容器检查通过；PR #14 已合并，真实短信待人工验收 |
| 企业微信 OAuth 登录 | `05141aa` | PR CI 在 PostgreSQL 17 环境 99 项通过、覆盖率 87.32%；浏览器绑定 state、可信手机号唯一绑定、短信回退、迁移、Web 与 Compose/容器检查通过；PR #15 已合并，真实租户待人工验收 |
| 账号合并与冲突处理 | `5f07000` | PR CI 在 PostgreSQL 17 环境 103 项通过、覆盖率 87.36%；强身份、canonical user、资源与文件补偿、幂等、跨用户阻断、不可变审计、Web 与 Compose/容器检查通过；PR #16 已合并 |
| 设备会话与刷新令牌 | `0d617f2` | PR CI 在 PostgreSQL 17 环境 109 项通过、覆盖率 87.75%；短期访问令牌、一次性刷新轮换、重放整族吊销、设备撤销、旧客户端兼容、迁移、Web 与 Compose/容器检查通过；PR #17 已合并 |
| 账号删除与手机号隔离 | `495576b` | PR CI 在 PostgreSQL 17 环境 117 项通过、覆盖率 86.86%；强验证、7 天冷静期、可重入清理、文件补偿、30 天复用隔离、并发 Worker、Web 与 Compose/容器检查通过；PR #18 已合并 |
| 完整管理与审计 | `5d73afa` | PR CI 在 PostgreSQL 17 环境 121 项通过、覆盖率 87.75%；角色层级、分页过滤、会话撤销、受控删除、失败审计、迁移、Web 与 Compose/容器检查通过；PR #19 已合并 |
| 页面版本与独立复核 | `7e501ff` | PR CI 在 PostgreSQL 17 环境 125 项通过、覆盖率 88.63%；原图保护、追加式结果、质量/旋转/复核、旧状态迁移、IDOR、Web 与 Compose/容器检查通过；PR #20 已合并 |
| 完整任务状态机 | `1f5094b` | PR CI 在 PostgreSQL 17 环境 130 项通过、覆盖率 89.00%；租约、心跳、过期抢占、指数退避、取消/重试、单结果幂等、IDOR、迁移、Web 与 Compose/容器检查通过；PR #21 已合并 |
| 基础 OCR 与安全命名 | `cff564c` | PR CI 在 PostgreSQL 17 环境 145 项通过、覆盖率 89.11%；固定离线适配、四方向融合、版本关联结果、敏感命名过滤、IDOR、迁移、Web 与 Compose/容器检查通过；PR #22 已合并，真实模型指标待人工验收 |
| JPG/PDF 多格式导出 | `4e10b2e` | 本地 143 项通过、覆盖率 88.46%；PR CI 在 PostgreSQL 17 环境 148 项通过、覆盖率 88.75%；多页制品、三档质量、当前 OCR 文本层、过期回退、IDOR、账号合并/删除、迁移、Web 与容器检查通过；PR #23 已合并 |
| 文件生命周期管理 | `d8025b8` | 本地 149 项通过、覆盖率 88.23%；PR CI 在 PostgreSQL 17 环境 154 项通过、覆盖率 88.49%；鉴权下载、Range/X-Accel、上传取消、过期回收、项目清理重试、IDOR、迁移、Web 与容器检查通过；PR #24 已合并 |
| v1 API 契约冻结 | `4a76fb9` | 本地 152 项通过、覆盖率 88.28%；PR CI 在 PostgreSQL 17 环境 157 项通过、覆盖率 88.55%；双快照兼容检查、破坏性反例、版本响应头、Web 与容器检查通过；PR #25 已合并 |
| H5 登录与企业微信绑定 | `10ab33e` | 本地 152 项通过、覆盖率 88.29%，H5 17 项通过；PR CI 在 PostgreSQL 17 环境 157 项通过、覆盖率 88.56%；设备会话、刷新轮换、企微回调、短信绑定、兼容契约、Web 与容器检查通过；PR #26 已合并 |
| H5 拍摄入口 | `3cd4511` | 本地 152 项通过、覆盖率 88.29%，H5 20 项通过；PR CI 在 PostgreSQL 17 环境 157 项通过、覆盖率 88.56%；后摄、ImageCapture/帧回退、后台释放、系统相机、预览、Web 与容器检查通过；PR #27 已合并 |
| H5 页面编辑 | `1868eea` | 本地 156 项通过、覆盖率 88.28%，H5 25 项通过；PR CI 在 PostgreSQL 17 环境 161 项通过、覆盖率 88.54%；四角裁切、滤镜、旋转、页序、复核、IDOR、OpenAPI、Web 与容器检查通过；PR #28 已合并 |
| H5 项目恢复与文件分享 | `a43deb9` | 本地 156 项通过、覆盖率 88.28%，H5 29 项通过；PR CI 在 PostgreSQL 17 环境 161 项通过、覆盖率 88.54%；项目恢复、任务轮询、导出、鉴权下载、Web Share 回退、Web 与容器检查通过；PR #29 已合并 |
| H5 双语与浏览器 E2E | `6d20db5` | 本地 156 项通过、覆盖率 88.28%，H5 33 项、Chromium E2E/axe 3 项通过；PR CI 在 PostgreSQL 17 环境 161 项通过、覆盖率 88.54%；中英文、键盘编辑、真实模块加载、分享回退、无障碍、Web 与容器检查通过；PR #30 已合并 |
| Android 分层工程与 API 客户端 | `41bf07d` | 本地后端与 H5 回归通过；PR CI 在 PostgreSQL 17 环境 161 项通过、覆盖率 88.54%，Android JDK 17/Gradle 8.9/SDK 35 的网络与仓储测试、应用单元测试和 Lint 通过，Web 与容器通过；PR #31 已合并，模拟器和真机待后续门禁 |
| Android 身份与用户分区缓存 | `60bac1e` | 本地后端 156 项、H5 33 项和 Chromium E2E/axe 3 项通过；PR #32 最终头两套 CI 的 API、Web、容器与 Android 共 8 项通过；首轮 Room/Kotlin 元数据失败已升级 Room 2.7.2 后修复，真实 Keystore、短信和真机待人工验收 |
| Android CameraX 手动拍摄 | `b238992` | 本地后端 156 项、H5 33 项和 Chromium E2E/axe 3 项通过；PR #33 最终头两套 CI 的 8 项检查通过，Android 执行拍摄状态机/质量评估、应用编译与 Lint；相机真机门禁待人工验收 |
| Android 离线队列与分片续传 | `9b19932` | PR #34 最终头两套 CI 的 8 项检查通过；Room v1→v2 迁移、用户隔离队列、WorkManager、服务端确认分片续传、应用编译和 Lint 通过；真实弱网、进程强杀和 staging 重启待人工验收 |
| Android 编辑、分享与账号删除 | `649b441` | PR #35 最终头两套 CI 的 8 项检查通过；页面编辑、鉴权导出、受限 FileProvider 分享、删除冷静期与用户级本地清理通过；真机分享、删除并发和真实短信待人工验收 |
| Android 安全更新 | `4676b90` | PR #36 最终代码头两套 CI 的 8 项检查通过；ECDSA 清单、受控下载、APK 身份/哈希/证书复检、每日检查、Robolectric、应用编译和 Lint 通过；正式签名分发与真机安装/回滚待人工验收 |
| iOS 可复现工程 | `51b182c` | PR #37 最终代码头两套 CI 的 10 项检查通过；固定 XcodeGen/Xcode、工程生成、双语资源、Simulator 应用编译和 Swift 单元测试通过；正式 Bundle ID、签名、真机与发布待后续门禁 |
| iOS 身份、Keychain 与网络 | `284da8e` | PR #38 最终代码头两套 10 项检查通过；注册登录、会话恢复、Keychain、设备头、刷新轮换、用户缓存隔离和双语界面的 Simulator 测试通过；真实短信与 Keychain 真机行为待人工验收 |
| iOS AVFoundation 与 Vision 拍摄 | `2449395` | PR #39 最终代码头两套 10 项检查通过；状态机、质量阈值、Vision 矩形、iOS 17 旋转角、原图与方向证据的 Simulator 编译/测试通过；真实相机与阈值仍待人工验收 |
| 可选视觉 AI Provider 注册 | `df18491` | PR #47 代码头两套 10 项 CI 全部通过；默认关闭、三类适配器、密钥引用隔离、脱敏状态、Compose Profile 和 AI 网关镜像构建通过；真实供应商与出站安全由后续工作包承担 |
| 视觉 AI 结构化任务契约 | `af44c89` | PR #48 代码头两套 10 项 CI 全部通过；七类 Schema、严格输出解析、保守业务规则、模型版本证据、快照门禁和无网络请求计划通过；安全出站由 AI-003 承接 |
| 视觉 AI 出站网络与媒体安全 | `26b9063` | PR #49 代码头两套 10 项 CI 全部通过；固定 HTTPS 目标、全部 DNS 答案校验、IP 固定 TLS、禁重定向、媒体前缀/令牌、请求限制和容器加固通过；真实 Provider 与出口防火墙待人工验收 |
| 视觉 AI 可靠性与费用门禁 | `1d7eb72` | PR #50 代码头两套 10 项 CI 全部通过；超时/一次重试、PostgreSQL 共享熔断/租约、并发/频率/UTC 日费用和脱敏证据通过；真实价格、账单、告警与供应商 SLA 待 AI-005/人工验收 |

## 下一步

1. 仅经用户授权后，通过唯一SSH别名对PostgreSQL固定digest执行DNS、TLS、匿名HEAD/manifest及`linux/amd64`只读核验，不登录或拉取；核验后由用户明确决定是否接受该digest。
2. 固定digest获接受且写入仓库外候选配置后，再单独申请OPS-001应用部署：部署当天重新采集网络/端口/资源，确认三张CIDR、8077/18082，生成仓库外Secret，按镜像UID/GID 70:70准备子目录，并逐项授权Docker网络、镜像拉取、迁移、Compose和Nginx。
3. 授权固定数据集到位后，另行解锁 `POC-003/004/005`、`OCR-001`、`EXAM-001`、`BOOK-001/002/003` 与 `AI-005/010/011/012`；Mock、合成样本和模拟器不能替代真实门禁。
