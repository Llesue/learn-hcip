# Day 29 · 综合大实验：企业网全流程 {#day-29}

<p class="chapter-sub">VLAN = Virtual Local Area Network（虚拟局域网）　·　OSPF = Open Shortest Path First（开放最短路径优先）<br/>BGP = Border Gateway Protocol（边界网关协议）　·　NAT = Network Address Translation（网络地址转换）<br/>ACL = Access Control List（访问控制列表）</p>

:::key 一句话记住
综合大实验的固定节奏是：**读需求 → 画拓扑 → 规划地址 → 分层配置 → 逐层验证**。每配完一层就验证一层，不要把全部配置敲完再 ping；每一条需求都要同时检查**去程与回程**、**控制平面与转发平面**，任何一侧缺路由或 NAT 没命中，端到端都不会通。
:::

:::note 范围提示
Day 29 位于冲刺阶段，把前四周知识放进同一张企业网拓扑：VLAN（Virtual Local Area Network，虚拟局域网）与 VLANIF（VLAN Interface，VLAN 接口）、OSPF（Open Shortest Path First，开放最短路径优先）、BGP（Border Gateway Protocol，边界网关协议）、NAT（Network Address Translation，网络地址转换）与 ACL（Access Control List，访问控制列表）分别来自第 1～3 周。它属于 HCIP-Datacom 的综合应用，题型接近 H12-821 的综合场景题与实验验证题；实验在 eNSP（Enterprise Network Simulation Platform，企业网络仿真平台）上完成，路由器沿用 AR（Access Router，接入路由器）系列命名 AR1～AR4。
:::

## 0. 今天要解决什么问题

远航贸易总部搬进新园区，同时在华东设了分公司 BJ-Core。总部有办公区、研发区、DMZ（Demilitarized Zone，隔离区）服务器区和访客区，通过两条线路分别连接运营商 A、B（ISP = Internet Service Provider，互联网服务提供商），分公司只连接运营商 A。上线前各方提了问题：

- 财务小张：报销系统在研发区，我在办公区访问不了；
- 研发小李：分公司同事要访问总部测试数据，现在只能干等；
- 外部客户：门户网站放在 DMZ，公网要用固定地址和 80 端口打开；
- 访客：手机连上 Wi-Fi 后只想上网，不能看到财务、研发和服务器区；
- 网管：运营商 A 线路一断，总部不能整体断网，恢复后要自动切回；内网用 `192.168.10.0/24`、`192.168.20.0/24`、`172.16.1.0/24` 等私有地址，出去要做转换；总部与分公司还要互访各自的 LoopBack0。

落到配置上，就是二层 VLAN 隔离、VLANIF 网关、总部 OSPF、双出口 eBGP（External Border Gateway Protocol，外部边界网关协议）、默认路由、Easy IP（华为设备复用出接口公网地址做地址端口转换的方式）、NAT Server（Network Address Translation Server，网络地址转换服务器映射）和访客 ACL。今天要把这些需求同时落到五台网络设备上，并做到每层都能说明为什么、怎么验证、不通查哪里。

## 1. 来历：综合实验考的是什么

企业网出口从单线路走到双线路，是地址压力和可用性要求一起推出来的。20 世纪 90 年代中期 IP（Internet Protocol，互联网协议）地址开始紧张，IETF（Internet Engineering Task Force，互联网工程任务组）在 1996 年发布 RFC（Request for Comments，互联网标准文档）1918，划出 `10.0.0.0/8`、`172.16.0.0/12`、`192.168.0.0/16` 三段私有地址；私有地址不能出现在公网上，1994 年的 RFC 1631 提出 NAT，2001 年的 RFC 3022 补充了端口复用形式的 NAPT（Network Address Port Translation，网络地址端口转换）。地址转换让内网大量使用私有地址，也让「外网主动访问内网服务器」需要额外配置，这就是 NAT Server 的由来。

自治系统之间的路由靠 BGP。BGP-4 在 1995 年由 RFC 1771 标准化，2006 年由 RFC 4271 更新；OSPFv2 的标准是 1998 年的 RFC 2328。企业同时接两家运营商时，静态路由只能处理直连口断开，无法表达优选哪家、从哪家收到哪些前缀，BGP 的属性选路和自动防环正好补上。

综合实验考查的也是这种交叉约束：单章实验问「会不会配 OSPF」，综合实验问「VLAN 没通时 OSPF 为什么起不来、NAT 配好后为什么回程还是不通、主备切换时哪台设备需要改配置」。所以今天不追求命令数量，而追求分层清楚、每层可验证。

## 2. 术语逐个讲

这些术语在前几周都出现过，综合实验会把它们放进同一条流量里。下面按「总部内网、出口与转换、域间路由」三组复习，每张卡都对应一个具体配置点。

### 2.1 总部内网

:::term VLAN | Virtual Local Area Network（虚拟局域网）
按端口把一个物理交换网络切成多个互不干扰的广播域。实验里把办公、研发、DMZ、访客和上联口分别划进 VLAN 10、20、30、40、99；同一 VLAN 内二层直通，跨 VLAN 必须经过三层网关。
:::

:::term VLANIF | VLAN Interface（VLAN 接口）
三层交换机上对应某个 VLAN 的虚拟三层接口。实验里 LSW1 的 VLANIF10（`192.168.10.1/24`）是办公区网关；VLAN 内必须有 up 的成员端口，VLANIF 才会 up，端口划错 VLAN 或终端没开机，网关就不通。
:::

:::term OSPF | Open Shortest Path First（开放最短路径优先）
链路状态内部网关协议，路由器泛洪链路状态并各自算出最短路径树。实验里 LSW1 与 AR1 在区域 0 建邻居，把四个业务网段和 `10.0.0.0/30` 放进 OSPF，再由 AR1 用 `default-route-advertise` 向总部下发默认路由。
:::

### 2.2 出口与地址转换

:::term NAT | Network Address Translation（网络地址转换）
在报文经过路由器时改写 IP 头地址的技术，让私网主机共享少量公网地址访问外部。实验里 AR1 对总部内网出网流量做源地址转换，对公网访问 DMZ 服务器的流量做目的地址转换。
:::

:::term NAPT | Network Address Port Translation（网络地址端口转换）
转换 IP 地址的同时转换传输层端口，让多个内网主机共用一个公网地址。华为用出接口地址做转换的 Easy IP 本质就是 NAPT；AR1 两个出口接口都配 `nat outbound 2000`，主备切换后源地址转换不中断。
:::

:::term NAT Server | Network Address Translation Server（网络地址转换服务器映射）
把公网地址的端口静态映射到内网服务器。实验里在 AR1 主用口把 `203.0.113.3` 的 TCP（Transmission Control Protocol，传输控制协议）80 端口映射到 `172.16.1.10` 的 80 端口，外网访问门户不需要知道内网地址。
:::

:::term ACL | Access Control List（访问控制列表）
按顺序匹配报文的规则集合，用于包过滤、NAT 匹配和路由策略。实验里基本 ACL 2000 圈定做 Easy IP 的内网源网段，高级 ACL 3000 限制访客只能上互联网、不能进入内网。
:::

### 2.3 域间路由与选路

:::term eBGP | External Border Gateway Protocol（外部边界网关协议）
位于两个不同 AS（Autonomous System，自治系统）的 BGP 设备之间建立的邻居关系。eBGP 默认要求直连，交换前缀时在 AS_Path 最前面加自己的 AS 号，下一跳默认是对方接口地址，所以实验用接口地址而不是 LoopBack 建邻居。
:::

:::term Local_Pref | Local Preference（本地优先级）
BGP 的公认自决属性，在同一 AS 内比较去往同一前缀的多条路由，值越大越优先，默认 100。实验里 AR1 对从 ISP-A 收到的路由设 Local_Pref 200，使 ISP-A 成为主用；它只在本地 AS 内有效，不传给 eBGP 邻居。
:::

:::term AS_Path | Autonomous System Path（自治系统路径）
BGP 更新报文中的 AS 号序列，每经过一个 AS 就在最左边加入该 AS 号。它既用于选路（越短越优），也用于防环——收到包含自己 AS 号的路由会直接丢弃；总部和分公司 AS 必须不同，否则对端前缀会被拒收。
:::

## 3. 需求清单与方案设计

### 3.1 需求清单

| 编号 | 业务需求（使用方视角） | 技术要点 |
|---|---|---|
| R1 | 总部办公、研发、DMZ、访客四个区域二层隔离，各自以 LSW1 为网关；办公要能访问研发和 DMZ | VLAN、Access 口、VLANIF、VLAN 间路由 |
| R2 | 总部内网通过 OSPF 互通，内网设备自动学到出口默认路由 | OSPF 区域 0、`/30` 反掩码、`default-route-advertise` |
| R3 | 总部双出口接 ISP-A、ISP-B，主用 ISP-A；ISP-A 故障自动走 ISP-B，恢复后自动切回 | eBGP、Local_Pref 200、`shutdown` 验证 |
| R4 | 办公、研发、DMZ、访客通过 Easy IP 访问互联网；两个出口都能做地址转换 | ACL 2000、NAPT、两个出口接口 `nat outbound` |
| R5 | 外网通过公网地址 `203.0.113.3:80` 访问 DMZ 的网页服务 | NAT Server、Server1 网关、LSW1 回程默认路由 |
| R6 | 分公司 BJ-Core 通过 ISP-A 接入，与总部交换路由，并互访双方 LoopBack0 | 分支 AS 65002、eBGP、AS_Path（Autonomous System Path，自治系统路径）防环、`network` 掩码 |
| R7 | 访客只能访问互联网，不能访问办公、研发、DMZ 以及总部和分公司的 LoopBack | 高级 ACL 3000、接入口入方向 `traffic-filter` |
| R8 | 每条需求都能用显示命令和 ping 验证，主备切换可重复演练 | 分层验证、端到端验收清单 |

### 3.2 分层方案与关键取舍

**配置顺序固定为五层：** 二层（VLAN 与 Access 口）→ 三层内网（VLANIF 与 OSPF）→ 出口路由（eBGP、默认路由、Local_Pref）→ 地址转换（Easy IP、NAT Server）→ 流量策略（访客 ACL）。上一层没验证通过就不做下一层，因为下层的现象会被上层故障掩盖。

几个设计取舍要提前说清：

1. **上联口用 Access 而不是 Trunk。** LSW1 的 GE0/0/4 只承载 VLAN99，配成 `access` 发出的是不带标签的帧，AR1 物理口 GE0/0/0 直接配 `10.0.0.2/30` 即可。改用 Trunk 则两端都要放行 VLAN99，AR1 还要配子接口和 `dot1q termination vid 99`，多一个「忘写 `allow-pass`」的故障点。
2. **AR1 与 ISP-A 之间用 `/29`，为 NAT Server 留地址。** `203.0.113.0/29` 可用地址 `.1`～`.6`，AR1 占 `.1`、AR2 占 `.2`，把 `.3` 留给 NAT Server；接口 IP 不能同时做 NAT Server 的公网地址，否则报地址冲突。
3. **总部和分公司使用不同 AS。** 总部 AS 65001，分公司 AS 65002。AS_Path 防环规定路由器拒收 AS_Path 中包含自己 AS 号的路由；两地都用 65001 时，对方通告的 `/32` 前缀会被自己丢掉。
4. **默认路由由运营商侧产生。** AR2、AR4 配置静态 `NULL0`（空接口）默认路由，再在 BGP 里 `network 0.0.0.0 0.0.0.0` 通告给客户；AR1 从两家各收到一条默认路由，再用 OSPF 的 `default-route-advertise` 下发总部。
5. **Local_Pref 决定主备，不是可选项。** AR1 把从 ISP-A 收到的路由设为 Local_Pref 200，ISP-B 保持默认 100。如果不配，两条都是 100，继续比较到对端 Router ID（路由器标识）时，AR4 的 `192.0.2.1` 小于 AR2 的 `198.51.100.1`，反而会让 ISP-B 当选主用。
6. **ACL 2000 不包含 `10.255.1.1/32`。** 总部与分公司的 LoopBack 互访要保留原始源地址，靠 BGP 前缀回程；两个出口接口都挂 `nat outbound 2000`，备用口才能在主用故障时把源地址换成自己的接口地址。

## 4. 拓扑与地址规划

### 4.1 拓扑

拓扑中的 PC（Personal Computer，个人计算机）为终端，Server1 为 DMZ 网页服务器。

```
PC1 办公 VLAN10 ── GE0/0/1 ┐
PC2 研发 VLAN20 ── GE0/0/2 ┤
Server1 DMZ VLAN30 ─ GE0/0/3 ┼── LSW1 ── GE0/0/4/VLAN99 ── 10.0.0.0/30 ── AR1
PC3 访客 VLAN40 ── GE0/0/5 ┘                                                  │
                                    ┌──────────────────────────────────────────┤
                                    │ GE0/0/1 203.0.113.1/29                   │ GE0/0/2 203.0.113.9/30
                                    │        │                                 │        │
                                    │   203.0.113.2/29                    203.0.113.10/30
                                    │        │                                 │        │
                                    │  AR2（ISP-A，AS 65100）            AR4（ISP-B，AS 65200）
                                    │  Lo0 198.51.100.1/32              Lo0 192.0.2.1/32
                                    │        │
                                    │  GE0/0/1 198.51.100.5/30
                                    │        │
                                    │  198.51.100.6/30 GE0/0/0
                                    │        │
                                    │  AR3（分公司 BJ-Core，AS 65002）
                                    │  Lo0 10.255.3.3/32
```

LSW1 是总部核心三层交换机，负责业务 VLAN 网关和内网路由；AR1 是总部出口，跑 eBGP 并承担 NAT；AR2、AR4 模拟运营商 A、B；AR3 模拟分公司出口。四台 PC 终端和 Server1 都使用静态地址，服务器开启网页服务。

### 4.2 完整地址表

| 设备 | 角色 / AS | 接口 | 地址/掩码 | 对端 / 用途 |
|---|---|---|---|---|
| LSW1 | 总部核心三层交换机 | GE0/0/1 | Access VLAN10 | 接 PC1 |
| LSW1 | — | GE0/0/2 | Access VLAN20 | 接 PC2 |
| LSW1 | — | GE0/0/3 | Access VLAN30 | 接 Server1 |
| LSW1 | — | GE0/0/5 | Access VLAN40 | 接 PC3 |
| LSW1 | — | GE0/0/4 | Access VLAN99 | 上联 AR1 |
| LSW1 | — | VLANIF10 | `192.168.10.1/24` | 办公网关 |
| LSW1 | — | VLANIF20 | `192.168.20.1/24` | 研发网关 |
| LSW1 | — | VLANIF30 | `172.16.1.1/24` | DMZ 网关 |
| LSW1 | — | VLANIF40 | `192.168.40.1/24` | 访客网关 |
| LSW1 | — | VLANIF99 | `10.0.0.1/30` | 互联 AR1 |
| AR1 | 总部出口 / AS 65001 | GE0/0/0 | `10.0.0.2/30` | 接 LSW1 |
| AR1 | — | GE0/0/1 | `203.0.113.1/29` | 接 ISP-A；主用出口与 NAT 主口 |
| AR1 | — | GE0/0/2 | `203.0.113.9/30` | 接 ISP-B；备用出口与 NAT 备口 |
| AR1 | — | LoopBack0 | `10.255.1.1/32` | Router ID；BGP 通告前缀 |
| AR2 | 运营商 A / AS 65100 | GE0/0/0 | `203.0.113.2/29` | 接 AR1 |
| AR2 | — | GE0/0/1 | `198.51.100.5/30` | 接 AR3 |
| AR2 | — | LoopBack0 | `198.51.100.1/32` | Router ID；测试前缀 |
| AR4 | 运营商 B / AS 65200 | GE0/0/0 | `203.0.113.10/30` | 接 AR1 |
| AR4 | — | LoopBack0 | `192.0.2.1/32` | Router ID；测试前缀 |
| AR3 | 分公司 BJ-Core / AS 65002 | GE0/0/0 | `198.51.100.6/30` | 接 AR2 |
| AR3 | — | LoopBack0 | `10.255.3.3/32` | Router ID；BGP 通告前缀 |
| PC1 | 办公终端 | 网卡 | `192.168.10.10/24` | 网关 `192.168.10.1` |
| PC2 | 研发终端 | 网卡 | `192.168.20.10/24` | 网关 `192.168.20.1` |
| Server1 | DMZ 服务器 | 网卡 | `172.16.1.10/24` | 网关 `172.16.1.1`，开启网页服务 |
| PC3 | 访客终端 | 网卡 | `192.168.40.10/24` | 网关 `192.168.40.1` |

### 4.3 网段汇总与一处地址冲突处理

| 网段 | 用途 | 分配说明 |
|---|---|---|
| `192.168.10.0/24` | VLAN10 办公 | 网关 `.1`，PC1 `.10` |
| `192.168.20.0/24` | VLAN20 研发 | 网关 `.1`，PC2 `.10` |
| `172.16.1.0/24` | VLAN30 DMZ | 网关 `.1`，Server1 `.10` |
| `192.168.40.0/24` | VLAN40 访客 | 网关 `.1`，PC3 `.10` |
| `10.0.0.0/30` | LSW1↔AR1 | LSW1 `.1`，AR1 `.2` |
| `203.0.113.0/29` | AR1↔AR2 | AR1 `.1`，AR2 `.2`，`.3` 留给 NAT Server，`.4`～`.6` 未用 |
| `203.0.113.8/30` | AR1↔AR4 | AR1 `.9`，AR4 `.10` |
| `198.51.100.4/30` | AR2↔AR3 | AR2 `.5`，AR3 `.6` |
| `198.51.100.1/32` | AR2 LoopBack0 | Router ID 与测试前缀 |
| `192.0.2.1/32` | AR4 LoopBack0 | Router ID 与测试前缀 |
| `10.255.1.1/32` | AR1 LoopBack0 | 总部 BGP 通告前缀 |
| `10.255.3.3/32` | AR3 LoopBack0 | 分公司 BGP 通告前缀 |

关于 `198.51.100.0/30` 的说明：如果 AR2↔AR3 互联段取 `198.51.100.0/30`，可用地址 `.1` 会和 AR2 的 LoopBack0 `198.51.100.1/32` 冲突，`.2` 又不够两端用，所以本规划把互联段顺延为 `198.51.100.4/30`，保留 AR2 的 LoopBack0。若实验要求互联段固定为 `198.51.100.0/30`，则把 AR2 的 LoopBack0 改成同地址块另一个 `/32`（如 `198.51.100.9/32`），二者只能改一个。

## 5. 实验步骤一：总部二层与内网 OSPF

先把四台终端和服务器配好静态地址与网关，再开始配网络设备。以下命令以 VRP（Versatile Routing Platform，通用路由平台）常见版本为例，不同版本有差异时用 `?` 查看当前视图命令。

### 5.1 本阶段新增命令对照

| 命令 | 作用 | 关键点 |
|---|---|---|
| `vlan batch 10 20 30 40 99` | 批量创建 VLAN | 一次建五个业务与互联 VLAN |
| `port link-type access` / `port default vlan 10` | 接口设为 Access 并划入 VLAN10 | 接终端和只承载一个 VLAN 的上联口 |
| `interface Vlanif10` | 进入 VLANIF10 | 编号与 VLAN 对应，配三层网关地址 |
| `ospf 1 router-id 1.1.1.1` | 启动 OSPF 进程 1 并指定 Router ID | Router ID 全网唯一，建议用 LoopBack 或手工指定 |
| `network 192.168.10.0 0.0.0.255` | 把匹配接口加入 OSPF 区域 | 第二项是反掩码，`/30` 用 `0.0.0.3` |
| `default-route-advertise` | 向 OSPF 区域下发默认路由 | 在 OSPF 视图配置，本地路由表必须先有默认路由 |
| `display vlan` / `display ip interface brief` | 查看 VLAN 成员与接口 up/down | 排查端口划错 VLAN 与 VLANIF down 的第一条命令 |

### 5.2 第 1 步：LSW1 的 VLAN 与 VLANIF

```
system-view
sysname LSW1
vlan batch 10 20 30 40 99
interface GigabitEthernet0/0/1
 port link-type access
 port default vlan 10
interface GigabitEthernet0/0/2
 port link-type access
 port default vlan 20
interface GigabitEthernet0/0/3
 port link-type access
 port default vlan 30
interface GigabitEthernet0/0/5
 port link-type access
 port default vlan 40
interface GigabitEthernet0/0/4
 port link-type access
 port default vlan 99
quit
interface Vlanif10
 ip address 192.168.10.1 24
interface Vlanif20
 ip address 192.168.20.1 24
interface Vlanif30
 ip address 172.16.1.1 24
interface Vlanif40
 ip address 192.168.40.1 24
interface Vlanif99
 ip address 10.0.0.1 30
quit
ospf 1 router-id 1.1.1.1
 area 0
  network 192.168.10.0 0.0.0.255
  network 192.168.20.0 0.0.0.255
  network 172.16.1.0 0.0.0.255
  network 192.168.40.0 0.0.0.255
  network 10.0.0.0 0.0.0.3
 quit
quit
```

这段配置在做什么：

- `vlan batch` 一次建好五个 VLAN；每个接入口用 `port link-type access` 改成 Access，再用 `port default vlan X` 划入对应 VLAN。GE0/0/4 只承载 VLAN99，也用 Access 而不是 Trunk。
- 每个 `Vlanif` 地址就是对应网段的网关，四台终端的网关必须分别指向 `.1`。**VLANIF 只有在所属 VLAN 内至少有一个 up 的成员端口时才会 up**；终端没启动、网线没连或端口划错 VLAN，VLANIF 就会 down，表现为网关不通、OSPF 邻居起不来。
- OSPF 的 `network` 第二项是反掩码：`0` 必须匹配，`1` 不关心。`/24` 写 `0.0.0.255`，`/30` 写 `0.0.0.3`，`/32` 写 `0.0.0.0`。常见坑是在 `/30` 上照抄 `0.0.0.0` 又写网络地址 `10.0.0.0`，结果只匹配 `10.0.0.0`，接口 `10.0.0.1` 没被使能进 OSPF，邻居永远起不来；写成 `0.0.0.255` 则匹配范围过大，容易误宣告其他接口。
- 访客 VLAN40 也要宣告进 OSPF，因为访客要经 LSW1 和 AR1 出去上网；限制访客放在后面用 ACL 做，而不是靠不宣告网段。

### 5.3 第 2 步：AR1 内网接口与 OSPF

```
system-view
sysname AR1
interface GigabitEthernet0/0/0
 ip address 10.0.0.2 30
interface GigabitEthernet0/0/1
 ip address 203.0.113.1 29
interface GigabitEthernet0/0/2
 ip address 203.0.113.9 30
interface LoopBack0
 ip address 10.255.1.1 32
quit
ospf 1 router-id 10.255.1.1
 area 0
  network 10.0.0.0 0.0.0.3
  network 10.255.1.1 0.0.0.0
 quit
quit
```

这段配置的要点：

- GE0/0/0 与 LSW1 的 VLANIF99 同属 `10.0.0.0/30`；GE0/0/1、GE0/0/2 是两个公网出口，先配地址但不宣告进 OSPF。
- `network 10.0.0.0 0.0.0.3` 匹配 `10.0.0.2` 所在接口；`network 10.255.1.1 0.0.0.0` 精确使能 LoopBack0。这里的 `0.0.0.0` 是 OSPF 反掩码，与后面 BGP 的掩码写法不是一回事。
- 先不配 `default-route-advertise`：AR1 路由表还没有默认路由，下发不出去；等第 6 节配好双出口 BGP 后再加。
- Router ID 手工指定：LSW1 用 `1.1.1.1`，AR1 用 `10.255.1.1`，必须全网唯一。

### 5.4 本阶段验证

在 LSW1 上执行：

```
display vlan
display ip interface brief
display ospf peer brief
display ip routing-table protocol ospf
```

在 AR1 上执行：

```
display ip routing-table protocol ospf
```

预期现象：

- LSW1 的 `display vlan` 显示五个 VLAN 成员端口与拓扑一致；`display ip interface brief` 中五个 VLANIF 都是 `up/up`。
- 邻居稳定后，LSW1 的 `display ospf peer brief` 看到 `10.0.0.2` 为 `Full`，AR1 看到 `10.0.0.1` 为 `Full`。
- LSW1 路由表有 `10.255.1.1/32`，下一跳 `10.0.0.2`；AR1 路由表有四个业务网段，下一跳都是 `10.0.0.1`。
- PC1 ping PC2、Server1、`10.0.0.2` 都应通；PC3 此时也能 ping PC1，因为访客 ACL 还没配，第 6.7 步会收紧。
- PC1 ping `198.51.100.1` 此时超时，因为 LSW1 还没有默认路由、AR1 还没有 BGP/NAT，这是预期现象。

## 6. 实验步骤二：出口、分支与策略

### 6.1 本阶段新增命令

| 命令 | 作用 | 关键参数 |
|---|---|---|
| `route-policy LP permit node 10` / `apply local-preference 200` | 定义路由策略并修改本地优先级 | node 按编号从小到大匹配；没有 `if-match` 表示匹配所有 |
| `peer 203.0.113.2 route-policy LP import` | 对从该邻居收到的路由应用策略 | `import` 影响本设备选路，`export` 影响发出的路由 |
| `ip route-static 0.0.0.0 0.0.0.0 NULL0` | 在 AR2、AR4 上生成本地默认路由 | 下一跳是空接口，用于配合 BGP 产生默认路由 |
| `network 0.0.0.0 0.0.0.0` / `network 10.255.1.1 255.255.255.255` | BGP 通告默认路由与 `/32` 主机前缀 | 第二项是掩码，必须与本地路由表精确前缀一致 |
| `default-route imported` | 将本地默认路由导入 BGP，部分版本支持 | 通常要配合 `import-route` 才有输出，以版本为准 |
| `nat outbound 2000` | 接口上匹配 ACL 2000 的流量做 Easy IP | 源地址换成该接口地址并复用端口 |
| `nat server protocol tcp global 203.0.113.3 80 inside 172.16.1.10 80` | 把公网 TCP 80 映射到内网服务器的 80 | `global` 必须是接口之外的独立公网地址 |
| `traffic-filter inbound acl 3000` | 在接口入方向应用 ACL 3000 | 入方向靠近源，适合拦截访客 |

### 6.2 第 3 步：AR1 双出口 eBGP 与主备策略

```
route-policy LP permit node 10
 apply local-preference 200
quit
bgp 65001
 router-id 10.255.1.1
 peer 203.0.113.2 as-number 65100
 peer 203.0.113.10 as-number 65200
 peer 203.0.113.2 route-policy LP import
 network 10.255.1.1 255.255.255.255
quit
ospf 1
 default-route-advertise
quit
```

这段配置在做什么：

- `route-policy LP permit node 10` 没有 `if-match`，表示放行所有路由，`apply local-preference 200` 把本地优先级改成 200；通过 `peer 203.0.113.2 route-policy LP import` 应用在从 ISP-A 收到的入方向，只改变 AR1 自己的选路，不会把 Local_Pref 传给 ISP。
- 两个 `peer ... as-number` 分别建立到 ISP-A（AS 65100）和 ISP-B（AS 65200）的 eBGP 邻居；`network 10.255.1.1 255.255.255.255` 把总部 LoopBack0 以 `/32` 通告给两家运营商，第二项是掩码而不是反掩码。
- `default-route-advertise` 让 AR1 把路由表中的默认路由通过 OSPF 下发总部，前提是 AR1 已有一条有效默认路由；所以要先配好两家运营商的 BGP，再回来看 LSW1 是否学到默认路由。

### 6.3 第 4 步：ISP-A（AR2）与 ISP-B（AR4）

AR2：

```
system-view
sysname AR2
interface GigabitEthernet0/0/0
 ip address 203.0.113.2 29
interface GigabitEthernet0/0/1
 ip address 198.51.100.5 30
interface LoopBack0
 ip address 198.51.100.1 32
quit
ip route-static 0.0.0.0 0.0.0.0 NULL0
bgp 65100
 router-id 198.51.100.1
 peer 203.0.113.1 as-number 65001
 peer 198.51.100.6 as-number 65002
 network 0.0.0.0 0.0.0.0
 network 198.51.100.1 255.255.255.255
quit
```

AR4：

```
system-view
sysname AR4
interface GigabitEthernet0/0/0
 ip address 203.0.113.10 30
interface LoopBack0
 ip address 192.0.2.1 32
quit
ip route-static 0.0.0.0 0.0.0.0 NULL0
bgp 65200
 router-id 192.0.2.1
 peer 203.0.113.9 as-number 65001
 network 0.0.0.0 0.0.0.0
 network 192.0.2.1 255.255.255.255
quit
```

这段配置在做什么：

- `ip route-static 0.0.0.0 0.0.0.0 NULL0` 在 AR2、AR4 路由表里放一条本地默认路由，`network 0.0.0.0 0.0.0.0` 再让 BGP 精确匹配并通告给客户，客户无需在接口上手工写静态默认路由。
- `network 198.51.100.1 255.255.255.255` 和 `network 192.0.2.1 255.255.255.255` 分别通告两家运营商的 LoopBack0；AR4 的 `/32` 必须被 AR1 学到，PC1 访问 `192.0.2.1` 时才会按明细路由走 ISP-B。
- 版本差异：部分 VRP 版本在 BGP 视图提供 `default-route imported`，用于把本地默认路由**导入** BGP，通常要配合 `import-route static` 或 `import-route ospf`；只敲它而不配 `import-route`，BGP 表里仍没有 `0.0.0.0/0`，邻居收不到默认路由。部分版本另有 `default-route-advertise` 类命令，视图和参数以 `?` 为准。本实验统一用兼容性最好的「静态 `NULL0` + `network 0.0.0.0 0.0.0.0`」。
- AR2 上到 AR3 的邻居 `198.51.100.6` 要等 6.4 配置 AR3 后才建立，现在尚未 `Established` 属于预期状态。

验证（AR1、AR2、AR4、LSW1）：

```
display bgp peer
display bgp routing-table 0.0.0.0
display ip routing-table 0.0.0.0
display ospf peer brief
```

预期现象：

- AR1 上两个 BGP 邻居 `203.0.113.2`（AS 65100）和 `203.0.113.10`（AS 65200）都是 `Established`。
- AR1 的 `display bgp routing-table 0.0.0.0` 有两条候选：来自 `203.0.113.2` 的 Local_Pref 200 带 `*>` 为最优；来自 `203.0.113.10` 的 Local_Pref 100 只有 `*` 为有效非最优。`display ip routing-table 0.0.0.0` 下一跳是 `203.0.113.2`。
- LSW1 的 `display ip routing-table 0.0.0.0` 出现 `O_ASE 0.0.0.0/0`，下一跳 `10.0.0.2`，这是 AR1 用 `default-route-advertise` 以五类 LSA（Link State Advertisement，链路状态通告）下发的默认路由。如果没有，先查 AR1 自己有没有 `0.0.0.0/0`，再查 AR1 是否真的配置了 `default-route-advertise`。
- PC1 ping `198.51.100.1` 或 `192.0.2.1` 此时仍超时：还没配 NAT，AR2、AR4 收到源为 `192.168.10.10` 的回包时只能匹配 `NULL0` 默认路由并丢弃。这是回程缺失的正常现象，下一步配 NAT 就会通。

### 6.4 第 5 步：分公司 BJ-Core（AR3）接入

```
system-view
sysname AR3
interface GigabitEthernet0/0/0
 ip address 198.51.100.6 30
interface LoopBack0
 ip address 10.255.3.3 32
quit
bgp 65002
 router-id 10.255.3.3
 peer 198.51.100.5 as-number 65100
 network 10.255.3.3 255.255.255.255
quit
```

这段配置在做什么：

- 分公司只有一台出口路由器，GE0/0/0 接 ISP-A 的 `198.51.100.5/30`，LoopBack0 `10.255.3.3/32` 既做 Router ID，也做通告前缀。AR3 不跑 OSPF，也不手工写默认路由，它的默认路由从 AR2 的 eBGP 邻居学来。
- **AS 号必须是 65002，不能和总部一样写 65001。** 总部 AR1 的 `10.255.1.1/32` 经 AR2 转发给 AR3 时 AS_Path 为 `65100 65001`；如果 AR3 也是 AS 65001，它看到 AS_Path 里有自己的 AS 号会直接丢弃，BGP 表里就没有这个前缀；反过来 AR1 也会丢弃 AR3 发来的 `10.255.3.3/32`。
- 容易误判的地方：即使 AS 号配错，只要主用 ISP-A 正常，AR3 ping 总部 LoopBack 仍可能靠默认路由经 AR2 到达，看起来能通。判断前缀有没有真正学到，要看 `display bgp routing-table 10.255.1.1`，不能只看 ping。

验证（AR2、AR3、AR1）：

```
display bgp peer
display bgp routing-table
display ip routing-table 10.255.1.1
```

预期现象：

- AR3 上邻居 `198.51.100.5` 为 `Established`；BGP 表中有最优默认路由 `*> 0.0.0.0/0`，下一跳 `198.51.100.5`，AS_Path 为 `65100`；还有 `10.255.1.1/32`，AS_Path 为 `65100 65001`，说明默认路由来自运营商而不是本地静态。
- AR1 的 BGP 表中有 `10.255.3.3/32`，下一跳 `203.0.113.2`，AS_Path 为 `65100 65002`；AR2 的 BGP 表里分别能看到总部前缀 `65001` 和分公司前缀 `65002`。

### 6.5 第 6 步：跨运营商 LoopBack 前缀互访

各设备的 BGP 配置已包含 `network ... 255.255.255.255`，这一步只做验证。在 AR1 上执行：

```
ping -a 10.255.1.1 10.255.3.3
tracert 10.255.3.3
```

在 AR3 上执行：

```
ping -a 10.255.3.3 10.255.1.1
```

为什么带 `-a`：路由器 ping 默认用出接口地址做源，AR1 直接 `ping 10.255.3.3` 的源是 `203.0.113.1`，测的是接口连通性；要验证两端 LoopBack 互访，必须把源地址指定为各自的 LoopBack0。预期两次 ping 都通，AR1 的 `tracert 10.255.3.3` 第一跳是 `203.0.113.2`。

| 设备 | 目的前缀 | 下一跳 | AS_Path | 说明 |
|---|---|---|---|---|
| AR1 | `10.255.3.3/32` | `203.0.113.2` | `65100 65002` | 总部经 ISP-A 学到分公司前缀 |
| AR3 | `10.255.1.1/32` | `198.51.100.5` | `65100 65001` | 分公司经 ISP-A 学到总部前缀 |

BGP `network` 的第二个参数是**掩码**：通告 `/32` 要写 `255.255.255.255`（或写 `32`），不能照搬 OSPF 的 `0.0.0.0`；`0.0.0.0` 只在默认路由 `network 0.0.0.0 0.0.0.0` 里表示 0 位掩码。此外 `network` 只能通告本地路由表中已存在的精确前缀，本地是 `10.255.1.1/32` 时写 `network 10.255.1.0 255.255.255.0` 匹配不到。

现实边界：这两个 `/32` 是 RFC 1918 私有地址，真实运营商网络会过滤；本实验只在封闭模拟器里把它们当作公网测试前缀，命令写法与真实公网前缀一致。生产环境跨站点互访应使用运营商分配的公有地址、专线或 VPN（Virtual Private Network，虚拟专用网络）。

### 6.6 第 7 步：Easy IP、NAT Server 与回程排错

在 AR1 上执行：

```
acl number 2000
 rule 5 permit source 192.168.10.0 0.0.0.255
 rule 10 permit source 192.168.20.0 0.0.0.255
 rule 15 permit source 172.16.1.0 0.0.0.255
 rule 20 permit source 192.168.40.0 0.0.0.255
quit
interface GigabitEthernet0/0/1
 nat outbound 2000
 nat server protocol tcp global 203.0.113.3 80 inside 172.16.1.10 80
 nat server protocol icmp global 203.0.113.3 inside 172.16.1.10
quit
interface GigabitEthernet0/0/2
 nat outbound 2000
quit
```

这段配置分四部分理解：

1. **ACL 2000 圈定要上网的源网段。** 四条规则覆盖办公、研发、DMZ、访客四个网段，通配符 `0.0.0.255` 匹配整个 `/24`。`10.255.1.1/32` 故意不写，让总部 LoopBack 互访保留原始源地址；`10.0.0.0/30` 是互联段，AR1 自身流量用出接口地址做源。基本 ACL 只匹配源地址，编号范围 2000～2999。
2. **两个出口都挂 `nat outbound 2000`。** Easy IP 把源地址换成出接口 IP 并复用端口：GE0/0/1 出去源为 `203.0.113.1`，GE0/0/2 出去源为 `203.0.113.9`；回包送到这个直连地址后，AR1 查 NAT 会话表还原内网地址。如果只在主用口配 NAT，主用断开后备用口的包源仍是 `192.168.x.x`，AR4 没有私网回程路由会丢弃——这就是「没配 NAT 前 ping 超时」的原因。
3. **NAT Server 发布 DMZ 服务器。** `global 203.0.113.3` 是 `/29` 预留的独立公网地址，`inside 172.16.1.10` 是 Server1 私网地址；TCP 80 映射用于网页，额外的 ICMP（Internet Control Message Protocol，互联网控制报文协议）映射用于 ping 验证。AR1 会代答 AR2 对 `.3` 的 ARP（Address Resolution Protocol，地址解析协议）请求。`global` 不能写成接口地址 `203.0.113.1`，否则报 `address conflicts with interface or ARP IP` 一类冲突错误，也不能指望用 `current-interface` 绕过；这也是互联段改成 `/29` 的原因。
4. **Server1 必须配好地址、网关和网页服务。** Server1 配 `172.16.1.10/24`、网关 `172.16.1.1` 并开启 HTTP（Hypertext Transfer Protocol，超文本传输协议）服务；回包给 `203.0.113.2` 时先到网关 LSW1，再走 LSW1 的 OSPF 默认路由到 AR1 还原源地址。Server1 地址或网关没配时，AR2 能解析 `.3` 的 ARP，但 ping 和网页都不通。

验证（AR1、AR2、PC1）：

```
display nat outbound
display nat server
display nat session all
display acl 2000
```

预期现象：

- AR1 的 `display nat outbound` 显示 GE0/0/1 和 GE0/0/2 都绑定了 ACL 2000；`display nat server` 显示 TCP 80 和 ICMP 两条映射到 `172.16.1.10`。
- PC1 `ping 198.51.100.1` 应通，走 GE0/0/1（源转换为 `203.0.113.1`）；`ping 192.0.2.1` 也应通，因为 AR1 有 AR4 通告的 `192.0.2.1/32` 明细路由而走 GE0/0/2（源转换为 `203.0.113.9`）。AR1 的 `display nat session all` 能看到两条转换会话。
- AR2 `ping 203.0.113.3` 应通；`telnet 203.0.113.3 80` 能建立 TCP 连接，AR1 的会话表出现 `203.0.113.2` 与 `172.16.1.10` 之间的会话。
- PC1 仍 ping 不通 `198.51.100.1` 时，依次查 ACL 2000 是否包含 `192.168.10.0/24`、GE0/0/1 是否 `nat outbound 2000`、LSW1 是否有 `O_ASE 0.0.0.0/0`；AR2 ping 不通 `.3` 时，先查 Server1 的 IP、网关和网页服务，再查 `display nat server`。

NAT Server 只配在主用口 GE0/0/1，主用断开时门户也会中断；如果 ISP-B 另分配了公网地址，可在 GE0/0/2 上再配一条并在外部解析侧切换，属于可选增强。

### 6.7 第 8 步：访客 ACL 隔离（可选但建议做）

在 LSW1 上执行：

```
system-view
acl number 3000
 rule 5 deny ip source 192.168.40.0 0.0.0.255 destination 192.168.0.0 0.0.255.255
 rule 10 deny ip source 192.168.40.0 0.0.0.255 destination 172.16.0.0 0.0.255.255
 rule 15 deny ip source 192.168.40.0 0.0.0.255 destination 10.0.0.0 0.255.255.255
 rule 20 permit ip
quit
interface GigabitEthernet0/0/5
 traffic-filter inbound acl 3000
quit
```

这段配置在做什么：

- ACL 3000 是高级 ACL，同时匹配源和目的地址。规则 5 拒绝访客去 `192.168.0.0/16`，覆盖办公、研发和访客网段；规则 10 拒绝去 `172.16.0.0/16`，覆盖 DMZ；规则 15 拒绝去 `10.0.0.0/8`，覆盖互联段和总部、分公司 LoopBack；规则 20 `permit ip` 放行其余公网目的。
- 顺序必须先具体拒绝、最后宽泛放行。ACL 从上到下匹配、命中即停，把 `permit ip` 写前面，后面的 deny 永远不会命中；ACL 末尾还有隐含的 `deny any`，所以最后的 `permit ip` 也不能省略。
- `traffic-filter inbound acl 3000` 应用在访客接入口 GE0/0/5 的**入方向**，访客流量一进交换机就被检查；如果写成 `outbound`，检查的是发往访客的流量，访客访问内网的请求不经过该过滤，隔离失效。
- 这条 ACL 较严格，访客 ping 自己的网关 `192.168.40.1` 也会被规则 5 拒绝；需要管理网关时可在规则 5 前补一条只允许去 `192.168.40.1` 的规则。访问互联网的帧虽然二层目的硬件地址是网关，但 IP 目的地址是公网地址，不会命中 `192.168.0.0/16`。

验证（PC3、LSW1）：

```
display acl 3000
display current-configuration interface GigabitEthernet0/0/5
```

预期现象：PC3 依次 ping `192.168.10.10`、`192.168.20.10`、`172.16.1.10`、`10.255.1.1` 都不通；ping `198.51.100.1` 能通，命中 `permit ip` 后经 AR1 的 ACL 2000 做 Easy IP 出网。LSW1 的 `display acl 3000` 能看到四条规则，接口下能看到 `traffic-filter inbound acl 3000`。

## 7. 端到端验收与排错

### 7.1 端到端验收清单

| 编号 | 在哪台设备上做什么 | 预期现象 |
|---|---|---|
| 1 | LSW1：`display vlan`、`display ip interface brief` | 五个 VLAN 成员正确，VLANIF10/20/30/40/99 全部 `up/up` |
| 2 | LSW1：`display ospf peer brief`、`display ip routing-table protocol ospf` | 邻居 `10.0.0.2` 为 `Full`；有 `10.255.1.1/32` |
| 3 | PC1：ping `192.168.20.10`、`172.16.1.10`、`10.0.0.2` | 全通（VLANIF 间路由与总部 OSPF） |
| 4 | AR1：`display bgp peer` | 两个 eBGP 邻居均 `Established` |
| 5 | AR1：`display bgp routing-table 0.0.0.0`、`display ip routing-table 0.0.0.0` | ISP-A 的 Local_Pref 200 带 `*>`；默认下一跳 `203.0.113.2` |
| 6 | LSW1：`display ip routing-table 0.0.0.0` | `O_ASE 0.0.0.0/0`，下一跳 `10.0.0.2` |
| 7 | PC1：ping `198.51.100.1`、`192.0.2.1` | 都通；NAT 会话分别使用 `203.0.113.1` 和 `203.0.113.9` |
| 8 | AR1 与 AR3：互相 `ping -a` 对方 LoopBack0 | 都通；BGP 表 AS_Path 分别为 `65100 65002` 和 `65100 65001` |
| 9 | AR2：ping `203.0.113.3`；telnet `203.0.113.3 80` | ping 通、TCP 建立；AR1 有 NAT 会话与映射表项 |
| 10 | PC3：ping 内网各段与 `10.255.1.1`、ping `198.51.100.1` | 前一组不通，最后一个能通 |
| 11 | 主备切换演练（见 7.2） | 主用断开后默认切到 ISP-B、备用 NAT 正常；恢复后切回 ISP-A |

### 7.2 主备切换演练

在 AR1 上关闭主用接口，观察控制平面与转发平面的变化：

```
interface GigabitEthernet0/0/1
 shutdown
```

等几秒后查看：

```
display bgp peer
display bgp routing-table 0.0.0.0
display ip routing-table 0.0.0.0
```

预期：AR1 与 `203.0.113.2` 的 BGP 邻居断开，来自 ISP-A 的默认路由撤销，只剩来自 `203.0.113.10` 的默认路由并成为最优，`0.0.0.0/0` 下一跳变成 `203.0.113.10`。LSW1 的默认路由仍是 `O_ASE 0.0.0.0/0`、下一跳 `10.0.0.2`，因为 AR1 仍有经 ISP-B 的默认路由，OSPF 无需改动。PC1 ping `192.0.2.1` 仍通（AR1 经 GE0/0/2 做 Easy IP，源转成 `203.0.113.9`）；ping `198.51.100.1` 不通（ISP-A 前缀被撤销）。

恢复主用接口：

```
interface GigabitEthernet0/0/1
 undo shutdown
```

等 BGP 邻居重新 `Established` 后再查 `display ip routing-table 0.0.0.0`，默认下一跳应回到 `203.0.113.2`，PC1 ping `198.51.100.1` 恢复。注意 `192.0.2.1` 在主用正常时也通，它靠 AR4 通告的 `/32` 明细路由走备用口，验证的是备用出口 NAT；默认路由是否切换要看 `0.0.0.0/0` 的下一跳与 `198.51.100.1` 的通断。`shutdown` 模拟直连口故障，BGP 能立刻感知；若故障在运营商中间链路，普通 eBGP 要等 Hold 定时器超时，生产环境通常配合 BFD（Bidirectional Forwarding Detection，双向转发检测）加快收敛。

### 7.3 常见故障与排错表

| 现象 | 可能原因 | 排查命令与动作 |
|---|---|---|
| PC1 ping 不通 PC2 | Access 口划错 VLAN、VLANIF down、PC 网关写错 | `display vlan`、`display port vlan`、`display ip interface brief` |
| OSPF 邻居起不来 | `network` 反掩码写成 `0.0.0.0` 没匹配接口、区域不一致、接口 down、Router ID 冲突 | `display ospf peer brief`、`display ospf interface`、核对 `0.0.0.3` |
| AR1 学不到 ISP 默认路由 | eBGP 邻居没建立（AS 或地址写错）、运营商侧没产生默认路由（只敲了 `default-route imported`） | 两端 `display bgp peer`、`display bgp routing-table 0.0.0.0` |
| LSW1 没有默认路由 | AR1 没有默认路由、漏配 `default-route-advertise`、默认路由没进 OSPF | AR1 与 LSW1 分别 `display ip routing-table 0.0.0.0` |
| PC1 能 ping AR1 但上不了网 | ACL 2000 漏了 `192.168.10.0/24`、出口没挂 `nat outbound 2000`、LSW1 没默认路由 | `display acl 2000`、`display nat outbound`、`display nat session all` |
| PC1 ping 运营商环回超时 | 没配 NAT 导致回程无路由，运营商默认路由把回包丢进 `NULL0` | 先查 AR1 的 NAT，再看 AR2 `display ip routing-table` |
| 外网访问 `203.0.113.3` 不通 | NAT Server 没配在接口、`global` 与接口地址冲突、Server1 的 IP/网关或网页服务没配 | `display nat server`，核对 Server1 的 `172.16.1.10/24` 与网关 `172.16.1.1` |
| 分公司 ping 不通总部 LoopBack | 分支也用了 AS 65001 被 AS_Path 防环丢弃、`network` 掩码写成 `0.0.0.0`、没有精确 `/32` 路由 | 在 AR1、AR3 上 `display bgp routing-table` 看 AS_Path |
| 主用断开后 PC1 上不了网 | 备用出口没学到默认路由、GE0/0/2 没配 `nat outbound 2000`、ACL 2000 漏网段 | 查 `display bgp routing-table 0.0.0.0`、`display ip routing-table 0.0.0.0`、`display nat outbound` |
| 访客能访问内网 | ACL 3000 没应用、应用在 outbound、`permit ip` 写在 deny 前面 | `display acl 3000`、接口下 `display this` 看方向和顺序 |

排错按「去程有没有路由、回程有没有路由、NAT 有没有命中、ACL 有没有放行」四问逐一确认；每问都在对应设备上查路由表、会话表和 ACL 规则。

## 8. 考点与必背

| 等级 | 要掌握的内容 |
|---|---|
| **★★★ 必须背** | 分层配置顺序（二层 VLAN → 三层 VLANIF/OSPF → 出口 eBGP → NAT → ACL）；VLANIF 要有 up 成员口才 up；OSPF 反掩码 `/24` 为 `0.0.0.255`、`/30` 为 `0.0.0.3`、`/32` 为 `0.0.0.0`；BGP `network` 第二项是掩码，`/32` 写 `255.255.255.255`，`0.0.0.0` 只用于默认路由；默认路由用 `NULL0` + `network 0.0.0.0 0.0.0.0`（`default-route imported` 需配 `import-route`）；Local_Pref 越大越优，200 指定主用；两个出口都配 `nat outbound`；NAT Server 的 `global` 不能与接口 IP 冲突且回程要经过 AR1；AS_Path 防环要求总部与分公司 AS 不同；访客 ACL 接入口入方向、先 deny 后 permit |
| **★★ 会用** | 用 route-policy 在 peer import 方向设置 Local_Pref；`display vlan`、`display ospf peer brief`、`display bgp peer`、`display bgp routing-table`、`display nat outbound`、`display nat server`、`display nat session all`、`display acl` 逐层验证；`ping -a` 指定 LoopBack 源；`shutdown`/`undo shutdown` 演练主备切换；`default-route-advertise` 需要本地默认路由并以五类 LSA 下发；两条默认路由 Local_Pref 相同时会继续比较到 Router ID |
| **★ 了解** | 用 BFD 加速双出口故障感知；用 PBR（Policy-Based Routing，策略路由）按源网段分流；在 ISP-B 上增加第二条 NAT Server 作为门户备份；`default-route-advertise always` 强制下发但可能造成黑洞；不同 VRP 版本对 `default-route imported`、`current-interface` 的支持差异 |

### 8.1 记忆口诀

```
二层先通，三层再通，出口后通，策略最后
主 200，备 100，两个出口都 NAT
默认路由先落地，OSPF 才下发
分支 AS 要不同，AS_Path 防环不丢路由
BGP 写掩码，OSPF 写反掩码
```

- **二层先通，三层再通，出口后通，策略最后**：综合实验的配置与排错顺序。
- **主 200，备 100，两个出口都 NAT**：Local_Pref 200 指定主用，主备口都要 `nat outbound`。
- **默认路由先落地，OSPF 才下发**：`default-route-advertise` 依赖本地已有默认路由。
- **分支 AS 要不同，AS_Path 防环不丢路由**：同一 AS 号会被防环规则拒收。
- **BGP 写掩码，OSPF 写反掩码**：`/32` 在 BGP 写 `255.255.255.255`，OSPF 才写反掩码。

### 8.2 高频易错点清单

| <span class="mark-bad">常见误解</span> | <span class="mark-good">正确理解</span> |
|---|---|
| VLANIF 配了 IP 就能 up | VLANIF 必须有同 VLAN 的 up 成员端口；终端没开、网线没连或端口划错 VLAN 都会 down |
| OSPF 和 BGP 的 `network` 第二项都是反掩码 | OSPF 写反掩码（`/30` 是 `0.0.0.3`）；BGP 写掩码（`/32` 是 `255.255.255.255`），`0.0.0.0` 只用于默认路由 |
| 敲一条 `default-route imported` 就能让邻居收到默认路由 | 它通常要和 `import-route` 一起用；只敲这一条可能没有输出，用静态 `NULL0` + `network 0.0.0.0 0.0.0.0` 最稳 |
| 主用口配了 NAT，切到备用也能上网 | 备用出口也要挂 `nat outbound 2000`，ACL 2000 还要覆盖全部内网源网段 |
| NAT Server 的 `global` 可以写接口 IP 或 `current-interface` | 与接口地址相同会报冲突，必须留独立公网地址；所以互联段做成 `/29` |
| 总部和分公司都用 AS 65001 也没关系 | 经运营商转发的路由 AS_Path 含自己的 AS 号，会被防环拒收，必须用不同 AS |
| NAT Server 配好后外网就能访问服务器 | 还要 Server1 配好 IP、网关 `172.16.1.1` 并开启网页服务，LSW1 有回程默认路由 |
| 访客 ACL 把 `permit ip` 写在最前面也能隔离 | ACL 命中即停，宽泛放行写前面后面的 deny 不生效；必须 deny 在前、`permit ip` 兜底，应用在接入口入方向 |

:::exam 考试速记
综合题先列需求再列配置点，按「二层 → 三层 → 出口 → 转换 → 策略」写。内网不通外网查四样：LSW1 默认路由、AR1 默认路由、ACL 2000 有没有漏源网段、出口接口有没有 `nat outbound`；外网访问 DMZ 超时查 NAT Server 的 `global`、Server1 的 IP 与网关、LSW1 回程默认路由；主备不切换查 Local_Pref 200、备用口 NAT 与备用默认路由；分公司不通先看双方 AS 是否相同、BGP 表里有没有前缀。验证题要写清设备、命令和预期现象。
:::

## 9. 自测题（3 题） {#quiz}

**1.【单选】** 总部 LSW1 与 AR1 通过 `10.0.0.0/30` 互联，LSW1 的 VLANIF99 为 `10.0.0.1/30`，AR1 的 GE0/0/0 为 `10.0.0.2/30`，GE0/0/4 已划入 VLAN99 且 up。管理员在 LSW1 的 OSPF 区域 0 下只写了 `network 10.0.0.0 0.0.0.0`，结果 AR1 上看不到邻居。下列判断正确的是：

A. `0.0.0.0` 会匹配 `10.0.0.1` 和 `10.0.0.2`，邻居起不来是因为 AR1 没有配置 LoopBack0  
B. 反掩码 `0.0.0.0` 表示 32 位全部精确匹配，只匹配 `10.0.0.0`，LSW1 的接口 `10.0.0.1` 没被使能进 OSPF，应改成 `network 10.0.0.0 0.0.0.3`  
C. `/30` 网络不能用反掩码表示，必须写 `network 10.0.0.2 0.0.0.255`  
D. OSPF 的 `network` 第二个参数是掩码，写 `0.0.0.0` 就是 `/0`，LSW1 正在把默认路由宣告出去  

**2.【单选】** AR1（AS 65001）从 ISP-A（AS 65100，Router ID `198.51.100.1`）和 ISP-B（AS 65200，Router ID `192.0.2.1`）各收到一条 `0.0.0.0/0`。AR1 对从 `203.0.113.2` 收到的路由应用了 `apply local-preference 200` 的策略，对 ISP-B 没有应用策略。收敛后，AR1 上 `display ip routing-table 0.0.0.0` 的最优下一跳及原因是：

A. `203.0.113.10`（ISP-B），因为 AR4 的 Router ID `192.0.2.1` 小于 AR2 的 `198.51.100.1`，Router ID 比 Local_Pref 先比较  
B. 两条默认路由形成等价负载分担，一半流量走 ISP-A、一半走 ISP-B  
C. `203.0.113.2`（ISP-A），因为从 AR2 收到的路由 Local_Pref 为 200，高于 AR4 的默认值 100  
D. `203.0.113.10`（ISP-B），因为 AS 65200 的 AS_Path 比 AS 65100 更短  

**3.【多选】** 关于本实验中出口默认路由、NAT Server、分支接入和访客隔离的配置与现象，下列说法正确的有：

A. AR2、AR4 配置静态 `NULL0` 默认路由并在 BGP 中敲 `network 0.0.0.0 0.0.0.0` 后，AR1 能经 eBGP 学到默认路由；若只敲 `default-route imported` 而没有配合 `import-route`，邻居可能收不到默认路由  
B. AR1 上配置 `nat server protocol tcp global 203.0.113.3 80 inside 172.16.1.10 80`，若把 `global` 改成接口地址 `203.0.113.1` 会报地址冲突；Server1 必须配好 `172.16.1.10/24`、网关 `172.16.1.1` 并开启网页服务，回程才会经 LSW1 的默认路由回到 AR1  
C. 若分公司 AR3 也使用 AS 65001，AR3 会因为 `10.255.1.1/32` 的 AS_Path 为 `65100 65001` 而丢弃它；但在 ISP-A 正常时 AR3 ping `10.255.1.1` 仍可能借默认路由经 AR2 到达，所以必须查看 BGP 表里有没有该前缀  
D. 把访客 ACL 3000 写成第一条 `rule 5 permit ip`、后面再写几条 `deny`，应用在 LSW1 的 GE0/0/5 入方向，就能阻止访客访问内网  

## 自测题答案与解析 {#quiz-answers}

**1. 答案：B。** OSPF `network` 的第二个参数是反掩码，`0` 必须匹配、`1` 忽略；`0.0.0.0` 要求 32 位全匹配，只能匹配 `10.0.0.0`，LSW1 的接口 `10.0.0.1` 没有被使能进 OSPF，AR1 收不到 Hello。正确写法是 `network 10.0.0.0 0.0.0.3`。A 错在反掩码含义理解错误，OSPF 邻居也不要求必须配 LoopBack0；C 错在 `/30` 可以用 `0.0.0.3` 表示；D 错在 OSPF 的第二个参数是反掩码不是掩码，`0.0.0.0` 是精确匹配而不是默认路由。

**2. 答案：C。** BGP 选路时 Local_Pref 在 Preferred Value 之后、AS_Path 之前比较，值越大越优；AR1 对 ISP-A 路由设置 Local_Pref 200，ISP-B 路由保持默认 100，所以 `203.0.113.2` 胜出。A 错在比较顺序颠倒，Local_Pref 优先于 Router ID；B 错在本例两条路由 Local_Pref 不同且未配置等价负载分担；D 错在两条都是单 AS 路径，AS_Path 长度都为 1，AS 号大小不是选路依据。

**3. 答案：A、B、C。** A 正确：`network 0.0.0.0 0.0.0.0` 需要本地路由表已有默认路由，静态 `NULL0` 正好提供；`default-route imported` 通常要与 `import-route` 配合。B 正确：`global` 不能与接口 IP 相同，否则报冲突；Server1 的 IP、网关和网页服务缺一不可，回程经 LSW1 默认路由到 AR1 才能还原地址。C 正确：AS_Path 防环会拒收含本 AS 号的前缀，默认路由可能让 ping 表面可用，要用 `display bgp routing-table` 核对。D 错误：ACL 命中即停，第一条 `permit ip` 放行所有访客流量，后面的 deny 规则永远不命中。

---

**下一章预告**：Day 30 是全书最后一天——总复盘与下一步规划：用一张知识地图串起 30 天内容，整理高频易错点总表，给出考前复习路线，并说明考完 HCIP-Datacom 之后继续深入的方向。今天先把「分层配置、逐层验证、去程回程成对检查」的习惯带走。
