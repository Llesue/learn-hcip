# Day 11 · OSPF 故障排查 {#day-11}

<p class="chapter-sub">OSPF = Open Shortest Path First（开放最短路径优先）<br/>MTU = Maximum Transmission Unit（最大传输单元）<br/>RID = Router ID（路由器标识）<br/>DR / BDR = Designated Router / Backup Designated Router（指定路由器 / 备份指定路由器）</p>

:::key 一句话记住
OSPF（Open Shortest Path First，开放最短路径优先）排错按「四层管道 + 状态机定位」走：先看邻居卡在哪个状态（Down、Init、2-Way、ExStart、Exchange、Loading），一个状态对应一类原因；邻居 Full 后查 LSDB（Link State Database，链路状态数据库）缺哪类 LSA（Link State Advertisement，链路状态通告），顺着生产这类 LSA 的角色往上查；路由表里有却 ping 不通，再查回程路由、ACL（Access Control List，访问控制列表）、NAT（Network Address Translation，网络地址转换）、MTU 与二层解析。每一步先 `display` 拿证据再改配置。
:::

:::note 范围提示
Day 11 对应 H12-821（Core，核心方向）里「OSPF 故障处理」的考点。考试常给一段现象（「邻居停在 ExStart」「邻居 Full 但学不到外部路由」「R1 有路由但 ping 不通」），问最可能的原因或排查命令。今天只把 Day 8～10 的知识反过来用。
:::

## 0. 今天要解决什么问题

远航贸易总部网管接到三个报修：

- 分公司说「我们和总部之间的 OSPF 邻居起不来，一直卡在某个状态」；
- 财务部说「能 ping 通总部的服务器，但访问不了分公司的报销系统，路由表里好像没有那条路由」；
- 研发部说「能 ping 通外网，但访问公司新上的云服务特别慢，明明有更快的链路」。

这些现象都能归到四类：**邻居建立不起来、邻居起来了但路由缺失、路由有了但不通、路由有但路径不优**。它们分别落在「邻居、数据库、路由表、转发」四层里，顺序不能乱跳：邻居没起来时查路由表，看到的只是残缺结果。今天把这些排查套路在实验里逐项破坏再修复。

## 1. 来历：为什么 OSPF 排错能「按状态定位」

OSPF 的状态机（Neighbor State Machine）本质上是**协议协商的进度条**：每个状态代表双方完成了某一步约定，哪一步没完成，就说明那一步需要的条件不满足。这是 OSPF 排错比 RIP（Routing Information Protocol，路由信息协议）容易的根本原因——RIP 只有一个「邻居」概念，出问题只能抓包猜；OSPF 会明确告诉你「我卡在主从协商」或者「我卡在要 LSA」。

OSPFv2 在 RFC（Request for Comments，互联网标准文档）2328 中定稿，把邻居状态、报文格式和错误处理写得很细。Hello 参数不匹配、DD（Database Description，数据库描述报文）里的 MTU 不一致、认证失败，协议栈通常不会弹窗报错，而是计入错误计数器，由 `display ospf error` 读取。**状态告诉你卡在哪一步，计数器告诉你报文为什么被丢掉。**

## 2. 术语逐个讲

### 2.1 邻居、报文与状态

:::term 状态机定位法 | Neighbor State Troubleshooting（邻居状态排错法）
先用 `display ospf peer brief` 看邻居停在哪个状态：Down → 查链路、区域、Hello 参数、认证、ACL、接口宣告；Init → 查单向通信；2-Way 该 Full 却不是 → 查网络类型与 DR（Designated Router，指定路由器）/ BDR（Backup Designated Router，备份指定路由器）选举；ExStart → 查 MTU 与 Router ID 冲突；Exchange / Loading → 查链路质量、MTU 与 LSA 过滤。
:::

:::term Hello 参数五要素 | Hello Parameter Mismatch（问候参数不匹配）
Hello 报文里的 **Area ID（区域标识）**、**Hello 与 Dead 间隔**、**认证类型与密码**、**广播网络掩码**、**区域选项（Stub / NSSA = Not-So-Stubby Area，不完全末梢区域标志）** 必须一致。任一项不一致，Hello 被丢弃，邻居停在 Down；用 `display ospf interface` 对比两端，用 `display ospf error` 看哪类计数在涨。
:::

:::term RID | Router ID（路由器标识）
OSPF 域内唯一标识一台路由器的 32 位数字，格式和 IP（Internet Protocol，互联网协议）地址一样。选取顺序：手工 `router-id` 优先，其次最大的 LoopBack 地址，再次最大的物理接口地址。RID 选定后要重启 OSPF 进程才变化；两台设备 RID 相同会卡在 ExStart 或出现 LSA 互相覆盖。
:::

:::term DD | Database Description（数据库描述报文）
ExStart 阶段交换的报文，只携带 LSDB 摘要。双方先用空的 DD 做**主从协商**：Router ID 大的一方当 Master 决定序列号，小的一方当 Slave 确认；然后进入 Exchange 逐条交换摘要。DD 头部的 MTU 字段在华为 VRP（Versatile Routing Platform，通用路由平台）上默认填 0，不比较；配了 `ospf mtu-enable` 才填真实 MTU 并检查。
:::

:::term MTU | Maximum Transmission Unit（最大传输单元）
接口一次能发送的最大 IP 报文长度，以太网默认 1500 字节。两端 MTU 不一致时大报文被丢弃，OSPF 中表现为 DD 重传、邻居卡在 ExStart 或 Exchange。华为设备默认不在 DD 中比较 MTU，只改接口 MTU 通常不会让邻居断开，只有开启 `ospf mtu-enable`（或对接携带真实 MTU 的其他厂商设备）才会卡住；路径中间 MTU 偏小会造成「小包通、大包不通」。
:::

:::term 静默接口 | Silent Interface（静默接口）
在 OSPF 进程视图用 `silent-interface` 指定接口后，该接口不再收发 OSPF 报文，但所在网段仍被宣告进 OSPF，常用于终端或防火墙网段。**静默接口本身不是故障**，但误配在互联接口上邻居就永远起不来；用 `display current-configuration | include silent` 检查。
:::

### 2.2 数据库、通告与角色

:::term LSDB | Link State Database（链路状态数据库）
一台路由器收到的所有 LSA 集合，描述整个区域的拓扑和外部路由。同一区域的路由器泛洪完成后 LSDB 应完全一致，邻居 Full 就是双方 LSDB 同步完成。排错时：**LSDB 有、路由表无，问题多在本机策略或算路；LSDB 也无，问题在产生者或泛洪路径。**
:::

:::term ASBR | Autonomous System Boundary Router（自治系统边界路由器）
把 OSPF 域外路由通过 `import-route` 引入 OSPF 的路由器，负责产生五类 LSA（NSSA 内先产生七类）。外部路由缺失时，先在 ASBR 确认源路由是否存在、`import-route` 是否配置、有没有被 `filter-policy export` 过滤；再看接收侧区域是不是 Stub 或 Totally Stub。
:::

:::term ABR | Area Border Router（区域边界路由器）
同时连接多个 OSPF 区域、且至少有一个接口在 Area 0 的路由器。它在区域间生成和转发三类 LSA，并为其他区域生成定位 ASBR 的四类 LSA，还承担区域汇总与默认路由下发。区域间路由缺失时，先确认 ABR 是否连到 Area 0、区域类型是否匹配，再看汇总和过滤。
:::

:::term LSA | Link State Advertisement（链路状态通告）
LSDB 的基本条目：一类 Router-LSA 描述直连链路，二类 Network-LSA 由 DR 产生描述广播网段，三类 Summary-LSA 描述区域间网段，四类 ASBR-Summary-LSA 定位 ASBR，五类 AS-LSA 描述外部路由，七类 NSSA-LSA 在 NSSA 内描述外部路由。缺路由时先确定缺哪类 LSA，再找产生者：一类看每台路由器，二类看 DR，三四类看 ABR，五类看 ASBR，七类看 NSSA 内的 ASBR。
:::

### 2.3 转发与路径

:::term 回程路由缺失 | Missing Return Route（回程路由缺失）
「去程通、回程不通」是「路由有了但不通」最常见的原因：源端有去目的网段的路由，目的端却没有回源路由。排查时两端分别执行 `display ip routing-table <对端地址>`，并在源端用 `ping -a <源地址> <目的地址>` 验证。
:::

:::term 次优路径 | Suboptimal Path（次优路径）
路由存在但不是最优，常见原因：接口 Cost 没按带宽调整（默认参考带宽 100 Mbit/s，百兆和千兆 Cost 都是 1）；外部路由类型 E1（External Type 1，第一类外部路由）与 E2（External Type 2，第二类外部路由）混用；多 ABR 时三类 LSA 的 Cost 不同；多出口时默认路由或五类 LSA 被错误引入；更具体的明细路由抢了汇总路由。用 `display ospf routing`、`display ip routing-table`、`tracert` 对比实际路径。
:::

## 3. 核心机制一：四层管道与五条核心命令

### 3.1 四层管道：从 Hello 到 ping 通

排错最常见的错误是「瞎改配置」：邻居起不来就乱删乱加。把 OSPF 当成一条流水线，从上游往下游查，**一层不通不跳到下一层**：

```
① 邻居  Hello 通不通，状态到没到 Full
② 数据库 LSDB 里该有的 LSA 有没有
③ 路由表 OSPF 算出的路由装没装进全局路由表
④ 转发  去程、回程、策略、MTU、二层通不通
```

| 层 | 关键命令 | 通过标准 | 不通过时看哪里 |
|---|---|---|---|
| ① 邻居 | `display ospf peer brief`、`display ospf interface`、`display ospf error` | 应该建邻接的邻居为 Full | 第 4 节状态机定位 |
| ② 数据库 | `display ospf lsdb`、`display ospf lsdb <类别> <ID>` | 需要的 LSA 都在 LSDB 中 | 第 5 节：产生者、区域类型、过滤 |
| ③ 路由表 | `display ospf routing`、`display ip routing-table protocol ospf` | 目标网段以 `O`、`O IA`（Inter-Area，区域间）、`O E1/E2` 出现 | 第 5 节：本机过滤、汇总、优先级 |
| ④ 转发 | `display ip routing-table <IP>`、`ping -a`、`tracert` | 源和目的双向可达、大包也通 | 第 6 节：ACL、NAT、MTU、二层解析 |

一句话记法：**邻居 Full 才算开始，LSDB 有才算有情报，路由表有才算算出结果，ping 通才算真正可用。**

### 3.2 五条核心命令与输出解读

排错不靠猜，靠的是每条命令里具体的那一列。下面五条先记「看哪一列」，再看完整输出。

**（1）`display ospf peer brief` 与 `display ospf peer`**

前者给出邻居清单和状态，后者给出细节（DR/BDR 身份、Dead 计时器剩余时间等）。字段示意：

```
Area Id          Interface                Neighbor id      State
0.0.0.0          GigabitEthernet0/0/0     1.1.1.1          Full
0.0.0.1          GigabitEthernet0/0/1     3.3.3.3          Full
```

- `Area Id`：邻居所属区域，必须与对端接口一致；不一致时不会出现这条邻居。
- `Interface`：本端接口，用来判断哪条链路出问题。
- `Neighbor id`：对端 Router ID，若等于本机 RID 基本可确认冲突。
- `State`：正常为 `Full`；广播网两个 DROther 之间 `2-Way` 属正常；`Init`、`ExStart`、`Exchange`、`Loading` 各有含义。返回为空说明没建起邻居，先查 Hello 收发。

**（2）`display ospf interface [接口]`**

回答两个问题：**接口有没有被宣告进 OSPF**，以及**它的 OSPF 参数是什么**。互联接口不在输出里，说明 `network` 没匹配（常见是反掩码写错）、被静默、接口 Down 或区域配错。重点看：

| 字段 | 含义 | 异常信号 |
|---|---|---|
| `Area` | 接口所属区域 | 两端不一致邻居建不起来 |
| `Type` | 网络类型（Broadcast 广播、P2P = Point-to-Point 点对点等） | 两端不一致会卡 2-Way 或无法进入 ExStart |
| `Cost` | 接口 OSPF 开销 | 与带宽不匹配导致次优路径 |
| `State` | DR、BDR、DROther（DR Other，非 DR/BDR 的路由器）或 P2P | 广播网两端都是 DROther 时查 DR 选举 |
| `Priority` | DR 选举优先级，0 表示不参选 | 全段为 0 选不出 DR |
| `Timers` | Hello、Dead 间隔 | 两端不一致直接停在 Down |
| `MTU` | 接口 MTU | 与对端不一致时结合 `ospf mtu-enable` 判断 |

**（3）`display ospf lsdb` 及按类型过滤**

排错时用 `display ospf lsdb router <RID>`、`display ospf lsdb summary <网段>`、`display ospf lsdb ase <外部网段>`、`display ospf lsdb nssa` 精确查看。字段示意：

```
Type      LinkState ID      AdvRouter       Age  Len   Sequence     Metric
Router    2.2.2.2           2.2.2.2         312  48    80000005     1
Network   10.0.12.2         2.2.2.2         310  32    80000003     0
Sum-Net   10.0.3.0          2.2.2.2         305  28    80000001     1
Sum-Asbr  3.3.3.3           2.2.2.2         304  28    80000001     1
External  198.51.100.0      3.3.3.3         298  36    80000001     1
```

- `Type`：`Router` / `Network` 产生区域内路由，`Sum-Net` 产生区域间路由，`Sum-Asbr` 定位 ASBR，`External` 产生外部路由，`NSSA` 只在 NSSA 内出现。
- `LinkState ID`：一类是 Router ID，二类是 DR 接口地址，三、五类是目的网段，四类是 ASBR 的 Router ID。
- `AdvRouter`：通告路由器；缺 LSA 时顺着它找产生者：三类找 ABR，四类找 ABR，五类找 ASBR。
- `Age`：0～1800 秒之间刷新，接近 3600 秒（MaxAge）说明正在撤销或产生者已消失。
- `Sequence` 与 `Metric`：前者判断新旧，后者进入 SPF（Shortest Path First，最短路径优先）计算。

**（4）`display ospf error`**

按错误类型统计被丢弃的 OSPF 报文数量，常见计数有 Hello 计时器不匹配、区域 ID 不匹配、认证失败、MTU 不匹配等。先看哪项在涨，再对照两端配置；复现前可用 `reset ospf counters` 清零（以 `?` 为准）。它统计的是本机收到的非法报文，单向故障时可能只有一端增长甚至两端都不涨，要结合邻居状态判断。

**（5）`display ospf routing`**

显示 OSPF 自己算出的路由：目的网段、Cost、路由类型、下一跳、出接口和区域。它和 `display ip routing-table protocol ospf` 的区别是：前者是「OSPF 算出了什么」，后者是「最终装进全局路由表的有哪些」。前者有而后者没有，查路由优选；LSDB 有而前者没有，查 SPF 算路与过滤。

## 4. 核心机制二：按状态机定位

### 4.1 七个状态与各自最常见的原因

邻居状态按顺序是 **Down → Init → 2-Way → ExStart → Exchange → Loading → Full**。广播网络上两个 DROther 之间停在 2-Way 是正常设计。下表把每个状态「完成了什么」和「卡住时的原因」放在一起：

| 状态 | 已经完成了什么 | 卡在这里的常见原因 |
|---|---|---|
| **Down** | 还没收到合法的 Hello | 物理或二层不通；接口没被 `network` 覆盖；Area ID、Hello / Dead、认证、广播掩码、区域选项不一致；互联口静默；ACL 拦截 `224.0.0.5` 或协议号 89 |
| **Init** | 收到 Hello，但对方 Hello 里没有我 | 单向通信：一端 ACL 只拦出方向；一端刚启动；单向光纤故障；单向组播过滤 |
| **2-Way** | 双向通信建立，广播网完成 DR / BDR 选举 | 双方都是 DROther 属正常；该 Full 却不是：网络类型不一致；全段优先级为 0 选不出 DR；DR 选举尚未完成 |
| **ExStart** | 开始主从协商，准备交换 DD | MTU 不一致且开启 `ospf mtu-enable`（或对端携带真实 MTU）；Router ID 冲突；DD 被 ACL 或中间设备丢弃 |
| **Exchange** | 主从已确定，交换 DD 摘要 | 链路丢包或闪断导致 DD 重传；大 DD 被丢；RID 冲突导致序列号错乱；接口中途复位 |
| **Loading** | 向邻居索要并补齐缺失 LSA | 链路丢包导致请求与回复传不完；大 LSA 超过路径 MTU；邻居反复震荡；LSA 处于 MaxAge |
| **Full** | LSDB 同步完成，邻接建立 | 曾经 Full 又掉线：Dead 计时器内没收到 Hello；接口 shutdown；链路质量恶化 |

### 4.2 Down 与 Init：先分清「没收到」还是「只收到一边」

**Down** 说明 Hello 没到对端，或到了但被判非法丢弃。排查顺序是「先二层，后参数」：用 `display ip interface brief` 确认接口 Up、IP 与掩码正确，跨交换机时确认 VLAN（Virtual Local Area Network，虚拟局域网）和 Trunk 放行；用 `display ospf interface` 确认互联接口在列表里，不在就是没宣告；两端对比 Hello 五要素并用 `display ospf error` 看计数；最后查 ACL 是否拦了 `224.0.0.5`（OSPF 直接封装在 IP 中，**协议号是 89**）以及接口是否静默。

**Init** 的含义是「我收到了你的 Hello，但你的 Hello 里还没有我」，几乎总是单向问题。常见于一边 ACL 只拦出方向、一边刚启动、单向光纤故障。两端同时看 `display ospf peer brief`：往往一端显示 `Init`，另一端连邻居条目都没有。这时应查「为什么 Hello 发不出去」，而不是改 Hello 计时器。

### 4.3 2-Way：先别急着修

**DROther 与 DROther** 广播网上不建邻接，停在 2-Way 正常；**DR / BDR 与 DROther** 应升级到 Full；**P2P 链路**正常直接到 Full，停 2-Way 说明网络类型不一致。该 Full 却不 Full 时，查两端网络类型，以及是否全段 DR 优先级都为 0 选不出 DR。DR / BDR 选举**不可抢占**，改优先级后要等重新选举才生效。

### 4.4 ExStart 与 Exchange：主从协商和 DD 交换

ExStart 阶段双方都认为自己是 Master：**Router ID 大的一方成为 Master**，决定 DD 序列号；另一方成为 Slave 确认。协商成功后进入 Exchange，交换 LSDB 的 LSA 目录摘要。

DD 头部有 MTU 字段。**华为 VRP 默认填 0**，不比较 MTU；只有接口配了 `ospf mtu-enable`，才填真实 MTU 并检查对端 MTU 是否超过本端接口 MTU。常见困惑是**只改一端 MTU 邻居照样 Full**：因为两端都没开 `ospf mtu-enable` 时 DD 的 MTU 字段都是 0，协议不比较，问题可能隐藏到转发阶段变成「小包通、大包不通」。要稳定复现卡 ExStart，应让两端 MTU 不同，并至少让 MTU 较大的一端（或两端都）开启 `ospf mtu-enable`：MTU 小的一端收到「对端 MTU 1500」的 DD，超过本地 1400 直接丢弃，双方反复重传。

另一个原因是 **Router ID 冲突**：RID 相同，双方都认为自己是 Master，序列号谈不拢，邻居卡 ExStart 或反复震荡。用 `display ospf peer` 看邻居 RID 是否等于本机 RID；改 RID 后必须重启 OSPF 进程才生效。Exchange 卡住则是 DD 摘要没传完：丢包、接口频繁 Up / Down、大 DD 被丢都会表现为重传，看 `display ospf error` 与 `display ospf retrans-queue`，再抓包确认方向。

### 4.5 Loading 与 Full 之后掉线

Exchange 完成后，路由器比较摘要和自己的 LSDB，缺 LSA 就进入 Loading，发 **LSR（Link State Request，链路状态请求）** 索要；邻居用 **LSU（Link State Update，链路状态更新）** 回复；收到后用 **LSAck（Link State Acknowledgment，链路状态确认）** 确认，补齐后变为 Full。卡住多为丢包、大 LSA 超过路径 MTU、邻居反复震荡或 LSA 处于 MaxAge，用 `display ospf lsdb` 与 `display ospf retrans-queue` 定位。

Full 之后又掉线，重点看 Dead 计时器：广播网络默认 40 秒内没收到 Hello 就退回 Down。常见触发是链路闪断、接口 `shutdown`、中间设备丢包或单向中断。用 `display ospf peer` 和 `display logbuffer` 看接口记录；频繁震荡时优先查物理链路。

## 5. 核心机制三：邻居 Full 但路由不对

### 5.1 第一步：LSDB 里到底有没有

邻居 Full 只说明数据库同步完成，不代表路由一定对。先按「LSA 类型 → 路由类型 → 产生者」逐层确认：

| 要查的路由 | 对应 LSA | 产生者 | 缺失时先查谁 |
|---|---|---|---|
| 区域内路由（`O`） | 一类 Router-LSA、二类 Network-LSA | 每台路由器、广播网 DR | 目的接口是否被 `network` 宣告、掩码是否一致、接口是否 Down、区域是否一致 |
| 区域间路由（`O IA`） | 三类 Summary-LSA（必要时配四类定位 ASBR） | ABR | ABR 是否连接 Area 0、区域类型、`abr-summary` 汇总、虚连接 |
| 外部路由（`O E1 / O E2`） | 五类 AS-LSA | ASBR | `import-route`、重分发源路由、`filter-policy export`、接收区域是否为 Stub / Totally Stub |
| NSSA 内外部路由 | 七类 NSSA-LSA | NSSA 内的 ASBR | 区域是否统一 `nssa`、P 位是否为 1、ABR 是否翻译成五类 |
| 默认路由 | 三类或五类默认路由 | ABR 或 ASBR | 区域是否为 Stub / Totally Stub / Totally NSSA，是否需要手工下发默认路由 |

判断口诀：**LSDB 里没有 → 找产生者和泛洪路径；LSDB 有但 `display ospf routing` 没有 → 找本机算路与过滤；`display ospf routing` 有但全局路由表没有 → 找路由优选和下一跳可达性。**

### 5.2 三种常见的「LSDB 有、路由表无」

1. **本机 `filter-policy import` 过滤**：LSA 已进入 LSDB，但本机在算路或装入时把它挡掉。特征是邻居 Full、LSDB 里有 LSA，`display ospf routing` 和路由表都没有。查 `display current-configuration configuration ospf` 里的 `filter-policy ... import`，撤销后恢复。
2. **汇总覆盖明细**：ABR 配 `abr-summary` 后不再为明细网段生成三类 LSA，只发布汇总；ASBR 配 `asbr-summary` 同理。此时 LSDB 里明细消失、汇总出现，路由表也只看到汇总。汇总写错或包含未分配地址会造成部分网段丢路由或黑洞，要确认汇总掩码对齐，并检查有没有指向 `NULL0` 的防环路由。
3. **被其他协议或更优路由抢占**：`display ospf routing` 有，但 `display ip routing-table <目标>` 显示的是直连、静态或其他协议的 `Proto`。OSPF 默认优先级 10、静态 60、直连 0，正常 OSPF 会赢；但手工改过 `preference` 或配了更具体的静态路由时，OSPF 路由就不会装入。五类 LSA 的转发地址非 0 且不可达时，外部路由也无法装入，要展开 LSA 详情检查。

### 5.3 import 与 export：方向不同，现象不同

| 方向 | 配置位置 | 过滤对象 | 典型现象 | 验证方法 |
|---|---|---|---|---|
| `filter-policy ... import` | 任意 OSPF 路由器 | 本机是否把收到的路由算进路由表 | 邻居 Full、LSDB 有 LSA，但本机路由表没有 | `display ospf lsdb` 有、`display ip routing-table` 无 |
| `filter-policy ... export` | 通常是 ASBR | 对外发布的重分发路由（五类 LSA） | ASBR 本地可能仍有 LSA，邻居 LSDB 里没有 | 邻居 `display ospf lsdb ase` 找不到，到 ASBR 查配置和源路由 |

注意：`filter-policy import` **不影响 LSA 泛洪**，也不影响其他路由器，只影响本机路由计算。

## 6. 核心机制四：路由有但不通，或者路径不优

### 6.1 路由表里有，但 ping 不通

这时 OSPF 通常已经「无罪」，问题在转发面。按下面的顺序排除：

1. **终端与网关**：终端 IP、掩码、网关是否正确。
2. **去程与回程**：源端 `display ip routing-table <目的地址>`、目的端 `display ip routing-table <源地址>` 是否都有匹配路由。很多「能 ping 通 A 不能访问 B」都是回程缺失或被默认路由带走。
3. **ACL 与流量过滤**：路径上有没有 `traffic-filter`、ACL 或防火墙策略拦住 ICMP（Internet Control Message Protocol，互联网控制报文协议）或业务端口；用 `display acl all` 看规则和匹配计数。
4. **NAT**：流量是否经过 NAT 设备、匹配规则是否覆盖内网源网段、NAT Server 的回程是否经过同一台设备；还要检查来回路径不一致被状态防火墙丢弃的情况。
5. **MTU 与大包**：小包通、大包打不开网页或 SSH（Secure Shell，安全外壳协议）卡住，往往是路径 MTU 黑洞。用 `ping -s 1400 <目的地址>` 或 `ping -f -s 1472 <目的地址>` 测试（`-s` 指定报文长度、`-f` 不分片，以设备 `?` 为准）；1472 字节数据加 8 字节 ICMP 头和 20 字节 IP 头正好 1500 字节。
6. **ARP 与二层**：下一跳的 ARP（Address Resolution Protocol，地址解析协议）表项能否解析（`display arp`）；VLAN、Trunk 是否放行。
7. **分段定位**：按「ping 直连对端 → ping 相邻网段 → `tracert` 远端」缩小范围。`tracert` 超时的那一跳，问题通常在那一跳到下一跳之间；如果前几跳有响应、某一跳开始全超时，也要考虑该设备缺少回源路由，连 ICMP 超时报文都发不回来。TTL（Time To Live，生存时间）每经过一台路由器减 1，就是逐跳定位的原理。

一句话：**OSPF 只负责「有路」，不负责「让不让走」，也不负责「回不回得来」。**

### 6.2 路由有但路径不优

先确认「实际走了哪条路」，再回头查度量值和路由类型：

| 接口带宽 | 默认参考带宽 100 Mbit/s 时的 Cost | 参考带宽 10000 Mbit/s 时的 Cost |
|---|---|---|
| 100 Mbit/s | 1 | 100 |
| 1 Gbit/s | 1 | 10 |
| 10 Gbit/s | 1 | 1 |

- **参考带宽与接口 Cost**：`Cost = 参考带宽 ÷ 接口带宽`，结果小于 1 取 1。华为默认参考带宽 100 Mbit/s，百兆和千兆接口 Cost 都是 1，SPF 分不出快慢。可在 OSPF 视图用 `bandwidth-reference 10000`（单位 Mbit/s）调整，或在接口下用 `ospf cost <值>` 手工指定；**整个 OSPF 域应使用相同的参考带宽**，否则容易算出单向或次优路径。
- **E1 与 E2**：E1（External Type 1，第一类外部路由）的 Cost 等于「到 ASBR 的内部 Cost + 外部 Metric」；E2（External Type 2，第二类外部路由）默认只比外部 Metric，多条 E2 外部 Metric 相同时才比较内部 Cost。`import-route` 默认引入为 E2；需要精确比较总开销时改用 `type 1`。
- **多 ABR 与多出口**：区域间路由的 Cost 是「本机到 ABR 的 Cost + ABR 到目的网段的 Cost」，多 ABR 时用 `display ospf routing` 对比下一跳与 Cost，再用 `tracert` 验证。
- **明细与汇总**：最长前缀匹配使更具体的明细路由优先于汇总路由，检查有没有不该出现的明细把流量引走。
- **DR 不决定数据转发路径**：DR 主要负责生成二类 LSA 和协调泛洪，数据包按路由表下一跳转发；实际路径以路由表和 `tracert` 为准。

## 7. 实验：十个破坏实验

本实验沿用 Day 8～10 的拓扑：远航贸易总部 R1（Area 0）通过 ABR R2 连接分公司 R3（Area 1），R3 作为 ASBR 引入合作方网段 198.51.100.0/24。外部网段用指向 `NULL0` 的静态路由模拟，只验证路由是否存在。实验平台为 eNSP（Enterprise Network Simulation Platform，企业网络仿真平台）中的路由器，命令以常见 VRP（Versatile Routing Platform，通用路由平台）版本为例；版本不同时用 `?` 或 `display this` 核对。

### 7.1 拓扑与地址规划

测试终端记为 PC1（Personal Computer 1，测试终端 1）和 PC2（Personal Computer 2，测试终端 2）；接口名中 GE0/0/0 是 GigabitEthernet0/0/0 的简写，Lo0 是 LoopBack0 的简写。

```
PC1 10.0.1.10/24 ── R1(Area 0) ── 10.0.12.0/24 ── R2(ABR) ── 10.0.23.0/24 ── R3(Area 1) ── PC2 10.0.3.10/24
                      Lo0 10.255.0.1/32             Lo0 10.255.0.2/32             Lo0 10.255.0.3/32
```

| 设备 | 接口 | IP 地址 | 区域 | Router ID | 说明 |
|---|---|---|---|---|---|
| PC1 | — | `10.0.1.10/24`，网关 `10.0.1.1` | — | — | 总部测试终端 |
| R1 | GE0/0/0 | `10.0.1.1/24` | Area 0 | 1.1.1.1 | 连接 PC1 |
| R1 | GE0/0/1 | `10.0.12.1/24` | Area 0 | 1.1.1.1 | 连接 R2 |
| R1 | LoopBack0 | `10.255.0.1/32` | Area 0 | 1.1.1.1 | 稳定环回口 |
| R2 | GE0/0/0 | `10.0.12.2/24` | Area 0 | 2.2.2.2 | 连接 R1，ABR |
| R2 | GE0/0/1 | `10.0.23.2/24` | Area 1 | 2.2.2.2 | 连接 R3，ABR |
| R2 | LoopBack0 | `10.255.0.2/32` | Area 0 | 2.2.2.2 | 稳定环回口 |
| R3 | GE0/0/0 | `10.0.23.3/24` | Area 1 | 3.3.3.3 | 连接 R2 |
| R3 | GE0/0/1 | `10.0.3.1/24` | Area 1 | 3.3.3.3 | 连接 PC2 |
| R3 | LoopBack0 | `10.255.0.3/32` | Area 1 | 3.3.3.3 | 稳定环回口 |
| R3 | — | `198.51.100.0/24` 指向 `NULL0` | — | — | 模拟外部网段，由 R3 重分发进 OSPF |
| PC2 | — | `10.0.3.10/24`，网关 `10.0.3.1` | — | — | 分公司测试终端 |

### 7.2 命令对照表

| 简写 | 完整命令 | 作用 | 视图 |
|---|---|---|---|
| `dis ospf error` | `display ospf error` | 查看 OSPF 错误计数 | 任意视图 |
| `dis ospf brief` | `display ospf brief` | 查看进程、RID、区域与 SPF 统计 | 任意视图 |
| `dis ospf lsdb ase` | `display ospf lsdb ase` | 只看五类外部 LSA | 任意视图 |
| `dis ospf lsdb summary` | `display ospf lsdb summary` | 只看三类区域间 LSA | 任意视图 |
| `dis ospf retrans-queue` | `display ospf retrans-queue` | 查看等待确认的重传报文 | 任意视图 |
| `reset ospf counters` | `reset ospf counters` | 清零 OSPF 错误计数 | 用户视图 |
| `reset ospf process` | `reset ospf process` | 重启 OSPF 进程，邻居重建 | 用户视图 |
| `ospf mtu-enable` | `ospf mtu-enable` | 让 DD 携带并检查 MTU | 接口视图 |
| `ospf network-type` | `ospf network-type broadcast` | 修改接口网络类型 | 接口视图 |
| `ospf timer hello` / `dead` | `ospf timer hello 20` | 修改 Hello / Dead 计时器 | 接口视图 |
| `silent-interface` | `silent-interface GigabitEthernet0/0/0` | 静默指定接口 | OSPF 进程视图 |
| `ip ip-prefix` | `ip ip-prefix DENY30 deny 10.255.0.3 32` | 定义前缀列表 | 系统视图 |
| `filter-policy` | `filter-policy ip-prefix DENY30 import` | 过滤路由 | OSPF 进程视图 |
| `traffic-filter` | `traffic-filter outbound acl 3000` | 接口应用 ACL | 接口视图 |

视图要点：`ospf mtu-enable`、`ospf timer hello`、`ospf network-type`、`traffic-filter` 在**接口视图**；`silent-interface`、`filter-policy` 在 **OSPF 进程视图**；`ip ip-prefix` 在**系统视图**；`reset` 开头的命令在**用户视图**。

### 7.3 基线配置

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
ip route-static 198.51.100.0 255.255.255.0 NULL0
ospf 1 router-id 3.3.3.3
 area 1
  network 10.0.23.0 0.0.0.255
  network 10.0.3.0 0.0.0.255
  network 10.255.0.3 0.0.0.0
 import-route static
```

要点：`network 网段 反掩码` 是「圈接口」而不是直接广告路由，写错一位接口就不参与 OSPF；`ospf 1 router-id X` 固定 Router ID，避免接口变化引起邻居重连；R2 的 GE0/0/0 和 LoopBack0 在 Area 0、GE0/0/1 在 Area 1，自动成为 ABR；R3 的 `ip route-static ... NULL0` 模拟外部网段，`import-route static` 让它成为 ASBR 并产生五类 LSA，默认类型为 E2。

基线验证（三台路由器分别执行 `display ospf peer brief`、`display ospf interface`、`display ospf lsdb`、`display ip routing-table protocol ospf`）：R1 与 R2、R2 与 R3 均为 `Full`；R1 路由表里有 `O IA 10.0.3.0/24`、`O IA 10.255.0.3/32` 和 `O E2 198.51.100.0/24`，下一跳均为 `10.0.12.2`；PC1 `ping 10.0.3.10` 通，到 `198.51.100.1` 只查 `O E2` 路由（不要求 ping 通）。

### 7.4 十个破坏实验

规则：**一次只坏一处**。每次破坏前确认上一处已经修好；破坏后记录现象与命令输出，说出根因，再修复验证。

**实验 1：区域 ID 不一致（验证 Down）**

破坏：R2 的 OSPF 视图把 Area 1 的 `network 10.0.23.0 0.0.0.255` 删掉，改配到 `area 2` 下。现象：R2 与 R3 的邻居消失（Down），R1 与 R2 仍 Full；`display ospf error` 区域不匹配计数增长。定位：两端 `display ospf interface GE0/0/0` 的 Area 分别为 0.0.0.2 和 0.0.0.1。修复：R2 回到 `area 1` 重新宣告。

**实验 2：Hello / Dead 计时器不一致（验证起不来）**

破坏：R3 的 GE0/0/0 下配 `ospf timer hello 20`、`ospf timer dead 80`。现象：R2 与 R3 邻居消失，不会经过 Init；`display ospf interface GE0/0/0` 两端 Timer 为 10/40 与 20/80；`display ospf error` 中 Hello 计时器不匹配计数增长。修复：`undo ospf timer hello`、`undo ospf timer dead`，恢复默认 10/40。

**实验 3：`network` 反掩码写错（验证接口没被宣告）**

破坏：R3 的 `area 1` 下把 `network 10.0.23.0 0.0.0.255` 改成 `network 10.0.23.0 0.0.255.0`。现象：R2 看不到 R3；R3 的 `display ospf interface` 里没有 GE0/0/0，但 R1 与 R2 仍 Full。定位：`display ospf interface` 缺少互联口，就是没宣告进去。修复：恢复 `network 10.0.23.0 0.0.0.255`。

**实验 4：单向通信——静默接口与 ACL 拦截（验证 Init）**

4a 在 R3 的 OSPF 视图配 `silent-interface GigabitEthernet0/0/0`。现象：R2 收不到 R3 的 Hello，邻居消失；R3 的 `display ospf interface` 不再显示该接口，`display current-configuration | include silent` 能看到配置。修复：`undo silent-interface GigabitEthernet0/0/0`。

4b 在 R3 创建 ACL 3000，先 `rule 5 deny ospf` 再 `rule 10 permit ip`，并在 GE0/0/0 下配 `traffic-filter outbound acl 3000`。现象：R3 发出的 Hello 被拦，R2 没有邻居条目；R3 能收到 R2 的 Hello，但 R2 的 Hello 里没有 R3，于是 R3 侧 R2 停在 **Init**。修复：接口下 `undo traffic-filter outbound acl 3000`，删除 ACL 3000。

**实验 5：网络类型不一致（验证 2-Way）**

破坏：R3 的 GE0/0/0 下配 `ospf network-type p2p`（R2 保持 Broadcast），让邻居重建。现象：邻居停在 **2-Way**；`display ospf interface` 显示 R2 为 Broadcast、有 DR/BDR，R3 为 P2P、无 DR/BDR。修复：R3 上 `undo ospf network-type`，恢复 Broadcast。

**实验 6：MTU 不一致与 `ospf mtu-enable`（验证 ExStart 的真相）**

6a 在 R3 的 GE0/0/0 下配 `mtu 1400`（R2 保持 1500）并重启邻居。现象：两端都没开 `ospf mtu-enable`，DD 的 MTU 字段为 0、不比较，邻居**仍然 Full**；大包可能在转发面不通。

6b 在 R2 与 R3 的 GE0/0/0 下都配 `ospf mtu-enable` 并重启邻居。现象：R3 收到 R2 的 DD，头部 MTU 1500 超过本地 1400 被丢弃，双方反复重传，`display ospf peer brief` 停在 **ExStart**，`display ospf error` 的 MTU 计数增长，`display ospf retrans-queue` 有滞留 DD。修复：R3 的 MTU 改回 1500，两端 `undo ospf mtu-enable`。

**实验 7：Router ID 冲突（验证另一个 ExStart 原因）**

破坏：R3 的 OSPF 视图配 `router-id 2.2.2.2`，回用户视图 `reset ospf process` 重启。现象：R2 与 R3 的 RID 相同，邻居停在 **ExStart** 或反复震荡；`display ospf peer` 里邻居 RID 与本机相同。定位：`display ospf brief` 对比两端 RID。修复：R3 改回 `router-id 3.3.3.3` 并重启 OSPF 进程。

**实验 8：邻居 Full 但缺外部路由（验证五类 LSA 缺失）**

破坏：R3 的 OSPF 视图执行 `undo import-route static`。现象：邻居全部 Full，但 R1 的 `display ospf lsdb ase` 里没有 `External 198.51.100.0`，路由表里没有 `O E2 198.51.100.0/24`；R3 本地静态路由仍在。定位：R1 缺 External → 找产生者 R3 → 在 R3 上确认源路由与 `import-route static`。修复：R3 恢复 `import-route static`。

变体：保留 `import-route static`，在 R3 配 `filter-policy ip-prefix BLOCK198 export`（拒绝 `198.51.100.0 24`、放行其余）。现象相同，但 R3 本地 LSDB 可能仍有自己产生的五类 LSA；在 R1 上用 `display ospf lsdb ase` 确认缺失。

**实验 9：邻居 Full、LSDB 有 LSA，但路由表没有（验证本机过滤）**

破坏：在 R1 上配置拒绝 `10.255.0.3/32` 的前缀列表并做 import 过滤：

```
ip ip-prefix DENY30 deny 10.255.0.3 32
ip ip-prefix DENY30 permit 0.0.0.0 0 less-equal 32
ospf 1
 filter-policy ip-prefix DENY30 import
```

现象：R1 与 R2 仍 Full；`display ospf lsdb summary 10.255.0.3` 仍能看到 R2 产生的三类 LSA，但 `display ospf routing` 和 `display ip routing-table 10.255.0.3` 里都没有这条路由，`ping 10.255.0.3` 失败。定位：「LSDB 有、路由表无 = 本机策略或算路问题」。修复：`undo filter-policy ip-prefix DENY30 import`。

**实验 10：路由表有但不通——回程路由缺失**

破坏：在 R3 上配置拒绝总部网段 `10.0.1.0/24` 的前缀列表并做 import 过滤：

```
ip ip-prefix DENY10 deny 10.0.1.0 24
ip ip-prefix DENY10 permit 0.0.0.0 0 less-equal 32
ospf 1
 filter-policy ip-prefix DENY10 import
```

现象：邻居仍然 Full；R1 的 `display ip routing-table 10.0.3.10` 有去程路由，但 PC1 上 `ping 10.0.3.10` 不通。定位：R1 去程正常，R3 上 `display ip routing-table 10.0.1.10` 没有回源路由；PC1 的 `tracert 10.0.3.10` 前两跳有响应、之后超时，因为 R3 连回送 ICMP 超时报文的路由都没有。修复：R3 上 `undo filter-policy ip-prefix DENY10 import`。

十组实验覆盖了四层管道的全部排查入口：**邻居看状态与 `display ospf error`，数据库看 LSA 类型与产生者，路由区分 LSDB 与路由表，转发查去程和回程。**

## 8. 考点与必背

| 等级 | 要掌握的内容 |
|---|---|
| **★★★ 必须背** | 四层管道：邻居 → LSDB → 路由表 → 转发；七个邻居状态及各自常见原因；Hello 参数五要素（Area ID、Hello / Dead、认证、广播掩码、区域选项）；广播网 DROther 之间停在 2-Way 属正常，网络类型不一致会卡 2-Way；ExStart 常见原因为 MTU 不一致（需开 `ospf mtu-enable`）与 Router ID 冲突；邻居 Full 但缺外部路由查 ASBR 的 `import-route`、源路由、`filter-policy export` 与区域类型；`display ospf peer brief`、`display ospf interface`、`display ospf lsdb`、`display ospf error`、`display ospf routing` 五条命令的用途与字段；Init 表示单向通信 |
| **★★ 会用** | 按「去程 → 回程 → ACL → NAT → MTU → ARP」排查「有路由但不通」；`filter-policy import` 与 `export` 的区别；LSDB 有 / 路由表无的判据；参考带宽导致次优路径；E1 / E2 混用；静默接口用途与误配；`reset ospf counters`、`reset ospf process` 的用途；`display ospf routing` 与 `display ip routing-table protocol ospf` 的对照；`tracert` 分段定位 |
| **★ 了解** | `ospf mtu-enable` 的协商细节；`display ospf retrans-queue`；`display logbuffer` 看接口震荡；OSPF 区域认证与接口认证，以及 MD5（Message Digest Algorithm 5，消息摘要算法第 5 版）/ HMAC-MD5（Hash-based Message Authentication Code MD5，基于哈希的消息认证码）；虚连接错误导致的区域间路由缺失；五类 LSA 转发地址非 0 的影响 |

### 8.1 记忆口诀

- **「邻居、库、路由、转发」**：四层管道，一层不通不跳下一层。
- **「Down 查参数，Init 查单向，2-Way 正常或类型，ExStart 查 MTU 和 RID，Exchange Loading 查链路」**：状态定位口诀。
- **「库有表无查本机，库无表无不找路由」**：LSDB 与路由表的判据。
- **「去程回程都要有，ACL NAT MTU 别漏」**：有路由但不通。
- **「参考带宽不统一，快慢链路分不清」**：次优路径。
- **「Full 没外路，先看 ASBR 有没有 import」**：外部路由缺失。

### 8.2 高频易错点清单

| <span class="mark-bad">常见误解</span> | <span class="mark-good">正确理解</span> |
|---|---|
| 邻居停在 2-Way 一定是故障 | 广播网两个 DROther 之间停在 2-Way 是正常设计；该 Full 却不 Full 时才查网络类型、DR 选举和优先级 |
| 两端 MTU 不同就一定会卡 ExStart | 华为 VRP 默认 DD 的 MTU 字段为 0，不比较；只有配置 `ospf mtu-enable`（或对端携带真实 MTU）且不一致时才会卡 ExStart |
| 邻居 Full 就说明 OSPF 没问题 | Full 只说明 LSDB 同步完成；区域类型、汇总、过滤、重分发都可能让路由缺失或次优 |
| 缺外部路由先查 ABR | 五类是 ASBR 产生的，先到 ASBR 查 `import-route`、源路由是否存在、有没有被 `filter-policy export` 过滤 |
| `filter-policy import` 会影响邻居的 LSDB | 它只影响本机是否把 LSA 算进路由表，不影响 LSA 泛洪，也不影响其他路由器 |
| 有路由就一定能 ping 通 | 还要回程路由、ACL 放行、NAT 正确、MTU 够大、ARP 能解析 |
| 千兆接口的 Cost 一定比百兆小 | 默认参考带宽 100 Mbit/s 时，百兆、千兆 Cost 都是 1；要区分得调大 `bandwidth-reference` 且全网一致 |
| DR 是转发中心，改优先级能立刻抢回 DR | DR 负责生成二类 LSA 和协调泛洪，数据包按路由表下一跳转发；DR 选举不可抢占，改优先级后要等重新选举 |

:::exam 考试速记
故障题先找状态词：ExStart → MTU（注意 `ospf mtu-enable`）或 Router ID 冲突；2-Way → DROther 正常或网络类型不一致；Init → 单向通信；Down → Hello 五要素、接口未宣告、静默接口、ACL 拦截；Full 但没有某类路由 → 顺着 LSA 类型找产生者（一类看接口宣告、三类看 ABR 与区域、五类看 ASBR 与 `import-route`）。命令题区分 `display ospf peer`（邻居详情）与 `display ospf interface`（接口参数），`display ospf lsdb`（LSA）与 `display ospf routing`（算出的路由）。
:::

## 9. 自测题（3 题） {#quiz}

**1.【单选】** 两台路由器通过以太网直连运行 OSPF，Area、网段、认证都一致，但邻居关系一直卡在 ExStart。最可能的原因是：

A. 两端 Hello 时间不一致  
B. 两端接口 MTU 不一致且开启了 `ospf mtu-enable`，或 Router ID 冲突  
C. 两端都是 DROther  
D. 两端接口的 DR 优先级都为 0

**2.【单选】** R1 与 R2 是 OSPF 邻居且状态为 Full，R3 是另一区域的 ASBR，引入了外部路由 198.51.100.0/24。R1 的 LSDB 里没有任何 External 类型的 LSA，路由表里也没有这条路由。最应该先检查的是：

A. R1 与 R2 的接口 MTU  
B. R3 上是否配置了 `import-route`、重分发源路由是否存在、是否被 `filter-policy export` 过滤  
C. R1 的 DR 优先级  
D. R1 的 Router ID 是否与 R2 冲突

**3.【多选】** 关于 OSPF 故障排查，下列说法正确的有：

A. 邻居停在 Init 通常说明存在单向通信问题  
B. 广播网络上两台 DROther 之间停在 2-Way 属于正常现象  
C. 在互联接口上误配 `silent-interface` 会导致邻居无法建立  
D. 默认参考带宽下，千兆接口的 Cost 比百兆接口小

## 自测题答案与解析 {#quiz-answers}

**1. 答案：B。** ExStart 是主从协商阶段，卡在这里最常见的原因是两端 MTU 不一致且开启了 `ospf mtu-enable`，或 Router ID 冲突。A 错：Hello 时间不一致到不了 ExStart；C 错：两端都是 DROther 会停在 2-Way；D 错：优先级为 0 只是不参选 DR/BDR，不影响主从协商。

**2. 答案：B。** 邻居 Full 说明数据库同步没问题；缺的是外部路由，五类 LSA 由 ASBR 产生，应先到 ASBR 查 `import-route`、重分发源路由是否存在、是否被 `filter-policy export` 过滤。A、D 是邻居建立阶段的问题；C 的 DR 优先级只影响 DR 选举。

**3. 答案：A、B、C。** A 正确：Init 表示收到对方 Hello 但对方没看到自己，是单向问题；B 正确：DROther 之间只建 2-Way；C 正确：静默接口不发不收 OSPF 报文，互联口误配后邻居起不来；D 错误：默认参考带宽 100 Mbit/s 时，百兆和千兆接口 Cost 都是 1。

---

**下一章预告**：Day 12 进入 IS-IS（Intermediate System to Intermediate System，中间系统到中间系统）基础。OSPF 用 IP 报文承载、按区域划分、以 Router ID 标识；IS-IS 直接在数据链路层承载、按 Level 1（L1）/ Level 2（L2）分层、用 NET（Network Entity Title，网络实体标题）地址标识，两者设计思路有很多可以对照的地方。明天先认识 NET 地址、L1/L2 与 DIS（Designated Intermediate System，指定中间系统），再用三台路由器搭一个 L1/L2 组网。
