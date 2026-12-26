# 附录 A · 术语总表 {#appendix-a}

<p class="chapter-sub">按主题分组，忘了缩写就翻这里；每条给出「英文全称 · 中文译名 · 一句话解释」</p>

:::note 使用说明
本表按 12 个主题分组，收录全书正文出现的主要缩写。每行四个字段：缩写、英文全称、中文译名、一句话解释，解释不超过 40 字，只回答「是什么、干什么用」。第一次遇到某词仍建议回正文读对应章节的「术语逐个讲」，本表用于快速回忆和考前查漏。遇到同名缩写先看 A.13，易混概念看 A.14 与附录 B。
:::

## A.1 通用模型与转发

这一组是各层的公共语言：数据单元、地址、差错报告与排错工具。主线是网络层地址端到端不变、链路层地址逐跳重写。

| 缩写 | 英文全称 | 中文译名 | 一句话解释 |
|---|---|---|---|
| OSI | Open Systems Interconnection Reference Model | 开放系统互联参考模型 | ISO 七层参考模型：物、数、网、传、会、表、应 |
| TCP/IP | Transmission Control Protocol / Internet Protocol | 传输控制协议/互联网协议 | 互联网实际使用的协议族与四层/五层模型 |
| PDU | Protocol Data Unit | 协议数据单元 | 每层数据的统称：比特、帧、包、段、报文 |
| Encapsulation | Encapsulation / Decapsulation | 封装/解封装 | 逐层加首部发出，接收方逐层拆首部 |
| MTU | Maximum Transmission Unit | 最大传输单元 | 链路层一次能承载的最大数据长度，以太网默认 1500 字节 |
| MAC | Media Access Control | 介质访问控制 | 48 位物理地址，二层转发依据，逐跳重写 |
| IP | Internet Protocol | 互联网协议 | 32 位（IPv4）逻辑地址，端到端不变 |
| TCP | Transmission Control Protocol | 传输控制协议 | 面向连接、可靠传输，HTTP 与 BGP 等使用 |
| UDP | User Datagram Protocol | 用户数据报协议 | 无连接、不保证可靠，DHCP 与 VXLAN 等使用 |
| DNS | Domain Name System | 域名系统 | 把域名解析为 IP 地址，使用 UDP/TCP 53 |
| ARP | Address Resolution Protocol | 地址解析协议 | 同一网段内由 IP 求 MAC，请求广播、应答单播 |
| ICMP | Internet Control Message Protocol | 互联网控制报文协议 | 网络层差错报告与探测协议，ping/tracert 基础 |
| TTL | Time To Live | 生存时间 | IP 头 8 位字段，每过一台三层设备减 1，防环 |
| GW | Gateway | 网关 | 终端出网段的第一站，本网段路由器接口地址 |
| LPM | Longest Prefix Match | 最长前缀匹配 | 多条路由都能匹配时选掩码最长的那条 |
| ping | Packet Internet Groper | 网络连通性探测工具 | 发送 ICMP 回显请求，验证 IP 层双向可达 |
| VRP | Versatile Routing Platform | 通用路由平台 | 华为路由与交换设备的网络操作系统 |
| eNSP | Enterprise Network Simulation Platform | 企业网络仿真平台 | 华为网络模拟器，支持 AR/S 系列与抓包 |

## A.2 地址与子网

地址规划要让边界清楚、给汇总留空间；先认掩码与子网划分，再认地址自动分配与转换。

| 缩写 | 英文全称 | 中文译名 | 一句话解释 |
|---|---|---|---|
| CIDR | Classless Inter-Domain Routing | 无类别域间路由 | 任意长度前缀 + 路由汇总的无类地址框架 |
| VLSM | Variable Length Subnet Mask | 变长子网掩码 | 同一大块内按需切出不同大小的子网 |
| FLSM | Fixed Length Subnet Mask | 定长子网掩码 | 所有子网等长的划分方式 |
| Netmask | Subnet Mask | 子网掩码 | 32 位，连续的 1 表示网络位、0 表示主机位 |
| Wildcard | Wildcard Mask | 通配符掩码 | 掩码按位取反；0 必须匹配，1 忽略 |
| 网络地址/广播地址 | Network Address / Broadcast Address | 网络地址/广播地址 | 主机位全 0 是网络地址，全 1 是广播地址 |
| RFC 1918 | Request for Comments 1918 | 私网地址规范 | 10.0.0.0/8、172.16.0.0/12、192.168/16 三段私网 |
| RFC 5737 | Request for Comments 5737 | 文档示例网段 | 192.0.2/24、198.51.100/24、203.0.113/24 |
| P2P | Point-to-Point | 点对点链路 | 一条链路只有两个三层接口，常用 /30 编址 |
| LoopBack | Loopback Interface | 环回接口 | 永远 Up 的虚拟接口，常用 /32，做 Router ID 或测试地址 |
| DHCP | Dynamic Host Configuration Protocol | 动态主机配置协议 | 自动分配 IP、掩码、网关与 DNS，UDP 67/68 |
| DHCP Relay | DHCP Relay | DHCP 中继 | 把客户端广播转为单播，发给跨网段服务器 |
| Lease | Lease | 地址租约 | DHCP 地址使用期限，默认 1 天，过半续租 |
| NAT | Network Address Translation | 网络地址转换 | 私网与公网地址互转，回程靠会话表 |
| NAPT | Network Address Port Translation | 网络地址端口转换 | 同时转换 IP 与端口，多主机共用公网地址 |
| Easy IP | Easy IP | 简单 IP | 华为源 NAT：借用出接口地址，用端口区分会话 |
| NAT Server | NAT Server | 静态目的映射 | 把公网地址端口固定映射到内网服务器 |

## A.3 以太网与交换

交换围绕两件事：用虚拟局域网切广播域，用生成树协议防环；标签、端口规则与选举是高频考点。

| 缩写 | 英文全称 | 中文译名 | 一句话解释 |
|---|---|---|---|
| VLAN | Virtual Local Area Network | 虚拟局域网 | 在一台交换机上按端口划分广播域，VID 12 位（1～4094） |
| VID | VLAN Identifier | VLAN 标识符 | 802.1Q 标签里的 12 位编号，业务可用 1～4094 |
| PVID | Port Default VLAN ID | 端口默认 VLAN ID | 端口收到无标签帧时归入的 VLAN，默认 1 |
| 802.1Q | IEEE 802.1Q | VLAN 标签标准 | 4 字节：TPID 0x8100、PRI 3、CFI 1、VID 12 位 |
| Tagged | Tagged Frame | 带标签帧 | 帧里携带 802.1Q 标签，常见于交换机互联链路 |
| Untagged | Untagged Frame | 不带标签帧 | 普通以太网帧，终端网卡默认只认这种帧 |
| Access | Access Port | 接入口 | 只属于一个 VLAN，收无标签帧、发剥标签 |
| Trunk | Trunk Port | 干道口 | 承载多个 VLAN，默认 PVID 1、默认只放行 VLAN 1 |
| Hybrid | Hybrid Port | 混合口 | 按 tagged / untagged 名单决定出方向标签 |
| VLANIF | VLAN Interface | VLAN 三层接口 | 三层交换机上 VLAN 的网关接口，编号与 VLAN 一致 |
| 广播域 | Broadcast Domain | 广播域 | 一个广播帧能到达的范围，VLAN 与三层接口是边界 |
| Eth-Trunk | Ethernet Trunk | 链路聚合组 | 多条物理链路捆成一条逻辑链路，增带宽、做冗余 |
| LACP | Link Aggregation Control Protocol | 链路聚合控制协议 | IEEE 802.3ad，动态协商链路聚合组成员 |
| STP | Spanning Tree Protocol | 生成树协议 | 802.1D，阻塞冗余链路防环，收敛 30～50 秒 |
| RSTP | Rapid Spanning Tree Protocol | 快速生成树协议 | 802.1w，P/A 握手、边缘端口，端口角色含替代/备份 |
| MSTP | Multiple Spanning Tree Protocol | 多生成树协议 | 802.1s，多实例生成树，不同 VLAN 可走不同根桥 |
| BPDU | Bridge Protocol Data Unit | 桥协议数据单元 | 生成树协议报文，含桥 ID、根路径开销等 |
| Bridge ID | Bridge Identifier | 桥标识 | 2 字节优先级 + 6 字节 MAC，小者为根桥 |
| Root Bridge | Root Bridge | 根桥 | 桥 ID 最小的交换机，所有端口都是指定端口 |
| RP | Root Port | 根端口 | 非根交换机上去往根桥开销最小的唯一端口 |
| DP | Designated Port | 指定端口 | 每条链路负责转发 BPDU 与业务的唯一端口 |
| RPC | Root Path Cost | 根路径开销 | 本端口到根桥的路径总开销，越小越优 |
| Timer | Hello Time / Max Age / Forward Delay | 三个计时器 | 默认 2 秒 / 20 秒 / 15 秒，由根桥下发 |
| Edge Port | Edge Port | 边缘端口 | 直连终端的端口，Up 后立刻转发，不参与生成树计算 |
| MST Region | Multiple Spanning Tree Region | MST 域 | 域名、修订级别、VLAN 映射都相同的交换机组 |
| MSTI | Multiple Spanning Tree Instance | 多生成树实例 | MSTP 中每棵独立生成树的实例，未映射 VLAN 归实例 0 |

## A.4 路由基础与 IGP

路由基础从路由表选路讲到链路状态协议；两条线都是先同步数据库、再各自跑最短路径算法。

| 缩写 | 英文全称 | 中文译名 | 一句话解释 |
|---|---|---|---|
| RIB | Routing Information Base | 路由信息库 | 即路由表，保存所有有效最优路由 |
| FIB | Forwarding Information Base | 转发信息库 | 下发到转发面的表，路由表 Flags 带 D 表示已下发 |
| Preference | Route Preference | 路由优先级 | 直连0、OSPF10、IS-IS15、静态60、RIP100、BGP255 |
| Cost | Cost | 开销 | 同一路由协议内部比较路径好坏的度量 |
| ECMP | Equal-Cost Multi-Path | 等价多路径 | 同目的、同优先级、同开销的多条路由同时转发 |
| Static Route | Static Route | 静态路由 | 手工配置的去往目的网段的路径 |
| Default Route | Default Route | 默认路由 | 0.0.0.0/0，没有更具体匹配时兜底 |
| Floating Static Route | Floating Static Route | 浮动静态路由 | 配较大优先级做备份，主路由失效时才生效 |
| IGP | Interior Gateway Protocol | 内部网关协议 | AS 内部使用的路由协议，如 OSPF、IS-IS、RIP |
| EGP | Exterior Gateway Protocol | 外部网关协议 | AS 之间的路由协议，今天指 BGP；也是早期协议名 |
| RIP | Routing Information Protocol | 路由信息协议 | 距离向量协议，按跳数算路，最大 15 跳 |
| OSPF | Open Shortest Path First | 开放最短路径优先 | 链路状态 IGP，IP 协议号 89，Preference 10 |
| Router ID | Router Identifier | 路由器标识 | 协议内唯一标识一台路由器的 32 位 IPv4 形式数字 |
| Area | OSPF Area | OSPF 区域 | 限制 LSA 泛洪范围，非骨干区域必须连 Area 0 |
| LSA | Link State Advertisement | 链路状态通告 | OSPF 描述链路状态的数据单元，共 1～5、7 类 |
| LSDB | Link State Database | 链路状态数据库 | 区域内所有 LSA 的集合，同区域一致 |
| LS Type | Link State Type | LSA 类型 | 1 路由器、2 网络、3 汇总、4 ASBR 汇总、5 外部、7 NSSA |
| Type 1 / 2 LSA | Router-LSA / Network-LSA | 路由器 LSA / 网络 LSA | 一类描述路由器直连链路，二类由 DR 描述广播网段 |
| Type 3 / 4 / 5 / 7 LSA | Summary / ASBR-Summary / AS-External / NSSA-LSA | 汇总/ASBR 汇总/外部/NSSA LSA | 三类跨区汇总，四类定位 ASBR，五类外部，七类 NSSA 内 |
| ABR | Area Border Router | 区域边界路由器 | 连接多个区域（至少一个 Area 0），产生三类 LSA |
| ASBR | AS Boundary Router | 自治系统边界路由器 | 引入外部路由，产生五类 LSA |
| DR / BDR | Designated Router / Backup Designated Router | 指定路由器 / 备份指定路由器 | 广播网段选出的转发与 LSA 生成者，不可抢占 |
| Network Type | OSPF Network Type | OSPF 网络类型 | Broadcast、P2P、NBMA、P2MP；前两者之外选 DR 规则不同 |
| SPF | Shortest Path First | 最短路径优先 | Dijkstra 算法，以本机为根在 LSDB 上算最短路 |
| Hello | Hello Packet | 问候报文 | 发现并维持 OSPF 邻居，广播网默认 10 秒、Dead 40 秒 |
| DD / LSR / LSU / LSAck | Database Description / Link State Request / Update / Acknowledgment | 数据库描述/请求/更新/确认 | 同步 LSDB 的四种报文，DD 传摘要，LSU 传完整 LSA |
| Neighbor State | Neighbor State Machine | 邻居状态机 | 七个状态，从 Down 到 Full 逐步建立邻接 |
| Stub / Totally Stub | Stub Area / Totally Stubby Area | 末梢区域 / 完全末梢区域 | 拒绝四、五类 LSA；完全末梢连三类也挡掉，只留默认路由 |
| NSSA | Not-So-Stubby Area | 非完全末梢区域 | 拒绝四、五类，允许七类，ABR 把七类翻译成五类 |
| Totally NSSA | Totally Not-So-Stubby Area | 完全非完全末梢区域 | 在 NSSA 基础上挡掉三类，ABR 自动下发三类默认路由 |
| E / N / P Bit | External / NSSA / Propagate Bit | 外部/ NSSA/ 传播位 | E 位标识能否收五类，N 位标识 NSSA，P 位允许七类翻译 |
| ABR / ASBR Summary | ABR Summary / ASBR Summary | 区域间汇总 / 外部路由汇总 | ABR 汇总三类 LSA，ASBR 汇总五类 LSA，均可配 NULL0 防环 |
| VLink | Virtual Link | 虚连接 | 穿过传输区域把未直连 Area 0 的区域逻辑接回骨干 |
| NULL0 | Null 0 Interface | 空接口 0 | 指向它的报文被丢弃，常接汇总路由防环 |
| IS-IS | Intermediate System to Intermediate System | 中间系统到中间系统 | 链路状态 IGP，直接在数据链路层封装 |
| NET | Network Entity Title | 网络实体标题 | Area ID + System ID（6 字节）+ NSEL（00） |
| System ID | System Identifier | 系统标识 | IS-IS 域内唯一标识路由器的 6 字节字段 |
| L1 / L2 / L1-2 | Level-1 / Level-2 / Level-1-2 | 第一级 / 第二级 / 第一二级 | IS-IS 路由器级别，决定邻接范围与 LSDB 数量 |
| DIS | Designated Intermediate System | 指定中间系统 | IS-IS 广播网段的指定路由器，无 BDR、可抢占 |
| IIH | IS-IS Hello | IS-IS 问候报文 | 发现并维持 IS-IS 邻居，分 L1/L2 LAN 与 P2P 三种 |
| LSP（IS-IS） | Link State PDU | 链路状态报文 | IS-IS 的链路状态通告，区别于 MPLS 的标签交换路径 |
| LSPID | Link State PDU Identifier | 链路状态报文标识符 | 格式 SystemID.PseudonodeID-FragmentID |
| CSNP / PSNP | Complete / Partial Sequence Number PDU | 完全 / 部分序列号报文 | IS-IS 数据库同步报文，CSNP 由 DIS 周期发送 |
| ATT / OL / P | Attached / Overload / Partition Repair Bit | 附着位 / 过载位 / 分区修复位 | ATT 让 L1 生成默认路由，OL 表示不做中转，P 位了解即可 |
| Up/Down | Up/Down Bit | 上/下行位 | 0 表示来自 L1 可向 L2 渗透，1 表示 L2 下发禁止回灌 |
| Metric | IS-IS Metric | IS-IS 度量值 | 窄度量接口 1～63，宽度量 32 位，用 cost-style 切换 |
| Route Leak | Route Leaking | 路由渗透 | L1-2 把部分 L2 路由引入 L1，需配策略过滤 |

## A.5 BGP

边界网关协议是路径向量协议；重点记报文与状态、属性分类、选路与扩展。

| 缩写 | 英文全称 | 中文译名 | 一句话解释 |
|---|---|---|---|
| BGP | Border Gateway Protocol | 边界网关协议 | 路径向量协议，基于 TCP 179，华为 Preference 255 |
| AS | Autonomous System | 自治系统 | 统一管理、统一策略的一组网络，用 AS 号标识 |
| ASN | Autonomous System Number | 自治系统号 | 标识 AS 的编号，64512～65534 为私有号 |
| eBGP / iBGP | External / Internal Border Gateway Protocol | 外部 / 内部 BGP | 不同 AS 间的邻居 / 同一 AS 内的邻居 |
| Peer | BGP Peer | BGP 对等体 | 互建 BGP 会话的两台设备，华为用 peer 命令指定 |
| Path Vector | Path-Vector Routing | 路径向量路由 | 通告携带完整 AS 序列，用于防环与策略选路 |
| Open | Open Message | 打开报文 | 建邻第一个报文，协商版本、AS 号、Hold Time 与能力 |
| Keepalive | Keepalive Message | 保活报文 | 默认 60 秒发送，仅 19 字节公共头，维持邻居 |
| Update | Update Message | 更新报文 | 唯一通告与撤销路由的报文，带属性与 NLRI |
| Notification | Notification Message | 通知报文 | 报告错误并立即关闭邻居，含错误码与子码 |
| BGP State | BGP Finite State Machine | BGP 有限状态机 | 从 Idle 到 Established 共六个状态 |
| NLRI | Network Layer Reachability Information | 网络层可达性信息 | BGP Update 中携带的目的前缀，自带前缀长度 |
| AS_Path | AS Path | AS 路径 | 路由经过的 AS 号序列，左近右远，用于防环与选路 |
| Origin | Origin Attribute | 起源属性 | 路由来源：i（network）、e（EGP）、?（import-route） |
| Next_Hop | Next Hop | 下一跳属性 | BGP 路由的下一跳，必须可达路由才有效 |
| Local_Pref | Local Preference | 本地优先级 | 仅在 iBGP 内传递，大者优，默认 100 |
| MED | Multi-Exit Discriminator | 多出口鉴别器 | 可选非传递，小者优，默认 0，默认只比较同邻 AS |
| Community | Community | 团体属性 | 32 位标签（AS:NN），默认不传，知名值 no-export 等 |
| Well-known Community | Well-Known Community | 知名团体 | internet、no-export、no-advertise 等知名团体 |
| PrefVal | Preferred Value | 首选值 | 华为私有，仅本地有效，大者优，第一步选路 |
| 公认必遵 | Well-known Mandatory | 公认必遵 | 每条 Update 必须携带：Origin、AS_Path、Next_Hop |
| 公认自决 | Well-known Discretionary | 公认自决 | 所有实现认识但可省略：Local_Pref、Atomic Aggregate |
| 可选传递 | Optional Transitive | 可选传递 | 不认识也继续传：Community、Aggregator，置 Partial 位 |
| 可选非传递 | Optional Non-transitive | 可选非传递 | 不认识就丢弃：MED、Originator ID、Cluster List |
| Aggregator | Aggregator | 聚合者 | 可选传递，记录发起聚合的 AS 号与 Router ID |
| Client / Non-client | Client / Non-client | 客户 / 非客户 | RR 的两种 iBGP 邻居角色，决定反射规则 |
| RR | Route Reflector | 路由反射器 | 打破 iBGP 全连接，按 Client/Non-client 规则反射路由 |
| Cluster / Cluster ID | Route Reflection Cluster / Identifier | 反射簇 / 簇标识 | 一台 RR 及其 Client 组成簇，默认用 RR 的 Router ID |
| Originator ID | Originator ID | 发起者标识 | RR 添加，记录原始发起者 Router ID，用于防环 |
| Cluster List | Cluster List | 簇列表 | RR 添加，记录经过的簇 ID 序列，用于防环 |
| Confederation | Confederation | 联邦 | 把大 AS 拆成多个私有子 AS，对外只暴露联邦 ID |
| AS_Confed_Sequence | AS Confederation Sequence | 联邦 AS 序列 | 联邦内记录子 AS 序列，对外隐藏且不计入 AS_Path 长度 |
| 水平分割 | iBGP Split Horizon | iBGP 水平分割 | 从 iBGP 邻居学到的路由不再传给其他 iBGP 邻居 |
| MP-BGP | Multiprotocol BGP | 多协议 BGP | BGP 多地址族扩展，用于 VPNv4、EVPN、IPv6 等 |

## A.6 路由策略与重分发

策略分清匹配工具与执行工具；策略路由处理数据包，重分发盯住路由标记与空接口防环。

| 缩写 | 英文全称 | 中文译名 | 一句话解释 |
|---|---|---|---|
| ACL | Access Control List | 访问控制列表 | 顺序匹配、命中即停、隐含拒绝；编号 2000/3000/4000/5000 |
| Rule | Rule | 规则 | ACL 中的一行 permit/deny，编号小者先匹配 |
| 基本/高级 ACL | Basic / Advanced ACL | 基本 / 高级访问控制列表 | 基本 2000 只匹配源 IP，高级 3000 可匹配协议与端口 |
| ip-prefix | IP Prefix List | IP 前缀列表 | 按网络地址 + 掩码长度范围精确匹配路由 |
| community-list | Community List | 团体列表 | 按 Community 值匹配 BGP 路由，供策略调用 |
| as-path-filter | AS Path Filter | AS 路径过滤器 | 用正则匹配 AS_Path，如 ^65002_ 表示以 65002 开头 |
| route-policy | Route Policy | 路由策略 | 多个 node，if-match 匹配、apply 修改属性 |
| node / if-match / apply | Node / If-match / Apply | 节点 / 匹配 / 动作 | node 间为或、if-match 间为与，命中即停，全不中默认拒绝 |
| filter-policy | Filter Policy | 过滤策略 | 只能过滤不能改属性，分 import/export |
| PBR | Policy-Based Routing | 策略路由 | 按数据包匹配改转发，不改路由表 |
| MQC | Modular QoS Command-Line | 模块化 QoS 命令行 | classifier + behavior + policy 三件套 |
| Tag | Route Tag | 路由标记 | 不参与选路的记号，用于双点双向重分发防环 |
| 双点双向重分发 | Dual-Point Bidirectional Redistribution | 双点双向重分发 | 两台 ASBR 同时互引路由，易生次优与环路，用 Tag 防环 |
| import-route | Import Route | 路由引入 | 把其他协议或直连/静态路由重分发进当前协议 |
| Aggregate | BGP Route Aggregation | BGP 路由聚合 | aggregate 命令合成汇总路由，本地生成 NULL0 防环 |
| detail-suppressed | Detail-Suppressed | 抑制明细 | 聚合时只通告汇总路由，不发布被覆盖的明细 |

## A.7 组播

组播记地址映射、加组、建树与扩展；密集模式先泛洪再剪枝，稀疏模式经汇聚点建树。

| 缩写 | 英文全称 | 中文译名 | 一句话解释 |
|---|---|---|---|
| Multicast | Multicast | 组播 | 一对多通信，源发一份、网络分叉处复制 |
| 组播地址 | Multicast Address | 组播地址 | 224.0.0.0/4；224.0.0.0/24 本地，239.0/8 管理 |
| 组播 MAC 映射 | Multicast MAC Mapping | 组播 MAC 映射 | 固定前缀 01-00-5E 加低 23 位，32 个组地址撞同一 MAC |
| IGMP | Internet Group Management Protocol | 互联网组管理协议 | 主机与本地组播路由器之间的组管理协议，协议号 2 |
| IGMPv1 / v2 / v3 | IGMP version 1 / 2 / 3 | IGMP 第 1/2/3 版 | v2 增加离开与查询器选举，v3 支持源过滤 |
| IGMP Snooping | IGMP Snooping | IGMP 侦听 | 交换机侦听 IGMP，建立组到端口表，避免二层泛洪 |
| PIM | Protocol Independent Multicast | 协议无关组播 | 路由器之间的组播路由协议，协议号 103 |
| PIM-DM | PIM Dense Mode | 密集模式 | 推模式：泛洪—剪枝—断言，周期重复 |
| PIM-SM | PIM Sparse Mode | 稀疏模式 | 拉模式：RP 汇聚、RPT、Register、SPT 切换 |
| RP | Rendezvous Point | 汇聚点 | PIM-SM 中源与接收者汇合的节点 |
| BSR | Bootstrap Router | 引导路由器 | 收集并分发 C-RP 信息，帮助全网选出 RP |
| RPF | Reverse Path Forwarding | 逆向路径转发 | 组播入接口必须是去往源（或 RP）的单播出接口 |
| RPT / SPT | RP-Tree / Shortest Path Tree | 共享树 / 最短路径树 | (*,G) 以 RP 为根的树 / (S,G) 以源为根的树 |
| (*,G) / (S,G) | Any-Source Tree / Source-Specific Tree | 共享树表项 / 源树表项 | (*,G) 只知组与 RP，(S,G) 指定源与组 |
| Register | Register Message | 注册报文 | 源侧 DR 把组播流单播封装给 RP 的 PIM 报文 |
| Prune / Graft / Assert | Prune / Graft / Assert | 剪枝 / 嫁接 / 断言 | DM 剪掉无接收者分支、快速恢复，重复转发时选唯一者 |
| MSDP | Multicast Source Discovery Protocol | 组播源发现协议 | 在 RP 间同步源活跃信息，TCP 639 |
| Anycast RP | Anycast Rendezvous Point | 任播汇聚点 | 多台 RP 共用任播地址，靠 MSDP 同步源信息 |
| BUM | Broadcast, Unknown unicast, Multicast | 广播、未知单播、组播 | 二层需要泛洪的三类流量 |

## A.8 MPLS 与 MPLS VPN

标签交换在边缘分类、核心按标签转发；虚拟专用网分清隔离实例、路由区分符、路由目标与两层标签。

| 缩写 | 英文全称 | 中文译名 | 一句话解释 |
|---|---|---|---|
| MPLS | Multiprotocol Label Switching | 多协议标签交换 | 用短标签替代逐跳最长匹配的转发技术 |
| LSR / LER | Label Switching Router / Label Edge Router | 标签交换路由器 / 标签边缘路由器 | 核心标签路由器 / 边缘压弹标签的路由器 |
| LSP（MPLS） | Label Switched Path | 标签交换路径 | 一串标签转发路径，区别于 IS-IS 的 LSP 报文 |
| FEC | Forwarding Equivalence Class | 转发等价类 | 以相同方式转发的一组报文，通常是一个路由前缀 |
| LIB | Label Information Base | 标签信息库 | LSR 控制平面的标签绑定表，由 LDP 学习形成 |
| LFIB | Label Forwarding Information Base | 标签转发表 | 转发面按入标签查表，决定换标签、出接口与动作 |
| ILM | Incoming Label Map | 入标签映射表 | 出口 PE 按内层标签找对应 VRF 的映射表 |
| LSR ID | Label Switching Router Identifier | 标签交换路由器标识 | MPLS 控制平面唯一标识，通常用 LoopBack 地址 |
| Upstream / Downstream | Upstream / Downstream | 上游 / 下游 | 标签由下游分配并通告，上游使用 |
| Label Stack | Label Stack | 标签栈 | 多个 4 字节标签叠放，外层决定核心转发 |
| Push / Swap / Pop | Push / Swap / Pop | 压入 / 交换 / 弹出 | 入口压标签，中间换标签，出口或倒数第二跳弹标签 |
| 保留标签 0 / 3 | Explicit Null / Implicit Null | 显式空标签 / 隐式空标签 | 0 保留标签头做显式空，3 为隐式空、由上一跳直接弹出 |
| LDP | Label Distribution Protocol | 标签分发协议 | 分发「前缀 ↔ 标签」映射，UDP 646 发现、TCP 646 会话 |
| DU / DoD | Downstream Unsolicited / Downstream on Demand | 下游自主 / 下游按需 | 下游主动通告为默认 DU，上游请求才发为 DoD |
| PHP | Penultimate Hop Popping | 倒数第二跳弹出 | 倒数第二跳把隐式空标签弹出，出口收纯 IP 包 |
| TE | Traffic Engineering | 流量工程 | 按带宽、时延或策略选路，LDP 本身做不到 |
| L3VPN | Layer 3 Virtual Private Network | 三层虚拟专用网 | 运营商在共享网络上提供三层路由隔离的业务 |
| VPN | Virtual Private Network | 虚拟专用网络 | 共享网络上的逻辑专用网络 |
| VRF | Virtual Routing and Forwarding | 虚拟路由转发实例 | PE 上隔离的路由表与接口集合，接口绑定会清除原 IP |
| RD | Route Distinguisher | 路由区分符 | 64 位，加在前缀前保证 VPNv4 前缀唯一，不参与选路 |
| RT | Route Target | 路由目标 | 64 位扩展团体，Export 打标、Import 匹配决定导入哪个 VRF |
| CE / PE / P | Customer Edge / Provider Edge / Provider | 客户边缘 / 运营商边缘 / 运营商核心 | CE 不懂 VPN，PE 是大脑，P 只按外层标签转发 |
| VPNv4 | VPN IPv4 | VPN IPv4 地址族 | MP-BGP 的 VPNv4 地址族，AFI 1 SAFI 128 |
| Two-Label Stack | Two-Label Stack | 两层标签栈 | 外层 LDP 到对端 PE，内层 BGP 标识 VRF |

## A.9 IPv6

第 6 版互联网协议记三类前缀、邻居发现与两种自动配置；路由侧记第 3 版开放最短路径优先与多协议扩展。

| 缩写 | 英文全称 | 中文译名 | 一句话解释 |
|---|---|---|---|
| IPv6 | Internet Protocol version 6 | 互联网协议第 6 版 | 128 位地址，取消广播，内置自动配置 |
| GUA | Global Unicast Address | 全球单播地址 | 前缀 2000::/3，全球可路由，文档用 2001:db8::/32 |
| LLA | Link-Local Address | 链路本地地址 | 前缀 fe80::/10，本地链路有效，路由协议建邻居用 |
| ULA | Unique Local Address | 唯一本地地址 | 前缀 fc00::/7，内部私有地址，不能在公网路由 |
| 组播/任播 | Multicast / Anycast | 组播 / 任播 | ff00::/8 为组播，任播把同一地址配在多台设备上 |
| 特殊地址 | Loopback / Unspecified | 环回 / 未指定地址 | ::1/128 为环回，::/128 为未指定，::/0 为默认路由 |
| 双冒号压缩 | Double Colon Compression | 双冒号压缩 | 连续全零组可省略为 ::，整个地址只能出现一次 |
| NDP | Neighbor Discovery Protocol | 邻居发现协议 | ICMPv6 实现的 RS/RA/NS/NA，替代 ARP 与路由器发现 |
| RS / RA | Router Solicitation / Router Advertisement | 路由器请求 / 路由器通告 | 主机请求路由器、路由器通告前缀与默认网关 |
| NS / NA | Neighbor Solicitation / Neighbor Advertisement | 邻居请求 / 邻居应答 | 地址解析与 DAD 用 |
| RA 标志 | A / M / O Flags | A / M / O 标志 | A 允许 SLAAC，M 用有状态 DHCPv6，O 取其他参数 |
| SLAAC | Stateless Address Autoconfiguration | 无状态地址自动配置 | 用 RA 的 /64 前缀 + 接口标识自动生成 GUA |
| DAD | Duplicate Address Detection | 重复地址检测 | 用 NS 检查地址是否冲突 |
| EUI-64 | Extended Unique Identifier 64-bit | 64 位扩展唯一标识符 | MAC 中间插 FF:FE，并把第一字节第 7 位取反 |
| DHCPv6 | Dynamic Host Configuration Protocol for IPv6 | IPv6 动态主机配置协议 | 有状态分配地址，无状态只下发 DNS 等参数 |
| OSPFv3 | OSPF version 3 | OSPF 第 3 版 | 基于链路、LLA 建邻居、Router ID 仍 32 位 IPv4 |
| Link-LSA / Intra-Area-Prefix-LSA | Link-LSA / Intra-Area-Prefix-LSA | 链路 LSA / 区域内前缀 LSA | OSPFv3 新增，分别携带链路本地信息与 IPv6 前缀 |
| BGP4+ | BGP for IPv6 | 支持 IPv6 的 BGP | 借 MP-BGP 的 REACH/UNREACH 属性携带 IPv6 前缀 |
| Dual Stack | Dual Stack | 双栈 | 设备同时运行 IPv4 与 IPv6 协议栈 |
| 过渡技术 | Transition Technologies | 过渡技术 | 双栈最推荐；另有 6to4、ISATAP、NAT64 等隧道与转换方案 |

## A.10 VXLAN 与 EVPN

虚拟可扩展局域网把二层帧封装进三层底层网络；大规模控制面用以太网虚拟专用网同步可达性。

| 缩写 | 英文全称 | 中文译名 | 一句话解释 |
|---|---|---|---|
| VXLAN | Virtual eXtensible Local Area Network | 虚拟可扩展局域网 | 把二层帧封装进 UDP（4789），用 24 位 VNI 标识租户 |
| VTEP | VXLAN Tunnel End Point | VXLAN 隧道端点 | 负责 VXLAN 封装与解封装，通常在 Leaf 上 |
| VNI | VXLAN Network Identifier | VXLAN 网络标识 | 24 位，约 1677 万个，对应一个二层广播域（BD） |
| NVE | Network Virtualization Edge | 网络虚拟化边缘 | 华为设备上的 VTEP 接口（Nve 接口） |
| Underlay / Overlay | Underlay / Overlay Network | 底层网络 / 叠加网络 | 物理 IP 网络负责 VTEP 互通，虚拟网络承载租户 |
| BD | Bridge Domain | 桥域 | 华为 CE 上承载 VXLAN 二层广播域的容器，与 VNI 绑定 |
| Vbdif | Virtual Bridge Domain Interface | 虚拟桥域接口 | BD 的三层网关接口，作用相当于 VLANIF |
| FDB | Forwarding Database | 转发数据库 | MAC 到本地端口或远端 VTEP 的映射表 |
| Flood-and-Learn | Flood and Learn | 泛洪学习 | 传统 VXLAN 靠数据面泛洪并学习源 MAC，规模大时改用 EVPN |
| 头端复制 | Ingress Replication | 头端复制 | 入口 VTEP 把 BUM 报文分别单播复制给同 VNI 的其他 VTEP |
| EVPN | Ethernet VPN | 以太网 VPN | 用 MP-BGP 做控制面的二层/三层 VPN 技术 |
| Type 1 | Ethernet Auto-Discovery | 以太自动发现路由 | 多归 ES 的快速收敛与别名 |
| Type 2 | MAC/IP Advertisement | MAC/IP 通告路由 | 通告 MAC/IP 可达性，二层转发依据 |
| Type 3 | Inclusive Multicast Ethernet Tag | 包含组播以太标签路由 | 发现同 VNI 的 VTEP，建立 BUM 头端复制列表 |
| Type 4 | Ethernet Segment | 以太段路由 | 多归场景选举 DF 指定转发者 |
| Type 5 | IP Prefix | IP 前缀路由 | 通告 IP 前缀，用于跨子网三层转发 |
| ES / ESI | Ethernet Segment / Ethernet Segment Identifier | 以太段 / 以太段标识 | 多归接入的一组链路与 Leaf 构成 ES，ESI 唯一标识它 |
| DF | Designated Forwarder | 指定转发者 | 多归 ES 上负责转发 BUM 流量的 Leaf |
| 集中式/分布式网关 | Centralized / Distributed Gateway | 集中式 / 分布式网关 | 前者网关集中在核心或专用 Leaf，后者每台 Leaf 都是网关 |

## A.11 自动化、安全与可靠性

这一组按三条线查：自动化、安全、可靠性；先记每项解决什么问题，再记端口、默认值与关键词。

| 缩写 | 英文全称 | 中文译名 | 一句话解释 |
|---|---|---|---|
| SDN | Software-Defined Networking | 软件定义网络 | 控制面与转发面分离、集中编排的网络架构 |
| NETCONF | Network Configuration Protocol | 网络配置协议 | 基于 SSH 830、XML RPC 的配置协议 |
| YANG | Yet Another Next Generation | 数据建模语言 | 定义配置与状态数据结构的建模语言 |
| RESTCONF | Representational State Transfer Configuration Protocol | 表述性状态转移配置协议 | 把 YANG 数据映射为 HTTPS 资源，用 GET/PUT 等操作 |
| RPC | Remote Procedure Call | 远程过程调用 | NETCONF 把 get、edit-config 等操作抽象为 RPC |
| SNMP | Simple Network Management Protocol | 简单网络管理协议 | 传统轮询式网络管理协议（拉模式），UDP 161/162 |
| Telemetry | Network Telemetry | 网络遥测 | 设备主动上报运行数据（gRPC），推模式 |
| gRPC / Protobuf | gRPC / Protocol Buffers | 远程过程调用框架 / 协议缓冲区 | Telemetry 常用传输框架与高效编码格式 |
| netmiko | Multi-vendor SSH CLI Automation Library | 多厂商 SSH 命令行自动化库 | Python 用 SSH 登录设备敲 CLI，返回文本需自行解析 |
| ncclient | NETCONF Client Library | NETCONF 客户端库 | Python 发 XML RPC 与 NETCONF 设备交互 |
| Ansible | Ansible | 开源自动化编排工具 | 无代理，用 YAML 剧本经 SSH/NETCONF 批量配置，天然幂等 |
| YAML | YAML Ain't Markup Language | YAML 数据格式 | 用缩进表示层级，Ansible 的清单与剧本都用它写 |
| Idempotency | Idempotency | 幂等性 | 同一操作重复执行结果一致，设备状态不漂移 |
| NCE | Network Cloud Engine | 网络云引擎 | 华为 iMaster NCE 控制器，按园区/数据中心/广域分场景 |
| VRRP | Virtual Router Redundancy Protocol | 虚拟路由器冗余协议 | 虚拟 IP + 虚拟 MAC 做网关冗余，协议号 112 |
| VRID | Virtual Router ID | 虚拟路由器标识 | 1～255，同组路由器用同一 VRID 与虚拟 IP |
| Master / Backup | Master / Backup | 主路由器 / 备份路由器 | 主路由器转发并周期通告，备份监听并在超时后接管 |
| DHCP Snooping | DHCP Snooping | DHCP 侦听 | 监听 DHCP 生成绑定表，区分信任与非信任端口 |
| IPSG | IP Source Guard | IP 源地址防护 | 检查 IP 报文源 IP/MAC/端口与绑定表是否一致 |
| DAI | Dynamic ARP Inspection | 动态 ARP 检测 | 检查 ARP 报文与绑定表是否一致 |
| Port Security | Port Security | 端口安全 | 限制 MAC 数，违规动作 protect/restrict/shutdown |
| URPF | Unicast Reverse Path Forwarding | 单播逆向路径转发 | 用源地址反向查路由防源地址伪造，分严格与松散模式 |
| AAA | Authentication, Authorization, Accounting | 认证、授权、计费 | 集中式身份认证与权限、审计框架 |
| RADIUS | Remote Authentication Dial-In User Service | 远程认证拨号用户服务 | UDP 1812/1813，认证授权合一，不支持命令级授权 |
| HWTACACS | Huawei Terminal Access Controller Access-Control System | 华为终端访问控制器访问控制系统 | TCP 49，认证授权计费分离，支持命令级授权 |
| QoS | Quality of Service | 服务质量 | 拥塞时按优先级保障关键业务 |
| DiffServ / IntServ | Differentiated Services / Integrated Services | 区分服务 / 综合服务 | DiffServ 边缘打标核心排队，是主流；IntServ 按流预留资源 |
| DSCP | Differentiated Services Code Point | 差分服务代码点 | IP 头 6 位标记，EF 46 语音、AF41 34 视频 |
| CoS | Class of Service | 服务等级 | VLAN 标签里的 3 位优先级，取值 0～7 |
| IP Precedence | IP Precedence | IP 优先级 | ToS 前 3 位，DSCP 的前身，取值 0～7 |
| PQ / WFQ / WRR / DRR | Priority / Weighted Fair / Weighted Round Robin / Deficit Round Robin Queuing | 优先/加权公平/加权轮询/赤字轮询队列 | PQ 保证时延可能饿死低优先级，常用 PQ+WFQ 或 PQ+WRR |
| Tail Drop / WRED | Tail Drop / Weighted Random Early Detection | 尾丢弃 / 加权随机早期检测 | 队列满直接丢 / 将满时按优先级随机丢，避免 TCP 全局同步 |
| CAR / GTS | Committed Access Rate / Generic Traffic Shaping | 承诺访问速率 / 通用流量整形 | 超速丢弃的监管 / 超速缓存的整形 |
| NTP | Network Time Protocol | 网络时间协议 | UDP 123 同步时钟，stratum 越小越权威 |
| GRE | Generic Routing Encapsulation | 通用路由封装 | 协议号 47，把一种协议封装进 IP，本身不加密 |
| IPsec | Internet Protocol Security | IP 安全协议族 | 为 IP 报文提供加密与认证，常与 GRE 组合 |
| BFD | Bidirectional Forwarding Detection | 双向转发检测 | 毫秒级故障检测，通知上层协议切换，检测时间 = 间隔 × 倍数 |
| GR | Graceful Restart | 平滑重启 | 协议重启时邻居 Helper 保留路由、转发不中断 |
| NSF | Non-Stop Forwarding | 不间断转发 | 控制面故障时转发面持续转发的能力 |
| NSR | Non-Stop Routing | 不间断路由 | 双主控热备，主控倒换邻居无感知 |
| iStack | Intelligent Stack | 智能堆叠 | 多台盒式交换机虚拟成一台逻辑交换机 |
| CSS | Cluster Switch System | 集群交换机系统 | 两台框式交换机集群成一台逻辑设备 |
| MAD | Multi-Active Detection | 多主检测 | 堆叠/CSS 分裂时检测双主并处理 |

## A.12 常用端口与协议号速查

考前遮住右列自测：先记高频端口，再记常见网络层协议号。

| 协议 / 报文 | 端口或协议号 | 传输层 |
|---|---|---|
| SSH | 22 | TCP |
| Telnet | 23 | TCP |
| DNS | 53 | UDP/TCP |
| DHCP | 服务器 67、客户端 68 | UDP |
| TFTP | 69 | UDP |
| HTTP / HTTPS | 80 / 443 | TCP |
| SNMP | 161（代理）、162（Trap） | UDP |
| NTP | 123 | UDP |
| BGP | 179 | TCP |
| NETCONF | 830 | TCP（SSH） |
| LDP 发现 / 会话 | 646 / 646 | UDP / TCP |
| RADIUS 认证 / 计费 | 1812 / 1813 | UDP |
| HWTACACS | 49 | TCP |
| VXLAN | 4789 | UDP |
| MSDP | 639 | TCP |
| BFD 控制 / Echo | 3784 / 3785 | UDP |
| OSPF / OSPFv3 | 协议号 89 | IP |
| PIM | 协议号 103 | IP |
| GRE | 协议号 47 | IP |
| VRRP | 协议号 112 | IP（组播 224.0.0.18） |
| IGMP | 协议号 2 | IP |
| ICMP / ICMPv6 | 协议号 1 / 58 | IP |
| TCP / UDP | 协议号 6 / 17 | IP |

## A.13 缩写同名辨析

同一缩写在不同协议里可能完全不同。判断方法只有一条：看上下文里它描述的是报文、角色、表项还是地址。

| 缩写 | 含义一 | 含义二（及更多） | 判别方法 |
|---|---|---|---|
| LSP | IS-IS 的 Link State PDU（链路状态报文） | MPLS 的 Label Switched Path（标签交换路径） | 看上下文是泛洪拓扑报文还是标签转发路径 |
| LSR | OSPF 的 Link State Request（链路状态请求报文） | MPLS 的 Label Switching Router（标签交换路由器） | 与 DD、LSU、LSAck 并列时是报文；与 LER、LDP 并列时是设备 |
| RP | STP 的 Root Port（根端口） | PIM-SM 的 Rendezvous Point（汇聚点） | 生成树选举里是端口；组播里是源与接收者汇合点 |
| ES | OSI/IS-IS 的 End System（端系统，主机） | EVPN 的 Ethernet Segment（以太段） | IS-IS 讨论的是主机与路由器，EVPN 讨论的是多归接入 |
| P | CE/PE/P 中的 Provider（运营商核心设备） | NSSA 七类 LSA 的 P-bit（传播位）、IS-IS 的 P 位（分区修复位） | 看是角色、LSA 选项字段还是 LSP 头部控制位 |
| DR | OSPF 的 Designated Router（指定路由器） | PIM 的 Designated Router（指定路由器） | 名称相同但协议不同：OSPF 管 LSA 生成，PIM 管本地组播转发 |
| RPC | STP 的 Root Path Cost（根路径开销） | NETCONF 的 Remote Procedure Call（远程过程调用） | 生成树里是开销数值；自动化里是 XML 操作调用 |
| DF | EVPN 的 Designated Forwarder（指定转发者） | IP 头中的 Don't Fragment（不分片标志位） | 多归 ES 场景是转发者；分片与 MTU 场景是标志位 |
| LS Type / LSA 类型 | OSPF 的 LSA 类型字段（1～7 类） | IS-IS 的 LSP 类型（L1/L2） | OSPF 是 LSA 类别，IS-IS 是路由器级别与泛洪范围 |

## A.14 易混缩写对照

把成对概念放在一起比，比单独背定义更有效。下表只抓核心区别与一句记法，做错的题再回正文展开。

| 概念对 | 核心区别 | 一句话记法 |
|---|---|---|
| Preference / Cost | Preference 跨协议比可信度，Cost 同协议内比路径好坏 | 先比来源可信度，再比路径开销 |
| Local_Pref / MED / PrefVal | Local_Pref 管内 AS 出口，MED 给相邻 AS 选入口，PrefVal 仅本机有效 | 出方向 Local_Pref，入方向 MED，本机 PrefVal |
| RD / RT | RD 只保证 VPNv4 前缀唯一，不选路；RT 决定路由导入导出哪个 VRF | RD 管唯一，RT 管发给谁 |
| VRF / VLAN / BD / VNI | VRF 隔离三层路由表，VLAN 隔离二层广播域，BD 对应 VNI | VRF 三层隔离，VLAN/BD 二层隔离，VNI 是 VXLAN 租户号 |
| RIB / FIB / LSDB | RIB 是路由表，FIB 下发转发面，LSDB 是链路状态数据库 | 路由表选路，FIB 转发，LSDB 画拓扑 |
| ACL / ip-prefix | ACL 看地址范围不看掩码长度，ip-prefix 同时匹配前缀与掩码长度范围 | 过滤主机用 ACL，精确匹配路由用 ip-prefix |
| filter-policy / route-policy | filter-policy 只能过滤，route-policy 可 if-match 并 apply 改属性 | 只挡不改用 filter-policy，要改属性用 route-policy |
| PBR / MQC | PBR 按数据包策略改下一跳，MQC 用 classifier/behavior/policy 做 QoS 与重定向 | PBR 管转发去向，MQC 管流分类与处理 |
| LDP / IGP | IGP 负责算路，LDP 只分发「前缀 ↔ 标签」映射并跟随 IGP | IGP 算路，LDP 分标签 |
| LIB / LFIB / ILM | LIB 是控制面标签绑定表，LFIB 是转发面标签转发表，ILM 是入标签到 VRF 的映射 | 控制面 LIB，转发面 LFIB，VPN 内层 ILM |
| GR / NSF / NSR | GR 靠邻居 Helper 保留路由，NSF 是转发不中断能力，NSR 靠双主控热备 | GR 求邻居，NSF 保转发，NSR 靠双主控 |
| DHCP Snooping / IPSG / DAI | Snooping 生成绑定表，IPSG 查 IP 报文，DAI 查 ARP 报文 | 一张绑定表，IPSG 看 IP，DAI 看 ARP |
| RADIUS / HWTACACS | RADIUS 用 UDP，认证授权合一；HWTACACS 用 TCP，支持命令级授权 | 要细粒度命令授权选 HWTACACS |

:::exam 考试速记
附录 A 的用法是「查」不是「死背」：考前几天遮住 A.12 的右列自测端口与协议号，再把 A.4～A.8 的缩写用白纸默写英文全称；遇到 A.13 的同名缩写，先问「这是哪个协议、描述的是报文还是角色」。做选择题时先定位主题组，再核对三组高频数字：OSPF 协议号 89 与优先级 10、BGP TCP 179 与优先级 255、MPLS 标签 3 与 VXLAN 4789。记不住的条目回到正文对应章节读「术语逐个讲」和「高频易错点清单」，比在本表反复浏览更有效。
:::
