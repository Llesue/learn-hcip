# Day 25 · IPv6 进阶 {#day-25}

<p class="chapter-sub">NDP = Neighbor Discovery Protocol（邻居发现协议）<br/>SLAAC = Stateless Address Autoconfiguration（无状态地址自动配置）<br/>DAD = Duplicate Address Detection（重复地址检测）<br/>EUI-64 = Extended Unique Identifier 64-bit（64 位扩展唯一标识符）<br/>OSPFv2 = Open Shortest Path First version 2（开放最短路径优先第 2 版）<br/>OSPFv3 = Open Shortest Path First version 3（开放最短路径优先第 3 版）<br/>BGP4+ = Border Gateway Protocol for IPv6（支持 IPv6 的边界网关协议）<br/>GRE = Generic Routing Encapsulation（通用路由封装）</p>

:::key 一句话记住
IPv6（Internet Protocol version 6，互联网协议第 6 版）不只是「地址变长了」：它取消了广播，用 NDP 的四种 ICMPv6（Internet Control Message Protocol for IPv6，IPv6 版互联网控制报文协议）报文替代 ARP（Address Resolution Protocol，地址解析协议）和路由器发现，让终端用 SLAAC 从路由器通告里拿 /64 前缀自动拼出全球单播地址，再用 DAD 查重；路由协议跟着升级——OSPFv3 基于链路建邻居、Router ID（路由器标识）仍是 32 位 IPv4（Internet Protocol version 4，互联网协议第 4 版）格式、用新增的链路状态通告携带前缀；BGP4+ 用 MP-BGP（Multiprotocol Border Gateway Protocol，多协议边界网关协议）的可达属性携带 IPv6 下一跳；过渡主要靠双栈和 GRE 隧道。
:::

:::note 范围提示
Day 25 承接 Day 6 的 IPv6 地址写法，是 H12-821（Core，核心方向）IPv6 部分的完整展开。考试重点：地址类型与前缀、EUI-64、NDP 四种报文、DAD、SLAAC 与路由器通告标志、OSPFv3 与 OSPFv2 的差异、BGP4+ 下一跳规则、双栈与隧道。今天内容和 OSPF（Open Shortest Path First，开放最短路径优先，Day 8）、BGP（Border Gateway Protocol，边界网关协议，Day 15）强相关，对照 OSPFv2 更轻松。
:::

## 0. 今天要解决什么问题

运营商的城域网已升级到 IPv6，给远航贸易总部批了 `2001:db8:1::/48` 地址块，要求总部内网和出口支持 IPv6，同时保持与旧 IPv4 网络互通。管理员面临的问题：

- 总部有几百台终端，不可能逐台手工配 IPv6 地址、网关——**终端怎么自动拿到地址和默认网关**？
- IPv6 没有 ARP，那**主机怎么知道网关的 MAC（Media Access Control，介质访问控制）地址**？
- 内部跑 OSPF，IPv6 版本和原来有什么不一样？和运营商 A（AS = Autonomous System，自治系统，编号 65002）之间跑 BGP，BGP 怎么携带 IPv6 路由？
- 有些老设备和旧链路只支持 IPv4，怎么让它们也能承载 IPv6 业务？

今天把 IPv6 的地址类型、EUI-64、NDP、SLAAC、OSPFv3、BGP4+ 和过渡技术一次讲清楚。

## 1. 来历：IPv6 的标准化之路

IPv4 地址枯竭的讨论在 90 年代初就开始了。1992 年 IETF（Internet Engineering Task Force，互联网工程任务组）启动 IPng（IP Next Generation，下一代互联网协议；IP = Internet Protocol，互联网协议）计划，1995 年 RFC（Request for Comments，请求评议文档）1883 提出 IPv6 的第一个版本，1998 年 RFC 2460 成为标准，2017 年由 RFC 8200 取代，成为互联网标准。IPv6 的设计目标不只是「更多地址」，还包括简化首部（固定 40 字节、去掉校验和）、取消广播、内置自动配置（SLAAC）、更好的移动性和安全性。

配套协议也陆续定稿：ICMPv6（RFC 4443）、NDP（RFC 4861）、SLAAC（RFC 4862）、OSPFv3（RFC 5340，2008 年；RFC 8362 重构了 LSA（Link State Advertisement，链路状态通告））、BGP4+ 使用 MP-BGP 扩展（RFC 4760、RFC 2545）。中国从 2017 年起推进 IPv6 规模部署，运营商、数据中心和政务网络基本都已支持双栈。

## 2. 术语逐个讲

这一章术语多，按「地址类型 → 自动配置 → 路由与过渡」三组记，不要一口气硬背。

### 2.1 地址类型

:::term GUA | Global Unicast Address（全球单播地址）
可以在全球互联网上路由的单播地址，前缀 `2000::/3`（第一组以 2 或 3 开头），文档示例用 `2001:db8::/32`。结构是「64 位网络前缀 + 64 位接口标识（Interface ID）」，运营商通常给企业分 `/48`、`/56`，企业再切成 `/64`；一个 `/48` 有 65536 个 `/64`。
:::

:::term LLA | Link-Local Address（链路本地地址）
前缀 `fe80::/10` 的地址，每个启用了 IPv6 的接口都会自动生成，接口标识通常由 EUI-64（Extended Unique Identifier 64-bit，64 位扩展唯一标识符）或随机方式生成。**只在本地链路有效，不能被路由器转发到其他链路**；OSPFv3 邻居、NDP 报文、下一跳都用链路本地地址；ping 链路本地地址时必须用 `-i` 指定出接口。
:::

:::term ULA | Unique Local Address（唯一本地地址）
前缀 `fc00::/7`（常用 `fd00::/8`）的私有地址，类似 IPv4 的 RFC 1918 私网地址：内部可自由使用，不能在公网路由。适合没申请到 GUA 或需要稳定内部地址的场景。
:::

:::term 组播与任播 | Multicast & Anycast（组播与任播）
IPv6 **取消了广播**，用组播替代：`ff00::/8` 是组播地址，常见的有 `ff02::1`（所有节点）、`ff02::2`（所有路由器）、`ff02::5`（所有 OSPFv3 路由器）、`ff02::6`（OSPFv3 指定路由器/备份指定路由器）、`ff02::1:ffXX:XXXX`（被请求节点组播地址，用于地址解析和 DAD）。**任播**（Anycast）是把同一个单播地址配在多台设备上，报文由路由交给最近的一台；它没有专门前缀。
:::

### 2.2 自动配置与解析

:::term NDP | Neighbor Discovery Protocol（邻居发现协议）
ICMPv6 承载的邻居发现协议，把 IPv4 里的地址解析、路由器发现、重定向和邻居不可达检测合并成一套机制。核心是四类报文，下面两张卡展开。
:::

:::term RS 与 RA | Router Solicitation & Router Advertisement（路由器请求与路由器通告）
RS（Router Solicitation，路由器请求，类型 133）由主机发往 `ff02::2`（所有路由器），开机或链路启用后立即请求 RA；RA（Router Advertisement，路由器通告，类型 134）由路由器周期性发往 `ff02::1`（所有节点）或单播回应 RS，携带前缀、A/M/O 标志、路由器生命周期、跳数限制和 MTU（Maximum Transmission Unit，最大传输单元）等参数。主机把 RA 源地址（路由器 LLA）当作默认网关。
:::

:::term NS 与 NA | Neighbor Solicitation & Neighbor Advertisement（邻居请求与邻居应答）
NS（Neighbor Solicitation，邻居请求，类型 135）用于解析邻居的链路层地址，也用于 DAD：源地址为本端地址或 `::`，目的地址是目标地址对应的被请求节点组播地址。NA（Neighbor Advertisement，邻居应答，类型 136）由目标设备返回自己的链路层地址；DAD 时如果收到 NA，说明地址已被占用。
:::

:::term SLAAC | Stateless Address Autoconfiguration（无状态地址自动配置）
终端不需要 DHCPv6（Dynamic Host Configuration Protocol for IPv6，IPv6 动态主机配置协议）服务器，靠 RA 自动配置地址：先有 LLA，再通过 RS/RA 拿到 `/64` 前缀和 A 标志，用前缀加接口标识拼出 GUA，DAD 通过后生效；服务器不记录主机租期，所以叫「无状态」。
:::

:::term DAD | Duplicate Address Detection（重复地址检测）
主机或接口在启用 IPv6 地址之前，先发 NS 做重复检测：源地址 `::`，目的地址为该地址对应的被请求节点组播地址；没收到 NA 说明地址唯一、可用，收到 NA 说明冲突、不可用。LLA、SLAAC 生成的 GUA 和手工地址默认都做 DAD。
:::

:::term EUI-64 | Extended Unique Identifier 64-bit（64 位扩展唯一标识符）
用 48 位 MAC（Media Access Control，介质访问控制）地址生成 64 位接口标识：在 MAC 第 3、4 字节之间插入 `FF:FE`，并把第一字节第 7 位（U/L 位，即 Universal/Local 全球/本地管理位，掩码 `0x02`）取反。例：`00:1A:2B:3C:4D:5E` → `021A:2BFF:FE3C:4D5E`。
:::

:::term DHCPv6 | Dynamic Host Configuration Protocol for IPv6（IPv6 动态主机配置协议）
DHCPv6 有状态（M=1）由服务器分配地址、DNS（Domain Name System，域名系统）等参数并记录租期；无状态（O=1）只分配 DNS 等参数，地址仍由 SLAAC 生成。家庭宽带前缀委派 PD（Prefix Delegation）也基于它。
:::

### 2.3 路由协议与过渡

:::term OSPFv3 | Open Shortest Path First version 3（开放最短路径优先第 3 版）
OSPF 的 IPv6 版本，协议号仍是 89，改为基于链路运行：邻居用 LLA 建立，一个接口可配多个 IPv6 地址、属于多个实例；Router ID 仍是 32 位 IPv4 格式，需手工配或借用 LoopBack 地址。Router-LSA/Network-LSA 只描述拓扑，前缀由 Link-LSA（0x0008）和 Intra-Area-Prefix-LSA（0x2009）携带；认证改用 IPsec（IP Security，IP 安全）。
:::

:::term BGP4+ | Border Gateway Protocol for IPv6（支持 IPv6 的边界网关协议）
用 MP-BGP 扩展承载 IPv6 单播路由：在 BGP 的 `ipv6-family unicast` 地址族下激活邻居、通告路由，Update 报文用 MP_REACH_NLRI（Multiprotocol Reachable Network Layer Reachability Information，多协议可达网络层可达信息）携带 IPv6 下一跳和前缀，用 MP_UNREACH_NLRI（Multiprotocol Unreachable Network Layer Reachability Information，多协议不可达网络层可达信息）撤销。eBGP（External Border Gateway Protocol，外部边界网关协议）默认把下一跳改成本端，iBGP（Internal Border Gateway Protocol，内部边界网关协议）默认不改，按需用 `next-hop-local`。
:::

:::term GRE | Generic Routing Encapsulation（通用路由封装）
把一种协议报文封装在另一种协议报文里的隧道技术：6 over 4 时外层是 IPv4（协议号 47）、里面是 IPv6，GRE 自身头部 4 字节，加上外层 IPv4 头 20 字节，共增加 24 字节开销。华为在 Tunnel 接口下用 `tunnel-protocol gre`、`source`、`destination` 指定两端 IPv4 地址，再配隧道 IPv6 地址。
:::

:::term 双栈与隧道 | Dual Stack & Tunneling（双栈与隧道）
过渡技术分两类：**双栈**让设备和接口同时运行 IPv4/IPv6 两套协议栈，互不封装，是最推荐的长期方案；**隧道**把 IPv6 报文封装进 IPv4 穿过旧网络。除手工 GRE 外，还有 6to4、ISATAP（Intra-Site Automatic Tunnel Addressing Protocol，站内自动隧道寻址协议）、NAT64（Network Address Translation 64，IPv6 与 IPv4 地址转换）等方案。
:::

## 3. 核心机制一：地址结构、EUI-64 与地址解析

### 3.1 128 位怎么分

IPv6 地址 128 位，写成 8 组、每组 4 位十六进制，组间用冒号分隔。简写规则三条：每组的前导零可以省略但至少留一位；连续的全零组可以用 `::` 代替，整个地址只能出现一次；RFC 5952 建议小写，压缩最长连续零段（等长取前），单个零组不压缩。

地址通常分成两半：**高 64 位是网络前缀**（由运营商分配），**低 64 位是接口标识**（Interface ID，标识一台设备的一个接口）。常见前缀长度：

| 前缀 | 含义 | 地址数量 |
|---|---|---|
| `/48` | 分配给一个企业站点 | 65536 个 `/64` 子网 |
| `/56` | 分配给较小的站点或家庭宽带 | 256 个 `/64` 子网 |
| `/64` | 一个子网（SLAAC 要求 RA 前缀长度必须是 `/64`） | 2^64 个地址 |
| `/128` | 单个主机地址（类似 IPv4 的 `/32`） | 1 |

### 3.2 地址类型速查

| 类型 | 前缀/写法 | 作用 | 对应 IPv4 |
|---|---|---|---|
| 全球单播 GUA | `2000::/3` | 全球可路由的单播地址 | 公网单播 |
| 链路本地 LLA | `fe80::/10` | 本地链路通信、路由协议建邻居、NDP | `169.254.x.x`（IPv6 的 LLA 每个接口必有） |
| 唯一本地 ULA | `fc00::/7`（常用 `fd00::/8`） | 内部私有地址 | RFC 1918 私网 |
| 组播 | `ff00::/8` | 一对多、替代广播 | 组播加广播 |
| 环回 | `::1/128` | 本机测试 | `127.0.0.1` |
| 未指定 | `::/128` | 地址未配置（如 DAD 的源地址） | `0.0.0.0` |
| 任播 | 无专用前缀，使用单播地址 | 一台地址配多台设备，路由选最近 | 无直接对应 |

### 3.3 EUI-64 是怎么算出来的

EUI-64 把一个 48 位 MAC 地址扩展成 64 位接口标识，分四步：

1. 把 MAC 分成前 3 字节和后 3 字节，例如 `00:1A:2B` 和 `3C:4D:5E`；
2. 把第一字节的第 7 位（U/L 位，从 0 开始数是第 1 位，掩码 `0x02`）取反：`0x00 ^ 0x02 = 0x02`，前三字节变成 `02:1A:2B`；
3. 在前三字节和后三字节之间插入 `FF:FE`，得到 `02:1A:2B:FF:FE:3C:4D:5E`；
4. 每两字节合成一组写成十六进制：`021A:2BFF:FE3C:4D5E`，按 RFC 5952 省略前导零写成 `21A:2BFF:FE3C:4D5E`（也常写作 `021A:...`）。

U/L 位原来表示 MAC 是全球唯一（0）还是本地管理（1），EUI-64 固定把它取反；考试记住动作：**中间插 `FF:FE`，第一字节异或 `0x02`**。现代终端使用 RFC 4941 隐私扩展随机生成接口标识，真实抓包里不一定能看到 `FF:FE`。

### 3.4 地址解析：NS/NA 怎么替代 ARP

IPv6 没有 ARP，用 NS/NA 完成二层地址解析。主机要发包给同链路邻居或默认网关时，先查 NDP 邻居缓存；没有表项就发 NS，目的地址是目标地址对应的**被请求节点组播地址** `ff02::1:ffXX:XXXX`，其中 `XX:XXXX` 取目标地址低 24 位（6 个十六进制数字），例如目标 `2001:db8:12::2` 的最后 24 位是 `000002`，对应的组播地址是 `ff02::1:ff00:2`。对方收到后回 NA，携带自己的链路层地址，主机写入邻居缓存。

被请求节点组播只让目标设备处理，不像 IPv4 广播那样打扰全网。邻居缓存按需学习，`display ipv6 neighbors` 一开始为空不代表故障，常见状态有 `REACH`（可达）、`STALE`（陈旧）、`INCOMPLETE`（正在解析）。

## 4. 核心机制二：NDP、DAD 与 SLAAC

### 4.1 NDP 四类报文

| 报文 | ICMPv6 类型 | 源地址 | 目的地址 | 作用与要点 |
|---|---|---|---|---|
| RS | 133 | 主机 LLA（刚启动可用 `::`） | `ff02::2`（所有路由器） | 主机主动请求 RA，加快拿到前缀和网关 |
| RA | 134 | 路由器 LLA | `ff02::1`（所有节点）或单播回应 RS | 通告前缀、A/M/O 标志、默认网关、MTU 等 |
| NS | 135 | 本端地址；DAD 时用 `::` | 目标地址的被请求节点组播（或单播） | 地址解析、DAD、邻居可达性检测 |
| NA | 136 | 目标地址 | 单播；DAD 冲突时发往 `ff02::1` | 应答链路层地址，或通告地址已被占用 |

NDP 还有重定向报文（Redirect，类型 137），用于通知更优下一跳；考试最常考上面四类（133–136）。

### 4.2 DAD：地址能不能用先问一句

接口启用 IPv6 地址后先处于暂定（tentative）状态，不能转发用户流量。主机向该地址的被请求节点组播地址发 NS，源地址故意写成 `::`；没收到 NA 说明无重复、地址可用，收到 NA 说明冲突、不能使用，需换接口标识或检查配置。

DAD 只检测**同一链路**上的重复；链路本地地址、SLAAC 生成的 GUA、手工地址默认都做 DAD，刚配完地址短暂 ping 不通或显示暂定是正常现象。

### 4.3 SLAAC 五步

主机接口启用 IPv6 后，先自动生成链路本地地址并对其做 DAD；有了可用的 LLA 作为源地址，才进入 SLAAC 五步：

1. **主机发 RS**：源地址为本机 LLA，目的地址 `ff02::2`（所有路由器）。
2. **路由器回 RA**：携带至少一个 `/64` 前缀、A 标志（是否允许用该前缀做 SLAAC）、M/O 标志和路由器生命周期；RA 的源地址就是默认网关。
3. **主机拼 GUA**：取 RA 前缀的高 64 位，加上自己的 64 位接口标识（EUI-64 或随机），拼成 128 位全球单播地址。
4. **主机做 DAD**：对刚生成的 GUA 发 NS（源 `::`，目的是该 GUA 的被请求节点组播），没有 NA 就通过。
5. **地址生效**：GUA 进入可用状态，主机同时装上指向 RA 源的默认路由，可以访问外部网络。

如果 RA 里 A=0，主机不能用该前缀做 SLAAC；如果 M=1，主机应通过有状态 DHCPv6 获取地址。

### 4.4 RA 的 A/M/O 标志

| 标志 | 英文 | 置 1 的含义 | 华为命令 |
|---|---|---|---|
| A | Autonomous（自治配置） | 允许主机用该前缀 + 接口标识做 SLAAC | 前缀随 RA 通告时默认 A=1；抑制 A 用前缀的 `no-autoconfig` 选项（以设备版本为准） |
| M | Managed Address（管理地址） | 主机用有状态 DHCPv6 获取地址 | `ipv6 nd autoconfig managed-address-flag` |
| O | Other Config（其他配置） | 主机用无状态 DHCPv6 获取 DNS 等参数 | `ipv6 nd autoconfig other-flag` |

| A | M | O | 主机行为 |
|---|---|---|---|
| 1 | 0 | 0 | 纯 SLAAC，无 DHCPv6 |
| 1 | 0 | 1 | SLAAC 地址，DNS 等由无状态 DHCPv6 下发 |
| 0 | 1 | 0 或 1 | 有状态 DHCPv6 分配地址，O=1 时同时拿其他参数 |
| 0 | 0 | 1 | 无自动地址来源，只用无状态 DHCPv6 拿其他参数 |

工程上常见组合是 `100`（纯 SLAAC）和 `101`（SLAAC 加无状态 DHCPv6），可用 `display ipv6 interface <接口>` 查看标志。

### 4.5 华为的 RA 命令：默认不发，间隔可调

华为接口**默认抑制 RA**，只配地址不会主动发 RA，必须执行 `undo ipv6 nd ra halt` 才开始周期性发送。默认间隔为 `min 200` 秒、`max 600` 秒：主机刚接入靠 RS 能立刻拿到 RA，等周期 RA 则要等很久。

实验里用两条命令把间隔调短：

```
ipv6 nd ra min-interval 10
ipv6 nd ra max-interval 30
```

`min-interval` 和 `max-interval` 的单位是秒，约束是 min 不大于 max 的 3/4，且受设备最小值限制（以设备校验为准）。华为是分开的两条命令，思科是单条 `ipv6 nd ra interval`，别混用。

### 4.6 主机侧和模拟器的注意点

用路由器模拟 SLAAC 主机时，接口要同时配 `ipv6 address auto link-local` 和 `ipv6 address auto global`；只配后者常拿不到 GUA，根因是缺少可用的 LLA。RA 侧也显式配 `ipv6 address auto link-local`。配完可 shutdown/undo shutdown 接口触发 RS。

eNSP（Enterprise Network Simulation Platform，企业网络仿真平台）自带的终端图形界面通常只有静态地址和 DHCPv6 两个选项，没有 SLAAC 选项，实验时用路由器模拟主机更直观；终端选 DHCPv6 而网络中无服务器时，可能清掉原静态地址导致业务中断。

## 5. 核心机制三：OSPFv3 与 OSPFv2

### 5.1 OSPFv3 与 OSPFv2 的区别

| 对比项 | OSPFv2（IPv4） | OSPFv3（IPv6） |
|---|---|---|
| 协议号 | 89 | 89（相同） |
| 运行基础 | 基于网段，`network` 命令按网段宣告 | 基于链路，接口下 `ospfv3 1 area` 启用，不写 `network` |
| 邻居地址 | 接口的 IPv4 地址 | **链路本地地址**（`fe80::`） |
| Router ID | 32 位 IPv4 格式 | **仍是 32 位 IPv4 格式**，手工配或借用 LoopBack 的 IPv4 地址 |
| 报文中的地址 | 携带 IPv4 地址 | 用接口 ID（Interface ID）标识接口，一个接口可配多个 IPv6 地址、可属于多个实例 |
| LSA | Router-LSA、Network-LSA 携带前缀 | Router-LSA、Network-LSA 只带拓扑；Link-LSA 和 Intra-Area-Prefix-LSA 携带前缀 |
| 认证 | 报文内认证字段 | 去掉认证字段，使用 IPsec |
| 组播地址 | `224.0.0.5` / `224.0.0.6` | `ff02::5` / `ff02::6` |

广播网络上的 DR（Designated Router，指定路由器）和 BDR（Backup Designated Router，备份指定路由器）选举与 OSPFv2 类似：DR/BDR 监听 `ff02::6`，其他路由器发往 `ff02::5`。区别是 OSPFv3 的报文里不再出现 IPv6 地址，而用接口 ID 表示「说的是哪个接口的链路」。

### 5.2 新增的 LSA 分工

| LSA | 类型代码 | 产生者 | 携带内容 |
|---|---|---|---|
| Router-LSA | `0x2001` | 每台路由器 | 区域内拓扑（接口、邻居），不带 IPv6 前缀 |
| Network-LSA | `0x2002` | DR | 广播/非广播多路访问网络的拓扑，不带 IPv6 前缀 |
| Link-LSA | `0x0008` | 每台路由器在每个链路上 | 本接口的 LLA、链路本地前缀、选项；只在本地链路泛洪 |
| Intra-Area-Prefix-LSA | `0x2009` | 路由器或 DR | 区域内 IPv6 前缀，与 Router-LSA 或 Network-LSA 关联 |
| Inter-Area-Prefix-LSA | `0x2003` | ABR（Area Border Router，区域边界路由器） | 区域间 IPv6 前缀 |
| AS-External-LSA | `0x4005` | ASBR（Autonomous System Boundary Router，自治系统边界路由器） | 外部引入的 IPv6 前缀 |

Link-LSA 只在本地链路泛洪，让链路上路由器互相知道 LLA 和链路前缀；Intra-Area-Prefix-LSA 才把前缀带进区域内的链路状态数据库，所以只看 Router-LSA 找不到 IPv6 网段。

### 5.3 华为配置与验证

OSPFv3 的配置分两处：系统视图 `ospfv3 1` 进入进程并配置 `router-id 1.1.1.1`（点分十进制 IPv4 格式），接口视图用 `ospfv3 1 area 0.0.0.0` 启用。接口引用的进程号必须和本地进程号一致，area 号两端必须一致；Router ID 全网唯一，但不要求两端相同。接口一旦启用就自动宣告该接口的 IPv6 网段，不需要 `network` 命令。

验证用 `display ospfv3 peer`、`display ospfv3 interface`、`display ipv6 routing-table`。一个高频误会是看 `display ipv6 neighbors` 判断 OSPFv3 邻居：Hello 发往组播 `ff02::5`，发组播不需要 NDP 解析，所以 OSPFv3 邻居已经是 Full 时，邻居缓存仍可能是空的；判断 OSPFv3 邻居只能看 OSPFv3 邻居表。

## 6. 核心机制四：BGP4+ 与过渡技术

### 6.1 BGP4+ 怎么携带 IPv6 路由

BGP4+ 是 BGP 的 IPv6 单播能力，靠 MP-BGP 扩展实现。邻居会话仍然使用 TCP（Transmission Control Protocol，传输控制协议）179 端口，报文类型不变，增加 IPv6 地址族的 NLRI（Network Layer Reachability Information，网络层可达信息）交换：Update 报文用 MP_REACH_NLRI 属性携带 IPv6 下一跳和可达前缀，撤销路由用 MP_UNREACH_NLRI 属性。

BGP4+ 不要求邻居一定用 IPv6 地址：IPv4 邻居激活 `ipv6-family unicast` 也能传 IPv6 路由；本章实验用 IPv6 地址建邻居。Router ID 仍是 32 位 IPv4 点分格式。

### 6.2 下一跳规则与 next-hop-local 的视图

- eBGP 对外通告默认把下一跳改成本端；iBGP 对同一 AS 内邻居通告默认**不改**下一跳。
- iBGP 邻居收到的若是 eBGP 学来的下一跳，而自己没有到该地址的路由，这条路由就无法优选、无法转发；在地址族视图下用 `peer <地址> next-hop-local` 把下一跳改成本端即可。
- **视图坑**：`peer enable` 和 `peer next-hop-local` 都在 `ipv6-family unicast` 视图（形如 `[R2-bgp-af-ipv6]`），不在 `[R2-bgp]` 主视图；敲错视图会报 `Unrecognized command`。
- `network` 要求本地 IPv6 路由表存在**完全相同前缀长度**的路由：`/128` 的 LoopBack 要写 `network 2001:db8:3::3 128`。
- 用链路本地地址建 BGP 邻居时，LLA 必须指定出接口，用 `peer <LLA> connect-interface <接口>`（具体视图以 `?` 为准）；跨链路 iBGP 一般用 LoopBack 或互联链路的 GUA 建邻居。
- 验证用 `display bgp ipv6 peer` 看会话状态，`display bgp ipv6 routing-table` 看 BGP 路由表；查最终选路用 `display ipv6 routing-table` 看 `Protocol` 和 `Preference` 字段。华为 VRP（Versatile Routing Platform，通用路由平台）里 OSPFv3 内部路由默认 Preference 为 10，BGP 默认为 255，所以同一条路由同时被 OSPFv3 和 iBGP 学时 OSPFv3 优先；想证明 BGP 路由本身可用，可以临时关闭 OSPFv3 做对照。

### 6.3 过渡技术对比

| 技术 | 原理 | 优点 | 局限 | 典型场景 |
|---|---|---|---|---|
| 双栈 Dual Stack | 设备同时运行 IPv4、IPv6 两套协议栈 | 无封装开销、长期方案 | 需要双栈设备和地址 | 运营商和企业网主流 |
| GRE 隧道 | 把 IPv6 封装进 IPv4（协议号 47），点对点 | 配置简单，可承载组播和路由协议 | 24 字节开销，有效 MTU 1476，需手工维护 | 跨越只支持 IPv4 的旧骨干 |
| 6to4 | 自动隧道，用 `2002::/16` 前缀嵌入 IPv4 地址 | 无需逐条手工建隧道 | 依赖公网 IPv4 和中继，已基本淘汰 | 早期过渡方案 |
| ISATAP | 站内自动隧道，接口标识嵌入 IPv4 地址 | 站点内主机自动接入 | 需路由支持，跨 NAT（Network Address Translation，网络地址转换）困难 | 企业内网早期过渡 |
| NAT64 | 有状态 IPv6/IPv4 地址转换，配合 DNS 把 A 记录合成 AAAA | 让纯 IPv6 主机访问 IPv4 服务 | 需转换网关、维护状态，破坏端到端 | IPv6 单栈访问 IPv4 资源 |

在 eNSP 的 AR（Access Router，接入路由器）系列上，NAT64、ISATAP 等特性通常不支持，验证时要换防火墙类设备，具体以设备规格为准。

### 6.4 GRE 隧道封装与 MTU

GRE 把 IPv6 报文整体当成载荷，外面套上 GRE 头和 IPv4 头：

```
+---------------------+----------------+----------------------+
| 外层 IPv4 头  20 B  | GRE 头   4 B   | 内层 IPv6 报文        |
+---------------------+----------------+----------------------+
```

外层 IPv4 的协议号字段是 47，GRE 头里的协议类型字段是 `0x86DD`（表示里面是 IPv6）。GRE 不占用 TCP 或 UDP（User Datagram Protocol，用户数据报协议）端口。普通接口 MTU 是 1500 字节时，外层 IPv4 头 20 字节加 GRE 头 4 字节占掉 24 字节，隧道能承载的内层 IPv6 报文最大只有 **1476 字节**。

IPv6 路由器不负责分片，超过隧道有效 MTU 的内层报文若外层 IPv4 又置了 DF（Don't Fragment，不分片）位，就会在中间被丢弃，典型现象是「小包 ping 通、网页或大文件卡住」。工程上在 Tunnel 接口下配 `mtu 1400` 预留余量，并调整 TCP 的 MSS（Maximum Segment Size，最大报文段长度）：内层 IPv6 的 MSS 不超过隧道 MTU 减 40 字节 IPv6 头再减 20 字节 TCP 头，隧道 MTU 为 1400 时 MSS 上限是 1340 字节。

## 7. 实验：双栈、OSPFv3、BGP4+、SLAAC 与 GRE

实验平台是 eNSP 中的 AR 系列，命令以常见 VRP 版本为例；版本不同时用 `?` 或 `display this` 核对。`GE0/0/0` 是 GigabitEthernet0/0/0（千兆以太网接口 0/0/0）的简写，LoopBack0 是环回接口。

### 7.1 拓扑与地址规划

场景：远航贸易总部 AS 65001 的 R1 是接入路由器，R2 是边界路由器，办公终端 PC1（Personal Computer，个人计算机）在 `2001:db8:1::/64`，服务器在 R2 的 `2001:db8:2::/64`；R2 与运营商 A 的 R3（AS 65002）互联，R3 后接一台用路由器模拟的 SLAAC 主机 R4。R1—R2—R3 之间保留 IPv4 地址，用于 GRE 隧道实验。

```
PC1 ── 2001:db8:1::/64 ── R1 ══ 2001:db8:12::/64 ══ R2 ══ 2001:db8:23::/64 ══ R3 ── 2001:db8:34::/64 ── R4
                             │ 10.0.12.0/24           │ 10.0.23.0/24               │
                          AS 65001（iBGP）         eBGP 65001—65002            R4 用 SLAAC 做主机
                             │
                        R2 下挂 2001:db8:2::/64
```

| 设备 | AS | 接口 | IPv4 地址 | IPv6 地址 | 说明 |
|---|---|---|---|---|---|
| PC1 | — | 网卡 | — | `2001:db8:1::10/64`，网关 `2001:db8:1::1` | 静态配置 |
| R1 | 65001 | GE0/0/0 | `10.0.12.1/24` | `2001:db8:12::1/64` | OSPFv3 + iBGP |
| R1 | 65001 | GE0/0/1 | — | `2001:db8:1::1/64` | 办公网关 |
| R1 | 65001 | LoopBack0 | `10.255.0.1/32` | — | Router ID 1.1.1.1 |
| R1 | 65001 | LoopBack1 | — | `2001:db8:101::1/128` | GRE 测试源 |
| R2 | 65001 | GE0/0/0 | `10.0.12.2/24` | `2001:db8:12::2/64` | OSPFv3 + iBGP |
| R2 | 65001 | GE0/0/1 | `10.0.23.2/24` | `2001:db8:23::2/64` | eBGP，IPv4 中转 |
| R2 | 65001 | GE0/0/2 | — | `2001:db8:2::1/64` | 服务器网关 |
| R2 | 65001 | LoopBack0 | `10.255.0.2/32` | — | Router ID 2.2.2.2 |
| R3 | 65002 | GE0/0/0 | `10.0.23.3/24` | `2001:db8:23::3/64` | eBGP，IPv4 中转 |
| R3 | 65002 | GE0/0/2 | — | `2001:db8:34::1/64` | SLAAC 网关 |
| R3 | 65002 | LoopBack0 | — | `2001:db8:3::3/128` | BGP 通告路由 |
| R3 | 65002 | LoopBack1 | — | `2001:db8:103::1/128` | GRE 测试目的 |
| R4 | — | GE0/0/0 | — | SLAAC 自动获取（`2001:db8:34::/64`） | 模拟主机 |

### 7.2 命令对照表

| 命令 | 视图 | 作用 |
|---|---|---|
| `ipv6` | 系统视图 | 全局开启 IPv6 转发 |
| `ipv6 enable` | 接口视图 | 接口启用 IPv6 并生成链路本地地址 |
| `ipv6 address auto link-local` | 接口视图 | 自动生成链路本地地址 |
| `ipv6 address auto global` | 接口视图 | 用 RA 前缀自动生成 GUA（主机侧） |
| `undo ipv6 nd ra halt` | 接口视图 | 允许接口发送 RA（华为默认抑制） |
| `ipv6 nd ra min-interval 10` / `max-interval 30` | 接口视图 | 调短 RA 发送间隔（默认 200/600 秒） |
| `ospfv3 1` 和 `router-id 1.1.1.1` | 系统视图 / OSPFv3 视图 | 启动 OSPFv3 进程并指定 IPv4 格式 Router ID |
| `ospfv3 1 area 0.0.0.0` | 接口视图 | 在接口上启用 OSPFv3 并加入区域 0 |
| `ipv6-family unicast` | BGP 视图 | 进入 IPv6 单播地址族 |
| `peer <IPv6> enable` | BGP IPv6 地址族视图 | 激活 IPv6 邻居 |
| `peer <IPv6> next-hop-local` | BGP IPv6 地址族视图 | 向 iBGP 邻居通告时把下一跳设为本端 |
| `ipv6 route-static 前缀 长度 出接口` | 系统视图 | 配置 IPv6 静态路由 |
| `tunnel-protocol gre` / `source` / `destination` | Tunnel 接口视图 | 配置 GRE 封装和两端 IPv4 地址 |
| `mtu 1400` | Tunnel 接口视图 | 给 GRE 封装留余量，避免大包被丢 |

常用验证命令：`display ipv6 interface brief`、`display ipv6 neighbors`、`display ipv6 routing-table`、`display ospfv3 peer`、`display bgp ipv6 peer`、`display bgp ipv6 routing-table`、`display interface Tunnel0/0/0`；ping LLA 用 `ping ipv6 -i GigabitEthernet0/0/0 fe80::1`，`tracert ipv6` 看路径。

### 7.3 第 1 阶段：R1、R2 双栈与 OSPFv3

R1：

```
system-view
sysname R1
ipv6
interface GigabitEthernet0/0/0
 ip address 10.0.12.1 24
 ipv6 enable
 ipv6 address 2001:db8:12::1 64
 ospfv3 1 area 0.0.0.0
interface GigabitEthernet0/0/1
 ipv6 enable
 ipv6 address 2001:db8:1::1 64
 ospfv3 1 area 0.0.0.0
interface LoopBack0
 ip address 10.255.0.1 32
quit
ospfv3 1
 router-id 1.1.1.1
quit
```

R2：

```
system-view
sysname R2
ipv6
interface GigabitEthernet0/0/0
 ip address 10.0.12.2 24
 ipv6 enable
 ipv6 address 2001:db8:12::2 64
 ospfv3 1 area 0.0.0.0
interface GigabitEthernet0/0/1
 ip address 10.0.23.2 24
 ipv6 enable
 ipv6 address 2001:db8:23::2 64
interface GigabitEthernet0/0/2
 ipv6 enable
 ipv6 address 2001:db8:2::1 64
 ospfv3 1 area 0.0.0.0
interface LoopBack0
 ip address 10.255.0.2 32
quit
ospfv3 1
 router-id 2.2.2.2
quit
```

这段在做什么：

- 全局 `ipv6` 打开转发；接口 `ipv6 enable` 启用 IPv6 并生成 LLA；`ipv6 address 2001:db8:x::y 64` 配静态 GUA。
- R2 的 GE0/0/1 接 R3（另一个 AS），只配地址、**不加入 OSPFv3**，所以 R1 只通过 OSPFv3 学到 `2001:db8:2::/64`，学不到 `2001:db8:23::/64`；后面正好观察 BGP 下一跳。
- `ospfv3 1` 启动本地进程，`router-id` 必须是 IPv4 点分格式；接口下 `ospfv3 1 area 0.0.0.0` 即宣告该接口，进程号与本地进程一致，area 号两端一致。PC1 按表配静态地址和网关。

验证：

```
display ospfv3 peer
display ipv6 routing-table
```

预期：R1 上 `display ospfv3 peer` 看到邻居 R2，状态 `Full`，邻居地址为 `FE80::` 开头的 LLA，接口 GE0/0/0；R1 的 IPv6 路由表有直连的 `2001:db8:1::/64`、`2001:db8:12::/64` 和 OSPFv3 学到的 `2001:db8:2::/64`。PC1 上 `ping ipv6 2001:db8:2::1` 应通；此时邻居缓存为空属正常。

### 7.4 第 2 阶段：BGP4+ 的 iBGP、eBGP 与 next-hop-local

R1 增量配置：

```
bgp 65001
 router-id 1.1.1.1
 peer 2001:db8:12::2 as-number 65001
 ipv6-family unicast
  peer 2001:db8:12::2 enable
  peer 2001:db8:12::2 next-hop-local
  network 2001:db8:1:: 64
 quit
quit
```

R2 增量配置：

```
bgp 65001
 router-id 2.2.2.2
 peer 2001:db8:12::1 as-number 65001
 peer 2001:db8:23::3 as-number 65002
 ipv6-family unicast
  peer 2001:db8:12::1 enable
  peer 2001:db8:12::1 next-hop-local
  peer 2001:db8:23::3 enable
  network 2001:db8:2:: 64
 quit
quit
```

R3 配置：

```
system-view
sysname R3
ipv6
interface GigabitEthernet0/0/0
 ip address 10.0.23.3 24
 ipv6 enable
 ipv6 address 2001:db8:23::3 64
interface LoopBack0
 ipv6 enable
 ipv6 address 2001:db8:3::3 128
quit
bgp 65002
 router-id 3.3.3.3
 peer 2001:db8:23::2 as-number 65001
 ipv6-family unicast
  peer 2001:db8:23::2 enable
  network 2001:db8:3::3 128
 quit
quit
```

这段在做什么：

- R1 和 R2 的 AS 号都是 65001，两者是 iBGP；R2 和 R3 的 AS 号不同，是 eBGP。BGP 邻居地址直接用互联链路的 IPv6 GUA，不需要 `connect-interface`。
- R2 在 `ipv6-family unicast` 视图下对 R1 配了 `peer 2001:db8:12::1 next-hop-local`，所以 R2 把从 R3 学到的 `2001:db8:3::3/128` 通告给 R1 时，下一跳改成自己的 `2001:db8:12::2`。**漏了这条命令**，R1 收到的下一跳就是 `2001:db8:23::3`，而 R1 没有到 `2001:db8:23::/64` 的 OSPFv3 路由，路由无法使用，ping R3 LoopBack0 不通。
- R1 也对 R2 配了 `next-hop-local`，让 R2 学到的 `2001:db8:1::/64` 下一跳是 `2001:db8:12::1`，临时关 OSPFv3 做对照时仍直连可达。
- 三条 `network` 要求本机路由表已有精确前缀：R1 的 `2001:db8:1::/64`、R2 的 `2001:db8:2::/64`、R3 的 LoopBack0 `/128`；前缀和长度之间是空格，不是 `/`。

验证：

```
display bgp ipv6 peer
display bgp ipv6 routing-table
display ipv6 routing-table 2001:db8:3::3
```

预期：R1 邻居 `2001:db8:12::2`、R2 邻居 `2001:db8:12::1` 和 `2001:db8:23::3`、R3 邻居 `2001:db8:23::2` 均为 `Established`。R2 的 BGP 表里 `2001:db8:3::3/128` 下一跳是 `2001:db8:23::3`；R1 因 `next-hop-local` 下一跳为 `2001:db8:12::2`，查 `2001:db8:3::3` 显示 `Protocol : IBGP`、`Preference : 255`，ping 通。

R1 的 `2001:db8:2::/64` 同时有 OSPFv3（Preference 10）和 IBGP（255）来源，选中 OSPFv3。要证明 BGP 本身可用，可临时关闭 R1、R2 的 OSPFv3 进程对照（会删除进程和接口绑定，验证后重新配回），此时该路由切到 IBGP，ping 仍通。

### 7.5 第 3 阶段：R3—R4 的 SLAAC

R3 增量配置：

```
interface GigabitEthernet0/0/2
 ipv6 enable
 ipv6 address auto link-local
 ipv6 address 2001:db8:34::1 64
 undo ipv6 nd ra halt
 ipv6 nd ra min-interval 10
 ipv6 nd ra max-interval 30
 quit
bgp 65002
 ipv6-family unicast
  network 2001:db8:34:: 64
  quit
quit
```

R4 配置：

```
system-view
sysname R4
ipv6
interface GigabitEthernet0/0/0
 ipv6 enable
 ipv6 address auto link-local
 ipv6 address auto global
 quit
quit
```

配完 R4 后，在 R4 的 GE0/0/0 上执行 `shutdown` 再 `undo shutdown`，触发接口重新发 RS，然后等待不超过 30 秒。

这段在做什么：

- R3 的 GE0/0/2 作为 RA 侧：`undo ipv6 nd ra halt` 打开 RA 发送；`min-interval 10` / `max-interval 30` 把默认的 200–600 秒缩短到 10–30 秒；M、O 标志不置位，保持纯 SLAAC（A=1、M=0、O=0）。
- R4 作为主机侧：`ipv6 address auto link-local` 先生成 LLA，`ipv6 address auto global` 才会用 RA 前缀生成 GUA，两条缺一不可。
- R3 的 BGP 里加 `network 2001:db8:34:: 64`，是因为此时 GE0/0/2 配了 `/64` 地址，R3 路由表里才有这条直连路由；BGP 只通告已存在的前缀。

验证：

```
display ipv6 interface brief
display ipv6 routing-table
display ipv6 neighbors
```

预期：R4 的 GE0/0/0 同时有 LLA 和 `2001:DB8:34::` 开头的 GUA，接口标识为 EUI-64 形态（如接口 MAC 为 `00:E0:FC:19:79:C1`，GUA 为 `2001:db8:34::2E0:FCFF:FE19:79C1`，以实际 MAC 为准）；路由表有 `::/0` 默认路由，下一跳是 R3 的 LLA，出接口 GE0/0/0；`display ipv6 neighbors` 能看到 R3 的 LLA 和 MAC。R4 ping `2001:db8:1::1` 应通；R1 ping R4 的 GUA 也应通（IBGP 学到 `2001:db8:34::/64`，下一跳 `2001:db8:12::2`）。

### 7.6 第 4 阶段：GRE 隧道承载 IPv6

R1 增量配置：

```
interface LoopBack1
 ipv6 enable
 ipv6 address 2001:db8:101::1 128
quit
ip route-static 10.0.23.0 24 10.0.12.2
interface Tunnel0/0/0
 tunnel-protocol gre
 source 10.0.12.1
 destination 10.0.23.3
 ipv6 enable
 ipv6 address 2001:db8:99::1 64
quit
ipv6 route-static 2001:db8:103::1 128 Tunnel0/0/0
```

R3 增量配置：

```
interface LoopBack1
 ipv6 enable
 ipv6 address 2001:db8:103::1 128
quit
ip route-static 10.0.12.0 24 10.0.23.2
interface Tunnel0/0/0
 tunnel-protocol gre
 source 10.0.23.3
 destination 10.0.12.1
 ipv6 enable
 ipv6 address 2001:db8:99::2 64
quit
ipv6 route-static 2001:db8:101::1 128 Tunnel0/0/0
```

这段在做什么：

- R1、R3 各加一条 IPv4 静态路由，让两端 IPv4 地址经 R2 互通（R2 有 `10.0.12.0/24` 和 `10.0.23.0/24` 两条直连路由，不用额外配置）。
- Tunnel0/0/0 是本地有意义的新接口：`tunnel-protocol gre` 指定封装协议，`source` 和 `destination` 是本端、对端的**外层 IPv4 地址**，必须互相可达；`ipv6 enable` 让隧道接口生成 LLA，再配 `2001:db8:99::1/64` 作为隧道内 IPv6 地址。
- LoopBack1 的 `2001:db8:101::1/128` 和 `2001:db8:103::1/128` 用于验证隧道：R1 用 `ipv6 route-static 2001:db8:103::1 128 Tunnel0/0/0` 把去 R3 的流量送进隧道，R3 配对称静态路由；用独立 LoopBack1 避免和 BGP 路由混在一起。
- 可选优化：Tunnel 接口下配 `mtu 1400` 给 GRE 封装留余量，必要时配合 `tcp adjust-mss`（以设备支持为准）。

验证：

```
display interface Tunnel0/0/0
display ipv6 interface brief
display ipv6 routing-table 2001:db8:103::1
```

预期：`display interface Tunnel0/0/0` 显示隧道接口物理状态和协议状态都为 up，能看到 MTU（默认可能显示 1500，有效 MTU 按 1476 计算，配 `mtu 1400` 后显示 1400）；R1 上 `ping ipv6 2001:db8:99::2` 和 `ping ipv6 2001:db8:103::1` 都通；`tracert ipv6 2001:db8:103::1` 只显示 R3 一跳，看不到 R2——R2 只转发外层 IPv4，不会回 ICMPv6 超时报文，隧道对两端像一条直连链路；抓包可见外层协议号 47、内层 IPv6，内层 Hop Limit 经 R2 不被减 1。

### 7.7 排错清单

| 现象 | 可能原因 | 排查与处理 |
|---|---|---|
| `display ipv6 neighbors` 为空，但 OSPFv3 邻居已 Full | 正常：邻居缓存按需学习，OSPFv3 组播不需要 NDP 解析 | 判断 OSPFv3 邻居看 `display ospfv3 peer` |
| OSPFv3 邻居表为空 | 全局 `ipv6` 没开；接口没 `ipv6 enable` 或没 LLA；进程、区域或 Router ID 没配；链路没 up | `display ipv6 interface brief` 看状态和 LLA；`display ospfv3 peer`、`display ospfv3 interface` 核对 |
| R4 只有 LLA，拿不到 GUA | 主机漏 `ipv6 address auto link-local` 或 `ipv6 address auto global`；RA 侧没 `undo ipv6 nd ra halt`；间隔 200–600 秒等不到；前缀不是 `/64`；A=0 或 M=1 | 两条命令都配；调短 min/max 间隔；`display ipv6 interface GigabitEthernet0/0/2` 看 RA 标志；shutdown/undo shutdown 触发 RS |
| BGP4+ 邻居不是 Established | 邻居地址不可达；只配 `peer as-number` 没在 `ipv6-family unicast` 下 `enable`；AS 号错；LLA 建邻居漏 `connect-interface` | `display bgp ipv6 peer`；`display ipv6 routing-table` 查邻居可达性 |
| R1 到 `2001:db8:3::3` 不通，BGP 表里有路由但下一跳不可达 | R2 漏配 `peer 2001:db8:12::1 next-hop-local`，R1 下一跳是 `2001:db8:23::3`；或命令敲在 BGP 主视图 | 进入 `[R2-bgp-af-ipv6]` 配 `next-hop-local`；查 `display bgp ipv6 routing-table` |
| 用 `| include 2001:db8:3` 过滤不到 BGP 表项 | VRP 显示 IPv6 用大写，`include` 区分大小写 | 改成 `| include 2001:DB8:3`，或先看全表 |
| GRE 隧道 down 或内层 ping 不通 | 两端 `source`/`destination` 写反或外层 IPv4 不可达；忘了 `tunnel-protocol gre`；Tunnel 没 `ipv6 enable`；IPv4 静态路由缺失 | `display interface Tunnel0/0/0` 看 up/down；先 `ping 10.0.23.3` 验证外层 IPv4；核对两端地址 |
| 小包能通，大包或网页卡住 | GRE 24 字节开销把有效 MTU 降到 1476，外层 IPv4 不分片时大包被丢 | Tunnel 下配 `mtu 1400`；按隧道 MTU 调整 TCP MSS（内层 IPv6 为 MTU 减 40 减 20）；抓包看分片或 ICMPv6 Packet Too Big |

## 8. 考点与必背

| 等级 | 要掌握的内容 |
|---|---|
| **★★★ 必须背** | IPv6 地址 128 位、8 组四位十六进制、`::` 只用一次；地址类型前缀（GUA `2000::/3`、LLA `fe80::/10`、ULA `fc00::/7`、组播 `ff00::/8`、环回 `::1/128`、未指定 `::/128`、任播无专用前缀）；常见组播（`ff02::1` 所有节点、`ff02::2` 所有路由器、`ff02::5`/`ff02::6` OSPFv3、被请求节点组播 `ff02::1:ffXX:XXXX`）；取消广播；NDP 四种报文（RS 133、RA 134、NS 135、NA 136）；EUI-64（插入 `FF:FE`、U/L 位取反、掩码 `0x02`）；SLAAC 五步和 RA 前缀必须 `/64`；DAD 用 NS（源 `::`）；RA 的 A/M/O 标志（A 允许 SLAAC，M 用有状态 DHCPv6 拿地址，O 用无状态 DHCPv6 拿其他参数）；华为 RA 必须 `undo ipv6 nd ra halt`，默认间隔 200/600 秒；OSPFv3 与 OSPFv2 区别（基于链路、LLA 建邻居、Router ID 仍是 32 位 IPv4 格式、新增 Link-LSA 0x0008 与 Intra-Area-Prefix-LSA 0x2009、认证靠 IPsec）；BGP4+ 用 MP_REACH_NLRI/MP_UNREACH_NLRI，`next-hop-local` 在 `ipv6-family unicast` 视图；GRE 封装（协议号 47、24 字节开销、有效 MTU 1476）和双栈 |
| **★★ 会用** | `ipv6`、`ipv6 enable`、`ipv6 address x 64`、`ipv6 address auto link-local`、`ipv6 address auto global`、`ipv6 nd ra min-interval`/`max-interval`、`ipv6 nd autoconfig managed-address-flag`/`other-flag`；`ospfv3 1` 加 `router-id` 加接口 `ospfv3 1 area 0`；BGP 下 `ipv6-family unicast` 加 `peer enable` 加 `network` 加 `next-hop-local`；`display ipv6 interface brief/neighbors/routing-table`、`display ospfv3 peer`、`display bgp ipv6 peer/routing-table`、`ping ipv6`（LLA 需 `-i` 出接口）；GRE 隧道配置和 `mtu 1400`；Preference 对比（OSPFv3 10 对 BGP 255）；邻居缓存为空与 OSPFv3 邻居的区分 |
| **★ 了解** | IPng、RFC 1883 → RFC 2460 → RFC 8200；RFC 4861/4862/4443/5340/4760/2545；RFC 4941 隐私扩展；OSPFv3 的 LSA 类型编号（0x0008、0x2009、0x2001、0x2002、0x2003、0x4005）；任播；6to4、ISATAP、NAT64；IPv6 首部固定 40 字节、无校验和、无分片字段；eNSP 中 SLAAC 与 PC 选项的限制 |

### 8.1 记忆口诀

- **「2000 全球、fe80 本地、fc00 私有、ff00 组播」**：地址类型前缀判断。
- **「RS 133 请求、RA 134 通告、NS 135 请求、NA 136 应答」**：NDP 四种报文和类型号。
- **「先 LLA，再 DAD，发 RS，收 RA，拼 GUA，再 DAD」**：SLAAC 流程，前两个动作是前置条件。
- **「M 管地址、O 管其他、A 管自动」**：RA 标志 M 要状态地址，O 要其他参数，A 允许自动配置。
- **「FF:FE 中间插，第七位翻转」**：EUI-64 两步动作，第一字节异或 `0x02`。
- **「OSPFv3 基于链路，LLA 建邻居，Router ID 还是 IPv4，前缀靠 Link 和 Intra-Area-Prefix」**：OSPFv3 高频对比点。
- **「BGP4+ 靠 MP_REACH，eBGP 改下一跳，iBGP 要 next-hop-local」**：下一跳规则和命令视图。
- **「双栈为主，隧道为辅；GRE 封装 24，MTU 1476」**：过渡技术和 GRE 开销。

### 8.2 高频易错点清单

| <span class="mark-bad">常见误解</span> | <span class="mark-good">正确理解</span> |
|---|---|
| IPv6 有广播地址 | IPv6 取消了广播，用组播（如 `ff02::1` 所有节点）承担相应功能 |
| 链路本地地址 `fe80::` 可以被路由器转发到其他链路 | 链路本地地址只在本地链路有效，路由器不转发；ping 时要用 `-i` 指定出接口 |
| SLAAC 可以用任意长度的 RA 前缀 | SLAAC 要求 RA 前缀长度必须是 `/64`，`/48`、`/56` 不会被用来生成地址 |
| DAD 用 ARP 检测冲突 | IPv6 没有 ARP，DAD 用 NS（源 `::`，目的为被请求节点组播），收到 NA 说明冲突 |
| OSPFv3 的 Router ID 也是 IPv6 地址 | 仍是 32 位 IPv4 格式，必须手工配置或借用 LoopBack 的 IPv4 地址 |
| OSPFv3 的 Router-LSA 携带 IPv6 前缀 | Router-LSA、Network-LSA 只带拓扑，前缀由 Link-LSA 和 Intra-Area-Prefix-LSA 携带 |
| iBGP 邻居也会把 IPv6 下一跳改成自己 | 与 IPv4 相同：eBGP 默认改，iBGP 默认不改；需要 `peer x next-hop-local`，且配在 `ipv6-family unicast` 视图 |
| GRE 隧道是一种新的 IPv6 地址类型 | GRE 是封装/过渡技术，把 IPv6 报文封装在 IPv4（协议号 47）里传输，有效 MTU 降到 1476 |

:::exam 考试速记
IPv6 地址题先看前缀判类型（`2000::/3` 全球、`fe80::/10` 链路本地、`fc00::/7` 唯一本地、`ff00::/8` 组播、`::1` 环回、`::` 未指定）；NDP 题对号入座（RS/RA 做路由器发现与 SLAAC，NS/NA 做地址解析和 DAD）；SLAAC 题抓 `/64`、A/M/O 标志和 EUI-64 的 `FF:FE` 与 U/L 位取反；OSPFv3 题抓「基于链路、用 LLA、Router ID 仍是 32 位 IPv4、新增 Link-LSA 与 Intra-Area-Prefix-LSA、认证用 IPsec」；BGP4+ 题抓 `ipv6-family unicast`、MP_REACH_NLRI/MP_UNREACH_NLRI 和 `next-hop-local` 视图；过渡题首选双栈，GRE 记协议号 47、开销 24 字节、MTU 1476。
:::

## 9. 自测题（3 题） {#quiz}

**1.【单选】** 主机接入 IPv6 网络后通过 SLAAC 自动获取地址，下列说法正确的是：

A. 主机向 `ff02::2` 发送 RS，路由器回复 RA，RA 中携带 `/64` 前缀，主机用该前缀和接口标识生成 GUA，并在使用前做 DAD  
B. 主机通过 ARP 请求获取网关的 MAC 地址  
C. RA 报文的前缀长度可以是 `/48` 或 `/56`，主机都能用来生成地址  
D. SLAAC 不需要 DAD，生成的地址可以直接使用

**2.【单选】** 关于 OSPFv3 与 OSPFv2 的区别，下列说法正确的是：

A. OSPFv3 的 Router ID 必须是 IPv6 地址  
B. OSPFv3 基于链路运行，用链路本地地址建立邻居，Router-LSA 不再携带 IPv6 前缀，前缀由 Link-LSA 和 Intra-Area-Prefix-LSA 携带  
C. OSPFv3 使用 ARP 解析邻居的链路层地址  
D. OSPFv3 的协议号是 103，和 PIM（Protocol Independent Multicast，协议无关组播）一样

**3.【多选】** 关于 IPv6 地址、NDP 与过渡技术，下列说法正确的有：

A. `2000::/3` 是全球单播地址前缀，`fe80::/10` 是链路本地地址前缀，`fc00::/7` 是唯一本地地址前缀  
B. NS 报文既用于地址解析（类似 ARP 请求），也用于重复地址检测（DAD）  
C. BGP4+ 通过 MP-BGP 的 MP_REACH_NLRI 属性携带 IPv6 下一跳和可达前缀  
D. GRE 隧道可以把 IPv6 报文封装在 IPv4 报文中，穿过只支持 IPv4 的网络

## 自测题答案与解析 {#quiz-answers}

**1. 答案：A。** 主机向 `ff02::2`（所有路由器）发 RS，路由器回 RA，RA 携带 `/64` 前缀和 A 标志，主机用前缀加接口标识生成 GUA，并在使用前做 DAD，A 正确。B 错在 IPv6 没有 ARP，用 NS/NA 解析链路层地址；C 错在 SLAAC 要求前缀长度必须是 `/64`；D 错在 SLAAC 生成的地址必须先通过 DAD。

**2. 答案：B。** OSPFv3 基于链路运行、用 LLA 建邻居，Router-LSA 和 Network-LSA 只带拓扑，前缀由 Link-LSA 和 Intra-Area-Prefix-LSA 携带，B 正确。A 错在 Router ID 仍是 32 位 IPv4 格式；C 错在 OSPFv3 邻居发现和地址解析用 NDP 而不是 ARP；D 错在 OSPFv3 协议号仍是 89，103 是 PIM 的协议号。

**3. 答案：A、B、C、D。** A 正确：三类地址前缀与用途对应无误；B 正确：NS 既做地址解析（目的为被请求节点组播）也做 DAD（源为 `::`）；C 正确：BGP4+ 用 MP_REACH_NLRI 携带 IPv6 下一跳和可达前缀，撤销用 MP_UNREACH_NLRI；D 正确：GRE 是 6 over 4 封装，外层 IPv4 协议号 47。补充：`ff02::1` 是链路上所有节点，`ff02::2` 才是所有路由器，做题时注意区分。

---

**下一章预告**：Day 26 讲 VXLAN（Virtual eXtensible Local Area Network，虚拟可扩展局域网）与 EVPN（Ethernet Virtual Private Network，以太网虚拟专用网络）。今天 IPv6 用更长地址解决了地址枯竭；明天看数据中心网络怎么用 VXLAN 把二层帧装进 UDP 里，在三层网络上拉起大二层，再用 EVPN 作为控制面替代泛洪学习——Spine-Leaf 架构、VTEP（VXLAN Tunnel End Point，VXLAN 隧道端点）、VNI（VXLAN Network Identifier，VXLAN 网络标识符）、EVPN 五种路由是重点。
