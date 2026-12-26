# 附录 B · 易混对比 {#appendix-b}

<p class="chapter-sub">成对辨析：把最容易混的概念放在一张表里，一眼看出差别</p>

:::note 使用说明
本附录把易混概念成对对比，每组给对照表或「误解 / 正解」、结论句、记忆与考题角度；可遮住右列自测。
:::

## B.1 交换机、路由器、三层交换机

| 对比项 | 二层交换机 | 路由器 | 三层交换机 |
|---|---|---|---|
| 转发依据 | MAC（Media Access Control，介质访问控制）地址表 | 路由表（目的 IP（Internet Protocol，互联网协议），最长匹配） | MAC 表 + 路由表，硬件转发 |
| 广播域 | 不隔离（VLAN（Virtual Local Area Network，虚拟局域网）可划分） | 隔离 | 可（VLANIF = VLAN Interface，VLAN 接口，作网关） |
| TTL（Time To Live，生存时间）与接口 | 不改 TTL；以太口 | 每跳减 1；以太口、串口、LoopBack | 路由时减 1；以太口 + VLANIF |

**一句话区分**：交换机看 MAC、路由器看 IP，三层交换机用硬件同时完成二层交换和三层转发。

**记忆**：广播域按 VLAN 或三层接口切分，VLANIF 是网关。**考题**：数广播域、定网关位置。

## B.2 STP、RSTP、MSTP

STP = Spanning Tree Protocol（生成树协议），RSTP = Rapid Spanning Tree Protocol（快速生成树协议），MSTP = Multiple Spanning Tree Protocol（多生成树协议）。

| 对比项 | STP（802.1D） | RSTP（802.1w） | MSTP（802.1s） |
|---|---|---|---|
| 端口角色与状态 | 根、指定、阻塞；5 种状态（含 Listening） | 根、指定、替代、备份；3 种状态 | 同 RSTP，另有主端口 |
| 收敛与变更 | 30～50 秒；TCN 上报根桥，等计时器 | 亚秒级，P/A 握手、边缘端口；TC 沿树泛洪 | 每实例独立 RSTP，按实例处理 |

**一句话区分**：STP 等计时器、RSTP 靠握手、MSTP 用多实例做负载分担。

**记忆**：BPDU（Bridge Protocol Data Unit，桥协议数据单元）是生成树报文；MSTP 多实例可按 VLAN 分担，实例数≠VLAN 数。**考题**：判断根桥与阻塞端口；边缘端口为何不触发拓扑变更。

## B.3 Access、Trunk、Hybrid

PVID = Port Default VLAN ID（端口默认 VLAN ID）；VID = VLAN Identifier（VLAN 标识）。

| 对比项 | Access | Trunk | Hybrid |
|---|---|---|---|
| 无标签帧入向 | 按 PVID 打标，归入唯一 VLAN | 按 PVID 打标 | 按 PVID 打标 |
| 带标签帧入向 | 一般丢弃 | 查 VID 是否在 `allow-pass` 列表 | 查 VID 是否在已配置的 VLAN 列表 |
| 出向标签 | 一律剥标 | 放行 VLAN 带标签，**PVID 对应 VLAN 不带标签** | `untagged` 剥标，`tagged` 保留标签 |

**一句话区分**：PVID 管无标签帧进门算哪个 VLAN，tagged/untagged 管出门带不带标签；Access、Trunk 是 Hybrid 的简化预设。

**记忆**：Tagged/Untagged 不是端口类型；Hybrid 两个列表不能有交集；两端 PVID 不一致会串 VLAN。**考题**：给两端 PVID 判断帧标签与串 VLAN；Hybrid 配置问终端能否收到帧。

## B.4 直连、静态、默认、浮动路由

| 对比项 | 直连路由 | 静态路由 | 默认路由 | 浮动静态路由 |
|---|---|---|---|---|
| 来源 | 接口状态 Up 自动产生 | 手工 `ip route-static` | 手工或动态协议产生 `0.0.0.0/0` | 配较高 Preference 的备份静态路由 |
| 生效条件 | 接口物理与协议状态都 Up | 下一跳可达、能解析出接口 | 无更具体路由匹配时使用 | 主路由消失后才生效 |

**一句话区分**：直连自动来，静态手工写，默认兜底用，浮动静态靠调高优先级做备份。

**记忆**：优先级越小越优：直连 0、OSPF（Open Shortest Path First，开放最短路径优先）10、IS-IS（Intermediate System to Intermediate System，中间系统到中间系统）15、静态 60、RIP（Routing Information Protocol，路由信息协议）100、BGP（Border Gateway Protocol，边界网关协议）255；浮动静态只感知本机直连接口，中间链路故障需 BFD（Bidirectional Forwarding Detection，双向转发检测）。**考题**：最长匹配；静态路由为何不生效；中间链路断开为何不切换。

## B.5 OSPF 区域类型

OSPF = Open Shortest Path First（开放最短路径优先）；ABR = Area Border Router（区域边界路由器）；ASBR = Autonomous System Boundary Router（自治系统边界路由器）；NSSA = Not-So-Stubby Area（非完全末梢区域）。

| 区域类型 | 允许的 LSA（Link State Advertisement，链路状态通告） | 默认路由 | 能否有 ASBR |
|---|---|---|---|
| 普通区域 / 骨干 Area 0 | 1、2、3、4、5 | 不自动下发 | 能 |
| Stub（末梢区域） | 1、2、3 | ABR 自动下发三类默认 | 不能 |
| Totally Stub（完全末梢区域） | 1、2、三类默认 | ABR 自动下发三类默认 | 不能 |
| NSSA | 1、2、3、7 | 不下发；配 `nssa default-route-advertise` 出七类默认 | 能（产生七类 LSA） |
| Totally NSSA（完全非完全末梢区域） | 1、2、7、三类默认 | ABR 自动下发三类默认 | 能 |

**一句话区分**：Stub 挡四、五类，Totally Stub 连三类明细也挡；NSSA 留七类，Totally NSSA 再挡三类明细。

**记忆**：Stub 不能有 ASBR；`no-summary` 只在 ABR；NSSA 的 ABR 把 P 位为 1 的七类翻成五类；三类默认优先。**考题**：允许哪些 LSA、默认由谁产生；配错邻居停 Init。

## B.6 OSPF 六类 LSA 对比

| 类型 | 产生者 | Link State ID | 泛洪范围 | 作用 |
|---|---|---|---|---|
| 一类 Router | 每台路由器 | 自己的 Router ID（Router Identifier，路由器标识） | 本区域 | 接口链路，算 O |
| 二类 Network | 广播网段的 DR（Designated Router，指定路由器） | DR 的接口 IP | 本区域 | 广播网段成员 |
| 三类 Summary | ABR | 目的网络地址 | 除源区域外 | 区域间路由 O IA |
| 四类 ASBR-Summary | ABR | ASBR 的 Router ID | 除 ASBR 所在区域外 | 定位 ASBR，不产生路由 |
| 五类 External | ASBR | 外部网络地址 | 整个自治系统（特殊区域除外） | 外部路由 O E1/E2 |
| 七类 NSSA | NSSA 内 ASBR | 外部网络地址 | 仅本 NSSA | ABR 翻译成五类传出 |

**一句话区分**：一、二类管内区，三类跨区，四类找 ASBR，五类全 AS 跑，七类在 NSSA 里绕。

**记忆**：由「类型 + Link State ID + 通告路由器」唯一标识；四类不产生路由；广播网段有 DR 就有二类，点到点接口没有；E1 累加内部 Cost，E2 默认只比外部 Metric。**考题**：给 LSDB 判断类型、泛洪范围；七类由谁翻译。

## B.7 OSPF 与 IS-IS

IS-IS = Intermediate System to Intermediate System（中间系统到中间系统）；NET = Network Entity Title（网络实体标题）；DIS = Designated Intermediate System（指定中间系统）；DD = Database Description（数据库描述）、LSR = Link State Request（链路状态请求）、LSU = Link State Update（链路状态更新）、LSAck = Link State Acknowledgment（链路状态确认）；CSNP/PSNP = Complete/Partial Sequence Number PDU（完全/部分序列号），LSP = Link State PDU（链路状态），ATT = Attachment bit（附着位）。

| 对比项 | OSPF | IS-IS |
|---|---|---|
| 封装与标识 | IP 报文，协议号 89；Router ID 为 32 位地址 | 直接在数据链路层封装；用 NET（Area ID + System ID 6 字节 + NSEL 00） |
| 层次 | Area 0 骨干 + 非骨干区域，ABR 至少一个接口在 Area 0 | L1 / L2 / L1-2，区域边界在路由器上，L2 骨干连续 |
| 广播网指定路由器 | DR + BDR（Backup Designated Router，备份指定路由器），不可抢占，优先级默认 1 | DIS，无 BDR、可抢占，优先级默认 64（0～127） |
| 数据库同步 | DD（主从协商）→ LSR → LSU → LSAck | CSNP（DIS 周期发）→ PSNP → LSP |
| 度量 | Cost = 参考带宽 ÷ 接口带宽，默认 100 Mbit/s | 窄度量 1～63、路径 1023、默认 10；宽度量更大 |

**一句话区分**：两者都是链路状态、都用 SPF（Shortest Path First，最短路径优先）；OSPF 长在 IP 里、按区域分；IS-IS 长在链路上、按级别分。

**记忆**：OSPF 用 `network` 圈接口，IS-IS 用 `isis enable`；IS-IS 的 LSP 是链路状态 PDU（Protocol Data Unit，协议数据单元），不同于 MPLS（Multiprotocol Label Switching，多协议标签交换）的标签交换路径；L1 靠 ATT 位默认路由。**考题**：NET 字段；邻接级别；ATT 与路由渗透。

## B.8 DR 与 DIS

| 对比项 | OSPF DR | IS-IS DIS |
|---|---|---|
| 备份与抢占 | 有 BDR，DR 故障由 BDR 接管；不可抢占 | 无备份，故障后重选；可抢占 |
| 优先级 | 默认 1，0 表示不参选 | 默认 64，范围 0～127，0 仍可参选 |
| 选举维度 | 每个广播网段选 DR 与 BDR | 同网段 L1、L2 各选一个 DIS |
| 平局规则 | Router ID 大者当选 | 优先级相同通常比接口 MAC，大者当选（以设备版本为准） |
| 伪节点与邻接 | DR 出二类 LSA；其他路由器停 2-Way | DIS 出伪节点 LSP；同级都建邻接 |

**一句话区分**：DR 有备份、不可抢；DIS 无备份、可抢，而且 L1/L2 各选一个。

**记忆**：OSPF 优先级 0 不参选，IS-IS 优先级 0 仍可参选；OSPF 其他路由器之间停 2-Way 正常，IS-IS 同级邻居都到 Up。**考题**：给优先级、Router ID 或 MAC 判断 DR/DIS；新设备能否抢占。

## B.9 OSPF 与 BGP

BGP = Border Gateway Protocol（边界网关协议）；IGP = Interior Gateway Protocol（内部网关协议）；EGP = Exterior Gateway Protocol（外部网关协议）。

| 对比项 | OSPF | BGP |
|---|---|---|
| 作用范围 | AS（Autonomous System，自治系统）内部，IGP | AS 之间，EGP；也可用于 AS 内（iBGP） |
| 设计目标与度量 | 算最短路，看 Cost（带宽） | 按策略选路，看本地优先级、AS 路径、MED（Multi-Exit Discriminator，多出口鉴别器）等 |
| 承载 | IP 协议号 89 | TCP（Transmission Control Protocol，传输控制协议）179 |
| 华为默认 Preference | 10（外部路由 150） | 255 |

**一句话区分**：OSPF 解决「怎么走最近」，BGP 解决「按谁的规矩走」。

**记忆**：同一前缀同时被 OSPF 和 BGP 学到时通常选 OSPF；OSPF 外部路由默认 150，优于 BGP 的 255，重分发易次优。**考题**：给协议号和端口判断协议；两条路由先选哪条；为何需要 IGP 承载 BGP 下一跳。

## B.10 eBGP 与 iBGP

eBGP = External Border Gateway Protocol（外部边界网关协议）；iBGP = Internal Border Gateway Protocol（内部边界网关协议）。

| 对比项 | eBGP | iBGP |
|---|---|---|
| 邻居所在 AS | 不同 AS | 同一 AS |
| AS_Path 与 Next_Hop | AS_Path 最前加本地 AS；Next_Hop 默认改为本端接口地址 | AS_Path 不加；Next_Hop 默认不改（可 `next-hop-local`） |
| TTL | 默认 1，跨多跳需 `ebgp-max-hop` | 默认 255 |
| 路由传递 | 可传给 eBGP 和 iBGP | 从 iBGP 学到的只传 eBGP，不传其他 iBGP |

**一句话区分**：eBGP 加 AS、改下一跳、TTL 为 1；iBGP 不加不改、TTL 255，并遵守水平分割。

**记忆**：iBGP 邻居常用 LoopBack 建立，靠 IGP 保证可达；N 台全连接需 N×(N−1)/2 条会话，可用 RR（Route Reflector，路由反射器）/联邦简化；下一跳不可达会显示 `0 best`。**考题**：LoopBack 建邻居为何起不来；路由能否传给其他 iBGP；计算会话数。

## B.11 BGP 属性对比

Local_Pref = Local Preference（本地优先级），AS_Path = Autonomous System Path（自治系统路径），PrefVal = Preferred Value（首选值）。

| 属性 | 分类 | 方向与默认 | 选路 | 传递范围 |
|---|---|---|---|---|
| PrefVal | 华为私有 | 本机设置，默认 0 | 大者优 | 只在本机有效，不传 |
| Local_Pref | 公认自决 | 本 AS 内常用 `apply local-preference`，默认 100 | 大者优 | 只在 iBGP 内传，不传 eBGP |
| AS_Path | 公认必遵 | eBGP 出方向自动加本地 AS；本地始发为空 | 短者优 | eBGP、iBGP 都携带 |
| Origin | 公认必遵 | `network` 注入为 i，`import-route` 为 ? | i 优于 e 优于 ? | eBGP、iBGP 都携带 |
| MED | 可选非传递 | 常用 `apply cost`，默认 0 | 小者优，默认只比同一相邻 AS | 不传到第三个 AS |
| Community | 可选传递 | 32 位标签，默认不带出，需 `advertise-community` | 不参与选路 | 可跨 AS 传，需显式打开 |

**一句话区分**：PrefVal 管自己，Local_Pref 管本 AS，AS_Path 给全世界看，MED 只对相邻 AS 说悄悄话，Community 是给策略用的贴纸。

**记忆**：前六步：PrefVal → Local_Pref → 本地始发 → AS_Path → Origin → MED；AS_Set 算长度 1；`no-export` 不出本 AS，`no-advertise` 不传任何邻居。**考题**：给属性问哪条最优；Local_Pref 为何不传 eBGP；Community 为何收不到。

## B.12 RR 与联邦

RR = Route Reflector（路由反射器）；Originator ID = Originator Identifier（发起者标识）；Cluster List = Cluster List（簇列表）。

| 对比项 | RR | 联邦（Confederation） |
|---|---|---|
| 核心思路 | 打破 iBGP 水平分割，由 RR 按来源反射路由 | 把大 AS 拆成多个子 AS，子 AS 间按联邦 eBGP 交换路由 |
| 会话与规模 | 单 RR 时 N 台路由器总会话数 N−1；同簇双 RR 为 2N−3 | 子 AS 内部仍需全连接或 RR，子 AS 间建少量联邦 eBGP 邻居 |
| 防环与属性 | 加 Originator ID（等于自身就丢）与 Cluster List（含本簇 ID 就丢）；不改 AS_Path、Local_Pref | 子 AS 号写入联邦序列并对外隐藏；保留 Local_Pref、MED |

**一句话区分**：RR 在同一个 AS 内改反射规则、加两个防环属性；联邦把大 AS 拆成子 AS、把子 AS 号藏进联邦序列。

**记忆**：RR 只反射最优路由，数据面按 IGP 转发；Client 间不建邻居，Non-client 间不反射；联邦子 AS 号不计入 AS_Path 长度。**考题**：RR 拓扑问能否学到路由；属性如何防环；单 RR 会话数。

## B.13 filter-policy、route-policy 与 PBR

PBR = Policy-Based Routing（策略路由）；ACL = Access Control List（访问控制列表）；MQC = Modular QoS Command-Line（模块化 QoS 命令行）。

| 对比项 | filter-policy | route-policy | PBR |
|---|---|---|---|
| 作用对象 | 路由（收发过滤） | 路由（匹配并修改属性） | 数据包（改转发路径） |
| 能否改属性 | 不能 | 能（`apply`） | 不涉及路由属性 |
| 是否影响路由表 | 影响本地路由表或对外发布 | 视引用位置而定 | 不影响路由表 |

**一句话区分**：filter-policy 只挡不改，route-policy 能挡能改，PBR 改的是数据包去向而不是路由表。

**记忆**：route-policy 的 node 间是「或」，node 内 `if-match` 是「与」，全不匹配默认拒绝；ACL 命中 deny 只是不满足条件；OSPF `filter-policy import` 不影响 LSDB（Link State Database，链路状态数据库），export 才影响五类 LSA；PBR 下一跳不可达通常丢包。**考题**：给需求选工具；ip-prefix 匹配；OSPF import/export 范围；PBR 是否改路由表。

## B.14 IGMP 三个版本

IGMP = Internet Group Management Protocol（互联网组管理协议），直接封装在 IP 中，协议号 2，TTL 为 1，只在本地链路有效。

| 对比项 | IGMPv1 | IGMPv2 | IGMPv3 |
|---|---|---|---|
| 离开 | 无 Leave，靠超时退出 | Leave Group 加特定组查询 | 用 Report 的 BLOCK 或模式变化表达 |
| 查询器选举 | 无独立选举，通常由 DR 充当 | 有，同网段 IP 地址小者优 | 有，同网段 IP 地址小者优 |
| 源控制 | 不支持 | 不支持 | 支持指定源（SSM）和 Include/Exclude 过滤 |

**一句话区分**：v1 无离开、无独立查询器选举；v2 增加离开和查询器选举；v3 增加源列表，支撑 SSM（Source-Specific Multicast，指定源组播，默认组范围 232.0.0.0/8）。

**记忆**：普遍查询间隔 RFC（Request for Comments，请求评议文档）2236 默认 125 秒，华为 `igmp timer query` 默认 60 秒；响应上限 10 秒；IGMP Snooping（IGMP 侦听）只优化二层，不能代替 IGMP 和 PIM（Protocol Independent Multicast，协议无关组播）。**考题**：三版能力差异；SSM 为何需 v3；查询间隔 60 秒是否正常。

## B.15 PIM-DM 与 PIM-SM

PIM = Protocol Independent Multicast（协议无关组播）；PIM-DM = PIM Dense Mode（密集模式）；PIM-SM = PIM Sparse Mode（稀疏模式）；RP = Rendezvous Point（汇聚点）；RPF = Reverse Path Forwarding（逆向路径转发）；RPT = Rendezvous Point Tree（汇聚点树）；SPT = Shortest Path Tree（最短路径树）。

| 对比项 | PIM-DM | PIM-SM |
|---|---|---|
| 假设与模式 | 接收者密集；先泛洪再剪枝 | 接收者稀疏；接收者先向 RP 加入 |
| 树与表项 | 只有 `(S,G)` | `(*,G)` 共享树 RPT，以及 `(S,G)` 最短路径树 SPT |
| 关键机制 | 泛洪、Prune、Graft、Assert | RP、RPT、Register/Register-Stop、RPT 到 SPT 切换 |
| 首包路径 | 从源向所有 PIM 接口泛洪 | 源侧 DR 用 Register 单播注册给 RP，再沿 RPT 下发 |

**一句话区分**：DM 先推后剪，SM 先找 RP 再拉，接收侧 DR 收到数据后可按需切换到源的最短路径树。

**记忆**：PIM 协议号 103，Hello 目的 `224.0.0.13`；RPF 检查入接口是否为去往源（`(S,G)`）或 RP（`(*,G)`）的单播出接口；BSR（Bootstrap Router，引导路由器）选举优先级大者优，候选 RP 选举优先级小者优。**考题**：判断表项与 RPF 对象；无入接口表项的原因；Register 与 SPT 切换。

## B.16 LDP 与 MP-BGP

LDP = Label Distribution Protocol（标签分发协议）；MP-BGP = Multiprotocol BGP（多协议边界网关协议）；MPLS = Multiprotocol Label Switching（多协议标签交换）；VPN = Virtual Private Network（虚拟专用网络）；PE = Provider Edge（运营商边缘）；P = Provider（运营商核心）；VRF = Virtual Routing and Forwarding（虚拟路由转发实例）。

| 对比项 | LDP | MP-BGP |
|---|---|---|
| 主要职责 | 在 LSR（Label Switching Router，标签交换路由器）之间分发「FEC（Forwarding Equivalence Class，转发等价类）与标签」绑定 | 在 BGP 邻居间携带 VPNv4、二层 VPN 等多地址族路由 |
| 传输与端口 | 发现用 UDP（User Datagram Protocol，用户数据报协议）646，会话用 TCP 646 | TCP 179 |
| MPLS VPN 中的标签 | 外层标签（隧道标签），把报文从入口 PE 送到出口 PE | 内层标签（VPN 标签），由出口 PE 为本地 VPN 路由分配并通告 |

**一句话区分**：LDP 负责外层标签，把包送到对端 PE；MP-BGP 负责内层标签和 VPN 路由，告诉出口 PE 交给哪个 VRF。

**记忆**：核心 P 只跑 IGP 和 LDP，不保存客户路由、不建 VRF；外层标签在倒数第二跳被 PHP（Penultimate Hop Popping，倒数第二跳弹出）弹出，出口 PE 用内层标签查 ILM 找到 VRF；LDP 不能做流量工程。**考题**：压几层标签、谁分配；P 能否看到客户前缀；为何需要 MP-BGP。

## B.17 RD 与 RT

RD = Route Distinguisher（路由区分符）；RT = Route Target（路由目标）；VRF = Virtual Routing and Forwarding（虚拟路由转发实例）。

| 对比项 | RD | RT |
|---|---|---|
| 长度与位置 | 64 位，在 VPNv4 路由中紧挨 IP 前缀 | 64 位扩展团体属性，随路由属性传递 |
| 作用 | 区分不同 VRF 中可能重叠的前缀，使「RD + 前缀」唯一 | Export RT 打标，Import RT 匹配后决定路由导入哪个 VRF |
| 是否决定进 VRF | 不决定 | 决定（Import RT 与路由携带的 RT 有交集即导入） |
| 选路与数据面 | 均不参与选路，数据面不出现 | 均不参与选路，数据面不出现 |

**一句话区分**：RD 管「唯一」，RT 管「给谁」，VRF 管「存在哪张表」。

**记忆**：RD 有 `AS:NN` 和 `IP:NN` 两种格式；一个 VRF 可配多个 RT 做 Hub-Spoke；RR 反射 VPNv4/EVPN 时可能需关闭 RT 过滤（以版本为准）。**考题**：给 RT 配置问导入结果；重叠前缀靠什么共存；RD/RT 是否出现在报文。

## B.18 VRF 与 VLAN

VLAN = Virtual Local Area Network（虚拟局域网）；VRF = Virtual Routing and Forwarding（虚拟路由转发实例）；VID = VLAN Identifier（VLAN 标识）。

| 对比项 | VLAN | VRF |
|---|---|---|
| 隔离层次 | 二层广播域隔离 | 三层路由表隔离（含 RIB（Routing Information Base，路由信息库）、FIB（Forwarding Information Base，转发信息库）、ARP（Address Resolution Protocol，地址解析协议）表） |
| 标识 | 12 位 VID，约 4094 个 | 实例名，接口绑定 |
| 配置位置 | 交换机端口、VLANIF（VLAN Interface，VLAN 接口） | 系统视图 `ip vpn-instance <名称>`，接口 `ip binding vpn-instance <名称>` |
| 相同地址能否共存 | 可配相同网段，但三层网关路由表会冲突 | 不同 VRF 可有完全相同的前缀 |
| 互通方式 | 跨 VLAN 需三层网关路由 | 默认隔离，需静态路由、路由泄露或 MP-BGP |

**一句话区分**：VLAN 切二层广播域、靠 VID 区分；VRF 切三层路由表、靠实例区分。

**记忆**：VRF 不是线路；一个接口只能绑一个 VRF；绑定会清除接口原 IP，先绑定再配地址；VRF 与 VLAN 可叠加。**考题**：重叠地址用 VLAN 还是 VRF；绑定 VRF 后 IP 为何丢失；`display ip routing-table vpn-instance` 查什么。

## B.19 SLAAC 与 DHCPv6

SLAAC = Stateless Address Autoconfiguration（无状态地址自动配置）；DHCPv6 = Dynamic Host Configuration Protocol for IPv6（IPv6 动态主机配置协议）；RA = Router Advertisement（路由器通告）；NDP = Neighbor Discovery Protocol（邻居发现协议）；DAD = Duplicate Address Detection（重复地址检测）；GUA = Global Unicast Address（全球单播地址）；LLA = Link-Local Address（链路本地地址）；EUI-64 = Extended Unique Identifier 64-bit（64 位扩展唯一标识符）。

| 对比项 | SLAAC | DHCPv6 |
|---|---|---|
| 地址由谁生成 | 主机用 RA 通告的 `/64` 前缀加 64 位接口标识拼出 GUA | 有状态由服务器分配地址并记租期；无状态只下发 DNS 等参数 |
| 关键标志 | RA 前缀 A=1，M=0 | 有状态 M=1；只取其他参数时 O=1 |
| 依赖与配置 | 依赖 NDP 和 DAD；华为接口默认抑制 RA，需 `undo ipv6 nd ra halt` | 需 DHCPv6 服务器；前缀委派也基于 DHCPv6 |

**一句话区分**：SLAAC 靠 RA 前缀自己拼地址、不记租期；DHCPv6 有状态模式分配地址并记租期，无状态模式只发 DNS 等参数。

**记忆**：纯 SLAAC 为 A=1、M=0、O=0；SLAAC 加无状态 DHCPv6 为 O=1；M=1 用有状态 DHCPv6。DAD 源地址 `::`，目的为被请求节点组播；EUI-64 插 `FF:FE` 并翻转 U/L 位。**考题**：给 A/M/O 问取地址方式；DAD 源地址；MAC 算 EUI-64。

## B.20 OSPFv3 与 OSPFv2

OSPFv3 = Open Shortest Path First version 3（开放最短路径优先第 3 版）；OSPFv2 = Open Shortest Path First version 2（开放最短路径优先第 2 版）；LLA = Link-Local Address（链路本地地址）；IPv6 = Internet Protocol version 6（互联网协议第 6 版）。

| 对比项 | OSPFv2 | OSPFv3 |
|---|---|---|
| 协议号与基础 | 89；基于网段，进程视图用 `network` 宣告接口 | 89；基于链路，接口视图 `ospfv3 1 area 0.0.0.0` 启用，不写 `network` |
| 邻居地址 | 接口 IPv4 地址 | 链路本地地址 `fe80::` |
| Router ID | 32 位 IPv4 格式 | 仍是 32 位 IPv4 格式，不是 IPv6 地址 |
| LSA | Router/Network-LSA 携带前缀 | Router/Network-LSA 只带拓扑；Link-LSA 带本链路 LLA 和前缀，Intra-Area-Prefix-LSA 携带区域内前缀 |
| 认证与组播 | 报文内认证字段；`224.0.0.5` / `224.0.0.6` | 去掉认证字段，使用 IPsec（IP Security，IP 安全）；`ff02::5` / `ff02::6` |

**一句话区分**：OSPFv3 按链路启用、邻居用 LLA、Router ID 仍是 IPv4 格式，IPv6 前缀改由 Intra-Area-Prefix-LSA 携带。

**记忆**：DR/BDR 监听 `ff02::6`，其他路由器发往 `ff02::5`；只看 Router-LSA 找不到 IPv6 网段；组播建邻不需 NDP，邻居已 Full 时邻居表可能为空。**考题**：为何没有 `network` 命令；Router ID 与邻居地址；前缀由哪类 LSA 携带。

## B.21 VXLAN 与 VLAN

VXLAN = Virtual eXtensible Local Area Network（虚拟可扩展局域网）；VTEP = VXLAN Tunnel End Point（VXLAN 隧道端点）；VNI = VXLAN Network Identifier（VXLAN 网络标识）；BD = Bridge Domain（桥域）；BUM = Broadcast, Unknown Unicast, Multicast（广播、未知单播、组播）。

| 对比项 | VLAN | VXLAN |
|---|---|---|
| 标识 | 12 位 VID，约 4094 个 | 24 位 VNI，约 1677 万个 |
| 承载 | 二层，靠 STP 防环 | UDP 4789 封装原始以太帧，跑在三层 Underlay，可用 ECMP（Equal-Cost Multi-Path，等价多路径） |
| 封装开销 | 802.1Q 标签 4 字节 | 外层以太头 + 外层 IP 头 + UDP 头 + 8 字节 VXLAN 头，IPv4 下约 50 字节 |

**一句话区分**：VLAN 在本地二层切分广播域；VXLAN 把二层帧装进 UDP 4789，用 24 位 VNI 跨三层延伸二层域，EVPN（Ethernet VPN，以太网 VPN）再给它加上 BGP 控制面。

**记忆**：VTEP 负责封装解封装，源 IP 常用 LoopBack；VNI 映射到 BD，再绑定 VLAN 和接入子接口；不同 VNI 即使网段相同也二层隔离；封装增加约 50 字节，注意 MTU。**考题**：VNI 位数与 UDP 端口；抓包字段；不同 VNI 能否互通。

## B.22 EVPN 五种路由类型

EVPN = Ethernet VPN（以太网 VPN）；ES = Ethernet Segment（以太段）；DF = Designated Forwarder（指定转发者）；ESI = Ethernet Segment Identifier（以太段标识符）。

| 路由类型 | 全称 | 作用 |
|---|---|---|
| Type 1 | Ethernet Auto-Discovery（以太网自动发现，A-D） | 多归 ES 快速收敛与故障撤销 |
| Type 2 | MAC/IP Advertisement（MAC/IP 通告） | 通告 MAC/IP，用于二层转发、ARP 抑制 |
| Type 3 | Inclusive Multicast Ethernet Tag（包含组播以太标签，IMET） | 通告 VTEP 所属 VNI，建立 BUM 复制列表 |
| Type 4 | Ethernet Segment（以太段路由） | 多归选举 DF，避免同一 ES 重复泛洪 |
| Type 5 | IP Prefix（IP 前缀路由） | 通告三层前缀，用于跨子网转发 |

**一句话区分**：1 管自动发现与多归，2 通告 MAC/IP，3 建立组播复制列表，4 选 DF，5 通告 IP 前缀。

**记忆**：EVPN 是控制面，数据面仍是 VXLAN；Type 3 不携带主机 MAC；Type 2 管同子网主机，Type 5 管三层网段；RR 常要 `undo policy vpn-target`（以版本为准）。**考题**：跨子网不通查 Type 5，ARP 泛洪异常查 Type 2/3，多归重复转发查 Type 4。

## B.23 NETCONF 与 SNMP

NETCONF = Network Configuration Protocol（网络配置协议）；SNMP = Simple Network Management Protocol（简单网络管理协议）；YANG = Yet Another Next Generation（一种数据建模语言）；MIB = Management Information Base（管理信息库）；OID = Object Identifier（对象标识符）；SSH = Secure Shell（安全外壳协议）；XML = Extensible Markup Language（可扩展标记语言）。

| 对比项 | SNMP | NETCONF |
|---|---|---|
| 主要定位 | 监控、告警、性能采集 | 配置管理、结构化查询 |
| 传输与端口 | UDP 161 轮询、UDP 162 接收 Trap | TCP 830（SSH，XML；华为也可用 `snetconf server enable` 在 22 端口使能，以版本为准） |
| 数据模型 | MIB 树形组织，OID 标识 | YANG 强类型数据树，XML 按命名空间承载 |
| 配置能力 | 逐对象 SET，无事务、锁和候选配置，难回滚 | 锁定候选库、批量编辑、校验、提交回滚；`get` 含状态与配置，`get-config` 只读配置 |

**一句话区分**：监控告警用 SNMP（161 轮询、162 Trap），配置自动化用 NETCONF（SSH 830、XML、YANG），实时高并发监控用 Telemetry（Network Telemetry，网络遥测）主动上报。

**记忆**：NETCONF 配置库分 running、candidate、startup，支持 `candidate` 才能提交与丢弃。**考题**：给端口和协议选型；`get` 与 `get-config` 区别；批量配置加校验回滚选谁。

## B.24 GR、NSF、NSR

GR = Graceful Restart（平滑重启）；NSF = Non-Stop Forwarding（不间断转发）；NSR = Non-Stop Routing（不间断路由）。

| 对比项 | GR | NSF | NSR |
|---|---|---|---|
| 做什么 | 协议重启时控制面重建，转发面按旧表继续转发 | 转发面不间断转发的能力 | 双主控热备，主控倒换邻居无感知 |
| 需要邻居配合 | 需要，邻居充当 Helper（协助者）在 GR 时间内保留路由 | — | 不需要 |
| 需要双主控 | 不需要 | 通常需要 | 需要 |
| 典型配置 | OSPF/BGP 视图下 `graceful-restart` | 随设备高可用能力提供 | OSPF/BGP 视图下 `non-stop-routing`（以设备版本为准） |

**一句话区分**：GR 靠邻居帮忙留路由，NSR 靠备板热备、邻居无感，NSF 是「转发不停」这个能力本身。

**记忆**：GR 不要求双主控，但邻居要支持并充当 Helper；NSR 要双主控热备，邻居无感；NSF 描述转发面不中断。**考题**：邻居需配合选 GR，主控倒换邻居无感知选 NSR，强调转发不中断选 NSF。

## B.25 IPSG 与 DAI

IPSG = IP Source Guard（IP 源地址防护）；DAI = Dynamic ARP Inspection（动态 ARP 检测）；DHCP = Dynamic Host Configuration Protocol（动态主机配置协议）。

| 对比项 | IPSG | DAI |
|---|---|---|
| 检查对象 | 入方向的 IP 报文 | 入方向的 ARP 报文 |
| 检查内容 | 源 IP/MAC、VLAN、端口与绑定表一致 | ARP 报文源 IP/MAC、VLAN、端口与绑定表一致 |
| 依赖数据 | DHCP Snooping（DHCP 侦听）绑定表（记录 MAC、IP、租期、VLAN、端口）或静态绑定 | 同一张 DHCP Snooping 绑定表或静态绑定 |
| 常见命令 | `ip source check user-bind enable` | `arp anti-attack check user-bind enable`（以设备版本为准） |

**一句话区分**：IPSG 看 IP 报文，DAI 看 ARP 报文，两者都依赖 DHCP Snooping 绑定表。

**记忆**：连 DHCP 服务器端口是信任端口；绑定表用 `display dhcp snooping user-bind all` 看；静态 IP 终端无静态绑定时开启 IPSG 会被丢弃。**考题**：两者分别查什么报文；静态 IP 终端为何不通；绑定表来源。

## B.26 CAR 与 GTS

CAR = Committed Access Rate（承诺访问速率，流量监管）；GTS = Generic Traffic Shaping（通用流量整形）；QoS = Quality of Service（服务质量）；CIR = Committed Information Rate（承诺信息速率）；CBS = Committed Burst Size（承诺突发尺寸）。

| 对比项 | CAR（流量监管） | GTS（流量整形） |
|---|---|---|
| 超速动作 | 直接丢弃，或降级、重标记优先级 | 先放入缓存队列，等待带宽空闲再发送 |
| 是否缓存 | 不缓存 | 缓存，可能增加时延；缓存溢出时仍会丢包 |
| 常见位置 | 接口入方向或出方向，MQC 中 `car` 动作 | 通常配在接口出方向 |

**一句话区分**：CAR 超速就丢或降级、不缓存；GTS 超速先缓存、等空闲再发，用时间换不丢包。

**记忆**：入口限速用 CAR，出口突发削峰用 GTS；CAR 不缓存，GTS 增加时延；MQC 中 `car` 可限速。**考题**：给场景选 CAR 或 GTS；谁增加时延；CAR 超速如何降级重标记。

## B.27 VRRP 优先级与 track

VRRP = Virtual Router Redundancy Protocol（虚拟路由器冗余协议）；VRID = Virtual Router ID（虚拟路由器标识）。

| 对比项 | 规则 |
|---|---|
| 报文与地址 | IP 协议号 112，目的地址 `224.0.0.18`；虚拟 MAC 为 `0000-5e00-01XX`，XX 是 VRID 的十六进制；Master 每 1 秒通告，约 3 秒超时 |
| 默认优先级 | 100，范围 1～254，数值越大越优；接口 IP 等于虚拟 IP 的 IP 拥有者优先级固定为 255，永远是 Master |
| 平局与抢占 | 优先级相同比较接口 IP，大者当选；抢占默认开启，可用 `preempt-mode timer delay` 设置延迟抢占 |
| track 联动 | `vrrp vrid 1 track interface GigabitEthernet0/0/1 reduced 30`：被跟踪上行接口故障时优先级降低 30；也可跟踪 BFD 会话（`track bfd-session`，以设备版本为准） |

**一句话区分**：默认 100、拥有者 255、大者当主、抢占默认开启；track 不直接切主备，而是通过降低优先级让更高优先级的 Backup 抢回 Master。

**记忆**：Master 优先级 120、track reduced 30 后降为 90，低于 Backup 的 100，Backup 抢占接管；未配 track 时上行断开仍当 Master，形成黑洞；VRID 10 对应虚拟 MAC `0000-5e00-010a`。**考题**：算虚拟 MAC；给优先级和 reduced 值问谁当 Master；抢占延迟的影响。

## B.28 VRRP 与 STP 的配合

| 对比项 | VRRP | STP/MSTP |
|---|---|---|
| 解决的问题 | 网关冗余（三层） | 二层环路与冗余链路 |
| 配合要点 | 网关 Master 最好与 STP 根桥是同一台，避免流量绕行；堆叠或集群可替代 VRRP+STP 实现双活 | — |

**一句话区分**：VRRP 管三层网关别挂，STP 管二层链路别环；两者主备角色尽量对齐，避免流量先到 Backup 再绕到 Master。

**记忆**：Master 与 STP 根桥不一致时流量会先到 Backup 再绕到 Master；堆叠或集群加跨设备链路聚合可取消 STP 阻塞、实现双活。**考题**：Master 与根桥不一致的后果；双核心高可用规划；两者各解决哪一层。

:::exam 考试速记
对比题先定维度、再比差异：如 OSPF 与 IS-IS 比封装、标识、层次、指定路由器、同步报文、度量；BGP 属性比方向、范围、默认值、传不传。遇到场景先判断是控制面（路由、LSA、邻居）还是转发面（PBR、VXLAN、CAR/GTS、IPSG/DAI），再定位表项与命令；不确定的参数用 `?` 或「以设备版本为准」兜底。
:::
