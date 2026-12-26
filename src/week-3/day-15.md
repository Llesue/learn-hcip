# Day 15 · BGP 基础 {#day-15}

<p class="chapter-sub">BGP = Border Gateway Protocol（边界网关协议）<br/>AS = Autonomous System（自治系统）<br/>ASN = Autonomous System Number（自治系统号）<br/>eBGP / iBGP = External / Internal Border Gateway Protocol（外部 / 内部边界网关协议）<br/>EGP = Exterior Gateway Protocol（外部网关协议）<br/>TCP = Transmission Control Protocol（传输控制协议）</p>

:::key 一句话记住
BGP 是**路径向量**（Path-Vector）协议，跑在 **TCP 179** 之上，用 **Open、Keepalive、Update、Notification** 四种报文和六状态机建立邻居。**eBGP** 邻居在不同 AS 之间，**iBGP** 邻居在同一 AS 内部。四个核心差别：eBGP 发路由时在 AS_Path 最前面加本地 AS 号、iBGP 不加；eBGP 默认把 Next_Hop 改成本端地址、iBGP 默认不改；eBGP 报文 TTL（Time To Live，生存时间）默认 1、iBGP 默认 255；iBGP 学到的路由只传给 eBGP、不再传给其他 iBGP（水平分割，防环）。
:::

:::note 范围提示
Day 15 是第 3 周「BGP 与路由控制」的起点，对应 H12-821（Core，核心方向）里分值很高的 BGP 部分。报文类型与格式字段、六状态机、eBGP 与 iBGP 的差别、Next_Hop 与 AS_Path 的行为，是后面 Day 16 属性、Day 17 选路、Day 18 反射器与联邦的地基。今天先把「邻居怎么建、路由怎么传」弄清楚，属性和选路明天再展开。
:::

## 0. 今天要解决什么问题

远航贸易的总部接了两家运营商（运营商 A 和运营商 B），还有三个分公司、两个合作伙伴。总部内部用 IGP（Interior Gateway Protocol，内部网关协议）还能应付，但要和外部交换路由时，IGP 有三件事做不到：

1. **规模撑不住。** OSPF（Open Shortest Path First，开放最短路径优先）和 IS-IS（Intermediate System to Intermediate System，中间系统到中间系统）要求每台路由器保存 LSDB（Link State Database，链路状态数据库）、泛洪并反复跑 SPF（Shortest Path First，最短路径优先）算法。互联网有几十万个 AS、近百万条路由，全球链路状态既装不下也没必要装，运营商也不愿把内部拓扑暴露给同行。
2. **算不出策略。** IGP 只按开销选最短路，所有路由器对同一目的地判断一致；而运营商之间、企业和运营商之间是商业关系：转接要付费、对等只互换特定路由、哪些路由备份、哪些只给某家运营商，都要靠 BGP 的属性来匹配、过滤和修改。
3. **不暴露内部拓扑。** IGP 交换的是「地图」（路由器、链路、开销），BGP 交换的是「答案」（可达前缀 + 经过的 AS 序列）。对端不需要知道远航贸易总部内部怎么组网，只需知道 10.0.1.0/24 可达、下一跳是谁，既保护隐私又能扩展到整个互联网。

所以 **BGP**（Border Gateway Protocol，边界网关协议）用于在自治系统之间交换路由。它不是 IGP 的替代品：AS 内部仍靠 IGP 打通内部网段和 LoopBack，BGP 负责传外部前缀，并依赖 IGP 把下一跳解析成可达路由。

今天要回答：

1. AS 和 AS 号是什么？eBGP 与 iBGP 邻居有什么区别？
2. BGP 有哪四种报文、格式字段是什么？六状态机的每个状态怎么进出、为什么停在 Active 或 OpenSent？
3. 一条路由从 R1 传到 R3 时 AS_Path 和 Next_Hop 怎么变？`network` 与 `import-route` 怎么选？iBGP 为什么需要 `next-hop-local` 和全连接？

## 1. 来历：从 EGP 到 BGP-4

20 世纪 80 年代初，自治系统之间用 **EGP**（Exterior Gateway Protocol，外部网关协议）交换路由，对应 RFC（Request for Comments，互联网标准文档）827（1982 年），RFC 由 IETF（Internet Engineering Task Force，互联网工程任务组）发布。EGP 只支持树状拓扑，不能聚合、不能携带策略，很快不够用。

1989 年 IETF 发布 **BGP-1**（RFC 1105），提出用 TCP 承载、用「路径」而非「距离」描述路由的**路径向量**思想；此后 BGP-2（RFC 1163）、BGP-3（RFC 1267）逐步完善。1995 年 **BGP-4**（RFC 1771）引入 CIDR（Classless Inter-Domain Routing，无类别域间路由）和路由聚合，成为今天互联网的核心协议；2006 年 RFC 4271 对 BGP-4 做了修订整理。为支持 4 字节 AS 号，后来又发布 RFC 4893，并由 RFC 6793 修订定型。

为什么是路径向量？距离向量协议 RIP（Routing Information Protocol，路由信息协议）只告诉邻居「去 X 有多远」，路由器无法判断自己是否在路径里，容易出环；路径向量把**完整的 AS 路径**（AS_Path）放进路由，路由器发现路径里有自己的 AS 号就直接丢弃——**AS_Path 天然防环**，还能被人为加长或过滤来做流量工程。另一个关键选择是**跑在 TCP 上**：可靠传输、重传和排序交给 TCP，BGP 只做增量更新（建邻时全量，之后变化才发 Update，平时用 Keepalive 保活），这让它扛住了路由表膨胀；代价是收敛较慢，TCP 一断邻居就要重建。

## 2. 术语逐个讲

### 2.1 AS 与邻居

:::term AS | Autonomous System（自治系统）
由同一管理机构管理、使用统一路由策略的一组网络，用 AS 号唯一标识。AS 的边界看管理权而不是地理范围；AS 内部跑 IGP，AS 之间跑 BGP。AS 号在路由里承担三个作用：标识来源、写入 AS_Path 防环、作为策略匹配条件。
:::

:::term ASN | Autonomous System Number（自治系统号）
标识 AS 的编号。传统 2 字节 ASN 范围 1～65535，其中 **64512～65534 是私有 AS 号**，0、65535 保留，23456 保留给 4 字节 AS 过渡；4 字节 ASN 范围 1～4294967295，其中 **4200000000～4294967294 是私有段**（RFC 6996）。本书统一用 65001、65002、65003 等私有号；私有 AS 号不应出现在公共互联网的 AS_Path 中，边界设备需用策略过滤。
:::

:::term eBGP / iBGP | External / Internal Border Gateway Protocol（外部 / 内部边界网关协议）
邻居在不同 AS 的会话叫 **eBGP**，在同一 AS 内的叫 **iBGP**。两者报文格式完全相同，但 AS_Path、Next_Hop、TTL 和路由传递规则不同（见第 4 节）。eBGP/iBGP 描述的是邻居关系而非设备类型，一台出口路由器可以同时拥有 eBGP 和 iBGP 邻居。
:::

:::term Peer | BGP Peer（BGP 对等体）
运行 BGP 的路由器叫 BGP Speaker（BGP 发言者），互建会话的两台设备互为 **Peer**（对等体）。华为 `peer x.x.x.x as-number y` 指定对等体地址及其所在 AS 号。对等体地址必须双方都能发起 TCP 连接：直连常用接口地址，跨设备或需冗余时用 LoopBack 地址并配 `connect-interface`。
:::

### 2.2 报文与状态机

:::term TCP | Transmission Control Protocol（传输控制协议）
BGP 的传输层协议，使用 **TCP 179 端口**。建立邻居前必须先在双方之间建立 TCP 连接，所以「地址可达 + 179 端口能通」是建邻前提，重传与可靠性由 TCP 负责。eBGP 的 TCP 报文 TTL（Time To Live，生存时间）默认 1，iBGP 默认 255，这个差异直接决定能否跨跳建邻。
:::

:::term Open | Open Message（打开报文）
建立 TCP 连接后发的第一个报文，用于协商会话参数：版本号（1 字节，现均为 4）、本端 AS 号（2 字节，4 字节 AS 时填过渡保留号 23456 并在能力中携带真实 AS）、Hold Time（2 字节，默认 180 秒）、BGP Identifier（4 字节，即 Router ID，Router Identifier，路由器标识符），以及可选参数长度和可选参数；可选参数用于能力协商，如多协议扩展 MP-BGP（Multiprotocol BGP，多协议 BGP）、路由刷新、4 字节 AS、平滑重启等。最短 29 字节，参数检查通过后对端回 Keepalive。
:::

:::term Keepalive | Keepalive Message（保活报文）
默认每 60 秒（Hold Time 的 1/3）发送一次的保活报文，只有 19 字节公共报文头，没有额外字段，是四种报文中最短的。Hold Time 内没收到任何报文（Keepalive、Update 等）邻居就断开；Hold Time 取两端 Open 中较小的值协商，为 0 表示不启用保持计时器。
:::

:::term NLRI | Network Layer Reachability Information（网络层可达性信息）
Update 中表示「哪些目的网段可达」的字段，编码为「前缀长度 + 前缀字节」，自带掩码，因此能表达 CIDR 路由。一条 Update 可携带多个属性相同的 NLRI。NLRI 回答「去哪里」，路径属性回答「这条路怎么样」；IPv6（Internet Protocol version 6，互联网协议第 6 版）或 VPN（Virtual Private Network，虚拟专用网络）场景用多协议扩展携带相应 NLRI。
:::

:::term Update | Update Message（更新报文）
BGP 唯一用来通告路由的报文。字段包括撤销路由长度、撤销路由（Withdrawn Routes）、路径属性总长度、路径属性（Path Attributes，每条为 Flags、Type Code、Length、Value 的 TLV 结构，如 Origin、AS_Path、Next_Hop、Local_Pref（Local Preference，本地优先级）、MED（Multi-Exit Discriminator，多出口鉴别器））以及 NLRI。一条 Update 可同时撤销一批前缀并宣告另一批属性相同的前缀；最短 23 字节。
:::

:::term Notification | Notification Message（通知报文）
检测到错误时发送并立即关闭邻居，包含 1 字节错误码、1 字节子错误码和可变数据。常见错误码：1 报文头错误、2 Open 报文错误（子码 2 为 Bad Peer AS，即 AS 号不匹配）、3 Update 报文错误、4 Hold Time 超时、5 状态机错误、6 Cease（关闭）。收到 Notification 的一方据此定位原因，状态回到 Idle。
:::

:::term BGP State | BGP Finite State Machine（BGP 有限状态机）
BGP 邻居有六个状态：**Idle**（初始或复位）、**Connect**（建立 TCP）、**Active**（TCP 失败重试）、**OpenSent**（已发 Open 等对端 Open）、**OpenConfirm**（已确认 Open 等 Keepalive）、**Established**（收到 Keepalive，邻居建立成功）。稳定状态只有 Established；Active 表示 TCP 还没建起来或正在重连，不是「活跃可用」。每个状态的进出条件见 3.1 节。
:::

### 2.3 路由传递相关

:::term Path Vector | Path-Vector Routing（路径向量路由）
一种路由类型：通告里除代价外还携带到达目的地的完整 AS 序列。路由器收到路由先检查 AS_Path 是否含自己的 AS 号，含则丢弃，不依赖最大跳数兜底；路径还可被策略增删改用于选路。BGP 是最典型的路径向量协议。
:::

:::term Next_Hop | NEXT_HOP Path Attribute（下一跳属性）
Update 中携带的「去这条路由的下一跳地址」，属公认必遵属性。eBGP 默认改为本端发 Update 的接口地址；iBGP 默认**不改**，原样传递。Next_Hop 必须在接收方路由表里可达，否则路由无效——所以 iBGP 常用 `peer x next-hop-local` 改成自己，或让 IGP 通告下一跳网段。本地 `network` 引入的路由，本地 BGP 表下一跳显示 0.0.0.0。
:::

:::term AS_Path | AS_PATH Path Attribute（AS 路径属性）
路由经过的 AS 号序列，最左边最近、越往右越远，属公认必遵属性。eBGP 发送时在最前面加本地 AS 号，iBGP 不加；接收方发现路径含本地 AS 号就丢弃（防环）。AS_Path 越短越优（Day 17 选路），也可人为加长影响选路；无序集合 AS_Set 与联邦序列 AS_Confed_Sequence 的长度计法 Day 16 细讲。
:::

## 3. 核心机制一：BGP 邻居是怎么建立起来的

### 3.1 六个状态走一遍

假设 R1（AS 65001）与 R2（AS 65002）建 eBGP 邻居。前提是双方的 IP（Internet Protocol，互联网协议）地址可达，然后在 TCP 之上完成 BGP 协商。每个状态的进入、退出和卡住原因如下：

| 状态 | 进入条件 | 正常情况下如何离开 | 常见卡住或反复的原因 |
|---|---|---|---|
| **Idle** | 进程刚启动、刚配置邻居；出错或收到 Notification 后复位 | 启动事件触发后进入 Connect | 地址不可达、接口 down、无路由、对端未配邻居、过滤策略拦截、AS 号配错反复复位；刚改完配置可能因退避停留一会儿，`reset bgp` 可立即重连 |
| **Connect** | 从 Idle 启动，或从 Active 等完 ConnectRetry 定时器 | TCP 握手成功则发 Open 进入 OpenSent；失败则进 Active | 一般很短暂；长期停留查去对端的路由、TCP 179 是否被中间设备拦截、TCP 握手是否卡住 |
| **Active** | Connect 中 TCP 失败；或 OpenSent/OpenConfirm 中 TCP 断开 | TCP 成功则发 Open 进 OpenSent；ConnectRetry 超时回 Connect | 对端没配邻居、地址写错、对端 AS 号不匹配、源地址不对、eBGP 跨跳没配 `ebgp-max-hop`、用 LoopBack 没配 `connect-interface`、过滤策略或防火墙拦 179 |
| **OpenSent** | TCP 已建立，本端已发 Open，等对端 Open | 收到合法 Open 后回 Keepalive 进 OpenConfirm；参数错则发 Notification 回 Idle | `peer ... as-number` 写错（对端回 Bad Peer AS）、BGP Identifier 冲突、Hold Time 非法、Open 被策略丢弃 |
| **OpenConfirm** | Open 参数确认通过，已发 Keepalive，等对端 Keepalive | 收到 Keepalive 进 Established；收到 Notification 或 Hold Time 超时回 Idle | 一般很快通过；长期停留多见于链路丢包、过滤策略只放行部分报文、设备负载过高导致 Keepalive 超时 |
| **Established** | 双方收到对方 Keepalive，会话建立 | 稳定保持，开始交换 Update | 反复断开查链路震荡、Hold Time 超时、路由数超 `peer route-limit`、认证或策略变更、设备重启 |

ConnectRetry 是 TCP 连接失败后的重试间隔：RFC 4271 建议初值 120 秒，华为部分版本缺省为 32 秒，可用 `timer connect-retry` 调整，以设备版本为准。BGP 没有叫 Down 的状态，华为 `display bgp peer` 看到 Idle 通常表示邻居没建起来或刚被复位。

:::note 邻居停在 Active 是什么意思
Active 不是「活跃」，而是「TCP 没建起来，正在重试」。按顺序查：① 对端地址是否可达（`ping` 通、路由表有路由）；② 接口是否 up；③ 两端 `peer` 的地址和 AS 号是否互相对应；④ ACL（Access Control List，访问控制列表）是否放行 TCP 179；⑤ 用 LoopBack 建邻是否配了 `connect-interface`；⑥ eBGP 跨跳是否配了 `ebgp-max-hop`。另外，接口下的 `traffic-filter` 只过滤**转发**流量，拦不住设备自己产生的 BGP 报文，在本机用它演示拦 179 往往无效。
:::

### 3.2 四种报文的格式与抓包特征

四种报文共用 19 字节公共头：**Marker 16 字节**（固定全 1）、**Length 2 字节**（总长度 19～4096 字节）、**Type 1 字节**（1=Open、2=Update、3=Notification、4=Keepalive）。

| 报文 | Type | 最小长度 | 关键字段 | 抓包特征与用途 |
|---|---|---|---|---|
| **Open** | 1 | 29 字节 | Version 1 字节；My AS 2 字节；Hold Time 2 字节；BGP Identifier 4 字节；Optional Parameters Length 1 字节及可选参数 | TCP 连接后双方各发一次；核对 AS 号、Hold Time、Router ID 与能力协商 |
| **Update** | 2 | 23 字节 | Withdrawn Routes Length 2 字节 + 撤销路由；Total Path Attribute Length 2 字节 + 路径属性；NLRI | 建邻后首次或路由变化时发送，不周期发；一条可带多个 NLRI，属性里可见 AS_PATH、NEXT_HOP、ORIGIN 等 |
| **Notification** | 3 | 21 字节 | Error Code 1 字节；Error Subcode 1 字节；Data 可变 | 出现在断开前，随后 TCP 关闭；排错先看错误码和子码 |
| **Keepalive** | 4 | 19 字节 | 只有公共报文头 | 建邻后约每 60 秒一条，长度 19 字节；大量重复 Open/Notification 说明会话反复重建 |

路径属性的结构是 TLV（Type-Length-Value，类型-长度-值）：1 字节 Flags、1 字节 Type Code（如 1=Origin、2=AS_Path、3=Next_Hop、4=MED、5=Local_Pref、8=Community 团体属性）、1 或 2 字节 Length、可变 Value。Flags 决定属性属于公认必遵、公认自决、可选传递还是可选非传递，Day 16 展开。

一次完整的建邻与保活抓包顺序：

```
TCP 三次握手（目的端口 179）
  → R1、R2 各发 OPEN（Type=1）
  → 双方各发 KEEPALIVE（Type=4，19 字节）
  → Established：首次交换 UPDATE（Type=2），之后仅路由变化时再发
  → 每约 60 秒 KEEPALIVE
  → 出错时 NOTIFICATION（Type=3）→ 关闭 TCP → 回 Idle
```

用 Wireshark 过滤 `tcp.port == 179` 或 `bgp` 即可观察；抓不到时先确认抓包点在 TCP 路径上、邻居是否已经起来。邻居没建起来时，抓到的可能只有 TCP 握手，甚至连 179 端口流量都没有。

### 3.3 配置语法（华为）

```
bgp 65001
 router-id 1.1.1.1
 peer 10.0.12.2 as-number 65002
 peer 10.255.0.4 as-number 65001
 peer 10.255.0.4 connect-interface LoopBack0
 network 10.0.1.0 255.255.255.0
```

- `bgp 65001`：启动 BGP 并指定本地 AS 号；`router-id` 规则同 OSPF，手工优先，其次 LoopBack 最大地址，再物理口最大地址，同 AS 内不要冲突。
- `peer x as-number y`：y 填**对端** AS 号；eBGP 时对端配置的 as-number 必须等于本端 AS，iBGP 时两边 AS 号相同。
- `peer x connect-interface LoopBack0`：指定建立会话的源接口，用 LoopBack 建邻时两端都要配，否则对端看到的源地址与邻居地址对不上。
- `network 10.0.1.0 255.255.255.0`：把路由表里**精确匹配** 10.0.1.0/24 的路由引入 BGP，/25 明细不会匹配 /24 且不报错；也可用 `import-route` 重分发。不同 VRP（Versatile Routing Platform，通用路由平台）版本可能要求在 `ipv4-family unicast` 视图下配置 peer 和 network，含义相同，用 `?` 核对。

## 4. 核心机制二：eBGP 与 iBGP 的四个差别

| 对比项 | eBGP | iBGP |
|---|---|---|
| 邻居所在 AS | 不同 AS | 同一 AS |
| AS_Path | 发送路由时**在最前面加本地 AS 号** | **不加**本地 AS 号 |
| Next_Hop | 默认改为**本端发 Update 的接口地址** | 默认**不修改**，原样传递（可配 `peer x next-hop-local`） |
| TTL | 默认 **1**（跨多跳配 `peer x ebgp-max-hop [跳数]`） | 默认 **255**（常用 LoopBack 建邻，支持多跳） |
| 路由传递规则 | 学到的路由可传给 eBGP 和 iBGP 邻居（受属性与策略约束） | 从 iBGP 学到的路由**只传给 eBGP 邻居，不再传给其他 iBGP 邻居** |

以下例子沿用实验拓扑：R1（AS 65001）—R2（AS 65002）—R3（AS 65003）线性组网，R4（AS 65001）与 R1 建 iBGP。

### 4.1 AS_Path：eBGP 加本地 AS，iBGP 不加

R1 通告 10.0.1.0/24，发给 eBGP 邻居 R2 时在路径前加 65001，R2 看到 `65001i`；R2 发给 R3 时再加 65002，R3 看到 `65002 65001i`。而 R1 把从 R2 学到的 10.0.3.0/24 发给 iBGP 邻居 R4 时**不加** 65001，R4 看到 `65002 65003i`。验证：R2 上 `display bgp routing-table 10.0.1.0` 为 `65001i`，R3 上为 `65002 65001i`，R4 上 `display bgp routing-table 10.0.3.0` 为 `65002 65003i`。若 AS 65001 收到 AS_Path 含 65001 的路由会直接丢弃，这就是防环。

### 4.2 Next_Hop：eBGP 改成本端地址，iBGP 原样传递

R1 向 R2 发 Update 时把 Next_Hop 改为接口地址 10.0.12.1，R2 直连可达；R1 从 R2 学到 10.0.3.0/24 时下一跳是 10.0.12.2，把它告诉 iBGP 邻居 R4 时默认不改，R4 的下一跳仍是 10.0.12.2。可 R4 只跑了 R1—R4 的 OSPF，没有 10.0.12.0/24 的路由，下一跳不可达，这条路由在 R4 上没有 `*`、不进 IP 路由表。验证：R4 上 `display bgp routing-table 10.0.3.0` 看不到有效标记，`display ip routing-table protocol bgp` 为空；在 R1 配 `peer 10.255.0.4 next-hop-local` 后，R4 看到的下一跳变为 10.255.0.1（R1 的 LoopBack0），经 OSPF 可达，路由变有效并进入 IP 路由表。

### 4.3 TTL：eBGP 默认 1，iBGP 默认 255

eBGP 默认假设邻居直连，TCP 报文 TTL 为 1：若 R1 与 R2 之间隔了一台 R9，或用 LoopBack 跨设备建邻，报文走一跳就过期，邻居卡在 Active/Connect。解决方法是配 `peer 10.255.0.2 as-number 65002`、`peer 10.255.0.2 ebgp-max-hop 2` 以及 `peer 10.255.0.2 connect-interface LoopBack0`；跳数要覆盖实际经过的路由器数，不要随意写大。iBGP 默认 TTL 255，跨整个 AS 用 LoopBack 建邻也无需 `ebgp-max-hop`，但仍要保证 LoopBack 通过 IGP 可达且两端都配了 `connect-interface`。验证：先用 `display bgp peer` 看到 Active，补配置后应变为 Established，用 `display current-configuration configuration bgp` 核对配置。

### 4.4 路由传递规则：iBGP 水平分割

规则是：**从 iBGP 邻居学到的路由不再通告给其他 iBGP 邻居**；但本机 `network` 引入的路由、从 eBGP 学到的路由可以正常传给 iBGP 邻居。因为 iBGP 之间不加 AS 号，无法用 AS_Path 防环，一旦允许 iBGP 路由继续在 iBGP 内转发就可能绕圈。例子：R1 从 R2 学到 10.0.3.0/24 后传给 R4，R4 还有 iBGP 邻居 R5 时不会再传给 R5；但 R4 自己 `network` 的 10.255.0.4/32 可以传给 R5。验证：R5 上 `display bgp routing-table 10.0.3.0` 为空、`display bgp routing-table 10.255.0.4` 有路由，且 R4 与 R5 的会话仍是 Established。代价是 iBGP 需要全连接：N 台路由器要 N×(N−1)/2 条会话，10 台要 45 条，100 台要 4,950 条，所以 Day 18 要学**路由反射器**（RR = Route Reflector，路由反射器）和联邦。

:::warn 易错提醒
iBGP 水平分割说的是「从 iBGP 邻居学到的路由不再传给 iBGP 邻居」，不是「iBGP 之间不能传路由」。本路由器自己用 `network` 引入的路由、从 eBGP 学到的路由，都可以正常传给 iBGP 邻居。
:::

## 5. 核心机制三：一条路由在 BGP 里怎么传

### 5.1 路由的产生：network 与 import-route

| 对比项 | `network` | `import-route` |
|---|---|---|
| 引入对象 | 路由表中已存在且**掩码精确匹配**的单条前缀 | 指定协议（direct、static、OSPF、IS-IS、RIP 等）的一组路由 |
| 匹配方式 | 手写前缀 + 掩码，不匹配不报错也不生效 | 按协议重分发，可配 `route-policy` 过滤和改属性 |
| Origin | `i`（IGP） | `?`（incomplete） |
| 典型场景 | 精确对外通告业务网段、LoopBack | 批量注入直连/静态/IGP 路由或迁移 |
| 风险 | 掩码写错没有提示 | 容易把互联网段、私网段一并带出去，必须配白名单策略 |

R1 有直连 10.0.1.0/24，写 `network 10.0.1.0 255.255.255.0` 后以 Origin `i` 引入；写成 `network 10.0.1.0 255.255.255.128` 则因没有 /25 精确前缀而不生效且不报错。若 R1 有静态路由 `ip route-static 192.0.2.0 255.255.255.0 NULL0`，执行 `import-route static` 后 192.0.2.0/24 以 Origin `?` 进入 BGP。工程上优先用 `network` 精确控制对外网段，确需重分发时配 `route-policy` 白名单。

:::warn 关于「BGP 不覆盖本地直连」
两台路由器直连的互联网段若被一端通告进 BGP，另一端本地已有直连路由（优先于 BGP 的 Preference 255），BGP 表里有这条路由但不是最优（无 `>`），也不会再通告出去。所以互联网段只交给 IGP 或直连处理，不进 BGP；BGP 只宣传真正的业务网段。
:::

一条 BGP 路由要有效（可参与选路、可通告），至少满足：**下一跳可达**（Next_Hop 在本地路由表查得到，iBGP 常需 `next-hop-local`）；**AS_Path 无环**（不含自己 AS 号）；**邻居正常**（从 Established 邻居学到）；**策略允许**（未被 import 策略拒绝）；**Origin 合法**（`i`、`e` 或 `?`）。

### 5.2 逐跳看 AS_Path 与 Next_Hop 的变化

以 R1（AS 65001）—R2（AS 65002）—R3（AS 65003）线性组网，R1 上 `network 10.0.1.0 24`：

| 步骤 | 谁发给谁 | AS_Path | Next_Hop |
|---|---|---|---|
| R1 本地 | 10.0.1.0/24 被 network 引入 | 空（本地发起） | 0.0.0.0（本地） |
| R1 → R2（eBGP） | 发给 AS 65002 | `65001`（加本地 AS 号） | 10.0.12.1（R1 接口地址） |
| R2 收到后 | 下一跳 10.0.12.1 直连可达，有效 | `65001` | 10.0.12.1 |
| R2 → R3（eBGP） | 发给 AS 65003 | `65002 65001`（最前面加 65002） | 10.0.23.2（R2 接口地址） |
| R3 收到后 | 下一跳 10.0.23.2 直连可达，有效 | `65002 65001` | 10.0.23.2 |

读 AS_Path 的方向是**从左往右由近到远**：R3 看到 `65002 65001` 表示先经过 AS 65002 再到 AS 65001，长度按 AS 号个数算。每一跳 eBGP 都把 Next_Hop 换成本侧接口地址，所以 R3 只需知道怎么去 R2。

### 5.3 BGP 路由表怎么读

```
[R3] display bgp routing-table
 BGP Local router ID is 3.3.3.3
 Status codes: * - valid, > - best, d - damped, h - history,
               i - internal, s - suppressed, S - Stale
 Origin : i - IGP, e - EGP, ? - incomplete

 Total Number of Routes: 2
      Network            NextHop        MED        LocPrf    PrefVal Path/Ogn
 *>   10.0.1.0/24        10.0.23.2      0                     0      65002 65001i
 *>   10.0.3.0/24        0.0.0.0        0                     0      i
```

| 标记 | 含义 |
|---|---|
| `*` | valid，路由有效（下一跳可达、无环、策略允许） |
| `>` | best，当前最优路由，会下发 IP 路由表并通告邻居 |
| `i` | Network 列后的 `i` 表示从 iBGP 邻居学到；Path/Ogn 末尾的 `i` 是 Origin 属性 |
| `Path/Ogn` | AS_Path 与 Origin：`65002 65001i` 表示经过 AS 65002、65001，Origin 为 i |

`LocPrf` 列显示 Local_Pref，`PrefVal` 是本地首选值，`MED` 列是多出口鉴别器，具体比较规则 Day 16、Day 17 展开。`display bgp routing-table` 可能有同一前缀的多条候选路由，只有带 `>` 的最优路由进 IP 路由表；BGP 表也包含未通过有效性检查的路由（没有 `*`）。华为 BGP 路由默认 Preference 为 255，低于直连、静态和 IGP 路由；确认是否真的转发要看 `display ip routing-table 10.0.1.0` 或 `display ip routing-table protocol bgp`。

### 5.4 next-hop-local 的使用场景

`peer x next-hop-local` 只影响**本端发给指定邻居的路由**：把 Next_Hop 改成本端建立会话所用地址（用 LoopBack 建邻时即 LoopBack 地址），不影响从该邻居学入的路由。典型场景：① R1 从 eBGP 邻居 R2 学到外部路由，传给 iBGP 邻居 R4 时 R4 无法通过 IGP 到达外部链路 10.0.12.0/24，在 R1 上对 R4 配 `next-hop-local`，下一跳变为 10.255.0.1，经 OSPF 可达；② RR 向客户端反射外部路由时，若客户端无法解析原始下一跳且路径设计允许，可在 RR 上对客户端配置；③ 多台出口路由器互为备份时改成本端下一跳，但本端地址必须 IGP 可达。另一种办法是把外部链路网段也通告进 IGP，让所有路由器递归到原始下一跳，但会暴露外部链路、可能把 IGP 流量吸进来，生产上一般不推荐；考试中 iBGP 下一跳不可达的标准解法就是 `next-hop-local`。

## 6. 实验：三 AS 线性 + iBGP 邻居

实验验证五件事：eBGP 加 AS 号并改下一跳、iBGP 不加 AS 号且不改下一跳、`next-hop-local` 修复 iBGP 下一跳、状态机与四种报文观察、`network` 与 `import-route` 的差异。平台为 eNSP（Enterprise Network Simulation Platform，企业网络仿真平台）中的 AR（Access Router，接入路由器）系列，命令以常见 VRP 版本为例，不同版本视图用 `?` 核对。

### 6.1 拓扑与地址规划

```
R1(AS 65001) ── 10.0.12.0/24 ── R2(AS 65002) ── 10.0.23.0/24 ── R3(AS 65003)
 │ GE0/0/1 10.0.1.1/24                                                  │ GE0/0/1 10.0.3.1/24
 │ LoopBack0 10.255.0.1/32                                              │ LoopBack0 10.255.0.3/32
 │
 │ 10.0.14.0/24（OSPF Area 0）
 │
R4(AS 65001) LoopBack0 10.255.0.4/32
```

| 设备 | AS | 接口 | 地址/掩码 | 邻居与作用 |
|---|---|---|---|---|
| R1 | 65001 | GE0/0/0 | 10.0.12.1/24 | eBGP 对 R2 |
| R1 | 65001 | GE0/0/1 | 10.0.1.1/24 | 业务网段 |
| R1 | 65001 | GE0/0/2 | 10.0.14.1/24 | 连 R4，OSPF |
| R1 | 65001 | LoopBack0 | 10.255.0.1/32 | iBGP 更新源 |
| R2 | 65002 | GE0/0/0 | 10.0.12.2/24 | eBGP 对 R1 |
| R2 | 65002 | GE0/0/1 | 10.0.23.2/24 | eBGP 对 R3 |
| R2 | 65002 | LoopBack0 | 10.255.0.2/32 | 业务网段 |
| R3 | 65003 | GE0/0/0 | 10.0.23.3/24 | eBGP 对 R2 |
| R3 | 65003 | GE0/0/1 | 10.0.3.1/24 | 业务网段 |
| R3 | 65003 | LoopBack0 | 10.255.0.3/32 | 业务网段 |
| R4 | 65001 | GE0/0/0 | 10.0.14.4/24 | 连 R1，OSPF |
| R4 | 65001 | LoopBack0 | 10.255.0.4/32 | iBGP 对 R1 |

场景对应远航贸易：R2 是运营商 A 的骨干，R3 是合作方，R1 是总部出口，R4 是总部内部的核心路由器。R1 与 R4 同在 AS 65001，跑 OSPF 让 LoopBack 互通后建 iBGP；R1—R2、R2—R3 是直连 eBGP。

### 6.2 第 1 步：配置 IGP（R1 与 R4 之间）

R1：

```
system-view
sysname R1
interface GigabitEthernet0/0/0
 ip address 10.0.12.1 24
interface GigabitEthernet0/0/1
 ip address 10.0.1.1 24
interface GigabitEthernet0/0/2
 ip address 10.0.14.1 24
interface LoopBack0
 ip address 10.255.0.1 32
quit
ospf 1 router-id 1.1.1.1
 area 0
  network 10.0.14.0 0.0.0.255
  network 10.255.0.1 0.0.0.0
 quit
quit
```

R4：

```
system-view
sysname R4
interface GigabitEthernet0/0/0
 ip address 10.0.14.4 24
interface LoopBack0
 ip address 10.255.0.4 32
quit
ospf 1 router-id 4.4.4.4
 area 0
  network 10.0.14.0 0.0.0.255
  network 10.255.0.4 0.0.0.0
 quit
quit
```

先配接口和 LoopBack，再把 10.0.14.0/24 与各自 LoopBack 宣告进 OSPF Area 0；`network` 后是反掩码，`0.0.0.255` 匹配前 24 位，`0.0.0.0` 精确匹配 /32。验证：R1 上 `display ospf peer brief` 看到 R4 为 Full，`display ip routing-table protocol ospf` 有 10.255.0.4/32，`ping 10.255.0.4` 通。R1—R2、R2—R3 直连，不需要 OSPF。

### 6.3 第 2 步：配置 R2、R3 接口地址

R2：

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
```

R3：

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
```

R2、R3 只配接口地址，暂不开 IGP。验证：R2 上 `ping 10.0.12.1`、`ping 10.0.23.3` 应通，R3 上 `ping 10.0.23.2` 应通；这里不通，后面 BGP 一定卡在 Active/Connect。

### 6.4 第 3 步：配置 BGP 邻居与路由通告

R1：

```
bgp 65001
 router-id 1.1.1.1
 peer 10.0.12.2 as-number 65002
 peer 10.255.0.4 as-number 65001
 peer 10.255.0.4 connect-interface LoopBack0
 network 10.0.1.0 255.255.255.0
quit
```

R2：

```
bgp 65002
 router-id 2.2.2.2
 peer 10.0.12.1 as-number 65001
 peer 10.0.23.3 as-number 65003
 network 10.255.0.2 255.255.255.255
quit
```

R3：

```
bgp 65003
 router-id 3.3.3.3
 peer 10.0.23.2 as-number 65002
 network 10.0.3.0 255.255.255.0
 network 10.255.0.3 255.255.255.255
quit
```

R4：

```
bgp 65001
 router-id 4.4.4.4
 peer 10.255.0.1 as-number 65001
 peer 10.255.0.1 connect-interface LoopBack0
 network 10.255.0.4 255.255.255.255
quit
```

要点：R1—R2、R2—R3 是直连 eBGP，`as-number` 填对端 AS 号，不需要 `ebgp-max-hop`；R1—R4 是 iBGP，用对端 LoopBack 建邻，两端都要 `connect-interface LoopBack0`，iBGP 默认 TTL 255 不需要多跳配置。`network` 引入的前缀在各自路由表里都已存在（直连或 LoopBack）。若版本要求在 `ipv4-family unicast` 视图配置，把 peer、network 放进该视图，逻辑不变。

### 6.5 第 4 步：验证邻居、路由和下一跳问题

在 R2 上：

```
display bgp peer
display bgp routing-table
```

预期两个邻居 10.0.12.1、10.0.23.3 的状态都是 `Established`，AS 分别为 65001、65003；BGP 表里能看到 10.0.1.0/24（从 R1 学来，`65001i`，下一跳 10.0.12.1）、10.0.3.0/24（从 R3 学来，`65003i`，下一跳 10.0.23.3）、10.255.0.3/32（`65003i`）、10.255.0.4/32（经 R1 学来，`65001i`，下一跳 10.0.12.1）以及本地 10.255.0.2/32（下一跳 0.0.0.0，Origin 为 i，Path 为空）。

在 R3 上：

```
display bgp peer
display bgp routing-table 10.0.1.0
display bgp routing-table 10.255.0.4
```

预期 10.0.1.0/24 的 Path 为 `65002 65001i`、下一跳 10.0.23.2、带 `*>`；10.255.0.4/32 也为 `65002 65001i`。R3 的 `display ip routing-table protocol bgp` 应能看到这些 BGP 路由进入 IP 路由表。

在 R4 上：

```
display bgp peer
display bgp routing-table 10.0.3.0
display ip routing-table protocol bgp
```

预期 R4 与 R1 的 iBGP 邻居为 Established；R4 的 BGP 表能看到 R1 发来的 10.0.3.0/24 等路由，但下一跳是 10.0.12.2，R4 路由表里没有 10.0.12.0/24，所以这些路由**没有 `*`、不是有效路由**，IP 路由表里查不到 10.0.3.0/24、10.255.0.3/32。R1 本地用 `network` 始发的 10.0.1.0/24 是例外：发给 iBGP 邻居时下一跳会设为本地会话地址 10.255.0.1，R4 通过 OSPF 可达，因此这条是有效的。这正是 iBGP 不改 Next_Hop 的坑。

### 6.6 第 5 步：iBGP 的 next-hop-local

在 R1 上对 iBGP 邻居配置：

```
[R1] bgp 65001
[R1-bgp] peer 10.255.0.4 next-hop-local
```

它把 R1 发给 10.255.0.4 的所有路由下一跳改为本端会话地址 10.255.0.1，只影响出方向；R4 发来的 10.255.0.4/32 下一跳本来就是 R4 LoopBack，R1 通过 OSPF 可达，无需在 R4 配反向命令。稍等后在 R4 上验证：

```
display bgp routing-table 10.0.3.0
display ip routing-table 10.0.3.0
```

预期 10.0.3.0/24 等路由的下一跳变为 10.255.0.1（10.0.1.0/24 原本就是 10.255.0.1），这些路由都带上 `*>` 并进入 IP 路由表。R2、R3 看到的 AS_Path 仍是 `65002 65001i` 一类形态——iBGP 不加 AS 号，eBGP 才在边界加。再做连通性验证：

```
[R4] ping -a 10.255.0.4 10.0.3.1
[R4] ping -a 10.255.0.4 10.255.0.3
```

预期两条 ping 都通。必须用 `-a 10.255.0.4` 指定源地址：不加 `-a` 时 R4 默认用出接口 10.0.14.4 作源，R3 路由表里没有 10.0.14.0/24（未被 BGP 通告），回包无路可走，ping 会失败。tracert 显示的也是沿途返回的 ICMP（Internet Control Message Protocol，互联网控制报文协议）差错报文，停在第一跳往往是回程路由缺失，而不是去程不通。

### 6.7 第 6 步：观察状态机与四种报文

R2 上执行 `display bgp peer`，记录 State、MsgRcvd、MsgSent、Up/Down；等一分钟后刷新，MsgRcvd、MsgSent 约各加 1，对应 60 秒一次的 Keepalive。在 R1—R2 链路用 Wireshark 过滤 `tcp.port == 179`，在 R2 用户视图执行 `reset bgp 10.0.12.1` 重建邻居（会短暂断开），观察顺序：① TCP 三次握手，目的端口 179；② 双方各发 Open（Type=1），可见 Version=4、My AS 65001/65002、Hold Time=180、BGP Identifier 1.1.1.1/2.2.2.2；③ 双方各发 Keepalive（Type=4，长度 19 字节），回到 Established；④ 重建后双方重发当前最优路由的 Update（Type=2），之后路由不变就只有约每 60 秒一次的 Keepalive；⑤ 若故意改错一端 AS 号，抓包会看到 Notification（Type=3，错误码 2、子码 2 表示 Bad Peer AS），随后 TCP 关闭回到 Idle，改回后 `reset bgp` 重连。刚复位时可能因 ConnectRetry 退避在 Idle 停留一会儿，不代表配置还有错。

### 6.8 第 7 步：network 与 import-route 对比验证

在 R1 上新增环回口和黑洞静态路由：

```
system-view
interface LoopBack1
 ip address 203.0.113.1 32
quit
ip route-static 192.0.2.0 255.255.255.0 NULL0
bgp 65001
 network 203.0.113.1 255.255.255.255
 import-route static
quit
```

203.0.113.1/32 是直连路由，用 `network` 精确引入，Origin 为 `i`；192.0.2.0/24 是静态路由，用 `import-route static` 重分发，Origin 为 `?`。在 R2 上执行 `display bgp routing-table 203.0.113.1` 和 `display bgp routing-table 192.0.2.0`，预期两条下一跳都是 10.0.12.1，AS_Path 都带 `65001`，区别在 Path/Ogn 末尾：前者 `65001i`，后者 `65001?`。若在 R1 再敲 `network 192.0.2.0 255.255.255.128`，不会多出 /25 路由也不报错，说明 `network` 只认精确掩码。验证完可撤销：

```
[R1-bgp] undo network 203.0.113.1 255.255.255.255
[R1-bgp] undo import-route static
[R1] undo ip route-static 192.0.2.0 255.255.255.0 NULL0
[R1] undo interface LoopBack1
```

### 6.9 排错清单：按现象找原因

| 现象 | 先查什么 | 常见根因与处理 |
|---|---|---|
| 没有邻居或停在 Idle | 邻居配置、去对端路由、接口是否 up | 邻居没配、地址不可达、接口 down、改错 AS 后处于退避；修复后 `reset bgp` |
| 卡在 Connect/Active 反复重连 | `ping` 对端、ACL 是否放行 179、是否配 `connect-interface`、eBGP 是否跨跳 | 对端未配或地址写错、源地址不对、未配 `ebgp-max-hop`、179 被拦 |
| 卡在 OpenSent 或刚建就回 Idle | 两端 `peer` 的 AS 号、日志或抓包里的 Notification | 对端 AS 号写错（Bad Peer AS）、Router ID 冲突、Hold Time 非法、能力协商失败 |
| 邻居 Established 但学不到路由 | 对端 `network`/`import-route`、对端 BGP 表、export 策略 | 掩码写错、前缀不存在、被 export 过滤、iBGP 水平分割不转发、AS_Path 含本地 AS 被丢 |
| BGP 表有路由但没有 `*` | 路由的下一跳、本地路由表是否有下一跳 | 下一跳不可达（典型是 iBGP 未配 `next-hop-local`）、AS_Path 含本地 AS、被 import 策略拒绝 |
| 有 `*>` 但 IP 路由表没有 | `display ip routing-table 前缀`、比较路由优先级 | 本地已有直连或更优 IGP 路由（BGP 默认 Preference 255）；不要用 BGP 传互联网段 |
| 邻居正常但 ping 不通业务 | 源地址与回程路由，用 `ping -a`；看 tracert 回包 | 回程路由缺失、源用了未通告的内部接口地址、ACL 或转发策略过滤；控制面正常不等于转发面正常 |
| 邻居频繁断开 | `display bgp peer` 的 Up/Down、抓包看 Notification/Keepalive、链路与设备负载 | 链路震荡、Hold Time 超时、路由数超 `peer route-limit`、认证变更、设备重启 |

排错时按层次推进，不要跳步：先查物理链路和地址可达，再查 TCP 179 与源地址，再查 Open 参数（AS 号、Router ID、Hold Time），然后查路由是否产生、下一跳是否可达，最后才看策略过滤和转发平面。每修一处若邻居仍停在旧状态，可先 `reset bgp` 再观察。

## 7. 考点与必背

| 等级 | 要掌握的内容 |
|---|---|
| **★★★ 必须背** | BGP 是路径向量协议、基于 TCP 179、华为默认 Preference 255；四种报文及公共头 16+2+1=19 字节、Type 1～4、长度 19～4096；六状态顺序与稳定状态 Established，Active 表示 TCP 没建起来；eBGP 与 iBGP 四个差别（AS_Path、Next_Hop、TTL 1/255、水平分割）；AS_Path 防环；`network` 精确匹配；`peer x next-hop-local`；`peer x ebgp-max-hop` |
| **★★ 会用** | `bgp <AS号>`、`router-id`、`peer x as-number y`、`peer x connect-interface LoopBack0`、`network x mask`、`import-route`；`display bgp peer`、`display bgp routing-table` 的 `*`、`>`、`i` 及 Origin `i`/`?`；AS_Path 左近右远与长度计算；BGP 表与 IP 路由表的区别；`network` 与 `import-route` 的差异；iBGP 全连接与 RR/联邦预告；排错顺序（可达性→179→AS 号→下一跳→策略） |
| **★ 了解** | EGP → BGP-1（RFC 1105）→ BGP-4（RFC 1771、RFC 4271）的历史；2 字节与 4 字节 AS 号、私有段 64512～65534 与 4200000000～4294967294；Hold Time 180 秒、Keepalive 60 秒、ConnectRetry 随版本不同；Notification 常见错误码；BGP 属性分类预告（Day 16） |

### 7.1 记忆口诀

- **「Open 谈参数，Keepalive 报平安，Update 说路由，Notification 报错散伙」**：四种报文。
- **「16 加 2 加 1，报文头 19 字节」**：Marker 16、Length 2、Type 1；Keepalive 正好 19 字节。
- **「Idle、Connect、Active、OpenSent、OpenConfirm、Established」**：六状态，只有最后一个是稳定状态。
- **「eBGP 加 AS 改下一跳，TTL 是 1；iBGP 不加不改，TTL 255」**：前三个差别。
- **「iBGP 学的不传 iBGP，全连接或找 RR」**：水平分割与解决方案。
- **「AS_Path 左近右远，含自己就丢」**：AS_Path 读法与防环。
- **「network 挑精确前缀 Origin i，import-route 重分发 Origin ?」**：两种引入方式。

:::exam 考试速记
邻居题：看到「Active」先想 TCP 没建起来（路由不可达、对端没配、179 被拦、eBGP 没开多跳、`connect-interface` 漏配）；看到「Idle」想进程启动、配置缺失或出错复位（没有 Down 状态）；看到「OpenSent 后回 Idle」先查两端 AS 号是否匹配以及是否收到 Notification；eBGP 用 LoopBack 跨跳建不起来想 `ebgp-max-hop`；iBGP 建不起来想 `connect-interface` 和 IGP 可达。路由传递题按「eBGP 加 AS 改下一跳、iBGP 不加不改、iBGP 学的不传 iBGP」逐项推；`network` 要求精确掩码、Origin 为 i，`import-route` 按协议重分发、Origin 为 ?。Next_Hop 不可达就配 `next-hop-local`。报文题记清四类报文的 Type、最小长度（29/23/21/19 字节）和公共头 19 字节。
:::

### 7.2 高频易错点清单

| <span class="mark-bad">常见误解</span> | <span class="mark-good">正确理解</span> |
|---|---|
| BGP 状态 Active 表示邻居正常活跃；Idle 是另一种 Down 状态 | Active 表示 TCP 连接失败或正在重试；BGP 没有 Down 状态，Idle 是起点和复位后的状态；稳定状态是 Established |
| BGP 直接跑在 IP 上（协议号 89）或跑在 UDP（User Datagram Protocol，用户数据报协议）上 | BGP 基于 TCP 179（IP 协议号 89 是 OSPF）；建邻前双方地址必须 IP 可达且 TCP 179 能通 |
| eBGP 和 iBGP 报文格式不同，Keepalive 里带着保活时间 | 报文格式相同；Keepalive 只有 19 字节公共头，保持时间在 Open 里协商，发送周期默认是 Hold Time 的 1/3 |
| iBGP 发送路由时也会在 AS_Path 前加本地 AS 号 | iBGP 不加 AS 号，只有 eBGP 才加；iBGP 从 iBGP 邻居学到的路由也不再传给其他 iBGP 邻居 |
| iBGP 之间不能传递任何路由 | 本机发起、从 eBGP 学到的路由可以传给 iBGP；只是从 iBGP 学到的不再传给其他 iBGP |
| eBGP 默认可以跨多跳建邻居 | eBGP 报文 TTL 默认 1，跨设备要配 `ebgp-max-hop`，用 LoopBack 建邻还要配 `connect-interface` |
| `network 10.0.1.0 24` 能把 10.0.1.0/25 的明细引入；写错会报错 | `network` 要求路由表里有掩码完全一致的前缀，/25 不匹配 /24 且不报错；`import-route` 才按协议重分发并显示 Origin `?` |
| BGP 表里的路由都能转发；`next-hop-local` 两边都要配 | 只有带 `*` 且带 `>` 的最优有效路由才进 IP 路由表；`next-hop-local` 只控制本端发向指定邻居的下一跳，不是双向开关 |

## 8. 自测题（3 题） {#quiz}

**1.【单选】** R1（AS 65001）与 R2（AS 65002）建立 eBGP 邻居，R2 与 R3（AS 65003）建立 eBGP 邻居。R1 用 `network` 通告了 10.0.1.0/24，R3 从 R2 收到的这条路由，其 AS_Path 和 Next_Hop 分别是：

A. AS_Path `65001 65002`，Next_Hop 10.0.12.1  
B. AS_Path `65002 65001`，Next_Hop 10.0.23.2  
C. AS_Path `65002 65001`，Next_Hop 10.0.12.1  
D. AS_Path `65001`，Next_Hop 10.0.23.2

**2.【单选】** 关于 eBGP 与 iBGP 的差别，下列说法正确的是：

A. eBGP 发送路由时在 AS_Path 前加本地 AS 号；iBGP 不加，且 iBGP 默认不修改 Next_Hop  
B. iBGP 发送路由时在 AS_Path 前加本地 AS 号；eBGP 不加  
C. eBGP 默认 TTL 为 255，iBGP 默认 TTL 为 1  
D. 从 iBGP 邻居学到的路由可以继续通告给其他 iBGP 邻居

**3.【多选】** 关于 BGP 邻居建立与路由有效性，下列说法正确的有：

A. BGP 使用 TCP 179 端口，邻居建立前双方地址必须 IP 可达  
B. 邻居停留在 Active 状态，可能是对端地址不可达、对端未配置该邻居或 eBGP 未配置 `ebgp-max-hop`  
C. `peer x next-hop-local` 用于把发给该邻居的路由的 Next_Hop 改为本端地址  
D. 一条 BGP 路由要有效，Next_Hop 必须在本地路由表中可达，且 AS_Path 中不能包含本地 AS 号

## 自测题答案与解析 {#quiz-answers}

**1. 答案：B。** R1 发给 R2 时 AS_Path 加 65001，Next_Hop 改为 R1 接口 10.0.12.1；R2 发给 R3 时在最前面加自己的 AS 号 65002，AS_Path 变成 `65002 65001`，Next_Hop 改为 R2 的接口 10.0.23.2。A 把 AS_Path 顺序写反且下一跳没改；C 的下一跳没有改；D 少了 65002。

**2. 答案：A。** eBGP 加本地 AS 号，iBGP 不加，iBGP 默认不改 Next_Hop，A 正确。B 把 AS_Path 行为说反了；C 把 TTL 默认值说反（eBGP 默认 1、iBGP 默认 255）；D 违反 iBGP 水平分割，从 iBGP 学到的路由不再传给其他 iBGP 邻居。

**3. 答案：A、B、C、D。** A 正确：BGP 基于 TCP 179，地址不可达就建不起邻居；B 正确：Active 表示 TCP 未建立或正在重试，原因包括地址不可达、对端未配、TTL 不足等；C 正确：`next-hop-local` 把发给该邻居的路由的 Next_Hop 改为本端地址，常用于 iBGP 邻居；D 正确：Next_Hop 可达且 AS_Path 无本地 AS 号是路由有效的基本条件。

---

**下一章预告**：Day 16 讲 BGP 属性：Origin、AS_Path、Next_Hop、Local_Pref、MED、Community 等，以及公认必遵、公认自决、可选传递、可选非传递四大类怎么分。今天先把「AS_Path 左近右远、eBGP 加 iBGP 不加、Next_Hop 可达才有效、`network` 精确匹配与 `import-route` 重分发的区别」记牢，明天这些属性会成为选路的主角。
