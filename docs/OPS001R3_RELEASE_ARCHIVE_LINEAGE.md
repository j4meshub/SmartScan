# OPS-001R3 增量发布归档谱系解析

## 问题与现场断点

HTTP上传兼容Web候选已固定并上传。OPS-001R2控制器升级后，第一次`accept-release`以`archive_missing`失败关闭；活动发布、镜像、容器、Nginx和状态机均未改变。

现场只读证据证明归档没有丢失：初始发布的归档在固定上传根目录，Worker修复归档在`smartscan-uat-2026-11-26-worker-fix`目录，当前Web归档在其发布目录。当前Web发布沿用更早的Worker修复，但旧解析器只能选择“当前发布目录”或“根目录”，因此无法找到合法的历史增量归档。

## 固定解析契约

控制器按以下顺序解析每个服务：

1. 当前清单为`1.0`时，只使用上传根目录中的固定归档。
2. 当前清单为`1.1`且该服务属于唯一`changed_services`时，只使用当前release ID目录中的归档。
3. 服务未变化时，读取固定`base_release_id`目录的`release-manifest.json`；初始发布继续兼容既有根目录清单。
4. 基础清单SHA-256必须逐字等于`base_release_manifest_sha256`，同一服务的镜像对象必须与当前清单完全一致，随后才进入下一层。

release ID只允许固定SmartScan日期格式；上传目录必须为部署用户0700、清单为0600普通单硬链接。循环、超过16层、路径穿越、摘要漂移、服务集合变化和镜像对象漂移全部失败关闭。

## 部署边界

本修复只更新`smartscan-uatctl`和`smartscan_uatctl.py`。Compose、validators、sudoers、四张网络、数据库、迁移、Nginx模板和候选制品不变。升级后从原安全断点重新执行一次`accept-release`；成功后再由既有`resume-basic-uat`和`verify-uat`完成Web激活及共享入口复验。

## 验证结论

PR #132的最终夹具按目标服务器真实布局构造活动Web基线、初始发布、Worker增量和当前候选四层证据。控制器在Docker 29/containerd与独立无网络传统daemon中均完成六镜像导入、身份校验、数据库、迁移、核心服务、增量Web激活及入口断点验证；提交`91d05105`的20项GitHub检查全部通过。早期权限、夹具和导入路径失败均保留为门禁改进证据，没有通过放宽摘要或复制历史归档绕过。

## 目标服务器结果

PR #132合并为`1c934d87bb5a16275de36af0c81b665b2c64611e`后，共同使用人只安装了从该Git对象导出的两项控制器资产。固定HTTP上传兼容Web候选一次`accept-release`通过，一次`resume-basic-uat`完成受控激活并只使旧Web绑定的共享入口证据失效；随后一次`verify-uat`重新写入`shared_entry_verified`。数据库、迁移、OCR、核心和Nginx激活状态均未重置，最终只剩用户人工`basic_uat_verified`门禁。
