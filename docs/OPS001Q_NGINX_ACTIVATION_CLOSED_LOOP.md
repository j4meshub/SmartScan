# OPS-001Q 共享 Nginx 激活闭环

## 目标和现场断点

目标服务器已经完成`core_started`、`core_verified`、`ocr_smoke_verified`和`nginx_staged`，下一状态为`nginx_activated`。活动SmartScan snippet尚不存在，8077原配置未改变。旧控制器要求人工预装激活计划和更新文件，现场缺少两项资产；本工作包把它们改为由受限控制器根据固定现场配置确定性生成。

仓库开发、测试、PR和升级资产准备期间不修改服务器活动Nginx、容器、数据库、网络、Secret或状态文件。升级后仍从既有`nginx_staged`断点继续。

## 固定对象和权限

| 对象 | 契约 |
|---|---|
| `/etc/nginx/sites-available/fastapi_8077.conf` | 唯一目标，`root:root 0644`、普通文件、单硬链接；启用路径必须是解析到该目标的固定符号链接 |
| `/usr/local/libexec/smartscan/shared-8077-smartscan-location.conf` | 已安装、固定摘要的`root:root 0644`公开模板 |
| `/etc/smartscan/uat/nginx-smartscan-8077.locations.conf` | `stage-nginx`产生的`root:root 0600`暂存件 |
| `/etc/smartscan/uat/nginx-8077-server.updated.conf` | 控制器确定性生成的`root:root 0600`更新配置 |
| `/etc/smartscan/uat/nginx-activation.json` | `root:root 0600`，绑定固定路径、原始/更新/模板摘要、目标权限和既有入口基线 |
| `/etc/smartscan/uat/nginx-8077-server.original.conf` | 激活前精确备份，`root:root 0600` |
| `/etc/nginx/snippets/smartscan-uat-8077.locations.conf` | 激活后的固定snippet，`root:root 0644` |
| `/etc/smartscan/uat/nginx-rollback-evidence.json` | 脱敏回滚结果，`root:root 0600` |

控制器不接受路径、端口、include或配置正文参数，不输出完整配置。所有生成资产都拒绝符号链接、异常硬链接、异常类型、宽松权限和摘要漂移。

## 确定性生成和激活

`activate-nginx`先验证核心健康和固定暂存件，再解析唯一8077 server块。配置中已有`/smartscan`路径、固定include或多个8077 server块时立即停止。更新算法只在目标server块结束前插入：

```nginx
include /etc/nginx/snippets/smartscan-uat-8077.locations.conf;
```

移除这一行后必须逐字恢复原配置，否则拒绝生成。控制器记录原始、更新后和模板SHA-256以及目标所有者/模式，保存既有8077根入口的状态/跳转摘要。激活时保存精确备份、原子替换server配置并安装snippet，先执行`nginx -t`，成功后才执行`nginx -s reload`；从不restart。

## 入口验证和回滚

`verify-uat`只把下列自动检查记录为`shared_entry_verified`：

- `/smartscan`精确308到`/smartscan/`；
- H5首页和固定静态资源返回200；
- `/smartscan/api/health`返回200；
- 内部指标入口返回404；
- 静态资源Range请求返回206和正确`Content-Range`；
- 激活前既有8077根入口状态/跳转摘要不变；
- 核心服务持续健康。

激活或入口验证失败时，控制器只接受自己创建且摘要匹配的固定备份，只删除固定SmartScan snippet，恢复后再次执行`nginx -t`和reload。回滚失败则保留现场和失败证据，不伪造成功、不继续状态机、不触碰其他Nginx配置或服务。

`shared_entry_verified`不等于`basic_uat_verified`。登录、项目、上传、CPU处理、OCR非空、预览、JPG/PDF和Range下载仍由用户实际试用；HTTP不覆盖实时相机、企业微信或正式移动网络安全。

## 断点续接

- 已完成步骤重复执行只复核，不重复破坏性变更。
- 成功回滚留下的固定备份可以在全部摘要匹配时复用。
- 若进程在配置/reload完成后、写入`nginx_activated`前中断，控制器验证目标、snippet、备份和计划后再次test/reload并续记。
- 任何核心异常、18082异常、路径/权限/摘要漂移或不明确现场都失败关闭。

## 升级边界

本工作包只需要升级`smartscan-uatctl`和`smartscan_uatctl.py`；Compose、validators、sudoers和Nginx模板不变。合并后必须从Git对象导出LF原始字节，以普通用户上传到固定暂存目录并核验摘要；root安装由共同使用人一次完成。安装后的第一条命令只能是`status`。

| 资产 | LF SHA-256 |
|---|---|
| `deploy/ops/smartscan-uatctl` | `af7a1269d1a9964955f095297562d7de9e10cee713675acfb7aab34b2896f680` |
| `deploy/ops/smartscan_uatctl.py` | `c9d0d3ad90fde90429a1aa2b749cb3b8bcf53c5efe23ec0f4ab992b7f9fd0eb0` |
| `deploy/ops/smartscan_uat_validators.py`（不变） | `27916a63ea05c9fb149255b5ee63edc1bd43b1f4e26ec347266eef6026e0467b` |
| `deploy/sudoers/smartscan-uatctl`（不变） | `081caf34e05798cc556e495728b6b88ce3b2318a3990ca4351d347a2ffcefef3` |
| `deploy/compose/docker-compose.uat.yml`（不变） | `01b5970c309074a19e5722c8ce2ae2a1a646b69cea6777b29140121cb1d76b37` |
| `deploy/nginx/shared-8077-smartscan-location.conf.template`（不变） | `500aee2ae34f6a14e658823588899647ece628b97fb65554132eef95e741d227` |
