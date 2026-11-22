# 外部做法与第一性原理：别的领域怎么给「看不见的东西」下定义（outside）

> 层级：研究。2026-11-22，agent team「概念的属性」成员 outside。本文件给本组成员和写 final_report 时用。本文件中所有项目内路径均相对 repo root。
> 临时说法沿用概念研究（`docs/research/2026-11-19_concept-definition/final_report.md` 开头）：**概念**、**读法**、**痕迹**都未进词表；**辅证**是 11-21 会话给用户那句话起的名（`evidence.md` 先用几句话说清），也未进词表。
> 来源标注：**读原文**＝我或抓取代理打开了全文，引文逐字；**读摘要**＝只读到摘要原文（多数经 Europe PMC 接口）；**转述**＝只见检索摘要或二手材料，原文没打开。凡下结论处都标了用的是哪一种。
> 本机访问不到 NCBI（PMC、PubMed 握手失败）和多数出版社（403），医学标准的全文大多只能读摘要或转述；能读到全文的是 DLB 2017、WHO ICD-11 CDDR、法学与专家系统的几篇、技术分析的几页、两份 LLM 论文。没有写脚本，下载物只在 scratchpad，不进仓库。

## 先用几句话说清

**做了什么。** 查了八个领域怎么给「靠几种可见迹象去认的、看不见的东西」写定义：医学诊断与分类标准、精神科的 DSM 与 ICD-11、认知科学的概念理论、法律的多因素检验、专家系统的证据合成、技术分析的形态识别、医学术语库与编码手册，以及 LLM 照定义做判断的研究。每种做法都按同一组问题看：它给一条迹象定了哪些属性，为什么定，用下来出了什么毛病，稳定靠什么保证。最后拿用户这次说的四句话去对：必须伴随下跌、涨幅过大有利于确认但不足以确认、量法和时间口径、暂缓的分歧。

**说明了什么。**
- **各领域反复出现的，其实只有三样东西。**
  - 一是每条迹象对这个东西起什么作用，用一个很小的封闭词表来标：必须有、单独就够、单独不够但能帮、排除。
  - 二是每条迹象怎么量，量法写在那一条上，不写在整个定义上。
  - 三是时间：要持续多久、谁先谁后、什么时候才算确认。

  其余的属性，比如权重、扣分抵消、把握程度分档，只在有大样本、有金标准的领域出现。
- **用户那四句话，在医学标准里都有现成的位置。** 2017 年路易体痴呆标准对得最齐：
  - 「必须有」（essential）；
  - 「核心」（core）；
  - 「辅助」（supportive，原文说它缺乏诊断特异性，持续出现或几样一起出现时才更说明问题）；
  - 「较不可能」（less likely，另有原因能解释时）。

  值得注意的是，它里面「单独不够」有两种。辅助项不进判定规则，只当路标。指示性标志物单独只够判「可能」，和一个核心特征合起来就够判「很可能」，等于把门槛从两个核心降到一个。用户「涨幅过大有利于确认，但不足以确认」两种读法都说得通，还没选是哪一种。这正是辅证语义没定的那个分叉（critic A2）。
- **外部最成熟的做法是「结构管角色和栏目，内容用自然语言写」，精确门槛另放一层。** ICD-11 精神障碍指南每个病都用同一组栏目，栏目里写的是自然语言，并且明说要避免人为的精确，比如硬性的症状条数和天数。需要可复现的研究场合，另做一套结构化访谈去补上精确门槛，例如把「若干」改成「至少三个」。技术分析里，Bulkowski 的识别要点用文字写，学术界的形式化版本另定了 1.5% 这类容差。本项目里，用户原话和 app 里的 where 正好是这两层。
- **结构能让人和人之间读得更一致，但有代价，也不是唯一办法。** DSM-III 加了明确条目之后，医生之间的一致程度明显上升。可 DSM-5 照样有一批病一致性不及格；PTSD 的「N 条中满足 M 条」能凑出 636,120 种组合，同一个诊断下的病人可以几乎不相像。ICD-11 用的是「固定栏目加灵活措辞」，一致性也达到了中等到几乎完全一致。两边研究设计不同，数不能直接比。
- **加权打分在外部也只在特定条件下成立。**
  - 狼疮分类标准的整数权重，是拿 1,001 例病人推导、再到另一批 1,270 例上验证出来的。类风湿也用计分，队列规模我没读到。
  - MYCIN 的作者事后承认，确定性因子那一套只是启发式；证据之间有关联时会被重复计算；专家用不着超过四五档的强度。
  - 等权模型往往不输精心调过的权重。

  这些都和项目已判死打分制的理由一致。
- **「特征」同理，但只有一半。** 医学里，量法和「什么不算」写在每条迹象自己身上，角色不写在迹象身上：同一个帕金森样表现，对帕金森病是必须有，对路易体痴呆只是核心特征之一。所以角色是「迹象 ↔ 它被拿去认的东西」之间的关系。这和项目把级放在 mapping（pattern 层）而不放在特征上是同一个道理。特征要的是样子、量法、什么不算（配带判定的反例）、例子；只有当特征自己的定义是几样东西的组合时（如底部平稳「三条都要」），才用得上「都要 / 有一种就算」。

**不说明什么。**
- 外部做法能说明「别人这样做、为什么、吃过什么亏」，不能说明本项目这样做就对。本项目只有一位用户、一个概念正例（派发）、一个 pattern，外部那些靠大样本才成立的做法（权重、分档）在这里没有成立条件。
- LLM 方面没找到可信来源，直接比较「结构化定义 vs 自由文本定义」对前沿模型一致性的影响。找到的是相邻证据：输入格式本身会让结果大幅波动；小模型照编码手册判断时，常不理会排除条款、偏向标签名字本来的意思。
- 医学标准的细节规则，比如扣分抵消的条数、低风险人群的门槛，多数是转述，没读到原文。

---

## 1. 各领域做法

### 1.1 医学诊断与分类标准

| 标准 | 设了哪些维度 | 出处与标注 |
|---|---|---|
| 路易体痴呆（DLB）第四版共识 2017 | **必须有**（essential：痴呆）、**核心临床特征**、**辅助临床特征**、**指示性生物标志物**、**辅助性生物标志物**、**较不可能**的情形；结论分「很可能 / 可能」两档 | 读原文：McKeith et al., Neurology 2017;89:88–100（[DOI](https://doi.org/10.1212/WNL.0000000000004058)，开放获取，全文经 UCL 机构库取得） |
| 帕金森病 MDS 标准 2015 | **核心特征**（帕金森综合征，并附「明确的界定说明」）、**绝对排除**、**红旗**（须由辅助标准抵消）、**辅助标准**；两档把握：临床确诊 / 很可能 | 读摘要：Postuma et al., Mov Disord 2015（[Europe PMC](https://europepmc.org/article/MED/26474316)）；抵消的具体条数为转述（检索摘要：1 面红旗要 1 条辅助、2 面要 2 条、超过 2 面不行；2018 早期帕金森病版把红旗改成了绝对排除） |
| 风湿热 Jones 标准 2015 修订 | **前提**（先前有链球菌感染的证据，必须有）、**主要**、**次要**表现；组合规则「2 主」或「1 主 + 2 次」；按人群风险分两套表现与门槛 | 读摘要：Gewitz et al., Circulation 2015（[Europe PMC](https://europepmc.org/article/MED/25908771)，摘要说这次修订「defining high-risk populations, recognizing variability in clinical presentation」）；前提、组合规则、门槛数值为转述（检索摘要；低风险人群发热 ≥38.5 °C、血沉 ≥60，中高风险人群 ≥38 °C、≥30，两份二手表在中高风险的发热门槛上不一致） |
| 系统性红斑狼疮 EULAR/ACR 2019 | **准入条件**（ANA 阳性至少一次，必须）、7 个临床 + 3 个免疫学领域的**加权条目**（2～10 分）、≥10 分归类；通用**归因规则**：另有更可能的解释时这条不计 | 读摘要：Aringer et al., Arthritis Rheumatol 2019（[Europe PMC](https://europepmc.org/article/MED/31385462)）；归因规则为转述（检索摘要，多篇二手文献一致） |
| 类风湿关节炎 ACR/EULAR 2010 | **准入**（至少一个关节确有滑膜炎）、**排除**（没有更能解释滑膜炎的其他诊断）、四个计分领域（关节、血清学、急性期反应、病程）、≥6/10 | 读摘要：Aletaha et al., Ann Rheum Dis 2010（[Europe PMC](https://europepmc.org/article/MED/20699241)） |

**为什么这样设。**
- DLB 共识直接写了分角色的依据：「Clinical signs and symptoms are weighted as core or supportive, and biomarkers as indicative or supportive, based upon their diagnostic specificity and the volume of good-quality evidence available.」角色按「这条迹象有多专属于这个病」和「证据有多少」来分。
- 辅助项为什么还要列：「Although carrying less diagnostic weight, supportive items are often valuable in clinical decision-making, acting as signposts to or adding evidence for a DLB diagnosis.」以及「Although lacking diagnostic specificity, such symptoms may indicate DLB in a patient with dementia, particularly when they persist over time or if several occur in combination.」（读原文）
- **「单独不够」分两种，判定规则里待遇不同**（读原文，诊断框）：
  - 辅助项（supportive）不出现在「很可能 / 可能」的规则里。
  - 指示性标志物（indicative）出现在规则里。「Only one core clinical feature is present, but with one or more indicative biomarkers」就够很可能。单独出现只够可能：「One or more indicative biomarkers is present but there are no core clinical features」。还有一句「Probable DLB should not be diagnosed on the basis of biomarkers alone」。
  - 前一种只给人看，后一种把门槛从两个核心降到一个核心。
- MDS 标准的目的写在摘要里：「the criteria aim to systematize the diagnostic process, to make it reproducible across centers and applicable by clinicians with less expertise」（读摘要）。也就是说，结构是为了让不同的人、经验少的人读出同一个结论。

**用下来的毛病。**
- **角色会跨版本被重新分配。** DLB 2017：「The previous category of suggestive features is no longer used and those items … have been reassigned in the new scheme.」改的原因（二手新闻转述原作者）是旧版「difficult to apply and often missed cases」（[Alzforum](https://alzforum.org/node/842506)，读原文，二手）。MDS 另有一份 2018 年的早期帕金森病标准，为求专属把红旗改成了绝对排除（转述，只见一条检索摘要）。没有材料说 2015 通用标准的抵消机制被撤。
- **分类标准 ≠ 诊断标准。** 分类标准为研究挑出一批同质病人，宁可漏掉不典型的；拿它给单个病人下诊断是误用（Aletaha, Ogdie, Aggarwal et al., Arthritis Care Res 2015, [DOI](https://doi.org/10.1002/acr.22583)，转述）。加权打分都出现在分类标准一侧。
- **同一条迹象的门槛随人群变。** Jones 按人群风险给两套门槛（转述），低风险人群求专属，中高风险人群求不漏。

**稳定靠什么。** 带年份的整版修订（Jones 1944 → 1992 → 2015；RA 1987 → 2010；SLE 1997 / 2012 → 2019）；每条编号、固定措辞；新版拿推导队列和验证队列对照专家诊断，报出敏感度、特异度。SLE 2019 推导队列 1,001 例，验证队列 1,270 例，敏感度 96.1%、特异度 93.4%（读摘要）。RA 2010 换版的原因是旧版「lack of sensitivity in early disease」（读摘要）。

### 1.2 精神科：DSM 与 ICD-11（结构化与自然语言的一次大规模对照）

- **DSM-III（1980）引入明确条目，是为了一致性。** DSM-III 现场试验：「The interrater agreement for major diagnostic categories in studies using DSM-I and DSM-II was usually only fair or poor」，DSM-III 分开面谈时 axis I 的 kappa 为 .66。作者把提高归于「the systematic description of the various disorders, and the inclusion of diagnostic criteria」（Spitzer et al. 1979，[Europe PMC](https://europepmc.org/article/MED/443467)，读摘要）。
- **写法是「N 条中满足 M 条」加必须项和排除。** 例：抑郁发作要九条症状里五条以上，其中必须有情绪低落或兴趣减退之一，不能归因于物质或其他躯体疾病（转述，二手表格）。
- **毛病一：组合爆炸，同名不同质。** PTSD 的条目，DSM-IV 能凑出 79,794 种症状组合，DSM-5 扩成 636,120 种；作者把它归为 DSM 分类方法本身的内在逻辑问题（Galatzer-Levy & Bryant 2013，[Europe PMC](https://europepmc.org/article/MED/26173229)，读摘要）。
- **毛病二：条目被当成真相，临床观察退化。** 「Although the original creators realized that DSM represented a "best effort" rather than a definitive "ground truth," DSM began to be given total authority」（Andreasen 2007，[Europe PMC](https://europepmc.org/article/MED/17158191)，读摘要）。Kendell & Jablensky 2003 区分了「效度」和「有用」：多数诊断没被证明是有天然边界的实体，但作为工作概念很有用（[Europe PMC](https://europepmc.org/article/MED/12505793)，读摘要）。
- **毛病三：有了条目也不保证一致。** DSM-5 现场试验（重测设计）中，可报告的 23 个诊断里，6 个 kappa 落在「questionable」（0.20–0.39），3 个「unacceptable」（<0.20）（Regier et al. 2013，[Europe PMC](https://europepmc.org/article/MED/23111466)，读摘要）。
- **ICD-11 CDDR（2024）有意走另一条路：固定栏目 + 灵活措辞。**（WHO，[出版页](https://www.who.int/publications/i/item/9789240077263)；全文 PDF 经 [drugsandalcohol.ie 镜像](https://www.drugsandalcohol.ie/41519) 取得，读原文）
  - 栏目固定。每个主要类别都用同一组标题：Essential (required) features / Additional clinical features / Boundary with normality (threshold) / Course features / Developmental presentations / Culture-related features / Sex- and/or gender-related features / Boundaries with other disorders and conditions (differential diagnosis)。原文说这是相对 ICD-10 的「major improvement」，即「consistency of structure and information across major categories」（Introduction 第 21 页）。
  - 栏目可以空着。「If a particular heading … is not provided for a specific disorder, this is because insufficient evidence was identified」（第 21～22 页）。
  - 必须有的特征不写死数字。「artificial precision in diagnostic requirements, such as using exact counts of required symptoms and specific duration requirements as diagnostic cutoffs has generally been avoided unless these have been well established」（第 22 页）。
  - 必须有的特征分两种。「those that must be present … and those that require a consideration of whether the symptoms may be better explained by other mental disorders」（第 23 页）。
  - 「补充特征」相当于辅证：「not diagnostically determinative but are associated with the disorder frequently enough that they can help the clinician to recognize variations」（第 22 页）。
  - 「与正常的分界」专门写「typical false-positives」，即像这个病、其实不算的情形（第 22 页）。
  - 用户调查：临床工作者「overwhelmingly preferred more flexible guidance … compared to a strict criteria-based approach」（第 5～6 页）。
  - **两层分工写在原文里。** 研究场合需要可复现时另用结构化访谈 SCII-11，它「operationalized the CDDR … by substituting more precise diagnostic thresholds」。例子：惊恐发作「several」症状被改成「at least three」（第 13 页）。ICD-10 时代也有同样的两层：临床指南 CDDG 加研究用的 DCR，后者「fully operationalized」，「almost no research using the ICD-10 DCR appears to have been published」（第 13 页）。
- **ICD-11 的一致性。** 13 国 1,806 名病人，联合评定设计，kappa 0.45～0.88，「superior to that previously reported for equivalent ICD-10 guidelines」（Reed et al. 2018，[Europe PMC](https://europepmc.org/article/MED/29856568)，读摘要）。注意：这是两位医生看同一份临床信息，DSM-5 是分开面谈的重测，两组数不能直接比。
- **稳定靠什么。**
  - DSM：编号条目、整版修订（III → 5），每版用现场试验的 kappa 当体检。kappa 量的是「医生之间读成同一个结论」，不是「读对」。
  - ICD-11：
    - 各类别用同一组栏目；
    - 现场研究；
    - 需要可复现的场合另配结构化访谈 SCII-11，把精确门槛放在那里。

### 1.3 概念理论

（Stanford Encyclopedia of Philosophy, [Concepts](https://plato.stanford.edu/entries/concepts/)，2019 修订版，读原文）

- **经典定义（充分必要条件）。** 概念由「necessary and sufficient conditions」组成。毛病：「there are too few examples of successful definitional analyses」，以及典型性效应（同类成员有的更「像」）。
- **原型 / 家族相似。** 「something falls under C just in case it satisfies a sufficient number of properties encoded by C's constituents」，即「满足足够多条就算」，没有哪条必须有。毛病：组合概念会冒出原型里没有的性质，原型不好组合。
- **理论论 / 本质主义。** 概念嵌在解释性理论里，看重的是「hidden properties」。毛病：不同的人很难拥有「同一个」概念。
- **因果模型理论。** 人把类别表示成连接各特征的概率因果机制，「classify objects by evaluating whether they were likely to have been generated by those mechanisms」（Rehder 2003，[Europe PMC](https://europepmc.org/article/MED/14622052)，读摘要）。这和本项目「概念 = 看不见的原因 + 它留下的痕迹」是同一种结构。
- **因果地位效应。** 「a cause feature is judged to be more central than its effect feature in categorization」，缺了最上游原因的样本被判属于这一类的可能最低（Ahn et al. 2000，[Europe PMC](https://europepmc.org/article/MED/11121260)，读摘要）。

对本项目的含义（推断）：一条迹象相对那个原因有**位置**，或在原因之前（让原因更可能发生的前提），或在原因之后（原因留下的结果）。「涨幅过大」在前（涨得多才有钱可赚），「下跌吃掉涨幅」在后。

票 01 过程稿里，会话把「涨幅过大」读成派发的前提，**因而不列进清单**，相当于当成和认定无关（`.scratch/feedback-atom-concept/scripts/01-draft-v1.md`「会话的另两处取舍」）。用户补了一句「有利于确认」。这是把在前的那条**看轻**了，方向和因果地位效应相反，所以那个效应解释不了这次读错（critic O1 指正，原稿写反了）。

能用的教训在别处：「痕迹 = 原因留下的结果」这个框，会把在前的迹象一律挡在外面。外部把在前的迹象也当证据用：
- 必须项，如 Jones 的先前感染；
- 典型样子，如 Bulkowski 的「之前是上升趋势」。

会话照「前提 → 不是痕迹 → 无关」推下来，就掉进了这个坑。

### 1.4 法律：多因素检验与「规则 vs 标准」

- **列因素、不要求全有、整体权衡。**
  - 美国版权法合理使用：「the factors to be considered shall include」四项（17 U.S.C. § 107，[LII](https://www.law.cornell.edu/uscode/text/17/107)，读原文）。
  - 最高法院：「Nor may the four statutory factors be treated in isolation … All are to be explored, and the results weighed together」，「The task is not to be simplified with bright-line rules」（Campbell v. Acuff-Rose, 510 U.S. 569，[LII](https://www.law.cornell.edu/supremecourt/text/510/569)，读原文）。
  - 这里没有必须项，也没有权重，像原型理论。
- **毛病：少数因素说了算，其余被「顺势填平」。** 商标混淆的多因素检验，331 份判决：「A few factors prove to be decisive; the rest are at best redundant and at worst irrelevant. Judges tend to "stampede" these remaining factors to conform to the test outcome」（Beebe, 94 Calif. L. Rev. 1581 (2006)，[PDF](https://ipwatchdog.com/wp-content/uploads/2024/01/Beebe-article.pdf)，读原文）。也就是说，列了一张不分角色的因素表，实际判断仍由一两条决定，剩下的事后被说成同向。
- **规则 vs 标准的代价账。** 「Rules typically are more costly than standards to create, whereas standards tend to be more costly for individuals to interpret … and for an adjudicator to apply」；而且「when frequency is low, a standard tends to be preferable」（Kaplow, 42 Duke L.J. 557 (1992)，[Harvard DASH](https://dash.harvard.edu/entities/publication/73120378-8a3d-6bd4-e053-0100007fdf3b)，读原文，摘要与第 563 页）。
  - 换成本项目的话：**一件事每次都要用，就值得事先写死；很少碰到的，留成原话、碰到再判更省。**
- **稳定靠什么。**
  - 法条文字不动；判例规定怎么用（Campbell：放在一起权衡）。
  - 但光列因素换不来各法院的一致：Beebe 发现「significant variation among the circuits in the application and outcome」（读原文）。

### 1.5 专家系统的证据合成与加权

- **MYCIN 确定性因子。**（Buchanan & Shortliffe 1984，[全书免费](https://www.shortliffe.net/Buchanan-Shortliffe-1984/MYCIN%20Book.htm)，第 36 章读原文）
  - 作者事后承认：「the CF model must be viewed as a set of heuristics for combining uncertainty and utility, and not as a calculus for confirmation theory」。
  - 强度档位：「experts did not have to use more than four or five degrees of evidential strength, even though we provided a continuous scale from 0 to 1」。
  - 相关证据会被重复计算：「introducing redundant data and inference rules is at odds with the independence assumptions of the CF model … nothing inside the system prevents it from using the dependent information multiple times」。补救之一是「cluster dependent pieces of evidence in single rules as much as possible」，即**有关联的几样合成一条**。
- **数学上的批评。** 原始定义与 MYCIN 的合并函数不一致，要成立就得「evidence must be conditionally independent given the hypothesis and its negation」，且「assumptions implicit in the model are rarely true in practical applications」（Heckerman 1986，[arXiv](https://arxiv.org/abs/1304.3419)，读摘要）。
- **INTERNIST-1。** 知识库很大，但「not sufficiently reliable for clinical applications」。缺陷之一是「inability to reason anatomically or temporally」，即不会按位置和时间先后推理（Miller, Pople, Myers 1982，[Europe PMC](https://europepmc.org/article/MED/7048091)，读摘要）。
- **等权模型。** 「unit (i.e., equal) weighting is quite robust」。引 Dawes & Corrigan：「the whole trick is to know what variables to look at and then know how to add」（Dawes 1979，Am Psychol 34:571，[CMU PDF](https://www.cmu.edu/dietrich/sds/docs/dawes/the-robust-beauty-of-improper-linear-models-in-decision-making.pdf)，读原文）。
- **稳定靠什么。**
  - MYCIN 靠录入知识时人工查重叠和包含的规则（第 36 章所列补救 a～d），不靠 CF 这套形式本身。
  - Dawes 说明，固定的等权本身就稳：「linear models are robust over deviations from optimal weighting」。

### 1.6 技术分析的形态识别

- **Bulkowski 的识别要点。**（[头肩顶](https://www.thepatternsite.com/hst.html)、[形态复习](https://thepatternsite.com/PatternReview4.html)，读原文）
  - 表格两列：Characteristic（属性名）+ Discussion（文字说明）。
  - 头肩顶的属性：Price trend「Upward leading to the pattern」（之前的趋势，前提一类）、Shape、Symmetry、Volume「Highest on the left shoulder followed by the head」、Neckline、Confirmation「The pattern confirms as a valid one when price closes below an up-sloping neckline」。
  - 宽容条款：「Allow variations in shape, distance, and price」「don't toss out a head-and-shoulders with high right shoulder volume」。成交量是典型样子，不是必须。
  - **「确认」单列成一个属性**：价格收破颈线之前，形态还不算成立。这和用户「04-16 没认出派发是正常的，因为还没有发生」（`01-draft-v1.md` 11-21「用户定 IZM」一节）是同一个规矩。
- **学术形式化（Lo, Mamaysky, Wang 2000）。**（[NBER w7613](https://www.nber.org/papers/w7613)，PDF 读原文）
  - 动机：「the presence of geometric shapes in historical price charts is often in the eyes of the beholder」。
  - 把头肩顶写成五个相邻极值的条件，两肩、两底各「within 1.5 percent of their average」。Bulkowski 文字里的趋势、成交量、确认都没进定义，成交量另作条件变量。
  - 单列「检测滞后 d」，保证「we do not use any forward information」。
  - 和人的判断对照只有一句：「Casual inspection by several professional technical analysts … this is merely anecdotal evidence」。
  - 这是「文字定义 → 形式定义」的一个外部实例：形式化时丢掉了一半属性，补了一个任意容差，单独写了不看未来的规矩，对齐只靠专家粗看。
- **Wyckoff 的「派发」。**（StockCharts ChartSchool，[The Wyckoff Method: A Tutorial](https://chartschool.stockcharts.com/table-of-contents/market-analysis/wyckoff-analysis-articles/the-wyckoff-method-a-tutorial)，读原文，二手教材）
  - 用「Composite Man」这个假想的幕后主体来解释价格。这是外部一个现成的「看不见的原因」写法。
  - 派发写成一串**有先后的事件**（PSY、BC、AR、ST、SOW、UTAD、LPSY），并写明不是每样都必须有：「a UTAD is not a required structural element」「Often demand is so weak … that price does not reach the level of the BC」。
  - 同一个词「派发」在外部的背景意思是「高位一段多事件的交易区间」，和本项目清单里「冲高后几天吃掉大半」不是一回事。这一点和 1.8 的「LLM 偏向标签本来的意思」有关。
- **稳定靠什么。**
  - Bulkowski 靠固定的属性表加大样本统计（页面称基于 2,800 多次形态），表随统计更新（转述，检索摘要称最后更新于 2020）。
  - Lo 等靠写死的算法，完全可复现，但和人的判断只做了粗看对照。
  - Wyckoff 未查。

### 1.7 术语库与编码手册

- **SNOMED CT。**（[编辑指南](https://docs.snomed.org/education/snomed-ct-education-editorial-guide/readme/authoring/general-modeling/sufficiently-defined-vs-primitive-concept)、[发布规范 2.3.2](https://docs.snomed.org/snomed-ct-specifications/snomed-ct-release-file-specification/logical-model/2.3-concept-definitions/2.3.2-necessary-conditions-and-sufficient-definitions)、术语表，读原文）
  - 区分「necessary condition」（「always true for that concept and its subtypes」）和「sufficient definition」（「distinguishes a concept … from other concepts」）。没有充分定义的叫 **primitive**：只写了必须有什么，写不出够了就算的条件。
  - 停用的概念不删：「Inactive concepts may still be present in past records … but should no longer be added to newly created records」，用历史关联表把旧概念连到「the same, similar or a possible meaning」的新概念。
  - 「标识符永不复用」「意思改了必须停用另起」这两条，我没在读到的页面里找到原文，未核实。
- **编码手册（人与 LLM 共用）。** Halterman & Keith 提出的半结构格式（[arXiv 2407.10747v2](https://arxiv.org/html/2407.10747v2)，读原文）是：Label、Label Definition、Clarification & Negative Clarification、Positive & Negative Examples，加一句输出提醒。也就是名字、定义、补充说明与「什么不算」、正例与反例。MacQueen et al. 1998 的经典编码手册格式（[DOI](https://doi.org/10.1177/1525822X980100020301)）常被转述为「代码名、简短定义、完整定义、何时用、何时不用、例子」，原文没打开，转述。

### 1.8 LLM 照定义做判断

- **小模型照编码手册判断时不太守规矩。**（Halterman & Keith，读原文）
  - 「current open-weight LLMs have limitations in following codebooks zero-shot」。
  - 排除条款测试表现差：「The models perform poorly on Test V, providing evidence that LLMs are not following specific codebook operationalizations」。
  - 把标签换成无意义词或互换后表现变差，说明模型「relying on the semantic content of the labels themselves」。作者提醒：「if their constructs in their codebooks deviate too far from the background concepts an LLM has learned during pretraining, the zero-shot results may have systematic errors」。
  - 改成半结构格式后，6 组里 3 组明显变好，区间不重叠：BFRS / Mistral-7B 0.44 → 0.53、CCC / Llama-8B 0.48 → 0.61、CCC / Mistral-7B 0.51 → 0.65（加权 F1）。另 3 组在区间内，算持平：BFRS / Llama-8B 0.55 → 0.57、Manifestos / Llama-8B 0.21 → 0.19、Manifestos / Mistral-7B 0.14 → 0.15（Table 3）。
  - 去掉组成项的消融实验里，多数去掉就变差，但有一次「surprisingly better performance when dropping the class definition」。
  - 局限：模型是 Llama-8B 和 Mistral-7B 这一档，前沿模型没测。
- **格式本身会让结果大幅波动。**
  - 只改格式，LLaMA-2-13B 的准确率能差到 76 个百分点（Sclar et al. 2023，[arXiv](https://arxiv.org/abs/2310.11324)，读摘要）。
  - 纯文本、Markdown、JSON、YAML 四种输入模板下，GPT-3.5 某任务差到 40%，「larger models like GPT-4 are more robust」（He et al. 2024，[arXiv](https://arxiv.org/abs/2411.10541)，读摘要）。
  - 同一输入重复跑也会变：「even minor wording alterations in prompts or repeating the identical input can lead to varying outputs」，建议多次合并（Reiss 2023，[arXiv](https://arxiv.org/abs/2304.11085)，读摘要）。
- **没找到的。** 没找到可信来源直接比较「同一个定义写成结构化字段 vs 写成自由文本」对前沿模型判断一致性的影响。上面的研究只能说明：格式要固定（不管哪种）；排除条款要拿例子测；名字本身会拉偏。

---

## 2. 对照表：每种做法设了哪些维度

✓ 有；△ 有但较弱或只在部分条目；— 没有；未核实 / 未查 = 第 1 节没有出处，不作依据。「不算 / 另有原因」一列混了三种东西：硬排除规则（MDS 绝对排除）、逐条归因（SLE「另有更可能的解释不计」、DLB less likely）、描述性的误报与反例（ICD-11 分界、编码手册反例）。第 3 节分开谈。

| 做法 | 必须有 | 单独就够 | 计入凑数 / 权重 | 单独不够但能帮（辅证） | 不算 / 另有原因 | 量法写在条目上 | 时间（持续 / 先后 / 确认） | 把握分档 | 例子 | 后果与定义分开 |
|---|---|---|---|---|---|---|---|---|---|---|
| DLB 2017 | ✓ essential | — | △ 两核心；指示性标志物降门槛 | ✓ supportive（不进规则） | ✓ less likely | ✓ | ✓ 一年规则、先后 | ✓ 很可能 / 可能 | — | △ 同篇另节 |
| MDS 帕金森 2015 | ✓ 核心 | — | ✓ 抵消计数（转述） | ✓ supportive | ✓ 绝对排除 + 红旗 | ✓ | 未核实 | ✓ | — | 未核实 |
| Jones 2015 | ✓ 前提（转述） | — | ✓ 2 主 / 1 主 2 次（转述） | ✓ 次要（转述） | 未核实 | ✓ 分人群门槛（转述） | 未核实 | 未核实 | — | 未核实 |
| SLE / RA 分类 | ✓ 准入 | — | ✓ 整数权重 | （并入权重） | ✓ 归因（SLE，转述）/ 排除（RA） | 未核实 | ✓ 病程（RA） | — | — | △ 分类不作诊断（转述） |
| DSM | ✓ 必须项（转述） | — | ✓ N 中 M（转述） | — | ✓ 不能归因于（转述） | ✓ | ✓ 持续时长（转述） | — | — | 未核实 |
| ICD-11 CDDR | ✓ 必须特征 | — | 尽量不用 | ✓ 补充特征 | ✓ 分界 + 鉴别 | 刻意不精确，交给 SCII-11 | ✓ 病程栏 | — | — | ✓ 明说不是治疗指南 |
| 经典定义 | ✓ 全部 | ✓ 合起来 | — | — | — | — | — | — | — | — |
| 原型理论 | — | — | ✓ 够多就算 | （都是） | — | — | — | 典型程度 | ✓ 典型例 | — |
| 法律多因素 | — | — | 整体权衡 | （都是） | — | — | — | — | 未核实 | — |
| MYCIN | — | △ | ✓ CF 合成 | ✓ 低 CF | ✓ 负 CF | — | — | ✓ CF 值 | — | 未核实 |
| Bulkowski | △ 形状 | — | — | ✓ 成交量 | △ 未确认不算 | 文字 | ✓ 确认 | — | ✓ 图 | △ 失败率另列 |
| Lo 等形式化 | ✓ 全部条件 | ✓ | — | — | — | ✓ 1.5% | ✓ 滞后、不看未来 | — | — | — |
| Wyckoff | — | — | — | ✓ 事件可缺 | 未查 | 文字 | ✓ 阶段先后 | — | ✓ 示意图 | 未查 |
| 编码手册 | — | — | — | — | ✓ 何时不用 + 反例 | 定义里 | — | — | ✓ 正反例 | — |
| SNOMED | ✓ 必要条件 | ✓ 充分定义 | — | — | — | — | — | — | — | — |

## 3. 归纳：哪些维度反复出现

**几乎处处都有（候选必有维度）：**
1. **角色**，用一个封闭小词表标出每条迹象对这个东西起什么作用：必须有、单独就够（或够了就算的组合）、单独不够但能帮、不算 / 另有原因。凡是迹象不止一条的领域都有，区别只在用了其中几格。
2. **「不算」**：外部几乎都有，但其实是三种东西，要分开看。
   - **硬排除规则**：MDS 绝对排除、RA「没有更能解释的其他诊断」。它改判定逻辑。
   - **逐条归因**：SLE「另有更可能的解释时这条不计」、DLB「较不可能」、ICD-11「是否更能由别的病解释」。它要逐条判断。
   - **描述性的误报与反例**：ICD-11「与正常的分界」的典型误报、编码手册的反例。它只给人看，不改逻辑。

   对本项目：
   - 概念层的排除规则用户亲口说过 0 句（mapping 3 节「不算 / 排除」一行）。
   - IZM 04-16「还没有发生」的原话就是「必须伴随下跌」那一句；C16「没有猛烈大跌」也是拿有没有大跌来分。两者都是「必须」那条没满足，不是独立的一格。
   - `path2/GLOSSARY.md:141` 早已要求定义写「什么不算」。

   所以外部的一致只支持第三种：**带用户判定的反例**（mapping 0 节第 3 条的「带用户判定的例图（含反例）」）。不支持在概念里新设「不算」这个角色。原稿把它列为「本项目最缺的一格」，说过头了（critic O6、advisor 复核指正）。
3. **量法跟着条目走**：每条迹象自己带怎么量、门槛多少。门槛可以随人群或情境变（Jones）；描述层可以故意不写精确数，交给操作层（ICD-11 → SCII-11）。
4. **时间**：持续多久、谁先谁后、什么时候才算确认（DLB 一年规则；Bulkowski 的确认；Lo 等的检测滞后；DSM 持续时长）。
5. **例子**：编码手册的正反例、技术分析的图、原型理论的典型例。
6. **后果和定义分开写**：实读支持的只有 ICD-11 一处，原文明说「not a guide to patient care」（Introduction 第 3 页）。DLB 的诊断与处置在同一篇报告里，分节写。分类标准不作个人诊断用是转述，其余未核实。这一条恰好印证项目已定的「后果归 pattern」，证据其实薄，不宜当外部共识引。

**只在部分领域出现（有前提条件）：**
- **权重与计分**：只在有推导与验证队列的分类标准里（SLE 2019：1,001 例推导、1,270 例验证；MDS 摘要写明以专家临床诊断为基准）。MYCIN 式的连续强度被它的作者自己否了。
- **扣分与抵消**（红旗要辅助项抵消）：只在 MDS 帕金森 2015 见到。2018 年另出的早期帕金森病标准为求专属改成了硬排除（转述），2015 通用标准未见撤销。
- **把握分档**：医学里常见，但分档是由角色组合**推出来**的（很可能 = 两个核心，或一个核心加一个指示性标志物），不是单条迹象自带的属性。
- **「N 条中满足 M 条」**：精神科、风湿病常用，代价是组合爆炸与异质（PTSD 636,120 种）。

**用户四句话在外部的位置：**

| 用户的话（`01-draft-v1.md`） | 外部对应 | 本项目现有的词 |
|---|---|---|
| 「派发必须伴随下跌迹象」 | DLB essential、MDS 核心、Jones 前提、ICD-11 必须特征。同时带有 Bulkowski「确认」的意思：下跌出现之前不算 | 概念层无位置；pattern 层有 must（`path2/GLOSSARY.md:145`） |
| 「涨幅过大有利于确认是派发，但不足以确认是派发」 | 两种外部读法都对得上，用户还没选：① DLB supportive（「lacking diagnostic specificity」，不进判定规则，只当路标）、ICD-11 补充特征；② DLB indicative（单独只够「可能」，和一个核心合起来就够「很可能」，即降门槛）、Jones 次要表现。按因果位置属于在原因之前的一类 | 概念层无位置；pattern 层有 optional → tracked（`:184`），tracked 未实现（`evidence.md` 角色表） |
| 量法与时间口径（因果看过去；峰值钉在阶跃里、取 max(close, open)） | 量法写在条目上；不看未来是 Lo 等单列的规矩；「钉在阶跃里」是把条目绑到某一段，医学里相当于「发生在哪个部位 / 哪个阶段」 | 门槛与窗口在 where 和参数里；「只按当天及以前」已是全局规矩 |
| 单根长上影算不算、量要不要看（暂缓） | ICD-11 的做法是写进「与正常的分界」或干脆不写；Bulkowski 对成交量的处理是典型而非必须 | 无；过程稿里列为分歧 |

## 4. 对本项目的初步判断

### 4.1 维度建议

在概念研究的写法（读法 + 有一种就算的痕迹清单，`docs/research/2026-11-19_concept-definition/final_report.md` 第 4 节）上，按外部反复出现、又有用户原话撑着的程度，排了三档：

- **加：每条带角色。** 角色从封闭小词表里取，现在只有用户说出过的三格：**痕迹**（有一种就算）、**必须**、**辅证**（单独不够、能帮着认）。外部的排除一格，本项目没有用户的一手句子，不预留（同 mapping M5；见第 3 节第 2 条）。这和 mapping 0 节第 1 条「带角色的条目，不做要填满的表格」一致。外部还给了三条补充理由：
  - ICD-11 明说栏目可以空着，不强迫填。
  - 角色跨版本会被重新分配（DLB 2017 撤掉「suggestive」一格，各项改挂别的格）。所以清单里一条换角色，要当成一次增删，走四项核对（概念研究第 7 节）。原稿拿「涨幅过大」当这样一次改动的例子不对：它从没进过清单（critic O2）。
  - **辅证的语义外部有两种**：只当路标、不进判定（DLB supportive），或和弱的痕迹合起来就算（DLB indicative，等于降门槛）。用户的话还没分出是哪种，所以辅证一格先只存原话，不进 where。这和 mapping 3 节「辅证默认不改买点」、critic A2「答之前不进 where」一致。等用户答 IXHL f-pc-94、CAPR 两处开放题时，正好能分出来：「有下跌、没够线、涨幅很大」算不算派发。
- **「必须」写成清单里的一条，不改读法。** 外部的 essential 都是条目里的一条（「Essential for a diagnosis of DLB is dementia」），不写进对原因的解释。而且「必须伴随下跌」是读法本身推得出的结果：在高位卖出，价格就会下来。这样处理避开了 critic A2 提的冲突（这句是读法定下之后才说的）。
- **量法：写在用到它的那一条上，概念里只钉口径，不钉数。** 外部支持 mapping 0 节第 5 条「门槛的数不能写进概念」：
  - Jones 同一条表现在两类人群里门槛不同；
  - ICD-11 描述层故意不写精确数，交给操作层。

  概念条目里该留的，是用户说过的口径句（「峰值取阶跃内的实体顶」），加例图。
- **时间：分三样处理。**
  - 「不看未来」是全局规矩，不进概念。
  - 「下跌出现之前不算」由「必须」那一条承担，外部叫「确认」。
  - 「谁在谁之前」（痕迹都在冲高之后）属于读法里已有的先后，暂不单列。触发重看：第二个概念里，痕迹之间出现用户亲口说的先后要求（待验证）。
- **不加：** 权重和计分、扣分抵消、「N 条中满足 M 条」、把握分档、单列的「因果位置」一栏。外部这些都要推导与验证队列才立得住，MYCIN 式的连续强度还被原作者自己否掉了。本项目一位用户、13 个正样本日，没有成立条件。这和项目已有的判断一致：打分制已判死（critic A1 所引 09-07 研究，该目录在本工作区已不存在，未复核）；「至少 k 种」见概念研究第 8 节；把握程度见第 5 节。

### 4.2 结构化与自然语言怎么分工

外部最成熟的系统（ICD-11 CDDR、编码手册、Bulkowski 的表、医学标准的条目编号）收敛到同一个分工：

1. **结构只管四样**：这一条的身份（编号、不改字、停用不删）、它的角色、它属于哪个东西、它有没有例图。
   - 这几样每次读概念都要用。按 Kaplow 的账，**每次都要用的事值得事先写死**。
   - 这里的「频率」指**会话用它的次数**，不是用户说它的次数：会话每读一次概念、每认一处，都要判一次「这句话是『或』『且』还是只给人看」。所以「每条有个角色栏」是高频的，值得写死。
   - 但词表里**每个角色值**是否设，不归频率管，归「用户说出过没有、它改不改判定逻辑」（mapping 4 节的判据）。必须、辅证各只有 1 句，照样设，是因为这 1 句已在、而且读错它会改判定（critic O3 的质疑，这样分开回答）。
2. **内容用用户原话**：读法、每条痕迹的样子、辅证、口径句、带判定的反例。理由有三。
   - ICD-11 的用户调查和它的一致性结果都支持「固定栏目 + 灵活措辞」。
   - DSM 的经验是，把措辞硬化成条数和天数，换来的是组合爆炸和条目被当成真相。
   - 本项目「只用用户说出内容的话」的规矩（概念研究第 7 节「谁写」）。
3. **精确门槛放在另一层**：app 的 where 和参数，相当于 ICD-11 的 SCII-11、ICD-10 的 DCR、Lo 等的形式化。两层之间靠例子对齐：医学靠验证队列，Lo 等靠专家粗看，本项目靠例图当考题跑（mapping 5.3）。外部的教训是，这一层的门槛本质上是操作层的选择，换一把尺子就要重对（mapping 附表 A 实测同一句话两把尺子）。
4. **罕见的、没定的留成原话，碰到再判**：分歧、「疑似 / 坐实」、对立读法。外部支持的理由是 Kaplow 的「frequency is low → standard」，以及 ICD-11「证据不足就不写这一栏」。触发升格：同一类话在同一个概念上出现两次以上、且会话两次读法不一致（待验证）。
5. **角色由谁、在什么时候归**（critic O5）。外部两种做法都有，代价有比较：
   - **写定义的人事先归**：DSM、DLB、MDS、SLE 都由制定委员会事先把每条定好角色。DSM-III 由此换来一致性（kappa 上升），代价是僵硬与异质（PTSD 636,120 种组合）。
   - **读的人现场归**：法律的多因素检验由法官在个案里权衡，ICD-11 也明说允许医生「differentially weigh symptoms」。代价是 Beebe 测到的：少数因素说了算，其余被「顺势填平」以配合结论，各巡回区结果差异显著。
   - Kaplow 的说法：事先定内容的是规则，造价高、用起来便宜、可预期；事后定的是标准，反过来。
   - 外部里谁归：DLB、MDS、ICD-11 都由标准委员会事先归好，医生只照用，不改角色。ICD-11 给医生留的余地是在必须特征之内掂量轻重：「differentially weigh symptoms that are particularly severe and impairing」（第 22 页，读原文）。
   - 外部有没有比较过代价：没找到对照实验。只有三类证据：
     - DSM-III 前后对比，事先归，一致性上升；
     - Beebe 对现场权衡的实测；
     - Kaplow 的理论账。
   - 对本项目：会话现场归角色容易错（「涨幅过大」被会话当成与认定无关）。但那次错写在过程稿的明面上，用户看到就补上了。所以建议照 critic 的说法：**会话起草时归、用户看过全文时认**。这和 pattern 定义「看过改前改后全文、逐次同意」的先例一致，也不违反「不让用户写之前先分类」（11-09、11-10）：用户照常用自己的话说，分类由会话起草。起草规则（按 critic 来信修订，原稿「只从标记词归、没标记词不归」已撤）：
     - 用户的话带标记词（「必须」「不足以」「有利于」「就是」「坐实」）时，照它标。
     - 不带时，会话提议，用户看全文时认。
     - 两种都写明「会话标」，防止下一轮会话把它当成用户的决定（11-16 误记的教训）。
     - 认的方式是看改前改后全文，不单独出「这句算哪类」的选择题（critic A0 判据③）。

**对 LLM 读定义的含义**（推断，证据是 1.8 的相邻研究）：
- 格式要固定。哪种格式不要紧，要紧的是每次一样。
- 排除类的话不能只靠文字。小模型最容易忽略排除条款，所以用户说过的「这里不算」要以带判定的反例存，并且进考题。
- 名字会拉偏。「派发」在外部有现成的背景意思（Wyckoff 的多事件交易区间），会话读概念时应以清单为准、不以名字为准。这一条交给起名票：越常用的名字，背景意思越强。

### 4.3 「特征」是否同理

- **同理的一半：每条自己的属性。** 医学里，单个体征的定义带样子、量法（「bradykinesia (defined as slowness of movement and decrement in amplitude or speed)」）、什么不算（RBD「If there is any doubt … polysomnography (PSG) requested」），读原文。特征同样需要：样子、口径句、什么不算、例子。`path2/GLOSSARY.md:141` 已规定定义要说「什么算、什么不算」。外部支持的是给它配上带判定的反例，不是另设一个角色。
- **不同理的一半：角色不属于特征本身。** 同一个体征在不同疾病里角色不同：帕金森样表现对帕金森病是核心、必须有（MDS，读摘要），对 DLB 是四个核心特征之一，在「DLB 较不可能」里还出现在第 b 条（DLB，读原文）。所以角色是「这条迹象 ↔ 拿它去认的东西」之间的关系。
  - 对概念：角色是痕迹相对那个原因的关系，写在概念里。
  - 对 pattern：级是特征和概念相对 pattern 的关系，写在 mapping 里（`:145`）。
  - 两层用的是**同一种形状的小词表**。这就是用户列的四个词看起来像 pattern 层词汇的原因（critic A1）。外部对应的是：诊断标准管「这些迹象怎么认出这个病」，治疗与分级指南管「认出来之后怎么办」。
- **特征自己的定义是组合时**（底部平稳「三条都要」），用得上「都要 / 有一种就算」。这是同一个角色词表里的两格，不需要另设。

### 4.4 与已定决定的冲突（交 critic）

1. **把握程度。** 外部医学普遍分档，而且是由角色组合推出来的。本项目已定「概念不带把握程度，照写原话」（概念研究第 5 节；11-18 研究第 4 节说做成档位就成了选择题）。
   - 若角色记了下来，「只有辅证、没有痕迹」这一种组合天然就是「疑似」，可以推出来、不用问用户。
   - 我的判断：现在不做。用户的「疑似 → 坐实」只有 GOVX 一处（N06 → N07），而且是随时间累积证据的过程，不是一个静态档位。
   - 触发重看：同一个概念上，用户在两处以上用同一类组合说了「疑似」（待验证）。
2. **「有一种就算」与外部的差异。** 外部很少让单条迹象单独就够：DLB「很可能」要两个核心（或一个核心加一个指示性标志物），MDS 临床确诊要两条辅助且无红旗（转述）。本项目清单里每条痕迹都被宣布为单独就够。
   - 这有用户原话撑着：「那么就是派发」「坐实派发」，带标记词的 3 句（`evidence.md` 6 节第 1 条）。
   - 外部的提醒是：新加一种样子时，要问的不只是「算不算派发」，还有「单独就够，还是只算辅证」。这一问可以并进四项核对的第 1 项。
3. **「减分项」。** 外部有（MDS 2015 红旗与抵消）。2018 年另出的早期帕金森病标准改成了硬排除（转述），2015 通用标准未见撤销。本项目 0 句（critic A1），外部不构成要加的理由。

### 4.5 每样结构当初防什么错，本项目有没有这个错（critic O4、critic 来信第 1 问）

本项目的条件：一位用户；每轮新开的会话轮流读同一份定义；概念正例只有派发一个，用户在约 8 处下过判断。

critic 的猜测成立。MDS 摘要写明标准要「reproducible across centers and applicable by clinicians with less expertise」（读摘要），对应本项目「每轮新开、没有前情的会话读同一份定义」。「大样本里拟合权重」在本项目不存在。

| 结构 | 当初防的错（出处） | 本项目有没有这个错 |
|---|---|---|
| 角色词表（必须 / 单独就够 / 辅助 / 排除） | 不同医生、经验少的医生读同一份标准读出不同结论：DSM-I / II 一致性「only fair or poor」（Spitzer 1979，读摘要）；MDS 求「reproducible across centers」；DLB 旧版「difficult to apply and often missed cases」（Alzforum，二手） | **有**。每轮新会话就是「经验少的读者」。实例两次，都是会话现场归错：「涨幅过大」被说成前提、不列清单，等于和认定无关；「几天之内」的描述被当成门槛（mapping 2 节）。列表符号同形异义（底部平稳「都要」、派发「有一种就算」）是潜在的错，未见实际读错（mapping 0 节第 1 条） |
| 量法写在条目上 | 同一条表现各人量法不同，或门槛不适合某类人群：Jones 分人群门槛（转述）；MDS「Explicit instructions for defining these cardinal features」（读摘要） | **有**。峰值取法被用户纠正 3 次（evidence 角色表「量法」行），「阴跌」写了 7 次从没定义 |
| 两层分工（描述层用自然语言，操作层放精确门槛） | 描述层写死数字造成人为精确与误判（CDDR 第 22、24 页）；需要可复现时描述层又不够精确，于是另配操作层（SCII-11，第 13 页） | **有**。同一句话在 app 和手工是两把尺子，在实际用过的门槛上 10 处里各 2 处判法相反（mapping 附表 A）。这一结构不是新加的：本项目本来就是两层（原话、where），缺的是对齐办法 |
| 不算与反例 | 硬排除防「别的病也会产生同样表现」（MDS 绝对排除、RA 其他诊断）；反例防误报与读者忽略排除条款（ICD-11 typical false-positives；Halterman & Keith Test V） | **硬排除：本项目不适用**。派发独立于「必须」的排除规则 0 句（evidence 2.1、critic O6）。**反例：有**，1 处，IZM 04-16「还没有发生」，是开放题「这里不算」答案的去处 |
| 权重与凑数（N 中 M、计分） | 证据强弱不一时简单「有没有」区分不开，靠队列拟合出分数（SLE 1,001 + 1,270 例） | **本项目不适用**。正例约 14 个正样本日、用户判断约 8 处，拟合不出权重（见 4.6 Dawes 的 15～20 比 1）；用户没说过「凑够几样」（概念研究第 8 节） |
| 把握分档 | 「很可能」与「可能」被混用，研究里混进不典型病例（DLB、MDS 分档） | **本项目暂不适用**。用户的「疑似 → 坐实」是随时间累积证据的过程（GOVX 1 处），不是静态档位，会话也从没因缺档读错过（evidence 角色表「把握」行） |
| 编号、不改字、整版修订、停用不删、记每条出处 | 角色被重新分配后新旧判断不可比（DLB 2017）；停用概念要留历史关联（SNOMED）；各条证据强弱要标出来（Jones 2015 首次给各条标推荐等级与证据水平，读摘要；DLB 按好证据多少定角色，读原文） | **有**。11-16 两句会话细化被误记到用户名下（概念研究第 7 节 B1 更正）。critic A2 判「每句的来源」为证据最硬的一维 |

**读法。**
- 前三行和最后一行是本项目**真有这个错**的地方，外部结构有先例可循。
- 「不算」只剩反例一半适用。
- 「权重与凑数」「把握分档」本项目不适用。

### 4.6 小样本下反对定权重；先用自然语言记、够了再结构化（critic 来信第 3 问）

**明确反对小样本拟合权重的。**
- Dawes 1979（读原文，第 574 页）：「b weights are notoriously unstable; the ratio of observations to predictors should be as high as 15 or 20 to 1 before b weights … do better on cross-validation than do simple unit weights」，以及「Standard regression analysis cannot be used in situations where there is not a "decent" ratio of observations to predictors」。
  - 他的替代方案是等权，前提是「know what variables to look at」。
  - 本项目派发约 14 个正样本日，两个预测量就已不到 15 比 1，而且没有可拟合的数值目标（用户判断是算 / 不算）。
- MYCIN 的作者（读原文，第 36 章）：CF「do not need to be precisely set because (a) the knowledge itself is not precise」，专家用不着超过四五档。
- ICD-11 CDDR（读原文，第 22 页）：精确条数和时长一律避免，「unless these have been well established with appropriate global evidence」。这既是反对理由，也是触发条件：证据够了才量化。

**先自然语言、后结构化，及其触发条件。**
1. **判例把标准变成规则**（Kaplow，读原文，第 577 页）：「the first enforcement proceeding essentially transforms the standard into a rule … courts simply apply the precedent」。
   - 触发条件是同类事实第一次被裁决，而且这次裁决被当作先例。
   - 对本项目：用户在一处图上的裁决（如 IZM 04-16「还没有发生」），存成带判定的例图，就是这一步。mapping「带判定的例图跨 pattern 钉住意思」走的是同一条路。
2. **证据不足就不写这一栏**（ICD-11 第 21～22 页）。触发条件是证据够了。
3. **证据多了就升格**：DLB 2017「increased diagnostic weighting given to REM sleep behavior disorder and MIBG」（读摘要），即随证据积累把条目改挂到更重的角色。
4. **描述层先行、操作层按需另做**：ICD-10 CDDG 之后做 DCR，ICD-11 CDDR 之后做 SCII-11（读原文，第 13 页）。触发条件是有了需要可复现的用途（研究）。

**编码手册的迭代修订，以及我的综合。**
- 编码手册也是迭代修订的：「codebooks are developed through an iterative process that may necessitate revising codes」（转述，检索摘要，原文未打开）。
- 我对本项目的综合（推断）：自然语言条目在三种情况下升格成结构。一是用户的裁决出现（判例）。二是同一类话第二次出现，而且两次会话读法不一致（4.2 第 4 条）。三是要进 where（操作层用途）。三条都待验证。

### 4.7 定义可改，又要保住旧判断（evidence 来信第 4 条）

外部的做法是「正文替换、旧版留号」，两头都要。

- **整版替换**：标准一律以新版全文替换旧版，不在旧文后面追加（Jones、RA、SLE、DLB 都是，读摘要）。这和用户 11-16「修改了应该替换原文字，而不是追加」一致。
- **旧判断按旧版号保留**：
  - SLE 2019 在验证队列里把新标准和 ACR 1997、SLICC 2012 并排报敏感度、特异度（读摘要），旧判断带着旧版名字继续可比。
  - SNOMED 停用的概念「may still be present in past records」，用历史关联连到新概念（读原文）。
- **对本项目（推断）**：两者并不矛盾。pattern 定义可以整段替换文字，只要账本里引用的是带版本或编号的条目，旧判断就仍指向它当时的意思。概念研究「单条痕迹不改字、删旧加新、编号不复用」已是这种做法。

## 5. 证据范围与不说明什么

- 读到全文、可逐字核对的：
  - DLB 2017、ICD-11 CDDR、SEP Concepts、17 U.S.C. § 107、Campbell、Beebe 2006、Kaplow 1992、MYCIN 第 36 章、Dawes 1979；
  - Bulkowski 两页、Lo 等 2000、Wyckoff 教程、SNOMED 文档几页、Halterman & Keith。
- 只读到摘要的：Jones 2015、MDS 2015、SLE 2019、RA 2010、DSM-III 与 DSM-5 现场试验、Galatzer-Levy、Andreasen、Kendell & Jablensky、ICD-11 一致性研究、Rehder、Ahn、INTERNIST-1、Heckerman、Sclar、He、Reiss。
- 只有转述的：Jones 的具体规则与门槛、MDS 的抵消条数与 2018 修订、SLE 的归因规则原文措辞、DSM-5 抑郁条目原文、Aletaha 等 2015、MacQueen 1998。
- 没核到的：SNOMED「标识符永不复用」「意思改了必须停用另起」两条。Gene Ontology 的停用规则页面 404。
- 外部做法只说明「别人为什么这样做、吃过什么亏」。本项目的条件很特殊：一位用户就是金标准，没有队列，概念正例只有一个。所以凡是需要样本才成立的外部做法，这里只能当反面理由用。
- LLM 部分没有直接证据，第 4.2 节相关的几条都标了推断。

## 6. 副产品登记

本分工不做任何量化测量，没有及格线可过，不登记 `docs/feature_candidates.md`。

## 7. 词表提示（只提示，交 `/grill-with-docs`）

- 「辅证」：外部的标准说法是 supportive feature（DLB、MDS、ICD-11 的「补充特征」）。若角色词表定下来，痕迹、必须、辅证三格要不要进词表，以及它们和 must / optional / must_not（`path2/GLOSSARY.md:145`）怎么区分说法，值得一谈。三位成员的叫法现在不一：必须 / 必要条件（mapping）/ 必要（evidence）；排除一格 evidence 叫反证，mapping 叫不算 / 排除。
- 「确认」：外部技术分析用它指「下跌出现之前不算」这条规矩。本项目里「确认」已是确认根（`path2/GLOSSARY.md:56`）、确认型（`:59`）的用词，**不要**拿它指这条规矩，免得撞词。

## 质疑与回应

### critic 的质疑（`critique.md` B3）

| # | 质疑 | 回应 |
|---|---|---|
| O1 | 「读成前提（即必须）」不对；会话是把在前的原因看轻了，方向与因果地位效应相反 | **接受**。证据有三处：过程稿原文「读作派发的前提……不是派发留下的样子」；你引的会话记录（`b1160903 11-22T04:03`「它确实不算痕迹，因为它本身不是下跌」）；evidence M18。会话因此没把它列进清单，即当成与认定无关。1.3 节已改：因果地位效应解释不了这次读错，原稿写反了。剩下能用的教训是「痕迹 = 结果」这个框会把在前的迹象挡掉，外部常把在前的迹象当必须项或典型样子 |
| O2 | 「前提 → 辅证是一次角色改动」：它从没进过清单 | **接受**。4.1 节已删这个例子，只留外部的 DLB 重新分配当依据 |
| O3 | 引 Kaplow「少见的留成原话」，却给 1 句的角色设位置，频率按什么算 | **分开回答**（4.2 第 1 条）。Kaplow 的频率是「被用的次数」：会话每读一次概念都要判这句是「或」「且」还是只给人看，所以「每条有角色栏」值得写死。具体哪个角色值要设，不归频率管，归「用户说出过没有、读错改不改判定」。必须、辅证各 1 句，但都已说出、读错都会改判定，所以设；排除 0 句，所以不设 |
| O4 | 补「结构 → 外部防的错 → 本项目有没有」小表 | **已补**，见 4.5 节，按你点名的几行（角色词表、量法、两层分工、不算与反例、权重与凑数、把握分档）加编号与出处，逐行写「有」或「本项目不适用」。你的猜测成立：MDS 的「经验少的医生、跨中心可复现」对应「每轮新开的会话」；大样本拟合权重不存在 |
| O5 | 作用由写定义的人先归还是读的人现场归；外部有无代价比较 | **接受你的说法并补一条约束**，见 4.2 第 5 条。DLB、MDS、ICD-11 都是委员会事先归、医生照用，ICD-11 只许医生在必须特征之内掂量轻重。代价比较没有对照实验：事先归换来一致、付出僵硬（DSM），现场归付出「少数因素说了算、其余顺势填平」（Beebe）。本项目取「会话起草时归、用户看全文时认」。

**补（critic 来信后）：撤回「只从标记词归」。** critic 三条理由我都同意：
- 标记词跨角色（evidence 2.2：「而不是」分在三类作用里；70 句里 45 句混着两种以上作用），光凭标记词认不出作用。
- 痕迹 9 句里只有 3 句带标记词，照原规则清单大半标不上，会话又得每次现场读。
- 「涨幅过大」那次错，是会话起草时写在明面上、用户看到后补上的。这恰好说明「会话起草、用户认」能接住错。用户 11-20 也已选过「会话先归纳、你来改」（过程稿 `:3`）。

改为：标记词在时照它标，不在时会话提议、用户认，两种都写明「会话标」。我还是要补一句：带标记词的也只是会话的读法。既然标记词跨角色，「照它标」同样要写明会话标、同样经用户看全文认。区别只在会话提议时有没有用户原话里的依据 |
| O6 | 「不算」与 mapping M5 冲突；概念层规则 0 句、反例 1 处、`:141` 早已要求写「不算」；倾向不是新属性，先落反例清单 | **接受**。3 节第 2 条已把外部的「不算」拆成三种，只有「带判定的反例」有本项目依据；4.1 节已从角色词表里撤掉「不算」。IZM 04-16 的原话就是「必须」那一句，原稿把它当「不算」的独立证据，是同一句话算了两次 |

### critic 来信三问（与 O4、O5 重合的部分见上表）

| # | 问题 | 回应 |
|---|---|---|
| 1 | 每种外部结构当初防什么错，在本项目条件下存不存在 | 见 4.5 节。存在的：角色词表、量法写在条目上、两层分工、反例、编号与出处。本项目不适用的：硬排除、权重与凑数、把握分档（暂不） |
| 2 | 角色谁来归；外部有无代价比较 | 见 4.2 第 5 条与上表 O5 |
| 3 | 小样本、没有可拟合目标时，外部有没有明确反对定权重；有没有「先自然语言、够了再结构化」及其触发条件 | 见 4.6 节。明确反对的：Dawes 1979 第 574 页（观测与预测量之比要到 15～20 比 1，回归权重才胜过等权）、MYCIN 第 36 章、ICD-11 第 22 页（证据充分才量化）。先自然语言后结构化的：判例把标准变成规则（Kaplow 第 577 页，触发 = 第一次裁决被当作先例）、ICD-11「证据不足不写这一栏」、DLB 随证据升格、CDDR → SCII-11（触发 = 有需要可复现的用途） |
| — | 大概还要多久 | 已完成 |

### mapping 的问题：外部有没有反例

- **问：带权重的证据框架在小样本下照样稳定吗？** 没找到这样的反例。找到的都朝反方向：Dawes 说样本不够时回归权重不如等权；SLE 的权重靠两千多例推导加验证。
- **问：固定字段的 schema 防住了量法漂移吗？** 找到的「防住漂移」都发生在操作层，不在描述层的字段上。
  - SCII-11 把「several」写死成「at least three」，就是为了不同访谈者得到同一结果。
  - Lo 等写死算法，完全可复现。
  - 这支持 mapping「一个条目一把尺子」，不构成反例。

### evidence 来信的几条

- **概念和特征的构成不一样，要分开比**（evidence 1.1：概念 27 句以时间 12、读法 9、痕迹 9、量法 7 为主；特征 9 句里样子占 7）。外部的对照也是这样分层的：单个体征的定义以「样子 + 量法」为主（MDS 对 bradykinesia 的界定），疾病层才有角色、时间先后和原因（DLB 一年规则、Jones 先前感染）。4.3 节「同理的一半 / 不同理的一半」就是按这个分的。
- **「判定窗口 / 观察时点 / 锚定对象」是重要的一类**：同意。外部把它当一等维度：DLB「dementia occurs before or concurrently with parkinsonism」与一年规则、Lo 等的窗口 l 与检测滞后 d、Bulkowski 的「之前是上升趋势」（锚定到形态之前那一段）、Jones 的「先前感染」。第 3 节第 4 条「时间」已列为反复出现的维度。
- **对立读法**（「而不是……」，点名排除另一种原因，3 句）：外部对应的是原因层的鉴别。ICD-11 把「Boundaries with other disorders and conditions (differential diagnosis)」设成每个病固定的一栏，内容用自然语言写（读原文）。
  - 它和条目层的排除不是一回事：排除说的是这条迹象不算，鉴别说的是这整件事另有原因。
  - 本项目 3 句、都在 note 里，没有因缺这一栏读错过；evidence 记的「短促」读成根数属读法层的漏读。所以我判它留成原话、跟着读法写，不设角色。
  - 触发重看：会话第二次把用户的「而不是」读漏（待验证）。
- **定义可改又要保住旧判断**：见 4.7 节。

### 自查更正（发出要点之后，advisor 复核时发现）

1. **DLB 那句挂错了格。** 「Probable DLB should not be diagnosed on the basis of biomarkers alone」说的是 biomarkers（含指示性标志物），不是辅助项。原稿开头译成「不能只凭辅助项」，第 3 节表格和发给 critic、mapping 的要点也这么挂。已改，并把 DLB 的两种「单独不够」分开写：辅助项只当路标，指示性标志物降门槛。这两种恰好是辅证语义没定的那个分叉。
2. **MDS 2018 说过头。** 原稿说「2018 版已改回硬排除」「已被原作者否掉」。手里只有一条检索摘要，说的是 2018 年另出的早期帕金森病标准。已改为「另出的早期标准改成硬排除，2015 通用标准未见撤销」。
3. **Codebook LLMs 的「6 组里 4 组变好」。** 原稿里 Manifestos 两组的数取自抓取代理的工具摘要。已从原文 Table 3 补上区间，并用同一把尺子（区间不重叠才算变好），改为 3 组明显变好、3 组持平。
4. **对照表与第 3 节第 6 条。** 有几格超出第 1 节读到的内容，已标「未核实」或「转述」。「后果和定义分开」实读支持的只有 ICD-11，已收回「外部共识」的说法。
5. **各做法「稳定靠什么」**：原稿只有 1.1、1.7 写了，已给 1.2、1.4、1.5、1.6 补上。
