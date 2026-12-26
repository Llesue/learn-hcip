# Day 18 · 路由反射器与联邦 {#day-18}

<p class="chapter-sub">RR = Route Reflector（路由反射器）<br/>Client / Non-client = Client / Non-client（客户 / 非客户）<br/>Cluster = Route Reflection Cluster（反射簇）<br/>Originator ID = Originator Identifier（发起者标识）<br/>Cluster List = Cluster List（簇列表）</p>

:::key 一句话记住
同一 AS（Autonomous System，自治系统）内的 BGP（Border Gateway Protocol，边界网关协议）路由器两两建立 iBGP（Internal Border Gateway Protocol，内部边界网关协议）邻居，N 台需要 N×(N−1)/2 条会话，规模一大就撑不住。**RR（Route Reflector，路由反射器）**打破 iBGP 水平分割：把 iBGP 邻居分成 Client 和 Non-client，按来源决定反射范围，反射时只加 **Originator ID** 和 **Cluster List** 防环，原有路径属性保留。**联邦**是另一种解法：把大 AS 拆成多个用私有 AS 号的子 AS，子 AS 之间是联邦 eBGP（External Border Gateway Protocol，外部边界网关协议），对外仍像一个 AS。
:::

:::note 范围提示
Day 18 对应 H12-821（Core，核心方向）的「BGP 大规模组网」考点，出题形式很固定：给一张 RR 拓扑问某台路由器能不能学到某条路由、问 Originator ID 和 Cluster List 怎么防环、问 RR 和联邦的区别。它接在 Day 17 选路之后（RR 场景会用到 Cluster List 长度参与选路），也是 Day 19 路由策略里「双点双向重分发」「策略匹配属性」的前置背景。
:::

## 0. 今天要解决什么问题

远航贸易总部在 AS 65001 里运行 BGP，10 台路由器中有 2 台边界分别连接运营商 A 和运营商 B，2 台核心、6 台汇聚。财务部小张在分公司每天要打开总部报销系统，研发部要访问总部代码仓库，这些流量都要经过边界，因此 AS 内每台路由器都得知道边界学来的外部路由。

问题出在 iBGP 的水平分割规则：**从 iBGP 邻居学到的路由，不能再通告给另一个 iBGP 邻居**。这条规则本意是防环——同一条路由在 AS 内绕圈时 AS_Path（AS Path，自治系统路径）不变，协议没有别的依据判断环路。但后果是：R1 从边界学到外网路由后，只能发给 eBGP 邻居，同在 AS 65001 里的 R2、R3 都收不到。要让每台路由器都学到，只能让所有 iBGP 路由器两两建立邻居，也就是**全连接（Full Mesh）**。

全连接的会话数量可以算出来：N 台路由器，每台要和其他 N−1 台各建一条会话；每条会话被两端各算一次，所以总数是 N×(N−1)/2。

| 路由器数量 N | 每台需要 N−1 条 | 全连接总会话数 N×(N−1)/2 | 单 RR 方案会话数 N−1 |
|---|---|---|---|
| 10 | 9 | 45 | 9 |
| 30 | 29 | 435 | 29 |
| 50 | 49 | 1225 | 49 |
| 100 | 99 | 4950 | 99 |

规模一大，四个问题同时出现：

- **配置量大**：N 台要写 N×(N−1) 条单向 `peer` 配置，新增一台还要逐台加邻居。
- **会话开销大**：每条会话都要维护 TCP（Transmission Control Protocol，传输控制协议）连接、Keepalive 报文、邻居状态和路由表副本，消耗内存与处理器资源。
- **故障域大**：一台设备 BGP 重启，其余 N−1 台的会话同时中断并重新收敛。
- **变更风险高**：改一个 AS 号或换一台边界设备，牵一发动全身，排障要逐台核对。

有没有办法既守住「iBGP 路由不在 AS 内绕圈」的底线，又不用两两全连接？今天学两种方案：**路由反射器（RR）**和**联邦（Confederation）**。前者在现有 AS 结构上改反射规则，是主流；后者把大 AS 拆成多个子 AS，是备选。

## 1. 来历：标准化之路

**路由反射器**的思想最早由 Cisco 的工程师提出，1996 年成为实验性标准 **RFC（Request for Comments，互联网标准文档）1966**（BGP Route Reflection: An Alternative to Full Mesh Internal BGP），后来在 **RFC 4456**（2006 年）中完善为正式标准。它的核心洞察是：iBGP 水平分割是为了防环，而环路只可能发生在「路由从哪来又传回哪去」的路径上；指定一台路由器（RR）作为 AS 内的中转站，并用 **Originator ID** 和 **Cluster List** 记录来路：前者记录原始发起者的 Router ID（Router Identifier，路由器标识），后者记录经过的簇标识序列，就能在打破全连接的同时精确防环。

**联邦**（Confederation）更早，**RFC 1965**（1996 年）提出，**RFC 3065**（2001 年）修订，2007 年由 **RFC 5065** 整理为现行标准。它把一个大 AS 拆成若干**子 AS**（Sub-AS = Sub-Autonomous System，子自治系统），每个子 AS 内部用私有 AS 号，子 AS 之间像 eBGP 一样交换路由（但不丢 Local_Pref（Local Preference，本地优先级）、MED（Multi-Exit Discriminator，多出口区分符）等属性），对外只暴露一个「总 AS 号」。每个子 AS 内部仍要全连接，但规模小了：100 台拆成 10 个子 AS，每个 10 台，全连接从 4950 条降到 10×45＝450 条，子 AS 之间再建少量联邦 eBGP 邻居。

两种方案都能解决全连接问题，但 RR 配置简单、扩展自然，成为事实上的主流；联邦配置复杂、跨子 AS 选路易出问题，现在更多出现在运营商和考试里。

## 2. 术语逐个讲

### 2.1 基础概念

:::term AS | Autonomous System（自治系统）
由同一个管理机构控制、对外呈现统一路由策略的一组网络。实验里的 `bgp 65001` 表示本地 AS 号是 65001；联邦中每个子 AS 也有 AS 号，但对外只暴露联邦 ID。
:::

:::term iBGP | Internal Border Gateway Protocol（内部边界网关协议）
同一个 AS 内部路由器之间建立的 BGP 邻居关系。iBGP 不修改 AS_Path，默认也不改 Next_Hop（下一跳属性）；更关键的是，从 iBGP 邻居学到的路由不会再通告给其他 iBGP 邻居，这就是水平分割，也是全连接要求的来源。
:::

:::term eBGP | External Border Gateway Protocol（外部边界网关协议）
不同 AS 的路由器之间建立的 BGP 邻居关系。普通 eBGP 默认把 Next_Hop 改成自己、在 AS_Path 最前面加上自己的 AS 号，用 AS 号防环。联邦子 AS 之间的「联邦 eBGP」是特殊形式。
:::

:::term Router ID | Router Identifier（路由器标识）
一台路由器在 BGP 等协议里的 32 位唯一标识，格式是点分十进制地址。BGP 用它标识邻居和选路打破平局；RR 默认把反射簇的标识取为自己的 Router ID，Originator ID 填的是路由原始发起者的 Router ID。
:::

### 2.2 RR 的角色与防环

:::term RR | Route Reflector（路由反射器）
AS 内被指定用来「反射」iBGP 路由的路由器。普通 iBGP 路由器从 iBGP 邻居学到的路由只能传给 eBGP 邻居，RR 则能把它再传给其他 iBGP 邻居（反射），打破全连接要求。RR 不是转发路径上的必经点，只在控制面反射路由，数据面仍按内部网关协议的最短路径转发。
:::

:::term Client / Non-client | Client / Non-client（客户 / 非客户）
RR 的 iBGP 邻居分两种角色：被**配置为 Client** 的邻居是客户（Client）；没有配置为 Client 的 iBGP 邻居是**非客户**（Non-client，可能是其他 RR，也可能是普通 iBGP 路由器）。注意「Client / Non-client」是相对于某台 RR 而言的，命令 `peer x reflect-client` 敲在 RR 上，邻居自己不需要配角色。
:::

:::term Cluster | Route Reflection Cluster（反射簇）
一台 RR 和它的所有 Client 组成一个**反射簇**（Cluster）。单 RR 簇只有一个 RR；为了冗余，一个簇也可以放多台 RR，互为备份并配相同 Cluster ID，Client 同时与多台 RR 建邻居。簇用 **Cluster ID**（Cluster Identifier，簇标识）区分，默认取 RR 的 Router ID，也可用 `reflector cluster-id` 指定。
:::

:::term Originator ID | Originator Identifier（发起者标识）
RR 反射路由时自动添加的可选非传递属性，值是路由在 AS 内的**原始发起者**（第一个产生这条路由的路由器）的 Router ID。防环规则：收到的路由如果 Originator ID 等于自己的 Router ID，说明路由绕回自己，直接丢弃。后续 RR 原样保留这个值，不改成自己的 Router ID。
:::

:::term Cluster List | Cluster List（簇列表）
RR 反射路由时自动添加的可选非传递属性，记录路由依次经过的 Cluster ID，每经过一个 RR 就把自己的 Cluster ID 加在最前面。防环规则：RR 收到路由发现 Cluster List 里已有**本簇 Cluster ID**，说明从本簇出去又绕回来了，直接丢弃。Cluster List 长度还在 BGP 选路后段参与比较（短者优）。
:::

### 2.3 联邦相关

:::term Confederation | Confederation（联邦 / 联盟）
把一个大 AS 拆成多个子 AS 的机制。大 AS 的真实 AS 号叫**联邦 ID**（Confederation ID），对外只用它；每个子 AS 有一个**私有 AS 号**（如 65100、65200），子 AS 之间是「联邦 eBGP」邻居：邻居 AS 号检查按 eBGP 做，但 AS_Path 里加的是 **AS_Confed_Sequence**（AS Confederation Sequence，联邦 AS 序列，用圆括号显示），Local_Pref、MED 等属性照常传递。华为命令：`confederation id 65001`、`confederation peer-as 65200`。
:::

:::term Sub-AS | Sub-Autonomous System（子自治系统）
联邦内部的成员 AS，有自己的 AS 号，通常从私有 AS 号范围 64512–65534 中选择（32 位私有 AS 号范围更大，以标准和设备支持为准）。子 AS 内部按 iBGP 规则工作，子 AS 之间按联邦 eBGP 规则工作；联邦外部只认识联邦 ID，看不到子 AS 号。
:::

:::term AS_Confed_Sequence / AS_Confed_Set | AS Confederation Sequence / AS Confederation Set（联邦 AS 序列 / 联邦 AS 集合）
联邦内部传递路由时，子 AS 号记录在 **AS_Confed_Sequence**（有序）或 **AS_Confed_Set**（聚合时的无序集合）中，和普通 AS_Path 分开存放。它们用于联邦内部防环，**对联邦外部隐藏**，也不计入 AS_Path 长度选路；对外发布时 AS_Path 里只出现联邦 ID。
:::

## 3. 核心机制一：RR 的角色与四条反射规则

理解 RR 先抓住一句话：**RR 没有发明新的报文，只是改变了 iBGP 路由的传播范围。** 一台普通 iBGP 路由器从 iBGP 邻居收到路由后，只存不用、不再转发给其他 iBGP 邻居；RR 则按「这条路由是从 Client 来的还是从 Non-client 来的」决定要不要反射、反射给谁。

角色有三个，而且**按邻居配置**：**RR** 在 BGP 视图下用 `reflect-client` 标记客户；**Client** 只需要和 RR 建 iBGP 邻居，不需要和其他 Client 建；**Non-client** 是 RR 的 iBGP 邻居但没有被标记为 Client，通常是另一台 RR 或连接两个簇的骨干路由器。一台路由器可以同时扮演多种角色，角色只对某一条邻居关系有意义。

### 3.1 四条反射规则逐条举例

RFC 4456 把「从 Client 学」和「从 Non-client 学」分别配上「发给 Client」和「发给 Non-client」，得到四条组合规则：

| 规则 | 来源 → 去向 | 结果 | 具体例子 |
|---|---|---|---|
| 规则 1 | Client → Client | 转发（除源 Client） | R1 从 Client R2 学到 203.0.113.0/24，反射给 Client R3，不反射回 R2 |
| 规则 2 | Client → Non-client | 转发 | 同一条 203.0.113.0/24 也反射给 Non-client R4 |
| 规则 3 | Non-client → Client | 转发 | R1 从 Non-client R4 学到 198.51.100.0/24，反射给 Client R2 和 R3 |
| 规则 4 | Non-client → Non-client | **不转发** | 同一条 198.51.100.0/24 不反射给另一个 Non-client R5 |

此外，Client 和 Non-client 学到的路由都会按普通 BGP 规则发给 eBGP 邻居；**从 eBGP 邻居学到的路由，发给所有 iBGP 邻居（Client 和 Non-client 都发）**。它相当于本机始发，不涉及水平分割，也不添加 Originator ID 和 Cluster List。例如 R1 从运营商 A 学到 192.0.2.0/24，会正常通告给 R2、R3、R4。

**为什么只有「Non-client → Non-client」不转发？** 经典设计里 Non-client 之间本来就全连接，RR 再转发一份既多余又可能成环；分层设计里 Non-client 往往是其他簇的 RR，它有自己的 Client 要照顾，不应把从它学来的路由再塞回另一个 Non-client。记成一句话：**Client 需要照顾，Non-client 自己照顾自己。**

### 3.2 全连接与 RR 的会话数计算

假设 AS 内有 N 台路由器，全部需要两两建立 iBGP 邻居：

- 全连接会话数 = N×(N−1)/2；
- 采用 1 台 RR、其余 N−1 台全部为 Client：每个 Client 只和 RR 建 1 条，RR 维护 N−1 条，总会话数 = **N−1**；
- 若采用同一簇内 2 台 RR 冗余，其余 N−2 台为 Client，每个 Client 分别和两台 RR 建邻居，两台 RR 之间也建 iBGP 邻居：总会话数 = 2×(N−2)＋1 = **2N−3**。

| N | 全连接 | 单 RR（N−1 台 Client） | 双 RR 同簇 |
|---|---|---|---|
| 10 | 45 | 9 | 17 |
| 50 | 1225 | 49 | 97 |
| 100 | 4950 | 99 | 197 |

从平方级降到线性级，这是 RR 最核心的价值。表中单 RR 方案把 RR 算在 N 台里；若题目是「N 台 Client 加 1 台 RR」，总会话数就是 N 条。RR 只在控制面反射路由，数据面仍由 IGP（Interior Gateway Protocol，内部网关协议）选出的最短路径转发，所以 RR 不一定在每条数据流的必经之路上。

## 4. 核心机制二：反射时的属性与两条防环规则

### 4.1 反射时哪些属性变、哪些不变

先把属性变化列成表：

| 属性 | 反射时的变化 | 原因与注意 |
|---|---|---|
| AS_Path | **不变** | RR 反射 iBGP 路由，iBGP 不加 AS 号；AS_Path 不变，所以需要额外防环属性 |
| Next_Hop（下一跳属性） | **默认不变** | 和普通 iBGP 一样，Client 要能通过 IGP 到达原始下一跳 |
| Local_Pref（Local Preference，本地优先级） | **保留** | RR 只是转发者，不改本地优先级 |
| MED（Multi-Exit Discriminator，多出口区分符） | **保留** | eBGP 学来的 MED 原样带给 Client |
| Community（团体属性） | **保留** | 用于打标签和策略匹配，RR 不会清掉 |
| Originator ID | **没有就添加，已有就保留** | 值是路由原始发起者的 Router ID |
| Cluster List | **把本簇 Cluster ID 加在最前面** | 记录路由经过的簇；本簇 ID 已存在时应当丢弃 |

Originator ID 和 Cluster List 都属于**可选非传递属性**（Optional Non-transitive）：可以带也可以不带，但出 AS 后不传播，不会污染外部选路。

### 4.2 Originator ID 防环：路由绕回发起者就丢

看一个两级 RR 的例子：R2 是原始发起者（Router ID 2.2.2.2），R1 是簇 1.1.1.1 的 RR，R6 是簇 6.6.6.6 的 RR，R1 与 R6 互为 Non-client，R3 是 R6 的 Client。

```
R2(2.2.2.2，原始发起者)
   │ iBGP (Client)
R1(RR，Cluster 1.1.1.1) ── iBGP (Non-client) ── R6(RR，Cluster 6.6.6.6)
                                                    │ iBGP (Client)
                                                  R3(Client)
```

假设 R2 用 `network` 发布了 203.0.113.0/24：

1. R1 从 Client R2 收到路由，填上 Originator ID **2.2.2.2**，并把本簇 Cluster ID **1.1.1.1** 加进 Cluster List。
2. R1 把路由反射给其他 Client 和 Non-client R6（规则 2）。R6 保持 Originator ID **2.2.2.2** 不变，再在 Cluster List 最前面加上 **6.6.6.6**，变成 `6.6.6.6, 1.1.1.1`。
3. R6 只能反射给自己的 Client R3（规则 3），R3 收到时带 `Originator: 2.2.2.2`、`Cluster list: 6.6.6.6, 1.1.1.1`。
4. 若路由绕回 R2，R2 见 Originator ID 等于自己的 Router ID 2.2.2.2，立即丢弃，环路终止。

关键点：**Originator ID 只记录最初发起者，后续 RR 不覆盖**；**收到路由的路由器发现它等于自己的 Router ID 就丢**。

### 4.3 Cluster List 防环：绕回本簇就丢

Cluster List 记录的是路由经过的簇，不是路由器。每经过一个 RR，RR 在把路由反射出去之前，先检查 Cluster List 里有没有**本簇的 Cluster ID**：有就丢弃，没有就把本簇 ID 加到最前面再发。

在上面的例子里，如果这条路由通过其他路径又回到 R1，R1 看到 Cluster List 里已有 1.1.1.1（本簇 ID）直接丢弃；回到 R6 同理。**同一簇内两台 RR 共享同一个 Cluster ID 时**，一台 RR 反射出去的路由被同簇另一台 RR 收到，后者看到本簇 ID 就不会再反射，避免簇内来回打转；Client 的冗余靠 Client 同时连接两台 RR 来保证，而不是靠 RR 互相反射。

Cluster List 还参与选路：当 Local_Pref、AS_Path 长度、Origin、MED、IGP 开销等前面的条件都相同时，**Cluster List 短的路由优先**（不同教材和版本对步骤编号略有差异，记住「短者优」即可）。

### 4.4 Next_Hop 保持原样：为什么会出现 0 best

RR 反射路由时默认**不修改 Next_Hop**。iBGP 路由的下一跳通常是原始发起者的 LoopBack0 地址；Client 的路由表里没有到这个下一跳的路由时，BGP 就无法把它选为最优：`display bgp routing-table` 会显示 `Paths: 1 available, 0 best` 和 `Original nexthop: ...`，`display ip routing-table <下一跳>` 为空，路由也不会进入路由表。

处理思路按优先级排：

1. **首选：让 IGP 通告所有 BGP 下一跳地址。** 把 LoopBack0 和 BGP 会话用到的地址都放进 OSPF 或 IS-IS（Intermediate System to Intermediate System，中间系统到中间系统），AS 内每台路由器天然可达原始下一跳，RR 不需要改任何属性。
2. **实验或临时补救：加静态路由。** 在 Client 上写一条到原始下一跳的静态路由，验证完再撤掉，避免掩盖 IGP 规划问题。
3. **谨慎使用：在 RR 上对 Client 配 `peer x next-hop-local`。** 这条命令把发往指定邻居的路由下一跳改为 RR 自己的地址。在部分 VRP（Versatile Routing Platform，通用路由平台）版本上，该命令对 RR 反射的路由不生效，配了以后 `reset bgp` 仍然可能看到 0 best；即使生效，也会让 RR 进入这条流量的转发路径。以实际版本验证为准，不要把 `next-hop-local` 当作首选。

**BGP 负责传路由，IGP 负责让下一跳可达**，两者缺一不可。

## 5. 核心机制三：Cluster 设计、冗余与 DR（Designated Router，指定路由器）/ BDR（Backup Designated Router，备份指定路由器）对比

### 5.1 Cluster ID 与配置命令

单簇里只有一台 RR 时，Cluster ID 默认等于 RR 的 Router ID（实验里 R1 默认就是 1.1.1.1）。需要手工指定时，在 BGP 视图下执行：

```
[R1] bgp 65001
[R1-bgp] reflector cluster-id 1.1.1.1
```

`reflector cluster-id` 后面跟点分十进制值，部分版本也支持 32 位整数形式，敲 `?` 看参数格式。规划原则：**同簇多台 RR 必须用相同 Cluster ID；不同簇必须用不同 Cluster ID。** 配错会有两种典型故障：同簇 RR 用了不同 ID，路由可能被反复反射；不同簇误用同一 ID，路由进入另一个簇时会被当成绕回本簇丢弃。

### 5.2 三种常见 Cluster 设计

| 设计 | 结构 | 优点 | 缺点与注意 | 适用场景 |
|---|---|---|---|---|
| 单 RR 单簇 | 1 台 RR + 若干 Client，Client 间不建邻居 | 配置最简单 | RR 单点故障，一挂 Client 全断 | 实验、小型网络 |
| 多 RR 同簇 | 2 台 RR 共享 Cluster ID，每个 Client 同时连两台 RR；两台 RR 间也建 iBGP（互不配 reflect-client） | 一台 RR 故障时 Client 仍能从另一台拿路由 | 会话数翻倍；两台 RR 要连相同的 Client 和上层邻居 | 生产网络最常见的冗余方式 |
| 多簇层次化 | 每簇各有 RR 和 Cluster ID；不同簇 RR 互为 Non-client；可继续分层 | 支撑大规模 AS，故障域更小 | 簇 ID 规划、Cluster List 长度和反射规则更复杂 | 大型运营商和企业骨干网 |

同簇双 RR 的配置思路可以写成下面这样（假设 Client 是 R2、R3，两台 RR 是 R1 和 R6）：

```
[R1] bgp 65001
[R1-bgp] reflector cluster-id 1.1.1.1
[R1-bgp] peer 10.255.0.2 as-number 65001
[R1-bgp] peer 10.255.0.2 connect-interface LoopBack0
[R1-bgp] peer 10.255.0.2 reflect-client
[R1-bgp] peer 10.255.0.3 as-number 65001
[R1-bgp] peer 10.255.0.3 connect-interface LoopBack0
[R1-bgp] peer 10.255.0.3 reflect-client
[R1-bgp] peer 10.255.0.6 as-number 65001
[R1-bgp] peer 10.255.0.6 connect-interface LoopBack0
```

R6 上配相同的 `reflector cluster-id 1.1.1.1`，把 R2、R3 配成 Client，把 R1 作为普通 Non-client（不加 `reflect-client`）；R2、R3 各自同时配置 R1 和 R6。R1 故障时，R2、R3 从 R6 仍能学到彼此的路由。R1 和 R6 交换 eBGP 学到的路由时不需要 Cluster ID，因为它不是反射路由。

### 5.3 为什么 RR 很像 OSPF 的指定路由器与备份指定路由器

RR 和 OSPF（Open Shortest Path First，开放最短路径优先）的 DR/BDR 思路很像：都是用中心节点把 N×(N−1)/2 的邻接关系降成线性。但两者有关键区别，考试也常拿来比较：

| 对比项 | OSPF DR / BDR | BGP RR |
|---|---|---|
| 解决的问题 | 广播 / NBMA（Non-Broadcast Multi-Access，非广播多路访问）网段邻接过多，减少 LSA（Link State Advertisement，链路状态通告）泛洪和邻接数 | AS 内 iBGP 全连接会话过多，减少 iBGP 邻居数量 |
| 标准地位 | OSPF 协议内置机制（RFC 2328） | BGP 的后天扩展（RFC 1966、RFC 4456），本质仍是路径矢量协议 |
| 产生方式 | 通过 Hello 报文中的优先级和 Router ID 自动选举，非抢占；BDR 是热备份 | 在 RR 上手工配置 `peer x reflect-client`，没有选举和抢占 |
| 作用范围 | 一个广播或 NBMA 网段 | 一个 AS 内的 iBGP 邻居 / 一个 Cluster |
| 数据面角色 | DR 在网段上生成 Network-LSA、转发泛洪，普通数据包仍按各自路由转发 | RR 只反射路由，数据面按 IGP 最短路径转发，可以不在转发路径上 |
| 冗余方式 | 协议自动选出 BDR，DR 故障时 BDR 接管 | 手工部署多台 RR，Client 同时连接多台，靠 BGP 会话与路由收敛 |
| 邻居关系 | DR/BDR 与所有 DRother（非 DR/BDR 路由器）建立邻接，DRother 之间停在 2-Way | RR 与 Client 建立 iBGP 邻居，Client 之间不建邻居 |

一句话总结：**模式相同（中心节点换扩展性），性质不同（DR/BDR 是 OSPF 内置状态机，RR 是 BGP 的部署方式）**。RR 不改变 BGP 的路径矢量本质，防环仍靠 Originator ID、Cluster List 和 AS_Path，而不是 LSA。

## 6. 核心机制四：联邦

### 6.1 联邦怎么工作

联邦把一个大 AS（联邦 ID 65001）拆成几个子 AS：

```
        联邦外部看到的：AS 65001
  ┌────────────────────────────────────────────┐
  │  子 AS 65100          子 AS 65200            │
  │  ┌─────────┐  联邦eBGP  ┌─────────┐          │
  │  │  R1 R2  │◄──────────►│  R3 R4  │          │
  │  └─────────┘            └─────────┘          │
  └────────────────────────────────────────────┘
```

- 子 AS 内部（如 R1 与 R2 同属 65100）仍是普通 iBGP 邻居，规模小，全连接成本低；
- 子 AS 之间（如 R2 与 R3）是**联邦 eBGP**：邻居的 `as-number` 填对方子 AS 号，同时用 `confederation peer-as` 声明联邦成员；
- 路由在子 AS 间传递时，AS_Path 里加入 `AS_Confed_Sequence`（显示为 `(65100)` 这种带括号的形式），对外发布时子 AS 号被剥掉，只留联邦 ID 65001；
- Local_Pref、MED 等属性在联邦 eBGP 之间**保留**（普通 eBGP 不传 Local_Pref）；
- 子 AS 间仍按 eBGP 规则检查 AS 号防环，两端的 `confederation peer-as` 必须互相声明。

### 6.2 联邦配置与解释

假设 R2 属于子 AS 65100、R3 属于子 AS 65200，两台路由器通过 10.0.23.0/24 直连，互为联邦 eBGP 邻居。R2 的配置：

```
[R2] bgp 65100
[R2-bgp] router-id 2.2.2.2
[R2-bgp] confederation id 65001
[R2-bgp] confederation peer-as 65200
[R2-bgp] peer 10.0.23.3 as-number 65200
[R2-bgp] quit
```

R3 的配置：

```
[R3] bgp 65200
[R3-bgp] router-id 3.3.3.3
[R3-bgp] confederation id 65001
[R3-bgp] confederation peer-as 65100
[R3-bgp] peer 10.0.23.2 as-number 65100
[R3-bgp] quit
```

逐行理解：

- `bgp 65100`：启动 BGP 进程并声明本路由器所属子 AS 是 65100；子 AS 内部的 iBGP 邻居也用 65100 作为 `as-number`。
- `confederation id 65001`：声明联邦对外的总 AS 号是 65001，外部邻居看到的本端 AS 是 65001 而不是 65100。
- `confederation peer-as 65200`：声明 AS 65200 是本联邦成员。漏配时双方对邻居角色判断不一致，可能建不起邻居或把联邦邻居当成普通外部 AS，以设备日志和 `display bgp peer` 为准。
- `peer 10.0.23.3 as-number 65200`：建立联邦 eBGP 会话，对端子 AS 号必须一致；子 AS 内部另外配置普通 iBGP 邻居，`as-number` 填 65100。

观察 AS 号变化：R2 始发 203.0.113.0/24，R3（子 AS 65200）看到的 AS 路径是 `(65100)`；R3 把它发布给联邦外部 AS 65002 时，外部只看到 `65001`，子 AS 序列被隐藏。反方向，外部 AS 65002 的路由进入联邦后跨子 AS 传递会带上子 AS 序列，再发布到另一个外部 AS 时，外部只看到 `65001 65002` 这样的联邦 ID 和外部 AS 号。

### 6.3 RR 与联邦的对比与选型

| 对比项 | 路由反射器（RR） | 联邦（Confederation） |
|---|---|---|
| 解决的问题 | 打破 iBGP 全连接 | 打破 iBGP 全连接 |
| 实现层次 | 在 AS 内指定 RR，改变路由反射规则 | 把 AS 拆成子 AS，改变 AS 结构 |
| 对现有网络影响 | 小：RR 上配 `reflect-client`，Client 侧通常只改邻居指向 | 大：要重规划子 AS 号、IGP、邻居关系和边界路由器 |
| 防环机制 | Originator ID + Cluster List | 子 AS 的 AS_Confed_Sequence 防环 |
| 属性保留 | Local_Pref、MED 等保留 | 子 AS 间是 eBGP 但保留 Local_Pref、MED |
| 对外表现 | 完全透明，外部只看到 AS 65001 | 对外只看到联邦 ID，子 AS 号被隐藏 |
| 扩展性 | 好，支持多 RR、同簇冗余、分层 RR | 一般，跨子 AS 选路和排障复杂 |
| 典型场景 | 绝大多数企业网和运营商 | 早期运营商、需要严格子 AS 划分的场景 |

两种方案可以叠加：每个子 AS 内部再用 RR 解决内部全连接，但配置和排障会更复杂。实际部署中 RR 因改动小、兼容性好成为主流；联邦更多出现在历史网络和考试题里。

## 7. 实验：RR 反射与 Originator ID / Cluster List 观察

实验平台用 eNSP（Enterprise Network Simulation Platform，企业网络仿真平台）中的 AR（Access Router，接入路由器）系列，命令以常见的 VRP（Versatile Routing Platform，通用路由平台）版本为例；不同版本输出格式可能略有差异，用 `display this` 和 `?` 核对。实验只验证五件事：基础反射、Originator ID 与 Cluster List、Non-client→Non-client 不反射、NextHop 不可达导致的 0 best 以及修复方法。

### 7.1 拓扑与地址规划

场景：远航贸易把 10 台路由器的问题简化成 4 台。总部财务部文件服务器接在 R2 侧 203.0.113.0/24（用文档地址模拟对外服务网段），分公司的 R3 和 Non-client R4 都要访问它。R1 是 RR，R2、R3 是 Client，R4 是 Non-client；三者只与 R1 建 iBGP。

```
R2(Client) ── 10.0.12.0/24 ── R1(RR) ── 10.0.13.0/24 ── R3(Client)
  │                              │
203.0.113.0/24              10.0.14.0/24
  │                              │
 PC1                        R4(Non-client)
```

| 设备 | 角色 | 接口 | 地址/掩码 | LoopBack0 | 说明 |
|---|---|---|---|---|---|
| PC1 | 测试终端 | — | 203.0.113.10/24，网关 203.0.113.1 | — | 模拟总部文件服务器 |
| R1 | RR | GE0/0/0 / GE0/0/1 / GE0/0/2 | 10.0.12.1/24、10.0.13.1/24、10.0.14.1/24 | 10.255.0.1/32 | Router ID 1.1.1.1，Cluster ID 默认 1.1.1.1 |
| R2 | Client | GE0/0/0 / GE0/0/1 | 10.0.12.2/24、203.0.113.1/24 | 10.255.0.2/32 | Router ID 2.2.2.2，始发 203.0.113.0/24 |
| R3 | Client | GE0/0/0 | 10.0.13.3/24 | 10.255.0.3/32 | Router ID 3.3.3.3 |
| R4 | Non-client | GE0/0/0 | 10.0.14.4/24 | 10.255.0.4/32 | Router ID 4.4.4.4；第 5 步增加 LoopBack1 198.51.100.4/24 |

`GE0/0/0` 是 GigabitEthernet0/0/0（千兆以太网接口 0/0/0）的简写。四台路由器运行 OSPF（Open Shortest Path First，开放最短路径优先）Area 0 让 10.x 网段和 LoopBack0 互通；203.0.113.0/24 不放进 OSPF，只通过 BGP 发布。R2 的 LoopBack1 10.255.1.2/32 留到第 6 步配，用来复现下一跳不可达。

### 7.2 命令对照表

| 命令 | 作用 | 视图 |
|---|---|---|
| `bgp 65001` | 启动 BGP 并进入 BGP 视图，参数为本地 AS 号 | 系统视图 |
| `router-id 1.1.1.1` | 指定 BGP Router ID，建议与 LoopBack0 一致 | BGP 视图 |
| `peer 10.255.0.2 as-number 65001` | 指定邻居地址和邻居所在 AS 号 | BGP 视图 |
| `peer 10.255.0.2 connect-interface LoopBack0` | 指定更新源接口，双方都用 LoopBack0 建邻居时必配 | BGP 视图 |
| `peer 10.255.0.2 reflect-client` | 把该 iBGP 邻居标记为 Client，只在 RR 上配 | BGP 视图 |
| `reflector cluster-id 1.1.1.1` | 手工指定本簇 Cluster ID，默认取 RR 的 Router ID | BGP 视图 |
| `network 203.0.113.0 255.255.255.0` | 把路由表中精确匹配的网段引入 BGP | BGP 视图 |
| `peer 10.255.0.3 next-hop-local` | 把发往该邻居的路由下一跳改为本机地址（反射路由看版本） | BGP 视图 |
| `display bgp routing-table 203.0.113.0` | 看指定前缀的 BGP 路径、下一跳、Originator、Cluster List | 任意视图 |
| `reset bgp all` | 重置所有 BGP 邻居会话，使修改后的参数生效 | 用户视图 |

### 7.3 第 1 步：接口地址与 LoopBack

先按地址表配好接口地址和 LoopBack0。PC1 配地址 203.0.113.10、掩码 255.255.255.0、网关 203.0.113.1 并启动，让 R2 的 GE0/0/1 处于 Up。

**R1：**

```
system-view
sysname R1
interface GigabitEthernet0/0/0
 ip address 10.0.12.1 24
interface GigabitEthernet0/0/1
 ip address 10.0.13.1 24
interface GigabitEthernet0/0/2
 ip address 10.0.14.1 24
interface LoopBack0
 ip address 10.255.0.1 32
quit
```

**R2：**

```
system-view
sysname R2
interface GigabitEthernet0/0/0
 ip address 10.0.12.2 24
interface GigabitEthernet0/0/1
 ip address 203.0.113.1 24
interface LoopBack0
 ip address 10.255.0.2 32
quit
```

**R3：**

```
system-view
sysname R3
interface GigabitEthernet0/0/0
 ip address 10.0.13.3 24
interface LoopBack0
 ip address 10.255.0.3 32
quit
```

**R4：**

```
system-view
sysname R4
interface GigabitEthernet0/0/0
 ip address 10.0.14.4 24
interface LoopBack0
 ip address 10.255.0.4 32
quit
```

`24` 是掩码长度，等于 255.255.255.0；LoopBack0 只要路由器运行就保持 Up，适合做 Router ID 和 BGP 邻居地址。网段和主机号可换，但四台设备的 LoopBack0 不能冲突且都要被 OSPF 通告。

### 7.4 第 2 步：用 OSPF 打通 LoopBack

**R1：**

```
ospf 1 router-id 1.1.1.1
 area 0
  network 10.0.12.0 0.0.0.255
  network 10.0.13.0 0.0.0.255
  network 10.0.14.0 0.0.0.255
  network 10.255.0.1 0.0.0.0
  quit
 quit
```

**R2：**

```
ospf 1 router-id 2.2.2.2
 area 0
  network 10.0.12.0 0.0.0.255
  network 10.255.0.2 0.0.0.0
  quit
 quit
```

**R3：**

```
ospf 1 router-id 3.3.3.3
 area 0
  network 10.0.13.0 0.0.0.255
  network 10.255.0.3 0.0.0.0
  quit
 quit
```

**R4：**

```
ospf 1 router-id 4.4.4.4
 area 0
  network 10.0.14.0 0.0.0.255
  network 10.255.0.4 0.0.0.0
  quit
 quit
```

`network 10.0.12.0 0.0.0.255` 把该网段接口宣告进 OSPF（反掩码前 24 位匹配）；`network 10.255.0.2 0.0.0.0` 精确匹配 /32 通告 LoopBack0。203.0.113.0/24 故意不进 OSPF，只能通过 BGP 学，现象才有区分度。

验证：

```
display ospf peer brief
display ip routing-table protocol ospf
ping 10.255.0.2
```

四台路由器的 OSPF 邻居都应为 `Full`；R3 上应看到 10.255.0.2/32、10.255.0.4/32 等 OSPF 路由，R2 上应看到 10.255.0.3/32；`ping 10.255.0.2` 通后再继续。

### 7.5 第 3 步：在 R1 上配置 RR

**R1：**

```
bgp 65001
 router-id 1.1.1.1
 peer 10.255.0.2 as-number 65001
 peer 10.255.0.2 connect-interface LoopBack0
 peer 10.255.0.2 reflect-client
 peer 10.255.0.3 as-number 65001
 peer 10.255.0.3 connect-interface LoopBack0
 peer 10.255.0.3 reflect-client
 peer 10.255.0.4 as-number 65001
 peer 10.255.0.4 connect-interface LoopBack0
 quit
```

**R2：**

```
bgp 65001
 router-id 2.2.2.2
 peer 10.255.0.1 as-number 65001
 peer 10.255.0.1 connect-interface LoopBack0
 network 203.0.113.0 255.255.255.0
 quit
```

**R3：**

```
bgp 65001
 router-id 3.3.3.3
 peer 10.255.0.1 as-number 65001
 peer 10.255.0.1 connect-interface LoopBack0
 quit
```

**R4：**

```
bgp 65001
 router-id 4.4.4.4
 peer 10.255.0.1 as-number 65001
 peer 10.255.0.1 connect-interface LoopBack0
 quit
```

这段在做什么：

- `peer ... as-number 65001` 表示邻居都是 iBGP；`connect-interface LoopBack0` 让 BGP 用 LoopBack0 地址作为 TCP 源地址，双方必须都配，否则一端用物理接口地址、一端用 LoopBack0，连接会失败。
- R1 上只给 R2、R3 配了 `reflect-client`，所以 R2、R3 是 Client；R4 没配，自动成为 Non-client。Client 自己不需要任何角色配置，角色完全由 RR 决定。
- R2 的 `network 203.0.113.0 255.255.255.0` 要求路由表里存在精确匹配的 203.0.113.0/24 路由（来自 GE0/0/1 直连），所以 PC1 要先启动、接口要先 Up；接口起不来时可临时加一条指向 NULL0 的静态路由。

验证邻居状态：

```
display bgp peer
```

R1 应看到 3 个邻居全部 `Established`，R2、R3、R4 各自看到与 R1 的邻居 `Established`。

### 7.6 第 4 步：验证反射结果与防环属性

在 R1 上查看：

```
display bgp routing-table 203.0.113.0
```

应看到该前缀来自 `10.255.0.2 (2.2.2.2)`，AS-path 为空（同一 AS 内），原始下一跳 `10.255.0.2`，路径最优。

在 R3（Client）上查看：

```
display bgp routing-table 203.0.113.0
```

预期 `From` 是 `10.255.0.1 (1.1.1.1)`，`Original nexthop` 仍是 `10.255.0.2`，并带 **`Originator: 2.2.2.2`**、**`Cluster list: 1.1.1.1`**；`Paths: 1 available, 1 best`。R3 通过 OSPF 能到 10.255.0.2，下一跳可达。

在 R4（Non-client）上查看：

```
display bgp routing-table 203.0.113.0
```

R4 同样收到这条从 Client R2 来的反射路由（规则 2），带 `Originator: 2.2.2.2`、`Cluster list: 1.1.1.1`，下一跳仍是 10.255.0.2。

再验证转发和路由表：

```
display ip routing-table 203.0.113.0
ping -a 10.255.0.3 203.0.113.10
```

R3 路由表有 203.0.113.0/24（IBGP，下一跳 10.255.0.2，出接口由 OSPF 递归到 R1 的 GE0/0/0）；`ping -a 10.255.0.3 203.0.113.10` 应通。R3 只有 R1 一个 BGP 邻居，却学到了 R2 的路由，这就是 RR 的价值。

### 7.7 第 5 步：对比实验——Non-client 到 Non-client 不转发

验证规则 4：由 Non-client 始发的路由不会反射给另一个 Non-client。先在 R1 上取消 R3 的 `reflect-client`，让 R3 变成 Non-client；再在 R4 上加 LoopBack1 并始发 198.51.100.0/24：

**R1：**

```
bgp 65001
 undo peer 10.255.0.3 reflect-client
 quit
```

**R4：**

```
interface LoopBack1
 ip address 198.51.100.4 24
 quit
bgp 65001
 network 198.51.100.0 255.255.255.0
 quit
```

修改邻居参数后在用户视图重置会话：

```
<R1> reset bgp all
```

等邻居重新 `Established` 后检查：

- R2（Client）上 `display bgp routing-table 198.51.100.0` 能学到路由，`From` 是 R1，`Originator: 4.4.4.4`，`Cluster list: 1.1.1.1`（规则 3）；
- R3（此时是 Non-client）上查不到这条路由（规则 4）。

观察完恢复 R3 为 Client：

```
[R1] bgp 65001
[R1-bgp] peer 10.255.0.3 reflect-client
[R1-bgp] quit
<R1> reset bgp all
```

邻居重建后 R3 应看到 198.51.100.0/24（`Originator: 4.4.4.4`，`Cluster list: 1.1.1.1`），规则 4 得到验证。

### 7.8 第 6 步：复现并修复 NextHop 不可达导致的 0 best

这一步故意让 R2 用未被 OSPF 通告的 LoopBack1 作为 BGP 更新源，观察 Client 为什么出现 `0 best`。先在 R2 上创建 LoopBack1（不写进 OSPF），在 R1 上加静态路由到 10.255.1.2/32，并把 R1 对 R2 的邻居地址改成 10.255.1.2：

**R2：**

```
interface LoopBack1
 ip address 10.255.1.2 32
 quit
```

**R1：**

```
ip route-static 10.255.1.2 255.255.255.255 10.0.12.2
bgp 65001
 undo peer 10.255.0.2
 peer 10.255.1.2 as-number 65001
 peer 10.255.1.2 connect-interface LoopBack0
 peer 10.255.1.2 reflect-client
 quit
```

**R2：**

```
bgp 65001
 peer 10.255.0.1 connect-interface LoopBack1
 quit
```

顺序说明：R2 先有 LoopBack1，R1 先有到 10.255.1.2 的静态路由，R1 才能到达它并建立 TCP 179 连接；R1 改完邻居地址后，R2 再把更新源改为 LoopBack1，最后两边都重置：

```
<R1> reset bgp all
<R2> reset bgp all
```

等 R1 与 R2 重新 `Established` 后，在 R3 上检查：

```
display bgp routing-table 203.0.113.0
display ip routing-table 10.255.1.2
```

预期：R1 有静态路由能到 10.255.1.2，路由在 R1 上最优并反射给 R3；R3 没有 10.255.1.2/32 的路由，BGP 表显示 `Paths: 1 available, 0 best`、`Original nexthop: 10.255.1.2`，路由表里没有 203.0.113.0/24。不是 RR 没反射，是下一跳不可达。

**修复方法一（推荐，生产做法）：把下一跳地址通告进 IGP。** 在 R2 上把 LoopBack1 宣告进 OSPF Area 0：

```
[R2] ospf 1
[R2-ospf-1] area 0
[R2-ospf-1-area-0.0.0.0] network 10.255.1.2 0.0.0.0
[R2-ospf-1-area-0.0.0.0] quit
[R2-ospf-1] quit
```

R1 上已经有 OSPF 路由到 10.255.1.2/32（OSPF 优先级高于静态路由），可以把静态路由撤掉：

```
[R1] undo ip route-static 10.255.1.2 255.255.255.255 10.0.12.2
```

OSPF 收敛后，R3 的路由表会有经 R1 转发的 10.255.1.2/32，BGP 表变为 `1 available, 1 best`，`ping -a 10.255.0.3 203.0.113.10` 恢复；若没有立即重新选路，在 R3 执行 `reset bgp all`。

**修复方法二（临时静态路由）：** 在 R3 上加 `ip route-static 10.255.1.2 255.255.255.255 10.0.13.1`，R4 上加指向 10.0.14.1 的静态路由。能通，但每台 Client 都要手工补，规模一大就漏，不推荐。

**修复方法三（验证命令行为）：** 在 R1 上对 R3 配 `peer 10.255.0.3 next-hop-local`，看下一跳是否变成 10.255.0.1。部分 VRP 版本对反射路由不生效，`reset bgp` 后仍是 0 best；即使生效也让 RR 进入转发路径，每加一个 Client 还得多配一条。

### 7.9 常见故障与排错顺序

| 现象 | 可能原因 | 检查与处理 |
|---|---|---|
| BGP 邻居停在 `Active` 或 `Idle` | LoopBack 不互通、漏配 `connect-interface`、Router ID 冲突、AS 号不一致 | 查 OSPF 邻居、BGP 邻居、ping 对端 LoopBack0；核对 `connect-interface` 和 `as-number` |
| Client 收不到 203.0.113.0/24 | RR 漏配 `reflect-client`；R2 的 `network` 没有匹配路由；PC1 未启动导致接口 Down | 在 R1 的 BGP 视图用 `display this` 核对；R2 查 `display ip routing-table 203.0.113.0` |
| 收到路由但显示 0 best | NextHop 不可达；`next-hop-local` 在反射路由上未生效 | 看 `Original nexthop`；查 `display ip routing-table <下一跳>`；把下一跳通告进 IGP |
| BGP 路由最优但 ping 不通 | 回程路由缺失、PC1 网关配错、接口未 Up | 两端查路由表；检查 PC1 地址、掩码、网关和接口状态 |
| 路由突然消失或振荡 | 不同簇误用相同 Cluster ID；同簇 RR 的 Cluster ID 不一致 | 核对所有 RR 的 Cluster ID；在 Client 上看 Cluster list |
| 看不到 Originator ID 或 Cluster List | 查看的是本地始发或 eBGP 路由；或在 RR 本机看 | 到 Client 上看反射路由；本地始发/eBGP 路由没有这两个属性 |
| 改邻居配置后现象没变 | 修改邻居参数后没有重置会话 | 用户视图执行 `reset bgp all`（会短暂中断 BGP 会话） |

## 8. 考点与必背

| 等级 | 要掌握的内容 |
|---|---|
| **★★★ 必须背** | 全连接会话数 N×(N−1)/2，单 RR 为 N−1（N 含 RR）；四条反射规则（Client→Client/Non-client 都发、Non-client→Client 发、Non-client→Non-client 不发、eBGP→全部 iBGP 邻居）；反射时 AS_Path 不变、Next_Hop 默认不变、Local_Pref/MED 保留，只加 Originator ID 和 Cluster List；两条防环（Originator ID 等于自己 Router ID 丢、Cluster List 含本簇 ID 丢）；Cluster ID 默认取 RR 的 Router ID；`peer x reflect-client`；联邦配置（`confederation id` / `peer-as` / AS_Confed_Sequence）与属性保留规则；RR 与联邦对比 |
| **★★ 会用** | 全 Client 与同簇双 RR 的会话数计算；`reflector cluster-id` 规划（同簇相同、异簇不同）；看 `display bgp routing-table <前缀>` 的 Original nexthop、Originator、Cluster list；0 best 的排查与 IGP 修复；`next-hop-local` 的版本差异；联邦子 AS 用私有 AS 号；RR 与 DR/BDR 异同 |
| **★ 了解** | RFC 1966 / RFC 4456（RR）、RFC 1965 / RFC 3065 / RFC 5065（联邦）；分层 RR 与 Cluster List 长度的选路作用；联邦在运营商的历史地位；联邦与 RR 叠加部署 |

### 8.1 记忆口诀

- **「客户来的发所有，非客户来的只发客户和外面，外面来的发全部」**：RR 的反射规则；唯一不转发的是 Non-client 到 Non-client。
- **「反射不改 AS_Path 和下一跳，只加 Originator 和 Cluster List」**：属性变化。
- **「Originator 是自己就丢，Cluster List 有本簇就丢」**：两条防环规则。
- **「联邦：总号对外，子号对内带括号；子 AS 间 eBGP，Local_Pref、MED 照传」**：联邦要点。
- **「N 台全连接 N(N−1)/2，找 RR 变 N−1」**：N 台里含 1 台 RR。

### 8.2 高频易错点清单

| <span class="mark-bad">常见误解</span> | <span class="mark-good">正确理解</span> |
|---|---|
| RR 反射路由时会在 AS_Path 前加自己的 AS 号 | RR 反射的是 iBGP 路由，AS_Path 不变；防环靠 Originator ID 和 Cluster List |
| RR 会把下一跳改成自己；下一跳不可达时配 `next-hop-local` 一定解决 | RR 默认不改 Next_Hop；部分 VRP 版本上 `next-hop-local` 对反射路由不生效，生产上应把下一跳地址通告进 IGP |
| RR 从 Non-client 学到的路由会反射给所有 Non-client | 只反射给 Client 和 eBGP 邻居，不再给其他 Non-client |
| Originator ID 是 RR 的 Router ID | 是路由在 AS 内原始发起者的 Router ID，后续 RR 不覆盖 |
| Cluster List 记录的是 Router ID | 记录的是经过的 Cluster ID；默认取 RR 的 Router ID，但手工配置后就是配置值 |
| 联邦子 AS 之间是纯 eBGP，不传 Local_Pref | 联邦 eBGP 保留 Local_Pref、MED 等属性，这是它和普通 eBGP 的重要区别 |
| 联邦对外会在 AS_Path 里暴露子 AS 号 | 对外隐藏 AS_Confed_Sequence，只显示联邦 ID |
| RR 必须是转发路径上的必经设备；配了 RR 就不需要 IGP | RR 只做控制面反射，可以不在数据路径上；数据面转发和下一跳可达仍然靠 IGP |

:::exam 考试速记
RR 题先看「从谁学、发给谁」：Client 来的发给其他 Client、Non-client 和 eBGP；Non-client 来的只发给 Client 和 eBGP，唯独不发其他 Non-client；eBGP 来的按普通 BGP 发给所有 iBGP 邻居。再看属性：AS_Path 不变、Next_Hop 不变、保留 Local_Pref 和 MED，只加 Originator ID 和 Cluster List。防环记住「Originator ID 等于自己 Router ID 丢弃」「Cluster List 含本簇 ID 丢弃」。会话数先确认 N 是否包含 RR：全连接 N(N−1)/2，单 RR 为 N−1。联邦对外只看到联邦 ID，子 AS 号在 AS_Confed_Sequence 里带括号且隐藏，子 AS 间保留 Local_Pref 和 MED。
:::

## 9. 自测题（3 题） {#quiz}

**1.【单选】** R1 是 RR（Cluster ID 默认 1.1.1.1），R2、R3 是 R1 的 Client，R4 是 R1 的 Non-client。R2 用 `network` 引入了一条路由 203.0.113.0/24，且 R3 能通过 IGP 到达 R2 的 LoopBack0 10.255.0.2。下列说法正确的是：

A. R1 把这条路由反射给 R3 和 R4，反射时不修改 AS_Path 和 Next_Hop，并添加 Originator ID 2.2.2.2 与 Cluster List 1.1.1.1  
B. R1 把这条路由反射给 R3 和 R4 时，会在 AS_Path 前加上 65001  
C. R1 只把这条路由反射给 R3，不会给 R4  
D. R1 反射时会把 Next_Hop 改为 10.255.0.1

**2.【单选】** 关于 BGP 联邦（Confederation），下列说法正确的是：

A. 联邦对外暴露所有子 AS 号，方便外部选路  
B. 子 AS 之间是普通 iBGP 邻居，需要全连接  
C. 子 AS 之间是联邦 eBGP，AS_Path 中的子 AS 号记录在 AS_Confed_Sequence 中，对外隐藏，且 Local_Pref、MED 等属性可以保留传递  
D. 联邦和 RR 一样只改反射规则，不改变 AS 结构

**3.【多选】** 关于路由反射器（RR）的防环、属性与部署，下列说法正确的有：

A. 路由器收到一条 Originator ID 等于自己 Router ID 的路由时，应丢弃该路由  
B. RR 收到一条 Cluster List 中已经包含本簇 Cluster ID 的路由时，应丢弃该路由  
C. RR 从 Non-client 学到的路由只反射给 Client 和 eBGP 邻居，不反射给其他 Non-client；反射时保留 Local_Pref、MED，不修改 AS_Path  
D. RR 必须是数据转发路径上的必经设备，否则 Client 即使学到路由也无法转发

## 自测题答案与解析 {#quiz-answers}

**1. 答案：A。** R2 是 Client，R1 从 Client 学到的路由按规则 1、2 反射给其他 Client（R3）和 Non-client（R4）；反射属 iBGP 行为，AS_Path 与 Next_Hop 不变，并添加 Originator ID 2.2.2.2 和 Cluster List 1.1.1.1。B 错在反射不加 AS 号；C 错在会给 Non-client；D 错在 RR 默认不改下一跳。

**2. 答案：C。** 子 AS 之间是联邦 eBGP，子 AS 号记录在 AS_Confed_Sequence 中且对外隐藏，只暴露联邦 ID；Local_Pref、MED 在子 AS 之间保留。A 与「隐藏子 AS 号」相反；B 错在子 AS 间是 eBGP 而非 iBGP；D 错在联邦改变的是 AS 结构。

**3. 答案：A、B、C。** A 是 Originator ID 防环（等于自己 Router ID 就丢）；B 是 Cluster List 防环（已含本簇 ID 就丢）；C 正确描述了 Non-client 来源的反射范围与反射时的属性规则。D 错：RR 只在控制面反射路由，可以不在转发路径上，数据面按 IGP 最短路径转发。

---

**下一章预告**：Day 19 讲路由策略：filter-policy、ip-prefix、route-policy、重分发与 tag、PBR（Policy-Based Routing，策略路由）/ MQC（Modular QoS Command-Line，模块化服务质量命令行；QoS = Quality of Service，服务质量）。前面 BGP 的属性已经能改 Local_Pref、AS_Path、MED 了，明天把这些「改属性、做过滤」的工具系统化：什么时候用 filter-policy、什么时候用 route-policy，双点双向重分发怎么用 tag 防环，策略路由和路由策略有什么区别。
