# Day 6 · ACL / NAT / DHCP / IPv6 基础 {#day-06}

<p class="chapter-sub">ACL = Access Control List（访问控制列表）<br/>NAT = Network Address Translation（网络地址转换）<br/>NAPT = Network Address Port Translation（网络地址端口转换）<br/>DHCP = Dynamic Host Configuration Protocol（动态主机配置协议）<br/>IPv6 = Internet Protocol version 6（互联网协议第 6 版）</p>

:::key 一句话记住
ACL（Access Control List，访问控制列表）按编号从小到大逐条匹配、命中即停、末尾隐含拒绝，通配符 0 表示必须相同、1 表示任意；NAT（Network Address Translation，网络地址转换）在出口改写地址与端口，NAPT（Network Address Port Translation，网络地址端口转换）和 Easy IP 靠源端口区分内网主机，NAT Server 做公网到内网的静态映射；DHCP（Dynamic Host Configuration Protocol，动态主机配置协议）靠 Discover、Offer、Request、Ack 四步自动发地址；IPv6（Internet Protocol version 6，互联网协议第 6 版）地址 128 位，双冒号只能用一次，没有广播，fe80:: 是链路本地地址。
:::

:::note 范围提示
Day 6 是第 1 周收官课，四块内容都是 HCIA（Huawei Certified ICT Associate，华为认证信息通信技术初级工程师）阶段的基础，也是 H12-821（Core，核心方向）常见考点：ACL 常与 NAT、流量过滤、路由策略结合出题；NAT 与 DHCP 常以「配置对不对、为什么不通」的实验题出现；IPv6 是第 4 周 Day 25 的前置知识。内容多但每点不难，关键是分清「谁作用在转发路径上、谁管理地址」：ACL 和 NAT 处理数据包，DHCP 发配置，IPv6 是另一套地址体系。
:::

## 0. 今天要解决什么问题

远航贸易总部只有一个运营商出口，网络管理员这个月要同时解决四件事：

1. **访客不能碰办公网。** 访客无线网络划成 `10.0.20.0/24`，办公网是 `10.0.10.0/24`；访客只能上互联网，不能访问办公网的财务系统和内部服务器。
2. **内网要能上网。** 几十台办公电脑使用私有地址 `10.0.10.0/24`，运营商只给一条线路和一个公网地址；私有地址在互联网上不可路由，出门前必须换成公网地址。
3. **外网要能访问公司网站。** 内网服务器 `10.0.10.100` 对公网提供 80 端口网站，但公网主机无法直接访问私有地址，需要把出口公网地址端口映射进来。
4. **新电脑插网线就能用。** 不能让行政逐台手工填 IP（Internet Protocol，互联网协议）地址、掩码、网关和 DNS（Domain Name System，域名系统），要让电脑开机自动拿配置；同时为 IPv6 升级打基础。

四个知识点正好对应：**ACL** 管「谁能过」，**NAT** 管「私网怎么换公网、公网怎么进内网」，**DHCP** 管「地址怎么自动发」，**IPv6** 是下一代地址体系。

## 1. 来历：四个补丁，解决四个年代的问题

**ACL：从包过滤防火墙说起。** 20 世纪 90 年代初，企业网开始接入互联网，第一代防火墙就是**包过滤**（Packet Filtering）：在路由器接口挂一张规则表，逐个检查数据包的源地址、目的地址、协议、端口，符合规则就放行或丢弃。ACL 后来成为通用机制，华为按编号把它分成基本 ACL（只看源地址，2000～2999）、高级 ACL（看源、目的、协议、端口，3000～3999）、二层 ACL（看源、目的 MAC（Media Access Control，媒体访问控制）等，4000～4999）和用户自定义 ACL（5000～5999）。

**NAT：地址不够用的产物。** IPv4（Internet Protocol version 4，互联网协议第 4 版）地址只有 32 位，总共约 43 亿个。互联网商用后地址消耗远超预期，IETF（Internet Engineering Task Force，互联网工程任务组）在 1994 年发布 RFC（Request for Comments，互联网标准文档）1631 提出 NAT：在私有网络与公网边界修改 IP 头以及传输层端口，让多台内网主机共享少量公网地址。1996 年 RFC 1918 划出三块私有地址（`10.0.0.0/8`、`172.16.0.0/12`、`192.168.0.0/16`），「私有地址 + NAT」让 IPv4 又撑了三十年。代价是外网无法主动访问内网主机，于是又有了 NAT Server 来发布内网服务。

**DHCP：手工配置撑不住规模。** 1985 年 RFC 951 定义了 BOOTP（Bootstrap Protocol，引导协议），用于无盘工作站启动；1993 年 RFC 1531 把 BOOTP 扩展为 DHCP，1997 年 RFC 2131 成为标准。DHCP 引入了「租约」（Lease）的概念：地址不是永久分配，而是租一段时间，客户端定期续租，不用的地址可以回收。

**IPv6：下一代网络层。** 1992 年 IETF 启动 IPng（IP Next Generation，下一代 IP 计划），1995 年 RFC 1883 提出 IPv6，1998 年 RFC 2460 成为标准（2017 年由 RFC 8200 取代）。IPv6 把地址从 32 位扩展到 128 位，取消广播改用组播和任播，并设计了 SLAAC（Stateless Address Autoconfiguration，无状态地址自动配置）让终端自己生成地址；NDP（Neighbor Discovery Protocol，邻居发现协议）负责邻居发现和地址解析。IPv6 的地址写法、地址类型和 NDP 是必考内容，Day 25 会系统展开，今天先记熟地址写法。

## 2. 术语逐个讲

### 2.1 ACL 与流量过滤

:::term ACL | Access Control List（访问控制列表）
一组按编号排列的规则（rule），每条写明允许（permit）还是拒绝（deny）、匹配什么报文。ACL 不产生动作，必须被引用才生效：接口上的 `traffic-filter`、NAT 的 `nat outbound` 等。华为按编号分四段：基本 2000～2999、高级 3000～3999、二层 4000～4999、自定义 5000～5999。
:::

:::term Wildcard Mask | 通配符掩码（反掩码）
与 IP 地址配合表示哪些位必须匹配、哪些位忽略的 32 位数。规则是：**0 表示这一位必须相同，1 表示这一位任意**。它等于子网掩码按位取反：`/24` 掩码 255.255.255.0 对应 0.0.0.255，单主机用 0.0.0.0，任意地址用 255.255.255.255。
:::

:::term Rule | Rule（规则）
ACL 里的一行条目，格式为 `rule [编号] permit|deny <匹配条件>`。编号不写时设备按步长（默认 5）生成 5、10……**匹配按编号从小到大进行，命中第一条就停止**；全部不匹配时报文命中末尾隐含的 deny any，被拒绝。
:::

:::term Basic ACL / Advanced ACL | Basic Access Control List / Advanced Access Control List（基本访问控制列表 / 高级访问控制列表）
基本 ACL（2000～2999）只能匹配源 IP 地址和分片标志，适合网段粗过滤；高级 ACL（3000～3999）可匹配源/目的 IP、协议号、源/目的端口、TCP（Transmission Control Protocol，传输控制协议）标志等，适合精细控制。放置原则：基本靠目的，高级靠源。
:::

:::term Traffic Filter | Traffic Filter（流量过滤）
把 ACL 应用到接口方向上的命令：接口下 `traffic-filter inbound acl 3000` 或 `traffic-filter outbound acl 3000`。**入方向**指报文从接口进入设备时过滤，**出方向**指报文从接口发出前过滤；ACL 没被引用就不会过滤流量。
:::

### 2.2 NAT 与转换表

:::term NAT | Network Address Translation（网络地址转换）
在私网与公网边界改写 IP 头以及传输层端口的技术。**源 NAT** 在出口把内网源地址替换成公网地址，回程按转换表换回来；**目的 NAT**（NAT Server）把访问公网地址的报文转给内网服务器。NAT 设备维护转换表（会话表），记录「内网地址:端口 ↔ 公网地址:端口」。
:::

:::term Static NAT / Dynamic NAT | Static Network Address Translation / Dynamic Network Address Translation（静态网络地址转换 / 动态网络地址转换）
静态 NAT 把一内网地址永久绑定到一公网地址（1:1），常用于对外发布服务器；动态 NAT 从公网地址池临时分配地址，不做端口转换（No-PAT，即不进行端口转换），池用完后新主机暂时无法转换。两者只换 IP 不换端口，每台主机占用一个公网地址。
:::

:::term NAPT | Network Address Port Translation（网络地址端口转换）
把源 IP 与源端口一起转换，让多台内网主机共用一个或少数几个公网地址：不同主机会话换成不同公网源端口，回程按「公网 IP:端口」查表还原。使用地址池时华为命令是 `nat outbound 2000 address-group 1`。
:::

:::term Easy IP | Easy IP（简单 IP，出接口地址复用）
华为对「直接借用出接口公网地址做 NAPT」的称呼：不建地址池，源 IP 统一换成出接口地址，靠源端口区分不同内网主机的会话。接口下一条 `nat outbound 2000` 即可，适合出口地址动态获取或只有一个公网地址的场景。
:::

:::term NAT Server | Network Address Translation Server（静态目的映射 / 服务器发布）
把「公网地址 + 端口」静态映射到「内网服务器地址 + 端口」，让外网主动访问内网服务。华为命令：`nat server protocol tcp global 198.51.100.1 80 inside 10.0.10.100 80`。源 NAT 是内网先发起，NAT Server 是外网先发起，映射必须预先配置，服务器网关也要指向 NAT 设备。
:::

### 2.3 DHCP 与租约

:::term DHCP | Dynamic Host Configuration Protocol（动态主机配置协议）
自动获取 IP 地址、掩码、网关、DNS 等配置的协议，基于 UDP（User Datagram Protocol，用户数据报协议），客户端用 68 端口、服务器用 67 端口。华为设备可作服务器、中继或客户端。地址以租约（Lease）形式分配，默认租期 1 天，租期过半开始续租。
:::

:::term DORA | Discover, Offer, Request, Acknowledge（DHCP 四步交互）
首次分配地址的四个报文：Discover、Offer、Request、Acknowledge。客户端广播找服务器，服务器给候选地址，客户端广播声明选择，服务器确认租约。后续续租只用 Request 和 Ack；服务器拒绝回 NAK（Negative Acknowledge，否定确认），客户端释放地址用 Release。
:::

:::term DHCP Relay | Dynamic Host Configuration Protocol Relay（动态主机配置协议中继）
客户端广播找服务器，路由器不转发广播；跨网段时要在网关接口配 `dhcp select relay` 并指定 `dhcp relay server-ip`。中继把广播转成单播发给服务器，并把 giaddr（Gateway IP Address，网关 IP 地址）填成收到请求的接口地址；服务器按 giaddr 选择对应网段的全局地址池，回包再由中继转回客户端。
:::

### 2.4 IPv6 与地址类型

:::term IPv6 | Internet Protocol version 6（互联网协议第 6 版）
下一代网络层协议，地址 128 位，写成 8 组四位十六进制数，组间用冒号分隔，如 `2001:db8:0:0:0:0:0:1`。首部固定 40 字节，取消广播改用组播和任播。常见类型：全球单播（`2000::/3`，文档示例用 `2001:db8::/32`）、链路本地（`fe80::/10`）、唯一本地（`fc00::/7`）、组播（`ff00::/8`）。
:::

:::term LLA | Link-Local Address（链路本地地址）
前缀 `fe80::/10`，每个启用 IPv6 的接口都会自动生成，只在本链路有效，**路由器不会把源或目的为链路本地地址的报文转发到其他链路**。它用于 NDP 地址解析与邻居发现；ping 链路本地地址时要指定出接口。
:::

:::term Double Colon | Double Colon Compression（双冒号压缩）
IPv6 地址里连续的全零组可以用 `::` 代替，但**整个地址中只能出现一次**，否则无法判断省略了几组零。每组前导零也可以省略（`0db8`→`db8`，`0001`→`1`）。`::1` 是环回地址，`::` 是未指定地址。
:::

:::term SLAAC | Stateless Address Autoconfiguration（无状态地址自动配置）
终端靠路由器的 RA（Router Advertisement，路由器通告）拿到 64 位前缀，再结合接口标识（EUI-64（Extended Unique Identifier 64-bit，64 位扩展唯一标识符）或随机生成）拼出 128 位地址，并用 DAD（Duplicate Address Detection，重复地址检测）确认不冲突。
:::

## 3. 核心机制一：ACL 的匹配与过滤方向

### 3.1 四段编号决定「能看什么」

| 类型 | 编号范围 | 能匹配的字段 | 典型用途 |
|---|---|---|---|
| 基本 ACL | 2000～2999 | 源 IP 地址、分片标志 | 粗粒度网段过滤、NAT 匹配源地址 |
| 高级 ACL | 3000～3999 | 源/目的 IP、协议号、源/目的端口、TCP 标志 | 精细业务控制、接口流量过滤 |
| 二层 ACL | 4000～4999 | 源/目的 MAC、以太帧类型等 | 二层帧过滤（了解） |
| 用户自定义 ACL | 5000～5999 | 自定义偏移的字节匹配 | 特殊匹配需求（了解） |

编号段决定能匹配哪些字段，真正让它生效的是 `traffic-filter`、`nat outbound` 等引用。同一条 ACL 有多条 rule，不写编号按默认步长 5 生成 5、10……编号只决定匹配顺序。

### 3.2 通配符：掩码取反，0 固定、1 任意

| 要匹配的范围 | 掩码 | 通配符 | 规则写法 |
|---|---|---|---|
| 单台主机 `10.0.10.100` | 255.255.255.255 | 0.0.0.0 | `source 10.0.10.100 0` |
| `/24` 网段 `10.0.10.0/24` | 255.255.255.0 | 0.0.0.255 | `source 10.0.10.0 0.0.0.255` |
| `/22` 网段 `172.16.12.0/22` | 255.255.252.0 | 0.0.3.255 | `source 172.16.12.0 0.0.3.255` |
| `/26` 网段 `192.168.10.64/26` | 255.255.255.192 | 0.0.0.63 | `source 192.168.10.64 0.0.0.63` |
| 任意地址 | 0.0.0.0 | 255.255.255.255 | `source any` |

算法就是掩码按位取反，或反过来想：**固定位写 0，可变位写 1**。通配符不要求 1 连续：`source 172.16.0.0 0.0.255.0` 表示前两段固定 172.16、第三段任意、第四段固定 0。基地址在通配符为 1 的位上写什么都不影响匹配，习惯写网段起始地址；遇到非连续通配符就把地址展开成二进制逐位判断。

### 3.3 规则顺序与隐含拒绝

报文按 rule 编号从小到大逐条比较：完全符合 → 执行 permit 或 deny 并**立即停止**；不符合 → 下一条；全部不匹配 → 命中末尾隐含的 `deny any` 被拒绝。顺序极其重要：

```
acl number 3000
 rule 5 deny ip source 10.0.20.0 0.0.0.255 destination 10.0.10.0 0.0.0.255
 rule 10 permit ip
```

如果把 `permit ip` 写成 rule 5、deny 写成 rule 10，所有访客报文会在第一条被放行，第二条永远轮不到；正确写法是**具体的 deny 在前，宽泛的 permit 在后**。配完用 `display acl 3000` 看 matches 计数验证命中了哪条。

### 3.4 traffic-filter 的方向怎么判断

方向站在接口看：报文**进入**设备时检查叫 `inbound`，**离开**设备前检查叫 `outbound`。先确认报文从哪个接口进、哪个接口出，再决定在哪拦住它。

| 需求 | 配置位置 | 方向与命令 |
|---|---|---|
| 拒绝访客访问办公网 | R1 接访客的 GE0/0/2（GigabitEthernet0/0/2，千兆以太网接口） | `traffic-filter inbound acl 3000` |
| 在出口统一拒绝去往某外网地址的流量 | R1 出口 GE0/0/1 | `traffic-filter outbound acl 3000` |
| 只允许办公网访问服务器 80 端口 | R1 接办公网的 GE0/0/0 | `traffic-filter outbound acl 3000` |

访客流量从 GE0/0/2 进入 R1，在入方向检查可以尽早丢弃；误配成 GE0/0/2 的 outbound，进入 R1 的访客报文不会被检查，限制失效。ACL 是无状态的，只挡去程时回程是另一个方向的独立报文，要按业务决定是否也过滤回程。放置原则上，基本 ACL 靠近目的，高级 ACL 靠近源。

## 4. 核心机制二：NAT 的四种形态与转换表

### 4.1 四种形态对比

| 形态 | 映射方式 | 公网地址需求 | 表项生成 | 华为命令示例 | 典型场景 |
|---|---|---|---|---|---|
| 静态 NAT | 一私网 IP ↔ 一公网 IP 永久绑定 | 每台主机 1 个 | 配置即存在 | `nat static global 198.51.100.30 inside 10.0.10.20` | 对外发布固定服务器 |
| 动态 NAT（No-PAT） | 从地址池临时借公网 IP，只换 IP 不换端口 | 池不小于同时转换的主机数 | 内网发起时分配，老化回收 | `nat outbound 2000 address-group 1 no-pat` | 地址池够用、保留源端口 |
| NAPT / Easy IP | 同时换源 IP 与源端口，可多对一 | Easy IP 只需 1 个出接口地址 | 内网首包动态建会话 | `nat outbound 2000`（Easy IP） | 员工上网、单一公网出口 |
| NAT Server | 公网 IP:端口 → 内网 IP:端口静态映射 | 至少 1 个公网地址，可多端口复用 | 配置即存在 | `nat server protocol tcp global 198.51.100.1 80 inside 10.0.10.100 80` | 外网访问内网服务器 |

静态和动态 NAT 只换 IP 不换端口；NAPT 换 IP 和端口，一个公网地址可承载多台主机；Easy IP 是不建池的 NAPT 特例；NAT Server 是目的映射。地址池用 `nat address-group 1 198.51.100.10 198.51.100.20`，出接口加 `no-pat` 为动态 NAT，不加为 NAPT；版本差异以 `?` 为准。

### 4.2 转换表长什么样

以 Easy IP 为例，`10.0.10.10` 用源端口 51234 访问 `203.0.113.1:443`，R1 会生成一条会话，回包靠它反向还原：

| 类型 | 内网侧 | 公网侧 | 协议 | 生成方式 | 回程处理 |
|---|---|---|---|---|---|
| Easy IP | 10.0.10.10:51234 | 198.51.100.1:1025 | TCP | 内网首包触发，动态生成 | 目的为 198.51.100.1:1025，查表还原为 10.0.10.10:51234 |
| 静态/动态 NAT | 10.0.10.20 / 10.0.10.21 | 198.51.100.30 / 198.51.100.11 | 任意 | 静态配置 / 首包动态分配 | 按 IP 一对一换回，动态表项老化回收 |
| NAT Server | 10.0.10.100:80 | 198.51.100.1:80 | TCP | 配置即存在 | 外网访问公网 80 时还原目的，回程把源换回公网 80 |

查看：`display nat session all` 看会话，`display nat server` 看目的映射，`display nat static` 看静态 NAT。NAT 不改应用层内容；表项老化或设备重启后连接会中断。

### 4.3 Easy IP 的工作过程与配置

内网主机 `10.0.10.10` 访问外网 `203.0.113.1`，包到达 R1 时源地址是私有地址：

1. R1 用 ACL 2000 匹配源 `10.0.10.0/24`，把源 IP 改成 `198.51.100.1`，源端口 51234 换成 1025，记录转换表项：`10.0.10.10:51234 ↔ 198.51.100.1:1025`；
2. 回包到达 R1 时目的地址是 `198.51.100.1:1025`，R1 查表把目的改回 `10.0.10.10:51234` 交给内网主机；
3. 多台内网主机同时上网时源 IP 都是 `198.51.100.1`，靠**不同的公网源端口**区分会话，这就是 NAPT 的核心。

```
acl number 2000
 rule 5 permit source 10.0.10.0 0.0.0.255
 rule 10 permit source 10.0.20.0 0.0.0.255
quit
interface GigabitEthernet0/0/1
 nat outbound 2000
```

`nat outbound 2000` 必须配在出接口 GE0/0/1 上。ACL 2000 里的 permit 表示「这些源要转换」，deny 或未匹配的流量只是**不转换**，仍按普通路由转发，不一定丢包——NAT 的 ACL 不是防火墙。ACL 漏了某网段时，那台主机能路由出去但公网回包找不到它。

### 4.4 NAT Server、静态 NAT 与动态 NAT

内网服务器 `10.0.10.100:80` 要对外提供网站，在 R1 出接口上配：

```
interface GigabitEthernet0/0/1
 nat server protocol tcp global 198.51.100.1 80 inside 10.0.10.100 80
```

外网访问 `198.51.100.1:80` 时，R1 把目的地址改成 `10.0.10.100:80` 交给服务器；服务器回包源地址是 `10.0.10.100`，R1 再换回 `198.51.100.1:80`。NAT Server 映射是静态的，外网可随时主动发起连接；它和 Easy IP 可同时存在，一个管内网出去、一个管外网进来。两侧端口可以不同，如公网 8080 映射内网 80。

静态 NAT 和动态 NAT 的配置对照：

```
nat address-group 1 198.51.100.10 198.51.100.20
acl number 2000
 rule 5 permit source 10.0.10.0 0.0.0.255
quit
interface GigabitEthernet0/0/1
 nat static global 198.51.100.30 inside 10.0.10.20
 nat outbound 2000 address-group 1 no-pat
```

`nat static` 把 `10.0.10.20` 固定映射到 `198.51.100.30`；`nat outbound ... no-pat` 从地址池动态分配公网地址，只换 IP 不换端口。本章实验只做 Easy IP + NAT Server，另外两种能识别即可。

:::warn 易错提醒
NAT Server 映射内网服务器真实端口；如果服务器网关没指向 R1，请求能到服务器但回包绕过 R1，外网访问会「请求到了、回包丢了」而超时。Easy IP 依赖源端口，单台主机并发连接数受端口数限制。
:::

## 5. 核心机制三：DHCP 的 DORA 四步与中继

### 5.1 DORA 四步与租约续期

客户端第一次获取地址（DORA）：

| 步骤 | 方向 | 报文 | 作用 |
|---|---|---|---|
| 1 | 客户端 → 服务器（广播） | DHCP Discover | 「有没有 DHCP 服务器？我需要地址」 |
| 2 | 服务器 → 客户端 | DHCP Offer | 「这个地址给你，掩码、网关、DNS、租期是这些」 |
| 3 | 客户端 → 服务器（广播） | DHCP Request | 「我要用你提供的这个地址」，同时告诉其他服务器「我没选你们」 |
| 4 | 服务器 → 客户端 | DHCP Ack | 「确认，租约生效」 |

首次获取时客户端还没有 IP，Discover 从 `0.0.0.0` 发往 `255.255.255.255`，封装在 UDP 68（客户端）与 67（服务器）之间。**Discover 和 Request 都是广播**；客户端同时收到多台服务器的 Offer 时只选一个，并在 Request 里广播声明，其余服务器收回候选地址。后续还有 **DHCP NAK**（拒绝，如地址已不在池里）和 **DHCP Release**（客户端主动释放地址）。

租期过半（T1，50%）时客户端**单播**向原服务器发 Request 续租，服务器回 Ack；到 87.5%（T2）仍未续上就改发广播找其他服务器；租期到 100% 停用该地址。

### 5.2 华为 DHCP 服务器配置

```
dhcp enable
ip pool office
 network 10.0.10.0 mask 255.255.255.0
 gateway-list 10.0.10.1
 excluded-ip-address 10.0.10.100 10.0.10.254
 dns-list 203.0.113.1
 lease day 1
quit
interface GigabitEthernet0/0/0
 ip address 10.0.10.1 24
 dhcp select global
```

`dhcp enable` 全局开启 DHCP；`ip pool` 建全局地址池；`network` 定义可分配网段，必须与接口网段一致；`gateway-list` 是下发的默认网关；`excluded-ip-address` 把服务器、打印机、网关等固定地址排除；`dns-list` 下发 DNS；`lease day 1` 设租期 1 天；接口下 `dhcp select global` 表示按接口网段找全局池。

另一种是**接口地址池**：接口下配 `dhcp select interface` 及 `dhcp server dns-list`、`dhcp server excluded-ip-address`，不建全局池，但只能给本接口直连网段分配；跨网段中继必须用全局池。

### 5.3 DHCP 中继：广播变单播

服务器和客户端不在同一网段时，要在客户端网关接口上配中继：

```
dhcp enable
interface GigabitEthernet0/0/2
 ip address 10.0.20.1 24
 dhcp select relay
 dhcp relay server-ip 10.0.10.2
```

中继过程：① 客户端广播 Discover；② 网关接口配 `dhcp select relay` 后，R1 把广播转成单播发往 `10.0.10.2`，并把 giaddr 填成收到请求的接口地址 `10.0.20.1`；③ 服务器按 giaddr 找到匹配 `10.0.20.0/24` 的全局地址池，给出 Offer 并发回中继；④ R1 把 Offer 转给客户端，后续 Request/Ack 同理。

要让中继成功，服务器 `10.0.10.2` 上还必须：建 `network 10.0.20.0 mask 255.255.255.0`、`gateway-list 10.0.20.1` 的全局地址池；有回到 `10.0.20.0/24` 的路由（下一跳 `10.0.10.1` 或 `10.0.20.1`）；中继侧全局执行 `dhcp enable`。三个常见坑：服务器用了接口地址池、服务器没有回程路由、中继接口忘开 `dhcp enable`。这里的 `10.0.10.2` 只是语法示意，本章实验里 R1 自己当服务器，不需要中继。

## 6. 核心机制四：IPv6 地址写法、类型与链路本地地址

### 6.1 128 位地址怎么写

IPv6 地址 128 位，写成 8 组、每组 4 位十六进制数，组间用冒号分隔，例如 `2001:0db8:0000:0000:0000:0000:0000:0001`。前缀长度用 `/` 标注；标准局域网前缀是 `/64`（64 位网络前缀 + 64 位接口标识），主机路由用 `/128`。

### 6.2 两条简写规则

规则一：每组**前导零可以省略**，`0db8` 写成 `db8`，`0001` 写成 `1`；组内末尾的零不能省，`0100` 不能写成 `1`。规则二：**连续的全零组可以用一次 `::` 代替**，可以压缩一组或多组，但整个地址只能出现一次 `::`，否则无法判断省略了几组。

| 完整写法 | 合法简写 | 说明 |
|---|---|---|
| `2001:0db8:0000:0000:0000:0000:0000:0001` | `2001:db8::1` | 前导零省略，连续 5 组零用 `::` |
| `2001:0db8:0000:0000:0001:0000:0000:0001` | `2001:db8::1:0:0:1` 或 `2001:db8:0:0:1::1` | 有两段连续零，只能压缩其中一段 |
| `fe80:0000:0000:0000:0200:5eff:fe00:0101` | `fe80::200:5eff:fe00:101` | 链路本地地址常见形态 |
| `0000:0000:0000:0000:0000:0000:0000:0001` | `::1` | 环回地址（`::` 是未指定地址） |

判断合法性看三点：换算后总组数必须等于 8 组；`::` 不能出现两次，`2001:db8::1::2` 非法；不能出现三个连续冒号，`2001:db8:::1` 非法。`2001:db8:0:0:1:0:0:1` 可写成 `2001:db8::1:0:0:1` 或 `2001:db8:0:0:1::1`，不能两段零各用一个 `::`。

### 6.3 地址类型、无广播与 fe80 链路本地地址

| 类型 | 前缀 | 含义 |
|---|---|---|
| 全球单播（Global Unicast Address） | `2000::/3` | 公网可路由的单播地址，文档示例用 `2001:db8::/32` |
| 链路本地（Link-Local Address，LLA） | `fe80::/10` | 每个接口自动生成，只在本链路有效 |
| 唯一本地（Unique Local Address，ULA） | `fc00::/7` | 类似 IPv4 私网，不在公网路由 |
| 组播（Multicast） | `ff00::/8` | 一对多，用来取代广播 |
| 环回 / 未指定 | `::1` / `::` | 本机环回 / 尚未配置地址 |

**IPv6 没有广播。** IPv6 没有广播地址和广播机制，需要一对多时用组播：链路本地所有节点 `ff02::1`、所有路由器 `ff02::2`、邻居发现用被请求节点组播 `ff02::1:ffxx:xxxx`，DHCPv6（Dynamic Host Configuration Protocol for IPv6，IPv6 动态主机配置协议）也发往组播 `ff02::1:2`。

**fe80 开头的是链路本地地址。** 每个启用 IPv6 的接口自动生成一个 `fe80::/10` 地址，接口标识常见 EUI-64 或随机形式。它只在本链路有效，路由器不会把源或目的为链路本地地址的报文转发到其他链路，不能跨网段或上公网；它用于邻居发现和路由协议邻居建立。ping 链路本地地址要指定出接口，`display ipv6 interface brief` 会同时显示全球单播地址和自动生成的 `fe80::` 地址。

### 6.4 IPv6 基本配置与地址获取方式

华为设备开启 IPv6 两步：系统视图 `ipv6` 全局开启，接口下 `ipv6 enable` 并配 `ipv6 address 2001:db8:1::1 64`。终端自动获取地址主要有两条路：**SLAAC** 靠 RA（Router Advertisement，路由器通告）携带前缀，终端用 EUI-64（Extended Unique Identifier 64-bit，64 位扩展唯一标识符）或随机数生成接口标识，再用 DAD（Duplicate Address Detection，重复地址检测）确认不冲突；**DHCPv6** 由服务器分配地址或 DNS 等参数，RA 的 M 标志决定是否使用有状态 DHCPv6。

## 7. 实验：出口 Easy IP + ACL + NAT Server + DHCP

这个实验用 eNSP（Enterprise Network Simulation Platform，企业网络仿真平台）搭建，命令以常见的 VRP（Versatile Routing Platform，通用路由平台）版本为例，不同版本用 `?` 核对。

### 7.1 拓扑、地址规划与业务需求

业务场景：办公终端 PC1（PC = Personal Computer，个人计算机）由 DHCP 自动获取地址，财务部小张用它访问 `203.0.113.1`；访客终端 PC2 只允许上互联网，不能访问办公网 `10.0.10.0/24`；外网主机要能访问 Web 服务器 `10.0.10.100` 的 80 端口。`GE0/0/0` 是 GigabitEthernet0/0/0 的简写。

```
PC1 办公 10.0.10.10/24(DHCP) ── GE0/0/0 ─ R1 ── GE0/0/1 198.51.100.1/30 ── 198.51.100.2/30 GE0/0/0 ─ R2 ── LoopBack0 203.0.113.1/32
Server 10.0.10.100/24(静态) ──┘（接 GE0/0/0 所在网段）             │ GE0/0/2 10.0.20.1/24
PC2 访客 10.0.20.10/24（DHCP）──────────────────────────────────────┘
```

| 设备 | 接口 | 地址/掩码 | 说明 |
|---|---|---|---|
| R1 | GE0/0/0 | 10.0.10.1/24 | 办公网网关，DHCP 服务器 |
| R1 | GE0/0/2 | 10.0.20.1/24 | 访客网网关 |
| R1 | GE0/0/1 | 198.51.100.1/30 | 出口，做 Easy IP 与 NAT Server |
| R2 | GE0/0/0 | 198.51.100.2/30 | 模拟运营商与互联网 |
| R2 | LoopBack0 | 203.0.113.1/32 | 模拟互联网上的服务器 |
| PC1 | — | DHCP 获取（10.0.10.0/24） | 办公终端 |
| Server | — | 10.0.10.100/24，网关 10.0.10.1 | 内网 Web 服务器 |
| PC2 | — | DHCP 获取（10.0.20.0/24） | 访客终端 |

R2 直连 `198.51.100.0/30`，不需要回程路由，也不需要知道两个内网网段——公网链路上只出现 `198.51.100.1`，这是 NAT 生效的直接证据。

### 7.2 命令对照表

| 命令 | 作用 | 关键点 |
|---|---|---|
| `dhcp enable` | 全局开启 DHCP | 系统视图配置一次 |
| `ip pool office` | 创建全局地址池 | 中继场景必须用全局池 |
| `network` / `gateway-list` / `excluded-ip-address` | 地址池网段、网关、排除范围 | 网段与接口一致，排除固定地址 |
| `dhcp select global` / `relay` | 接口选择全局池 / 中继 | 中继配合 `dhcp relay server-ip` |
| `nat outbound 2000` | 出接口启用 Easy IP | 只有 ACL 选中的源被转换 |
| `traffic-filter inbound acl 3000` | 接口入方向过滤 | 方向站在接口看 |
| `nat server protocol tcp global ... inside ...` | 配置 NAT Server | 前公网地址端口，后内网地址端口 |
| `display ip pool name office used` | 查看已分配地址 | 看已用地址与租期 |
| `display acl 3000` | 查看规则与命中计数 | 看 matches |
| `display nat session all` / `display nat server` | 查看动态会话 / 静态映射 | 验证 NAT 表项 |
| `ipv6 enable` / `ipv6 address ... 64` | 接口开启 IPv6 / 配地址 | 全局先配 `ipv6` |

### 7.3 第 1 步：R1 基础配置与 DHCP

```
system-view
sysname R1
dhcp enable
ip pool office
 network 10.0.10.0 mask 255.255.255.0
 gateway-list 10.0.10.1
 excluded-ip-address 10.0.10.100 10.0.10.254
 dns-list 203.0.113.1
quit
ip pool guest
 network 10.0.20.0 mask 255.255.255.0
 gateway-list 10.0.20.1
 excluded-ip-address 10.0.20.100 10.0.20.254
 dns-list 203.0.113.1
quit
interface GigabitEthernet0/0/0
 ip address 10.0.10.1 24
 dhcp select global
interface GigabitEthernet0/0/2
 ip address 10.0.20.1 24
 dhcp select global
interface GigabitEthernet0/0/1
 ip address 198.51.100.1 30
quit
ip route-static 0.0.0.0 0.0.0.0 198.51.100.2
```

这段配置建 `office` 和 `guest` 两个全局池，`network` 分别匹配 GE0/0/0 与 GE0/0/2 的网段；`excluded-ip-address` 把 `.100`～`.254` 留作固定地址；`dhcp select global` 让接口按自身网段找池；默认路由指向 R2。Server 手工配 `10.0.10.100/24`、网关 `10.0.10.1`。

验证：PC1、PC2 改为 DHCP，终端 `ipconfig` 应分别拿到 `10.0.10.x`、`10.0.20.x` 地址、掩码 `255.255.255.0`、网关 `.1` 和 DNS `203.0.113.1`；R1 上 `display ip pool name office used` 能看到已分配地址、MAC 和租期。

### 7.4 第 2 步：Easy IP 让内网出网

```
acl number 2000
 rule 5 permit source 10.0.10.0 0.0.0.255
 rule 10 permit source 10.0.20.0 0.0.0.255
quit
interface GigabitEthernet0/0/1
 nat outbound 2000
```

ACL 2000 放行办公与访客两个源网段，通配符 `0.0.0.255` 匹配整个 `/24`；`nat outbound 2000` 配在出口 GE0/0/1，表示源地址匹配 ACL 2000 的报文借用 `198.51.100.1` 做 Easy IP。

验证：PC1 `ping 203.0.113.1` 应通；R1 `display nat session all` 能看到 `10.0.10.x:端口` 转换成 `198.51.100.1:端口` 的会话；在 R1 的 GE0/0/1 抓包，源地址已是 `198.51.100.1`。此时 PC2 也能 ping 通 `203.0.113.1`，说明 NAT 不做访问控制。

### 7.5 第 3 步：ACL 限制访客访问办公网

```
acl number 3000
 rule 5 deny ip source 10.0.20.0 0.0.0.255 destination 10.0.10.0 0.0.0.255
 rule 10 permit ip
quit
interface GigabitEthernet0/0/2
 traffic-filter inbound acl 3000
```

rule 5 拒绝访客到办公网的流量；rule 10 兜底放行其余流量，没有它访客上互联网也会被隐含 deny 丢掉。应用在 GE0/0/2 的 inbound，访客报文进入 R1 时就被检查，不影响 PC1 与 R1 自身流量；方向写成 outbound 则检查不到进入 R1 的访客报文。

验证：PC2 `ping 10.0.10.100` 超时（命中 rule 5）；PC2 `ping 203.0.113.1` 仍通（命中 rule 10）；PC1 `ping 10.0.10.100` 正常（不经过 GE0/0/2）。`display acl 3000` 中 rule 5 与 rule 10 的 matches 都随测试增加。

### 7.6 第 4 步：NAT Server 发布内网服务器

先在 Server 上启用 HTTP（Hypertext Transfer Protocol，超文本传输协议）服务（eNSP 的 Server 设备勾选 HttpServer 并指定根目录），确认服务器网关是 `10.0.10.1`，然后在 R1 上配置：

```
interface GigabitEthernet0/0/1
 nat server protocol tcp global 198.51.100.1 80 inside 10.0.10.100 80
```

`protocol tcp` 只映射 TCP 80；`global 198.51.100.1 80` 是公网侧地址端口，`inside 10.0.10.100 80` 是内网服务器地址端口。外网访问 `198.51.100.1:80` 时 R1 把目的改成 `10.0.10.100:80`，服务器回包时 R1 再把源换回 `198.51.100.1:80`。

验证：在 R2 上执行 `telnet 198.51.100.1 80` 应能建立连接（版本不支持带端口时，可用外网终端打开 `http://198.51.100.1` 看到服务器页面）；R1 上 `display nat server` 能看到 `198.51.100.1:80 → 10.0.10.100:80`。

### 7.7 第 5 步：IPv6 地址小练习

在 R2 的 LoopBack0 上体验 IPv6 地址配置（不影响现有 IPv4 业务）：

```
ipv6
interface LoopBack0
 ipv6 enable
 ipv6 address 2001:db8::1 64
quit
display ipv6 interface brief
```

全局 `ipv6` 开启协议栈；接口下 `ipv6 enable` 自动生成链路本地地址，`ipv6 address 2001:db8::1 64` 配置全球单播地址。`display ipv6 interface brief` 应看到 `2001:db8::1/64` 和 `fe80::` 开头的链路本地地址；`ping ipv6 2001:db8::1` 验证本机协议栈。链路本地地址只在本地链路有效，ping 时要指定出接口。

### 7.8 验证现象汇总与排错清单

| 步骤 | 验证命令/操作 | 预期现象 |
|---|---|---|
| DHCP | PC1/PC2 `ipconfig`；R1 `display ip pool name office used` | 分别拿到 10.0.10.x / 10.0.20.x，池中显示已用地址 |
| Easy IP | PC1 `ping 203.0.113.1`；R1 `display nat session all` | ping 通，会话显示 10.0.10.x:端口 → 198.51.100.1:端口 |
| ACL 过滤 | PC2 `ping 10.0.10.100`、`ping 203.0.113.1`；R1 `display acl 3000` | 前者不通、后者通，rule 5 与 rule 10 的 matches 均增长 |
| NAT Server | R2 `telnet 198.51.100.1 80`；R1 `display nat server` | 能建立连接，映射为 198.51.100.1:80 → 10.0.10.100:80 |
| IPv6 | R2 `display ipv6 interface brief`；`ping ipv6 2001:db8::1` | 看到 2001:db8::1/64 与 fe80:: 地址，ping 通 |

常见故障按症状排查：

1. **终端拿不到地址**：查 `dhcp enable`、全局池 `network` 是否匹配接口网段、接口是否配 `dhcp select global`、`excluded-ip-address` 是否排空；终端确认选 DHCP 且链路 Up。
2. **有地址但 ping 不通外网**：`display ip routing-table` 看默认路由是否指向 `198.51.100.2`；`display acl 2000` 看是否漏源网段；`display nat session all` 无会话或源仍是私网地址，说明 `nat outbound` 没配在出接口或 ACL 未匹配。
3. **配了 NAT 但公网侧仍看到私网地址**：确认 `nat outbound 2000` 在 GE0/0/1 而不是内网接口，ACL 的 permit 网段与实际源地址一致。
4. **访客仍能访问办公网**：查 `traffic-filter inbound acl 3000` 是否挂在 GE0/0/2、方向是否写反、deny 是否排在 permit 前；matches 不增长说明流量没被检查到。
5. **外网访问不了 NAT Server**：查 Server 网关是否为 `10.0.10.1`、HTTP 是否监听 80、`display nat server` 映射是否存在、公网端口是否写错；请求到了但回包没回 R1 就重点查服务器网关。
6. **IPv6 看不到地址**：查全局 `ipv6` 与接口 `ipv6 enable` 是否都配了；`display ipv6 interface brief` 中 `fe80::` 地址应自动出现，手工地址要核对前缀长度与拼写。

## 8. 考点与必背

| 等级 | 要掌握的内容 |
|---|---|
| **★★★ 必须背** | ACL 四段编号（基本 2000～2999、高级 3000～3999、二层 4000～4999、用户自定义 5000～5999）；通配符 0 固定、1 任意；ACL 小编号先匹配、命中即停、末尾隐含 deny；`traffic-filter` 方向判断；NAT 四形态（静态、动态 No-PAT、NAPT/Easy IP、NAT Server）；Easy IP 用源端口；NAT Server 语法与方向；DHCP DORA 四步与端口 67/68、Discover 与 Request 广播、中继转单播填 giaddr；IPv6 128 位、8 组四位十六进制、`::` 只出现一次、无广播、`fe80::/10` 链路本地 |
| **★★ 会用** | 基本 ACL 靠目的、高级 ACL 靠源；通配符与非连续通配符计算；`display acl`、`display nat session all`、`display nat server`、`display nat static`、`display ip pool`；全局/接口地址池与 `excluded-ip-address`；DHCP 中继配置与排错；NAT 的 ACL 只选流量不做过滤；IPv6 地址压缩与常见前缀 |
| **★ 了解** | 包过滤历史与 RFC 1631/1918/2131/8200 大致年份；NAT 对端到端的影响；静态 NAT 与 NAT Server 差异；SLAAC、EUI-64、DAD、RA 概念；DHCPv6 与 `ff02::1:2` |

### 8.1 记忆口诀

- **「通配零固定，一任意；先小号，先匹配，先停」**：通配符与匹配顺序。
- **「基本靠目的，高级靠源头」**：放置原则；进来是 inbound、出去是 outbound。
- **「出网 NAPT 借地址，进网 Server 做映射；静态动态只换 IP，No-PAT 不换端口」**：NAT 四形态。
- **「Discover、Offer、Request、Ack；Discover 和 Request 都广播，中继变单播」**：DHCP 获取与中继。
- **「双冒号只一次，前导零可省；没有广播用组播，fe80 不出链路」**：IPv6 写法与链路本地。

:::exam 考试速记
ACL 题先看编号判断类型（2000 段只看源，3000 段可看目的与端口），按 rule 编号顺序逐条模拟，命中即停，末尾别忘隐含 deny；方向题先判断报文从哪个接口进、哪个接口出。NAT 题先判方向：源 NAT 是内网发起、会话动态生成；静态 NAT 与 NAT Server 配置后一直存在；多台主机共用一个公网地址找源端口和 NAPT/Easy IP，外网访问内网 80 找 NAT Server 与服务器网关。DHCP 记住客户端 68、服务器 67，Discover 和 Request 是广播，中继转单播并靠 giaddr 选池。IPv6 先数 `::` 次数和组数，再记 128 位、无广播、fe80 不跨链路。
:::

### 8.2 高频易错点清单

| <span class="mark-bad">常见误解</span> | <span class="mark-good">正确理解</span> |
|---|---|
| 通配符和子网掩码一样，1 表示必须匹配 | 通配符与掩码相反：0 表示必须相同，1 表示忽略 |
| ACL 配好就生效，规则全部不匹配时默认放行 | ACL 必须被 `traffic-filter`、`nat outbound` 等引用才生效；末尾隐含 deny any，不匹配的报文被拒绝 |
| 把 permit 规则写在 deny 前面也没关系 | 按编号顺序匹配、命中即停，宽泛的 permit 会「罩住」后面的 deny |
| `traffic-filter` 方向随便选，配在接口上就行 | 方向站在接口看：进入检查是 inbound，发出前检查是 outbound，写反会漏过滤 |
| `nat outbound` 引用的 ACL 是防火墙，配了 NAT 就能出网 | ACL 只挑选哪些源被转换，未匹配的流量仍按普通路由转发；出网还要默认路由且 ACL 包含内网网段 |
| Easy IP 用目的端口区分会话，NAT Server 靠内网先发起才生成表项 | Easy IP 用源端口区分；NAT Server 是静态映射，配置后一直存在；服务器网关必须指向 NAT 设备 |
| DHCP Request 是单播，中继把广播转成组播 | 首次获取时 Request 是广播；中继把广播转单播发给服务器并填 giaddr；续租 T1 才单播 |
| IPv6 地址里可以出现两个 `::`，fe80 可以跨网段访问 | 双冒号全地址只能出现一次；fe80::/10 只在本地链路有效，路由器不会转发；IPv6 没有广播 |

## 9. 自测题（3 题） {#quiz}

**1.【单选】** 管理员希望允许源网段 `172.16.12.0/22` 访问服务器 `198.51.100.10` 的 TCP 443 端口，在高级 ACL 中这条规则应写成：

A. `rule 5 permit tcp source 172.16.12.0 0.0.0.255 destination 198.51.100.10 0 destination-port eq 443`  
B. `rule 5 permit tcp source 172.16.12.0 0.0.3.255 destination 198.51.100.10 0.0.0.0 destination-port eq 443`  
C. `rule 5 permit tcp source 172.16.12.0 255.255.252.0 destination 198.51.100.10 0 destination-port eq 443`  
D. `rule 5 permit tcp source 172.16.12.0 0.0.3.255 destination 198.51.100.10 255.255.255.255 destination-port eq 443`

**2.【单选】** 关于 NAT 与 DHCP，下列说法正确的是：

A. Easy IP 把内网源地址转换成出接口公网地址，并用目的端口区分不同内网主机的会话  
B. NAT Server 的表项是内网主机主动访问外网时才动态生成的  
C. DHCP 客户端首次获取地址时，Discover 和 Request 报文都是广播  
D. DHCP 中继把客户端的广播报文转成组播发给 DHCP 服务器

**3.【多选】** 关于 IPv6 地址，下列说法正确的有：

A. `2001:0db8:0000:0000:0000:0000:0000:0001` 可以压缩为 `2001:db8::1`  
B. `fe80::1` 是链路本地地址，不能被路由器转发到其他链路  
C. 一个 IPv6 地址中可以同时使用两个 `::` 来压缩两段连续的零  
D. IPv6 地址长度是 128 位，写成 8 组四位十六进制数

## 自测题答案与解析 {#quiz-answers}

**1. 答案：B。** `/22` 的掩码是 255.255.252.0，取反得通配符 0.0.3.255；目的主机精确匹配，通配符 0.0.0.0，并加 `destination-port eq 443`。A 的 0.0.0.255 只匹配 `/24`；C 把掩码直接当通配符；D 的目的通配符 255.255.255.255 表示任意目的，约束失效。

**2. 答案：C。** 客户端首次获取地址时 Discover 和 Request 都是广播：Discover 发现服务器，Request 告知所有服务器自己的选择。A 错在 Easy IP 靠**源端口**区分会话；B 错在 NAT Server 是静态映射，不依赖内网先发起；D 错在 DHCP 中继把广播转成**单播**发给服务器。

**3. 答案：A、B、D。** A 正确：去掉前导零并用一次 `::` 压缩连续零组；B 正确：链路本地地址 fe80::/10 只在本地链路有效，路由器不会转发到其他链路；D 正确：IPv6 为 128 位，写成 8 组四位十六进制数。C 错误：双冒号全地址只能出现一次，否则无法还原省略的零组数量。

---

**下一章预告**：Day 7 是第 1 周的周测与复盘，用 10 道题检验前六天的内容：网络模型、子网划分、VLAN（Virtual Local Area Network，虚拟局域网）、STP（Spanning Tree Protocol，生成树协议）、静态路由、ACL/NAT/DHCP/IPv6。今天先把「ACL 顺序、NAT 方向、DHCP 四步、IPv6 双冒号」这四条记牢，周测里它们出现频率最高。
