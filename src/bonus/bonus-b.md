# 加餐 B · 补丁课七讲 {#bonus-b}

<p class="chapter-sub">URPF = Unicast Reverse Path Forwarding（单播逆向路径转发）<br/>NTP = Network Time Protocol（网络时间协议）<br/>GRE = Generic Routing Encapsulation（通用路由封装）<br/>BFD = Bidirectional Forwarding Detection（双向转发检测）<br/>GR / NSF / NSR = Graceful Restart / Non-Stop Forwarding / Non-Stop Routing</p>

:::key 一句话记住
七个「补丁」配置不复杂，但考试和排错常遇到：**URPF** 用源地址反查路由，严格模式比对入接口，松散模式只查可达；**端口安全**限 MAC 数量并触发 protect / restrict / shutdown，定位是接入控制；**NTP** 用 UDP 123 和 stratum 分层同步；**GRE** 协议号 47，能载组播、不加密、多 24 字节；**BFD** 毫秒级检测通断，自己不选路；**GR** 靠邻居 Helper，**NSF** 保转发，**NSR** 靠双主控热备；**CloudCampus / CloudFabric / CloudWAN** 对应园区、数据中心、广域，由 **iMaster NCE** 承载，**SDN** 是架构。
:::

:::note 范围提示
七个专题在 HCIP-Datacom Core（H12-821）里分散出现：URPF、端口安全在安全基础，NTP 在网络管理，GRE 在隧道基础，BFD 在可靠性，GR / NSF / NSR 在路由协议可靠性部分，方案名词常见于综合选型题。每讲适合当工具卡片：先记为什么需要和副作用，再记命令与考点。
:::

## 第 1 讲 URPF：用「反向查路由」防源地址伪造

### 1.1 为什么需要 URPF

IP（Internet Protocol，互联网协议）转发只看目的地址，不检查源地址真伪，攻击者可伪造源 IP 发动反射攻击、绕过基于源地址的 ACL（Access Control List，访问控制列表）。入口过滤思想见 RFC（Request for Comments，互联网标准文档）2827 和 RFC 3704。**URPF**（Unicast Reverse Path Forwarding，单播逆向路径转发）收包时拿**源 IP** 反查单播路由表，看回包给该源地址应从哪个口走，再与实际入接口比对。

### 1.2 术语卡

:::term URPF | Unicast Reverse Path Forwarding（单播逆向路径转发）
接口入方向用源 IP 反查单播路由表：strict 要求反向出接口等于入接口，loose 只要求路由可达；只查转发报文，本机流量不检查。
:::

:::term RPF | Reverse Path Forwarding（逆向路径转发）
沿源地址反向找路的检查思想；组播 RPF 检查入接口是否为去往组播源的最优出接口，用于防环，不是安全功能。
:::

### 1.3 原理与两种模式

接口收到报文后，设备以源 IP 为目的地址查单播路由表（实际查 FIB（Forwarding Information Base，转发信息库）），得到反向出接口，再按模式判断：

| 模式 | 检查条件 | 防伪造能力 | 适用场景 | 风险 |
|---|---|---|---|---|
| **严格 strict** | 反向出接口必须等于入接口 | 较强 | 路由对称的单出口网络、运营商接入边缘 | 非对称、多出口、汇总、默认路由时误丢 |
| **松散 loose** | 路由表存在该源地址即可 | 较弱 | 多出口、非对称路由、多归属 | 冒用真实存在的源地址拦不住 |

**默认路由默认不参与 RPF 匹配**，需要匹配时加 `allow-default-route`（以设备版本为准）。

### 1.4 四种典型翻车场景

| 场景 | 典型现象与原因 | 处理 |
|---|---|---|
| **非对称路由** | 时通时不通：去程走 A 口、回程从 B 口进，反查出接口 A ≠ 入接口 B | 改 loose、调路由使往返对称，或不在不对称边界开 strict |
| **多出口负载分担** | 部分连接失败：等价路由使反查落点与回程入接口不一致 | 用 loose，或用策略路由固定回程出口 |
| **路由汇总** | 明细网段合法却被丢：只有指向 A 口的汇总路由，合法源实际从 B 口进 | 检查边界保留明细路由，或改 loose |
| **只有默认路由（最隐蔽）** | 本机 ping 正常、下面终端全上不了网：默认路由默认不匹配；允许匹配后严格模式也按默认路由出接口比对，其他接口进入的转发流量全被丢 | 检查边界要有回程明细路由；此接口别开 strict |

URPF 不检查本机发起的流量，所以路由器自己 ping 正常、只有转发中断，容易误判成路由、NAT（Network Address Translation，网络地址转换）或网关故障；企业出口一般不开严格模式，运营商边缘常用 loose。

### 1.5 命令语法与最小实验

华为接口命令示例（不同 VRP（Versatile Routing Platform，通用路由平台）版本参数支持不同，**以设备版本为准**，可用 `?` 确认）：

```
system-view
interface GigabitEthernet0/0/0
 urpf strict
quit
```

```
interface GigabitEthernet0/0/0
 urpf loose allow-default-route
```

`urpf strict` / `urpf loose` 挂在接口视图，只对入方向生效；`allow-default-route` 让默认路由也可参与匹配，不是所有版本都支持。

最小实验：R1 为出口，GE0/0/0 接 R3（`10.0.1.1/24` 对 `10.0.1.3/24`），GE0/0/1 接上游 R2（`10.0.12.1/24` 对 `10.0.12.2/24`），R1 只有默认路由指向 `10.0.12.2`；R2 有 LoopBack0 `10.255.0.2/32` 和回程路由 `10.0.1.0/24 → 10.0.12.1`；R3 有 LoopBack1 `192.0.2.99/32` 模拟伪造源。

R1：

```
system-view
sysname R1
interface GigabitEthernet0/0/0
 ip address 10.0.1.1 24
interface GigabitEthernet0/0/1
 ip address 10.0.12.1 24
quit
ip route-static 0.0.0.0 0 10.0.12.2
```

R2：

```
system-view
sysname R2
interface GigabitEthernet0/0/0
 ip address 10.0.12.2 24
interface LoopBack0
 ip address 10.255.0.2 32
quit
ip route-static 10.0.1.0 24 10.0.12.1
```

R3：

```
system-view
sysname R3
interface GigabitEthernet0/0/0
 ip address 10.0.1.3 24
interface LoopBack1
 ip address 192.0.2.99 32
quit
ip route-static 0.0.0.0 0 10.0.1.1
```

在 R1 的 GE0/0/0 配 `urpf strict` 后验证：R3 `ping 10.255.0.2` 应通；R3 `ping -a 192.0.2.99 10.255.0.2` 模拟伪造源，该地址只有默认路由且默认不参与匹配，请求在入方向被丢，抓包看不到。可用 `display ip routing-table 192.0.2.99` 预判反查，`display current-configuration interface GigabitEthernet0/0/0` 核对配置。改 `urpf strict allow-default-route` 后反查命中默认路由出接口 GE0/0/1，仍与入接口不一致被丢；改 `urpf loose allow-default-route` 只查可达就会转发（伪造源没有回包，放行与否看抓包）。

### 1.6 易错点

| <span class="mark-bad">误解</span> | <span class="mark-good">正解</span> |
|---|---|
| URPF 检查所有流量，本机 ping 也会被拦 | 只检查入方向转发报文，本机流量不经过检查 |
| 只有默认路由时开 URPF 没关系 | 默认路由默认不匹配；允许匹配后严格模式也按默认路由接口比对，大片转发流量被丢 |

### 1.7 考点等级与出题角度

| 等级 | 要掌握的内容 |
|---|---|
| **★★★ 必须背** | 严格模式要求反向出接口等于入接口；松散模式只查可达；默认路由默认不匹配；非对称与只有默认路由最易误丢 |
| **★★ 会用** | 接口下 `urpf strict` / `urpf loose` 的位置与方向；`display ip routing-table` 预判反查；企业出口与运营商边缘部署差异 |
| **★ 了解** | RFC 2827 / RFC 3704；`allow-default-route` 等版本相关参数 |

常见出题角度：给拓扑或路由表，问严格模式为何误丢、为什么「本机通、下面不通」，先找入接口与反查出接口。

## 第 2 讲 端口安全：限制谁能接、能学几个 MAC

### 2.1 为什么需要端口安全

接入端口容易出现私接小交换机或 Hub、未授权终端接入、盗用 MAC、伪造海量源 MAC 泛洪。802.1X 需要终端配合，对哑终端不友好；**端口安全**（Port Security）作为轻量二层接入控制出现，限制端口能学几个 MAC 或只允许指定 MAC，违规时执行保护动作。

**端口安全的真实作用是接入控制，不是防 MAC 泛洪的主力**。真实交换机 MAC（Media Access Control，媒体访问控制）地址表有 8K–32K 条，私接一台 8 口交换机带几台电脑撑不满；真正的 MAC 泛洪用工具伪造海量随机源 MAC 占满表项。端口安全主要解决一个办公位只允许授权设备、防私接和防未授权接入。

### 2.2 术语卡

:::term Port Security | Port Security（端口安全）
华为交换机接口下的二层接入控制：限制端口 MAC 数量（`port-security max-mac-num`，缺省 1），支持粘滞学习，违规动作有 protect / restrict / shutdown；不检查 IP-MAC 对应。
:::

:::term Sticky MAC | Sticky MAC Address（粘滞 MAC 地址）
开启 `port-security mac-address sticky` 后端口把学到的动态 MAC 转为粘滞表项并据此校验接入；不按普通动态 MAC 老化，重启是否保留以版本为准。
:::

:::term IPSG | IP Source Guard（IP 源地址防护）
接入口或 VLAN（Virtual Local Area Network，虚拟局域网）上检查入向 IP 报文的源 IP、源 MAC、端口与绑定表是否一致；DAI（Dynamic ARP Inspection，动态 ARP 检测）检查 ARP（Address Resolution Protocol，地址解析协议）报文源 IP、源 MAC，二者都依赖 DHCP（Dynamic Host Configuration Protocol，动态主机配置协议）Snooping（DHCP 侦听）绑定表。
:::

### 2.3 保护动作与配合关系

端口安全按「学习—计数—超限—动作」工作：学到的 MAC 达到 `max-mac-num` 后，再来新 MAC 即判违规。

| 参数 / 动作 | 含义 | 效果 |
|---|---|---|
| `port-security enable` | 接口下开启端口安全 | 不开则其他参数不生效 |
| `port-security max-mac-num N` | 端口最多学习的 MAC 数 | 缺省为 **1**；工位有 IP 电话加电脑可放宽到 2 |
| `protect` | 丢弃违规报文 | 静默丢弃、不告警，端口保持 Up |
| `restrict` | 丢弃并告警 | 丢违规报文并记录日志/告警，适合多数办公场景 |
| `shutdown` | 关闭端口 | 端口进入 error-down，最严格，需人工或自动恢复 |
| `port-security mac-address sticky` | 粘滞学习 | 把合法 MAC 固定为粘滞表项 |

与 DHCP Snooping、IPSG、DAI 是不同层次，不能互相替代：DHCP Snooping 侦听 DHCP 报文，建立 IP-MAC-VLAN-端口绑定表，上联口配 `trusted`、接入口非信任，防止私接 DHCP 服务器；IPSG 按绑定表检查入向 IP 报文的源 IP、源 MAC、端口；DAI 按绑定表检查 ARP 报文的源 IP、源 MAC；静态 IP 终端要配静态绑定，否则合法流量会被丢。

### 2.4 命令语法与最小实验

```
system-view
sysname SW1
vlan 10
 quit
interface GigabitEthernet0/0/1
 port link-type trunk
 port trunk allow-pass vlan 10
 dhcp snooping trusted
interface GigabitEthernet0/0/2
 port link-type access
 port default vlan 10
 port-security enable
 port-security max-mac-num 2
 port-security protect-action restrict
 port-security mac-address sticky
 dhcp snooping enable
 ip source check user-bind enable
 arp anti-attack check user-bind enable
```

参数解释：`port-security enable` 是接口级开关；`max-mac-num 2` 允许 IP 电话加一台电脑两个 MAC，缺省是 1；`protect-action restrict` 表示第 3 个 MAC 出现时丢弃并告警，换成 `protect` 只丢不告警，换成 `shutdown` 则端口 error-down；`mac-address sticky` 固定合法终端；上联口开 `dhcp snooping trusted`，接入口开 IPSG（`ip source check user-bind enable`）和 DAI（`arp anti-attack check user-bind enable`），后两条以设备版本为准。

最小实验：让 PC（Personal Computer，个人计算机）通过 GE0/0/2 自动获取地址并确认能 ping 通网关；`display mac-address` 查看 GE0/0/2 的粘滞表项；再改 PC 的 MAC 或换终端接入，观察 restrict 时新终端不通并出现告警，改成 shutdown 时端口 error-down、原 PC 也断网。验证命令：`display port-security`（部分版本支持 `display port-security interface GigabitEthernet0/0/2`）、`display mac-address`、`display interface GigabitEthernet0/0/2`、`display dhcp snooping user-bind all`。

### 2.5 易错点

| <span class="mark-bad">误解</span> | <span class="mark-good">正解</span> |
|---|---|
| 私接 8 口交换机带几台电脑就能撑满 MAC 表触发泛洪 | MAC 表有 8K–32K 条，几台设备填不满；真实泛洪靠工具伪造海量源 MAC，端口安全定位是接入控制 |
| `protect` 会关端口，`shutdown` 只丢包告警 | protect 静默丢弃，restrict 丢弃并告警，shutdown 才置端口为 error-down |


### 2.6 考点等级与出题角度

| 等级 | 要掌握的内容 |
|---|---|
| **★★★ 必须背** | 三种保护动作差异；`max-mac-num` 缺省 1；端口安全定位是接入控制；与 DHCP Snooping、IPSG、DAI 的分工 |
| **★★ 会用** | `port-security enable`、`max-mac-num`、`protect-action`、`mac-address sticky`；`display mac-address`、`display port-security` 验证 |
| **★ 了解** | 粘滞 MAC 老化、error-down 自动恢复、手工绑定；与 802.1X 的区别 |

常见出题角度：给端口配置问违规后果，或判断「私接交换机能否撑满 MAC 表」；记住端口安全管 MAC 数量，IPSG/DAI 管 IP-MAC 与 ARP。

## 第 3 讲 NTP：让全网设备对上表

### 3.1 为什么需要 NTP

路由器、交换机、服务器各自用本地时钟，时间一长会漂移，导致日志时间对不上、故障无法关联、证书校验失败、计费审计不可信。**NTP**（Network Time Protocol，网络时间协议）是最常用的时间同步协议之一，现行 NTPv4 规范为 RFC 5905；它用 UDP（User Datagram Protocol，用户数据报协议）**123** 端口，按层级（stratum）把参考时钟逐级分发，并多次交换带时间戳的报文估算时延、逐步校准。

### 3.2 术语卡

:::term NTP | Network Time Protocol（网络时间协议）
基于 UDP 123 的时间同步协议，角色有客户端、服务器、对等体和广播/组播源；用多个时间戳估算偏差与往返时延，只同步时间，不认证身份。
:::

:::term Stratum | Stratum Level（时钟层级）
stratum 0 是参考时钟（原子钟、GPS（Global Positioning System，全球定位系统）等），不直接发报文；直连参考时钟对外服务的是 stratum 1，逐级递增；合法 1–15，越小越权威，16 表示未同步/不可用。
:::

### 3.3 工作模式与时间不准的四个后果

| 模式 | 华为命令（示意） | 交互方式 | 适用场景 |
|---|---|---|---|
| 服务器/客户端 | `ntp-service unicast-server x.x.x.x` | 客户端请求，单向同步 | 最常见 |
| 对等体 | `ntp-service unicast-peer x.x.x.x` | 双方对等交换，可互相校正 | 多台服务器冗余互备 |
| 广播/组播 | 服务端与客户端配置（视版本） | 服务端周期发送，客户端接收 | 局域网大量设备 |
| 本机参考源 | `ntp-service refclock-master <stratum>` | 本机时钟当参考源 | 实验或外接 GPS 服务器 |

层级越多精度通常越差，但 NTP 每次重新测量往返时延，不会简单累加传输误差。工程上选一对服务器互为主备，其他设备指向它们；可启用 NTP 认证（两端相同 key-id 和密钥）防伪造，并用 ACL 限制来源。

| 后果 | 具体表现 | 为什么麻烦 |
|---|---|---|
| **日志与告警对不上** | 设备日志时间相差数分钟甚至数小时 | 同一故障落在不同时间点，无法关联 |
| **证书与认证失败** | 证书有效期校验失败；时间窗认证票据被拒 | 合法证书被判失效，登录、隧道失败 |
| **计费与审计失真** | 计费话单、上网日志、审计时间错误 | 对账与合规审计失据，证据链不完整 |
| **时间戳与计划任务错乱** | 备份、证书轮换、定时任务错点执行 | 任务漏跑或重复，事件顺序错乱 |

### 3.4 命令语法与最小实验

R2：

```
system-view
sysname R2
interface GigabitEthernet0/0/0
 ip address 10.0.12.2 24
quit
ntp-service enable
ntp-service refclock-master 2
```

R1：

```
system-view
sysname R1
interface GigabitEthernet0/0/0
 ip address 10.0.12.1 24
quit
ntp-service enable
ntp-service unicast-server 10.0.12.2
ntp-service source-interface GigabitEthernet0/0/0
```

R2 作 NTP 服务器，R1 作客户端。`ntp-service enable` 启用 NTP 服务（部分版本默认开启）；`refclock-master 2` 把本机时钟设为参考源、对外宣告层级 2，实验里没有真实原子钟才这样做，生产环境应指向真实服务器并冗余；`unicast-server 10.0.12.2` 指定上游服务器，工作在服务器/客户端模式；`source-interface` 指定发 NTP 报文的源接口，避免对端路由或 ACL 不认。

验证：`display ntp-service status` 查看时钟状态、stratum、参考源，客户端同步完成后状态应为 synchronized 一类，stratum 通常比服务器大 1；`display ntp-service sessions` 查看会话与同步状态。同步需要服务器可达、UDP 123 放行并等待若干轮询周期。

### 3.5 易错点

| <span class="mark-bad">误解</span> | <span class="mark-good">正解</span> |
|---|---|
| NTP 用 TCP（Transmission Control Protocol，传输控制协议）123 端口 | 使用 UDP 123，ACL 和防火墙要放行 UDP 123 |
| stratum 越大越权威；stratum 0 是普通服务器 | 数值越小越权威；0 是参考时钟，直连参考时钟对外服务的是 1；合法 1–15，16 表示未同步或不可用 |
| 配了 `unicast-server` 就立刻同步 | 还需服务器可达、UDP 123 放行、服务器已同步并等待轮询周期，状态显示 synchronized 才算完成 |

### 3.6 考点等级与出题角度

| 等级 | 要掌握的内容 |
|---|---|
| **★★★ 必须背** | UDP 123；stratum 0–15 有效、16 不可用、数值越小越权威；`ntp-service unicast-server` 模式；时间不准对日志、证书、计费审计、定时任务的影响 |
| **★★ 会用** | `ntp-service enable`、`refclock-master`、`source-interface`；`display ntp-service status` 与 `sessions` 验证；三种模式差异 |
| **★ 了解** | RFC 5905；NTP 认证算法与 key-id；层级过多导致精度下降 |

常见出题角度：考 UDP 123、stratum 方向、服务器/客户端模式，或结合日志错乱、证书失败问部署什么协议。

## 第 4 讲 GRE：把一种协议装进另一种协议

### 4.1 为什么需要 GRE

企业两个私网站点通过公网互联时，内网是 RFC 1918 私网地址，公网只路由公网地址；有时还要在站点间跑 OSPF（Open Shortest Path First，开放最短路径优先）等会发组播/广播的路由协议，或承载 IPv6（Internet Protocol version 6，互联网协议第 6 版）测试流量。**GRE**（Generic Routing Encapsulation，通用路由封装，RFC 2784，RFC 2890 增加 Key、序列号等扩展）把原始报文整个包起来，外面套新的 IP 头，外层 IP 协议号填 **47**。它协议透明、能载组播、配置简单，但本身不加密。

### 4.2 术语卡

:::term GRE | Generic Routing Encapsulation（通用路由封装）
把任意三层协议报文封装进 IP 报文的隧道协议，外层 IP 协议号 47；基本 GRE 头 4 字节，加外层 IPv4（Internet Protocol version 4，互联网协议第 4 版）头 20 字节共 24 字节开销；不加密，保密需另配加密协议。
:::

:::term IPSec | Internet Protocol Security（互联网协议安全）
标准的 IP 层安全协议族，用 ESP（Encapsulating Security Payload，封装安全载荷）/AH（Authentication Header，认证头）配合 IKE（Internet Key Exchange，互联网密钥交换）提供加密、完整性和认证；原生主要保护单播 IP，不擅载组播，与 GRE 组合成 GRE over IPSec。
:::

:::term MTU | Maximum Transmission Unit（最大传输单元）
链路可承载的最大 IP 报文长度，以太网默认 1500 字节。GRE 基本封装加 24 字节，有效 MTU 降为 1476；超限会分片或丢弃，表现为小包通、大包不通。
:::

### 4.3 封装结构、代价与 GRE over IPSec

```
+------------------+-------------------+----------------------+
| 外层 IPv4 头      | GRE 头（4~8 字节） | 原始报文（IPv4/IPv6等）|
| 20 字节           |                   |                      |
+------------------+-------------------+----------------------+
       外层 IP 协议号 = 47
```

两端各建虚拟 Tunnel 接口，指定 `tunnel-protocol gre`、`source`（本端外层源地址）和 `destination`（对端外层目的地址），再配 IP 地址并跑路由。外层 IP 头在公网逐跳转发；GRE 头的 Protocol Type 标明内层协议。

| 特性 / 代价 | 说明 | 应对 |
|---|---|---|
| **多出 24 字节** | 1500 MTU 上有效 MTU 变 1476，大包可能分片或丢，小包通大包卡住 | 配 `tcp adjust-mss`（常见 1400 或 1420），或适当调整 MTU |
| **不加密** | 公网可直接看到内层 IP 和载荷 | 用 GRE over IPSec 加密整个 GRE 报文 |
| **依赖底层路由** | source 与 destination 必须在公网互相可达，否则 Tunnel 起不来 | 先配公网接口和路由，两端地址成对配置 |

**GRE 与 IPSec 能力互补**：IPSec 原生面向点对点单播 IP，不能直接加密组播/广播，无法单独承载 OSPF 组播；GRE 能封装组播、广播、IPv6 和路由协议，但不加密。**GRE over IPSec** 先用 GRE 把原始报文封成外层单播 IP 报文（协议号 47），再用 IPSec 加密，兼顾组播承载与机密性。

### 4.4 命令语法与最小实验

R1、R2 通过模拟公网 `203.0.113.0/24` 互联，两侧内网为 `10.0.1.0/24`、`10.0.2.0/24`，GRE 隧道为 `10.10.10.0/24`：R1 用 `203.0.113.1/24`、`10.0.1.1/24`、Tunnel `10.10.10.1/24`；R2 用 `203.0.113.2/24`、`10.0.2.1/24`、Tunnel `10.10.10.2/24`。

R1：

```
system-view
sysname R1
interface GigabitEthernet0/0/0
 ip address 10.0.1.1 24
interface GigabitEthernet0/0/1
 ip address 203.0.113.1 24
interface Tunnel0/0/0
 tunnel-protocol gre
 source 203.0.113.1
 destination 203.0.113.2
 ip address 10.10.10.1 24
quit
ip route-static 10.0.2.0 24 10.10.10.2
```

R2：

```
system-view
sysname R2
interface GigabitEthernet0/0/0
 ip address 10.0.2.1 24
interface GigabitEthernet0/0/1
 ip address 203.0.113.2 24
interface Tunnel0/0/0
 tunnel-protocol gre
 source 203.0.113.2
 destination 203.0.113.1
 ip address 10.10.10.2 24
quit
ip route-static 10.0.1.0 24 10.10.10.1
```

参数解释：`interface Tunnel0/0/0` 是虚拟隧道接口，编号两端可不同；`tunnel-protocol gre` 指定 GRE 封装；`source`、`destination` 是本端与对端外层 IP，必须互相可达且成对配置，用 LoopBack 作 source 时要保证公网有路由；`ip address` 是隧道内层地址；静态路由让私网流量走隧道，也可改跑 OSPF。验证：`display ip interface brief` 看 Tunnel 是否 up/up；`display ip routing-table` 看私网路由下一跳是否为隧道；`display interface Tunnel0/0/0` 看封装与 MTU；两侧终端互 ping，遇到小包通大包不通时在 Tunnel 接口试 `tcp adjust-mss 1400`（以设备版本为准）。

### 4.5 易错点

| <span class="mark-bad">误解</span> | <span class="mark-good">正解</span> |
|---|---|
| GRE 自带加密，协议号 47，可以替代 IPSec | GRE 本身不加密，只做封装；保密需 GRE over IPSec 或其他加密机制 |
| GRE 只能封 IPv4 单播，不能载组播和 IPv6 | GRE 对载荷透明，可载组播、广播、IPv6 和路由协议，正好与 IPSec 互补 |
| GRE 多 24 字节但不影响大包 | 1500 − 20 − 4 = 1476，大包会分片或丢弃，应调 MSS 或 MTU |

### 4.6 考点等级与出题角度

| 等级 | 要掌握的内容 |
|---|---|
| **★★★ 必须背** | GRE 协议号 47；封装为外层 IP 头 + GRE 头 + 原报文；能载组播/广播/路由协议；不加密；基本开销 24 字节、MTU 1500 → 1476；GRE over IPSec 组合逻辑 |
| **★★ 会用** | `tunnel-protocol gre`、`source`、`destination`、Tunnel 地址与路由配置；`display ip interface brief`、`display interface Tunnel` 验证；`tcp adjust-mss` 排错 |
| **★ 了解** | RFC 2784 / RFC 2890；GRE 可选校验和、Key、序列号；IPSec ESP/AH 与 IKE 职责 |

常见出题角度：给「私网互连 + 跑 OSPF 组播 + 要加密」选 GRE、IPSec 还是 GRE over IPSec；或算封装后的有效 MTU。

## 第 5 讲 BFD：毫秒级发现转发故障

### 5.1 为什么需要 BFD

路由协议自带的检测以秒计：OSPF 默认 Hello 10 秒、Dead 40 秒；BGP（Border Gateway Protocol，边界网关协议）默认 Keepalive 60 秒、Hold 180 秒；静态路由没有协议邻居，只靠接口 Down 感知，中间传输设备故障而两端接口仍 Up 时可能几分钟甚至永远不切换。**BFD**（Bidirectional Forwarding Detection，双向转发检测，RFC 5880，单跳控制报文见 RFC 5881）两端毫秒级互发检测报文，连续若干次收不到就判定路径故障，并通知上层协议联动。BFD 只报告通断，不做路由决策。

### 5.2 术语卡

:::term BFD | Bidirectional Forwarding Detection（双向转发检测）
独立于路由协议的轻量故障检测协议，快速检测两端转发路径；控制报文 UDP 3784（单跳）/4784（多跳），Echo 走 UDP 3785；只通知联动对象，不改变路由表。
:::

:::term BFD Session | BFD Session（BFD 会话）
两台设备间的检测关系，用本地/远端标识符标识；参数为 `min-tx-interval`、`min-rx-interval`、`detect-multiplier`；对称时检测时间 = `min-rx × multiplier`，如 100 毫秒 × 3 = 300 毫秒。
:::

### 5.3 检测时间与联动机制

| 机制 | 默认检测时间 / 依据 | 备注 |
|---|---|---|
| OSPF | Dead 40 秒（Hello 10 秒 × 4） | 广播、点对点网络默认值 |
| BGP | Hold 180 秒（Keepalive 60 秒 × 3） | 会话切换很慢 |
| 静态路由 | 永不通过协议检测 | 只感知直连接口 Down |
| VRRP（Virtual Router Redundancy Protocol，虚拟路由器冗余协议） | Master 失效约 3 秒级 | 可用 BFD 联动加速 |
| BFD | 毫秒级，由参数协商决定 | 只检测与通知，不选路 |

三个参数：`min-tx-interval`（本端期望最小发送间隔）、`min-rx-interval`（本端期望最小接收间隔）、`detect-multiplier`（检测倍数，默认常为 3）。实际发送间隔取「本端 min-tx」与「对端 min-rx」的较大值；检测时间 = 协商后的接收间隔 × 检测倍数。两端对称时 **检测时间 = min-rx × multiplier**，如 100 毫秒 × 3 = 300 毫秒；两端参数不同则先取协商后的较大接收间隔再乘。

常见联动（两端都要配合，命令以设备版本为准）：

| 联动对象 | 华为配置（示意） | 效果 |
|---|---|---|
| 静态路由 | `ip route-static 10.255.0.2 32 10.0.12.2 track bfd-session r1r2` | 会话 Down 时静态路由撤销，备份路由浮上来 |
| OSPF | `ospf 1` 下 `bfd all-interfaces enable` | 邻居毫秒级感知故障 |
| BGP | `bgp 65001` 下 `peer 10.0.12.2 bfd enable` | 邻居快速断开，切备用出口 |
| VRRP | 接口下 `vrrp vrid 1 track bfd-session r1r2` | Master 上行故障时快速降优先级 |

**BFD 只报告通断、不做路由决策**：会话 Down 后撤销静态路由、断开 OSPF 邻居还是复位 BGP 会话，由上层协议决定。OSPF/BGP 的 BFD 通常要求两端都启用。

### 5.4 命令语法与最小实验

R1、R2 直连 `10.0.12.0/24`，R2 有 LoopBack0 `10.255.0.2/32`，R1 配一条经 R2 的静态路由并绑定 BFD。

R1：

```
system-view
sysname R1
interface GigabitEthernet0/0/0
 ip address 10.0.12.1 24
quit
bfd
quit
bfd r1r2 bind peer-ip 10.0.12.2 source-ip 10.0.12.1
 discriminator local 1
 discriminator remote 2
 min-tx-interval 100
 min-rx-interval 100
 detect-multiplier 3
 commit
quit
ip route-static 10.255.0.2 255.255.255.255 10.0.12.2 track bfd-session r1r2
```

R2：

```
system-view
sysname R2
interface GigabitEthernet0/0/0
 ip address 10.0.12.2 24
interface LoopBack0
 ip address 10.255.0.2 32
quit
bfd
quit
bfd r1r2 bind peer-ip 10.0.12.1 source-ip 10.0.12.2
 discriminator local 2
 discriminator remote 1
 min-tx-interval 100
 min-rx-interval 100
 detect-multiplier 3
 commit
quit
```

参数解释：`bfd <名称> bind peer-ip <对端> source-ip <本端>` 创建静态会话；两端 `discriminator local/remote` 要互相指向，R2 的 local 对应 R1 的 remote；`min-tx-interval`、`min-rx-interval` 单位为毫秒，`detect-multiplier` 为倍数，`commit` 提交后会话才生效，很多版本漏了它不会 Up（细节以设备版本为准）。验证：`display bfd session all` 看状态是否为 Up，`display bfd session all verbose` 看标识符、间隔和检测时间；`display ip routing-table 10.255.0.2` 看静态路由是否存在。在 R2 上删除 BFD 会话（如 `undo bfd r1r2`）模拟故障，R1 会话变 Down、静态路由被撤销；恢复配置后路由回来。若 BFD 报文被 ACL 拦截，会出现数据能通但 BFD Down 的误判，需放行 UDP 3784/4784。

### 5.5 易错点

| <span class="mark-bad">误解</span> | <span class="mark-good">正解</span> |
|---|---|
| BFD 能自己算路并切换，可以替代 OSPF | BFD 只快速检测并通知上层，不做路由决策；切换由静态路由、OSPF、BGP、VRRP 完成 |
| 检测时间 = `min-tx × detect-multiplier` | 对称配置下是 `min-rx × detect-multiplier`；发送间隔影响的是对端检测时间 |
| BFD 只在一端配置就行 | 静态会话两端都要建，discriminator 互相对应；协议联动通常也要求两端启用 |

### 5.6 考点等级与出题角度

| 等级 | 要掌握的内容 |
|---|---|
| **★★★ 必须背** | OSPF 40 秒、BGP 180 秒、静态路由不主动检测；检测时间 = `min-rx × multiplier`（协商后的接收间隔）；BFD 只检测通知不选路；四类联动方向 |
| **★★ 会用** | `bfd`、`bind peer-ip ... source-ip ...`、`discriminator`、`commit`、`track bfd-session`、`bfd all-interfaces enable`、`peer ... bfd enable`（以设备版本为准） |
| **★ 了解** | RFC 5880/5881/5883；UDP 3784/4784/3785；BFD 认证、会话状态 Down/Init/Up |

常见出题角度：给三个参数算检测时间；或问「接口没 Down、静态路由不切换」加什么机制；记住 BFD 不选路。

## 第 6 讲 GR / NSF / NSR：控制面重启，转发不中断

### 6.1 为什么需要它们

设备升级软件、重启协议进程、主控板倒换时，控制平面会重启，OSPF 邻居超时断开、BGP 会话复位，邻居撤销路由并重新收敛，期间丢包甚至断网。三种「不间断」技术分别是：**GR**（Graceful Restart，平滑重启）、**NSF**（Non-Stop Forwarding，不间断转发）、**NSR**（Non-Stop Routing，不间断路由）。OSPF GR 由 RFC 3623 定义，BGP GR 由 RFC 4724 定义；NSF、NSR 更多是平台能力。区分它们要问三句：邻居知不知道、转发面停不停、有没有双主控。

### 6.2 术语卡

:::term GR | Graceful Restart（平滑重启）
协议级平滑重启：设备通知邻居在 Restart Time 内保留路由，邻居作为 Helper 把路由标为陈旧但不撤销，直到重启设备重新建邻刷新；超时则撤销。需要邻居支持并充当 Helper。
:::

:::term NSF | Non-Stop Forwarding（不间断转发）
转发面能力：控制面重启、协议进程重启或主控倒换期间，转发面继续按原 FIB（Forwarding Information Base，转发信息库）转发；不是协议，不与邻居交互，常与 GR 配合，主控板倒换通常需双主控或冗余转发面。
:::

:::term NSR | Non-Stop Routing（不间断路由）
双主控控制面热备份：主备主控实时同步路由、协议和邻居状态，主控倒换时备板直接接管，**邻居完全无感知**，不需要邻居配合；需要双主控，额外占用处理器和内存。
:::

### 6.3 三者对比与典型场景

| 维度 | GR | NSF | NSR |
|---|---|---|---|
| **本质** | 协议级平滑重启，与邻居协商保留路由 | 转发面能力，按旧 FIB 继续转发 | 双主控控制面热备，同步路由与邻居状态 |
| **需要邻居配合吗** | 需要，邻居支持 GR 并充当 Helper | 不需要，不与邻居交互 | 不需要，邻居无感知，不要求邻居支持 GR |
| **需要双主控吗** | 不需要（协议进程重启即可）；主控板倒换靠冗余转发面 | 通常需要（主控倒换/控制面故障时） | 需要，双主控是热备前提 |
| **转发是否中断** | 不中断（依赖转发面保留）；单主控整机重启不能保证 | 不中断，这正是 NSF 目标 | 不中断 |
| **典型场景** | 软件升级、协议进程重启，邻居支持 GR/Helper | 主控板倒换、控制面故障保持转发 | 双主控核心升级或倒换，邻居多、邻居不支持 GR |

一句话区分：**GR 跟邻居打招呼「帮我留路」，NSF 让转发面继续干活，NSR 不用打招呼、备板无缝接管**。GR 能力需协议协商，Helper 保留陈旧路由，Restart Time 超时仍撤销；NSR 热备协议状态，倒换后继续发 Hello/Keepalive，邻居无感知。

### 6.4 命令语法与最小验证

OSPF 开启 GR：

```
system-view
ospf 1
 graceful-restart
quit
```

BGP 开启 GR：

```
system-view
bgp 65001
 graceful-restart
quit
```

OSPF 开启 NSR：

```
system-view
ospf 1
 non-stop-routing
quit
```

BGP 开启 NSR：

```
system-view
bgp 65001
 non-stop-routing
quit
```

参数解释：`graceful-restart` 在 OSPF/BGP 视图下开启本协议平滑重启，部分版本还有 Restart Time、Helper 相关参数（以设备版本为准）；`non-stop-routing` 开启 NSR，要求双主控，单主控和普通模拟器无法体现效果。验证：两端配 `graceful-restart` 后用 `display ospf brief` 看 GR 能力；触发协议重启（如 `reset ospf process`）观察邻居是否保持；NSR 在双主控设备上做主备倒换，用 `display ospf peer`、`display bgp peer` 看邻居是否保持、建立时长是否连续。普通路由器通常无双主控，无法完整模拟 NSR。

### 6.5 易错点

| <span class="mark-bad">误解</span> | <span class="mark-good">正解</span> |
|---|---|
| GR 不需要邻居配合，本机配了就行 | GR 需要邻居支持并充当 Helper，在 Restart Time 内保留路由；邻居不支持时达不到平滑重启效果 |
| NSR 也需要邻居支持 GR，否则倒换时邻居会断 | NSR 靠双主控热备路由与邻居状态，邻居无感知，不需要邻居配合，但需要双主控 |
| NSF 和 NSR 是同一个东西 | NSF 是转发面不间断转发能力；NSR 是双主控控制面热备技术 |

### 6.6 考点等级与出题角度

| 等级 | 要掌握的内容 |
|---|---|
| **★★★ 必须背** | GR 需要邻居 Helper；NSR 靠双主控热备、邻居无感知、不需要邻居配合；NSF 是转发面能力；对比表的「需邻居配合 / 需双主控 / 转发是否中断」 |
| **★★ 会用** | OSPF/BGP 下 `graceful-restart`、`non-stop-routing` 的配置位置；`display ospf peer`、`display bgp peer`、`display ospf brief` 验证；典型场景选型 |
| **★ 了解** | RFC 3623、RFC 4724；Restart Time 与 Helper 超时；NSR 的资源开销与平台依赖 |

常见出题角度：判断 GR/NSF/NSR 区别，或给双主控核心升级场景问选 GR 还是 NSR；先问邻居、双主控、转发三件事。

## 第 7 讲 企业网络方案名词：听得懂方案，才做得好设计

### 7.1 为什么需要认识这些名词

综合题和方案选型题常出现 CloudCampus、CloudFabric、CloudWAN、iMaster NCE、SDN 这类方案级名词。它们不是新协议，而是把交换机、路由器、无线、安全、数据中心技术按场景组合成解决方案，再用控制器和云平台统一管理。记住主线：**CloudCampus / CloudFabric / CloudWAN 分别覆盖园区、数据中心、广域**，背后由 **iMaster NCE** 平台的不同子产品提供管理、控制与分析；**SDN**（Software-Defined Networking，软件定义网络）是架构思想，不是某一款具体产品。

### 7.2 术语卡

:::term SDN | Software-Defined Networking（软件定义网络）
一种架构思想：控制面与转发面分离，集中控制器掌握全局视图并下发策略，通过可编程接口开放能力；不等于某款硬件或平台，iMaster NCE 是其实现平台之一。
:::

:::term CloudCampus | CloudCampus Solution（云园区网络解决方案）
华为园区场景云化网络方案，设备上云后由 iMaster NCE-Campus 统一配置、认证和监控，技术底座包括 VLAN、VRRP、MSTP（Multiple Spanning Tree Protocol，多生成树协议）、堆叠和无线漫游。
:::

:::term CloudFabric | CloudFabric Solution（云数据中心网络解决方案）
华为数据中心网络方案，底座为 Spine-Leaf（叶脊）、VXLAN（Virtual eXtensible LAN，可扩展虚拟局域网）、EVPN（Ethernet VPN，以太网虚拟专用网）、ECMP（Equal-Cost Multi-Path，等价多路径），由 iMaster NCE-Fabric 管理。
:::

:::term CloudWAN | CloudWAN Solution（云广域网络解决方案）
华为广域网方案，常结合 SD-WAN（Software-Defined Wide Area Network，软件定义广域网）在专线、互联网等多链路混合承载，由 iMaster NCE-WAN 管理与控制。
:::

:::term iMaster NCE | iMaster Network Cloud Engine（网络云化引擎）
华为企业网络统一云化管理与控制平台，负责设备纳管、配置下发、策略编排和分析运维；子产品有 NCE-Campus（园区）、NCE-Fabric（数据中心）、NCE-WAN（广域）、NCE-CampusInsight（园区体验分析）。
:::

### 7.3 场景与方案对照

| 业务场景 | 对应方案 | 控制器/平台 | 技术底座 |
|---|---|---|---|
| 办公园区、分支办公网、无线覆盖 | **CloudCampus** | iMaster NCE-Campus | VLAN、STP（Spanning Tree Protocol，生成树协议）/MSTP、VRRP、iStack/CSS（Intelligent Stack / Cluster Switch System，堆叠/集群）、无线漫游 |
| 数据中心服务器区、云资源池 | **CloudFabric** | iMaster NCE-Fabric | Spine-Leaf、VXLAN、EVPN、ECMP、分布式网关 |
| 总部与多分支广域互联、多链路选路 | **CloudWAN** | iMaster NCE-WAN | SD-WAN、MPLS（Multiprotocol Label Switching，多协议标签交换）、GRE/IPSec 隧道、应用识别与策略路由 |
| 园区体验分析、故障预测 | CloudCampus 场景的智能分析 | iMaster NCE-CampusInsight | Telemetry（网络遥测）采集、大数据分析 |
| 多张网络统一纳管与自动化 | 统一平台 | **iMaster NCE** | 设备纳管、配置模板、策略编排 |

易混点：**SDN 是架构不是产品**，iMaster NCE 是实现 SDN 理念的平台但不等于 SDN；**Campus 管园区、Fabric 管数据中心、WAN 管广域**；NCE 子产品与方案一一对应（Campus/Fabric/WAN 分别对应园区/数据中心/广域，CampusInsight 做园区体验分析）；**方案不替代基础技术**，园区仍要配 VLAN、VRRP 和路由，数据中心仍要跑 underlay 路由和 VXLAN/EVPN。

### 7.4 命令片段与最小实验

方案级名词没有「一条命令跑通」，但设备上云纳管有配置入口。以下命令随设备型号和版本变化，**以设备版本和部署手册为准**，先用 `?` 查看：

```
system-view
sysname BR-R1
cloud-mng controller ip-address 192.0.2.10 port 10020
quit
display current-configuration | include cloud-mng
display version
```

`cloud-mng controller ip-address ... port ...` 指定设备注册的控制器地址和端口，`192.0.2.10` 是文档示例地址，端口常见为 10020，实际以部署为准；部分版本还要先执行 `cloud-mng enable` 或通过 DHCP 选项下发地址。`display version` 查看版本，上云前要核对 ESN（Equipment Serial Number，设备序列号）。最小验证：设备到控制器可达后，在 iMaster NCE 设备列表看到上线，下发测试配置后在设备上用 `display current-configuration` 看到变化。

### 7.5 易错点

| <span class="mark-bad">误解</span> | <span class="mark-good">正解</span> |
|---|---|
| SDN 就是 iMaster NCE 这款产品，买了 NCE 就完成 SDN | SDN 是控制与转发分离、集中控制、可编程的架构思想；iMaster NCE 是承载这种思想的平台产品 |
| CloudCampus 管数据中心，CloudFabric 管园区，CloudWAN 管无线 | Campus 是园区，Fabric 是数据中心，WAN 是广域；无线属于园区场景的一部分 |
| 设备上云后底层 VLAN、路由、VRRP 就不用配了 | 云平台自动化的是配置、监控与编排，底层转发协议仍需设计和运行；方案是技术组合 |

### 7.6 考点等级与出题角度

| 等级 | 要掌握的内容 |
|---|---|
| **★★★ 必须背** | 场景与方案对应：园区 → CloudCampus（NCE-Campus），数据中心 → CloudFabric（NCE-Fabric），广域 → CloudWAN（NCE-WAN），园区体验分析 → NCE-CampusInsight；SDN 是架构不是产品 |
| **★★ 会用** | iMaster NCE 定位与子产品分工；SD-WAN 多链路与应用选路；Spine-Leaf、VXLAN/EVPN 与 CloudFabric 的关联；设备注册思路 |
| **★ 了解** | 华为企业产品线命名与方案的关系；Telemetry 与智能运维；云管理端口与部署差异 |

常见出题角度是**配对题**：办公/无线/接入 → Campus；服务器/云资源池/Spine-Leaf → Fabric；多分支/专线/应用选路 → WAN；统一纳管 → NCE；体验分析 → NCE-CampusInsight。

## 考点与必背（加餐 B 汇总）

| 等级 | 要掌握的内容 |
|---|---|
| **★★★ 必须背** | URPF 严格模式比对反向出接口与入接口、松散只查可达、默认路由默认不匹配且只有默认路由最易翻车；端口安全 `max-mac-num` 默认 1、protect / restrict / shutdown、定位是接入控制；NTP 用 UDP 123、stratum 0 参考时钟/1–15 有效/16 不可用、越小越权威；GRE 协议号 47、不加密、可载组播、基本开销 24 字节、MTU 1500 → 1476、GRE over IPSec；BFD 检测时间 = `min-rx × multiplier`、只检测通知不选路、OSPF 40 秒/BGP 180 秒/静态路由不主动检测；GR 靠邻居 Helper、NSF 是转发面能力、NSR 靠双主控热备邻居无感知；CloudCampus/CloudFabric/CloudWAN 对应园区/数据中心/广域，SDN 是架构不是产品 |
| **★★ 会用** | `urpf strict/loose`、`port-security enable/max-mac-num/protect-action/mac-address sticky`、`ntp-service enable/unicast-server/source-interface`、`tunnel-protocol gre`、`source/destination`、BFD 会话与 `track bfd-session`、`graceful-restart`、`non-stop-routing` 的视图位置与验证命令；DHCP Snooping + IPSG/DAI 的配合；iMaster NCE 子产品分工 |
| **★ 了解** | RFC 2827/3704、RFC 5905、RFC 2784/2890、RFC 5880/5881、RFC 3623/4724；NTP 认证与轮询；BFD Echo 与 UDP 3784/4784/3785；粘滞 MAC 老化与 error-down 自动恢复；GR 的 Restart Time 与 Helper 超时；华为产品线命名 |

### 记忆口诀

- **「URPF 严格看接口，松散看路由；不对称、汇总、默认路由别开严格」**：四种翻车场景一句话带走。
- **「端口安全管 MAC：默认 1 个，protect 丢、restrict 丢加告警、shutdown 关端口」**：它是接入控制，不是防泛洪主力。
- **「NTP 123 走 UDP，stratum 0 时钟、1 起算、16 不可用，越小越权威」**：配服务器用 `unicast-server`。
- **「GRE 47 不加密，组播广播都能装；多出 24 字节，1500 变 1476；要加密套 IPSec」**：GRE 与 IPSec 特性互补。
- **「BFD 盯通断不选路，min-rx 乘倍数就是检测时间；OSPF 四十秒、BGP 一百八、静态永不查」**：联动动作靠上层协议。
- **「GR 求邻居当 Helper，NSF 让转发不停，NSR 双主控热备邻居无感」**：三问定位——邻居配合吗、双主控吗、转发断吗。
- **「园区 Campus、数据中心 Fabric、广域 WAN，NCE 平台管三张，CampusInsight 看体验；SDN 是架构不是产品」**：方案配对找场景关键词。

### 高频易错点清单

| <span class="mark-bad">常见误解</span> | <span class="mark-good">正确理解</span> |
|---|---|
| URPF 能防所有源地址伪造，开了就不会出问题 | 严格模式在非对称、多出口、汇总、只有默认路由时会误丢；松散模式只防源地址不可达 |
| 端口安全用来防止 MAC 泛洪撑满 MAC 表 | 真实作用是接入控制；泛洪靠伪造海量源 MAC，端口安全不是主力 |
| NTP 的 stratum 越大越权威，最大是 16 | stratum 越小越权威；0 是参考时钟，1–15 合法，16 表示未同步/不可用 |
| GRE 自带加密，且不能承载组播和 IPv6 | GRE 不加密，能承载组播、广播、IPv6 和路由协议；要加密用 GRE over IPSec |
| BFD 能自己选路，检测时间按 min-tx 算 | BFD 只通知上层协议，不选路；对称配置下检测时间 = `min-rx × multiplier` |
| GR 不需要邻居支持，NSR 需要邻居配合 | GR 需要邻居 Helper；NSR 靠双主控热备，邻居无感知、不需要配合 |
| SDN 就是 iMaster NCE 或 CloudCampus 某一款产品 | SDN 是架构思想；NCE 是平台，Cloud 系列是场景方案 |

:::exam 考试速记
加餐 B 常考概念判断与场景选型：URPF 找入接口和源地址反查出的出接口，再看是否非对称或只有默认路由；端口安全记三种动作与默认 1 个 MAC；NTP 记 UDP 123 和 stratum 方向；GRE 记协议号 47、不加密、载组播、多 24 字节、1500 → 1476；BFD 检测时间 `min-rx × multiplier`，只报告通断；GR/NSF/NSR 用「邻居配合、双主控、转发是否中断」对比；方案题圈园区/数据中心/广域关键词，SDN 只是架构。
:::

## 加餐自测题（7 题） {#quiz}

**1.【单选】** 某路由器 R1 除直连外只有一条默认路由指向 GE0/0/1；在 GE0/0/2 开 `urpf strict` 后，从 GE0/0/2 进入、源地址无明细路由的转发流量全断，但 R1 本机 ping 外网正常。判断正确的是：

A. 本机 ping 正常说明 URPF 没生效，故障在 NAT  
B. 默认路由默认不参与匹配；即使允许匹配，严格模式也会比较默认路由出接口 GE0/0/1 与入接口 GE0/0/2，不一致就丢；本机流量不经过 URPF 检查  
C. 松散模式仍会比较入接口，改成 loose 也无效  
D. URPF 查的是目的地址，应配在 GE0/0/1 出方向  

**2.【单选】** 远航贸易财务部接入口 GE0/0/2 配置 `port-security enable`、`max-mac-num 1`、`protect-action shutdown`、`mac-address sticky`，员工在该口私接一台小交换机并接入 3 台终端。下列说法正确的是：

A. 3 台终端不可能触发违规，MAC 表有上万条，端口安全只统计三层 IP  
B. 违规时只丢新终端报文，原终端不受影响  
C. 端口安全主要防 MAC 泛洪撑满 MAC 表，不是接入控制  
D. 学到第 2 个 MAC 即触发 shutdown，端口 error-down，原终端也断网，需排查并恢复端口  

**3.【单选】** 某分公司设备日志时间相差数分钟，证书校验偶尔失败，管理员准备部署 NTP。下列说法正确的是：

A. NTP 用 UDP 123；stratum 0 是参考时钟，直连参考时钟对外服务的是 stratum 1，数值越小越权威，合法 1–15，16 不可用；客户端用 `unicast-server` 指定服务器  
B. NTP 用 TCP 123；stratum 越大越权威，最大 16  
C. 配了 `unicast-server` 就立即同步，不用检查可达性和 UDP 123  
D. NTP 默认加密，不需要认证；stratum 0 会直接在网络发送值为 0 的报文  

**4.【单选】** 远航贸易总部与分公司均为私网，经 IPv4 公网互联，需在隧道上跑 OSPF（发组播）并承载 IPv6 测试流量，计划用 GRE。判断正确的是：

A. GRE 自带加密，协议号 47，可替代 IPSec  
B. GRE 只能封 IPv4 单播，不能载组播和 IPv6  
C. GRE 协议号 47，可封装组播、广播和多种三层协议；基本封装多 24 字节，有效载荷 MTU 降为 1476；不加密，需加密用 GRE over IPSec  
D. Tunnel 配好 IP 即通，不依赖底层路由，MTU 也不影响大包  

**5.【单选】** R1 与 R2 运行 OSPF 并启用 BFD，两端参数对称：`min-tx-interval 200`、`min-rx-interval 200`、`detect-multiplier 3`。R1 收不到后续 BFD 报文后，判定故障的时间与 BFD 作用，正确的是：

A. 600 毫秒；BFD 自行重算路由并切到备份链路  
B. 600 毫秒；BFD 只快速检测并通知 OSPF，路由收敛和切换由 OSPF 完成  
C. 200 毫秒；检测时间等于 `min-tx-interval`  
D. 40 秒；BFD 不改变 OSPF 的 Dead 间隔，仍按 40 秒判断  

**6.【多选】** 某企业核心路由器双主控，运行 OSPF 和 BGP，计划升级并做主备主控倒换。关于 GR、NSF、NSR，正确的有：

A. GR 是协议级平滑重启，请求邻居在 Restart Time 内保留路由，需邻居支持并充当 Helper；邻居不支持时难以平滑重启  
B. NSR 需要邻居配合保存路由，邻居必须支持 GR Helper  
C. NSF 是转发面不间断转发，控制面重启或倒换期间按旧 FIB 转发，本身不是路由协议  
D. NSR 靠双主控热备路由与邻居状态，倒换时备板接管，邻居无感知，额外占用处理器和内存  

**7.【多选】** 某企业将建设总部园区办公网与无线、数据中心服务器区、总部与多分支广域互联，并希望统一管理与智能分析。关于华为企业网络方案名词，正确的有：

A. SDN 就是 iMaster NCE 这款产品，买了 NCE 就完成 SDN  
B. CloudCampus 面向园区、由 iMaster NCE-Campus 管理；CloudFabric 面向数据中心、由 iMaster NCE-Fabric 管理  
C. CloudWAN 面向广域，常结合 SD-WAN 在多条混合链路上按应用选路，由 iMaster NCE-WAN 承载  
D. iMaster NCE 是统一平台，含 NCE-Campus、NCE-Fabric、NCE-WAN、NCE-CampusInsight；CampusInsight 做园区体验分析  

## 加餐自测题答案与解析 {#quiz-answers}

**1. 答案：B。** A 错：URPF 只检查接口入方向、目的非本机的转发报文，本机 ping 不经过检查，转发断而本机通正是默认路由加严格模式的典型现象；B 对：默认路由默认不参与匹配，允许后严格模式也比对默认路由出接口与入接口；C 错：loose 只查源地址可达，不比对入接口；D 错：URPF 查源地址、作用于入方向。

**2. 答案：D。** A 错：`max-mac-num` 统计端口学到的 MAC 数量，默认 1，与整张 MAC 表容量无关；B 错：动作是 shutdown，违规时端口直接 error-down；C 错：端口安全真实定位是接入控制，MAC 泛洪靠工具伪造海量源 MAC；D 对：已有 1 个粘滞 MAC，第 2 个即超限触发 shutdown，原终端也断网，需排查私接并恢复端口。

**3. 答案：A。** A 对：NTP 用 UDP 123，stratum 0 是参考时钟，直连参考时钟对外服务的是 1，越小越权威，合法 1–15，16 不可用；B 错：端口是 UDP 123，方向反，最大合法值 15；C 错：还需服务器可达、UDP 123 放行并等待轮询；D 错：NTP 不默认加密，stratum 0 不直接发报文。

**4. 答案：C。** A 错：GRE 不加密，协议号 47 只是封装标识；B 错：GRE 对载荷透明，可载组播、广播、IPv6 和路由协议；C 对：GRE 协议号 47，外 IPv4 头 20 字节加 GRE 头 4 字节共 24 字节，1500 − 24 = 1476，且不加密，需加密用 GRE over IPSec；D 错：source/destination 必须底层可达，MTU 减少会导致大包分片或丢失。

**5. 答案：B。** 对称参数下检测时间 = `min-rx × detect-multiplier` = 200 毫秒 × 3 = 600 毫秒，C、D 错；A 错、B 对：BFD 只快速检测并在会话 Down 时通知上层，不参与选路，OSPF 邻居断开、路由重算与切换由 OSPF 完成；D 还把 BFD 与 OSPF 默认 40 秒 Dead 间隔混淆，启用 BFD 后 OSPF 可按检测结果快速处理故障。

**6. 答案：A、C、D。** A 对：GR 是协议级平滑重启，依赖邻居支持并充当 Helper 在 Restart Time 内保留陈旧路由；B 错：NSR 靠双主控实时热备路由与邻居状态，邻居无感知，不需要邻居支持 GR Helper；C 对：NSF 是转发面不间断转发能力，按旧 FIB 继续转发，本身不是协议；D 对：NSR 需要双主控，备板接管控制面，邻居无感知，代价是额外处理器和内存开销。

**7. 答案：B、C、D。** A 错：SDN 是控制与转发分离、集中控制、可编程的架构思想，不是某款产品，iMaster NCE 只是实现平台；B 对：CloudCampus 面向园区、由 NCE-Campus 管理，CloudFabric 面向数据中心、由 NCE-Fabric 管理；C 对：CloudWAN 面向广域，结合 SD-WAN 多链路与应用选路，由 NCE-WAN 承载；D 对：iMaster NCE 是统一平台，含四个子产品，CampusInsight 做园区体验分析。

---

**下一章预告**：附录 A 术语总表将按字母汇总全书缩写，给出英文全称、中文译名和一句话解释，方便考前查漏。
