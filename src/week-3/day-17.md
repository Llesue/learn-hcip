# Day 17 · BGP 选路原则 {#day-17}

<p class="chapter-sub">BGP = Border Gateway Protocol（边界网关协议）<br/>PrefVal = Preferred Value（首选值）<br/>Local_Pref = Local Preference（本地优先级）<br/>MED = Multi-Exit Discriminator（多出口鉴别器）<br/>IGP Metric = Interior Gateway Protocol Metric（内部网关协议度量）</p>

:::key 一句话记住
BGP（Border Gateway Protocol，边界网关协议）对同一前缀的多条候选路由按固定顺序比较属性：**① 丢弃不可用 → ② PrefVal 大 → ③ Local_Pref 大 → ④ 本地始发 → ⑤ AS_Path（Autonomous System Path，自治系统路径）短 → ⑥ Origin（Origin Code，起源代码；i > e > ?）→ ⑦ MED 小 → ⑧ eBGP（External Border Gateway Protocol，外部边界网关协议）优于 iBGP（Internal Border Gateway Protocol，内部边界网关协议）→ ⑨ IGP Metric 小 → ⑩ Cluster List（簇列表）短 → ⑪ Router ID（Router Identifier，路由器标识）小 → ⑫ 邻居地址小**。分出胜负即停，前面表达偏好的属性都相同才可能负载分担。记忆主线是「先可控、再可信、最后客观」：越靠前越是本机能改的属性，越靠后越是打破平局的客观属性。
:::

:::note 范围提示
Day 17 是 H12-821（Core，核心方向）BGP 部分出题最多的一节：给几条路由和属性问选哪条、给需求问改哪个属性、给「为什么没选最短路」问原因。它完全建立在 Day 16 的属性之上，如果 Local_Pref、MED、AS_Path 的方向还没记牢，先回看 Day 16 第 3、4 节。今天的目标是把 11 步顺序背成条件反射，能用 `display bgp routing-table` 逐列解释「为什么选它」，并分清控制平面的路由过滤与数据平面的地址转换。
:::

## 0. 今天要解决什么问题

远航贸易总部所在自治系统（Autonomous System，AS）编号 65001，通过两家运营商双出口：运营商 A（AS 65100）作为**主用**，运营商 B（AS 65200）作为**备用**。总部边界 R1 从两家都学到 `192.0.2.0/24`，两条路由的 AS_Path 长度和 Local_Pref 都相同，R1 默认却只选一条：选的不是 A 该怎么改？主用断了能否自动切？总部与分公司 R4 同在 AS 65001，R4 通过 iBGP 学到的路由为什么不优？总部配了 NAT（Network Address Translation，网络地址转换），外部为什么还能直接 ping 通分支内网？`tracert` 第一跳为什么常显示 `* * *`？这些都属于今天的范围。

R1 的 BGP 表里有 eBGP、iBGP 和本机始发的多条候选，每条都带一串属性。**选路原则就是一把固定的尺子：按顺序比属性，谁先赢谁胜出。** 今天把每一格刻清楚，再用双出口加分支 iBGP 的实验把主备、路由泄露、NAT 和排错串起来。

## 1. 来历：为什么选路顺序长这样

BGP 选路规则不是一开始就这么长。RFC（Request for Comments，互联网标准文档）1771 定义 BGP-4，RFC 4271 第 9.1.2.2 节给出「决策过程」（Decision Process）：本地始发优先 → AS_Path 短 → Origin 优先 → MED 小 → eBGP 优于 iBGP → 到下一跳 IGP 开销小 → 仍相同按实现选。各厂商在此基础上加入私有扩展，例如华为的 PrefVal、Cluster List 长度、Router ID 比较等，形成今天的 11 步。

顺序逻辑是「**先信自己、再信邻居、最后看客观**」：

- **PrefVal、Local_Pref、本地始发**：本地管理员可控的主观偏好，放最前，避免被客观属性干扰。
- **AS_Path、Origin、MED**：邻居或上游带来的信息，表达经过的 AS 数、来源可靠性和邻居希望的入口。
- **eBGP/iBGP、IGP Metric、Cluster List、Router ID、邻居地址**：用于打破平局；PrefVal、Local_Pref、IGP Metric 在不同路由器上可不同，所以同一前缀在 AS 内不同位置可选不同出口；最后几步依赖唯一标识，保证结果确定、不振荡。

## 2. 术语逐个讲

术语分三组：选路属性、决策依据、出口机制。

### 2.1 选路属性

:::term PrefVal | Preferred Value（首选值）
华为设备的**私有属性**，只在本机有效，不随 Update 报文传给邻居。取值 0～65535，**越大越优**，默认 0。BGP 视图下 `peer x preferred-value <值>` 对从该邻居收到的路由生效，或用 route-policy 精确设置。它是选路第一步，优先级高于 Local_Pref。
:::

:::term Local_Pref | Local Preference（本地优先级）
只在 AS 内部使用的属性，**越大越优**，默认 100。从 eBGP 邻居收到的路由按 100 处理，不向 eBGP 邻居携带，但会通过 iBGP 传给 AS 内其他路由器。常用 `apply local-preference` 在入方向修改，决定整个 AS 的出方向。
:::

:::term MED | Multi-Exit Discriminator（多出口鉴别器）
可选非传递属性，告诉相邻 AS「请优选从哪个入口进来」，**越小越优**，默认 0。默认只在来自**同一相邻 AS** 的路由之间比较，跨 AS 要 `compare-different-as-med`。由上游 AS 决定是否采用，它可忽略或重置。
:::

:::term AS_Path | Autonomous System Path（自治系统路径）
路由经过的 AS 号序列。每经过一次 eBGP 通告，路由器把自己的 AS 号加在序列最前面，用来防环；选路时**越短越优**。长度只数 `AS_Sequence` 里的 AS 号个数，`AS_Set` 算 1 个，联邦的子 AS 号不计入。
:::

:::term Origin | Origin Code（起源代码）
标记路由最初如何进入 BGP：`i`（IGP，由 `network` 发布）、`e`（EGP = Exterior Gateway Protocol，外部网关协议，历史来源）、`?`（incomplete，由 `import-route` 重分发）。选路优先级是 **i > e > ?**，正常设计不建议随意改。
:::

### 2.2 决策依据与平局

:::term IGP Metric | Interior Gateway Protocol Metric（内部网关协议度量）
从本机到 BGP 路由 `Next_Hop` 的 IGP 开销。BGP 下一跳通常不是直连的（尤其是 iBGP），本机要递归查 IGP 路由表才能到达；前面属性打平时，选**到下一跳 IGP 度量最小**的路由。
:::

:::term Next_Hop | Next Hop（下一跳）
报文应交给的下一跳设备。eBGP 通告默认把下一跳改成自己接口的地址；iBGP 通告默认**不改变**下一跳。如果本机路由表里没有到 Next_Hop 的可达路由，这条 BGP 路由就不能成为最优，也不会下发到 IP（Internet Protocol，互联网协议）路由表。
:::

:::term Router ID | Router Identifier（路由器标识）
一台 BGP Speaker 的 32 位唯一标识，通常取 LoopBack0 地址。第 10 步比较的是**发来路由的邻居 Router ID**，不是本机 Router ID，**小者优**。邻居 Router ID 也相同时（如一台路由反射器反射的多条路由），再比较邻居 IP 地址，也是小者优。
:::

:::term Cluster List | Cluster List（簇列表）
RR（Route Reflector，路由反射器）场景使用的可选非传递属性，记录路由经过的簇 ID 序列，选路时**越短越优**。它和 Originator ID（Originator Identifier，发起者标识）一起防环：后者记录 AS 内最初发起该路由的 Router ID。
:::

### 2.3 出口与可靠性

:::term Load Balancing | Load Balancing（负载分担）
默认 BGP 对每个前缀只选一条最优路由，`>` 只有一个。多条路由的关键属性相同（同一前缀，PrefVal、Local_Pref、AS_Path、Origin、MED、eBGP/iBGP、IGP Metric、Cluster List 长度都相同）时，可配 `maximum load-balancing ebgp 2` 让它们同时进入 IP 路由表转发。Router ID 和邻居地址不再阻止负载分担，但对外通常仍只通告一条。
:::

:::term NAT | Network Address Translation（网络地址转换）
在转发时改写地址的机制，出口常用带端口复用的 NAPT（Network Address Port Translation，网络地址端口转换）。`nat outbound` 做源地址转换，让内网借用公网地址访问外网；`nat server` 做目的地址转换，把公网地址映射到内网服务器。NAT 只改数据包，不改变 BGP 路由通告。
:::

:::term BFD | Bidirectional Forwarding Detection（双向转发检测）
一种轻量级快速故障检测机制，毫秒级发现直连链路或转发路径故障。BGP 自身依赖 Keepalive 和 Hold Time，默认计时器较长；把 BFD 绑定到 BGP 邻居后，中间链路断了可更快拆除会话、触发收敛。
:::

## 3. 核心机制一：11 步选路逐条拆解

选路前先做有效性检查：下一跳可达、AS_Path 不含本地 AS、未被策略拒绝，才进入 11 步比较。下表列出每步比较项、方向与 BGP 表字段（不同 VRP = Versatile Routing Platform，通用路由平台版本的字段名略有差异，以实际输出为准）。

| 步 | 比较项（显示字段） | 方向 | 比较对象与要点 |
|---|---|---|---|
| 0 | 有效性（`*` 标记、`NextHop`） | — | 下一跳不可达（没有 `*`）、AS_Path 含本地 AS、被策略拒绝的路由直接淘汰 |
| 1 | **PrefVal**（`preferred` 字段） | 大者优 | 本机对某邻居路由设的本地权重；默认 0，不传邻居，范围 0～65535 |
| 2 | **Local_Pref**（`localpref` 字段） | 大者优 | 默认 100；从 eBGP 收到的路由按 100 计；只在 AS 内通过 iBGP 传播 |
| 3 | **本地始发**（`network` / `import-route` / `aggregate`） | 本地优先 | 本机始发的路由优先于邻居学来的；PrefVal 与 Local_Pref 比它更靠前 |
| 4 | **AS_Path 长度**（`AS-path` 中的 AS 号数） | 短者优 | 只数 AS_Sequence 个数；AS_Set 算 1；联邦子 AS 序列不计入 |
| 5 | **Origin**（`Origin` 字段） | i > e > ? | `network` 为 `igp`，`import-route` 为 `incomplete`，`e` 为历史来源 |
| 6 | **MED**（`MED` 字段） | 小者优 | 默认 0；默认只比较来自同一相邻 AS 的路由；跨 AS 要 `compare-different-as-med` |
| 7 | **eBGP 优于 iBGP**（`From` 的邻居关系） | eBGP 优先 | 同一前缀既有 eBGP 路由又有 iBGP 路由且前面属性相同时，优选 eBGP |
| 8 | **到 Next_Hop 的 IGP Metric** | 小者优 | 递归查 IGP 路由表；直接相连的 eBGP 下一跳通常开销相同 |
| 9 | **Cluster List 长度**（`Cluster list`） | 短者优 | RR 场景；没有簇列表视为长度 0，经过的簇越少越好 |
| 10 | **Router ID**（`From: 地址 (Router ID)`） | 小者优 | 比较发来这条路由的邻居 Router ID，不是本地 Router ID |
| 11 | **邻居 IP 地址**（`From` 的地址） | 小者优 | 邻居 Router ID 也相同时（例如同一台 RR）才轮到这一步 |

背的时候分三段：**前三步（本地可控）** PrefVal → Local_Pref → 本地始发；**中间三步（邻居信息）** AS_Path → Origin → MED；**后五步（客观平局）** eBGP → IGP Metric → Cluster List → Router ID → 邻居地址。

### 3.1 两条等长路由，为什么最后选了 R2

实验里 R1 从运营商 A 的 R2（AS 65100）和运营商 B 的 R3（AS 65200）各收到一条 `192.0.2.0/24`，由 R5（AS 65300）始发，AS_Path 分别为 `65100 65300` 和 `65200 65300`，长度都是 2；两条 Local_Pref 都 100、Origin 都 `igp`、MED 都 0，都是 eBGP，下一跳都直连。

前 9 步全部打平，第 10 步比较邻居 Router ID：R2 的 Router ID 是 `10.255.0.2`，R3 的是 `10.255.0.3`，**10.255.0.2 较小，所以 R1 优选 R2 的路由**。在 BGP 表里只摘出关键字段看：

```
From: 203.0.113.2 (10.255.0.2)   AS-path: 65100 65300   Origin: igp   localpref 100   MED 0   preferred 0
From: 203.0.113.6 (10.255.0.3)   AS-path: 65200 65300   Origin: igp   localpref 100   MED 0   preferred 0
```

实际输出带 `*`、`>` 等标记，部分版本在次优路由旁写 `not preferred for router ID`。R1 选 R2 与带宽无关，纯粹是 Router ID 小；若把 R2 的 Router ID 改成 `10.255.0.9`，同样条件下 R3 就会胜出。属性全打平时选路结果由 Router ID 决定，往往不是管理员刻意设计的。

### 3.2 几处最常考的计数与边界

- **AS_Path 计数**：只看 `AS_Sequence` 中的 AS 号个数；`AS_Set` 不管有几个 AS 都按 1 个算；联邦（Confederation）子 AS 号不计入；eBGP 通告自动在头部加一个本地 AS 号。
- **本地始发与 Origin**：`network` 产生的是 `i`，`import-route` 重分发的是 `?`；本地始发优先在第 3 步，Origin 在第 5 步，是两回事；本地始发路由也可能在第 1、2 步被 PrefVal 或 Local_Pref 更大的路由压过。
- **MED**：默认只比来自同一相邻 AS 的多条路由，跨 AS 直接跳过；默认 0。
- **标星与标箭头**：`*` 表示路由有效（下一跳可达），`>` 表示当前最优；只有带 `>` 的最优路由会下发到 IP 路由表并通告给邻居。

## 4. 核心机制二：Local_Pref 与 MED 的分工配合

### 4.1 一个管出方向，一个管入方向

| 对比项 | Local_Pref | MED |
|---|---|---|
| 控制方向 | **出方向**：本 AS 去外网走哪个出口 | **入方向**：影响上游 AS 回本 AS 走哪个入口 |
| 配置位置 | 本 AS 边界入方向（import） | 本 AS 边界出方向（export），把建议带给上游 |
| 比较方向 | 大者优 | 小者优 |
| 默认值 | 100（eBGP 收到的路由也按 100） | 0 |
| 传播范围 | 只在 AS 内通过 iBGP 传递，不发给 eBGP 邻居 | 可选非传递属性，通常只在直连相邻 AS 间有效 |
| 谁做决定 | 本 AS 内的 BGP 路由器（靠 iBGP 保持一致） | 上游 AS 的路由器，可以不采用 |
| 典型场景 | 双运营商主备、按业务选出口 | 同一运营商多条链路（双归属同一 AS）时优选入口 |

双运营商主备的标准组合是：**出方向用 Local_Pref，入方向用 AS_Path 加长**（或与运营商约定 Community 策略）。

- **出方向**：在 R1 对来自运营商 A 的路由设 `apply local-preference 200`，B 保持默认 100，R1 选 A；Local_Pref 经 iBGP 传给 R4，R4 也选 A。不要用 PrefVal 做这件事：它只留在 R1 本机，R4 看不到，AS 内其他路由器仍按默认 100 和 Router ID 选路。
- **入方向**：企业只能在发出的路由属性上给上游「建议」。本拓扑里两家运营商是不同 AS，R1 给它们设不同 MED 时，它们各自只看到一条来自 AS 65001 的路由，不会跨 AS 比 MED，而且 MED 不是传递属性；跨不同运营商做入方向主备要用 **AS_Path 加长**，发往备用方向的路由多加本地 AS 号，让外部优选主用方向。
- **MED 什么时候有用**：总部两条链路都接到**同一个运营商 AS** 时。例如 R1 和 R6 都接入 AS 65100，运营商内部同时收到两条来自 AS 65001 的路由，比较 MED 才成立：主链路 export 设 `apply med 100`，备用设 `apply med 200`，上游优选 100 的入口。配置片段如下（`PUBLIC` 是只允许发布的公网前缀列表）：

```
ip ip-prefix PUBLIC index 10 permit 203.0.113.0 24
route-policy FROM-A permit node 10
 apply local-preference 200
route-policy TO-A-PRIMARY permit node 10
 if-match ip-prefix PUBLIC
 apply med 100
route-policy TO-A-BACKUP permit node 10
 if-match ip-prefix PUBLIC
 apply med 200
```

`FROM-A` 没有 `if-match`，匹配所有路由，挂在 R1 对 R2 的 import 方向；后两段挂在同一运营商两条链路的 export 方向，用 MED 告诉上游优选主链路。

### 4.2 配合时容易忽略的三个点

1. **方向要对齐**：去程走 A、回程却从 B 回来，在有状态防火墙或 NAT 的网络里容易因会话表对不上而丢包，主备设计要让两个方向选到同一个运营商。
2. **MED 依赖上游配合**：企业只能在自己发出的路由上写 MED，上游可以重置或忽略；跨运营商不能把 MED 当硬保证，真正可控的是自己 AS 内的 Local_Pref。
3. **缺失的 MED 视为 0**：带 MED 100 的路由与不带 MED（默认 0）的路由相比反而更差，配置要成对。`compare-different-as-med` 让路由器比较不同相邻 AS 的 MED，只适合实验，生产慎用。

## 5. 核心机制三：eBGP、iBGP 与 IGP 可达性

### 5.1 eBGP 与 iBGP 的差别

| 对比项 | eBGP | iBGP |
|---|---|---|
| 邻居是否同 AS | 不同 AS | 同一 AS |
| 邻居地址与连通性 | 通常用直连接口地址，默认 TTL（Time To Live，生存时间）为 1；用 LoopBack 建邻居要配合 `ebgp-max-hop` | 不要求直连，常用 LoopBack，需要 `peer x connect-interface LoopBack0` |
| 通告时是否改下一跳 | 改为自己接口的地址（或策略指定地址） | **默认不改**，保留从 eBGP 学到的下一跳 |
| Local_Pref | 不向 eBGP 邻居携带 | 随 iBGP 更新传给 AS 内邻居 |
| AS_Path | 发送时在头部加入本地 AS 号 | 不修改 AS_Path |
| 路由通告规则 | 把最优路由（包括 iBGP 学来的）通告给 eBGP 邻居 | 从 iBGP 学到的路由不再传给其他 iBGP 邻居（水平分割，靠 Day 18 的 RR 或联邦解决） |
| 对 IGP 的依赖 | 直连建邻居只依赖直连链路；LoopBack 建邻居需路由可达 | 邻居 LoopBack 和 iBGP 路由的下一跳都依赖 AS 内 IGP 可达 |

### 5.2 BGP 邻居与会话建立在什么之上

BGP 用 TCP（Transmission Control Protocol，传输控制协议）179 端口建邻居，正常时 `display bgp peer` 显示 `Established`；若停在 `Idle`、`Connect` 或 `Active`，依次查两端地址与掩码、AS 号、路由是否可达、是否放行 TCP 179。iBGP 邻居常用 LoopBack0，R1 与 R4 用 `10.255.0.1` 和 `10.255.0.4` 建邻居，两端都要配 `peer x connect-interface LoopBack0`，且 AS 65001 内的 OSPF（Open Shortest Path First，开放最短路径优先）必须把两个 `/32` 环回地址互相通告；没有这条路由，TCP 连接建不起来，邻居到不了 `Established`。

### 5.3 iBGP 的下一跳问题

iBGP 默认不改下一跳。R1 从 R2 学到 `192.0.2.0/24`，下一跳是 `203.0.113.2`，通过 iBGP 发给 R4 时 Next_Hop 仍是它。如果 AS 65001 的 IGP 只通告内部链路和环回口，没有通告 `203.0.113.0/30`，R4 路由表里就没有去 `203.0.113.2` 的路由，于是 BGP 表虽有这条路由却没有 `>`、也不进 IP 路由表。在 R1 的 BGP 视图对 R4 配 `peer 10.255.0.4 next-hop-local`，发给 R4 的路由下一跳改为 R1 的 BGP 源地址 `10.255.0.1`，该地址经 OSPF 可达，路由立刻变优。另一种做法是把运营商链路网段通告进 IGP，但会把外部链路暴露在 IGP 里，一般不推荐。

第 8 步 IGP Metric 也以可达性为前提：多条 iBGP 路由下一跳不同时，每台路由器按自己到下一跳的开销选最小者，所以同一前缀在 AS 内不同位置可能选不同出口，这是正常的「就近出口」行为。

## 6. 核心机制四：从选路结果到出口策略

### 6.1 谁进路由表、谁被通告

每台 BGP Speaker 对每个前缀只选一条最优路由（带 `>`）：进入 IP 路由表并通告给邻居；有效但非最优的路由（只有 `*`）不会被通告。最优路由消失时，BGP 从剩余候选里重选，叫路由收敛。

`maximum load-balancing ebgp 2` 可让多条关键属性相同的最优路由同时进 IP 路由表分担，前提是 PrefVal、Local_Pref、本地始发、AS_Path、Origin、MED、eBGP/iBGP、IGP Metric、Cluster List 长度都相同；它只影响本机转发，对邻居仍只通告一条。

### 6.2 对运营商的白名单 export

eBGP 默认把本机所有最优路由通告给邻居，包括 iBGP 学来的私网路由和从另一家运营商学来的路由。不过滤有两类问题：**私网路由泄露**（运营商学到内网网段、外部可直接访问内网，不要指望运营商帮你过滤私网前缀）；**成为中转 AS**（从 A 学来的路由通告给 B，企业变成两家运营商之间的转发路径）。

解决办法是在所有 eBGP 邻居的 **export 方向做白名单**，只放行本企业拥有、需要对外发布的公网前缀（通常一到三条）；route-policy 末尾隐含 deny，不需逐条拒绝私网：

```
ip ip-prefix PUBLIC index 10 permit 203.0.113.0 24
route-policy TO-PUBLIC permit node 10
 if-match ip-prefix PUBLIC
bgp 65001
 peer 203.0.113.2 route-policy TO-PUBLIC export
 peer 203.0.113.6 route-policy TO-PUBLIC export
```

`TO-PUBLIC` 的 node 10 只匹配 `203.0.113.0/24`，没有 `apply`，命中后属性不变，其余路由不发布；不要在末尾加没有 `if-match` 的 `permit` 节点，否则全部放行。验证时除 `display bgp routing-table` 外，还要看 `display bgp routing-table peer <邻居地址> advertised-routes`，确认只剩白名单。

### 6.3 NAT 与 export 过滤：两个层面，不能互相替代

| 对比项 | NAT | export 路由过滤 |
|---|---|---|
| 工作层面 | 数据平面（转发） | 控制平面（路由） |
| 改什么 | 改写数据包的地址和端口（源地址转换、目的地址转换） | 决定哪些前缀由 BGP 通告给邻居 |
| 配置位置 | 接口下 `nat outbound`、`nat server` | BGP 邻居的 `route-policy ... export` |
| 能否替代对方 | 不能 | 不能 |

**NAT 不会阻止运营商学到私网路由**：没有 export 过滤时，R1 会把 `10.0.1.0/24`、`192.168.30.0/24` 通告给两家运营商，运营商就能直接把包路由到内网。反过来，**只做 export 过滤、不做 NAT 也不行**：过滤后运营商不知道内网地址，内网访问外网时源地址仍是 `10.0.1.10` 或 `192.168.30.10`，外部回包没有去私网的路由；必须由 R1 在出口做源地址转换，回包按公网地址回到 R1，再由 NAT 会话表还原给内网。

双出口冗余时，**两个运营商接口都要配 `nat outbound`**，否则主用一断，备用接口路由通也上不了外网；ACL（Access Control List，访问控制列表）也要放行所有内网网段，漏掉分支网段是最常见的「总部能上、分支不能上」原因。

### 6.4 tracert 的回程问题

`tracert` 发出 TTL（Time To Live，生存时间）逐次加 1 的探测包，每跳把 TTL 减 1，减到 0 时该跳向源地址回 ICMP（Internet Control Message Protocol，互联网控制报文协议）超时报文；`tracert` 显示的是这些**回包**里的源地址，不是去程经过了谁。常见现象：

1. **回程路由缺失或不对称**：去程能到不代表回程能回来；回程没有去源网段的路由，或走了另一家运营商被策略丢弃，就停在某一跳或一直 `* * *`。
2. **NAT 改写导致第一跳 `* * *`**：探测包经过 R1 时源地址和端口被改写，中间路由器回送的 ICMP 超时报文里嵌的是改写前的原始 IP 头，NAT 设备按会话表找不到匹配项就丢弃。此时 `ping` 和外网访问都正常，是经典现象，不是链路故障。
3. **中间设备过滤 ICMP**：防火墙或 ACL 不放行 ICMP 超时报文也会显示 `* * *`，业务可能正常。

排障优先用 `ping` 结合两端路由表：`ping` 验证往返，能通说明去程和回程都有路；路由器上用 `ping -a <源地址>` 指定源地址测试。看到第一跳超时先确认是否 NAT 或 ICMP 过滤所致。

### 6.5 主备切换什么时候触发

BGP 只在**邻居会话断开**或**下一跳不可达**时撤销路由、重新选路。如果主用链路的传输网断了，而 R1 接 R2 的直连口仍 Up、邻居仍 `Established`，R1 会继续把流量发给 R2，直到 Hold Time 超时（默认 180 秒，Keepalive 默认 60 秒）才发现。可在两端配 BFD（Bidirectional Forwarding Detection，双向转发检测），例如 BGP 视图下 `peer x bfd-enable`，毫秒级检测故障并触发收敛；需两端都启用，命令以设备版本为准。

## 7. 实验：双出口主备与分支 iBGP

实验跑通主线：R1 双归两家运营商并默认按 Router ID 选路；用 Local_Pref 把主用改成 A；分支 R4 用 iBGP 接入并解决下一跳；观察私网路由泄露并用白名单封堵；用 NAT 恢复出网；验证主备切换和负载分担。环境为 eNSP（Enterprise Network Simulation Platform，企业网络仿真平台）中的路由器和常见 VRP 版本，接口编号与命令以实际设备为准，不确定时用 `?` 查看。

### 7.1 拓扑与地址规划

```
                         R5 (AS 65300)
                        LoopBack1 192.0.2.10/24
                     .10/30              .14/30
                        |                  |
              198.51.100.9/30      198.51.100.13/30
                        |                  |
       R2 (AS 65100) ---+                  +--- R3 (AS 65200)
              LoopBack0 10.255.0.2/32         LoopBack0 10.255.0.3/32
              203.0.113.2/30               203.0.113.6/30
                        \                  /
                     .1/30              .5/30
                          R1 (AS 65001)
                    LoopBack0 10.255.0.1/32
                    LoopBack1 203.0.113.100/32
                  /                          \
          10.0.1.1/24                     10.0.14.1/24
              |                                  |
      PC1 10.0.1.10/24                 R4 (AS 65001)
      网关 10.0.1.1                    LoopBack0 10.255.0.4/32
                                       192.168.30.1/24
                                              |
                                      PC2 192.168.30.10/24
                                      网关 192.168.30.1
```

| 设备 | 接口 | IP 地址 | 说明 |
|---|---|---|---|
| PC1（Personal Computer，个人计算机） | — | `10.0.1.10/24`，网关 `10.0.1.1` | 总部测试终端 |
| R1 | GE0/0/0 | `10.0.1.1/24` | 连接 PC1 |
| R1 | GE0/0/1 | `203.0.113.1/30` | 连接 R2（运营商 A） |
| R1 | GE0/0/2 | `203.0.113.5/30` | 连接 R3（运营商 B） |
| R1 | GE0/0/3 | `10.0.14.1/24` | 连接 R4 |
| R1 | LoopBack0 | `10.255.0.1/32` | Router ID、iBGP 源地址 |
| R1 | LoopBack1 | `203.0.113.100/32` | 模拟总部对外服务地址 |
| R4 | GE0/0/0 | `10.0.14.2/24` | 连接 R1 |
| R4 | GE0/0/1 | `192.168.30.1/24` | 连接 PC2 |
| R4 | LoopBack0 | `10.255.0.4/32` | Router ID、iBGP 源地址 |
| PC2 | — | `192.168.30.10/24`，网关 `192.168.30.1` | 分支测试终端 |
| R2 | GE0/0/0 | `203.0.113.2/30` | 连接 R1 |
| R2 | GE0/0/1 | `198.51.100.9/30` | 连接 R5 |
| R2 | LoopBack0 | `10.255.0.2/32` | Router ID |
| R3 | GE0/0/0 | `203.0.113.6/30` | 连接 R1 |
| R3 | GE0/0/1 | `198.51.100.13/30` | 连接 R5 |
| R3 | LoopBack0 | `10.255.0.3/32` | Router ID |
| R5 | GE0/0/0 | `198.51.100.10/30` | 连接 R2 |
| R5 | GE0/0/1 | `198.51.100.14/30` | 连接 R3 |
| R5 | LoopBack0 | `10.255.0.5/32` | Router ID |
| R5 | LoopBack1 | `192.0.2.10/24` | 模拟外部服务器网段 `192.0.2.0/24` |

场景：PC1、PC2 访问 `192.0.2.10`，外部访问总部 `203.0.113.100`，`10.0.1.0/24` 和 `192.168.30.0/24` 不能出现在运营商 BGP 表里。`GE0/0/0` 是 `GigabitEthernet0/0/0`（千兆以太网接口）的简写；R1 需要 4 个三层接口，默认口不够可加卡或按实际编号替换；`NULL0` 是空接口，指向它的静态路由让 BGP 有路由可发布。

### 7.2 命令对照表

| 命令 | 视图 | 作用 |
|---|---|---|
| `peer x connect-interface LoopBack0` | BGP 视图 | 指定 iBGP 报文从 LoopBack0 发出 |
| `peer x next-hop-local` | BGP 视图 | 发给该 iBGP 邻居的路由下一跳改为本机地址 |
| `route-policy 名称 permit node 10` | 系统视图 | 创建策略节点，末尾隐含 deny |
| `if-match ip-prefix 名称` | route-policy 视图 | 按前缀列表匹配；不写则匹配所有 |
| `apply local-preference 200`、`apply med 100`、`apply as-path 65001 additive` | route-policy 视图 | 分别设置本地优先级、MED、追加 AS_Path |
| `peer x route-policy 名称 import/export` | BGP 视图 | 在入/出方向应用策略 |
| `nat outbound 2000` | 接口视图 | 对出接口流量做源地址转换 |
| `display bgp routing-table peer x advertised-routes` | 用户视图 | 查看发给某邻居的路由，验证 export 过滤 |

### 7.3 步骤 1：接口地址与 OSPF

**R1：**

```
system-view
sysname R1
interface GigabitEthernet0/0/0
 ip address 10.0.1.1 24
interface GigabitEthernet0/0/1
 ip address 203.0.113.1 30
interface GigabitEthernet0/0/2
 ip address 203.0.113.5 30
interface GigabitEthernet0/0/3
 ip address 10.0.14.1 24
interface LoopBack0
 ip address 10.255.0.1 32
interface LoopBack1
 ip address 203.0.113.100 32
ip route-static 203.0.113.0 255.255.255.0 NULL0
ospf 1
 area 0
  network 10.0.1.0 0.0.0.255
  network 10.0.14.0 0.0.0.255
  network 10.255.0.1 0.0.0.0
```

**R4：**

```
system-view
sysname R4
interface GigabitEthernet0/0/0
 ip address 10.0.14.2 24
interface GigabitEthernet0/0/1
 ip address 192.168.30.1 24
interface LoopBack0
 ip address 10.255.0.4 32
ospf 1
 area 0
  network 10.0.14.0 0.0.0.255
  network 10.255.0.4 0.0.0.0
  network 192.168.30.0 0.0.0.255
```

**R2：**

```
system-view
sysname R2
interface GigabitEthernet0/0/0
 ip address 203.0.113.2 30
interface GigabitEthernet0/0/1
 ip address 198.51.100.9 30
interface LoopBack0
 ip address 10.255.0.2 32
```

**R3：**

```
system-view
sysname R3
interface GigabitEthernet0/0/0
 ip address 203.0.113.6 30
interface GigabitEthernet0/0/1
 ip address 198.51.100.13 30
interface LoopBack0
 ip address 10.255.0.3 32
```

**R5：**

```
system-view
sysname R5
interface GigabitEthernet0/0/0
 ip address 198.51.100.10 30
interface GigabitEthernet0/0/1
 ip address 198.51.100.14 30
interface LoopBack0
 ip address 10.255.0.5 32
interface LoopBack1
 ip address 192.0.2.10 24
```

PC1、PC2 按规划配好 IP 与网关。要点：

- `network 网段 反掩码` 在 OSPF 里是**启用匹配接口进入 OSPF**，不是发布任意前缀；`0.0.0.255` 匹配 `/24`，`0.0.0.0` 匹配 `/32`。R1 与 R4 通过 OSPF 学到对方 LoopBack0 和两个内网网段。
- R1 的 `ip route-static 203.0.113.0 255.255.255.0 NULL0` 让路由表存在精确的 `/24`，供 BGP `network` 发布；LoopBack1 的 `/32` 模拟对外服务，比 `/24` 静态路由更精确，发往 `203.0.113.100` 的包交给 R1 本机。
- R4 不配默认路由，以免掩盖 iBGP 下一跳不可达的问题。

验证：

```
display ospf peer brief
display ip routing-table protocol ospf
```

R1 与 R4 的 OSPF 邻居应为 `Full`；R1 路由表能看到 `10.255.0.4/32`、`192.168.30.0/24`，R4 能看到 `10.255.0.1/32`、`10.0.1.0/24`；R1 ping `10.0.14.2`、R4 ping `10.0.1.1` 应通。

### 7.4 步骤 2：建立 BGP 邻居，观察默认选路

**R1：**

```
bgp 65001
 router-id 10.255.0.1
 peer 203.0.113.2 as-number 65100
 peer 203.0.113.6 as-number 65200
 peer 10.255.0.4 as-number 65001
 peer 10.255.0.4 connect-interface LoopBack0
 network 203.0.113.0 255.255.255.0
 network 10.0.1.0 255.255.255.0
```

**R4：**

```
bgp 65001
 router-id 10.255.0.4
 peer 10.255.0.1 as-number 65001
 peer 10.255.0.1 connect-interface LoopBack0
 network 192.168.30.0 255.255.255.0
```

**R2：**

```
bgp 65100
 router-id 10.255.0.2
 peer 203.0.113.1 as-number 65001
 peer 198.51.100.10 as-number 65300
```

**R3：**

```
bgp 65200
 router-id 10.255.0.3
 peer 203.0.113.5 as-number 65001
 peer 198.51.100.14 as-number 65300
```

**R5：**

```
bgp 65300
 router-id 10.255.0.5
 peer 198.51.100.9 as-number 65100
 peer 198.51.100.13 as-number 65200
 network 192.0.2.0 255.255.255.0
```

这段配置建立 R1 与两家运营商的 eBGP、与 R4 的 iBGP 邻居，并发布总部和分支网段。这里**故意先不加 export 过滤、不打 Local_Pref、也不配 NAT**，后面会看到默认配置会泄露私网。`network` 要求路由表存在**掩码完全一致**的路由，四个发布前缀都已满足。

验证：

```
display bgp peer
display bgp routing-table 192.0.2.0
display ip routing-table 192.0.2.0
```

- 所有邻居应为 `Established`。
- R1 的 `192.0.2.0/24` 有两条候选，AS_Path 分别为 `65100 65300` 和 `65200 65300`，长度都是 2；前 9 步打平，第 10 步比 Router ID，`10.255.0.2 < 10.255.0.3`，来自 R2 的路由带 `>`，下一跳 `203.0.113.2`。
- R4 的 BGP 表也有 `192.0.2.0/24`，但下一跳仍是 `203.0.113.2`，R4 没有去它的路由，所以无 `>`、不进路由表；PC2 ping `192.0.2.10` 不通。
- PC1 ping `192.0.2.10` 暂时能通，是因为 `10.0.1.0/24` 被泄露给运营商、返程路由存在，属于「靠泄露凑通」。

### 7.5 步骤 3：解决分支 iBGP 的下一跳

在 R1 的 BGP 视图下给 iBGP 邻居 R4 加下一跳本地化：

```
bgp 65001
 peer 10.255.0.4 next-hop-local
```

这条命令只影响 R1 发给 R4 的路由，不改变 R1 自己的 BGP 表。验证：R4 上 `display bgp routing-table 192.0.2.0` 的最优下一跳变为 `10.255.0.1`，路由表出现 `192.0.2.0/24`；PC2 ping `192.0.2.10` 能通（仍依赖泄露的返程路由）。

### 7.6 步骤 4：Local_Pref 做主备

在 R1 上创建策略，把来自运营商 A 的路由 Local_Pref 设为 200：

```
route-policy FROM-A permit node 10
 apply local-preference 200
quit
bgp 65001
 peer 203.0.113.2 route-policy FROM-A import
```

node 10 没有 `if-match` 表示匹配所有路由，只挂在 R2 的 import 方向，所以只影响运营商 A 的路由；200 大于默认 100，R1 在第 2 步就分出胜负。验证：

```
display bgp routing-table 192.0.2.0
```

R1 上来自 R2 的路由带 `>`、`localpref 200`，来自 R3 的仍是 100；R4 的 BGP 表也能看到 `localpref 200`（经 iBGP 传播），同样优选 A。PC1、PC2 ping `192.0.2.10` 都经 R1 → R2 → R5。

可顺手验证 PrefVal 本地性：R1 执行 `peer 203.0.113.6 preferred-value 200` 后在第 1 步改选 R3；R4 看不到 PrefVal，仍按 Local_Pref 200 优选 R2。验证后 `undo` 掉。

### 7.7 步骤 5：观察泄露并用白名单修复

先看默认行为。在 R1 上查看发给 A 的路由：

```
display bgp routing-table peer 203.0.113.2 advertised-routes
```

除 `203.0.113.0/24` 外，还能看到 `10.0.1.0/24`、`192.168.30.0/24`，发给 B 的列表里甚至有从 R2 学来的 `192.0.2.0/24`。R5 的 `display ip routing-table protocol bgp` 能看到两个私网网段，`ping 192.168.30.10` 能 ping 通分支终端——这就是私网路由泄露；此时还没配 NAT，能通是因为路由被通告了出去。

在 R1 上配置白名单 export：

```
ip ip-prefix PUBLIC index 10 permit 203.0.113.0 24
route-policy TO-PUBLIC permit node 10
 if-match ip-prefix PUBLIC
quit
bgp 65001
 peer 203.0.113.2 route-policy TO-PUBLIC export
 peer 203.0.113.6 route-policy TO-PUBLIC export
```

`TO-PUBLIC` 只允许 `203.0.113.0/24` 通过，其余路由被末尾隐含 deny 丢弃；两个运营商邻居都要挂，只挂一个仍会从另一边泄露。验证：

- R1 两个方向的 `advertised-routes` 只剩 `203.0.113.0/24`。
- R5 上 `192.168.30.0/24` 无路由，ping `192.168.30.10` 和 `10.0.1.10` 都不通。
- PC1、PC2 ping `192.0.2.10` 也失败：源地址是私网地址，R5 已无回程路由；export 过滤只管「发什么路由」。
- R5 ping `203.0.113.100` 仍通，因为公网段仍在白名单里。

### 7.8 步骤 6：配置 NAT，让内网恢复出网

在 R1 上创建基本 ACL 匹配两个内网网段，并在两个运营商接口上都做源地址转换：

```
acl number 2000
 rule 5 permit source 10.0.1.0 0.0.0.255
 rule 10 permit source 192.168.30.0 0.0.0.255
quit
interface GigabitEthernet0/0/1
 nat outbound 2000
interface GigabitEthernet0/0/2
 nat outbound 2000
```

`acl number 2000` 是基本 ACL，`rule ... permit source 网段 反掩码` 圈出需要转换的源网段；`nat outbound 2000` 对出接口匹配 ACL 的流量做源地址转换，不指定地址池时借用接口地址（Easy IP，NAPT 的一种）。两个接口都配，切到备用时也能转换。

验证：PC1、PC2 ping `192.0.2.10` 恢复；R5 仍看不到私网路由，回包按 `203.0.113.1`（或备用接口 `203.0.113.5`）回到 R1，由 NAT 会话还原给内网。R5 仍 ping 不通 `192.168.30.10`、`10.0.1.10`：NAT 只转换内网主动发起的会话，外网主动访问私网地址没有映射，运营商也没有私网路由。R1 上 `display nat session all` 可看到转换表项。

这证明 NAT（数据平面）与 export 过滤（控制平面）解决两个问题：NAT 不能阻止路由泄露，export 过滤也不能替代 NAT。

### 7.9 步骤 7：入方向用 AS_Path 加长

出方向已固定走 A，入方向还没约束：R5 去 `203.0.113.0/24` 目前恰好按 Router ID 选 R2，若 R2 的 Router ID 更大，回程就会走 B。在 R1 上给发往运营商 B 的路由多加一个本地 AS 号：

```
route-policy TO-B permit node 10
 if-match ip-prefix PUBLIC
 apply as-path 65001 additive
quit
bgp 65001
 peer 203.0.113.6 route-policy TO-B export
```

`TO-B` 仍只放行 `203.0.113.0/24`，并用 `apply as-path 65001 additive` 追加一个 65001，加上 eBGP 自动添加的本地 AS，B 和 R5 看到更长的 AS_Path。验证：R5 上 `display bgp routing-table 203.0.113.0`，经 R2 的 AS_Path 为 `65100 65001`（长度 2），经 R3 的更长（如 `65200 65001 65001`），R5 优选 R2；R5 ping `203.0.113.100` 仍通且回程走 A。这里不能用 MED 代替：两家运营商是不同 AS，MED 默认只比同一相邻 AS 的路由，给 R2/R3 设不同 MED 不会改变 R5 的选择。

### 7.10 步骤 8：验证主备切换

关闭 R1 连接运营商 A 的接口：

```
interface GigabitEthernet0/0/1
 shutdown
```

等待几秒收敛，检查：

- R1 上 `display bgp routing-table 192.0.2.0` 只剩来自 R3 的路由（Local_Pref 100）并带 `>`；`display ip routing-table 192.0.2.0` 下一跳变为 `203.0.113.6`。
- R5 上 `display bgp routing-table 203.0.113.0` 也只剩经 R3 的路由；R5 ping `203.0.113.100` 改走 B。
- PC1、PC2 ping `192.0.2.10` 短暂丢包后恢复，源地址由 R1 在 GE0/0/2 上转换为 `203.0.113.5`；旧 NAT 会话未老化时需多等几秒。

恢复接口：

```
interface GigabitEthernet0/0/1
 undo shutdown
```

R1 重新与 R2 建立邻居，来自 R2 的路由带着 Local_Pref 200 重新最优；R2 重新把 `203.0.113.0/24` 通告给 R5（AS_Path 更短），R5 的回程切回 R2，PC ping 恢复经 R2 转发。这里关的是直连接口，邻居立刻断开，切换很快；若是 R1–R2 仍 Up 的中间链路故障，要靠 Hold Time 超时或两端 BFD 快速检测。

### 7.11 步骤 9：负载分担（可选）

若想让两条链路同时分担出方向流量，可先去掉 Local_Pref 策略，再开负载分担：

```
bgp 65001
 undo peer 203.0.113.2 route-policy FROM-A import
 maximum load-balancing ebgp 2
```

收敛后 R1 上 `display ip routing-table 192.0.2.0` 能看到两条等价路由，下一跳为 `203.0.113.2` 和 `203.0.113.6`；两条候选只有 Router ID 和邻居地址不同，负载分担忽略这两个平局裁决属性。它只影响 R1 本地出方向转发，回程仍由 AS_Path 加长固定走 A，不是双向分担；验证后 `undo` 掉并挂回 `FROM-A`。

### 7.12 常见故障与排错清单

| 现象 | 可能原因 | 处理 |
|---|---|---|
| R1 与 R4 的 iBGP 邻居不是 `Established` | LoopBack 不可达、漏配 `connect-interface`、OSPF 未通告环回口 | 查两端路由表与 OSPF 邻居 |
| R4 有 `192.0.2.0/24` 但无 `>`、路由表无 | iBGP 不改下一跳，R4 到 `203.0.113.2` 无路由 | R1 对 R4 配 `next-hop-local` |
| 运营商能 ping 内网，`advertised-routes` 出现私网 | 没配 export 白名单 | 两个 eBGP 邻居都挂 `TO-PUBLIC`，复查 |
| 白名单后 PC 不能上外网 | 没配 NAT、只配一个接口、ACL 漏分支网段 | 两个出口接口都 `nat outbound`，ACL 含两个内网段 |
| 主用中间链路断了不切换 | 直连口仍 Up、邻居仍 `Established` | 两端启用 BFD for BGP 或缩短 Hold Time |
| PC ping 通但 `tracert` 第一跳 `* * *` | NAT 改写了内嵌包，或 ICMP 被过滤 | 以 ping 和两端路由表为准 |

## 8. 考点与必背

| 等级 | 要掌握的内容 |
|---|---|
| **★★★ 必须背** | 11 步顺序与方向：PrefVal（大）→ Local_Pref（大）→ 本地始发 → AS_Path（短）→ Origin（i > e > ?）→ MED（小，仅同邻 AS）→ eBGP 优于 iBGP → IGP Metric（小）→ Cluster List（短）→ Router ID（小）→ 邻居地址（小）；PrefVal 只本地有效、Local_Pref 只 iBGP 传、MED 默认不比不同 AS；只有最优路由进路由表并通告；`display bgp routing-table` 字段含义；负载分担前提；export 白名单与 NAT 的区别；`next-hop-local` 的作用 |
| **★★ 会用** | 用 Local_Pref 设计出方向主备；用 MED（同一相邻 AS）或 AS_Path 加长（跨运营商）影响入方向；`peer x route-policy ... import/export`、`apply local-preference`/`apply med`/`apply as-path additive` 的配置；iBGP 邻居用 LoopBack + OSPF、`next-hop-local` 修下一跳；主备切换与 BFD for BGP；双出口都配 `nat outbound`；用 `ping -a` 和两端路由表排查回程 |
| **★ 了解** | RFC 4271 决策过程与厂商扩展；`compare-different-as-med`、`deterministic-med`、`advertise-med`；Cluster List 与 Originator ID 在 RR 场景的选路和防环（Day 18）；联邦对 AS_Path 计数的影响；`tracert` 的内嵌 ICMP 匹配细节 |

### 8.1 记忆口诀

- **「先自己（PrefVal、Local_Pref、本地始发），再邻居（AS_Path、Origin、MED），后客观（eBGP、IGP、Cluster、Router ID、邻居地址）」**：三段分组背顺序。
- **「PrefVal 大、Local_Pref 大、AS_Path 短、Origin i 最好、MED 小、Router ID 小」**：六个最常考方向。
- **「PrefVal 管己不管人，Local_Pref 管内不管外，MED 管进不管远」**：三者的作用范围。
- **「出方向靠 Local_Pref，入方向靠 MED 或 AS_Path 加长；NAT 改数据，export 管路由」**：出口设计与两个平面。
- **「iBGP 不改下一跳，IGP 要到 LoopBack；tracert 看回包，ping 看两头」**：iBGP 与排错。

### 8.2 高频易错点清单

| <span class="mark-bad">常见误解</span> | <span class="mark-good">正确理解</span> |
|---|---|
| PrefVal 会随路由传给 iBGP 邻居 | PrefVal 是华为私有本地属性，不传给任何邻居，只影响本机；全 AS 改选要用 Local_Pref |
| Local_Pref 越大越差 | Local_Pref 越大越优，默认 100；从 eBGP 收到时按 100 处理 |
| MED 可以在所有路由之间比较 | 默认只比同一相邻 AS 的路由；跨运营商要用 AS_Path 加长 |
| 同一前缀既有 eBGP 又有 iBGP 路由时优选 iBGP | 第 7 步 eBGP 优于 iBGP；iBGP 路由通常只在没有 eBGP 路由时胜出 |
| 最后平局时 Router ID 大者优 | BGP 选 Router ID 小者优，和 OSPF 的指定路由器选举相反 |
| 配了 `maximum load-balancing` 就能让任意两条路由都分担 | 只有前面表达偏好的选路属性相同的路由才能分担；Router ID 和邻居地址不阻止负载分担 |
| 配了 NAT 就不需要 export 过滤 | NAT 在数据平面改地址，不阻止运营商学私网路由；export 过滤在控制平面决定发哪些路由 |
| iBGP 学到的路由下一跳一定可达 | iBGP 默认不改下一跳，需要 IGP 可达或对端配 `next-hop-local` |

:::exam 考试速记
选路题按顺序排除，每步标「打平」或「已分胜负」，分出胜负就停；改 PrefVal 只想本机，AS 内都改选想 Local_Pref；影响邻居回程先分清同一运营商多链路（MED 小者优）还是跨运营商（AS_Path 加长）；MED 遇不同相邻 AS 默认不比；Router ID 是小的赢；iBGP 路由不优先查下一跳与 `next-hop-local`；配了 NAT 运营商还能 ping 内网，答路由泄露、要 export 白名单。
:::

## 9. 自测题（3 题） {#quiz}

**1.【单选】** R1（AS 65001）从 R2（AS 65100）和 R3（AS 65200）各学到一条 `192.0.2.0/24`。两条路由的 Local_Pref 都是 100，Origin 都是 `i`，MED 都是 0，均为 eBGP 路由，AS_Path 长度与到下一跳的 IGP 开销都相同。R2 的 Router ID 是 `10.255.0.2`，R3 的是 `10.255.0.3`。R1 优选：

A. R2 的路由，因为邻居 Router ID 较小  
B. R3 的路由，因为邻居 Router ID 较大  
C. 两条形成等价路由  
D. 无法判断

**2.【单选】** 管理员想让 AS 65001 内**所有**路由器都优选从 R2（AS 65100）学来的路由，最合适的配置是：

A. 在 R1 上对来自 R2 的邻居配 `peer 203.0.113.2 preferred-value 200`  
B. 在 R1 上对来自 R2 的路由用 route-policy 设 `apply local-preference 200` 并挂 import，同时 R1 与 AS 内其他路由器建立 iBGP 邻居  
C. 在 R2 上对发往 R1 的路由用 route-policy 设 `apply local-preference 200` 并挂 export  
D. 在 R1 上对来自 R3 的邻居配 `peer 203.0.113.6 preferred-value 200`

**3.【多选】** 关于 BGP 选路原则与负载分担，下列说法正确的有：

A. PrefVal 是华为私有属性，只在本机有效，数值越大越优  
B. Local_Pref 只在 iBGP 邻居间传递，数值越大越优，默认 100  
C. MED 默认只在来自同一相邻 AS 的路由之间比较，数值越小越优  
D. 同一前缀既有 eBGP 路由又有 iBGP 路由且前面属性都相同时，优选 eBGP 路由

## 自测题答案与解析 {#quiz-answers}

**1. 答案：A。** 前 9 步全部打平，第 10 步比较邻居 Router ID，**小者优**，`10.255.0.2 < 10.255.0.3`，优选 R2。B 把方向记反；C 错在未配负载分担默认只选一条；D 条件已足够判断。

**2. 答案：B。** 要让 AS 内所有路由器改选需改 Local_Pref（随 iBGP 传递）；R1 对来自 R2 的路由在 import 方向设 200，再经 iBGP 传给其他邻居。A 的 PrefVal 只影响 R1 本机；C 的 Local_Pref 不传给 eBGP 邻居；D 让 R1 选 R3，且 PrefVal 不传播。

**3. 答案：A、B、C、D。** A、B、C、D 分别是 PrefVal、Local_Pref、MED 和 eBGP 优于 iBGP 的正确描述。补充：`maximum load-balancing` 只能让前面表达偏好的属性相同的最优路由分担，不能把任意候选路由都放进路由表；Router ID 与邻居地址不影响负载分担。

---

**下一章预告**：Day 18 讲路由反射器与联邦。今天知道 iBGP 学到的路由不再传给其他 iBGP 邻居，导致 iBGP 必须全连接；明天看 RR（Route Reflector，路由反射器）怎么把邻居分成 RR、Client、Non-client 三种角色，用 Originator ID 和 Cluster List 防环，以及联邦怎么把一个大 AS 拆成多个子 AS。今天先把 iBGP 水平分割、11 步选路和下一跳问题记牢。
