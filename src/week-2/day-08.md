# Day 8 · OSPF 基础 {#day-08}

<p class="chapter-sub">OSPF = Open Shortest Path First（开放最短路径优先）<br/>LSA = Link State Advertisement（链路状态通告）<br/>LSDB = Link State Database（链路状态数据库）<br/>DR / BDR = Designated Router / Backup Designated Router（指定路由器 / 备份指定路由器）<br/>DD / LSR / LSU / LSAck = Database Description / Link State Request / Link State Update / Link State Acknowledgment（数据库描述 / 链路状态请求 / 链路状态更新 / 链路状态确认）<br/>SPF = Shortest Path First（最短路径优先）</p>

:::key 一句话记住
OSPF 是链路状态协议：每台路由器用 Hello 找到邻居，用 LSA 把自己周围的链路状态告诉整个区域，所有路由器把收到的 LSA 拼成一张相同的 LSDB，再用 SPF 算法以自己为根算出一棵最短路树。**先建邻居（Hello 参数必须一致），再同步数据库（DD、LSR、LSU、LSAck），最后各自算路。** 广播网络上要选 DR/BDR 来减少邻接数量：DR/BDR 靠优先级和 Router ID 选，不可抢占。
:::

:::note 范围提示
Day 8 是第 2 周「OSPF 与 IS-IS（Intermediate System to Intermediate System，中间系统到中间系统）」的第一课，对应 H12-821（Core，核心方向）里分量最重的路由协议部分。OSPF 的邻居状态机、DR/BDR 选举、Router ID、Cost、区域划分几乎每次考试都会出现；后面 Day 9 的 LSA 详解、Day 10 的特殊区域与汇总、Day 11 的故障排查都建立在今天的基础上。今天先把「一个区域里邻居怎么建起来、路由怎么算出来」跑通，特殊区域和 LSA 细节留到明后天。
:::

## 0. 今天要解决什么问题

远航贸易总部和两个分公司都上了规模：总部有核心、汇聚、接入三层共 20 多台路由器，分公司各有 5 台，总部与分公司之间还有专线互联。管理员之前一直用静态路由，最近发现三个问题：

1. **配置量爆炸**：每新增一个网段，所有路由器的静态路由都要改一遍；20 台路由器、每台 15 条静态路由，改一次要半天，还容易漏。
2. **故障切换慢**：静态路由感知不到中间链路故障，主链路断了要靠人半夜起来改配置，或者靠浮动静态路由「碰运气」。
3. **没有统一拓扑视图**：出了故障，管理员只能逐台 `display ip routing-table` 拼凑路径，说不清「全网现在是什么样」。

动态路由协议就是为解决这三件事而生的。今天要学的 **OSPF** 是目前企业网内部最主流的内部网关协议（IGP = Interior Gateway Protocol，内部网关协议），它要回答三个问题：

- 路由器怎么发现彼此、什么时候算「成为邻居」？
- 邻居之间交换的是什么信息，为什么大家最后会有一张相同的数据库？
- 拿到数据库之后，路由器怎么算出「去每个网段走哪条路、开销多少」？

学完这一章，你要能独立在 eNSP 里搭一个多区域 OSPF 拓扑，看懂 `display ospf peer`、`display ospf lsdb`、`display ospf routing` 的输出，能解释「为什么邻居卡在 ExStart/Exchange」「为什么邻居停在 2-Way 也是正常的」这类问题。

## 1. 来历：为什么是「最短路径优先」

在 OSPF 之前，企业网和互联网里用的是**距离向量**（Distance Vector）协议，代表是 RIP（Routing Information Protocol，路由信息协议）。RIP 的思路是「和邻居交换整张路由表」：路由器每隔 30 秒对邻居说「我去网段 X 的距离是 N」，邻居收到后加 1 再传下去。它简单，但有几个硬伤：

- **坏消息传得慢**：一条链路断了，路由器只能等邻居的更新慢慢把「不可达」传过来，收敛慢，还容易产生计数到无穷的路由环路；
- **跳数限制**：最大 15 跳，超过就不可达，大规模网络用不了；
- **以跳数论好坏**：一条 2 跳的 100M 链路会「优于」一条 1 跳的 2M 链路，跟带宽无关。

20 世纪 80 年代末，IETF（Internet Engineering Task Force，互联网工程任务组）开始制定新一代的内部网关协议，核心思想来自图论里的 Dijkstra 算法：与其交换「整张路由表」，不如每台路由器把自己周围的**链路状态**（我和谁连着、链路开销多少、我有哪些网段）广播出去，大家凑齐同一张「地图」（LSDB），然后各自用 **SPF**（Shortest Path First，最短路径优先）算法算出到所有网段的最短路。

- **1989 年**，OSPFv1 在 RFC（Request for Comments，互联网标准文档）1131 中发布，当时只支持 IPv4（Internet Protocol version 4，互联网协议第 4 版）的雏形；
- **1998 年**，OSPFv2 在 **RFC 2328** 中定稿，成为今天 IPv4 网络里的标准 OSPF，绝大多数厂商的「OSPF」默认指它；
- **2008 年**，面向 IPv6（Internet Protocol version 6，互联网协议第 6 版）的 OSPFv3 在 RFC 5340 中定义（后来在 RFC 8362 里重构了 LSA 类型），Day 25 会讲。

名字里的 **Open** 指它由 IETF 公开制定、多厂商支持；**Shortest Path First** 就是「先算最短路」；**First** 来自 Dijkstra 算法的另一个名字——最短路径优先算法。

## 2. 术语逐个讲

### 2.1 协议、角色与区域

:::term OSPF | Open Shortest Path First（开放最短路径优先）
一种链路状态内部网关协议，直接封装在 IP（Internet Protocol，互联网协议）报文里，**IP 协议号 89**。华为设备默认 Preference（路由优先级）为 10，高于静态路由的 60；Cost 由接口带宽和参考带宽算出。每台路由器用 Router ID 唯一标识，按区域划分链路，最终用 SPF 算出到每个网段的最短路。
:::

:::term Router ID | Router Identifier（路由器标识）
OSPF 域内唯一标识一台路由器的 32 位数字，格式和 IP 地址一样（如 `1.1.1.1`）。选举顺序：手工 `router-id` 优先；没手工配就选**最大的 LoopBack 接口 IP**；没有 LoopBack 再选**最大的物理接口 IP**。Router ID 一旦选定，在 OSPF 进程重启或手工改之前不会变，所以工程上应先配 LoopBack 并手工 `router-id`，避免接口变动导致邻居重连。
:::

:::term Area | OSPF Area（区域）
OSPF 把自治系统（AS = Autonomous System，自治系统）划分成若干区域，用 Area ID（32 位，写成十进制数或点分十进制）标识。**骨干区域 Area 0** 是所有区域的中心，其他区域（非骨干区域）都必须与 Area 0 相连；区域之间靠 ABR（Area Border Router，区域边界路由器）传递路由摘要。划分区域可把 LSA 泛洪限制在区域内、缩小 SPF 范围，并用汇总减少路由条目。
:::

:::term ABR / ASBR | Area Border Router / Autonomous System Boundary Router（区域边界路由器 / 自治系统边界路由器）
ABR 是连接**多个 OSPF 区域**的路由器，至少有一个接口在 Area 0，负责在区域之间生成和转发三类 LSA（网络汇总）；ASBR 是引入**外部路由**（比如把静态路由或 RIP 路由重分发进来）的路由器，它产生五类 LSA。一台路由器可以同时是 ABR 和 ASBR；所有接口都在同一区域则是内部路由器。
:::

### 2.2 报文与邻居状态

:::term LSA | Link State Advertisement（链路状态通告）
每台路由器描述「我周围链路状态」的一份数据，包含类型、Link State ID、通告路由器、序列号、老化时间等字段。区域内路由器通过泛洪交换 LSA，最终拼出相同的 LSDB。Router-LSA（一类）由每台路由器自己生成，Network-LSA（二类）由 DR 统一生成。
:::

:::term Hello | Hello Packet（问候报文）
OSPF 五种报文之一，用来发现邻居、维持邻居关系（保活）。周期性发送，**广播 / 点对点网络默认 Hello 10 秒、Dead 40 秒**（4 倍 Hello）；NBMA（Non-Broadcast Multi-Access，非广播多路访问）网络 Hello 30 秒、Dead 120 秒。两端要成为邻居，Hello 里的 Area ID、Hello/Dead、认证、掩码（广播网）必须一致，否则邻居起不来。组播地址 `224.0.0.5`（AllSPFRouters，所有 OSPF 路由器）。
:::

:::term DD / LSR / LSU / LSAck | Database Description / Link State Request / Link State Update / Link State Acknowledgment（数据库描述 / 链路状态请求 / 链路状态更新 / 链路状态确认）
邻居建立后同步数据库的四个报文。**DD** 只携带 LSDB 的摘要（LSA 头部），不携带完整 LSA，通过主从协商（Master/Slave）按序列号可靠交换；**LSR** 向邻居索要自己缺少或过期的 LSA；**LSU** 携带完整 LSA 进行回复或泛洪；**LSAck** 对收到的 LSU 做确认。
:::

:::term Neighbor State | Neighbor State Machine（邻居状态机）
OSPF 邻居的七个主要状态，按顺序是：**Down**（还没收到 Hello）→ **Init**（收到 Hello 但里面没有自己的 Router ID）→ **2-Way**（Hello 里看到自己，双向通信建立）→ **ExStart**（主从协商，决定 DD 序列号）→ **Exchange**（交换 DD 摘要）→ **Loading**（按需发 LSR/LSU 补齐缺失 LSA）→ **Full**（LSDB 完全同步，建立邻接关系）。NBMA 网络在 Down 与 Init 之间还有一个 Attempt 状态。不是所有邻居都会走到 Full：广播网络上两台既不是 DR 也不是 BDR 的路由器之间停在 2-Way 是正常现象。
:::

### 2.3 网络类型与 DR

:::term Network Type | OSPF Network Type（网络类型）
OSPF 把接口所在的链路分成几种类型：**Broadcast**（广播，如以太网，默认）、**P2P**（Point-to-Point，点对点，如 PPP（Point-to-Point Protocol，点对点协议）/HDLC（High-Level Data Link Control，高级数据链路控制）串口）、**NBMA**（Non-Broadcast Multi-Access，非广播多路访问，如帧中继）、**P2MP**（Point-to-Multipoint，点到多点）。广播和 NBMA 要选 DR/BDR；P2P 和 P2MP 不选 DR，邻居直接建到 Full。华为接口下用 `ospf network-type broadcast|p2p|nbma|p2mp` 修改。
:::

:::term DR / BDR | Designated Router / Backup Designated Router（指定路由器 / 备份指定路由器）
广播网络上，如果 N 台路由器两两建邻接，需要 N×(N−1)/2 个邻接关系。OSPF 让所有路由器只和 **DR、BDR** 建立邻接（Full），DROther（Designated Router Other，非指定路由器）之间只停在 2-Way，从而把邻接数量降到 2N−3 量级。DR 负责代表本网段生成二类 LSA（Network-LSA）并泛洪；BDR 是 DR 的备份，DR 失效时 BDR 立刻接替。DR/BDR 通过 **优先级（默认 1，0 表示不参选）大者优先，相同比 Router ID 大者优先** 选出，**不可抢占**：已有 DR 后，新来的高优先级路由器不会把它顶掉。
:::

:::term Cost / SPF | Cost / Shortest Path First（开销 / 最短路径优先算法）
OSPF 的度量值叫 Cost，由接口带宽按参考带宽算：**Cost = 参考带宽 ÷ 接口带宽**，结果小于 1 时取 1。华为默认参考带宽 100 Mbit/s，所以百兆和千兆接口 Cost 都是 1；工程上常用 `bandwidth-reference 10000` 把参考值调到 10 Gbit/s 以区分不同速率。SPF（Dijkstra 算法）以本机为根，把 LSDB 里的路由器和链路当作带权图，算出到每个网段的最短路径和下一跳。
:::

## 3. 核心机制一：从 Hello 到 Full——邻居是怎么建立的

### 3.1 发现邻居：Hello 与 2-Way

R1 的接口每隔 Hello 时间（广播网 10 秒）向 `224.0.0.5` 发一个 Hello 报文，里面带着自己的 Router ID、Area ID、Hello/Dead 间隔、优先级、DR/BDR 字段以及「我最近看到的邻居列表」。

R2 收到后检查：Area ID 一样吗？Hello/Dead 时间一样吗？认证方式和密码一样吗？广播网络的掩码一样吗？只要有一项对不上，Hello 被丢弃，邻居建不起来。全部一致，R2 把 R1 记进邻居表，状态是 **Init**（我在你的 Hello 里，但还没确认你在不在我的 Hello 里）。

R2 的下一个 Hello 里带上了 R1 的 Router ID。R1 收到后发现「我在你的邻居列表里」，状态从 Init 升到 **2-Way**——双向通信建立。在广播网络上，2-Way 之后是否继续升级到 Full，要看双方是不是 DR/BDR 关系。

### 3.2 主从协商：ExStart 与 Exchange

2-Way 之后，路由器想同步数据库，但不能一上来就发一堆 LSA，于是先**主从协商**：

1. 双方都认为自己该当主，在 **ExStart** 状态发空的 DD 报文，里面带自己的 Router ID 和序列号；
2. **Router ID 大的一方成为 Master**，决定 DD 序列号；小的一方成为 Slave，跟着 Master 的序列号走；
3. 进入 **Exchange** 状态：主发 DD（带序列号 N），从回 DD（带同样的序列号 N 确认），主再发 N+1……双方用 DD 交换各自 LSDB 的摘要（LSA 头部：类型、Link State ID、通告路由器、序列号、老化时间）；
4. 每收到一个 DD，对方就知道「你有没有我没有的 LSA」。

### 3.3 补齐数据库：Loading 与 Full

Exchange 结束后，路由器比较对方的摘要和自己的 LSDB：如果发现对方有自己缺少或更新的 LSA，就进入 **Loading** 状态，发 **LSR** 列出要哪些 LSA；邻居用 **LSU** 把完整 LSA 发过来；收到后用 **LSAck** 确认。需要补齐的 LSA 全部收完，状态变成 **Full**——邻接关系建立完成，LSDB 同步完成。

状态机的顺序要背下来：**Down → Init → 2-Way → ExStart → Exchange → Loading → Full**（NBMA 网络在 Down 与 Init 之间还多一个 Attempt）。每个状态都有明确的进入事件和退出事件，排错时卡在哪个状态，往往直接对应某一层的问题。

### 3.4 状态机逐状态：进入条件、退出条件与卡点

| 状态 | 进入条件（触发事件） | 退出 / 迁移条件 | 卡在这里优先查 |
|---|---|---|---|
| **Down** | 进程或接口刚启用，未收到任何 Hello | 收到合法 Hello → Init；NBMA 手工指定邻居后可先进入 Attempt | 物理/协议未 Up；`network` 没命中或反掩码写错；区域、认证、计时器、掩码不一致；ACL（Access Control List，访问控制列表）拦了 224.0.0.5 |
| **Attempt** | 仅 NBMA：已用 `peer` 手工指定邻居，按 Poll 间隔发单播 Hello，还没收到回应 | 收到 Hello → Init；Dead 超时 → Down | 邻居地址写错、虚电路不通、两端网络类型不一致 |
| **Init** | 收到对方 Hello，但邻居列表里没有本机 Router ID | 后续 Hello 里出现自己的 Router ID（2-WayReceived）→ 2-Way；Dead 超时 → Down | 单向链路；组播被过滤；一端认证或计时器不一致；对端未学到本机 |
| **2-Way** | 双方 Hello 都能看到对方，双向通信建立 | 需要建邻接（广播网至少一方是 DR/BDR，P2P/P2MP）→ ExStart；否则停在 2-Way；1-Way → Init | 广播网两个 DROther 正常；P2P 查网络类型；全都停在此查是否优先级全 0 |
| **ExStart** | 开始主从协商：双方发空 DD，带 Router ID、接口 MTU 字段和初始序列号 | 选主从成功（Router ID 大者为 Master，NegotiationDone）→ Exchange | Router ID 冲突；两端 MTU（Maximum Transmission Unit，最大传输单元）不一致且开启 `ospf mtu-enable`；网络类型不一致；单向丢包 |
| **Exchange** | 主从已确定，用 DD 逐条交换 LSA 头部摘要 | DD 交互完成（ExchangeDone）：还有缺失 LSA → Loading；没有 → 直接 Full；序列号错乱 → 退回 ExStart | MTU 不一致丢大 DD；链路丢包；序列号或老化时间异常 |
| **Loading** | 对比摘要后发现缺少或更新 LSA，发 LSR 请求 | 所有请求的 LSA 收到并确认（LoadingDone）→ Full；邻居断开或超时 → Down | 链路差或 ACL 挡了 LSR/LSU；MTU 丢大 LSU；LSDB 异常 |
| **Full** | 双方 LSDB 同步完成，形成邻接关系 | 接口 Down、Dead 超时、收到 1-Way → Down；不再需要邻接（AdjOK）→ 2-Way | 路由不对转查区域、汇总、外部路由或过滤策略 |

补充三个事件：**1-WayReceived**（对方 Hello 里看不到自己）会让邻居退回 Init，**InactivityTimer**（Dead 超时）直接回 Down，**SeqNumberMismatch** 会让 DD 交换退回 ExStart。

### 3.5 卡状态排错：先分层，再定位

排错时不要一上来就重启进程，按从下到上的顺序查：

1. **先看接口有没有进入 OSPF**：`display ospf interface` 里没有对应接口，说明 `network` 没命中（常见是反掩码写成正掩码），或接口没配 IP、被 `shutdown`。
2. **看邻居卡在哪个状态**：`display ospf peer brief` 看状态，`display ospf peer` 看详细字段，`display ospf error` 看报错计数；记下状态再查对应层，不要盲改。
3. **Down / Init**：逐项核对两端 Area ID、Hello/Dead、认证、网络类型和广播网掩码（`display ospf interface` 看 Timer 和网络类型，`display current-configuration interface` 看认证）；确认二层可达、ACL 放行 224.0.0.5、224.0.0.6 和单播报文。
4. **ExStart / Exchange**：核对两端 Router ID 是否冲突（`display ospf brief`）、接口 MTU 是否一致（`display interface`）、是否配置了 `ospf mtu-enable`、两端网络类型是否匹配。必要时抓包看 DD 是否被丢。
5. **Loading**：看 LSR 是否反复重传、LSU 是否被丢，重点查链路质量和 MTU；小 Hello 能过、大报文过不去时就会卡在 Loading。
6. **2-Way**：广播网两个 DROther 停在这里是正常设计；该 Full 的邻居停在 2-Way，查两端网络类型是否一致、广播网是否所有路由器优先级都为 0。改完一处观察一处，必要时再重启 OSPF 进程。

## 4. 核心机制二：DR/BDR 选举与网络类型

### 4.1 为什么需要 DR

以太网是广播网络，一个网段里可能接十几台路由器（比如服务器区接入层）。如果每两台都建立 Full 邻接，N 台路由器就要 N×(N−1)/2 个邻接，每个邻接都要同步 LSDB、泛洪 LSA，开销随路由器数量平方增长，而且同一网段的链路状态会被每对邻接重复描述。

OSPF 的解法是：**每个广播网段选一台 DR 和一台 BDR**。所有路由器（包括 DROther）只和 DR、BDR 建立 Full 邻接；DROther 之间停在 2-Way，互不同步 LSDB。这样：

- 邻接数从 O(N²) 降到 O(N)；
- 网段本身用一条二类 LSA（Network-LSA，由 DR 生成）来描述「本网段有哪些路由器」，而不是每台路由器各说一遍；
- BDR 实时备份 DR 的 LSDB，DR 失效时直接接管，不用重新选。

### 4.2 选举规则与「不可抢占」细节

DR/BDR 的选举发生在 2-Way 阶段，结果写在 Hello 报文的 DR、BDR 字段里随 Hello 通告。规则如下：

1. 优先级高的胜出（华为接口默认 `ospf dr-priority 1`，取值范围 0～255，**0 表示不参与选举**）；
2. 优先级相同，比较 Router ID，大的胜出；
3. 实际过程先选 BDR：当前没有 DR 时 BDR 直接晋升为 DR，再补选新 BDR；最终仍是优先级最高者当 DR、次高者当 BDR；
4. **不可抢占**：选举完成后，新接入一台优先级更高的路由器不会顶掉现有 DR；原来的 DR 故障恢复后也抢不回 DR。只有下一次选举（DR 失效、接口或进程重启、邻居重建）才会重新排名；
5. 接口上手工 `ospf dr-priority 0` 可以让这台路由器永远不当 DR/BDR（常见于接入多台路由器的服务器网段）。注意：**如果广播网上所有路由器优先级都是 0，就没有任何设备能当 DR/BDR，所有邻居都会停在 2-Way，路由学不出来**；
6. 修改优先级不会立即触发重选：在接口下敲完 `ospf dr-priority` 后，现有角色保持不变，直到下一次选举。想让新优先级立刻生效，需要在用户视图执行 `reset ospf process`（会短暂中断邻居）。

组播地址要记清：**`224.0.0.5` 是所有 OSPF 路由器都监听的**（Hello、DR 发的 LSU 等）；**`224.0.0.6` 只有 DR 和 BDR 监听**，DROther 发给 DR/BDR 的报文用 `224.0.0.6`。

### 4.3 网络类型与 DR 的关系

| 网络类型 | 典型链路 | 是否选 DR/BDR | Hello 发送方式 | 默认 Hello / Dead | 配置要点 |
|---|---|---|---|---|---|
| Broadcast | 以太网 | 选 | 组播 224.0.0.5 | 10 秒 / 40 秒 | 以太网默认类型，自动发现邻居 |
| P2P | PPP、HDLC 串口 | 不选，直接建邻接 | 组播 224.0.0.5 | 10 秒 / 40 秒 | 串口默认类型，也可手工修改 |
| NBMA | 帧中继 | 选 | 单播 | 30 秒 / 120 秒 | 需全网状互连，OSPF 进程视图用 `peer` 手工指定邻居 |
| P2MP | 点到多点专线、部分互连的 NBMA | 不选，直接建邻接 | 组播 224.0.0.5 | 30 秒 / 120 秒 | 不会自动识别，必须用 `ospf network-type p2mp` 手工改 |

默认网络类型由链路层决定：以太网接口默认 Broadcast，PPP/HDLC 串口默认 P2P；NBMA 和 P2MP 不会自动识别，必须手工修改接口类型。

**NBMA 细节**：Hello 单播发送，必须手工指定邻居：华为在 OSPF 进程视图用 `peer 10.0.12.2 [ dr-priority 1 ]` 配置，接口下 `ospf timer poll` 控制轮询间隔（默认 120 秒）。NBMA 还要求任意两台路由器逻辑可达（全网状），否则部分邻居起不来。

**P2MP 细节**：可看作对 NBMA 的简化——不要求全网状、不选 DR/BDR，Hello 用组播发送，DD、LSR、LSU、LSAck 用单播，适合星型或部分互连的专线网络。

一条 PPP 串口链路两端默认是 P2P，不需要选举，两端直接到 Full；如果把一端改成 broadcast，就会选举 DR，另一端 p2p 不认 DR 字段，邻居往往停在 2-Way 或 ExStart，无法到 Full——这就是「网络类型不一致」类故障的原理。

## 5. 核心机制三：SPF 算路与路由分类

### 5.1 每台路由器都在算同一张图

LSDB 里的一类 LSA（Router-LSA）描述了「这台路由器有哪些接口、每条链路连到哪台路由器、开销多少、我身上有哪些网段」。所有路由器的 LSDB 在同一个区域内是**完全一致**的——这是链路状态协议的核心承诺。

每台路由器以**自己**为根，用 SPF（Dijkstra）算法跑一遍：

1. 把 LSDB 还原成带权图：顶点是路由器和网段，边是链路，权值是出接口方向的 Cost；
2. 从根（自己）出发，每次选一个到根总开销最小的未处理顶点加入集合；
3. 不断松弛邻居，直到所有顶点都算出最短开销；
4. 把到每个网段的最短路径的「第一跳」写进路由表，下一跳就是邻居的地址，出接口就是连向那个邻居的接口。

因为每台路由器都以自己为根算，所以**去程和回程可能走不同的路径**（非对称路由），这是链路状态协议的常态。

### 5.2 路由表里的 OSPF 路由长什么样

```
[R1] display ip routing-table protocol ospf
Destination/Mask    Proto   Pre  Cost      Flags NextHop         Interface
       10.0.2.0/24  OSPF    10   2           D   10.0.12.2       GigabitEthernet0/0/1
       10.0.3.0/24  OSPF    10   3           D   10.0.12.2       GigabitEthernet0/0/1
```

| 路由代码 | 含义 | 产生方式 |
|---|---|---|
| `O`（intra-area，区域内路由） | 区域内路由 | 由一类、二类 LSA 算出，同区域内的网段 |
| `O IA`（inter-area，区域间路由） | 区域间路由 | 由三类 LSA（ABR 生成）算出，其他区域的网段 |
| `O E1`（External Type 1，外部类型 1） | 外部路由 | 由五类 LSA（ASBR 引入）算出；E1 一路累加内部 Cost |
| `O E2`（External Type 2，外部类型 2） | 外部路由 | 默认类型；只比较外部 Cost，不累加内部 Cost |

华为 `display ospf routing` 对应显示 `Intra-area`、`Inter-area`、`Type1`、`Type2`；`display ip routing-table` 的 Proto 列统一是 `OSPF`，区分类型要看 `display ospf routing`。

Cost 的累加方式：从自己到目的网段沿途所有**出接口** Cost 之和。华为默认参考带宽 100 Mbit/s，百兆、千兆接口 Cost 都是 1；如果网络里有 10M、100M、1000M 混合链路，记得用 `bandwidth-reference` 统一调整，否则 SPF 分不出快慢。

### 5.3 区域划分与 ABR

单区域 OSPF 在几十台路由器时没问题，规模再大就会出现两个问题：每台路由器的 LSDB 都是全网所有 LSA，任何一条链路抖动都会泛洪到全网、触发全网 SPF 重算；路由表里全是明细条目。

区域划分把网络切成若干块：

- **Area 0（骨干区域）**：所有区域间路由都要经过它，所有非骨干区域必须与它相连；Area ID 写成 `0` 或 `0.0.0.0` 等价；
- **ABR**：同时连多个区域（其中至少一个是 Area 0）的路由器，它把区域内的一类、二类 LSA 汇总成三类 LSA（网络汇总）发给其他区域，所以其他区域看到的是「去往某网段的摘要路由」，而不是每个网段背后的详细拓扑；
- **区域内 vs 区域间**：同一个区域内的路由器 LSDB 完全一致；不同区域之间只有三类 LSA 的摘要，看不到对方的拓扑细节。

把路由器按角色分类，判定条件和行为如下：

| 角色 | 判定条件 | 关键行为 |
|---|---|---|
| 内部路由器（Internal Router） | 所有 OSPF 接口属于同一个区域 | 只维护一个区域的 LSDB，不生成三类 LSA |
| ABR | 同时连接两个以上区域，且至少一个接口属于 Area 0 | 维护多个区域的 LSDB，为每个直连区域生成三类 LSA |
| ASBR | 通过重分发引入了外部路由 | 生成五类 LSA；可以是内部路由器，也可以是 ABR |

判定 ABR 的关键不是「配置了几个 `area`」，而是真有两个以上区域活跃、且至少一个接口属于 Area 0。没有 Area 0 或接口未命中，都无法正常转发区域间路由；这种场景要么调整拓扑接到 Area 0，要么用虚连接把非骨干区域逻辑上接到骨干区域。

实验中 R2 的 GE0/0/0 和 LoopBack0 在 Area 0、GE0/0/1 在 Area 1，所以是 ABR：它把 Area 1 的网段以三类 LSA 通告给 Area 0，也反向通告。R1 看不到 R3 的一类 LSA，只能看到 R2 代发的三类 LSA，因此去 `10.0.3.0/24` 的是区域间路由。

另一个细节：**Router ID 必须在整个 OSPF 域内唯一**，而 Area ID 只在接口上配置。区域边界是路由器上的接口，不是物理链路——同一台 ABR 的不同接口属于不同区域。

## 6. 实验：三台路由器多区域 OSPF

### 6.1 拓扑与地址规划

```
PC1 10.0.1.10/24 ── GE0/0/0 ─ R1(Area 0) ── GE0/0/1 10.0.12.1/24 ── 10.0.12.2/24 GE0/0/0 ─ R2(ABR) ── GE0/0/1 10.0.23.2/24 ── 10.0.23.3/24 GE0/0/0 ─ R3(Area 1) ── GE0/0/1 ── PC2 10.0.3.10/24
                              LoopBack0 10.255.0.1/32              LoopBack0 10.255.0.2/32                LoopBack0 10.255.0.3/32
```

| 设备 | 接口 | 地址/掩码 | OSPF 区域 | Router ID |
|---|---|---|---|---|
| R1 | GE0/0/0 | 10.0.1.1/24 | Area 0 | 1.1.1.1 |
| R1 | GE0/0/1 | 10.0.12.1/24 | Area 0 | — |
| R1 | LoopBack0 | 10.255.0.1/32 | Area 0 | — |
| R2 | GE0/0/0 | 10.0.12.2/24 | Area 0 | 2.2.2.2 |
| R2 | GE0/0/1 | 10.0.23.2/24 | Area 1 | — |
| R2 | LoopBack0 | 10.255.0.2/32 | Area 0 | — |
| R3 | GE0/0/0 | 10.0.23.3/24 | Area 1 | 3.3.3.3 |
| R3 | GE0/0/1 | 10.0.3.1/24 | Area 1 | — |
| R3 | LoopBack0 | 10.255.0.3/32 | Area 1 | — |

先认一下接口名：`GE0/0/0` 是 GigabitEthernet0/0/0（千兆以太网接口 0/0/0）的简写；`PC1`、`PC2` 里的 PC 是 Personal Computer（个人计算机）的缩写。R1 是 Area 0 内部路由器，R3 是 Area 1 内部路由器，R2 同时连 Area 0 和 Area 1，是 ABR。PC1 网关 10.0.1.1，PC2 网关 10.0.3.1。

### 6.2 命令对照表

| 命令 | 作用 | 视图 |
|---|---|---|
| `ospf 1 router-id 1.1.1.1` | 启动 OSPF 进程 1 并指定 Router ID | 系统视图 |
| `area 0` / `area 1` | 进入区域视图 | OSPF 视图 |
| `network 10.0.12.0 0.0.0.255` | 把接口所在网段宣告进本区域（反掩码） | 区域视图 |
| `peer 10.0.12.2 dr-priority 1` | NBMA 网络手工指定邻居（4.3 介绍，本实验不用） | OSPF 进程视图 |
| `ospf dr-priority 100` | 修改接口 DR 优先级 | 接口视图 |
| `ospf network-type p2p` | 修改接口网络类型 | 接口视图 |
| `ospf timer poll 120` | 修改 NBMA 轮询间隔（4.3 介绍） | 接口视图 |
| `reset ospf process` | 重启 OSPF 进程，触发重新建邻和重新选举 | 用户视图 |
| `display ospf peer brief` | 查看邻居与邻接状态 | 任意视图 |
| `display ospf interface` | 查看接口的 OSPF 参数（Cost、DR/BDR、Timer） | 任意视图 |
| `display ospf brief` | 查看进程与 Router ID 概览 | 任意视图 |
| `display ospf lsdb` | 查看 LSDB 中的 LSA | 任意视图 |
| `display ospf routing` | 查看 OSPF 算出的路由 | 任意视图 |
| `display ospf error` | 查看 OSPF 报文错误统计（排错用） | 任意视图 |
| `display ip routing-table protocol ospf` | 查看路由表中的 OSPF 路由 | 任意视图 |

### 6.3 第 1 步：配置 R1

```
system-view
sysname R1
interface GigabitEthernet0/0/0
 ip address 10.0.1.1 24
interface GigabitEthernet0/0/1
 ip address 10.0.12.1 24
interface LoopBack0
 ip address 10.255.0.1 32
quit
ospf 1 router-id 1.1.1.1
 area 0
  network 10.0.1.0 0.0.0.255
  network 10.0.12.0 0.0.0.255
  network 10.255.0.1 0.0.0.0
 quit
quit
```

`network` 命令用的是**反掩码**（0 表示必须匹配）：`10.0.12.0 0.0.0.255` 表示「10.0.12.0/24 这个网段」，`10.255.0.1 0.0.0.0` 表示「单个地址 10.255.0.1/32」。接口地址落在某个 `network` 范围内，该接口就参与 OSPF 并宣告进对应区域。反掩码的逐位匹配规则和常见错法在 6.8 单独展开。

### 6.4 第 2 步：配置 R2（ABR）

```
system-view
sysname R2
interface GigabitEthernet0/0/0
 ip address 10.0.12.2 24
interface GigabitEthernet0/0/1
 ip address 10.0.23.2 24
interface LoopBack0
 ip address 10.255.0.2 32
quit
ospf 1 router-id 2.2.2.2
 area 0
  network 10.0.12.0 0.0.0.255
  network 10.255.0.2 0.0.0.0
 quit
 area 1
  network 10.0.23.0 0.0.0.255
 quit
quit
```

R2 的 GE0/0/0 和 LoopBack0 在 Area 0，GE0/0/1 在 Area 1，所以 R2 自动成为 ABR。注意 LoopBack0 要宣告进 Area 0，否则 R1 学不到 `10.255.0.2/32`，但邻居关系和业务转发不受影响。

### 6.5 第 3 步：配置 R3

```
system-view
sysname R3
interface GigabitEthernet0/0/0
 ip address 10.0.23.3 24
interface GigabitEthernet0/0/1
 ip address 10.0.3.1 24
interface LoopBack0
 ip address 10.255.0.3 32
quit
ospf 1 router-id 3.3.3.3
 area 1
  network 10.0.23.0 0.0.0.255
  network 10.0.3.0 0.0.0.255
  network 10.255.0.3 0.0.0.0
 quit
quit
```

### 6.6 验证

在 R1 上：

```
display ospf peer brief
display ospf interface
display ospf lsdb
display ip routing-table protocol ospf
```

预期现象：

1. `display ospf peer brief`：R1 与 R2 的邻居关系是 `Full`；R1—R2 是以太网链路时，因 Router ID 2.2.2.2 > 1.1.1.1，R2 成为 DR、R1 成为 BDR。
2. `display ospf interface`：GE0/0/1 的 Cost 是 1（默认参考带宽 100M），网络类型 Broadcast，Timer 是 Hello 10 / Dead 40。
3. `display ospf lsdb`：R1 的 LSDB 里能看到一类 LSA（R1、R2 自己产生）、二类 LSA（DR 产生）、三类 LSA（R2 作为 ABR 为 Area 1 的网段生成），但看不到 R3 的一类 LSA——那是 Area 1 内部的事，被 R2 挡在了区域外。
4. `display ip routing-table protocol ospf`：R1 到 10.0.23.0/24、10.0.3.0/24、10.255.0.3/32 的路由是 `OSPF`（区域间，O IA），下一跳 10.0.12.2。

连通性：PC1 `ping 10.0.3.10` 应通；`tracert 10.0.3.10` 路径为 10.0.1.1 → 10.0.12.2 → 10.0.23.3 → 10.0.3.10。

### 6.7 观察 DR 与网络类型

默认情况下 R2 的 Router ID 2.2.2.2 更大，所以 R2 是 DR、R1 是 BDR。在 R1 的 GE0/0/1 上把优先级调到 200：

```
[R1] interface GigabitEthernet0/0/1
[R1-GigabitEthernet0/0/1] ospf dr-priority 200
[R1-GigabitEthernet0/0/1] quit
```

直接改优先级不会触发重选（不可抢占）：此时 `display ospf interface GigabitEthernet0/0/1` 里 DR 仍然是 R2，`Pri` 字段已经变成 200。要让新优先级参与选举，在 R1 和 R2 的用户视图分别执行 `reset ospf process`（提示确认时输入 `y`，会短暂中断邻居）：

```
<R1> reset ospf process
<R2> reset ospf process
```

等邻居重新到 Full 后，R1 优先级 200 高于 R2 的 1，R1 成为 DR，R2 成为 BDR。再验证抢占：在 R2 的 GE0/0/1 上配置 `ospf dr-priority 255`，只重启 R2 时 R2 不会抢走 R1 的 DR（最多接替 BDR）；把 R1、R2 都重启 OSPF 进程后，R2（255）才会成为 DR，R1（200）成为 BDR。

### 6.8 network 与反掩码：精确匹配和非精确匹配

`network` 命令的完整形式是 `network ip-address wildcard-mask`：路由器拿**接口的 IP 地址**和 `ip-address` 逐位比较，反掩码中为 0 的位必须相同，为 1 的位不关心。它不是「宣告一条任意路由」，而是「圈出哪些接口加入 OSPF 的哪个区域」；接口被命中后，宣告出去的前缀和掩码取自接口配置本身，而不是反掩码的长度。

| 写法 | 匹配范围 | 结果 |
|---|---|---|
| `network 10.0.12.0 0.0.0.255` | 10.0.12.0～10.0.12.255 | 精确匹配 /24，10.0.12.1/24 被命中 |
| `network 10.0.12.1 0.0.0.255` | 同上 | 网段位可写主机位，只比较 0 位 |
| `network 10.0.12.0 0.0.255.255` | 10.0.x.x | 非精确匹配，10.0.23.2 也会命中 |
| `network 10.0.12.0 0.0.0.3` | 10.0.12.0～10.0.12.3 | 匹配 /30 互联链路 |
| `network 10.0.12.0 255.255.255.0` | 最后一段必须为 0 | 正掩码写反，10.0.12.1 匹配不上，接口不参与 OSPF |

`10.255.0.1 0.0.0.0` 是精确匹配单个 /32 地址的写法，常用于 LoopBack。反掩码可以和接口掩码不一致（例如 /24 接口仍可被 `0.0.255.255` 命中），但工程上建议让 `network` 范围和接口网段对齐；同一接口被不同区域的多条 `network` 命中时，设备按最精确（范围最小）的一条生效。

### 6.9 加练：在广播网段上观察 2-Way（选做）

默认拓扑每个网段只有两台路由器，看不到 2-Way。把 R1—R2 直连链路换成一台二层交换机，再接入 R4（GE0/0/0：10.0.12.4/24，LoopBack0：10.255.0.4/32，Router ID 4.4.4.4，Area 0）：

```
system-view
sysname R4
interface GigabitEthernet0/0/0
 ip address 10.0.12.4 24
 ospf dr-priority 0
interface LoopBack0
 ip address 10.255.0.4 32
quit
ospf 1 router-id 4.4.4.4
 area 0
  network 10.0.12.0 0.0.0.255
  network 10.255.0.4 0.0.0.0
 quit
quit
```

把 R1 的 GE0/0/1 优先级改回 1，R2 的 GE0/0/0 也配成 `ospf dr-priority 0`，然后在三台路由器上执行 `reset ospf process`。此时只有 R1 优先级非 0，R1 成为 DR，没有 BDR；R2、R4 都是 DROther。在 R4 上看 `display ospf peer brief`：与 R1 是 `Full`，与 R2 是 `2-Way`。

## 7. 考点与必背

| 等级 | 要掌握的内容 |
|---|---|
| **★★★ 必须背** | OSPF 是链路状态协议、IP 协议号 89、华为默认 Preference 10；五种报文（Hello、DD、LSR、LSU、LSAck）；七个邻居状态顺序（Down、Init、2-Way、ExStart、Exchange、Loading、Full）及 2-Way、ExStart、Loading 的卡点；Hello/Dead 时间（广播与 P2P 10/40 秒，NBMA 与 P2MP 30/120 秒）；DR/BDR 选举（优先级大者优、相同比 Router ID、不可抢占、优先级 0 不参选、广播网全 0 选不出 DR）；组播 224.0.0.5 与 224.0.0.6；Router ID 选举顺序；Cost 公式与默认参考带宽 100 Mbit/s；区域划分与 ABR（至少一个接口在 Area 0）；O / O IA / O E1 / O E2 的含义；`network` 反掩码规则 |
| **★★ 会用** | `ospf 1 router-id`、`area`、`network 反掩码`、`ospf dr-priority`、`ospf network-type`、`ospf mtu-enable`；`peer ip-address [ dr-priority ]` 配置 NBMA 邻居；`reset ospf process` 触发重新选举；`display ospf peer brief`、`display ospf interface`、`display ospf brief`、`display ospf error`、`display ospf lsdb`、`display ospf routing`、`display ip routing-table protocol ospf` 的解读；按「卡在哪个状态」分层排错；P2P 与 P2MP 不选 DR |
| **★ 了解** | RIP 的局限与 OSPF 的历史（RFC 1131、RFC 2328）；NBMA 的 Attempt 状态；OSPFv3 与 IPv6（Day 25）；NSSA（Not-So-Stubby Area，非完全末梢区域）与七类 LSA 预告（Day 10）；虚连接；SPF 树的非对称路由现象；`bandwidth-reference` 调整参考带宽 |

### 7.1 记忆口诀

- **「Hello 10，Dead 40；NBMA、P2MP 30 和 120」**：计时器。
- **「Down Init 2Way，ExStart Exchange Loading Full」**：七个状态按顺序背，Attempt 只在 NBMA 出现。
- **「先比优先级，再比 Router ID；选上不撒手」**：DR/BDR 选举，注意不可抢占。
- **「5 给所有，6 给 DR」**：224.0.0.5 所有 OSPF 路由器监听，224.0.0.6 只有 DR/BDR 监听。
- **「手工 LoopBack 物理口，Router ID 取最大」**：Router ID 选举顺序。
- **「一类二类在区内，三类跨区，五类外部」**：LSA 类型与路由代码对应。

:::exam 考试速记
邻居状态题用「缺什么卡在哪」：收不到对方 Hello 卡 Init，双向但都是 DROther 停 2-Way 正常，主从协商不过卡 ExStart（想 Router ID 冲突，或开启 MTU 检查后两端 MTU 不一致），摘要交换卡 Exchange，要 LSA 卡 Loading。DR 选举题先看优先级是否为 0，再比优先级数值大小，再比 Router ID，最后注意「不可抢占」以及广播网全 0 会选不出 DR。Cost 题用参考带宽除以接口带宽、不足 1 取 1，默认 100 Mbit/s 时百兆千兆都是 1。区域题记住「所有非骨干区域必须接 Area 0，ABR 至少一个接口在 Area 0」。反掩码题把掩码取反，0 必须一样、1 随便，`network` 圈的是接口不是任意路由。
:::

### 7.2 高频易错点清单

| <span class="mark-bad">常见误解</span> | <span class="mark-good">正确理解</span> |
|---|---|
| 广播网络上的邻居建立后一定是 Full | 两个 DROther 之间停在 2-Way 是正常设计；只有 DR/BDR 与所有路由器建 Full，Full 才叫邻接（Adjacency） |
| DR 选举后，优先级更高的新路由器接入会抢走 DR | DR/BDR 选举不可抢占，新来的高优先级路由器只能等下一次选举；原 DR 恢复也抢不回去 |
| 优先级 0 只是优先级最低，仍可能当 DR | 优先级 0 表示不参与 DR/BDR 选举；而且广播网如果所有路由器都是 0，就选不出 DR/BDR，邻居全停 2-Way |
| Router ID 是接口 IP，接口变 Router ID 跟着变 | Router ID 一旦选定就固定，直到 OSPF 进程重启或手工修改；建议配 LoopBack + 手工 `router-id` |
| Hello 时间不一致也能建立邻居 | Hello/Dead、Area ID、认证、广播网掩码等参数必须完全一致，否则 Hello 被丢弃，邻居起不来 |
| DD 报文携带完整的 LSA | DD 只带 LSA 头部摘要，完整 LSA 靠 LSR/LSU 传递，LSU 由 LSAck 确认 |
| `network` 后面跟的是正掩码，或者它用来宣告任意一条路由 | `network` 用反掩码（0 必须匹配、1 任意）圈定参与 OSPF 的接口，宣告出去的前缀和掩码取自接口配置 |
| 所有网络类型都要选 DR/BDR | P2P、P2MP 不选 DR，邻居直接建到 Full；只有 Broadcast 和 NBMA 需要选 DR/BDR |

## 8. 自测题（3 题） {#quiz}

**1.【单选】** OSPF 广播网络上，R1（Router ID 1.1.1.1，优先级 1）、R2（Router ID 2.2.2.2，优先级 1）、R3（Router ID 3.3.3.3，优先级 0）同时启动并建立邻居。DR 和 BDR 分别是：

A. R1 是 DR，R2 是 BDR  
B. R2 是 DR，R1 是 BDR  
C. R2 是 DR，R3 是 BDR  
D. R1 是 DR，R3 是 BDR

**2.【单选】** 两台路由器通过以太网口直连，配置了同一区域、同一网段的 OSPF，但邻居关系一直停在 ExStart 状态。最可能的原因是：

A. 两端接口的 DR 优先级都为 0  
B. 两端接口 MTU 不一致（开启 DD MTU 检查时），或 Router ID 冲突  
C. 两端 Hello 时间不一致  
D. 两端接口的 OSPF 网络类型都是 broadcast

**3.【多选】** 关于 OSPF 的 Router ID、Cost、区域与邻接关系，下列说法正确的有：

A. 手工配置的 `router-id` 优先级最高，其次是最大的 LoopBack 接口地址，再次是最大的物理接口地址  
B. OSPF 默认参考带宽是 100 Mbit/s，此时百兆和千兆接口的 Cost 都是 1  
C. 所有非骨干区域都必须与 Area 0 相连，ABR 至少有一个接口属于 Area 0  
D. 广播网络中两个 DROther 之间停在 2-Way 属于异常，需要调整优先级让它们进入 Full

## 自测题答案与解析 {#quiz-answers}

**1. 答案：B。** 优先级 0 的 R3 不参与选举；R1、R2 优先级同为 1，比较 Router ID，2.2.2.2 > 1.1.1.1，所以 R2 当选 DR，R1 当选 BDR。A 把 Router ID 的大小比反；C 错在 R3 优先级 0 不参选；D 同理。

**2. 答案：B。** ExStart 是主从协商阶段，典型原因是两端 Router ID 冲突，或开启 `ospf mtu-enable` 后两端 MTU 不一致导致大 DD 被丢弃，B 正确。A 错在 DR 优先级为 0 只影响 DR 选举，不影响主从协商；C 错在 Hello 时间不一致会导致 Hello 被丢弃，邻居根本走不到 ExStart；D 是正常配置，不会导致卡在 ExStart。

**3. 答案：A、B、C。** A 对应 Router ID 选举顺序：手工 router-id > 最大 LoopBack > 最大物理接口；B 对应 Cost 公式，100 Mbit/s ÷ 100 Mbit/s = 1、100 Mbit/s ÷ 1000 Mbit/s 小于 1 取 1，所以百兆千兆都是 1；C 对应区域规则：非骨干区域必须接 Area 0，ABR 至少有一个接口在 Area 0。D 错误：广播网络中 DROther 之间只保持 2-Way 邻居关系、不互相同步 LSDB 是正常设计，不需要也不能通过调优先级强行让它们 Full——它们都只与 DR/BDR 建 Full。

---

**下一章预告**：Day 9 把今天的 LSDB 拆开细看——六种 LSA（一类到五类、七类）分别由谁产生、在哪个范围泛洪、Link State ID 是什么意思、怎么用 `display ospf lsdb` 一条条读出来。今天先把「区域内一类二类、区域间三类、外部五类」这个大框架记住，明天逐个击破。
