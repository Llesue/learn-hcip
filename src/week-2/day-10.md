# Day 10 · OSPF 特殊区域与汇总 {#day-10}

<p class="chapter-sub">OSPF = Open Shortest Path First（开放最短路径优先）<br/>LSA = Link State Advertisement（链路状态通告）<br/>LSDB = Link State Database（链路状态数据库）<br/>Stub = Stub Area（末梢区域）<br/>NSSA = Not-So-Stubby Area（非完全末梢区域）<br/>ABR = Area Border Router（区域边界路由器）<br/>ASBR = Autonomous System Boundary Router（自治系统边界路由器）</p>

:::key 一句话记住
特殊区域是给 OSPF 减负的工具：**Stub 挡掉四类、五类 LSA，由 ABR 下发一条三类默认路由**；**Totally Stub 连三类汇总也挡掉，只留一类、二类和默认路由**；**NSSA 挡掉四类、五类，但允许自己的七类 LSA，由 ABR 把 P 位为 1 的七类翻译成五类**；**Totally NSSA 在 NSSA 基础上再把三类挡掉，只剩三类默认路由**。汇总则是把连续网段收成一条：ABR 用 `abr-summary` 汇总区域间路由（三类），ASBR 用 `asbr-summary` 汇总外部路由（五类或七类），并用 NULL0（空接口 0）路由兜住汇总范围里的黑洞。
:::

:::note 范围提示
Day 10 是 OSPF 部分的高频考点，H12-821（Core，核心方向）常把特殊区域和 LSA 类型放在一起考：「Stub 区域里允许哪几类 LSA」「NSSA 的七类怎么变成五类」「哪种区域会自动下发默认路由」「ABR 汇总和 ASBR 汇总配在哪台设备上」。今天的内容和 Day 9 的 LSA 类型强相关，如果昨天哪类 LSA 还不熟，先回看再继续；如果忘了区域、ABR、Router ID 这些前提，先回看 Day 8。
:::

## 0. 今天要解决什么问题

远航贸易总部运行 OSPF（Open Shortest Path First，开放最短路径优先）多区域网络，骨干区域是 Area 0。分公司接在 Area 1，只有三台低端路由器，通过专线连到总部的 ABR（Area Border Router，区域边界路由器）。总部接了两家运营商，还从 BGP（Border Gateway Protocol，边界网关协议）重分发了上千条外部路由，对应的五类 LSA（Link State Advertisement，链路状态通告）会灌进每台路由器的 LSDB（Link State Database，链路状态数据库），把分公司的内存和 CPU（Central Processing Unit，中央处理器）拖垮。分公司不需要这些明细，只需要一句「不知道往哪走的都扔给总部」，顺带省掉 SPF（Shortest Path First，最短路径优先）的计算负担。

可分公司还有一条 4G 备份出口，想把自己背后的合作方网段引入 OSPF。全改 Stub 不行，Stub 里不能有 ASBR（Autonomous System Boundary Router，自治系统边界路由器）；全用普通区域又会让上千条外部 LSA 灌进来。这种矛盾的解法就是 NSSA（Not-So-Stubby Area，非完全末梢区域）。同时，Area 1 里有十几个连续小网段，R1 的 LSDB 里对应十几条三类 LSA，需要汇总成一条。

分公司的财务小张每天要访问总部报销系统（PC1，Personal Computer，个人计算机），她只关心通不通；管理员关心的是怎么既通又省资源。今天学两组工具：

- **特殊区域**：Stub、Totally Stub（完全末梢区域）、NSSA、Totally NSSA（完全非完全末梢区域），限制进入区域的 LSA 类型，并决定默认路由从哪里来；
- **路由汇总**：ABR 用 `abr-summary` 汇总三类 LSA，ASBR 用 `asbr-summary` 汇总外部 LSA，并用 NULL0 防环。

学完应能判断某个区域里能出现哪几类 LSA、有没有默认路由、邻居为什么起不来、汇总配在哪台设备上。

## 1. 来历：从 Stub 到 NSSA

OSPF 最早所有区域地位平等，五类 LSA 会泛洪到整个自治系统。1994 年前后网络规模膨胀，很多分支带宽低、设备弱，不需要也不应该承载全网外部路由。**Stub 区域**先出现：把这类「叶子区域」标记出来，拒绝四类、五类 LSA，由 ABR 用一条三类默认路由代替；RFC（Request for Comments，互联网标准文档）2328（1998 年）把 Stub 行为写进 OSPFv2 标准。

Stub 有个硬限制：区域里**不允许 ASBR**，也不能引入外部路由。有的分支既想过滤总部的海量外部 LSA，自己又有一个小出口想引入 OSPF，Stub 满足不了。1996 年 RFC 1587 提出 **NSSA**，后来由 RFC 3101（2003 年）更新：允许区域内有 ASBR，用七类 LSA 在区内传外部路由，到 ABR 处再翻译成五类。RFC 3101 还定义了 N 位、P 位、翻译器选举和七类默认路由规则。

**Totally Stub** 和 **Totally NSSA** 不是独立标准区域，而是厂商（Cisco 最早提出，华为同样支持）在 Stub/NSSA 基础上用 `no-summary` 进一步屏蔽三类 LSA 的实现：连区域间明细都不要，只留默认路由。

## 2. 术语逐个讲

这一章的术语按「区域类型 → 控制位与 LSA → 汇总与虚连接」三组记，先在后面的表里反复对照。

### 2.1 四种区域类型

:::term Stub | Stub Area（末梢区域）
一种特殊区域：**不允许四类、五类 LSA 进入**，区域内的 LSDB 只有一类、二类和必要的三类 LSA。ABR 会向该区域自动下发一条**三类默认路由 0.0.0.0/0**，区域内路由器把去往外部的流量交给 ABR。Stub 里不能有 ASBR、不能配虚连接、不能做骨干区域；区域内所有路由器（包括 ABR 在该区域的接口）都要配 `stub`。
:::

:::term Totally Stub | Totally Stubby Area（完全末梢区域）
在 Stub 基础上**连三类 LSA 也挡掉**（除了 ABR 下发的默认路由），区域里只剩一类、二类 LSA 和一条三类默认路由。区域内所有路由器配 `stub`，**只在 ABR 上配 `stub no-summary`**，区域内路由器去其他任何地方都匹配默认路由。
:::

:::term NSSA | Not-So-Stubby Area（非完全末梢区域）
和 Stub 一样**拒绝四类、五类 LSA**，但允许区域内的 ASBR 产生**七类 LSA** 在本区域内泛洪；P 位为 1 且满足条件时，NSSA 的 ABR 把七类翻译成五类发给其他区域。NSSA **默认不会自动下发默认路由**，需要时在 ABR 上配 `nssa default-route-advertise`，产生的是七类默认路由。区域内所有路由器都要配 `nssa`。
:::

:::term Totally NSSA | Totally Not-So-Stubby Area（完全非完全末梢区域）
在 NSSA 基础上再把三类 LSA 挡掉：区域内只允许一类、二类、七类 LSA，ABR 自动下发一条**三类默认路由**。区域内所有路由器配 `nssa`，**ABR 上配 `nssa no-summary`**。它仍允许区域内有 ASBR，七类外部路由照常在区内传播，只是区域间明细由默认路由代替。
:::

### 2.2 控制位与相关 LSA

:::term E-bit | External Routing Capability Bit（外部路由能力位）
OSPF Hello 报文 Options 字段里的一位：普通区域置 1，表示能收发五类 LSA；Stub、Totally Stub、NSSA、Totally NSSA 全部置 0。NSSA 与 Stub 的 E 位都是 0，另用 Hello 里的 N-bit（NSSA Capability Bit，NSSA 能力位）区分：NSSA 和 Totally NSSA 置 1，普通区域和 Stub 置 0。E 位或 N 位与本区域类型对不上时，收到的 Hello 被丢弃，邻居停在 Init 或 Down；校验**按区域**进行，ABR 在 Area 1 配 stub 不影响它在 Area 0 的邻居。
:::

:::term P-bit | Propagate Bit（传播位）
七类 LSA 头部选项字段里的一位，意思是「允许 ABR 把我翻译成五类带出 NSSA」。P 位为 1 时，NSSA 的 ABR 把它翻译成五类 LSA 发给其他区域；P 位为 0 时只在 NSSA 内有效。NSSA 内 ASBR 引入外部路由时通常置 P 位，而 ABR 自己产生的七类默认路由 P 位为 0，所以它只在 NSSA 内，不会变成五类泛洪全网。
:::

:::term Type 7 LSA | NSSA External LSA（NSSA 外部 LSA）
格式和五类 LSA 基本一致，区别是类型号为 7，且**只在本 NSSA 内泛洪**。它由 NSSA 内的 ASBR 产生，ABR 翻译成五类后通告路由器变成 ABR 的 Router ID。七类还可能携带非零转发地址，其他区域按翻译后的五类选路时，最终下一跳可能指向转发地址而不是 ABR 本身。
:::

### 2.3 汇总、防环与虚连接

:::term NULL0 | Null 0 Interface（空接口 0）
设备上的虚拟接口，指向它的报文会被直接丢弃。在 ABR/ASBR 上给汇总网段配一条指向 NULL0 的路由，可以兜住「汇总路由还在、明细已经没了」的流量，避免报文被默认路由送回其他区域形成环路；明细仍存在时，更长的明细路由优先于汇总的 NULL0 路由。
:::

:::term ABR Summary | ABR Route Summarization（区域间路由汇总）
在 ABR 上把**某个区域内**的连续网段汇总成一条三类 LSA 通告给其他区域。华为命令在区域视图下：`abr-summary 10.0.0.0 255.255.0.0`，可选 `cost`、`generate-null0-route`、`not-advertise` 等参数。汇总后 ABR 不再为这些明细网段向其他区域生成三类 LSA，只发一条汇总 LSA；ABR 自己和本区域的明细路由仍在。要求被汇总网段连续、边界对齐、确实属于该区域。
:::

:::term ASBR Summary | ASBR Route Summarization（外部路由汇总）
在 ASBR 上把重分发进来的多条外部路由汇总成一条五类 LSA（如果 ASBR 在 NSSA 内，则先在区内汇总成七类，再由 ABR 翻译成五类）。华为命令在 OSPF 进程视图下：`asbr-summary 172.16.0.0 255.255.252.0`。汇总后 ASBR 只通告汇总后的外部 LSA，本地路由表里明细仍在，只是不再被逐条引入 OSPF。
:::

:::term VLink | Virtual Link（虚连接）
当某个非骨干区域没有直接连到 Area 0 时（比如 Area 2 只连在 Area 1 上），可以穿过一个传输区域（Transit Area，必须有 ABR）建立一条逻辑的点对点链路，把 Area 2 接到 Area 0。华为命令在传输区域的区域视图下：`vlink-peer <对端 ABR 的 Router ID>`。传输区域不能是 Stub、Totally Stub、NSSA 或 Totally NSSA，虚连接是应急手段，设计时应避免依赖它。
:::

## 3. 核心机制一：四种特殊区域的 LSA 过滤规则

把 Day 9 的六类 LSA 和四种区域放在一张表里，这是本节最重要的表。`display ospf lsdb` 的输出里三类显示为 `Sum-Net`、四类为 `Sum-Asbr`、五类为 `External`、七类为 `NSSA`。

| 区域类型 | 一类 Router | 二类 Network | 三类 Sum-Net | 四类 Sum-Asbr | 五类 External | 七类 NSSA | 默认路由 |
|---|---|---|---|---|---|---|---|
| 普通区域 | 允许 | 允许 | 允许 | 允许 | 允许 | 不允许 | 不自动下发 |
| Stub | 允许 | 允许 | 允许 | **拒绝** | **拒绝** | 不允许 | ABR 自动下发三类 0.0.0.0/0 |
| Totally Stub | 允许 | 允许 | **拒绝**（仅保留默认路由） | **拒绝** | **拒绝** | 不允许 | ABR 自动下发三类 0.0.0.0/0 |
| NSSA | 允许 | 允许 | 允许 | **拒绝** | **拒绝** | **允许**（仅区域内） | 默认不下发；配 `nssa default-route-advertise` 后产生七类默认路由 |
| Totally NSSA | 允许 | 允许 | **拒绝**（仅保留默认路由） | **拒绝** | **拒绝** | **允许**（仅区域内） | ABR 自动下发三类 0.0.0.0/0 |

再补一张「区域能力与限制」表，把 E 位、ASBR、虚连接、骨干区域放在一起对照：

| 区域类型 | Hello E-bit | Hello N-bit | 区内能有 ASBR | 虚连接能穿过 | 能否作为 Area 0 |
|---|---|---|---|---|---|
| 普通区域 | 1 | 0 | 能 | 能 | 是（Area 0 本身） |
| Stub | 0 | 0 | 不能 | 不能 | 不能 |
| Totally Stub | 0 | 0 | 不能 | 不能 | 不能 |
| NSSA | 0 | 1 | 能 | 不能 | 不能 |
| Totally NSSA | 0 | 1 | 能 | 不能 | 不能 |

推导结论：

1. **Stub 不能有 ASBR、虚连接传输区域和骨干区域**：没有五类可发，四类也被挡；看到「有 ASBR、要引入外部路由，但不想收五类」就选 NSSA。
2. **Totally Stub 区域里几乎不需要外部信息**：LSDB 只有本区域一类、二类 LSA 和一条三类默认路由，去其他区域和外部都匹配 `O IA`（Inter-Area，区域间）默认路由 `0.0.0.0/0`。`no-summary` 只在 ABR 上配，其他路由器仍配 `stub`。
3. **NSSA 的 ABR 是翻译官**：七类只在 NSSA 内泛洪，ABR 检查七类 P 位，P=1 且满足条件时翻译成五类发给其他区域；多个 ABR 时由 Router ID 最大的负责翻译（华为可用 `translator-always` 强制，`translator-interval` 设置切换延迟）。
4. **默认路由来源不同**：Stub、Totally Stub、Totally NSSA 的默认路由由 ABR **自动**产生，是三类 LSA（Link State ID 为 0.0.0.0）；NSSA 配 `nssa default-route-advertise` 后产生的是**七类默认路由**，只在本 NSSA 泛洪，ABR 产生的七类默认 P 位为 0、不会被翻译成五类。三类默认和七类默认同时存在时，三类默认路由优先。
5. **区域类型按区域配置，不按设备配置**：ABR 在 `area 1` 配 `stub` 只影响 Area 1 接口的 Hello（E=0），它在 Area 0 的接口仍 E=1，不会因此弄断 R1-R2 邻居。真正会断的是**同一区域两端配置不一致**，例如 R2 配了 `stub` 而 R3 没配。

### 3.1 配置命令与注意事项

| 目的 | 命令 | 配在哪 |
|---|---|---|
| 配置 Stub 区域 | `stub` | 区域内**所有**路由器（含 ABR） |
| 配置 Totally Stub | 区域内所有路由器 `stub`，ABR 上 `stub no-summary` | 只给 ABR 加 `no-summary` |
| 配置 NSSA | `nssa` | 区域内**所有**路由器（含 ABR） |
| 配置 Totally NSSA | 区域内所有路由器 `nssa`，ABR 上 `nssa no-summary` | 只给 ABR 加 `no-summary` |
| NSSA 下发默认路由 | `nssa default-route-advertise` | NSSA 的 ABR（或 ASBR，视需求） |
| 区域间汇总 | `abr-summary 10.0.0.0 255.255.0.0` | ABR 的**源区域**视图 |
| 外部路由汇总 | `asbr-summary 172.16.0.0 255.255.252.0` | ASBR 的 OSPF 进程视图 |
| 虚连接 | `vlink-peer 2.2.2.2` | 传输区域的区域视图 |

:::warn 易错提醒｜E-bit 与区域类型必须全区一致
特殊区域的配置**必须区域内所有路由器一致**：一台配了 `stub`、另一台没配，两边 Hello 里 E 位对不上，邻居建不起来（卡在 Init 或直接 Down）。一边 `stub` 一边 `nssa` 时 E 位同为 0，但 N 位不同，Hello 同样被丢弃。ABR 加了 `no-summary` 而区域内其他路由器没配对应区域类型，邻居也会断；改区域类型前先确认区域里所有设备一起改。
:::

## 4. 核心机制二：汇总——把多条路由合成一条

### 4.1 区域间汇总（ABR 上做）

Day 8 的拓扑里 R2 是 ABR，Area 1 有 10.0.3.0/24、10.0.4.0/24～10.0.7.0/24、10.0.23.0/24、10.255.0.3/32 等网段。R2 默认给每个网段发一条三类 LSA，在 R2 上：

```
[R2] ospf 1
[R2-ospf-1] area 1
[R2-ospf-1-area-0.0.0.1] abr-summary 10.0.0.0 255.255.0.0
```

语法为 `abr-summary ip-address mask [ cost { cost-value | inherit-minimum } | generate-null0-route | not-advertise ]`（选项以设备 `?` 为准）。`ip-address mask` 写网络地址和掩码；`cost` 手工指定开销，不配时默认取被汇总明细中**最大**的开销，`inherit-minimum` 取最小开销；`generate-null0-route` 自动生成指向 NULL0 的黑洞路由防环；`not-advertise` 压制不发布，用于过滤。部分版本文档也支持掩码长度写法。

效果：R2 只为 10.0.0.0/16 发一条三类 LSA（覆盖 10.0.3.0/24～10.0.7.0/24 和 10.0.23.0/24），R1 只看到 `O IA 10.0.0.0/16`；10.255.0.3/32 不在这个 /16 里，仍单独通告。命令写在 `area 1` 视图，汇总的是 Area 1 的网段、影响发给**其他区域**的三类 LSA；R2 自己和 Area 1 内部仍保留明细。前提是明细属于该区域、连续且地址对齐。本例还有个设计瑕疵：10.0.0.0/16 把 Area 0 的 10.0.1.0/24、10.0.12.0/24 和未分配的 10.0.2.0/24 也圈了进来；R1 有更精确的区域内路由所以转发不受影响，但去未分配地址会被送到 R2 形成黑洞。工程上应给 Area 1 独立的连续地址块（如 10.0.32.0/20）再汇总。

### 4.2 外部路由汇总（ASBR 上做）

ASBR 上重分发了多条外部路由（172.16.0.0/24～172.16.3.0/24），在 OSPF 进程视图汇总：

```
[R3] ospf 1
[R3-ospf-1] asbr-summary 172.16.0.0 255.255.252.0
```

语法为 `asbr-summary ip-address mask [ cost cost-value | generate-null0-route | not-advertise | tag tag-value ]`（部分版本还有 `distribute-delay`）。`cost` 不配时默认取明细最大开销，其中 Type 1 取最大开销，**Type 2 取最大开销再加 1**；`tag` 给汇总路由打标记供路由策略识别；`generate-null0-route` 生成 NULL0 黑洞路由；`not-advertise` 压制不发布。ASBR 在普通区域时只发一条五类 LSA（172.16.0.0/22）；在 NSSA 内则先在区内把四条七类合成一条七类，再由 ABR 翻译成一条五类。本地路由表明细仍保留。`asbr-summary` 只汇总重分发进来的外部路由，不汇总区域内的三类。

### 4.3 汇总的代价与 NULL0 防环

汇总范围通常比实际明细大，明细故障或未分配地址都会产生「汇总路由仍在、明细不可达」的黑洞。更严重的是**环路**：假设 R2 上有一条默认路由指向 Area 0 的 R1，R1 只有 R2 发来的 10.0.0.0/16 汇总；10.0.3.0/24 断掉后，R1 把去 10.0.3.5 的包交给 R2，R2 查不到明细、命中默认路由又送回 R1，报文在两台设备之间打转直到 TTL（Time To Live，生存时间）耗尽。

办法是让汇总路由器对汇总网段有一条指向 **NULL0** 的本地路由：

- 明细存在：明细 /24 比汇总 /16 更长，最长匹配选明细，业务不受影响；
- 明细消失：没有更精确的路由，包命中汇总 NULL0 路由被就地丢弃，不再被默认路由送回 Area 0 成环；
- 汇总范围里未分配的地址：同样被丢弃，这是用精度换规模必然的代价。

华为设备可在 `abr-summary` 或 `asbr-summary` 后加 `generate-null0-route` 自动生成（老版本或模拟器不支持时以 `?` 为准）；不支持就手工配 `ip route-static 10.0.0.0 255.255.0.0 NULL0`。手工配时**不要把它重分发进 OSPF**，否则会出现五类汇总和三类汇总打架。验证时用 `display ip routing-table 10.0.0.0` 看黑洞路由是否存在，再用 `display ip routing-table 10.0.4.1` 确认明细仍然优先。

### 4.4 特殊区域与汇总的组合场景

特殊区域管「哪些 LSA 能进这个区域」，汇总管「ABR/ASBR 向外发多少条 LSA」，可以同时用：

| 场景 | 汇总命令配在哪 | 结果与注意 |
|---|---|---|
| Stub / Totally Stub 区域的网段要通告给其他区域 | ABR 的该区域视图 `abr-summary` | 特殊区域只过滤**进入**区域的 LSA，不阻止 ABR 把区域内明细汇总后发出去；ABR 仍有完整的一类/二类 LSDB |
| 用汇总减少 Stub 区域收到的三类 LSA | ABR 的**源区域**视图（被汇总网段所在区域） | Stub 允许三类，汇总能减少它收到的条目；Totally Stub 已屏蔽全部三类，给它方向做汇总没有意义 |
| NSSA / Totally NSSA 区域内的网段对外发布 | ABR 的 NSSA 区域视图 `abr-summary` | 只汇总区域内的三类，不影响七类外部路由；Totally NSSA 内路由器只看到三类默认 |
| NSSA 内 ASBR 引入的多条外部路由 | ASBR 的 OSPF 进程视图 `asbr-summary` | 区内聚合成一条七类，ABR 翻译成一条五类发给其他区域 |
| 一台设备同时是 ABR 和 ASBR，或汇总范围覆盖了未分配地址 | 两个命令分别配在不同视图；加 NULL0 兜底 | `abr-summary` 管区域间三类，`asbr-summary` 管外部五类/七类；NULL0 防止明细消失后绕圈 |

还要注意 NSSA 默认路由和汇总的关系：`nssa default-route-advertise` 产生七类默认，只在本 NSSA 有效，不会被翻译成五类默认去影响其他区域；Totally NSSA 的默认路由是 ABR 自动发的三类默认，优先级高于七类默认。配置前先想清楚默认路由是谁产生的、类型是什么、泛洪范围到哪里。

## 5. 核心机制三：特殊区域里的路由计算

以 Totally Stub 为例，Area 1 的 R3 只收到本区域一类、二类 LSA 和 ABR R2 下发的一条三类默认路由。R3 的路由表里：本区域网段是 `O`；去 Area 0 和外部都匹配 `O IA 0.0.0.0/0`，下一跳 R2（10.0.23.2）；172.16.0.0/24 这类外部路由在 LSDB 里看不到（五类被拒绝），但发给它的包仍能靠默认路由交给 R2。三种区域对比：

| 目的地址（从 Area 1 的 R3 看） | Stub | Totally Stub | NSSA（R3 不是 ASBR） |
|---|---|---|---|
| 本区域 10.0.3.10 | `O` 本区明细 | `O` 本区明细 | `O` 本区明细 |
| 其他区域 10.0.1.10 | 三类明细 `O IA 10.0.1.0/24` | 三类默认 `O IA 0.0.0.0/0` | 三类明细 `O IA 10.0.1.0/24` |
| 外部 172.16.0.10 | 无五类，匹配三类默认 | 无五类，匹配三类默认 | 匹配七类明细（外部路由） |
| 默认路由 | 三类，ABR 自动 | 三类，ABR 自动 | 默认没有；配 `nssa default-route-advertise` 后才有七类默认 |

几个容易忽略的细节：

1. **默认路由只是最后兜底**。Stub 仍有三类明细，转发时先最长匹配明细，匹配不上才走 0.0.0.0/0；只有 Totally Stub 会过滤掉其他区域的全部三类明细。
2. **NSSA 里七类路由比默认路由更精确**。区内的 ASBR 引入 172.16.0.0/24 后，R3 看到的是七类明细（外部 Type 1 或 Type 2），去该网段命中明细；既不是本区网段、也没有七类明细的目的地才走默认。
3. **五类通告路由器从 ASBR 变成 ABR**。R3 作为 NSSA 内 ASBR 发的是七类；Area 0 的 R1 看到 R2 翻译后的五类，Link State ID 和 Metric 不变，但通告路由器变成 R2。NSSA 内的路由器靠一类 LSA 就能到达本区 ASBR，不需要四类；NSSA 的 ABR 也不会为 NSSA 内的 ASBR 向其他区域发四类。
4. **路由优先级**：区域内 > 区域间 > 外部 Type 1 > 外部 Type 2；三类默认路由的优先级也高于五类/七类默认路由，这解释了 Totally NSSA 的三类默认为什么能压住其他默认。

## 6. 实验：把 Area 1 改成特殊区域并做汇总

实验沿用 Day 8 的三台路由器和两台 PC，先建普通区域基线，再依次把 Area 1 改成 Stub、Totally Stub、NSSA、Totally NSSA，最后做区域间汇总和外部汇总。平台为 eNSP（Enterprise Network Simulation Platform，企业网络仿真平台），命令以 VRP（Versatile Routing Platform，通用路由平台）常见版本为例，参数差异用 `?` 查看。

### 6.1 拓扑与地址规划

```
PC1 10.0.1.10/24 ── R1(Area 0) ── 10.0.12.0/24 ── R2(ABR) ── 10.0.23.0/24 ── R3(Area 1) ── PC2 10.0.3.10/24
                                                     │                         │
                                            LoopBack0 在 Area 0       LoopBack0 在 Area 1
                                                                      LoopBack1~4 在 Area 1
                                                                      静态外部路由 172.16.0.0/24~172.16.3.0/24 指向 NULL0
```

`GE0/0/0` 是 GigabitEthernet0/0/0（千兆以太网接口）的简写。地址规划如下：

| 设备 | 接口 | IP（Internet Protocol，互联网协议）地址 | 所属区域或说明 |
|---|---|---|---|
| PC1 | — | `10.0.1.10/24`，网关 `10.0.1.1` | 总部报销系统主机，Area 0 |
| R1 | GE0/0/0 | `10.0.1.1/24` | 连接 PC1，Area 0 |
| R1 | GE0/0/1 | `10.0.12.1/24` | 连接 R2，Area 0 |
| R1 | LoopBack0 | `10.255.0.1/32` | Router ID 1.1.1.1，Area 0 |
| R2 | GE0/0/0 | `10.0.12.2/24` | 连接 R1，Area 0 |
| R2 | GE0/0/1 | `10.0.23.2/24` | 连接 R3，Area 1 |
| R2 | LoopBack0 | `10.255.0.2/32` | Router ID 2.2.2.2，Area 0 |
| R3 | GE0/0/0 | `10.0.23.3/24` | 连接 R2，Area 1 |
| R3 | GE0/0/1 | `10.0.3.1/24` | 连接 PC2，Area 1 |
| R3 | LoopBack0 | `10.255.0.3/32` | Router ID 3.3.3.3，Area 1 |
| R3 | LoopBack1～4 | `10.0.4.1/24`～`10.0.7.1/24` | 模拟分公司多个部门网段，Area 1 |
| PC2 | — | `10.0.3.10/24`，网关 `10.0.3.1` | 分公司财务小张的测试主机，Area 1 |

验证目标：PC2 ping 通 PC1（分公司访问总部报销系统），并通过 R3、R1 的 LSDB 和路由表判断特殊区域与汇总是否生效。R3 上指向 NULL0 的 172.16.x.0/24 只用来模拟分公司 4G 备份出口的外部网段，报文会被丢弃，不要用 ping 验证，改看 LSDB 和路由表。

### 6.2 命令对照表

| 命令 | 作用 | 配置视图 |
|---|---|---|
| `stub` / `stub no-summary` | 配置 Stub；ABR 上配置 Totally Stub | OSPF 区域视图 |
| `nssa` / `nssa no-summary` | 配置 NSSA；ABR 上配置 Totally NSSA | OSPF 区域视图 |
| `nssa default-route-advertise` | 在 NSSA 内产生七类默认路由 | OSPF 区域视图 |
| `abr-summary 10.0.0.0 255.255.0.0` | 汇总 ABR 源区域的网段（三类） | OSPF 区域视图 |
| `asbr-summary 172.16.0.0 255.255.252.0` | 汇总 ASBR 引入的外部路由 | OSPF 进程视图 |
| `generate-null0-route` | 为汇总路由生成 NULL0 黑洞路由（版本支持为准） | 接在汇总命令后 |
| `import-route static` / `undo import-route static` | 引入或撤销引入静态路由 | OSPF 进程视图 |
| `display ospf lsdb [ summary \| ase \| nssa ]` | 查看全部或指定类型 LSA | 任意视图 |
| `display ospf abr-asbr` / `display ospf asbr-summary` | 查看 ABR/ASBR 角色、查看 ASBR 聚合 | 任意视图 |

### 6.3 初始配置：普通区域基线

**R1：**

```
system-view
sysname R1
interface GigabitEthernet0/0/0
 ip address 10.0.1.1 24
interface GigabitEthernet0/0/1
 ip address 10.0.12.1 24
interface LoopBack0
 ip address 10.255.0.1 32
ospf 1 router-id 1.1.1.1
 area 0
  network 10.0.1.0 0.0.0.255
  network 10.0.12.0 0.0.0.255
  network 10.255.0.1 0.0.0.0
```

**R2：**

```
system-view
sysname R2
interface GigabitEthernet0/0/0
 ip address 10.0.12.2 24
interface GigabitEthernet0/0/1
 ip address 10.0.23.2 24
interface LoopBack0
 ip address 10.255.0.2 32
ospf 1 router-id 2.2.2.2
 area 0
  network 10.0.12.0 0.0.0.255
  network 10.255.0.2 0.0.0.0
 area 1
  network 10.0.23.0 0.0.0.255
```

**R3：**

```
system-view
sysname R3
interface GigabitEthernet0/0/0
 ip address 10.0.23.3 24
interface GigabitEthernet0/0/1
 ip address 10.0.3.1 24
interface LoopBack0
 ip address 10.255.0.3 32
interface LoopBack1
 ip address 10.0.4.1 24
interface LoopBack2
 ip address 10.0.5.1 24
interface LoopBack3
 ip address 10.0.6.1 24
interface LoopBack4
 ip address 10.0.7.1 24
ip route-static 172.16.0.0 255.255.255.0 NULL0
ip route-static 172.16.1.0 255.255.255.0 NULL0
ip route-static 172.16.2.0 255.255.255.0 NULL0
ip route-static 172.16.3.0 255.255.255.0 NULL0
ospf 1 router-id 3.3.3.3
 import-route static
 area 1
  network 10.0.23.0 0.0.0.255
  network 10.0.3.0 0.0.0.255
  network 10.0.4.0 0.0.0.255
  network 10.0.5.0 0.0.0.255
  network 10.0.6.0 0.0.0.255
  network 10.0.7.0 0.0.0.255
  network 10.255.0.3 0.0.0.0
```

说明：`network 网段 反掩码` 圈出参与 OSPF 的接口，`10.255.0.3 0.0.0.0` 精确匹配这个 `/32`；`router-id` 固定 Router ID 便于观察通告路由器；R3 的 `import-route static` 让它成为 ASBR，把四条外部路由以五类 LSA 引入；R2 同时有 Area 0 和 Area 1 接口，自动成为 ABR。PC1、PC2 按表配置地址和网关。

基线验证：R1 的 `display ospf peer brief` 看到 R2 为 Full，R2 看到 R1、R3 两个 Full；`display ospf abr-asbr` 看到 R2 为 ABR、R3 为 ASBR；R1 的 `display ip routing-table protocol ospf` 有 10.0.3.0/24～10.0.7.0/24、10.0.23.0/24、10.255.0.3/32 的 `O IA` 路由和 172.16.0.0/24～172.16.3.0/24 的 `O E2`（External Type 2，二类外部路由）路由；PC2 ping 10.0.1.10 应通。

### 6.4 第 1 步：配置 Stub 区域

先撤掉 R3 的外部引入，再让 R2、R3 在 Area 1 配置 `stub`：

```
[R3] ospf 1
[R3-ospf-1] undo import-route static
[R3-ospf-1] area 1
[R3-ospf-1-area-0.0.0.1] stub

[R2] ospf 1
[R2-ospf-1] area 1
[R2-ospf-1-area-0.0.0.1] stub
```

`undo import-route static` 让 R3 不再作为 ASBR（Stub 不允许 ASBR）；`stub` 写在 `area 1` 视图，R2、R3 的 Area 1 接口 Hello 的 E 位都为 0，邻居才能保持 Full。R2 的 `area 0` 没动，它在 Area 0 的接口仍 E=1，R1-R2 邻居不受影响。

验证：R2、R3 的 `display ospf peer brief` 均为 Full；R3 的 `display ospf lsdb` 只有 `Router`、`Network`、`Sum-Net`，没有 `Sum-Asbr`、`External`、`NSSA`，并出现 `Sum-Net 0.0.0.0 AdvRouter 2.2.2.2` 默认路由；R3 的 `display ip routing-table protocol ospf` 多出 `O IA 0.0.0.0/0` 指向 10.0.23.2，同时仍保留去 10.0.1.0/24 等 Area 0 网段的 `O IA` 明细；R1 上原来的 `O E2 172.16.x.0/24` 消失，去 10.0.3.0/24 等 Area 1 网段的 `O IA` 明细仍在。PC2 ping 10.0.1.10 仍通。

### 6.5 第 2 步：升级为 Totally Stub

R3 保持 `stub`，只在 R2 上配 `stub no-summary`（若提示冲突，先 `undo stub` 再配）：

```
[R2] ospf 1
[R2-ospf-1] area 1
[R2-ospf-1-area-0.0.0.1] stub no-summary
```

`no-summary` 是 ABR 执行的过滤动作，把本该发进 Area 1 的其他区域三类 LSA 拦掉，只留一条三类默认。验证：R3 的 `display ospf lsdb summary` 只剩 0.0.0.0（AdvRouter 2.2.2.2）；`display ip routing-table protocol ospf` 里除本区域 `O` 路由外，只剩 `O IA 0.0.0.0/0` 指向 10.0.23.2；PC2 ping 10.0.1.10 仍通，这次靠默认路由经 R2 到 R1。R1 的 LSDB 不变：`no-summary` 只影响 R2 发进 Area 1 的三类 LSA，R2 仍把 Area 1 明细发给 Area 0。

### 6.6 第 3 步：改成 NSSA 并观察七类翻译

R2、R3 的 Area 1 从 Stub 改成 NSSA，R3 重新引入静态路由：

```
[R2] ospf 1
[R2-ospf-1] area 1
[R2-ospf-1-area-0.0.0.1] undo stub
[R2-ospf-1-area-0.0.0.1] nssa
```

```
[R3] ospf 1
[R3-ospf-1] area 1
[R3-ospf-1-area-0.0.0.1] undo stub
[R3-ospf-1-area-0.0.0.1] nssa
[R3-ospf-1-area-0.0.0.1] quit
[R3-ospf-1] import-route static
```

两端都改成 `nssa`（E 位同为 0、N 位同为 1），邻居才能重新建立；R3 重新成为 NSSA 内的 ASBR，外部路由以七类只在 Area 1 内泛洪。验证：R3 的 `display ospf lsdb nssa` 有 172.16.0.0～172.16.3.0 四条七类 LSA，AdvRouter 为 3.3.3.3，P 位为 1（字段以版本为准）；`display ospf lsdb` 里没有 `External` 和 `Sum-Asbr`，也没有默认路由；R2 的 `display ospf lsdb nssa` 能看到七类，`display ospf lsdb ase` 能看到自己翻译出的五类；R1 的 `display ospf lsdb ase` 看到四条五类，**AdvRouter 变为 2.2.2.2**，路由表重新出现 172.16.0.0/24～172.16.3.0/24 的 `O E2`，下一跳 10.0.12.2。PC2 ping PC1 仍通（NSSA 默认接收三类明细）。

### 6.7 第 4 步：NSSA 默认路由

在 R2 的 Area 1 视图下加 `default-route-advertise`：

```
[R2] ospf 1
[R2-ospf-1] area 1
[R2-ospf-1-area-0.0.0.1] nssa default-route-advertise
```

验证：R3 的 `display ospf lsdb nssa 0.0.0.0` 应看到 AdvRouter 为 2.2.2.2 的七类默认路由；`display ip routing-table protocol ospf` 多出默认路由指向 10.0.23.2。这条默认路由是 ABR 产生的七类，P 位为 0，只在本 NSSA 泛洪；R1 的 `display ospf lsdb ase` 不会出现 0.0.0.0。ABR 配该命令时无论路由表里有没有默认路由都会发七类默认；配在 ASBR 上通常要求路由表已有 0.0.0.0/0（可用 `always`，按版本确认）。

### 6.8 第 5 步：升级为 Totally NSSA

R3 保持 `nssa`，R2 上先撤销再配 `nssa no-summary`，避免残留参数：

```
[R2] ospf 1
[R2-ospf-1] area 1
[R2-ospf-1-area-0.0.0.1] undo nssa
[R2-ospf-1-area-0.0.0.1] nssa no-summary
```

验证：R3 的 `display ospf lsdb summary` 只剩 0.0.0.0 的三类默认（AdvRouter 2.2.2.2）；`display ospf lsdb nssa` 里四条七类仍在；路由表里本区域网段是 `O`，其他区域匹配 `O IA 0.0.0.0/0`，172.16.x.0/24 仍命中更精确的七类外部路由；R1 仍看到翻译后的四条五类。PC2 ping PC1 仍通，这次走三类默认。

### 6.9 第 6 步：区域间汇总与 NULL0 防环

保持 Area 1 为 Totally NSSA，在 R2 的 Area 1 视图做汇总：

```
[R2] ospf 1
[R2-ospf-1] area 1
[R2-ospf-1-area-0.0.0.1] abr-summary 10.0.0.0 255.255.0.0
```

如果当前版本支持 `generate-null0-route`，可写 `abr-summary 10.0.0.0 255.255.0.0 generate-null0-route`；不支持则手工补本地黑洞路由（不要重分发）：

```
[R2] ip route-static 10.0.0.0 255.255.0.0 NULL0
```

验证：R1 的 `display ospf lsdb summary` 里 Area 1 的三类 LSA 只剩 10.0.0.0/16 和 10.255.0.3/32 两条（后者不在汇总范围内）；R1 路由表里 10.0.3.0/24～10.0.7.0/24、10.0.23.0/24 的明细变成一条 `O IA 10.0.0.0/16`，下一跳 10.0.12.2；R1 自己 Area 0 的 10.0.1.0/24、10.0.12.0/24 仍在；R1 仍看到四条 `O E2` 外部路由。R2 本地路由表明细仍在，并多出一条 10.0.0.0/16 指向 NULL0；`display ip routing-table 10.0.4.1` 应命中明细而不是 NULL0。PC1 ping 10.0.3.10、PC2 ping 10.0.1.10 都通。这步说明特殊区域与汇总可以叠加。

### 6.10 第 7 步：外部路由汇总

R3 仍是 NSSA 内的 ASBR，在 OSPF 进程视图汇总四条外部路由：

```
[R3] ospf 1
[R3-ospf-1] asbr-summary 172.16.0.0 255.255.252.0
```

验证：R3 的 `display ospf lsdb nssa` 里四条明细七类变成一条 172.16.0.0/22 的七类汇总；R2 的 `display ospf lsdb ase` 变成一条 172.16.0.0/22 五类，AdvRouter 仍为 2.2.2.2；R1 路由表四条 `O E2` 变成一条 `O E2 172.16.0.0/22`，下一跳 10.0.12.2；R3 本地四条静态 /24 明细仍保留；`display ospf asbr-summary` 可看到聚合记录。PC2 ping PC1 仍通。

### 6.11 验证清单与排错

| 要验证什么 | 命令 | 正常现象 |
|---|---|---|
| 邻居是否建立 | `display ospf peer brief` | 同区域邻居为 Full，没有卡在 Init/Down |
| 区域类型是否匹配 | `display current-configuration configuration ospf` | 同一区域两端同为 `stub` 或同为 `nssa`，`no-summary` 只在 ABR |
| 角色是否正确 | `display ospf abr-asbr` | R2 为 ABR，R3 为 ASBR |
| 区域内出现哪些 LSA | `display ospf lsdb` 及 `summary`/`ase`/`nssa` | 对照第 3 节过滤表；默认路由、翻译后的五类、七类分别查看 |
| 路由和汇总结果 | `display ip routing-table protocol ospf` | 默认路由、`O IA` 汇总、`O E2` 汇总与预期一致 |
| 汇总是否生效 | `display ospf lsdb summary` 或 `ase` | 其他区域只剩汇总条目，本地明细仍在 |

排错按「先邻居、再 LSDB、后路由表」的顺序查：

| 现象 | 优先检查 | 处理 |
|---|---|---|
| 配了 stub/nssa 后邻居一直 Init 或 Down（或 ABR 连 Area 0 邻居也断） | 区域两端类型是否一致，E 位、N 位是否匹配；是否误配到 `area 0` 视图或 network 宣告错区域 | 同一区域所有路由器（含 ABR 在该区域的接口）配置成同一类型；用 `display ospf interface` 核对接口所属区域 |
| Stub 里 `import-route static` 不生效或配不上 | Stub 不允许 ASBR | 改用 NSSA；确认 LSDB 中没有外部 LSA 来源 |
| Totally Stub 里还能看到其他区域三类明细 | `no-summary` 没配在 ABR 或配错区域，或非 ABR 也配了 `no-summary` | 只在 ABR 的该区域视图配 `no-summary`，其余路由器保持 `stub` |
| NSSA 内没有默认路由 | NSSA 默认不下发 | ABR 上配 `nssa default-route-advertise`；或改成 Totally NSSA（自动给三类默认） |
| Area 0 看不到 NSSA 外部路由 | ABR 翻译器选举、P 位、区域是否有 ABR | 查 `display ospf lsdb nssa`；多 ABR 时 Router ID 最大的翻译，必要时 `translator-always` |
| `abr-summary` / `asbr-summary` 配了没变化 | 设备角色、视图、汇总范围是否连续对齐、外部路由是否已引入 | ABR 源区域视图配 `abr-summary`，ASBR 的 OSPF 进程视图配 `asbr-summary`；在**其他区域**设备上验证 |
| 汇总后环路或黑洞 | 汇总范围是否覆盖其他区域或未分配地址，是否缺少 NULL0 | 重新规划连续地址块；加 `generate-null0-route` 或本地静态 NULL0 |
| 虚连接不通 | 传输区域是否为 Stub/NSSA，两端是否 ABR、邻居是否 Full | 传输区域必须是普通区域且有 ABR，在传输区域视图配 `vlink-peer` |

## 7. 考点与必背

| 等级 | 要掌握的内容 |
|---|---|
| **★★★ 必须背** | 四种区域允许/拒绝的 LSA（Stub 拒四/五；Totally Stub 拒三/四/五；NSSA 拒四/五、允许七类；Totally NSSA 拒三/四/五、允许七类）；默认路由来源（Stub、Totally Stub、Totally NSSA 由 ABR 自动发三类；NSSA 需 `nssa default-route-advertise`，产生七类且只在本区）；NSSA 的 ABR 把 P 位为 1 的七类翻译成五类，通告路由器变为 ABR；`stub` / `stub no-summary` / `nssa` / `nssa no-summary` 配在哪；E 位/N 位与区域类型一致；`abr-summary` 在 ABR 的源区域视图、`asbr-summary` 在 ASBR 的 OSPF 进程视图；NULL0 防环 |
| **★★ 会用** | 用 `display ospf lsdb` 和 `display ip routing-table protocol ospf` 对比改造前后；Stub 不能有 ASBR、虚连接、骨干区域；NSSA 默认路由是七类、Totally NSSA 默认路由是三类；汇总要求连续对齐；`generate-null0-route` 或静态 NULL0；汇总后本地明细仍在、其他区域只剩汇总；`display ospf abr-asbr` 查角色 |
| **★ 了解** | RFC 1587 与 RFC 3101；Totally Stub/Totally NSSA 是厂商扩展；`translator-always`、`translator-interval`；`asbr-summary ... cost/tag`、`abr-summary ... inherit-minimum`；虚连接作为应急设计；OSPF 汇总与 Day 2 IP 汇总的异同 |

### 7.1 记忆口诀

- **「Stub 挡四五，Totally 连三也挡；NSSA 挡四五留七，Totally NSSA 三也挡」**：四种区域过滤表。
- **「Stub、Totally Stub、Totally NSSA 自动给三类默认；NSSA 要手工，给的是七类」**：默认路由来源和类型。
- **「七类进、五类出，ABR 是翻译官；谁翻？Router ID 大的 ABR」**：七类翻译和翻译器选举。
- **「ABR 汇总源区域，ASBR 汇总进程；NULL0 兜底防环」**：汇总位置与防环。
- **「E 位一致才能邻，ABR 按区域配；虚连穿普通不穿 Stub/NSSA」**：区域一致性与虚连接。

:::exam 考试速记
先画 LSA 过滤表：不允许 ASBR 想 Stub/Totally Stub；允许引入外部路由又不想收五类想 NSSA；只留默认、连三类都不要想 Totally 系列；默认路由是七类想 NSSA 的 `default-route-advertise`。问 Area 0 看到的五类是谁产生的，答 NSSA 的 ABR；问邻居为什么起不来，先查同区域两端 E 位/N 位，注意 ABR 在 Area 1 配 stub 不影响 Area 0 邻居。汇总题先判角色和视图：ABR 源区域视图 `abr-summary`（三类），ASBR 进程视图 `asbr-summary`（外部路由）；防环答 NULL0，默认开销答取明细最大开销（Type 2 再加 1）。
:::

### 7.2 高频易错点清单

| <span class="mark-bad">常见误解</span> | <span class="mark-good">正确理解</span> |
|---|---|
| Stub 区域只是不接收五类 LSA | Stub 同时拒绝四类和五类；Totally Stub 连三类也拒绝 |
| Stub 区域里可以配 ASBR 引入外部路由 | Stub 不允许 ASBR；要引入外部路由得用 NSSA |
| NSSA 的 ABR 会自动下发默认路由 | NSSA 默认不下发，需配 `nssa default-route-advertise`（产生七类默认）；自动下发三类默认的是 Stub、Totally Stub、Totally NSSA |
| NSSA 的默认路由会被翻译成五类传给其他区域 | ABR 产生的七类默认 P 位为 0，只在本 NSSA 泛洪、不翻译；只有区内 ASBR 产生的七类默认在 P 位为 1 时才可能被翻译 |
| 七类 LSA 会直接泛洪到整个自治系统，翻译后通告路由器仍是原 ASBR | 七类只在 NSSA 内泛洪；ABR 把 P=1 的七类翻译成五类后，通告路由器变成 ABR 的 Router ID |
| ABR 在 Area 1 配了 stub，Area 0 的邻居也会断 | 区域类型按区域生效，ABR 在 Area 0 的接口仍 E=1；断的是同一区域内配置不一致的邻居 |
| 配 `stub no-summary` 只需要在 ABR 上配 | ABR 配 `stub no-summary`，区域内其他路由器也要配 `stub`；非 ABR 配 `no-summary` 没有意义 |
| 汇总路由默认取明细中最小的开销 | 华为 `abr-summary` 默认取明细最大开销；`asbr-summary` 对 Type 1 取最大开销，对 Type 2 取最大开销再加 1；可用 `cost` 手工指定 |
| `abr-summary` 可以把五类外部路由一起汇总，或配在 ASBR 上 | `abr-summary` 只汇总源区域的网段（三类），配在 ABR 的源区域视图；外部路由用 ASBR 的 `asbr-summary`，配在 OSPF 进程视图 |
| 汇总后本地明细也消失，且不会带来环路 | 汇总只压制对外明细 LSA，本地和本区域明细仍在；汇总范围覆盖未分配地址或故障明细时需 NULL0 路由防环 |
| 虚连接可以穿过任何区域，配在骨干区域视图 | 虚连接不能穿过 Stub、Totally Stub、NSSA、Totally NSSA，要在普通传输区域的区域视图配 `vlink-peer`，两端都是 ABR |

## 8. 自测题（3 题） {#quiz}

**1.【单选】** 某 Stub 区域内的一台路由器，其 LSDB 中最可能出现的 LSA 类型组合是：

A. 一类、二类、三类、四类  
B. 一类、二类、三类（含一条默认路由）  
C. 一类、二类、七类  
D. 一类、二类、三类、四类、五类

**2.【单选】** 关于 NSSA 区域，下列说法正确的是：

A. NSSA 区域内的 ASBR 产生五类 LSA，在 NSSA 内泛洪  
B. NSSA 的 ABR 会把 P 位为 1 的七类 LSA 翻译成五类 LSA 发给其他区域  
C. NSSA 的 ABR 默认自动向区域内下发默认路由  
D. NSSA 区域不允许存在 ASBR

**3.【多选】** 关于 OSPF 特殊区域与汇总，下列说法正确的有：

A. Totally Stub 区域里只保留一类、二类 LSA 和一条三类默认路由  
B. Totally NSSA 的配置方式是区域内所有路由器配 `nssa`，ABR 上配 `nssa no-summary`  
C. `abr-summary` 配置在 ABR 的区域视图下，用于把该区域的网段汇总成三类 LSA 通告给其他区域；`asbr-summary` 配置在 ASBR 的 OSPF 进程视图下，用于汇总外部路由  
D. 虚连接配置在骨干区域的区域视图下，用来连接两个不相连的骨干区域

## 自测题答案与解析 {#quiz-answers}

**1. 答案：B。** Stub 区域拒绝四类、五类 LSA，允许一类、二类和三类，并由 ABR 自动下发一条三类默认路由，所以 LSDB 中是一类、二类、三类（含默认）。A、D 含四类；C 是 NSSA 的组合（NSSA 允许七类）。

**2. 答案：B。** NSSA 内 ASBR 产生的是七类 LSA（只在区域内泛洪），ABR 把 P 位为 1 的七类翻译成五类发给其他区域，B 正确。A 错在类型（应为七类）；C 错在 NSSA 默认不自动下发默认路由，需要配 `nssa default-route-advertise`，且产生的是七类默认；D 错在 NSSA 允许 ASBR。

**3. 答案：A、B、C。** A 正确：Totally Stub 屏蔽三类明细，只保留本区域一类、二类和 ABR 下发的三类默认路由；B 正确：区域内所有路由器配 `nssa`，只在 ABR 上加 `no-summary`；C 正确：`abr-summary` 在 ABR 的源区域视图汇总三类，`asbr-summary` 在 ASBR 的 OSPF 进程视图汇总外部路由。D 错误：虚连接配置在**普通传输区域**的区域视图下，`vlink-peer` 指向对端 ABR 的 Router ID，不是配在骨干区域视图，而且传输区域不能是 Stub 或 NSSA。

---

**下一章预告**：Day 11 讲 OSPF 故障排查。前面三章把 OSPF 的「正常样子」讲完了，明天反过来：邻居起不来、卡在某个状态、邻居 Full 但路由不对、路由有但不通、外部路由不优——每一类故障给出定位步骤和命令，配合「逐项破坏再修复」的实验，把 OSPF 排错练成固定套路。
