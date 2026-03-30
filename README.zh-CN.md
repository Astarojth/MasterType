# MasterType V5

[English](README.md)

一个面向 Windows 的可移植离线语音输入工具，适合 coding、research 和高频文本输入。

[下载最新 Release](https://github.com/Astarojth/MasterType/releases/latest) | [查看第三方说明](THIRD_PARTY_NOTICES.md) | [English](README.md)

![MasterType 演示截图](assets/demo.png)

把一台 Windows 机器快速变成可携带的离线语音输入工作站，内置运行时、可调热词，以及实用的客户端/服务端工作流。

## 为什么用 MasterType

- 默认离线：核心语音输入流程不依赖云端识别
- 便携部署：解压、放模型、启动即可在另一台 Windows 上使用
- 双识别路径：优先 `Qwen-ASR`，必要时回退 `Fun-ASR-Nano CPU`
- 文本工作流实用：支持听写、剪贴板粘贴、直接打字和规则清洗
- 可改造：热词、正则替换、快捷键和 LLM 角色都可继续编辑

## 快速开始

1. 从 GitHub Releases 下载最新的打包版本。
2. 在 Windows 机器上解压到任意目录。
3. 将所需语音模型放入 `models/`。
4. 运行 `start_server.exe`。
5. 运行 `start_client.exe`。
6. 按 `Scroll Lock` 开始和结束录音。

## 产品速览

| 模块 | 说明 |
| --- | --- |
| Runtime | 带依赖的便携 Windows 包 |
| 输入方式 | `Scroll Lock` 录音切换、剪贴板粘贴、直接打字 |
| 识别策略 | 优先 `Qwen-ASR`，回退 `Fun-ASR-Nano CPU` |
| 可定制项 | 热词、正则替换、启动脚本、角色模板 |
| 输出结果 | 纯文本、字幕、JSON 与后处理规则 |

## Release 下载说明

这个仓库对外公开源码，但面向最终用户的主入口仍然是打包好的 Windows release。

- 建议从 [Releases 页面](https://github.com/Astarojth/MasterType/releases/latest) 下载最新打包版本
- 仓库和 release zip 默认都不包含模型文件
- 公开分发时请保留 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)

## Release 特点

这个 release 目录：

- 保留了便携式运行所需的运行时和启动脚本
- 不包含任何语音模型文件
- 保留了一套偏 AI research / coding 的通用热词
- 去除了明显的个人信息、打赏内容和强个人化词库

## 模型下载

本 release 不附带模型，请自行下载。

你可以选两种方式：

1. 直接下载本项目当前兼容的现成模型包：
   `https://github.com/HaujetZhao/CapsWriter-Offline/releases/tag/models`
2. 查看模型官方项目，自行准备或转换所需模型文件：
   `https://github.com/alibaba-damo-academy/FunASR`
   `https://github.com/QwenLM/Qwen3-ASR`

下载后请放入本地 `models/` 目录。目录说明见 [models/README.txt](models/README.txt)。

## 主要功能

- 单击 `Scroll Lock` 开始录音，再单击一次结束
- 支持剪贴板粘贴模式和直接打字模式
- 支持托盘启动和静默开机启动
- 默认带 AI research 导向的热词和纠错规则
- LLM 角色文件保留为示例，默认不含任何 API Key
- 支持音视频文件转录为字幕、文本和 JSON

## 在另一台 Windows 上部署

推荐步骤：

1. 如果目标电脑缺少依赖，先安装微软 VC++ 运行库。
2. 解压 release 包到任意目录。
3. 单独下载模型文件并放入 `models/`。
4. 运行 `start_server.exe`。
5. 运行 `start_client.exe`。
6. 如有需要，运行 `install_startup.vbs` 添加开机启动。

## 你最可能会改的文件

- `config_client.py`：快捷键、粘贴模式、剪贴板恢复
- `config_server.py`：模型优先级和 fallback 阈值
- `hot.txt`：强制替换热词
- `hot-rule.txt`：正则替换规则
- `hot-server.txt`：Fun-ASR 语境热词

## 适合谁

- 想在 Windows 上用离线语音输入，但不想折腾完整安装器的用户
- 想继续修改热词、清洗规则和启动行为的开发者
- 想把本地 speech-to-text 工具在多台机器间携带使用的研究者

## LLM 角色说明

`LLM/` 目录只是示例配置：

- 默认 API Key 为空
- 不启用也可以正常使用
- 如果要启用，请先检查每个角色文件里的 provider、model 和 prompt

## 第三方与许可证

这个 release 依赖了多套上游项目与打包运行时。

特别感谢下面这些上游项目，它们让这个便携版离线语音输入工具成为可能：

- `CapsWriter-Offline`：提供了整体离线语音输入工作流、代码组织思路和模型打包约定
- `FunASR`：提供了 fallback ASR 路径及相关运行时集成基础
- `Sherpa-ONNX`：提供了打包环境中使用到的离线语音运行时组件
- `Qwen3-ASR`：提供了优先识别路径及相关集成基础

公开发布前，请先阅读 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

如果你继续公开分发或 fork 这个仓库，请保留该 notice 文件，并保留对其中列出上游项目的归属说明。

## 公开仓库说明

这个项目更偏向实用型、可改造的便携包，而不是完整安装器。

- 仓库中保留了便携运行所需的 Windows runtime
- 部分较大的运行时文件已通过 Git LFS 管理
- 语音模型文件刻意不随仓库分发
- 公开 fork 或二次分发时请保留上游归属与 notice 文件
