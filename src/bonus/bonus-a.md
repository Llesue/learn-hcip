# 加餐 A · HCIA 补漏五讲 {#bonus-a}

<p class="chapter-sub">VRRP = Virtual Router Redundancy Protocol（虚拟路由器冗余协议）<br/>VRID = Virtual Router Identifier（虚拟路由器标识）<br/>IPSG = IP Source Guard（IP 源地址防护）<br/>DAI = Dynamic ARP Inspection（动态 ARP 检测）<br/>QoS = Quality of Service（服务质量）<br/>DSCP = Differentiated Services Code Point（差分服务代码点）<br/>MQC = Modular QoS Command-Line（模块化 QoS 命令行）<br/>AAA = Authentication, Authorization, and Accounting（认证、授权、计费）<br/>RADIUS = Remote Authentication Dial-In User Service（远程认证拨号用户服务）<br/>HWTACACS = Huawei Terminal Access Controller Access-Control System（华为终端访问控制器访问控制系统）<br/>iStack = Intelligent Stack（智能堆叠）<br/>CSS = Cluster Switch System（集群交换机系统）<br/>MAD = Multi-Active Detection（多主检测）</p>

:::key 一句话记住
加餐 A 补齐 HCIA 阶段最常被跳过的五块基础：**网关冗余**让多台路由器共用一个虚拟网关，主设备失效时自动接管；**接入安全**借动态主机配置协议侦听绑定表，在交换机端口拦下假 IP 与假 ARP；**服务质量**在拥塞时用分类、标记、队列和限速让语音等关键业务先走；**认证授权计费**用服务器统一管理设备登录与操作审计；**堆叠与集群**把多台交换机虚拟成一台，简化管理并实现跨设备双活转发。
:::

:::note 范围提示
这五讲在 HCIP-Datacom 的 Core（核心）方向 H12-821 中都有对应考点，也常作为企业网综合设计的组成部分：网关冗余用 VRRP，接入安全用 IPSG 与 DAI，出口拥塞用 QoS，设备管理用 AAA，高可用用 iStack 与 CSS。细节密：虚拟 MAC 十六进制、优先级特殊值、端口号、报文匹配字段和命令视图都是高频落点。建议按讲逐个过，对照配置和 `display` 输出理解，不要只背结论。
:::

## 第 1 讲 VRRP：给终端一个「不会挂的网关」

### 1.1 问题与来历

远航贸易总部财务部的终端只能配一个默认网关 `192.168.10.254`。若只部署路由器 R1，R1 断电、重启或上联断开时所有终端立刻断网。**VRRP**（Virtual Router Redundancy Protocol，虚拟路由器冗余协议）让 R1、R2 组成一台虚拟路由器，共用虚拟 IP：同一时刻只有一台是 **Master**（主路由器），负责响应 ARP（Address Resolution Protocol，地址解析协议）并转发流量，其余是 **Backup**（备份路由器）；Master 失效后 Backup 接管虚拟 IP 和虚拟 MAC（Media Access Control，介质访问控制）。

VRRP 由 IETF（Internet Engineering Task Force，互联网工程任务组）标准化：v1 为 RFC 2338，v2 为 **RFC 3768**（仅 IPv4），v3 为 **RFC 5798**（支持 IPv4 与 IPv6，支持更细通告间隔并取消认证字段）；RFC 即 Request for Comments（互联网标准文档）。报文封装在 IP（Internet Protocol，互联网协议）中，协议号 **112**，IPv4 组播 **`224.0.0.18`**。VRRP 只负责网关冗余，不负责路由计算。

### 1.2 术语逐个讲

:::term VRRP | Virtual Router Redundancy Protocol（虚拟路由器冗余协议）
把多台路由器虚拟成一台逻辑路由器的协议。备份组用 **VRID**（Virtual Router Identifier，虚拟路由器标识）区分，取值 **1～255**，同组设备必须配相同 VRID 与虚拟 IP；同一接口可加入多个 VRID 做负载分担。
:::

:::term Virtual IP / Virtual MAC | Virtual IP Address / Virtual MAC Address（虚拟 IP 地址 / 虚拟 MAC 地址）
虚拟 IP 是终端网关，必须与物理接口同网段且未占用。虚拟 MAC 固定为 **`00-00-5E-00-01-{VRID}`**，末位是 VRID 的**十六进制**：VRID 1 → `0000-5e00-0101`，10 → `0000-5e00-010a`，20 → `0000-5e00-0114`，100 → `0000-5e00-0164`，255 → `0000-5e00-01ff`。终端 ARP 固定指向虚拟 MAC，切换时终端不用更新 ARP。
:::

:::term Master / Backup | Master Router / Backup Router（主路由器 / 备份路由器）
Master 响应虚拟 IP 的 ARP、转发目的 MAC 为虚拟 MAC 的帧并周期性发送通告；Backup 监听待命。优先级范围 **1～254**，默认 **100**，**越大越优**；相同则比较接口 IP，**大者当选**。接口 IP 等于虚拟 IP 的是 **IP 拥有者**，优先级固定 **255**，永远是 Master；优先级 **0** 保留给 Master 主动退出。抢占默认开启。
:::

### 1.3 原理与机制

| 条件 | 规则 | 说明 |
|---|---|---|
| 优先级不同 | 1～254，默认 100，大者当选 | 常用 120、150 等高于默认值的数 |
| 优先级相同 | 比较接口 IP，大者当选 | 不比 MAC，也不比启动时间 |
| IP 拥有者 | 接口 IP 等于虚拟 IP，优先级固定 255 | 永远是 Master |
| 主动退出 / 抢占 | 优先级 0 主动退出；抢占默认开启，可配延迟 | `preempt-mode timer delay 20` 表示恢复后等 20 秒再抢回 |

Backup 判断 Master 失效用 **Master_Down_Interval**（主路由器失效间隔）：`3 × 通告间隔 + Skew_Time`，`Skew_Time = (256 − 优先级) / 256` 秒；默认 1 秒、优先级 100 时约 **3.6 秒**，优先级越高的 Backup 等待越短。

| 故障场景 | Backup 如何发现 | 切换时间 | 现象 |
|---|---|---|---|
| Master 的局域网接口 down，或被主动让出 | 接口失效立即释放，或发出优先级 0 通告 | 毫秒级 | 实测只丢 1～2 个 ICMP（Internet Control Message Protocol，互联网控制报文协议）回显报文 |
| Master 整机断电、系统卡死、二层路径静默中断 | 等不到通告，计时器超时 | 约 **3.6 秒** | 时延敏感业务中断数秒 |
| 设备活着但上联故障（假活） | VRRP 只看局域网接口，无法感知 | 不切换，除非配 track | 终端把包交给 Master 后被丢弃 |

**track 解决假活**：R1 是 Master，局域网口正常但上联 GE0/0/1 断了，VRRP 仍认为它正常，流量在 R1 被丢弃。配置 `vrrp vrid 1 track interface GigabitEthernet0/0/1 reduced 30` 后，上联 down 时 R1 运行优先级从 120 降到 90，低于 R2 的 100，R2 抢占；恢复后 R1 回到 120 并在抢占延迟后抢回。降低后的优先级必须低于对端才会切。

**多 VRID 负载分担**：同一 VRID 同时只有一个 Master，单组中备机平时不转发。可按 VLAN（Virtual Local Area Network，虚拟局域网）配多个 VRID：VLAN 10 用 VRID 10（虚拟 IP `192.168.10.254`，R1 优先级 120 当 Master、R2 默认 100 当 Backup）；VLAN 20 用 VRID 20（虚拟 IP `192.168.20.254`，R2 优先级 120 当 Master、R1 默认 100 当 Backup）。两台同时转发又互为备份。

**免费 ARP 与交换机 MAC 表**：切换时新 Master 发免费 ARP（发送方 IP 和发送方 MAC 分别是虚拟 IP、虚拟 MAC）。终端 ARP 本来就指向虚拟 MAC，不用更新；关键是刷新**交换机**的 MAC 地址表，把虚拟 MAC 从旧 Master 端口迁到新 Master 端口，否则流量会继续发往旧端口直到表项老化（常见 300 秒）。

### 1.4 命令语法与最小实验

实验目标：R1、R2 做网关，R3 点亮上联，PC1 持续 ping 虚拟 IP，依次验证初始主备、局域网口 down 快切、上联断后 track 切换。命令以常见 VRP（Versatile Routing Platform，通用路由平台）版本为例，以设备版本为准。

| 设备 | 接口 | IP 地址 | 说明 |
|---|---|---|---|
| PC1 | — | `192.168.10.10/24`，网关 `192.168.10.254` | 持续 ping 网关 |
| R1 | GE0/0/0 / GE0/0/1 | `192.168.10.1/24` / `10.0.13.1/24` | 局域网侧配 VRRP，上联被 track |
| R2 | GE0/0/0 / GE0/0/1 | `192.168.10.2/24` / `10.0.23.2/24` | 局域网侧配 VRRP，上联到 R3 |
| R3 | GE0/0/1 / GE0/0/2 | `10.0.13.3/24` / `10.0.23.3/24` | 点亮上联，不配路由协议 |
| LSW1 | — | 默认 VLAN 1 | 透明转发，PC 与 R1、R2 同网段 |

| 命令 | 视图 | 作用 |
|---|---|---|
| `vrrp vrid 1 virtual-ip 192.168.10.254` | 接口视图 | 创建备份组并指定虚拟 IP |
| `vrrp vrid 1 priority 120` | 接口视图 | 修改优先级，默认 100 |
| `vrrp vrid 1 preempt-mode timer delay 20` | 接口视图 | 开启抢占并延迟 20 秒 |
| `vrrp vrid 1 track interface GigabitEthernet0/0/1 reduced 30` | 接口视图 | 跟踪上联，故障时降 30 |
| `display vrrp brief` / `display vrrp` | 任意视图 | 查看简要状态与详细信息 |

**R1：**

```
system-view
sysname R1
interface GigabitEthernet0/0/0
 ip address 192.168.10.1 24
 vrrp vrid 1 virtual-ip 192.168.10.254
 vrrp vrid 1 priority 120
 vrrp vrid 1 preempt-mode timer delay 20
 vrrp vrid 1 track interface GigabitEthernet0/0/1 reduced 30
interface GigabitEthernet0/0/1
 ip address 10.0.13.1 24
```

**R2：**

```
system-view
sysname R2
interface GigabitEthernet0/0/0
 ip address 192.168.10.2 24
 vrrp vrid 1 virtual-ip 192.168.10.254
interface GigabitEthernet0/0/1
 ip address 10.0.23.2 24
```

**R3：**

```
system-view
sysname R3
interface GigabitEthernet0/0/1
 ip address 10.0.13.3 24
interface GigabitEthernet0/0/2
 ip address 10.0.23.3 24
```

参数解释：`virtual-ip` 后的地址就是终端网关，必须与接口同网段，同组两台设备写同一个地址；`priority 120` 高于默认 100，使 R1 初始成为 Master；`preempt-mode timer delay 20` 表示抢占开启但延迟 20 秒；`track interface ... reduced 30` 监视上行口，故障时降优先级 30。R2 使用默认优先级 100；R3 只配接口地址点亮链路。

验证：R1 上 `display vrrp brief` 应看到 VRID 1、State 为 `Master`，R2 为 `Backup`；`display vrrp` 中 R1 的 `PriorityConfig` 和 `PriorityRun` 都是 120，R2 都是 100，虚拟 MAC 为 `0000-5e00-0101`。`PriorityConfig` 是配置值，`PriorityRun` 是运行值（track 生效后变小），`MasterPriority` 是当前 Master 的优先级；判断 track 是否生效最快看 `PriorityRun` 是否小于 `PriorityConfig`。

破坏实验 1：在 R1 的 GE0/0/0 下执行 `shutdown`，PC1 只丢 1～2 个包，R2 很快成为 Master；抓包可见免费 ARP，LSW1 的 MAC 表里 `0000-5e00-0101` 迁到 R2 端口。`undo shutdown` 后 R1 等抢占延迟 20 秒抢回。破坏实验 2：在 R1 的 GE0/0/1 下执行 `shutdown`，`display vrrp` 中 R1 的 `PriorityRun` 从 120 降到 90、`PriorityConfig` 仍是 120，R2 以 100 抢占；恢复后 R1 回到 120，延迟后抢回。

### 1.5 易错点

| <span class="mark-bad">误解</span> | <span class="mark-good">正解</span> |
|---|---|
| 虚拟 MAC 末位直接写十进制 VRID，VRID 10 写 `...0110` | 末位是 VRID 的十六进制：VRID 10 = `0x0A`，虚拟 MAC 是 `0000-5e00-010a`；VRID 20 是 `0000-5e00-0114`。 |
| 优先级 255 可随便配，0 是普通最低优先级 | 255 专属于 IP 拥有者（接口 IP 等于虚拟 IP），普通设备可配 1～254；0 用于 Master 主动退出。 |
| VRRP 切换一定需要 3.6 秒 | 3.6 秒是等不到通告的超时，适用于静默死亡；本机接口 down 等可立即感知的故障是毫秒级切换。 |
| 免费 ARP 主要是给 PC 刷新 ARP 缓存 | PC 的 ARP 缓存本来就指向虚拟 MAC；免费 ARP 的关键作用是让交换机重新学习虚拟 MAC 所在端口。 |
| track 配在 Backup 上，或优先级降一点就能切 | 假活危害发生在当前 Master 上，track 要配在主设备候选上；降低后的运行优先级必须低于对端优先级才会切。 |

### 1.6 考点等级与出题角度

| 等级 | 要掌握的内容 | 常见出题角度 |
|---|---|---|
| **★★★ 必须背** | 虚拟 MAC `00-00-5E-00-01-{VRID}` 且末位为十六进制；优先级 1～254、默认 100、大者优、相同比接口 IP、255 为 IP 拥有者、0 主动退出；协议号 112、组播 `224.0.0.18`；抢占默认开启；静默死亡约 3.6 秒 | 给 VRID 算虚拟 MAC；按优先级和接口 IP 判断谁当选；结合 `display vrrp` 的 `PriorityConfig`、`PriorityRun`、`MasterPriority` 辨析 |
| **★★ 会用** | 配置 `virtual-ip`、`priority`、`preempt-mode timer delay`、`track interface ... reduced`；多 VRID 负载分担；免费 ARP 刷新交换机 MAC 表；track 降低值计算 | 问「上行断了但网关还活着」怎么解决；问双 VLAN 如何让两台都转发；问切换丢包与抓包现象 |
| **★ 了解** | RFC 2338/3768/5798 与 VRRPv3 的 IPv6 支持；报文字段；与生成树根桥配合 | 问 VRRPv2 与 v3 区别、协议封装 |

## 第 2 讲 IPSG 与 DAI：接入层的源地址与 ARP 防护

### 2.1 问题与来历

远航贸易总部三楼由财务部、销售部和访客区混用，面板谁都能插网线。常见问题：私设 IP 冒用财务服务器地址；伪造 ARP 应答冒充网关做中间人攻击；访客私接家用路由器当 DHCP（Dynamic Host Configuration Protocol，动态主机配置协议）服务器乱发地址。根因是 IP、MAC 与接入端口没有绑定，ARP 和 DHCP 本身也不认证。

接入交换机位于终端与网关之间，能看见每个端口的二层报文，于是有接入安全三件套：**DHCP Snooping**（Dynamic Host Configuration Protocol Snooping，DHCP 侦听）记录绑定表并控制端口角色；**IPSG**（IP Source Guard，IP 源地址防护）检查 IP 报文；**DAI**（Dynamic ARP Inspection，动态 ARP 检测）检查 ARP 报文。IPSG 和 DAI 不是独立协议，都是借绑定表做查表过滤。

### 2.2 术语逐个讲

:::term DHCP Snooping | Dynamic Host Configuration Protocol Snooping（DHCP 侦听）
交换机侦听 DHCP 报文。连接合法 DHCP 服务器或中继的端口配成**信任端口**（`dhcp snooping trusted`），终端端口保持非信任，非信任端口丢弃服务器方向的 Offer、ACK、NAK 等报文，防止私接 DHCP 服务器。合法交互后生成**绑定表**，记录 MAC、IP、租期、VLAN 和接入端口，用 `display dhcp snooping user-bind all` 查看；静态 IP 终端需手工静态绑定。
:::

:::term IPSG | IP Source Guard（IP 源地址防护）
接口或 VLAN 下用 `ip source check user-bind enable` 开启后，交换机检查**入方向 IP 报文**的源 IP、源 MAC、VLAN、入端口是否与绑定表一致，不一致就丢弃，防私设 IP、冒用他人 IP；不检查 ARP 报文。静态绑定用 `user-bind static ip-address ... mac-address ... interface ... vlan ...`，参数以版本为准。
:::

:::term DAI | Dynamic ARP Inspection（动态 ARP 检测）
接口或 VLAN 下用 `arp anti-attack check user-bind enable` 开启后，交换机检查**入方向 ARP 报文**的源 IP、源 MAC、VLAN、入端口是否与绑定表一致，不一致就丢弃，拦截伪造 ARP 应答和冒充网关的免费 ARP；同样依赖绑定表，支持范围以版本为准。
:::

### 2.3 原理与机制

DHCP Snooping 过程：客户端从非信任口发 Discover，交换机转发并可附带 Option 82（DHCP 中继代理信息选项）；服务器从信任口回 Offer，非信任口来的服务器方向报文被丢弃；客户端发 Request、服务器回 ACK，交换机提取 MAC、IP、租期、VLAN、端口写入绑定表。信任口只能接合法服务器或中继，终端口配信任等于给私接服务器开门。

| 对比项 | IPSG | DAI |
|---|---|---|
| 检查对象 | IP 报文 | ARP 报文 |
| 匹配字段 | 源 IP、源 MAC、VLAN、入端口 | ARP 源 IP、源 MAC、VLAN、入端口 |
| 主要防护 | 私设 IP、地址冲突、冒用服务器 IP | 伪造网关 ARP、中间人攻击 |
| 数据来源 | DHCP Snooping 绑定表或静态绑定 | DHCP Snooping 绑定表或静态绑定 |
| 典型命令 | `ip source check user-bind enable` | `arp anti-attack check user-bind enable` |

二者互补：只开 IPSG，攻击者仍可伪造 ARP 把网关 IP 映射到自己 MAC，流量被引走；只开 DAI，攻击者仍可私设 IP 直接发报文。还要分清**交换机端口级过滤与网关级过滤的边界**：交换机在二层按端口检查，能拦同 VLAN 主机之间的横向 ARP/IP 欺骗；网关或防火墙在三层只看跨网段流量，同一 VLAN 内的 ARP 广播不经过网关，网关上配静态 ARP 也只保护自己；静态 IP 终端没有静态绑定就开 IPSG，合法报文也会被丢弃。

### 2.4 命令语法与最小实验

实验目标：R1 充当 DHCP 服务器和网关，SW1 连接 R1 与两台 PC；PC1 通过 DHCP 获取地址正常通信，PC2 手动改成其他静态 IP 观察 IPSG 丢弃，再模拟伪造网关 ARP 观察 DAI 丢弃。命令以华为 S 系列交换机常见 VRP 版本为例，以设备版本为准。

| 设备 | 接口 | IP 地址 / 角色 | 说明 |
|---|---|---|---|
| R1 | GE0/0/0 | `192.168.10.254/24` | DHCP 服务器与网关 |
| SW1 | GE0/0/1 | 接 R1 | 信任端口 |
| SW1 | GE0/0/2 / GE0/0/3 | 接 PC1 / PC2 | 非信任端口，开启 IPSG 与 DAI |
| PC1 / PC2 | — | DHCP 自动获取 | PC1 合法终端；PC2 先 DHCP 后改静态 |

| 命令 | 视图 | 作用 |
|---|---|---|
| `dhcp snooping enable` | 系统视图、VLAN 视图 | 开启 DHCP Snooping |
| `dhcp snooping trusted` | 接口视图 | 设置信任端口 |
| `ip source check user-bind enable` | 接口/VLAN 视图 | 开启 IPSG |
| `arp anti-attack check user-bind enable` | 接口/VLAN 视图 | 开启 DAI |
| `user-bind static ...` | 系统视图 | 添加静态绑定 |
| `display dhcp snooping user-bind all` | 任意视图 | 查看绑定表 |

**R1：**

```
system-view
sysname R1
dhcp enable
ip pool VLAN10
 network 192.168.10.0 mask 255.255.255.0
 gateway-list 192.168.10.254
 lease day 1
 quit
interface GigabitEthernet0/0/0
 ip address 192.168.10.254 24
 dhcp select global
```

**SW1：**

```
system-view
sysname SW1
dhcp snooping enable
vlan 10
 dhcp snooping enable
 quit
interface GigabitEthernet0/0/1
 port link-type access
 port default vlan 10
 dhcp snooping trusted
 quit
interface GigabitEthernet0/0/2
 port link-type access
 port default vlan 10
 ip source check user-bind enable
 arp anti-attack check user-bind enable
 quit
interface GigabitEthernet0/0/3
 port link-type access
 port default vlan 10
 ip source check user-bind enable
 arp anti-attack check user-bind enable
```

参数解释：`dhcp enable` 打开 DHCP 功能；`ip pool` 创建全局地址池，`network` 指定网段，`gateway-list` 指定下发网关，`lease day 1` 设置租期一天；接口下 `dhcp select global` 使用全局地址池。SW1 在系统视图和 VLAN 视图开启 DHCP Snooping；GE0/0/1 接合法服务器配 `dhcp snooping trusted`；GE0/0/2、GE0/0/3 接终端，保持非信任并开启 IPSG 与 DAI；`port link-type access` 和 `port default vlan 10` 把端口加入 VLAN 10。

验证：PC1、PC2 获取 DHCP 地址后，在 SW1 上执行 `display dhcp snooping user-bind all`，应看到两条表项（MAC、IP、租期、VLAN、接入端口），PC1 与 PC2 互 ping 应通。攻击测试 1：把 PC2 改成 `192.168.10.200/24` 后 ping 网关，地址不在绑定表中，IP 报文被 IPSG 丢弃。攻击测试 2：PC2 用合法地址发送伪造网关 ARP 应答（发送方 IP 为 `192.168.10.254`），因源 IP 与绑定表不符被 DAI 丢弃；用自己合法 IP 发 ARP 则放行。静态绑定测试：PC2 改为静态 IP `192.168.10.20/24` 后直接开 IPSG 不通，添加对应的 `user-bind static` 表项后恢复。

### 2.5 易错点

| <span class="mark-bad">误解</span> | <span class="mark-good">正解</span> |
|---|---|
| IPSG 检查 ARP 报文，DAI 检查 IP 报文 | 说反了：IPSG 查 IP 报文的源 IP、源 MAC、VLAN、端口；DAI 查 ARP 报文的源 IP、源 MAC、VLAN、端口。 |
| 只开 IPSG 或只开 DAI 就够了 | 两者互补：IPSG 防假 IP，DAI 防假 ARP，通常与 DHCP Snooping 三件套一起部署。 |
| 终端配静态 IP 也能直接通过 IPSG | 静态 IP 不在动态绑定表里，必须先配置静态绑定，否则合法 IP 报文也会被丢弃。 |
| 接终端的端口都配成信任端口更省事 | 信任端口放行服务器方向 DHCP 报文，终端端口配信任等于给私接 DHCP 服务器开门。 |
| 网关做了 IP/MAC 绑定或静态 ARP 就能替代交换机 IPSG/DAI | 网关在三层，只能看跨网段流量，管不到同 VLAN 内主机之间的横向 ARP 与 IP 报文。 |

### 2.6 考点等级与出题角度

| 等级 | 要掌握的内容 | 常见出题角度 |
|---|---|---|
| **★★★ 必须背** | 信任端口与非信任端口区别；IPSG 查 IP 报文、DAI 查 ARP 报文；两者都依赖 DHCP Snooping 绑定表或静态绑定；绑定表字段与查看命令；两条开启命令 | 给场景判断哪个功能防哪种攻击；问私接 DHCP 服务器在哪类端口被拦；问静态 IP 终端开 IPSG 后不通的原因 |
| **★★ 会用** | 配置全局/VLAN DHCP Snooping、信任端口、端口开启 IPSG 与 DAI、静态绑定；端口级与网关级边界 | 实验补全题；排错题问「绑定表为何没有表项」 |
| **★ 了解** | Option 82；续租、释放报文处理；DAI 对免费 ARP 的检查 | 交换机安全功能与网关安全功能的差异 |

## 第 3 讲 QoS：拥塞时让关键业务先走

### 3.1 问题与来历

远航贸易总部出口带宽 100 Mbps，月末财务备份把出口占满，销售部视频会议和客服语音同时卡顿。**QoS**（Quality of Service，服务质量）不是把带宽变大，而是在拥塞时决定哪些报文优先转发、哪些排队、哪些丢弃。早期 IP 网络只有 Best-Effort（尽力而为），先到先得、拥塞就丢；**IntServ**（Integrated Services，综合服务）用 **RSVP**（Resource Reservation Protocol，资源预留协议）逐流预留，路由器要保存每条流的状态，扩展性差；**DiffServ**（Differentiated Services，区分服务）在边缘分类打标记、核心按标记聚合处理，扩展性好，成为主流。

### 3.2 术语逐个讲

:::term DSCP / CoS | Differentiated Services Code Point / Class of Service（差分服务代码点 / 服务等级）
**DSCP** 位于 IP 头 ToS（Type of Service，服务类型）字段高 6 位，取值 **0～63**，三层标记；**CoS** 位于 802.1Q VLAN 标签的 3 位优先级（802.1p），取值 **0～7**，二层标记。常见值：**EF = Expedited Forwarding（加速转发）46**（语音）、**AF = Assured Forwarding（确保转发）** 分 4 类 3 个丢弃优先级，AF41=34、AF31=26、AF21=18、AF11=10，满足 `AFxy = 8x + 2y`；**BE = Best Effort（尽力而为）= 0**。
:::

:::term PQ / WFQ / WRR / DRR | Priority Queuing / Weighted Fair Queuing / Weighted Round Robin / Deficit Round Robin（优先队列 / 加权公平队列 / 加权轮询 / 赤字轮询）
出方向拥塞时的四种调度算法。**PQ** 严格按优先级，高队列不空不发低队列，时延最小但可能饿死低优先级；**WFQ** 按权重公平分享带宽，难给语音绝对时延保证；**WRR** 按权重轮流取报文，不饿死但受报文长度影响；**DRR** 用赤字计数补偿变长报文，比 WRR 更公平。实用组合是 **PQ + WRR**：语音进 PQ 保时延，其余业务按权重分享剩余带宽。
:::

:::term CAR / GTS | Committed Access Rate / Generic Traffic Shaping（承诺访问速率 / 通用流量整形）
**CAR** 属于流量监管：超速流量直接丢弃或重新标记，不缓存，时延小，适合接入边缘限速；**GTS** 属于流量整形：超速报文先缓存，等带宽空闲再发送，减少丢包但增加时延与抖动，适合出口平滑突发。
:::

:::term CIR / CBS | Committed Information Rate / Committed Burst Size（承诺信息速率 / 承诺突发尺寸）
令牌桶的两个核心参数。**CIR** 是长期允许的平均速率，**CBS** 是令牌桶容量，允许短时突发。令牌按 CIR 速率生成并存入容量为 CBS 的桶，报文按字节消耗令牌：够就通过，不够就超速，由 CAR 丢弃/重标记或 GTS 缓存等待。华为命令行中 CIR 常用 kbps、CBS 常用字节，以版本 `?` 为准。
:::

:::term MQC | Modular QoS Command-Line（模块化 QoS 命令行）
华为配置 QoS 策略的统一框架，也用于策略路由（PBR = Policy-Based Routing，策略路由）。流分类（traffic classifier）定义匹配什么，流行为（traffic behavior）定义怎么处理，流策略（traffic policy）绑定分类和行为，最后在接口应用 `traffic-policy`，共四步。
:::

### 3.3 原理与机制

| 业务 | DSCP | 十进制 | 说明 |
|---|---|---|---|
| 语音承载 | EF | **46** | 二进制 `101110`，进 PQ 并配合 CAR 限速 |
| 视频会议 | AF41 | **34** | 确保转发第 4 类、丢弃优先级 1 |
| 流媒体 / 关键数据 | AF31 | **26** | 第 3 类 |
| 普通业务 / 默认 | AF21 / AF11 / BE | 18 / 10 / **0** | 可分级降速或尽力而为 |

| 算法 | 调度依据 | 时延 | 公平性 | 风险与适用 |
|---|---|---|---|---|
| PQ | 严格优先级，高队列不空不发低队列 | 最好 | 差，可能饿死低优先级 | 只放语音等小流量并限上限 |
| WFQ | 按流或权重公平分配 | 一般 | 较好 | 普通数据，难给语音绝对时延 |
| WRR | 按权重轮流取报文 | 一般 | 按权重比例 | 实现简单，适合多类业务按比例分享 |
| DRR | 轮询加赤字补偿 | 一般 | 比 WRR 更公平 | 变长报文场景更公平 |

最实用的部署是**语音进 PQ，其余业务进 WRR 按权重分享剩余带宽**：语音放 PQ 并限制 2 Mbps，视频、关键数据、普通数据、批量业务分别进 WRR 队列，权重设 40、30、20、10；不能把大文件下载放进 PQ。

| 对比项 | CAR（监管） | GTS（整形） |
|---|---|---|
| 超速处理 | 直接丢弃，或重标记为低优先级 | 先缓存，等令牌/带宽空闲再发 |
| 时延影响 | 不缓存，几乎不增加时延 | 排队会增加时延与抖动 |
| 丢包影响 | 超速部分丢包，可能触发 TCP 降速 | 减少突发丢包，缓冲区满时仍会丢 |
| 典型位置 | 入或出方向，边缘限速 | 出方向，出口平滑突发 |

MQC 四步：**流分类 → 流行为 → 流策略 → 接口应用**。流分类用 `if-match` 匹配 ACL（Access Control List，访问控制列表）、地址、DSCP、VLAN 等，`operator or` 表示多条匹配满足任意一条；流行为写重标记、限速、入队列等动作；流策略绑定分类与行为；最后接口用 `traffic-policy 策略名 inbound/outbound` 应用。以下在接入端口入方向标记语音并限速，在出口出方向把 EF 放入队列（队列命令以设备版本为准）：

```
system-view
acl number 3001
 rule 5 permit udp destination-port range 16384 32767
 quit
traffic classifier VOICE operator or
 if-match acl 3001
 quit
traffic behavior VOICE_MARK
 remark dscp ef
 car cir 2000
 quit
traffic policy EDGE_IN
 classifier VOICE behavior VOICE_MARK
 quit
interface GigabitEthernet0/0/2
 traffic-policy EDGE_IN inbound
```

```
traffic behavior VOICE_QUEUE
 queue ef bandwidth 2000
 quit
traffic policy WAN_OUT
 classifier VOICE behavior VOICE_QUEUE
 quit
interface GigabitEthernet0/0/1
 traffic-policy WAN_OUT outbound
```

实务提醒：实际部署一般只配 3～5 个分类，整口限速可用 `qos lr` 或简单 ACL；先在边缘重标记，再在出口做队列与限速，不要把所有流量塞进 PQ。

### 3.4 命令语法与最小实验

实验目标：SW1 连接 PC1、PC2，对 PC1 发出的 ICMP 报文重标记为 DSCP EF，PC2 保持默认 DSCP 0，在 SW1 与 PC2 之间抓包验证。命令以常见 VRP 版本为例，部分版本对二层接口入方向 MQC 和统计命令支持不同，以设备版本为准。

| 设备 | 接口 | IP 地址 | 说明 |
|---|---|---|---|
| PC1 | — | `192.168.10.10/24` | 模拟语音终端，ping PC2 |
| PC2 | — | `192.168.10.20/24` | 普通终端，抓包观察 DSCP |
| SW1 | GE0/0/1 / GE0/0/2 | 接 PC1 / PC2 | 入方向应用策略；抓包点 |

**SW1：**

```
system-view
sysname SW1
acl number 3001
 rule 5 permit ip source 192.168.10.10 0
 quit
traffic classifier PC1_TRAFFIC operator or
 if-match acl 3001
 quit
traffic behavior MARK_EF
 remark dscp ef
 quit
traffic policy EDGE_IN
 classifier PC1_TRAFFIC behavior MARK_EF
 quit
interface GigabitEthernet0/0/1
 traffic-policy EDGE_IN inbound
```

参数解释：`acl 3001` 是高级 ACL，`rule 5 permit ip source 192.168.10.10 0` 匹配源地址 `192.168.10.10`；`traffic classifier` 定义匹配什么，`operator or` 表示多条 `if-match` 是「或」；`traffic behavior` 定义怎么处理，`remark dscp ef` 把 DSCP 重标记为 EF（46）；`traffic policy` 完成绑定；接口下 `inbound`/`outbound` 指定生效方向。

验证：PC1 上 `ping 192.168.10.20`，在 SW1 与 PC2 之间抓包查看 IP 头的 Differentiated Services Field，预期 PC1 发出的回显请求显示 `EF (46)`，PC2 返回的回显应答未经过入方向策略仍为 `0`。也可用 `display traffic classifier user-defined`、`display traffic behavior user-defined`、`display traffic policy user-defined` 检查配置；抓不到时按「ACL 是否匹配→接口和方向是否用对→版本是否支持」排查。

### 3.5 易错点

| <span class="mark-bad">误解</span> | <span class="mark-good">正解</span> |
|---|---|
| DSCP 占 IP 头 3 位，CoS 占 VLAN 标签 6 位 | 说反了：DSCP 占 IP 头 6 位（0～63），CoS 占 VLAN 标签 3 位（0～7）；IP Precedence 才是 3 位。 |
| EF 对应 DSCP 34，AF41 对应 DSCP 46 | EF 是 46，常用于语音；AF41 是 34，常用于视频，可用 `AFxy = 8x + 2y` 复核。 |
| PQ 最公平，WRR 能保证语音最低时延 | PQ 严格优先、时延低但可能饿死低优先级；WRR 按权重轮询、不饿死但不保证严格时延。实用组合是语音 PQ + 其余 WRR。 |
| CAR 对超速流量先缓存，GTS 直接丢弃 | 说反了：CAR 监管超速丢弃或重标记，不缓存；GTS 整形超速先缓存，增加时延。 |

### 3.6 考点等级与出题角度

| 等级 | 要掌握的内容 | 常见出题角度 |
|---|---|---|
| **★★★ 必须背** | DSCP 6 位（0～63）、CoS 3 位（0～7）；EF=46、AF41=34、BE=0；PQ 严格优先可能饿死、常用语音 PQ + 其余 WRR；CAR 超速丢弃/重标记、GTS 超速缓存增加时延；CIR/CBS 与令牌桶；MQC 四步与三件套 | 考位数与常见 DSCP 值；问语音进什么队列、出口突发选 CAR 还是 GTS；给 MQC 配置问漏了哪一步 |
| **★★ 会用** | 三种服务模型区分；WRED 与尾丢弃区别；`traffic classifier`、`traffic behavior`、`traffic policy` 与接口应用；`remark dscp ef`、`car cir`、`queue ef bandwidth` 含义 | 实验补全题；抓包题问 DSCP 是否被重标记；排错题问策略为何不生效 |
| **★ 了解** | RSVP/IntServ 的局限；DRR 与 WRR 差异；双速率三色标记；802.1p 与 DSCP 映射 | 哪个模型扩展性差、哪个字段在二层、WRED 为何避免全局同步 |

## 第 4 讲 AAA 与 RADIUS / HWTACACS

### 4.1 问题与来历

远航贸易总部和分公司有四十多台路由器和交换机。早期每台各配本地账号：入职逐台建、离职逐台删、密码轮换逐台改，容易漏；想查「谁在何时登录哪台设备改了什么」没有集中记录，管理员权限也难以细分。**AAA**（Authentication, Authorization, and Accounting，认证、授权、计费）把「你是谁」「你能做什么」「你做了什么」集中到 AAA 服务器，设备只负责转发账号信息和操作请求。

**RADIUS**（Remote Authentication Dial-In User Service，远程认证拨号用户服务）最早用于拨号上网，解决运营商拨号用户的统一认证、授权和计费，后来广泛用于企业网用户接入认证（如 802.1X、VPN 登录）。**HWTACACS**（Huawei Terminal Access Controller Access-Control System，华为终端访问控制器访问控制系统）是华为面向网络设备管理员登录扩展的协议，支持命令级授权和操作审计。

### 4.2 术语逐个讲

:::term AAA | Authentication, Authorization, and Accounting（认证、授权、计费）
三个过程合称：**认证**确认身份（用户名密码、证书、令牌等）；**授权**确认权限（能进哪些视图、能执行哪些命令、什么权限级别）；**计费**记录使用情况（登录时间、在线时长、执行的命令等）。华为设备在 `aaa` 视图下配置认证、授权、计费方案和域，把用户按域名映射到不同方案与服务器。
:::

:::term RADIUS | Remote Authentication Dial-In User Service（远程认证拨号用户服务）
最常用的 AAA 协议，标准文档为 RFC 2865 与 RFC 2866。基于 **UDP**（User Datagram Protocol，用户数据报协议），认证端口 **1812**、计费端口 **1813**（早期为 1645/1646）。认证与授权合并在一次交互中，Access-Accept 通过属性下发权限，计费单独用 Accounting-Request 上报。它只隐藏密码字段和认证字，其余属性多为明文，不支持命令级授权。
:::

:::term HWTACACS | Huawei Terminal Access Controller Access-Control System（华为终端访问控制器访问控制系统）
华为实现的终端访问控制器访问控制系统。基于 **TCP 49** 端口；**认证、授权、计费三者分离**；整个报文载荷用共享密钥加密；最大特点是**支持命令级授权**，设备把管理员输入的每条命令送给服务器判断是否允许，并把命令执行情况记入计费，适合对设备管理权限和审计要求高的场景。
:::

### 4.3 原理与机制

| 对比项 | RADIUS | HWTACACS |
|---|---|---|
| 传输与端口 | UDP，认证 1812 / 计费 1813（老 1645/1646） | TCP，49 |
| 认证与授权 | 合并进行一次交互，Access-Accept 带授权属性 | 认证、授权、计费分离 |
| 加密范围 | 只隐藏密码/认证字，其余多为明文 | 整包载荷加密 |
| 命令级授权 | 不支持，只下发用户级别等粗粒度属性 | 支持，可对每条命令或命令集授权 |
| 典型用途 | 用户上网、802.1X、VPN、宽带接入 | 管理员登录设备、命令审计 |

RADIUS 认证与授权合一，通过 `Access-Request`、`Access-Accept`、`Access-Reject` 交互，计费用 `Accounting-Request` 上报 `Start`、`Stop`；HWTACACS 命令授权则是每敲一条命令向服务器请求授权，可控制到 `display` 的子命令级别。

华为 AAA 配置分三步：**模板 → 方案 → 域**，最后在 VTY（Virtual Teletype，虚拟终端）下启用 AAA。方案（scheme）是认证、授权或计费方式的组合与顺序；域（domain）把方案和服务器模板绑定给某类用户，用户以 `用户名@域名` 指定，不带域名用默认域。

| 步骤 | 常见命令 | 容易漏掉的点 |
|---|---|---|
| 1. 模板 | `radius-server template NAME` 或 `hwtacacs-server template NAME`，模板视图配服务器地址、端口、`shared-key cipher ...` | 模板建了但域里没引用等于没配；密钥不一致无响应 |
| 2. 方案 | `authentication-scheme NAME` 下 `authentication-mode radius local`；授权、计费方案类似 | 只配认证不配授权/计费，可能登录后无权限或没审计 |
| 3. 域 | `domain example.com` 下引用三个方案及 `radius-server NAME` 或 `hwtacacs-server NAME` | 用户名带正确域名（如 `admin@example.com`），或确保默认域已配置 |
| 4. 接口启用 | `user-interface vty 0 4` 下 `authentication-mode aaa` | 漏了这步配置不生效，登录仍走本地密码 |

`authentication-mode radius local` 表示认证时**先尝试 RADIUS，服务器不可达或超时时再尝试本地认证**，是生产环境几乎必配的兜底：只写 `authentication-mode radius` 时，AAA 服务器宕机或网络中断后管理员无法登录，只能去机房接 Console 口。本地兜底主要应对服务器不可达或超时，服务器明确拒绝时不要指望本地账号绕过；本地账号要提前建好并设好权限级别和服务类型，如 `local-user admin password irreversible-cipher <密码>`、`privilege level 15`、`service-type ssh`，共享密钥和密码用 `cipher` 或 `irreversible-cipher` 存储。

### 4.4 命令语法与最小实验

实验目标：配置 RADIUS 模板指向不可达服务器（用 RFC 5737 文档地址 `192.0.2.10` 模拟），认证方案用 `radius local` 兜底并创建本地管理员，通过 SSH（Secure Shell，安全外壳协议）登录验证「服务器不可达时回退本地认证」。eNSP（Enterprise Network Simulation Platform，企业网络仿真平台）无内置 RADIUS 服务器，本实验重点验证模板、方案、域、VTY 的关联；HWTACACS 给出配置结构，以设备版本为准。

| 设备 | 接口 / 地址 | 说明 |
|---|---|---|
| SW1 | VLAN 10 接口 `192.168.10.1/24` | 被管理设备，VTY 远程登录 |
| 管理 PC | `192.168.10.10/24` | 通过 SSH 登录 SW1 |
| RADIUS 服务器（模拟） | `192.0.2.10`，UDP 1812/1813 | 故意不可达，验证本地兜底 |

**SW1：**

```
system-view
sysname SW1
radius-server template radius1
 radius-server shared-key cipher Example@123
 radius-server authentication 192.0.2.10 1812
 radius-server accounting 192.0.2.10 1813
 quit
aaa
 authentication-scheme AUTH1
  authentication-mode radius local
  quit
 authorization-scheme AUTHZ1
  authorization-mode radius local
  quit
 accounting-scheme ACCT1
  accounting-mode radius
  quit
 domain example.com
  authentication-scheme AUTH1
  authorization-scheme AUTHZ1
  accounting-scheme ACCT1
  radius-server radius1
  quit
 quit
local-user admin password irreversible-cipher Example@456
local-user admin privilege level 15
local-user admin service-type ssh
interface GigabitEthernet0/0/1
 port link-type access
 port default vlan 10
interface Vlanif 10
 ip address 192.168.10.1 24
user-interface vty 0 4
 authentication-mode aaa
 protocol inbound ssh
```

HWTACACS 配置结构与 RADIUS 类似，区别在模板命令、模式关键字和默认端口：

```
hwtacacs-server template tac1
 hwtacacs-server shared-key cipher Example@123
 hwtacacs-server authentication 192.0.2.20
 hwtacacs-server authorization 192.0.2.20
 hwtacacs-server accounting 192.0.2.20
 quit
aaa
 authentication-scheme TAC_AUTH
  authentication-mode hwtacacs local
  quit
 authorization-scheme TAC_AUTHZ
  authorization-mode hwtacacs local
  quit
 accounting-scheme TAC_ACCT
  accounting-mode hwtacacs
  quit
 domain example.com
  authentication-scheme TAC_AUTH
  authorization-scheme TAC_AUTHZ
  accounting-scheme TAC_ACCT
  hwtacacs-server tac1
  quit
 quit
```

参数解释：`radius-server template radius1` 只创建模板，必须在域下用 `radius-server radius1` 引用；`shared-key cipher` 后的密钥要与服务器一致；`authentication-mode radius local` 是「先远端后本地」；`authorization-mode radius local` 对应授权回退；域把三个方案和服务器模板绑定；`local-user` 创建本地兜底管理员，`privilege level 15` 是最高权限，`service-type ssh` 允许 SSH 登录；VTY 下 `authentication-mode aaa` 让登录走 AAA。HWTACACS 模板默认用 TCP 49；命令级授权还需开启相应功能，具体命令随版本不同。

验证：`display radius-server configuration template radius1` 和 `display domain name example.com` 确认模板与域绑定存在。用管理 PC 通过 SSH 登录 SW1，用户名 `admin@example.com`，密码为本地账号密码；预期先尝试联系 `192.0.2.10`，超时后回退本地认证并登录成功。若把方案临时改成只有 `authentication-mode radius`，同样账号在服务器不可达时会登录失败；实验结束恢复 `radius local`。

### 4.5 易错点

| <span class="mark-bad">误解</span> | <span class="mark-good">正解</span> |
|---|---|
| RADIUS 基于 TCP 49，HWTACACS 基于 UDP 1812/1813 | 说反了：RADIUS 用 UDP，认证 1812、计费 1813（老 1645/1646）；HWTACACS 用 TCP 49。 |
| RADIUS 整包加密，HWTACACS 只加密密码 | 反过来：RADIUS 主要隐藏密码和认证字，其余属性多为明文；HWTACACS 对报文载荷整体加密。 |
| RADIUS 支持命令级授权，HWTACACS 只做认证 | RADIUS 认证授权合一但只下发粗粒度属性；HWTACACS 三分离，支持命令级授权，适合管理员登录审计。 |
| `authentication-mode radius local` 表示同时认证，或 RADIUS 拒绝后一定走本地 | 它表示先 RADIUS，服务器不可达/超时才回退本地；服务器明确拒绝时不要指望本地绕过。 |
| 建了模板和方案设备就会自动用 RADIUS | 还必须在域里绑定方案和服务器模板，并在 VTY 下设 `authentication-mode aaa`；漏一环都不生效。 |

### 4.6 考点等级与出题角度

| 等级 | 要掌握的内容 | 常见出题角度 |
|---|---|---|
| **★★★ 必须背** | AAA 三个 A 的含义；RADIUS 使用 UDP、认证 1812、计费 1813（老 1645/1646），认证授权合一，不支持命令级授权；HWTACACS 使用 TCP 49，三分离，支持命令级授权；`authentication-mode radius local` 先远端后本地 | 端口与协议配对；给「按命令控制管理员权限」的需求选协议；问服务器宕机如何避免把自己锁在门外 |
| **★★ 会用** | 模板→方案→域→VTY 的关联配置；`radius-server template`、`authentication-scheme`、`authorization-scheme`、`accounting-scheme`、`domain`、`radius-server` 引用；本地用户权限；模板查看命令 | 配置补全与排错：为何配了 RADIUS 还是本地登录、为何共享密钥不一致超时、为何登录后没有权限 |
| **★ 了解** | RADIUS RFC 2865/2866 与属性下发；HWTACACS 与 TACACS+ 关系；计费 Start/Stop 报文；802.1X 用 RADIUS 后端认证；密码隐藏与共享密钥 | 哪种协议加密范围更大、哪种适合用户上网计费、计费报文类型 |

## 第 5 讲 iStack 与 CSS：堆叠与集群

### 5.1 问题与来历

远航贸易总部一栋楼有 6 台接入交换机，分给研发部、销售部和财务部。传统做法是每台单独配 VLAN、设管理地址、登录升级，改一次全网 VLAN 或 ACL 要登录 6 台各敲一遍；核心层两台框式交换机做双机冗余要跑 VRRP、STP（Spanning Tree Protocol，生成树协议）和 OSPF（Open Shortest Path First，开放最短路径优先），切换等收敛，STP 还会阻塞一半上联带宽。

**iStack**（Intelligent Stack，智能堆叠）与 **CSS**（Cluster Switch System，集群交换机系统）把多台物理交换机虚拟成**一台逻辑交换机**：一个管理 IP、一份配置、一个主控，跨设备端口可像同一台设备的端口一样做链路聚合。注意：eNSP 对堆叠和集群支持非常有限，无法完整模拟选举、跨设备 Eth-Trunk（Ethernet Trunk，以太网链路聚合）和分裂行为，本讲以概念、故障分析和命令框架为主。

### 5.2 术语逐个讲

:::term iStack | Intelligent Stack（智能堆叠）
把多台**盒式交换机**通过专用堆叠线缆或支持堆叠的业务端口连接起来，虚拟成一台逻辑交换机，常见支持 2～9 台成员，上限随型号和版本变化。角色分 **Master**（主交换机，负责管理、配置同步和转发控制）、**Standby**（备交换机，主故障时接替）、**Slave**（从交换机，接受管理并参与转发）。每个成员有唯一的 Stack ID（堆叠标识，默认通常为 0）；堆叠优先级默认 100，大者优先；堆叠端口常用逻辑编号 `stack-port 0/1`、`0/2`。选举顺序：运行时间长的优先 → 优先级高者优先 → MAC 地址小者优先。
:::

:::term CSS | Cluster Switch System（集群交换机系统）
把两台**框式交换机**通过集群卡或支持集群的业务端口连接起来，虚拟成一台逻辑设备的集群技术，典型用于核心层或汇聚层双机。角色分 CSS 主设备和 CSS 备设备，需要配置集群 ID 和集群优先级（大者优先，具体规则随型号和版本变化）。CSS 对外是一台设备、一个管理地址，两台框式设备一起转发；命令与集群方式强相关，本讲以概念为主。
:::

:::term MAD | Multi-Active Detection（多主检测）
堆叠或集群正常时只有一组控制平面；如果堆叠线缆或集群链路全断，两组成员可能各自选出一个 Master，形成**双主**（堆叠分裂、Split-Brain）。双主会导致两边使用相同管理 IP、MAC 和配置，引发地址冲突、流量黑洞甚至二层环路。MAD 检测到多主后让其中一侧进入 Recovery 状态并关闭业务端口（保留管理口、堆叠口等，以版本为准），保证只有一侧转发。常见方式有直连检测、代理检测和中继检测。
:::

### 5.3 原理与机制

| 对比项 | iStack（盒式堆叠） | CSS（框式集群） |
|---|---|---|
| 适用设备 | 盒式交换机 | 框式交换机 |
| 成员数量 | 常见 2～9 台 | 通常 2 台 |
| 连接方式 | 专用堆叠线缆或堆叠业务口 | 集群卡或业务口集群 |
| 典型位置 | 接入层、汇聚层 | 核心层、汇聚层 |
| 角色 | Master、Standby、Slave | CSS 主、CSS 备 |
| 对外表现 | 一台逻辑交换机、一个管理 IP、一份配置 | 一台逻辑设备、一个管理 IP、一份配置 |
| 主要价值 | 简化管理、跨设备 Eth-Trunk、双活转发 | 核心双机冗余、消除 VRRP/STP 收敛等待、提升上联利用率 |
| 模拟器支持 | 支持有限，完整特性需真机 | eNSP 基本不支持完整 CSS，按概念掌握 |

Stack ID 必须唯一，修改常用 `stack slot 0 renumber 1`，**保存并重启后生效**；物理接口加入堆叠端口后通常不能再当普通业务口。堆叠拓扑推荐**环形**：每台设备的两个堆叠口分别接上下游、首尾闭合，任意一条链路断开仍保持一个堆叠；链形一条链路断就可能分成两半。

**堆叠分裂与 MAD**：堆叠线缆全断时，一个堆叠可能分裂成两个分区各自选主；没有 MAD 时两个分区使用同一管理 IP、同一套 MAC 和配置，会出现 IP 冲突、流量发错分区、配置分叉、跨设备 Eth-Trunk 引发环路等问题。MAD 检测方式分**直连检测**（专用 MAD 链路直接互发）、**代理检测**（通过支持 LACP（Link Aggregation Control Protocol，链路聚合控制协议）或 STP 的中间设备代理转发）、**中继检测**（通过支持中继转发的中间设备转发）。检测到双主后，系统让其中一侧进入 Recovery 状态并关闭业务端口，修复链路后重新合并，配置以选举出的 Master 为准。

**跨设备 Eth-Trunk 与双活**：堆叠/CSS 之后，两台核心被视为一台设备，跨成员物理链路可加入同一个 Eth-Trunk，对端 LACP 看到的是同一台设备，所有成员链路同时转发、按哈希负载分担，一条故障其余继续转发。配置框架如下（接口名前缀以设备为准）：

```
interface Eth-Trunk 1
 mode lacp-static
 trunkport GigabitEthernet 0/0/1
 trunkport GigabitEthernet 1/0/1
```

`mode lacp-static` 是静态 LACP 模式，两端都要配；两条 `trunkport` 分别来自堆叠成员 0 和成员 1。

### 5.4 命令语法与最小实验

以下给出两台盒式交换机组成 iStack 的命令框架，真实上线前按型号版本查阅配置指南，命令以设备版本为准。

**SwitchA（Stack ID 0，优先级 200）：**

```
system-view
sysname SwitchA
stack slot 0 priority 200
interface stack-port 0/1
 port interface GigabitEthernet0/0/1 enable
 quit
interface stack-port 0/2
 port interface GigabitEthernet0/0/2 enable
 quit
```

**SwitchB（Stack ID 1，优先级默认 100）：**

```
system-view
sysname SwitchB
stack slot 0 renumber 1
interface stack-port 1/1
 port interface GigabitEthernet0/0/1 enable
 quit
interface stack-port 1/2
 port interface GigabitEthernet0/0/2 enable
 quit
```

参数解释：SwitchA 的 Stack ID 保持默认 0，`stack slot 0 priority 200` 把优先级设为 200，使它更可能当选 Master；`interface stack-port 0/1`、`0/2` 是逻辑堆叠端口，分别把物理口 GE0/0/1、GE0/0/2 加入，逻辑编号第一段是 Stack ID，第二段是堆叠口编号。SwitchB 用 `stack slot 0 renumber 1` 把 Stack ID 从默认 0 改成 1，**通常保存并重启后生效**，重启前接口命名仍按旧 ID；然后在 `1/1`、`1/2` 中加入自己的物理口。连线建议做成环形：A 的 0/1 接 B 的 1/2，A 的 0/2 接 B 的 1/1。

验证命令：

```
display stack
display stack topology
display stack configuration
```

预期 `display stack` 显示两台成员，一台 Master、一台 Standby（两台时通常没有 Slave）；`display stack topology` 显示堆叠端口连接关系。CSS 命令与集群卡/业务口方式、框式型号强相关，考试只需记住「两台框式、主备角色、对外一台设备、配合跨设备 Eth-Trunk、模拟器有限」这些结论。

### 5.5 易错点

| <span class="mark-bad">误解</span> | <span class="mark-good">正解</span> |
|---|---|
| iStack 用于两台框式交换机，CSS 用于 2～9 台盒式交换机 | 说反了：iStack 是盒式交换机堆叠（常见 2～9 台），CSS 是框式交换机集群（通常 2 台）。 |
| Stack ID 可以重复，只要优先级不同就行 | Stack ID 必须唯一，冲突会导致堆叠建立失败或成员无法加入，修改后需保存重启生效。 |
| 堆叠用链形更省端口，断了也没关系 | 链形一条链路断就可能分成两个分区，推荐环形；任意一条堆叠链路断开仍保持连通。 |
| 堆叠分裂后会自动半容量运行，不需要 MAD | 分裂后可能双主、IP/MAC 冲突甚至环路，必须部署 MAD，检测后关闭一侧业务端口进入 Recovery。 |

### 5.6 考点等级与出题角度

| 等级 | 要掌握的内容 | 常见出题角度 |
|---|---|---|
| **★★★ 必须背** | iStack（盒式，2～9 台）与 CSS（框式，2 台）适用对象；角色 Master/Standby/Slave；选举顺序（运行时间→优先级→MAC）；Stack ID 唯一、优先级默认 100 大者优、堆叠端口推荐环形；堆叠分裂（双主）与 MAD；跨设备 Eth-Trunk 双活 | 盒式/框式配对题；给参数判断谁当选 Master；问堆叠线全断会怎样、怎么防；问堆叠相比 VRRP+STP 的优势 |
| **★★ 会用** | iStack 配置框架（`stack slot ... priority`、`renumber`、`interface stack-port`、`port interface ... enable`）；跨设备 Eth-Trunk 的 LACP 配置；`display stack`、`display stack topology`；MAD 三种检测思路 | 配置补全题；排错题问堆叠为何没建立（Stack ID 冲突、端口未加入、线缆/版本）；问无直连链路用哪种 MAD |
| **★ 了解** | CSS 集群卡与业务口集群方式；框式槽位与角色；MAD 检测后 Recovery 状态细节；堆叠合并时配置取舍；堆叠/集群与 VRRP、STP 的配合 | 选择题考 CSS 基本特征、MAD 检测方式名称、哪些场景需要 MAD |

## 考点与必背（加餐 A 汇总）

| 等级 | 要掌握的内容 |
|---|---|
| **★★★ 必须背** | VRRP 虚拟 MAC `00-00-5E-00-01-{VRID}`（末位十六进制）、优先级 1～254/默认 100/大者优/相同比接口 IP/255 拥有者/0 退出、协议号 112、组播 `224.0.0.18`、静默约 3.6 秒、track、免费 ARP；IPSG 查 IP、DAI 查 ARP、共用 DHCP Snooping 绑定表；DSCP 6 位（EF 46、AF41 34、BE 0）、CoS 3 位、语音 PQ + 其余 WRR、CAR 丢弃/GTS 缓存、CIR/CBS、MQC 四步；RADIUS UDP 1812/1813、HWTACACS TCP 49 支持命令级授权、`radius local`；iStack 盒式 2～9 台/CSS 框式 2 台、选举顺序、MAD、跨设备 Eth-Trunk。 |
| **★★ 会用** | VRRP、DHCP Snooping+IPSG+DAI、MQC、AAA、iStack 配置与 `display` 验证；静态绑定。 |
| **★ 了解** | RFC、Option 82、IntServ/DiffServ、PBR、双速率三色标记、802.1X、MAD 三种检测。 |

### 记忆口诀

- **「VRRP 虚拟 MAC：0000-5e00-01 加 VRID 十六进制；默认 100，拥有者 255，大者当主」**。
- **「接口 down 毫秒切，静默死亡三点六；设备活着上行断，track 降权；免费 ARP 刷交换机 MAC」**。
- **「IPSG 看 IP，DAI 看 ARP，绑定表来自 DHCP Snooping；静态地址先绑好，信任端口只接服务器」**。
- **「DSCP 六位 CoS 三，语音 EF 四十六，视频 AF41 三十四；语音 PQ 其余 WRR；CAR 丢包 GTS 缓存」**。
- **「RADIUS 两个 UDP 口 1812、1813；HWTACACS 一个 TCP 49；堆叠先比运行时间，再比优先级，再比 MAC」**。

### 高频易错点清单

| <span class="mark-bad">常见误解</span> | <span class="mark-good">正确理解</span> |
|---|---|
| VRRP 虚拟 MAC 照抄十进制 VRID；优先级 0～255 随便配 | 末位是十六进制（VRID 10 → `...010a`）；可配 1～254，255 是 IP 拥有者，0 用于主动退出。 |
| VRRP 切换永远 3.6 秒；上行假活会自动切 | 静默死亡约 3.6 秒，本地接口 down 毫秒级；上行假活要配 track。 |
| DSCP 3 位、CoS 6 位，EF 是 34；CAR 缓存、GTS 丢弃 | DSCP 6 位、CoS 3 位，EF 46、AF41 34；CAR 丢弃/重标记，GTS 缓存。 |
| RADIUS 用 TCP 49 且支持命令级授权；`radius local` 不用建本地账号 | RADIUS 用 UDP 1812/1813、不支持命令级授权；TCP 49 属 HWTACACS；本地兜底需可用本地账号。 |
| 堆叠分裂自动半容量运行；iStack 是框式集群 | 分裂可能双主冲突甚至环路，需 MAD；iStack 盒式 2～9 台，CSS 框式 2 台。 |

:::exam 考试速记
加餐 A 题多考「字段 + 数字 + 场景判断」。VRRP 先算虚拟 MAC（VRID 转十六进制），再按优先级（1～254、默认 100、大者优、相同比接口 IP、255 拥有者、0 退出）判断，最后看场景：接口 down 快切、静默死亡约 3.6 秒、上行断用 track 看 `PriorityRun` 是否低于 `PriorityConfig`。IPSG/DAI 先问防什么：假 IP 找 IPSG，假 ARP 找 DAI，都查绑定表，私接 DHCP 服务器靠信任端口。QoS 看位数与取值（DSCP 6 位、CoS 3 位、EF 46、AF41 34、BE 0），再选队列（语音 PQ + 其余 WRR）与限速（超速丢弃 CAR、超速缓存 GTS），MQC 四步缺一不可。AAA 看端口与场景：RADIUS 是 UDP 1812/1813、认证授权合一；HWTACACS 是 TCP 49、三分离、能管命令；别忘模板→方案→域与 `radius local`。堆叠集群记盒式 iStack 对框式 CSS、选举顺序、Stack ID 唯一、环形连接、分裂靠 MAD、跨设备 Eth-Trunk 双活。
:::

## 加餐自测题（5 题） {#quiz}

**1.【单选】** 远航贸易 R1、R2 组成 VRRP 组，VRID 20，虚拟 IP `192.168.20.254`。R1 配 `priority 120` 并配置 `vrrp vrid 20 track interface GigabitEthernet0/0/1 reduced 30`，R2 默认配置。R1 上行口故障、局域网口正常时，下列正确的是：

A. R1 的 `PriorityRun` 变成 255，仍是 Master  
B. R2 需等约 3.6 秒才接管，因为 VRRP 只能靠通告超时发现故障  
C. R1 的 `PriorityRun` 降为 90，R2 抢占成为 Master，虚拟 MAC 为 `0000-5e00-0114`  
D. R1 的 `PriorityConfig` 变成 90，`PriorityRun` 保持 120  

**2.【单选】** SW1 开启 DHCP Snooping，GE0/0/1 接合法 DHCP 服务器并为信任端口，GE0/0/2、GE0/0/3 接 PC1、PC2 并开启 `ip source check user-bind enable` 与 `arp anti-attack check user-bind enable`。PC1 通过 DHCP 正常上网；PC2 手动改 IP 并伪造网关 ARP 应答。下列正确的是：

A. PC1 正常；PC2 新 IP 不在绑定表，IP 报文被 IPSG 丢弃，伪造网关 ARP 也被 DAI 丢弃  
B. PC2 仍能通信，因为 IPSG 只检查 ARP  
C. PC2 的静态 IP 会自动写入绑定表  
D. DAI 检查 IP 源地址，IPSG 检查 ARP  

**3.【单选】** 远航贸易出口月末拥塞，计划把语音标 EF 并优先转发，其余业务按权重分享带宽，并限制超速流量。关于相关 QoS 知识，正确的是：

A. 语音应标 DSCP 34 进 PQ，视频标 DSCP 46 进 WRR  
B. CAR 会先缓存超速报文，GTS 会直接丢弃  
C. DSCP 占 3 位，CoS 占 6 位，EF 十进制是 46  
D. 语音标 DSCP 46 进 PQ，其余用 WRR；CAR 对超速丢弃或重标记，GTS 缓存后发送  

**4.【多选】** 远航贸易要集中管理四十多台设备的管理员登录，按命令控制权限并记录审计；同时员工通过 802.1X 接入无线网需要认证计费。下列说法正确的有：

A. RADIUS 基于 TCP 49，三分离，支持命令级授权  
B. RADIUS 基于 UDP，认证 1812、计费 1813，认证授权合一，通常只隐藏密码，适合用户接入认证  
C. HWTACACS 基于 UDP 1812/1813，认证授权合一，不支持命令级授权  
D. HWTACACS 基于 TCP 49，三分离，支持命令级授权，适合管理员登录与命令审计  

**5.【多选】** 远航贸易接入层 6 台盒式交换机组成 iStack 环网，核心两台框式交换机做 CSS，并用跨设备 Eth-Trunk 双活转发。下列说法正确的有：

A. Stack ID 必须唯一，主备选举通常先比运行时间，再比优先级，最后比 MAC  
B. 堆叠线缆全断后两个分区会自动半容量运行，不会双主，不需要 MAD  
C. 堆叠分裂可用 MAD 检测双主并让一侧业务端口关闭或降级；跨设备 Eth-Trunk 可让多条成员链路同时转发  
D. iStack 用于两台框式交换机，CSS 用于 2～9 台盒式交换机

## 加餐自测题答案与解析 {#quiz-answers}

**1. 答案：C。** R1 的优先级 120 因 track 降低 30，`PriorityRun` 变为 90，`PriorityConfig` 仍为 120；R2 默认优先级 100 高于 90，抢占成为 Master。VRID 20 = `0x14`，虚拟 MAC 为 `0000-5e00-0114`。A 错在 255 是 IP 拥有者专用；B 错在 track 靠优先级变化触发；D 错在配置值不会随 track 改变。

**2. 答案：A。** IPSG 检查入方向 IP 报文的源 IP、源 MAC、VLAN、端口是否与绑定表一致，PC2 的新 IP 不在表中被丢弃；DAI 检查 ARP 报文的源 IP、源 MAC、VLAN、端口是否与绑定表一致，伪造网关 ARP 同样被丢弃。B 把 IPSG 与 DAI 的检查对象说反；C 错在静态 IP 不会自动生成动态表项；D 也把职责说反。

**3. 答案：D。** EF 对应 DSCP 46，常用于语音，进 PQ 获得最低时延；其余业务进 WRR 按权重分享带宽。CAR 是流量监管，超速报文直接丢弃或重标记；GTS 是流量整形，超速报文缓存后发送，会增加时延。A 把 EF 与 AF41 的取值和队列用反；B 把 CAR 与 GTS 说反；C 把位数说反。

**4. 答案：B、D。** RADIUS 基于 UDP，认证 1812、计费 1813（老 1645/1646），认证授权合一，只隐藏密码等字段，适合用户接入认证，B 正确；HWTACACS 基于 TCP 49，三分离，支持命令级授权，适合管理员登录和命令审计，D 正确。A 把 HWTACACS 的特性安到 RADIUS 上；C 把 RADIUS 的端口和特性安到 HWTACACS 上。

**5. 答案：A、C。** 堆叠成员 Stack ID 必须唯一，选举通常按运行时间、优先级、MAC 地址依次比较，A 正确；堆叠线缆全断会分裂出两个可能各自选主的分区，需要 MAD（Multi-Active Detection，多主检测）发现并处理，C 正确。B 错在分裂后可能双主、IP/MAC 冲突甚至环路，不会自动安全半容量运行；D 把 iStack 与 CSS 的适用设备说反。

---

**下一章预告：加餐 B 补丁课七讲**——集中补齐 URPF、端口安全、NTP、GRE、BFD、GR/NSF/NSR 和企业网络方案名词，和加餐 A 一起把 HCIA 常见缺口补齐。
