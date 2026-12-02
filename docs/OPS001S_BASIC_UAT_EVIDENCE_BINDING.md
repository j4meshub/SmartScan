# OPS-001S 基础UAT证据绑定与完成门禁

## 目标

共同使用人已经在当前活动发布上完成登录、创建项目、图片上传、CPU处理、智能扫描、连续扫书、预览、JPG导出和PDF导出；PDF含可复制的非空OCR文本。困难倾斜图片按既定保守策略返回`document_edges_not_found`且原图未丢失。试卷净化尚未产品化，不属于本次基础UAT范围。

既有`shared_entry_verified`已经固定验证共享8077入口、API前缀、静态资源和Range响应，本工作包直接复用该证据，不再次下载文件正文。实时相机、企业微信和正式移动端网络安全继续排除在HTTP基础UAT之外。

## 缺口与修复

控制器原有人工证据契约要求绑定活动发布、OCR冒烟和共享入口三份root证据摘要，但部署用户不能读取`root:root 0600`文件，既有命令也不会安全导出这些非敏感摘要。直接猜测摘要、放宽root文件权限或让AI读取管理员密码都不可接受。

升级后的`verify-uat`在人工证据缺失时，只生成：

```text
/home/szhzx/smartscan-uat-offline-images/basic-uat-binding.json
```

该文件为`szhzx:szhzx 0600`普通单硬链接文件，只含当前发布ID、三份自动证据的SHA-256和固定方案标识。它不含Secret、管理员密码、内部地址、用户文件、OCR正文或响应正文。既有`shared_entry_verified`内容不重跑，Range人工项绑定其当前摘要。

仓库工具`tools/create_basic_uat_evidence.py`根据共同使用人的人工确认生成固定`basic-uat-evidence.json`。六个产物引用使用`privacy-preserving-manual-attestation-v1`：每个摘要由证据ID、发布ID、产物字段、确认布尔值和三份自动证据摘要的规范JSON计算。它是可复算、不可跨发布复用的人工确认引用，不伪装成用户文件内容哈希。

## 固定人工事实

人工记录除原有九项基础检查外，明确记录：

- 智能扫描和连续扫书完成；
- PDF可复制OCR文本非空；
- 困难倾斜输入出现`document_edges_not_found`属于保守失败；
- 保守失败时原图保留；
- 试卷净化不属于本次基础UAT范围。

控制器只在字段、时间、UUIDv4、当前发布绑定、全部人工确认、HTTP排除项及隐私保护摘要全部通过后生成`root:root 0600`回执并记录`basic_uat_verified`。缺项、摘要漂移、重复键、非UTF-8、尾随内容、链接、错误权限或过期证据均失败关闭。

## 状态与升级边界

本工作包不改变数据库、迁移、容器、网络、Nginx、镜像、发布映射或sudoers，只升级统一控制器包装器和Python控制器。升级后固定顺序为：

```text
status
→ verify-uat（仅生成非敏感绑定，仍等待人工证据）
→ 生成并原子上传人工证据
→ verify-uat（验证并记录basic_uat_verified）
→ status
```

OPS-001只有最终状态真实包含`basic_uat_verified`后才能标记完成；仓库测试或文档不能代替目标服务器回执。

## 升级资产

| 资产 | LF SHA-256 | 安装模式 |
|---|---|---|
| `deploy/ops/smartscan-uatctl` | `e704127e92ab1840f25a566813db043c64aab3352afad0bef1c1b7d416d3ee90` | `root:root 0755` |
| `deploy/ops/smartscan_uatctl.py` | `aade5466c424018e004175ec375cd492d965387e2404816aafd07989b34dbf71` | `root:root 0755` |

sudoers、validators、Compose、Nginx模板和发布清单均不变化。最终安装必须从合并提交Git对象导出LF原始字节，先安装Python控制器、最后安装含新摘要的包装器；安装后的第一条控制器命令只能是`status`。
