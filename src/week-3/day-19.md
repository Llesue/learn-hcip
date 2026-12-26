# Day 19 · 路由策略 {#day-19}

<p class="chapter-sub">filter-policy = 过滤策略<br/>ip-prefix = IP 前缀列表<br/>route-policy = 路由策略<br/>PBR = Policy-Based Routing（策略路由）<br/>MQC = Modular QoS Command-Line（模块化 QoS 命令行）</p>

:::key 一句话记住
**filter-policy 只能过滤、不能改属性**；**route-policy 既能匹配又能修改属性**（`if-match` 匹配、`apply` 执行）。**ip-prefix** 用「网络地址 + 掩码长度范围（greater-equal / less-equal）」做精确匹配；**route-policy 由若干 node 组成，node 之间是「或」（按编号从小到大匹配，先命中先停），同一个 node 内多个 if-match 是「与」**，所有 node 都不匹配则默认拒绝。重分发时用 **tag** 给路由打标记、在反向重分发时拒绝该标记，可以防止**双点双向重分发**的路由回灌和次优。**PBR / MQC 作用在数据包上、只改转发不改路由表**，和路由策略是两回事。
:::

:::note 范围提示
Day 19 是第 3 周「BGP 与路由控制」的策略收官课，对应 H12-821（Core，核心方向）里很爱出综合题的部分：ip-prefix 能否匹配某条路由、route-policy 的匹配顺序、filter-policy 和 route-policy 的区别、双点双向重分发为什么次优以及怎么用 tag 解决、PBR 和路由策略的区别。今天的内容是把前面学的 OSPF（Open Shortest Path First，开放最短路径优先）、IS-IS（Intermediate System to Intermediate System，中间系统到中间系统）、BGP（Border Gateway Protocol，边界网关协议）属性、重分发串起来的「胶水」，还会补上 OSPF 外部路由 Type 1 / Type 2、BGP 聚合的 detail-suppressed 与 NULL0、MQC redirect，实验部分建议亲手敲一遍。
:::

## 0. 今天要解决什么问题

远航贸易的 AS（Autonomous System，自治系统）65001 与运营商 AS 65002 之间有两条互联链路：R1 连运营商 R3，R2 也连 R3，R1 与 R2 之间跑 OSPF。为了让双方互相学到路由，管理员在 R1 和 R2 上**双向重分发**：把 BGP 路由引入 OSPF，也把 OSPF 路由引入 BGP。

配完之后问题来了：

- 外网路由 `203.0.113.0/24`（R3 的 LoopBack0 是 `203.0.113.1/32`）从 R3 同时发给 R1 和 R2（eBGP = External Border Gateway Protocol，外部边界网关协议），R1、R2 又各自把它引入 OSPF，区域里出现两条五类 LSA（Link State Advertisement，链路状态通告），互相「回灌」；
- R2 明明有直连 R3 的 eBGP 路由（下一跳 10.0.24.3），路由表里却优选了从 OSPF 学来的、绕道 R1 的那条——因为 **OSPF 外部路由优先级 150 优于 BGP 的 255**，形成次优路径；极端时两台 ASBR（Autonomous System Boundary Router，自治系统边界路由器）互相把对方引入的外部路由当最优，来回绕行直到 TTL（Time To Live，生存时间）耗尽；
- 管理员想精确控制哪些路由能重分发、重分发成什么属性，还希望「财务部 PC（Personal Computer，个人计算机）访问 203.0.113.1 的流量强制走指定出口」——这要用 **ip-prefix、route-policy、filter-policy、重分发 tag、PBR（Policy-Based Routing，策略路由）**；
- 运营商还要求对外只通告汇总路由 `203.0.113.0/24`、不暴露 `/32` 明细，这就轮到 BGP 聚合的 `detail-suppressed` 和本地 NULL0 黑洞路由。

学完这一章应能回答：为什么双点双向会绕路甚至成环；为什么 `import-route ospf` 产生的 BGP 路由 AS_Path（AS Path，自治系统路径）为空；怎样只让掩码长度 24～26 的路由通过；怎样不改路由表就把某部门流量改到另一条链路。

## 1. 来历：从访问控制列表到 route-policy

早期的路由过滤直接借用 ACL（Access Control List，访问控制列表）：写一条 ACL 匹配源网段，在 `filter-policy` 里引用它。ACL 的问题是对「路由」表达力不够：它只能匹配「网络地址 + 通配符」，无法精确表达「掩码长度在 24 到 26 之间」这种需求。

于是有了 **ip-prefix**（IP Prefix List，IP 前缀列表），这里的 IP（Internet Protocol，互联网协议）前缀由「网络地址 + 掩码长度」组成，一条 entry 再附加 `greater-equal / less-equal` 长度范围，能精确匹配「前缀 + 掩码长度」。

再进一步，**route-policy**（路由策略）把「匹配」和「动作」组合起来：多个 node 组成一个策略，每个 node 用 `if-match` 匹配（可引用 ACL、ip-prefix、tag、AS_Path 等），用 `apply` 改属性（Local_Pref（Local Preference，本地优先属性）、MED（Multi-Exit Discriminator，多出口鉴别器）、AS_Path、Community、Tag、Cost 等），广泛用于重分发、BGP 邻居 `peer ... route-policy` 和 OSPF 过滤。

**PBR**（Policy-Based Routing，策略路由）出现得更早（20 世纪 90 年代 Cisco 提出），按源地址、协议、端口等选路，与路由表「按目的地址选路」互补。华为的 **MQC**（Modular QoS Command-Line，模块化 QoS 命令行，QoS = Quality of Service，服务质量）用 traffic classifier / behavior / policy 三件套做流分类、重标记、重定向、限速，PBR 和 MQC 都能把流量重定向到指定下一跳。

20 世纪 90 年代初，CIDR（Classless Inter-Domain Routing，无类别域间路由）让路由表可以按任意长度前缀聚合，BGP 也提供了 `aggregate` 能力。汇总之后有两个配套问题：明细要不要一起发，对应 `detail-suppressed`；汇总网段里没有具体路由的地址往哪里送，需要指向 NULL0（空接口，报文到这里被丢弃）的黑洞路由兜底。这些工具都服务于同一个目标：**控制哪些路由进来、出去、以什么属性出去**。

## 2. 术语逐个讲

### 2.1 匹配工具

:::term ACL | Access Control List（访问控制列表）
最常用的匹配工具之一：匹配路由时通常用基本 ACL（编号 2000～2999），只比较目的网络地址和通配符，**不看掩码长度**；在 PBR / MQC 中匹配数据包时用高级 ACL（编号 3000～3999），可匹配源目地址、协议和端口。ACL 的顺序匹配、命中即停、末尾隐含 deny 在路由策略里同样成立，但 `if-match acl` 中命中 deny 规则表示「不匹配这个条件」，不是直接拒绝路由。
:::

:::term ip-prefix | IP Prefix List（IP 前缀列表）
专门匹配路由前缀的工具，每条 entry 格式：`ip ip-prefix <名称> index <编号> permit|deny <网络地址> <掩码长度> [greater-equal <最小长度>] [less-equal <最大长度>]`。它同时匹配「网络地址的前缀」和「掩码长度范围」，`greater-equal` / `less-equal` 限制的是**前缀长度（掩码位数）**，不是地址范围。不写范围时只匹配掩码长度**等于**所写长度；只写 greater-equal N 时匹配 N～32；只写 less-equal M 时匹配所写长度～M。`index` 小的先匹配，命中即停，末尾隐含 deny。
:::

### 2.2 执行工具

:::term filter-policy | Filter Policy（过滤策略）
**只能过滤、不能修改属性**的工具，用在路由协议视图或接口视图下。两个方向：**import** 过滤从协议学来、准备进本地路由表的路由；**export** 过滤从本地路由表取出、准备向外发布的路由。典型用法：`ospf 1` 下 `filter-policy ip-prefix XX import`。在 OSPF 中 import 只影响本机路由表，**不影响 LSDB（Link State Database，链路状态数据库）**；export 才作用于本地 ASBR 引入产生的五类 LSA，影响邻居学到的外部路由。
:::

:::term route-policy | Route Policy（路由策略）
由若干 **node** 组成的策略列表，每个 node 有编号、permit/deny 动作、可选的 `if-match` 条件和 `apply` 动作。匹配顺序：按 node 编号从小到大逐条检查；**多个 if-match 之间是「与」**（全部满足才匹配这个 node）；**node 之间是「或」**（命中第一个匹配的 node 就按它的 permit/deny 处理并停止）。若命中 deny 的 node，路由被拒绝；若命中 permit 的 node，执行 apply 后放行；**所有 node 都不匹配，默认拒绝**。一个 node 里不写任何 if-match 表示匹配所有路由，所以常用来做兜底 permit。
:::

:::term PBR | Policy-Based Routing（策略路由）
按「数据包」而不是「路由表」做转发决策的机制。配置：`policy-based-route <名称> permit node 10` 下用 `if-match acl` 匹配数据包、`apply ip-address next-hop <地址>` 指定下一跳，接口下 `ip policy-based-route <名称>` 应用（部分 VRP（Versatile Routing Platform，通用路由平台）版本或模拟器不支持这条接口命令，改用 MQC 的 `redirect`）。**PBR 不改变路由表**；命中 deny node 或所有 node 都不匹配时按正常路由表转发；常见实现中指定下一跳不可达时，命中策略的流量会被丢弃，不会回退查路由表。
:::

:::term MQC | Modular QoS Command-Line（模块化 QoS 命令行）
华为设备用三件套做流分类和 QoS 处理的框架：**traffic classifier**（流分类，定义匹配规则）、**traffic behavior**（流行为，定义动作：重标记、重定向、限速、丢弃等）、**traffic policy**（流策略，把分类和行为绑定），最后在接口下 `traffic-policy <名称> inbound/outbound` 应用。它比 PBR 更通用（QoS 标记、限速、拥塞管理都靠它），`redirect ip-nexthop` 动作可以实现和 PBR 类似的转发重定向，同样只改数据包转发、不改路由表。
:::

### 2.3 重分发、标记与聚合

:::term Tag | Route Tag（路由标记）
OSPF 外部 LSA、BGP 路由等携带的 32 位数值标记，路由策略里用 `apply tag <值>` 设置、`if-match tag <值>` 匹配。它不影响选路，只作为「记号」使用。最经典的用途是**双点双向重分发防环**：从 BGP 重分发进 OSPF 时打上 tag，OSPF 再重分发回 BGP 时拒绝带这个 tag 的路由。
:::

:::term Aggregate | BGP Route Aggregation（BGP 路由聚合）
在 BGP 视图下执行 `aggregate <网络地址> <掩码> [detail-suppressed]`，把 BGP 表中的多条明细合成一条汇总路由对外通告。默认汇总和明细都发；加 `detail-suppressed` 后只发汇总、抑制明细发布。本地路由表还会生成指向 NULL0 的汇总黑洞路由，接住汇总网段里没有具体明细的地址，防止环路。聚合路由只有 BGP 表中至少存在一条被覆盖的明细时才会生成。
:::

## 3. 核心机制一：ip-prefix 与 route-policy 怎么匹配

### 3.1 ip-prefix 的匹配规则

`ip ip-prefix NAME index 10 permit 10.0.0.0 16 greater-equal 24 less-equal 26` 的含义：

- 网络地址的前 16 位必须是 `10.0.0.0`；
- 掩码长度必须在 24～26 之间（含 24 和 26）。

判断一条路由是否匹配，要**同时满足**「前缀匹配」和「掩码长度落在范围内」两个条件。例如：

| 路由 | 是否匹配 | 原因 |
|---|---|---|
| 10.0.0.0/16 | 否 | 掩码长度 16，不在 24～26 内 |
| 10.0.8.0/23 | 否 | 掩码长度 23 不在范围内 |
| 10.0.12.0/25 | 是 | 前缀前 16 位匹配，长度 25 在范围内 |
| 10.0.1.0/24 | 是 | 前 16 位匹配，长度 24 在范围内 |
| 10.1.0.0/24 | 否 | 前 16 位是 10.1 不是 10.0 |
| 10.0.0.0/24 | 是 | 前缀匹配且长度 24 在范围内 |

**greater-equal / less-equal 约束的是掩码长度，不是地址范围。** 把 `greater-equal 24` 理解成「地址从 10.0.0.0 到 10.0.24.0」是错的：它只检查掩码位数，地址部分仍只比较前 16 位。完整规则看下表：

| 写法 | 实际匹配的掩码长度 | 举例 |
|---|---|---|
| `permit 10.0.0.0 16` | 只匹配 /16 | 10.0.0.0/16 匹配，10.0.1.0/24 不匹配 |
| `permit 10.0.0.0 16 greater-equal 24` | 24～32 | 10.0.1.0/24 匹配，10.0.0.0/16 不匹配 |
| `permit 10.0.0.0 16 less-equal 24` | 16～24 | /16、/24 匹配，/25 不匹配 |
| `permit 10.0.0.0 16 greater-equal 24 less-equal 26` | 24～26 | /23、/27 都不匹配 |

两个参数还有约束：`greater-equal` 必须大于或等于前面写的掩码长度，`less-equal` 必须大于或等于 `greater-equal`，写反了会报错或不生效（以版本 `?` 为准）。

几个特殊写法：

- `permit 0.0.0.0 0 less-equal 32` 匹配所有 IPv4（Internet Protocol version 4，互联网协议第 4 版）路由；只写 `permit 0.0.0.0 0` 只匹配默认路由 `0.0.0.0/0`；
- `permit 10.0.1.1 32`：只匹配 10.0.1.1/32 这一条主机路由；
- `permit 10.0.0.0 16 less-equal 24`：匹配 10.0.0.0/16 及其更具体的子网（长度 16～24）；
- `permit 10.0.0.0 16 greater-equal 17`：匹配严格子网（长度 ≥17），不含 /16 本身。

和 ACL 一样，ip-prefix 按 index 从小到大匹配、命中即停、末尾隐含 deny，所以「先拒绝一部分、再放行其余」必须把 deny 放前面：

```
ip ip-prefix NO-TEN index 10 deny 10.0.0.0 8 less-equal 32
ip ip-prefix NO-TEN index 20 permit 0.0.0.0 0 less-equal 32
```

第一条拦住 `10.0.0.0/8` 及其所有子网，第二条放行其余；顺序换过来就会先放行全部，第一条永远轮不到。

### 3.2 route-policy 的匹配顺序

```
route-policy RP permit node 10
 if-match ip-prefix A
 if-match community 100
 apply local-preference 200
route-policy RP permit node 20
 if-match ip-prefix B
 apply local-preference 150
route-policy RP deny node 30
 if-match ip-prefix C
```

- 路由先看 node 10：必须**同时**匹配 ip-prefix A **和** community 100，才执行 `apply local-preference 200` 并放行；
- 不满足 node 10 继续看 node 20：匹配 B 就设 Local_Pref 150 放行；
- 再不满足看 node 30：匹配 C 则**拒绝**（deny），不再往下走；
- 三个 node 都不匹配：**默认拒绝**。

写 route-policy 要记住的细节：

- **命中即停**：node 10 已经 permit 就不会再看 node 20，不要把「改属性」和「过滤」拆成两个都会命中的 permit node；
- **apply 只对 permit node 生效**，deny node 里写 apply 没有意义；
- **兜底 permit**：最后通常要有一个不带 if-match 的 `route-policy RP permit node 20`，否则不满足前面条件的路由会被默认拒绝；
- **if-match acl 里的 deny 不等于拒绝路由**：ACL 命中 deny 只表示「不满足该 if-match」，会继续匹配后面的 node；要拒绝路由必须在 node 上写 `deny`。

### 3.3 ACL、ip-prefix、route-policy、filter-policy 的分工

| 工具 | 匹配依据 | 能否改属性 | 典型位置 |
|---|---|---|---|
| ACL | 基本 ACL 匹配路由目的网络地址 + 通配符，**不看掩码长度**；高级 ACL 可匹配数据包源目地址、协议、端口 | 否 | filter-policy、route-policy 的 `if-match acl`、PBR / MQC |
| ip-prefix | 网络前缀 + 掩码长度范围 | 否 | filter-policy、route-policy 的 `if-match ip-prefix` |
| route-policy | 多个 if-match 的组合（ACL、ip-prefix、tag、community、AS_Path 等） | **能**（apply） | `import-route ... route-policy`、`peer ... route-policy`、BGP 聚合等 |
| filter-policy | 引用 ACL 或 ip-prefix，只做 permit/deny | 否，只过滤 | 路由协议视图的 import / export |

看一个 ACL 通配符例子：`rule 5 permit source 10.0.0.0 0.0.255.255` 匹配目的网络地址前 16 位为 10.0 的路由，`10.0.0.0/16`、`10.0.12.0/24` 都命中，但分不出 /16 和 /24；要精确到掩码长度就得用 ip-prefix。

## 4. 核心机制二：filter-policy 与 route-policy 的区别

| 对比项 | filter-policy | route-policy |
|---|---|---|
| 能否修改属性 | **不能**，只过滤（放行或拒绝） | **能**，可 `apply` 修改 Local_Pref、MED、AS_Path、Tag、Cost、Community 等 |
| 作用位置 | 路由协议视图（OSPF、IS-IS、BGP、RIP（Routing Information Protocol，路由信息协议）等）或接口视图 | 被 `import-route`、`peer ... route-policy`、BGP 聚合等引用 |
| 方向 | import / export | 由引用处决定（BGP 邻居 import/export、重分发方向） |
| 对 LSDB 的影响 | OSPF/IS-IS 的 import 只影响本地路由表，**不影响 LSDB**；OSPF 的 export 才影响本地 ASBR 产生的五类 LSA | 视引用位置而定 |
| 典型用途 | 控制哪些路由进入本地路由表、哪些路由对外发布 | 重分发时改属性、BGP 邻居改属性/过滤、按 tag/community 控制 |

一句话：**只想过滤用 filter-policy；既要过滤又要改属性用 route-policy**。陷阱是「用 filter-policy 改 Local_Pref」——做不到。

### 4.1 OSPF 的 filter-policy import 与 export 是两个世界

**import 方向只影响本机路由表，不影响 LSDB。** 例如在 R1 上只允许 OSPF 把 `10.0.1.0/24` 放进自己的路由表：

```
ip ip-prefix LAN-ONLY index 10 permit 10.0.1.0 24
ospf 1
 filter-policy ip-prefix LAN-ONLY import
```

配完后 R1 的 OSPF 路由表只剩 `10.0.1.0/24`，`10.0.2.0/24`、`203.0.113.1/32` 不再进入；但 R1 的 LSDB 里这些 LSA 一条不少，邻居照常泛洪、照常学到。验证看两条命令：`display ip routing-table protocol ospf` 看本机少了什么，`display ospf lsdb` 看 LSDB 没变。

**export 方向过滤的是本地 ASBR 自己产生的外部 LSA（五类 LSA）。** 例如：

```
ip ip-prefix EXT-ONLY index 10 permit 203.0.113.0 24
ospf 1
 import-route bgp route-policy BGP-TO-OSPF
 filter-policy ip-prefix EXT-ONLY export
```

它拦的是「本机引入并准备作为五类 LSA 发出去的路由」：只允许 `203.0.113.0/24` 生成五类 LSA，其他被引入的外部路由邻居学不到；对从别的路由器学到的 LSA 不起作用，也不影响本机已经引入成功的路由。

| 协议 | import 过滤什么 | export 过滤什么 | 对邻居的影响 |
|---|---|---|---|
| OSPF | 从 LSDB 计算出来、准备进入本地路由表的路由 | 本地 ASBR 引入产生的 Type 5 LSA | import 不影响邻居；export 影响邻居学到的外部路由 |
| IS-IS | 从 LSDB 计算出来、准备进入本地路由表的路由 | 本地发布到链路状态报文中的路由 | import 不影响邻居；export 影响邻居 |
| BGP | 从邻居收到、准备放进 BGP 路由表的路由 | 从 BGP 表里取出、准备发给邻居的路由 | 都会影响；BGP import 过滤后既不选也不再通告 |

BGP 过滤还可以更细：`bgp 65001` 下 `filter-policy ip-prefix XX import/export` 对收到的/发出的路由统一生效；针对单个邻居则用 `peer 10.0.13.3 ip-prefix XX import/export`。

## 5. 核心机制三：双点双向重分发、Type 1/2 与 BGP 聚合

### 5.1 双点双向是什么

```
        AS 65002（运营商）
         R3（eBGP）
        /          \
   10.0.13.0/24   10.0.24.0/24
      /              \
   R1 ── OSPF ────  R2
      \  10.0.12.0/24 /
       AS 65001（企业网）
```

R1、R2 都是 ASBR：既跑 OSPF（对内），又与 R3 建 eBGP（对外）。两台都做「OSPF → BGP」和「BGP → OSPF」的双向重分发，这就是**双点双向重分发**。内网 LAN（Local Area Network，局域网）网段由 OSPF 泛洪，外网路由由 BGP 提供。

### 5.2 为什么会有问题

R3 通告一条外部路由 `203.0.113.0/24` 给 R1 和 R2：

1. R1、R2 都通过 eBGP 学到 `203.0.113.0/24`（优先级 255）；
2. R1 把它重分发进 OSPF，产生五类 LSA；R2 从 OSPF 学到这条外部路由（路由表显示 `O_ASE`（OSPF Autonomous System External，OSPF 自治系统外部路由），优先级 **150**）；
3. **150 < 255**，R2 路由表优选从 OSPF 学来的、绕道 R1 的那条，而不是直连 R3 的 eBGP 路由——**次优路径**；
4. R2 又把这条 OSPF 路由重分发回 BGP（`import-route ospf`），再发给 R3、R3 再发回 R1……路由在 OSPF 和 BGP 之间「回灌」，形成潜在环路和路由震荡；
5. OSPF 路由导回 BGP 时会被当成本地始发路由，**AS_Path 从空开始**（BGP 表显示 `Imported route`、`AS-path Nil`、`local`），原本来自 AS 65002 的防环信息被洗掉，本地路由还可能压过真正的 eBGP 路由。

华为路由表里 Pre（Preference，优先级）**数值越小越优先**，OSPF 外部 150 比 BGP 255 更优：

| 路由来源 | 默认 Pre | 备注 |
|---|---|---|
| 直连 | 0 | 最优先 |
| OSPF 内部 | 10 | |
| IS-IS | 15 | |
| 静态路由 | 60 | |
| RIP | 100 | |
| OSPF 外部 | 150 | 可用 `preference ase` 修改 |
| BGP | 255 | 可用 `preference` 修改 |

### 5.3 用 tag 解决

思路：**给「从 BGP 重分发进 OSPF」的路由打 tag；在「从 OSPF 重分发进 BGP」时拒绝带这个 tag 的路由**。同一 AS 内的多台 ASBR 使用同一个 tag 值（例如 100），表示「这条 OSPF 外部路由最初来自 BGP」，既能挡住另一台 ASBR 把路由导回 BGP，也能挡住自己把自己的 BGP→OSPF 结果再导回 BGP。

| 设备 | 方向 | route-policy 动作 | 引用位置 |
|---|---|---|---|
| R1 | BGP → OSPF | `permit node 10`，`apply tag 100` | `ospf 1` 下 `import-route bgp route-policy BGP-TO-OSPF` |
| R1 | OSPF → BGP | `deny node 10` 匹配 `if-match tag 100`；`permit node 20` 兜底 | `bgp 65001` 下 `import-route ospf 1 route-policy OSPF-TO-BGP` |
| R2 | BGP → OSPF | `permit node 10`，`apply tag 100` | 同 R1 |
| R2 | OSPF → BGP | `deny node 10` 匹配 `if-match tag 100`；`permit node 20` 兜底 | 同 R1 |

三个容易写错的点：

- **兜底 permit 不能省**：OSPF→BGP 若只有 `deny tag 100` 一个 node，所有 OSPF 内部路由也会因「全不匹配默认拒绝」而进不了 BGP，R3 将学不到企业内网路由；
- **node 顺序不能反**：不带 if-match 的 `permit node 20` 匹配所有路由，放在 deny node 10 前面会把带 tag 的路由也放行；
- **tag 只是记号，不参与选路**：打完 tag 后 R2 路由表里仍有来自 R1 的 OSPF 外部路由（Pre 150），而 eBGP 路由是 Pre 255，所以**仍然会绕道**。完整解法是「tag 防回灌 + 调优先级」：在所有 ASBR 的 BGP 视图下把 BGP 优先级降到 150 以下（如 `preference 100 100 100`），让 BGP 压过 OSPF 外部路由；100 仍大于 OSPF 内部的 10，不会抢走内网路由。也可以改 `preference ase`，但上限 255 与 BGP 默认值相同、比较不直观，工程上更常用调低 BGP 优先级或只做单点双向重分发。

### 5.4 重分发与 Type 1 / Type 2

重分发的命令模板：

```
ospf 1
 import-route bgp cost 10 type 1 route-policy BGP-TO-OSPF
bgp 65001
 import-route ospf 1 route-policy OSPF-TO-BGP
```

OSPF 的 `import-route` 支持 `cost`（外部度量，默认 1）和 `type 1 | type 2`（外部路由类型，默认 `type 2`），`route-policy` 可过滤并改属性（如 `apply tag`）。BGP 的 `import-route ospf 1` 同样支持 `route-policy`。

| 对比项 | Type 1（E1） | Type 2（E2） |
|---|---|---|
| 是否默认 | 否 | **是**，不写 type 就是 E2 |
| 度量计算 | 外部 cost + 本机到 ASBR 的内部 cost | 只看外部 cost；相同时再比到 ASBR 的内部 cost |
| 选路特点 | 内部距离越远越不优，偏好离自己近的 ASBR；同前缀 E1 优先于 E2 | 各 ASBR 默认外部 cost 都是 1，对称拓扑里内部 cost 也可能相同，容易等价多路径 |
| 典型用途 | 多出口、希望流量从最近的 ASBR 进出 | 希望流量优先走外部度量小的出口 |

多出口时如果两台 ASBR 都用默认 E2、默认 cost 1，内部 cost 又相同，就会出现 ECMP（Equal-Cost Multipath，等价多路径），部分流量可能绕到较远的出口；改成 `type 1` 后内部 cost 参与比较，离得近的 ASBR 胜出，这就是生产网双出口常设 Type 1 的原因。

### 5.5 BGP 聚合：summary、detail-suppressed 与 NULL0

| 配置 | 对邻居通告什么 | 本地路由表 |
|---|---|---|
| `aggregate 203.0.113.0 24` | 汇总 + 明细都发 | 明细照常转发，另生成指向 NULL0 的汇总黑洞路由 |
| `aggregate 203.0.113.0 24 detail-suppressed` | 只发汇总，抑制所有被覆盖的明细发布 | 明细仍在 BGP 表用于转发，同样生成 NULL0 汇总黑洞路由 |

```
bgp 65002
 aggregate 203.0.113.0 24 detail-suppressed
```

关键点：

- **聚合的前提**：BGP 表中至少有一条落在 `203.0.113.0/24` 内的明细（这里是 `203.0.113.1/32`），否则不会生成汇总；
- **detail-suppressed 抑制的是「向邻居发布明细」**，不是删除本地明细，也不影响本地转发；不写它，邻居会同时收到 `/24` 和 `/32`；
- **NULL0 黑洞路由防环**：汇总覆盖整个 `203.0.113.0/24`，但本地可能只有 `203.0.113.1/32`。别人把发往 `203.0.113.99` 的包送过来时，指向 NULL0 的汇总黑洞路由把这类没有具体明细的报文直接丢弃，避免在设备间来回打转；
- **多台边界都要配**：两台设备对外发布同一网段时，两台都要配聚合和 `detail-suppressed`，否则一台发汇总、另一台仍发明细；
- 可选参数 `suppress-policy`、`attribute-policy`、`as-set`（保留 AS 集合防环）属于 ★ 了解。

## 6. 实验：双点双向重分发 + tag 防环 + PBR / MQC + BGP 聚合

### 6.1 拓扑与地址规划

```
             R3（AS 65002，引入 203.0.113.0/24）
            / GE0/0/0 10.0.13.3/24        GE0/0/1 10.0.24.3/24
           /                              \
  10.0.13.0/24                       10.0.24.0/24
         /                                  \
   R1（AS 65001）── GE0/0/1 10.0.12.1/24 ── 10.0.12.2/24 GE0/0/1 ── R2（AS 65001）
   GE0/0/0 10.0.1.1/24（LAN，PC1 10.0.1.10）      GE0/0/0 10.0.2.1/24（LAN，PC2 10.0.2.10）
```

| 设备 | 接口 | 地址/掩码 | 协议角色 |
|---|---|---|---|
| PC1 | — | 10.0.1.10/24，网关 10.0.1.1 | 财务部测试终端 |
| PC2 | — | 10.0.2.10/24，网关 10.0.2.1 | 研发部测试终端 |
| R1 | GE0/0/0 | 10.0.1.1/24 | 内网 LAN，OSPF Area 0 |
| R1 | GE0/0/1 | 10.0.12.1/24 | 与 R2 跑 OSPF |
| R1 | GE0/0/2 | 10.0.13.1/24 | 与 R3 建 eBGP |
| R2 | GE0/0/0 | 10.0.2.1/24 | 内网 LAN，OSPF Area 0 |
| R2 | GE0/0/1 | 10.0.12.2/24 | 与 R1 跑 OSPF |
| R2 | GE0/0/2 | 10.0.24.2/24 | 与 R3 建 eBGP |
| R3 | GE0/0/0 | 10.0.13.3/24 | eBGP 对 R1 |
| R3 | GE0/0/1 | 10.0.24.3/24 | eBGP 对 R2 |
| R3 | LoopBack0 | 203.0.113.1/32 | 外部路由来源 |

接口简写 `GE0/0/0` 即 `GigabitEthernet0/0/0`。财务部 PC1 和研发部 PC2 都要访问运营商侧的业务地址 `203.0.113.1`；管理员希望两台边界都能正常路由，并能用策略让指定部门的流量走指定出口。

### 6.2 命令对照表

| 简写 / 命令 | 完整命令 | 作用 |
|---|---|---|
| `route-policy NAME permit node 10` | 同左 | 创建或进入 route-policy 的一个 node |
| `if-match ip-prefix NAME` / `if-match tag N` / `if-match acl N` | 同左 | 在 route-policy 中匹配路由条件 |
| `apply tag N` / `apply local-preference N` | 同左 | 修改路由属性（只在 permit node 生效） |
| `import-route bgp route-policy NAME` / `import-route ospf 1 route-policy NAME` | 同左 | 重分发时引用 route-policy |
| `filter-policy ip-prefix NAME import/export` | 同左 | 路由协议视图下对路由做过滤 |
| `preference 100 100 100` | 同左 | BGP 视图下设置外部 / 内部 / 本地路由优先级 |
| `aggregate 203.0.113.0 24 detail-suppressed` | 同左 | BGP 视图下聚合路由并抑制明细发布 |
| `policy-based-route NAME permit node 10` / `apply ip-address next-hop X` / `ip policy-based-route NAME` | 同左 | PBR 策略、下一跳与接口应用（部分版本接口不支持） |
| `traffic classifier` / `traffic behavior` / `traffic policy`、`redirect ip-nexthop X`、`traffic-policy NAME inbound` | 同左 | MQC 三件套、重定向动作与接口应用 |
| `display ospf lsdb ase` / `reset bgp all` | 同左 | 查看五类 LSA 与 Tag；重置 BGP 让策略重新生效 |

`sys`、`int g0/0/x`、`ip add`、`dis`、`q`、`undo` 等高频命令不再列出。

### 6.3 第 1 步：基础配置与重分发（先复现问题）

**R1：**

```
system-view
sysname R1
interface GigabitEthernet0/0/0
 ip address 10.0.1.1 24
interface GigabitEthernet0/0/1
 ip address 10.0.12.1 24
interface GigabitEthernet0/0/2
 ip address 10.0.13.1 24
quit
ospf 1 router-id 1.1.1.1
 import-route bgp
 area 0
  network 10.0.1.0 0.0.0.255
  network 10.0.12.0 0.0.0.255
 quit
quit
bgp 65001
 router-id 1.1.1.1
 peer 10.0.13.3 as-number 65002
 import-route ospf 1
quit
```

**R2：**

```
system-view
sysname R2
interface GigabitEthernet0/0/0
 ip address 10.0.2.1 24
interface GigabitEthernet0/0/1
 ip address 10.0.12.2 24
interface GigabitEthernet0/0/2
 ip address 10.0.24.2 24
quit
ospf 1 router-id 2.2.2.2
 import-route bgp
 area 0
  network 10.0.2.0 0.0.0.255
  network 10.0.12.0 0.0.0.255
 quit
quit
bgp 65001
 router-id 2.2.2.2
 peer 10.0.24.3 as-number 65002
 import-route ospf 1
quit
```

**R3：**

```
system-view
sysname R3
interface GigabitEthernet0/0/0
 ip address 10.0.13.3 24
interface GigabitEthernet0/0/1
 ip address 10.0.24.3 24
interface LoopBack0
 ip address 203.0.113.1 32
quit
bgp 65002
 router-id 3.3.3.3
 peer 10.0.13.1 as-number 65001
 peer 10.0.24.2 as-number 65001
 network 203.0.113.1 255.255.255.255
quit
```

上面三台设备的配置在做什么：

- R1、R2 的 OSPF `network` 只宣告内网 LAN 和 R1–R2 互联链路，**不能把 eBGP 链路 10.0.13.0/24、10.0.24.0/24 宣告进 OSPF**，否则 R1 和 R3 会跨 AS 建 OSPF 邻居，两个 AS 的内部路由连成一片，BGP 就失去意义；
- OSPF 视图的 `import-route bgp` 与 BGP 视图的 `import-route ospf 1` 就是双点双向重分发；R3 用 `network 203.0.113.1 255.255.255.255` 把 LoopBack0 的 `/32` 精确发布进 BGP。

配完检查邻居与表项：

```
display ospf peer brief
display bgp peer
display ip routing-table 203.0.113.1
display ospf lsdb ase
display bgp routing-table 203.0.113.1
```

预期现象：

- `display ospf peer brief`：R1 只有 10.0.12.2、R2 只有 10.0.12.1 一个 Full 邻居；若出现 10.0.13.3 或 10.0.24.3，说明 eBGP 链路被误宣告进 OSPF，进 `ospf 1 → area 0` 用 `undo network` 删掉；
- `display bgp peer`：R1 与 10.0.13.3、R2 与 10.0.24.3 都是 `Established`；
- R2 上 `display ip routing-table 203.0.113.1`：下一跳 10.0.12.1（绕道 R1），协议 `O_ASE`、Pre 150，而自己有直连 R3 的 eBGP 路由（Pre 255）；`display ospf lsdb ase` 能看到多条五类 LSA，Tag 列为空；
- `display bgp routing-table 203.0.113.1`：除 eBGP 路由外还有 `Imported route`、`AS-path Nil`、`local` 的本地路由——OSPF→BGP 重分发洗掉了 AS_Path；两台 ASBR 互相把对方引入的外部路由当候选时，轻则绕路，重则来回转发直到 TTL 耗尽。

### 6.4 第 2 步：用 tag 防回灌

在 R1、R2 上都使用 tag 100：BGP → OSPF 时打 tag 100，OSPF → BGP 时拒绝 tag 100，再用一个不带 if-match 的 permit node 放行其余 OSPF 路由。

**R1（R2 完全相同）：**

```
system-view
route-policy BGP-TO-OSPF permit node 10
 apply tag 100
quit
route-policy OSPF-TO-BGP deny node 10
 if-match tag 100
quit
route-policy OSPF-TO-BGP permit node 20
quit
ospf 1
 import-route bgp route-policy BGP-TO-OSPF
quit
bgp 65001
 import-route ospf 1 route-policy OSPF-TO-BGP
quit
```

**R2（与 R1 相同）：**

```
system-view
route-policy BGP-TO-OSPF permit node 10
 apply tag 100
quit
route-policy OSPF-TO-BGP deny node 10
 if-match tag 100
quit
route-policy OSPF-TO-BGP permit node 20
quit
ospf 1
 import-route bgp route-policy BGP-TO-OSPF
quit
bgp 65001
 import-route ospf 1 route-policy OSPF-TO-BGP
quit
```

这段在做什么、哪些地方容易错：

- `BGP-TO-OSPF` 的 node 10 没有 if-match，匹配所有 BGP 路由并 `apply tag 100`；重新执行 `import-route bgp route-policy ...` 会覆盖原来的 `import-route bgp`；
- `OSPF-TO-BGP` 的 node 10 拒绝带 tag 100 的路由，node 20 不带 if-match、放行其余路由；没有 node 20 的话，所有 OSPF 内部路由都会默认拒绝、进不了 BGP；
- 两台 ASBR 共用 tag 100，既挡住对方回灌，也挡住自己把自己的 BGP→OSPF 结果导回 BGP；`import-route bgp` 会把 BGP 表所有路由引入 OSPF，LSDB 里除 `203.0.113.1` 外还会有带 tag 的内部网段五类 LSA，这是简化配置的正常现象。

让策略生效可在用户视图执行 `reset bgp all`，必要时 `reset ospf process` 重新生成 LSA（会短暂中断邻居）。验证：

```
display ospf lsdb ase
display bgp routing-table 203.0.113.1
```

预期：五类 LSA 的 Tag 列为 100；R2 的 BGP 表里 `AS-path Nil` 的 `Imported route` 消失，只剩来自 10.0.24.3、AS_PATH 为 65002 的 eBGP 路由；R3 不再收到回灌的 203 路由。但 R2 路由表里 203.0.113.1/32 仍是 O_ASE（Pre 150）优先，下一步解决。

### 6.5 第 3 步：消除次优（调整 BGP 优先级）

在 R1、R2 的 BGP 视图下把 BGP 路由优先级调低：

**R1：**

```
system-view
bgp 65001
 preference 100 100 100
quit
```

**R2：**

```
system-view
bgp 65001
 preference 100 100 100
quit
```

三个数字依次对应 eBGP、iBGP（Internal BGP，内部边界网关协议）和本地引入路由的优先级（具体顺序以设备 `?` 提示为准）。为什么是 100：BGP 默认 255 比 OSPF 外部路由的 150 差，ASBR 会优选绕道的 O_ASE；调到 100 后 BGP（100）优于 OSPF 外部（150），同时仍差于 OSPF 内部（10），不会抢走企业内网路由。两台 ASBR 都要改，否则只有一台恢复正常。也可以调高 OSPF 外部优先级（`preference ase`），但上限 255 与 BGP 默认值相同、比较不直观，不如调低 BGP 优先级清晰。

```
display ip routing-table 203.0.113.1
display ospf routing-table
```

预期：R1 的 203.0.113.1/32 变为 `EBGP`、Pre 100、下一跳 10.0.13.3；R2 变为 `EBGP`、Pre 100、下一跳 10.0.24.3；PC1、PC2 上 `tracert 203.0.113.1` 都是「本机网关 → 直连的 R3 接口 → 203.0.113.1」，不再绕另一台 ASBR。

### 6.6 第 4 步：PBR 按源地址强制分流

在 R1 上配置 PBR：让财务部 PC1（10.0.1.10）访问 203.0.113.1 的流量强制走 R2（下一跳 10.0.12.2），即使 R1 的路由表把它指向 R3（10.0.13.3）。

**R1：**

```
system-view
acl number 3000
 rule 5 permit ip source 10.0.1.10 0 destination 203.0.113.1 0
quit
policy-based-route PBR permit node 10
 if-match acl 3000
 apply ip-address next-hop 10.0.12.2
quit
interface GigabitEthernet0/0/0
 ip policy-based-route PBR
quit
```

这段在做什么：

- ACL 3000 是高级 ACL，`source 10.0.1.10 0` 只匹配源 IP 精确为 10.0.1.10 的报文（`0` 是通配符，每一位都必须匹配；匹配整个网段写 `0.0.0.255`），`destination 203.0.113.1 0` 限定目的地址；
- `policy-based-route PBR permit node 10` 定义策略，`if-match acl 3000` 选中财务部 PC，`apply ip-address next-hop 10.0.12.2` 指定下一跳为 R2；接口 `ip policy-based-route PBR` 把策略挂在 GE0/0/0 入方向，只处理命中 ACL 的报文。**部分 VRP 版本或模拟器接口视图没有这条命令**（用 `ip ?` 确认），此时改用 6.7 的 MQC redirect。

验证：配置前后在 PC1 上 `tracert 203.0.113.1`。配置前是 `10.0.1.1 → 10.0.13.3 → 203.0.113.1`；配置后变成 `10.0.1.1 → 10.0.12.2（R2） → 10.0.24.3（R3） → 203.0.113.1`，而 R1 上 `display ip routing-table 203.0.113.1` 依然显示 EBGP、下一跳 10.0.13.3——**路由表说一套，转发做一套**。PBR 只在转发面生效，路由表、BGP 表都不变。

### 6.7 第 5 步：MQC redirect 实现同样的重定向

在 R2 上做另一个方向的重定向：让研发部 PC2（10.0.2.10）访问 203.0.113.1 的流量不走直连的 R3，而是强制绕到 R1（下一跳 10.0.12.1）。这样即使设备不支持接口 PBR，也能用 MQC 完成流量改道。

**R2：**

```
system-view
acl number 3000
 rule 5 permit ip source 10.0.2.10 0 destination 203.0.113.1 0
quit
traffic classifier PC2-TO-EXT operator or
 if-match acl 3000
quit
traffic behavior REDIRECT-R1
 redirect ip-nexthop 10.0.12.1
quit
traffic policy PC2-TO-EXT
 classifier PC2-TO-EXT behavior REDIRECT-R1
quit
interface GigabitEthernet0/0/0
 traffic-policy PC2-TO-EXT inbound
quit
```

逐行理解 MQC 三件套：

- `traffic classifier` 定义「处理哪些报文」，`operator or` 表示多条 `if-match` 之间是「或」，这里用 `if-match acl 3000` 匹配 PC2 发往 203.0.113.1 的报文；
- `traffic behavior` 定义「匹配后做什么」，`redirect ip-nexthop 10.0.12.1` 把报文重定向到 R1，而不是按路由表下一跳转发；
- `traffic policy` 把分类和行为绑定，接口 GE0/0/0 入方向 `traffic-policy ... inbound` 应用，只影响从 LAN 进入 R2 的报文。

验证：配置前 PC2 `tracert 203.0.113.1` 是 `10.0.2.1 → 10.0.24.3 → 203.0.113.1`；配置后变成 `10.0.2.1 → 10.0.12.1（R1） → 10.0.13.3（R3） → 203.0.113.1`。R2 路由表里 203.0.113.1/32 仍是 EBGP、下一跳 10.0.24.3；PC1 不命中 ACL 3000，路径不受影响。查看匹配计数可用设备支持的流策略统计命令（版本差异大，用 `?` 查询）。

故障观察：在 R2 的 GE0/0/1 下 `shutdown` 让 10.0.12.1 不可达，再 `display ip routing-table 203.0.113.1`：表里仍有 `EBGP`、下一跳 10.0.24.3（GE0/0/2 没断），但 PC2 已 ping 不通 203.0.113.1——命中 MQC redirect 的报文被送往不可达的 10.0.12.1 后丢弃，**不会自动回退去查路由表**。验证完 `undo shutdown` 恢复并等 OSPF 邻居 Full。PBR 常见版本也有类似行为；这说明转发层重定向必须考虑下一跳可用性，生产网常配合 NQA（Network Quality Analyzer，网络质量分析器）探测联动主备策略。

### 6.8 第 6 步：BGP 聚合 detail-suppressed 与 NULL0

最后在运营商 R3 上把 `203.0.113.1/32` 聚合为 `203.0.113.0/24` 对外发布，隐藏主机明细。

**R3：**

```
system-view
bgp 65002
 aggregate 203.0.113.0 24 detail-suppressed
quit
```

验证：

```
display bgp routing-table
display ip routing-table 203.0.113.0
```

预期现象：

- R1、R2 上 `display bgp routing-table 203.0.113.0` 能看到 `/24` 汇总路由，AS_PATH 为 65002，下一跳分别是 10.0.13.3 / 10.0.24.3；原先的 `/32` 明细不再由 R3 通告；
- R1、R2 上 `display ip routing-table 203.0.113.1` 匹配到 `203.0.113.0/24`（唯一存在的 /24），下一跳仍指向 R3，`ping 203.0.113.1` 依然能通；
- R3 上 `display ip routing-table 203.0.113.0` 能看到指向 NULL0 的汇总黑洞路由（不同版本字段略有差异）；发往未分配地址（如 203.0.113.99）的报文在 R3 被丢弃，不会绕回 R1/R2；
- 对比实验：R3 上 `undo aggregate 203.0.113.0 24`，再执行不带 `detail-suppressed` 的 `aggregate 203.0.113.0 24`，等 R1 更新后会同时看到 `/24` 和 `/32`；最后重新加回 `detail-suppressed` 恢复。

### 6.9 验证清单与排错

| 现象 | 可能原因 | 检查命令 | 处理 |
|---|---|---|---|
| OSPF 邻居里出现 10.0.13.3 或 10.0.24.3 | eBGP 链路被误 `network` 进 OSPF，跨 AS 建邻 | `display ospf peer brief` | `ospf 1 → area 0` 下 `undo network ...` |
| ASBR 上外部路由仍是 O_ASE 绕道 | BGP 优先级 255 比 OSPF 外部 150 差 | `display ip routing-table 203.0.113.1` | 两台 ASBR 的 BGP 视图都配 `preference 100 100 100` |
| BGP 表又出现 `Imported route`、`AS-path Nil` | 重新执行过不带 route-policy 的 `import-route ospf 1`，或 tag 策略没配全 | `display ospf lsdb ase`、`display bgp routing-table` | 检查 BGP→OSPF 有 `apply tag 100`、OSPF→BGP 先 `deny tag 100` |
| 配了 route-policy 后 OSPF 路由全进不了 BGP | 缺少兜底 permit node，默认拒绝全部 | `display current-configuration` | 增加不带 if-match 的 `permit node 20` |
| PBR / MQC 不生效 | ACL 通配符写错、策略挂在错误接口或方向、classifier 没被 policy 引用 | `display current-configuration interface`、流策略统计、`tracert` | 挂在 LAN 接口 inbound；核对通配符与绑定关系 |
| 重定向下一跳断开后业务全断，但路由表仍有路由 | 命中 redirect / PBR 的报文被送往不可达下一跳后丢弃，不回退路由表 | `display ip routing-table`、接口状态 | 转发层覆盖的正常风险；用 NQA 探测联动备份策略 |
| 聚合后对端仍看到 `/32` 明细 | 未配 `detail-suppressed`，或只在一台边界设备配了聚合 | 对端 `display bgp routing-table` | 加 `detail-suppressed`，多台对外边界都配 |

## 7. 考点与必背

| 等级 | 要掌握的内容 |
|---|---|
| **★★★ 必须背** | filter-policy 只能过滤不能改属性；route-policy 能匹配（if-match）又能修改（apply）；ACL、ip-prefix、route-policy、filter-policy 四者分工；ip-prefix 的 greater-equal / less-equal 是前缀长度范围，不写范围时掩码长度必须等于所写长度，index 小先走、末尾隐含 deny；route-policy node 之间是「或」、node 内 if-match 是「与」、按编号从小到大、先命中先停、全不匹配默认拒绝，无 if-match 匹配所有；OSPF 的 filter-policy import 只影响本机路由表不影响 LSDB，export 才影响本地 Type 5 LSA；OSPF 外部 Pre 150 优于 BGP 255 导致次优；tag 防环（BGP→OSPF 打 tag、OSPF→BGP 拒绝 tag、配兜底 permit）；Type 1 加内部 cost、Type 2 只看外部 cost 且为默认；PBR / MQC 改转发不改路由表；BGP 聚合 `detail-suppressed` 抑制明细发布并生成本地 NULL0 黑洞路由 |
| **★★ 会用** | 用 ip-prefix 判断路由是否匹配；写带兜底 permit 的 route-policy；`apply tag` / `if-match tag`；`preference 100 100 100`；`import-route bgp cost 10 type 1 route-policy ...`；filter-policy 的 import/export 方向及 OSPF/BGP 差异；PBR 配置（`policy-based-route`、`if-match acl`、`apply ip-address next-hop`、接口 `ip policy-based-route`）；MQC 三件套与 `redirect ip-nexthop`；BGP `aggregate ... detail-suppressed` 与 `display bgp routing-table` |
| **★ 了解** | CIDR 与 BGP 聚合历史；community-list、as-path-filter 正则；BGP 聚合的 `suppress-policy`、`attribute-policy`、`as-set`；双点双向的其他解法（单点重分发、调优先级、route-policy 过滤） |

### 7.1 记忆口诀

- **「filter 只挡不改，route 能挡能改；PBR / MQC 改道不改表」**：过滤策略、路由策略、策略路由三组工具的区别。
- **「前缀要匹配，长度落范围；index 小先走，末尾全拒绝」**：ip-prefix 的匹配规则，greater-equal / less-equal 管的是掩码长度。
- **「node 之间或，if-match 之间与；命中即停，不中全拒；记得兜底」**：route-policy 的匹配顺序与默认拒绝。
- **「OSPF 外部 150 压 BGP 255；去时打 tag，回时拒 tag」**：双点双向次优的根因与防环口诀。
- **「Type 1 加内部，Type 2 只看外；聚合 detail-suppressed，本地黑洞 NULL0」**：外部路由度量类型与 BGP 聚合的两个配套点。

:::exam 考试速记
ip-prefix 题先看有没有写 greater-equal / less-equal：没写就只匹配掩码长度等于所写长度的那条，写了要落在范围里；范围管的是掩码位数不是地址范围。route-policy 题按 node 顺序模拟，node 内所有 if-match 都满足才命中，命中 deny 直接拒绝，全不中默认拒绝；if-match acl 的 deny 只是不匹配。filter-policy 与 route-policy 抓「能不能改属性」，OSPF 的 import/export 抓「import 不动 LSDB、export 动本地 Type 5 LSA」。双点双向题记住「OSPF 外部 150 < BGP 255 → 次优」，解法是 tag 防环（打 tag + 拒 tag + 兜底 permit）加调低 BGP 优先级或单点重分发。外部路由题分清 Type 1 加内部 cost、Type 2 只看外部 cost。PBR / MQC 改转发不改路由表，下一跳不可达通常丢弃不回退。BGP 聚合记住 `detail-suppressed` 抑制明细发布、本地生成 NULL0 黑洞路由，有明细才会生成汇总。
:::

### 7.2 高频易错点清单

| <span class="mark-bad">常见误解</span> | <span class="mark-good">正确理解</span> |
|---|---|
| filter-policy 可以修改 Local_Pref 或 MED | filter-policy 只能过滤，不能改属性；改属性要用 route-policy |
| OSPF 的 `filter-policy import` 会把 LSA 从 LSDB 删掉，`export` 和 `import` 效果差不多 | import 只影响本地路由表，LSDB 不变，邻居照样能学到；export 才作用于本地 ASBR 产生的 Type 5 LSA |
| ip-prefix 不写 less-equal 也能匹配子网；greater-equal / less-equal 限制的是地址范围 | 不写范围时只匹配掩码长度等于所写长度的路由；greater-equal / less-equal 限制的是掩码长度（前缀长度） |
| route-policy 的多个 node 是「与」的关系，所有 node 都不匹配时默认放行 | node 之间是「或」，同一 node 内的多个 if-match 才是「与」；所有 node 都不匹配默认拒绝，通常需要不带 if-match 的兜底 permit |
| `if-match acl` 里命中 ACL 的 deny 规则会直接拒绝路由 | ACL 的 deny 只表示不满足该 if-match 条件，会继续匹配后面的 node；要拒绝路由需使用 deny node |
| 双点双向重分发里 OSPF 外部路由优先级比 BGP 低 | OSPF 外部路由 Pre 150，BGP 255，数值小的更优，所以 OSPF 外部路由胜出；打 tag 也挡不住本机的 O_ASE 优选，还要调低 BGP 优先级 |
| tag 会参与选路，打了 tag 就解决了全部问题 | tag 不参与选路，只作为策略匹配的记号用于防回灌；次优要靠调整 BGP 优先级或单点重分发解决 |
| PBR / MQC 改路由表；下一跳不可达会自动回退查路由表 | 两者只改数据包转发路径，不改路由表；下一跳不可达时命中策略的流量通常被丢弃，不回退 |
| BGP 聚合加 `detail-suppressed` 会删除本地明细，NULL0 多此一举 | `detail-suppressed` 只抑制向邻居发布明细，本地明细仍用于转发；NULL0 接住汇总网段里未分配的地址，防止环路 |

## 8. 自测题（3 题） {#quiz}

**1.【单选】** 在 R1 上配置了如下前缀列表：

```
ip ip-prefix TEST index 10 permit 172.16.0.0 16 greater-equal 24 less-equal 26
```

下列路由中，能被这条前缀列表匹配的是：

A. `172.16.0.0/16`  
B. `172.16.8.0/23`  
C. `172.17.4.0/24`  
D. `172.16.12.0/25`

**2.【单选】** 关于 filter-policy 与 route-policy，下列说法正确的是：

A. filter-policy 可以修改路由的 Local_Pref，route-policy 只能过滤  
B. route-policy 既能匹配过滤又能修改属性，filter-policy 只能过滤不能改属性  
C. 两者都只能作用在 BGP 邻居的入方向  
D. OSPF 的 `filter-policy import` 会把被过滤的 LSA 从 LSDB 中删除

**3.【多选】** 关于双点双向重分发与 PBR，下列说法正确的有：

A. OSPF 外部路由的默认优先级为 150，BGP 默认优先级为 255，所以双点双向重分发时可能优选绕道的 OSPF 外部路由  
B. 从 BGP 重分发进 OSPF 时用 `apply tag` 打 tag，在 OSPF 重分发回 BGP 时用 `if-match tag` 拒绝，可以防止路由回灌  
C. PBR 可以按源地址匹配数据包并指定下一跳，但不改变路由表  
D. MQC 的 `redirect` 和 PBR 都会修改路由表，所以配置后路由表会变化

## 自测题答案与解析 {#quiz-answers}

**1. 答案：D。** 该 ip-prefix 要求前 16 位匹配 172.16.0.0，且掩码长度在 24～26 之间。172.16.12.0/25 前缀匹配且长度 25 在范围内，D 正确。A 的掩码长度 16 不在范围；B 的 23 不在范围；C 的前 16 位是 172.17，不匹配。

**2. 答案：B。** route-policy 既能 if-match 过滤又能 apply 改属性；filter-policy 只能过滤，B 正确。A 说反；C 错在两者都可以用于多种方向和多种协议；D 错在 OSPF 的 filter-policy import 只影响本地路由表，不删 LSDB 中的 LSA。

**3. 答案：A、B、C。** A 正确：150 < 255，OSPF 外部路由更优，双点双向重分发可能绕道；B 正确：打 tag + 反向拒绝 tag 是防回灌的经典做法，还需要注意配置兜底 permit 并调低 BGP 优先级消除次优；C 正确：PBR 按数据包转发、不改路由表；D 错误：MQC 的 redirect 和 PBR 都是转发层面的重定向，不修改路由表。

---

**下一章预告**：Day 20 讲 BGP 综合实验：把默认路由、NAT（Network Address Translation，网络地址转换）、ACL 过滤、BGP 聚合和出口过滤放进同一张企业网里，观察它们如何互相影响——比如给内网过滤了对方明细、但只要还存在 0.0.0.0/0，最长匹配照样把流量兜走；出口过滤私网后外网学不到私网路由，但内网经 NAT 仍能出网。今天先把 ip-prefix 匹配、route-policy 顺序、tag 防环、Type 1/Type 2 和 PBR / MQC 的区别记牢。
