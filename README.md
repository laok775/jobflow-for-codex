<div align="center">

# 求职流 JobFlow for Codex

用 Codex 在本地筛选岗位、跟进消息、维护台账和生成日报。

`v0.3.0` 新增智联招聘、求职漏斗和本地提示词定制，修复跨日统计与简历授权冲突。

[简体中文](README.md) | [English](README.en.md)

[![Codex Workflow](https://img.shields.io/badge/Codex-Workflow-111827)](skills/jobflow/SKILL.md)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB)](#前置条件)
[![Windows Tested](https://img.shields.io/badge/Windows-tested-0078D4)](#兼容性说明)
[![License MIT](https://img.shields.io/badge/License-MIT-3DA639)](LICENSE)

</div>

---

## 快速开始

用 Codex 在 BOSS 直聘、猎聘和智联招聘筛选岗位、整理消息，跟进每次联系。你也可以只用本地脚本看日报和求职漏斗，无需登录招聘网站。

### 前置条件

安装 Git、Codex 和 Python 3.10 或更高版本。脚本只用 Python 标准库。如果系统使用 `python3` 或 `py`，请替换示例中的 `python`。需要操作招聘网站时，请先在浏览器中登录相应平台。

### 1. 下载并初始化

在一个私有目录中运行以下命令。代码和求职数据分别放在两个并列的目录中。

```bash
git clone https://github.com/laok775/jobflow-for-codex.git
cd jobflow-for-codex
python skills/jobflow/scripts/init_jobflow.py --workspace ../my-job-search
```

以下命令均从仓库根目录执行。打开 `../my-job-search/data/job_search/`，编辑这两份文件。

| 文件 | 填写内容 |
| --- | --- |
| `user_profile.yaml` | 目标岗位、城市、启用的平台、时区和简历路径 |
| `screening_rules.md` | 优先条件、排除项、需要你判断的情况 |

真实台账 `applications.jsonl` 初始为空，示例单独保存在 `applications.example.jsonl`。重复运行初始化命令会跳过已有文件。

### 2. 在 Codex 里试一次

用 Codex 打开包含上述两个目录的父目录，发送这段指令。

> 请阅读 `jobflow-for-codex/skills/jobflow/SKILL.md`。在 `jobflow-for-codex` 目录中运行脚本，使用 `../my-job-search` 作为私有工作区。只在本地校验台账，列出今天需要跟进的岗位，生成日报和累计求职漏斗。不要打开招聘网站、发送消息或投递简历。

首次运行时，新增联系应为 0。准备好后，可以让 Codex 先检查招聘方消息，再按筛选规则列出候选岗位和理由，等你确认后再行动。

## 从 v0.2 升级

如果用 Git 克隆并跟踪 `main`，在仓库根目录运行以下命令。将工作区路径替换成你原来使用的路径。

```bash
git pull --ff-only
python skills/jobflow/scripts/init_jobflow.py --workspace ../my-job-search
python skills/jobflow/scripts/validate_ledger.py --workspace ../my-job-search
```

- 原台账可以直接使用。升级时不要使用 `--force`，它会重置配置和台账。新字段可参考[配置样例](skills/jobflow/templates/user_profile.example.yaml)手工补充。
- 已有定时任务需要[重新生成、审核并替换旧提示词](#定制自动化提示词)。升级代码不会更新已保存的任务。

## v0.3.0 的变化

### 智联招聘与简历授权

智联招聘默认关闭，缺少配置时也按关闭处理。要启用，请在 `user_profile.yaml` 已有的 `platforms` 下添加或修改 `zhaopin`，保留其他平台配置。下例将每个执行时段的目标从默认的 0 改成 2。

```yaml
platforms:
  zhaopin:
    enabled: true
    per_slot_target: 2
```

- **主动投递**需要单独确认目标岗位、接收方和使用的简历，包括在线简历。智联页面明确显示投递成功后，才记为 `resume_sent` 和 `status_stage: initial_application`。
- **聊天中发送简历**由 `safety.send_resume_when_clearly_requested` 控制。默认值为 `false`，关闭或缺失时交给你确认。开启后仍须招聘方明确索要简历、文件匹配，且满足当前授权与平台要求。此设置不授权主动投递。
- **需要你处理的情况**包括登录、验证码、风控、交换联系方式、薪资和面试时间等。无法确认结果时先复核，避免重复提交。

### 日报、目标和求职漏斗

```bash
python skills/jobflow/scripts/summarize_day.py --workspace ../my-job-search
python skills/jobflow/scripts/check_targets.py --workspace ../my-job-search --boss 5 --liepin 5 --zhaopin 0
python skills/jobflow/scripts/funnel.py --workspace ../my-job-search
python skills/jobflow/scripts/funnel.py --ledger ../my-job-search/data/job_search/applications.jsonl --json
```

日报和目标检查默认使用今天，追加 `--date 2026-12-01` 可指定日期。目标检查使用命令行传入的**每日目标**，智联默认为 0。要检查当天是否投递 2 个智联岗位，可改为 `--zhaopin 2`。这个参数只用于统计。

昨天联系的岗位，今天补发简历仍算昨天新增。相同岗位 ID 或同一平台相同岗位链接的记录只计一次。仅有待处理状态的记录不计为已联系。历史日报的状态更新数也不会再出现负数。

漏斗按整份台账中已确认联系或投递的唯一岗位计算。例如联系 20 个岗位，收到 6 个回复、完成 3 次面试、获得 1 个 Offer，对应的转化率为 **30%、15%、5%**。预约面试算已回复，Offer 推断为已完成面试。仅发送简历不算对方回复。

通过 `upsert_ledger.py` 更新时，`jobflow_milestones` 保留已达到的阶段，`resume_sent_at` 记录发送时间。旧台账如果只保留当前状态，历史阶段可能少计，已被覆盖的首次联系日期也无法自动还原。

### 定制自动化提示词

生成器优先使用私有工作区的 `data/job_search/automation_prompt.md`，找不到时使用内置模板。可以编辑工作区模板，再将提示词输出到单独的文件。

```bash
python skills/jobflow/scripts/build_automation_prompt.py --workspace ../my-job-search --output ../my-job-search/data/job_search/automation_prompt.generated.md
```

生成器会在开头加入授权规则。若识别出 v0.2 默认的自动发简历指令，生成器会提示你，并且只在输出中替换该句。请检查工作区、时间、平台、目标和简历授权，清理自定义模板中冲突的指令，再将审核后的内容用于 Codex 定时任务。运行此脚本只会生成提示词。

## 台账维护

[台账字段与迁移说明](skills/jobflow/templates/schema-v0.2.md)包含平台和状态别名。校验时可添加 `--strict`，让重复 ID、重复链接、未知值和缺少推荐字段等警告也导致检查失败。

```bash
python skills/jobflow/scripts/validate_ledger.py --workspace ../my-job-search --strict
python skills/jobflow/scripts/migrate_ledger.py --ledger ../my-job-search/data/job_search/applications.jsonl --output ../my-job-search/data/job_search/applications.migrated.jsonl
```

迁移命令写入单独的文件。先核对结果并备份原件，再决定是否替换台账。

如需新增或更新单条记录，在工作区准备只含一个 JSON 对象的 `record.json`。新建记录时填写 `platform`、`status`，并提供 `job_id`、`job_url` 或 `company` 和 `job_title` 的组合。更新已有岗位时带上原 `job_id`。旧台账无需重建。

```bash
python skills/jobflow/scripts/upsert_ledger.py --ledger ../my-job-search/data/job_search/applications.jsonl --record-file ../my-job-search/record.json
```

全部状态值见 [SKILL.md](skills/jobflow/SKILL.md)。[平台操作说明](skills/jobflow/references/)包含消息分类和岗位筛选规则。

## 隐私边界

- 真实岗位、公司、招聘方消息、联系方式、简历、简历路径和台账只保存在私有工作区。账号信息、Cookie、会话数据和包含私有路径的生成文件都不要提交。
- 台账迁移和更新命令只读写指定的本地文件。通过招聘平台提交申请或发送附件会向对方传递资料。
- 公开仓库仅存放通用代码、文档、模板、虚构示例和[本地测试](tests/)。贡献前请按[发布清单](RELEASE_CHECKLIST.md)检查隐私信息。

## 兼容性说明

本地 Codex 工作流在 Windows 上做过自测。其他操作系统和浏览器控制方式需要另行验证。招聘网站页面或规则发生变化时，平台操作说明可能需要调整。

## 致谢

- 感谢 OpenAI Codex 提供本地智能体工作流能力。
- 感谢 [Linux.do](https://linux.do/) 社区提供交流、反馈与支持。
- 感谢 sommus-genius 通过 [PR #1](https://github.com/laok775/jobflow-for-codex/pull/1) 贡献智联招聘支持。
- 感谢 BOSS 直聘、猎聘、智联招聘等招聘平台提供职位搜索和招聘沟通服务。
- README 展示结构参考了 [CoCo Downloader](https://github.com/markcxx/coco-downloader) 等开源项目的写法。

## 免责声明

1. 本项目仅用于个人求职效率管理、学习和技术研究，请勿用于绕过平台限制或批量投递。
2. 使用者应自行遵守所在地法律法规、招聘平台服务条款和账号安全规则。
3. 本项目不会绕过验证码、登录、风控、安全确认或平台限制。
4. 本项目不保证岗位匹配准确性、消息判断准确性、投递结果或面试机会。
5. 使用者应自行审核自动化 prompt、筛选规则、消息处理结果和发送的简历内容。
6. 本项目与 BOSS 直聘、猎聘、智联招聘、OpenAI 等第三方平台或公司没有官方从属、授权或背书关系。
7. 如发现项目内容影响了你的权益，请通过 GitHub Issues 联系处理。

## 许可证

本项目使用 MIT License，详见 [LICENSE](LICENSE)。
