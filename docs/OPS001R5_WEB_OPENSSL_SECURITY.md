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
