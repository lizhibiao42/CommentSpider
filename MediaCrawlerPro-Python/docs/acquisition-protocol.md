# VoxAgent 持久化采集接口

本接口由调用方显式启用，支持 Windows 原生、Linux 和 macOS。
普通命令行采集无需设置以下环境变量。

## 能力探测

```sh
uv run main.py --acquisition-capabilities
```

返回 `schema_version: vox-acquisition-v1` 和支持的平台列表：`bili`、`xhs`、`dy`、`reddit`。
探测只使用 Python 标准库，不初始化账号、数据库或爬虫。

## 调用约定

调用方为每次平台/阶段操作分配唯一 ID，并通过子进程环境传入：

| 环境变量 | 含义 |
| --- | --- |
| `VOX_ACQUISITION_ID` | 1–100 位字母、数字、下划线或连字符；不同任务不得复用 |
| `VOX_ACQUISITION_PLATFORM` | 本次采集的平台，须与 `--platform` 一致 |
| `VOX_ACQUISITION_RESUME` | 设为 `1` 时要求原断点存在且平台、采集类型一致 |
| `VOX_CRAWLER_PARENT_PID` | 可选，调用进程的正整数 PID；调用进程退出后停止采集 |

使用数据库存储，并显式启用断点、传入与操作 ID 相同的 `--checkpoint_id`。
受管断点保存在 `data/checkpoints/vox/<operation-id>.json`，不查找其他任务的最近断点。
MySQL 的源表须使用 InnoDB；SQLite 也受支持。
Linux/macOS 的调用方应为爬虫创建独立进程组，便于父进程退出时清理整组。
Windows 使用进程句柄查询和 `taskkill /T` 清理，无需 WSL。

## 数据与恢复

启动时增量创建 `vox_crawl_observation`。源数据和经过隐私清理的操作副本在同一事务提交；
副本按 `operation_id`、`kind`、`entity_id` 唯一标识，重读同一页不会重复累计。
其他采集更新共享源表，不会覆盖已有操作的副本。

B站、抖音和小红书的评论页及其回复全部保存成功后才推进评论游标。
断点保存已提交评论数，恢复后继续累计评论限额。
存在失败页面或未完成内容/评论时，最终结果标记为失败并保留断点。

运行时输出 `@@MCPRO_EVENT@@` 加 JSON，包含操作 ID、平台、已提交内容/评论数量及断点状态。
原有 `---CRAWL_SUMMARY` 保留，受管采集另附 `operation_id` 和 `checkpoint_id`。
