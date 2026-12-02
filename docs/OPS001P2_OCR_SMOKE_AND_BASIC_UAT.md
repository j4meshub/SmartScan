# OPS-001P2 固定OCR运行冒烟与基础UAT证据门禁

## 目标与现状

目标服务器已经完成`core_started`和`core_verified`。既有`core_verified`继续作为真实历史，证明PostgreSQL、API、双CPU Worker、Web、loopback-proxy、资源、网络、Worker心跳和`127.0.0.1:18082`通过；它不再被扩大解释为目标服务器已经执行真实OCR推理。

OPS-001P2增加独立状态`ocr_smoke_verified`，并把后续顺序固定为：

```text
core_verified
→ ocr_smoke_verified
→ nginx_staged
→ nginx_activated
→ shared_entry_verified
→ basic_uat_verified
```

本工作包不改变Compose、镜像、发布映射、数据库、迁移或Nginx模板，也不新增执行器或sudoers命令。当前断点升级后唯一允许的续接命令是既有的：

```bash
sudo -n /usr/local/libexec/smartscan/smartscan-uatctl verify-core
```

当`core_verified`已存在时，`verify-core`不会重建、重启或重新验证核心服务，只运行固定OCR冒烟；成功仅新增`ocr_smoke_verified`。重复执行会重新确认模型运行能力，但不会重复写入完成步骤。

## 固定OCR冒烟

控制器使用当前活动发布的Worker本地不可变Tag，启动固定名称`smartscan-uat-ocr-smoke`的一次性容器。运行参数固定为：

- `--pull never`、`--network none`、`--read-only`；
- `--user 10001:10001`、`--cap-drop ALL`、`no-new-privileges`；
- 1.25 CPU、2 GiB内存、256 PID；
- 512 MiB有界`/tmp` tmpfs，固定`HOME=/tmp/smartscan-home`，与生产Worker的PaddleX缓存约束一致；
- 只读挂载`/mnt/data/smartscan/uat/models/ocr`；
- 不使用env-file、不挂载业务数据、不连接任何Docker网络或业务服务。

输入是控制器源码中固定的1200×240黑白高对比度合成PNG，只包含`SMARTSCAN OCR 2026`。固定SHA-256为：

```text
d52709bfd19d3d12640c0dcffc99046a39e0c12ec98373bce4e2225dffdb38f6
```

容器调用生产`PaddleOcrEngine`和服务器已经安装的`PP-OCRv6-small-v1`，不使用Mock。识别结果以NFKC、转大写并删除非`A-Z0-9`字符的规则规范化，必须同时包含`SMARTSCAN`和`2026`。控制器只接收并保存输入摘要、模型版本、行数、置信度范围、规范化结果摘要、命中特征和耗时；完整识别文字、环境变量、Secret及路径均不输出。失败不会写入`ocr_smoke_verified`，也不会删除既有`core_verified`。

脱敏结果保存为root拥有的`/etc/smartscan/uat/ocr-smoke-evidence.json`，精确权限`0600`。

## 共享入口与基础UAT不是同一门禁

`verify-uat`在共享Nginx激活后先自动验证：

- `/smartscan/`首页返回200；
- `/smartscan/app.js`静态资源返回200；
- `/smartscan/api/health`经API前缀返回200；
- 对`/smartscan/app.js`的`Range: bytes=0-0`返回206及合法`Content-Range`。

通过后只记录`shared_entry_verified`并写入`shared-entry-evidence.json`。即使首页HTTP 200，也绝不自动记录`basic_uat_verified`。

完整基础UAT由服务器共同使用人使用已安全保存的管理员密码人工完成。AI和控制器不读取、验证或传递密码。人工证据固定上传到：

```text
/home/szhzx/smartscan-uat-offline-images/basic-uat-evidence.json
```

当共享入口已经通过而人工证据尚不存在时，`verify-uat`先生成部署用户可读的固定绑定：

```text
/home/szhzx/smartscan-uat-offline-images/basic-uat-binding.json
```

该文件只包含当前`release_id`、活动发布摘要、共享入口证据摘要、OCR冒烟证据摘要和固定摘要方案标识，不含Secret、管理员密码、内部地址、文件路径正文或用户文件内容。`tools/create_basic_uat_evidence.py`只接受这份固定绑定，为人工确认项生成`privacy-preserving-manual-attestation-v1`引用摘要；摘要绑定证据ID和当前三份自动证据，可复算但不能被解释为用户文件内容哈希。Range项直接绑定已经通过的`shared_entry_verified` Range证据，不为完成人工门禁再次下载文件正文。

文件必须为部署用户所有、普通文件、非符号链接、单硬链接、精确`0600`，且不超过64 KiB。JSON拒绝重复键、非UTF-8、错误类型及尾随内容。证据必须：

- 绑定当前`release_id`、活动发布摘要、OCR冒烟证据摘要和共享入口证据摘要；
- 使用七天内的带时区时间、UUIDv4证据ID和确认人标识；
- 对登录、创建项目、上传、CPU处理、OCR非空、预览、JPG导出、PDF导出和Range下载逐项确认；
- 为项目引用、上传源、OCR结果、JPG、PDF和Range响应分别记录发布绑定的隐私保护确认摘要，不包含原文、账号、密码、内部地址或用户文件；
- 明确把实时相机、企业微信和正式移动端网络安全记录为`false`，不能把HTTP兜底误记为HTTPS能力。

控制器验证后生成root拥有、`0600`的`basic-uat-receipt.json`。回执绑定证据文件摘要和当前发布，只保留计数、摘要及确认人标识摘要。人工确认本身属于受信任管理门禁；根回执使证据在接受后可审计且不可静默替换。OPS-001只有在`basic_uat_verified`存在后才能标记完成。

## 升级资产

本工作包只需升级两个文件；sudoers命令集合不变：

| 资产 | LF SHA-256 | 安装模式 |
|---|---|---|
| `deploy/ops/smartscan-uatctl` | `47862006578f84efaf631e1ff2fe1ccc4ed792afcb7ef5c7985950a27fc16538` | `root:root 0755` |
| `deploy/ops/smartscan_uatctl.py` | `226d4432faa8276e921cc164853753071a1f4986468c1058c410698d063c2fd9` | `root:root 0755` |

合并后必须从main合并提交的Git对象导出LF原始字节，上传到固定普通用户暂存目录。共同使用人审核后按“Python控制器→包装器”安装，包装器最后切换内置摘要门禁：

```bash
sudo install -d -o root -g root -m 0700 /usr/local/libexec/smartscan/.ops001p2-backup
sudo install -o root -g root -m 0755 /usr/local/libexec/smartscan/smartscan-uatctl /usr/local/libexec/smartscan/.ops001p2-backup/smartscan-uatctl
sudo install -o root -g root -m 0755 /usr/local/libexec/smartscan/smartscan_uatctl.py /usr/local/libexec/smartscan/.ops001p2-backup/smartscan_uatctl.py
sudo install -o root -g root -m 0755 <固定暂存目录>/smartscan_uatctl.py /usr/local/libexec/smartscan/smartscan_uatctl.py
sudo install -o root -g root -m 0755 <固定暂存目录>/smartscan-uatctl /usr/local/libexec/smartscan/smartscan-uatctl
sudo sha256sum /usr/local/libexec/smartscan/smartscan-uatctl /usr/local/libexec/smartscan/smartscan_uatctl.py
sudo visudo -cf /etc/sudoers.d/smartscan-uatctl
sudo -k
sudo -n /usr/local/libexec/smartscan/smartscan-uatctl status
```

升级后第一条命令只能是`status`，应保留现有`core_verified`并显示`next_required=ocr_smoke_verified`。若摘要、visudo或status失败，只按相反顺序恢复上述两个备份文件；不得编辑状态文件。
