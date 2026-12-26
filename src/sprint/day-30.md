# Day 30 · 总复盘与下一步规划 {#day-30}

<p class="chapter-sub">总复盘关键词：知识地图 · 30 天硬结论 · 协议定位 · 易错点总表 · 通用排错 · 下一步方向</p>

:::key 一句话记住
30 天学完，真正要带走的是三样东西：**一张知识地图**（每个协议解决什么问题、在什么位置）、**一套排错方法**（分层看、先证据后假设、去程回程成对查）、**一个验证习惯**（每配一段就用 `display` 和 ping 验证，不靠猜）。技术会更新，这三样不会过时。
:::

:::note 范围提示
Day 30 不引入新知识，而是把 Day 1～Day 29 压缩成几张随身表：知识地图、30 天核心结论、协议定位、高频易错点、通用排错方法，以及下一步方向，最后用 3 道跨章综合题收尾。在 HCIP-Datacom（Huawei Certified ICT Professional - Datacom，华为认证数据通信高级工程师）体系中，这些内容对应 Core（核心）H12-821 与 Advanced（高级）H12-831 的共同基础。建议先合上书，看着目录口述每章结论，说不出来的地方再翻回去。
:::

## 0. 今天要解决什么问题

远航贸易总部一次故障：财务小张访问报销系统时通时断。三位工程师各查一段：二层的说「VLAN（Virtual Local Area Network，虚拟局域网）和端口正常」，路由的说「OSPF（Open Shortest Path First，开放最短路径优先）邻居是 Full，有明细路由」，出口的说「NAT（Network Address Translation，网络地址转换）会话正常」。结论都对，却没人能说清包从财务部到服务器经过哪几跳、在哪丢了。逐段对照才发现，回程被策略过滤，去程正常、回程绕行失败。

这个场景暴露了学完 30 天最常见的三个痛点：**学完不会串**，单个协议能背，放进综合拓扑就不知先查哪张表；**合上书就空白**，看书都懂，被问区别只能想起零碎词；**下一步迷茫**，不知继续考证、做实验还是转自动化。

今天交付四样东西：知识地图（第 3 节）、30 天核心结论（第 4 节）、定位与易错总表（第 5、6 节）、排错方法（第 7 节），第 8 节给出考点与下一步。学完今天，说出任意协议都要能讲清它解决什么问题、在哪一层、关键数字、验证命令和易错点。

## 1. 来历：为什么学习闭环以复盘收尾

「复盘」原指棋类对局后重摆棋子，看哪一步对、哪一步错、下次怎么办。工程管理把它变成「回看目标—对照结果—找出差距—形成下一次动作」的闭环，PDCA（Plan-Do-Check-Act，计划—执行—检查—处理）中的 Check 与 Act 即其制度化表达；复盘要从结果倒推原因，并变成下一步动作。

记忆规律也决定了复盘要放在闭环末尾：德国心理学家艾宾浩斯发现遗忘先快后慢，有意义、有结构、经过主动提取的知识忘得慢。OSPF 七状态、BGP 十一步选路只读一遍，一周后能想起三成就不错；合上书复述、自测、讲给别人听，效果完全不同。

把复盘放在第 30 天有三个原因：

- **先有经验，复盘才有素材。** 没做过 Day 29 综合实验，「先内网后出口」只是口号；踩过坑再看才知道对应哪一步。
- **结构比清单抗遗忘。** 孤立协议挂到四条主线上，新知识才有位置；学 OSPFv3 对照 OSPFv2、学 IS-IS 对照 OSPF，都靠结构减少记忆量。
- **复盘必须落到下一步。** 只写「哪里弱」没用，要写成「重做哪套实验、读哪份标准、练哪类题」。

## 2. 术语逐个讲

全书缩写很多，这里只挑十个骨架概念，按「解决什么问题、对应什么、怎么验证」来记。

### 2.1 路由与自治系统内部

:::term RIB | Routing Information Base（路由信息库）
控制平面算出的最佳路由表，表项记录去某网段的下一跳、出接口、优先级和开销。`display ip routing-table` 看到的就是 RIB，它再生成指导转发的 FIB（Forwarding Information Base，转发信息库）。
:::

:::term LPM | Longest Prefix Match（最长前缀匹配）
路由器拿目的 IP 在路由表里找所有匹配项，选掩码最长的那条。`10.0.1.10` 同时匹配 `/8`、`/24` 和默认路由时选 `/24`；默认路由前缀长度为 0，永远最后匹配。
:::

:::term OSPF | Open Shortest Path First（开放最短路径优先）
链路状态内部网关协议，泛洪 LSA（Link State Advertisement，链路状态通告）同步 LSDB（Link State Database，链路状态数据库），独立算出路由。实验重点是邻居状态机、DR（Designated Router，指定路由器）/BDR（Backup Designated Router，备份指定路由器）、ABR（Area Border Router，区域边界路由器）/ASBR（Autonomous System Boundary Router，自治系统边界路由器）、六类 LSA、特殊区域和汇总，用 `display ospf peer brief` 与 `display ospf lsdb` 验证。
:::

:::term IS-IS | Intermediate System to Intermediate System（中间系统到中间系统）
另一种链路状态内部网关协议，报文直接封装在链路层，用 NET（Network Entity Title，网络实体名称）标识区域和路由器，分 L1 与 L2 两层；用 DIS（Designated Intermediate System，指定中间系统）代替 DR/BDR，没有备份、可被抢占，并用 ATT（Attachment，附着位）向 L1 下发默认路由。
:::

### 2.2 自治系统之间与标签承载

:::term AS | Autonomous System（自治系统）
同一管理域控制、对外使用统一路由策略的一组网络，用唯一 AS 号标识，实验用私有号 65001、65002、65003。AS 内运行 IGP（Interior Gateway Protocol，内部网关协议），AS 间运行 BGP；同 AS 邻居叫 iBGP，不同 AS 叫 eBGP。
:::

:::term BGP | Border Gateway Protocol（边界网关协议）
路径向量外部网关协议，用 TCP（Transmission Control Protocol，传输控制协议）179 建邻居，靠 Update 报文携带 AS_Path、Next_Hop、Local_Pref、MED、Community 等属性，按十一步规则选路；它不追求最短，而是按策略选最合适的路径。
:::

:::term MPLS | Multiprotocol Label Switching（多协议标签交换）
在二层头与三层头之间加入 32 位标签头，入口压标签、核心按标签交换、出口前弹标签。标签头为 20-3-1-8 位，标签本地有效、逐跳可变，隐式空标签 3 用于 PHP（Penultimate Hop Popping，倒数第二跳弹出）；LDP（Label Distribution Protocol，标签分发协议）只发标签，路径仍由 IGP 决定。
:::

:::term MPLS VPN | Multiprotocol Label Switching Virtual Private Network（多协议标签交换虚拟专用网络）
运营商在共享 MPLS 骨干上隔离客户的专用网络。PE（Provider Edge，运营商边缘设备）用 VRF（Virtual Routing and Forwarding，虚拟路由转发）维护客户路由表，RD（Route Distinguisher，路由区分符）保证路由唯一，RT（Route Target，路由目标）决定路由导入导出到哪个 VRF；路由由 MP-BGP（Multiprotocol BGP，多协议边界网关协议）传递，外层 LDP 标签送到对端 PE，内层标签标识 VRF，P（Provider，骨干设备）只看外层标签。
:::

### 2.3 数据中心与网络自动化

:::term VXLAN | Virtual eXtensible LAN（虚拟可扩展局域网）
把二层帧封装在 UDP（User Datagram Protocol，用户数据报协议）4789 端口中、跨越三层网络建立大二层的技术。封装设备叫 VTEP（VXLAN Tunnel End Point，VXLAN 隧道端点），用 24 位 VNI（VXLAN Network Identifier，VXLAN 网络标识符）区分租户；常与 EVPN（Ethernet VPN，以太网虚拟专用网络）配合，由 BGP 通告 Type 1～5 路由。
:::

:::term NETCONF | Network Configuration Protocol（网络配置协议）
用结构化数据代替逐行命令的配置协议，运行在 SSH（Secure Shell，安全外壳协议）830 端口，通过 `get-config`、`edit-config` 读写配置，数据由 YANG（Yet Another Next Generation，一种数据建模语言）定义。它与基于 HTTPS 的 RESTCONF（Representational State Transfer Configuration Protocol，基于表述性状态转移的配置协议）构成 SDN（Software-Defined Networking，软件定义网络）控制器的入口，Telemetry 让设备主动上报状态。
:::

## 3. 全书知识地图与四条主线

### 3.1 四条主线

把 30 天看成四条叠加的线，比逐日死记更容易成体系：

- **第一条线：转发基础（Day 1～Day 6）。** 分层与地址（Day 1～2）→ VLAN 隔离广播域（Day 3）→ STP（Spanning Tree Protocol，生成树协议）防环（Day 4）→ 路由表与静态路由（Day 5）→ 出口的 ACL（Access Control List，访问控制列表）、NAT、DHCP（Dynamic Host Configuration Protocol，动态主机配置协议）和 IPv6（Internet Protocol version 6，互联网协议第 6 版）基础（Day 6）。
- **第二条线：自治系统内部路由（Day 8～Day 14）。** OSPF 讲邻居状态机、DR/BDR、LSA、特殊区域与排错；IS-IS 用 NET、L1/L2、DIS 和 ATT 位做对照。目标是读懂任意一台路由器的 LSDB，用状态机定位邻居故障。
- **第三条线：自治系统之间与策略（Day 15～Day 21）。** BGP 先学报文和状态机（Day 15），再学属性与选路（Day 16～17），用 RR（Route Reflector，路由反射器）和联邦解决 iBGP 全连接（Day 18），最后用路由策略、重分发和 PBR（Policy-Based Routing，策略路由）控制选路（Day 19～20）。
- **第四条线：广域与新型网络（Day 22～Day 27）。** 组播（Day 22）、MPLS 与 MPLS VPN（Day 23～24）、IPv6 进阶的 NDP（Neighbor Discovery Protocol，邻居发现协议）与 SLAAC（Stateless Address Autoconfiguration，无状态地址自动配置）（Day 25）、VXLAN 与 EVPN（Day 26）、网络自动化（Day 27）。
- **Day 29 收拢四条线。** 总部 VLAN 与 VLANIF（VLAN Interface，VLAN 接口）、OSPF 内网、双 ISP（Internet Service Provider，互联网服务提供商）eBGP 主备、NAT 上网、分支接入、DMZ（Demilitarized Zone，隔离区）发布，验收顺序是「先内网后出口、先路由后策略、先控制面后数据面」。

### 3.2 一张字符图看全书

```
                       ┌────────────────────────────────────────────┐
                       │   网络自动化（Day 27）：NETCONF/YANG/RESTCONF/Ansible │
                       └────────────────────────────────────────────┘
         ┌─────────────────────────── 广域与进阶 ───────────────────────────┐
         │ 组播 IGMP/PIM (22) · MPLS/LDP (23) · MPLS VPN (24) · IPv6+ (25) · VXLAN/EVPN (26) │
         └──────────────────────────────────────────────────────────────────┘
         ┌─────────────────────────── 路由控制 ─────────────────────────────┐
         │ BGP 邻居/属性/选路 (15-17) · RR/联邦 (18) · 路由策略/重分发 (19-20) │
         └──────────────────────────────────────────────────────────────────┘
         ┌─────────────────────────── 路由协议 ─────────────────────────────┐
         │ OSPF 邻居/LSA/特殊区域/排错 (8-11) · IS-IS 基础/进阶 (12-13)       │
         └──────────────────────────────────────────────────────────────────┘
         ┌─────────────────────────── 转发基础 ─────────────────────────────┐
         │ 模型与转发 (1) · 子网 (2) · VLAN (3) · STP (4) · 静态路由 (5) · ACL/NAT/DHCP/IPv6 (6) │
         └──────────────────────────────────────────────────────────────────┘
                     Day 7 / 14 / 21 / 28 周测 · Day 29 企业网综合大实验
```

这是依赖关系图：下层不通，上层协议再熟也没用；上层出问题，又常表现为下层「看着正常」。

### 3.3 每块解决什么问题

IGMP = Internet Group Management Protocol（互联网组管理协议）；PIM = Protocol Independent Multicast（协议独立组播）；RPF = Reverse Path Forwarding（逆向路径转发）；GRE = Generic Routing Encapsulation（通用路由封装）。

| 知识块 | 解决什么问题 | 核心协议与技术 |
|---|---|---|
| 模型与转发 | 封装与送达 | OSI、TCP/IP、ARP、ICMP、TTL |
| 子网划分 | 划分子网与汇总 | 掩码、VLSM、CIDR、块大小法 |
| 二层交换 | 隔离与防环 | VLAN、802.1Q、Trunk、STP/RSTP/MSTP |
| 三层转发 | 跨网段选路 | 路由表、最长匹配、静态路由、默认路由 |
| 出口与基础 | 过滤与转换 | ACL、NAT、DHCP、IPv6 |
| OSPF | 自治系统内算路 | 邻居状态机、DR/BDR、LSA、特殊区域 |
| IS-IS | 链路状态内部路由 | NET、L1/L2、DIS、ATT、渗透 |
| BGP | AS 间策略选路 | 属性、选路、RR、联邦 |
| 路由策略 | 过滤、修改、标记 | ip-prefix、route-policy、filter-policy、tag |
| 组播 | 一对多转发 | IGMP、PIM-DM、PIM-SM、RPF |
| MPLS | 标签转发 | 标签头、LDP、LSP、PHP |
| MPLS VPN | 骨干隔离客户 | VRF、RD、RT、MP-BGP、两层标签 |
| IPv6 进阶 | 下一代网络层 | NDP、SLAAC、OSPFv3、BGP4+、GRE |
| VXLAN/EVPN | 大二层与多租户 | VXLAN、EVPN、Spine-Leaf、Type 1～5 |
| 自动化 | 配置与采集 | NETCONF、YANG、RESTCONF、Telemetry |

## 4. 30 天核心结论清单

下表把每天压成一句硬结论，缩写全称见第 2 节。复习时遮住右列，只看日期和主题，自己先说再对照。

| 天 | 主题 | 一句硬结论 |
|---|---|---|
| Day 1 | 网络模型与数据转发 | 跨网段转发 IP 不变 MAC 变，目的 MAC 是网关，TTL 每跳减 1。 |
| Day 2 | 子网划分与 IP 规划 | 块大小 = 2^主机位，可用 = 块大小 − 2，汇总必须连续且对齐。 |
| Day 3 | 交换基础：VLAN | Access 收发同 VLAN，Trunk 靠 802.1Q 标签，无标签帧看 PVID。 |
| Day 4 | 生成树 STP/RSTP/MSTP | 先比优先级再比 MAC；根桥全是指定端口，非根桥才有根端口。 |
| Day 5 | 路由基础与静态路由 | 路由先最长匹配，再比优先级（小者优）与开销。 |
| Day 6 | ACL、NAT 与 IPv6 入门 | ACL 末尾隐含 deny any；Easy IP 靠源端口区分会话。 |
| Day 7 | 第 1 周周测与复盘 | 基础题失分多在掩码边界、STP 角色和 ACL 方向。 |
| Day 8 | OSPF 基础 | DROther 之间停在 2-Way 正常，DR/BDR 不可抢占，Hello/Dead 为 10/40 秒。 |
| Day 9 | OSPF LSA 详解 | 1、2 类生区域内，3 类生区域间，5 类生外部，4 类只定位 ASBR。 |
| Day 10 | OSPF 特殊区域与汇总 | Stub 挡 4/5 类，Totally Stub 只留默认，NSSA 用 7 类且默认手工配。 |
| Day 11 | OSPF 故障排查 | 邻居故障先看卡在哪个状态；Full 但无路由查 LSA、过滤和网络类型。 |
| Day 12 | IS-IS 基础 | 直接封装链路层，NET 定位区域与系统，DIS 可抢占、无备份。 |
| Day 13 | IS-IS 进阶 | L1 靠 ATT 位拿默认路由；双出口次优用渗透或调开销。 |
| Day 14 | 第 2 周周测与复盘 | OSPF 与 IS-IS 都属链路状态，差别在封装、层次、DIS/DR 和默认路由。 |
| Day 15 | BGP 基础 | BGP 用 TCP 179；eBGP 改下一跳、加 AS 号、TTL 1，iBGP 不改不加。 |
| Day 16 | BGP 属性 | Local_Pref 大者优只传 iBGP，MED 小者优只比同邻 AS，Community 默认不传。 |
| Day 17 | BGP 选路原则 | 先比 PrefVal、Local_Pref、本地，再比 AS_Path、Origin、MED、eBGP、IGP Cost，最后比 Router ID。 |
| Day 18 | 路由反射器与联邦 | RR 反射时 AS_Path 与下一跳不变，靠 Originator ID、Cluster List 防环。 |
| Day 19 | 路由策略 | filter-policy 只过滤不改属性，route-policy 能拦能改，重分发用 tag 防环。 |
| Day 20 | BGP 综合实验 | 双点双向重分发要成对配 tag；边界聚合每台都要配 detail-suppressed。 |
| Day 21 | 第 3 周周测与复盘 | 策略题先画清「谁给谁、哪个方向、改什么属性」，再选工具。 |
| Day 22 | 组播基础 | 组播地址 224.0.0.0～239.255.255.255，一个组播 MAC 对应 32 个 IP，PIM-SM 靠 RP、RPF 防环。 |
| Day 23 | MPLS 与 LDP | 标签头 20-3-1-8，本地有效逐跳可变，PHP 用标签 3，LDP 只发标签不算路。 |
| Day 24 | MPLS VPN | VRF 隔离、RD 保唯一、RT 决定导入，外层 LDP 送 PE，内层 MP-BGP 认 VRF。 |
| Day 25 | IPv6 进阶 | NDP 与 SLAAC 负责自动配置，OSPFv3 的 Router ID 仍是 32 位 IPv4。 |
| Day 26 | VXLAN 与 EVPN | VXLAN 用 UDP 4789 和 24 位 VNI，EVPN Type 2 通告 MAC/IP，Type 3 做头端复制。 |
| Day 27 | 网络自动化入门 | NETCONF 跑 SSH 830，YANG 描述数据，Telemetry 设备主动上报。 |
| Day 28 | 第 4 周周测与全月复盘 | 第四周重点区分「谁通告、查哪张表、默认值」。 |
| Day 29 | 综合大实验：企业网全流程 | 验收按「先内网后出口、先路由后策略、先控制面后数据面」。 |
| Day 30 | 总复盘与下一步规划 | 用地图串知识、用证据排故障、用计划定下一步。 |

## 5. 协议与机制定位总表

下表把全书协议放在一起，便于定位层次、数字和验证命令；命令以常见 VRP（Versatile Routing Platform，通用路由平台）版本为例。

| 层次 | 协议/机制 | 主要作用 | 关键数字 | 验证命令 |
|---|---|---|---|---|
| 二层 | VLAN / Trunk | 隔离广播域 | VID 12 位（1～4094），PVID 缺省 1 | `display vlan`、`display port vlan` |
| 二层 | STP / RSTP / MSTP | 破除二层环路 | 优先级 32768/步长 4096，Hello 2、Max Age 20、Forward Delay 15 秒 | `display stp brief` |
| 二层/三层 | ARP / IPv4 转发 | 地址解析与转发 | TTL 每跳减 1，MTU 1500，最长前缀匹配 | `display arp`、`display ip routing-table` |
| 三层 | 静态路由 / 默认路由 | 人工路径与兜底 | 默认 0.0.0.0/0；Pre 直连 0、OSPF 10、IS-IS 15、静态 60、BGP 255 | `display ip routing-table protocol static` |
| 出口 | ACL / NAT | 过滤与转换 | 基本 ACL 2000～2999，高级 3000～3999，末尾隐含 deny | `display acl all`、`display nat session all` |
| 出口 | DHCP | 自动分配地址 | UDP 67/68，Discover、Offer、Request、Ack | `display ip pool`（以版本为准） |
| IGP | OSPF | 自治系统内算路 | 协议号 89，Hello 10/Dead 40 秒，参考带宽 100 Mbit/s，7 状态 | `display ospf peer brief`、`display ospf lsdb` |
| IGP | IS-IS | 自治系统内算路 | 链路层封装，System ID 6 字节，DIS 优先级 64，窄度量 1～63 | `display isis peer`、`display isis lsdb` |
| EGP | BGP | AS 间按策略选路 | TCP 179，Local_Pref 100，MED 0，6 状态、11 步选路 | `display bgp peer`、`display bgp routing-table` |
| 策略 | ip-prefix / route-policy / filter-policy | 匹配、过滤、改属性 | filter-policy 只过滤，route-policy 可拦可改 | `display ip ip-prefix`、`display route-policy` |
| 组播 | IGMP / PIM | 组播成员管理与转发 | 224.0.0.0/4，IGMP 协议号 2，PIM 协议号 103，01-00-5E 取低 23 位 | `display igmp group`、`display pim neighbor` |
| 标签 | MPLS / LDP | 标签转发与分发 | 标签 32 位（20-3-1-8），LDP UDP/TCP 646，隐式空标签 3 | `display mpls ldp session`、`display mpls lsp` |
| VPN | MPLS VPN（MP-BGP） | 共享骨干隔离多客户 | RD/RT 64 位，VPNv4 AFI 1、SAFI 128，外层 LDP、内层 MP-BGP | `display ip vpn-instance`、`display bgp vpnv4 all peer` |
| IPv6 | NDP / SLAAC / OSPFv3 / BGP4+ | 下一代网络层配置与路由 | GUA 2000::/3，LLA fe80::/10，ICMPv6 58，OSPFv3 协议号 89 | `display ipv6 routing-table`、`display ospfv3 peer` |
| 数据中心 | VXLAN / EVPN | 大二层与多租户 | UDP 4789，VNI 24 位，EVPN Type 1～5，AFI 25、SAFI 70 | `display vxlan vni`、`display bgp evpn all routing-table` |
| 自动化 | NETCONF / YANG / RESTCONF | 程序化配置与采集 | NETCONF 用 SSH 830，RESTCONF 用 HTTPS，Telemetry 为推模式 | 客户端 `get-config` 前后对照 |

## 6. 高频易错点总表

下表挑出最常考的 21 条，按「常见误解 → 正确理解」记忆，遇到相似选项可直接对应。

| 主题 | <span class="mark-bad">常见误解</span> | <span class="mark-good">正确理解</span> | 章节 |
|---|---|---|---|
| 转发 | 跨网段时目的 MAC 填服务器 MAC | 目的 MAC 填网关 MAC，每跳重写，目的 IP 不变 | Day 1 |
| 掩码 | 可用地址数等于块大小 | 可用 = 块大小 − 2（/31、/32 例外） | Day 2 |
| VLAN | Trunk 收到无标签帧直接丢弃 | 按 PVID 打标签，缺省为 VLAN 1 | Day 3 |
| 路由 | 默认路由 Pre 调小就能抢过明细 | 默认路由前缀长度为 0，永远最后匹配 | Day 5 |
| ACL | 规则都不匹配时默认放行 | 末尾隐含 deny any，需要兜底 permit | Day 6 |
| OSPF | 邻居建起来一定是 Full | 广播网 DROther 之间停在 2-Way 正常 | Day 8 |
| OSPF | DR 可被更高优先级抢占 | DR/BDR 不可抢占，IS-IS 的 DIS 才可抢占 | Day 8 |
| LSA | 四类 LSA 会算出区域间路由 | 四类只定位 ASBR，不直接产生路由 | Day 9 |
| 特殊区域 | NSSA 的 ABR 自动下发默认路由 | NSSA 默认不下发，需手工配置 | Day 10 |
| IS-IS | IS-IS 封装在 IP 报文里 | 直接封装在链路层，协议号 89 属于 OSPF | Day 12 |
| BGP | Active 状态表示邻居正常 | Active 表示 TCP 未建立正在重试，稳定状态是 Established | Day 15 |
| BGP | iBGP 发路由也加 AS 号、改下一跳 | 只有 eBGP 加 AS 号、改下一跳，iBGP 不加不改 | Day 15 |
| 属性 | Local_Pref 越大越差、MED 越大越优 | Local_Pref 大者优、MED 小者优，Community 默认不传 | Day 16 |
| 选路 | 属性平局时 Router ID 大者优 | Router ID 小者优，和 DR 选举相反 | Day 17 |
| RR | 反射时会在 AS_Path 加自己 AS 号 | AS_Path 与下一跳不变，只加 Originator ID 与 Cluster List | Day 18 |
| 策略 | filter-policy 能修改 Local_Pref | filter-policy 只过滤，改属性要用 route-policy | Day 19 |
| 组播 | 组播 IP 与 MAC 一一对应 | 32 个组播 IP 共用一个组播 MAC，只映射低 23 位 | Day 22 |
| IPv6 | OSPFv3 的 Router ID 是 IPv6 地址 | 仍是 32 位 IPv4 格式，NDP 与 SLAAC 负责自动配置 | Day 25 |
| MPLS | 标签端到端不变，抓包能看到标签 3 | 标签本地有效逐跳可变，隐式空标签 3 只通告、包上不出现 | Day 23 |
| MPLS VPN | RD 决定路由进哪个 VRF | RD 保唯一，RT 决定导入；P 只看外层标签 | Day 24 |
| 自动化 | NETCONF 跑在 HTTP 上 | NETCONF 跑在 SSH 830，RESTCONF 才用 HTTPS | Day 27 |

## 7. 故障排查通用方法论

排错最怕一上来就重启或怀疑模拟器，也怕把所有命令敲一遍。30 天实验反复用同一套方法：**按四层管道切分、先证据后假设、用对照法缩小范围**。

### 7.1 四层管道：把「不通」拆成四段

无论二层环路、OSPF 邻居起不来还是 MPLS VPN 不通，都可按下表从下往上切；不必全查：同网段不通从第 1 层开始，能 ping 通网关但业务不通就查第 3、4 层。

| 管道层 | 重点看什么 | 常用命令 | 典型问题 |
|---|---|---|---|
| 1 接入与二层 | 接口、IP 与掩码、VLAN/PVID、ARP | `display interface brief`、`display port vlan`、`display arp` | 链路断、VLAN 未放行、PVID 不匹配 |
| 2 控制平面与路由 | 协议邻居、LSDB、路由表与 FIB | `display ospf peer brief`、`display bgp peer`、`display ip routing-table`、`display fib` | 邻居卡住、路由被过滤、下一跳不可达 |
| 3 策略与转换 | ACL、route-policy、NAT、VPN 与标签 | `display acl all`、`display nat session all`、`display mpls lsp`、`display ip vpn-instance` | 规则方向错、隐含 deny、RT 不匹配、无 LSP |
| 4 数据面与应用 | 双向连通、路径、端口与服务 | `ping`、`tracert`、抓包、`display nat session all` | 单向不通、回程路由缺失、MTU 分片、服务未监听 |

两个易忽略点：**控制平面正常不等于转发正常**，邻居 Full 不代表 LSDB 同步完、FIB 已生成；**第 3、4 层常互相伪装**，要用会话表和抓包确认。

### 7.2 先证据后假设：不要用猜测定案

「我觉得是 VLAN 配错了」只是猜测。排错要收集三类证据：

1. **现象证据**：谁 ping 谁、从哪台设备发起、单向还是双向、同网段通不通，把「时断时续」拆成「哪条路径、哪类业务」。
2. **配置证据**：用 `display current-configuration` 或 `display this` 看生效配置，核对掩码、VLAN 放行、network 宣告、策略节点和 NAT 方向。
3. **表项证据**：邻居表、LSDB、路由表、ARP、NAT 会话、LDP 会话与 LSP、VRF 路由表；表项要互相印证，如 OSPF 下一跳必须可达。

提假设守两个原则：**一次只改一个变量**，改完立即验证记录；**假设必须能被证伪**，提前想清「如果判断对，应看到什么」。改三处才通，就不知哪处有效。修复后回归：重 ping 源端、检查邻居与路由、确认无新的次优或过滤问题。

### 7.3 对照法：用「正常」照出「故障」

- **纵向对照**：沿路径每跳验证：PC → 网关 → 核心 → 边界 → 服务器，先确认直连可通，再看跨网段路由与端到端业务，定位断点。
- **横向对照**：不通端口与正常端口比 `display port vlan`；卡住的 OSPF 邻居与 Full 邻居比 MTU；异常与正常分支比 RT、策略与重分发。
- **双向对照**：从目的端反向 ping，看去程与回程路由是否放行同一网段、双向 LSP 是否建立、NAT 是否只做单向转换。
- **前后对照**：变更前保存配置和关键表项，变更后逐项对比；出问题先回滚，确认是否本次变更引起，再重做。

排错闭环：**明确现象 → 四层管道定位 → 收集证据 → 可验证假设 → 单变量验证 → 修复回归 → 记录原因**。要背的不是命令，而是这个顺序和不靠猜的习惯。

## 8. 考点、必背与下一步方向

| 等级 | 要掌握的内容 |
|---|---|
| **★★★ 必须背** | 封装与转发、子网三件套、VLAN/Trunk/Hybrid、STP 选举/计时器、最长匹配/浮动静态、ACL 编号/通配符、NAT 两方向、DHCP 四步、IPv6 写法、OSPF 七状态/五报文/DR/六类 LSA/特殊区域/汇总、IS-IS NET/邻接矩阵/DIS/ATT、BGP 四报文/六状态/四差别/属性/11 步选路/RR 规则、filter-policy 与 route-policy、tag 防环、组播地址与 IGMP/PIM、MPLS 标签头/PHP/LDP、MPLS VPN 的 VRF/RD/RT/两层标签、NDP/SLAAC/OSPFv3、VXLAN/EVPN 五种路由、NETCONF/YANG/RESTCONF/Telemetry |
| **★★ 会用** | 各协议典型配置与 `display` 命令；按状态机、LSA 类型、路由表定位故障；用 `tracert`、`display nat session all` 验证数据面 |
| **★ 了解** | 各协议 RFC（Request for Comments，互联网标准文档）编号、发展历史与厂商差异；SDN 与控制器；跨域 MPLS VPN、EVPN 高级特性、SRv6 等 |

### 8.1 记忆口诀

```
IP 不变 MAC 变，TTL 每跳减一；同网段 ARP 对方，跨网段 ARP 网关。
```
先判断同网段还是跨网段，再看 MAC 与 TTL。

```
1、2 生 O，3 生 IA，5 生 E，4 只找 ASBR。
```
按发布者和范围记 LSA，四类不产生路由。

```
先自己，再邻居，后客观；Local_Pref 大、MED 小、Router ID 小。
```
BGP 选路先本地，再比 AS_Path，最后看 MED、eBGP 与 IGP Cost。

```
filter 只挡不改，route 能挡能改；去时打 tag，回时拒 tag。
```
先看要不要改属性，再看方向；重分发用 tag 防环。

```
LDP 只发标签不算路；外层送 PE、内层认 VRF；UDP 4789，VNI 二十四位。
```
按「谁送、谁认、端口、标识位数」区分三者。

### 8.2 考前高频易错点清单

| <span class="mark-bad">常见误解</span> | <span class="mark-good">正确理解</span> |
|---|---|
| DR 和 DIS 都能抢占，也都有备份 | DR 有 BDR 备份且不可抢占；DIS 无备份、可抢占 |
| PrefVal、Local_Pref、MED 都越大越优、能跨 AS | PrefVal 本机有效大者优；Local_Pref 大者优、只传 iBGP；MED 小者优、只比同邻 AS |
| filter-policy 和 route-policy 都能改属性 | filter-policy 只过滤；route-policy 能过滤、改属性 |
| MPLS VPN 里 RD 决定路由进哪个 VRF | RD 只保路由唯一，RT 决定导入导出哪个 VRF |
| EVPN Type 3 用来通告 MAC 地址 | Type 2 通告 MAC/IP，Type 3 建头端复制列表，Type 5 通告前缀 |
| NSSA 区域会自动获得默认路由 | NSSA 默认不下发，需手工配；Stub、Totally Stub 才自动 |

:::exam 考试速记
见到协议先问三件事：在哪层、解决什么、关键数字。综合题先画转发路径，再按「控制面 → 策略 → 数据面」拆选项；带「一定」「永远」的绝对化表述先怀疑，但硬规则要记牢。检查时重点对照 DR/DIS、RD/RT、Type 2/3/5 和 NSSA 默认路由。
:::

### 8.3 下一步方向

**一、认证路径。** 路线：HCIA-Datacom（Huawei Certified ICT Associate - Datacom，华为认证数据通信工程师）打基础，HCIP-Datacom 考协议与组网，HCIE-Datacom（Huawei Certified ICT Expert - Datacom，华为认证数据通信专家）考综合设计与排错。HCIP-Datacom 通常由 Core 科目 H12-821 加一门 Advanced 科目组成，如 H12-831 Advanced Routing & Switching Technology（高级路由交换技术）；HCIE-Datacom 一般含笔试与实验。科目、大纲以华为官方最新发布为准。

**二、工程方向。** 按兴趣选一个领域做深：

- **企业网与园区网**：VLAN、STP、OSPF、VRRP（Virtual Router Redundancy Protocol，虚拟路由器冗余协议）、防火墙与无线，练双核心、双出口和分支高可用。
- **广域网与运营商**：BGP 策略、MPLS VPN、跨域 VPN、SRv6 与 IPv6+，理解流量工程与可靠性。
- **数据中心与自动化**：VXLAN/EVPN、Spine-Leaf、RoCE、Python、NETCONF/YANG、Ansible 与 Telemetry，练大二层、多租户和批量下发。
- **云网络与安全**：云上 VPC、云专线、混合云接入、IPSec 与零信任。

**三、练习方式。** 输入不经过输出变不成能力：一是**重做综合实验**，把 Day 29 换成双核心、双 ISP 主备、IPv6 双栈或分支 MPLS VPN 场景，不看答案独立完成；二是**刻意制造故障**，关接口、错掩码、改 Hello/Dead、过滤路由、漏配 tag、写错 RT，按「现象 → 证据 → 原因 → 修复」记录；三是**读标准与建知识库**，选 OSPF 的 RFC 2328、BGP 的 RFC 4271、MPLS 的 RFC 3031 或 VXLAN 的 RFC 7348 对照报文细节，每个协议用自己的话记五件事：解决什么问题、报文或状态、关键数字、验证命令、易错点。

考试前可按下面节奏回炉：

| 阶段 | 重点 | 具体动作 |
|---|---|---|
| 考前第 7～5 天 | 第 1、2 周 | 默写 OSPF 七状态、六类 LSA、特殊区域表，对照 IS-IS 差别 |
| 考前第 4～3 天 | 第 3 周 | 默写 BGP 六状态、属性、11 步选路、RR 规则，重做策略题 |
| 考前第 2 天 | 第 4 周 | 过组播、MPLS、MPLS VPN、IPv6、VXLAN/EVPN、自动化关键数字 |
| 考前第 1 天 | 全月总览 | 只看「一句话记住」和易错点表，重做错题，不熬夜 |

## 9. 结业自测题（3 题） {#quiz}

**1.【单选】** 远航贸易总部边界 R1（AS 65001）同时连接 ISP-A（AS 65002）和 ISP-B（AS 65003），从两家都学到 `203.0.113.0/24`。核心 R2 只与 R1 建立 iBGP 邻居，无其他出口。管理员希望 R1 优选 ISP-A，并把偏好传给 R2，同时保证 R2 能正常使用该路由。最合适的做法是：

A. 在 R1 上对来自 ISP-A 的路由设置 PrefVal 200  
B. 在 R1 上对来自 ISP-A 的路由设置 Local_Pref 200，并确保 R2 通过 IGP 能到达该路由的下一跳  
C. 在 ISP-A 上对发往 R1 的路由加长 AS_Path  
D. 在 R1 上对来自 ISP-B 的路由设置 MED 100

**2.【单选】** 某 OSPF 网络中，R3 是 Area 1 的 ASBR，重分发引入外部路由 `198.51.100.0/24`。R1 位于 Area 0，通过 ABR R2 学习这条外部路由。R1 的 LSDB 中最可能看到：

A. 只有一条五类 LSA，AdvRouter 为 3.3.3.3  
B. R2 产生的四类 LSA（Link State ID 为 3.3.3.3）和 R3 产生的五类 LSA（Link State ID 为 198.51.100.0）  
C. R2 产生的三类 LSA 和 R3 产生的七类 LSA  
D. 只有一条七类 LSA，AdvRouter 为 2.2.2.2

**3.【多选】** 综合运用 30 天所学，下列说法正确的有：

A. 普通转发中源 IP 与目的 IP 不变，源、目的 MAC 逐跳重写，TTL 每跳减 1，跨网段第一跳目的 MAC 是网关  
B. OSPF 广播网两个 DROther 停在 2-Way 属正常，DR/BDR 不可抢占；IS-IS 的 DIS 无备份、可被抢占  
C. MPLS VPN 中 PE 压入两层标签：外层是 MP-BGP 标签送到对端 PE，内层是 LDP 标签标识 VRF，P 同时查看两层标签  
D. BGP 选路时 Local_Pref 比 AS_Path 先比较，MED 默认只比较来自同一相邻 AS 的路由，属性都相同时 Router ID 大者优选

## 结业自测题答案与解析 {#quiz-answers}

**1. 答案：B。** 偏好要传给 iBGP 邻居必须改 Local_Pref（只在 iBGP 内传，越大越优），且 R2 使用该路由要求下一跳经 IGP 可达。A 的 PrefVal 只在 R1 本地有效；C 加长 AS_Path 会让路由更差且 R1 无法控制 ISP-A；D 的 MED 影响入方向且只比同邻 AS 路由，不如 Local_Pref 直接。

**2. 答案：B。** 五类 LSA 由 ASBR（R3）产生并泛洪全域，Link State ID 为外部网络地址；R3 在 Area 1，ABR（R2）要为 Area 0 生成四类 LSA，Link State ID 为 ASBR 的 Router ID `3.3.3.3`。A 漏了四类；C 错在三类描述网段而非外部路由，七类只在 NSSA 产生；D 错在普通区域不用七类。

**3. 答案：A、B。** A 正确：普通转发只改二层头和 TTL，跨网段第一跳目的 MAC 是网关；B 正确：OSPF 广播网 DROther 停在 2-Way 正常，DR/BDR 不可抢占，IS-IS 的 DIS 可抢占且无备份。C 错误：两层标签职责反了，外层是 LDP 标签送到对端 PE，内层是 MP-BGP 分配的 VPN 标签标识 VRF，P 只看外层；D 错误：Local_Pref 和 MED 的描述正确，但平局时 Router ID 小者优。

---

**写在最后**：30 天的手册到这里结束，但网络之路才刚开始。技术会变，分层的思想、验证的习惯、拆开问题的方法不会变。愿你遇到任何一个「ping 不通」，都能平静地说：先看二层，再看路由，再看策略，最后看数据面。祝考试顺利，也祝你在网络这条路上走得远、走得稳。
