# Nightshift Daily Radar

[![Validate radar digests](https://github.com/uppercrusteve/nightshift-daily-radar/actions/workflows/validate.yml/badge.svg?branch=main)](https://github.com/uppercrusteve/nightshift-daily-radar/actions/workflows/validate.yml)

> 每日一份公开雷达：从 GitHub 公开元数据里筛出当天值得扫一眼的 AI Agent、Skill 与开发工具仓库，给出采集计数、分层与 Top picks。
>
> **非官方 GitHub 项目；评分只是启发式信号，不是推荐、质量认证或背书。**

## 最新一期：2026-12-02

采集 **179** 条，分层 **A 11 · B 87 · C 81**；A 档最高分 **64.0**，由 [elementalsouls/Claude-BugHunter](https://github.com/elementalsouls/Claude-BugHunter) 拿下。

- 阅读完整一期：[digests/2026-12-02.md](digests/2026-12-02.md)
- 结构化数据：[data/2026-12-02.json](data/2026-12-02.json)
- 今日夜班独立交付：[citecheck](https://github.com/uppercrusteve/citecheck) · [cutbench](https://github.com/uppercrusteve/cutbench)

### Top picks

A 档最多 20 条，按分数从高到低；A 档不足 10 条时用 B 档头部补足至 10 条，并在「档」列明确标注。

| # | 仓库 | ★ | License | 分数 | 档 | 描述摘要 |
| ---: | --- | ---: | --- | ---: | --- | --- |
| 1 | [elementalsouls/Claude-BugHunter](https://github.com/elementalsouls/Claude-BugHunter) | 31,311 | mit | 64.0 | A | A Claude Code skill bundle for bug hunting and external red-team work - 85 skills, 16 sla… |
| 2 | [K-Dense-AI/scientific-agent-skills](https://github.com/K-Dense-AI/scientific-agent-skills) | 59,178 | mit | 62.6 | A | Turn any AI agent into an AI Scientist. The #1 Agent Skills library for science, used by… |
| 3 | [tt-a1i/archify](https://github.com/tt-a1i/archify) | 102,086 | apache-2.0 | 61.0 | A | Turn any idea, plan, or codebase into an interactive diagram or one-page answer: 10 diagr… |
| 4 | [itsthecsguy/ratchet](https://github.com/itsthecsguy/ratchet) | 312 | mit | 61.0 | A | Typecheck your skills. Turn CLAUDE.md, AGENTS.md, and SKILL.md guardrails into determinis… |
| 5 | [google-labs-code/stitch-skills](https://github.com/google-labs-code/stitch-skills) | 15,181 | apache-2.0 | 59.1 | A | A library of Agent Skills designed to work with the Stitch MCP server. Each skill follows… |
| 6 | [wshobson/agents](https://github.com/wshobson/agents) | 43,110 | mit | 58.8 | A | Plugins, agents, skills, and commands for Claude Code, Codex CLI, Cursor, OpenCode, Antig… |
| 7 | [mocasus/unprompted](https://github.com/mocasus/unprompted) | 487 | mit | 58.1 | A | Universal anti-slop web design skill, rules, reference tokens, and automated UI linter fo… |
| 8 | [alirezarezvani/claude-skills](https://github.com/alirezarezvani/claude-skills) | 30,759 | mit | 57.9 | A | 410 Claude Code skills &amp; agent skills &amp; plugins (120+ Agents, custom commands, 410+ skill… |
| 9 | [garrytan/gstack](https://github.com/garrytan/gstack) | 143,174 | mit | 56.0 | A | Ship agent-written code you can trust: review, QA, a destructive-command guard and PRs th… |
| 10 | [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills) | 63,758 | mit | 55.8 | A | Marketing skills for Claude Code and AI agents. CRO, copywriting, SEO, analytics, and gro… |
| 11 | [davila7/claude-code-templates](https://github.com/davila7/claude-code-templates) | 34,628 | mit | 55.2 | A | Open-source registry and CLI for Claude Code components: agents, commands, skills, hooks,… |

## 历史每日目录

| 日期 | 采集 | A | B | C | 最高分 | 榜首 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| [2026-12-02](digests/2026-12-02.md) | 179 | 11 | 87 | 81 | 64.0 | [elementalsouls/Claude-BugHunter](https://github.com/elementalsouls/Claude-BugHunter) |
| [2026-12-01](digests/2026-12-01.md) | 217 | 10 | 105 | 102 | 65.6 | [K-Dense-AI/scientific-agent-skills](https://github.com/K-Dense-AI/scientific-agent-skills) |
| [2026-11-29](digests/2026-11-29.md) | 217 | 11 | 98 | 108 | 68.8 | [google-labs-code/stitch-skills](https://github.com/google-labs-code/stitch-skills) |
| [2026-11-28](digests/2026-11-28.md) | 138 | 2 | 56 | 80 | 63.3 | [elementalsouls/Claude-BugHunter](https://github.com/elementalsouls/Claude-BugHunter) |
| [2026-11-27](digests/2026-11-27.md) | 138 | 3 | 59 | 76 | 63.3 | [elementalsouls/Claude-BugHunter](https://github.com/elementalsouls/Claude-BugHunter) |
| [2026-11-26](digests/2026-11-26.md) | 216 | 10 | 94 | 112 | 65.6 | [K-Dense-AI/scientific-agent-skills](https://github.com/K-Dense-AI/scientific-agent-skills) |
| [2026-11-25](digests/2026-11-25.md) | 216 | 41 | 104 | 71 | 75.6 | [K-Dense-AI/scientific-agent-skills](https://github.com/K-Dense-AI/scientific-agent-skills) |

## 数据来源与更新节奏

- 数据来源：夜班流水线每日采集的 GitHub 公开元数据快照（公开趋势与仓库元数据信号），经确定性启发式评分脚本分层后生成摘要；不包含本机路径、令牌、运行日志或任何非公开信息。
- 更新节奏：每日 **01:15**（Asia/Shanghai）夜班采集与评分完成后生成当期；**02:45** 由独立同步任务兜底重试并补交当日更新。
- 每期一个摘要与一个结构化数据文件；新日期只追加，不删除历史日期文件，不重写历史。未产出评分快照的日期不会补造数据，历史目录只列实际存在的期数。

## 评分口径

- 分数 = 星标对数项（上限 30）+ 最近推送时间（≤3 天 +12，≤14 天 +8，≤60 天 +4）+ 新仓加分（≤14 天 +8，≤60 天 +4）+ 名称/描述关键词命中（每项 +4，上限 20）+ 多源上榜（每个额外来源 +3，上限 9）+ 许可证（宽松 +6，GPL −1，未声明 −4），并按返榜、归档、Fork 占比异常、超大仓库、导航清单等信号扣分。
- 分档：A ≥ 55；B ≥ 35；C 为其余。每期发布 Top A（最多 20 条，按分数从高到低）；A 档不足 10 条时用 B 档头部补足至 10 条，并明确标注档位。
- Tags 来自仓库语言、公开 topics（若有）与命中的启发式信号，仅便于浏览，不是官方标签。
- 局限：星标数、描述、许可证均来自采集时的公开元数据，可能过期、缺失或误标；启发式分数不理解代码质量、安全性、维护活跃度与适用性，也不构成推荐、背书或投资建议。使用前请自行核查原仓库。
- 每期的结构化数据（`data/<date>.json`）只包含 Top picks 与计数，不包含 C 档全量。

## 边界与声明

- 本项目**不是 GitHub 官方项目**，与 GitHub, Inc. 无关联。
- 第三方仓库的名称、描述、星标数、许可证等元数据归各自原作者所有，本仓库仅索引公开信息；描述经过清理、摘要与截断，可能与原文有出入，以原仓库为准。
- 本仓库的原创代码、摘要文本与编排以 **MIT License** 发布（见 [LICENSE](LICENSE)）；第三方仓库内容不在本许可范围内。
- 每次 push / PR 由 GitHub Actions 运行 [validate workflow](.github/workflows/validate.yml)，只校验本仓库文本结构、链接格式与敏感形态，不做网络爬取、打分或内容真实性核验。
