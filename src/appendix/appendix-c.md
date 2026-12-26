# 附录 C · 命令速查 {#appendix-c}

<p class="chapter-sub">按主题与视图整理，做实验时放手边；命令以华为 VRP 常见版本为例，不同版本以设备 `?` 帮助为准</p>

:::note 使用说明
本附录按主题整理。每张表给出命令语法（方括号为可选参数，尖括号为占位符）、参数与作用、所在视图和一行示例；验证命令也在表中并标「验证」。提示符可帮助判视图：`<Huawei>` 是用户视图，`[Huawei]` 是系统视图，`[Huawei-GigabitEthernet0/0/0]` 是接口视图。`quit` 退一级，`return` 直接回用户视图；VRP8 两阶段配置还要 `commit`。参数和默认值随设备系列与软件版本变化，拿不准时敲 `?` 或执行 `display version` 核对，标注「以设备版本为准」处不要死背。
:::

## C.1 视图、基础操作与接口

排错先确认接口是否 Up、地址是否配对、路由表有没有路由，再往协议层查。

| 命令语法 | 作用与参数 | 视图 | 一行示例 |
|---|---|---|---|
| `system-view` | 从用户视图进入系统视图 | 用户视图 | `system-view` |
| `sysname <名称>` | 设置设备名称 | 系统视图 | `sysname R1` |
| `interface GigabitEthernet0/0/0` | 进入接口视图，可简写 `int g0/0/0`；另有 `LoopBack0`、`Tunnel0/0/0` | 系统视图 | `interface GigabitEthernet0/0/0` |
| `ip address <地址> <掩码>` | 配置接口 IPv4 地址，掩码可写长度 24 或点分十进制 | 接口视图 | `ip address 10.0.12.1 24` |
| `shutdown` / `undo shutdown` | 关闭 / 开启接口 | 接口视图 | `undo shutdown` |
| `quit` / `return` | 退回上一级 / 直接返回用户视图 | 任意视图 | `return` |
| `save` | 保存当前配置为启动配置 | 用户视图 | `save` |
| `display current-configuration` / `display this` | 查看当前生效配置 / 当前视图下配置；可按模块过滤，以设备版本为准 | 任意视图 | `display this` |
| `display interface GigabitEthernet0/0/0` / `display ip interface brief` | 查看接口物理与协议状态、IP 与掩码 | 任意视图 | `display ip interface brief` |
| `display ip routing-table [目的地址]` | 查看路由表；带目的地址时显示最长匹配结果 | 任意视图 | `display ip routing-table 10.0.2.10` |
| `display arp` / `display mac-address` | 查看 ARP 表 / MAC 地址表 | 任意视图 | `display arp` |
| `ping [-a <源地址>] <目的地址>` | 连通性测试；`-a` 指定源接口或源地址 | 任意视图 | `ping -a 10.0.12.1 10.0.2.10` |
| `tracert <目的地址>` | 逐跳显示转发路径 | 任意视图 | `tracert 10.0.2.10` |
| `reset ospf process` / `reset bgp all` | 重启 OSPF 进程 / 重置 BGP 邻居，会短暂中断协议 | 用户视图 | `reset ospf process` |

## C.2 VLAN 与 Eth-Trunk

VLAN 要分清建 VLAN、端口类型、PVID 与放行名单；Trunk 默认只放行 VLAN 1，Hybrid 的 tagged 与 untagged 名单不能有交集。Eth-Trunk 成员口配置必须一致，LACP 模式需两端都配。

| 命令语法 | 作用与参数 | 视图 | 一行示例 |
|---|---|---|---|
| `vlan batch <VLAN 列表>` | 批量创建 VLAN，可写 `vlan batch 10 20 30` 或 `10 to 20`；VLAN 1 默认存在 | 系统视图 | `vlan batch 10 20 30` |
| `port link-type access\|trunk\|hybrid` | 设置端口类型；切换类型通常清除原 VLAN 配置，以设备版本为准 | 接口视图 | `port link-type trunk` |
| `port default vlan <ID>` | Access 口划入指定 VLAN，PVID 同步变化 | 接口视图 | `port default vlan 10` |
| `port trunk allow-pass vlan <列表>` | Trunk 口放行指定 VLAN，默认只放行 VLAN 1 | 接口视图 | `port trunk allow-pass vlan 10 20 30` |
| `port trunk pvid vlan <ID>` | 修改 Trunk 口 PVID，默认 1；两端不一致会把无标签帧归入不同 VLAN | 接口视图 | `port trunk pvid vlan 1` |
| `port hybrid pvid vlan <ID>` / `port hybrid tagged vlan <列表>` / `port hybrid untagged vlan <列表>` | Hybrid 口 PVID 与出方向标签策略；同一 VLAN 不能同时在两个名单中 | 接口视图 | `port hybrid untagged vlan 30` |
| `interface Vlanif<ID>` | 创建或进入 VLAN 三层接口作网关；VLAN 不存在或没有 Up 成员口时接口不能工作 | 系统视图 | `interface Vlanif10` |
| `interface GigabitEthernet0/0/0.10` → `dot1q termination vid 10` → `arp broadcast enable` | 单臂路由子接口终结 VLAN 标签并打开 ARP 广播；漏配后者常出现通一半 | 子接口视图 | `dot1q termination vid 10` |
| `interface Eth-Trunk 1` | 创建并进入链路聚合组；编号范围因设备系列不同，以设备版本为准 | 系统视图 | `interface Eth-Trunk 1` |
| `mode lacp-static` / `mode manual load-balance` | LACP 需两端都配；手工模式不协商。成员口须同速率、双工、类型和 VLAN 配置 | Eth-Trunk 接口视图 | `mode lacp-static` |
| `trunkport GigabitEthernet 0/0/1` 或成员口下 `eth-trunk 1` | 把物理口加入聚合组；不同系列写法不同，以设备版本为准 | Eth-Trunk 视图 / 接口视图 | `trunkport GigabitEthernet 0/0/1` |
| `display vlan` / `display port vlan` / `display eth-trunk 1` / `display interface Eth-Trunk 1` | 查看 VLAN 成员、端口类型与 PVID、聚合组成员和状态（验证） | 任意视图 | `display port vlan` |

## C.3 STP、RSTP 与 MSTP

华为交换机默认运行 MSTP，但默认只有实例 0；MST 域配置在域内所有交换机上必须完全一致，修改映射后要执行 `active region-configuration`。保护特性按场景选：边缘口接终端，BPDU 保护防私接交换机，根保护防下游抢根，环路保护防单向链路。

| 命令语法 | 作用与参数 | 视图 | 一行示例 |
|---|---|---|---|
| `stp mode stp\|rstp\|mstp` | 设置全局生成树模式 | 系统视图 | `stp mode mstp` |
| `stp enable` / `undo stp enable` | 全局或接口开启/关闭 STP，S 系列一般默认开启 | 系统视图 / 接口视图 | `stp enable` |
| `stp root primary` / `stp root secondary` | 实例 0 设为主根（优先级 0）/ 备根（优先级 4096） | 系统视图 | `stp root primary` |
| `stp instance 1 root primary` | 指定某一 MST 实例的主根，备根用 `secondary` | 系统视图 | `stp instance 1 root primary` |
| `stp priority 4096` | 手工设置桥优先级，范围 0～61440，步长 4096，小者优 | 系统视图 | `stp priority 8192` |
| `stp region-configuration` → `region-name <域名>` / `revision-level <级别>` / `instance 1 vlan 10` / `active region-configuration` | MST 域配置：域名、修订级别、VLAN 与实例映射，激活后生效 | MST 域视图 | `active region-configuration` |
| `stp edged-port enable` | 边缘端口，链路 Up 直接转发；收到 BPDU 会失去边缘身份 | 接口视图 | `stp edged-port enable` |
| `stp bpdu-protection` | 全局 BPDU 保护：边缘端口收到 BPDU 后置为 error-down | 系统视图 | `stp bpdu-protection` |
| `stp root-protection` / `stp loop-protection` | 根保护：指定端口收更优 BPDU 进入阻塞；环路保护：根端口或替代端口收不到 BPDU 时保持阻塞 | 接口视图 | `stp root-protection` |
| `stp tc-protection` | 限制单位时间处理 TC 报文的次数 | 系统视图 | `stp tc-protection` |
| `display stp brief` / `display stp` / `display stp region-configuration` / `display stp instance 1 brief` | 查看端口角色与状态、全局根桥、MST 域摘要和实例状态（验证） | 任意视图 | `display stp brief` |

## C.4 静态路由与默认路由

静态路由不会自动感知中间链路故障，需要备份时用浮动静态路由，靠更大的优先级数值作为备份；下一跳必须直连或递归可达。默认路由匹配任意目的地址，但最长前缀匹配仍优先于默认路由。

| 命令语法 | 作用与参数 | 视图 | 一行示例 |
|---|---|---|---|
| `ip route-static <目的网段> <掩码> <下一跳>` | 配置静态路由，掩码可写长度或点分十进制 | 系统视图 | `ip route-static 10.0.2.0 24 10.0.12.2` |
| `ip route-static <目的网段> <掩码> <下一跳> preference <值>` | 静态路由默认优先级 60，越大越差；备份可设 70 或更高 | 系统视图 | `ip route-static 10.0.2.0 24 10.0.13.2 preference 70` |
| `ip route-static 0.0.0.0 0.0.0.0 <下一跳>` | 默认路由，匹配任意目的地址 | 系统视图 | `ip route-static 0.0.0.0 0.0.0.0 203.0.113.2` |
| `ip route-static <目的网段> <掩码> NULL0` | 黑洞路由，丢弃无明细匹配的报文，用于汇总防环 | 系统视图 | `ip route-static 10.0.0.0 16 NULL0` |
| `ip route-static <目的网段> <掩码> <下一跳> track bfd-session <名称>` | 联动 BFD 会话，BFD Down 时撤销该路由 | 系统视图 | `ip route-static 10.0.2.0 24 10.0.12.2 track bfd-session abcd` |
| `undo ip route-static <目的网段> <掩码> <下一跳>` | 删除对应静态路由，参数与创建时一致 | 系统视图 | `undo ip route-static 10.0.2.0 24 10.0.12.2` |
| `display ip routing-table protocol static` / `display ip routing-table <目的地址>` | 查看静态路由及某目的地址的最长匹配（验证） | 任意视图 | `display ip routing-table 10.0.2.10` |

## C.5 ACL、NAT 与 DHCP

ACL 按编号从小到大匹配、命中即停、末尾隐含拒绝，具体 deny 要写在宽泛 permit 前面，并保留兜底 permit。NAT 作用在数据包上，`nat outbound` 与 `nat server` 都不改路由表；DHCP 中继场景下服务器侧通常用全局地址池。

| 命令语法 | 作用与参数 | 视图 | 一行示例 |
|---|---|---|---|
| `acl number 2000` | 创建基本 ACL（2000～2999），只能匹配源地址等 | 系统视图 | `acl number 2000` |
| `acl number 3000` | 创建高级 ACL（3000～3999），可匹配源目地址、协议与端口 | 系统视图 | `acl number 3000` |
| `rule 5 permit source 10.0.1.0 0.0.0.255` | 基本 ACL 规则，反掩码 0 表示必须相同、1 表示任意；不写编号默认步长 5 | ACL 视图 | `rule 5 permit source 10.0.1.0 0.0.0.255` |
| `rule 5 deny ip source 10.0.2.0 0.0.0.255 destination 10.0.1.0 0.0.0.255` | 高级 ACL 规则，可精确到协议与端口；末尾加 `rule 10 permit ip` 兜底放行 | ACL 视图 | `rule 5 deny ip source 10.0.20.0 0.0.0.255 destination 10.0.10.0 0.0.0.255` |
| `traffic-filter inbound acl 3000` | 接口入方向应用 ACL，`outbound` 为出方向；基本 ACL 靠目的，高级 ACL 靠源 | 接口视图 | `traffic-filter inbound acl 3000` |
| `display acl 3000` | 查看 ACL 规则与匹配计数（验证） | 任意视图 | `display acl 3000` |
| `nat outbound 2000 [address-group 1]` | 对出接口方向、匹配 ACL 的源做地址转换；不写地址池直接借用接口地址（Easy IP，靠源端口区分会话）；地址池在系统视图用 `nat address-group 1 203.0.113.10 203.0.113.20` 创建 | 接口视图 | `nat outbound 2000` |
| `nat server protocol tcp global 203.0.113.1 80 inside 192.168.30.100 80` | 目的 NAT，把公网地址端口映射给内网服务器；外网主动发起，回程必须经过本设备 | 接口视图 | `nat server protocol tcp global 203.0.113.1 80 inside 192.168.30.100 80` |
| `display nat session all` / `display nat server` / `display nat outbound` | 查看 NAT 会话、服务器映射和出方向转换（验证） | 任意视图 | `display nat session all` |
| `dhcp enable` | 全局开启 DHCP | 系统视图 | `dhcp enable` |
| `ip pool office` → `network 192.168.10.0 mask 255.255.255.0` / `gateway-list 192.168.10.1` / `dns-list 203.0.113.1` / `excluded-ip-address 192.168.10.100 192.168.10.254` / `lease day 1` | 全局地址池的网段、网关、DNS、排除地址与租期 | 系统视图 / 地址池视图 | `gateway-list 192.168.10.1` |
| `dhcp select global` / `dhcp select interface` / `dhcp select relay` | 接口用全局地址池 / 接口地址池 / 作中继；中继还需指定服务器，可能为 `dhcp relay server-ip <地址>`，以设备版本为准 | 接口视图 | `dhcp select global` |
| `display ip pool name office used` / `display ip pool` | 查看地址池已分配地址、租期和剩余数量（验证） | 任意视图 | `display ip pool name office used` |

## C.6 OSPF 与 OSPFv3

OSPF 进程级配置在 `ospf` 视图，网段宣告与区域类型在区域视图，接口参数在接口视图；`network` 是圈接口不是直接广告路由，`filter-policy import` 只影响本机路由表不动 LSDB。OSPFv3 基于链路，接口下 `ospfv3 <进程号> area <区域>` 启用，不再写 `network`，Router ID 仍为 IPv4 格式。

| 命令语法 | 作用与参数 | 视图 | 一行示例 |
|---|---|---|---|
| `ospf 1 router-id 1.1.1.1` | 启动 OSPF 进程并固定 Router ID；进程号本地有效，改 RID 后通常要重启进程 | 系统视图 | `ospf 1 router-id 1.1.1.1` |
| `area 0` / `area 1` | 进入区域视图；Area 0 为骨干，ABR 至少一个接口在 Area 0 | OSPF 视图 | `area 0` |
| `network <网段> <反掩码>` | 宣告参与 OSPF 的接口，反掩码 0.0.0.255 匹配 /24，0.0.0.0 匹配 /32 | 区域视图 | `network 10.0.12.0 0.0.0.255` |
| `import-route bgp cost 10 type 1 route-policy XX` | 引入外部路由成为 ASBR；默认 E2，`type 1` 加内部 Cost，`cost` 设外部度量 | OSPF 视图 | `import-route bgp cost 10 type 1 route-policy BGP-TO-OSPF` |
| `default-route-advertise` | 下发默认路由，通常要求本地有默认路由；部分版本有 `always`，以设备版本为准 | OSPF 视图 | `default-route-advertise` |
| `stub` / `stub no-summary` / `nssa` / `nssa no-summary` / `nssa default-route-advertise` | 特殊区域：Stub 拒四五类，NSSA 拒四五类但允许七类；`no-summary` 只配 ABR；同区域两端类型须一致 | 区域视图 | `nssa default-route-advertise` |
| `abr-summary 10.0.0.0 255.255.0.0` | ABR 在源区域视图汇总区域间路由（三类 LSA），可加 `generate-null0-route`，以设备版本为准 | 区域视图 | `abr-summary 10.0.0.0 255.255.0.0` |
| `asbr-summary 198.51.100.0 255.255.252.0` | ASBR 在进程视图汇总外部路由（五类或七类），本地明细保留 | OSPF 视图 | `asbr-summary 198.51.100.0 255.255.252.0` |
| `filter-policy ip-prefix XX import\|export` | 路由过滤；OSPF 的 import 只影响本机路由表，export 作用于本地产生的外部 LSA | OSPF 视图 | `filter-policy ip-prefix DENY30 import` |
| `silent-interface GigabitEthernet0/0/1` | 静默接口：不收发 OSPF 报文，但网段仍被通告 | OSPF 视图 | `silent-interface GigabitEthernet0/0/1` |
| `preference ase 255` | 调整 OSPF 外部路由优先级，默认 150，BGP 默认 255，小者优 | OSPF 视图 | `preference ase 255` |
| `vlink-peer 2.2.2.2` | 在普通传输区域建虚连接，参数为对端 ABR 的 Router ID；传输区域不能是 Stub 或 NSSA | 区域视图 | `vlink-peer 2.2.2.2` |
| `ospf dr-priority 100` / `ospf network-type p2p\|broadcast\|nbma\|p2mp` / `ospf mtu-enable` / `ospf timer hello 10` | 接口 DR 优先级（0 不参选）、网络类型、DD 比较 MTU、Hello 间隔；计时器不一致邻居起不来 | 接口视图 | `ospf network-type p2p` |
| `ospfv3 1` → `router-id 1.1.1.1` | 启动 OSPFv3 进程并设 IPv4 格式 Router ID，进程号须与接口引用一致 | 系统视图 / OSPFv3 视图 | `ospfv3 1` |
| `ospfv3 1 area 0.0.0.0` | 接口启用 OSPFv3 并加入区域，自动宣告接口 IPv6 网段，不需 `network` | 接口视图 | `ospfv3 1 area 0.0.0.0` |
| `display ospf peer brief` / `display ospf interface` / `display ospf lsdb [summary\|ase\|nssa]` / `display ospf routing` / `display ospf error` / `display ospf abr-asbr` | 查看邻居、接口参数、分类 LSA、OSPF 路由、错误计数、ABR/ASBR 角色（验证） | 任意视图 | `display ospf peer brief` |
| `display ospfv3 peer` / `display ospfv3 interface` / `display ipv6 routing-table` | OSPFv3 邻居、接口与路由；邻居基于链路本地地址，判断邻居不要看 IPv6 邻居缓存（验证） | 任意视图 | `display ospfv3 peer` |

## C.7 IS-IS

IS-IS 与 OSPF 相反：区域号写在 NET 里，接口用 `isis enable <进程号>` 投靠进程，不用 `network` 圈接口。级别与度量风格是设备级属性，同一区域或骨干内要统一，否则可能邻居 Up 但路由学不全。

| 命令语法 | 作用与参数 | 视图 | 一行示例 |
|---|---|---|---|
| `isis 1` | 启动 IS-IS 进程，进程号本地有效 | 系统视图 | `isis 1` |
| `is-level level-1\|level-2\|level-1-2` | 设置路由器级别，默认 level-1-2；级别没有交集无法建邻接 | IS-IS 视图 | `is-level level-1-2` |
| `network-entity 49.0001.0000.0000.0001.00` | NET = 区域 ID + 6 字节 System ID + NSEL 00；只定义身份和区域，不宣告网段 | IS-IS 视图 | `network-entity 49.0001.0000.0000.0001.00` |
| `isis enable 1` | 接口启用 IS-IS，接口网段被通告进 LSP | 接口视图 | `isis enable 1` |
| `isis circuit-type p2p` | 接口按点对点建立邻接，不选 DIS | 接口视图 | `isis circuit-type p2p` |
| `isis dis-priority 100` | DIS 优先级范围 0～127，默认 64，大者优且可抢占 | 接口视图 | `isis dis-priority 100` |
| `isis cost 100` | 接口度量；窄度量 1～63，宽度量可到 16,777,215，以设备版本为准 | 接口视图 | `isis cost 100` |
| `cost-style wide` | 切换宽度量，默认窄度量；同一区域或骨干要统一 | IS-IS 视图 | `cost-style wide` |
| `import-route isis level-2 into level-1` / `import-route isis level-1 into level-2` | L2 渗透到 L1 / L1 渗透到 L2，只能配在 L1-2 上 | IS-IS 视图 | `import-route isis level-2 into level-1` |
| `filter-policy ip-prefix XX import` | 路由过滤，只挡不改；方向与位置以设备版本为准 | IS-IS 视图 | `filter-policy ip-prefix DENY30 import` |
| `display isis peer` / `display isis interface` / `display isis lsdb [level-1\|level-2] [verbose]` / `display isis route` / `display ip routing-table protocol isis` | 查看邻接、DIS 与度量、LSDB、IS-IS 路由与全局路由表（验证） | 任意视图 | `display isis peer` |

## C.8 BGP

BGP 主线是先建 TCP 179 邻居，再控制路由收发与属性。eBGP 默认 TTL 1、改下一跳并加本地 AS；iBGP 默认 TTL 255、不改下一跳且不加 AS。部分版本要把 IPv4 单播邻居、`network` 放进 `ipv4-family unicast` 视图，配前先看 `?`。

| 命令语法 | 作用与参数 | 视图 | 一行示例 |
|---|---|---|---|
| `bgp 65001` | 启动 BGP 并指定本地 AS 号，示例用私有或文档 AS 号 | 系统视图 | `bgp 65001` |
| `router-id 1.1.1.1` | 指定 BGP Router ID，通常取 LoopBack 地址 | BGP 视图 | `router-id 1.1.1.1` |
| `peer 10.0.12.2 as-number 65002` | 指定邻居地址与对端 AS；eBGP 填对端 AS，iBGP 填本地 AS | BGP 视图 | `peer 10.0.12.2 as-number 65002` |
| `peer 10.255.0.4 connect-interface LoopBack0` | 指定更新源接口；LoopBack 建邻两端都配，且 LoopBack 须 IGP 可达 | BGP 视图 | `peer 10.255.0.4 connect-interface LoopBack0` |
| `peer 10.0.12.2 ebgp-max-hop 2` | 允许 eBGP 跨多跳，跳数覆盖实际经过的路由器数 | BGP 视图 | `peer 10.0.12.2 ebgp-max-hop 2` |
| `peer 10.255.0.4 next-hop-local` | 发给该邻居时下一跳改成本端地址，常用于 iBGP；对 RR 反射路由是否生效看版本 | BGP 视图 | `peer 10.255.0.4 next-hop-local` |
| `network 192.168.6.0 255.255.255.0` | 精确匹配本地路由表前缀引入 BGP，Origin 为 i；部分版本放 `ipv4-family unicast` 下 | BGP 视图 | `network 192.168.6.0 255.255.255.0` |
| `import-route ospf 1 route-policy XX` | 重分发其他协议路由，Origin 为 ?，可用 route-policy 过滤改属性 | BGP 视图 | `import-route ospf 1 route-policy OSPF-TO-BGP` |
| `aggregate 192.168.6.0 255.255.254.0 detail-suppressed` | 聚合 BGP 明细，至少有一条被覆盖明细才生成；`detail-suppressed` 抑制明细发布并生成本地 NULL0 路由 | BGP 视图 | `aggregate 192.168.6.0 255.255.254.0 detail-suppressed` |
| `peer 10.0.12.2 route-policy LP import\|export` | 对单个邻居入/出方向应用策略；Local_Pref 在入方向打，MED、AS_Path 通常在出方向改 | BGP 视图 | `peer 10.0.12.2 route-policy LP import` |
| `peer 10.0.12.2 advertise-community` | 向邻居携带 Community，默认不传 | BGP 视图 | `peer 10.0.12.2 advertise-community` |
| `peer 10.0.13.3 preferred-value 200` | 本地首选值，大者优，仅本机有效、不传给邻居 | BGP 视图 | `peer 10.0.13.3 preferred-value 200` |
| `peer 10.0.12.2 bfd enable` | 邻居联动 BFD 快速检测，命令形式以设备版本为准 | BGP 视图 | `peer 10.0.12.2 bfd enable` |
| `peer 10.255.0.3 reflect-client` / `reflector cluster-id 1.1.1.1` | RR 标记客户端 / 设置簇 ID（同簇相同）；反射时加 Originator ID 与 Cluster List 防环 | BGP 视图 | `peer 10.255.0.3 reflect-client` |
| `confederation id 65001` / `confederation peer-as 65200` | 联邦对外总 AS / 声明联邦成员子 AS；子 AS 间按 eBGP 检查 AS 号 | BGP 视图 | `confederation id 65001` |
| `ipv6-family unicast` → `peer 2001:db8::2 enable` / `network 2001:db8:2:: 64` / `peer 2001:db8::2 next-hop-local` | BGP4+ 在 IPv6 地址族下激活邻居、宣告前缀、改下一跳；`peer enable` 与 `next-hop-local` 不在主视图 | BGP IPv6 地址族视图 | `ipv6-family unicast` |
| `display bgp peer` / `display bgp routing-table [前缀]` / `display bgp routing-table peer 10.0.12.2 advertised-routes` / `display bgp ipv6 peer` | 查看邻居、BGP 路由与属性、发给指定邻居的路由；`reset bgp all` 在用户视图重置邻居（验证） | 任意视图 | `display bgp peer` |

## C.9 路由策略、重分发与 PBR / MQC

分清边界：`ip-prefix` 匹配前缀与掩码长度，`filter-policy` 只过滤不改属性，`route-policy` 既能 `if-match` 又能 `apply`，PBR 与 MQC 作用于数据包、不改路由表。route-policy 末尾记得留兜底 permit 节点。

| 命令语法 | 作用与参数 | 视图 | 一行示例 |
|---|---|---|---|
| `ip ip-prefix NAME index 10 permit 172.16.0.0 16 greater-equal 24 less-equal 26` | 前缀列表：匹配前缀与掩码长度范围，`greater-equal`/`less-equal` 管掩码位数；不写范围时掩码长度须相等；index 小者先匹配，末尾隐含 deny | 系统视图 | `ip ip-prefix NAME index 10 permit 172.16.0.0 16 greater-equal 24 less-equal 26` |
| `ip community-list 100 permit 65002:100` | 团体列表；部分版本用 `ip community-filter`，以设备版本为准 | 系统视图 | `ip community-list 100 permit 65002:100` |
| `ip as-path-filter 1 permit ^65002_` | 正则匹配 AS_Path，`^$` 表示本地始发 | 系统视图 | `ip as-path-filter 1 permit ^65002_` |
| `route-policy LP permit node 10` | 创建策略节点；node 编号小先匹配、先命中先停，node 间是「或」，同 node 多个 `if-match` 是「与」；全不匹配默认拒绝 | 系统视图 / route-policy 视图 | `route-policy LP permit node 10` |
| `if-match ip-prefix XX` / `if-match community 100` / `if-match tag 100` / `if-match acl 3000` | 匹配条件；`if-match acl` 命中 deny 只表示不匹配，不是拒绝路由 | route-policy 视图 | `if-match ip-prefix TO-R3` |
| `apply local-preference 200` / `apply as-path 65002 65002 additive` / `apply cost 100` / `apply tag 100` | 改属性：Local_Pref 大优、AS_Path 加长（`additive` 追加）、BGP 中 `apply cost` 是 MED（小优）、Tag 只作记号防回灌；只在 permit node 生效 | route-policy 视图 | `apply local-preference 200` |
| `apply community 65002:100` | 打团体属性，发送方还需 `advertise-community` 才会带出 | route-policy 视图 | `apply community 65002:100` |
| `filter-policy ip-prefix XX import\|export` | 只过滤不改属性；OSPF import 只影响本机路由表，不动 LSDB | 协议视图 | `filter-policy ip-prefix DENY30 import` |
| `import-route bgp cost 10 type 1 route-policy BGP-TO-OSPF` | 重分发时引用 route-policy 做过滤与属性修改 | OSPF 视图 | `import-route bgp cost 10 type 1 route-policy BGP-TO-OSPF` |
| `policy-based-route PBR permit node 10` → `if-match acl 3000` / `apply ip-address next-hop 10.0.13.3` | PBR 按数据包指定下一跳，不改路由表；下一跳不可达通常丢弃 | 系统视图 / PBR 视图 | `apply ip-address next-hop 10.0.13.3` |
| `ip policy-based-route PBR` | 接口应用 PBR；部分版本或平台不支持，可改用 MQC 的 `redirect ip-nexthop`，以设备版本为准 | 接口视图 | `ip policy-based-route PBR` |
| `traffic classifier VOICE operator or` → `if-match acl 3001`；`traffic behavior B1`；`traffic policy P1` → `classifier VOICE behavior B1` | MQC 三件套：分类定义匹配、行为定义动作、策略绑定二者 | 系统视图 / 各策略视图 | `classifier VOICE behavior B1` |
| `traffic-policy QOS_POLICY inbound` | 接口入方向应用 MQC，出方向用 `outbound` | 接口视图 | `traffic-policy QOS_POLICY inbound` |
| `display route-policy` / `display ip ip-prefix` / `display traffic policy statistics interface GigabitEthernet0/0/0 inbound` | 查看策略配置、前缀列表与流策略统计；统计命令以设备版本为准（验证） | 任意视图 | `display ip ip-prefix` |

## C.10 组播

组播配置分三层：全局开启组播路由、接口开启 PIM、接接收者接口开启 IGMP。PIM-SM 的关键是 RP，可每台用 `static-rp` 指定，也可配候选 BSR 与候选 RP 动态选举；RP 和源地址必须单播可达，否则组播表项入接口为空。

| 命令语法 | 作用与参数 | 视图 | 一行示例 |
|---|---|---|---|
| `multicast routing-enable` | 全局开启组播路由，漏配后接口 PIM 不工作 | 系统视图 | `multicast routing-enable` |
| `pim` | 进入 PIM 视图配置 BSR、RP 等全局参数 | 系统视图 | `pim` |
| `c-bsr LoopBack0` / `c-rp LoopBack0` | 候选 BSR / 候选 RP 地址，需单播可达且参与 PIM；也可按版本写地址与组范围 | PIM 视图 | `c-bsr LoopBack0` |
| `static-rp 10.255.0.2` | 静态指定 RP，与 BSR 方案二选一，每台 PIM 路由器都要配 | PIM 视图 | `static-rp 10.255.0.2` |
| `pim sm` / `pim dm` | 接口开启 PIM-SM / PIM-DM，所有参与转发的接口（含 LoopBack0）都要开 | 接口视图 | `pim sm` |
| `igmp enable` | 接接收者的接口开启 IGMP，华为默认 v2 | 接口视图 | `igmp enable` |
| `igmp static-group 239.1.1.1` | 模拟主机加入组播组，常用于 eNSP PC 不发 Report | 接口视图 | `igmp static-group 239.1.1.1` |
| `display pim neighbor` / `display pim interface` / `display pim rp-info` / `display pim bsr-info` | 查看 PIM 邻居、接口与 DR、RP、BSR 信息（验证） | 任意视图 | `display pim neighbor` |
| `display pim routing-table` / `display igmp interface` / `display igmp group` | 查看 `(*,G)`、`(S,G)`、IGMP 参数与组成员（验证） | 任意视图 | `display pim routing-table` |
| `display rpf-info 10.255.0.1` | 查看去往源或 RP 的 RPF 接口与邻居；部分版本在 `display pim` 下，以 `?` 为准（验证） | 任意视图 | `display rpf-info 10.255.0.1` |

## C.11 MPLS 与 LDP

MPLS/LDP 主线：LSR ID 唯一且 IGP 可达，接口同时开 `mpls` 与 `mpls ldp`，`lsp-trigger` 决定哪些路由触发 LSP。`lsp-trigger all` 配在 `[mpls]` 视图而非 `mpls ldp` 视图；默认常见只为 `/32` 主机路由触发，网段抓不到标签先查这里，以设备版本为准。

| 命令语法 | 作用与参数 | 视图 | 一行示例 |
|---|---|---|---|
| `mpls lsr-id 10.255.0.1` | 配置 LSR ID，通常取 LoopBack0，全网唯一并由 IGP 通告 | 系统视图 | `mpls lsr-id 10.255.0.1` |
| `mpls` → `lsp-trigger all` | 全局开 MPLS 并进入 `[mpls]` 视图；所有路由触发 LSP，默认范围以设备版本为准 | 系统视图 / MPLS 视图 | `lsp-trigger all` |
| `mpls ldp` | 全局开启 LDP；发现用 UDP 646，会话用 TCP 646 | 系统视图 | `mpls ldp` |
| `mpls` / `mpls ldp` | 接口开启 MPLS 转发 / LDP，二者缺一不可；面向客户的接口不配 MPLS | 接口视图 | `mpls ldp` |
| `label advertise <参数>` | 调整隐式或显式空标签通告策略，参数随版本不同，以设备版本为准 | MPLS 视图 | `label advertise` |
| `display mpls ldp session` | 查看 LDP 会话，正常为 `Operational`、模式常见为 DU（验证） | 任意视图 | `display mpls ldp session` |
| `display mpls lsp` | 查看 LSP 入/出标签、接口与下一跳，判断 Push/Swap/Pop（验证） | 任意视图 | `display mpls lsp` |
| `display mpls route-state` / `display fib` | 查看 MPLS 路由状态与 FIB，FIB 可看到隧道标识（验证） | 任意视图 | `display mpls route-state` |
| `reset mpls ldp` | 重置 LDP 会话重新协商，命令支持以 `?` 为准 | 用户视图 | `reset mpls ldp` |

## C.12 MPLS VPN

MPLS VPN 按四步记：建 VRF 配 RD/RT、接口绑定 VRF、PE 间在 VPNv4 地址族激活邻居、把 VRF 路由引入 BGP。接口必须先绑定再配 IP，否则绑定会清掉地址；VRF 路由要用 `ip route-static vpn-instance` 或 `ipv4-family vpn-instance` 处理。VRP8 与旧版命令名差异大，以设备版本为准。

| 命令语法 | 作用与参数 | 视图 | 一行示例 |
|---|---|---|---|
| `ip vpn-instance vpn1` | 创建 VRF；VRP8 风格，旧版可能为 `ip vrf vpn1`，以设备版本为准 | 系统视图 | `ip vpn-instance vpn1` |
| `ipv4-family` → `route-distinguisher 65001:100` | 进入 VRF 的 IPv4 地址族；RD 保证 VPNv4 前缀唯一、不参与选路，旧版为 `rd` | VRF 地址族视图 | `route-distinguisher 65001:100` |
| `vpn-target 65001:100 export-extcommunity` / `vpn-target 65001:100 import-extcommunity` | Export 打标、Import 匹配决定路由进入哪个 VRF；旧版为 `route-target` | VRF 地址族视图 | `vpn-target 65001:100 export-extcommunity` |
| `ip binding vpn-instance vpn1` | 接口绑定 VRF，必须在 `ip address` 前配；一个接口只能绑一个 VRF | 接口视图 | `ip binding vpn-instance vpn1` |
| `ip route-static vpn-instance vpn1 192.168.1.0 24 10.1.1.1` | 向指定 VRF 写静态路由；不带 `vpn-instance` 会进入全局路由表 | 系统视图 | `ip route-static vpn-instance vpn1 192.168.1.0 24 10.1.1.1` |
| `ping -vpn-instance vpn1 192.168.2.10` | 在指定 VRF 内测试连通性 | 用户视图 | `ping -vpn-instance vpn1 192.168.2.10` |
| `ipv4-family vpnv4` → `peer 10.255.0.3 enable` | 激活 VPNv4 邻居；不执行 `peer enable` 即使普通 BGP 邻居已建立也不交换 VPNv4 路由 | BGP VPNv4 视图 | `peer 10.255.0.3 enable` |
| `ipv4-family vpn-instance vpn1` → `import-route static` 或 `peer <CE地址> as-number <客户AS>` | 把 VRF 静态、直连或 IGP 路由引入 BGP，或与 CE 建 BGP 邻居 | BGP VRF 地址族视图 | `import-route static` |
| `undo policy vpn-target` | RR 上关闭 RT 过滤，避免无本地 VRF 时丢弃 VPNv4 路由，以设备版本为准 | BGP VPNv4 视图 | `undo policy vpn-target` |
| `display ip vpn-instance` / `display ip routing-table vpn-instance vpn1` / `display bgp vpnv4 all peer` / `display bgp vpnv4 all routing-table` / `display mpls lsp` | 查看 VRF、VRF 路由、VPNv4 邻居与路由、标签 LSP（验证） | 任意视图 | `display ip routing-table vpn-instance vpn1` |

## C.13 IPv6、SLAAC 与 GRE

IPv6 基础配置分全局开关和接口配置，华为路由器接口默认抑制 RA，要让主机做 SLAAC 必须执行 `undo ipv6 nd ra halt`。用路由器模拟主机时，`ipv6 address auto link-local` 与 `auto global` 都要配。GRE 外层用 IPv4 地址定位两端，内层可承载 IPv4 或 IPv6，不加密且要预留封装开销。

| 命令语法 | 作用与参数 | 视图 | 一行示例 |
|---|---|---|---|
| `ipv6` | 全局开启 IPv6 报文转发 | 系统视图 | `ipv6` |
| `ipv6 enable` | 接口启用 IPv6 并自动生成链路本地地址 | 接口视图 | `ipv6 enable` |
| `ipv6 address 2001:db8:1::1 64` | 配置全球单播地址，文档示例用 `2001:db8::/32` | 接口视图 | `ipv6 address 2001:db8:1::1 64` |
| `ipv6 address auto link-local` / `ipv6 address auto global` | 自动生成 LLA / 用 RA 前缀生成 GUA；SLAAC 主机侧两条都配 | 接口视图 | `ipv6 address auto global` |
| `undo ipv6 nd ra halt` | 允许接口周期发送 RA，华为默认抑制 | 接口视图 | `undo ipv6 nd ra halt` |
| `ipv6 nd ra min-interval 10` / `ipv6 nd ra max-interval 30` | 调 RA 间隔，默认约 200/600 秒；min 不大于 max 的 3/4，受设备最小值限制 | 接口视图 | `ipv6 nd ra min-interval 10` |
| `ipv6 nd autoconfig managed-address-flag` / `ipv6 nd autoconfig other-flag` | 设置 RA 的 M/O 标志：M=1 用有状态 DHCPv6 取地址，O=1 取 DNS 等参数；A 默认置 1 | 接口视图 | `ipv6 nd autoconfig other-flag` |
| `ipv6 route-static 2001:db8:2:: 64 2001:db8:12::2` | 配置 IPv6 静态路由 | 系统视图 | `ipv6 route-static 2001:db8:2:: 64 2001:db8:12::2` |
| `ping ipv6 2001:db8:2::1` / `ping ipv6 -i GigabitEthernet0/0/0 fe80::1` | IPv6 连通性测试；链路本地地址必须用 `-i` 指定出接口 | 用户视图 | `ping ipv6 2001:db8:2::1` |
| `display ipv6 interface brief` / `display ipv6 interface GigabitEthernet0/0/0` / `display ipv6 neighbors` / `display ipv6 routing-table` | 查看接口、RA 标志、邻居缓存与路由（验证） | 任意视图 | `display ipv6 interface brief` |
| `interface Tunnel0/0/0` → `tunnel-protocol gre` → `source 203.0.113.1` → `destination 198.51.100.2` | 创建 GRE 隧道，源和目的为外层 IPv4 地址，必须可达；不加密，MTU 增加约 24 字节 | 接口视图 / Tunnel 接口视图 | `tunnel-protocol gre` |
| `ip address 10.10.10.1 24` / `ipv6 enable` / `ipv6 address 2001:db8:99::1 64` | 在隧道接口配内层 IPv4 或 IPv6 地址 | Tunnel 接口视图 | `ip address 10.10.10.1 24` |
| `display interface Tunnel0/0/0` / `tracert ipv6 2001:db8:99::2` | 查看隧道状态与 IPv6 路径（验证） | 任意视图 | `display interface Tunnel0/0/0` |

## C.14 VXLAN 与 EVPN

VXLAN 用 VNI 标识二层网络，EVPN 用 MP-BGP 同步 MAC/IP 与 VTEP 信息。下面以 CloudEngine 系列 VRP8 风格为例，与 eNSP 中 AR 的命令体系差别很大；CE 物理口默认关闭且默认二层，配 IP 要先切三层。最易漏两处：未执行 `evpn-overlay enable` 时 `l2vpn-family evpn` 不可用；纯 RR 要关闭 RT 过滤并配 `reflect-client` 才会反射路由。

| 命令语法 | 作用与参数 | 视图 | 一行示例 |
|---|---|---|---|
| `evpn-overlay enable` | 全局开启 EVPN Overlay 的前置开关，以设备版本为准 | 系统视图 | `evpn-overlay enable` |
| `bridge-domain 10` | 创建广播域 BD，可绑定一个 VNI 和多个 VLAN | 系统视图 | `bridge-domain 10` |
| `vxlan vni 10000` | BD 绑定 VNI；两端同一二层域 VNI 必须相同，BD 号可本地不同 | BD 视图 | `vxlan vni 10000` |
| `evpn` → `route-distinguisher 65001:10010` / `vpn-target 65001:10010 export-extcommunity` / `vpn-target 65001:10010 import-extcommunity` | 进入 BD 的 EVPN 实例视图配 RD/RT；两端同 VNI 的 RT 必须匹配 | BD-EVPN 视图 | `vpn-target 65001:10010 export-extcommunity` |
| `interface Nve1` → `source 10.255.0.1` | VTEP 的 NVE 接口与源地址，通常取 LoopBack0，Underlay 必须可达 | Nve1 接口视图 | `source 10.255.0.1` |
| `vni 10000 head-end peer-list protocol bgp` | 按 Type 3 路由自动生成该 VNI 的头端复制列表，无需手工写对端 VTEP | Nve1 接口视图 | `vni 10000 head-end peer-list protocol bgp` |
| `interface GigabitEthernet1/0/0.10 mode l2` | 创建二层子接口；主接口须保持二层，若曾 `undo portswitch` 会报 Route Port，要切回 `portswitch` | 系统视图 / 接口视图 | `interface GigabitEthernet1/0/0.10 mode l2` |
| `encapsulation dot1q vid 10` / `bridge-domain 10` | 二层子接口匹配 VLAN 10 标签并送入 BD 10 | 二层子接口视图 | `encapsulation dot1q vid 10` |
| `undo portswitch` / `portswitch` / `undo shutdown` | 物理口切三层 / 切二层 / 开启接口；CE 物理口默认关闭 | 接口视图 | `undo shutdown` |
| `bgp 65001` → `l2vpn-family evpn` | 在 BGP 视图下进入 EVPN 地址族 | BGP 视图 | `l2vpn-family evpn` |
| `peer 10.255.0.254 enable` / `policy vpn-target` | 激活 EVPN 邻居并按 RT 过滤，Leaf 通常保留过滤以隔离租户 | BGP EVPN 地址族视图 | `peer 10.255.0.254 enable` |
| `undo policy vpn-target` / `reflect-client` | RR 上关闭 RT 过滤并标记客户端，否则无本地 BD/VRF 时会丢路由 | BGP EVPN 地址族视图 | `undo policy vpn-target` |
| `commit` | VRP8 两阶段配置提交，改完不提交不生效 | 配置视图 | `commit` |
| `display bgp evpn peer` / `display bgp evpn all routing-table` / `display vxlan vni` / `display vxlan tunnel` / `display bridge-domain` / `display mac-address` | 查看 EVPN 邻居与路由（CE 上 `all` 不能省）、VNI 与复制列表、隧道、BD、MAC 表（验证） | 任意视图 | `display bgp evpn all routing-table` |

## C.15 自动化与 NETCONF

NETCONF 基于 SSH、使用 XML 编码，默认端口 830。华为设备上 `snetconf server enable` 通常在 TCP 22 使能 NETCONF，而 NETCONF 视图的 `protocol inbound ssh port 830` 才在 830 使能，二者不是一回事；用户服务类型还必须包含 `snetconf`。部分版本命令有 `stelnet server enable` 与 `ssh server enable` 等差异，以设备版本为准。

| 命令语法 | 作用与参数 | 视图 | 一行示例 |
|---|---|---|---|
| `stelnet server enable` | 开启 SSH 服务器，供登录和 NETCONF 子系统使用；部分版本不同，以设备版本为准 | 系统视图 | `stelnet server enable` |
| `aaa` → `local-user netops password cipher <密码>` / `local-user netops privilege level 15` / `local-user netops service-type ssh` | 创建本地用户、设密码、权限级别与服务类型；新版本级别可能为 `level 3`，以设备版本为准 | AAA 视图 | `local-user netops service-type ssh` |
| `ssh user netops authentication-type password` | 指定 SSH 用户用密码认证，密码由 AAA 校验 | 系统视图 | `ssh user netops authentication-type password` |
| `ssh user netops service-type all` | 允许该用户使用 stelnet、snetconf 等服务；生产按需开放 | 系统视图 | `ssh user netops service-type all` |
| `user-interface vty 0 4` → `authentication-mode aaa` / `protocol inbound ssh` | VTY 用 AAA 认证并只允许 SSH，两条缺一不可 | 系统视图 / VTY 视图 | `protocol inbound ssh` |
| `snetconf server enable` | 在 TCP 22 使能 NETCONF，以设备版本为准 | 系统视图 | `snetconf server enable` |
| `netconf` → `protocol inbound ssh port 830` | 在 TCP 830 使能 NETCONF，客户端连 830 时两者都要确认 | NETCONF 视图 | `protocol inbound ssh port 830` |
| `display ssh server status` / `display ssh user-information` / `display tcp status` | 查看 SSH 与 830 状态、用户服务类型、监听端口（验证） | 任意视图 | `display ssh server status` |
| `ssh -p 830 -s netops@10.0.27.1 netconf` | 外部客户端测试 NETCONF 子系统，收到 `<hello>` XML 说明通道已通 | 外部客户端 | `ssh -p 830 -s netops@10.0.27.1 netconf` |

## C.16 VRRP、BFD、NTP 与可靠性

VRRP 决定网关由哪台设备承担，BFD 毫秒级发现转发故障并通知上层，NTP 统一时钟。VRRP 的 IP 拥有者优先级为 255、默认 100、抢占默认开启；BFD 检测时间 = 发送间隔 × 检测倍数，通常两端都要配。GR 依赖邻居 Helper，NSR 靠双主控热备让邻居无感。

| 命令语法 | 作用与参数 | 视图 | 一行示例 |
|---|---|---|---|
| `vrrp vrid 1 virtual-ip 192.168.1.254` | 接口加入 VRRP 备份组并配虚拟 IP，两端 VRID 与虚拟 IP 须一致 | 接口视图 | `vrrp vrid 1 virtual-ip 192.168.1.254` |
| `vrrp vrid 1 priority 120` | 优先级大者优，默认 100，IP 拥有者固定 255；相同则比较接口 IP | 接口视图 | `vrrp vrid 1 priority 120` |
| `vrrp vrid 1 preempt-mode timer delay 20` | 抢占默认开启，可设延迟抢占时间，单位秒 | 接口视图 | `vrrp vrid 1 preempt-mode timer delay 20` |
| `vrrp vrid 1 track interface GigabitEthernet0/0/1 reduced 30` | 跟踪上行接口，故障时降优先级 30 让 Backup 接管，避免网关活着但出不去 | 接口视图 | `vrrp vrid 1 track interface GigabitEthernet0/0/1 reduced 30` |
| `vrrp vrid 1 track bfd-session abcd` | 跟踪 BFD 会话加速切换，以设备版本为准 | 接口视图 | `vrrp vrid 1 track bfd-session abcd` |
| `display vrrp brief` / `display vrrp` | 查看 VRRP 角色、优先级、虚拟 IP 与虚拟 MAC（验证） | 任意视图 | `display vrrp brief` |
| `bfd abcd bind peer-ip 10.0.12.2 source-ip 10.0.12.1` | 创建静态 BFD 会话，两端都要配；部分版本需先全局执行 `bfd`，以设备版本为准 | 系统视图 | `bfd abcd bind peer-ip 10.0.12.2 source-ip 10.0.12.1` |
| `ip route-static ... track bfd-session abcd` / `ospf` 下 `bfd all-interfaces enable` / `peer x bfd enable` | 静态路由、OSPF、BGP 联动 BFD 的典型位置；联动通常要求两端都开 | 系统视图 / OSPF 视图 / BGP 视图 | `bfd all-interfaces enable` |
| `ntp-service unicast-server 192.0.2.10` | 配 NTP 服务器，客户端向服务器单向同步；对等体可用 `ntp-service unicast-peer`（以设备版本为准） | 系统视图 | `ntp-service unicast-server 192.0.2.10` |
| `display ntp-service status` / `display ntp-service sessions` | 查看 NTP 同步状态、stratum、参考源与会话（验证） | 任意视图 | `display ntp-service status` |
| `graceful-restart` / `non-stop-routing` | GR 需邻居 Helper；NSR 靠双主控热备；配在 OSPF、BGP 等协议视图，支持情况以设备版本为准 | 协议视图 | `graceful-restart` |

## C.17 QoS 与 AAA

QoS 以 MQC 三件套为主：分类定义匹配什么，行为定义怎么处理，策略绑定并在接口应用。DSCP 为 6 位、CoS 为 3 位，EF 对应 DSCP 46；CAR 对超速流量丢弃或降级，GTS 缓存，限速命令参数随版本差异大，以设备版本为准。AAA 负责认证、授权、计费，RADIUS 用 UDP 1812/1813，HWTACACS 用 TCP 49 且支持命令级授权。

| 命令语法 | 作用与参数 | 视图 | 一行示例 |
|---|---|---|---|
| `traffic classifier VOICE operator or` → `if-match acl 3001` | 定义流分类，`operator or` 表示多条条件取「或」，`and` 取「与」 | 系统视图 / 流分类视图 | `traffic classifier VOICE operator or` |
| `traffic behavior VOICE_BEHAVIOR` → `remark dscp ef` / `queue ef bandwidth 2000` | 定义流行为：重标记 DSCP 与队列带宽；其他限速、丢弃、重定向动作以设备版本为准 | 系统视图 / 流行为视图 | `remark dscp ef` |
| `traffic policy QOS_POLICY` → `classifier VOICE behavior VOICE_BEHAVIOR` | 把流分类与流行为绑定成流策略 | 系统视图 / 流策略视图 | `classifier VOICE behavior VOICE_BEHAVIOR` |
| `traffic-policy QOS_POLICY inbound` | 接口入方向应用流策略，出方向用 `outbound` | 接口视图 | `traffic-policy QOS_POLICY inbound` |
| `display traffic policy statistics interface GigabitEthernet0/0/0 inbound` | 查看流策略匹配统计；命令名和参数以设备版本为准（验证） | 任意视图 | `display traffic policy statistics interface GigabitEthernet0/0/0 inbound` |
| `aaa` | 进入 AAA 视图配置认证、授权、计费方案与域 | 系统视图 | `aaa` |
| `authentication-scheme AUTH1` → `authentication-mode radius local` | 认证方案：先 RADIUS 认证，服务器不可达时退回本地认证，避免管理员也登不上 | AAA 视图 / 认证方案视图 | `authentication-mode radius local` |
| `authorization-scheme AUTHZ1` → `authorization-mode radius local` | 授权方案，指定授权顺序 | AAA 视图 / 授权方案视图 | `authorization-mode radius local` |
| `domain example.com` → `authentication-scheme AUTH1` / `authorization-scheme AUTHZ1` / `radius-server radius1` | 域名下绑定认证、授权方案与服务器模板 | AAA 视图 / 域视图 | `authentication-scheme AUTH1` |
| `radius-server template radius1` → `radius-server shared-key cipher <密钥>` / `radius-server authentication 192.0.2.10 1812` / `radius-server accounting 192.0.2.10 1813` | RADIUS 模板、共享密钥与认证/计费端口；HWTACACS 模板命令以设备版本为准 | 系统视图 / RADIUS 模板视图 | `radius-server authentication 192.0.2.10 1812` |
| `display current-configuration \| include radius` | 过滤查看 AAA 与 RADIUS 配置（验证，过滤方式以设备版本为准） | 任意视图 | `display current-configuration \| include radius` |

## C.18 接入安全、端口安全与 URPF

接入安全围绕同一张 DHCP Snooping 绑定表：IPSG 查 IP 报文的源 IP、源 MAC 与端口，DAI 查 ARP 报文，不一致就丢弃。URPF 检查源地址反向路由，严格模式在非对称路由下容易误丢；端口安全限制可学习 MAC 数量并决定违规动作。

| 命令语法 | 作用与参数 | 视图 | 一行示例 |
|---|---|---|---|
| `dhcp snooping enable` / `dhcp snooping enable vlan 10` | 全局开启 DHCP Snooping / 指定 VLAN 开启 | 系统视图 / VLAN 视图 | `dhcp snooping enable` |
| `dhcp snooping trusted` | 把连接 DHCP 服务器或网关的端口设为信任口，非信任口丢弃服务器方向报文 | 接口视图 | `dhcp snooping trusted` |
| `ip source check user-bind enable` | 开启 IPSG，检查入方向 IP 报文的源 IP、源 MAC、端口与绑定表是否一致 | 接口视图 / VLAN 视图 | `ip source check user-bind enable` |
| `arp anti-attack check user-bind enable` | 开启 DAI，检查入方向 ARP 报文绑定关系；命令形式以设备版本为准 | 接口视图 / VLAN 视图 | `arp anti-attack check user-bind enable` |
| `port-security enable` | 接口开启端口安全 | 接口视图 | `port-security enable` |
| `port-security max-mac-num 2` | 限制接口最多学习的 MAC 数，默认 1 | 接口视图 | `port-security max-mac-num 2` |
| `port-security mac-address sticky` | 把学习到的 MAC 变为粘滞表项，不老化 | 接口视图 | `port-security mac-address sticky` |
| `port-security protect-action restrict` | 违规动作：`protect` 丢弃不告警、`restrict` 丢弃并告警、`shutdown` 置 error-down | 接口视图 | `port-security protect-action restrict` |
| `urpf strict` / `urpf loose` | 开启严格/松散 URPF；严格模式要求源地址反向路由出接口与入接口一致，非对称路由会误丢 | 接口视图 | `urpf strict` |
| `urpf strict allow-default-route` | 严格 URPF 允许匹配默认路由，以设备版本为准 | 接口视图 | `urpf strict allow-default-route` |
| `display dhcp snooping user-bind all` / `display port-security` / `display mac-address` | 查看绑定表、端口安全与违规计数、MAC 表（验证） | 任意视图 | `display dhcp snooping user-bind all` |

## C.19 排错命令索引

排错时不要一上来就重启协议或怀疑模拟器，先按「接口 → 邻居 → 数据库/策略 → 路由表 → 转发」的顺序缩小范围。下表把常见现象和第一批要敲的命令放在一起，其中大部分命令在前文各节已经出现过，这里只做入口索引。

| 现象 | 先查什么 | 关键命令 |
|---|---|---|
| 接口不通、地址是否生效 | 物理与协议状态、接口 IP 与掩码 | `display ip interface brief`、`display interface GigabitEthernet0/0/0` |
| 路由表里没有预期路由 | 路由来源、优先级、过滤与最长匹配 | `display ip routing-table`、`display ip routing-table <目的地址>`、`display ospf routing` |
| OSPF 邻居起不来 | 停在哪个状态、Hello 参数、MTU、Router ID | `display ospf peer brief`、`display ospf interface`、`display ospf error` |
| BGP 邻居停在 Active 或 Idle | 路由可达性、AS 号、TCP 179、更新源与多跳 | `display bgp peer`、`display bgp routing-table <前缀>`、`ping` 与 `tracert` |
| 策略配了不生效 | 引用位置、方向、node 顺序与匹配计数 | `display acl 3000`、`display route-policy`、`display traffic policy statistics` |
| 内网能上外网但外网访问不了服务器 | NAT Server、服务器网关与回程路由 | `display nat server`、`display nat session all`、`display ip routing-table` |
| MPLS 标签或 VPN 路由异常 | LDP 会话、LSP、VPNv4 邻居、VRF 路由表 | `display mpls ldp session`、`display mpls lsp`、`display bgp vpnv4 all peer` |
| VXLAN/EVPN 同网段不通 | EVPN 邻居、Type 2/3 路由、RT、VNI 与 peer list | `display bgp evpn peer`、`display bgp evpn all routing-table`、`display vxlan vni` |

:::exam 考试速记
命令题先判断「在哪台设备、哪个视图」：接口地址、VLAN、STP、NAT、VRRP、PBR 应用都在接口视图；OSPF 的 `network` 在区域视图、`abr-summary` 在源区域视图、`asbr-summary` 在进程视图，OSPFv3 在接口下用 `ospfv3 1 area` 启用；BGP 的邻居、属性策略、聚合在 BGP 视图，VPNv4、IPv4 单播和 IPv6 单播要注意地址族视图，`peer enable` 不能漏。MPLS 的 `lsp-trigger all` 在 `[mpls]` 视图，MPLS VPN 的 RD/RT 在 VRF 地址族视图，EVPN 的 `l2vpn-family evpn` 在 BGP 视图且 CE 上要先开 `evpn-overlay enable`。记不清参数时，先写对命令主干和视图，再补参数；凡是涉及版本差异的命令，用「以设备版本为准、`?` 查看当前视图」兜底，通常仍能拿到关键分。
:::
