# Day 22 · 组播基础 {#day-22}

<p class="chapter-sub">IGMP = Internet Group Management Protocol（互联网组管理协议）<br/>PIM = Protocol Independent Multicast（协议无关组播）<br/>PIM-DM = Protocol Independent Multicast Dense Mode（协议无关组播密集模式）<br/>PIM-SM = Protocol Independent Multicast Sparse Mode（协议无关组播稀疏模式）<br/>RP = Rendezvous Point（汇聚点）<br/>RPF = Reverse Path Forwarding（逆向路径转发）<br/>BSR = Bootstrap Router（引导路由器）<br/>RPT = Rendezvous Point Tree（汇聚点树）<br/>SPT = Shortest Path Tree（最短路径树）<br/>MSDP = Multicast Source Discovery Protocol（组播源发现协议）</p>

:::key 一句话记住
组播是「一对多」：源只发一份，网络在分叉处复制。IPv4（Internet Protocol version 4，互联网协议第 4 版）组播地址是 **224.0.0.0～239.255.255.255**（D 类），映射到组播 MAC（Media Access Control，介质访问控制）时取 **01-00-5E 加低 23 位**，32 个组播地址共用一个 MAC。主机用 **IGMP** 告诉网关「加入哪个组」，路由器之间用 **PIM** 建树：**PIM-DM 先泛洪再剪枝**，**PIM-SM 先找 RP 按需建树**；转发前必须过 **RPF 检查**——入接口必须是去往源（或 RP）的单播出接口，否则丢弃。
:::

:::note 范围提示
Day 22 开启第 4 周「广域与进阶」，对应 H12-821（Core，核心方向）的组播部分。考试集中在：地址范围与 MAC 映射、IGMP 三版本与计时器、PIM-DM 与 PIM-SM 流程、RPF、RP 与 BSR 选举；Anycast RP 与 MSDP 属于扩展了解。eNSP（Enterprise Network Simulation Platform，企业网络仿真平台）里数据面转发不完整，今天以看懂状态和表项为主，Day 23 进入 MPLS（Multiprotocol Label Switching，多协议标签交换）。
:::

## 0. 今天要解决什么问题

远航贸易开全员视频会议：总部 500 人、三个分公司各 50 人同看一个 4 Mbit/s 直播流。如果用**单播**，服务器要为每个观众发一份，总部出口要扛 500 份、约 2 Gbit/s；如果用**广播**，全公司几千台没在看直播的终端也会被迫收下这些流量，终端也被打扰。

**组播**（Multicast）是第三种方式：服务器只往一个「组地址」发一份流，路由器在分叉处按需复制，只有加入了该组的接收者才会收到。接收者侧用 IGMP 告诉本地路由器「加入哪个组」，路由器之间用 PIM 决定组播流沿哪棵树走。今天回答四个问题：

1. 组播地址范围与保留地址是什么？为什么 32 个组播地址共用一个 MAC？
2. IGMP 三个版本各增加了什么，报文和计时器怎么工作？
3. PIM-DM 与 PIM-SM 有什么区别？为什么必须做 RPF 检查？
4. 多台路由器时 RP 怎么发现、怎么备份？Anycast RP 与 MSDP 解决什么？

## 1. 来历：从 Deering 的论文到 PIM-SM

1988 年，斯坦福大学的 Steve Deering 在博士论文里提出 IP（Internet Protocol，互联网协议）组播构想：给一组接收者分配一个组地址，源只发一份，网络复制。1989 年 **RFC**（Request for Comments，请求评议文档）**1112** 定义了 IP 组播和 **IGMPv1**，把 224.0.0.0/4 划为组播地址。

1997 年 **RFC 2236** 发布 **IGMPv2**，增加 Leave Group 和查询器选举；2002 年 **RFC 3376** 发布 **IGMPv3**，支持 **SSM**（Source-Specific Multicast，指定源组播），主机可以只接收来自源 S 的组 G。

组播路由协议最初有 DVMRP（Distance Vector Multicast Routing Protocol，距离向量组播路由协议）、基于 OSPF（Open Shortest Path First，开放最短路径优先）的 MOSPF（Multicast Open Shortest Path First，组播开放最短路径优先）等。1997 年 IETF（Internet Engineering Task Force，互联网工程任务组）成立 IDMR（Inter-Domain Multicast Routing，域间组播路由）工作组，1998 年前后推出 **PIM**（Protocol Independent Multicast，协议无关组播）：它只看单播路由表做接口判断。PIM 有两个主要模式：

- **PIM-DM**（Dense Mode，密集模式，RFC 3973，2005 年）：假设接收者密集，先泛洪再剪枝；
- **PIM-SM**（Sparse Mode，稀疏模式，RFC 2362，1998 年；RFC 4601，2006 年修订）：假设接收者稀疏，用 RP 按需建树，是今天的主流。

跨域和可靠性需求带来 MSDP（Multicast Source Discovery Protocol，组播源发现协议，RFC 3618，2003 年）与 Anycast RP（Anycast Rendezvous Point，任播汇聚点，RFC 4610，2006 年）：前者在 RP 之间传递活跃源信息，后者让多台 RP 共享一个地址做冗余。「协议无关」指 PIM 不绑定 OSPF 或 IS-IS（Intermediate System to Intermediate System，中间系统到中间系统），只看单播路由表。

## 2. 术语逐个讲

这一章的术语按「地址与主机侧」「路由器侧」「汇聚点与域间扩展」三组记，共 12 张卡。

### 2.1 地址与主机侧协议

:::term 组播地址 | Multicast Address（组播地址）
IPv4 的 D 类地址，范围 **224.0.0.0～239.255.255.255**（224.0.0.0/4）。224.0.0.0/24 是本地链路控制地址，不转发；232.0.0.0/8 留给 SSM；239.0.0.0/8 是企业可自由规划的组播私网地址。
:::

:::term MAC | Media Access Control（介质访问控制）
以太网网卡识别帧归属的地址。IPv4 组播映射时固定前缀 **01-00-5E** 加组播地址低 23 位；28 位组标识只取 23 位，所以 **32 个组播地址共用一个组播 MAC**。加入组时网卡把该 MAC 写进过滤表，最终由 IP 层按完整组地址过滤。
:::

:::term IGMP | Internet Group Management Protocol（互联网组管理协议）
主机与本地组播路由器之间的协议，IP 协议号 2，TTL（Time To Live，生存时间）=1。主机用 Membership Report 加入组，路由器周期发 Query；IGMPv2 增加 Leave Group 和查询器选举；IGMPv3 支持带源列表的 Report 和 Include/Exclude 过滤。组播源不需要运行 IGMP，只有接收者需要加入组。
:::

:::term IGMP Snooping | Internet Group Management Protocol Snooping（互联网组管理协议侦听）
二层交换机侦听 IGMP 报文，维护「组地址 → 端口」表，只向有接收者的端口转发组播帧，避免在 VLAN（Virtual Local Area Network，虚拟局域网）内泛洪；华为交换机用 `igmp-snooping enable` 开启。它只优化二层转发，不能代替路由器上的 IGMP 和 PIM。
:::

### 2.2 路由器侧协议

:::term PIM | Protocol Independent Multicast（协议无关组播）
路由器之间的组播路由协议，封装在 IP 中（协议号 103），邻居通过 224.0.0.13 的 Hello 发现。「协议无关」指它不自己算拓扑、不绑定单播路由协议，而是用现成单播路由表（OSPF、IS-IS 或静态路由）做 RPF 检查和选路。
:::

:::term RPF | Reverse Path Forwarding（逆向路径转发）
组播转发的准入检查：收到组播包时，查单播路由表去往源 S 的出接口，入接口等于该接口才转发，否则丢弃；`(*,G)` 的检查对象是 RP。RPF 只是入口校验，不代表原路返回，出口由组播路由表决定。
:::

:::term PIM-DM | Protocol Independent Multicast Dense Mode（协议无关组播密集模式）
「推」模式：假设每个网段都有接收者。源发包后第一跳路由器从所有 PIM 接口泛洪，没有接收者的分支回 Prune 剪枝；剪枝定时器超时后重新泛洪试探，新接收者出现时可用 Graft 恢复。表项是 `(S,G)`，同网段多台路由器重复转发时用 Assert 选唯一转发者。
:::

:::term PIM-SM | Protocol Independent Multicast Sparse Mode（协议无关组播稀疏模式）
「拉」模式：假设接收者稀疏。接收侧 DR（Designated Router，指定路由器）先向 RP 发 Join 建立 `(*,G)` 共享树 RPT（Rendezvous Point Tree，汇聚点树），源侧 DR 用 Register 把流量单播注册给 RP，RP 再向源发 `(S,G)` Join 建 SPT（Shortest Path Tree，最短路径树）；之后接收侧可向源发起 `(S,G)` Join 并剪掉 RPT 分支。
:::

### 2.3 汇聚点与域间扩展

:::term RP | Rendezvous Point（汇聚点）
PIM-SM 中源侧和接收者侧约定的汇合点：接收者先向 RP 建共享树，源侧先把流量注册到 RP。RP 可以静态指定（每台路由器配 `static-rp`），也可以由 BSR 动态选出；一个 RP 可服务多个组。
:::

:::term BSR | Bootstrap Router（引导路由器）
PIM-SM 里收集并分发 RP 信息的角色。C-BSR（Candidate Bootstrap Router，候选引导路由器）先选出 BSR，BSR 再把 C-RP（Candidate Rendezvous Point，候选汇聚点）信息泛洪给所有 PIM 路由器。BSR 选举优先级大者优、相同比 IP 大者优；C-RP 选举优先级小者优、相同比哈希大者优。
:::

:::term MSDP | Multicast Source Discovery Protocol（组播源发现协议）
在 RP 之间同步「哪个源正在向哪个组发流」的协议，运行在 TCP（Transmission Control Protocol，传输控制协议）639 端口，报文叫 SA（Source-Active，源活跃）消息。用于跨自治系统组播和 Anycast RP，只传控制信息。
:::

:::term Anycast RP | Anycast Rendezvous Point（任播汇聚点）
多台 RP 共用一个任播地址（通常在 LoopBack0）并由 IGP（Interior Gateway Protocol，内部网关协议）通告，接收者按单播路由找最近的 RP；每台 RP 另配唯一地址建立 MSDP 邻居。源注册到哪台 RP，那台 RP 就通过 MSDP 把源信息告诉其他 RP，其他 RP 下的接收者也能向源建树。
:::

## 3. 核心机制一：组播地址、保留范围与 MAC 映射

### 3.1 地址范围与保留地址

IPv4 组播地址占 D 类空间 224.0.0.0～239.255.255.255，即 224.0.0.0/4；首字节高 4 位固定 1110，剩下 28 位都是组标识，不再划分网络号和主机号。240.0.0.0/4 是保留的 E 类空间。

| 范围 | 类别或用途 | 要点与例子 |
|---|---|---|
| 224.0.0.0/24 | 本地链路控制 | 只在本地链路有效，路由器不转发；224.0.0.1 所有主机、224.0.0.2 所有路由器、224.0.0.5/224.0.0.6 OSPF、224.0.0.9 RIPv2（Routing Information Protocol version 2，路由信息协议第 2 版）、224.0.0.13 PIM、224.0.0.22 IGMPv3 |
| 224.0.1.0/24 | 互联网范围控制 | 供跨网段协议使用，如 NTP（Network Time Protocol，网络时间协议）224.0.1.1；普通业务不要占用 |
| 232.0.0.0/8 | SSM 默认范围 | 与 IGMPv3 配合，接收者指定源 S 和组 G，建立 `(S,G)` 通道，不需要 RP |
| 233.0.0.0/8 | GLOP 地址 | 按 16 位 AS（Autonomous System，自治系统）号分配，形如 `233.a.b.0/24`；私有 AS 65001（十六进制 FDE9）对应 `233.253.233.0/24`。已不再推荐新分配，了解即可 |
| 239.0.0.0/8 | 管理范围地址 | 类似组播的私有地址，企业可在内部自由规划（如 239.1.1.1），默认不跨管理域；远航贸易的直播组就用它 |

224.0.0.0/24 是协议保留的控制段，普通业务优先在 239.0.0.0/8 中规划。组播地址只标识组；组播源只管向组地址发包，不需要运行 IGMP，只有接收者需要加入组。

### 3.2 组播 IP 到组播 MAC 的映射

组播 MAC 的前 24 位固定为 `01-00-5E`，第 25 位固定为 0，低 23 位直接取组播地址的低 23 位：

```
组播 MAC = 01-00-5E + 0 + 组播地址低 23 位
239.1.1.1   → 01-00-5E-01-01-01
239.1.2.1   → 01-00-5E-01-02-01
224.1.1.1   → 01-00-5E-01-01-01   （与 239.1.1.1 重叠）
224.0.0.5   → 01-00-5E-00-00-05
224.0.0.13  → 01-00-5E-00-00-0D
224.0.0.22  → 01-00-5E-00-00-16
```

28 位组标识映射时丢掉高 5 位（首字节低 4 位加第二字节最高 1 位），只保留低 23 位，因此 2 的 5 次方等于 **32 个组地址共用一个 MAC**。例如固定第二字节低 7 位为 1、后两字节为 1.1，首字节取 224～239 的 16 个值，第二字节取 1 或 129，得到的 32 个地址（如 224.1.1.1、239.1.1.1、224.129.1.1）全部映射为 `01-00-5E-01-01-01`。

### 3.3 网卡为什么还要看 IP 地址

网卡在物理层能收到链路上所有信号，但 MAC 层按目的 MAC 过滤：只有本机单播、广播或已加入的组播 MAC 才把帧交给协议栈。加入组 G 时，协议栈把 G 映射出的组播 MAC 写进网卡过滤表，所以同一 MAC 对应的另外 31 个地址的帧也会被收下；IP 层再检查完整组地址，不是本机加入的就丢弃，这就是 32:1 重叠不会「串台」的原因。

## 4. 核心机制二：IGMP 三个版本、报文与计时器

组播地址解决「往哪发」，IGMP 解决「这个网段有没有人要看」。IGMP 报文封装在 IP 中（协议号 2），TTL 为 1，路由器不会转发到其他网段。

### 4.1 报文类型与目的地址

| 报文 | 版本 | 类型值 | 目的地址 | 作用 |
|---|---|---|---|---|
| General Query（普遍查询） | v1/v2/v3 | 0x11 | 224.0.0.1 | 周期查询本网段有哪些组有接收者 |
| Group-Specific Query（特定组查询） | v2/v3 | 0x11 | 组地址 G | 收到 Leave 后确认组 G 是否还有别的成员 |
| Group-and-Source-Specific Query | v3 | 0x11 | 组地址 G | 带源列表，查询是否还需要某些源 |
| Membership Report | v1/v2/v3 | 0x12 / 0x16 / 0x22 | 组地址 G（v1/v2）、224.0.0.22（v3） | 主机加入组、续约或报告源过滤状态 |
| Leave Group | v2 | 0x17 | 224.0.0.2 | 主机主动离开组，查询器随后发特定组查询确认 |

IGMPv3 不再单独用 Leave Group 表示离开，而是通过 Report 中组记录的过滤模式变化或 BLOCK 记录表达「不再接收某个源或整个组」。

### 4.2 三个版本对比与计时器

| 项目 | IGMPv1 | IGMPv2 | IGMPv3 |
|---|---|---|---|
| 标准 | RFC 1112（1989） | RFC 2236（1997） | RFC 3376（2002） |
| 加入与续约 | Report（0x12） | Report（0x16） | Report（0x22），带源列表和 Include/Exclude 过滤模式 |
| 离开 | 没有 Leave，靠超时退出 | Leave Group（0x17）加特定组查询 | 用带 BLOCK 或模式变化的 Report 表达，可针对源 |
| 查询器 | 通常由 DR 充当，没有独立选举 | 同网段选举，IP 地址小者优 | 同网段选举，IP 地址小者优 |
| 源控制 | 不支持 | 不支持 | 支持指定源（SSM）和源过滤 |

计时器默认值要注意 RFC 与华为设备的差别：

- **普遍查询间隔**：RFC 2236 默认 125 秒；华为 VRP（Versatile Routing Platform，通用路由平台）的 `igmp timer query` 默认 60 秒，`display igmp interface` 看到 60 秒是设备默认值。
- **查询响应上限**：默认 10 秒。主机在 0～10 秒内随机选时间回 Report；听到同组其他主机已回就抑制自己的回复。
- **健壮系数**：默认 2，成员超时由查询间隔、响应上限和健壮系数决定；RFC 默认下约 260 秒，华为 60 秒查询间隔下会缩短。
- **特定组查询**：收到 Leave 后查询器发 Group-Specific Query；华为最后成员查询默认间隔 1 秒、健壮系数 2，连续两次没有 Report 就删除组状态，所以 v2 离开延迟约 2 秒，v1 要等约 3 分钟。
- **查询器选举**：IGMPv2/v3 选同网段 IP 地址最小的路由器做查询器，其他路由器启动 Other Querier Present 定时器并停止发 Query；故障后超时重选。

IGMPv3 的 Report 可带多个组记录，每条记录有过滤模式（Include 只接收列表中的源，Exclude 除列表外都接收）和源列表；SSM 场景下主机以 `(S,G)` 形式加入 232.0.0.0/8 的组。IGMPv3 向下兼容 v1/v2：路由器能处理旧版 Report，网段有旧主机时发低版本 Query，旧查询器存在时 v3 主机也退回旧报文。

### 4.3 二层优化：IGMP Snooping

没有 IGMP Snooping 时，二层交换机把组播帧当未知广播在 VLAN 内泛洪，所有端口都收到一份，终端网卡再按 MAC 过滤。开启后交换机侦听 Report/Leave 和 Query，记录「端口 → 组」映射，只向成员端口和连接组播路由器的端口转发。它不能代替路由器上的 IGMP 和 PIM；开启后如果主机没有真正发出 IGMP Report（例如只配了静态组），交换机也不会转发给该端口。

## 5. 核心机制三：PIM-DM、PIM-SM 与 RPF

### 5.1 PIM 邻居与 DR

PIM 路由器通过 Hello 建立邻居：Hello 直接封装在 IP 中（协议号 103），目的地址 224.0.0.13，TTL=1，只在直连链路有效。华为设备 Hello 默认 30 秒一次，105 秒收不到就认为邻居消失，`display pim neighbor` 的 Expires 是剩余保持时间。多路访问网段上还要选 DR（Designated Router，指定路由器）：接口优先级大者优（默认 1），相同比 IP 地址大者优；PIM-SM 中 DR 代表网段发 Join/Register 并跟踪成员。

### 5.2 PIM-DM：先泛洪，再剪枝

1. 源发包，第一跳路由器从除源接口外的所有 PIM-DM 接口泛洪；
2. 下游做 RPF 检查：入接口必须是去往源的单播出接口，否则丢弃；
3. 通过检查的包继续向下游泛洪；末端没有接收者的路由器通过 IGMP 知道下面没人要这个组，回 Prune，上游把该接口从出接口列表剪掉；
4. 剪枝定时器（默认约 3 分钟，以设备版本为准）超时后重新泛洪试探；新接收者可主动发 Graft 恢复，收到 Graft Ack 后不必等定时器；
5. 同一网段多台路由器都转发同一个流时用 Assert 选出唯一转发者：比较去往源（`(*,G)` 时去往 RP）的单播路由优劣，胜者转发，败者停止向该网段转发。

PIM-DM 配置简单（接口下 `pim dm`），没有 RP 和 RPT，但周期性泛洪会打扰没有接收者的分支，只适合接收者密集的小网络。

### 5.3 PIM-SM：RP、RPT、Register 与 SPT 切换

**接收者侧：建 `(*,G)` 共享树。** 接收者通过 IGMP 加入组 G，接收侧 DR 查 `display pim rp-info` 得到 RP，对 RP 做 RPF 检查后逐跳向 RP 发 Join（`(*,G)`）。沿途路由器生成 `(*,G)`：上游指 RP、下游指接收者，树根是 RP，叫 **RPT**（Rendezvous Point Tree，汇聚点树）。

**源侧：Register 注册。** 源向 G 发包时，源侧 DR 若还没有到 RP 的转发路径，就把原始组播报文封装在 **Register** 里，外层用单播 IP 头直接发给 RP。RP 解封装：有 `(*,G)` 下游就沿 RPT 转发；没有接收者或已能直接收流，就回 **Register-Stop** 让源侧 DR 停止封装。同时 RP 知道源 S，向源发 `(S,G)` Join 建立源到 RP 的 **SPT**（Shortest Path Tree，最短路径树）；SPT 建好后源侧 DR 直接沿 SPT 向 RP 发包。

**接收侧：RPT 切到 SPT。** 接收侧 DR 沿 RPT 收到数据后看到源地址 S，满足条件时（华为默认收到第一个组播数据报文即切换，可用 `spt-switch-threshold` 调整）向源发 `(S,G)` Join 建立 SPT；SPT 建好后向 RP 发 `(*,G)` Prune，把自己从 RPT 剪掉。最后一个接收者离开后，DR 向上游发 `(S,G)` Prune，表项超时老化。

| 表项 | 含义 | 根与 RPF 检查对象 | 产生时机 | 特点 |
|---|---|---|---|---|
| `(*,G)` | 共享树 RPT | 根是 RP；RPF 检查去往 RP 的单播路由出接口 | 接收者加入组、源未知时 | 所有源共享一棵树，状态少，路径可能不是最优 |
| `(S,G)` | 最短路径树 SPT | 根是源 S；RPF 检查去往 S 的单播路由出接口 | 源侧 Register、RP 向源建树、接收侧切换 | 源到接收者的最短路，路径优，条目随源数量增加 |

切换过程中 `(*,G)` 与 `(S,G)` 短暂共存是正常现象，RP 上还可能为其他接收者保留 `(*,G)`。

| 对比项 | PIM-DM | PIM-SM |
|---|---|---|
| 基本假设 | 接收者密集，几乎所有分支都需要流量 | 接收者稀疏，大多数分支不需要流量 |
| 核心机制 | 泛洪、剪枝、Graft、Assert | RP、RPT、Register、SPT 切换 |
| 表项 | 主要是 `(S,G)` | `(*,G)` 与 `(S,G)` 共存 |
| 首包路径 | 从源泛洪到所有 PIM 接口 | 源 DR 用 Register 送到 RP，再沿 RPT 下发 |
| 额外协议 | 不需要 RP 与 BSR | 需要 RP，可由静态配置或 BSR 发现 |
| 流量代价 | 周期性泛洪试探，浪费带宽 | 按需建树，初期共享树可能绕行 |
| 典型场景 | 小型、接收者密集的园区网 | 企业骨干、运营商、跨域组播 |

### 5.4 RPF 检查：规则、失败场景与排查

单播转发看目的地址，但组播包的目的地址只是一个组，路由器不能靠它决定上游。PIM 逆向看源：对 `(S,G)` 查去往源 S 的单播路由出接口，对 `(*,G)` 查去往 RP 的单播路由出接口，作为 RPF 接口；入接口必须等于 RPF 接口，否则丢弃；没有去往 S 或 RP 的路由也无法通过检查。

RPF 只决定「入口是否合法」，不决定「从哪些口发出」；通过检查后按组播路由表的下游列表转发。这保证组播树是以源或 RP 为根的无环树；没有 RPF 检查，组播包可能在路由器之间绕圈形成环路。

| 失败场景 | 典型现象 | 排查与处理 |
|---|---|---|
| 源或 RP 地址没有单播路由 | `(*,G)` 的 Upstream interface 为 `NULL`，Flag 出现 `NIIF`（No Incoming Interface Found，找不到入接口） | 查 `display ip routing-table` 和 OSPF 宣告；常见原因是 LoopBack0 的 `/32` 没被 `network` 匹配，或 RP 的 LoopBack 没开 PIM |
| 单播路由出接口与实际入接口不一致（含非对称路由、等价多路径、默认或汇总路由） | 单播能 ping 通，组播表项建不起来或流量被静默丢弃；默认路由可能把源指错方向 | 用 `display multicast rpf-info S` 看 RPF 接口和邻居；为源网段配置更具体的单播路由，必要时配置静态 RPF 路由（命令用 `?` 查看） |
| RPF 通过但没有下游 | 表项存在，Downstream 为空或很快过期；`(*,G)` 也可能误查源地址导致失败 | 确认 `(*,G)` 查的是去往 RP 的接口；查下游接口是否开 PIM、是否收到 IGMP Report、是否被 Prune |

排查时先确认源和 RP 的单播路由，再看 RPF 接口与邻居，最后看 PIM 表项。

## 6. 核心机制四：RP、BSR、Anycast RP 与 MSDP

### 6.1 三种 RP 部署方式对比

| 方式 | 配置位置 | 优点 | 代价与适用场景 |
|---|---|---|---|
| 静态 RP | 每台路由器 PIM 视图 `static-rp 10.255.0.2` | 直观，不依赖 BSR 选举 | 换 RP 要逐台改；适合小网络或实验 |
| BSR 动态 | 候选 RP 配 `c-rp`，候选 BSR 配 `c-bsr` | RP 变更自动通告，无需逐台改；支持多组与多候选 | 依赖单播可达和 PIM 邻居；企业网主流 |
| Anycast RP 加 MSDP | 多台 RP 共享任播地址，各用唯一地址建 MSDP 邻居 | RP 冗余、负载分担，接收者可走近的 RP | 配置较复杂；可靠性要求高或跨域 |

`static-rp` 是「每台路由器都被告知 RP 在哪」，`c-rp` 是「RP 候选者报名」，`c-bsr` 是「候选 BSR 报名发通告」。BSR 方案只在候选者上配置，其他路由器听 Bootstrap 泛洪即可，RP 变更不用逐台改。

### 6.2 BSR 与 RP 的选举规则

1. **C-BSR 选举 BSR**：优先级**数值大者优**（默认 0），相同比 IP 地址，**大者优**。BSR 周期发送 Bootstrap 报文，携带所有 C-RP 信息和 Holdtime，逐跳经 PIM 接口泛洪。
2. **C-RP 选举**：C-RP 可通告服务的组范围（用 ACL（Access Control List，访问控制列表）限定，默认所有组）。同一组有多个候选 RP 时，先比组范围精确度（更具体者优），再比 C-RP 优先级（**数值小者优**，默认 0），相同则对组地址做哈希（**大者优**），再相同比地址。

因此 `display pim rp-info` 里的 RP 是多台 C-RP 按上述规则逐组算出来的；BSR 只发 RP 信息，不转发组播数据。

### 6.3 Anycast RP 与 MSDP：RP 冗余怎么实现

单台 RP 有两个问题：故障会导致新接收者无法加入；所有源和接收者向它汇聚，路径可能绕远。Anycast RP 让多台 RP 共用一个任播地址，例如 R2 和 R4 的 LoopBack0 都配 10.255.0.2 并由 IGP 通告，路由器按单播路由找最近的 RP，源注册和接收者 Join 都发给这个地址。

如果源注册到 R2、接收者挂在 R4 管理的 RP 上，R4 并不知道这个源。解决办法是每台 RP 另配唯一 LoopBack 地址（如 10.255.0.22、10.255.0.23），建立 MSDP 邻居：

1. R2 收到源 S 的 Register 后知道 S 在向 G 发流；
2. R2 通过 MSDP 向 R4 发 SA 报文，携带源 S、组 G 和 RP 地址；
3. R4 检查 SA 来源是否合法（MSDP 的 RPF 检查），通过且本地有接收者时就向 S 发 `(S,G)` Join，建立 SPT 拉流；
4. 两台 RP 各自服务本地接收者，并通过 MSDP 保持源信息一致。

MSDP 用 TCP 639 建邻居，SA 是控制报文，不承载组播数据；也用于跨域组播，让不同自治系统的 PIM-SM 域共享源信息。记住「Anycast RP 共享地址、MSDP 用唯一地址建邻居、SA 同步 (S,G)」。

## 7. 实验：PIM-SM 全流程观察

本实验在 eNSP 中完成，命令以华为 VRP 常见版本为例，不同版本的表项列名或参数可能略有差异，可用 `?` 核对。`GE0/0/0` 是 GigabitEthernet0/0/0（千兆以太网接口 0/0/0）的简写，`Lo0` 是 LoopBack0（环回接口 0）的简写。

### 7.1 拓扑与地址规划

```
         组播源 10.255.0.1
                 │（用 LoopBack0 模拟）
R1（源侧 DR）── 10.0.12.0/24 ── R2（RP / BSR）── 10.0.23.0/24 ── R3（接收侧 DR）── 10.0.3.0/24 ── 主机
Lo0 10.255.0.1/32              Lo0 10.255.0.2/32                 Lo0 10.255.0.3/32            10.0.3.10/24
```

| 设备 | 接口 | 地址/掩码 | 角色 |
|---|---|---|---|
| R1 | GE0/0/0 | 10.0.12.1/24 | 源侧 DR |
| R1 | LoopBack0 | 10.255.0.1/32 | 组播源地址 |
| R2 | GE0/0/0 | 10.0.12.2/24 | 连接 R1 |
| R2 | GE0/0/1 | 10.0.23.2/24 | 连接 R3 |
| R2 | LoopBack0 | 10.255.0.2/32 | RP、BSR 地址 |
| R3 | GE0/0/0 | 10.0.23.3/24 | 连接 R2 |
| R3 | GE0/0/1 | 10.0.3.1/24 | 接收者接口 |
| R3 | LoopBack0 | 10.255.0.3/32 | 路由标识 |
| 主机 | — | 10.0.3.10/24，网关 10.0.3.1 | 观看终端 |

远航贸易总部用 R1 的 LoopBack0 10.255.0.1 模拟直播源，向组 239.1.1.1 发流，PC1（Personal Computer，个人计算机）接在 R3 的 GE0/0/1 下观看。eNSP 的 PC 不发 IGMP Report，所以 R3 在 GE0/0/1 上用 `igmp static-group 239.1.1.1` 模拟成员；真实网络中由 PC1 播放软件发 IGMP Report，源侧不需要 IGMP。实验验证 PIM 邻居、RP/BSR 选举、`(*,G)` 加入、Register 与 `(S,G)`、RPF 检查。

### 7.2 命令对照表

| 命令 | 作用 | 视图 |
|---|---|---|
| `multicast routing-enable` | 全局开启组播路由 | 系统视图 |
| `pim` | 进入 PIM 视图 | 系统视图 |
| `c-bsr LoopBack0` | LoopBack0 地址作候选 BSR | PIM 视图 |
| `c-rp LoopBack0` | LoopBack0 地址作候选 RP | PIM 视图 |
| `static-rp 10.255.0.2` | 静态指定 RP（与 BSR 二选一） | PIM 视图 |
| `pim sm` | 接口开启 PIM-SM | 接口视图 |
| `igmp enable` | 接口开启 IGMP | 接口视图 |
| `igmp static-group 239.1.1.1` | 模拟成员加入组 239.1.1.1 | 接口视图 |
| `display pim neighbor` | 查看 PIM 邻居 | 任意视图 |
| `display pim interface` | 查看接口 PIM 状态与 DR | 任意视图 |
| `display pim rp-info` | 查看 RP 信息 | 任意视图 |
| `display pim bsr-info` | 查看 BSR 与 C-RP 信息 | 任意视图 |
| `display pim routing-table` | 查看 PIM 组播路由表 | 任意视图 |
| `display igmp interface` | 查看接口 IGMP 参数与查询器 | 任意视图 |
| `display igmp group` | 查看 IGMP 组成员 | 任意视图 |
| `display multicast rpf-info 10.255.0.1` | 查看去往某地址的 RPF 接口与邻居 | 任意视图 |

### 7.3 第 1 步：配置接口地址与 OSPF

**R1：**

```
system-view
sysname R1
interface GigabitEthernet0/0/0
 ip address 10.0.12.1 24
interface LoopBack0
 ip address 10.255.0.1 32
ospf 1
 area 0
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
interface GigabitEthernet0/0/1
 ip address 10.0.3.1 24
interface LoopBack0
 ip address 10.255.0.3 32
ospf 1
 area 0
  network 10.0.23.0 0.0.0.255
  network 10.0.3.0 0.0.0.255
  network 10.255.0.3 0.0.0.0
```

`network 网段 反掩码` 圈出参与 OSPF 的接口，不是广告任意路由；`0.0.0.255` 表示前 24 位匹配，`0.0.0.0` 表示精确匹配一个地址。LoopBack0 是 `/32`，必须写 `network 10.255.0.2 0.0.0.0`（或 `network 10.255.0.0 0.0.0.255`）；写成 `network 10.255.0.0 0.0.0.0` 匹配不上任何接口，RP 地址就不会进入别人的路由表。PC1 的地址和网关在 PC 界面配置。

验证：

```
display ospf peer brief
display ip routing-table protocol ospf
```

三台路由器 OSPF 邻居都应为 `Full`；R1、R3 能看到 `10.255.0.2/32`，R2 能看到 `10.255.0.1/32` 和 `10.255.0.3/32`。先确认 R1、R3 都能 ping 通 10.255.0.2。

### 7.4 第 2 步：开启组播、PIM-SM 与 RP

**R1：**

```
system-view
multicast routing-enable
interface GigabitEthernet0/0/0
 pim sm
interface LoopBack0
 pim sm
```

**R2：**

```
system-view
multicast routing-enable
pim
 c-bsr LoopBack0
 c-rp LoopBack0
quit
interface GigabitEthernet0/0/0
 pim sm
interface GigabitEthernet0/0/1
 pim sm
interface LoopBack0
 pim sm
```

**R3：**

```
system-view
multicast routing-enable
interface GigabitEthernet0/0/0
 pim sm
interface GigabitEthernet0/0/1
 pim sm
 igmp enable
 igmp static-group 239.1.1.1
interface LoopBack0
 pim sm
```

逐段理解：

- `multicast routing-enable` 是全局组播总开关，漏掉它接口下的 `pim sm` 无法正常工作。
- `pim sm` 要配在所有参与组播转发的接口上，包括源和 RP 的 LoopBack0；LoopBack0 开 PIM 后源地址和 RP 地址才能正常参与 PIM 处理。
- `c-bsr LoopBack0`、`c-rp LoopBack0` 用接口名指定地址，也可按版本写成地址加掩码形式；`?` 列出当前版本支持的参数。
- R3 的 `igmp enable` 必须配在接接收者的 GE0/0/1；`igmp static-group 239.1.1.1` 相当于挂了一个已加入的成员，用来触发 `(*,G)`；默认 IGMP 版本是 v2。

改用静态 RP 时，删掉 R2 的 `c-bsr`、`c-rp`，在 R1、R2、R3 三台路由器的 PIM 视图都执行：

```
system-view
pim
 static-rp 10.255.0.2
```

静态 RP 必须全网每台 PIM 路由器都配，漏一台那台就不知道 RP；BSR 方案只在候选者上配，其他路由器从 Bootstrap 报文里学。两种方式选一种。

### 7.5 第 3 步：验证控制平面

**第 1 项：PIM 邻居。** 三台路由器执行 `display pim neighbor`。预期：R1 在 GE0/0/0 看到 10.0.12.2；R2 在 GE0/0/0 看到 10.0.12.1、在 GE0/0/1 看到 10.0.23.3；R3 在 GE0/0/0 看到 10.0.23.2。`Neighbor` 是邻居地址，`Expires` 是 Hello 保持时间倒计时，`DR Priority` 是邻居的 DR 优先级。若为空，先用 `display pim interface` 看 PIM 模式和邻居计数，再查两端 IP 是否同网段、全局 `multicast routing-enable` 是否都配了。

**第 2 项：RP 与 BSR 信息。** R2 执行 `display pim bsr-info`，R1、R3 执行 `display pim rp-info`。R2 应显示 `BSR address: 10.255.0.2`、优先级 0，C-RP 列表里 10.255.0.2 服务 224.0.0.0/4；R1、R3 应显示组 239.1.1.1 的 RP 为 10.255.0.2、BSR 为 10.255.0.2、优先级 0 及倒计时。若为空：看 R2 是否选出 BSR、R2 的 LoopBack0 是否被 OSPF 通告、沿途接口是否都开了 PIM；Bootstrap 报文逐跳经 PIM 接口传，单播通不代表 PIM 泛洪通。

**第 3 项：IGMP 接口与静态组。** R3 执行 `display igmp interface` 和 `display igmp group`。GE0/0/1 应显示 IGMP 已使能、版本 2、查询间隔 60 秒（华为默认，RFC 默认 125 秒）、健壮系数 2、`Querier` 为 10.0.3.1；`display igmp group` 应列出静态组 239.1.1.1。若没有，检查 `igmp enable` 和 `igmp static-group 239.1.1.1` 是否配在 GE0/0/1。

**第 4 项：PIM 组播路由表。** R3 执行 `display pim routing-table`。应出现 `(*, 239.1.1.1)`：`RP: 10.255.0.2`，`Upstream interface` 为 GE0/0/0，RPF 邻居为 10.0.23.2，Downstream 有 GE0/0/1，协议为 static（来自静态组）或 pim-sm（有真实成员时）。R2 作为 RP 应看到同组 `(*,G)`，标记 `RP: 10.255.0.2 (local)`，下游指向 GE0/0/1；有源注册时上游显示 Register。若 R3 表项里 `Upstream interface: NULL`、Flag 为 `NIIF`，说明 R3 找不到去往 RP 的入接口，通常是 10.255.0.2 没有单播路由（检查 R2 的 OSPF network 是否匹配 LoopBack0 的 `/32`）。

**第 5 项：RPF 信息。** R3、R2 执行 `display multicast rpf-info 10.255.0.1` 和 `display multicast rpf-info 10.255.0.2`。去往源 10.255.0.1 的 RPF 接口：R3 应指向 GE0/0/0、邻居 10.0.23.2，R2 应指向 GE0/0/0、邻居 10.0.12.1；去往 RP 10.255.0.2 的 RPF 接口在 R3 上同样指向 GE0/0/0 和 10.0.23.2。指向错误接口时，`(S,G)` 或 `(*,G)` 的 RPF 检查会失败。

### 7.6 第 4 步：源发包与表项观察

在 R1 上执行：

```
ping -a 10.255.0.1 239.1.1.1
```

该命令从 R1 的 LoopBack0 向组 239.1.1.1 发回显请求，`-a` 指定源地址，用来触发源侧组播表项；真实环境由服务器向组地址发 UDP（User Datagram Protocol，用户数据报协议）流。发包后：

- R1 的 `display pim routing-table` 应出现 `(10.255.0.1, 239.1.1.1)`，上游是 LoopBack0，Downstream 有 Register；Flag 中 `SPT` 表示使用最短路径树，`ACT` 表示表项活跃，`LOC` 与本地源或本地成员有关。
- R2（RP）在完整实现中会解封装 Register、建立 `(S,G)` 并向源发 Join；R3 之后可能切到 SPT。
- 在 PC1 或 R3 的 GE0/0/1 抓包，若抓到组播帧，目的 MAC 为 01-00-5E-01-01-01、目的 IP 为 239.1.1.1。

:::note eNSP 里看不到数据流时先看什么
eNSP 的 PC 不会主动发 IGMP Report，所以用 R3 的 `igmp static-group` 代替真实成员；真实网络由 PC1 播放软件加入组。eNSP 对组播数据面（尤其 RP 解封装 Register 后的端到端转发）支持不完整：邻居、RP/BSR、IGMP 和 `(*,G)` 可以正常观察，但 RP 上不一定出现 `(S,G)`、PC1 也未必收到流。先确认邻居、RP、IGMP、`(*,G)` 四项，不要把模拟器限制当成配置错误。
:::

### 7.7 排错清单

| 现象 | 可能原因 | 检查与处理 |
|---|---|---|
| `display pim neighbor` 为空 | 全局 `multicast routing-enable` 或接口 `pim sm` 漏配；链路地址不通 | 看 `display pim interface`、`display ip interface brief`，两端开启组播与接口 PIM |
| `display pim rp-info` 为空或 RP 不对 | `c-bsr`/`c-rp` 漏配；RP 不可达；中间接口未开 PIM 导致 Bootstrap 报文传不过去；多 C-RP 被规则淘汰 | 看 `display pim bsr-info`、`display ip routing-table 10.255.0.2`，逐跳查 PIM 接口 |
| `(*,G)` 的 Upstream interface 为 `NULL`、Flag 为 `NIIF` | RP 没有单播路由；典型是 OSPF network 写错（`network 10.255.0.0 0.0.0.0` 匹配不到 `/32`）或 RP 的 LoopBack0 没开 PIM | 看 `display ip routing-table 10.255.0.2`、`display multicast rpf-info 10.255.0.2`；修正 network 并配 LoopBack0 的 `pim sm` |
| `(*,G)` 有但 Downstream 为空 | `igmp enable` 或 `igmp static-group` 配错接口；没有真实主机加入 | 看 `display igmp interface`、`display igmp group`；确认命令配在 GE0/0/1 |
| 源发包后 R1 没有 `(S,G)` | 源地址不可达；LoopBack0 没开 PIM；`ping -a` 源地址写错 | 看 `display pim routing-table`、`display ip routing-table 10.255.0.1` |
| 表项正常但 PC1 收不到 | eNSP 数据面限制；中间交换机开了 IGMP Snooping 而 PC1 未发 Report；PC 没运行接收程序 | 先在 R3 直连接口抓包；真实网络确认 PC 播放软件已入组 |
| `ping -a 10.255.0.1 239.1.1.1` 超时 | 组播 ping 需要成员应答，PC 没真正加入组时超时正常；eNSP 也可能不返回 | 不把 ping 超时当唯一判据，回到控制面表项判断 |

## 8. 考点与必背

| 等级 | 要掌握的内容 |
|---|---|
| **★★★ 必须背** | 组播地址 224.0.0.0/4；224.0.0.0/24 本地链路保留（224.0.0.1、.2、.5/6、.9、.13、.22）；232/8 为 SSM，239/8 为管理范围；MAC 映射 01-00-5E 加低 23 位、32 个地址共用；IGMPv1/v2/v3 区别（v2 加 Leave 与查询器选举，v3 支持指定源/SSM 与 Include/Exclude 过滤）；IGMP 报文与地址（Query 0x11 到 224.0.0.1，v2 Report 0x16 到组地址，Leave 0x17 到 224.0.0.2，v3 Report 0x22 到 224.0.0.22）；华为通用查询默认 60 秒、RFC 125 秒；PIM 协议号 103、Hello 224.0.0.13、DR 选举；RPF 看源或 RP 的单播出接口；PIM-DM 泛洪、剪枝、Graft、Assert；PIM-SM 的 RP、RPT `(*,G)`、Register、SPT `(S,G)` 切换；BSR 优先级与 IP 大者优，C-RP 优先级小者优、哈希大者优 |
| **★★ 会用** | `multicast routing-enable`、`pim`、`pim sm`、`c-bsr`、`c-rp`、`static-rp`、`igmp enable`、`igmp static-group`；`display pim neighbor/rp-info/bsr-info/routing-table/interface`、`display igmp interface/group`、`display multicast rpf-info` 的解读与排错；IGMP Snooping；静态 RP 与 BSR 的配置位置差异；Anycast RP 加 MSDP 的思路（共享 RP 地址、唯一地址建邻居、SA 同步、TCP 639） |
| **★ 了解** | Steve Deering 与 RFC 1112、2236、3376、2362、4601、3973、3618、4610；DVMRP 与 MOSPF；GLOP 233.0.0.0/8；PIM-DM 周期泛洪与 Assert；Register-Stop 与 SPT 切换阈值；MSDP 跨域 |

### 8.1 记忆口诀

- **「224 到 239，组播地址 D 类管；01-00-5E 加低 23，32 个共用一个 MAC」**：地址范围与 MAC 映射。
- **「v1 靠超时，v2 会离开、会选举，v3 带源列表」**：IGMP 三个版本的区别。
- **「PIM-DM 泛洪剪枝加断言，PIM-SM 找 RP 拉共享树再切 SPT」**：两种 PIM 模式的流程。
- **「RPF 看源不看目的，`(*,G)` 看 RP，入接口不对就丢弃」**：RPF 检查对象与作用。
- **「BSR 选大的（优先级、IP 大者优），C-RP 选小的（优先级小者优），同优先级哈希大者优」**：两类选举规则方向相反。

### 8.2 高频易错点清单

| <span class="mark-bad">常见误解</span> | <span class="mark-good">正确理解</span> |
|---|---|
| 组播 IP 和组播 MAC 一一对应 | 只取低 23 位，32 个组播地址共用一个 MAC，主机靠 IP 层按完整地址过滤 |
| 224.0.0.0/24 的组播地址可以被路由器转发到别的网段 | 本地链路控制地址，TTL=1，路由器不转发 |
| IGMP 是路由器之间的协议，组播源也要发 IGMP 加入组 | IGMP 是主机与本地路由器之间的协议；只有接收者加入组，源只向组地址发包 |
| PIM 依赖 OSPF 才能工作 | 协议无关，任何单播路由表都行；但源和 RP 必须出现在单播路由表里 |
| PIM-SM 一开始就建源到接收者的 SPT | 先建接收者到 RP 的 RPT，源侧用 Register 送到 RP，之后才可能切到 SPT |
| RPF 检查是看目的地址，或者就是「原路返回」 | RPF 看源（`(*,G)` 看 RP）的单播出接口，只是入口校验；出口看组播路由表；无 RPF 会成环 |
| 没有 IGMP Snooping，组播帧也只能在需要的端口出现 | 没有时二层当未知广播泛洪整个 VLAN；开启后主机不发 Report，交换机不会转发给该端口 |
| C-RP 优先级数值越大越优，和 BSR 一样 | C-RP 优先级小者优、相同比哈希（大者优）；BSR 才是优先级大者优、IP 大者优 |

:::exam 考试速记
地址：D 类 224～239，224.0.0.0/24 本地链路保留，232/8 是 SSM，239/8 是管理范围。MAC：01-00-5E 加低 23 位，32 个共用一个。IGMP：v1 靠超时，v2 加 Leave 与查询器选举，v3 加源过滤和 224.0.0.22；华为查询默认 60 秒、RFC 125 秒。PIM：PIM-DM 泛洪、剪枝、Graft、Assert；PIM-SM 用 RP、RPT、Register、SPT；RPF 查去源或 RP 的单播出接口；BSR 优先级与 IP 大者优，C-RP 优先级小者优、哈希大者优。
:::

## 9. 自测题（3 题） {#quiz}

**1.【单选】** 管理员用组播地址 `239.1.1.1` 承载远航贸易直播流，主机网卡的接收过滤表需要写入对应的组播 MAC 地址。该 MAC 地址是：

A. `01-00-5E-01-01-01`  
B. `01-00-5E-7F-01-01`  
C. `01-00-5E-39-01-01`  
D. `01-00-5E-FF-01-01`

**2.【单选】** 关于 PIM-SM，下列说法正确的是：

A. PIM-SM 直接把组播包从源泛洪到所有接口，没有接收者的分支再剪枝  
B. PIM-SM 用 RP 作为汇聚点，接收者侧先建立到 RP 的 `(*,G)` 共享树，源侧用 Register 把流量送给 RP，之后可切换到 `(S,G)` 最短路径树  
C. PIM-SM 的 RPF 检查是对组播目的地址查单播路由  
D. PIM-SM 不需要 RP，靠 BSR 直接算出最短路径树

**3.【多选】** 关于 IGMP、PIM-DM 与组播地址，下列说法正确的有：

A. IGMPv2 相比 IGMPv1 增加了 Leave Group 报文和查询器选举  
B. IGMPv3 支持指定源（SSM），主机可以在 Report 中携带源列表  
C. PIM-DM 采用「泛洪—剪枝—断言」的机制，被剪掉的接口在剪枝定时器超时后会重新收到泛洪  
D. 224.0.0.0/24 范围内的组播报文可以由路由器正常转发到其他网段

## 自测题答案与解析 {#quiz-answers}

**1. 答案：A。** 组播 MAC 固定前缀 01-00-5E 加上组播地址的低 23 位。239.1.1.1 的低 23 位对应后两段 01-01-01，所以是 01-00-5E-01-01-01；224.1.1.1 也映射到同一个 MAC。B、C、D 都把高位或整段错误地带进了 MAC。

**2. 答案：B。** PIM-SM 用 RP 汇聚：接收者侧先向 RP 建立 `(*,G)` RPT，源侧 DR 用 Register 把流量单播给 RP，之后接收者侧 DR 可向源发 `(S,G)` Join 切换到 SPT，B 正确。A 描述的是 PIM-DM；C 错在 RPF 对 `(*,G)` 查去往 RP 的路由、对 `(S,G)` 查去往源的路由，都不是看目的地址；D 错在 PIM-SM 必须有 RP，BSR 只分发 RP 信息，不建最短路径树。

**3. 答案：A、B、C。** A 正确：IGMPv2 增加 Leave Group 与查询器选举；B 正确：IGMPv3 的 Report 可携带源列表和过滤模式，用于 SSM；C 正确：PIM-DM 泛洪—剪枝—断言，剪枝定时器超时后重新泛洪。D 错误：224.0.0.0/24 是本地链路控制地址，TTL=1，路由器不转发到其他网段。

---

**下一章预告**：Day 23 讲 MPLS 与 LDP（Label Distribution Protocol，标签分发协议）。今天组播解决的是「一对多怎么复制」，明天进入「标签交换」：入口贴标签、核心只看标签交换、出口前撕掉标签；LDP 负责把「路由前缀 ↔ 标签」的对应关系告诉邻居。MPLS 是后面 MPLS VPN（Multiprotocol Label Switching Virtual Private Network，多协议标签交换虚拟专用网络，Day 24）和流量工程的基础。
