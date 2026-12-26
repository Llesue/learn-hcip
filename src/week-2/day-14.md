# Day 14 · 第 2 周周测与复盘 {#day-14}

<p class="chapter-sub">OSPF = Open Shortest Path First（开放最短路径优先）<br/>LSA = Link State Advertisement（链路状态通告）<br/>IS-IS = Intermediate System to Intermediate System（中间系统到中间系统）<br/>NET = Network Entity Title（网络实体标题）<br/>DIS = Designated Intermediate System（指定中间系统）<br/>ATT = Attached Bit（附着位）</p>

:::key 一句话记住
第 2 周的主线是「链路状态协议怎么把一张地图变成路由」：OSPF 用 Hello 建邻居、用 LSA 拼链路状态数据库、用最短路径优先算法算路，靠区域和特殊区域控制 LSA 的传播范围，靠汇总压缩路由；IS-IS 用 NET 标识、两级分层、DIS 协调，思路相同、细节不同。周测先闭卷做，再用解析把每个错题归因到具体知识点。
:::

:::note 范围提示
这份周测覆盖 Day 8～Day 13：OSPF 基础、LSA 详解、特殊区域与汇总、故障排查、IS-IS 基础与进阶。H12-821（Core，核心方向）的 OSPF 和 IS-IS 选择题大多落在这个范围内。建议闭卷限时 25 分钟完成，再对照答案与解析。
:::

## 0. 这份周测怎么用

周测不是把六天内容换个说法再讲一遍，而是检查三件事：能不能独立复述机制、能不能分清相邻概念、能不能在带配置和地址的场景里选对。下面十题中，第 1 至 7 题为单选，第 8 至 10 题为多选，覆盖 Day 8 到 Day 13。

使用顺序固定为五步：

1. **先闭卷做**：不看正文与解析，限时 25 分钟，把答案和每题的「选择依据」写在题号旁，犹豫的题做标记；
2. **对答案**：只标对错，先不看解析；
3. **错题重做**：隔开解析把错题再做一遍，看能不能自己改对；
4. **读解析并归因**：逐项对照四个选项，把错因填进第 7 节的复盘表；
5. **回炉**：错题对应知识点回到 Day 8～13 的对应小节重读，看重的不是结果，而是「下一次靠什么信号选对」。

多选题有 2～4 个正确项，没有固定搭配；把每个选项当成独立的正误判断，不要靠选项数量猜。

## 1. 来历：为什么要有周测

第 2 周是全书概念密度最高的一周：OSPF 有 7 个邻居状态、5 种报文、6 类 LSA、4 种特殊区域，IS-IS 又有 3 种级别、4 种报文、2 种度量。这些知识单独看都不难，混在一起做选择题时最容易「张冠李戴」。

技术学习中常见的错觉是「看懂了」和「能独立判断」差得很远：刚读完时概念还在短时记忆里，顺着正文能点头；换一个地址、换一个区域、换一台设备角色，就不知道该从哪一步下手。把学习切成「六天输入、一天提取」，就是给遗忘和混淆留出暴露的机会。OSPF 与 IS-IS 同属链路状态协议，放在一起考最容易出现「记混而不是忘记」，所以周测既有状态题，也有对比题和计算题。

周测采用选择题而不是问答题，是为了用较少时间覆盖更多知识点：前一题考邻居状态，后一题考 LSA 的 Link State ID，再后一题考特殊区域的七类翻译，任何一处只记了结论都会露出来。复盘再把错误归类，才能把「这次错了」变成「以后不再错」。

## 2. 一周知识地图

**Day 8：OSPF 基础。** OSPF（Open Shortest Path First，开放最短路径优先）用 Hello 发现并维持邻居，用 DD（Database Description，数据库描述）、LSR（Link State Request，链路状态请求）、LSU（Link State Update，链路状态更新）、LSAck（Link State Acknowledgment，链路状态确认）把数据库同步到 Full。状态机按 Down、Init、2-Way、ExStart、Exchange、Loading、Full 推进；广播网靠 DR（Designated Router，指定路由器）和 BDR（Backup Designated Router，备份指定路由器）压缩邻接数量，DR 不可抢占。区域把拓扑切小，ABR（Area Border Router，区域边界路由器）连接骨干 Area 0，这是 Day 9 讨论 LSA 泛洪范围的前提。

**Day 9：LSA 详解。** LSA（Link State Advertisement，链路状态通告）是链路状态协议的基本砖块，所有 LSA 汇总成 LSDB（Link State Database，链路状态数据库），每台路由器独立跑 SPF（Shortest Path First，最短路径优先）算路。要同时记产生者、Link State ID、泛洪范围和算出的路由：一类由每台路由器产生、Link State ID 是自身 Router ID；二类由 DR 产生、Link State ID 是 DR 在网段的接口 IP（Internet Protocol，互联网协议）地址；三类由 ABR 产生并通告网段；四类由 ABR 产生、Link State ID 是 ASBR（Autonomous System Boundary Router，自治系统边界路由器）的 Router ID，只指路不产生路由；五类由 ASBR 产生并通告外部网络；七类只在 NSSA（Not-So-Stubby Area，非完全末梢区域）内泛洪。LSA 新旧按序列号、校验和、老化时间依次比较。

**Day 10：特殊区域与汇总。** 特殊区域通过过滤 LSA 减负：Stub 拒绝四类、五类，由 ABR 自动下发三类默认路由；Totally Stub 连三类也拒绝；NSSA 拒绝四类、五类但允许区域内 ASBR 产生七类，ABR 把 P 位（Propagate bit，传播位）为 1 的七类翻译成五类发给其他区域；Totally NSSA 再拒绝三类并自动下发默认路由。NSSA 的 ABR 默认不下发默认路由，需要手工配置。汇总分两种：ABR 在区域视图用 `abr-summary` 把本区域网段汇总成三类，ASBR 在 OSPF 进程视图用 `asbr-summary` 把外部路由汇总成五类；汇总后明细 LSA 不再生成，要求网段连续、边界对齐。

**Day 11：故障排查。** 排错先看邻居状态：`display ospf peer brief` 把问题定位到某一步，再按状态找原因。Down 查物理链路、接口宣告、Area ID、Hello/Dead 时间、认证、掩码和静默接口；Init 多为单向通信；2-Way 在广播网两个 DROther 之间正常，在点对点链路上要查两端网络类型；ExStart 查 MTU（Maximum Transmission Unit，最大传输单元）和 Router ID 冲突；Exchange、Loading 查大报文丢失与过滤；Full 后仍缺路由，查区域类型、汇总、重分发和过滤策略。有路由但不通，则按去程路由、回程路由、中间策略、MTU、地址解析的顺序查。

**Day 12：IS-IS 基础。** IS-IS（Intermediate System to Intermediate System，中间系统到中间系统）同样用链路状态思路，但报文直接在数据链路层封装，不依赖 IP（Internet Protocol，互联网协议），接口 IP 配错也不影响邻居建立。路由器用 NET（Network Entity Title，网络实体标题）标识：Area ID（1～13 字节）+ System ID（固定 6 字节）+ NSEL（Network Service Access Point Selector，1 字节，固定 00）。级别分 L1（Level 1，第一级）、L2（Level 2，第二级）和 L1-2（Level-1-2）；邻接看双方级别是否有交集，L1 要求同区域、L2 不要求。广播网选 DIS（Designated Intermediate System，指定中间系统），它没有 BDR、可抢占、默认优先级 64，L1 与 L2 各选一个；数据库同步靠 IIH（IS-IS Hello）、LSP（Link State PDU，链路状态协议数据单元）、CSNP（Complete Sequence Number PDU，完整序列号报文）和 PSNP（Partial Sequence Number PDU，部分序列号报文）。

**Day 13：IS-IS 进阶。** L1 路由器的 LSDB 只有本区域，区外路由靠 L1-2 在 L1 LSP 里把 ATT（Attached Bit，附着位）置 1，L1 收到后自己生成指向最近出口的默认路由。ATT 是旗子不是路由，最后一个 L2 邻接断开时会清 0 并撤销默认路由。默认路由只比较到出口的距离，多出口时会出现次优路径；解决办法是在 L1-2 上做路由渗透，把 L2 明细引入 L1，再用 route-policy 或 ACL（Access Control List，访问控制列表）过滤，只放必要前缀。若同时开启 L1→L2 方向渗透，Up/Down 位只有 1 位：0 为 Up、允许上行，1 为 Down、禁止 L2 下发的路由回灌。LSPID（Link State PDU Identifier，链路状态报文标识符）按系统 ID、伪节点号、分片号读取，ATT、P（Partition Repair bit，分区修复位）、OL（Overload Bit，过载位）三个控制位要分清。

把六天压缩成一张对照图：

```
                    ┌──────────────────────────────────────────────┐
                    │            链路状态路由协议（第 2 周）           │
                    └──────────────────────────────────────────────┘
                        │                                  │
              ┌─────────┴─────────┐              ┌─────────┴─────────┐
              │       OSPF        │              │       IS-IS       │
              │ IP 协议号 89      │              │ 数据链路层承载     │
              │ Router ID 标识    │              │ NET 标识           │
              │ Area 0 骨干       │              │ L1 / L2 / L1-2     │
              │ DR / BDR（不可抢占）│             │ DIS（可抢占、无 BDR）│
              │ 7 状态、5 报文    │              │ IIH / LSP / CSNP / PSNP │
              │ 1~7 类 LSA        │              │ L1/L2 LSP、ATT 位   │
              │ Stub/NSSA/汇总    │              │ 渗透与过滤（Day 13）│
              └───────────────────┘              └───────────────────┘
```

## 3. 高频易错点速查

| <span class="mark-bad">常见误解</span> | <span class="mark-good">正确理解</span> |
|---|---|
| OSPF 邻居建起来就一定是 Full | 广播网上两个 DROther 之间停在 2-Way 属正常 |
| DR 可以被更高优先级的新路由器抢占 | DR/BDR 不可抢占；IS-IS 的 DIS 可抢占 |
| 二类 LSA 的 Link State ID 是网段地址 | 是 DR 在该网段的接口 IP |
| 四类 LSA 会算出区域间路由 | 四类只用来定位 ASBR，不产生路由 |
| 五类 LSA 由 ABR 产生 | 五类由 ASBR 产生；经 NSSA 翻译时改由 ABR 产生五类并以 ABR 的 Router ID 通告 |
| NSSA 的 ABR 自动下发默认路由 | NSSA 默认不下发，要手工配 `nssa default-route-advertise` |
| NSSA 七类翻译成五类后通告路由器不变 | 通告路由器变成翻译它的 ABR 的 Router ID |
| NSSA 内七类 P 位为 0 也会被翻译 | P 位为 0 的七类不会被 ABR 翻译成五类 |
| 邻居停在 ExStart 是链路不通 | 链路是通的，问题多在 MTU 不一致或 Router ID 冲突 |
| IS-IS 的区域边界在接口上 | 区域边界在路由器上，一台路由器所有接口属于同一区域 |
| IS-IS 的 DIS 有 BDR 备份 | DIS 没有备份，失效后重新选 |
| IS-IS 的 L2 邻接要求 Area ID 相同 | L2 不要求区域相同；L1 邻接才要求 |
| L1 路由器能看到其他区域的明细路由 | 默认靠 ATT 位产生的默认路由，要明细需路由渗透 |
| IS-IS 的 DIS 优先级为 0 不能参选 | DIS 优先级 0 仍可参选；OSPF 的 DR 优先级 0 才是不参选 |

## 4. 必背清单

| 等级 | 要掌握的内容 |
|---|---|
| **★★★ 必须背** | OSPF 七状态（Down、Init、2-Way、ExStart、Exchange、Loading、Full）与五报文（Hello、DD、LSR、LSU、LSAck）；计时器广播、点对点 Hello 10 秒、Dead 40 秒，NBMA（Non-Broadcast Multi-Access，非广播多路访问）为 30/120 秒；224.0.0.5 所有 OSPF 路由器监听、224.0.0.6 只有 DR/BDR 监听；DR 优先级默认 1、0 不参选、相同比 Router ID、不可抢占；六类 LSA 的产生者、Link State ID、泛洪范围与四类不产生路由；四种特殊区域的过滤规则与默认路由来源；NSSA 七类翻译后 Advertising Router（命令输出显示为 AdvRouter）变为 ABR；LSA 新旧按序列号、校验和、老化时间比较；IS-IS 的 NET 三段、三种级别邻接规则、DIS 与 DR 的四个差别、四种报文、ATT 位与默认路由、窄度量范围 |
| **★★ 会用** | 用状态机定位 OSPF 故障；用 LSA 类型定位路由缺失；`display ospf peer brief`、`display ospf interface`、`display ospf lsdb`、`display ospf routing` 的用途与对照；`abr-summary`、`asbr-summary`、`stub`、`nssa`、`default-route-advertise` 的配置位置；`display isis peer`、`display isis lsdb`、`display isis route` 的解读；IS-IS 路由渗透方向与 Up/Down 位；LSPID 读法 |
| **★ 了解** | 本周涉及的 RFC（Request for Comments，互联网标准文档）编号与年代；OSPF 与 IS-IS 的全面对比；OSPF 五类 LSA 的转发地址；LSA MaxAge、刷新时间与 MaxAgeDiff；OSPF 虚连接；IS-IS 的 OL、P 位与宽度量；路由渗透过滤策略的写法 |

## 5. 典型题拆解

### 5.1 LSA 类型题：先问「谁产生、Link State ID 填什么」

**例 1**：R3 是 Area 1 的 ASBR，引入外部网段 `198.51.100.0/24`。R1 在 Area 0，R2 是连接 Area 0 与 Area 1 的 ABR。在 R1 的 LSDB 里为什么既有五类 LSA 又有四类 LSA？

审题抓住两个角色：R3 产生外部路由，是 ASBR；R2 连接两个区域，是 ABR。五类 LSA 由 ASBR 产生，在整个 OSPF 域泛洪，所以 R1 能看到，Link State ID 是外部网络 `198.51.100.0`，Advertising Router 是 R3 的 Router ID。但五类只告诉 R1「外部网段是什么、Metric 多少」，没告诉 R1「ASBR 在哪里」；R1 在本区域的拓扑里找不到 R3。R2 作为 ABR 为 Area 0 生成四类 LSA，Link State ID 填 ASBR 的 Router ID（3.3.3.3），Advertising Router 是 R2，告诉 R1 去 ASBR 的路径和开销。四类本身不产生路由，只服务于五类的下一跳解析。

排除选项时先看 Link State ID 和 Advertising Router 两个字段：把四类的 Link State ID 说成 ABR 地址的、把五类说成 ABR 产生的、把五类 Link State ID 说成 ASBR Router ID 的，都能直接排除。

### 5.2 故障题：先定状态，再找原因，最后落到命令

**例 2**：两台路由器 OSPF 邻居卡在 ExStart，应该怎么想？

审题第一步是「状态说明什么」：能到 ExStart，说明 Hello 已通、双向通信已建立、DR 选举已完成或无需选举，问题只出在主从协商这一步。ExStart 阶段双方连发空 DD，比较 Router ID 决定 Master 和 Slave，由 Master 决定 DD 序列号；这里卡住最常见的原因是 MTU 不一致导致较大的 DD 被丢弃，或者 Router ID 冲突导致双方都自认 Master。排查用 `display ospf interface` 对比两端 MTU，用 `display ospf peer` 查看邻居的 Router ID 是否与本机重复，用 `display ospf error` 看 ExStart 相关计数，必要时抓包观察 DD 是否重传。

这道题需要同时掌握一条版本差异：华为接口默认不比较 MTU，MTU 不一致时邻居可能照样到 Full，但超 MTU 的 LSA 传不过去，表现为「邻居 Full 但路由不全」；所以「MTU 不一致一定卡 ExStart」是绝对化错误，「卡 ExStart 一定不是 MTU」也是错的。

### 5.3 特殊区域题：画一张过滤表，再追踪七类去向

**例 3**：把 Area 1 从普通区域改成 NSSA 后，原本位于 Area 1 的 ASBR（R3）重分发的外部路由有什么变化？

拆解分三步。第一步看过滤：NSSA 拒绝四类、五类，允许区域内产生七类，所以 R3 原来发的五类不能再进 Area 1，改发七类，只在 NSSA 内泛洪。第二步看翻译：ABR（R2）收到 P 位为 1 的七类，把它翻译成五类发给 Area 0；R1 看到的五类 Advertising Router 从 3.3.3.3 变成 2.2.2.2，Link State ID 仍是外部网络地址。第三步看计算：R3 自己依然能把区域内的七类算成 `O E2`（外部类型 2）或 `O E1`（外部类型 1）路由；R1 在 Area 0 看到的是由 R2 翻译出的五类，R2 就在 Area 0 内，R1 可以直接按这条外部路由计算，不必再到别的区域找 ASBR。改成 Totally NSSA 时还会额外拒绝三类并自动下发默认路由，配置上只在 ABR 加 `no-summary`，区域内其他路由器仍需配 `nssa`。

## 6. 答题节奏与检查方法

1. **先易后难，标记而非死磕。** 第一遍按顺序做，超过一分钟没有确定答案的题先标记，把能直接判断的题拿稳，再回来处理 LSA 和 IS-IS 场景题。
2. **单选题先排绝对化表述。** 「一定」「所有」「永远」先打问号；涉及数值的题（计时器、优先级、LSA 类型号、窄度量范围）不要凭感觉，在草稿上写出来再选。
3. **多选题逐项落笔判断。** 不要先看选项组合，四个选项分别写「对」或「错」，拿不准的标记出来，最后统一权衡；改答案前必须写出推翻原选项的依据。
4. **场景题先画拓扑与角色。** 在草稿上标出谁产生 LSA、在哪个范围泛洪、算出什么路由，再看选项。题干出现 ASBR 就想五类，出现 ABR 就想三类与四类，出现 NSSA 就想七类和翻译。
5. **检查只查四类词。** 方向（L1→L2 还是 L2→L1、允许还是拒绝）、数值（10/40 还是 30/120、优先级 0 的含义）、否定词（不正确、不能）、角色（DR 还是 DIS、ABR 还是 ASBR）。

遇到故障类选项时，把「状态 → 原因 → 验证命令」三步在草稿上对齐：

| 状态或现象 | 优先怀疑 | 验证命令 |
|---|---|---|
| 没有邻居或停在 Down | 链路、接口未宣告、Area ID、Hello 参数、认证、静默接口 | `display ospf peer brief`、`display ospf interface` |
| 停在 Init | 单向通信、一侧 ACL 或静默接口 | 两端 `display ospf interface`、`display ospf error` |
| 停在 2-Way | 广播网 DROther 正常；点对点查网络类型 | `display ospf interface` 看 Type |
| 停在 ExStart | MTU 不一致、Router ID 冲突 | `display ospf interface`、`display ospf peer` |
| Full 但缺路由 | 区域类型、汇总、重分发、过滤策略 | `display ospf lsdb`、`display ospf routing` |
| 有路由但不通 | 回程路由、中间策略、MTU、地址解析 | 两端路由表、`tracert`、抓包 |

## 7. 错题复盘表

| 错误类型 | 典型表现 | 对应动作 | 回看位置 |
|---|---|---|---|
| **没记住** | 七状态顺序、五报文名称、LSA 类型号、NET 字节数想不起来 | 做一张空白回忆表，只写关键词，再对照正文补齐；隔开一段时间重默一次 | 第 4 节必背清单、Day 8、Day 9、Day 12 考点 |
| **概念混** | DR 与 DIS、四类与五类、Stub 与 NSSA、ATT 与路由渗透混着用 | 用两列对照表写清「产生者、作用、范围、反例」，每项各举一个反例 | 第 3 节易错点、Day 10、Day 12、Day 13 |
| **审题错** | 没看见「不正确」「默认」、把 L1 与 L2 方向看反、漏看 Router ID | 作答前圈出限制词和方向词；把题干改写成一两句自己的话再选 | 第 5 节拆解题、第 6 节检查表 |
| **不会算** | DR/BDR 选举、次优路径总开销、LSA 新旧比较、窄度量范围算错 | 固定写出比较规则和草稿步骤；同类题连续做两道并口述过程 | Day 8 选举、Day 9 新旧、Day 13 度量 |

复盘时不要只写「粗心」。每道错题至少写三行：我当时依据什么选的、正确依据是什么、下次看到什么信号要停下来检查。只归到「粗心」通常没有帮助，要继续追问粗心发生在哪一步，是没圈限制词，还是把方向看反。

## 8. 考点与必背

### 8.1 记忆口诀

- **「七状态、五报文，ExStart 定主从；DROther 停 2-Way，Full 之后再排障」**：邻居排错先看状态，不要把广播网正常现象当故障。
- **「DR 不抢占，DIS 可抢占；OSPF 优先级 0 不参选，IS-IS 优先级 0 仍参选」**：两种指定路由器的最大差别，连同有无 BDR、L1/L2 各选一个一起记。
- **「一类 Router ID、二类 DR 口，三类网段、四类 ASBR；五类外部 ASBR 发，七类只在 NSSA 走」**：六类 LSA 的 Link State ID 与产生者压缩成一句。
- **「Stub 拒四五，Totally 连三也不留；NSSA 收七类，P 位为 1 才翻成五类」**：特殊区域过滤与默认路由来源按这条展开。
- **「L1 见 ATT 出默认；要明细做渗透，L2→L1 别漏反；Up/Down 位 1 禁回灌」**：ATT 是旗子不是路由，渗透方向与防环位一起记。

### 8.2 易错点清单

| <span class="mark-bad">常见误解</span> | <span class="mark-good">正确理解</span> |
|---|---|
| OSPF Hello 10 秒、Dead 40 秒适用于所有网络类型 | 广播与点对点为 10/40 秒，NBMA 为 30/120 秒 |
| LSA 每 3600 秒刷新一次 | 刷新间隔 1800 秒，MaxAge 为 3600 秒，MaxAgeDiff 为 900 秒 |
| `abr-summary` 配在 ASBR 的进程视图 | `abr-summary` 配在 ABR 的区域视图，`asbr-summary` 才配在 ASBR 的 OSPF 进程视图 |
| `stub no-summary` 只在 ABR 配，区域内其他路由器保持普通区域 | 区域内所有路由器都要配 `stub`，ABR 额外加 `no-summary` |
| IS-IS 的 System ID 长度可变 | System ID 固定 6 字节，NSEL 固定 1 字节且为 00 |
| IS-IS 窄度量接口开销最大 100 | 窄度量接口 1～63，默认 10，整条路径最大 1023 |
| 五类 LSA 的转发地址永远为 0 | 转发地址非 0 时，下一跳指向该地址，需要路由可达 |

:::exam 考试速记
本周选择题的题眼：出现「卡在 ExStart」想 MTU 与 Router ID；出现「2-Way」先想 DROther 正常；出现「Link State ID」按 LSA 类型对号；出现「NSSA」想七类与翻译，翻译后 AdvRouter 变 ABR；出现「只有默认路由」想 Totally 系列和 Stub；出现「NET」拆三段字节；出现「DIS」想无备份、可抢占、优先级 64、L1/L2 各选一个；出现「L1 次优」想 ATT 默认路由与 L2→L1 渗透。多选题逐项写对错，改答案先写依据。
:::

## 9. 周测题（10 题） {#quiz}

以下十题中，第 1 至 7 题为单选，第 8 至 10 题为多选。先独立完成并写下选择依据，再对照章末解析。

**1.【单选】** 远航贸易总部两台路由器 R1、R2 接在同一广播网段，Hello 参数一致，Router ID 不冲突，但 R2 接口 MTU 被误改为 1400。管理员执行 `display ospf peer` 发现邻居一直停在 ExStart 状态。关于这个状态及原因，下列说法正确的是：

A. 链路不通，双方的 Hello 报文都没有到达对端  
B. 双方已经完成 DD 摘要交换，正在请求缺失的 LSA  
C. 双方正在比较 Router ID 协商主从，由 Master 决定 DD 序列号；MTU 不一致导致较大的 DD 报文被丢弃，会卡在这里  
D. 双方已经进入 Full，只是在等待 DR 选举完成

**2.【单选】** 四台路由器 R1、R2、R3、R4 接在同一广播网段，Router ID 分别为 1.1.1.1、2.2.2.2、3.3.3.3、4.4.4.4，DR 优先级分别为 1、2、0、2。它们同时启动 OSPF，最终当选 DR 和 BDR 的是：

A. R2 为 DR，R4 为 BDR  
B. R2 为 DR，R1 为 BDR  
C. R3 为 DR，R2 为 BDR  
D. R4 为 DR，R2 为 BDR

**3.【单选】** 管理员在 R1 上查看 LSDB，下列关于 OSPF 各类 LSA 的 Link State ID，对应正确的是：

A. 一类 Router-LSA：DR 在该网段的接口 IP  
B. 二类 Network-LSA：DR 在该网段的接口 IP  
C. 三类 Summary-LSA：ABR 的 Router ID  
D. 五类 AS-External-LSA：ASBR 的 Router ID

**4.【单选】** R3 是 Area 1 的 ASBR，引入了外部路由 `198.51.100.0/24`；R1 在 Area 0，R2 是连接 Area 0 与 Area 1 的 ABR。在 R1 上执行 `display ospf lsdb`，关于这条外部路由，最可能看到的是：

A. 一条四类 LSA（Link State ID 3.3.3.3，AdvRouter 2.2.2.2）和一条五类 LSA（Link State ID 198.51.100.0，AdvRouter 3.3.3.3）  
B. 只有一条五类 LSA，AdvRouter 为 3.3.3.3  
C. 一条三类 LSA（Link State ID 198.51.100.0，AdvRouter 2.2.2.2）和一条五类 LSA  
D. 一条四类 LSA 和一条七类 LSA（AdvRouter 3.3.3.3）

**5.【单选】** 关于 OSPF 特殊区域，下列组合完全正确的是：

A. NSSA 区域拒绝三类、四类、五类 LSA，允许七类  
B. Totally NSSA 区域允许三类 LSA，拒绝四类、五类  
C. Stub 区域拒绝四类、五类 LSA；Totally Stub 区域在 Stub 基础上连三类 LSA 也拒绝  
D. Stub 区域里可以存在 ASBR 引入外部路由

**6.【单选】** 把 Area 1 配置成 NSSA，R3 是 NSSA 内的 ASBR。R2 是 Area 1 的 ABR，它把 R3 产生的七类 LSA 翻译成五类发给 Area 0。R1（Area 0）看到的这条五类 LSA 的 Advertising Router 是：

A. 3.3.3.3（R3 的 Router ID）  
B. 1.1.1.1（R1 的 Router ID）  
C. 0.0.0.0  
D. 2.2.2.2（R2 的 Router ID）

**7.【单选】** 三台 IS-IS 路由器：R1 为 level-1（Area 49.0001），R2 为 level-1-2（Area 49.0001），R3 为 level-2（Area 49.0002）。下列说法正确的是：

A. R1 与 R2 可以建立 L1 邻接，R2 与 R3 可以建立 L2 邻接，R1 与 R3 不能直接建立邻接  
B. R1 与 R2 只能建立 L2 邻接  
C. R1 与 R3 可以直接建立 L2 邻接  
D. R3 能通过 L2 LSDB 直接学到 R1 的 L1 LSP 中的网段明细

**8.【多选】** 关于 OSPF 邻居状态与故障排查，下列说法正确的有：

A. 广播网络上两台 DROther 之间停在 2-Way 属于正常现象；若点对点链路停在 2-Way，要检查两端网络类型是否一致  
B. 邻居停在 Init 通常说明双方 Router ID 冲突，修改 Router ID 即可恢复  
C. 邻居卡在 ExStart 可能是两端 MTU 不一致或 Router ID 冲突；华为接口默认不比较 MTU 时，MTU 不一致也可能到达 Full 但部分 LSA 传不过来  
D. 邻居到达 Full 后，区域内所有路由一定都会出现在路由表中，缺路由只可能是硬件故障

**9.【多选】** 关于 OSPF 特殊区域与汇总，下列说法正确的有：

A. 配置 Totally Stub 时只需在 ABR 上配 `stub no-summary`，区域内其他路由器保持普通区域也能建立邻居  
B. NSSA 的 ABR 默认不会自动下发默认路由，需要时配 `nssa default-route-advertise`  
C. `abr-summary` 配置在 ABR 的区域视图下，用于汇总该区域通告给其他区域的三类 LSA，要求网段连续且边界对齐  
D. `asbr-summary` 配置在 ASBR 的 OSPF 进程视图下，用于汇总外部路由；汇总后 ASBR 不再为明细生成五类 LSA

**10.【多选】** 关于 IS-IS，下列说法正确的有：

A. NET 由 Area ID、System ID、NSEL 组成，System ID 固定 6 字节，NSEL 固定为 00；以 49 开头的 NET 属于私有地址  
B. DIS 没有备份、可抢占，默认优先级为 64，广播网段上 L1 和 L2 各选一个 DIS  
C. IS-IS 直接封装在 IP 报文里，IP 协议号是 89，因此接口 IP 配错就无法建立邻居  
D. L1 路由器根据 L1-2 产生的 L1 LSP 中 ATT 位置 1 自行生成默认路由；最后一个 L2 邻接断开时 ATT 清 0，默认路由撤销

## 周测题答案与解析 {#quiz-answers}

**1. 答案：C。** ExStart 是主从协商阶段：双方发送空 DD 报文，比较 Router ID 决定谁是 Master、谁定序列号；协商完成后才进入 Exchange 交换摘要。C 正确。A 错误：链路不通会停在 Down 或 Init，不会到 ExStart；B 描述的是 Loading 阶段的行为；D 把状态顺序弄反了，ExStart 远在 Full 之前。

**2. 答案：D。** R3 优先级为 0，不参选 DR/BDR；R2、R4 优先级同为 2 且高于 R1 的 1，先比较 Router ID，4.4.4.4 大于 2.2.2.2，所以 R4 当选 DR；剩下候选中 R2 优先级 2 高于 R1 的 1，R2 当选 BDR。A 把 DR 与 BDR 的顺序弄反；B 忽略了 R4 的优先级同样为 2 且 Router ID 更大；C 错在 R3 优先级 0 不参选。

**3. 答案：B。** 二类 Network-LSA 由 DR 产生，Link State ID 是 DR 在该网段的接口 IP，B 正确。A 错：一类 Link State ID 是产生者自己的 Router ID；C 错：三类 Link State ID 是目的网络地址；D 错：五类 Link State ID 是外部网络地址，ASBR 的 Router ID 填在 Advertising Router 字段。

**4. 答案：A。** 五类 LSA 由 ASBR（R3）产生并泛洪整个 OSPF 域，R1 能看到，Link State ID 为 198.51.100.0、AdvRouter 为 3.3.3.3；由于 ASBR 位于 Area 1，ABR（R2）为 Area 0 生成四类 LSA，Link State ID 为 ASBR 的 Router ID 3.3.3.3、AdvRouter 为 2.2.2.2，告诉 R1 如何到达 ASBR，A 正确。B 漏了四类；C 错在三类描述的是网段而不是外部路由；D 错在七类只在 NSSA 内泛洪，普通 Area 1 不会出现七类。

**5. 答案：C。** Stub 拒绝四类、五类；Totally Stub 在 Stub 基础上连三类也拒绝，只保留一条默认路由，C 正确。A 错：NSSA 拒绝四类、五类，但允许三类和七类；B 错：Totally NSSA 拒绝三类、四类、五类，允许七类；D 错：Stub 区域不允许 ASBR 引入外部路由。

**6. 答案：D。** 五类 LSA 是 ABR（R2）翻译七类时产生的，所以 Advertising Router 是翻译者 R2 的 Router ID 2.2.2.2，而不是原 ASBR R3 的 3.3.3.3，D 正确。A 是七类 LSA 的 AdvRouter；B 是 R1 自己的 Router ID；C 常用于默认路由的 Link State ID，不是这里的外部路由通告者。

**7. 答案：A。** R1（L1）与 R2（L1-2）级别有交集 L1 且同区域，建立 L1 邻接；R2（L1-2）与 R3（L2）级别有交集 L2，建立 L2 邻接；R1（L1）与 R3（L2）没有共同级别，不能直接建立邻接，A 正确。B 错：R1 与 R2 建的是 L1 邻接；C 错：L1 与 L2 无共同级别；D 错：R3 的 L2 LSDB 里只有 L2 LSP，R1 的网段在 L1 LSP 中，R3 默认学不到，需要 L1→L2 路由渗透。

**8. 答案：A、C。** A 正确：广播网 DROther 之间只停在 2-Way，点对点链路停在 2-Way 多与两端网络类型不一致有关；C 正确：ExStart 卡住常见于 MTU 不一致或 Router ID 冲突，华为接口默认不比较 MTU 时，MTU 不一致可能到达 Full 但部分 LSA 传不过来。B 错误：Init 表示收到对方 Hello 但其中没有自己，典型原因是单向通信，Router ID 冲突多表现为 ExStart；D 错误：Full 只说明 LSDB 同步，区域类型、汇总、过滤、重分发都可能导致路由缺失。

**9. 答案：B、C、D。** B 正确：NSSA 的默认路由需要手工配置；C 正确：`abr-summary` 配在 ABR 的区域视图，把该区域的连续网段汇总成三类 LSA，网段必须连续且边界对齐；D 正确：`asbr-summary` 配在 ASBR 的 OSPF 进程视图，汇总后不再为明细生成五类 LSA。A 错误：区域类型必须一致，ABR 配 `stub no-summary` 时，区域内其他路由器也必须配 `stub`，否则 Hello 中的区域选项不一致，邻居建立不起来。

**10. 答案：A、B、D。** A 正确：NET 三段结构如此，System ID 6 字节、NSEL 固定 00，49 开头为私有地址；B 正确：DIS 无备份、可抢占，默认优先级 64，L1 与 L2 各选一个；D 正确：ATT 是 L1-2 在自己 L1 LSP 里置的标志位，L1 据此自行计算默认路由，最后一个 L2 邻接断开时 ATT 清 0。C 错误：IS-IS 直接在数据链路层封装，IP 协议号 89 是 OSPF；IP 地址配错也不影响 IS-IS 建立邻居。

---

**下一章预告**：Day 15 进入第 3 周「BGP 与路由控制」，第一课是 BGP（Border Gateway Protocol，边界网关协议）基础：AS（Autonomous System，自治系统）与邻居、四种报文、六状态机、eBGP（External BGP，外部 BGP）与 iBGP（Internal BGP，内部 BGP）的四个差别。本周学的 OSPF、IS-IS 都是自治系统内部的协议（IGP，Interior Gateway Protocol，内部网关协议），下一周要看的是自治系统之间怎么交换路由——互联网靠 BGP 把大量自治系统连成一张网。
