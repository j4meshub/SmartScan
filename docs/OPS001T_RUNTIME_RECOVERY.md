# OPS-001T UAT运行态恢复与共享盘门禁纠偏

## 结论

2026-12-10现场证据确认，两个CPU Worker此前均以`exit=137`、`OOMKilled=true`退出；每个容器的2 GiB硬上限被真实任务推到99.97%，应用日志没有对应异常栈。问题属于运行资源上限不足，不是任务状态机、模型文件或数据库故障。

修复后的固定契约为：每个CPU Worker保持1.25 vCPU和256 PID，将内存上限提高到3 GiB、memory+swap上限固定为4 GiB，把`SMARTSCAN_OCR_CPU_THREADS`固定为2，并仅为两个CPU Worker设置`on-failure:3`有限失败重启。其他服务继续`restart: "no"`。基础栈合计5.6 vCPU/10.6875 GiB，启用AI后7.6 vCPU/13.6875 GiB，仍低于8 vCPU/16 GiB整栈上限。

现场先以可逆`docker update`把两个既有Worker调整到3 GiB和最多3次失败重启，再逐个启动。两个实例均恢复运行，空闲基线分别约373 MiB和289 MiB，未发生重启或新OOM。该运行时修复不改变镜像、数据、网络、数据库、迁移、Nginx或发布映射；仓库Compose是容器未来重建时的持久事实来源。

## `/mnt/data`归因与新门禁

SmartScan UAT的50 GiB loop后备文件在创建时已完整物理预分配且持续保持非稀疏。loop内业务数据增长只改变这50 GiB文件内部块分配，不会继续扩大父文件系统占用。SmartScan额外位于共享Docker根目录的增长受固定镜像、每容器`10m×3`日志轮转和无在线构建约束；现场可见的SmartScan镜像与可写层远低于1 GiB。

同一天两次现场复核中，SmartScan loop和发布均未变化，而`/mnt/data`可用空间由约111 GiB回升到约458 GiB。这一数百GiB变化证明先前共享盘压力来自其他共享活动或其清理，不是SmartScan固定loop写入。为避免在已完整预分配的UAT上把大盘百分比重复计入，UAT父盘门禁调整为：

- 创建50 GiB loop前，完整预分配后必须仍保留至少200 GiB；
- loop已存在时，父盘可用空间必须至少200 GiB；
- 低于250 GiB进入预警和只读归因，低于200 GiB停止SmartScan新增写入或新增制品；
- inode可用比例仍不得低于15%；
- 不自动`prune`，不删除、移动或停止任何共租户对象。

本调整只适用于完整预分配的SmartScan UAT loop，不改变loop内部2 GiB绝对余量、15%比例余量和70/85/95业务阈值，也不改变未来生产容量评估。

已经安装的旧loop维护执行器按既有安全约束保持字节不变，其低频`create`/`recreate-empty`仍执行更严格的历史15%/200 GiB检查；当前loop已创建且不需要重建。日常部署预检和统一控制器运行态验证采用本决策的固定200 GiB契约，避免为本次运行恢复扩大旧root执行器范围。

## 回滚

运行时Worker资源可回滚为每个2 GiB、`restart=no`，但现场证据已证明该配置会在真实OCR任务下OOM，因此仅用于诊断，不作为可接受运行状态。仓库Compose升级失败时保留当前容器及其3 GiB运行时配置，不重建容器；共享盘门禁回滚不涉及文件、loop或数据变更。

## 完成证据

PR #143全部适用CI通过并合并为`2c93805b223fc7b5aa92d46ab38a4ebadf260afb`。共同使用人完成root资产人工升级后，2026-12-10只读复核确认：

- 包装器、Python控制器、原生校验器和Compose摘要与合并产物一致；
- 两个CPU Worker均为running、`OOMKilled=false`、`RestartCount=0`，固定3 GiB内存、4 GiB memory+swap和`on-failure:3`；
- `/mnt/data`可用`456,295,755,776`字节，高于250 GiB预警线和200 GiB硬门禁；
- 控制器完整包含`basic_uat_verified`，返回`next_required=complete`和`status=passed`。

因此`OPS-001T`已完成。后续公司真实AI启用由独立`AI-UAT-001`承接，不在本工作包中自动启用AI Profile或修改Secret。
