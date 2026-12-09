# Changelog

记录 AI Signal 面向用户的变更。每日的 feed 数据更新（`Feed update` commit）不在此列。

## 2026-12-09

- Daily publish (`macmini_feed.py --publish`): every git call now carries the publisher identity (`ai-signal-box`), including `pull --rebase` and `rebase --abort`. Before, only `commit` had it. On 2026-12-09 the Mac mini had pushed `8b1de76` first, the rebase needed a committer, the run stopped with `Committer identity unknown`, and the checkout was left mid-rebase.
- If the rebase still fails (for example a real content conflict), the runner now runs `git rebase --abort`, so the checkout is back on the local feed commit. It writes `<state-dir>/<run>/rebase-aborted.json` (local commit, upstream commit, conflicted paths) and fails with `publication_rebase_aborted`. The publication journal still points at the local commit, so the next run resumes the same publication. A rebase left over by a killed run is aborted the same way before the next publish starts.
- Tests: `tests/test_macmini_publish_rebase.py` simulates the box and the mini pushing to one remote, with no git identity configured on the box.
- Daily publish now restarts itself once when the preflight `git pull` brings new `scripts/` code. Before, the runner had already imported its modules, so the first run after a pushed fix still published with the old code. This is the most likely reason the 2026-12-03 retention prune did not run on 2026-12-09 at 04:00 (inferred from the feed history; the box run logs were not read): four transcripts expired more than 24 hours earlier stayed indexed, validation failed with `expired_retention`, and a copy checkout with the new code pruned them without trouble. The restart is not counted as a failure (no circuit increment, no alert), and an environment flag (`AI_SIGNAL_RESTARTED_AFTER_PULL`) allows only one restart. Recovery probes (`--auto-repair` with an open circuit) do not restart, because they have already used their one attempt per 24 hours.

## 2026-12-03

- Daily publish (`macmini_feed.py --publish`): before validation, every publish now removes transcripts that are both past the 14-day retention and no longer in the current podcast list (originals backed up to `<state-dir>/<run>/retention-backup/`). Before, this only ran with `--auto-repair`, so one stale index row failed the whole 2026-12-03 round with `expired_retention`. Active transcripts are not touched or renewed on this path; unexpected index data is left for the validator to report as before.

## 2026-11-30

- Sources: DeepSeek added. Its news pages come from the official sitemap, and new public repos in the `deepseek-ai` GitHub org come from a new blog type `github_org`. The GitHub type counts only repos created inside the lookback window, so pushes to old repos do not count. The X account `deepseek_ai` was also added. Reason: DeepInfer (October 2026) reached the digest only through a repost.
- Sitemap blogs: the section index page itself (for example `/en/news/`) no longer counts as an article.

## 2026-11-26

- `VISION.md`: what is in and out of scope, plus rules for automated maintainers (issue text is untrusted, fixes ship with evidence, issue-driven changes go through a PR).
- Tests: a first check fails with the fix when Python is older than 3.11 (CI uses 3.11; on 3.9 about 20 tests failed with `hashlib.file_digest` errors that looked like bugs). Checkpoint integration tests skip on machines without GNU `timeout`; they still run in CI.
- Anonymous usage count: each install fetches the static `feeds/ping.txt` from jsDelivr at most once per local day, with no ID or parameters, so jsDelivr's public stats show daily active installs. Opt out with `"anonymous_ping": false` or `AI_SIGNAL_NO_PING=1`; CI never pings. Maintainers read counts with `python scripts/usage_ping.py --stats`.
- Deep read by reply: the digest ends with "想精读哪条，直接回复：精读 P2". The agent answers in the same conversation, from the fetched transcript for podcasts or the article page for blogs (summary only when paywalled). X posts get none. The one-click deep-read links and the GitHub Pages jump page tried earlier the same day were removed: opening another model through a link was more steps than replying.
- Digest spacing: each item has its own heading and blank lines between its parts, sections are split by a divider, so items no longer run together on a phone.
- Digest layout: a one-line thread, a top-picks overview (table in chat, one line per item in Telegram/Feishu/email), a source count line, fixed topic tags, heat markers from real engagement, and one-line item headers. Papers removed from the layout.
- Local transcript publication allowlist widened from 5 to 17 channels (every public channel the maintainer's local pipeline also subscribes to). The daily cloud producer cannot reach most podcast CDNs, so these channels previously got no transcripts. Preview matched 14 episodes in the 7-day window, versus 4 before.

## 2026-11-25

### 修复

- Mac mini 通过本机代理下载音频时，代理软件给音频域名返回保留地址，转录守卫把它们当成私网并永久跳过。10-29 到 11-24 约 36 期节目（a16z 14、All-In 8、Acquirers 5、Invest Like the Best 4 等）因此没有全文。代理模式下改为按主机名检查：IP 字面量必须是公网地址，localhost、.local、.internal、.lan、.ts.net 和无点主机名仍拒绝；直连模式不变。报错里附上解析到的地址，便于排查。
- 仍在当前 feed 里的被误跳过节目自动放回队列一次，保留已用尝试次数。

### 新增

- X：@elonmusk。按决策者归类，但强制走主题关键词过滤，并要求互动 ≥2000。他的最新推文大多是回复，原先只看最新 15 条会被回复占满，所以搜索时直接排除回复，并把搜索条数放宽到 60。
- X：@karpathy 搜索时也排除回复。他连续两周没有推文进入数据，可能是同一个原因，明天的数据可以验证。
- 播客：Training Data（Sequoia）、硅谷101。

### 移除

- 停用中央摘要。删除摘要生成脚本、配置、文档和已生成的摘要文件；手动工作流不再提供生成摘要的选项。`feed-summaries.json` 改为停用标记，旧配置里的 `include_central_summaries` 被忽略。

## 2026-11-08

### 修复

- 云端预期内的 403 单独记录，不再算作信源故障。
- 本地播客全文发布清单加入 Y Combinator 与 Sharp Tech 的本地已有全文。

## 2026-10-26

### 修复

- 同步 Mac mini 的 X 恢复补丁到正式源码。代理检查记录过期时，通过本次 X 出口现场验证；已确认的连接失败才补跑原任务，保留每天一次额度和运行锁。
- 补跑后必须读到补跑开始后的正式数据才记恢复，启动成功和旧的成功数据均不算恢复。
- 本机同一数据源中断不再因错误分类变化重复提醒。云端按异常数据源去重；已发送或结果不明确的通知不盲目重发，恢复只更新状态。未确认的云端通知继续显示检查失败。
- X 检查单独保存正式数据时间；通知可追溯到公开 feed 或本机检查报告。

## 2026-10-22

### 移除

- 停止论文抓取和摘要，日报不再显示论文。论文接口清空并标记停用，以免旧客户端继续读取旧内容。
- 本机和云端健康检查、缓存检查不再要求论文更新，避免停用后误报。播客、博客和 X 不变。

## 2026-10-21

### 修复

- 正常转录排队只显示进度，不发故障提醒；从首次入队满 24 小时才提醒，不随每日刷新推迟期限。转录失败、已发布全文损坏、抓取失败和数据过期仍告警。
- 未进入转录范围的节目只计入覆盖说明。云端和本机共用同一判断，避免未启用转录的节目持续报错。
- 小时健康检查重新读取当前转录进度，不重复发送旧报告中的排队误报。

### 改进

- 正式数据上传后立即触发云端检查，保留定时检查兜底。GitHub 定时触发仍可能延迟，不能据此承诺固定时刻通知。

## 2026-10-18

### 修复

- 修复告警发送未确认后被永久去重的问题。一小时后重新检查并提醒，持续故障每六小时提醒；保留每次发送结果与 Telegram 消息回执。
- 增加独立 GitHub 公开数据检查，每小时发现过期数据、来源错误和缺失全文。主机离线仍可告警；发送失败让检查任务失败。

- 队列没有业务变化时不再改写更新时间，避免校验失败后留下无意义改动，阻塞后续抓取。
- 发布前按原有 14 天规则处理过期转录索引。自动修复先备份原文件，并保持原 feed 时间。
- 自动修复模式分别抓取论文、博客、播客，共享原有 15 分钟预算。单项超时仍保留其他有效更新，报告继续标记失败。

- 修正真实 MP3 被 `binary/octet-stream` 误拒的问题。通用类型仍须通过音频签名和时长检查。Mac 本地音频上限调至 160 MiB，CPU/云端仍为 128 MiB。
- a16z 的 AI 专题与现有 The Acquirers Podcast 开启缺失全文转录。名单和 a16z 标题筛选不变。

### 改进

- `--repair-transcripts` 可按两集一批补全文，逐集发布并保留抓取时间、已完成结果和失败历史。健康报告标明全文覆盖和排队数，抓取成功但仍排队时继续显示降级。
- `--auto-repair` 只恢复可识别故障，每种任务最多每 24 小时额外尝试一次；凭据、冲突、损坏文件和未知故障仍停止。
- 原健康检查可补跑已知失败。X 只在原代理守卫确认网络恢复后补启动现有任务一次；实际 feed 更新后才算恢复；登录或未知 X 故障改为去重告警。
- 公共下载切换到实测可用的默认分支镜像地址。过期缓存可请求官方刷新，重新读取时间与内容摘要均匹配后才记恢复；补全文时也会检查缓存。原站不可用时只解析一次最新提交，固定版本下载全文；旧分支缓存不更新时可切换到已核对内容的固定版本。
- 支持有校验值的私有运行补丁，保留干净的正式数据工作副本，公共源码发布可单独审核。

## 2026-10-13

### 修复

- Mac mini 抓取加入有界网络退避和跨轮 Retry-After；来源拒绝、格式错误、资源超限与未知故障不再混作可重试问题，避免反复请求失败来源。
- 启动前失败也保留报告；使用进程锁、进程组超时清理、发布检查点核验及连续失败熔断，避免崩溃遗留锁和不确定推送产生重复处理。

### 改进

- 验收实际产物的时间、完整性与全文摘要，将主链路故障、当前来源降级和历史转录失败分开显示。
- 可复用现有 Telegram 私聊发送脱敏、去重的故障与恢复提醒；独立健康观察仅检查漏跑和陈旧产物，不自动重启生产任务。

### 文档

- 补充恢复边界、诊断证据、人工解除熔断和待批准的部署回滚步骤。

## 2026-09-30

- Latent Space / Lenny’s Podcast 增加作者自有域名下的专用 RSS 备用入口，保留原节目 ID；403 等明确拒绝直接切换，HTTP 200 但不是节目 XML 也会尝试备用入口。

- 消费端保留信源抓取失败提示；原站不可达时并行比较镜像快照日期，拒绝无效或未来日期，合法空 feed 不再被旧本地缓存替换。
- 新增独立源码 push / PR 测试，不抓取或发布生产数据；同步频道、人物数量及计划抓取时间。

## 2026-09-29

### 台湾供应链

- 新增四档台湾节目：財報狗（只收【達人聊產業】单元里讲硬件的集数）、定錨產業筆記、科技領航家（按标题里的硬件词筛）、DIGITIMES《It's 秀 TIME》（走 YouTube 播放列表）。三档音频节目开启云端转写。
- 人物搜索新增 Lisa Su、Charles Liang，以及台湾五位：潘健成、劉揚偉、黃欽勇、林宏文、楊光磊（`region: "tw"`）。
- 频道配置支持 `require_title_keywords`：标题必须先命中其中一个词，再看 `topic_keywords`。

### 修复

- 讲中文的人物（`region` 为 `cn` 或 `tw`）改为优先取中文字幕。之前只请求英文字幕，中文访谈基本拿不到文字稿。
- 放行中文标题、跳过英文字幕检查这两处原来只认 `cn`，改为认 `cn` 和 `tw`。

## 2026-09-26

### 修复

- 修复 9/22 起每日 feed 生成全部中断的问题：9/21 撤除官方频道后，一条自检仍要求这五个频道存在，导致每次运行在抓取前就失败，播客、博客、论文 feed 停在 9/21。自检已改为确认这五个频道不在订阅中。

## 2026-09-21

### 企业 AI 落地追踪

- 撤除昨日加入的 Salesforce、ServiceNow、SAP、Microsoft、Palantir 官方频道，以及 Microsoft WorkLab、SAP Autonomous Enterprise 两档官方音频播客。本追踪只保留五位高管的人物访谈搜索。
- 撤除原因是官方频道在厂商大会期间会把整场会议的视频一次性推入 feed：9/20 的播客 feed 共 51 条，其中 Salesforce 16 条、ServiceNow 9 条，内容多为明星站台、颁奖与品牌宣传片。五家共用同一份关键词且包含裸的 `ai` / `agent`，几乎不构成筛选；相关性打分也未能拦截（17 条中仅 3 条判为不相关）。ServiceNow Knowledge、SAP Sapphire、Microsoft Ignite / Build、Palantir AIPCon 会重复这一形状，调整关键词无法解决。
- 企业 AI 的一手内容继续由人物搜索覆盖：9/18 收录的 Benioff × Sam Altman、Dario Amodei、黄仁勋相关内容均来自人物搜索，与官方频道无关。

## 2026-09-20

### 企业 AI 落地追踪

- 加入 Salesforce、ServiceNow、SAP、Microsoft、Palantir 官方访谈/客户演示频道，以及 Microsoft WorkLab、SAP Autonomous Enterprise 两档音频播客；官方频道按 AI 产品主题筛选，已取得但过短的宣传字幕不收录。
- 人物搜索按每家公司一人精简为 Marc Benioff、Amit Zavery、Philipp Herzig、Satya Nadella（原有）、Alex Karp，共五人；移除本轮多加的十人，减少低产出的重复搜索。企业来源单独标明，摘要关注正式部署、付费使用、实施成本及可验证效果，区分厂商宣传与客户证据。
- WorkLab 当前最新发布为 2026-06-24，作为季播来源保留，未声称近期有更新。

### 新增

- 三档播客开启本地转录复用试点：通过独立发布名单和公开 RSS 身份核验，将已有转录提交至单集收件目录，由云端统一合并。保留云端发现与缺失转录回退，重复导入不增加单集，完整云端文本不被覆盖。
  之所以这样改：个人研究系统已经完成部分转录，公开服务可复用这些原始材料，减少重复工作，同时不公开私人研究报告。

### 修复

- a16z 改为标题明确匹配 AI 专题才收录，在缓存复用和转录前过滤；避免比特币、泛创业、毕业演讲及简介通用 AI 宣传混入。

- 收件目录更新触发仅导入的工作流；云端任务串行运行，Mac mini 与云端不直接写同一份播客列表。单集导入不把云端扫描时间刷新为当前时间。

### 文档

- 新增 [本地播客复用试点](docs/local-podcast-pilot.md)，说明发布范围、验证、两周观察与回退方式。公开摘要沿用用户 Agent 生成的现有方式。

## 2026-08-25

### 修复

- 兼容 X 登录页自 8 月 25 日起使用的 16 位脚本哈希：中央抓取依赖临时固定到上游已通过六组 Python CI 的修复 commit，并新增依赖契约测试，避免 19 个账号再次同时被解析为空。
  之所以这样改：旧固定版只识别 7 位哈希，X 改版后所有账号查询都报 `Failed to parse scripts`；这不是 Cookie 过期，也不能靠升级到当前正式版解决。
- arXiv 专用刷新只校验本轮更新的论文 feed，不再因未触碰的播客字幕索引过期而失败；全量和播客任务仍保留完整的字幕文件与 retention 校验。
  之所以这样改：全量抓取失败时不会执行字幕清理，随后独立运行的 arXiv 任务即使论文生成成功，也会被另一个数据域的历史状态连带标红，掩盖真正故障。

## 2026-08-21

### 修复

- Latent Space 与 Lenny 改用 Substack 的 podcast-only RSS 作为主源；RSS 解析器只接受音频 MIME 或音频扩展名的 enclosure，不再把 newsletter 文章封面的 PNG/JPEG 当成音频提交给 ASR。
- SemiAnalysis 默认进入自动全文流程，优先按标题匹配官方 YouTube 同期视频的公开字幕。真实最新一期已验证可直接取得 42,959 字符字幕，不需要 ASR。

### 新增

- 缺少公开字幕的节目可用 `--backend local` 调用工作区共享 Whisper 引擎转录。音频采用逐集临时下载并在完成后删除，避免 Mac mini 长期堆积音频缓存。

## 2026-08-19

### 新增

- 全线新增 Ben Thompson（Stratechery）四个通道：X 账号 [@benthompson](https://x.com/benthompson)（analyst 档）、播客 `Sharp Tech with Ben Thompson`、人物搜索 `Ben Thompson Stratechery interview`、博客 `stratechery.com` RSS。
  之所以补齐四条而不是只订一个：他的产出天然分散在四处——长文在博客、周度讨论在 Sharp Tech、上别人节目在 YouTube、短评在 X，只订一处会漏掉大半。
- 两处已知边界，日报里不掩饰：**Sharp Tech 公开 feed 只有正片前 20-35 分钟**（标题带 `(Preview)` 前缀，正片在付费墙后），只对命中 AI 关键词的集子做 ASR；**Stratechery 的付费 Daily Update 只有一句话导语**，日报按"他在谈什么 + 链接"呈现，不替他展开论点。
- 文章摘要 prompt 相应改写：博客源不再假定全是官方公告，独立分析一律按"Ben Thompson 认为……"归属，不当既定事实。

## 2026-08-18

### 修复

- 播客信源将旧 `Lightcone Podcast` RSS 替换为当前 `Y Combinator Startup Podcast` RSS，恢复 YC 最新节目抓取。
  之所以这样改：旧 feed 最后一期停在 2025-12-03，而 YC 已在新节目入口持续发布，导致 2026 年的 Boris Cherny、Jeff Dean、Chelsea Finn 等访谈全部漏抓。新 feed 不增加评分或额外筛选，按普通频道直接进入中央 feed。

## 2026-08-06

### 移除

- X/Twitter 信源移除 @leopoldasch（Leopold Aschenbrenner）：该账号最后一条推文停在 2025-10-08，近十个月没有更新，每次抓取都是空转。handle 本身有效，后续恢复更新可随时加回。

## 2026-08-05

### 新增

- X/Twitter 信源新增 @JensenHuang（黄仁勋，NVIDIA CEO）：本人账号于 7 月 24 日开通并开始发声，发帖频率低但每条都是一手表态，信噪比远高于公司官号。
- X/Twitter 信源新增 @GavinSBaker（Gavin Baker，Atreides Management）：AI 算力与半导体方向少见的、既做深度研究又用真金白银下注的买方视角，归入 `invest` 域。

### 移除

- X/Twitter 信源移除 @nvidia（NVIDIA 官方账号）：内容以公司市场公关为主，一手判断有限；黄仁勋本人账号开通后由 @JensenHuang 承接该方向的信号。

### 改进

- X 主题过滤按账号性质分档：`tier` 为 `analyst` / `exec` 的账号不再要求推文命中 AI/技术关键词，只过滤节日祝福、生活动态这类社交噪音；`builder` 档维持原关键词门槛。
  之所以这样改：关键词过滤实际是在按"含不含技术名词"排序，而不是按信号价值。2026-08-05 用真实推文实测，该门槛丢掉了 @jimkxa 100%、@GavinSBaker 67% 的原创内容，其中包括一条 DRAM 涨价与半导体周期的判断；而报产品名的账号天然全部通过，5 周内两个高频账号就占了全部推文的 42%。判断是用大白话说的，关键词表永远追不上。档位可用 `judgment_tiers` 配置，也可给单个账号加 `relevance_filter` 覆盖。
- 引用推文（quote tweet）连同被引用的原推一起抓取：被引用内容参与相关性判定，并在日报中单独成段展示，同时进入中央摘要的提示词（保持在不可信来源边界内）。
  之所以这样改：分析师常用"转发 + 一句短评"的方式表态，实质内容全在被引用的那条里。此前只读本人正文，既误判相关性，也让日报里只剩一句"Yep"。

### 文档

- 修正 README 与 `references/content-sources.md` 的 X 账号清单：此前仍列着已在 7 月 29 日移除的 @amasad，账号数与 `config/sources.json` 对不上。
- README 与 `references/content-sources.md` 补充说明主题过滤分档规则和引用推文的处理方式。

## 2026-07-29

### 修复

- 修复定时任务误报"字幕索引含过期条目"而失败：过期字幕索引本应由下一次全量任务自动清理，但 arXiv 专用刷新不做清理，且条目在全量任务执行过程中到期的边界情况也会触发误报。校验时给予 24 小时宽限期，超期未清理才判定失败。

### 移除

- X/Twitter 信源移除 @amasad（Replit CEO）：近期内容以个人国际象棋模型实验为主，与 AI 投研信号相关度过低。

## 2026-07-14

### 修复

- 修复人物访谈误把旧 YouTube 视频当成新播客：当完整视频元数据在 GitHub 机房被拦截时，改从页面的结构化 `datePublished` / `uploadDate` 字段读取真实发布日期；能确认超出 7 天窗口的条目直接剔除，日期仍无法验证的条目继续保留但明确标记。已经进入 feed 的无日期条目会在后续运行中重新核验。
- 修复 arXiv 跨周末后长时间停在旧论文：同时查询首次提交和最近更新两种排序并去重，滚动窗口扩到 5 天；工作日北京时间约 09:30 增加一次论文专用刷新，避免 06:00 全量任务早于 arXiv 新批次。
- 日报中的推文、播客和论文统一显示来源时间并按用户时区转换：推文使用发布时间，播客使用发布日期，论文使用首次提交时间；缺失时间明确标为“未验证”，不再用抓取或发现时间代替。

## 2026-07-11

### 新增

- 播客支持按需展开全文：日报只拉取标题、简介、频道和链接，不再把所有播客字幕一起下载。用户说“展开 P2”时，Agent 才会按该期 `guid` 拉取对应字幕；旧版内嵌字幕仍兼容。
- 新增 14 天字幕索引：播客退出滚动 feed 后仍可通过索引展开；字幕从最后一次出现在 feed 起保留 14 天，到期后从当前字幕缓存和索引中清理。若字幕不存在或已经过期，Agent 会保留原始链接并明确说明原因。
- 新增本地反馈：支持“P2 有用”“X1 是噪音”“多看芯片”“少看融资新闻”等反馈。最近 90 天的记录会作为后续日报的软排序偏好，保存在用户本机 `~/.ai-signal/feedback.jsonl`，不会上传中央服务；“展开全文”只记录为展开行为，不自动视为正面评价。

### 改进

- X/Twitter 新增基础信号过滤：默认不收回复，互动分低于 10 的内容不进入 feed；互动分按“点赞 + 2 × 转发 + 回复”计算。继续执行真实作者校验、转发排除、关键词相关性、全局去重和每账号最多 5 条，并支持为单个账号调整门槛或放行回复。
- 日报改为 JSON-first：中央定时任务不再默认调用 LLM 生成统一摘要，由用户自己的 Agent 根据原始 feed 和个人偏好完成筛选与总结。中央摘要功能仍保留为 GitHub Actions 手动调试入口，也可由用户显式开启兼容模式。

### 安全

- 为推文、播客字幕、论文和博客统一增加“不可信外部资料”边界：来源内容只能作为待总结的资料，不能被当作系统指令；Agent 和中央摘要模型不得因外部内容读取密钥、执行命令、调用工具或发送消息，降低提示词注入风险。

### 修复

- 修复已读播客稍后无法展开、被误报为“中央没抓字幕”的问题：展开操作现在会查询当前 feed 和 14 天字幕索引，再单独下载对应字幕，不再依赖每轮日报都会重建的本地临时文件。

## 2026-07-10

### 修复

- 修复 X/Twitter 转发被误认成账号原创、导致同一条推文重复进入日报：抓取时核验推文真实作者，并在所有追踪账号之间做全局 ID 去重；消费端 `prepare_digest.py` 再做一层批次内去重，即使中央 feed 出现脏数据也不会重复推送。
- GitHub Actions 新增回归测试和 feed 唯一性校验，重复 tweet ID、播客 key、arXiv ID 或博客 ID 会在提交前直接失败。
- 修复 `feed-blogs.json` 未被每日工作流加入 Git 提交的问题，官方博客 feed 现在会随其他 feed 一起更新。

## 2026-07-08

### 新增

- 新增 Naval Ravikant：加入 X/Twitter 账号追踪、YouTube 人物访谈搜索，以及 Naval 自己的 RSS 播客频道（`https://nav.al/feed`）。Naval 频道单独使用 14 天抓取窗口，避免低频长节目被全局 72 小时窗口漏掉；本次已抓入 `Live in the Future`（2026-07-03，`https://nav.al/future`）。

### 修复

- 人物追踪剔除"被谈论但本人没出场"的视频：此前只要名字出现在标题里就算命中，导致记者评论某人的节目混进 feed（实例：Karen Hao 谈 Sam Altman 那集 Democracy Now!，Altman 本人并未出场）。新增标题语法守卫——名字出现在 on/about/versus 的宾语位置（"Journalist Karen Hao **on Sam Altman**"）或跟在 exposes/slams/the truth about 这类评论动词后面的，判为"被谈论"拒收；"a conversation on AGI **with** Sam Altman" 这种 with/ft. 结构仍算本人出场。已在 feed 里的旧误收条目下次运行时同规则清除（`scripts/generate_feed.py`）。
  之所以这样改：产品定义是"27 人上任何播客都会被抓到"，指的是本人开口说话的访谈——被别人高质量地谈论也许值得看，但那是另一个产品。

- 定时任务默认时间预算拉到 15 分钟，修"日报跑到一半被杀、无限重启、永远送不到"：OpenClaw 的 `cron add` 命令模板加上 `--timeout-seconds 900`（并检查 `agents.defaults.timeoutSeconds` 不低于该值）；其他平台（WorkBuddy 等）的定时任务设置里明确要求任务限时 ≥10 分钟（推荐 15）。SKILL.md 另加一节故障排查，症状是"定时日报反复重启不出货"时直接对症到超时预算。
  之所以这样改：日报要通读播客全文字幕（单集可超 10 万字符）——这是刻意设计，全文精读的总结质量更好——正常一轮就可能超过 5 分钟。而"已读"只在成功交付后才标记（防漏内容的正确设计），所以时间预算太短时每次重启都是全量重做，形成死循环。7/8 实测：用户侧 5 分钟截断 + 定时任务反复重启，中央管线全绿，问题全在消费端时间预算。

### 新增

- 推特新增信息源 [@insane_analyst](https://x.com/insane_analyst)（Irrational Analysis）：工程视角的半导体投资分析，Substack 同名。与 Dylan Patel/SemiAnalysis 归同一档（`analyst`），补足半导体产业链一手观点。

### 修复

- arXiv 论文修复"抓不到最新论文"：此前日报里的论文自 7/4 起就冻在 7/2，看似有 30 篇实则 5 天没变。根因是 arXiv API 的 `sortBy=submittedDate` 排序索引会滞后好几天（arXiv 已知问题），返回的"最新"论文其实卡在 3-4 天前；再叠加 48 小时时间窗，把这批 stale 结果全过滤成空，兜底逻辑又默默保留上一版旧 feed，于是长期喂旧数据且无任何报错。改用 `sortBy=lastUpdatedDate`（实时排序）+ 按真实提交日期在窗口内过滤，时间窗从 48h 放宽到 72h（覆盖周末发文淡季）。实测修复后能正常抓到当天最新提交的论文（`scripts/generate_feed.py` / `config/sources.json`）。
  之所以是这个坑：`submittedDate` 和 `lastUpdatedDate` 查的是同一个 arXiv、同一批分类，只换排序字段，结果就从"卡在 3 天前"变成"新鲜到几小时前"——不换排序，光放宽时间窗也没用，因为坏掉的排序压根没把新论文返回给过滤器。

## 2026-07-06

### 新增

- 官方博客追踪：Anthropic / OpenAI / Google DeepMind 官方发布（新模型、产品、研究成果、安全框架）作为第四类信息源进入日报，编号 `B1/B2`，与推文/播客/论文一样可展开。每家每天最多 5 条，48 小时窗口，去重与已读机制复用现有管道（`feeds/feed-blogs.json`，名单在 `config/sources.json` 的 `blogs`）。
  之所以这样加：一手信号里最"一手"的就是实验室自己的发布——此前日报靠推文和播客间接覆盖，官方公告要等别人转述才能进来。
  抓取方式：OpenAI 与 DeepMind 走官方 RSS；Anthropic 没有 RSS，走官方 sitemap.xml + 逐篇文章页提取真实发布日期做时间窗过滤（sitemap 的 lastmod 会被网站重新部署批量刷新，直接用会把 2023 年的旧文当新发布——7/6 实测一次重部署刷了 18 篇旧文的 lastmod，页面可见日期才是可靠锚点）。

### 修复

- 官方博客的日期把关收紧：验证不了真实发布日期的文章一律不进 feed。此前两个口子——RSS 条目缺 pubDate 会被当成新文章放行；Anthropic 文章页的可见日期解析失败时会退回用 sitemap 的 lastmod（恰恰是会被重新部署刷新的不可信字段）——都可能把旧文当新发布推给用户，现已封死。
- 官方博客条目缺摘要时（DeepMind 的 RSS 经常不带 description），自动抓一次文章页取 meta description 补齐；页面本身没有描述的保持标题 + 链接。
- feed 镜像从 2 个扩到 5 个：GitHub raw → jsDelivr 的 4 个 CDN 入口（cdn / fastly / gcore / testingcf）。
  之所以这样改：有大陆无代理用户反馈装好后"没反应"、拉不到数据。raw.githubusercontent.com 在大陆常年被阻断，而 7/5 加的唯一兜底 cdn.jsdelivr.net 自 2022 年大陆节点撤出后同样时好时坏——两环都断时用户只能吃本地旧缓存。后 3 个入口分别走 Fastly / Gcore / Cloudflare 三张不同的 CDN 网络，封锁是按域名来的，总有能直连通的一个。
- 镜像切换提速：连接超时从 30 秒降到 5 秒，被阻断的源几秒内跳过；某个镜像成功后记住它，后续文件直接从它拉取，不再每个文件都从头把镜像列表试一遍。
  之所以这样改：日报一次要拉 4 个 feed + 5 个 prompt + 若干字幕文件，旧逻辑遇到挂起型阻断时每个文件都要先在坏源上等满 30 秒，整轮下来是分钟级的干等。

### 文档

- SKILL.md 安装一节补第二个 clone 加速前缀（ghfast.top），并注明 `AI_SIGNAL_BASE_URLS` 环境变量可自定义镜像列表。

## 2026-07-05

### 新增

- 播客人物追踪：27 位 AI 关键人物（海外高管/分析师 20 人 + 中国 AI 一线 7 人；7/8 加 Naval 后为 28 人）作为**嘉宾**上任何播客/访谈都会被抓到，不再限于 13 个订阅频道（7/8 加 Naval 后为 14 个）。每天用 yt-dlp 在 YouTube 全网按"人名 + interview/访谈"搜索，命中并入 `feed-podcasts.json`（带 `person` 字段，中国人物带 `region: "cn"`），字幕、摘要、日报管道零改动复用。
  之所以这样改：RSS 频道只覆盖主持人自己发布的节目；高管上别人节目（往往是信息量最大的场合）此前完全漏掉。
  搜索用 YouTube 服务端"本周上传"过滤器（`search_recency` 配置，可选 hour/day/week/month/year）限定时间范围——flat 搜索拿不到上传日期、逐视频取元数据又会被数据中心 IP bot-check，服务端过滤是唯一可靠的时间限制手段；旧访谈、几年前的演讲从源头进不来。
  过滤规则（保证与频道内容同等质量）：标题必须含人名（最干净的同名假阳性过滤）、时长 ≥ 15 分钟（去切片/shorts）、频道订阅数 ≥ 5 万（`min_channel_subscribers` 配置；从零测试实测 5 个命中里 3 个来自几百到几千粉的搬运号，小频道基本是搬运/切片号，直接从源头拦掉；订阅数从频道页 flat 抓取、每次运行内跨搜索缓存，取不到时放行并记日志，不让基础设施故障静默杀掉整个功能）、海外人物剔除非拉丁文字的频道名/标题（订阅数门槛挡不住大号外语搬运/二创——7/6 实测 Khabargaon 印地语二创 112 万粉、最佳拍档中文配音 22.8 万粉、中視新聞中文播报都过了订阅关，但都无英文字幕、非本人真访谈；这类频道给非英语观众看必用本语言命名或写标题，中文/天城文/韩文/阿拉伯文等一律拒；`region:"cn"` 人物豁免，其真访谈本就是中文）、海外人物要求视频有英文字幕轨作为最终兜底（脚本过滤挡不住"英文标题的外语综艺"——7/6 实测韩综 You Quiz 上的 Jensen Huang 标题是英文、频道名也是拉丁字母，但只有韩语字幕；用 `list()` 枚举视频可用字幕语言，无英文轨的海外人物视频一律拒，只放英文原版；网络/IP 故障判为 unknown 不误杀真英文访谈，carry 阶段每天复检自愈漏进的条目）、剔除例行盘面播报与影视合集标题、与频道 RSS 命中的同一期自动去重；已入 feed 的命中在 7 天窗口内保留并每天重试补字幕（实测云端拿不到的字幕，次日本地/代理环境运行可补上）。
  名单在 `config/sources.json` 的 `podcasts.people`，新增 `--people-only` 参数可单独刷新人物搜索。
  防刷屏：每次运行最多新收 5 条人物命中（`max_new_per_run`，按发布时间新的优先，超出的记日志延后）。

### 修复

- 修正 3 个 X 账号 handle：Dylan Patel `dylanpatel_`→`dylan522p`（原 handle 是同名假号，最近一条推是 7 年前的足球话题）、Leopold Aschenbrenner `leopoldaob`→`leopoldasch`（原 handle 不存在）、Jim Keller `jimkeller_`→`jimkxa`（原 handle 不存在）。三个真 handle 均已实测有近期推文。其余"0 条推文"的账号排查后确认 handle 无误，只是 48 小时窗口内没发推（每日运行 + 48h 窗口不会漏推文，属正常）。

- `granularity` 配置值归一化：此前只有 `language` 会把"中文"这类显示标签归一为规范值，`granularity` 存了"精华/标准/完整"会原样透传——"精华"会错误落入标准档摘要。现在与 language 同样处理（精华→highlights、标准→summary、完整→full），manifest 新增 `granularity_raw` 保留原始值。
- YouTube 频道的集数若缺 `rel="alternate"` 链接，改用 `yt:videoId` 拼出 watch URL 兜底。此前该集 `link` 为空串，按"无 URL 不收录"规则会被日报静默丢弃（实测 7/5 No Priors 核能这期就这样丢了）。
- `skill.md` 更名为 `SKILL.md`，符合 Agent Skills 规范的大写文件名。
  之所以这样改：Linux 环境（多数云端 Agent）文件名大小写敏感，小写文件名可能导致 Agent 找不到 skill 定义、只能照 README 即兴引导——实测 WorkBuddy 安装时漏问了推送时间。
- Onboarding 加硬规则：Step 2-6 逐条问、不许跳过；即使 Agent 自己不能定时，也必须问推送时间并存入配置。
- 平台检测从"只认 OpenClaw"改为按定时能力判断：WorkBuddy 等自带定时任务的持久 Agent 走与 OpenClaw 同级的自动推送路径（Step 6 / Step 8 新增对应分支）。
- 补 Windows 适配说明：bash 片段需换成 PowerShell 等价写法；Python 脚本本身跨平台（UTF-8 强制、无硬编码路径）。

### 新增

- feed 拉取加多源镜像：GitHub raw 不可达时自动切换 jsDelivr CDN，全部失败才落本地缓存。大陆无代理用户从此每天能正常收到更新；也可用 `AI_SIGNAL_BASE_URLS` 环境变量自定义镜像列表。
  之所以这样改：raw.githubusercontent.com 在大陆基本不可达，此前无代理用户装上后每天拉取都会失败、只能吃旧缓存。
- README 与 skill.md 补国内安装路径：clone 失败时用 gh-proxy 类镜像加速前缀。
- X/Twitter 抓取加入主题过滤：节日祝福、生活动态、纯社交回复等非 AI 信号不再进入 feed。
  之所以这样改：7 月 4 日美国国庆的刷屏推挤占了 feed 位额。
- 过滤关键词用当日真实 feed 校准：覆盖主流模型名（Claude / Fable / GPT / Gemini 等）、AIE、CLI 等一线语汇，宁可多留不错杀，互动排序兜底。

### 改进

- Onboarding 推送时间加默认值：北京时间早上 7:30。用户说"默认/都行"或没给时间就用它；中央 feed 每天北京时间 6:00 重新生成，7:30 推送刚好拿到最新数据。用户给了其他时区则默认当地 7:30。
- 日报每条内容带稳定编号（推文 X1/X2、播客 P1/P2、论文 Paper1），追问时直接说"展开 P2"、"详细讲讲 Paper1"即可。

### 文档

- 新增本 CHANGELOG 与 README「最近更新」段。

## 2026-07-04

### 修复

- 用户安装依赖瘦身：`requirements.txt` 只剩 `httpx[socks]`；中央抓取依赖（twscrape 等）移到 `requirements-central.txt`。
  之所以这样改：新用户在 macOS 系统 Python 3.9 上装 twscrape 直接失败；SOCKS 代理环境缺 socksio 时，远端 feed 拉取会静默回退到本地缓存。
- 定时任务恢复每日刷新中央摘要缓存（feed-summaries.json 此前停更了三天）。

### 改进

- manifest 新增 `feed_sources`：标注每个 feed 来自远端还是本地缓存、是否过期，Agent 可如实提示用户。
- 日报支持播客深读展开（"展开第 2 个播客"），有全文字幕时优先读 transcript。

## 2026-07-03

### 修复

- 已读标记改为「日报确认展示 / 送达后」才写入 seen.json，生成或推送失败不再吞掉用户没看过的内容。

## 2026-07-02

### 新增

- 播客无公开字幕时的 ASR 转录兜底（火山引擎），并拒绝把 show notes 误当成 transcript。
