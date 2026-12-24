# Codex Background Resume Skill

[English](README.md) | [简体中文](README-CN.md)

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

目前Codex缺少**在后台运行任务、任务完成后自动唤醒**的能力，导致其需要轮询检查任务状态来保持会话。

这个Skill基于Codex CLI，能让Codex学会如何**在对话结束、任务完成后恢复原先的对话**，从而避免轮询。
> 同样可用于**ChatGPT 桌面 App**，它一般内置了Codex CLI。

适用于**独立且需要长时间等待**的任务，例如模型训练、远程数据收集、构建和测试等。


## 运作方式

```text
Codex 启动独立任务，结束当前轮次
                ↓
         后台任务独立运行
          （无需模型轮询）
                ↓
          任务结束 / 完成事件
                ↓
         投递任务相关的回调消息
                ↓
       原会话验证结果并继续工作
```

这是一个可复用、推广的**工作流模式**，或者说**思路**，而非具体的程序。

该Skill指导Codex编写一个针对当前任务的小脚本、程序，或使用本地完成事件。

[`examples/`](examples/)里演示了其基本原理和它的大致实现方式。

## 安装

克隆本仓库或下载本仓库的源码到Codex的技能目录中即可。仓库本身就是一个完整的Skill。

确保技能目录下的 `codex-background-resume/` 直接包含 `SKILL.md`、`examples/` 和 `references/`。关于技能目录和加载方式，参见 [Codex 技能官方文档](https://learn.chatgpt.com/docs/build-skills)。

## 使用示例

```md
用`$codex-background-resume`来启动模型训练。训练完成后，验证最佳检查点并报告评估指标；如果失败，则报告中断和最后可用的检查点。
```

```md
用`$codex-background-resume`启动构建任务并在后台运行。任务完成后恢复当前对话，检查输出并运行约定的冒烟测试。
```

```md
提交远程收集任务，用`$codex-background-resume`等待该任务的最终状态，然后检查收集的分片。
```

Agent应该在结束当前对话前，捕获**线程ID、工作目录、任务ID、完成条件、日志及产物路径和授权的下一步操作**。

## 恢复会话

后台任务完成后，脚本需要向原会话发送一条回调消息，例如任务的执行结果、日志位置以及接下来需要完成的工作。回调的内容由Agent根据具体任务自行设计，没有固定的提示词。

Skill 提供了两种恢复思路：

- **直接入队（`queue`）**：如果用户确定会保持 Codex 进程运行，并且原会话能够接收队列消息，可以通过 `codex queue` 将回调投递给原会话。
- **自动恢复（`auto`）**：如果 Codex 可能关闭，或其运行状态不确定，则先尝试 `codex exec resume` 直接恢复原会话。如果明确因为会话写锁而被拒绝，且回调尚未开始执行，就使用 `codex queue` 投递一次。

后者能在Codex未运行时，主动拉起Codex进程并恢复原会话，并在该轮对话结束后正常退出，不会长期占用会话。

## 兼容性

该工作流不依赖特定操作系统。不同平台主要是在后台进程的启动方式上有所区别。

| 平台 | 示例 | 实现说明 |
| --- | --- | --- | --- |
| Linux | [linux-callback.sh](examples/linux-callback.sh) | [linux.md](references/linux.md) |
| Windows | [windows-callback.ps1](examples/windows-callback.ps1) | [windows.md](references/windows.md) |

这些示例仅模拟一个等待 5 秒后结束的任务，并演示如何回调原会话。示例会向指定会话发送真实消息，因此只应在明确需要验证回调时运行。需要执行真实任务时，应由Agent根据实际环境编写相应的脚本，而不是修改Skill中的示例。

其他平台可以参考同一思路实现，具体兼容性取决于 Codex CLI 和后台进程管理方式。

## 限制

- 后台进程并不保证能够跨越**系统休眠、关机、重启或进程清理**，这取决于Agent实现该进程的方式。
- 模型参与任务启动、回调处理及后续推理时，仍会消耗额度。
