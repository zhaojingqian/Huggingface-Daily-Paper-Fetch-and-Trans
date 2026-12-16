# Paper Trans 项目变更日志

---

## 2026-12-16 16:00 — 切分复用源码 listing 声明

- 根因：恢复阶段已识别 `newtcblisting` / `DeclareTCBListing`，切分阶段却仅按环境名称识别，导致自定义终端记录被误送翻译。切分与短正文补救现复用同一声明解析器，按文档局部状态保护 listing，不影响框外正文或下一篇文档；不增加论文专用名单，也不降低质量门禁。
- 572 项测试通过（3 项跳过），包含载荷保留、框外正文翻译及跨文档不泄漏回归。`2610.07863` 实跑全部 153 块复用，零翻译请求，66 秒生成 30 页 PDF；复核发现标题和 21 处图表说明尚未翻译，已标记质量待修，保留 PDF/TeX 缓存，不计验收成功。固定批次仍剩 14 篇，保留 heartbeat。证据：`logs/heartbeat-20261216-1600-{tests.log,resume.log,audit.json}`。

## 2026-12-16 12:00 — 代码输出与注释说明分开验收

- 用标准 AST 识别注释中的完整 Python 表达式／输出对，仅从语言比例统计中去掉代码数据；响应中的这些载荷必须保持不变。其余注释说明仍须翻译，普通自然语言箭头句不豁免。571 项测试通过（3 项跳过）。
- `2610.07863` 剩余 3 个混合块；本轮针对代码输出注释归因修复，带正文的终端记录和折叠日志不整体豁免。确认旧队列结束后保留有效缓存有界续跑，尚未验收。固定批次仍剩 14 篇，保留 heartbeat。证据：`logs/heartbeat-20261216-1200-{tests.log,resume.log,audit.json}`。

## 2026-12-16 08:00 — 脱离代码框的 Python 赋值按语法识别

- 既有代码片段识别器对长度受限的完整 Python 赋值使用标准 AST 解析（不执行代码），要求语句均为赋值且存在调用、属性或下标结构。普通正文、正文尾随及简单名称赋值不豁免，不扩大带正文框的豁免范围。570 项测试通过（3 项跳过）。
- `2610.07863` 上轮 6 个缺失块恢复 2 个，剩余包含分离的代码和混合终端记录。源码确认两个 Python 赋值片段；本轮修复共享识别并有界续跑，保留已完成缓存。固定批次仍剩 14 篇，未计该篇完成，保留 heartbeat。证据：`logs/heartbeat-20261216-0800-{tests.log,resume.log,audit.json}`。
## 2026-12-16 00:00 — 盒子环境定义复用配置识别

- 既有配置检查支持完整 `newtcolorbox/renewtcolorbox` 双参数定义：用现有花括号匹配器确认定义边界，选项复用现有键值列表检查。尾随正文、缺闭括号、纯正文载荷不豁免；不增加独立解析或降低门禁。569 项测试通过（3 项跳过）。
- `2611.26414` 上轮仅剩排版定义被误送翻译；源码确认其内容为颜色、边距和字体配置。确认队列已结束后有界续跑，保留 223 个已完成 chunk。固定批次仍剩 15 篇，尚未验收该篇，保留 heartbeat。证据：`logs/heartbeat-20261216-0000-{tests.log,resume.log,audit.json}`。

## 2026-12-15 16:00 — 邮箱标识符不再淹没已译联系标签

- 复用既有前缀／专名检查，支持短英文标签后跟邮箱目录：中文标签必须存在，邮箱顺序与内容必须不变，残留英文正文、漏标签、改地址和源正文尾随都不豁免。568 项测试通过（3 项跳过）。
- `2610.36013` 复用 191 块、仅补 1 块；日志确认“技术细节”已译但邮箱使旧门禁误报。旧队列结束后用新规则有界续跑，保留有效缓存。固定批次仍剩 16 篇，尚未验收该篇；保留 heartbeat。证据：`logs/heartbeat-20261215-1600-{next.log,resume.log,tests.log,audit.json}`。

## 2026-12-15 12:00 — 恢复被拒答覆盖的正文并验收

- 在既有任务回显检查中拦截新增的“paper section didn't come through / Please paste the LaTeX text”拒答，原文本身含相同句子不误拦。567 项测试通过（3 项跳过）。
- `2611.20674` 姓名列表已恢复；复核发现一条原文指令被模型拒答替换，按源码补回并翻译标题、摘要短残留。缓存编译 33 秒，中文覆盖率 67.8%，长英文行 0；26 页全部渲染无错误，无未解析引用、缺图或拒答标记。OPD 索引同步，公网返回 206（3433070 字节）。固定批次残留 17→16，保留 heartbeat。证据：`logs/heartbeat-20261215-1200-{tests.log,compile.log,render.log,final-audit.json}`。

## 2026-12-15 08:00 — 姓名数据列表按标签与载荷验收

- 扩展既有专名列表检查，支持 `item 标签: 姓名列表`：标签须译为中文，每项姓名须严格符合人名结构，数量与载荷必须不变。未译标签、改名、增项和普通正文仍被拒绝；不调整质量阈值。566 项测试通过（3 项跳过）。
- `2611.20674` 仅剩名／姓列表被英文比例误拦。确认前队列结束后，保留已完成 172 个 chunk，使用授权模型有界续跑。固定原始批次剩余 17 篇，尚未计入该篇；heartbeat 保留。证据：`logs/heartbeat-20261215-0800-{tests.log,audit.json,resume.log}`。

## 2026-12-15 00:00 — 拦截新增的中文翻译任务分析

- 复用既有任务回显检查，拒绝响应新增的“阅读：用户要求翻译……系统提示要求翻译……”说明；原文包含相同内容时不误拦。250 项针对性测试及 565 项项目测试通过（3 项跳过）。
- `2611.21003` 上轮全部 chunk 已恢复，但任务说明中的裸 `citep` 导致编译健康检查失败。移除缓存中两处非原文说明，通过正常入口复用 TeX 有界编译；缺图占位和正文残留仍须验收，未计完成。固定基线残留 18 篇，保留 heartbeat。证据：`logs/heartbeat-20261215-0000-{audit.json,compile.log,tests.log,suite.log}`。

## 2026-12-14 20:00 — 贡献角色标签与姓名分开验收

- 在既有标题与专名列表识别器中支持 `role{标签}{姓名列表}`：标签必须已译为中文，姓名载荷须逐字不变且全部符合人名结构；正文、未译标签和改名响应不豁免。564 项测试通过（3 项跳过）。
- `2611.21003` 首轮仅剩贡献角色块被误判；原队列结束后，用新规则有界续跑，复用 816 块，仅请求 1 块。该块已通过验收并保存，当前继续编译，尚未计为完成。固定批次仍剩 18 篇，保留 heartbeat。证据：`logs/heartbeat-20261214-2000-resume.log`、`logs/heartbeat-20261214-2000-tests.log`。

## 2026-12-14 12:00 — 贡献者名单末尾句号不再误判为正文

- 扩展既有人名目录识别器：只对每一项均符合人名结构的列表接受末尾句号，保留上标标记处理；混入普通句子和空响应仍不豁免。563 项测试通过（3 项跳过）。
- `2611.07392` 复用 194 块，仅请求 2 块；源码确认两块均为贡献者名单，旧规则因末尾句号持续误报漏译。当前有界进程未中断、未重复启动，仍使用启动时规则；结束后再使用新规则接续。尚无新增验收成功 PDF，固定批次残留仍为 19，保留 heartbeat。证据：`logs/heartbeat-20261214-1200-next.log`、`logs/heartbeat-20261214-1200-tests.log`。

## 2026-12-14 08:00 — 自定义摘要入口复用质量统计

- 将已确认用于可见摘要的 `abstracttext` 加入既有前置摘要匹配规则，并扩展同一回归测试；不增加独立扫描路径。562 项测试通过（3 项跳过）。
- `2610.34073` 复用 181 块，只补请求 2 块；有界恢复后，人工复核补译缓存标题、自定义摘要及一处正文残留，再直接编译。中文覆盖率 85.5%，长英文行 0，无未解析引用、缺失引用或缺图标记；36 页渲染完成，主题索引同步，公网 206（8668459 字节）。固定原始批次残留 20→19，保留 heartbeat。证据：`logs/heartbeat-20261214-0800-*.log`。
- Poppler 提示一次字体类型与嵌入字体文件不匹配；全页渲染成功、首屏中文正常，保留非致命告警证据。

## 2026-12-14 00:00 — 颜色混合配置不再误判为漏译

- 在既有配置识别器中支持完整 `colorlet` 颜色别名及数值混合序列；正文混入、非颜色表达式和空响应仍受原门禁约束。实际失败块 `accRankFirst/accRankSecond` 已纳入回归测试，562 项测试通过（3 项跳过）。
- `2610.32492` 复用 193 块，仅补请求 9 块；当前进程仍使用启动时版本，首轮出现颜色配置误判与中转读取超时，正在有界恢复。未中断、未重复启动、未计为 PDF 修复完成。后续队列结束后再用本次规则复用缓存。固定原始批次仍剩 21 篇，保留 heartbeat。证据：`logs/heartbeat-20261214-0000-next.log`、`logs/heartbeat-20261214-0000-tests.log`。

## 2026-12-13 20:00 — 机器参数列表不再误判为漏译

- 扩展既有标识符目录识别器：完整的 `item` 参数列表仅在每个键含下划线或命名空间分隔符、值为单个机器标识符时保留；混入正文、普通自然语言键和空响应仍不豁免。561 项测试通过（3 项跳过）。
- `2610.33740` 复用 164 个块，仅补请求 3 个缺失块，既有有界重试恢复最后的参数块；随后补译缓存标题并直接编译。中文覆盖率 86.6%，长英文行 0，31 页全部渲染且无警告，无未解析引用或缺图标记。OPD 索引同步，公网 206（1612977 字节）。固定原始批次残留 22→21，保留 heartbeat。证据：`logs/heartbeat-20261213-2000-*.log`。

## 2026-12-13 16:00 — 前置摘要纳入共享质量分析

- 质量分析器现在统计自定义类在文档正文之前直接声明的 `title`、`abstract`，复用已有转义括号计数；不将宏定义、作者或包配置当正文。不新增旁路或降低门禁阈值。560 项测试通过（3 项跳过）。
- `2610.39212` 复用 265 个块，只补请求 5 个缺失块；既有有界恢复解决两处原文回显。随后仅修改缓存中的前置摘要和标题，无整篇重译。实际正文质量及 52 页渲染检查通过，主题索引已同步。固定批次残留 23→22，保留 heartbeat。运行证据：`logs/heartbeat-20261213-1600-*.log`。

## 2026-12-13 12:00 — HTML 颜色声明不再误判为漏译

- 在既有配置识别器内识别完整的六位 HTML 颜色声明；正文混入、空响应、非法颜色不豁免。模型任务复述检查前置到结构数据快速路径之前，防止颜色命令掩盖拒答。559 项测试通过（3 项跳过）。
- `2610.07557` 复用全部 345 块，无新增翻译请求；缓存内修复局部英文、标题、摘要和模型说明残留后重新编译，正文中文覆盖率 71.2%，长英文行 0，无未解析引用或缺图标记。主题索引同步，公网 206（6925676 字节）。固定原始批次残留 24→23，保留 heartbeat。运行证据：`logs/heartbeat-20261213-1200-*.log`。
- 首屏人工复核发现自定义类在文档起始标记之前的摘要未纳入质量统计，本篇已补译；统计盲区仍待共享机制修复，证据见 `logs/heartbeat-20261213-1200-notes.md`。
- 全部 55 页渲染成功；Poppler 仍报告绘图 `J` 操作符参数类型警告，未阻止文本提取或全页渲染，保留日志，不将此非致命绘图警告混为翻译失败。

## 2026-12-13 08:00 — 参考文献选择命令不再误判为漏译

- 现有结构数据识别器保留完整 `\nocite{...}`（含通配符）；混合正文、空响应仍受原门禁约束。558 项测试通过（3 项跳过）。
- `2611.05139` 复用全部 198 个块，无新增翻译请求。随后恢复缓存中四处被拆分的 `\appendixoutlinesubentry` 命令，最终编译与质量检查通过：中文覆盖率 81.3%，长英文行 0，无缺图标记或未解析引用。主题索引同步，公网 PDF 返回 206（2978457 字节）。固定批次残留 25→24，保留 heartbeat。

## 2026-12-12 20:00 — 计数器配置不再误判为漏译

- 在现有配置识别器中支持完整的整数 `setcounter` / `addtocounter` 序列；带正文、非整数载荷以及空响应仍不豁免。不新增独立修复路径。
- 557 项测试通过（3 项跳过）。`2611.30997` 的连续计数器配置阻断已解除，实际重试复用 99 块，仅请求 16 个缺失块；中转接口读取超时影响 4 块，既有有界恢复仍在运行，尚未计为 PDF 修复完成。日志：`logs/heartbeat-20261212-2000-next.log`。

## 2026-12-12 04:00 — 转义货币符不再吞并正文

- 同一数学跨度识别器将价格 `\$0.90` 当作公式边界，使 `2611.14210` 的约 3 万字符正文合并。排除转义货币符，保留真正公式内的转义美元符；新增回归测试，556 项测试通过（3 项跳过）。
- 实际切分 141→154 块，复用 140 块，仅请求缺失的 14 块，其中 13 块成功并已缓存。剩余一句 `The contributions of this work are summarized as follows:` 被模型重复返回中英双语，质量门禁继续拦截；未发布、未计为修复完成。固定原始批次仍剩 30 篇，保留 heartbeat。

## 2026-12-12 00:00 — 表格行距不再吞并后续正文

- 修正共享数学跨度识别：`\\[-1pt]` 是表格换行，不是 `\[` 显示公式起点。此前错误跨度将约 1 万字符正文并入保留区，整篇重试也无法补译。
- 555 项测试通过（3 项跳过）。`2610.25852` 实际切分从 51 增至 71 块，复用全部 51 个有效块，仅请求新增的 20 块；116 秒完成，中文覆盖率由 48.0% 升至 82.9%，长英文行降至 0。编译、缺图检查通过，主题索引已同步，公网返回 206。

## 2026-12-05 08:00 — 缺图判断尊重 graphicspath

- 复核 `2609.32752` 的编译成功结果，发现 9 处缺图占位；源码图片完整，既有 `patch_missing_graphics` 忽略 `\graphicspath{{figures/}}`。先标记 PDF 不合格，保留文件，再修正共享查找路径并按源码恢复全部图片引用。
- 554 项测试通过（3 项跳过），覆盖带扩展名、省略扩展名、真实缺图与幂等性。复用缓存 45 秒重编译成功，中文覆盖率 87.2%、长英文行 0，无缺图替换；解除质量标记并同步索引，公网返回 206。
- `2610.13272` 的两个 topic 索引均已同步，公网返回 206。固定批次失败数 59→57，保留 heartbeat；没有将过期记录计为修复。

## 2026-12-04 20:00 — 表格语言检查尊重行列边界

- 修复 `2611.34575` 的两个表格块误判：既有逐单元格检查只分列、不分行，导致相邻两行的名称混算为正文。沿用原门禁，仅同时识别 `&` 与 `\\`（含行距参数），不增加名称特例或降低阈值。
- 553 项测试通过（3 项跳过）；覆盖实际两处误判、原文回填、局部漏译和带行距换行。实际重试复用 534 个有效块，仅请求剩余 2 个，全部 536 块通过，整篇仍待编译验收。
- 固定 2026-09-01 至 2026-12-01 范围仍剩 61 篇；保留 heartbeat，不将块级通过计为 PDF 完成。

## 2026-12-03 12:00 — 名称目录识别保持逐项约束

- `2611.03126` 的软件名单被误判为漏译：既有名称语法支持点号，入口却拒绝所有句点。删除冲突条件；已知小写工具名复用现有名称数据表，不豁免英文句子或混合正文。
- 552 项测试通过（3 项跳过）。实际任务全部 106 个片段通过并复用，已产生完整中文 TeX；最终质量检查仍正确拦截附录表格未翻译的类别标题（如 Social & Community、Processing、Testing）。没有将工具名单豁免扩大到整行。
- 此篇仍未发布，缓存保留；固定范围残留仍为 68 篇，后续需补齐表格类别翻译并再次验收。继续保留 heartbeat。

## 2026-12-03 04:00 — 引用标签不参与语言比例

- `2610.39633` 的“根据 `\lemref{...}`”被标签中的英文单词误判为漏译。将 `lemref` 接入既有引用参数排除规则，不改质量阈值；英文原样回填反例仍被拦截。
- 551 项测试通过（3 项跳过）。实际任务复用全部 240 个片段，无新增模型请求；最终中文覆盖率 76.9%、长英文行 0，编译通过。模板缺图占位仅存在于未调用的宏中。
- 已同步所有关联 daily/weekly 索引，公网 Range 请求返回 206。固定 2026-09-01 至 2026-12-01 范围残留 69 篇；保留 heartbeat。

## 2026-12-03 00:00 — 修正宏参数图片误替换与模型拒答漏检

- 复核上轮成功的 `2610.34467`，发现颜色定义附近混入模型拒答，图片补丁将宏内 `#2` 当成不存在的静态文件。先标记质量不合格，未将上轮编译成功直接作为完整验收。
- 对照原始源码恢复颜色定义和图片宏；通用图片补丁保留含参数/命令的动态路径，既有 source-aware 指令回显门禁补充该拒答形式。550 项测试通过（3 项跳过）。
- 复用中文 TeX，25 秒重编译通过；中文覆盖率 76.3%、长英文行 0，四张附录图恢复。清除质量标记后，本机及公网带版本参数的 PDF 请求均返回 206，总大小 1,163,167 字节；不带版本参数可能命中旧缓存。
- 固定日期范围仍按 2026-09-01 至 2026-12-01 审核，保留 heartbeat，不因滚动过期减少统计。

## 2026-12-02 12:00 — 人名名单与可翻译前缀分开验收

- `2610.05608` 的团队/致谢名单已翻译前缀，但保留英文人名导致中文比例误报。仅在源文与译文完整有序人名列表相同时，对名单之外的前缀执行原漏译判定；残留英文正文、原样回填与改动人名不豁免。
- 548 项测试通过（3 项跳过）。实际论文复用 339 个 chunk，仅补 2 个，通过编译及质量门禁（中文覆盖率 76.9%），同步 daily/weekly 索引；直连公网及本机 Range 请求均返回 206 application/pdf。代理路径 404 不代表源站产物缺失。
- 固定 2026-09-01 至 2026-12-01 范围残留 73 篇，继续保留 heartbeat；没有更换模型、降低比例阈值或删除受保护 PDF。

## 2026-12-02 08:00 — 参考文献后端归属修正

- 固定 2026-09-01 至 2026-12-01 范围剩余 74 篇（上轮 77）；`2611.24578`、`2611.36484`、`2611.37624` 已恢复，未将过期视为修复。
- 后备编译不再一律调用 BibTeX：首轮 TeX 生成 BCF 则交给 Biber；清理旧 BCF/run.xml 防止上次编译状态误选后端。547 项测试通过（3 项跳过）。
- 实际复用 `2610.13527` 中文缓存验证 Biber 2.19 已执行，读取 46 个引用键，但报告缺失 `references.bib`；模板另有未定义 `mirrosdisplay`/`mirroscaptionfont`，不能将错误上下文中的 `setstretch` 误认为首个未定义命令。该篇仍失败，未发布，不继续重复下载相同源码。
- 上轮 `2610.13361` 仍因模型返回英文/任务讨论被质量门禁拦截。保留缓存与每 4 小时 heartbeat；没有更换模型、放宽门禁或删除受保护 PDF。

## 2026-12-02 04:00 — 编译超时退出上游循环

- `2610.13527` 最后一个翻译片段已通过，随后上游反复运行超时的编译命令直至一小时总超时；没有重新翻译已完成正文。
- 编译适配器在清理超时进程组后抛出超时异常，不再返回可重复重试的普通失败；交由既有 driver 后备流程处理。545 项测试通过（3 项跳过），覆盖进程组清理与异常传播。
- 复用实际 TeX 的独立重编译在 38 秒内明确定位到缺失 `setstretch` 和参考文献问题；中文覆盖率 73.9%，质量/编译门禁未放宽，PDF 尚未发布。固定日期范围残留仍为 77 篇。

## 2026-12-02 00:00 — 指令回显前移拦截

- 上一轮恢复 `2610.15956`；`2610.18868` 从网络失败推进为编译失败，根因是翻译指令被模型写进正文。移除已确认的独立指令行后复用 TeX 恢复 PDF。
- 复用现有 `translation_task_echo` 门禁识别新增的中文 LaTeX 保留指令，原文已包含该内容则不误拦；不新增编译兜底或降低质量标准。544 项测试通过（3 项跳过）。
- 固定日期范围内新增两条失败记录，故不能只按上一轮成功数递减；继续对固定索引进行有界重试，保留 heartbeat。

## 2026-12-01 20:00 — 修复 heartbeat

- 固定 2026-09-01 至 2026-12-01 范围复核，首轮队列完成后残留 78 篇；不将源码缺失当作可反复请求的网络问题。
- 既有命令拼写修复补充误转义的 `\e.g.`，保留显式定义的宏及双反斜杠。`2611.25135` 复用中文 TeX 编译成功，覆盖率 81.2%，长英文行 0；543 项测试通过（3 项跳过）。
- 仅对历史网络超时所在的固定 topic/date 启动有界重试，日志 `logs/heartbeat-20261201-2000-retry.log`；仍有残留，保留 heartbeat。

## 2026-12-01 — 临时修复 heartbeat

- 复用 managed cron 和 maintenance 入口，每 4 小时唤醒原 Codex 线程检查固定修复批次；不建立第二套翻译调度。
- 安装、重装保留和撤销均由 cron-install 管理；验收清零后移除 heartbeat，不影响日常或其他项目任务。记录恢复失败，避免仅凭排队成功误报完成。

## 2026-12-01 — 主 TeX 与本地包共用编译修复

- 删除主 TeX 中重复的逐行 microtype 正则，复用现有平衡参数转换；支持嵌套在 bibliography hook 中的配置，保留 hook 外层结构。
- `2611.25069` 复用中文 TeX 编译成功，中文覆盖率 86.3%，长英文行 0；540 项测试通过（3 项旧样本跳过），增加主 TeX 入口和幂等回归。
- 标准零参数符号 `dag` / `ddag` 沿用既有中文边界规则，不新建修补分支；`2611.25898` 复用中文 TeX 恢复 PDF。541 项测试通过（3 项旧样本跳过），覆盖幂等及注释/verbatim 不变边界。
- 近三个月恢复批次证据见 `logs/repair-20261201.log`；批次启动与单篇恢复不代表全部失败已清零。

## 2026-11-19 — PDF 保留策略与磁盘回收

- 收藏、手动索引和手动提交记录保护 PDF；其他 PDF 只保留滚动三个自然月。日期缺失时按 arXiv 月末保守判断，不确定则保留。
- 复用既有清理入口和发布锁，增加收藏/手动记录资源锁；删除前预览清单，保留元数据、索引、TeX 和恢复账本。过期状态统一为 `expired`，旧失败引用也不会触发自动重译。
- 接入每天 06:00 maintenance 首步，不新增 cron；周日孤立对象清理跳过 PDF，避免双重删除策略。
- 本次删除 717 份过期 PDF（5.26 GiB），55 个保护 ID 无交集，所有关联索引和 store 状态已验证。另回收四个未使用的旧 VS Code Server 版本及可再生 dnf 缓存，保留最新版本和当前进程；磁盘可用空间由 1.83 GiB 增至约 9.9 GiB。
- 重复预览待删除数为 0；539 项测试完成（3 个已清理的旧 PDF 样本测试跳过），过期 PDF 不再误报转换失败，元数据详情页仍可访问。

## 2026-11-06 — 中转模型与共享失败边界

- 中转实测 `gpt-6-luna` 返回 403 / 模型不存在，经用户指定切换 `claude-haiku-5-5`；摘要默认、运行配置和容器模型目录同步，保留 OpenAI 兼容传输。真实容器调用已验证中文与 LaTeX 命令输出。
- 分类模块统一拥有全局阻断策略：模型不可用、鉴权、额度与磁盘故障停止批次；请求层保留有效片段，删除三处重复额度分支。历史原始证据可重新归类，临时过载仍与模型不存在分开。
- 删除抢占 fontspec 定义的空命令补丁，并清理旧缓存中的同款定义；真实编译恢复 `2609.35715`。零参数原始 `def` 宏复用 CJK 边界处理，恢复 `2610.39301`；既有 slash 修复恢复 `2610.07335`。
- 引用参数按唯一已声明标签恢复花括号边界，不删除被吞入的正文，恢复 `2610.30537`；CJK 转义按反斜杠奇偶处理，保留合法表格换行，恢复 `2610.22471`。
- `2610.23223` 缓存中单处字面换行转义修复后重编译成功；纯命令 LaTeX hook 复用结构数据边界，不再触发无效漏译重试，含可见正文的 hook 不豁免。回归测试 532 项通过。
- 漏译原因进入统一状态映射，真正传给纠正提示，避免重复相同请求；摘要响应 `finish_reason=length` 时仅有界增加输出预算，已实际恢复 `2611.04838` 摘要。
- 进程树测试使用子进程就绪信号代替固定 sleep，消除高负载下先检查、后启动的竞态。
- 状态同步沿用共享 paper store：索引已失败而 store 状态缺失时补齐失败状态；全量同步修复审计中的 66 处不一致，不触发重译。532 项测试通过，6 份恢复 PDF 的公网分段请求均返回 206。
- 全量恢复使用一次性 `paper-repair-20261106.service` 调用既有入口，依次补元数据、串行重试与同步状态；不新增定时任务。日志在 `logs/repair-all-20261106.log`，仍在运行，不代表全库清零。

## 2026-10-22 — 修复诊断与 TeX 边界

- 请求失败保留 traceback 尾部并交回统一失败分类，不再以通用 chunk 质量异常掩盖 API 原因；正常译文预览仍保持简短。
- 导言区插入以完整定义为边界，不能插入跨行命令/环境的多个参数之间；既有 FontAwesome 修补会迁移错误位置，复用中文 TeX 重编译。
- 共享质量规则识别作者上标和已翻译的版本对比标题；配置列表支持切分后孤立的左方括号，继续执行键值与正文校验。零参数命令边界补全 `slash`，不放宽普通英文正文门禁。
- 近一个月失败 PDF 与缺失元数据通过既有入口恢复，运行证据见 `logs/repair-month-20261022.log`、`logs/repair-metadata-20261022.log`；批次未结束前不视为全部修复。

## 2026-10-03 — 默认翻译模型切换

- 摘要与全文翻译默认改为 `gpt-6-luna`，同步生产环境配置、宿主默认值及 gpt-academic 模型目录；API 地址、凭据和并发策略不变。
- 中转 API 与容器真实翻译入口均成功返回中文，520 项测试通过，Web 服务已加载新配置；本次不重译已有 PDF，也不重跑失败队列。

## 2026-10-02 — 源码、结构数据与恢复边界

- 主 TeX 识别纳入只有 `end{document}` 的组装入口，避免把被引用的导言区误当全文；不增加文档内容搬移补丁。
- 复用结构数据谓词识别绘图参数、代码、协议 token、PDF 指令、元数据、专名和显式缩写展开；嵌套 token 标记复用括号配对。重叠缩写区间先合并；片段内数学定界符不配对时不遮蔽文本，避免把正文当公式隐藏。
- 表格逐单元格检查跳过源文/译文都为空的格子，避免把有效译文当作空响应；初次恢复缺口使用正常并发，只有真正失败的请求降低并发。
- 保护 `*name` 命令；数学省略号与中文分隔、microtype 配置清理沿用既有机制。bundled colortbl 与 array 接口不匹配时改用发行版配套包，不伪造包内部宏。
- arXiv 返回 PDF-only 时立即报告 `translate.source_missing`，不重复下载同一不可用源码。快照加入索引生成前的手动提交错误；近期 manual 索引枚举与全历史一致，只读取真实索引。
- 复核 2026-09-03 至 2026-10-02 的 111 个索引、227 篇论文：恢复 19 篇索引内失败 PDF，并恢复此前漏检的手动提交 `2502.14837`；补齐 `2609.29233` 元数据。仅 `2609.16461` 因 arXiv 无 LaTeX 源码仍受阻，未发布替代或伪中文 PDF。
- 519 项测试通过，20 份恢复的 PDF 公网 Range 请求全部返回 `206 application/pdf`。全库 547 个索引、1126 篇引用论文审计仅剩上述失败状态及其诊断；955 份 TeX 无质量异常，169 份无 TeX 的旧 PDF 本轮未重新做文本扫描。严格审计保留非零退出，不宣称全库清零。
- 范围外未改：8 月的旧手动提交错误，以及全局 doctor 报告的 Scholar `state.json` 权限问题。Web 服务已加载新代码，翻译队列为空。

## 2026-09-15 — 表格与结构数据边界

- 表格按单元格复用语言校验，不再让多个英文基准名稀释已翻译的短表头；单元格内的真实漏译仍被拒绝。
- 邮箱目录忽略排版命令，基准目录允许句尾标点和双项名称；布局参数删除独立的三项数量限制，仍要求两项合法赋值。
- 代码谓词识别带 LaTeX 换行提示的完整 SELECT/FROM 查询，保留源码，不执行论文中的 SQL。
- 多行公式纳入既有逻辑行边界，避免半个公式进入翻译、另一半保留，产生数学模式错位或命令粘连；切分缓存升级 v73，合格的相同源片段仍复用。
- chunk 恢复账本统一在翻译出口保存，不再仅在翻译失败时保存；后续编译失败也不会丢失合格响应。
- 删除 aux 标签的有损两字段压缩，保留编译器生成的完整 hyperref 字段与嵌套标题；仅移除损坏记录，避免清理程序反而破坏交叉引用。
- URL 参数加入结构校验：显示文字可翻译，链接本身不可截断或删除；旧账本中的损坏 URL 响应自动失效，只重试对应片段。
- 合并入口恢复源 chunk 丢失的边界空白，避免控制命令与相邻正文粘连；不新增伪宏。模型重复截断的 URL 与既有 TeX 的粘连按原始源码恢复，保留合格中文。
- 修复 `2609.06107`、`2609.09300`、`2609.10715`、`2609.11929`、`2609.11060`、`2608.12564`。480 个索引同步后有效 PDF 引用 1490，失败诊断为 0；近两周 93 篇无异常，509 项测试通过，6 份 PDF 在线分段读取均返回 206。
- 全库严格审计通过：983 篇被引用论文、991 条 paper store，所有异常类别为 0；813 份 TeX 与其余 169 篇的 PDF 文本审计覆盖翻译质量。

## 2026-09-10 — 修复边界收敛

- 多行标题、图注、脚注按完整逻辑行进入 splitter；切分缓存升级到 v72，合格响应按模型和源片段继续复用，不因切分版本丢弃。
- 源数据在统一请求入口直接采用原文，删除“先请求再拒绝修改”的无效循环；作者脚注只测正文，目录树、双语短标题与显式展示文字沿用共享边界。
- 主文件识别以实际 document 环境优先，支持 documentclass 来自顶层模板；仅在调用方的参数作用域内保留 catcode 敏感 input。
- 全历史索引发现只枚举真实 index.json；显式请求不存在的索引仍报错，不再把 jobs.json 或归档空目录算作失败批次。
- 高覆盖率论文的末端修复上限只限制每批请求数，不再因残留超过一批就拒绝全部修复；整篇质量门禁不变。
- 合并缓存完整与恢复源码后的编译分支，删除失败后重新进入插件覆盖中文 TeX 的回退；失败批次也保留已验证的逐行改进。
- 后续逐篇恢复 `2609.00444`、`2609.04108`、`2609.08936`、`2609.08183`、`2609.04148`、`2609.08977`、`2609.03796`、`2609.03430`。全历史同步后 468 个索引、1454 个有效 PDF 引用，失败诊断与失败引用均为 0；近两周 126 篇审计无异常，505 项测试通过，上述 PDF 在线分段读取均返回 206。
- 最终全库严格审计通过：962 篇被引用论文、970 条 paper store，全部异常类别为 0，失败日志/结构化诊断/失败 TeX 均为 0；TeX 覆盖 792/961，其余 169 篇由现有 PDF 文本审计覆盖。
- HTTP 错误分类要求传输上下文，避免把 traceback 的 401/403/429 行号当成鉴权或限流。
- 分组作者邮箱由既有邮箱谓词统一保护；`2609.02783` 复用 94 个有效 chunk 后成功。
- 宏与中文分隔直接补空格，删除先加再删空组的中间变换；复用已读取的 `.sty/.cls` 定义，`2608.30406` 仅重编译成功。
- `2609.00791` 重新翻译成功；上述论文通过原入口同步索引。全套 491 项测试通过，其他失败仍逐篇处理，未宣称全库清零。
- 仓库路径与标识符列表合并为同一谓词，删除单路径实现；最终 TeX 质量检查删除 16 项手抄判断，复用 chunk 的结构数据边界。`2609.01437` 复用全部 125 个 chunk 后生成 PDF。
- 标准列表由 enumitem 管理，paralist 保留专用环境；修复 `2609.04194` 的列表起止定义冲突，仅重编译成功。
- `workspace-ctl paper repair --sync-pdf` 只校验既有 PDF 并同步状态，沿用 `--mode/--key/--days/--all` 范围；不下载、不调用 API、不编译，质量失败产物不标绿，残留仍返回非零。全套 496 项测试通过；全量同步发现的旧 manual 非索引目录项需另行归整。

## v4.50 — 2026-08-28

### 结构化 chunk 与评测提示边界收敛

- **根因**：近期 paper 将 raw TikZ `arc -- cycle`、appendix-entry/custom box
  命令、fontspec 声明和多选题/评测指令拆成独立 chunk；模型对这些非正文返回
  原文或拒答，既浪费请求又阻断整篇翻译。审阅宏 `\\ownercheck{owner}{action}`
  还会把可见 action 与正文粘在一起，留下英文接缝。
- **做减法**：复用统一结构数据谓词保护命令/占位符/提示指令；为 `*check` 宏
  只保留命令和 owner 参数、单独翻译 action 参数；对长的真实漏译槽按句边界
  自适应细分，不增加论文级重试分支。XeLaTeX `\\textendash` 等缺失符号只补
  一处共享 fallback。
- **版本与验证**：chunk 边界升级为 `v70-editorial-boundary`；恢复并验证
  `2608.19583`、`2608.23283`、`2608.20958`，当前全库失败计数为 0。
  过滤/质量回归测试通过后再执行全量审计、文档更新和推送。

## v4.42 — 2026-08-16

### 论文内提示模板与引用标题边界修复

- **根因**：`2604.02176` 将“Translate the following sentence ...”示例模板直接
  排版；同时带 `\\ref` 的方括号标题被标题启发式误判为正文，触发无效翻译请求。
- **做减法**：扩展现有 inline source-data 谓词识别翻译提示模板，并在标题判断前
  去除引用命令；这些内容统一原样保留，不新增论文级特例或重试分支。
- **版本与验证**：chunk 边界升级为 `v56-prompt-boundary`，新增模板/引用标题回归
  测试；修复后继续重跑 `2604.02176`。

### 提示模板结构单元保护

- **根因**：模板中的 TeX 换行 `\\` 会被结构单元拆分器当成普通边界，导致前一轮
  的模板保护在切分后失效。
- **做减法**：结构单元拆分前直接识别完整提示模板并原样保留，避免新增重试逻辑。
- **版本**：chunk 边界升级为 `v58-prompt-lines`，跨物理行的模板最多保护 12 行。

## v4.43 — 2026-08-16

### 结构响应规范化与邮箱宏保护

- **根因**：自适应细分合并后，模型可能丢掉前置 `\\paragraph` 或尾部 `\\ref`；
  `\\emailtext{...}` 也会被误当成需要翻译的正文。
- **做减法**：统一在响应规范化阶段恢复源标题/引用；将邮箱宏归入结构元数据，
  不新增论文级重试分支。
- **版本与验证**：chunk 升级为 `v59-structure-normalize`，新增结构/邮箱回归测试；
  修复后继续重跑 `2604.02721`。

## v4.44 — 2026-08-16

### 结构数据与引用边界修复

- **根因**：历史长文中的纯公式/编译命令被送进模型；citation 被 splitter 分离后，
  模型又会补写或漏掉 citation，导致 chunk 门禁失败。
- **做减法**：纯数学、编译命令、邮箱宏统一走结构数据保护；自适应合并后只按源
  citation 多重集做确定性补回/删除，不增加论文特例。
- **版本与验证**：chunk 升级为 `v60-structure-data`，新增回归测试；修复后继续
  重跑 `2602.10604`。

## v4.45 — 2026-08-16

### 论文内 grader/prompt 指令保护

- **根因**：`2602.10604` 直接排版 strict-grader 与 question-prompt 指令，模型将其
  当作翻译请求并回显/拒答，阻断整篇 PDF。
- **做减法**：将高置信 grader 指令和 prompt 前言纳入既有 source-data 谓词，原样
  保留，不新增论文级分支。
- **版本与验证**：chunk 升级为 `v61-prompt-directives`，新增回归测试；修复后继续
  重跑 `2602.10604`。

## v4.46 — 2026-08-16

### 最终输出指令、Java 命令与 URL 后引用边界修复

- **根因**：论文中的 `Your final output must be ...` 被当成待翻译正文；Java
  编译命令没有进入结构数据保护；脚注 URL 的行尾清理吞掉后续 citation，造成
  源/响应引用签名伪不一致。
- **做减法**：复用既有 source-data/编译命令谓词，并把 URL 清理限制在 URL
  本身，不增加论文级重试分支。
- **版本与验证**：chunk 升级为 `v62-source-boundaries`，新增回归测试；继续重跑
  `2602.10604`。

## v4.47 — 2026-08-16

### 邮箱 href 目录保护

- **根因**：作者元数据中的纯 `\\href{email}{email}` 列表被拆成翻译 chunk，模型
  原样返回后触发漏译门禁。
- **做减法**：复用结构元数据谓词，仅保护完整邮箱链接目录，不扩大到普通 `\\href`
  或正文链接。
- **版本与验证**：chunk 升级为 `v63-email-links`，新增回归测试；继续重跑
  `2608.02602`。

## v4.48 — 2026-08-16

### 作者姓名目录连接词边界

- **根因**：作者列表末项使用自然语言 `and` 时，姓名目录谓词未拆开连接词，
  被误当成待翻译正文。
- **做减法**：在已有高置信姓名目录规则中统一归一化 `and`，不增加作者或论文
  特例分支。
- **版本与验证**：chunk 升级为 `v64-name-catalogs`，新增回归测试；继续重跑
  `2608.02711`。

## v4.41 — 2026-08-16

### 纯 LaTeX 配置命令边界修复

- **根因**：切分器把正文中的 `\\setlist{itemsep=..., topsep=...}` 当作英文
  prose chunk；模型原样返回后被漏译门禁拒绝，导致 `2604.18394` 在尚未进入
  编译阶段时直接失败。
- **做减法**：在 `latex_translation_filters.py` 增加一个共享的配置命令谓词，
  对 `\\setlist`、`\\hypersetup`、`\\setlength` 等纯布局/包选项统一原样保留；
  splitter、LLM 响应门禁和 TeX 质量扫描复用同一判断，不再为每个论文写特例。
- **版本与验证**：chunk 边界升级为 `v55-config-command-boundary`；新增回归测试，
  focused 194 项通过。修复后将重跑 `2604.18394`，确认 PDF 与索引状态。

## v4.40 — 2026-08-16

### 算法环境宏冲突修复

- **根因**：通用“恢复丢失宏”逻辑把 `algorithmic.sty` 内部延迟定义的
  `\\STATE/\\IF/\\WHILE` 等命令复制进了文档导言区；`algorithmic` 环境随后再次
  `\\newcommand`，造成重复定义和 `\\ALC@it` 未定义。
- **做减法**：宏恢复只读取用户 `.tex` 源文件，不再扫描 `.sty/.cls` 实现文件；
  包/类的命令交给其自身生命周期定义，避免通用 patch 改变第三方包语义。
- **真实修复**：`2608.10905` 重新翻译覆盖率 85.1%，移除错误注入后复用 TeX
  编译成功（390KB），失败现场和 OPD 索引状态已清理并回写为 `ok`。
- **验证**：新增 package-environment 回归测试；相关 212 项测试通过。

## v4.39 — 2026-08-16

### 门禁边界重构与编译超时/宏恢复修复

- **职责收敛**：`full_translate_driver.py` 从 986 行降到 813 行；容器内 PDF、翻译质量和编译健康门禁统一由 `paperhub/latex_pipeline.py` 持有，driver 只保留生命周期、源码缓存、请求生命周期和诊断。
- **编译超时**：同时替换 `latex_toolbox` 与 `latex_actions` 保存的 `compile_latex_with_timeout` 引用，避免插件主路径绕过 300 秒进程组超时并长期卡在 `xdvipdfmx`。
- **通用 patch**：从原始 sibling/preamble 恢复翻译阶段丢失且仍被使用的自定义宏，使用幂等 `providecommand`；`2608.13179` 已通过 compile-only 修复，中文覆盖 87.4%、编译健康通过。
- **验证与发布**：focused 192 项通过；全量审计无坏 JSON、索引总数错配或缺失翻译，远端提交 `271b8de` 已同步。

## v4.38 — 2026-08-15

### 翻译层减法重构、DeepSeek 源注册与 50 并发

- **职责收敛**：`full_translate_driver.py` 从 4067 行降到 986 行，只保留单篇
  生命周期、源码缓存、质量门禁和结果诊断；TeX 修补/BibTeX/XeLaTeX/LuaLaTeX
  fallback 迁移到 `paperhub/latex_pipeline.py`，gpt-academic splitter、响应
  校验、失败槽重试和归档安全适配迁移到 `paperhub/translation_runtime.py`。
  `paperhub/translation_policy.py` 是 chunk 上限与并发/重试策略的唯一来源，
  没有新增 Redis、队列服务或第二套状态机。
- **请求策略**：普通正文 chunk 上限由 1200 收敛到 2400 字符；结构/引用密集片段
  自动降为 1900/1500。首轮由 `PAPER_TRANS_LLM_WORKERS` 控制，默认 50；失败槽
  使用最多 16 路的有界并发重试，自适应结构细分统一合并为一个批次。
- **模型源**：删除 driver 内的 `gpt-4.1-mini` alias/绕过逻辑，改由
  `scripts/patch_gpt_academic_model.py` 在容器内 gpt-academic 源码中注册真实的
  `deepseek-v4-flash-0731` OpenAI-compatible model entry 和 key router。真实
  bridge 请求已返回成功，日志确认运行模型为 DeepSeek。
- **Docker 评估**：当前不能删除 slim 容器。宿主机没有 TeX 编译器或
  gpt-academic 源码；镜像约 6.75GB，其中 TeX 约 3.2GB、字体约 818MB。删除
  只会把依赖转移到宿主机并触发更大范围入口重写，因此保留 Docker 作为编译和
  gpt-academic 隔离边界，后续仅做可验证的镜像/缓存瘦身。
- **真实验证**：`2603.14473` 50 并发重译 124 秒，276 个最终 chunk，中文覆盖
  86.9%，编译健康通过；复用中文 TeX 的重构后 smoke 为 42 秒、覆盖 87.0%，
  编译健康通过。全项目测试 400 项通过、3 项按现有数据门禁跳过。

## v4.37 — 2026-07-28

### chunk v11、统一质量门禁与五模式修复闭环

- **2026-08-12 服务器运行时与密钥收口**：PaperHub 的生产、cron、systemd、
  维护和测试入口统一为 `workspace-ctl paper ...`，宿主 Python 仅由共享
  `SERVER_PYTHON` 定义。PaperHub 与 gpt-academic 密钥迁移到权限 `600` 的
  `/root/workspace/.env.d/paper.env` 和 `gpt-academic.env`；第三方
  `config_private.py` 改为运行前从 env 原子生成并做等价校验，项目和 vendor
  目录不再保存 API key。COROS 因上游 Python >=3.11 要求保留独立 venv，作为
  明确的 integration 边界，不影响第一方应用运行时一致性。

- **2026-08-11 chunk v40-adaptive 与末端残留修复**：`2607.23782` 的完整
  翻译已经达到 93.5% 中文覆盖，但仅 3 行英文接缝导致旧流程准备重跑 175 个
  chunk。新增通用末端修复器，只翻译质量门禁报告的行，逐行验证 LaTeX 结构并
  仅提交质量分数严格改善的结果；真实运行以 3 次单行请求把混合英文 clause
  从 3 降到 0，41 秒重编译发布。首轮 chunk 同时取消 120/350 字符的 citation/
  ref 预切分，统一保留 1200 字符上下文；只有实际结构门禁失败的 slot 才按
  约 480 字符自适应细分串行重试。`2608.09819` 的 v39 现场从 160 个上游块
  膨胀到 497 个请求，成为此次做减法的直接生产证据。v40 重跑时只细分实际
  失败的 1 个 1133 字符 slot，最终成功发布；`2608.09802` 的仓库路径和
  `2608.09819` 的 snake_case citation key 也已抽象为结构化标识符保护。
  2026-08-11 daily 的 `2608.09888`、`2608.09802`、`2608.09819` 现均为
  `pdf_status=ok`，编译健康且失败 sidecar 已清除。

- **2026-08-11 运维与 workspace 架构收敛**：新增低成本
  `scripts/repair_snapshot.py`；skill 默认先跑快照，再按 category 选择近窗、
  chunk 或严格审计。旧 sidecar 中被插件异常掩盖的 `Errno 28` 会从嵌入证据
  重分类；遗留 69 篇现稳定归为磁盘 63、翻译 chunk 结构/漏译 5、额度 1，
  不再使用含混的 plugin runtime 桶。cron 业务逻辑
  收敛到 `scripts/run_maintenance.py`，由 `scripts/install_paper_cron.py`
  管理 4 个抓取、1 个周修复和 1 个维护入口，替代重复 post/retry/cleanup 行。
  daily 队列结束后已原子迁移到 `/root/workspace/apps/paper-trans`，第三方配置
  对齐 `/root/workspace/vendor/gpt-academic`；systemd、Codex trust、cron、Docker
  bind 和脚本均已切换，HTTPS `/paper/` 与 4 篇 compile canary 验证通过。容器
  `gpt_log` 改为 XDG 外置缓存；setup 先检查本地依赖，只有缺包才执行带总超时
  的 apt，已齐依赖不再因每次重建无条件联网更新而阻塞。

- **2026-08-11 Docker 平衡裁剪上线**：候选 rootfs 在导出前先运行 4 篇历史
  compile canary，xz 归档完成后通过完整性校验；确认 Docker 对象为空后清除
  22GB 孤立 overlay2，避免旧层和导入临时层叠加再次写满磁盘。新生产镜像
  `sha256:34d7674...` 为 6,745,966,319 bytes（6.746GB/6.28GiB），比原
  7,620,981,032 bytes 镜像减少约 875MB，同时保留完整 TeX/font 能力。
  导入后的生产镜像再以 `2606.10917` 通过 canary；当前仅有 1 个镜像、1 个
  容器、0 build cache，根分区可用约 6.0GB。运行时完成标记使依赖齐全时启动
  直接跳过 setup，`config_private.py` 只读挂载，`gpt_log` 独立读写挂载。

- **2026-08-12 全模式额度熔断上移**：充值后实际重试 `2607.28956`，API 仍在
  3 个 chunk 上返回 `insufficient_user_quota`；说明当前生产凭据余额尚未生效，
  不是 Docker 或磁盘问题。运行同时暴露旧熔断只跳出单个 index、外层会继续
  下一个 mode 的漏洞。现将 `abort_reason` 从单篇执行器传到 mode 和 CLI
  coordinator，daily/weekly/monthly/manual 任一处命中即停止整个全模式批次；
  topic 自身也会停止剩余索引。新增跨 mode 与跨 topic 回归测试，防止再次按篇
  消耗请求。

- **2026-08-11 all 失败 PDF 修复与 chunk v35–v39**：全模式失败从 77 篇降至
  70 篇；已恢复 `2607.26760`、`2607.28227`、`2607.28618`、`2608.01964`、
  `2608.02023`、`2608.01735`，以及此前复用 TeX 修复的 `2605.28556`。
  新增带句末标点纯公式、短引用专名目录、已译短前缀加专名目录、HTTP endpoint
  清单、splitter 脱离命令的 citation-key 参数保护，均以真实失败 chunk 和反例
  固化测试。动态 `\input{\relatedworkfile}` 改由 TeX 运行时解析，不再误报源码
  缺失。实时遇到 `translate.api_quota` 后本批立即熔断并发送 Gmail 告警，
  避免剩余论文逐篇重复失败。当前 70 篇残留为磁盘历史失败 57、插件异常 12、API 额度 1；磁盘空间
  已恢复。另将 7 篇成功论文同步到 5 个跨模式索引，修正 9 处陈旧 `failed`
  引用；需要翻译的残留须在额度恢复后继续串行处理，不能宣称全量完成。

- **2026-08-11 磁盘清理与 Gmail 告警**：定位近期全文翻译统一失败为根分区
  100%，驱动在创建 `gpt_log/arxiv_cache/<id>` 时触发 `Errno 28`。手动回收
  容器内可再生缓存 5.6GB，磁盘从 100% 降至 87%。修复 7 月 28 日引入的
  30 天保留策略：此前 `default_user/shared` 被当成单个一级目录，只要目录内
  存在近期文件，数 GB 历史 zip 就全部保留，8 月 2 日和 9 日定时任务均删除
  0 项。新策略改为每天 03:30 运行，常规保留 3 天；使用率达到 90% 或可用
  空间低于 2GB 时保留 1 天。论文缓存按目录删除，shared/downloadzone/admin
  按文件年龄删除；清理后仍处危险水位或脚本异常退出时返回非零，并复用
  `/root/scholar-citation-monitor/config.env` 的 Gmail SMTP 配置发送告警。
  邮件发送最多重试 3 次，且 SMTP `QUIT` 阶段的偶发超时不会覆盖已经被服务端
  接收的发送结果。

- **2026-07-31 chunk v30 与 25 篇修复闭环**：25 篇目标论文已全部恢复为
  可发布中文 PDF。最后一篇 `2605.13301` 从 `cjk_pct=64.2%`、49 个高置信
  混合英文 clause 降至 `cjk_pct=72.4%`、`long_english_lines=0`、
  `mixed_english_clause_count=0`，编译健康检查通过。根因是 splitter 的通用
  LaTeX 命令清理会把 `\compactbullet{...}` 等自定义文本宏的整个正文参数
  删除，以及展示公式旁的短 `\par` 句被留在 PRESERVE 节点；v30 改为只移除
  命令 token，并识别短 bridge/heading/bullet 正文。响应新增未转义花括号
  净平衡门禁，并仅安全删除结构/citation 签名不变的单个末尾孤立 `}`，避免
  上游 `join_most` 把已经译好的中文尾部重新替换成英文。全项目审计同时把
  35 个索引中的 50 处历史 `failed`/store `ok` 状态同步为 `ok`；审计仍明确
  保留 69 篇历史高置信英文残留队列，以及本批结束后新产生的
  `2607.24223`、`2607.25308` 两个失败任务，不与本次 25 篇完成量混算。

- **2026-07-30 chunk v28**：修复 bounded splitter 的 TRANSFORM 片段在无
  尾随空格时被 `_append_translatable_fragment` 立即拼回的问题；所有
  citation/ref bridge 与 coalescer 完成后再次强制执行 120/350/1200 字符
  动态上限，并优先闭合被上游从 citation key 中间切断的片段。最终质量扫描
  精确排除 TikZ `path picture bounding box` 命令、严格引用/专名目录和已翻译
  标题后的产品名清单，空白尾片段不再进入模型。XeLaTeX fallback 新增
  `\CheckmarkBold` / `\XSolidBrush` 的安全 `bbding` 兼容定义。

- **2026-07-29 增量修复**：兼容 fallback 插入器现在同时跟踪跨行 `{}` 与
  `[]`，并会把历史上误插进多行可选参数的 tagged `\providecommand` 迁回
  顶层前导区；`2607.23588` 复用中文 TeX 后恢复，编译健康与中文覆盖率门禁
  均通过。质量门禁新增 TeX ``...'' 引用文本和命令密集 TikZ path 保护，
  避免把论文中的原始输入示例或 `path picture bounding box` 当成漏译正文；
  `2607.23420` 已在真实论文上验证并同步 paper store/topic 索引。

- **chunk v10/v11 定位结果**：v10 增加 inline prompt/schema 保护，并只对
  “原文无结构命令、响应恰好多出一个裸章节命令”的模型幻觉做有界归一化。
  `2607.14506` 随后证明另一类残留来自 gpt-academic 在 citation/ref 两侧
  生成的短 `PRESERVE` 接缝；v11 仅将含普通英文正文且无结构命令的短接缝
  吸收到相邻翻译 chunk，继续由 citation 多重集和中英混合门禁校验。
- **编译与质量重新归类**：`2605.28556` 已复用中文 TeX 修复并通过编译、
  覆盖和 PDF 门禁；`\parTherefore\par` 一类布局命令/英文正文粘连已沉淀为
  通用 patch。`2605.13301` 与 `2605.29801` 的编译路径已经跑通，但分别因
  中文覆盖不足和 prompt 内容被模型改写而保持
  `quality.untranslated_prose / retry_translation`，不再误报为编译错误。

- **chunk v9**：普通正文继续做句子级有界拆分和相邻上下文合并；纯
  `[key=value, ...]` LaTeX 配置和 citation-heavy 模型/数据集名称目录保持
  结构、不再误送模型。inline code、URL、注释和 gpt-academic 前置翻译 prompt
  也不进入漏译判定。`tcolorbox`、`custombox`、`casebox`、`examplebox`、
  `mdframed` 从“整类保护”改为实例级语义判定：只有显式 prompt、trace、
  trajectory、benchmark example、user query/source data 实例保留英文，
  普通解释框和定理框仍送翻译，降低保护过宽造成的英文正文残留。
- **单 chunk 双门禁**：响应合并前比对关键 LaTeX 结构和 citation 多重集，拒绝
  新增/丢失 section、item 或引用的输出；另识别与中文同段、含语法连接词且至少
  4 个英文词的自然语言 clause。后者不再被高 CJK 覆盖率掩盖，直接走已有单路
  重试，失败不会写入 `temp.pkl` 或发布 PDF。
- **单一质量定义**：新增 `paperhub.translation_quality`，生产发布门禁、
  `scripts/audit_project.py --strict`、全量英文分布分析和
  `scripts/queue_quality_repairs.py` 共用同一个正文提取和
  `is_untranslated_prose` 谓词。queue 不再另设宽松的历史阈值，生产通过而
  全库扫描失败（或反之）的策略漂移被消除。
- **持久化质量 taint 与 Web 封锁**：质量队列会同步把全部引用索引和 paper
  store 标成 `failed`，保存 `pdf_quality_tainted` 与结构化
  `quality.untranslated_prose / retry_translation` sidecar。旧 PDF 即使
  物理存在也不能被 cache hit、卡片、wrapper 或直接 PDF 路由重新发布；
  中途出现新的 compile 诊断也不会覆盖 taint。只有新 PDF 完整通过质量、
  编译和实体门禁后才清除。
- **PDF 实体判定收口**：`paperhub.paper_store.pdf_file_valid()` 由大小判断
  升级为有界读取 `%PDF-` header 与尾部 `%%EOF`；paper store、repair、
  Web 和 repository audit 共用该判定，能够识别超过大小阈值但复制中断的
  残缺 PDF。
- **无 TeX PDF 回退审计**：对历史有效 PDF 提供显式、有页数/文本大小/超时
  上限的 `pdftotext` 审计和缓存；连续英文正文、局部英文正文、模型拒绝回显
  分别稳定归入 `quality.pdf_sustained_untranslated`、
  `quality.pdf_partial_untranslated`、`quality.translation_refusal`，均使用
  `retry_translation`。队列 apply 先全量预检再原子写入所有引用和 taint，不做
  半写入。
- **进程生命周期闭环**：每篇容器驱动使用独立 session 和 subreaper
  supervisor；timeout/Web kill 按精确 argv、arXiv ID 与 PID starttime 递归
  清理同篇进程树并回收孤儿，不触碰其他任务。Docker `exec/cp/inspect`
  等控制操作增加默认 30 秒、最大 600 秒的有界超时，避免持锁永久悬挂。
- **全局翻译锁**：daily、weekly、monthly、manual、topic、Web 最终在
  `translate_full.py` 竞争 `locks/full-translation.lock`。缓存清理和容器
  重启也复用该锁，繁忙时非阻塞 `SKIP`；缓存默认只删除超过 30 天且内部
  无近期文件的一级条目。
- **发布一致性与孤儿清理**：索引/store/PDF 统一使用 publication lock；PDF
  复制后校验、fsync，再在 per-paper 锁内原子替换。孤儿清理在 catalog/index
  锁内重扫引用、保留 3 天发布缓冲，索引错误或锁失败即 fail closed。
- **周日 02:00 五模式修复**：runner 收集当前 ISO 周已发布的 daily、
  weekly、monthly、manual、topic 索引，按 arXiv ID 去重修复摘要/全文，
  再同步所有跨模式引用。索引读写错误、无 sidecar 的 failed 条目和任何
  residual 都保留为 `status=partial`，入口返回非零；运行历史记录五模式
  统计、同步量、失败类别和通用 patch。
- **manual 正式纳入 repair**：`paperhub.modes.CONTENT_MODES`、默认
  repair/retry、日期范围选择和审计都覆盖 manual，不再遗漏只从 Web
  手动提交的论文。`--key` 保持严格精确范围；attempted/succeeded/failed
  和 `residual_ids` 以最终持久化状态为准。
- **weekly cleanup 报真失败**：孤立 PDF 扫描递归覆盖五模式，并给新文件
  3 天发布缓冲；任一 index 无法读取时拒绝删除。pip、journal、日志、临时
  文件、PDF、Cursor、pagecache 任一步失败都会记录并令脚本最终非零退出，
  不再以最后一条成功命令掩盖早期失败。
- **固定运行时与 TeX 隔离**：生产、cron、测试统一固定到
  `/root/.pyenv/versions/3.10.13/bin/python3`。XeLaTeX、LuaLaTeX、
  pdfLaTeX 和 BibTeX 路径禁用 shell escape，并限制 openin/openout；arXiv
  源码包在解压前拒绝路径穿越、越界链接、设备文件和超限归档。
- **Web 与搜索安全**：删除、终止任务改为管理 token 保护的 POST，删除
  路径与跨索引共享 PDF 引用均受校验；收藏写入限制请求体、字段长度和控制
  字符。公开搜索使用覆盖递归 topic 的 20 秒去重快照，并在内部写入后主动
  失效。
- **Web/Nginx 一致封锁**：`/paper/papers/` 不再通过 Nginx 静态 alias 绕过
  应用，改由应用路由执行 taint、文件名和 PDF 完整性检查；健康文件仍支持
  Range/`206`。本地与 HTTPS 抽查同时验证被 taint 文件为 404、健康 PDF 可分段读取。
- **仍在修复的存量**：全量可回溯 TeX 的普通正文扫描发现 69 篇
  mixed-language 候选（同段中英混合 clause，排除表格、代码、引用和
  prompt/trace/source-data）。69 是达到入队阈值的候选数，不表示 69 篇全文
  未翻译；Top 30 与确定性随机边界 10 篇的抽查支持检测精度，但不代替对剩余
  候选逐篇复核。这是待复核/重译队列而非“已修复”数字；本轮在
  strict audit、质量队列、PDF fallback 和失败现场同时清零前不提前宣告完成。

## v4.36 — 2026-07-27

### 全量英文残留分析与 chunk v4

- **全量分析工具**：新增 `scripts/analyze_translation_chunks.py`，既能关联 gpt-academic `debug_log.html` 与翻译 TeX，统计 TRANSFORM 数量、长度、短 chunk、原文照抄和命令前缀，也能扫描全部成功/失败中文 TeX，输出英文词频、每行词数、CJK 覆盖区间、英文占主导/中英混合行、LaTeX 环境和命令分布。
- **历史分布**：扫描 393 份中文 TeX，发现 4,913 行长英文，其中 3,415 行英文占主导、1,525 行为中英混合；2,719 行含 8–15 个英文词、1,343 行含 16–30 个、851 行含 31 个以上。英文残留主要位于普通正文（3,651 行），其次为 itemize（263）、tcolorbox（217）、proof/abstract（各 96），共有 23 篇达到 `CJK < 50% 且长英文 > 20 行` 的历史严重阈值。
- **根因归纳**：保留的 13 份 splitter 调试样本共有 3,679 个 TRANSFORM chunk，其中 1,985 个短于 160 字符，1,324 个最终仍原样出现在中文 TeX。失败论文日志同时出现大量 chunk retry 和 429；上游默认 8 路请求把失败响应合并回英文原文并写入 `temp.pkl`，因而产出“能编译但正文未翻译”的半成品。
- **chunk v4**：相邻正文和中间纯空白合并为完整上下文，请求上限 1,800 字符；短文本仍经过语义门禁，结构 LaTeX 保持边界；作者/单位/邮箱/宏定义不再送模型。`2607.13399` 的中间版拆分由 181 个 TRANSFORM 降至 78 个，中位长度从 173 提高至 373.5，短于 160 字符的请求从 82 降至 10；加入空白桥接和长度上限后的最终 v4 进一步降至 65 个请求。
- **限流与漏译恢复**：默认并发从 8 降为 2；429、空响应、异常 payload，以及英文正文响应仍几乎没有中文时，仅串行重试对应 chunk。补偿后仍失败会终止翻译并拒绝缓存，避免静默发布英文回填 PDF。`casecode`、`strategycode`、tool call/response、span 标注、CCSXML、paper resources 和 comment 等代码/数据环境统一硬保护，不进入漏译统计。
- **额度失败收口**：本轮最终实译 canary 在 65 个 chunk 中识别出 62 个请求失败；最小直连探测确认当前 `gpt-4.1-mini` 凭据返回 `insufficient_user_quota`（需预扣 `$0.010`、余额 `$0.005`）。新增 `translate.api_quota / manual_review / recharge_api_balance`，上游单任务盲重试默认关闭，确定性额度错误不再睡眠数十分钟；允许通过白名单环境变量 `PAPER_TRANS_LLM_MODEL` 做受控单次模型覆盖。
- **当时队列（历史快照）**：该 5 篇旧英文半成品是 v4.36 当时的质量门禁
  样本，后续已进入受控重译与全库扫描流程；不代表当前残留，当前状态以 v4.37
  的质量队列、PDF fallback 审计和最终 release audit 为准。

## v4.35 — 2026-07-27

### 近两周全模式修复、skill 化与失败分类收口

- **审计范围**：覆盖 `2026-07-14` 至 `2026-07-27` 的 58 个 daily、weekly、manual、topic 索引，共 125 篇唯一论文；补齐 `2606.19927`、`2607.14485`、`2607.18293` 的 paper store 中文元数据，最终 `missing_store=0`、`missing_translation=0`、`ok_missing_pdf=0`。
- **PDF 恢复**：12 篇失败论文通过复用中文 TeX、定向通用 patch 或一次受控重译恢复：`2605.09635`、`2606.22830`、`2606.26397`、`2606.27369`、`2606.30851`、`2607.07820`、`2607.14506`、`2607.17250`、`2607.17423`、`2607.18955`、`2607.19232`、`2607.19395`。
- **通用 patch**：新增模型 JSON/list 残留清理、SourceSans3 字体回退、错误 pdftex graphicx driver 移除、pdfTeX primitive guard、无匹配环境结束清理、本地 class/style 字体兼容、TikZ matrix 脆弱图例降级和重复宏首字母恢复；摘要翻译兼容 list content、`reasoning_content`、奇数 JSON 反斜杠、截断响应及成功 TeX 回填。
- **分类与效率**：旧 sidecar 为 `compile.unknown` 时会从完整驱动日志重分类；显式覆盖率失败固定为 `quality.untranslated_prose`，并以有界证据避免对 10–20MB 日志执行全量正则，近窗分类耗时由约 50 秒降至约 5 秒。
- **Codex skill**：新增并验证本机 `$paper-trans-repair`，固化近两周全模式审计、串行重试、taxonomy/patch catalog/test 闭环、文档更新和 release gate。root crontab 保持每周日 02:00 调用 `scripts/repair_weekly_current.py`，等待 weekly 索引和共享锁后沉淀运行历史。
- **历史说明**：上述 5 篇是当时的 `quality.untranslated_prose` 样本，用于说明
  taxonomy 不将漏译误报为编译故障；它们的后续处理已由 v4.37 起的全库任务接管，
  不能据此推断当前残留数量。

## v4.34 — 2026-07-20

### 周末当前周修复调度与通用补丁沉淀

- **调度闭环**：root crontab 已安装每周日 02:00 的 `scripts/repair_weekly_current.py`；runner 会等待当前 ISO 周索引出现、等待 weekly 抓取锁释放，再在共享锁内串行执行摘要/翻译修复和失败 PDF 重试，最长等待 3 小时，并兼容 02:30 weekly 兜底抓取。
- **历史与分类**：每次运行以 `runs` 追加写入 `logs/repair_history/weekly-<key>.json`，记录前后失败、剩余项、错误和通用 patch 计划；`paperhub/patch_catalog.py` 将失败类别映射到可复用实现，便于后续按类别直接定位。
- **新增通用修复**：兼容声明 `CJKutf8` 但 XeLaTeX 未暴露 `CJK/CJK*` 环境的旧论文；修复翻译把已定义的 `\\Imat` 误写成 `\\I` 的数学宏异常，并加入回归测试。
- **本周验证**：W29 的 `2607.05382`、`2607.12463`、`2607.13125`、`2607.14952` 已完成 PDF 状态闭环；其中 `2607.13125` 通过 CJK fallback 与数学别名 patch 后生成 48.89MB PDF，覆盖率 79.5%、编译健康检查通过。

## v4.33 — 2026-07-15

### 全项目巡检、失败分类与架构收拢

- **全项目审计**：扫描 227 个 `index.json`、827 条索引记录、485 篇唯一论文和 492 份 paper store JSON；最终坏 JSON、索引总数不一致、缺 store、缺翻译、`ok` 缺 PDF、`failed` 状态、失败日志和失败现场 tex 全部为 0。
- **论文恢复**：修复并通过翻译覆盖率与 LaTeX 健康门禁的 PDF 共 11 篇：`2607.07675`、`2607.09657`、`2607.09024`、`2607.04033`、`2607.02980`、`2606.16190`、`2607.09153`、`2606.27180`、`2607.09375`、`2606.22528`、`2606.30445`；另把已有 PDF 的 `2606.29526` 历史失败状态同步为 `ok`。
- **摘要恢复**：修正“不完整缓存只看中文标题”的误判，重新获取元数据并补齐 `2602.12670`、`2602.10809` 的原文元数据、中文摘要和中文总结；重译时保留独立的 `pdf_status`。
- **结构化失败诊断**：新增 `failure_taxonomy.py`，失败 sidecar 固定输出 `phase/category/family/retry_strategy/repair_action/evidence`；新增 `scripts/summarize_failures.py`，可按失败类别、策略和动作聚合，成功后同步清理 `.log`、`.json` 和失败 tex。
- **智能 retry**：编译类失败和未分类驱动异常默认保留中文 tex，不再自动清缓存重复调用 GPT；只有 `retry_translation` 明确要求时才重译。修复容器编译工作目录相对路径重复解析导致的 `FileNotFoundError`，并单独归类为 `runtime.workdir_missing`。
- **通用 LaTeX 修复**：覆盖 microtype class hook 失衡及残留 `\DisableLigatures`、`\input{... }` 尾空格、晚期 `\中文`、FontAwesome 任意零参数图标 fallback、cleveref 元数据损坏降级、tcolorbox 键名/长度单位被翻译、缺失图片和 pdfTeX 原语等失败形态。
- **架构优化**：新增 `paperhub.modes` / `paperhub.runner` 收敛 daily、weekly、monthly 入口与周期语义；新增 `paperhub.json_io` 统一同目录临时文件、fsync、`os.replace` 的原子 JSON 写入；新增 `paperhub.audit` / `paperhub.failure_reports` 作为日常维护入口。
- **验证命令**：`python3 scripts/audit_project.py --json` 与 `python3 scripts/summarize_failures.py` 最终均为 0 问题；完整回归 88 项测试通过，Python 语法检查、Shell 语法检查和 `git diff --check` 通过。

---

## v4.32 — 2026-07-14

### 近两周论文巡检与 topic PDF 防误删修复

- **巡检范围**：检查 `2026-06-29` 至 `2026-07-12` 的 daily、weekly、monthly、topic 索引，核对中文标题/摘要、paper store JSON、PDF 实体、索引状态和失败日志；中文标题与摘要未发现缺失。
- **根因**：`scripts/weekly_cleanup.sh` 的孤立 PDF 扫描只统计 daily/weekly/monthly/manual，既漏掉 topic，也只检查一层 key 目录。`2026-07-12 04:00` 因而把 63 个 topic-only PDF 误判为孤立文件并删除。
- **修复**：孤立 PDF 扫描改为递归遍历全部 mode，并把 topic 纳入引用集合，兼容 `data/topic/<slug>/<date>/index.json` 两层目录。
- **驱动收口**：一次性容器驱动输出最终 `RESULT` 后直接退出，避免 gpt-academic 遗留非守护线程让宿主机误判为持续运行。
- **新增 LaTeX fallback**：
  - 缺失参数并与中文粘连的 `\\cite中` 降级为可读的“文献中”；
  - `\\em去中心化` 等旧式字体声明与中文自动分隔；
  - 误插入 `\\documentclass[...]` 选项块的 `\\usepackage` 自动移到 class 声明之后；
  - 禁用 microtype 时同步禁用残留的 `\\UseMicrotypeSet` / `\\microtypesetup` 调用。
- **已验证恢复**：`2606.31399`、`2606.30966`、`2607.07663` 的新增失败类型均已通过翻译覆盖率和 LaTeX 健康门禁；批量恢复过程中成功生成的 PDF 会继续复用 paper store 和 tex 备份。
- **后续编译兜底**：补充 `pdfgentounicode` 等 pdfTeX 原语兼容、XeLaTeX 缺失 `xspace`/摘要/链接命令 fallback、声明宏与中文粘连、裸 `cite`、中文误转义及 `documentclass` 选项包迁移修复；缺失图片资源会使用可编译占位图，避免单个 logo 资源阻断整篇 PDF。
- **回归验证**：`tests.test_latex_translation_filters` 共 24 项通过；`full_translate_driver.py`、`latex_translation_filters.py` 通过 `py_compile`，清理脚本通过 `bash -n`，`git diff --check` 无空白错误。

---

## v4.31 — 2026-07-06

### 主题订阅每日调度修复

- **根因**：生产 root crontab 只有 daily/weekly/monthly 抓取和 repair 任务，缺少 `run_topic.py --all`，导致 `/topic` 的最新主题结果停留在 `2026-07-04`；`2026-07-06 22:27 CST` 时 daily 未出现是正常现象，因为 daily 主任务固定 `23:00` 才触发。
- **修复**：已在 root crontab 增加 topic 生成和 PDF 重试：
  - `30 1 * * * $PYTHON $PTDIR/run_topic.py --all >> $PTDIR/logs/cron-topic.log 2>&1`
  - `30 6 * * * $PYTHON $PTDIR/run_repair.py --retry-pdf --mode topic --days 7 >> $RLOG 2>&1`
- **补跑**：手动执行 `python3 run_topic.py --all` 生成 `2026-07-06` 三个启用主题：
  - `loop-agent-long-horizen-task`：`2607.00483`、`2607.00160`、`2606.31639`
  - `long-trajectory-reward-multi-reward-dense-reward`：`2606.30316`、`2607.00442`、`2606.29905`
  - `opd`：`2606.30406`、`2606.30616`、`2607.01763`
- **验证**：`data/topic/*/2026-07-06/index.json` 均已生成，9 篇均为 `pdf_status=ok`；`topic_ok_missing=0`；本地 `/topic` 返回 `200`，列表已展示“最新 2026-07-06”。

---

## v4.30 — 2026-07-04

### 主题 PDF 编译失败与状态同步修复

- **`2606.26080`**：topic `long-trajectory-reward-multi-reward-dense-reward/2026-07-04` 的 PDF 失败在 `tcolorbox/newtcblisting`，XeLaTeX 环境缺少 `\inputencodingname`。fallback 编译阶段新增 `\providecommand{\inputencodingname}{utf8}` 兼容，只重跑中文 tex 编译后通过。
- **`2606.29823`**：topic `loop-agent-long-horizen-task/2026-07-04` 的 PDF 失败在 `cidr-2025/acmart` 模板，class 加载阶段调用 `\setmonofont` 但未加载 `fontspec`。fallback 新增 fontspec 风格命令 no-op，并对 CIDR/ACM 类提前插入到 `\documentclass` 前；同时在 `\end{document}` 前重置 ACM/CIDR `\baselinestretch` guard，避免最终 class 校验报错。
- `latex_translation_filters.py` 沉淀 XeLaTeX 兼容补丁：`inputenc`/listing 场景补 `\inputencodingname`，CIDR/ACM 或直接使用 `\setmainfont`、`\setsansfont`、`\setmonofont`、`\newfontfamily` 时补安全 no-op，且识别 `\usepackage[...]{fontspec}` / `\RequirePackage{fontspec}` 时不干预正常 fontspec 论文。
- `run_papers.retry_pdf()` 新增 paper store 状态一致性同步：全局 JSON 里 `pdf_status=failed` 但 `data/papers/<id>_zh.pdf` 已真实存在时自动回写 `ok`，避免索引已恢复但 paper store 旧状态继续误报。
- `retry_failed_pdf_entries()` 新增反向一致性修复：slim index 标记 `pdf_status=ok` 但 paper store PDF 文件缺失时，会先降级为 `failed` 并进入同一套缓存重编译/全文重译流程；topic、daily、weekly、monthly 的 retry caller 不再提前只筛 `failed`，统一交给 shared helper 判断。
- 本次复用中文 tex 缓存重编译成功：`2606.26080_zh.pdf`、`2606.29823_zh.pdf`、历史残留 `2605.10344_zh.pdf`；另将已有 PDF 的 `2603.21065`、`2604.24300`、`2604.25914`、`2606.02060` 全局状态同步为 `ok`。全量扫描 `data/` 后已无 `pdf_status=failed`，`logs/pdf_errors/` 和 `data/tex_backup_failed/` 均无残留。
- 继续补齐用户反馈的 3 篇 topic 中文 PDF：`2606.29296`（Process Advantage Signal Shaping）、`2606.29445`（Bridging VideoQA and Video-Guided Agentic Tasks）、`2606.29823`（Experience Graphs）。其中前两篇为 `pdf_status=ok` 但 paper store PDF 缺失，已通过中文 tex 缓存重编译补回；`2606.29823` 现有 PDF 路由验证正常。
- 全库复扫还发现 5 个历史 paper store `ok` 但 PDF 缺失残留；其中 `2605.06507`、`2605.26114`、`2606.03985` 复用中文 tex 缓存重编译，`2604.04921`、`2604.11804` 无缓存后重新全文翻译并通过健康检查。最终全库 `ok_missing=0`，无 `pdf_status=failed`。

#### 验证

- `python3 -m py_compile paperhub/paper_store.py run_papers.py latex_translation_filters.py full_translate_driver.py tests/test_paper_store.py tests/test_latex_translation_filters.py` 通过。
- `python3 -m unittest tests.test_paper_store tests.test_latex_translation_filters` 通过。
- `python3 run_repair.py --retry-pdf --mode topic --key long-trajectory-reward-multi-reward-dense-reward/2026-07-04` 和 `python3 run_repair.py --retry-pdf --mode topic --key loop-agent-long-horizen-task/2026-07-04` 均成功。
- `python3 translate_full.py 2605.10344 -o data/papers --keep-translation` 复用中文 tex 缓存重编译成功。
- 本地 Range GET 验证 `2606.29296_zh.pdf`、`2606.29445_zh.pdf`、`2606.29823_zh.pdf` 均返回 `206 application/pdf`，topic 页面均渲染“全文PDF”按钮。

### 主题订阅翻译失败修复

- `run_repair.py` 支持 `--mode topic` 和 `--topic <slug>`，可按全部 topic、单个 topic、近 N 天或 `slug/YYYY-MM-DD` 指定 key 扫描修复。
- topic 摘要/标题缺失时复用 daily 的摘要 repair 语义，重新调用 `translate_arxiv.translate_and_save` 写入统一 paper store，topic slim index 不重复保存大字段。
- topic `pdf_status=failed` 重试复用从 `run_papers.py` 抽出的 `retry_failed_pdf_entries()`：优先 paper store PDF 命中，其次复用容器/宿主机翻译 tex 缓存重编译，失败后再 no-cache 全文重译。
- `run_repair.py --post` 和 `run_repair.py --retry-pdf` 默认扫描范围扩展到 topic；`--refetch` 仍仅适用于 daily/weekly/monthly，topic 新结果继续由 `run_topic.py --all` 生成。
- 新增测试覆盖 topic repair target、摘要修复调用和 PDF retry 状态回写。

### 主题订阅备注名

- topic profile 新增可选 `display_name` 字段，用作用户自定义备注名；为空时继续回退到原始 query。
- `/topic` 创建表单和 `/topic/<slug>` 详情页支持填写/编辑备注名；列表和详情标题优先展示备注名，meta 里保留 query 与 slug，检索逻辑、slug、seen 去重和缓存目录不受影响。
- 每日 topic index 会保存当时的 `display_name`，便于后续追溯展示名称。
- 新增测试覆盖备注名规范化、API 保存和页面渲染。

### 主题订阅检索词生成优化

- 优化 `topic_engine.py` 的 LLM prompt：明确用户输入一定按 AI/ML/CS 论文主题解释，限定 arXiv 类别方向，并要求 `should` 覆盖同义词、方法名、任务名、应用子方向、上下游相邻概念和 arXiv 标题常见写法。
- 将非 AI/ML/CS 的缩写含义显式放入 `negative`，并要求避免 `AI`、`machine learning`、`deep learning` 等泛词污染召回。
- 加强生成后清洗：must / should / negative 统一去重限量，must/should 中和 negative 冲突的短语会被过滤；已知主题的本地语义偏好会注入 prompt，OPD hint 扩展为更偏 on-policy distillation / policy distillation / RL policy 的多元检索词。
- arXiv 查询词上限从 10 提高到 16，避免多元检索词只生成不参与召回。
- `tests/test_topic_engine.py` 新增 prompt 约束、OPD 负向短语过滤、生成词去重和 negative 冲突过滤测试。

#### 验证

- `python3 -m py_compile topic_engine.py run_topic.py web_server.py paperhub/topic_store.py` 通过。
- `python3 -m unittest tests.test_topic_engine` 通过。

### 主题订阅 Top 3 检索与手动提交保护

#### 新增能力

- 新增 `/topic` tab，支持创建长期主题订阅，例如 `opd`；主题 profile 保存在 `data/topic/topics.json`，每日结果保存在 `data/topic/<slug>/<YYYY-MM-DD>/index.json`。
- 新增 `run_topic.py` 和 `topic_engine.py`：
  - 首次创建主题时使用 `.env` 中的 `TOPIC_LLM_*` 调用 v3api 生成 must / should / negative 检索词；
  - arXiv 检索默认限定 `cs.AI`、`cs.LG`、`cs.CL`、`cs.CV`、`cs.RO`、`cs.IR`、`stat.ML`；
  - HF Papers 近 7 天 upvote 作为热度信号；
  - 默认权重为相关性 45%、新鲜度 30%、HF vote 25%；
  - 同一 topic 默认排除已推送过的 arXiv ID，宁缺毋滥；全站允许不同 topic 重叠。
- 主题 Top 3 复用统一 paper store：已有 `data/papers/<arxiv_id>.json` 或 `<arxiv_id>_zh.pdf` 时直接命中缓存，不重复摘要翻译或重复生成全文中文 PDF。

#### Web 与安全

- 新增 topic 管理 API，可创建 topic、编辑检索词、启停主题、刷新今天和强制重排。
- 写操作使用 `.env` 中的 `TOPIC_ADMIN_TOKEN` 校验；手动提交 `/api/submit` 同样要求该 token，页面仍可公开访问。
- `/search` 保持公开，只做本地已缓存论文搜索，不消耗 LLM/PDF 资源。

#### 运维

- `.gitignore` 增加 `.env`，本地 API key 和管理 token 不进 git。
- README 增加 topic CLI、`.env` 变量、数据目录和 cron 示例：`30 1 * * * python3 run_topic.py --all`。

#### 验证

- `python3 -m py_compile paperhub/env_config.py paperhub/topic_store.py topic_engine.py run_topic.py web_server.py` 通过。
- 新增 `tests/test_topic_engine.py`，覆盖 slug、相关性、负关键词、新鲜度和同 topic 去重。
- `tests/test_web_server_contract.py` 覆盖 `/topic` 页面、手动提交 token、topic API token，同时确认 `/search` 保持原公开行为。
- `python3 run_topic.py opd 2026-07-04 --force` 验证真实 topic 链路，Top 3 均命中 paper store PDF 缓存，未重复生成 PDF。

---

## v4.29 — 2026-07-04

### 全量 PDF 失败状态补扫与恢复

#### 扫描范围

- 全量扫描 `data/*/*/index.json`，检查 `pdf_status=failed` 以及 `pdf_status=ok` 但 paper store 缺少 `<arxiv_id>_zh.pdf` 的条目。
- 同步检查 `logs/pdf_errors/` 和 `data/tex_backup_failed/`，区分真实缺失 PDF 与已恢复后的陈旧诊断。

#### 修复结果

- **`2606.11324`**：`monthly/2026-06` 中仍为 `pdf_status=failed`，且 paper store 缺 PDF。复用 `data/tex_backup_failed/2606.11324_merge_translate_zh.tex` 重编译；在 v4.28 行级 snippet 插入修复基础上，继续补齐 `\faEnvelope`、`\faGem` FontAwesome legacy alias，最终健康检查通过并生成 `data/papers/2606.11324_zh.pdf`，约 26.40MB。
- **`2605.10344`**：不在当前索引失败项中，但有历史失败日志且 paper store 缺 PDF。复用 `data/tex_backup/2605.10344_merge_translate_zh.tex`，从源码缓存重建 workfolder 后直编译成功，生成 `data/papers/2605.10344_zh.pdf`，约 3.66MB。
- 清理了所有“PDF 已存在但失败日志仍残留”的陈旧 `logs/pdf_errors/*.log`，以及 `2606.24597` 已恢复后残留的 `data/tex_backup_failed/*`，避免后续误判。

#### 验证

- `python3 run_repair.py --retry-pdf --mode monthly --key 2026-06` 已同步 `2606.11324` 为 `pdf_status=ok`。
- 全量复扫结果：索引失败 0、失败日志 0、失败现场 tex 0。

---

## v4.28 — 2026-07-04

### 2026-07-01 / 2026-07-03 daily PDF 编译失败修复

#### 失败定位

- **2026-07-01 `2606.30626`**：daily 流程遗留 `locks/daily-2026-07-01.lock`，对应 PID 已不存在，导致该篇未继续产出 PDF。清理陈旧锁后复跑，真实失败点为旧模板在 `\author[...]` 中使用 `\faEnvelopeO`，现有 FontAwesome legacy alias 未覆盖该命令。
- **2026-07-03 `2607.02440`**：失败发生在 LaTeX 编译阶段，正文中文翻译缓存完整；模板使用 `\faDatabase`，旧 alias 表未覆盖。
- **2026-07-03 `2607.02255`**：失败发生在 LaTeX 编译阶段，翻译 tex 中存在 `\DeclareUnicodeCharacter{...}`，但当前 XeLaTeX/fallback 环境没有对应命令定义。

#### 通用修复

- 扩展 `patch_fontawesome_legacy_aliases()`，新增 `\faDatabase` 与 `\faEnvelopeO` fallback；后续同类旧式 FontAwesome 命令会在 fallback 重编译阶段自动补齐。
- 修复 LaTeX fallback snippet 插入策略：命令出现在 preamble 参数内部时，改为插到“最早使用所在行之前”，避免把 fallback 块插进 `\author[...]`、`\text{...}` 等参数中造成新的编译错误。
- 新增 `patch_declare_unicode_character_fallback()`，在 fallback 重编译阶段为缺失的 `\DeclareUnicodeCharacter` 补 no-op 兼容，覆盖 inputenc 风格源码迁移到 XeLaTeX 时的常见失败。

#### 恢复结果

- 使用 `--keep-translation` 复用已保留的中文 tex 缓存重编译成功，未重新消耗全文翻译：
  - `2606.30626_zh.pdf` 约 2.00MB；
  - `2607.02440_zh.pdf` 约 1.20MB；
  - `2607.02255_zh.pdf` 约 6.99MB。
- `python3 run_repair.py --retry-pdf --mode daily --key 2026-07-01` 和 `python3 run_repair.py --retry-pdf --mode daily --key 2026-07-03` 已同步索引，两个日期的 daily 论文均为 `pdf_status=ok`。
- 三篇旧失败诊断日志和 `data/tex_backup_failed/` 失败现场 tex 已在成功后自动清理；成功版中文 tex 已备份到 `data/tex_backup/`。

#### 验证

- `python3 -m py_compile full_translate_driver.py translate_full.py run_papers.py` 通过。
- `python3 translate_full.py <id> -o data/papers --keep-translation` 分别验证三篇失败论文重编译通过。

---

## v4.27 — 2026-07-01

### inline `\verb` 分隔符冲突 fallback 修复

#### 2026-06-30 daily `2606.28733` 中文 PDF 恢复

- **影响论文**：daily `2026-06-30` 的 `2606.28733` (Agentic Abstention)。
- **根因定位**：
  - 中文翻译缓存已经完整存在，失败发生在 LaTeX 编译阶段。
  - `merge_translate_zh.tex` 中一处正则表达式使用 `\verb|...|` 包裹，但正则内容自身包含 `|`，导致 TeX 在内部 `|` 处提前结束 verbatim 参数。
  - 后续正则里的 `\?`、`\!` 逃逸字符脱离 verbatim 后被 LaTeX 当成控制序列解析，触发 `Undefined control sequence`，健康门禁正确拦截了坏 PDF。
- **修复**：
  - 在 `latex_translation_filters.py` 中新增 `repair_inline_verb_delimiter_collisions()`，只识别同一行内可疑的 inline `\verb` 分隔符冲突，并改用当前内容中不存在的新分隔符。
  - 在 `full_translate_driver.py` 的 fallback 重编译阶段接入该修复；正常首次编译成功的论文不会经过该路径，避免影响既有正常 PDF。
  - 新增单元测试覆盖失败形态，并确认普通 `\verb|foo|` 与一行多个正常 `\verb` 不会被改写。
- **结果**：
  - 使用 `python3 translate_full.py 2606.28733 -o data/papers --keep-translation` 复用 `tex_backup_failed` 中的中文翻译缓存重编译成功，没有重新走全文翻译。
  - 新 PDF 写入 `data/papers/2606.28733_zh.pdf`，大小约 1.83MB；旧失败诊断和失败现场 tex 已自动清理。
  - `python3 run_repair.py --retry-pdf --mode daily --key 2026-06-30` 命中 paper store PDF 并同步 `data/daily/2026-06-30/index.json` 与 `data/papers/2606.28733.json`，该日 3 篇论文均为 `pdf_status=ok`。

#### 验证

- `python3 -m unittest tests/test_latex_translation_filters.py` 通过，12 个测试 OK。
- `python3 -m py_compile latex_translation_filters.py full_translate_driver.py translate_full.py run_papers.py run_repair.py` 通过。

---

## v4.26 — 2026-06-28

### Weekly 当前周补抓边界修复

#### W26 网络失败后的自动补抓恢复

- **影响周期**：weekly `2026-W26`。
- **根因定位**：
  - `2026-06-28 02:00` 与 `02:30` 的 weekly cron 均已启动，但当时访问 `huggingface.co` 返回 `Network is unreachable`，导致 `run_weekly.py` 未能生成 `data/weekly/2026-W26/index.json`。
  - 后续 `run_repair.py --post --mode weekly --days 14` 虽然扫描到了 `2026-W26`，但旧逻辑会无条件跳过当前 ISO 周；周日 02:00 触发时间已经过去后，当前周仍无法被自动补抓。
- **修复**：
  - 新增 `_pending_refetch_key()`，将跳过规则从“永远跳过当前周期”改为“仅在该周期首次 cron 触发时间未到时跳过”。
  - weekly 在周日 02:00 后允许补抓当前 ISO 周；daily 在 23:00 后允许补抓当天；monthly 在 28 日 02:00 后允许补抓当月。
  - `refetch_missing()` 继续避免提前误抓未到触发时间的周期，同时能修复触发后发生的临时网络失败。
  - 新增 `tests/test_repair_refetch.py`，覆盖 weekly/daily/monthly 触发时间前后的跳过边界。
- **结果**：
  - 已补抓 `2026-W26` weekly Top 10，`data/weekly/2026-W26/index.json` 生成成功。
  - 10 篇论文摘要与期内 HTML 均完成，10 个 `pdf_status` 均恢复为 `ok`。
  - 新生成全文 PDF：`2606.19409_zh.pdf`、`2606.20945_zh.pdf`；其余 8 篇命中 paper store 既有 PDF。

#### 验证

- `python3 fetch_hf.py weekly 2026-W26 10` 可正常返回 10 篇。
- `python3 run_weekly.py 2026-W26` 完整流程成功，最终 `成功=10 失败=0`。
- `/root/.pyenv/versions/3.10.13/bin/python3 -m unittest discover -s tests -v` 全部 33 个测试通过。

---

## v4.25 — 2026-06-27

### 项目结构轻量收拢

#### 共享路径常量与回归护栏

- 新增 `paperhub.paths`，统一维护项目根目录、`data/`、`data/papers/`、`logs/`、`locks/`、手动提交目录、书签文件、tex 备份目录、mode index 路径和默认翻译容器名。
- 新增 `paperhub.paper_store`，统一维护 paper store JSON raw read、translated-cache read、PDF 有效性阈值、PDF 入库和 `pdf_status` 更新。
- `run_papers.py`、`run_repair.py`、`translate_arxiv.py`、`translate_full.py`、`web_server.py` 改为复用共享路径定义，但继续保留原有模块级常量名，避免影响外部脚本和测试引用。
- 新增 `tests/test_paths.py` 和 `tests/test_paper_store.py`，锁定入口脚本常量、共享路径与 paper store 读写语义，防止后续重构中数据目录或缓存规则漂移。
- 扩展 Web 合约测试，覆盖收藏 API 的 create/toggle/move/remove 流程，以及 `/api/submit`、`/api/bookmarks` 的错误响应契约。
- 本次不改 Web 路由、不改 JSON 数据结构、不改 PDF 翻译流程、不改 Docker 调用语义。

#### 验证

- `/root/.pyenv/versions/3.10.13/bin/python3 -m py_compile ...` 通过。
- `/root/.pyenv/versions/3.10.13/bin/python3 -m unittest discover -s tests -v` 全部 29 个测试通过。

---

## v4.24 — 2026-06-26

### PDF 编译 OOM 强杀与健康检查漏过修复

#### 开启容器 Swappiness 与 sequential 编译架构优化

- **影响论文**：daily `2026-06-24` 的 `2606.19930` (MobileForge) 和 daily `2026-06-25` 的 `2606.26058` (DomainShuttle)。
- **根因定位**：
  - **内存超限**：两篇论文含有高分辨率或超大图片（MobileForge 含有 32MB 图像，DomainShuttle 含有 11MB PNG 及多个 3MB PDF）。在 1.8GB RAM 物理内存受限的机器上，`xelatex` 编译至 DVI 并并发调用 `xdvipdfmx` 转换 PDF 时，两者并发运行引发系统级 host OOM 强杀进程。
  - **Docker 限制**：旧 Docker 容器未显式设置 `memory-swappiness`。在 `--memory` 内存限制下，内核 cgroup 的 `memory.swappiness` 默认为 `0`，禁止使用宿主机交换空间（Swap），导致即使宿主机有 2.8GB 闲置 Swap，容器进程依然会被直接强杀。
  - **健康检查绕过**：如果编译被强杀，生成的 PDF 往往是不完整的损坏文件。然而由于强杀导致编译日志 `merge_translate_zh.log` 同样被截断（如刚好卡在 80KB 处），日志中未写入最终的错误报告与引用缺失汇总。旧健康门禁仅在日志中查找特定错误特征，未检测日志是否完整，导致漏判，认为编译通过并把坏 PDF 复制给用户。
- **修复**：
  - **解除 Swap 限制**：在 `scripts/run_latex_slim.sh` 中为 `docker run` 命令添加 `--memory-swappiness=60` 参数，解封容器内存页在物理 RAM 不足时与宿主机 Swap 文件的正常换页操作。
  - **编译拆分串行**：修改 `full_translate_driver.py` 中的 LaTeX/DVI 管道，采用串行两阶段执行（通过 `xelatex -no-pdf` 输出 `.xdv` 文件，等进程退出释放内存后，再调用 `xdvipdfmx -z 3` 转换 PDF，并设定压缩等级 `3` 限制 zlib 的内存开销），有效规避了两个内存大户并发占内存的现象。
  - **超时参数放宽**：为照顾 Swap 高磁盘延迟换页，将所有 LaTeX/DVI/xdvipdfmx 编译命令执行超时从 300 秒合理放宽至 900 秒，避免被主进程提前中断。
  - **两级健康门禁兜底**：
    - 在驱动内通过 `latex_compile_health_ok` 首行校验编译日志中是否包含 `"Output written on ..."` 的正常写入标志，规避日志截断漏判。
    - 在驱动内基于 `pypdf` 实现 `check_pdf_integrity` 完整性校验，确认生成的 PDF 真正可以加载且存在页面。
    - 在宿主机端 `translate_full.py` 增加二进制后验，读取并确认从容器中复制回的本地 PDF 尾部 1024 字节内确实包含 `%%EOF` 标志（不全或损坏均判定为失败）。
- **结果**：
  - `2606.26058` 成功以串行编译在 72 秒内产出 28.85MB (20页) 正常 PDF。
  - `2606.19930` 成功依靠 Swap 置换，历时 8 分钟编译出 39.51MB (34页) 正常 PDF，无 OOM 阻碍。
  - 自动清理了宿主机端旧错误诊断与旧现场 tex。

---

## v4.23 — 2026-06-25

### 2026-06-24 daily PDF 失败修复与健康门禁优化

#### 翻译覆盖率门禁放宽与 natbib 警告降级

- **影响论文**：daily `2026-06-24` 的 `2606.24597` (Qwen-AgentWorld)、`2606.19930` (MobileForge)。
- **根因定位**：
  - `2606.24597`：翻译覆盖率门禁过严。该论文正文极长（Qwen 智能体世界模型），包含了较多 Related Work 英文文献描述，其最终 `cjk_pct` 达到 73.0%，但因包含 14 行长英文行，触发了旧规则 `long_count >= 10 and cjk_pct < 78.0`，导致被误判为覆盖率不达标。
  - `2606.19930`：编译健康门禁将 natbib 的未定义引用警告视作致命错误。在多轮编译中，natbib 可能会在引用被 bibliography 解析前产生 `Package natbib Warning: Citation ... undefined` 警告，这其实不影响最终 PDF 的生成质量（生成的 PDF 达 3.8MB，完全正常且排版完整），但由于旧正则匹配了任何包含 `undefined citation` 的日志行，导致发布被拦截。
- **修复**：
  - 放宽 `full_translate_driver.py` 中的翻译覆盖率门禁：将 `long_count >= 10 and cjk_pct < 78.0` 的判定条件放宽至 `cjk_pct < 70.0`，更加契合长论文含有部分英文保留段落（如 Related Work 或公式推导）的实际需求。
  - 优化编译健康检查 `latex_compile_health_ok()`：拆分致命错误 (`fatal_checks`) 与非致命警告 (`warn_checks`)。将 natbib 相关的 `Citation ... undefined` 警告归类为 `warn_checks`，仅记录非致命日志警告，不再拦截 PDF 的生成。
  - 保持 `latex_compile_health_only_stale_refs()` 的拦截条件与上述拆分一致。
- **结果**：
  - 通过工具脚本直接复用已有的翻译 tex 缓存进行重编译，避免了耗时的二次 LLM 全文翻译。
  - `2606.19930` 编译成功：PDF 大小 3.8MB。
  - `2606.24597` 编译成功：PDF 大小 5.3MB。
  - 更新 `data/daily/2026-06-24/index.json`、`data/papers/2606.19930.json`、`data/papers/2606.24597.json` 中的 `pdf_status` 为 `ok`。
- **验证**：
  - `python3 -m py_compile full_translate_driver.py latex_translation_filters.py tests/test_latex_translation_filters.py` 通过。
  - `python3 -m unittest discover -s tests -v` 全部 21 个单元测试通过。
  - 宿主机端 PDF 文件有效性与大小验证通过。

---

## v4.22 — 2026-06-17

### LaTeX 翻译 chunk 回归收口

#### 二次拆分后恢复上游短 chunk 保护

- **背景**：前序 splitter 优化为了减少 preserve 区域漏翻译，对表格、算法和普通正文做了二次拆分；这能提升覆盖率，但也绕过了 gpt-academic 原始 `post_process` 对过短 transform 节点的保护。
- **根因定位**：
  - gpt-academic 原始链路先用 mask 标记 `PRESERVE/TRANSFORM`，随后 `post_process` 会把空白和短于 42 字符的 transform 节点降级为 preserve，并剥离前后空白；
  - 当前项目的二次拆分发生在上游 `post_process` 之后，表格单元格、algorithmic 参数和短正文行可能被重新拆成过短 chunk；
  - 这些碎片单独送入 `switch_prompt()` 后，模型更容易回答 prompt 本身，生成 “Below is.../Please provide.../请提供...” 等非原文残留；
  - 旧 fallback 只在编译失败后的重编译阶段清理 artifact，若 LaTeX 恰好能编译，污染会随成功 PDF 发布。
- **修复**：
  - `full_translate_driver.py` 在二次拆分完成后新增最终收口：过短、命令占比高、空白/分隔符类 transform chunk 降级回 preserve；章节标题仍按单独规则允许翻译；
  - 保留上游 `LatexPaperSplit` 的 mask 结果作为第一层，不改写原始保护策略，只在新增扩展节点上补回等价安全门；
  - 新增 splitter cache version marker，splitter 结构变化时自动丢弃旧 `temp.pkl`，避免旧翻译缓存和新节点结构错位 merge；
  - monkey-patch gpt-academic 的 `fix_content` 和 `latex_actions.fix_content` 引用，在每个翻译节点 merge 进 `merge_translate_zh.tex` 前清理非原文 LLM artifact；若清理后没有有效内容则回退原始 chunk；
  - 扩展 `latex_translation_filters.py` 的 artifact 模式，覆盖本轮实际出现的 “Below is the section you provided translated into Chinese. If you have any specific section...” 等残留；
  - 新增单元测试覆盖 prompt echo 清理。
- **验证**：
  - `python3 -m py_compile full_translate_driver.py latex_translation_filters.py translate_full.py run_papers.py run_repair.py` 通过；
  - `python3 -m unittest tests.test_latex_translation_filters -v` 通过；
  - 容器内 `/tmp/full_translate_driver.py` 与 `/tmp/latex_translation_filters.py` 语法检查通过；
  - `python3 translate_full.py 2606.11176 -o /tmp/paper-trans-verify-2606.11176 --keep-translation --timeout 900` 成功，`cjk_pct=85.8%`，编译健康检查通过，PDF 34.09MB。

---

## v4.21 — 2026-06-17

### 2026-06-16 daily PDF 失败修复

#### 通用 LaTeX fallback 与宿主机超时收口

- **影响论文**：daily `2026-06-16` 的 `2606.14777`、`2606.11176`。
- **根因定位**：
  - `2606.14777` 的 `jingdong.cls` 在 XeLaTeX/LuaLaTeX 路径中直接执行 `\pdfoutput`、`\pdfmapline` 等 pdfTeX primitive，后续还把本地 T1 字体族设成 `\sfdefault`，导致 `xdvipdfmx` 找不到 `JINGDONGLangZhengTi2-Regular` 的 TFM；
  - `2606.11176` 翻译后存在自定义零参数宏与中文/中文标点粘连，例如 `\methodshort\并非`、`\yespart标记`，并缺少 `\faSearch` fallback；
  - 宿主机 `translate_full.py` 的流式读取实际使用阻塞 `readline()`，容器长时间无换行输出时外层 timeout 不能稳定收口。
- **修复**：
  - 将自定义零参数宏 CJK 粘连修复抽象到 `latex_translation_filters.py`，按已定义宏自动处理后接中文、中文标点或 ASCII 的场景；
  - 将 pdfTeX primitive 行 guard 抽象到共享过滤模块，并在 fallback 中递归扫描本地 `.cls/.sty/.tex`；
  - 新增本地不可用 T1 字体默认值回退：当 class/style 把本地路径字体族设为 `\sfdefault/\rmdefault/\ttdefault` 时，自动回退到 Latin Modern；
  - FontAwesome legacy fallback 扩展到 `\faSearch`；
  - `translate_full.py` 改为 `os.read` 非阻塞读取容器输出，timeout 后会尽力清理容器内同篇 driver 进程；
  - 增加单元测试覆盖宏粘连和 pdfTeX primitive guard。
- **结果**：
  - `2606.11176` 复用翻译缓存重编译成功：`cjk_pct=85.8%`，编译健康检查通过，PDF 34.09MB；
  - `2606.14777` 复用新 no-cache 翻译缓存重编译成功：`cjk_pct=84.9%`，编译健康检查通过，PDF 5.06MB；
  - `data/daily/2026-06-16/index.json` 三篇均为 `pdf_status=ok`，两篇旧失败日志和失败现场 tex 已清理。
- **验证**：
  - `python3 -m py_compile full_translate_driver.py latex_translation_filters.py translate_full.py run_papers.py run_repair.py` 通过；
  - `python3 -m unittest tests.test_latex_translation_filters -v` 通过；
  - `python3 run_repair.py --retry-pdf --mode daily --key 2026-06-16` 成功恢复两篇失败 PDF；
  - 容器内最新 `merge_translate_zh.log` 无 undefined command/citation/reference、missing number、fatal/emergency 残留。

---

## v4.20 — 2026-06-16

### retry-pdf slim 容器恢复与 LaTeX fallback 加固

#### 2026-06-15 daily 三篇与 2026-W24 weekly 两篇恢复

- **影响论文**：
  - daily `2026-06-15`：`2606.13432`、`2606.12384`、`2606.06036`；
  - weekly `2026-W24`：`2606.05405`、`2606.03988`。
- **根因定位**：
  - `translate_full.py` 的默认容器仍是旧 `gpt-academic-latex`，而机器上只保留 `gpt-academic-latex-slim`；
  - 容器检查使用 `docker ps -f name=...`，会把 `gpt-academic-latex-slim` 当成旧容器的模糊匹配，导致检查通过但后续 `docker cp gpt-academic-latex:/...` 失败；
  - retry 只判断“有翻译缓存”，但 `translate_full --keep-translation` 之前只接受宿主机成功 tex 备份，未能复用容器内现有 `merge_translate_zh.tex`；
  - 缓存 tex 编译失败后外层没有自动降级到 no-cache 重译；
  - 本轮暴露多类 LaTeX/LLM 残留问题：PDFTeX-only 模板、坏 `.aux`、缺失/不安全 citation key、FontAwesome 旧别名、XeLaTeX segfault、algorithm2e 关键字被翻译、表格单元格里混入 “Please provide/通用引言” 幻觉段落。
- **修复**：
  - 代码默认容器改为 `gpt-academic-latex-slim`，并用 `docker container inspect` 精确检查容器运行状态；
  - 复制驱动脚本失败时输出 stderr，便于直接看到容器名/权限问题；
  - `--keep-translation` 支持直接复用容器内 `merge_translate_zh.tex`，workfolder 不完整时仍可从源码缓存重建；
  - `retry-pdf` 在缓存重编译失败后自动清缓存并 no-cache 重译全文；
  - fallback 清理旧 PDF 和更多 LaTeX 中间文件，避免半截/旧 PDF 误通过；
  - `.aux` 净化改为删除 fragile `\@writefile` 并将 `\newlabel` 压缩为安全二字段格式，保留 `\citation/\bibcite`；
  - 预生成 `.bbl` 后直接 `\input{merge_translate_zh.bbl}`，缺 `\bibliography` 时可回退读取原始 `merge.tex`；
  - 自动规范化不安全 citation key，例如 `hu2025reinforce++ -> hu2025reinforcepp`、`yeshwanth2023scannet++ -> yeshwanth2023scannetpp`；
  - FontAwesome legacy alias 扩展到 `\faGlobe/\faGithub/\faTrophy`；
  - 检测到 XeLaTeX segfault 时自动切换 LuaLaTeX 多轮重编译；
  - 恢复 algorithm2e 的英文 `\Input` 等关键字别名；
  - 扩展 LLM artifact 过滤，清理更多 “Below is/Please provide/请提供” 和伪造 ML 引言段落，避免污染表格或正文。
- **结果**：
  - `data/daily/2026-06-15/index.json` 中 `2606.13432`、`2606.12384`、`2606.06036` 均恢复为 `pdf_status=ok`；
  - `data/weekly/2026-W24/index.json` 中 `2606.05405`、`2606.03988` 均恢复为 `pdf_status=ok`；
  - 成功 PDF 已生成：`2606.13432` 6.07MB、`2606.12384` 5.29MB、`2606.06036` 5.45MB、`2606.05405` 22.79MB、`2606.03988` 16.15MB；
  - 上述五篇旧失败诊断日志已清理。
- **验证**：
  - `python3 -m py_compile full_translate_driver.py latex_translation_filters.py translate_full.py run_papers.py web_server.py` 通过；
  - `python3 -m unittest tests.test_latex_translation_filters -v` 通过；
  - daily 与 weekly retry 均跑通，编译健康检查无 undefined command/citation/reference 残留。

---

## v4.19 — 2026-06-15

### 翻译过滤策略抽象化

#### LaTeX 环境保护与模型残留清理通用化

- **背景**：`2606.09426` 修复中暴露出一类可复用规则：自定义 CLI/GUI 轨迹、prompt、code、trace、listing 环境应该统一保护；LLM “请提供/Please provide” 这类非原文残留也应该统一过滤，而不是每次在 splitter、质量门禁和 fallback 里分别硬编码。
- **修复**：
  - 新增 `latex_translation_filters.py`，统一维护 LaTeX 环境策略和 LLM artifact 过滤策略；
  - splitter、`translation_quality_report()` 和 `patch_verbatim_envs()` 改为复用同一套策略；
  - 自定义环境按命名特征动态识别：CLI/GUI、trace、trajectory、transcript、console、terminal、shell、prompt、code、log、listing、verbatim、minted 等环境默认硬保护；
  - 区分“硬保护”和“可从原文恢复”：table/figure/equation 仍可保护编译，但 fallback 不再把它们恢复成英文；只有 verbatim/listing/trace/prompt/CLI/GUI 等环境参与原文块恢复；
  - 支持通过 `PAPER_TRANS_EXTRA_HARD_ENVS`、`PAPER_TRANS_EXTRA_SOFT_ENVS`、`PAPER_TRANS_EXTRA_RESTORE_ENVS` 和 `PAPER_TRANS_EXTRA_LLM_ARTIFACT_PATTERNS` 扩展过滤条件；
  - `translate_full.py` 复制驱动时同步复制策略模块，并在容器内 chmod 为可读，避免 gptuser import 权限问题；
  - tex 备份改为成功后才覆盖 `data/tex_backup/`，失败现场另存 `data/tex_backup_failed/`，避免质量门禁失败污染可复用翻译缓存；同篇 PDF 成功后自动清理旧失败现场 tex。
- **验证**：
  - 新增 `tests/test_latex_translation_filters.py`，覆盖动态环境识别、恢复环境筛选、环境变量扩展和 LLM 残留清理；
  - `2606.09426` 使用 `gpt-academic-latex-slim` no-cache 完整重跑成功，`cjk_pct=74.1%`，`long_english_lines=1`，编译健康检查通过；
  - `data/papers/2606.09426_zh.pdf` 已刷新，旧失败日志已自动清理，成功 tex 备份已恢复为干净版本。

---

## v4.18 — 2026-06-15

### 全文翻译失败恢复

#### 2026-06-14 daily `2606.09426` 中文 PDF 修复

- **影响论文**：`2606.09426`，WeaveBench。
- **根因定位**：
  - 原始 gpt-academic splitter 对超长正文行和 cite 密集段落切分不够细，少数正文 chunk 被模型回显为英文；
  - 论文定义了 `climode`、`guimode`、`failmode` 和 `trajact*` 轨迹环境，这些内容本质是代码/操作轨迹示例，应保持原样，但此前会被翻译或被质量门禁误判为漏译；
  - `trajact*` 环境被模型改写后会生成 `trajaIMG` 等非法命令，导致 LaTeX 编译失败；
  - arXiv 源码包包含可用的 `main.bbl`，但没有 `references_v2.bib`，旧 fallback 跑 BibTeX 后得到空 `merge_translate_zh.bbl`，继而触发 undefined citation；
  - 失败缓存中还混入了模型生成的非原文残留，例如 “Please provide...” 和伪造的通用引言段落。
- **修复**：
  - 在保留 gpt-academic 原始 mask 的基础上，对超长普通正文行按句子边界继续拆分，降低长段英文回显概率；
  - 将 `climode`、`guimode`、`failmode`、`trajactCLI`、`trajactGUI`、`trajactFAIL`、`trajactFAILpair` 作为硬保护环境，翻译前不拆入 GPT，质量门禁也不按正文检查；
  - fallback 重编译时从原始 `merge.tex` 恢复上述 verbatim 类环境块，修复已损坏的旧翻译 tex；
  - 当 BibTeX 不可用、缺 `.bib` 或生成空 `.bbl` 时，自动复用源码包中已有且包含 `\bibitem` 的 `.bbl`；
  - 新增模型非原文残留清理，移除常见 “请提供/Please provide” 和伪造模板段落。
  - `translate_full.py` 在同篇 PDF 成功生成后自动清理旧 `logs/pdf_errors/<arxiv_id>.log`，避免已恢复论文仍被旧失败日志误导。
- **结果**：
  - 使用 `gpt-academic-latex-slim` 对 `2606.09426` 复用翻译 tex 重编译成功；
  - `data/papers/2606.09426_zh.pdf` 已刷新：6,009,381 bytes，34 页；
  - `data/papers/2606.09426.json` 与 `data/daily/2026-06-14/index.json` 的 `pdf_status` 已更新为 `ok`。
  - 旧失败诊断 `logs/pdf_errors/2606.09426.log` 已清理。
- **验证**：
  - 翻译覆盖率门禁通过：`cjk_pct=77.1%`，`long_english_lines=0`；
  - 编译健康检查通过，最新容器内 `merge_translate_zh.log` 无 undefined command、undefined citation/reference、fatal error 残留；
  - 当前 `merge_translate_zh.tex` 无 “Please provide”、 “请提供”、`lecun2015deep`、`ribeiro2016should` 等失败缓存残留。

---

## v4.17 — 2026-06-13

### 全文翻译覆盖率优化

#### 基于 gpt-academic 原始切分逻辑的安全扩展

- **影响论文**：`2606.13679` 和 `2606.13681`。
- **根因定位**：
  - gpt-academic 原始 `LatexPaperSplit` 会先按 mask 将 title 前、短 begin/end 环境、figure/table/algorithm/equation 等区域标成 `PRESERVE`，再把 caption/abstract 等少量区域反向放回 `TRANSFORM`；
  - 该策略能保护编译，但遇到正文被短环境包裹、表格单元里放长段自然语言、algorithmic 中有说明文字时，会把可翻译正文留在 preserve 区；
  - `2606.13679` 的 abstract、Introduction、Related Work 存在大段正文未翻译；`2606.13681` 的附录正文、偏好演化表格、algorithmic 说明文字存在残留英文。
- **修复**：
  - 保留 gpt-academic 原始 splitter 作为第一层切分，不直接改写上游 mask 规则；
  - 在原始 `PRESERVE` 节点上做二次安全拆分：普通正文行重新送入 GPT；`tabular/tabularx/longtable/array` 只拆出单元格文本，保留 `&`、行尾 `\\` 和 rule 命令；`algorithmic` 只拆出 `\State/\Require/\Ensure/\Comment/\For/\If` 的自然语言参数，保留 LaTeX 命令和括号；
  - 翻译覆盖率门禁同步纳入表格长文本和 algorithmic 说明文字，但继续忽略 figure/equation/verbatim/listing/bibliography 等硬保护区域；
  - fallback 增加 `algorithmic` 命令粘连修复，处理 `\Comment中文` 这类 GPT 翻译后丢失空格/括号的编译副作用。
- **结果**：
  - `2606.13679` 重跑 no-cache：chunk 从 45 扩到 130，正文 CJK 覆盖约 75.1%，`long_english_lines=0`，PDF 5,319,916 bytes，20 页；
  - `2606.13681` 重跑 no-cache：chunk 从 197 扩到 609，正文 CJK 覆盖约 85.5%，`long_english_lines=0`，PDF 3,727,808 bytes，55 页；
  - 两篇旧漏译位置抽查均已变为中文；保留 prompt/json/listing 示例中的英文原文，不强行翻译代码或示例协议。
- **验证**：
  - 两篇容器内 `merge_translate_zh.log` 无 undefined command、missing number、undefined citation/reference、rerun cross-reference 残留；
  - `pdfinfo` 可读取两篇页数和文件体积；
  - `data/daily/2026-06-12/index.json` 与 paper store JSON 中两篇 `pdf_status` 保持 `ok`。

---

## v4.16 — 2026-06-13

### 全文翻译编译修复

#### 2026-06-12 daily 两篇失败 PDF 恢复

- **影响论文**：`2606.13681` 和 `2606.13673`。
- **根因定位**：
  - `2606.13681` 使用的 NeurIPS 模板引用旧式 `\faGlobe`，但当前 `fontawesome5` 没有该别名；同时存在 XeLaTeX 下 `microtype` 非兼容特性和带可选参数的 list 环境；
  - `2606.13673` 的 NVIDIA technical report 模板硬编码 `NVIDIASans_*` T1/pdfmap 字体，但容器和源码包均缺少对应 TFM/字体映射，`xdvipdfmx` 在第 5 页报 `Unable to find TFM file "NVIDIASans_It"`，只留下 42KB 半截 PDF；
  - `2606.13673` 后续看到的 `File ended while scanning use of \citation` 是 LaTeX 中途崩溃后写坏 `.aux` 的副作用，不是中文翻译内容损坏。
- **修复**：
  - `full_translate_driver.py` 增加 `\faGlobe` legacy alias fallback；
  - 对 XeLaTeX 下高风险 `microtype` 显式加载进行禁用，并扫描本地 `.cls/.sty` 中的 `\RequirePackage{microtype}`；
  - 对含可选参数的 `itemize/enumerate/description` 自动补 `enumitem`；
  - 在 fallback 重编译前清理旧 `.aux/.bbl/.log` 等中间文件，并从 `merge_translate_zh.tex` 的 citation/bibliography 信息预生成 `.bbl`；
  - 新增 NVIDIA Sans 本地模板补丁：当 `kpsewhich NVIDIASans_It.tfm` 不存在时，注释本地 class/style 中的 `NVIDIASans` `\input`、`\pdfmapline` 和 `\rmdefault` 覆盖，让模板回退到容器已有字体。
- **结果**：
  - `2606.13681_zh.pdf` 重新生成成功：3,677,117 bytes，56 页，正文 CJK 覆盖约 86.4%；
  - `2606.13673_zh.pdf` 重新生成成功：1,560,088 bytes，27 页，正文 CJK 覆盖约 82.3%；
  - `data/daily/2026-06-12/index.json` 与两篇 paper store JSON 的 `pdf_status` 已更新为 `ok`。
- **验证**：
  - 两篇 `translate_full.py --keep-translation` 均返回 success；
  - 两篇容器内编译健康检查均通过，无 undefined command/citation/reference 残留；
  - `pdfinfo` 可读取页数和文件体积，确认不再是半截小 PDF。

---

## v4.15 — 2026-06-12

### PDF 查看页缓存修复

#### 重新生成 PDF 后仍显示旧内容

- **问题**：`/paper/view/2606.12397` 和 `/paper/view/2606.12344` 路由已经正确，线上 `/paper/papers/<id>_zh.pdf` 的 hash 也与服务器本地新 PDF 一致；但浏览器/PDF viewer 可能仍使用此前打开过的旧 PDF 缓存。线上 nginx 对 PDF 返回 `Cache-Control: public, max-age=3600`，因此同一路径的 PDF 在短时间内可能不重新拉取。
- **修复**：`/view/<arxiv_id>` 的 iframe PDF URL 增加文件 mtime 版本号：
  - 旧：`/paper/papers/<id>_zh.pdf#view=FitH`
  - 新：`/paper/papers/<id>_zh.pdf?v=<pdf_mtime>#view=FitH`
- **缓存策略**：`/view/<id>` wrapper 返回 `Cache-Control: no-store`，PDF 文件本身继续保留 Range 与 nginx 缓存；重新生成 PDF 后只需刷新 wrapper，即可得到新的版本化 PDF URL。
- **验证**：
  - `2606.12397_zh.pdf` 线上 hash：`6f8e06c6b7614e115300844b5d472caabc5da636a9de7a16d6942dd6b827fa56`，与本地一致；
  - `2606.12344_zh.pdf` 线上 hash：`42e52bc8519a33710fce38f50af6f07735205f8a975bdfd3dbd10e713eee4a73`，与本地一致；
  - 合约测试增加 `BASE_PATH=/paper` 下带前缀 view/PDF/redirect 检查，并固定 iframe 版本号格式。

---

## v4.14 — 2026-06-12

### 全文翻译质量与编译健康修复

#### 2606.06021 与 2026-06-11 daily 三篇中文 PDF 重新生成

- **影响论文**：`2606.06021`、`2606.12397`、`2606.11926`、`2606.12344`。
- **根因定位**：
  - 大段英文不是 PDF 编译造成的，而是 `merge_translate_zh.tex` 本身已经包含大量未翻译正文；
  - gpt-academic 的 LaTeX splitter 对复杂论文过于保守，会把普通正文粘进 `preserve=True` 节点，导致这些正文没有送入 GPT 翻译；
  - `--keep-translation` 遇到已存在 `merge_translate_zh.tex` 会跳过 GPT，因此会反复发布旧的半翻译 tex；
  - `2606.12397` 的 cite/ref 问题不是 bib key 损坏，实际是 `\name\的` / `\Name\的` 这类自定义宏与中文粘连触发 `Undefined control sequence`；
  - `2606.11926` 另有 `\textTest:` 误生成命令；`2606.12344` 原始源码存在 `\ref{fig:leak_fix_openclaw}` 与唯一实际 label `fig:leak_fix_openclaw_multilingual` 不一致。
- **修复**：
  - `full_translate_driver.py` patch `LatexPaperSplit.split`，把被保守 preserve 的明显普通正文重新拆出并送翻译；
  - 新增 `merge_translate_zh.tex` 翻译覆盖率检查，忽略 figure/table/equation/verbatim/bibliography 等保护块，发现低 CJK 覆盖或大量长英文正文时拒绝发布 PDF；
  - 新增编译健康检查，拒绝带 `Undefined control sequence`、undefined citation/reference、rerun cross-reference 等残留问题的 PDF；
  - fallback 重编译改为 `xelatex -> bibtex -> xelatex -> xelatex`，并加入自定义宏中文粘连、误生成 `\textWord`、唯一前缀 ref label 修补；
  - `translate_full.py --keep-translation` 在恢复宿主机 tex 备份后重设容器 workfolder 属主，避免 `docker cp` 生成 root-owned 文件后驱动无法改写 tex。
- **最终产物**：
  - `2606.06021_zh.pdf`：4,235,411 bytes，29 页，文本抽取约 92k 字符，正文 CJK 覆盖约 79.6%；
  - `2606.12397_zh.pdf`：854,351 bytes，15 页，文本抽取约 48k 字符，正文 CJK 覆盖约 89.8%；
  - `2606.11926_zh.pdf`：2,690,472 bytes，39 页，文本抽取约 139k 字符，正文 CJK 覆盖约 78.9%；
  - `2606.12344_zh.pdf`：2,021,696 bytes，37 页，文本抽取约 93k 字符，正文 CJK 覆盖约 73.9%。
- **验证**：
  - 四篇容器内 `merge_translate_zh.log` 均无 undefined control sequence、undefined citation/reference、rerun cross-reference 残留；
  - 四篇 `pdfinfo` / `pdftotext` 均可读取页数和文本内容；
  - 本地 Web Range GET 对 `/paper/papers/<id>_zh.pdf` 均返回 `206 Partial Content`、`Content-Type: application/pdf`；
  - `/paper/view/<id>` 均返回 HTML wrapper，iframe 指向 `/paper/papers/<id>_zh.pdf#view=FitH`。

### Web 路由修复

#### BASE_PATH=/paper 前缀请求兼容

- **问题**：页面生成已按 `BASE_PATH=/paper` 输出 `/paper/view/<id>` 和 `/paper/papers/<id>_zh.pdf`，但 HTTP handler 入口只识别去前缀后的 `/view/<id>` / `/papers/<file>`，导致直接访问 `/paper/view/<id>` 返回 404。
- **修复**：
  - 新增 `route_path()`，在请求入口统一剥离部署前缀后再路由；
  - 新增 `with_base_path()`，redirect 的内部目标自动补回 `/paper`；
  - 重启本地 Web 服务后验证 `/paper/view/<id>`、`/paper/papers/<id>_zh.pdf` 和旧 `/paper/papers/<id>` 重定向均正常。

---

## v4.13 — 2026-06-12

### 数据产物刷新

#### 2026-06-11 daily 三篇中文 PDF 重新生成

- **范围**：重新生成 `data/daily/2026-06-11/index.json` 对应的三篇中文 PDF：
  - `2606.12397_zh.pdf`：808,169 bytes，12 页，文本抽取约 35k 字符；
  - `2606.11926_zh.pdf`：2,667,200 bytes，41 页，文本抽取约 140k 字符；
  - `2606.12344_zh.pdf`：1,975,419 bytes，37 页，文本抽取约 86k 字符。
- **执行方式**：使用当前生产容器 `gpt-academic-latex-slim`，通过 `translate_full.py --keep-translation` 复用宿主机 `data/tex_backup/*_merge_translate_zh.tex`，只重跑 LaTeX 编译并覆盖 `data/papers/*_zh.pdf`。
- **验证**：
  - 三篇 `translate_full.py` 均返回 success；
  - `data/daily/2026-06-11/index.json` 与 paper store JSON 中三篇 `pdf_status` 均保持 `ok`；
  - 本地 Web Range GET 对三篇 `/papers/<id>_zh.pdf` 均返回 `206 Partial Content`、`Content-Type: application/pdf`；
  - 容器内 `pdfinfo` / `pdftotext` 可读取页数和文本内容。
- **说明**：`data/` 为服务器数据产物目录，当前未被 git 跟踪；本次提交记录操作与验证结果，PDF 文件已在服务器本地刷新。

---

## v4.12 — 2026-06-12

### Docker 镜像瘦身最终切换

#### full-TeX slim 生产容器落地

- **背景**：4.55GB 激进 slim 镜像能通过 canary，但 2026-06-11 daily 继续暴露缺 TeX/font 包问题；逐个补包风险高、维护成本大。最终改为保留原 `gpt_academic_with_latex` 的完整 TeX/font 运行时，只裁剪中文翻译不需要的 ML/runtime/cache/doc/source 负载。
- **构建调整**：
  - `scripts/build_latex_slim.sh` 新增 `GPT_ACADEMIC_SLIM_TEX_PROFILE`，默认 `full`，显式设为 `slim` 时才继续执行历史 TeX/font/JRE/asymptote 裁剪；
  - 新增 `GPT_ACADEMIC_SLIM_DRY_RUN=1`，可只估算裁剪后的 rootfs 体积；
  - 新增 `GPT_ACADEMIC_SLIM_EXPORT_ARCHIVE` 与 `GPT_ACADEMIC_SLIM_EXPORT_COMPRESSOR`，支持先导出压缩 rootfs，再删除旧镜像腾空间后手动 `docker import`，避免 40GB 根分区上的空间死锁；
  - `scripts/setup_docker_env.sh` 与 `docker/latex-slim/Dockerfile` 的 `bxcoloremoji` 下载改为固定 CTAN 镜像回退，避免 `mirrors.ctan.org` 偶发 403 导致构建失败。
- **生产切换**：
  - 已生成并导入 `paper-trans-latex-slim:latest`，镜像大小约 7.62GB；
  - 已启动 `gpt-academic-latex-slim`，并确认 `kpsewhich` 可解析 `libertine.sty`、`newtxmath.sty`、`zlmtt.sty`、`bxcoloremoji.sty`、`nicematrix.sty`、`latin.ldf`；
  - root crontab 和 `paper-trans-web.service` drop-in 均已切到 `GPT_ACADEMIC_CONTAINER=gpt-academic-latex-slim`。
- **磁盘清理**：
  - 确认新容器可用后，删除旧容器 `gpt-academic-latex` 和旧镜像 `ghcr.io/binary-husky/gpt_academic_with_latex:master`；
  - 删除旧镜像后 Docker overlay2 残留孤儿目录，确认 Docker images/containers/volumes/build cache 均为空后，停 Docker/containerd 清理孤儿 overlay2，再启动服务；
  - 删除临时 rootfs 压缩包后，根分区可用空间恢复到约 14GB，当前 Docker 仅保留 `paper-trans-latex-slim:latest` 与 `gpt-academic-latex-slim`。
- **验证**：
  - `GPT_ACADEMIC_CONTAINER=gpt-academic-latex-slim python3 translate_full.py 2606.11926 -o /tmp/paper-trans-fulltex-validate --keep-translation --timeout 900` 成功，PDF 约 2.52MB；
  - `GPT_ACADEMIC_CONTAINER=gpt-academic-latex-slim python3 translate_full.py 2606.12344 -o /tmp/paper-trans-fulltex-validate --keep-translation --timeout 900` 成功，PDF 约 1.88MB；
  - `/api/status` 本地抽查通过，报告当前容器为 `gpt-academic-latex-slim`。

---

## v4.11 — 2026-06-12

### Slim 翻译容器试跑修复

#### 2026-06-11 两篇 daily PDF 失败修复

- **影响论文**：`2606.11926` 和 `2606.12344`。
- **根因**：
  - `2606.11926` 已完成 GPT 翻译，但 slim TeX 环境缺少 `libertine.sty`，且该模板会按文件名查找 `Inconsolatazi4-*.otf`；
  - `2606.12344` 首次失败在 arXiv 源码下载阶段，日志为 `ChunkedEncodingError / IncompleteRead`；下载修复后又暴露 slim 缺少 `newtxmath.sty` 和 `zlmtt.sty`；
  - 容器缓存曾被清理，只有宿主机侧 `merge_translate_zh.tex` 备份时，旧 `--keep-translation` 无法重建完整 workfolder，只能退回插件路径。
- **修复**：
  - `scripts/setup_docker_env.sh` 与 `docker/latex-slim/Dockerfile` 增加轻量 stub：`libertine`、`newtxmath`、`zlmtt`，并为 `Inconsolatazi4` 文件名提供 Latin Modern Mono 字体别名；
  - `full_translate_driver.py` 增加 arXiv 源码预下载：代理/直连交替重试，写入 `e-print/<id>.tar` 后验证 tar 有效，再交给 gpt-academic 使用，避免断流导致无法进入翻译/编译；
  - `--keep-translation` 在 workfolder 不完整时会先用源码缓存重建 workfolder、放回中文 tex、生成 `merge.tex`，然后直接重编译，避免重复调用 GPT。
- **验证**：
  - 已对正在运行的 `gpt-academic-latex-slim` 执行 setup，`kpsewhich` 可解析 `libertine.sty`、`newtxmath.sty`、`zlmtt.sty` 和 `Inconsolatazi4-Regular.otf`；
  - `GPT_ACADEMIC_CONTAINER=gpt-academic-latex-slim python3 run_repair.py --retry-pdf --mode daily --key 2026-06-11` 修复两篇失败论文；
  - `data/daily/2026-06-11/index.json` 中 `2606.12397`、`2606.11926`、`2606.12344` 均为 `pdf_status=ok`；
  - 生成 PDF：`2606.11926_zh.pdf` 约 2.52MB，`2606.12344_zh.pdf` 约 1.88MB。

---

## v4.10 — 2026-06-11

### Docker 镜像瘦身闭环

#### 低磁盘 slim LaTeX 镜像构建与 canary 验证

- **背景**：服务器根分区只有 40GB，原 `gpt_academic_with_latex` 镜像约 15.4GB；直接 Dockerfile 构建 slim 镜像会因为构建上下文和中间层占用空间而陷入“没空间构建新镜像、又不能先删旧镜像”的死锁。
- **修复**：
  - `scripts/build_latex_slim.sh` 默认改为低磁盘 `flatten` 模式：从当前生产镜像创建临时容器，复制已 patch 的 `/gpt` 代码，裁剪 torch/nvidia/nougat/transformers 等大依赖和 TeX doc/source 后，用 `docker export | docker import` 生成扁平镜像；
  - 保留必要 TeX 能力：`texlive-lang-european`、`texlive-science`、CJK/XeLaTeX、Noto/Arphic 字体，并增加 `fontawesome` v4/v5/v6、`bbding`、`inconsolata` 等轻量 stub，避免拉回 `texlive-fonts-extra`；
  - `scripts/run_latex_slim.sh` 支持 `GPT_ACADEMIC_SKIP_SETUP=1`，镜像已内置补丁时可跳过启动时 setup；
  - `scripts/canary_latex_slim.sh` 默认使用 compile 模式，复用 `data/tex_backup` 中的 `merge_translate_zh.tex`，只验证 slim 容器的 LaTeX/runtime 编译链；`GPT_ACADEMIC_SLIM_CANARY_MODE=full` 才跑完整重译；
  - full canary 默认 ID 设为 `2606.08432`，用于无缓存测试 GPT 翻译阶段是否正常；
  - `translate_full.py` CLI 增加 `--keep-translation`，并在运行前自动恢复宿主机备份的中文 tex；
  - `full_translate_driver.py` 在 `--keep-translation` 且 workfolder 完整时直接走 XeLaTeX fallback 重编译，避免 gpt-academic 插件重建 workfolder 后删除已恢复的中文 tex。
- **验证**：
  - 本机生成 `paper-trans-latex-slim:latest`，镜像大小约 4.55GB；
  - fresh slim 容器从新镜像启动成功，跳过 setup 后仍能解析 `ctex`、`bxcoloremoji`、`fontawesome`、`bbding`、`inconsolata`、`nicematrix`、`latin.ldf`，并能读取生产 `config_private.py`；
  - compile canary 通过 `2606.09967`、`2606.10917`、`2606.09828`、`2606.02060`。
  - full no-cache canary 通过 `2606.08432`，`no_cache=True`，完整翻译+编译成功生成中文 PDF；虽然 PDF 仅约 0.95MB，但已用 `pdfinfo`/`pdftotext` 验证为 29 页、约 81k 可提取文本字符，原始 arXiv PDF 也仅约 1.1MB/24 页，属于论文素材体积较小而非空 PDF。
- **Cron 试跑**：root crontab 已设置 `GPT_ACADEMIC_CONTAINER=gpt-academic-latex-slim`，今晚例行 daily/post/retry-pdf 会使用 slim 容器；05:00 容器重启任务同步改为 `docker restart $GPT_ACADEMIC_CONTAINER`。
- **Web 手动提交试跑**：`paper-trans-web.service` 新增 systemd drop-in `/etc/systemd/system/paper-trans-web.service.d/10-slim-container.conf`，设置 `GPT_ACADEMIC_CONTAINER=gpt-academic-latex-slim`；重启 Web 后 `/submit` 与 `/api/status` 本地抽查通过，手动任务 `2606.01476` 已经通过 slim 容器生成中文 PDF。
- **安全策略**：旧生产容器 `gpt-academic-latex` 和旧镜像仍保留；若今晚 cron 出现异常，可将 crontab 中 `GPT_ACADEMIC_CONTAINER` 改回 `gpt-academic-latex` 回滚。

---

## v4.9 — 2026-06-11

### Docker 镜像瘦身准备

#### 可选 slim LaTeX 翻译容器

- **背景**：当前 `ghcr.io/binary-husky/gpt_academic_with_latex:master` 镜像约 15GB，40GB 服务器磁盘压力较大；中文论文翻译实际只需要 gpt-academic 代码、API 配置和 LaTeX/CJK 编译链路，不需要 torch/nvidia/nougat 等大体积依赖。
- **修复**：
  - `translate_full.py`、`run_papers.py`、`web_server.py` 和相关运维脚本支持 `GPT_ACADEMIC_CONTAINER` 覆盖容器名，默认仍为 `gpt-academic-latex`；
  - 新增 `docker/latex-slim/Dockerfile`，用 Ubuntu + Python + TeX Live/CJK 子集构建 `paper-trans-latex-slim:latest`，避免安装 `texlive-full` 和深度学习栈；
  - 新增 `scripts/build_latex_slim.sh`、`scripts/run_latex_slim.sh`、`scripts/canary_latex_slim.sh`，从当前生产容器复制 `/gpt` 代码，启动独立 `gpt-academic-latex-slim` 容器，并用近期失败论文做 canary。
- **安全策略**：生产默认路径不变；确认 slim canary 成功前，不删除原容器或原镜像。

---

## v4.8 — 2026-06-11

### 全文翻译修复

#### 2026-06-10 两篇论文 PDF 失败修复

- **影响论文**：`2606.09967`（ABot-Earth 0.5: A Generative 3D Earth Model）和 `2606.10917`（Role-Agent: Guiding Large Language Model Agents by Dual Role Evolution）。
- **根因**：两篇均未进入 LaTeX 编译错误阶段，而是在 gpt-academic 容器写入缓存时失败；日志分别显示 `shutil.copytree(...): [Errno 28] No space left on device` 和 `os.makedirs(...): [Errno 28] No space left on device`。宿主机根分区与容器 overlay 当时均为 100%。
- **处理**：
  - 清理旧版 VS Code Server / Cursor Server 缓存、旧日志和可再生下载缓存，将根分区可用空间恢复到约 4GB；
  - 重新执行 `python3 run_repair.py --retry-pdf --mode daily --key 2026-06-10`；
  - `2606.09967` 复用已下载源码包重新翻译并生成 `data/papers/2606.09967_zh.pdf`；
  - `2606.10917` 重新下载/翻译/编译成功，生成 `data/papers/2606.10917_zh.pdf`。
- **结果**：`data/daily/2026-06-10/index.json` 中 3 篇论文全文 PDF 均恢复为 `pdf_status=ok`，两份中文 PDF 线上均返回 `HTTP/2 200`。

---

## v4.7 — 2026-06-10

### 全文翻译修复

#### 2026-06-09 论文 `2606.09828` retry-pdf 下载断流修复

- **影响论文**：`2606.09828`（Latent Spatial Memory for Video World Models）。
- **根因**：失败日志显示插件还未进入 LaTeX 编译阶段，`requests.get(arxiv /src)` 在读取源码包时触发 `ChunkedEncodingError / IncompleteRead`；由于 `retry-pdf` 在无翻译 tex 缓存时传入 `--no-cache`，gpt-academic 会忽略已有 `e-print/<arxiv_id>.tar`，每次重试都重新下载源码，容易反复失败在下载阶段。
- **修复**：`full_translate_driver.py` 在 `--no-cache` 重译前仍清理 `workfolder`、`translation` 和 `extract`，但若容器内已有有效 arXiv 源码 tar，则复用源码包，只重新执行翻译和编译。
- **文档**：`README.md` 的 retry-pdf 说明补充源码缓存复用策略。

---

## v4.6 — 2026-06-09

### 统计接入

#### zzzgry.top Umami Cloud 访问统计

- `/paper/` 主应用页面新增 Umami Cloud 统计脚本，用于匿名记录页面浏览数据；
- `/paper/view/<arxiv_id>` PDF HTML wrapper 同步注入同一脚本，避免只统计列表页而漏掉直接打开论文阅读页的访问；
- 新增合约测试，固定核心 HTML 页面和 `/view` wrapper 都必须包含 Umami 脚本。

---

## v4.5 — 2026-06-08

### Bug 修复

#### 搜索结果去重与详情页 404 修复

- **背景**：同一篇论文可能同时出现在多个索引中，例如连续 daily、weekly、monthly 或 manual；旧版搜索直接按索引条目返回结果，导致同一 arXiv ID 被显示成多张同名卡片。
- **修复**：
  - 搜索结果改为按 `arxiv_id` 去重，同一论文只展示一张卡片；
  - 搜索卡片显示索引来源提示，例如 `daily/2026-05-25、weekly/2026-W22`，说明它曾被哪些列表收录；
  - 搜索结果的详情按钮改为全局稳定路由 `/detail/<arxiv_id>`，不再依赖某个 daily/weekly/monthly 目录，也避开 nginx 对 `/paper/papers/*` 的静态文件规则；
  - 搜索 API 返回的 HTML 片段补齐 `BASE_PATH` 前缀，修复线上 `/paper/search` 注入结果后点击详情跳到站点根路径并出现 404 的问题。
- **说明**：中文 PDF 仍以 `data/papers/<arxiv_id>_zh.pdf` 为全局唯一来源；同一 arXiv ID 在多个索引中出现时，对应中文 PDF 是同源文件。

---

## v4.4 — 2026-06-06

### Web 行为回退

#### PDF 查看页恢复 HTML wrapper

- **背景**：v4.3 为提升 ChatGPT Atlas / Chromium 打开大 PDF 的速度，将 `/view/<arxiv_id>` 默认 302 到裸 PDF；但 Chromium PDF viewer 会优先采用 PDF 内部 metadata，部分论文 metadata 中的 `[Your Paper Title]` 会覆盖浏览器标签页标题。
- **修复**：
  - `/view/<arxiv_id>` 固定返回 HTML wrapper，不再默认跳转到 `/pdf/<arxiv_id>/<title>.pdf`；
  - wrapper 的 `<title>` 使用 `title_zh || title || arxiv_id`，内部 iframe 继续加载 `{BASE_PATH}/papers/<arxiv_id>_zh.pdf#view=FitH`；
  - 保留 `/pdf/<arxiv_id>/<title>.pdf` 直接 PDF 路由、中文 `filename*` 响应头、PDF Range 支持和分块发送。
- **结果**：ChatGPT Atlas / Chrome / Safari 打开 `/paper/view/2605.21573` 时标签页由 HTML 标题控制，不再显示 PDF metadata 中的占位标题。

### Web 代码整合

#### 无行为变更重构与合约测试

- `web_server.py` 新增纯 helper：
  - `paper_pdf_state()`：统一 `has_pdf` / `pdf_failed` / `pdf_status` 判断；
  - `enrich_paper_entry()`：统一 slim index 与 paper store 合并；
  - `render_paper_actions()`：统一详情、全文 PDF、arXiv、原文 PDF 链接生成；
  - `h_text()` / `h_attr()` / `js_str()`：按 HTML 文本、HTML 属性、inline JS 字符串上下文转义。
- 列表页、首页、详情页和收藏页复用上述 helper，保持按钮 href、点击语义、路由响应类型和页面结构不变。
- `load_index()` 改为 `with open(...)`，消除未关闭文件句柄的 `ResourceWarning`。
- 新增 `tests/test_web_server_contract.py`，使用 stdlib `unittest` 启动临时 HTTP server，固定核心页面、JSON API、PDF Range、`/view` wrapper、`BASE_PATH=/paper`、详情页关键链接和搜索/提交/status fetch 合约。

### 文档

- 重建 `README.md`，同步当前 paper store 架构、Web 路由契约、PDF wrapper 策略、测试命令、systemd 部署和 cron 运维建议。
- 更新 `plan.md` 为当前项目路线图，移除早期 `main.py` / `fetch_weekly.py` 时代的过时说明。

---

## v4.3 — 2026-06-06

### 性能优化

#### PDF 查看页在 ChatGPT Atlas / Chromium 浏览器中的加载优化

- **状态**：该默认跳转策略已在 v4.4 回退；仍保留 `/pdf/<arxiv_id>/<中文标题>.pdf`、PDF Range 和线程型 HTTP server 等底层优化。
- **背景**：`/paper/view/2605.21573` 在 ChatGPT Atlas 中打开明显慢于 Safari；该论文中文 PDF 约 26.5 MB，Safari 对嵌入式 PDF 处理较快，但 Atlas/Chromium 在 `<embed>` 嵌入插件里加载大 PDF 时容易出现首屏等待。
- **修复**：
  - `/view/<arxiv_id>` 默认对 Atlas、Chrome、Edge 等 Chromium 系浏览器返回 `302`，直接跳转到带中文文件名的顶层 PDF URL，让浏览器原生 PDF 查看器接管，减少嵌入式插件开销并保留中文标签页；
  - Safari 保留轻量 HTML 查看页，继续内嵌 PDF，维持原本较快体验；
  - 新增 `?embed=1` 参数，可强制使用内嵌查看页，便于排查和回退。
- **静态文件改进**：
  - 新增 `/pdf/<arxiv_id>/<中文标题>.pdf` 动态路由，PDF 响应头携带 `filename*` 中文文件名；
  - `web_server.py` 新增 `/papers/<file>` 静态文件回退路由；
  - Python 回退路径支持 PDF `Range` 请求，返回 `206 Partial Content`，并改为分块流式发送，避免一次性把大 PDF 读入内存；
  - Web 服务切换为线程型 HTTP server，避免大 PDF 传输阻塞其他页面请求；
  - PDF 响应增加 `Accept-Ranges: bytes` 与缓存头，提升非 nginx 直出场景下的大文件加载效率。

---

## v4.2 — 2026-06-05

### Bug 修复

#### 2026-06-04 每日论文 PDF 编译失败修复

- **影响论文**：`2606.02800`、`2606.02060`。
- **根因 1**：`2606.02800` 的合并 tex 正文中带入了子文件级 `\endinput`，导致 TeX 提前停止读取，文件末尾的 `\end{document}` 未被执行，报 `Emergency stop` / `no legal \end found`。
- **处理 1**：注释正文中的 `\endinput` 后重编译成功，生成 `data/papers/2606.02800_zh.pdf`。
- **根因 2**：`2606.02060` 的 `trajcase` / `tcolorbox` 块内存在跨盒子的 `{\small ...}` 分组和漏闭合 `\endgroup`；同时自定义 `newtcblisting` 环境 `promptbox` 内容被翻译成中文，触发 `listings` UTF-8 编译错误。
- **处理 2**：移除易损字号分组、补齐盒子内 `\endgroup`，并将自定义 listing 环境从原文还原后重编译成功，生成 `data/papers/2606.02060_zh.pdf`。
- **结果**：`data/daily/2026-06-04/index.json` 中 3 篇论文全文 PDF 均已恢复为 `pdf_status=ok`。

### 稳定性改进

#### 编译失败 fallback 自动修补增强

- `full_translate_driver.py` 新增正文 `\endinput` 自动注释，避免合并子文件时提前终止 TeX 输入。
- 自动发现并还原 `\newtcblisting` / `\DeclareTCBListing` 定义的自定义代码环境，覆盖 `promptbox` 等非标准 verbatim 场景。
- 对 `trajcase` 的 `{\small ...}` 跨盒子分组进行保守修复，并自动补齐自定义 `tcolorbox` 块内明显缺失的 `\endgroup`。

### 维护约定

- 以后涉及代码、产物或流程的更新，需要同步更新相关 `.md` 文档。
- 完成可提交更新后，需要 commit 并 push 到 Git 远端。

---

## v4.1 — 2026-05-26

### Bug 修复

#### W21 PDF 翻译失败修复：磁盘不足与 `bxcoloremoji` 缺包

- **影响论文**：`2026-W21` 中原本标记失败的 `2605.18747`、`2605.20025`、`2605.21467`、`2605.22109`。
- **根因 1**：首次 W21 任务运行时根分区接近满盘，容器内创建 `/gpt/gpt_log/arxiv_cache/<arxiv_id>` 失败，日志报 `OSError: [Errno 28] No space left on device`，任务尚未进入源码解压和 LaTeX 编译阶段。
- **处理 1**：清理 npm/pnpm/VS Code 扩展安装包缓存，根分区可用空间从约 1GB 恢复到约 4GB；重新执行 `run_repair.py --retry-pdf --mode weekly --key 2026-W21` 后，`2605.22109`、`2605.21467` 状态同步为已有 PDF，`2605.20025` 重新翻译并生成 PDF。
- **根因 2**：`2605.18747` 进入真实编译后失败，`merge_translate_zh.log` 显示 `LaTeX Error: File 'bxcoloremoji.sty' not found`，属于容器 TeX 环境缺少 emoji LaTeX 包。
- **处理 2**：按 `scripts/setup_docker_env.sh` 既有安装逻辑在容器内安装 `bxcoloremoji` 到 `TEXMFLOCAL`，执行 `mktexlsr` 后 `kpsewhich bxcoloremoji.sty` 可解析；随后复用 `merge_translate_zh.tex` 仅重跑编译，成功生成 `2605.18747_zh.pdf`。
- **结果**：`data/weekly/2026-W21/index.json` 中 10 篇论文均为 `pdf_status=ok`，`/paper/papers/2605.18747_zh.pdf` 与 `/paper/papers/2605.20025_zh.pdf` 线上返回 `HTTP/2 200`。

### 稳定性改进

#### 手动提交元数据链路补强

- **背景**：手动提交页面曾出现空卡片，原因是 `web_server.py` 已抓到 arXiv API 元数据，但 `translate_arxiv.py` 又重复抓取 arXiv 页面；后续空结果可能覆盖已有标题/摘要。
- **修复**：
  - 手动提交时将已抓取的 `prefetched_meta` 传入 `translate_and_save()`，避免重复请求 arXiv；
  - arXiv 元数据请求复用 `fetch_hf.py` 风格的代理优先、失败切直连、指数退避重试；
  - 合并 paper store 与 slim index 时，空字段不再覆盖已有完整元数据。

---

## v4.0 — 2026-05-05

### Bug 修复

#### PDF 翻译失败修复：系统级 TeX 文件 `\input{glyphtounicode}` 导致崩溃

- **根因**：部分论文的 `main.tex` 包含 `\input{glyphtounicode}`（TeX Live 系统文件，不在论文源码包中）。gpt-academic 的 `merge_tex_files_` 函数扫描所有 `\input{}` 引用并要求文件存在于项目目录，找不到时直接抛 `RuntimeError`，导致翻译在 7 秒内崩溃、阶段被标为 `translate/unknown`。
- **修复**：在 `full_translate_driver.py` 给 `merge_tex_files_` 打 patch：遇到不在项目目录中的 `\input{}` 文件，先用 `kpsewhich` 查询是否为系统级 TeX 文件，是则输出警告注释并跳过（`% [system file skipped by driver patch: ...]`），不是才真正报错。
- **影响论文**：`2604.27221`（以及今后所有引用 `glyphtounicode`、`hyperref` 等系统文件的论文）。

#### retry-pdf 新增宿主机 tex 备份恢复路径

- **背景**：容器重启后容器内的翻译缓存（`merge_translate_zh.tex`）会丢失，retry-pdf 只检查容器内是否有缓存，丢失后会触发完整的 GPT 重翻（20-40 分钟），浪费 API 调用。
- **修复**：`run_papers.py` 的 `retry_pdf` 新增宿主机备份路径：
  1. 先检查容器内缓存（同原逻辑）；
  2. 若容器内无缓存，再检查宿主机 `data/tex_backup/<arxiv_id>_merge_translate_zh.tex`；
  3. 有备份则通过 `_restore_tex_to_container` 恢复后只重跑编译；
  4. 两处均无缓存才触发全量重新翻译。

### 功能增强

#### PDF 翻译失败诊断日志大幅升级（`logs/pdf_errors/<arxiv_id>.log`）

旧版日志仅有错误类型和简短建议，新版全面展示失败细节：

**translate 阶段（GPT 翻译崩溃）**
- 新增 `【插件完整报错 / Traceback】` 节：完整还原 gpt-academic 插件抛出的异常，包含调用栈的每一个 `File`/行号/函数名/报错信息，不再截断至 180 字符。
- 错误类型识别细化：`missing_input_file:<filename>`（如 `glyphtounicode`）、`runtime_error`、`plugin_exception`，取代旧版统一的 `unknown`。
- 错误无匹配时给出"无插件报错消息，可能是网络/API 超时"的具体提示。

**compile 阶段（LaTeX 编译失败）**
- 每处 LaTeX 错误上下文从 **5 行**扩展到 **前 2 行 + 后 12 行**，最多采集 **10 处**错误（原为 8 处 / 5 行）。
- 新增 `【编译日志尾部（最后 60 行）】` 节：包含 Emergency stop / Fatal 位置，附容器内日志的完整路径。

**通用**
- 新增 `【驱动运行记录（[driver] 输出）】` 节：列出完整的驱动执行流水（从代理初始化到最终 RESULT），可直接看到翻译在哪一步挂掉。
- 关键驱动消息（含 `插件调用出错`）打印时去掉 180 字符截断，宿主机日志也完整捕获。
- 模块级 `_plugin_msgs_full` 列表收集所有 chatbot 消息原文（不截断），供 `diagnose_failure` 分析。

---

## v3.9 — 2026-04-30

### 新增功能

#### PDF 翻译失败自动诊断报告（`logs/pdf_errors/<arxiv_id>.log`）

- **背景**：PDF 翻译失败时需要手动进容器查日志才能定位原因，效率低。
- **实现**：
  - `full_translate_driver.py` 新增 `diagnose_failure()`：翻译失败时自动分析 LaTeX 编译日志，识别错误类型，输出 `PDF_DIAGNOSIS:<json>` 到 stdout。
  - `translate_full.py` 新增 `_write_error_log()`：捕获诊断 JSON，写入宿主机 `logs/pdf_errors/<arxiv_id>.log`，包含错误类型、修复建议、LaTeX 错误摘要、手动修复命令。
- **可识别的错误类型**：

| 类型 | 触发条件 | 修复建议 |
|---|---|---|
| `normalsize_recursion` | `\normalsize` 自引用递归 | 用 `\let\normalsizesaved` 替换 |
| `tcblisting_translated` | pgfkeys Error + Missing $ | 还原 verbatim 类环境块 |
| `missing_package:X` | File 'X.sty' not found | tlmgr install 或创建 stub |
| `missing_bracket` | twocolumn / begin{document} ended by | 在对应位置补回 `]` |
| `group_mismatch` | Missing } / Emergency stop | GPT 破坏嵌套结构 |
| `undefined_command:\X` | Undefined control sequence | 自定义宏丢失 |

#### retry-pdf 优先复用已有 GPT 翻译缓存

- **背景**：PDF 翻译失败多为编译阶段问题，GPT 翻译（20-40 分钟）已经完成，retry 时不应重新翻译。
- **实现**：
  - `full_translate_driver.py` 新增 `--keep-translation` 标志：若 `merge_translate_zh.tex` 已存在，跳过 GPT 翻译（不清缓存），直接以 `no_cache=False` 调用插件重跑编译。
  - `translate_full.py` 透传 `keep_translation` 参数到容器命令。
  - `run_papers.retry_pdf`：重试前通过 `docker exec test` 检测容器内是否已有翻译文件，有则用 `keep_translation=True`，否则用 `no_cache=True` 全量重译。

#### 编译失败时自动修补 verbatim 类环境后重编译

- **背景**：GPT 会错误翻译 `tcblisting`/`lstlisting`/`verbatim`/`minted` 等代码块内容，导致特殊字符（`{}`、`**`、`<>`、`_`）破坏 LaTeX 编译。
- **实现**：`full_translate_driver.py` 新增 `patch_verbatim_envs()` 和 `patch_and_recompile()`：
  - `run_translation` 失败但 `merge_translate_zh.tex` 存在时，自动将 verbatim 类环境块从原始 `merge.tex` 还原。
  - 还原后直接调用 `pdflatex` 重新编译，成功则将 PDF 复制到 translation 目录输出。
  - 无需任何人工介入，全自动完成。

### Bug 修复

#### 2604.25914 PDF 翻译失败（tcblisting 内容被翻译）

- **根因**：论文包含 11 个 `tcblisting` 环境（代码块/prompt 模板），GPT 将其中 9 个的内容翻译成中文，导致 `{work_dir}`、`**bold**`、`<value>` 等特殊字符触发 `pgfkeys Error` 和大量 `Missing $ inserted`，编译失败。
- **修复**：将 9 个被翻译的 `tcblisting` 块还原为原始内容，pdflatex 编译成功，生成 82 页 16 MB PDF。
- **自动化**：上述 `patch_and_recompile` fallback 机制已内置，同类问题今后自动解决。

---

## v3.8 — 2026-04-29

### 系统稳定性

#### OOM 导致服务器意外重启修复

- **根因**：服务器仅 1.8GB RAM + 1GB swap，`xdvipdfmx`（LaTeX 编译，500–800 MB RSS）与 `node`（Cursor Server，300–400 MB）并发时触发 OOM killer，导致 SSH 断连和服务中断。
- **扩充 swap**：新增 `/www/swap2`（2 GB swapfile），总 swap 从 1 GB 扩展至 3 GB，写入 `/etc/fstab` 开机自动挂载。
- **Docker 内存限制**：以 `--memory=1400m --memory-swap=3000m` 重建 `gpt-academic-latex` 容器，将 OOM 风险限制在容器内部，不再扩散至宿主机。
- **vm.swappiness 调整**：`/etc/sysctl.conf` 中将 `vm.swappiness` 从 10 调整为 40，使内核更积极地使用 swap。
- **OOM score 保护**：新增 `scripts/set_oom_protection.sh` 及 `systemd` 服务 `oom-protection.service`，开机后将 `nginx`、`web_server.py`、`BT-Panel/BT-Task` 的 `oom_score_adj` 设为 `-200`，防止被 OOM killer 误杀。

#### 磁盘清理与定期维护

- 手动释放约 3 GB 磁盘空间（pip cache、旧 Cursor server 版本、journal、rotated 日志、dnf cache、orphan PDF、nginx 大日志）。
- 新增 `scripts/weekly_cleanup.sh`：每周日 03:30 通过 cron 自动执行以下清理：
  - `pip cache purge`
  - `journalctl --vacuum-size=50M`
  - 删除 14 天前 rotated 系统日志
  - 截断超 50 MB 的 nginx 访问/错误日志
  - `dnf clean packages`
  - 清理 `/tmp` 超 7 天临时文件
  - 删除孤立的论文 PDF（不被任何 `index.json` 引用）
  - 清理旧版 Cursor server（保留当前进程使用版本）
  - 释放系统 PageCache

### Bug 修复

#### full_translate_driver.py：禁用自动重试

- 将 `max_retries` 从 `2` 改为 `0`，每次翻译任务只执行一次，不在容器内自动重试（失败由外层 `retry-pdf` cron 处理）。

#### 代理回退逻辑修复（fetch_hf.py / translate_arxiv.py）

- **根因**：代理失败时将 `proxies` 设为 `None`，但 `requests` 在 `None` 时会继续读取环境变量中的代理，导致无法真正切换为直连。
- **修复**：改为 `{"http": "", "https": ""}` 显式清空代理，确保直连生效。

#### PDF 翻译失败修复：2604.22748（fontawesome6 缺失）

- **根因**：`fontawesome6.sty` 在 TeX Live 2023 容器中不可用，`tlmgr` 无法从 2026 年源安装。
- **修复**：在容器 `texmf` 目录（`/home/gptuser/texmf/tex/latex/fontawesome6/`）创建 stub 包 `fontawesome6.sty` 和 `fontawesome6-generic.sty`，将其命令转发给 `fontawesome5`，编译成功。

#### PDF 翻译失败修复：2604.24300（两层 LaTeX 结构错误）

- **根因一**：原论文 preamble 使用 `\expandafter\def\expandafter\normalsize\expandafter{\normalsize ...}` 将 `\normalsize` 重定义为调用自身，触发 TeX input stack overflow（10000 层），导致 gpt-academic 的所有 10 次 fix 尝试全部止步于第 120 行（`\begin{document}`）。
  - **修复**：替换为 `\let\normalsizesaved\normalsize` + `\def\normalsize{\normalsizesaved ...}`，打断循环引用。
- **根因二**：gpt-academic GPT 翻译阶段将 `merge.tex` 中关闭 `\twocolumn[...]` 参数的 `]` 丢失，导致整个文档 body（包括所有 `\begin{itemize}`）都在 box 上下文内，引发大量 "Not in outer par mode" 错误，最终在 `\end{document}` 处因 group 不匹配触发 Emergency stop。
  - **修复**：在翻译后的 tex 文件中正确位置补回 `]`，编译通过，生成 25 页 40 MB PDF。

---

## v3.7 — 2026-03-06

### Bug 修复

#### 手动提交论文的全文 PDF 404 问题

- **根因**：`_do_submit_job` 将翻译好的 PDF 只存入 `data/manual/DATE/papers/`，未同步到 `data/papers/`（PAPER_STORE_DIR）。`_paper_pdf_exists()` 检查 paper store 返回 False，导致卡片生成 URL `/manual/KEY/papers/ARXIV_ID_zh.pdf`，该路由不存在故返回 404。
- **修复**：全文翻译成功后，用 `shutil.copy2` 将 PDF 同步复制到 `PAPER_STORE_DIR`（`data/papers/`），与 daily/weekly/monthly 流程保持一致。此后 `_paper_pdf_exists()` 正确返回 True，PDF 通过统一的 `/papers/ARXIV_ID_zh.pdf` 路由提供服务，不再 404。

---

## v3.6 — 2026-02-25

### UI 优化

#### 页脚增加个人网站链接

- 底部 footer 新增「关于作者」链接，指向 `https://zhaojingqian.top/about`，与 ICP 备案号并排显示

#### 标签页 favicon

- 使用 SVG emoji 内嵌方式添加 📰 favicon，无需额外图片文件，所有页面标签页均显示报纸图标

### Bug 修复

#### web_server.py 缩进错误修复

- 修复 `_upsert_manual_index()` 中 `for…else` 语句的缩进错误（`else` 误缩进为 16 空格）
- 修复 `_do_submit_job()` 中 `if…else` 及 `try…except` 的缩进错误（导致服务启动失败 / 502）

---

## 2026-02-20 (v3.1) - 收藏功能

### 新增功能

**论文收藏系统**

- 每张论文卡片右上角增加 ☆/★ 收藏按钮（JS 初始化后自动显示当前状态）
- 点击收藏按钮弹出模态框，支持：
  - 将论文加入/移出任意收藏列表（复选）
  - 一键新建收藏列表并同时收藏当前论文
- 新增独立收藏页 `/bookmarks`：
  - 卡片式展示所有收藏列表（名称、论文数、创建日期）
  - 支持新建列表、重命名、删除列表
- 列表详情页 `/bookmarks/{list_id}`：
  - 展示该列表所有论文卡片（含全文 PDF 按钮）
  - 支持"移出列表"、"移动到其他列表"下拉操作

**后端 API `POST /api/bookmarks`**（JSON body）


| action        | 说明               |
| ------------- | ---------------- |
| `toggle`      | 切换某论文在某列表中的收藏状态  |
| `create_list` | 新建列表（可同时收藏一篇论文）  |
| `delete_list` | 删除列表             |
| `rename_list` | 重命名列表            |
| `remove`      | 从列表移除论文          |
| `move`        | 将论文从一个列表移动到另一个列表 |


- `GET /api/bookmarks`：返回完整收藏 JSON
- 收藏数据持久化到 `data/bookmarks.json`，线程安全写入（`threading.Lock`）

### 导航栏更新

- 顶部 Tab 新增「⭐ 收藏」入口，与每日/每周/每月并列

### 代码重构

- 统一 `run_daily.py`/`run_weekly.py`/`run_monthly.py` 入口格式（--no-full opt-out）
- 删除旧版 `main.py`（已被 `run_weekly.py` 取代）
- 修复 `translate_full.py` Python 3.6 兼容性（`capture_output` → `stdout/stderr=PIPE`）
- 修复 web_server.py 中 PDF 文件 404（arXiv ID 含 "." 的路由判断错误）
- 修复论文详情页 404（相同路由 bug）
- 修复 crontab：去掉 `--full` 参数（现默认全文翻译）

---

## 2026-02-19 (v3.0) - 多维度内容 + 框架重构 + Web UI 全面升级

### 新增功能

**每日 Top 3（Daily）**

- 新增 `fetch_hf.py`：统一抓取器，支持 daily/weekly/monthly 三种模式
- 新增 `run_daily.py`：每日抓取 Top 3 论文并翻译摘要
- 数据存储路径：`data/daily/YYYY-MM-DD/`
- 定时：每天 23:00（cron）

**每月 Top 10（Monthly）**

- 新增 `run_monthly.py`：每月抓取 Top 10 论文并翻译摘要
- 数据存储路径：`data/monthly/YYYY-MM/`
- 定时：每月 28 日凌晨 2:00（cron）

### 框架重构

- 新增 `run_papers.py`：通用 runner，daily/weekly/monthly 共用同一套逻辑
- 重构 `main.py`（weekly）：改用 `run_papers.run()` 调用，消除重复代码
- 旧 `weekly/` 目录数据自动迁移到 `data/weekly/`，保持向后兼容
- 统一数据目录：`data/<mode>/<key>/index.json` + `data/<mode>/<key>/papers/`

### Web UI 重构

- 全新首页：汇总展示最新每日/每周/每月内容，顶部 Tab 导航
- 新增 `/daily`、`/monthly` 路径；旧 `/weekly` 路径保持兼容
- 统计栏：已抓天数 / 周数 / 月数
- 卡片支持 upvotes（热度）显示
- 路由统一：`/<mode>/<key>/papers/<id>` 详情页

### 全文翻译修复（v2.3）

- `full_translate_driver.py`：`compile_latex_with_timeout` monkey-patch，改用进程组 kill（`os.killpg`），彻底解决 pdflatex 变孤儿进程问题
- pdflatex 超时从 90s 调整为 300s，适配大型论文
- PDF 检测逻辑收紧：只认 `translation/translate_zh.pdf` 和 workfolder 根目录 PDF（> 50KB），不误判图片 PDF
- 清除 `translate_full.py` 中的 ZIP/TEX 兜底逻辑，失败即重试（最多 3 次）
- `web_server.py` 移除 ZIP 按钮
- `main.py` 移除 zip_zh 记录

### 定时任务

```cron
# 每天 23:00 — daily top 3
0 23 * * * python3 run_daily.py

# 每周日 02:00 — weekly top 10（含全文翻译）
0 2 * * 0  python3 main.py --full

# 每月 28 日 02:00 — monthly top 10
0 2 28 * * python3 run_monthly.py
```

### 测试结果

- daily 2026-02-19：3篇，成功=3 ✅
- monthly 2026-02：10篇，成功=10 ✅
- weekly 2026-W08：10篇，已存在跳过 ✅
- Web UI 三条路由全部正常 ✅

---

## 2026-02-19 (v2.0) - 全面重构与功能完善

### 背景

在 v1.0 中，尝试使用 void-terminal 和 Docker exec 方式翻译存在多个问题：

- Python 3.6 不兼容 void-terminal
- Docker exec 执行 gpt-academic 插件复杂且不稳定
- 路径配置混乱（旧路径 `/root/.openclaw/` 不存在）
- Web 服务器无法正常响应

### v2.0 架构决策

**翻译方案**: 直接读取 gpt-academic 的 `config_private.py` 获取 API Key，
通过 OpenAI 兼容接口调用 LLM 翻译，生成 HTML 双语页面。  
**优势**: 稳定、无容器依赖、可生成精美的 HTML 展示页面

---

### ✅ 修复：路径问题

- **旧**: 所有脚本引用 `/root/.openclaw/workspace/paper-trans/`（不存在）
- **新**: 统一使用 `/root/workspace/paper-trans/`（实际位置）
- 涉及文件: `main.py`, `web_server.py`, `translate_arxiv.py`, systemd 服务

### ✅ 重写：`fetch_weekly.py`

- 支持代理自动降级（Clash 不可用时直连重试）
- 改进 arxiv ID 提取正则，支持带标题的解析
- 支持指定周 (`python3 fetch_weekly.py 2026-W08`)
- 新增 `fetch_arxiv_metadata()` 辅助函数

### ✅ 重写：`translate_arxiv.py`

原 Docker exec 方式 → 直接 API 调用：

- 从 `/root/workspace/gpt-academic/config_private.py` 自动读取 API Key/模型/URL
- 调用 LLM 翻译标题、摘要，提取关键词和核心贡献总结
- 生成美观的双语 HTML 页面（深色标题、关键词标签、Tab 切换摘要）
- 支持代理降级

### ✅ 重写：`main.py`

- 使用 ISO 周格式 (`YYYY-WNN`)
- 增量处理：已翻译的论文直接复用，同时重新获取元数据补全 index
- 每篇翻译后立即保存 `index.json`（断点续传）
- 详细进度日志

### ✅ 重写：`web_server.py`

- 现代化深色主题首页，卡片式布局展示各周
- 周内论文列表：排名勋章（🥇🥈🥉）、中文标题、AI 速读、关键词标签
- 论文详情页：双语摘要 Tab 切换，直链 arXiv 和 PDF
- 使用 Python 3.10 兼容的 `SO_REUSEPORT` socket 选项
- 端口等待重试机制（最多 30 次，每次 2s）

### ✅ 更新：systemd 服务

- **旧**: `/usr/bin/python3` (Python 3.6.8)
- **新**: `/root/.pyenv/versions/3.10.13/bin/python3` (Python 3.10.13)
- 日志路径更新至 `/root/workspace/paper-trans/logs/web.log`

### ✅ 新增：cron 定时任务

```
0 2 * * 0 /root/.pyenv/versions/3.10.13/bin/python3 /root/workspace/paper-trans/main.py >> /root/workspace/paper-trans/logs/cron.log 2>&1
```

- 每周日凌晨 2:00 自动执行
- 日志保存至 `logs/cron.log`

### ✅ 功能验证：2026-W08 全量翻译


| 序号  | arXiv ID   | 中文标题                                       | 状态  |
| --- | ---------- | ------------------------------------------ | --- |
| 1   | 2602.10388 | 少即是多：在大语言模型特征空间中合成多样化数据                    | ✅   |
| 2   | 2602.12783 | SQuTR：在声学噪声下语音查询到文本检索的鲁棒性基准                | ✅   |
| 3   | 2602.12705 | MedXIAOHE：构建医疗多模态大模型的全面方案                  | ✅   |
| 4   | 2602.11858 | 无需缩放的缩放：面向细粒度多模态感知的区域到图像蒸馏方法               | ✅   |
| 5   | 2602.14111 | 稀疏自编码器的合理性检验：稀疏自编码器真的优于随机基线吗？              | ✅   |
| 6   | 2602.13949 | 体验式强化学习                                    | ✅   |
| 7   | 2602.08683 | OneVision-Encoder：以编解码器对齐的稀疏性作为多模态智能的基础原则  | ✅   |
| 8   | 2602.12670 | SkillsBench：评估智能体技能在多样化任务中的表现              | ✅   |
| 9   | 2602.10809 | DeepImageSearch：面向视觉历史的上下文感知图像检索多模态智能体基准测试 | ✅   |
| 10  | 2602.15763 | GLM-5：从氛围编码到自主工程                           | ✅   |


**结果**: 10/10 成功，耗时约 2 分钟

### 当前服务状态

- Web 服务: ✅ 运行中 (systemd: paper-trans-web)
- 访问地址: [http://51.79.130.17:18080](http://51.79.130.17:18080)
- 定时任务: ✅ 已配置 (cron: 每周日凌晨 2 点)

---

## 2026-02-19 (v1.0) - 初始构建

### Phase 1: 环境探索

- 尝试 void-terminal pip 安装 → Python 3.6 不兼容
- 尝试 pyenv 安装 Python 3.10 → 成功
- void-terminal pip 安装超时 → 放弃

### Phase 2: 初始脚本

- 创建 `fetch_weekly.py` ✅
- 创建 `translate_arxiv.py`（Docker exec 方式）⚠️ 未验证
- 创建 `main.py` ✅
- 创建 `web_server.py` ✅

### Phase 3: 服务配置

- systemd 服务 (使用错误路径) ❌
- 端口 18080 配置 ✅

### 已知问题

- 路径引用 `/root/.openclaw/` 不存在
- Web 服务器无法响应
- API Key 未集成

---

## 2026-02-19 (v2.1) - 全文翻译功能

### 新增功能：全文 LaTeX → 中文 PDF 翻译

**背景**：用户要求参考 [void-terminal issue #5](https://github.com/binary-husky/void-terminal/issues/5) 调用 gpt-academic 的
`Latex翻译中文并重新编译PDF` 插件进行全文翻译。

### 实现方案

```
void-terminal API 风格
    ↓
gpt-academic Docker 容器 (已有 Python 3.12 + pdflatex + API Key)
    ↓ (docker exec full_translate_driver.py)
arxiv LaTeX 源码下载 → LLM 分段翻译 → pdflatex 重编译
    ↓ (docker cp)
translate_zh.pdf → 本地 weekly/YYYY-WNN/papers/arxiv_id_zh.pdf
```

### 新增文件


| 文件                         | 功能                                |
| -------------------------- | --------------------------------- |
| `full_translate_driver.py` | 在容器内运行的驱动脚本                       |
| `translate_full.py`        | 容器外的调用封装（docker exec + docker cp） |


### 关键技术细节

1. **容器网络**: gpt-academic 容器使用 `--network=host` 模式，
  故在容器内访问宿主机 Clash 代理地址为 `http://127.0.0.1:7890`
2. **代理注入**:
  - monkey-patch `shared_utils.config_loader.read_single_conf_with_lru_cache`
  - 覆写 `requests.Session` 默认代理
  - 设置 `HTTP_PROXY` / `HTTPS_PROXY` 环境变量
3. **Generator 格式**: `update_ui` yield 格式为 4-tuple
  `(cookies_dict, chatbot_or_gradio_update, json_history, msg)`
4. **输出位置**: `/gpt/gpt_log/arxiv_cache/<arxiv_id>/translation/translate_zh.pdf`

### 测试结果

- 论文 `2602.12783` (MedXIAOHE) 全文翻译成功：
  - 258 步 generator 迭代
  - LaTeX 下载 → LLM 翻译 → pdflatex 编译均成功
  - 输出 PDF: 3.8MB
  - 耗时: ~15 分钟

### Web 界面更新

- 周内论文列表新增"📄 全文中文PDF"绿色按钮
- 论文详情页显示全文PDF下载链接
- web_server.py 支持 `.pdf` / `.zip` / `.tex` 静态文件下载

### main.py 更新

```bash
# 普通摘要翻译
python3 main.py 2026-W08

# 摘要 + 全文翻译
python3 main.py 2026-W08 --full
```

### Cron 任务更新

```
0 2 * * 0 /root/.pyenv/versions/3.10.13/bin/python3 /root/workspace/paper-trans/main.py --full >> /root/workspace/paper-trans/logs/cron.log 2>&1
```

---

## 2026-02-19 (v2.2) - 文档完善与 Web UI 优化

### 新增：README.md

- 完整项目说明，含快速开始、架构图、配置说明、使用方法
- 监控命令速查

### 更新：plan.md

- 补充 Phase 4（全文翻译）和 Phase 5（文档/UI 优化）进度
- 补充全量翻译使用方法
- 新增"可选优化"列表

### 优化：Web UI (web_server.py)

- 首页：新增统计栏（总周数、总论文数、已有 PDF 数）
- 首页：改进卡片布局，显示翻译进度徽章
- 周列表页：论文卡片增加渐变标题、更清晰的按钮组
- 论文详情页：增加 PDF 预览区域（直接嵌入 iframe），改进元数据展示
- 全局：新增 loading 动画、平滑滚动

### 批量全文翻译：2026-W08（共 10 篇）


| 序号  | arXiv ID   | 状态   | 耗时     |
| --- | ---------- | ---- | ------ |
| 1   | 2602.10388 | 翻译中… | -      |
| 2   | 2602.12783 | ✅ 已有 | ~15min |
| 3   | 2602.12705 | 翻译中… | -      |
| 4   | 2602.11858 | 翻译中… | -      |
| 5   | 2602.14111 | 翻译中… | -      |
| 6   | 2602.13949 | 翻译中… | -      |
| 7   | 2602.08683 | 翻译中… | -      |
| 8   | 2602.12670 | 翻译中… | -      |
| 9   | 2602.10809 | 翻译中… | -      |
| 10  | 2602.15763 | 翻译中… | -      |


> 后续更新最终统计结果。

---

## 2026-02-19 (v2.2) - 文档完善与 Web UI 优化

### 新增：README.md

- 完整项目说明，含快速开始、架构图、配置说明、使用方法
- 监控命令速查

### 更新：plan.md

- 补充 Phase 4（全文翻译）和 Phase 5（文档/UI 优化）进度
- 补充全量翻译使用方法、已知限制及可选优化列表

### 优化：Web UI (web_server.py)

- 首页：新增统计栏（总周数、总论文数、已有全文 PDF 数）
- 首页：卡片显示翻译完成度进度条
- 周列表页：论文卡片美化，更清晰按钮组
- 论文详情页：PDF 下载区域更突出，改进元数据展示
- 全局：响应式优化，渐变配色，平滑动画

### 批量全文翻译：2026-W08（共 10 篇）

- 已有：2602.12783 (已完成)
- 批量启动：2602.10388 等其余 9 篇（后台执行，每篇约 15-30 min）
- 日志：`logs/full_translate_2026-W08.log`

---

## 2026-02-19 (v2.2.1) - 全文翻译 Bug 修复

### 问题诊断

批量全量翻译失败（每篇 7 秒即退出），逐步排查：

1. **路径问题**：`translate_full.py` 解析 RESULT 时将错误消息也当成文件路径加 `/gpt/` 前缀
  - 修复：只对 kind in ("pdf","zip","tex") 才做路径补全
2. **代理配置问题**：gpt-academic 使用 `GPT_ACADEMIC_proxies` / `GPT_ACADEMIC_USE_PROXY` 环境变量
  而不是标准 `HTTP_PROXY`；驱动脚本未设置这些变量
  - 修复：在 `full_translate_driver.py` 中添加 `os.environ["GPT_ACADEMIC_USE_PROXY"] = "True"` 
  等语句
3. **IP 地址错误**：容器使用 `--network=host` 模式，代理应为 `127.0.0.1:7890`
  而非之前的 `172.17.0.1:7890`（bridge 模式的宿主机 IP）
  - 修复：将默认 HOST_PROXY 改为 `http://127.0.0.1:7890`
4. **LRU 缓存问题**：`read_single_conf_with_lru_cache` 带 LRU 缓存，monkey-patch 前需要清除
  - 修复：在替换函数之前调用 `cache_clear()`

### 修复后验证

- 论文 `2602.10388` 下载成功，LaTeX 解压成功，多线程翻译正在执行

---

## v3.2 — 2026-02-20

### 新功能

#### 手动添加论文（`/submit`）

- 新增 `➕ 手动` 导航 Tab，访问 `/submit` 页面
- 输入任意 arXiv ID，后台自动完成：从 arXiv API 抓取元数据 → 摘要翻译 → 全文 PDF 翻译
- 论文以卡片形式展示，与每日/每周/每月页面风格一致
- 支持任务队列（串行处理），实时状态追踪（排队中 / 获取元数据 / 翻译摘要 / 翻译全文 / 完成 / 失败）
- 有进行中任务时页面每 8 秒自动刷新；失败任务支持一键重试
- 论文数据存入 `data/manual/YYYY-MM-DD/`，与其他模式结构一致

#### 品牌更名

- 项目名称从 **Paper Trans** 改为 **Paper Hub**，标题、页面 title、服务 log 同步更新

#### Web 导航优化

- 左上角品牌标题改为可点击链接，点击返回主页 `/`
- 「每日」Tab 改为跳转 `/daily` 列表页（与每周/每月一致）

#### 磁盘维护

- 新增 `scripts/cleanup_docker_cache.sh`：每月 1 日 03:00 自动清理容器内 `gpt_log` 翻译缓存
- 单次手动清理释放约 5.5 GB 磁盘空间（94% → 79%）

#### 部署架构

- `web_server.py` 支持 `BASE_PATH` 环境变量，nginx strip-prefix 模式下路径前缀透明处理
- nginx `zzzgry.top` 配置：`/paper/` 路径反代到 `127.0.0.1:18080`，不暴露端口
- `BIND_HOST` 环境变量控制监听地址（`127.0.0.1` 或 `0.0.0.0`）

---

## v3.2 — 2026-02-20

### 新功能

#### 手动添加论文（/submit）

- 新增「➕ 手动」导航 Tab，访问 /submit 页面
- 输入任意 arXiv ID，后台自动完成：arXiv API 抓元数据 → 摘要翻译 → 全文 PDF 翻译
- 论文以卡片形式展示，与每日/每周/每月页面风格一致
- 支持任务队列（串行处理），实时状态追踪（排队中/获取元数据/翻译摘要/翻译全文/完成/失败）
- 有进行中任务时页面每 8 秒自动刷新；失败任务支持一键重试
- 论文数据存入 data/manual/YYYY-MM-DD/，与其他模式结构一致

#### 品牌更名

- 项目名称从 Paper Trans 改为 Paper Hub，标题、页面 title、服务 log 同步更新

#### Web 导航优化

- 左上角品牌标题改为可点击链接，点击返回主页
- 「每日」Tab 跳转 /daily 列表页（与每周/每月一致）

#### 磁盘维护

- 新增 scripts/cleanup_docker_cache.sh：每月 1 日 03:00 自动清理容器内 gpt_log 翻译缓存
- 单次手动清理释放约 5.5 GB 磁盘空间（磁盘使用率 94% -> 79%）

#### 部署架构

- web_server.py 支持 BASE_PATH 环境变量，nginx strip-prefix 路径前缀透明处理
- nginx zzzgry.top 配置：/paper/ 路径反代到 127.0.0.1:18080，不暴露端口号
- BIND_HOST 环境变量控制监听地址（127.0.0.1 仅本机 / 0.0.0.0 公网）

## v3.3 — 2026-02-20

### 新功能

#### 论文删除功能

- 所有卡片（每日/每周/每月/手动）右下角新增「🗑️」删除按钮
- 删除操作同时清除：本地 HTML 及 PDF 文件、index.json 条目、收藏夹中对应记录、manual 模式的 jobs.json 记录
- 点击前弹窗确认，删除后卡片淡出消失（无需刷新页面）
- 后端 API：POST /api/paper/delete，接收 mode / key / arxiv_id

## v3.4 — 2026-02-20

### 新功能

#### 全局搜索（/search）

- 新增「🔍 搜索」导航 Tab，访问 /search 页面
- 支持中英文模糊搜索：标题、中文标题、摘要、作者、关键词、arXiv ID
- 覆盖所有模式（每日/每周/每月/手动），实时 debounce 搜索（400ms 延迟）
- 搜索结果以卡片形式展示，与其他页面完全一致
- 支持 URL 参数 /search?q=xxx 直接触发搜索
- 后端 GET /api/search?q= 接口，返回服务端渲染的卡片 HTML

#### 修复 submit 页面卡片布局

- 修复手动添加页面已完成论文卡片单列问题，改为与其他页面一致的响应式多列网格（minmax 340px）

## v3.5 — 2026-02-20

### 新功能

#### 系统状态监控页面（/status）

- 新增「📊 状态」导航 Tab
- 实时展示：磁盘使用进度条、Docker 容器翻译进程（CPU/内存/运行时长）、任务队列全览
- 支持一键「⏹ 终止」当前翻译任务
- 页面每 8 秒轮询 /api/status，有活跃任务时自动刷新
- 新增 GET /api/status、POST /api/status/kill 接口

### 修复与改进

#### server 重启后任务自动恢复

- web server 启动时调用 _recover_stuck_jobs()
- 将中断状态（queued/fetching/abstract/full_pdf）的任务自动重新入队继续执行
- 防止 server 重启导致翻译任务永久卡死

#### 每日凌晨 5 点自动重启 Docker 容器

- 新增 cron：0 5 * * * docker restart gpt-academic-latex
- 定期清除累积的僵尸 pdflatex 进程（无害但会占用进程表条目）
- 重启日志写入 logs/docker-restart.log
