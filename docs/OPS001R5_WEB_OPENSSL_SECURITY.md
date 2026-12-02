# OPS-001R5 Web OpenSSL运行包安全更新

## 触发证据

OPS-001R4已完成固定候选接受、离线交付、受控激活和共享入口复验。随后PR #136以更新后的漏洞数据扫描同源Web重建镜像，发现`libcrypto3`与`libssl3 3.5.9-r1`共2个可修复High，修复版本均为`3.5.9-r2`。该结果属于部署后出现的新供应链证据，不改写R4功能修复和现场部署事实，但按零可修复High硬门禁必须失败关闭。

## 修复契约

Web运行镜像继续使用审核过的固定基础镜像，并精确安装：

- `libxml2 2.13.9-r5`；
- `libcrypto3 3.5.10-r0`；
- `libssl3 3.5.10-r0`。

扫描器给出的最低修复线为`3.5.9-r2`；当前固定Alpine 3.24仓库已经只提供更高的`3.5.10-r0`。任一精确版本无法解析时构建失败，不退回无界升级。镜像构建后在容器内以`apk list --installed`独立核验三项版本；严格Critical和可修复High/Critical扫描继续保持零容忍，不使用忽略、改级、组件排除或VEX绕过。

## 不变边界

本工作包不改变主Web`101:10001`只读文件组、loopback-proxy`101:101`隔离、四张Docker网络、数据库、迁移、共享Nginx、控制器协议或其他五个镜像。通过代码与供应链门禁后仍只产生一个待接受的新Web固定digest、独立离线归档和只替换Web的六镜像清单；未经共同使用人明确接受，不下载到服务器、不上传、不导入也不激活。

## 固定源与离线候选

仓库修复由PR #136合并为提交`6f3fa6558f938f0da3a791d7bbc66937565ed60d`，对应Web源固定引用为`ghcr.io/j4meshub/smartscan-web@sha256:c87580d99441003b8131c6a2bf9dfb0ff2fa5206d2794d4ae0b1f1668a13a882`。main供应链构建、两类漏洞扫描、SBOM和SLSA全部通过。

候选清单`uat-2026-12-02-web-openssl-fix.json`以已激活R4清单`uat-2026-12-01-web-file-read-fix.json`及其LF摘要`3e6e9d81…4600`为唯一基线，只改变Web源、不可变本地Tag和归档名；清单自身LF SHA-256为`10273aa8ba5917ef57f15507ce1b64a4b966cfa82f2bef762f3236ac939e87e3`。平台manifest、Config、Layer/diff ID、归档大小与摘要仍必须由候选PR Linux CI生成，不能从源digest推测。

首次候选CI的Docker 29状态机在读取更深历史发布时正确拒绝缺失谱系层。修复只让离线工具从仓库审核清单集合按每层固定摘要返回完整祖先链，并让CI复制这些原始清单字节；不修改控制器、不搜索任意服务器路径，也不放宽归档或镜像身份门禁。

PR #137最终运行`46796289596`的23项检查全部通过。Web `linux/amd64` manifest为`sha256:8dfb5e54b87f38532d245243b905bd440c4127eac824754aa4d48b6c877926ce`，Config和预期运行时image ID为`sha256:89d54cb900d4715e557e8482fe8b41885f4899a7aba4ab1fd4397aaea35aa30c`，包含14个压缩Layer与14个RootFS diff ID；来源revision逐字等于`6f3fa6558f938f0da3a791d7bbc66937565ed60d`。

离线归档`smartscan-web-c87580d99441-linux-amd64.docker.tar`为`31,846,400`字节、SHA-256 `ec390c5387f6d359af614c9f40fe3ee3588b33f4936741ec95782e3bb7f4a8b0`，六归档合计`995,880,960`字节。严格Critical、可修复High/Critical、Docker 29/containerd、传统隔离daemon、真实OCR、X-Accel/Range、回环入口、AI关闭和无Registry均通过。

## 接受与受控激活

共同使用人于2026-12-02明确接受上述Web、归档和清单。PR #137合并为`9b567a897423f41258a1ac51bb7d4855d113300f`；main按需运行`46801032605`重新生成相同内容并通过全部离线门禁。本机工具完成固定Artifact下载、完整内容链复核及仓库外上传，没有把归档、内部配置或Secret提交Git。

统一控制器登记发布`smartscan-uat-2026-12-02-web-openssl-fix`后，一次`resume-basic-uat`只替换主Web与loopback-proxy并停在入口复验；一次`verify-uat`重新通过既有8077共享入口。最终活动Web不可变Tag为`smartscan-uat-web:sha256-c87580d99441`，主Web和代理健康，PostgreSQL、API及两个CPU Worker保持原容器，18082与8077均返回200。数据库、迁移、四张网络、Nginx配置、其他五镜像及历史回滚证据未改变。

该自动验证只恢复`shared_entry_verified`，不写入`basic_uat_verified`。用户仍须实际验证预览、CPU处理、OCR非空、JPG/PDF导出与Range下载；HTTP环境不构成实时相机、企业微信或正式移动端网络安全验收。
