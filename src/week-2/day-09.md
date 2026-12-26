# Day 9 · OSPF LSA 详解 {#day-09}

<p class="chapter-sub">OSPF = Open Shortest Path First（开放最短路径优先）<br/>LSA = Link State Advertisement（链路状态通告）<br/>LSDB = Link State Database（链路状态数据库）<br/>LS Type = Link State Type（链路状态类型）<br/>ABR = Area Border Router（区域边界路由器）<br/>ASBR = Autonomous System Boundary Router（自治系统边界路由器）<br/>AS = Autonomous System（自治系统）<br/>NSSA = Not-So-Stubby Area（非完全末梢区域）</p>

:::key 一句话记住
每一条 LSA 由**类型、Link State ID、通告路由器**三元组唯一标识，靠序列号、校验和、老化时间判断新旧。一类 Router-LSA 描述路由器的接口与链路，二类 Network-LSA 由 DR（Designated Router，指定路由器）描述广播网段，三类 Summary-LSA 由 ABR 描述「别的区域有什么网段」，四类 ASBR-Summary-LSA 告诉你怎么找到 ASBR，五类 AS-External-LSA 由 ASBR 描述外部路由，七类 NSSA-LSA 是五类在 NSSA 里的替身。一类二类算出 `O`（OSPF 区域内路由），三类算出 `O IA`（OSPF Inter-Area，区域间路由），五类算出 `O E1`、`O E2`（OSPF External Type 1/2，外部路由类型 1/2），四类只用来找 ASBR、本身不算路由。
:::

:::note 范围提示
Day 9 是 OSPF（Open Shortest Path First，开放最短路径优先）部分最考「细」的一课，H12-821（Core，核心方向）非常喜欢出「某条 LSA 的 Link State ID 是谁」「几类 LSA 在哪个范围泛洪」「E1 和 E2 的区别」「为什么要有四类 LSA」这类题。它承接 Day 8 的邻居与区域，下接 Day 10 的特殊区域（七类 LSA 在 NSSA 里的行为）和 Day 19 的重分发与 tag。今天的读法是：把每类 LSA 的「谁产生、说什么、发给谁、算出什么路由」四句话记住，再对照实验输出。
:::

## 0. 今天要解决什么问题

远航贸易总部在 Area 0，华东分公司在 Area 1，中间由一台 ABR 互联；总部财务部终端既要访问分公司网段，也要访问合作伙伴侧服务器网段 198.51.100.0/24。同样能 ping 通，有的路由来自本区域，有的来自别的区域，有的来自 OSPF 自治系统之外，查起来完全不是一回事。

Day 8 的实验里，在 R1 上执行 `display ip routing-table protocol ospf`，看到内部路由显示为 `OSPF`，引入外部路由后会出现 `O_ASE`（OSPF AS-External，OSPF 外部路由）；`display ospf lsdb` 的输出里则有一堆缩写：`Router`、`Network`、`Sum-Net`、`Sum-Asbr`、`ASE`、`NSSA`。问题接踵而来：

- 同样是一个网段，为什么 10.0.23.0/24 是区域间路由，而 198.51.100.0/24 是外部路由？它们的 LSA 长得有什么不同？
- 为什么有的 LSA 只在区域里传，有的却全网都能看到？
- 为什么 LSA 需要序列号、校验和、老化时间三样东西来判断新旧？收到两条同三元组但内容不同的 LSA 时该信谁？
- 四类 LSA 不产生路由，那它是干什么用的？

今天把 LSDB 拆开，逐类看明白。文中的 `O`、`O IA`、`O E1/E2` 是概念路由代码；华为设备上 `display ip routing-table` 显示为 `OSPF` 与 `O_ASE`，精确类型看 `display ospf routing`。

## 1. 来历：五类 LSA 与七类 LSA 的由来

OSPF 最初（RFC（Request for Comments，互联网标准文档）1131，1989 年）设计时只有四类 LSA：一类（Router-LSA）、二类（Network-LSA）、三类（Summary-LSA）、四类（ASBR-Summary-LSA）。后来加入外部路由重分发（RFC 1247 的 OSPFv2（Open Shortest Path First version 2，开放最短路径优先第 2 版））时加了五类 AS-External-LSA。这五类构成了 OSPFv2 的完整体系（RFC 2328，1998 年），描述了整个 AS 内的路由。

1994 年前后，运营商发现很多分支站点只需要「去总部的默认路由 + 自己本地的直连网段」，不需要也没有能力承载外部路由的明细，于是提出了 **Stub 区域**（末梢区域）：不允许五类 LSA 进入，ABR 用一条默认路由代替。可是 Stub 区域又太死——区域内的路由器连自己的外部路由都不能引入。1996 年 RFC 1587 提出 **NSSA**（Not-So-Stubby Area，非完全末梢区域）选项，2003 年由 RFC 3101 更新定稿，作为折中方案：允许区域内的 ASBR 引入外部路由，但用**七类 LSA** 只在 NSSA 内部泛洪，到 ABR 处再转换成五类发给其他区域。区域类型细节 Day 10 讲。

另外还有一类 Opaque LSA（9、10、11 类，RFC 5250），用于承载扩展信息（流量工程、GR（Graceful Restart，平滑重启）等），不属于常规路由计算，考试只需知道有这回事。

## 2. 术语逐个讲

### 2.1 LSA 的身份与新旧

:::term LSA | Link State Advertisement（链路状态通告）
OSPF 里描述链路状态的最小数据单元。一条 LSA 由类型、Link State ID、通告路由器（Advertising Router）三元组唯一确定；内容变化时用新的序列号重新发布。LSDB 就是所有 LSA 的集合。
:::

:::term LS Type | Link State Type（LSA 类型）
LSA 头部的类型字段，决定这条 LSA 描述什么、由谁产生、在多大范围泛洪。OSPFv2 常见六种：一类 Router-LSA、二类 Network-LSA、三类 Summary-LSA（网络汇总）、四类 ASBR-Summary-LSA、五类 AS-External-LSA、七类 NSSA-LSA。`display ospf lsdb` 里分别显示为 `Router`、`Network`、`Sum-Net`、`Sum-Asbr`、`ASE`、`NSSA`。
:::

:::term LS Sequence Number | Link State Sequence Number（链路状态序列号）
32 位有符号整数，从 `0x80000001` 开始按有符号数递增，最大到 `0x7fffffff`，`0x80000000` 不使用。**同一条 LSA 的多个实例，序列号越大越新。** 序列号相同则比较校验和，校验和大的新；再相同就比较老化时间。到达最大序列号后要先撤销再重新发布。
:::

:::term LS Age | Link State Age（链路状态老化时间）
LSA 从产生到现在经过的秒数，0～3600 秒。产生时为 0，在 LSDB 里存放时按秒累加，泛洪经过路由器时还要加上传输延迟。到达 **MaxAge（Maximum Age，最大老化时间，3600 秒）** 时 LSA 被撤销，不再用于算路；还在使用的 LSA 由产生者每 **1800 秒**（30 分钟）刷新一次序列号并重置老化时间，防止被误判为过期。
:::

:::term LSDB | Link State Database（链路状态数据库）
一台路由器收集到的所有 LSA 组成的数据库，按区域分别保存区域内 LSA，五类 LSA 则在整个 AS 范围内共享。同一区域内的所有路由器 LSDB 应该一致，各自运行 SPF（Shortest Path First，最短路径优先）算法算出最短路径树，这是 OSPF 无环的基础。
:::

### 2.2 路由器角色与边界

:::term ABR | Area Border Router（区域边界路由器）
同时连接两个或更多 OSPF 区域、且至少有一个接口属于 Area 0 的路由器。ABR 在区域之间生成三类 Summary-LSA 描述网段，生成四类 ASBR-Summary-LSA 描述 ASBR 的位置。实验里的 R2 一个接口在 Area 0、一个在 Area 1，所以是 ABR。
:::

:::term ASBR | Autonomous System Boundary Router（自治系统边界路由器）
把 OSPF 之外的路由（直连、静态、其他路由协议）引入 OSPF 的路由器，用 `import-route` 配置。ASBR 可以位于普通区域，也可以位于 NSSA 区域；在普通区域产生五类 LSA，在 NSSA 区域产生七类 LSA。实验里的 R3 引入了静态路由，所以是 ASBR。
:::

### 2.3 六类 LSA

:::term Type 1 · Router-LSA | Router Link State Advertisement（路由器 LSA）
每台路由器在本区域内产生，**Link State ID = 自己的 Router ID（Router Identifier，路由器标识）**，在**本区域**内泛洪。内容是一张「接口清单」：每个接口的链路类型（Stub 末梢网段、TransNet 广播网段、P2P（Point-to-Point，点到点）、VLink（Virtual Link，虚链路））、链路 ID、接口地址、接口 Cost。一台路由器属于几个区域就在每个区域各发一条；它只描述直连链路，不描述远处网段。
:::

:::term Type 2 · Network-LSA | Network Link State Advertisement（网络 LSA）
由**广播 / NBMA（Non-Broadcast Multiple Access，非广播多路访问）网段的 DR** 产生，**Link State ID = DR 在该网段的接口 IP（Internet Protocol，互联网协议）地址**，通告路由器是 DR 的 Router ID，在**本区域**内泛洪。内容是本网段的掩码和「接在这个网段上的所有路由器列表」（Router ID 列表）。有了它，一类 LSA 里的 TransNet 链路才能指向「伪节点」，SPF 才知道这个广播网段上有哪些路由器。只有广播或 NBMA 接口才有二类 LSA，P2P 没有。
:::

:::term Type 3 · Summary-LSA | Summary Link State Advertisement（网络汇总 LSA）
由 **ABR** 产生，**Link State ID = 目的网络地址**，通告路由器是 ABR 的 Router ID，在**除源区域外的其他区域**内泛洪。它告诉别的区域「我这个 ABR 身后有某个网段，去它要花多少 Cost」。Cost 是 ABR 到该网段的内部 Cost，经过多个 ABR 时沿途累加。它只描述路由摘要，不描述源区域内部拓扑。
:::

:::term Type 4 · ASBR-Summary-LSA | ASBR Summary Link State Advertisement（ASBR 汇总 LSA）
由 **ABR** 产生，**Link State ID = ASBR 的 Router ID**，通告路由器是 ABR 的 Router ID，在**除 ASBR 所在区域外的区域**内泛洪。它不产生路由，作用是告诉其他区域的路由器「ASBR 在哪里、去它要多少 Cost」。五类跨区域时靠四类定位 ASBR；ASBR 与路由器同区域时靠一类 LSA 就能找到。
:::

:::term Type 5 · AS-External-LSA | AS-External Link State Advertisement（自治系统外部 LSA）
由 **ASBR** 产生，**Link State ID = 外部目的网络地址**，通告路由器是 ASBR 的 Router ID，在**整个 OSPF AS 内**泛洪（Stub、NSSA 等特殊区域除外）。内容包含外部路由的度量值（Metric）、度量类型（E1 或 E2）、FA（Forwarding Address，转发地址）、路由标记（External Route Tag）等。五类自己就能跨区域泛洪，其他区域靠四类定位 ASBR；默认 E2、Metric 1。
:::

:::term Type 7 · NSSA-LSA | NSSA Link State Advertisement（NSSA 外部 LSA）
由 **NSSA 区域内的 ASBR** 产生，格式和五类基本一样，区别是**只在本 NSSA 区域内泛洪**。七类 LSA 的 P 位（Propagate bit，传播位）置 1 时，NSSA 的 ABR 会把它**翻译成五类 LSA** 发给其他区域；P 位为 0 则只在本区域有效，不会被翻译出去。七类让末梢区域也能引入外部路由，又不把外部 LSA 洪泛到整个区域。
:::

## 3. 核心机制一：LSA 的字段与新旧判断

### 3.1 LSA 头与 `display ospf lsdb` 的列

每条 LSA 都有固定头部，之后是随类型变化的正文；`display ospf lsdb` 把常用字段压缩成一行：

| 字段 | 长度 | `display ospf lsdb` 对应列 | 含义 |
|---|---|---|---|
| LS Age（Link State Age，链路状态老化时间） | 16 位 | `Age` | 这条 LSA 已经有多老，单位秒，最大 3600 |
| LS Type（Link State Type，链路状态类型） | 8 位 | `Type` | 1、2、3、4、5、7 等类型编号，决定由谁产生、泛洪范围 |
| Link State ID（链路状态标识） | 32 位 | `LinkState ID` | 这条 LSA「说的是谁」，不同类型含义不同 |
| Advertising Router（通告路由器） | 32 位 | `AdvRouter` | 产生这条 LSA 的路由器的 Router ID |
| LS Sequence Number（链路状态序列号） | 32 位 | `Sequence` | 同一三元组 LSA 的版本号，越大越新 |
| LS Checksum（链路状态校验和） | 16 位 | 明细中的 `chksum` | 校验 LSA 内容是否损坏，也参与新旧比较 |
| Length（长度） | 16 位 | `Len` | 整条 LSA 的字节长度 |
| Options（选项） | 8 位 | 明细中的 `Options` | 可选能力位，如 E 位、NSSA 相关位 |

正文里，一类是若干条 Link（链路 ID、数据、类型、Metric），二类是掩码和 Attached Router 列表，三、四、五、七类是掩码、Metric 和类型专属字段。

表里的 **Metric 列**最容易误读，它对不同类型含义不同：

- `Router`、`Network` 行显示的是 LSA 内部的一个计数，常见为 1 或 0，**不是路由 Cost**；
- `Sum-Net`、`Sum-Asbr` 行显示 ABR 到目的网段或 ASBR 的 Cost；
- `ASE`、`NSSA` 行显示外部路由的 Metric，具体是 E1 还是 E2 要看明细里的 E bit（External Metric Type bit，外部度量类型位）。

### 3.2 三元组：什么算「同一条 LSA」

同一条 LSA 由 **LS Type + Link State ID + Advertising Router** 唯一标识，序列号只表示同一条 LSA 的不同版本。例如 10.0.23.0 这个网段，可能同时有 R2 和另一台 ABR 各发了一条三类 LSA：

| Type | Link State ID | AdvRouter | Metric |
|---|---|---|---|
| Sum-Net | 10.0.23.0 | 2.2.2.2 | 1 |
| Sum-Net | 10.0.23.0 | 4.4.4.4 | 5 |

这两条的 Type、Link State ID 相同，但 AdvRouter 不同，所以是**两条不同的 LSA**，不是同一条的新旧版本。路由器把两条都收进 LSDB，算路时分别算出「到 ABR 的 Cost + LSA 里的 Metric」，选总 Cost 小的那条。如果误当成同一条 LSA，就会把多 ABR 冗余的场景想错。

### 3.3 新旧判断的三把尺子

LSDB 是分布式的，必须让每台路由器独立得出相同的新旧结论。收到一条 LSA 时，按下面的顺序比较：

1. **比序列号**：序列号大的新。初始序列号 `0x80000001`，每变化一次加 1；
2. **序列号相同比校验和**：校验和大的新。校验和覆盖除 LS Age 以外的内容，所以 LSA 正常老化、Age 变大不会改变校验和；
3. **再相同比老化时间**：
   - 如果其中一条的 LS Age 是 MaxAge（3600 秒），它是最新的——这表示产生者要撤销这条 LSA；
   - 否则，两条的 LS Age 之差超过 **MaxAgeDiff（Maximum Age Difference，最大老化时间差，900 秒）** 时，老化时间小的新；
   - 差值在 900 秒以内，认为两条是同一条 LSA 的副本，保留原有那条，不做替换。

判断完成后，路由器按三种情况处理：

| 收到的情况 | 处理动作 |
|---|---|
| 收到的是新 LSA | 装进 LSDB，除接收接口外从其他接口泛洪出去，并向邻居回 LSAck（Link State Acknowledgment，链路状态确认） |
| 收到的是相同副本 | 不回泛洪，只回 LSAck 确认 |
| 收到的是旧 LSA | 丢弃，并把手里较新的副本发给对方，让对方更新 |

三把尺子各有分工：序列号推进版本，校验和发现内容差异，老化时间容许传播延迟；MaxAge 则是明确的撤销信号——产生者把年龄置为 3600 秒泛洪出去，邻居收到后停止用它算路并删除。

## 4. 核心机制二：六类 LSA 逐个拆解

下面的例子沿用实验拓扑：R1（1.1.1.1）在 Area 0，R2（2.2.2.2）是连接 Area 0 与 Area 1 的 ABR，R3（3.3.3.3）在 Area 1 并引入外部路由 198.51.100.0/24，是 ASBR。广播链路上默认优先级相同时 Router ID 大的当 DR，所以 Area 0 的 DR 是 R2，Area 1 的 DR 是 R3。

### 4.1 Type 1：Router-LSA

每台路由器在本区域内描述「我有哪些接口、连到哪、Cost 多少」。以 R1 在 Area 0 的一类 LSA 为例，展开后大致是这样：

```
[R1] display ospf lsdb router 1.1.1.1
  Type      : Router
  Ls id     : 1.1.1.1
  Adv rtr   : 1.1.1.1
  Ls age    : 305
  Len       : 60
  seq#      : 80000004
  Link count: 3
   * Link ID: 10.0.12.2
     Data   : 10.0.12.1
     Link Type: TransNet
     Metric : 1
   * Link ID: 10.0.1.1
     Data   : 10.0.1.1
     Link Type: TransNet
     Metric : 1
   * Link ID: 10.255.0.1
     Data   : 255.255.255.255
     Link Type: StubNet
     Metric : 0
```

三个 Link 分别对应三条直连链路：

| Link Type | 含义 | Link ID 填什么 | Data 填什么 |
|---|---|---|---|
| `StubNet` | 直连末梢网段（LoopBack 或 P2P 接口所在网段） | 网段地址 | 掩码 |
| `TransNet` | 连到广播 / NBMA 网段的 DR 伪节点 | DR 在该网段的接口 IP | 本接口 IP |
| `P2P` | 点到点邻居 | 邻居的 Router ID | 本接口 IP |
| `VLink` | 虚链路邻居 | 邻居的 Router ID | 本接口 IP |

要抓住一点：**以太网接口的一类 LSA 里是 `TransNet`，网段地址和掩码不在一类里，而在二类里。** 一类只描述链路通向哪个伪节点/邻居，二类才展开成网段和成员。

### 4.2 Type 2：Network-LSA

广播网段上的 DR 负责产生二类 LSA。在 Area 0 的 R1–R2 网段，DR 是 R2（接口地址 10.0.12.2），所以 R1 看到的是：

```
Type      : Network
Ls id     : 10.0.12.2
Adv rtr   : 2.2.2.2
Metric    : 0
```

明细里能看到 `Net mask: 255.255.255.0` 和 `Attached Router` 列表（包含 R1 的 1.1.1.1 与 R2 的 2.2.2.2）。SPF 把这条 LSA 当成一个伪节点：先算到伪节点的 Cost，再从伪节点以 0 Cost 连到列表里的每台路由器。

两个常见误区：

- **「只有两台路由器直连，不会有二类 LSA。」** 错。只要接口网络类型是广播（以太网口默认就是广播），哪怕只挂两台路由器，也会选 DR/BDR（Backup Designated Router，备份指定路由器），DR 一样会产生二类 LSA。
- **「没有二类 LSA 就是故障。」** 不一定。P2P 接口不选 DR，本来就没有二类；看 `display ospf interface` 的网络类型，而不是看接了几台设备。

### 4.3 Type 3：Summary-LSA

R2 在 Area 1 里算出 10.0.23.0/24 的 Cost 为 1、R3 的 LoopBack0 10.255.0.3/32 的 Cost 为 1，于是向 Area 0 发两条三类 LSA：

```
Sum-Net   10.0.23.0       2.2.2.2            300  28    80000001       1
Sum-Net   10.255.0.3      2.2.2.2            300  28    80000001       1
```

- `Link State ID` 是目的网络地址，`AdvRouter` 是 ABR 的 Router ID；
- 明细里有 `Net mask`（例如 255.255.255.0）和 `Metric`（ABR 到该网段的 Cost）；
- R1 收到后，把「自己到 ABR 的 Cost」与「三类 LSA 里的 Metric」相加得到总 Cost，下一跳指向 ABR；
- 同一网段被两台 ABR 通告时会有两条 Link State ID 相同、AdvRouter 不同的三类 LSA，都合法，分别算总 Cost 取小。

### 4.4 Type 4：ASBR-Summary-LSA

R3 在 Area 1 当 ASBR，它产生的五类 LSA 会传到 Area 0。但 R1 看不到 Area 1 的一类 LSA，不知道 ASBR 3.3.3.3 在哪里，于是 R2 向 Area 0 发一条四类 LSA：

```
Sum-Asbr  3.3.3.3         2.2.2.2            298  28    80000001       1
```

- `Link State ID` 是 ASBR 的 Router ID（3.3.3.3），`AdvRouter` 是 ABR 的 Router ID（2.2.2.2）；
- `Metric` 是 ABR 到 ASBR 的 Cost，本例为 1；
- 四类 LSA **不直接产生路由**，它只让其他区域的路由器算出「去 ASBR 的路径和开销」，供五类 LSA 计算 E1 或比较 E2 时使用；
- ASBR 与路由器同区域时，用一类 LSA 就能定位 ASBR，不需要四类。

### 4.5 Type 5：AS-External-LSA

R3 上用静态路由模拟外部网段并重分发后，产生五类 LSA：

```
ASE       198.51.100.0    3.3.3.3            295  36    80000001       1
```

`display ospf lsdb ase 198.51.100.0` 的明细里重点看这些字段（字段名不同版本略有差异）：

| 字段 | 本例取值 | 作用 |
|---|---|---|
| `Net mask` | 255.255.255.0 | 外部目的网段的掩码，和 Link State ID 一起确定前缀 |
| `TOS`（Type of Service，服务类型）`0 Metric` | 1 | 外部路由的度量值 |
| `E type` | 2 | 度量类型，1 表示 E1，2 表示 E2；默认 E2 |
| `Forwarding Address` | 0.0.0.0 | 转发地址，0 表示流量交给 ASBR 转发 |
| `Tag` | 1 | 外部路由标记，不参与算路，用于策略与防环 |

五类 LSA 的 `AdvRouter` 是 ASBR 的 Router ID，不是 ABR 的；它自己会跨区域泛洪，所以其他区域只需要四类 LSA 帮忙定位 ASBR。Stub、NSSA 等特殊区域不接受五类 LSA，Day 10 展开。

### 4.6 Type 7：NSSA-LSA

把 R3 所在的 Area 1 配成 NSSA 后，`import-route static` 引入 198.51.100.0/24 产生的不再是五类而是七类：

```
NSSA      198.51.100.0    3.3.3.3            ...  ...    ...            1
```

七类 LSA 的 Link State ID、掩码、Metric、E1/E2、转发地址、Tag 与五类基本一致，关键差异有三点：

1. **泛洪范围只有本 NSSA 区域**，不会出现在 Area 0 的 LSDB 里；
2. 多了一个 P 位：P=1 表示希望被 ABR 翻译出去，P=0 表示只在本区域有效；
3. NSSA 的 ABR 收到 P=1 的七类后翻译成五类发给其他区域；七类只是替身，出 NSSA 后 R1 看到的仍是五类。

### 4.7 六类 LSA 对照总表

| 类型 | `Type` 列 | 谁产生 | Link State ID | AdvRouter | 泛洪范围 | 算出什么路由 |
|---|---|---|---|---|---|---|
| 一类 | `Router` | 每台路由器 | 自己的 Router ID | 自己 | 本区域 | 区域内路由 `O` |
| 二类 | `Network` | 网段 DR | DR 的接口 IP | DR | 本区域 | 配合一类算区域内路由 `O` |
| 三类 | `Sum-Net` | ABR | 目的网络地址 | ABR | 除源区域外的区域 | 区域间路由 `O IA` |
| 四类 | `Sum-Asbr` | ABR | ASBR 的 Router ID | ABR | 除 ASBR 所在区域外的区域 | 不产生路由，帮五类定位 ASBR |
| 五类 | `ASE` | ASBR | 外部网络地址 | ASBR | 整个 AS（特殊区域除外） | 外部路由 `O E1/E2` |
| 七类 | `NSSA` | NSSA 内的 ASBR | 外部网络地址 | ASBR | 仅本 NSSA | 本区域算外部路由，ABR 翻译成五类 |

这张表要读出三条规律：

1. **一类、二类只在区域内**，因为拓扑细节不需要跨区；
2. **三类把网段摘要成路由**，由 ABR 生成，其他区域靠它算 `O IA`；
3. **五类自己就能跨区域泛洪**，所以 ASBR 在其他区域时，要由四类 LSA 告诉本区域「ASBR 在哪个方向、多远」。

## 5. 核心机制三：三条路由是怎么推导出来的

把实验拓扑画成一条线（PC1 = Personal Computer，个人计算机），每段链路 OSPF Cost 都是 1，LoopBack0 的 Cost 为 0：

```
PC1 ── 10.0.1.0/24 ── R1 ── 10.0.12.0/24 ── R2 ── 10.0.23.0/24 ── R3 ── 198.51.100.0/24
                     1.1.1.1     Area 0     2.2.2.2     Area 1     3.3.3.3   (NULL0)
```

### 5.1 区域内路由：一类 + 二类 → `O`

R1 在 Area 0 的 LSDB 里有一类 R1、R2 和二类 10.0.1.1、10.0.12.2。SPF 从 R1 自己出发，按下面的顺序长出一棵树：

1. 把 R1 一类 LSA 里的 `StubNet 10.255.0.1/32` 挂到树上，Cost 0；
2. 沿 `TransNet` 链路走到 DR 伪节点 10.0.12.2，Cost 1；伪节点通过二类 LSA 的 Attached Router 列表以 0 Cost 连到 R1 和 R2，于是 R1 到 R2 的 Cost 为 1；
3. 二类 LSA 里带掩码 255.255.255.0，所以从伪节点得到 10.0.12.0/24，Cost 1，下一跳 10.0.12.2；
4. 从 R2 的一类 LSA 里看到 `StubNet 10.255.0.2/32`，Cost 1，下一跳 10.0.12.2。

结果：`10.0.12.0/24` 和 `10.255.0.2/32` 都是区域内路由，`display ospf routing` 的 Type 显示为 `Intra-area`，路由表里协议为 `OSPF`、优先级 10。R1 看不到 10.0.23.0/24 的一类/二类，因为 R3 的拓扑被 ABR 挡在 Area 1 里。

### 5.2 区域间路由：三类 → `O IA`

R2 作为 ABR，在 Area 1 里算出去 10.0.23.0/24 的 Cost 是 1、去 10.255.0.3/32 的 Cost 是 1，然后把这两条写成三类 LSA 发进 Area 0。R1 的推导是：

1. 在 Area 0 的 SPF 树里先算出到 ABR R2 的 Cost 为 1，下一跳 10.0.12.2；
2. 加上三类 LSA 里的 Metric 1，总 Cost = 2；
3. 生成区域间路由：下一跳是 ABR 的地址 10.0.12.2（在 R1 侧直连网段内），`display ospf routing` 的 Type 为 `Inter-area`，路由表仍然是 `OSPF`、优先级 10。

如果还有一台 ABR 也通告 10.0.23.0，Metric 为 5，R1 到它 Cost 为 1，总 Cost 就是 6，R1 会选 R2 那条总 Cost 2。R1 只知道从 10.0.12.2 出去总共花 2，不需要 Area 1 内部拓扑。

### 5.3 外部路由：五类 + 四类 → `O E1 / O E2`

R3 在 Area 1 引入 198.51.100.0/24 后，过程分四步：

1. R3 产生五类 LSA：Link State ID 198.51.100.0，AdvRouter 3.3.3.3，Metric 1，E type 2，FA 0.0.0.0；这条 LSA 泛洪到整个 AS，R1 直接收到；
2. R1 需要知道 ASBR 3.3.3.3 怎么走，但 Area 0 里没有 R3 的一类 LSA；R2 产生四类 LSA：Link State ID 3.3.3.3，AdvRouter 2.2.2.2，Metric 1；
3. R1 用 Area 0 的 SPF 算出到 ABR R2 的 Cost 为 1，加上四类 LSA 的 Metric 1，得到「到 ASBR 的 Cost」= 2，下一跳 10.0.12.2；
4. 结合五类 LSA 的 Metric 和 E type，生成外部路由。E2 在路由表里显示 Cost 1（只显示外部 Metric），E1 显示 Cost 2 + 1 = 3。

E1 与 E2 的差别可以压缩成一张表：

| 度量类型 | 路由表显示的 Cost | 两条同目的外部路由怎么比 | 与其他类型共存 |
|---|---|---|---|
| E1 | 到 ASBR 的内部 Cost + 外部 Metric | 先比总 Cost，再按内部/外部细节比较 | 同一目的网段同时有 E1 和 E2 时，**优先 E1** |
| E2 | 只显示外部 Metric | 先比外部 Metric，相同再比到 ASBR 的内部 Cost | 排在 E1 之后 |

在华为设备上，E1、E2 路由在 `display ip routing-table` 里都显示为 `O_ASE`，优先级 150；`display ospf routing` 的 Type 列才区分 `Type1` 和 `Type2`。E2 的默认 Metric 是 1，可以在 `import-route` 时用 `cost` 修改。

### 5.4 转发地址与路由标记

五类 LSA 里有两个字段在考试和工程里都常出现：

- **FA（Forwarding Address，转发地址）**：如果 FA 是 `0.0.0.0`，去外部网络的流量交给 ASBR 转发；如果 FA 非 0，流量直接发往 FA 指向的下一跳（通常是和 ASBR 同网段的另一台路由器）。引入路由的接口也运行 OSPF 且不是静默接口时，ASBR 会把该接口地址作为 FA，其他路由器可直接走最优路径，不必绕到 ASBR。**FA 非 0 时，路由器必须有一条区域内或区域间路由能到达 FA；如果只有外部路由能到 FA，这条外部路由不会被装入路由表。**
- **External Route Tag（外部路由标记）**：32 位字段，只在 ASBR 重分发时由策略打上（如 `import-route ... tag` 或 route-policy），OSPF 自己不会修改它，也不拿它算路。典型用途是**防环**：双点双向重分发时，给从 BGP（Border Gateway Protocol，边界网关协议）进 OSPF 的路由打 tag，再重分发回 BGP 时拒绝带该 tag 的路由。Day 19 专门练。

数据面上，终端 PC1 去 198.51.100.0/24 的包在 R1 命中 `O_ASE`，下一跳 10.0.12.2；R2 下一跳 10.0.23.3；R3 命中 NULL0 后丢弃。ping 不通不代表路由没生效，用路由表和 `display fib` 确认即可。

## 6. 核心机制四：读懂 `display ospf lsdb` 与排错

### 6.1 命令族与过滤语法

`display ospf lsdb` 可以按类型过滤，语法是 `display ospf lsdb { router | network | summary | asbr | ase | nssa } [ link-state-id ]`，方括号里的 `link-state-id` 随类型变化：

| 命令 | 过滤的 LSA | `link-state-id` 填什么 | 用途 |
|---|---|---|---|
| `display ospf lsdb` | 全部 | 不填 | 看整个 LSDB 的目录 |
| `display ospf lsdb router <id>` | 一类 | 路由器自己的 Router ID | 看某台路由器的接口清单 |
| `display ospf lsdb network <ip>` | 二类 | DR 的接口 IP | 看广播网段成员 |
| `display ospf lsdb summary <network>` | 三类 | 目的网络地址 | 看 ABR 摘要的路由与 Cost |
| `display ospf lsdb asbr <id>` | 四类 | ASBR 的 Router ID | 确认本区域有没有去 ASBR 的路标 |
| `display ospf lsdb ase <network>` | 五类 | 外部网络地址 | 看外部路由 Metric、E type、FA、Tag |
| `display ospf lsdb nssa <network>` | 七类 | 外部网络地址 | NSSA 区域里看七类替身 |

辅助命令：`display ospf routing` 看 OSPF 路由的精确类型（Intra-area / Inter-area / Type1 / Type2）与 Cost；`display ospf abr-asbr` 看 ABR/ASBR 信息；`display ospf interface` 看接口 Cost、网络类型、DR/BDR；`display ospf brief` 看 Router ID 与 ABR/ASBR 标志；`display ip routing-table protocol ospf` 看最终路由表。过滤关键字和明细字段在不同 VRP（Versatile Routing Platform，通用路由平台）版本里略有差异，敲之前用 `?` 确认。

### 6.2 一段输出逐行读

完成下面的实验后，在 R1 上执行 `display ospf lsdb`，会看到类似下面的内容（省略了部分行，行的先后顺序因设备而异）：

```
[R1] display ospf lsdb
         OSPF Process 1 with Router ID 1.1.1.1
                 Link State Database

                         Area: 0.0.0.0
 Type      LinkState ID    AdvRouter          Age  Len   Sequence   Metric
 Router    1.1.1.1         1.1.1.1            305  60    80000004       1
 Router    2.2.2.2         2.2.2.2            312  60    80000005       1
 Network   10.0.1.1        1.1.1.1            290  36    80000002       0
 Network   10.0.12.2       2.2.2.2            288  36    80000003       0
 Sum-Net   10.0.23.0       2.2.2.2            300  28    80000001       1
 Sum-Net   10.255.0.3      2.2.2.2            300  28    80000001       1
 Sum-Asbr  3.3.3.3         2.2.2.2            298  28    80000001       1
 ASE       198.51.100.0    3.3.3.3            295  36    80000001       1
```

逐行解读：

- `Router 1.1.1.1 AdvRouter 1.1.1.1`：R1 自己的一类 LSA，Link State ID 就是自己的 Router ID；
- `Router 2.2.2.2 AdvRouter 2.2.2.2`：R2 在 Area 0 的一类 LSA；
- `Network 10.0.1.1 AdvRouter 1.1.1.1`：R1 在连接终端的广播网段上当 DR，Link State ID 是 DR 接口 IP；哪怕这个网段上只有 R1 一台 OSPF 路由器，也会产生二类 LSA；
- `Network 10.0.12.2 AdvRouter 2.2.2.2`：R2 在 R1–R2 网段上当 DR；
- `Sum-Net 10.0.23.0` 与 `Sum-Net 10.255.0.3`（AdvRouter 2.2.2.2）：R2 为 Area 1 网段和 R3 的 LoopBack0 生成的三类 LSA，Metric 1 表示 R2 到该网段的 Cost；
- `Sum-Asbr 3.3.3.3 AdvRouter 2.2.2.2`：四类 LSA，告诉 Area 0「ASBR 3.3.3.3 在我这边，去它 Cost 1」；
- `ASE 198.51.100.0 AdvRouter 3.3.3.3`：R3 产生的五类 LSA，Link State ID 是外部网络地址，Metric 1（默认 E2）。有的版本会把 `ASE` 单独列在 `AS External Database` 段，内容相同。

同时要注意**看不到什么**：看不到 R3 的 `Router` 一类 LSA，也看不到 Area 1 的二类 `Network 10.0.23.3`——它们被 R2 挡在区域里；如果出现 R3 的一类 LSA，要怀疑 R2 把两个区域合并了。

### 6.3 常见异常定位

| 现象 | 先查什么 | 常见原因 |
|---|---|---|
| R1 的 LSDB 里没有 `ASE` | R3 `display ospf lsdb ase`、`display ip routing-table protocol static` | 静态路由没生效、OSPF 视图里没配 `import-route static`、被 route-policy 过滤 |
| 有 `ASE` 但没有外部路由 | R1 `display ospf lsdb asbr 3.3.3.3`、`display ospf routing` | 缺四类 LSA（R2 不是 ABR 或 Area 1 没跑 OSPF）、FA 不可达、路由优先级冲突 |
| 没有 `Sum-Net` | R2 `display ospf brief`、`display ospf interface` | R2 没有同时挂在两个区域、源区域网段没进 OSPF、ABR 汇总/过滤策略 |
| 以太网段没有 `Network` | `display ospf interface` 看 Type | 接口被改成了 P2P（此时本来就没有二类）、接口没使能 OSPF、邻居没 Full |
| `NSSA` 条目没被翻译成 `ASE` | ABR 的 NSSA 配置、七类明细的 P 位 | P 位为 0、NSSA 翻译者没有选出来或配置不一致 |
| 同一前缀有多条三类/五类 | 对比各行 `AdvRouter` 和 Metric | 多 ABR/多 ASBR 正常冗余，不是重复错误；比较总 Cost 与 FA |

## 7. 实验：亲手读一遍 LSDB

### 7.1 拓扑与地址规划

场景：远航贸易总部财务部终端 PC1 在总部网段，需要访问华东分公司网段 10.0.23.0/24、分公司 LoopBack0，以及合作伙伴网段 198.51.100.0/24。R3 用一条指向 NULL0 的静态路由模拟合作伙伴网段，并把它重分发进 OSPF。实验使用 eNSP（Enterprise Network Simulation Platform，企业网络仿真平台）里的路由器，接口名 `GE0/0/0` 是 `GigabitEthernet0/0/0`（千兆以太网接口 0/0/0）的简写。

```
PC1(10.0.1.10) ── R1(1.1.1.1) ── 10.0.12.0/24 ── R2(2.2.2.2) ── 10.0.23.0/24 ── R3(3.3.3.3) ── 198.51.100.0/24(NULL0)
                       Area 0                         Area 0 / Area 1            Area 1
```

| 设备 | 接口 | 地址/掩码 | 区域 | 说明 |
|---|---|---|---|---|
| PC1 | — | 10.0.1.10/24，网关 10.0.1.1 | — | 财务部测试终端 |
| R1 | GE0/0/0 | 10.0.1.1/24 | Area 0 | 连接 PC1 |
| R1 | GE0/0/1 | 10.0.12.1/24 | Area 0 | 与 R2 互联 |
| R1 | LoopBack0 | 10.255.0.1/32 | Area 0 | Router ID 1.1.1.1 |
| R2 | GE0/0/0 | 10.0.12.2/24 | Area 0 | ABR，连接 R1 |
| R2 | GE0/0/1 | 10.0.23.2/24 | Area 1 | 连接 R3 |
| R2 | LoopBack0 | 10.255.0.2/32 | Area 0 | Router ID 2.2.2.2 |
| R3 | GE0/0/0 | 10.0.23.3/24 | Area 1 | ASBR，连接 R2 |
| R3 | LoopBack0 | 10.255.0.3/32 | Area 1 | Router ID 3.3.3.3 |

地址规划里有两个细节：终端所在网段 10.0.1.0/24 要宣告进 Area 0，否则 PC1 没有回程路由；R2 的 LoopBack0 放 Area 0、GE0/0/1 放 Area 1，这样 R2 才是 ABR。

### 7.2 命令对照表

| 命令 | 作用 |
|---|---|
| `ip route-static 198.51.100.0 255.255.255.0 NULL0` | 加一条指向空接口的静态路由，模拟外部网段 |
| `import-route static` | 在 OSPF 进程视图把静态路由引入为五类 LSA |
| `import-route static type 1` | 以 E1 类型引入，默认是 E2 |
| `import-route static cost 10` | 指定外部 Metric，不配默认为 1 |
| `undo import-route static` | 撤销引入，让 LSA 被 MaxAge 撤销 |
| `display ospf lsdb router <id>` | 看指定路由器的一类 LSA 明细 |
| `display ospf lsdb network <ip>` | 看指定 DR 接口 IP 的二类 LSA |
| `display ospf lsdb summary <net>` | 看指定网段的三类 LSA |
| `display ospf lsdb asbr <id>` | 看指定 ASBR 的四类 LSA |
| `display ospf lsdb ase <net>` | 看指定外部网段的五类 LSA 明细 |
| `display ospf lsdb nssa <net>` | 看 NSSA 区域里指定外部网段的七类 LSA |
| `display ospf abr-asbr` | 看 ABR/ASBR 列表与去它们的 Cost |
| `display ospf routing` | 看 OSPF 路由的精确类型与下一跳 |
| `display ospf brief` | 看 Router ID、ABR/ASBR 标志和区域 |
| `display ospf interface` | 看接口 Cost、网络类型、DR/BDR |

### 7.3 第 1 步：三台路由器的完整配置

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

`ospf 1 router-id 1.1.1.1` 显式指定 Router ID，避免重启后变化；每个 `network` 把匹配的接口放进对应区域，反掩码 `0.0.0.0` 表示精确匹配一个 /32 地址。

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

R2 的 GE0/0/0 和 LoopBack0 在 Area 0，GE0/0/1 在 Area 1，因此自动成为 ABR，不需要单独命令；同一个接口只能属于一个区域。

**R3：**

```
system-view
sysname R3
interface GigabitEthernet0/0/0
 ip address 10.0.23.3 24
interface LoopBack0
 ip address 10.255.0.3 32
ip route-static 198.51.100.0 255.255.255.0 NULL0
ospf 1 router-id 3.3.3.3
 import-route static
 area 1
  network 10.0.23.0 0.0.0.255
  network 10.255.0.3 0.0.0.0
```

`ip route-static ... NULL0` 的下一跳是空接口，路由始终活跃，适合模拟「我身后有 198.51.100.0/24」；`import-route static` 配在 **OSPF 进程视图**而不是 `area` 视图，配置后 R3 就成为 ASBR 并产生五类 LSA。PC1 的 IP 配成 10.0.1.10、掩码 255.255.255.0、网关 10.0.1.1。

### 7.4 第 2 步：验证邻居与 LSDB

三台路由器上分别执行：

```
display ospf peer brief
display ospf brief
display ospf interface
```

预期三台路由器的邻居都达到 `Full`；`display ospf brief` 里 R2 应带 `ABR` 标志，R3 应带 `ASBR` 标志；`display ospf interface` 里 GE 接口的网络类型是 `Broadcast`，R2 在 10.0.12.0/24 上是 DR、R3 在 10.0.23.0/24 上是 DR（默认优先级相同时 Router ID 大者当选）。

然后到 R1 上执行：

```
display ospf lsdb
display ospf lsdb ase
display ospf lsdb asbr
display ospf lsdb summary
display ospf routing
display ip routing-table protocol ospf
```

预期现象：

- R1 的 Area 0 里能看到 R1、R2 两条 `Router`，两条 `Network`（10.0.1.1 和 10.0.12.2），两条 `Sum-Net`（10.0.23.0 和 10.255.0.3），一条 `Sum-Asbr`（LinkState ID 3.3.3.3，AdvRouter 2.2.2.2）和一条 `ASE`（LinkState ID 198.51.100.0，AdvRouter 3.3.3.3）；
- 看不到 R3 的 `Router` 一类 LSA，也看不到 Area 1 的二类 10.0.23.3——它们被 R2 挡在区域里；
- `display ospf routing` 里，10.0.23.0/24 和 10.255.0.3/32 是 `Inter-area`，Cost 2；198.51.100.0/24 是 `Type2`，Cost 1；三条的下一跳都是 10.0.12.2；10.0.12.0/24 是 `Intra-area`，Cost 1；
- `display ip routing-table protocol ospf` 里，内部路由协议为 `OSPF`（优先级 10），外部路由 198.51.100.0/24 为 `O_ASE`（优先级 150）；
- `display ospf abr-asbr` 里能看到 ABR 2.2.2.2 和 ASBR 3.3.3.3 及对应 Cost。

### 7.5 第 3 步：观察 E2 与 E1 的差别

在 R3 上把引入类型从默认的 E2 改成 E1：

```
system-view
ospf 1
 undo import-route static
 import-route static type 1
```

先用 `undo` 撤掉旧的引入，再以 `type 1` 重新引入，避免同一进程里两种配置混在一起。随后在 R1 上执行：

```
display ospf lsdb ase 198.51.100.0
display ospf routing
display ip routing-table protocol ospf
```

预期 `ASE` 明细里的 `E type` 从 2 变成 1；`display ospf routing` 里 198.51.100.0/24 的类型从 `Type2` 变成 `Type1`，Cost 从 1 变成「到 ASBR 的内部 Cost 2 + 外部 Metric 1 = 3」。如果执行 `import-route static type 1 cost 10`，Cost 会变成 2 + 10 = 12；如果执行 `import-route static type 2 cost 10`，路由表显示的 Cost 是 10，到 ASBR 的内部 Cost 2 不显示在 Cost 列里，只在两条 E2 路由竞争时用来打破平局。

再改回默认 E2：

```
system-view
ospf 1
 undo import-route static
 import-route static
```

### 7.6 第 4 步：观察 LSA 的刷新与撤销

在 R1 上间隔一段时间连续执行两次 `display ospf lsdb router 1.1.1.1`，对比 `Age` 和 `Sequence`：

- `Age` 每秒加 1；
- `Sequence` 在 1800 秒刷新周期到达时加 1，同时 `Age` 归零；实验时间短看不到刷新没关系，记住规则即可：**序列号每次刷新加 1，老化时间到 3600 秒（MaxAge）被撤销，每 1800 秒刷新一次**。

再在 R3 上 `undo import-route static`，回 R1 看 `display ospf lsdb ase` 和 `display ospf routing`：`ASE 198.51.100.0` 和 198.51.100.0/24 路由都会消失。R3 撤销时把五类 LSA 的 Age 置为 MaxAge 泛洪出去，邻居收到后停止用它算路并删除；抓包能看到 Age 3600 的撤销报文，LSDB 里通常一闪而过；观察完记得重新 `import-route static`。

### 7.7 可选：把 Area 1 改成 NSSA 看七类

主实验完成后，想在 R2 和 R3 上同时把 Area 1 配成 NSSA 看七类：

```
system-view
ospf 1
 area 1
  nssa
```

两边配好并等邻居重新 Full 后，R3 上 `display ospf lsdb nssa` 应能看到 198.51.100.0 的 `NSSA` 条目、AdvRouter 3.3.3.3；R1 上 `display ospf lsdb ase` 仍能看到五类条目，但 AdvRouter 变成负责翻译的 ABR（以实际输出为准）。观察完用 `undo nssa` 恢复，细节 Day 10 展开。

### 7.8 本实验排错清单

| 现象 | 检查 | 原因与处理 |
|---|---|---|
| R1 没有 `ASE` | R3 上 `display ospf lsdb ase` 有没有 | 没有则查 R3 静态路由是否活跃、`import-route static` 是否配在 OSPF 进程视图 |
| R3 有 `ASE`、R1 没有 | R2 与两边邻居是否都 Full、`display ospf brief` 是否有 ABR | R2 没成为 ABR，或 Area 1 接口没宣告进 OSPF |
| R1 有 `ASE` 但路由表没有 198.51.100.0/24 | R1 上 `display ospf lsdb asbr 3.3.3.3` | 没有四类 LSA，或 FA 不可达；检查 R2 的 Area 0/1 配置 |
| R1 没有 `Network 10.0.12.2` | `display ospf interface` 的网络类型 | 接口被改成 P2P，或 DR 换到了 R1；P2P 没有二类属于正常 |
| E1 没生效 | R3 `display ospf lsdb ase 198.51.100.0` 明细的 `E type` | 忘记先 `undo import-route static`，或 `type 1` 未敲在 OSPF 视图 |
| 邻居不是 Full | Day 8 的 `display ospf peer`、`display ospf interface` | 区域号、反掩码、认证、MTU（Maximum Transmission Unit，最大传输单元）或网络类型不一致，先修邻居再看 LSDB |

排错顺序固定为：**先看邻居是否 Full，再看 LSDB 有没有对应 LSA，最后看路由表和转发**。跳步直接盯路由表，很容易把邻居问题误判成 LSA 问题。

## 8. 考点与必背

| 等级 | 要掌握的内容 |
|---|---|
| **★★★ 必须背** | 六类 LSA 的产生者、Link State ID、泛洪范围、作用；LSA 三元组（Type、Link State ID、Advertising Router）；新旧判断顺序（序列号 → 校验和 → 老化时间，MaxAgeDiff 900 秒，MaxAge 3600 秒，刷新 1800 秒，初始序列号 `0x80000001`）；五类 LSA 的 Metric Type（E1/E2）与选路（E1 累加内部 Cost，E1 优于 E2）；四类 LSA 不产生路由、只用于定位 ASBR；七类只在 NSSA 内泛洪、P 位与 ABR 翻译；路由代码 O / O IA / O E1 / O E2 与 LSA 的对应 |
| **★★ 会用** | `display ospf lsdb` 及 `router / network / summary / asbr / ase / nssa` 过滤；一类 LSA 的 Link 类型（StubNet、TransNet、P2P、VLink）；二类 LSA 的 Link State ID 是 DR 接口 IP；三类 LSA 的 Cost 含义与多 ABR 选路；Forwarding Address 为 0 与非 0 的区别；External Route Tag 的防环用途；E2 的选路顺序（先外部 Metric，再内部 Cost） |
| **★ 了解** | Opaque LSA（9/10/11 类）；OSPFv3（Open Shortest Path First version 3，OSPF 第 3 版）的 LSA 重构（Day 25）；MaxAge 撤销流程（提前老化 + 泛洪）；`import-route` 的 `cost`、`tag`、`type` 参数；NSSA 的 P 位翻译规则细节（Day 10） |

### 8.1 记忆口诀

- **「一类二类管内区，三类跨区四类找，五类全 AS 跑，七类 NSSA 里绕」**：泛洪范围。
- **「1 2 生 O，3 生 IA，5 生 E，4 只找 ASBR」**：LSA 与路由的对应。
- **「序列号大者新，校验和大者新，MaxAge 最新，差 900 看小」**：新旧判断。
- **「E1 加内又加外，E2 只算外；E1 比 E2 优先」**：外部路由度量。
- **「Link State ID：一类自己，二类 DR 口，四类 ASBR，三五看目的」**：Link State ID 速记（三类、五类、七类看目的网络）。

### 8.2 高频易错点清单

| <span class="mark-bad">常见误解</span> | <span class="mark-good">正确理解</span> |
|---|---|
| 二类 Network-LSA 的 Link State ID 是网段地址 | 是 DR 在该网段的接口 IP 地址，通告路由器是 DR 的 Router ID |
| 三类 LSA 的 Link State ID 是 ABR 的 Router ID | 是目的网络地址；通告路由器才是 ABR 的 Router ID |
| 四类 LSA 会算出 O IA 路由 | 四类不产生路由，只为五类 LSA 提供去 ASBR 的路径开销 |
| 五类 LSA 只在 ASBR 所在区域泛洪 | 五类在整个 OSPF AS 内泛洪（Stub、Totally Stub 等特殊区域除外） |
| 七类 LSA 能直接跨区域泛洪 | 七类只在 NSSA 内泛洪，由 ABR 按 P 位翻译成五类后才传到其他区域 |
| E2 路由的 Cost 包含到 ASBR 的内部开销 | E2 路由在路由表里显示的 Cost 只是外部 Metric，内部开销只在 E2 之间比较时使用 |
| 老化时间越大 LSA 越新 | 序列号相同时，老化时间小的一般更新（更晚产生）；只有 MaxAge 特殊，它表示撤销、视为最新 |
| 只有两台路由器直连就没有二类 LSA | 看接口网络类型：以太网广播口即使只连两台也有 DR 和二类，P2P 口才没有 |

:::exam 考试速记
LSA 题先看类型定产生者和范围：问「谁产生」找 ABR/ASBR/DR/每台路由器；问「Link State ID」对号入座（一类=Router ID，二类=DR 接口 IP，三类=目的网络，四类=ASBR Router ID，五类/七类=外部网络）；问「为什么 R1 看不到 R3 的一类 LSA」答区域隔离；问「E1 和 E2 的区别」答是否累加内部 Cost；问「四类的作用」答定位 ASBR。序列号题记住初始 `0x80000001`、越大越新、MaxAge 3600、刷新 1800、MaxAgeDiff 900。输出题先看 `Type` 列和 `AdvRouter` 列，再找 `Metric` 和明细里的 `E type`、`Forwarding Address`。
:::

## 9. 自测题（3 题） {#quiz}

**1.【单选】** R3 是 Area 1 里的 ASBR，引入了外部路由 198.51.100.0/24。R1 在 Area 0，通过 ABR R2 学到这条外部路由。在 R1 的 LSDB 里，关于这条外部路由会看到哪些 LSA：

A. 只有 R3 产生的一条五类 LSA  
B. R2 产生的三类 LSA 和 R3 产生的五类 LSA，不需要四类  
C. R2 产生的四类 LSA（Link State ID 3.3.3.3）和 R3 产生的五类 LSA（Link State ID 198.51.100.0）  
D. R2 产生的四类 LSA 和 R2 翻译后的七类 LSA

**2.【单选】** 关于 OSPF 各类 LSA 的 Link State ID，下列对应正确的是：

A. 一类 Router-LSA：DR 的接口 IP  
B. 二类 Network-LSA：DR 的 Router ID  
C. 三类 Summary-LSA：ABR 的 Router ID  
D. 四类 ASBR-Summary-LSA：ASBR 的 Router ID

**3.【多选】** 关于 LSA 的新旧判断与外部路由，下列说法正确的有：

A. 同一条 LSA 的两个实例，序列号大的更新  
B. 序列号相同、校验和也相同时，LS Age 为 3600 秒的那条是最新的（表示撤销）  
C. 两条 LSA 的 LS Age 相差超过 900 秒时，老化时间小的较新  
D. 同一目的网段同时存在 E1 和 E2 路由时优先选择 E2；E1 的 Cost 只计算外部 Metric

## 自测题答案与解析 {#quiz-answers}

**1. 答案：C。** ASBR（R3）在 Area 1，它产生的五类 LSA 会泛洪到整个 AS，所以 R1 能看到（Link State ID 为外部网络地址 198.51.100.0）；但 R1 不知道 ASBR 3.3.3.3 在哪里，需要 ABR R2 为它生成四类 LSA（Link State ID 为 ASBR 的 Router ID 3.3.3.3）。A 漏了四类；B 错在 R1 看不到 Area 1 的拓扑，三类 LSA 描述的是普通网段而不是外部路由，定位 ASBR 还要靠四类；D 错在七类只在 NSSA 内泛洪，R1 在 Area 0 看到的是五类。

**2. 答案：D。** 四类 ASBR-Summary-LSA 的 Link State ID 是 ASBR 的 Router ID。A 错：一类是路由器自己的 Router ID；B 错：二类是 DR 的接口 IP；C 错：三类是目的网络地址。

**3. 答案：A、B、C。** A 正确：序列号越大越新；B 正确：序列号、校验和都相同时，MaxAge（3600 秒）的那条代表撤销，视为最新；C 正确：老化时间相差超过 MaxAgeDiff（900 秒）时，老化时间小的较新。D 错误：同一目的网段 E1 优先于 E2，且 E1 的 Cost 等于到 ASBR 的内部 Cost 加上外部 Metric，并不是只算外部 Metric。

---

**下一章预告**：Day 10 讲 OSPF 特殊区域与路由汇总。今天知道了五类 LSA 会传遍整个 AS，那如果某个区域只有几台低端路由器、扛不住大量外部 LSA 怎么办？明天用 Stub、Totally Stub、NSSA、Totally NSSA 四种区域类型给区域「减负」，再学 ABR 上的区域汇总与 ASBR 上的外部路由汇总。
