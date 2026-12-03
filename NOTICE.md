# 来源与许可证声明

## 本仓库内容

本仓库提交内容只包含原创的分析文档、版本锚点配置、巡检脚本、Tauri 适配层和工作流。上游源码通过 `vendor/evolution` Git submodule 引用，**不复制进本仓库树**。构建 Tauri 安装包时会在本地临时目录组装上游代码与 Node 运行时；该安装包已被 `.gitignore` 排除，不会随仓库提交。

## 上游项目

| 项目 | 地址 | 许可证口径 |
| --- | --- | --- |
| Xb-Fishing/qq-farm-evolution | https://github.com/Xb-Fishing/qq-farm-evolution | GitHub 元数据 `license: null`；README 声明“仅供学习和研究” |
| it00021hot/qq-farm-rust | https://github.com/it00021hot/qq-farm-rust | GitHub 元数据 `license: null`；README 写“仅供学习使用”，`Cargo.toml` 写 `MIT OR Apache-2.0`，但仓库没有 LICENSE 文件，口径存在冲突 |

## 使用限制

- 在授权口径澄清前，不要把上游源码复制进本仓库后再公开发布。
- 路线 A 的本地安装包运行时包含上游 evolution 代码；可以本地构建和个人使用，但**公开发布含上游代码的 Release/二进制前必须先取得作者授权**。
- 如需 fork、引用或再分发包含上游代码的产物，请先取得对应作者授权，或仅作为个人学习使用。
- 上游项目均提示：自动化操作可能违反游戏服务条款，账号限制、数据损失等风险由使用者自行承担。
- 登录 Code、Cookie、面板密码、TSDK 配置均属敏感信息，不要提交到 Git 或写入公开 Issue。
