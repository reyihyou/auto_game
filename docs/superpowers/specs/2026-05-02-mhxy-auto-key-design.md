# 梦幻西游自动按键工具 — 设计文档

## 概述

一个 Windows 桌面自动化工具，当梦幻西游窗口在前台时，按用户配置的规则自动模拟按键。支持系统托盘运行，首次检测时确认后静默执行。

## 技术选型

| 层面 | 选型 | 用途 |
|------|------|------|
| GUI | CustomTkinter | 主窗口、配置界面 |
| 系统托盘 | pystray | 托盘图标、最小化/恢复/退出 |
| 窗口检测 | win32gui (pywin32) | 检测前台窗口标题 |
| 按键注入 | pynput | 模拟键盘按键 |
| 打包 | PyInstaller | 单文件 exe 分发 |

## 架构

### 三层结构

```
GUI 层    →  MainWindow (CustomTkinter) + TrayIcon (pystray) + ConfirmDialog
        │
控制层    →  AutomationController (协调器)
        │
服务层    →  WindowMonitor (win32gui) + RuleEngine + KeySender (pynput)
```

- **GUI 层**: 只负责界面展示和用户交互，通过回调与 Controller 通信
- **控制层**: AutomationController 作为核心协调器，连接 GUI 和底层服务，管理状态机
- **服务层**: 三个独立模块，各自负责单一职责

### 线程模型

| 线程 | 职责 | 方式 |
|------|------|------|
| 主线程 | GUI 事件循环 (customtkinter) | 阻塞 |
| 监控线程 | 每 500ms 检测前台窗口 | daemon, 可退出 |
| 规则线程 | 按间隔调度按键注入 | daemon, 可暂停/恢复 |

线程间通过 `queue.Queue` + `threading.Event` 通信，GUI 回调使用 `after()` 投递到主线程。

### 模块职责

**WindowMonitor**
- 每 500ms 通过 `win32gui.GetForegroundWindow()` + `win32gui.GetWindowText()` 获取前台窗口标题
- 与目标窗口名称做子串匹配
- 状态变化时通过 Queue 通知 Controller

**RuleEngine**
- 管理最多 3 条规则
- 每条规则拥有独立的计时器和间隔
- 支持添加、删除、列表查询

**KeySender**
- 使用 pynput 发送按键到当前前台窗口
- 支持按键: F1-F12、数字、字母、Space

**AutomationController**
- 维护状态机 (IDLE / WAITING_CONF / RUNNING / PAUSED)
- 接收 WindowMonitor 的状态通知
- 在 RUNNING 状态下驱动 RuleEngine 按间隔触发

## 状态机

```
启动 → IDLE → (首次检测梦幻西游) → WAITING_CONF → RUNNING ⇄ PAUSED
                             用户拒绝 → IDLE (继续监控, 不再弹窗)
```

- IDLE: 托盘运行，等待检测
- WAITING_CONF: 首次检测到目标窗口，弹出确认对话框
- RUNNING: 正在执行规则
- PAUSED: 目标窗口切走，暂停执行

关键规则:
- IDLE → WAITING_CONF 仅在首次检测触发一次（进程生命周期内）
- 用户拒绝后回到 IDLE，不再弹窗，除非重启工具
- PAUSED → RUNNING 自动恢复，无需确认
- 关闭工具时退出托盘并停止所有线程

## 数据模型

### 规则 (Rule)

| 字段 | 类型 | 说明 |
|------|------|------|
| id | int | 唯一标识 |
| key | str | 按键名称 |
| interval | int | 间隔秒数 |

### 配置文件 (config.json)

```json
{
  "target_window": "梦幻西游",
  "rules": [
    {"id": 1, "key": "F5", "interval": 180},
    {"id": 2, "key": "F6", "interval": 300}
  ]
}
```

## UI 设计

### 主窗口（紧凑卡片式）

- 顶部栏: 标题 + 运行状态 + 最小化/关闭按钮
- 窗口信息区: 显示目标窗口名称
- 规则列表区: 每条规则显示编号、按键、间隔，可删除
- 底部: [+ 添加规则] 按钮
- 关闭按钮 = 最小化到系统托盘

### 添加规则弹窗

- 按键下拉选择 (F1-F12, 1-9, A-Z, Space)
- 间隔输入（秒，范围 1-9999）
- 确认/取消按钮

### 确认弹窗（首次检测）

- 标题: "检测到梦幻西游"
- 内容: "是否启动自动按键？"
- 两个按钮: [开始执行] [暂不执行]

## 依赖清单

```
customtkinter>=5.2
pystray>=0.19
pywin32>=306
pynput>=1.7
Pillow>=10.0        # pystray 图标依赖
PyInstaller>=6.0    # 仅构建时
```
