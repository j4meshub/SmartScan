# OPS-001 共享宿主机 UAT 变更方案

> 状态：**OPS-001已完成**。50 GiB loop、配置、四张网络、离线镜像、数据库、迁移、核心服务、真实OCR、共享8077入口及人工HTTP基础UAT均已通过；目标控制器已记录`basic_uat_verified`并返回`next_required=complete`。历史断点“loop存储门禁已通过，应用部署未执行”只描述当时事实，已由本完成结论取代。本文保留部署和回滚历史，不包含真实CIDR、loop设备、内部地址、凭据或Secret。

## 1. 变更对象

| 对象 | 计划值 | 边界 |
|---|---|---|
| Compose项目 | `smartscan-uat` | 不接管现有项目 |
| 配置目录 | `/etc/smartscan/uat` | 目录`0750`，真实文件`0600` |
| loop后备文件 | `/mnt/data/smartscan-loop/uat.ext4` | 完整预分配50 GiB、`0600`、禁止稀疏 |
| 数据根 | `/mnt/data/smartscan/uat` | loop ext4挂载点，UAT数据可丢弃重建 |
| systemd单元 | `/etc/systemd/system/mnt-data-smartscan-uat.mount` | `0644`，依赖`/mnt/data`，不使用`/etc/fstab` |
| loop受限执行器 | `/usr/local/libexec/smartscan/smartscan-uat-loop-storage` | root拥有、`0755`、SHA-256锁定，只允许五个固定子命令 |
| sudoers | `/etc/sudoers.d/smartscan-uat-loop-storage` | root拥有、`0440`，只允许精确的`create/verify/status/stop/recreate-empty`及零额外参数 |
| 子目录 | `postgres`、`data`、`models/ocr` | UID/GID按拉取后镜像事实设置，不猜测 |
| 配置文件 | `deploy.env`、`runtime.env`、资源确认、预检和loop证据 | 仓库外生成，不打印完整内容 |
| Docker网络 | `smartscan-uat-data`、`smartscan-uat-edge`、`smartscan-uat-egress` | 与Compose显式`name`一致；数据、入口、受控出站三种用途，固定CIDR |
| 回环入口 | `127.0.0.1:18082` | 唯一发布的宿主机端口 |
| Nginx增量 | `/etc/nginx/snippets/smartscan-uat-8077.locations.conf` | 只含SmartScan location |

基础容器和上限：PostgreSQL 1 vCPU/2 GiB/256 PID；一次性migrate 0.25/512 MiB/128；API 1.5/2 GiB/512；两个CPU Worker各1.25/3 GiB/256，并固定OCR线程2及`on-failure:3`有限失败重启；主Web0.25/128 MiB/64，loopback-proxy 0.1/64 MiB/32。AI Worker 1/2 GiB/256和AI Gateway 1/1 GiB/256属于默认关闭的`ai` Profile。基础栈含migrate为5.6 vCPU/10.6875 GiB，启用AI后为7.6 vCPU/13.6875 GiB，均低于整栈8 vCPU/16 GiB。

预期名称为`smartscan-uat-postgres-1`、`smartscan-uat-migrate-1`、`smartscan-uat-api-1`、`smartscan-uat-worker-cpu-1-1`、`smartscan-uat-worker-cpu-2-1`、`smartscan-uat-nginx-1`，以及默认不启动的两个AI容器。PostgreSQL、API、Worker和AI Gateway不发布宿主机端口。八个服务的容器根文件系统全部只读；PostgreSQL socket使用16 MiB tmpfs，不使用named volume。

完全不修改：`/mnt/data`原挂载参数、现有100/400 GiB loop挂载及其后备文件；其他Compose项目、容器、网络、卷和镜像；80/443；8077全局参数及无关`server/location`；Docker daemon、防火墙、路由、VPN、GPU、现有数据库和监控。不会新增Alertmanager、Node Exporter、19081、主机代理或源码目录。

## 2. 网络方案

部署窗口先通过唯一批准的SSH别名，以普通用户重新只读采集全部Docker IPAM/端点、主机路由表、策略路由、接口和当前可见VPN路由、8077/18082监听、磁盘、inode、内存、负载及容器状态；不得扫描其他主机或网段。

data、edge、egress三张既有CIDR及OPS-001P新增publish CIDR只从仓库外候选中选择，必须互不重叠、网关属于子网，并且不与Docker IPAM、任何主机/策略/VPN路由或保留网段重叠。精确CIDR、网关、时间、确认人、验证和回滚只进入给用户的仓库外审批报告及真实配置。公开仓库仅保留占位符。任一重叠、采集不完整、18082被占用或8077结构变化，立即停止且不创建网络。

## 3. loop ext4存储方案

50 GiB是整个UAT根的硬限制，不是业务文件单项配额：

| 用途 | 预算 |
|---|---:|
| PostgreSQL数据与内置WAL | 12 GiB |
| 业务原图、结果与导出 | 32 GiB |
| OCR模型 | 4 GiB |
| ext4元数据与运行余量 | 2 GiB |

前3项是48 GiB持久化数据预算。创建文件系统后实际可用空间不足48 GiB时，只能下调业务文件预算并增加运行余量，不得扩大后备文件突破50 GiB。应用部署级和单用户配额最多为当次确认的业务文件预算。PostgreSQL不启用无异机目标的WAL归档。固定digest镜像不计入loop；Docker `json-file`日志位于共享Docker根目录，每容器固定`10m × 3`，AI Profile启用时八个容器理论上限约240 MiB。

- 70%提示并检查增长；85%告警并执行经确认的受控清理，禁止自动删除原图；95%停止新增写入和上传，保留只读访问。
- 使用专用后备文件`/mnt/data/smartscan-loop/uat.ext4`，必须以`fallocate`完整预分配50 GiB并证明不是稀疏文件，权限`0600`。
- 格式化为ext4，reserved block比例为0，固定使用`-E nodiscard,lazy_itable_init=0,lazy_journal_init=0`同步完成inode table和journal初始化；挂载到`/mnt/data/smartscan/uat`，参数固定为`loop,nodev,nosuid,noatime`。
- 通过[`mnt-data-smartscan-uat.mount.template`](../deploy/systemd/mnt-data-smartscan-uat.mount.template)持久挂载，单元权限`0644`、明确依赖`/mnt/data`；loop设备必须为autoclear。
- 不使用ext4 project quota、`/etc/fstab`或共享数据盘重挂载，不触碰现有loop挂载。应用配额和70/85/95只是纵深防御，不能替代50 GiB文件系统硬限制。
- 全部服务根文件系统只读。tmpfs上限：PostgreSQL 64+16 MiB；migrate 32 MiB；API 128+32 MiB；两个CPU Worker各512 MiB；AI Worker 128 MiB；AI Gateway 16 MiB；Web 64+32+4 MiB。PostgreSQL只有数据目录允许持久写入loop。

## 4. 镜像方案

`0961cc3`五个SmartScan digest只保留历史制品证据，不使用可变标签：

```text
ghcr.io/j4meshub/smartscan-api@sha256:b4f97968a81777c9b46bcae272be5153df796cfd4b2f9221008facc53358300a
ghcr.io/j4meshub/smartscan-worker@sha256:0dc0fe0de3e4518985bd906a08815b70419d86d5530e300a216d25a221ad07f7
ghcr.io/j4meshub/smartscan-ai-gateway@sha256:8e7af7bf3d23687c19ecdd10b85044eee8321a019f831bb7744ce2575fc0518c
ghcr.io/j4meshub/smartscan-web@sha256:44a0faf547140844eb065a65034d442b66dd9f971ae5521b8a97400bd50df915
ghcr.io/j4meshub/smartscan-ops@sha256:ef4dd40c7b8a494e92540dc5bb476ab144903402142a0bbb0fdc4fd688138a5b
```

**失败关闭：不得直接部署这组镜像。** 源码复核确认`0961cc3` Web默认请求根路径`/api`，不支持`/smartscan/api`；其Ops校验器也早于资源确认1.2。禁止用共享根`/api`、Nginx `sub_filter`或浏览器本地覆盖绕过。

主线`f38dd4f3b6dc43565e70d99e3c0ab93f38d0226c`五个镜像只保留历史核验证据。它们虽然通过来源提交、`linux/amd64`、SBOM、漏洞和Web子路径检查，但Ops早于loop证据与只读/tmpfs契约，禁止部署；精确digest见[`F38DD4F_CONTAINER_VERIFICATION.md`](F38DD4F_CONTAINER_VERIFICATION.md)。

用户已明确接受提交`1b93e23178b0bfba60a259d77de34574bd7d9db4`产生的API、Worker、AI Gateway、Web和Ops五个固定digest为新UAT候选。2026-11-19目标服务器匿名manifest复核均返回HTTP 200、OCI image index及完全匹配的Registry digest；精确值只写仓库外变更记录，不回填公开UAT模板，也不构成拉取或部署授权。新主线镜像不得自动替换当前候选。

主线`2adbf4f3a000a0fc57aa76b1bff0faa5b99b2697`产生的五个镜像已经完成候选核验并获用户明确接受，精确值见[`2ADBF4F_CONTAINER_VERIFICATION.md`](2ADBF4F_CONTAINER_VERIFICATION.md)。该接受只允许进入候选配置，不授权拉取或部署，后续镜像不得自动替换。

原PostgreSQL候选及PR #84的官方原样复制路线均因严格Critical门禁失败，失败证据继续保留。`OPS-REG-003B`以Alpine固定候选`sha256:526f86d93c6ea08fd3f1fe5605650cacc781b2c6013169a0ad8f42c7d3d84f32`为构建起点，完成系统包升级、gosu删除、`70:70`非root运行、扫描、govulncheck、精确VEX和数据库生命周期测试。用户已接受最终`sha256:94758173...dae6d0`作为UAT候选，目标服务器匿名manifest与配置元数据复核证明摘要一致、`linux/amd64`、`USER 70:70`和PostgreSQL 17.12；文档提交产生的`sha256:e54319a0...04b`明确拒绝且不得替换。精确完整值与原始响应保存在仓库外记录，本结论不授权拉取或部署。

2026-11-20的`OPS-001D`最终只读预检同时确认：loop `status/verify`保持通过；8077结构未发现SmartScan路径，18082空闲且不使用19081；仓库外三张固定候选网络与现场Docker IPAM、主机/策略/VPN可见路由和接口无重叠；共享盘、inode、CPU、内存、Swap、负载及现有容器健康状态未触发停止门禁。脱敏报告见[`OPS001_FINAL_READONLY_PREFLIGHT_20261120.md`](OPS001_FINAL_READONLY_PREFLIGHT_20261120.md)。

## 5. Nginx最小增量

拟安装文件以[`shared-8077-smartscan-location.conf.template`](../deploy/nginx/shared-8077-smartscan-location.conf.template)为唯一来源，核心内容为：

```nginx
location = /smartscan { return 308 /smartscan/; }
location = /smartscan/api/internal/metrics { return 404; }
location ^~ /smartscan/ {
    client_max_body_size 26m;
    client_body_timeout 120s;
    proxy_request_buffering off;
    proxy_buffering off;
    proxy_read_timeout 300s;
    proxy_send_timeout 300s;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_set_header X-Forwarded-For $remote_addr;
    proxy_set_header Range $http_range;
    proxy_set_header If-Range $http_if_range;
    proxy_pass http://127.0.0.1:18082/;
}
```

在真实8077 `server`中只增加`include /etc/nginx/snippets/smartscan-uat-8077.locations.conf;`。若现有、仅属于该server的include已覆盖该文件，则不重复增加。真实主配置路径只写仓库外记录。

外层去掉`/smartscan/`后，容器Web处理相对静态资源；`/smartscan/api/v1/...`变为`/api/v1/...`，再由容器规则转为API`/v1/...`。Hash路由无需刷新回退。模板保留26 MiB、上传/下载超时、请求/响应无缓冲和Range/If-Range；验收`Content-Disposition`、`ETag`、`Accept-Ranges`和`Content-Range`。不得覆盖其他location或代理内部指标。

将来先把精确现状备份到记录中的单个路径，再以`sudo install -o root -g root -m 0644`安装增量文件，执行`sudo nginx -t`，通过后才`sudo nginx -s reload`。失败时恢复精确备份或删除本次唯一include行和增量文件，重新测试后reload。禁止通配符操作。本轮不写配置、不reload。

## 6. 将来部署顺序

以下步骤本轮均不执行：

1. 新鲜只读预检；任一身份、网络、端口、资源或8077结构异常即停止。
2. 共同使用人在仓库外记录精确CIDR、loop参数、变更、验证、回滚和共租户停止阈值。
3. OPS-001A/OPS-001B执行器、mount单元和sudoers已由共同使用人安装；固定空UAT已通过单次`recreate-empty`和两次独立`verify`，存储阶段完成。后续不得因应用部署重新格式化或重建已验收文件系统。
4. 用户明确接受`2adbf4f`五个SmartScan固定digest；接受只解除制品选择门禁，不授权拉取。
5. `OPS-REG-003B`、PostgreSQL用户接受和`OPS-001D`服务器匿名核验已完成；六个镜像在新的应用部署授权前仍不得拉取。
6. OPS-001C应用准备执行器、配置工具和精确sudoers已由共同使用人人工安装，`prepare-directories`已单独授权并成功；该事实不自动扩大到配置、Docker或Nginx。
7. OPS-001E使用固定SSH别名、内存只读快照和标准输入中的仓库外CIDR，在固定用户暂存根原子生成部署输入、预检摘要和loop证据；共同使用人核对SHA-256后独立安装为root拥有，再分别授权`generate-config`与`verify-config`。所有Secret在目标主机随机生成且不回显。
8. OCR-002已固定真实OCR模型来源、许可、版本、清单和SHA-256；直接Docker拉取路线因Blob/CDN连接重置停止。OCR-002D随后完成同一固定Layer原始字节的本机下载、SCP、安全`stage/verify`和既有`install/verify`；模型当前`installed=true,status=passed`。部分Docker缓存、上传Layer和暂存树保持原状，不清理、不`prune`，真实数据质量验收继续独立保留。
9. OPS-001G单独授权已创建并验证三张固定网络。OPS-001H随后严格顺序拉取六个已接受digest，但第一个PostgreSQL固定引用唯一pull在GHCR Blob传输阶段连接重置，后五镜像未尝试且部分缓存未清理；直接pull路线停止并由OPS-001I替代。
10. OPS-001I按审核清单生成六个独立Docker image archive，保存源digest到平台manifest/config/原始layer/归档SHA/image ID/本地不可变Tag的完整映射，并由传统Docker daemon完全断网验证导入。用户接受映射、一次性安装统一控制器并上传固定归档后，`resume-basic-uat`完成导入、受控UID/GID探测、身份记录、所有权和PostgreSQL健康；失败即停且不清理。
11. 统一控制器已人工安装并经OPS-001J升级，现场`preflight`和`storage_verified`成功；旧OCR执行器验证成功后，控制器因stdout字符串解析误判而停止，未导入任何镜像。OPS-001K保持旧loop/OCR/部署准备执行器及sudoers不变，正常状态机改用内聚结构化只读验证。升级不得重置状态文件或重复创建既有对象。
12. OPS-001L升级后，六镜像、身份文件、所有权和PostgreSQL健康均已完成。首次迁移在连接数据库前因`get_settings()`导入阶段创建storage root命中只读根而失败，空库无表、无`alembic_version`且无部分revision。
13. OPS-001M保持只读根，只给固定`migrate`服务现有32 MiB `/tmp`提供`/tmp/smartscan-data`；不挂载业务data。现场空库已完成迁移到`20261022_0024`并保持PostgreSQL健康，迁移无需重跑。
14. OPS-001N固定主线修复版Worker，只改变六镜像映射中的Worker。用户接受新digest、归档和映射后，统一控制器从`core_started`断点验证并原子激活新Worker，保留旧发布为停止状态下的回滚证据；其他五镜像、数据库、迁移、网络、模型和data所有权不重置。
15. OPS-001O修复候选清单权限契约：候选清单固定`root:root 0644`，内部状态、活动发布、身份和部署证据继续`root:root 0600`，env与管理员密码继续部署用户`0600`。首次`accept-release`失败不改变状态，修复人工升级后仍须重新取得一次性接受授权。
16. OPS-001P修复Web资源和Docker 29回环发布：主Web改为单Worker、仅internal edge且无端口；同Web镜像的非root代理连接edge与仓库外固定publish网络，并只绑定`127.0.0.1:18082`。代理没有data挂载或Secret，但publish默认网关的理论出站属于已接受UAT风险。新发布只替换Web，其他五镜像、数据库、迁移和Worker不重置。
17. OPS-001P完成后冻结四网拓扑和普通发布接口。候选清单改为部署用户0600的固定上传入口；普通发布不再安装新控制器或执行器，只更新用户接受的清单、固定digest和离线归档。数据库迁移、共享Nginx、生产、删除和清理仍单独停门。
18. 核心健康后先用活动Worker不可变Tag完成固定无网络真实OCR冒烟并记录`ocr_smoke_verified`；缺少该状态不得暂存Nginx。
19. 固定OCR冒烟通过后，由统一控制器暂存Nginx snippet；OPS-001Q升级后的`activate-nginx`根据固定8077配置确定性生成激活计划和更新文件，完成test/reload，`verify-uat`验证失败时执行固定备份回滚。8077首页/API/静态资源/Range只记录`shared_entry_verified`；共同使用人另行完成登录、项目、上传、CPU处理、OCR非空、预览、JPG/PDF及Range人工证据后，才能记录`basic_uat_verified`并观察共租户。
20. OPS-001R4保留数据根`10001:10001 0750`和主Web只读挂载，通过镜像内固定GID 10001使Nginx worker以`101:10001`读取API已授权的内部文件；loopback-proxy继续`101:101`且无数据挂载。真实`0750`目录上的X-Accel完整读取、Range及内部直访阻断必须在候选发布前通过，禁止用放宽宿主机权限替代。

OPS-001A/OPS-001B只解决loop存储阶段。共同使用人人工升级执行器和sudoers后，AI仍只能运行以下五条命令：

```bash
sudo -n /usr/local/libexec/smartscan/smartscan-uat-loop-storage status
sudo -n /usr/local/libexec/smartscan/smartscan-uat-loop-storage create
sudo -n /usr/local/libexec/smartscan/smartscan-uat-loop-storage verify
sudo -n /usr/local/libexec/smartscan/smartscan-uat-loop-storage stop
sudo -n /usr/local/libexec/smartscan/smartscan-uat-loop-storage recreate-empty
```

sudoers以目标平台支持的语法分别列出五条精确命令，不允许额外参数、`sudo bash`、`sudo sh`或通用`systemctl`；执行器SHA-256在人工升级时核对，安装后由root拥有且普通用户不可写。`recreate-empty`内部可以停止固定mount、删除并重建唯一固定的空UAT后备文件，但不授予通用`unlink`、`fallocate`、`mkfs`或`systemctl`。它不接受路径、大小、设备或命令参数，也不操作Docker、Nginx、网络、Secret或其他服务。本轮只修改仓库，不升级或运行服务器执行器。

任何`sudo`写入前先运行创建前计划校验，不传`--evidence`：

```bash
python tools/validate_uat_loop_storage.py \
  --allocation <PRIVATE_ALLOCATION> \
  --mount-unit <REVIEWED_MOUNT_UNIT>
```

占位确认、未确认硬限制、错误预算、错误路径/参数或缺少回滚说明都会失败关闭。创建完成后再增加`--evidence <PRIVATE_LOOP_EVIDENCE>`验证实际事实。

安装后且获得对应授权时，创建和验证命令为：

```bash
sudo -n /usr/local/libexec/smartscan/smartscan-uat-loop-storage create
sudo -n /usr/local/libexec/smartscan/smartscan-uat-loop-storage verify
```

执行器验证逻辑字节精确50 GiB、`blocks × 512`不小于逻辑字节、ext4/label/reserved block、实际可用至少48 GiB、挂载参数、唯一loop映射、autoclear和systemd状态；输出不包含真实loop设备名。证据文件只保存脱敏计算结果。

现有8077配置的单文件备份、增加include行与回滚不使用通用`sed`或人工路径参数。统一控制器只接受固定server配置和固定snippet，拒绝既有SmartScan冲突，生成并验证摘要绑定的更新文件；激活或入口验证失败只恢复控制器创建的固定备份，并在`nginx -t`通过后reload。网络创建、镜像导入、Compose迁移和启动仍只由已审核状态机执行。

将来停止和解除loop挂载的命令草案如下；必须先确认SmartScan容器全部停止，且不得对其他项目执行：

```bash
docker compose -p smartscan-uat --env-file <PRIVATE_DEPLOY_ENV> -f <REVIEWED_COMPOSE> stop
sudo -n /usr/local/libexec/smartscan/smartscan-uat-loop-storage stop
```

Compose停止属于尚未授权的应用阶段操作；受限执行器不执行Docker命令。`stop`会证明挂载解除、autoclear释放loop并禁用固定单元，后备文件始终保留；异常时停止并调查，不强制detach。

## 7. 验收

- 登录、刷新会话和退出；创建项目并验证跨用户隔离。
- 分片上传、断点续传、重复分片、大小/哈希错误和取消。
- 两个CPU Worker处理，AI关闭时基础流程正常。
- 原图/结果预览、页序和版本绑定；JPG及多页PDF导出。
- 鉴权下载、Range `206`、文件哈希和下载响应头。
- 精确停止/重启Compose及systemd mount后数据库和业务文件持久化；验证loop autoclear后能重新挂载。
- 验证兼容digest版本回滚；比较其他服务前后状态、错误率、资源和OOM，异常立即撤回。
- 8077的308、静态资源、API和内部指标404全部符合预期。

HTTP IP入口不能通过`getUserMedia`实时相机、企业微信、Android/iOS正式网络安全或完整移动验收；文件选择或系统拍照兜底也不等于实时相机通过。

## 8. 回滚

1. 先移除本次唯一Nginx include行或恢复精确备份，`nginx -t`后reload，退出外部流量。
2. 对精确项目执行`docker compose -p smartscan-uat ... stop`，默认保留对象取证。
3. 仅在确认三张网络没有非SmartScan端点且获得清理授权后执行精确项目`down`，不带`-v`；有未知端点立即停止。
4. 在应用容器确认停止后，单独授权受限执行器`stop`；它停止并禁用`mnt-data-smartscan-uat.mount`、确认autoclear释放loop设备并保留后备文件。不得向AI授予通用`systemctl`或`losetup`。
5. 删除systemd单元、后备文件、数据目录或网络是另一个破坏性授权，须列出每个绝对路径并核对挂载、端点、项目和所有权。
6. 当前迁移入口不提供自动降级。首次空库失败可经独立授权重建；产生数据后保留并向前修复。UAT无备份，不承诺数据回滚。
7. 只能回到用户已接受且兼容当前数据库、`/smartscan/`和loop契约的上一组digest。没有上一组时只能撤入口并停止整栈。

禁止任何prune、通配符删除、`down -v`、强删未知网络/卷、修改无关服务或把UAT目录转为生产。

## 9. 最终授权点

OPS-001C执行器/配置工具/sudoers、发布映射、六归档、六镜像导入、身份、所有权、PostgreSQL健康、迁移、核心服务、Nginx增量、共享入口及基础UAT均已完成，不得再列为待办或重复执行。后续仅剩OPS-002A HTTPS入口、独立监控/生产灾备决策，以及需要另行授权的停止、回滚、保留或清理。

未获相应授权前，不得创建目录、后备文件、文件系统、挂载、Secret、网络或容器，不得拉取镜像、迁移或修改/reload Nginx。
