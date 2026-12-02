# OPS-001R4 Web只读文件权限兼容修复

## 现场证据与根因

HTTP上传兼容Web激活后，用户重新上传的三组图片均完成了项目创建、上传会话、分片写入和完成确认；服务器日志依次返回`201/201/200/202`，业务文件也已由API/Worker以`10001:10001`写入固定数据目录。因此本次现象不是上传失败或图片丢失。

页面内容请求随后稳定返回`403`。主Web的Nginx错误日志显示，内部`X-Accel-Redirect`读取固定业务文件时在`openat()`得到`Permission denied`。UAT数据根目录为`10001:10001 0750`，容器内主Web worker原为`101:101`且没有补充组；文件虽为`0644`，worker仍无法穿过数据根目录。

## 最小权限修复

- Web镜像确定性创建只读数据组`smartscan-data`，固定GID为`10001`；不改变镜像默认用户和主进程启动方式。
- 主Web配置固定为`user nginx smartscan-data;`，worker继续使用UID`101`，主组切换为GID`10001`，只取得穿过`0750`数据根及读取既有只读挂载文件所需的最小权限。
- Compose中的业务数据仍为只读bind mount；不修改宿主机目录所有者、模式、API/Worker身份、数据库、网络、Secret或共享Nginx。
- `loopback-proxy`继续由Compose显式固定为`101:101`，使用独立配置，不挂载业务数据，也不取得数据组身份。

## 自动化门禁

Linux集成测试以真实`10001:10001`所有者和`0750`数据根启动主Web，要求鉴权后的内部文件发送、完整下载、Range、响应头和内部路径直访阻断全部通过；同时从`/proc`确认至少一个Nginx worker为`101:10001`。容器供应链测试还逐项验证固定组、主Web配置、单worker/PID/内存、非root代理配置、SBOM、SLSA、零Critical和零可修复High/Critical。

修复只产生新的Web候选。PostgreSQL、API、Worker、AI Gateway和Ops保持现有固定digest；用户明确接受新Web digest、离线归档和六镜像清单后，才允许沿现有普通Web增量协议下载、上传、接受和激活。现有项目与图片保留原状，修复激活后可直接重新打开验证预览和Range，不自动写入`basic_uat_verified`。

## 固定候选与发布基线

仓库修复已由PR #134合并为提交`d7d3e3444a0ff981b38e7570b540584a3cc3d99d`。该提交发布的Web源固定引用为`ghcr.io/j4meshub/smartscan-web@sha256:556a320a41b536d6c5b17faf22cd6c984ea23177d00eb24fff128e3736d47e75`；SBOM与SLSA仍由同一主线供应链绑定。

候选清单`uat-2026-12-01-web-file-read-fix.json`以当前已激活的`smartscan-uat-2026-12-01-http-upload-fix`及其LF摘要`4c9da640…a390`为唯一基线，只改变Web源引用、本地不可变Tag和离线归档名。离线归档大小、SHA-256、平台manifest、Config、Layer/diff ID、双Docker导入、X-Accel真实权限读取及漏洞结果必须全部由候选PR Linux CI产生；在这些证据和用户明确接受均完成前，不得下载、上传或部署到服务器。

PR #135的最终离线门禁运行`46618798375`证明：候选清单LF SHA-256为`3e6e9d81e4ff33483bc4ad4feba791c9a1b7ed81d6f83de5b12ff02003d14600`；Web离线归档`smartscan-web-556a320a41b5-linux-amd64.docker.tar`为`29,255,680`字节、SHA-256 `361f6052fe442cfb8e29f3b099d57b0310792c2baed523f00ea4258d168b3c34`。`linux/amd64` manifest为`sha256:7757dfe28a9f4f0f018dfb10eaa2d34579b8100b2a98680f2da634544314d42e`，Config及预期image ID为`sha256:5b675f3dfb0b03e7a259fa027a273d10ab639a726e2774a200ea3bbf150698f9`，包含14个压缩Layer和14个RootFS diff ID。严格Critical、可修复High/Critical、Docker 29/containerd、独立无网络传统daemon、真实OCR、回环入口及完整连续发布状态机均通过；Config.User为空，主Web身份继续由镜像Nginx配置及Compose代理覆盖分别约束。

## UAT受控激活结果

共同使用人于2026-12-02明确接受上述Web、归档和清单。按需Actions运行`46781470203`从合并提交`66e9a30b344a510e3c2b945b97dd42f9aa4960bc`重新生成同一固定制品，并再次通过多平台单元、两类漏洞扫描、Docker 29/containerd与传统无网络daemon门禁。本机工具以`.part`续传完成下载后，重新验证六镜像内容链和总计`993,290,240`字节映射；固定Web归档及清单摘要与接受值逐字一致。

固定工具随后以普通部署用户上传Web归档、映射、清单、既有publish网络确认和候选入口；五个对象均为`0600`单硬链接普通文件，无`.part`残留。统一控制器一次`accept-release`登记候选，一次`resume-basic-uat`完成离线导入、Docker 29身份验证、只替换主Web与loopback-proxy并原子激活；数据库、迁移、API、双Worker、网络和共享Nginx配置均未重建或改变。一次`verify-uat`重新通过共享入口，最终状态恢复至`shared_entry_verified`，下一门禁仍为人工`basic_uat_verified`。

现有人工上传项目和业务文件继续保留。目标服务器的真实预览、处理、JPG/PDF和Range仍须共同使用人在H5中实际复验；本次部署及自动入口验证不能替代这些业务验收，也不会自动写入`basic_uat_verified`。
