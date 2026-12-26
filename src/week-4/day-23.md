# Day 23 · MPLS 与 LDP {#day-23}

<p class="chapter-sub">MPLS = Multiprotocol Label Switching（多协议标签交换）<br/>LDP = Label Distribution Protocol（标签分发协议）</p>

:::key 一句话记住
普通转发是「每一跳都拿目的地址去查路由表」；MPLS 是「入口贴标签，核心网只看标签做交换，出口前再把标签撕掉」。LDP 只负责把「路由前缀 ↔ 标签」的对应关系告诉邻居；路径怎么算，仍然由路由协议决定。
:::

:::note 范围提示
在 HCIP-Datacom 认证体系里，MPLS 属于 Advanced（高级）方向 H12-831 的内容，不在 Core（核心）方向 H12-821 的考试范围里。但后续的虚拟专用网、段路由等专题都建立在今天的标签转发之上，理解 MPLS 是把网络从「会配路由」推进到「懂运营商骨干网」的第一步。
:::

## 0. 今天要解决什么问题

先把两个经常出现的词分清楚：

- **控制平面**（Control Plane）：路由器里负责「想办法」的部分。它运行 OSPF（Open Shortest Path First，开放最短路径优先）、IS-IS（Intermediate System to Intermediate System，中间系统到中间系统）或 BGP（Border Gateway Protocol，边界网关协议）等路由协议，算出到各个网段走哪条路，结果放进 **RIB**（Routing Information Base，路由信息库）。
- **转发平面**（Forwarding Plane，也叫数据平面 Data Plane）：负责「照着做」的部分。它把 RIB 里的最优路由生成 **FIB**（Forwarding Information Base，转发信息库），收到一个 IP（Internet Protocol，互联网协议）数据包就按 FIB 把它从某个接口送出去。

传统 IP 转发的过程是这样的：路由器收到包，取出目的 IP 地址，在路由表里做**最长前缀匹配**（Longest Prefix Match，LPM）——在所有能匹配目的地址的路由中，选掩码最长、最精确的那一条——然后把包从对应接口发出去。下一台路由器再做一遍同样的事，这就叫**逐跳转发**（hop-by-hop）。

这套机制简单、可靠、扩展性极强，但它有三个不够用的地方：

1. **转发依据只有目的 IP 地址。** 去同一个目的网段的流量，天然走同一条路由。运营商想让一部分流量绕开拥塞链路、走另一条路径，单靠目的地址做不到。
2. **核心网必须认识所有客户的地址。** 如果要在同一张骨干网上同时承载两家客户，而两家客户都用了 `192.168.1.0/24` 这种重叠地址，纯 IP 转发无法区分「这个包属于谁」。
3. **每一跳都要做最长前缀匹配。** 在早期路由器上这是性能瓶颈；今天转发芯片（ASIC = Application-Specific Integrated Circuit，专用集成电路）让 IP 查表已经很快，所以 MPLS 今天的主要价值早就不只是「快」，而是**业务隔离**（VPN = Virtual Private Network，虚拟专用网络）、**路径控制**（TE = Traffic Engineering，流量工程）和**服务质量**（QoS = Quality of Service）等。

MPLS 的思路很直接：只在网络边缘做一次分类，给不同业务打上定长短标签，核心路由器不再看 IP 头，只看标签做精确匹配和替换。就像快递在始发站按目的地贴上分拣码，中转站只看分拣码，到了终点站再按详细地址派送。

## 1. 来历：从 ATM 与 IP 的路线之争说起

要理解 MPLS 为什么长这样，得回到 20 世纪 90 年代。

当时广域网里大量使用 **ATM**（Asynchronous Transfer Mode，异步传输模式）和帧中继（Frame Relay）。ATM 把数据切成固定 53 字节的小信元，用 **VPI**（Virtual Path Identifier，虚路径标识）和 **VCI**（Virtual Channel Identifier，虚通道标识）这样的短标签做交换，转发非常快。但它是面向连接的，建电路、做映射都很复杂，而且不适合承载突发性很强的 IP 流量。

另一边的 IP 是连接无关的：每个包独立路由，扩展性好、部署简单，但只能尽力而为（best effort），转发靠逐跳最长匹配。业界当时想的是：**能不能把 ATM 那种「短标签交换」的速度，和 IP 路由的灵活性结合起来？**

于是出现了一批各自为战的方案：

- **1994 年前后，Ipsilon 的 IP Switching（IP 交换）**：试图让 IP 流在 ATM 硬件上直接交换。
- **1996 年，Cisco 提出 Tag Switching（标签交换）**，架构文档后来成为 **RFC 2105**（RFC = Request for Comments，互联网标准文档；1997 年）。
- 同一时期，**IBM 提出 ARIS**（Aggregate Route-based IP Switching，基于聚合路由的 IP 交换），**Toshiba 提出 CSR**（Cell Switch Router，信元交换路由器）。

这些方案名字不同，核心思想却高度一致：在边缘给 IP 流分类并加上标签，网络内部按标签交换。**1997 年，IETF**（Internet Engineering Task Force，互联网工程任务组）成立 MPLS 工作组，把这些思路统一起来。**2001 年**发布了一批基础标准：

- **RFC 3031**：MPLS 总体架构（MPLS Architecture）。
- **RFC 3032**：MPLS 标签栈编码（MPLS Label Stack Encoding）。
- **RFC 3036**：LDP 规范（LDP Specification），2007 年由 **RFC 5036** 更新替代。

名字里的 **Multiprotocol**（多协议）是什么意思？标签头本身不关心你承载的是 IPv4（Internet Protocol version 4，互联网协议第 4 版）、IPv6（Internet Protocol version 6，互联网协议第 6 版）还是其他协议——它只是一套通用的标签转发机制，所以叫「多协议」。后来 MPLS 真正发扬光大的地方是 **MPLS VPN**（多协议标签交换虚拟专用网）和流量工程，而最早设想的「比 IP 查表更快」反而因为芯片进步变得不那么重要了。

:::note 历史小结论
MPLS 不是「淘汰 IP」，也不是「新的路由协议」。它是在二层（数据链路层）和三层（网络层）之间加了一层标签转发，常被叫作「2.5 层」。IP 地址依然端到端存在，OSPF/IS-IS/BGP 依然负责算路，MPLS 只改变核心网**怎么按标签把包送到下一站**。
:::

## 2. 术语逐个讲

这一章术语很多，我们分成三组记，不要一口气硬背。

### 2.1 角色与路径

:::term MPLS | Multiprotocol Label Switching（多协议标签交换）
一种在链路层与网络层之间增加标签转发的技术。入口路由器给分组加上定长短标签，核心路由器按标签交换转发，出口路由器去掉标签后恢复普通 IP 转发。
:::

:::term FEC | Forwarding Equivalence Class（转发等价类）
一组在转发时会被做**同样处理**的分组。比如去同一个目的网段、走同一条路径、按同一种策略转发的包，就属于同一个 FEC。MPLS 的本质就是：入口把包分进某个 FEC，之后整个网络只认这个 FEC 对应的标签。
:::

:::term LSR | Label Switching Router（标签交换路由器）
运行 MPLS 并参与标签交换的路由器。实验中 R1、R2、R3 都开启了 MPLS，因此都是 LSR。LSR 内部维护标签与路由的对应关系（LIB/LFIB），对带标签的包执行压入、交换或弹出标签。
:::

:::term LER | Label Edge Router（标签边缘路由器）
位于 MPLS 域边缘的 LSR。入口方向的 LER 负责给普通 IP 包压入标签；出口方向的 LER 负责去掉标签、恢复 IP 转发。在 VPN 场景里常说的 PE（Provider Edge，运营商边缘设备）通常就是 LER 的一种角色。
:::

:::term LSP | Label Switched Path（标签交换路径）
某个 FEC 的报文在 MPLS 域里经过的路径，由沿途每一跳的标签转发表项串起来。**LSP 是单向的**：从 A 到 B 有一条 LSP，从 B 到 A 的返回流量走的是另一条独立 LSP。注意别和 IS-IS 里的 LSP（Link State PDU，链路状态协议数据单元）混了，两个缩写碰巧同名。
:::

把五个词串起来：一个分组进入 MPLS 域时，入口 LER 根据目的地址等信息把它归入某个 **FEC**；这个 FEC 被分配一个标签，沿途各台 **LSR** 按标签转发，整条路径就是一条 **LSP**。入口和出口这两台边缘的 LSR，就是 **LER**。

### 2.2 表项与动作

:::term LIB | Label Information Base（标签信息库）
LSR 的控制平面保存的「标签绑定表」：哪个 FEC 对应哪个标签、这个标签是谁通告来的。LDP 学习到的标签映射先进入 LIB，再结合路由表生成真正用于转发的 LFIB。
:::

:::term LFIB | Label Forwarding Information Base（标签转发表 / 标签转发信息库）
转发平面使用的表项，回答一个非常具体的问题：「从入接口收到一个带标签 X 的包，应该把它换成标签 Y，从出接口发出去」。入口、中间、出口三个动作——压入（Push）、交换（Swap）、弹出（Pop）——最终都体现在这张表里。
:::

:::term PHP | Penultimate Hop Popping（倒数第二跳弹出）
MPLS 的一种优化：出口 LER 通过 LDP 通告一个特殊标签「隐式空标签 3」，它的上一跳（倒数第二跳）看到这个标签后，直接把标签弹掉，把纯 IP 包交给出口 LER。这样出口 LER 只需要做一次 IP 查表，不用先查标签表再查 IP 表。
:::

:::term 上游与下游 | Upstream / Downstream
以数据包的转发方向为准：靠源的一端叫上游，靠目的的一端叫下游。例如 R1 → R2 → R3，对于去往 R3 环回口的流量，R1 是 R2 的上游，R3 是 R2 的下游。**标签由下游 LSR 分配，再通告给上游 LSR 使用**——因为「怎么去目的」是下游更清楚。
:::

### 2.3 协议与标识

:::term LDP | Label Distribution Protocol（标签分发协议）
MPLS 中用来在 LSR 之间交换「FEC 与标签绑定关系」的协议。它使用 UDP（User Datagram Protocol，用户数据报协议）646 端口发现邻居，使用 TCP（Transmission Control Protocol，传输控制协议）646 端口建立会话并可靠地传送标签映射。**LDP 不计算路由**，路径完全跟随 IGP 已经算好的路由。
:::

:::term IGP | Interior Gateway Protocol（内部网关协议）
一个自治系统内部使用的路由协议，常见的有 OSPF 和 IS-IS。MPLS/LDP 本身不产生路由，它依赖 IGP 先把各个目的网段和 LSR ID 变成可达路由；没有 IGP 路由，LDP 就不知道往哪转发，也建不起依赖该路由的 LSP。
:::

:::term LSR ID | Label Switching Router Identifier（标签交换路由器标识）
一台 LSR 在 MPLS 控制平面里的唯一标识，格式是一个 32 位 IPv4 形式的地址。通常取自己的 LoopBack（环回接口）地址，因为环回口稳定、不容易震荡。LDP 建立 TCP 会话时，默认用 LSR ID 作为传输地址，所以这个地址必须被 IGP 通告、彼此可达。
:::

:::term TE | Traffic Engineering（流量工程）
让流量不走「默认最短路」，而是按带宽、时延或管理策略走指定路径的技术。LDP 只是跟随 IGP 的最短路径，所以 LDP 本身做不到流量工程；要实现 MPLS TE，需要 RSVP-TE（Resource Reservation Protocol - Traffic Engineering，资源预留协议-流量工程）或 SR（Segment Routing，段路由）等机制。今天先把概念记住：**LDP 只会跟着 IGP 走，不会自己选另一条路**。
:::

## 3. 标签头：32 位里每一格在干什么

MPLS 标签头一共 **4 字节 = 32 位**，插在以太网头与 IP 头之间，所以常被叫作 **shim header**（垫片头）。格式如下：

<figure>
  <img src="assets/fig-mpls-header.svg" alt="MPLS 标签头结构：Label 20 位、EXP/TC 3 位、S 位 1 位、TTL 8 位"/>
  <figcaption>图 23-1　MPLS 标签头结构：4 字节 = 32 位
    <span class="fig-legend">Label（20 位）：本地有效，逐跳可变　·　EXP/TC（3 位）：QoS 优先级　·　S（1 位）：栈底位　·　TTL（8 位）：每跳减 1，防环。<br/>多个标签连续叠放时：最外层标签的 S=0，最内层标签的 S=1（Bottom of Stack）；常被叫作“2.5 层”，插在以太网头与 IP 头之间。</span>
  </figcaption>
</figure>

| 字段 | 位数 | 作用 | 要点 |
|---|---|---|---|
| **Label**（标签值） | 20 位 | 决定这一跳怎么转发 | 本地有效，逐跳可变；20 位最大约 104 万 |
| **EXP**（Experimental，实验位） | 3 位 | 原先用于实验，现在当 QoS 优先级用 | 现在标准多称 **TC**（Traffic Class，流量类别） |
| **S**（Bottom of Stack，栈底位） | 1 位 | 标记是否为标签栈的最底层 | 只有一层标签时为 1；多层标签时外层为 0、最内层为 1 |
| **TTL**（Time to Live，生存时间） | 8 位 | 防环与跳数限制 | 入口从 IP 头复制 TTL，每跳减 1；`ttl propagate` 开启时出口再写回 IP TTL |

几个必须知道的细节：

- **标签是加在二层头和三层头之间的。** 抓包时看到的以太网类型是 `0x8847`（MPLS 单播）或 `0x8848`（MPLS 组播），外面仍然是以太网头，里面才封装 IP 头。十六进制 `0x8847` 只是 EtherType（以太网类型字段）的编号。
- **标签的取值范围有约定。** 0–15 是保留标签；在华为设备的常见实现中，16–1023 可留给静态 LSP 等静态配置，1024 以上由 LDP 等动态分配（不同版本支持范围以设备为准）。实验里看到 `1025`、`1026` 这种就是动态标签。
- **三个要认识的保留标签：**
  - **0 = IPv4 Explicit Null（IPv4 显式空标签）**：标签还在包上，值是 0，出口用它时再做 IPv4 转发；需要保留 EXP/QoS 信息时有用。
  - **3 = Implicit Null（隐式空标签）**：只通过 LDP 告诉上一跳「我这里直接收纯 IP 包就行」，**包上并不会真的出现值 3 的标签**；上一跳直接把标签弹出。
  - **14 = OAM Alert（OAM 告警）**：保留给 OAM（Operations, Administration, and Maintenance，操作、管理与维护）功能，知道有这回事即可。
- **标签栈（Label Stack）**：可以有多个 4 字节标签头连续叠放。**栈顶（最外层）决定在核心网怎么走**，栈底的标签留给出口处理。Day 24 的 MPLS VPN 会用到两层标签：外层由 LDP 分配，负责送到对端 PE；内层由 BGP 分配，告诉对端 PE 这个包属于哪个 VPN 实例。压标签时先压内层、再压外层；弹标签时先弹外层、再弹内层。
- **S 位的判断**：最外层标签的 S=0（下面还有标签），最内层标签的 S=1（到底了）。

一台 LSR 对标签共有三种动作：

| 动作 | 英文 | 在哪做 | 做什么 |
|---|---|---|---|
| 压入 | Push | 入口 LER | 在 IP 包上压入一个新标签（可能还压多层） |
| 交换 | Swap | 中间 LSR | 把栈顶旧标签换成新标签，标签值可能每跳都不同 |
| 弹出 | Pop | 出口前一跳 / 出口 LER | 去掉栈顶标签，恢复 IP 头（多层时先剥外层） |

:::warn 易错点｜标签不是「端到端不变」的
<span class="mark-bad">误解</span>　入口贴一个标签，整个网络都看这个标签，直到出口才变。

<span class="mark-good">正解</span>　**标签是本地有效的**。每一台 LSR 都可以给自己的 FEC 分配不同的标签，入口的「出标签」等于下一跳的「入标签」，下一跳再把它换成自己的出标签。抓包里在两段链路上看到不同的标签值是完全正常的。
:::

## 4. 一条 LSP 是怎么形成的

把上一节的词连起来看一个最短的例子：

```
R1（入口 LER） ──标签 1025──► R2（中间 LSR） ──弹出标签（PHP）──► R3（出口 LER）
```

假设目的网段是 R3 的 LoopBack0：`10.255.0.3/32`。

1. **R3（下游）**先知道「`10.255.0.3/32` 就是我自己」，于是给这个 FEC 分配隐式空标签 3，并在 LDP 里通告给上游 R2。
2. **R2** 收到后，为该 FEC 分配自己的本地标签（例如 1025），再通告给更上游的 R1；同时它记住「收到 1025 的包，下一跳是 R3，要弹掉标签再发给 R3」。
3. **R1** 在路由表里查到去 `10.255.0.3/32` 的下一跳是 R2，结合 R2 通告的标签，形成转发表项：收到普通 IP 包就压入 1025，从连接 R2 的接口发出。
4. 数据包从 R1 进入时是纯 IP 包，R1 **压入**标签 1025；R2 收到后查标签表，发现这是最后一段的上一跳，**弹出**标签，把纯 IP 包交给 R3；R3 做正常 IP 转发，送到自己的 LoopBack0。

这里有两个容易被忽略的点：

- **标签由下游分配，不是由 LDP 凭空生成。** LDP 只是「送信的人」，真正决定「这个 FEC 用哪个标签」的是下游 LSR。上游 LSR 学到的是下游分配的标签映射，然后记在自己的 LIB/LFIB 里使用。
- **LSP 是单路的。** 从 PC1 去 R3 的 LoopBack0 是一条 LSP；从 R3 回 PC1 又是另一条方向相反的 LSP。两个方向各自独立分配标签、各自做 PHP，不能假设来回标签一样。

:::warn 易错点｜LSP 不是 IS-IS 的 LSP
在 IS-IS 里，LSP = Link State PDU（链路状态协议数据单元），是路由器泛洪拓扑信息的报文；在 MPLS 里，LSP = Label Switched Path（标签交换路径），是一条标签转发的路径。同一个缩写，两个完全不同的东西，看到上下文要能区分。
:::

## 5. LDP：只发标签，不算路

### 5.1 为什么需要 LDP

如果每台 LSR 都手工给每个 FEC 配「入标签、出标签、出接口」，设备一多根本配不过来，也不方便故障恢复。**LDP（Label Distribution Protocol，标签分发协议）** 就是用来动态交换标签映射的：IGP 负责把路由算出来，LDP 负责为路由分标签并告诉邻居。

注意它的定位：

- **LDP 不做路由计算。** 它跟着 IGP（OSPF/IS-IS）的最短路径走，IGP 说下一跳是谁，LDP 就沿着谁分标签。
- **LDP 不改变路由选择。** 它不能像流量工程那样把流量拉到另一条路径上，也不能在不同路径之间按带宽调度。
- **LDP 必须依赖 IGP。** IGP 没有可达路由，或者 LSR ID 不可达，LDP 会话就建不起来，或者标签映射传不过去。

### 5.2 LDP 的四步工作过程

1. **发现（Discovery）**：LSR 通过 UDP 646 端口发送 LDP Hello 报文。链路上默认发往 224.0.0.2（本地子网所有路由器），用来发现直连的邻居；对非广播网络或远程邻居可以用单播目的地址发定向 Hello（targeted Hello）。
2. **建立会话（Session）**：双方通过 TCP 646 端口建立会话。谁当主动方（Active）和被动方（Passive）由传输地址等条件决定；在华为设备上 `display mpls ldp session` 能看到会话状态，正常应为 `Operational`。
3. **交换标签映射（Label Mapping）**：为某个 FEC 分配标签后，通过 LDP 的 Label Mapping 消息把「前缀 ↔ 标签」的绑定通告给上游邻居。常见的还有 Keepalive、Notification 等报文，用来维持会话和报告错误（这部分 ★ 了解即可）。
4. **生成转发表**：标签绑定先进 LIB，再与路由表一起生成 LFIB。数据包到达时：入口 LER 压标签，中间 LSR 换标签，出口前一跳 / 出口 LER 弹标签。

标签由谁先分配、怎么通告，有两种模式：

| 模式 | 全称 | 谁发起 | 怎么理解 |
|---|---|---|---|
| **DU** | Downstream Unsolicited（下游自主） | 下游主动通告给上游 | 默认模式。下游分好标签就直接告诉上游「我这个 FEC 用这个标签」 |
| **DoD** | Downstream on Demand（下游按需） | 上游向下游请求 | 上游需要标签时才发请求，下游再回应。华为 `display mpls ldp session` 里的 `DU` 就是默认的下游自主模式 |

### 5.3 LDP 会话为什么起不来或者数据不通

LDP 会话的两端要能通过 TCP 646 互通，而用于建立会话的传输地址通常是 **LSR ID**。所以：

- 每台 LSR 都要配置**唯一**的 `mpls lsr-id`，通常用自己的 LoopBack0 地址；
- 这个地址必须通过 IGP 通告，双方路由可达；
- 接口上要同时开启 `mpls`（允许该接口进行标签转发）和 `mpls ldp`（该接口启用 LDP），少一个都不行；
- 还有最关键的一个**触发策略**问题，下一节实验里会看到一个真实大坑：`lsp-trigger` 默认只为 32 位主机路由触发 LSP，普通网段（比如 `/24`）不会自动建 LSP，必须配 `lsp-trigger all`（以具体 VRP 版本默认值为准）。

## 6. PHP 与标签 3：为什么最后一跳看到的是纯 IP

如果没有 PHP，数据包到达出口 LER 时还贴着标签，出口 LER 要先查 LFIB 把标签弹掉，再查 IP 路由表决定从哪个接口送出——**查两次表**。为了省掉这一次标签查表，MPLS 设计了 **PHP（Penultimate Hop Popping，倒数第二跳弹出）**：

1. 出口 LER（R3）给直连自己环回口的 FEC 分配并通告**隐式空标签 3**。
2. 上游的倒数第二跳（R2）收到这个通告后，知道「发给 R3 之前要把标签弹掉」。
3. R2 从入接口收到带标签 1025 的包，查表后执行 Pop，把纯 IP 包从出接口发给 R3。
4. R3 收到纯 IP 包，只需做一次普通 IP 转发。

所以「标签 3」是一个**控制平面上的约定**，不是数据包里真的出现了一个值为 3 的标签，需要区分：

- **标签 3（Implicit Null）**：上一跳弹标签，出口收到纯 IP；抓包看不到 3。
- **标签 0（Explicit Null）**：保留一个值为 0 的标签头，出口收到后再处理；需要把 EXP（QoS）信息带到最后一跳时常用。

:::note 配置提示
是否向邻居通告隐式空标签，可以通过 MPLS 视图下的 `label advertise` 命令调整策略（以设备版本为准）；LDP 默认通常采用隐式空标签方式，所以在实验中看到倒数第二跳弹出标签属于正常现象，不是配置丢了。
:::

## 7. 实验：用 3 台路由器跑通 MPLS LDP

这个实验只验证三件事：**控制面建起 LDP 会话和 LSP、数据面真的在链路上贴标签、PHP 发生在倒数第二跳**。实验平台是 eNSP（Enterprise Network Simulation Platform，企业网络仿真平台）中的 AR（Access Router，接入路由器）系列，命令以常见的 VRP（Versatile Routing Platform，通用路由平台）版本为例；如果你用的版本不同，用 `?` 或 `display this` 核对。

### 7.1 拓扑与地址规划

<figure>
  <img src="assets/fig-day23-topology.svg" alt="Day 23 实验拓扑：PC1、R1、R2、R3 自上而下相连，三台路由器运行 OSPF 与 MPLS LDP，LoopBack0 地址作为 LSR ID"/>
  <figcaption>图 23-2　Day 23 实验拓扑与地址规划
    <span class="fig-legend">正向 PC1 → R3：R1 压入标签（Push），R2 执行 PHP（Pop）后把纯 IP 包交给 R3。<br/>反向 R3 → PC1：R3 压入标签，R2 再次执行 PHP；两个方向各自建立单向 LSP。<br/>三台路由器都用 LoopBack0 地址作为 LSR ID，运行 OSPF、MPLS 与 LDP；测试命令：PC1 ping 10.255.0.3。</span>
  </figcaption>
</figure>

先认一下接口名：`GE0/0/0` 是 GigabitEthernet0/0/0（千兆以太网接口 0/0/0）的简写，`LoopBack0` 也常写作 `Lo0`。LoopBack 是一个虚拟的环回接口，只要路由器还在运行，它就保持 Up，所以适合用来做稳定的 LSR ID。

| 设备 | 接口 | IP 地址 | 说明 |
|---|---|---|---|
| PC1 | — | `10.0.1.10/24`，网关 `10.0.1.1` | 测试源 |
| R1 | GE0/0/0 | `10.0.1.1/24` | 连接 PC1 |
| R1 | GE0/0/1 | `10.0.12.1/24` | 连接 R2 |
| R1 | LoopBack0 | `10.255.0.1/32` | LSR ID |
| R2 | GE0/0/0 | `10.0.12.2/24` | 连接 R1 |
| R2 | GE0/0/1 | `10.0.23.2/24` | 连接 R3 |
| R2 | LoopBack0 | `10.255.0.2/32` | LSR ID |
| R3 | GE0/0/0 | `10.0.23.3/24` | 连接 R2 |
| R3 | LoopBack0 | `10.255.0.3/32` | LSR ID |

实验路径：`PC1 → R1 → R2 → R3`，用 PC1 ping `10.255.0.3`（R3 的 LoopBack0）来观察正向流量；R3 的 ICMP（Internet Control Message Protocol，互联网控制报文协议）回复则构成反向流量。

### 7.2 命令简写与常用命令

| 简写 | 完整命令 | 作用 |
|---|---|---|
| `sys` | `system-view` | 从用户视图进入系统视图 |
| `int g0/0/0` | `interface GigabitEthernet0/0/0` | 进入千兆以太网接口视图 |
| `ip add` | `ip address` | 给接口配 IP 地址 |
| `dis` | `display` | 查看状态、表项或配置 |
| `q` | `quit` | 返回上一级视图 |
| `mpls lsr-id X` | `mpls lsr-id X` | 配置 MPLS 的 LSR ID |
| `lsp-trigger all` | `lsp-trigger all` | 在 `[mpls]` 视图下让所有路由都能触发 LSP |
| `dis mpls ldp session` | `display mpls ldp session` | 查看 LDP 会话状态 |
| `dis mpls lsp` | `display mpls lsp` | 查看标签交换路径 |
| `dis mpls route-state` | `display mpls route-state` | 查看 MPLS 路由/转发表项状态 |
| `reset mpls ldp` | `reset mpls ldp` | 重置 LDP 会话，让标签重新协商（用户视图） |

MPLS 相关命令的视图容易搞混，记住：

- `mpls lsr-id` 在**系统视图**配置；
- `lsp-trigger all` 在 **`[mpls]` 视图**（先敲 `mpls` 进入），不是在 `[mpls-ldp]` 视图；
- 接口下的 `mpls` 和 `mpls ldp` 都在**接口视图**配置。

### 7.3 第 1 步：用 OSPF 打通底层路由

先不急着开 MPLS。MPLS/LDP 必须建立在 IGP 可达的基础上，所以先让三台路由器通过 OSPF 互相学到对方的直连网段和 LoopBack0。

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
ospf 1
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
ospf 1
 area 0
  network 10.0.12.0 0.0.0.255
  network 10.0.23.0 0.0.0.255
  network 10.255.0.2 0.0.0.0
```

**R3：**

```
system-view
sysname R3
interface GigabitEthernet0/0/0
 ip address 10.0.23.3 24
interface LoopBack0
 ip address 10.255.0.3 32
ospf 1
 area 0
  network 10.0.23.0 0.0.0.255
  network 10.255.0.3 0.0.0.0
```

命令解释（每段配置都在干什么）：

- `network 网段 反掩码` 的作用是**圈出哪些接口参与 OSPF**，不是直接广告一条任意路由；反掩码 `0.0.0.255` 表示前 24 位必须匹配，`0.0.0.0` 表示精确匹配一个 `/32` 地址。
- OSPF 会把 LoopBack0 的 `/32` 地址作为主机路由通告出去；这一点很重要，因为默认的 `lsp-trigger host` 正好只给 `/32` 主机路由触发 LSP。
- 接口下的 `ip address 10.0.1.1 24` 中，`24` 是掩码长度，等同于 `255.255.255.0`。

验证：

```
display ospf peer brief
display ip routing-table protocol ospf
```

三台路由器的 OSPF 邻居都应为 `Full`；R1 的路由表里应能看到 `10.0.23.0/24`、`10.255.0.2/32`、`10.255.0.3/32`，R3 也能看到 PC1 所在的 `10.0.1.0/24`。此时用 `ping 10.255.0.3` 应能通，下一步才需要上 MPLS。

### 7.4 第 2 步：开启 MPLS 与 LDP

三台路由器分别执行（以 R1 为例，R2/R3 把 LSR ID 和接口换成各自的）：

```
system-view
mpls lsr-id 10.255.0.1
mpls
 lsp-trigger all
quit
mpls ldp
quit
interface GigabitEthernet0/0/1
 mpls
 mpls ldp
quit
```

R2 需要在连接 R1 的 GE0/0/0 和连接 R3 的 GE0/0/1 两个接口上都开启 `mpls` 与 `mpls ldp`；R3 只需要在 GE0/0/0 上开启。R1 连接 PC1 的 GE0/0/0 不需要参与 MPLS，保持在普通 IP 转发即可。

逐行理解：

- `mpls lsr-id 10.255.0.1`：给自己取一个控制平面名字。建议用 LoopBack0 地址，因为环回口永远稳定；三台路由器的 LSR ID 必须互不相同。
- `mpls`：全局开启 MPLS 功能，并进入 `[mpls]` 视图。
- `lsp-trigger all`：让所有路由（包括 `/24` 这种网段路由）都能触发 LSP。**不配它，这个实验里反向流量经过的 `10.0.1.0/24` 是网段路由，不会自动触发 LSP；这时 LDP 会话可能是正常的、路由也通，但抓包看不到标签。** 这是本实验最隐蔽的坑。
- `mpls ldp`：全局启用 LDP 协议。
- 接口下的 `mpls`：允许该接口收发带标签的报文，建立标签转发通道。
- 接口下的 `mpls ldp`：在该接口上启用 LDP 邻居发现和标签映射交换。

配置完后如果表项没有刷新，可以在用户视图执行 `reset mpls ldp` 让 LDP 重新协商会话（不同版本的命令支持情况以 `?` 为准）。查看配置是否正确：

```
display this
display current-configuration | include mpls
```

### 7.5 第 3 步：看控制平面——会话与 LSP

在三台路由器上执行：

```
display mpls ldp session
display mpls lsp
display mpls route-state
```

预期现象：

- `display mpls ldp session`：R1 能看到与 R2 的会话，R2 能看到 R1 和 R3 两条会话，状态为 `Operational`，模式显示为 `DU`（下游自主）；`Passive`/`Active` 表示会话中的主动/被动角色，不影响转发。
- `display mpls lsp`：能看到以 `10.255.0.3/32` 等为目的 FEC 的 LSP 表项，表中会有 In Label（入标签）、Out Label（出标签）、入接口、出接口和下一跳。入口侧看到 `NULL` 和分配到的标签（如 1025）；中间侧入标签与上一跳出标签对应；出口一侧可以看到标签 3（Implicit Null）或对应的 `NULL` 表示。不同 VRP 版本的具体列格式略有差异。
- `display mpls route-state`：相关表项应为 `READY` 或类似就绪状态（不同版本状态字不同）。
- `display fib`：可以看到到达相应目的网段的转发项带上了 MPLS 隧道标识（TunnelID），这是路由表、FIB 与 MPLS 标签转发衔接的证据。

如果会话不是 `Operational`，按这个顺序查：① 两台设备的 LSR ID 是否有路由可达；② 接口是否同时配了 `mpls` 和 `mpls ldp`；③ 两端 LSR ID 是否冲突；④ 直连链路本身是否 up。不要一上来就怀疑模拟器。

### 7.6 第 4 步：看数据平面——抓包验证 Push / Swap / Pop

先确保 PC1 的 IP 和网关配好（`10.0.1.10/24`，网关 `10.0.1.1`），然后在 PC1 上执行：

```
ping 10.255.0.3
```

同时在 R1–R2 链路和 R2–R3 链路上用 Wireshark 抓包，过滤条件可以用 `mpls` 或 `eth.type == 0x8847`。下表里的 **Echo Request** 是 ping 发出的回显请求，**Echo Reply** 是对方返回的回显应答。注意观察两个方向：

| 抓包链路 | PC1 → R3 的 Echo Request | R3 → PC1 的 Echo Reply |
|---|---|---|
| R1–R2 | 带 MPLS 标签（例如 1025），TTL 可能为 127；内层 IP 为 `10.0.1.10 → 10.255.0.3` | 纯 IP 包，TTL 为 254（已在 R2 被弹出标签） |
| R2–R3 | 纯 IP 包（R2 已经执行 PHP 弹掉标签） | 带 MPLS 标签（例如 1026），TTL 为 255 |

这张表最值得看懂，因为它解释了 MPLS 的两个关键事实：

1. **正向请求在 R2–R3 链路上看不到标签，不是故障，而是 PHP 的结果。** 对于去往 R3 LoopBack0 的 FEC，R3 是出口，R2 是倒数第二跳；R2 把标签弹掉后把纯 IP 包交给 R3。
2. **反向应答在 R3–R2 链路上带标签，说明来回是两个方向独立的 LSP。** R3 作为回 PC1 网段的入口，压入自己的标签（如 1026）；R2 是这条反向 LSP 的倒数第二跳，又执行一次 PHP，把纯 IP 包交给 R1，所以到 PC1 时看到的是 TTL 递减后的普通 IP 包。

TTL 也可以交叉验证 `ttl propagate`（TTL 传播）的行为：入口把 IP TTL 复制到标签 TTL，每经过一跳标签 TTL 减 1；R2 弹掉标签时把标签 TTL 写回 IP TTL，所以 PC 收到回复时 TTL 比 R3 发出的 255 少了相应跳数。

:::note 如果抓不到带标签的包
先查控制面：`display mpls ldp session` 是否 `Operational`、`display mpls lsp` 里有没有对应 FEC 的表项；再查 `lsp-trigger all` 是否配在 `[mpls]` 视图下、是否执行过 `reset mpls ldp`；最后检查接口的 `mpls`/`mpls ldp` 是否漏配。控制面和接口都对时，再考虑模拟器版本对数据平面的支持差异。
:::

## 8. 考点与必背

| 等级 | 要掌握的内容 |
|---|---|
| **★★★ 必须背** | 标签头 32 位：Label 20 位、EXP/TC 3 位、S 1 位、TTL 8 位；隐式空标签 3 用于 PHP；LDP 发现用 UDP 646、会话用 TCP 646；LDP 依赖 IGP、只分发标签不负责算路；入口 Push、中间 Swap、出口/倒数第二跳 Pop；标签本地有效；FEC、LSR、LER、LSP 的定义 |
| **★★ 会用** | 上游/下游与「下游分配标签、上游使用」；DU（下游自主）与 DoD（下游按需）；LSR ID 的作用；标签 0（显式空）与 3（隐式空）的区别；静态 LSP 与动态 LDP 的区别；`lsp-trigger` 的触发范围 |
| **★ 了解** | 历史：IP Switching、Tag Switching、ARIS、CSR，IETF 1997 年成立 MPLS 工作组；RFC 3031/3032/3036/5036；标签 0–15 保留；EXP 与 QoS；标签栈与多层标签；OAM 标签 14 |

### 8.1 记忆口诀

- **「20-3-1-8，总共 32」**：Label 20、EXP/TC 3、S 1、TTL 8。
- **「看到 3 想 PHP，看到 0 想显式」**：3 是隐式空标签（上一跳直接弹，包上不出现）；0 是显式空标签（标签保留为 0）。
- **「下游分，上游用」**：标签由下游 LSR 分配并通告，上游 LSR 使用。
- **「LDP 只发标签不算路，算路要靠 IGP」**：LDP 不能做流量工程，TE 要靠 RSVP-TE / SR 等。

### 8.2 高频易错点清单

| <span class="mark-bad">常见误解</span> | <span class="mark-good">正确理解</span> |
|---|---|
| 标签是端到端固定的，整个 LSP 用同一个值 | 标签本地有效，每一跳的入标签/出标签由该跳的 LFIB 决定，逐跳可以变化 |
| LDP 是一种路由协议，自己会算最短路 | LDP 只分发标签映射，路径由 IGP（OSPF/IS-IS）算出来 |
| PHP 是为了省标签资源 | PHP 的主要作用是让出口 LER 少做一次标签查表，收到纯 IP 包直接做 IP 转发 |
| 抓包应该能看到值为 3 的标签 | 标签 3 是隐式空标签，只作为通告里的约定，数据包上不会出现 3；上一跳直接 Pop |
| LSP 就是 IS-IS 的 LSP | MPLS 的 LSP 是标签交换路径（Label Switched Path）；IS-IS 的 LSP 是链路状态报文（Link State PDU） |
| `display mpls ldp session` 是 Operational，数据就一定能通 | 还要看 `lsp-trigger` 是否为需要的路由建立 LSP、接口是否开了 `mpls`，以及 LDP 分配的标签是否和 FIB 对上 |
| 抓包时 R2–R3 请求方向没有标签，说明实验失败 | 这是 PHP 的正常现象；R2 是正向 LSP 的倒数第二跳，已经把标签弹出。反向应答在这段链路上才带标签 |

:::exam 考试速记
MPLS 考概念题的概率高，最常见的四个坑：①标签头的位数；②隐式空标签 3 与 PHP；③LDP 用 UDP 646 / TCP 646、依赖 IGP、不算路；④标签本地有效、标签栈的 S 位。实验题如果给你标签表，先找 In Label 与 Out Label 的衔接关系，再判断每一跳是 Push、Swap 还是 Pop。
:::

## 9. 自测题（3 题） {#quiz}

**1.【单选】** 一个 MPLS 标签头共 32 位，其中 Label、EXP（TC）、S、TTL 四个字段的位数依次是：

A. 20、3、1、8  
B. 20、4、1、7  
C. 24、2、2、4  
D. 16、8、1、7

**2.【单选】** PC1（`10.0.1.10`）ping R3 的 LoopBack0（`10.255.0.3`），网络只运行动态 LDP，出口采用默认隐式空标签行为。下面哪项最符合两条链路上的抓包结果？

A. R1–R2 与 R2–R3 都看到相同的标签，直到 R3 才弹出  
B. R1→R2 的 Echo Request 带标签，R2→R3 的 Echo Request 为纯 IP；R3→R2 的 Echo Reply 带标签，R2→R1 的 Echo Reply 为纯 IP  
C. R1→R2 的 Echo Request 为纯 IP，R2→R3 的 Echo Request 才带标签  
D. 只有 Echo Request 带标签，Echo Reply 永远不带标签

**3.【多选】** 关于 LDP 和标签分发，下列说法正确的有：

A. LDP 发现邻居使用 UDP 646 端口，建立会话使用 TCP 646 端口  
B. LDP 依赖 IGP 先提供可达路由，它本身不负责计算最短路径  
C. 标签由下游 LSR 分配并通告给上游，上游转发时使用这个标签  
D. 默认 DU（下游自主）模式下，下游主动向上游通告标签映射

## 自测题答案与解析 {#quiz-answers}

**1. 答案：A。** Label 20 位 + EXP/TC 3 位 + S 1 位 + TTL 8 位 = 32 位。EXP 后来在标准里改称 TC（Traffic Class，流量类别），位数仍是 3 位。

**2. 答案：B。** 正向 PC1 → R3 的 FEC 在 R1 入口压标签，R2 是倒数第二跳，看到出口 R3 通告的隐式空标签后执行 PHP，所以 R2→R3 是纯 IP。反向 R3 → PC1 是一条独立的 LSP，R3 作为入口压入标签（如 1026），R2 同样是反向 LSP 的倒数第二跳，再次执行 PHP 后把纯 IP 包交给 R1。两个方向各自独立、各自在倒数第二跳弹出。

**3. 答案：A、B、C、D。** A 正确：发现用 UDP 646，会话用 TCP 646；B 正确：LDP 跟随 IGP 路径，不自己算路；C 正确：标签由下游分配，通告给上游使用；D 正确：DU 是下游自主通告，是华为设备默认方式。

---

**下一章预告**：Day 24 会把今天的一层标签变成两层——外层 LDP 标签负责把包送到对端 PE，内层 BGP 标签负责区分不同 VPN 客户。今天先把「标签本地有效」「PHP」「LDP 只发标签不算路」这三件事记牢。
