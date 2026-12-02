---
name: prd-00005-bench-open-folder
sequence: 5
description: 查看结果标题栏增加打开本集文件夹，整夹发给同事
status: accepted
last_accepted_at: 2026-12-02T08:45:14Z
accepted_commit: f0bd757
accepted_branch: main
accepted_scope: R0
created: 2026-12-02T08:40:00Z
---

# PRD: 查看结果打开本集文件夹

| 属性 | 内容 |
|------|------|
| 状态 | 工程：accepted。见文末「工程验收状态」 |
| 范围 | 漫剧操作台「查看结果」标题栏：返回左侧加「打开所在文件夹」，打开这一集 `output/<主题>/` |
| 关联 | docs/workflows/libtv-studio.md、docs/DESIGN.md、src/studio/static/index.html、src/studio/server.py、src/studio/hub_worker.py、src/studio/bench.py |
| 不改 | 配音标签里的「打开所在文件夹」（仍只开 `voiceover/`）、目录结构、配音与分镜生成、脚本分段 |

## 背景与问题

查看结果要把这一集的提示词整夹发给同事时，现在只能切到配音标签，再点那里的「打开所在文件夹」，打开的还是 `output/<主题>/voiceover/` 子夹。人物、场景、分镜所在的本集目录没有入口；没有配音时配音页按钮还不显示。

## 目标与非目标

### 目标

- 查看结果标题栏、返回左侧常驻「打开所在文件夹」，任意标签下可点。
- 打开这一集所在文件夹 `output/<主题>/`（含使用说明、角色、场景、分镜与 `voiceover/`），便于整夹发送。
- 成功或失败都在标题栏下方给出可见反馈。

### 非目标

- 新增下载 zip 或改目录结构。
- 改配音标签按钮的行为。

## 已拍板规则

| 规则 | 说明 |
|------|------|
| 打开本集目录 | 目标是 `output/<主题>/`，不是 `voiceover/` 子夹 |
| 配音按钮不变 | 配音标签的「打开所在文件夹」仍只开 `voiceover/` |
| 两条入口一致 | 本机 HTTP 与 Dex Buddy 插件走同一 reveal 目标区分 |
| 反馈在标题栏 | 点后在标题栏下方显示已打开或打不开的原因 |

## Release 0 故事

| 故事 | 验收要点 |
|------|----------|
| 作为制作者，我想在查看结果直接打开这一集的文件夹，以便整夹发给同事 | 标题栏返回左侧有「打开所在文件夹」，人物标签下可见；点击后打开 `output/<主题>/`，标题栏下方显示已打开 |
| 作为制作者，我想配音页原来的打开方式不变 | 配音标签按钮仍只开 `voiceover/` |
| 作为制作者，我想文件夹不存在时知道原因 | 接口返回 404，页面显示原因 |

## 修订记录

| 日期 | 说明 |
|------|------|
| 2026-12-02 | 初稿。标题栏加打开本集文件夹 |

## 1. 工程验收状态

> 由 `/team:prd-accept` 维护；勿手工编造「通过」。最后更新：2026-12-02T08:45:14Z，范围：R0。

### 总览

- 工程状态：`accepted`
- 验收判定：Release 0 已落地，人已验收通过
- 最近验收：2026-12-02T08:45:14Z
- 代码提交：`main@f0bd757`（功能未提交）
- 标题栏返回左侧常驻「打开所在文件夹」，打开 `output/<主题>/`；配音页按钮仍只开 `voiceover/`
- 本机 HTTP 与 Dex Buddy 插件走同一 reveal 目标区分

### Release 交付

| Release | 状态 | 说明 |
|---------|------|------|
| R0 | 通过 | 标题栏打开本集文件夹，整夹可发同事 |

### 功能验收清单（Agent 优先读此表）

| ID | 能力摘要 | Release | 状态 | 证据 |
|----|----------|---------|------|------|
| R0-1 | 标题栏返回左侧有「打开所在文件夹」，人物标签下可见 | R0 | 通过 | `index.html` 标题栏 `@click="revealOutput"`，人已在查看结果页验收 |
| R0-2 | 点击打开 `output/<主题>/` 而非 `voiceover/`，标题栏下方有反馈 | R0 | 通过 | `reveal_output` + `revealMsg` 状态行；`test_reveal_output_opens_episode_folder` 拦截子进程断言路径 |
| R0-3 | 文件夹不存在时报错并显示原因 | R0 | 通过 | `reveal_output` 缺失目录抛 `FileNotFoundError`，单测覆盖 |
| R0-4 | 配音页原按钮仍只开 `voiceover/` | R0 | 通过 | `reveal` 缺省目标仍走 `reveal_voice`，单测断言旧路径 |

### 未完成与遗留

- 外置 S2 Validator 按人要求中途停掉，未出 `VERDICT`；以人验收通过为准。

### 质量检查

| 检查项 | 状态 |
|--------|------|
| .venv/bin/python -m unittest discover -s tests -q | 通过，98 项 |
| 文档与 OpenAPI 同步 | 通过。`docs/workflows/libtv-studio.md` 与 `docs/doc_index.md` 已同步。本仓无 OpenAPI |
