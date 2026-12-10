# GOV-006 HTTP UAT、真实AI优先与HTTPS生产门禁

## 决策

截至2026-12-10，`OPS-001`的历史验收保持完成。现有共享Nginx 8077入口同时可由内网地址和公开DNS名称访问同一SmartScan H5；公开DNS与公网可达性是共享平台既有事实，不等于SmartScan已经通过正式生产安全验收。

后续顺序调整为：

1. 保留现有HTTP入口用于受控H5 UAT，继续使用账号密码；
2. 先恢复共享宿主机资源门禁和双CPU Worker运行态；
3. 在HTTP H5入口下启用公司真实AI的服务器端闭环，但AI Provider出站必须继续使用固定HTTPS目标；
4. 在Android/iOS真机测试、企业微信真实OAuth和正式生产前实施`OPS-002A`；
5. HTTPS通过后再启用企微、实时相机和正式移动网络验收；
6. `OPS-005`容量与`OPS-004`生产数据风险决策仍是正式生产独立门禁。

HTTP阶段不得描述为正式生产。测试账号、访问令牌、图片、OCR文本和导出文件在HTTP传输中没有加密，因此只允许获授权的非敏感数据，不开放真实企微，不扩大到Android/iOS正式测试，也不将公网域名可达误记为零信任入口完成。

## 2026-12-10只读现场事实

本次只通过唯一SSH别名读取状态，没有修改服务器、容器、网络、Nginx、数据库、配置或Secret。

- 主机身份仍符合已确认基线，统一控制器状态完整包含`basic_uat_verified`并返回`next_required=complete`；
- 50 GiB loop、ext4、完整预分配、OCR模型和现有配置验证通过，AI Profile、真实AI、企微和短信均关闭；
- 共享8077监听全部IPv4/IPv6接口，公开DNS名称在服务器端解析到公网地址并可访问同一`/smartscan/`入口；18082继续仅监听回环；
- PostgreSQL、API、主Web和loopback-proxy运行且健康，AI容器不存在；
- 两个CPU Worker均在2026-12-03以`exit=137`、`OOMKilled=true`退出，固定内存上限为2 GiB、重启策略为`no`，当前data网络仅剩PostgreSQL和API端点；
- `/mnt/data`总量`3,778,757,402,624`字节，既定15%门槛约`566,813,610,394`字节；05:47 UTC复核只剩`111,038,271,488`字节（97%已用），相邻两次只读采样间继续减少约1.85 GB。inode使用率仅2%，问题是数据块持续增长；SmartScan loop自身仅使用约1%，不是本次共享盘余量下降的主要来源；
- Docker根位于共享数据盘，镜像、容器、卷和构建缓存存在大量可回收估算，但本工作包不授权`prune`、删除、停止或清理任何共享对象。

历史基础UAT完成证据不因后续运行态变化而被改写；但在`OPS-001T`恢复共享盘安全余量、双Worker和真实OCR之前，不得启用AI Profile或增加新的写入负载。

## 公司真实AI UAT边界

`AI-UAT-001`可以先于HTTPS用户入口实施，因为客户端仍只调用SmartScan API，AI Gateway由服务器内部主动读取获授权单页并通过HTTPS发送给公司Provider。实施必须满足：

- Provider使用固定HTTPS DNS地址、固定模型和明确API协议；
- Key只在服务器本地Secret中生成或安装，不进入Git、聊天、命令行或日志；
- 先验证DNS、TLS、全部解析地址、路由、超时、费用、配额和数据政策；
- 只启用`ai-gateway`和`worker-ai`，不暴露宿主机端口；
- 使用授权固定样本完成“项目授权→页面任务→候选→用户接受→导出”；
- Provider失败时基础扫描、OCR、预览和导出继续可用；
- 启用两个AI容器后按实际八个常驻容器重新核算资源与`10m×3`日志上限；一次性migrate服务不与完整常驻栈并发。

## HTTPS、企微和移动端门禁

`OPS-002A`从“立即下一工作包”延后到公司真实AI UAT之后，但仍必须在以下任一事项前完成：

- Android或iOS连接真实服务器的真机测试；
- 企业微信真实租户授权、回调和自动登录；
- H5实时`getUserMedia`相机验收；
- 正式生产上线和真实敏感业务数据使用。

企微生产模式的OAuth state Cookie保持`Secure`，不得为兼容HTTP而取消。Android与iOS的非回环API地址继续强制HTTPS，不新增正式HTTP例外。

## 下一工作包

1. `OPS-001T`：已确认Worker因2 GiB上限OOM并以3 GiB/有限重启恢复；共享盘数百GiB波动不由完整预分配的SmartScan loop造成，UAT父盘门禁按D-135改为固定200 GiB和250 GiB预警。仓库持久化与最终复核完成前仍不启用AI。
2. `AI-UAT-001`：实现真实AI增量配置、Secret门禁、启动/验证/停止和真实业务闭环。
3. `OPS-002A`：在移动真机和企微真实登录前建设可信HTTPS。
4. `WECOM-UAT-001`：HTTPS完成后执行真实租户自动登录验收。
