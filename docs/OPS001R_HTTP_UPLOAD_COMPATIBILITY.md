# OPS-001R HTTP入口上传加密兼容修复

## 现场问题与修复

共享HTTP IP入口已通过登录和项目创建，但浏览器缺少`crypto.randomUUID()`，上传在创建上传会话前暂停，只留下没有页面的空项目。修复保留原生Web Crypto优先路径；缺少`randomUUID()`时只使用`getRandomValues()`生成UUIDv4，缺少`SubtleCrypto.digest()`时使用通过标准向量验证的本地SHA-256。随机数和文件摘要在创建项目之前完成，本地前置失败不会再次创建空项目。

该路径没有使用`Math.random`、时间戳或可预测随机数，也没有跳过文件或分片摘要。既有空项目不自动删除；它可由用户保留为失败证据，或在后续业务操作中自行处理。

## 固定Web候选

| 证据 | 固定值 |
|---|---|
| 来源提交 | `e0e7db432009030568b78a6cefc5176dd49f2f7c` |
| Web源digest | `sha256:ef4c01c0f97e11f65ec6ea6576c15ee02799e6d65b9f769e032165e53b0cff89` |
| `linux/amd64` manifest | `sha256:be06a2d44388b72de72e082814a7153c8fb8b2310320e14a6bffdb9e4cf69743` |
| Config / 运行时image ID | `sha256:bbc9e0ea93e9e210edd9eaeac84005c56c80b4f29e07e36b3f85a2614956a3db` |
| Layer与RootFS链 | 13个压缩Layer、13个RootFS diff ID，由离线release-map逐项绑定 |
| 本地不可变Tag | `smartscan-uat-web:sha256-ef4c01c0f97e` |
| Web离线归档 | `smartscan-web-ef4c01c0f97e-linux-amd64.docker.tar`，`29,255,680`字节 |
| Web归档SHA-256 | `0349391f06e9d6441bb6129cef5a42caed3a71dfbc562c88e3d78f60488b9448` |
| 六镜像候选清单 | `uat-2026-12-01-http-upload-fix.json` |
| 候选清单SHA-256 | `4c9da64028a0ab2a006e980739db08ec6b9160710f22761f2ea8251f8945a390` |
| 六归档总大小 | `993,290,240`字节；只有Web归档变化 |

main供应链运行`46555875323`为Web生成SBOM和SLSA来源证明，并通过固定Nginx运行契约、全部Critical（含不可修复项）及可修复High/Critical门禁。PR #130离线运行`46559074233`再次对最终归档执行两类漏洞门禁，并在Docker 29/containerd和传统隔离daemon完成同一混合发布闭环：其余五个已接受镜像不变，`pull_policy: never`、真实OCR、回环18082、非回环拒绝、AI Profile关闭、共享Nginx不变且无Registry访问均通过。

## 发布与人工UAT边界

本候选不改变PostgreSQL、API、Worker、AI Gateway、Ops、数据库、迁移、OCR模型、四网、共享Nginx、统一控制器或sudoers。用户明确接受候选前，不得下载到服务器、导入或激活；后续普通增量发布只替换Web并保留当前活动映射作为回滚证据。

受控部署后，从失败的上传步骤重新执行基础UAT：上传图片、CPU处理、OCR非空、预览、JPG/PDF导出和Range下载。浏览器可能需要强制刷新以取得新静态资源。HTTP入口仍不能验收实时相机、企业微信或正式移动网络安全；完整流程通过前不得写入`basic_uat_verified`。

## 接受、制品准备与成熟断点续接

用户已明确接受本页固定Web、归档和候选清单。按需Actions运行`46563038379`重新完成全部门禁；固定工具从该运行下载并验证归档、发布映射和清单，随后通过唯一SSH别名上传到服务器固定候选目录。服务器活动发布、容器和共享Nginx尚未因此改变。

部署前发现冻结协议在已经完成`shared_entry_verified`的成熟断点缺少普通Web增量入口。OPS-001R2不改候选内容，只允许统一控制器在核心与共享入口均已验证时受控热更新主Web和loopback-proxy；成功后保留核心与Nginx激活状态，使旧Web绑定的共享入口和人工UAT证据失效，并要求重新运行`verify-uat`。详见[OPS-001R2 已验证共享入口上的Web普通增量续接](OPS001R2_LIVE_WEB_INCREMENTAL.md)。
