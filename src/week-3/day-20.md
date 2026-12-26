# Day 20 · BGP 综合实验 {#day-20}

<p class="chapter-sub">BGP = Border Gateway Protocol（边界网关协议）<br/>OSPF = Open Shortest Path First（开放最短路径优先）<br/>NAT = Network Address Translation（网络地址转换）<br/>ACL = Access Control List（访问控制列表）</p>

:::key 一句话记住
综合实验的难点不是单个配置，而是**需求之间会互相拆台**：BGP 表里带 `*>` 的才是最优、会进路由表并对外通告，带 `*` 的备选只留在本地；配了默认路由 `0.0.0.0/0`，被过滤的明细会被它兜走，聚合生成的 `/23` 黑洞又会抢在它前面；聚合要两台边界都配 `aggregate ... detail-suppressed`；出口过滤（控制平面）与 NAT（数据平面）互不替代。每加一条需求，都要检查它有没有给别的需求造出更宽或更窄的兜底路由。
:::

:::note 范围提示
Day 20 是第 3 周的收官综合实验，在 HCIP（Huawei Certified ICT Professional，华为认证 ICT 专家）体系中对应 Core 方向（H12-821）的综合场景题和实验题。它把静态路由、NAT（Network Address Translation，网络地址转换）、ACL（Access Control List，访问控制列表）、BGP（Border Gateway Protocol，边界网关协议）聚合、路由过滤与默认路由串在一起。建议先按需求自己设计，再看第 7 节方案，并用第 6.5 节检查交叉影响。
:::

## 0. 今天要解决什么问题

远航贸易总部（AS = Autonomous System，自治系统，65001）有两块私网 IP（Internet Protocol，互联网协议）网段：办公区 `192.168.6.0/24`（网关 R1，接终端 PC1（Personal Computer，个人计算机）的 `192.168.6.10` 和 Web 服务器 `192.168.6.100`）与研发区 `192.168.7.0/24`（网关 R2，接 PC2 的 `192.168.7.10`）。R1、R2 之间是核心链路 `10.0.12.0/24`，跑 OSPF（Open Shortest Path First，开放最短路径优先）和 iBGP（Internal Border Gateway Protocol，内部边界网关协议）；R1 经 ISP-A（ISP = Internet Service Provider，互联网服务提供商，AS 65002）出口，R2 经 ISP-B（AS 65003）出口，用 BGP（Border Gateway Protocol，边界网关协议）向运营商通告路由，出口用 NAT（Network Address Translation，网络地址转换），网段之间用 ACL（Access Control List，访问控制列表）。

六条需求分别对应：出口故障自动切换、内网共享出口、外部访问 Web 服务器、研发区禁访服务器但能上网、运营商看不到内网明细、公网只能经 NAT 访问内网。

| 编号 | 需求 | 对应知识点 |
|---|---|---|
| R1 | 两块内网互通且都能上网；R1 主用 ISP-A，故障切 ISP-B | OSPF、BGP 默认路由与选路 |
| R2 | 内网私有地址经出口转换为公网地址 | Easy IP（出接口地址复用） |
| R3 | 对外发布 `192.168.6.100:80`，公网访问 `203.0.113.1:80` | 服务器端口映射 |
| R4 | 研发区不能访问 `192.168.6.100`，但能正常上网 | ACL 3010、路由过滤不等于隔离 |
| R5 | 对外只通告 `192.168.6.0/23`，不暴露两条 `/24` | BGP 聚合 `detail-suppressed`（双边界） |
| R6 | 公网只能经 NAT 访问内网，不学内网明细 | NAT 映射、控制面与数据面分工 |

本方案 R1 以 ISP-A 为主、经 R2 的 ISP-B 为备；R2 以 ISP-B 为主、经 R1 的 ISP-A 为备。两台互为备份，办公区主用 ISP-A。

## 1. 来历：为什么综合实验比单章实验难

单章实验的拓扑只服务一个知识点，真实网络里同一个接口同时挂着 ACL、NAT、路由协议和路由策略，每个模块按自己的规则处理同一个包，它们的相互作用才是综合实验要考的。RFC（Request for Comments，互联网标准文档）1812 在 1995 年把最长前缀匹配写进路由器要求，RFC 1771 在 1995 年定义 BGP-4（2006 年由 RFC 4271 更新），NAT 在 1994 年 RFC 1631 中作为过渡方案提出，RFC 3022 在 2001 年整理了传统 NAT 行为。路由协议和策略决定路由表里有什么，NAT 和 ACL 决定包怎么处理。

最典型的四个相互作用：

- **最长前缀匹配**是数据面的最终裁决者：有 `0.0.0.0/0`，被过滤的明细会被默认路由接走；有 `/23` 聚合黑洞，它又会先接走。
- **BGP 只把最优路径装表并通告**，备选带 `*` 留在 BGP 表里待命。
- **控制平面和数据平面分开**：`route-policy export`、`aggregate`、`filter-policy` 影响路由怎么传，NAT、ACL 作用在数据包上。
- **双向都要考虑**：服务器映射的回程、聚合的双边界、ACL 的方向、双出口 NAT 的源网段覆盖。

## 2. 术语逐个讲

按「路由与转发基础」「BGP 选路与聚合」「出口转换与访问控制」三组记。

### 2.1 路由与转发基础

:::term LPM | Longest Prefix Match（最长前缀匹配）
收到包后按目的 IP 在路由表里选掩码最长的匹配项。实验中 R2 同时有 `/24`、`/23`、`/0` 时，去 `192.168.6.100` 先命中 `/24`；`/24` 不存在才轮到 `/23`，再到 `/0`。判断过滤后流量去哪全靠它。
:::

:::term RIB | Routing Information Base（路由信息库）
控制平面的路由信息库，`display ip routing-table` 看到的是最优条目，最优路由再下发 FIB（Forwarding Information Base，转发信息库）。BGP 表里可能有多条去同一前缀的路径，只有 best 进 RIB。
:::

:::term BGP | Border Gateway Protocol（边界网关协议）
在自治系统之间交换路由可达信息的路径向量协议，用 TCP（Transmission Control Protocol，传输控制协议）179 端口建邻居。华为设备用 `peer` 建邻居、`network` 发布、`aggregate` 汇总；实验中 R1/R2 对内是 iBGP，对 ISP 是 eBGP。
:::

:::term AS | Autonomous System（自治系统）
同一机构管理、对外采用统一路由策略的一组网络，BGP 以 AS 号为粒度交换可达性，AS_PATH 用于防环和选路。实验中总部是 AS 65001，ISP-A 是 65002，ISP-B 是 65003，全部使用私有号。
:::

### 2.2 BGP 选路与聚合

:::term eBGP/iBGP | External Border Gateway Protocol / Internal Border Gateway Protocol（外部边界网关协议 / 内部边界网关协议）
不同 AS 间的邻居叫 eBGP（External Border Gateway Protocol，外部边界网关协议），同一 AS 内不同路由器间叫 iBGP（Internal Border Gateway Protocol，内部边界网关协议）。eBGP 要求直连、改下一跳并加 AS 号；iBGP 常用 LoopBack 建邻居、依赖 IGP（Interior Gateway Protocol，内部网关协议），默认保持下一跳，需要 `next-hop-local` 才改成自己。实验中 R1-R2 是 iBGP，R1-R3、R2-R4 是 eBGP。
:::

:::term Local_Pref | Local Preference（本地优先级）
BGP 的本地优先级属性，默认 100，越大越优，只在 AS 内通过 iBGP 传递。若要让 R2 也优先走 ISP-A，可在 R1 对 R3 入方向设为 200，R1 用 iBGP 传给 R2 压过 R4 的 100；主线不加这条策略。
:::

:::term BGP Aggregate | Border Gateway Protocol Route Aggregation（边界网关协议路由聚合）
把多条明细合成一条掩码更短的聚合路由。命令是地址族视图下的 `aggregate 192.168.6.0 255.255.254.0 detail-suppressed`；只有 BGP 表里至少有一条落在范围内的明细时才生成。本实验把两条 `/24` 合成 `/23`。
:::

:::term Detail-Suppressed | Suppress More-Specific Route Advertisement（抑制明细路由通告）
`aggregate` 的参数，表示被聚合覆盖的明细不再向邻居通告。它只抑制通告，本地 BGP 表和 IP 路由表里的明细仍在；同时聚合会在本地生成一条 `/23` 的 NULL0 黑洞路由防环。
:::

### 2.3 出口转换与访问控制

:::term NAT | Network Address Translation（网络地址转换）
在报文经过路由器时改写源或目的 IP 地址（有时连端口一起改）。实验中 `nat outbound` 做源地址转换，让内网共享出口上网；`nat server` 做目的地址转换，发布内网服务器。
:::

:::term NAPT | Network Address Port Translation（网络地址端口转换）
在改写 IP 的同时改写 TCP/UDP（User Datagram Protocol，用户数据报协议）端口，让多台内网主机复用同一个公网地址。华为 Easy IP 是 NAPT 的一种实现，直接借用出接口地址，不需要地址池；实验里 ACL 2000 加 `nat outbound 2000` 就是 Easy IP。
:::

:::term NAT Server | Network Address Translation Server Mapping（网络地址转换服务器映射）
把公网地址加端口固定映射到内网服务器，允许外网主动发起连接。实验中 R1 把 `203.0.113.1:80` 映射到 `192.168.6.100:80`。global 地址不能等于接口地址，所以互联段用 `/29`，`.1` 做映射、`.2` 给 R1、`.3` 给 R3。
:::

:::term ACL | Access Control List（访问控制列表）
按顺序匹配报文五元组的规则表，第一条命中的规则生效；ACL 3000–3999 是高级 ACL，可匹配源/目的地址、协议和端口。实验中 ACL 3010 放在 R1 核心口入方向做研发区隔离，ACL 3020 放在 R3/R4 出口模拟运营商私网过滤，ACL 2000 给 NAT 匹配源网段。
:::

## 3. 核心机制一：BGP 选路、默认路由与 `*` 备选

### 3.1 双出口主备：浮动静态路由还是 BGP 默认路由

主备出口有两种做法：浮动静态路由在 R1 配主默认指向 R3（优先级 60）、备默认指向 R2（`preference 70`），R2 对称；BGP 默认路由则由 R3/R4 通过 BGP 通告 `0.0.0.0/0`，R1/R2 用 BGP 选路选出最优，另一条留作备选。前者简单，但只能感知本机接口 Down，运营商内部故障发现不了；后者能靠 BGP 撤销感知对端路由消失，也能配合 Local_Pref 控制方向。

| 对比项 | 浮动静态默认路由 | BGP 默认路由 |
|---|---|---|
| 主备依据 | 静态优先级 | BGP 选路属性 |
| 故障感知 | 主要靠本机接口 Down | 邻居撤销路由；远端故障靠 Hold 定时器或 BFD（Bidirectional Forwarding Detection，双向转发检测） |
| 配置场景 | 每台两条静态，简单双出口 | 运营商通告默认，适合对接 |

本章用 BGP 默认路由：直连链路断开时接口 Down 会立即触发邻居断开和路由撤销；如果故障在运营商内部、直连口还 Up，要靠 BGP Hold 定时器（默认 180 秒）超时，生产上用 BFD 或 NQA（Network Quality Analysis，网络质量分析）加速。

### 3.2 两条默认路由怎么比：eBGP 胜过 iBGP

R3、R4 各向直连客户边界通告 `0.0.0.0/0`。R1 从 R3 收到 eBGP 默认，又从 R2 经 iBGP 收到 R2 从 R4 学来的默认；R2 对称。两条默认 LocPrf 都是 100、AS_PATH 都是 1 个 AS、Origin 相同，前几项打平，「eBGP 优先于 iBGP」分出胜负：R1 选 R3，R2 选 R4。

华为常见选路顺序：Preferred-Value（首选值）最大 → Local_Pref 最大 → 本地始发优先 → AS_PATH 最短 → Origin（IGP 优于 EGP（Exterior Gateway Protocol，外部网关协议），EGP 优于 incomplete）→ MED（Multi-Exit Discriminator，多出口鉴别器）最小 → eBGP 优于 iBGP → IGP 开销最小 → Router ID 最小。默认路由前五项打平，第六项决定结果。

### 3.3 `*` 和 `>`：BGP 表怎么读

R1 上 `display bgp routing-table` 的默认路由部分（只摘录关键列）：

```
Network        NextHop         LocPrf   Path      Status
0.0.0.0/0      203.0.113.3     100      65002     *>   eBGP
0.0.0.0/0      10.255.0.2      100      65003     *    iBGP
```

`*` 表示路径有效（下一跳可达、属性合法），`>` 表示它是当前最优，`*>` 就是既有效又最优。BGP 只把最优路径装进 IP 路由表，也只把最优路径通告给邻居；备选留在 BGP 表里，等最优撤销后再比较。所以每台 IP 路由表只看到一条默认是正常的：R1 只装 R3，R2 只装 R4。R1 断开与 R3 的邻居后，来自 R2 的 `*` 提升为 `*>` 并装表，流量从 R1 转到 R2 再出 ISP-B。验证时先看 BGP 表的 `*`、`>`，再看 `display ip routing-table 0.0.0.0` 的下一跳，两者要对得上。

### 3.4 如果要求所有流量都优先走 ISP-A：Local_Pref 200

主线让两台边界各自以直连 ISP 为主，出口负载更均衡。若要求两块内网都优先走 ISP-A，在 R1 对 R3 的入方向加策略：

```
route-policy LP200 permit node 10
 apply local-preference 200
quit
bgp 65001
 ipv4-family unicast
  peer 203.0.113.3 route-policy LP200 import
 quit
quit
```

R1 从 R3 学到的默认 LocPrf 变成 200 并选为最优，经 iBGP 传给 R2 时仍带 200，压过 R2 从 R4 学到的 100，于是 R2 的默认也指向 R1。此时 R2 的 BGP 表是「`*>` 来自 R1、LocPrf 200」和「`*` 来自 R4、LocPrf 100」。主线不启用这条策略，但要看懂 LocPrf 列和它只传给 iBGP 的特点。

## 4. 核心机制二：聚合、明细抑制与双边界

### 4.1 一条 `/23` 是怎么来的

`192.168.6.0/24` 与 `192.168.7.0/24` 前 23 位相同，可以汇总为 `192.168.6.0/23`（掩码 `255.255.254.0`）。聚合只在 BGP 表里至少有一条落在范围内的明细时才生成：R1 用 `network` 发布办公区，R2 发布研发区，各自都有一条明细。`aggregate 192.168.6.0 255.255.254.0 detail-suppressed` 做三件事：本地生成 `/23` 聚合并放进 IP 路由表作为 NULL0 黑洞；对外抑制被覆盖的 `/24` 明细；只把 `/23` 通告给邻居。本地明细没有被删除，最长前缀匹配下 `/24` 仍然优先，不会掉进 `/23` 黑洞。

### 4.2 为什么两台边界都要配

| 配置情况 | R3 看到的客户路由 | R4 看到的客户路由 | 结果 |
|---|---|---|---|
| R1、R2 都配聚合 | 只有 `192.168.6.0/23` | 只有 `192.168.6.0/23` | 两家都只看到汇总，符合 R5 |
| 只在 R1 配聚合 | 只有 `192.168.6.0/23` | 仍有 `192.168.7.0/24` 明细 | R5 不满足 |
| 两台都不配、只靠 export 过滤 | 要额外写前缀列表 | 要额外写前缀列表 | 配置分散易漏，聚合路由也不一定存在 |

R2 自己用 `network` 发布了研发区，不配聚合就会把 `192.168.7.0/24` 直接发给 ISP-B 的 R4；R2 从 R1 学来的聚合路由帮不上忙，因为聚合只影响自己通告的明细。所以两台边界都要配，各管一个运营商方向。

### 4.3 聚合的副作用与验证方法

聚合还在本地生成一条 `/23` 的 NULL0 路由。如果某条明细消失（比如 OSPF 断了），原本去明细的流量会先命中 `/23` 黑洞被丢弃，而不是走默认路由出去；没有这条黑洞，流量就会命中 `0.0.0.0/0` 从出口泄漏。第 5 节会分析这两种情况的差别。

验证时要带掩码：`display bgp routing-table 192.168.6.0` 不带掩码，某些版本会显示覆盖它的路由（可能是 `/23` 或 `0.0.0.0/0`），让人误以为明细还在；查聚合用 `display bgp routing-table 192.168.6.0 23`，查明细用 `192.168.6.0 24`。R3 上查 `/24` 应无结果，查 `/23` 应有一条下一跳 `203.0.113.2` 的路由；R4 对应下一跳 `198.51.100.1`。

## 5. 核心机制三：默认路由与路由过滤的冲突

### 5.1 过滤掉明细，默认路由接走

假设 R2 没配聚合，管理员在 R2 上用 OSPF 的 `filter-policy` 把 `192.168.6.0/24` 从路由表过滤掉，而 R2 还有指向 ISP-B 的默认路由 `0.0.0.0/0`。PC2 去 `192.168.6.100` 的包按最长匹配命中默认路由，被送到 R4；R4 要么没有私网明细把它丢掉，要么因从 R2 学到了 `/23` 聚合又送回 R2，在 R2 与 R4 之间绕到 TTL（Time To Live，生存时间）耗尽。流量离开了企业网，隔离没有生效。

两个易忽略点：只在 BGP 上做 import 过滤没用，R2 去办公区的数据面路由是 OSPF 学来的；`route-policy` 能让路由不存在，不能让包停下——包仍会匹配剩下的更宽路由继续转发。

### 5.2 有聚合黑洞时，黑洞先接走

回到完整配置：R2 按 R5 配了聚合，本地 IP 路由表多了 `192.168.6.0/23` 的 NULL0 路由。此时再过滤掉 OSPF 的 `/24`，去服务器的包会先命中 `/23` 在 R2 被丢弃，看似「研发区访问不了服务器」，但不是合格的访问控制：

- **粒度太粗**：需求只禁服务器 `192.168.6.100`，黑洞会把整个办公区 `/24` 都拦掉，连 PC1 `192.168.6.10` 也访问不了。
- **依赖别的需求**：能拦住只是因为 R5 的聚合在 R2 上生成了 `/23` 黑洞；撤掉聚合或只在 R1 配聚合，流量立刻落到默认路由泄漏出去。
- **换一条明细就漏**：办公区新增 `192.168.6.128/25` 时，只过滤 `/24` 挡不住新子网。
- **丢包静默，也挡不住公网映射路径**：黑洞没有命中计数和会话；研发区访问 `203.0.113.1:80` 的目的地址在公网，不在 `/23` 内。

真正满足 R4 的是 ACL 3010：只匹配「源为研发区、目的为服务器（或服务器公网映射地址）」的报文，其余放行。

### 5.3 路由过滤与数据面拦包的分工

| 手段 | 作用平面 | 作用对象 | 典型用途 |
|---|---|---|---|
| `filter-policy` / `route-policy` | 控制平面 | 路由 | 路由过滤、改通告范围 |
| `aggregate ... detail-suppressed` | 控制平面 | 路由通告 | 对外汇总、隐藏明细，本地生成 NULL0 |
| ACL + `traffic-filter` | 数据平面 | 报文 | 精确访问控制（ACL 3010、3020） |
| 黑洞静态路由（如 `/32 NULL0`） | 数据平面 | 目的地址 | 应急封堵、防环，粒度粗 |
| NAT | 数据平面 | 报文地址/端口 | 发布服务器、内网共享出口 |

要让包停下，优先用 ACL 或防火墙策略；黑洞路由只适合应急和防环。

## 6. 核心机制四：双出口 NAT、NAT Server 与 ACL 3010

### 6.1 双出口 NAT：两边的 ACL 都要覆盖两块内网

| 场景 | 转发路径 | 做 NAT 的设备 | 源地址转换 |
|---|---|---|---|
| 正常 PC1 上网 | PC1 → R1 → ISP-A | R1 的 GE（GigabitEthernet，千兆以太网接口）0/0/2 | `192.168.6.10` → `203.0.113.2` |
| 正常 PC2 上网 | PC2 → R2 → ISP-B | R2 的 GE0/0/2 | `192.168.7.10` → `198.51.100.1` |
| R1 的 ISP-A 故障 | PC1 → R1 → R2 → ISP-B | R2 的 GE0/0/2 | `192.168.6.10` → `198.51.100.1` |
| R2 的 ISP-B 故障 | PC2 → R2 → R1 → ISP-A | R1 的 GE0/0/2 | `192.168.7.10` → `203.0.113.2` |

两台出口的 ACL 2000 都要同时放行 `192.168.6.0/24` 和 `192.168.7.0/24`。少写一个，切换后另一侧内网的流量不会被转换，私网源地址在运营商侧被丢弃。NAT 会话表在出口设备本地维护，回包先到出口设备按会话换回内网地址，再经 OSPF 转发到另一台路由器。

### 6.2 NAT Server：回程、地址冲突与 `/29`

NAT Server 配在 R1 的 GE0/0/2：`nat server protocol tcp global 203.0.113.1 80 inside 192.168.6.100 80`。它只转换目的地址为 `203.0.113.1`、目的端口为 TCP 80 的报文，其他协议和端口不匹配，所以不能用 ping 验证公网映射地址。

**global 地址不能和接口自身 IP 相同**，否则会报地址冲突。原本的 `/30` 只有两个可用地址，给 R1 和 R3 接口用完后没有映射地址，所以把 `203.0.113.0/30` 扩成 `/29`：`.1` 留给 NAT Server，`.2` 给 R1 的 GE0/0/2，`.3` 给 R3。

回程必须经过 R1：服务器 `192.168.6.100` 的网关必须指向 `192.168.6.1`。如果网关或默认路由指向别的路由器，SYN 到得了服务器，但 SYN-ACK 不经过 R1，NAT 会话匹配不到，公网表现为连接超时；排查时看 R1 的 `display nat session all` 和服务器抓包。NAT Server 只配在 R1/ISP-A 侧，ISP-A 断则发布断；需求未要求双活，生产可在 R2 再做映射和 DNS（Domain Name System，域名系统）主备。

### 6.3 ACL 3010：规则、方向与发夹回环

ACL 放在 R1 连接 R2 的 GE0/0/1 **入方向**，研发区去办公区的流量都从 R2 进入 R1，这里是必经之路：

```
[R1] acl number 3010
[R1-acl-adv-3010] rule 5 deny ip source 192.168.7.0 0.0.0.255 destination 192.168.6.100 0.0.0.0
[R1-acl-adv-3010] rule 10 deny ip source 192.168.7.0 0.0.0.255 destination 203.0.113.1 0.0.0.0
[R1-acl-adv-3010] rule 15 permit ip
[R1-acl-adv-3010] quit
[R1] interface GigabitEthernet0/0/1
[R1-GigabitEthernet0/0/1] traffic-filter inbound acl 3010
```

| 规则 | 动作 | 源 | 目的 | 作用 |
|---|---|---|---|---|
| 5 | deny | `192.168.7.0/24` | `192.168.6.100/32` | 拦截研发区直接访问服务器私网地址 |
| 10 | deny | `192.168.7.0/24` | `203.0.113.1/32` | 防止经 NAT Server 公网映射地址发夹回环绕回服务器 |
| 15 | permit | 任意 | 任意 | 放行其他流量，包括上网和访问 PC1 |

规则 5 只写服务器一个 `/32`，因为需求只禁服务器；写整个办公区会把 PC1 也挡掉。规则 10 是交叉影响检查的产物：部分设备的 NAT Server 支持内部源访问公网映射的发夹回环，会把报文转成 `192.168.6.100:80`，只挡私网地址就会被绕过。ACL 从上到下匹配，第一条命中生效，`permit ip` 必须放最后；规则号 5、10、15 留间隔便于插入。方向错配到 GE0/0/0 出方向会牵连服务器回包，且 ACL 不会误伤 OSPF 和 BGP。

### 6.4 控制平面与数据平面：export 过滤和 NAT 互不影响

假设不用聚合，而是在 R1 的出口 `route-policy` 里拒绝 `192.168.6.0/24`、`192.168.7.0/24` 两条明细。结果是 R3 学不到私网明细，但 PC1 经 R1 的 Easy IP 访问 `203.0.113.100` 照样正常，公网通过 `203.0.113.1:80` 访问服务器也正常。反过来把 NAT 去掉，BGP 路由该学的还是学，只是私网源地址出不了公网。**export 过滤只影响 BGP 通告，NAT 只影响数据包地址转换**；R5 用聚合满足，R6 用 NAT 加运营商侧私网目的过滤满足。

### 6.5 需求交叉影响检查表

| 涉及需求 | 交叉影响 | 对策 |
|---|---|---|
| R1 默认路由 × R4 路由过滤 | 过滤明细后流量命中 `0.0.0.0/0` 被送出企业网 | 用 ACL 3010 在数据面拦包 |
| R5 聚合 × R4 隔离 | R2 的 `/23` NULL0 会接住被过滤的明细，形成粗粒度黑洞 | 隔离用 ACL 3010，排错时知道黑洞的关系 |
| R5 聚合 × R6 只能经 NAT | 运营商学到 `/23` 后有私网汇总路由，可能直连私网地址 | R3/R4 用 ACL 3020 过滤目的为私网的报文 |
| R3 NAT Server × R4 隔离 | 研发区可访问公网映射地址，经发夹回环绕过私网 ACL | ACL 3010 增加规则 10 |
| R3 NAT Server × R1 出口故障 | NAT Server 只在 R1/ISP-A，ISP-A 断则发布断 | 明确为单点，生产可做双活 |
| R1 备用 × R2 NAT / R2 备用 × R1 NAT | 切换后由另一台出口做 NAT，其 ACL 要包含对方网段 | 两台 ACL 2000 都放行两个网段 |
| R5 聚合 × 双边界 | 只在一台聚合，另一台仍发自己的明细 | R1、R2 都配聚合 |

## 7. 实验：六条需求一起落地

实验在 eNSP（Enterprise Network Simulation Platform，企业网络仿真平台）中用 AR（Access Router，接入路由器）路由器完成，命令以 VRP（Versatile Routing Platform，通用路由平台）常见版本为例；不同版本视图和参数略有差异，敲命令前用 `?` 确认。

### 7.1 拓扑与地址规划

```
PC1 192.168.6.10/24 ── GE0/0/0 ─ R1(AS 65001) ── GE0/0/1 10.0.12.1/24 ── 10.0.12.2/24 GE0/0/1 ── R2(AS 65001) ── GE0/0/0 ── PC2 192.168.7.10/24
Server 192.168.6.100/24 ──┘  │ GE0/0/2 203.0.113.2/29                    │ GE0/0/2 198.51.100.1/30            └── LoopBack0 10.255.0.2/32
                              │                                          │
                    203.0.113.0/29 ── GE0/0/0 203.0.113.3/29             198.51.100.0/30 ── GE0/0/0 198.51.100.2/30
                              R3(AS 65002, ISP-A)                        R4(AS 65003, ISP-B)
                              LoopBack0 203.0.113.100/32                 LoopBack0 198.51.100.100/32
NAT Server（R1 的 GE0/0/2）：203.0.113.1:80 → 192.168.6.100:80
```

R3、R4 的 LoopBack0 只作测试目的地址，不要通告进 BGP，否则 R1/R2 会学到 `/32` 明细，ping 这些地址时走明细而不是默认路由，测不出主备切换。

| 设备 | AS | 接口 | 地址/掩码 | 说明 |
|---|---|---|---|---|
| R1 | 65001 | GE0/0/0 | `192.168.6.1/24` | 办公区网关，OSPF，接 PC1、Server |
| R1 | 65001 | GE0/0/1 | `10.0.12.1/24` | 核心链路，OSPF，iBGP 源 |
| R1 | 65001 | GE0/0/2 | `203.0.113.2/29` | 接 ISP-A，eBGP，NAT 出口 |
| R1 | 65001 | LoopBack0 | `10.255.0.1/32` | iBGP 更新源 |
| R2 | 65001 | GE0/0/0 | `192.168.7.1/24` | 研发区网关，OSPF，接 PC2 |
| R2 | 65001 | GE0/0/1 | `10.0.12.2/24` | 核心链路，OSPF，iBGP 源 |
| R2 | 65001 | GE0/0/2 | `198.51.100.1/30` | 接 ISP-B，eBGP，NAT 出口 |
| R2 | 65001 | LoopBack0 | `10.255.0.2/32` | iBGP 更新源 |
| R3 | 65002 | GE0/0/0 | `203.0.113.3/29` | 接 R1 |
| R3 | 65002 | LoopBack0 | `203.0.113.100/32` | 公网测试地址，不进 BGP |
| R4 | 65003 | GE0/0/0 | `198.51.100.2/30` | 接 R2 |
| R4 | 65003 | LoopBack0 | `198.51.100.100/32` | 公网测试地址，不进 BGP |
| PC1 | — | — | `192.168.6.10/24`，网关 `192.168.6.1` | 办公终端 |
| Server | — | — | `192.168.6.100/24`，网关 `192.168.6.1` | Web 服务器，80 端口 |
| PC2 | — | — | `192.168.7.10/24`，网关 `192.168.7.1` | 研发终端 |

### 7.2 六条需求逐条拆解

| 需求 | 设计思路 | 配置点 | 验证点 |
|---|---|---|---|
| R1 互通与主备 | OSPF 打通内网与 LoopBack；R3/R4 通告默认；R1/R2 以 eBGP 默认为最优、iBGP 默认为 `*` 备选 | R1/R2 的 OSPF、iBGP；R3/R4 的 `default-route-advertise` | `display bgp routing-table`、`display ip routing-table 0.0.0.0`、断出口链路测试 |
| R2 双出口 NAT | 两台出口都配 Easy IP，ACL 2000 都覆盖两块内网 | R1/R2 的 ACL 2000 与 GE0/0/2 `nat outbound 2000` | `display nat session all`、`display acl 2000` |
| R3 NAT Server | R1 GE0/0/2 做 `203.0.113.1:80 → 192.168.6.100:80` 映射，服务器网关指向 R1 | R1 GE0/0/2 的 `nat server` | R3 `telnet 203.0.113.1 80`、R1 `display nat server` |
| R4 研发区隔离 | R1 GE0/0/1 入方向用 ACL 3010 精确拒绝研发区访问服务器和公网映射地址，其余放行 | R1 ACL 3010 与 `traffic-filter inbound` | PC2 访问服务器不通、访问 PC1 通、上网通；`display acl 3010` |
| R5 聚合发布 | R1、R2 各自 `network` 本地 `/24`，都配 `aggregate ... detail-suppressed` | R1、R2 的 BGP 地址族视图 | R3/R4 查 `/23` 有、`/24` 无 |
| R6 公网只能经 NAT | 聚合隐藏明细；R3/R4 出口用 ACL 3020 过滤私网目的；公网只访问 NAT 地址 | R3/R4 的 ACL 3020 与 `traffic-filter outbound` | R3 ping 私网不通、`telnet 203.0.113.1 80` 通、`display acl 3020` |

### 7.3 命令对照表

| 命令 | 作用 | 视图 |
|---|---|---|
| `peer 203.0.113.2 default-route-advertise` | 向邻居通告默认路由 | BGP 地址族视图（部分版本在 BGP 视图） |
| `peer 10.255.0.2 connect-interface LoopBack0` | 用 LoopBack0 作为 iBGP 更新源 | BGP 视图 |
| `peer 10.255.0.2 next-hop-local` | 向 iBGP 邻居通告时把下一跳改成自己 | BGP 地址族视图 |
| `aggregate 192.168.6.0 255.255.254.0 detail-suppressed` | 生成聚合路由并抑制明细通告 | BGP 地址族视图 |
| `nat outbound 2000` | 用 ACL 2000 匹配源网段做 Easy IP | 接口视图 |
| `nat server protocol tcp global 203.0.113.1 80 inside 192.168.6.100 80` | 配置 TCP 80 服务器映射 | 接口视图 |
| `traffic-filter inbound acl 3010` | 入方向应用 ACL | 接口视图 |
| `traffic-filter outbound acl 3020` | 出方向应用 ACL | 接口视图 |
| `display bgp routing-table 192.168.6.0 24` | 按前缀加掩码精确查 BGP 表 | 任意视图 |
| `display nat session all` | 查看 NAT 会话 | 任意视图 |
| `display acl 3010` | 查看 ACL 规则和命中计数 | 任意视图 |

### 7.4 分步配置

**第 1 步：接口、LoopBack 与 OSPF（R1、R2），ISP 侧接口与本地缺省（R3、R4）**

R1：

```
system-view
sysname R1
interface GigabitEthernet0/0/0
 ip address 192.168.6.1 24
interface GigabitEthernet0/0/1
 ip address 10.0.12.1 24
interface GigabitEthernet0/0/2
 ip address 203.0.113.2 29
interface LoopBack0
 ip address 10.255.0.1 32
quit
ospf 1 router-id 1.1.1.1
 area 0
  network 10.0.12.0 0.0.0.255
  network 192.168.6.0 0.0.0.255
  network 10.255.0.1 0.0.0.0
 quit
quit
```

R2：

```
system-view
sysname R2
interface GigabitEthernet0/0/0
 ip address 192.168.7.1 24
interface GigabitEthernet0/0/1
 ip address 10.0.12.2 24
interface GigabitEthernet0/0/2
 ip address 198.51.100.1 30
interface LoopBack0
 ip address 10.255.0.2 32
quit
ospf 1 router-id 2.2.2.2
 area 0
  network 10.0.12.0 0.0.0.255
  network 192.168.7.0 0.0.0.255
  network 10.255.0.2 0.0.0.0
 quit
quit
```

R3：

```
system-view
sysname R3
interface GigabitEthernet0/0/0
 ip address 203.0.113.3 29
interface LoopBack0
 ip address 203.0.113.100 32
quit
ip route-static 0.0.0.0 0.0.0.0 NULL0
```

R4：

```
system-view
sysname R4
interface GigabitEthernet0/0/0
 ip address 198.51.100.2 30
interface LoopBack0
 ip address 198.51.100.100 32
quit
ip route-static 0.0.0.0 0.0.0.0 NULL0
```

这一段在做什么：OSPF 的 `network 网段 反掩码` 是圈出参与 OSPF 的本机接口，不是直接通告任意路由；R1、R2 各自匹配办公区/研发区和核心链路，互相学到对方网段。`0.0.0.0` 反掩码精确匹配 `/32`，LoopBack0 作为主机路由通告，iBGP 才有可达的更新源。R3、R4 的静态默认指向 NULL0，是给 ISP 模拟器一条本地缺省，配合下一步通告默认路由并丢弃未知流量。

**第 2 步：BGP 邻居、路由发布与聚合（R1、R2、R3、R4）**

R1：

```
bgp 65001
 router-id 1.1.1.1
 peer 10.255.0.2 as-number 65001
 peer 10.255.0.2 connect-interface LoopBack0
 peer 203.0.113.3 as-number 65002
 ipv4-family unicast
  network 192.168.6.0 255.255.255.0
  aggregate 192.168.6.0 255.255.254.0 detail-suppressed
  peer 10.255.0.2 enable
  peer 10.255.0.2 next-hop-local
  peer 203.0.113.3 enable
 quit
quit
```

R2：

```
bgp 65001
 router-id 2.2.2.2
 peer 10.255.0.1 as-number 65001
 peer 10.255.0.1 connect-interface LoopBack0
 peer 198.51.100.2 as-number 65003
 ipv4-family unicast
  network 192.168.7.0 255.255.255.0
  aggregate 192.168.6.0 255.255.254.0 detail-suppressed
  peer 10.255.0.1 enable
  peer 10.255.0.1 next-hop-local
  peer 198.51.100.2 enable
 quit
quit
```

R3：

```
bgp 65002
 router-id 3.3.3.3
 peer 203.0.113.2 as-number 65001
 ipv4-family unicast
  peer 203.0.113.2 enable
  peer 203.0.113.2 default-route-advertise
 quit
quit
```

R4：

```
bgp 65003
 router-id 4.4.4.4
 peer 198.51.100.1 as-number 65001
 ipv4-family unicast
  peer 198.51.100.1 enable
  peer 198.51.100.1 default-route-advertise
 quit
quit
```

这一段在做什么：`peer IP as-number AS号` 建邻居，`connect-interface LoopBack0` 让 R1/R2 用环回口作 iBGP 源，`next-hop-local` 把 iBGP 路由下一跳改成自己。`network 网段 掩码` 必须精确匹配本机路由表里的一条路由，R1 发布办公区、R2 发布研发区，掩码不能省。`aggregate ... detail-suppressed` 在边界生成 `/23` 聚合并抑制本地 `/24` 明细通告。R3/R4 的 `default-route-advertise` 向客户通告默认路由；若地址族视图下提示不支持，退到 BGP 视图执行，或改用 `network 0.0.0.0 0.0.0.0`。

**第 3 步：双出口 Easy IP（R1、R2）**

R1：

```
acl number 2000
 rule 5 permit source 192.168.6.0 0.0.0.255
 rule 10 permit source 192.168.7.0 0.0.0.255
quit
interface GigabitEthernet0/0/2
 nat outbound 2000
quit
```

R2：

```
acl number 2000
 rule 5 permit source 192.168.6.0 0.0.0.255
 rule 10 permit source 192.168.7.0 0.0.0.255
quit
interface GigabitEthernet0/0/2
 nat outbound 2000
quit
```

这段在做什么：基本 ACL 2000 只匹配源地址，`0.0.0.255` 表示整个 `/24`；`nat outbound 2000` 配在出口接口上，把命中 ACL 的报文源 IP 换成出接口地址并改写端口。两台都写两个内网网段，原因见第 6.1 节；少写一个，切换后另一侧流量不会被转换。

**第 4 步：NAT Server（R1）**

```
interface GigabitEthernet0/0/2
 nat server protocol tcp global 203.0.113.1 80 inside 192.168.6.100 80
quit
```

这段在做什么：公网访问 `203.0.113.1` 的 TCP 80 时，目的地址改成 `192.168.6.100`、端口保持 80。`tcp` 表示只转换 TCP；global 地址不能用接口自身的 `203.0.113.2`，所以用预留的 `.1`；inside 地址和端口必须与服务器实际监听一致。

**第 5 步：研发区数据面隔离（R1）**

```
acl number 3010
 rule 5 deny ip source 192.168.7.0 0.0.0.255 destination 192.168.6.100 0.0.0.0
 rule 10 deny ip source 192.168.7.0 0.0.0.255 destination 203.0.113.1 0.0.0.0
 rule 15 permit ip
quit
interface GigabitEthernet0/0/1
 traffic-filter inbound acl 3010
quit
```

这段在做什么：高级 ACL 3010 同时匹配源和目的，`destination 192.168.6.100 0.0.0.0` 的全 0 通配符表示精确匹配单台主机。`traffic-filter inbound` 配在 GE0/0/1 上，匹配从 R2 进入 R1 的报文；规则从上到下匹配，`permit ip` 放最后。如果把目的写成 `192.168.6.0 0.0.0.255`，整个办公区都会被拦住，违反只禁服务器的需求。

**第 6 步：运营商侧私网目的过滤（R3、R4）**

R3：

```
acl number 3020
 rule 5 deny ip destination 192.168.6.0 0.0.0.255
 rule 10 deny ip destination 192.168.7.0 0.0.0.255
 rule 15 permit ip
quit
interface GigabitEthernet0/0/0
 traffic-filter outbound acl 3020
quit
```

R4：

```
acl number 3020
 rule 5 deny ip destination 192.168.6.0 0.0.0.255
 rule 10 deny ip destination 192.168.7.0 0.0.0.255
 rule 15 permit ip
quit
interface GigabitEthernet0/0/0
 traffic-filter outbound acl 3020
quit
```

这段在做什么：R3、R4 已通过 BGP 学到 `/23` 聚合，不过滤的话公网侧可以直接用私网地址访问内网。这条 ACL 模拟运营商 bogon 过滤：在面向客户的接口出方向丢弃目的为两个私网 `/24` 的报文，其他报文（去 NAT 公网地址的访问、BGP 报文、NAT 回程）放行。它只作用于数据面，BGP 的 `/23` 不会被删掉；放在 R3/R4 而不是 R1 的外网口，可避开 ACL 与 NAT Server 处理顺序的版本差异，也更贴近运营商位置。

### 7.5 验证命令与预期结果

| 验证项 | 验证操作 | 预期结果 |
|---|---|---|
| OSPF 与互通 | R1 `display ospf peer brief`；PC1 `ping 192.168.7.10`；PC2 `ping 192.168.6.10` | 邻居 `Full`；两台 PC 互 ping 通 |
| BGP 邻居 | R1、R2 `display bgp peer` | R1 的 `10.255.0.2`、`203.0.113.3` 和 R2 的 `10.255.0.1`、`198.51.100.2` 均为 `Established`；R3、R4 的 eBGP 为 `Established` |
| 默认路由主备 | R1、R2 分别 `display bgp routing-table 0.0.0.0 0` 和 `display ip routing-table 0.0.0.0` | R1：`*>` 下一跳 `203.0.113.3`、`*` 下一跳 `10.255.0.2`，IP 路由表下一跳 `203.0.113.3`；R2：`*>` 下一跳 `198.51.100.2`、`*` 下一跳 `10.255.0.1`，IP 路由表下一跳 `198.51.100.2` |
| 正常出网与 NAT | PC1 `ping 203.0.113.100`、R1 `display nat session all`；PC2 `ping 198.51.100.100`、R2 同样 | 两条 ping 都通；R1 会话表有 `192.168.6.10` 转 `203.0.113.2`；R2 会话表有 `192.168.7.10` 转 `198.51.100.1` |
| R1 主链路故障 | R1 的 GE0/0/2 `shutdown`；看 R1 默认路由；PC1 `ping 198.51.100.100`；R2 看会话表，测完 `undo shutdown` | R1 默认只剩 `*>` 经 `10.255.0.2`，IP 路由表下一跳 `10.0.12.2`；PC1 通；R2 会话表出现 `192.168.6.10` 转 `198.51.100.1` |
| R2 主链路故障 | R2 的 GE0/0/2 `shutdown`；看 R2 默认路由；PC2 `ping 203.0.113.100`；R1 看会话表，测完 `undo shutdown` | R2 默认变成经 `10.0.12.1`；PC2 通；R1 会话表出现 `192.168.7.10` 转 `203.0.113.2` |
| 聚合通告 | R3、R4 分别 `display bgp routing-table 192.168.6.0 23` 和 `192.168.6.0 24` | R3 的 `/23` 下一跳 `203.0.113.2`，R4 的 `/23` 下一跳 `198.51.100.1`，两者的 `/24` 都无结果；R1、R2 本地仍能看到自己的 `/24` 明细 |
| NAT Server | Server 启动 80 端口服务；R3 `telnet 203.0.113.1 80`；R1 `display nat server`、`display nat session all` | TCP 连接建立；R1 显示 `203.0.113.1:80` 到 `192.168.6.100:80` 的映射和会话 |
| ACL 3010 隔离 | PC2 ping `192.168.6.100`、`192.168.6.10`、`198.51.100.100`、`203.0.113.1`；R1 `display acl 3010` | 服务器和公网映射地址不通，规则 5、10 计数增加；PC1 和 ISP-B 测试地址通，规则 15 计数增加 |
| R6 公网过滤 | R3 ping `192.168.6.100`；R3 `telnet 203.0.113.1 80`；R3 `display acl 3020` | 直连私网地址不通，规则 5 计数增加；访问公网映射地址的 TCP 80 通，规则 15 计数增加；R4 同样验证 |

验证出口优先看 `display ip routing-table 0.0.0.0` 和 BGP 表的 `*>`，不要只靠 `tracert`：目的地址不在拓扑内或运营商没有回程路由时，`tracert` 可能只显示第一跳。本实验把 ISP 的 LoopBack0 排除在 BGP 外，PC1 ping `203.0.113.100` 必须走默认路由到 R3，PC2 ping `198.51.100.100` 必须走默认路由到 R4，ping 通才反映默认路由选路。

### 7.6 排错清单

| 现象 | 可能原因 | 排查命令 |
|---|---|---|
| iBGP 不是 Established | LoopBack 未通过 OSPF 互通、`connect-interface` 写错、Router ID 冲突、peer 写成了自己 | `display bgp peer`、`display ip routing-table 10.255.0.0` |
| eBGP 不是 Established | AS 号写错、互联地址或掩码不一致、接口被 ACL 挡住 TCP 179 | `display bgp peer verbose`、`ping` 对端、`display acl 3020` |
| 没有默认路由或只有一条 | R3/R4 没配 `default-route-advertise`、本地缺省没生成、入方向被策略过滤 | R1/R2 `display bgp routing-table 0.0.0.0 0`；R3/R4 在 BGP 地址族视图 `display this` |
| PC1 上不了网、NAT 会话为空 | R1 默认路由缺失、ACL 2000 没放行 `192.168.6.0/24`、`nat outbound` 没配在 GE0/0/2、出接口 Down | `display ip routing-table 0.0.0.0`、`display nat outbound`、`display acl 2000` |
| 主链路断开后切换失败 | 备选 iBGP 默认无效（LoopBack 路由断）、另一台出口的 NAT ACL 没包含切换过来的网段 | 断开后看 BGP 与 IP 路由表、备用出口的 `display acl 2000` 和 `display nat session all` |
| 外网访问 `203.0.113.1:80` 超时 | 没配 `nat server`、global 地址与接口地址冲突、服务器网关不是 R1、服务器未监听 80、用 ping 测了只映射 TCP 的地址 | R1 `display nat server`、`display nat session all`；服务器 `display ip routing-table`；用 `telnet 203.0.113.1 80` 测 |
| PC2 仍能访问服务器 | ACL 3010 没应用到 GE0/0/1 入方向、方向写成 outbound、`permit ip` 写在 deny 前面、ACL 编号写错 | `display acl 3010` 看计数、`display current-configuration interface GigabitEthernet0/0/1` |
| R3 或 R4 还能看到 `/24` 明细 | 只在一台边界配了聚合、`detail-suppressed` 漏配、没有明细导致聚合没生成 | R3/R4 `display bgp routing-table 192.168.6.0 24`；R1/R2 在 BGP 地址族视图 `display this` 看 `aggregate` |

## 8. 考点与必背

| 等级 | 要掌握的内容 |
|---|---|
| **★★★ 必须背** | BGP 表中 `*` 有效、`>` 最优，只有最优进路由表并对外通告，备选带 `*` 留本地；条件打平时 eBGP 优先 iBGP；最长前缀匹配优先于过滤；`aggregate ... detail-suppressed` 两台边界都要配，只抑制通告、不删本地明细，本地生成 `/23` NULL0；路由过滤（控制面）不等于访问控制（数据面）；ACL 首条命中、`permit ip` 放最后；NAT Server 回程经过 NAT 设备、global 地址不能等于接口 IP；双出口 NAT 的 ACL 覆盖所有内网 |
| **★★ 会用** | BGP 默认路由加 iBGP 做双出口主备；`connect-interface`、`next-hop-local`；用 `display` 系列验证；Local_Pref 调主备；查 BGP 表带掩码；排错分清控制面、数据面、NAT |
| **★ 了解** | BGP 聚合其他参数（`as-set`、`suppress-policy`、`advertise-map`）；export route-policy 替代聚合；NAT Server 双活与 DNS 主备；BFD/NQA 加速；运营商 bogon 过滤 |

### 8.1 记忆口诀

- **「星号是备胎，尖括号才装表」**：`*` 有效、`>` 最优，只有 `*>` 进路由表并通告。
- **「eBGP 和 iBGP 打平，eBGP 先走」**：默认路由条件相同时 eBGP 优先。
- **「默认路由是兜底，过滤明细也白搭；要拦包，上 ACL」**：路由过滤不能让包停下。
- **「聚合两台都要配，明细本地还在，`/23` 黑洞本地生」**：双边界聚合、只抑制通告、生成 NULL0。
- **「export 管路由，NAT 管数据；NAT Server 回程要回家」**：控制面与数据面分层，回程必须经过 NAT 设备。

### 8.2 高频易错点清单

| <span class="mark-bad">常见误解</span> | <span class="mark-good">正确理解</span> |
|---|---|
| 在 R2 上过滤掉 `192.168.6.0/24`，隔离就完成了 | 流量会命中默认路由被送出企业网，或命中 `/23` 黑洞被粗粒度丢弃；必须用 ACL 在数据面精确拦截 |
| 配了 export 过滤私网明细，内网主机就上不了网 | export 过滤只影响 BGP 通告，内网经 NAT 仍能出网，公网经 NAT Server 也能访问服务器 |
| 只在一台边界配 `aggregate ... detail-suppressed` 就够了 | 另一台边界仍会把本地 `network` 的明细发给自己的运营商，必须两台都配 |
| 聚合会删除本地路由表里的明细 | 只抑制通告，本地 BGP 表和 IP 路由表里的明细仍在，同时本地生成 `/23` NULL0 黑洞 |
| BGP 表里带 `*` 的路由也会被装进 IP 路由表 | 只有带 `>` 的最优路径进 RIB；`*` 是最优撤销后才会被提升的备选 |
| NAT Server 的 global 地址可以直接用接口 IP | 会报地址冲突；要预留同网段独立地址，本实验把互联段扩成 `/29` |
| 配了 NAT Server 后 ping 映射地址也一定通 | NAT Server 只映射配置的协议和端口（这里是 TCP 80），ping 报文不会匹配 |
| 有了聚合路由，公网就不能访问内网私网地址了 | 聚合只隐藏明细，运营商仍有 `/23` 汇总路由；要挡住直连私网需运营商侧过滤（ACL 3020） |

:::exam 考试速记
综合题先画两张图：**路由表图**（谁有什么路由、下一跳是谁、BGP 表的 `*` 和 `>` 分别是谁）和**数据包路径图**（包从哪进、匹配哪条最长前缀、经过哪些 NAT/ACL）。看到「配了过滤但流量还是走了」先想默认路由兜底，再看有没有聚合黑洞接走；看到「外网看不到私网路由但内网能上网」想控制面与数据面分层；看到「只在一台边界聚合」想另一台还在发明细；看到「外网访问服务器超时」查 NAT Server 回程和 global 地址冲突。
:::

## 9. 自测题（3 题） {#quiz}

**1.【单选】** 管理员想阻止研发区 192.168.7.0/24 访问办公区 192.168.6.0/24，在 R2 上用 `filter-policy` 把 192.168.6.0/24 从 R2 的路由表中过滤掉。R2 上还有默认路由 `0.0.0.0/0` 指向 ISP-B。结果是：

A. 研发区访问办公区的流量被丢弃在 R2 上，隔离成功  
B. 研发区访问办公区的流量匹配默认路由被发往 ISP-B，隔离没有生效，流量泄漏出企业网  
C. 研发区访问办公区的流量会走 OSPF 的汇总路由  
D. R2 会自动产生一条 192.168.6.0/24 的丢弃路由

**2.【单选】** R1、R2 是 AS 65001 的两台边界路由器，分别通过 eBGP 连接 ISP-A 和 ISP-B，R1 本地有 192.168.6.0/24、R2 本地有 192.168.7.0/24，都已用 `network` 发布并互相通过 iBGP 学到。要让两家 ISP 都只看到聚合路由 192.168.6.0/23，正确做法是：

A. 只在 R1 上配 `aggregate 192.168.6.0 255.255.254.0 detail-suppressed`  
B. 在 R1 和 R2 上都配 `aggregate 192.168.6.0 255.255.254.0 detail-suppressed`  
C. 在 R1 上配 `aggregate` 并在 R2 上配 `filter-policy export` 就够了  
D. 在 R1 和 R2 上都配 `aggregate 192.168.6.0 255.255.254.0`，不加 `detail-suppressed`

**3.【多选】** 关于本综合实验中的交叉影响，下列说法正确的有：

A. 只要网络里还存在 `0.0.0.0/0` 默认路由，被过滤掉明细的目的地址仍然会被默认路由匹配转发  
B. 出口 route-policy 过滤掉私网明细后，外网学不到私网路由，但内网主机经 NAT 仍可正常出网  
C. NAT Server 发布内网服务器时，服务器的网关必须指向 NAT 设备，否则回程不经过 NAT 设备导致访问失败  
D. 只在 R1 上配置聚合，R3 就看不到明细了，所以 R2 不需要配置聚合

## 自测题答案与解析 {#quiz-answers}

**1. 答案：B。** 过滤掉 192.168.6.0/24 之后，R2 的路由表里仍有 0.0.0.0/0，去往 192.168.6.100 的流量按最长匹配命中默认路由，被送往 ISP-B，隔离没有生效，流量泄漏到企业网之外，B 正确。A 错在没有机制在 R2 上丢弃该流量；C 错在没有汇总路由；D 错在 filter-policy 不会生成丢弃路由。补充：若 R2 还按 R5 配了聚合，本地会有 192.168.6.0/23 的 NULL0 黑洞，过滤 /24 后流量会先命中 /23 被丢弃——那是粗粒度副作用，同样不是合格隔离，见第 5.2 节。

**2. 答案：B。** 两台边界都要配置 `aggregate ... detail-suppressed`：R1 抑制自己发出的明细，R2 也抑制自己发出的明细，两家 ISP 才都只看到 192.168.6.0/23，B 正确。A 错在 R2 仍会向 ISP-B 发 192.168.7.0/24 明细；C 的 filter-policy export 需要额外写前缀列表，而且依赖 R1 的聚合经 iBGP 传给 R2，不如双边界聚合直接可靠；D 错在不加 `detail-suppressed` 会同时发布聚合路由和明细路由。

**3. 答案：A、B、C。** A 对应默认路由兜底：过滤明细后流量仍会命中 0.0.0.0/0，正确；B 对应控制平面与数据平面分层：export 过滤只影响路由通告，NAT 照常工作，正确；C 对应 NAT Server 回程要求：回包必须回到 NAT 设备，正确。D 错误：只在 R1 配聚合，R2 仍会向 ISP-B 发布 192.168.7.0/24 等明细；另外 `detail-suppressed` 也不会删除本地路由表里的明细，只是抑制通告并在本地生成 /23 黑洞。

---

**下一章预告**：Day 21 是第 3 周的周测与复盘，用 10 道题检验 BGP 邻居与报文、属性与选路、RR（Route Reflector，路由反射器）与联邦、路由策略与重分发、综合实验的交叉影响。今天先把「BGP 只通告最优、`*` 是备选、默认路由兜底、聚合双边界与 NULL0、ACL 3010 精确隔离、NAT Server 回程」几件事记牢。
