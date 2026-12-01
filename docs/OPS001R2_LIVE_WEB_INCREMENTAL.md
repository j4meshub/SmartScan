# OPS-001R2 已验证共享入口上的Web普通增量续接

## 现场断点与缺陷

OPS-001R候选获接受并通过按需Actions运行`46563038379`的固定归档、漏洞、Docker 29/containerd、传统daemon和真实OCR门禁。服务器保持`core_verified`、`ocr_smoke_verified`、`nginx_activated`和`shared_entry_verified`，数据库迁移仍为`20261022_0024`。固定工具已上传新Web归档、发布映射、候选清单和既有publish网络确认，但未导入或激活。

冻结协议的原实现只允许在核心尚未验证或存在安全停机断点时接受Web增量；`stop-core`又正确拒绝已激活共享Nginx的现场。两项安全约束分别成立，但组合后使已完成共享入口的普通Web发布没有受控入口。OPS-001R2只修复这一状态机集成缺口，不改变镜像、Compose、sudoers、数据库、网络、Nginx模板或Secret。

## 固定续接语义

`accept-release`新增`live_verified`断点，必须同时满足：

- `core_started/core_verified`已完成；
- 若共享Nginx已激活，则`shared_entry_verified`也必须完成；
- 候选仍通过固定路径、权限、摘要、单服务变化和完整内容链验证。

`resume-basic-uat`仍只由统一控制器导入或复用新Web、验证运行时身份、保存上一Web回滚证据、只重建主Web和loopback-proxy，并证明PostgreSQL、API和两个Worker容器身份未变化。新Web通过18082核心健康后才原子提交活动发布。

Web字节变化会使绑定旧活动发布的`shared_entry_verified`和`basic_uat_verified`失效，但保留`core_verified`、`ocr_smoke_verified`、`nginx_staged/nginx_activated`。控制器随后停在`verify-uat`，重新验证既有8077 include下的跳转、H5、静态资源、API、Range、既有入口与回环边界；不改写或reload Nginx。人工基础UAT必须重新执行，不能由HTTP 200代替。

## 部署边界

- 只替换Web固定digest和本地不可变Tag；其他五镜像、数据库、迁移、模型、四网与Nginx配置不变。
- 失败恢复旧Web活动文件并保留现场，不删除镜像、归档、数据或回滚证据。
- 控制器包装器与Python辅助程序需要一次人工root升级；validators、Compose、sudoers和Nginx模板不变。
- 升级后固定顺序为`status → accept-release → status → resume-basic-uat → status → verify-uat → status`。
- 最多恢复到`shared_entry_verified`；`basic_uat_verified`继续等待用户实际试用。
