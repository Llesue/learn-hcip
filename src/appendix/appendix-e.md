# 附录 E · 考前速览 {#appendix-e}

<p class="chapter-sub">进考场前 30 分钟翻一遍：数字、端口、默认值、状态机、选路顺序、LSA 与特殊区域</p>

:::note 使用说明
本附录只放「考前最后一眼」：能直接排除选项的数字、表格和一句话结论。按 E.1～E.8 顺序翻，先遮右列自己复述，再对照左列；不要在这里学新东西，拿不准的数字以设备版本为准。最后把文末的考试速记默念一遍。
:::

## E.1 必背数字速查

数字题只考位数、长度、时间、范围、优先级五类。先记住单位和方向；端口和协议号在 E.2，默认值和优先级在 E.3。

### E.1.1 位、字节与长度

| 项目 | 数值 | 确认要点 |
|---|---|---|
| IPv4 地址 | 32 位（4 字节） | IPv6 为 128 位、8 组四位十六进制，`::` 只用一次 |
| MAC 地址 | 48 位 | 二层转发依据，逐跳重写；IP 地址不变 |
| 以太网 MTU | 1500 字节 | 封装增加开销后要相应调整 |
| 802.1Q 标签 | 4 字节；VID 12 位，可用 1～4094 | TPID `0x8100`，PRI 3、CFI/DEI 1；VLAN 1 默认 |
| IPv6 首部 | 固定 40 字节 | 无校验和、无分片字段；扩展头另算 |
| TCP / UDP 首部 | TCP 最小 20 字节；UDP 8 字节 | 端口号写在传输层头里 |
| GRE 开销 | 24 字节 | 协议号 47；有效 MTU 1476；不加密 |
| VXLAN 封装 | VXLAN 头 8 字节，VNI 24 位 | UDP 4789；VNI 约 1677 万个；开销约 50 字节 |
| VXLAN 路径 MTU | 至少 1550 字节 | 外层 IPv6 时开销 70 字节 |
| MPLS 标签头 | 32 位（4 字节） | Label 20、EXP/TC 3、S 1、TTL 8；标签值约 104 万个 |
| BGP 公共头 | 19 字节 | Marker 16 + Length 2 + Type 1；长度 19～4096 字节 |
| BGP 四种报文最小长度 | Keepalive 19、Notification 21、Update 23、Open 29 字节 | 按这四组数字记 |
| ACL 编号 | 基本 2000、高级 3000、二层 4000、用户自定义 5000 起 | 各段均以 999 结束；基本匹配源，高级匹配更多字段 |
| IS-IS NET | 总长 8～20 字节 | Area ID 1～13 + System ID 6 + NSEL 1（`00`） |
| IS-IS 窄度量 | 接口 1～63，整条路径 1023 | 华为接口默认度量值 10，不是 1 |
| IS-IS LSP 最大 | 约 1492 字节 | 每条约 12 字节可装一条前缀 |
| OSPF LSA 序列号 | 从 `0x80000001` 起，越大越新 | MaxAge 视为最新，用于撤销 |
| IPv6 规划长度 | `/48` 站点、`/56` 较小站点、`/64` 子网、`/128` 主机 | SLAAC 的 RA 前缀必须 `/64` |
| QoS 标记位数 | DSCP 6 位（0～63）；CoS 3 位（0～7） | EF 46、AF41 34、BE 0；IP Precedence 是前 3 位 |

### E.1.2 计时器与老化

| 协议 / 项目 | 默认值 | 备注 |
|---|---|---|
| STP 三个计时器 | Hello 2 秒、Max Age 20 秒、Forward Delay 15 秒 | 以根桥为准；收敛约 30～50 秒 |
| RSTP / MSTP | P/A 握手，边缘端口直接转发 | 收敛亚秒到数秒；端口状态 3 种 |
| OSPF Hello / Dead | 广播、P2P 10 / 40 秒；NBMA、P2MP 30 / 120 秒 | 两端必须一致 |
| OSPF LSA 老化 | MaxAge 3600 秒；刷新 1800 秒；MaxAgeDiff 900 秒 | 序列号相同先比校验和，再比老化时间 |
| IS-IS 邻居计时 | Hello 10 秒、Hold 30 秒 | 广播网 DIS 每 10 秒发 CSNP |
| IS-IS LSP 时序 | 刷新 900 秒；剩余生存时间 1200 秒 | 1200 秒内不刷新即老化清除 |
| BGP Hold / Keepalive | 180 秒 / 60 秒（约 1/3） | 取两端 Open 较小值；0 表示不启用 |
| BGP 重试 | RFC 建议 120 秒，部分华为版本 32 秒 | `timer connect-retry` 可调，以设备版本为准 |
| IGMP 查询 | 华为普遍查询 60 秒；RFC 默认 125 秒；响应上限 10 秒；健壮系数 2 | 华为特定组查询 1 秒，2 次无 Report 删除；v1 超时约 3 分钟 |
| PIM | Hello 30 秒，保持 105 秒（3.5 个周期） | PIM-DM 剪枝约 3 分钟，以设备版本为准 |
| VRRP | 通告 1 秒 | 默认优先级 100、拥有者 255；Master_Down = 3 × 通告 + Skew_Time |
| DHCP | 租期默认 1 天 | Discover → Offer → Request → Ack；首次 Request 也广播 |
| BFD | 检测时间 = 发送间隔 × 检测倍数 | 检测倍数默认 3；例 50 ms × 3 = 150 ms；只检测不选路 |
| NTP | stratum 0～15，16 表示不可用 | 数值越小越权威；stratum 0 是参考时钟 |

### E.1.3 地址范围与保留地址

| 类别 | 范围 / 值 | 要点 |
|---|---|---|
| IPv4 私网 | 10.0.0.0/8、172.16.0.0/12、192.168.0.0/16 | RFC 1918；企业内网用这些 |
| IPv4 文档示例 | 192.0.2.0/24、198.51.100.0/24、203.0.113.0/24 | RFC 5737；模拟公网用这些 |
| IPv4 链路本地 | 169.254.0.0/16 | IPv6 LLA 的 IPv4 对应物 |
| 组播地址范围 | 224.0.0.0/4（224.0.0.0～239.255.255.255） | D 类地址；IPv6 无广播 |
| 本地链路组播 | 224.0.0.0/24 | 路由器不转发；.1 主机、.2 路由器、.5/.6 OSPF、.9 RIP、.13 PIM、.18 VRRP、.22 IGMPv3 |
| SSM / 管理范围 | 232.0.0.0/8 / 239.0.0.0/8 | SSM 用于指定源；239/8 类似组播私网 |
| 组播 MAC 映射 | 01-00-5E + 组播 IP 低 23 位 | 32 个组播 IP 共用 1 个 MAC，主机按 IP 过滤 |
| IPv6 GUA | 2000::/3 | 全球单播地址 |
| IPv6 LLA | fe80::/10 | 只在本地链路；ping 时用 `-i` 指定出接口 |
| IPv6 ULA | fc00::/7（常用 fd00::/8） | 类似私网，不能在公网路由 |
| IPv6 组播 | ff00::/8 | ff02::1 所有节点、.2 所有路由器、.5/.6 OSPFv3、ff02::1:ffXX:XXXX 被请求节点 |
| IPv6 环回 / 未指定 | ::1/128 / ::/128 | 未指定地址用作 DAD 的源地址 |
| 任播 | 无专用前缀 | 同一单播地址配多台设备，路由选最近的一台 |
| 私有 AS 号 | 2 字节 64512～65534；4 字节 4200000000～4294967294 | 题目用 65001、65002 等私有号 |
| VRRP 虚拟 MAC | 0000-5e00-01XX | XX 为 VRID 十六进制；VRID 范围 1～255 |
| MPLS 保留标签 | 0 显式空、3 隐式空、14 OAM 告警 | 0～15 保留；16～1023 静态、1024 以上动态（以版本为准） |

### E.1.4 MPLS / VXLAN / IPv6 / SDN 数字速查

| 技术 | 必背数字 | 一句话确认 |
|---|---|---|
| MPLS | 标签 32 位（20/3/1/8）；保留 0、3、14；LDP 646（UDP 发现、TCP 会话）；VPNv4 的 AFI 1、SAFI 128；RD/RT 64 位 | 标签本地有效；PHP 用 3；外层 LDP、内层 MP-BGP |
| VXLAN / EVPN | UDP 4789；VXLAN 头 8 字节；VNI 24 位；开销约 50 字节，MTU ≥ 1550；EVPN Type 1～5 | Type 2 发 MAC/IP、Type 3 头端复制、Type 5 发前缀 |
| IPv6 | 128 位；首部 40 字节；ICMPv6 58；NDP 133～136；SLAAC 前缀 /64；OSPFv3 89；GRE 47、24 字节、MTU 1476 | 取消广播；OSPFv3 Router ID 仍是 32 位 IPv4 格式 |
| SDN / 自动化 | NETCONF SSH 830；RESTCONF HTTPS 443；SNMP 161/162；Telemetry 推 | NETCONF 用 XML；YANG 只建模；SDN 控制面集中 |

## E.2 协议号与端口速查

协议号在 IP 头里，端口号在传输层头里。OSPF、PIM、VRRP、ICMP 只有协议号；GRE 的 47 是协议号，不是端口。

| 协议 / 服务 | 协议号 / 端口 | 承载 | 一句话易错点 |
|---|---|---|---|
| ICMP / ICMPv6 | 1 / 58 | IP / IPv6 | ping、tracert 的基础；ICMPv6 还承载 NDP |
| IGMP | 2 | IP（TTL=1） | 查询到 224.0.0.1，离开到 224.0.0.2 |
| TCP / UDP | 6 / 17 | IP | TCP 可靠、UDP 无连接 |
| GRE | 47 | IP | 不加密；要加密套 IPSec |
| OSPF / OSPFv3 | 89 | IP / IPv6 | OSPFv3 基于链路，用 LLA 建邻居 |
| PIM | 103 | IP | Hello 发往 224.0.0.13，TTL=1 |
| VRRP | 112 | IP | 通告发往 224.0.0.18 |
| SSH / Telnet | 22 / 23 | TCP | 华为 NETCONF 也可另开在 22 |
| DNS | 53 | UDP/TCP | 查询用 UDP，区域传送用 TCP |
| DHCP | 67（服务器）/ 68（客户端） | UDP | Discover、Offer、Request、Ack 四步 |
| TFTP / NTP | 69 / 123 | UDP | NTP 用 stratum 表示层级 |
| SNMP | 161（轮询）/ 162（Trap） | UDP | SNMP 是拉模式 |
| HTTP / HTTPS | 80 / 443 | TCP | RESTCONF 默认基于 HTTPS |
| BGP | 179 | TCP | 稳定状态是 Established |
| NETCONF | 830 | TCP/SSH | 不是 22；用 XML 编码 |
| LDP 发现 / 会话 | 646 / 646 | UDP / TCP | 发现用 UDP，会话用 TCP，依赖 IGP |
| BFD | 3784 / 3785 | UDP | 控制报文 3784/3785，Echo 用 3785（了解） |
| MSDP | 639 | TCP | Anycast RP 之间用 SA 同步源信息 |
| RADIUS 认证 / 计费 | 1812 / 1813 | UDP | 老版本 1645/1646；只隐藏密码字段 |
| HWTACACS | 49 | TCP | 认证、授权、计费分离，支持命令级授权 |
| VXLAN | 4789 | UDP | 目的端口固定 4789，源端口按内层流哈希 |

## E.3 优先级与默认值速查

优先级题先问「谁和谁比、数值大还是小优」；默认值题先想设备型号和版本，拿不准写「以设备版本为准」。

| 项目 | 默认值 | 方向 / 说明 |
|---|---|---|
| 交换机端口类型 / PVID | Access / VLAN 1 | Trunk 默认只放行 VLAN 1 |
| STP 模式 | MSTP，默认开启 | 华为 S 系列；兼容 STP、RSTP |
| 桥优先级 / 端口优先级 | 32768（步长 4096）/ 128（步长 16） | 桥 ID 小者优；root primary 为 0，secondary 为 4096 |
| OSPF DR 优先级 | 1（范围 0～255） | 大者优；0 不参选；DR 不可抢占，有 BDR |
| OSPF 参考带宽 / Cost | 100 Mbit/s；Cost = 参考带宽 ÷ 接口带宽，不足 1 取 1 | 百兆和千兆默认都是 1 |
| 华为路由优先级 | 直连 0、OSPF 10、IS-IS 15、静态 60、RIP 100、OSPF 外部 150、BGP 255 | 数值越小越优；同协议再比 Cost |
| OSPF 网络类型 | 以太网 Broadcast；串口 P2P | Broadcast、NBMA 选 DR；P2P、P2MP 不选 |
| IS-IS 路由器级别 | level-1-2 | L1 同区、L2 任意区、L1-2 两边建；L1 不直接见 L2 |
| IS-IS DIS 优先级 | 64（范围 0～127） | 大者优、0 仍可参选；可抢占、无 BDR；L1/L2 各一个 |
| IS-IS 接口度量 | 窄度量默认 10 | 接口 1～63、路径 1023；大数值要切 `cost-style wide` |
| BGP Local_Pref / MED / PrefVal | 100 / 0 / 0 | 大者优 / 小者优 / 大者优；PrefVal 只本机、范围 0～65535 |
| BGP Hold / Keepalive / TTL | 180 秒 / 60 秒；eBGP 1、iBGP 255 | eBGP 跨跳用 `ebgp-max-hop`；iBGP 用 `connect-interface LoopBack0` |
| BGP Origin | i > e > ? | `network` 产生 i，`import-route` 产生 ? |
| DHCP 租期 | 1 天 | 地址池和租期以配置为准 |
| NAT 会话老化 | 按协议老化，TCP 较长、UDP 较短 | 以设备版本为准 |
| VRRP 优先级 / 通告间隔 | 100 / 1 秒 | 拥有者 255；大者优、相同比接口 IP；抢占默认开启 |
| IGMP 查询器 / PIM DR | IGMP 查询器 IP 小者优；PIM DR 优先级默认 1，大者优，相同比 IP | v2/v3 才选查询器 |
| BSR / C-RP | 优先级均默认 0；BSR 大者优，C-RP 小者优 | 同优先级哈希大者优；再相同比地址（以设备版本为准） |
| 端口安全 | 最大 MAC 数默认 1 | protect 丢弃不告警、restrict 丢弃并告警、shutdown 置 error-down |
| ACL / route-policy | 末尾隐含拒绝 | ACL 按编号小到大、命中即停；route-policy 按 node 从小到大，node 间或、if-match 间与 |
| NETCONF / SNMP / RESTCONF | SSH 830 / UDP 161、162 / HTTPS 443 | NETCONF 用 XML；RESTCONF 支持 JSON 或 XML |

## E.4 协议状态机与报文一览

### E.4.1 状态机总表

| 协议 | 状态顺序 | 稳定状态与卡点 |
|---|---|---|
| OSPF 邻居 | Down → Init → 2-Way → ExStart → Exchange → Loading → Full | 广播网 DROther 之间停 2-Way 正常；卡 Init 查单向通信；卡 ExStart 查 MTU（`ospf mtu-enable`）与 Router ID 冲突；卡 Loading 查 LSA 缺失 |
| IS-IS 邻居 | Down → Initial → Up | 收到 IIH 进入 Initial，在对方 IIH 里看到自己 System ID 才 Up；广播网所有同级都建邻接 |
| BGP | Idle → Connect → Active → OpenSent → OpenConfirm → Established | 稳定只有 Established；Active 是 TCP 没建起来；BGP 没有 Down 状态 |
| STP | Disabled → Blocking → Listening → Learning → Forwarding | 5 种状态；Listening、Learning 各停一个 Forward Delay；阻塞端口只收 BPDU |
| RSTP / MSTP | Discarding → Learning → Forwarding | 3 种状态；边缘端口直接转发；MSTP 另有多实例和主端口 |
| VRRP | Initialize → Master / Backup | 优先级大者优、相同比接口 IP；拥有者 255 永远 Master；抢占默认开启 |
| LDP 会话 | 无状态机，看会话是否 Operational | 起不来查 LSR ID 是否 IGP 可达、接口是否配 `mpls` 与 `mpls ldp`、LSR ID 是否冲突 |
| DHCP | Discover → Offer → Request → Ack | 首次获取 Request 也广播；服务器 67、客户端 68；租期默认 1 天 |
| PIM-SM | 接收者 `(*,G)` RPT → 源侧 Register → 切换 `(S,G)` SPT → 剪枝 | RPF 失败会出现 NIIF；`(*,G)` 检查去 RP，`(S,G)` 检查去源 |

### E.4.2 报文与抓包特征

| 协议 | 报文 / 类型值 | 抓包或排错要点 |
|---|---|---|
| OSPF | Hello、DD、LSR、LSU、LSAck（5 种） | Hello 发现；DD 只带 LSA 头摘要；完整 LSA 靠 LSR/LSU；LSU 由 LSAck 确认；组播 224.0.0.5/.6 |
| IS-IS | IIH、LSP、CSNP、PSNP（4 种） | IIH 打招呼；CSNP 全量摘要（DIS 每 10 秒）；PSNP 请求/确认；LSP 送货；直接封装在数据链路层 |
| BGP | Open(1)、Update(2)、Notification(3)、Keepalive(4) | Open 谈参数；Keepalive 每 60 秒；Update 传路由；Notification 报错散伙；公共头 19 字节 |
| IGMP | Query 0x11；Report v1 0x12 / v2 0x16 / v3 0x22；Leave 0x17 | Query 到 224.0.0.1；v2 Report 到组地址；Leave 到 224.0.0.2；v3 Report 到 224.0.0.22 |
| PIM | Hello、Join/Prune、Register/Register-Stop、Graft、Assert | Hello 到 224.0.0.13；DM 泛洪剪枝；SM 先 RPT 再切 SPT |
| NDP（ICMPv6） | RS 133、RA 134、NS 135、NA 136 | RS 请求、RA 通告、NS 请求（含 DAD）、NA 应答；源 `::` 是 DAD |
| DHCP | Discover、Offer、Request、Ack | 首次获取 Request 用广播；服务器和客户端端口不能反 |
| LDP | Hello、Initialize、Keepalive、Label Mapping、Notification | 发现 UDP 646，会话 TCP 646；会话正常状态 Operational |
| NETCONF | hello、rpc、rpc-reply、notification | XML 编码；message-id 匹配请求与响应；`get` 读配置和状态，`get-config` 只读配置 |
| RESTCONF | GET、POST、PUT、PATCH、DELETE | 200/201/204 成功；400 格式错；401/403 认证或权限；404 资源不存在；409 冲突 |

### E.4.3 关键机制一句话

| 机制 | 一句话记住 | 最易混的关键词 |
|---|---|---|
| 最长前缀匹配 | 能匹配的路由里选掩码最长；默认路由 /0 永远最后匹配 | 先最长，再比来源优先级 |
| VLAN / 802.1Q | Access 收无标签、发剥标签；Trunk 默认只放行 VLAN 1；Hybrid 按名单 | PVID 决定无标签帧归哪个 VLAN |
| STP | 桥 ID 小者当根；根路径开销小者当根端口；端口优先级默认 128 | 根桥没有根端口；根保护进 Discarding，BPDU 保护才 error-down |
| ACL / NAT | 通配符 0 必须匹配、1 任意；命中即停、末尾隐含 deny；NAT 回程必须经过 NAT 设备 | Easy IP 靠源端口，NAT Server 靠目的映射 |
| DHCP | Discover 广播找服务器，Offer 给参数，Request 广播确认选择，Ack 生效 | 首次获取 Request 也是广播 |
| OSPF SPF | 区域内 1+2 类算 O；3 类算 O IA；4 类定位 ASBR，5 类算外部 E1/E2 | 同区域 LSDB 一致；ABR 有多个区域 LSDB |
| OSPF DR | 广播网选 DR/BDR，DROther 之间只到 2-Way；DR 不可抢占 | 优先级 0 不参选；P2P/P2MP 不选 DR |
| OSPF 外部 | E1 累加内部 Cost，E2 只显示外部 Metric，E1 优于 E2 | E2 之间比较时才看内部 Cost |
| OSPF 特殊区域 | Stub 拒 4/5，Totally Stub 再拒 3，NSSA 留 7，Totally NSSA 仍留 7 | NSSA 默认不自动下发，需手工 `nssa default-route-advertise` |
| IS-IS | 直接在数据链路层封装；L1 靠 ATT 位生成默认路由；DIS 可抢占、无 BDR | 区域边界在路由器上；L1 与 L2 不直接建邻 |
| BGP 建邻 | TCP 179 可达 + AS 号匹配 + Open 参数协商 | Active 是 TCP 没建起来；没有 Down 状态 |
| eBGP / iBGP | eBGP 加 AS、改下一跳、TTL 1；iBGP 不加不改、TTL 255，学来的不传 iBGP | 全连接或 RR/联邦解决水平分割 |
| BGP 属性 | Origin i > e > ?；AS_Path 短优；Local_Pref 大优只内传；MED 小优只比同邻 AS | Community 默认不传，要 `advertise-community` |
| RR / 联邦 | 客户来的发所有，非客户来的只发客户和外面，非客户到非客户不发 | 反射不改 AS_Path 与下一跳，只加 Originator ID 与 Cluster List |
| 路由策略 | filter-policy 只挡不改；route-policy 能挡能改；PBR/MQC 改道不改表 | OSPF 外部 150 优于 BGP 255，造成双点双向次优 |
| 组播 | 组播 MAC 是 01-00-5E 加低 23 位；RPF 看源或 RP 的单播出接口 | `(*,G)` 查 RP，`(S,G)` 查源；SM 先 RPT 再切 SPT |
| MPLS | 入口 Push、中间 Swap、出口/倒数第二跳 Pop；标签本地有效、逐跳可换 | 标签 3 是隐式空，包上不出现；LDP 只发标签不算路 |
| MPLS VPN | 外层 LDP 送到对端 PE，内层 BGP 标识 VRF；P 只换外层 | RD 保唯一不选路，RT 管导入不选路 |
| IPv6 | 取消广播；NDP 取代 ARP；SLAAC 靠 RA 的 /64 前缀 | 先 LLA，再 DAD，发 RS 收 RA，拼 GUA，再 DAD |
| VXLAN / EVPN | VTEP 封装和解封装；UDP 4789；Type 2 通告 MAC/IP、Type 3 头端复制、Type 5 通告前缀 | Type 2 可做 ARP 抑制；Type 3 建复制列表 |

## E.5 选路顺序速记

### E.5.1 路由表查表与优先级

路由表查表三步：圈出所有能匹配目的地址的路由 → 选掩码最长的那条 → 同前缀多来源时比 Pre（华为数值越小越优）。Pre 相同比 Cost，Cost 相同形成 ECMP 等价路由。默认路由 `0.0.0.0/0` 前缀长度为 0，永远最后匹配。

| 路由来源 | 华为默认 Pre |
|---|---|
| 直连 | 0 |
| OSPF 内部 | 10 |
| IS-IS | 15 |
| 静态 | 60 |
| RIP | 100 |
| OSPF 外部（ASE） | 150 |
| BGP | 255 |

- **浮动静态路由**：备份路由把 Pre 调大（例如 70），主路由失效才接过；它只感知直连出接口 Down，中间故障靠 BFD 联动。
- **路由迭代**：静态路由下一跳必须可达并能迭代出出接口，否则不生效；默认路由不代替明细。
- **ECMP 条件**：同目的前缀、同协议/同 Pre、同 Cost、下一跳不同；BGP 负载分担还要属性一致等条件（以设备版本为准）。

### E.5.2 OSPF 与 IS-IS 选路

| 项目 | 选路规则 |
|---|---|
| OSPF 路由代码 | 区域内 O（1+2 类）→ 区域间 O IA（3 类）→ 外部 O E1/E2（5 类）；先比 Pre，再比 Cost |
| OSPF 外部路由 | E1 累加内部 Cost；E2 只显示外部 Metric，E2 之间才比内部 Cost；E1 优于 E2；外部 Pre 150 |
| OSPF 多 ABR | O IA 比较到各 ABR 的总 Cost，选总开销小的 |
| IS-IS L1 | 只在本区域，靠 L1-2 的 ATT 位生成默认路由访问其他区域；多出口按到出口开销选，容易次优 |
| IS-IS L1→L2 | 要明细在 L1-2 上配 `import-route isis level-2 into level-1` 并过滤；渗透路由标记 ISIS-L1 |
| IS-IS 度量 | 窄度量接口 1～63、默认 10、路径 1023；大数值要统一 `cost-style wide` |

### E.5.3 BGP 选路 11 步

| 步 | 比较项 | 方向 | 要点 |
|---|---|---|---|
| 0 | 有效性 | — | 下一跳不可达（没有 `*`）、AS_Path 含本地 AS、被策略拒绝的路由直接淘汰 |
| 1 | PrefVal | 大者优 | 默认 0，范围 0～65535；只在本机有效，不传邻居；华为私有 |
| 2 | Local_Pref | 大者优 | 默认 100；从 eBGP 收到的按 100 计；只在 AS 内通过 iBGP 传播 |
| 3 | 本地始发 | 本地优先 | `network`、`import-route`、`aggregate` 产生的优先于邻居学来的 |
| 4 | AS_Path 长度 | 短者优 | 只数 AS_Sequence 个数；AS_Set 算 1；联邦子 AS 序列不计入 |
| 5 | Origin | i > e > ? | `network` 为 i，`import-route` 为 ?，e 是历史来源 |
| 6 | MED | 小者优 | 默认 0；默认只比较来自同一相邻 AS 的路由；跨 AS 要 `compare-different-as-med` |
| 7 | eBGP 与 iBGP | eBGP 优先 | 属性都相同时，优选 eBGP 路由 |
| 8 | 到 Next_Hop 的 IGP Metric | 小者优 | 递归查 IGP 路由表得到 Metric |
| 9 | Cluster List | 短者优 | RR 场景；没有簇列表视为长度 0，经过的簇越少越好 |
| 10 | Router ID | 小者优 | 比较发来这条路由的邻居 Router ID，不是本地 Router ID |
| 11 | 邻居 IP 地址 | 小者优 | 邻居 Router ID 也相同时才轮到这一步 |

- 前加第 0 步有效性检查，共 12 步；题目问「11 步」通常从 PrefVal 数起。
- 只有最优路由进入路由表并对外通告；Local_Pref 控制出方向，MED 或 AS_Path 加长影响入方向。
- PrefVal 只管本机，Local_Pref 只在 AS 内传，MED 默认只对相邻 AS 有意义。

### E.5.4 DR / DIS 与 STP 选举

| 项 | OSPF DR/BDR | IS-IS DIS |
|---|---|---|
| 选举依据 | 优先级大者优（默认 1，0 不参选），相同比 Router ID 大 | 优先级大者优（默认 64，0 仍可参选），相同比 MAC 大者优（以设备版本为准） |
| 抢占 / 备份 | 不可抢占；有 BDR 备份 | 可抢占；没有备份 |
| 数量 | 每个广播/NBMA 网段一对 DR/BDR | 每个广播网段 L1、L2 各选一个 |

STP 选举顺序：先选根桥（桥 ID 最小，桥 ID = 桥优先级 + MAC）→ 每台非根交换机选根端口（到根桥根路径开销最小，平局比发送者桥 ID、发送者端口 ID、接收者端口 ID）→ 每条链路选指定端口（根路径开销小、发送者桥 ID 小、发送者端口 ID 小）→ 剩余端口阻塞。根桥所有活动端口都是指定端口，没有根端口。

## E.6 LSA 与特殊区域速查

### E.6.1 LSA 总表

| 类型 | 产生者 | Link State ID | 泛洪范围 | 作用 / 路由 |
|---|---|---|---|---|
| 1 Router | 每台路由器 | 自己 Router ID | 本区域 | 描述接口与链路，算区域内路由 O |
| 2 Network | 广播网段 DR | DR 的接口 IP | 本区域 | 描述广播网段成员，配合一类 |
| 3 Summary | ABR | 目的网络地址 | 除源区域外 | 区域间路由 O IA |
| 4 ASBR-Summary | ABR | ASBR 的 Router ID | 除 ASBR 所在区域外 | 定位 ASBR，不产生路由 |
| 5 External | ASBR | 外部网络地址 | 整个 AS（特殊区域除外） | 外部路由 O E1/E2 |
| 7 NSSA | NSSA 内 ASBR | 外部网络地址 | 仅本 NSSA | 由 ABR 翻译成五类后传出 |

- **LSA 三元组**：Type、Link State ID、Advertising Router；三元组相同才算「同一条 LSA」。
- **新旧判断**：序列号大者新 → 校验和大者新 → 老化时间：MaxAge 最新（用于撤销），其余小者更新；MaxAgeDiff 900 秒内视为相同。初始 `0x80000001`，刷新 1800 秒，MaxAge 3600 秒。
- **一类 LSA 的 Link 类型**：StubNet、TransNet（指向 DR）、P2P、VLink（虚连接）。
- **五类 Metric**：Type 1（E1）累加内部 Cost；Type 2（E2）只看外部 Metric 且为默认；Forwarding Address 为 0 去 ASBR，非 0 去该地址。
- **七类翻译**：只在 NSSA 内泛洪；ABR 把 P=1 的七类翻成五类，翻译后 Advertising Router 变为 ABR；P=0 不翻译。
- **四类的作用**：五类 LSA 靠四类找到 ASBR 的开销；四类本身不产生路由，缺四类常导致外部不可达。

### E.6.2 特殊区域总表

| 区域类型 | 拒绝的 LSA | 允许 / 保留 | 默认路由 | 关键命令与备注 |
|---|---|---|---|---|
| Stub | 4、5 | 1、2、3 | ABR 自动下发三类默认 | 所有路由器配 `stub`；区域内不能有 ASBR、不能有虚连接 |
| Totally Stub | 3、4、5（默认除外） | 1、2、默认 | ABR 自动下发三类默认 | ABR 配 `stub no-summary`，其他路由器也要配 `stub` |
| NSSA | 4、5，允许 7 | 1、2、3、7 | 默认不自动下发，需 `nssa default-route-advertise` 产生七类默认 | 可以有 ASBR 引入外部路由；ABR 翻译 P=1 的七类为五类 |
| Totally NSSA | 3、4、5（默认除外），允许 7 | 1、2、7、默认 | ABR 自动下发三类默认 | ABR 配 `nssa no-summary`，其他路由器配 `nssa` |

- **E 位 / N 位**：Stub 区域 E=0，NSSA 区域 N=1，普通区域 E=1；同一区域两端必须一致，否则邻居起不来。
- **默认路由来源**：Stub、Totally Stub、Totally NSSA 由 ABR 自动下发三类默认；NSSA 要手工配 `nssa default-route-advertise` 产生七类默认，ABR 自己产生的七类默认 P=0，不翻译成五类。
- **汇总**：ABR 的 `abr-summary` 配在源区域视图，汇总三类；ASBR 的 `asbr-summary` 配在 OSPF 进程视图，汇总五类或七类。汇总默认取明细最大开销，ASBR 汇总 Type 2 再加 1；防环配 NULL0 黑洞路由。
- **虚连接**：只能穿过普通传输区域，配在区域视图 `vlink-peer`，两端都必须是 ABR；不能穿过 Stub、Totally Stub、NSSA、Totally NSSA。

## E.7 常见易错点 20 条

| # | <span class="mark-bad">常见误解</span> | <span class="mark-good">正确理解</span> |
|---|---|---|
| 1 | 跨网段通信目的 MAC 填服务器 MAC | 填网关 MAC；每跳重写二层头，IP 不变，TTL 减 1；ARP 请求广播、应答单播 |
| 2 | 可用地址 = 块大小，/31 不可用 | 可用 = 块大小 − 2；/31 可点对点（2 个地址），/32 是主机路由；判断同网段各自与掩码相与 |
| 3 | 根桥也要选根端口，根保护让端口 error-down | 根桥所有活动端口都是指定端口；根保护进 Discarding，BPDU 保护才 error-down |
| 4 | ACL 规则都不匹配时默认放行 | 末尾隐含 deny any，放行要兜底 permit；通配符 0 必须相同、1 任意；配好要被引用 |
| 5 | NAT Server 配好就能访问；Easy IP 靠目的端口区分会话 | 服务器网关要指向 NAT 设备，回程才经过 NAT；Easy IP 靠源端口；NAT 改数据包，export 管路由 |
| 6 | 广播网邻居一定 Full，DROther 停 2-Way 是故障 | 两个 DROther 停 2-Way 正常，DR/BDR 才与所有路由器建 Full；卡 ExStart 查 MTU 与 Router ID 冲突 |
| 7 | 二类 LSA 的 Link State ID 是网段地址，四类产生区域间路由 | 二类是 DR 接口 IP；三类是目的网络；四类只定位 ASBR，不产生路由；五类全 AS 泛洪（特殊区域除外） |
| 8 | E2 路由的 Cost 包含到 ASBR 的内部开销 | E2 只显示外部 Metric，E2 之间才比内部开销；E1 累加内部 Cost，且 E1 优于 E2 |
| 9 | Stub 只是不接收五类 LSA | Stub 拒 4、5；Totally Stub 拒 3、4、5（默认除外）；NSSA 拒 4、5、留 7；Totally NSSA 拒 3、4、5、留 7 |
| 10 | NSSA 的 ABR 自动下发默认，七类可直接跨区域 | NSSA 默认不下发，需 `nssa default-route-advertise`；七类只在本区域，ABR 把 P=1 的翻成五类，AdvRouter 变 ABR |
| 11 | DIS 像 DR 有 BDR、不可抢占；L1 能自动学其他地方明细 | DIS 无 BDR、可抢占、优先级 64、0 仍参选、L1/L2 各一个；L1 靠 ATT 位生成默认路由，明细靠渗透并过滤 |
| 12 | BGP Active 表示邻居活跃；Idle 是另一种 Down | Active 是 TCP 没建起来或重试；稳定是 Established；BGP 没有 Down 状态，Idle 是起点和复位 |
| 13 | Local_Pref 和 MED 都越大越优、可任意比较 | Local_Pref 大优、默认 100、只 iBGP 内传；MED 小优、默认 0、默认只比同邻 AS；PrefVal 只本机、大优 |
| 14 | BGP 选路先比 AS_Path；RR 反射改下一跳为自己 | 顺序：PrefVal → Local_Pref → 本地始发 → AS_Path → Origin → MED → eBGP → IGP Metric → Cluster List → Router ID → 邻居 IP；RR 不改 AS_Path 与 Next_Hop，只加 Originator ID、Cluster List |
| 15 | filter-policy 能改属性，PBR 会改路由表 | filter-policy 只过滤；route-policy 能匹配也能改；PBR/MQC 改数据包不改路由表；OSPF 外部 150 优于 BGP 255 是双点双向次优根因 |
| 16 | 组播 IP 与 MAC 一一对应；RPF 看目的地址 | 只取低 23 位，32 个组播 IP 共用 1 个 MAC；RPF 看源 S（`(*,G)` 看 RP）的单播出接口，入接口不等就丢弃 |
| 17 | 标签端到端固定；PHP 是包里出现标签 3 | 标签本地有效、逐跳可换；3 是隐式空标签，只通告不在包上出现，上一跳直接弹出；LDP 只发标签，路径由 IGP 算 |
| 18 | RD 决定进哪个 VRF；内层标签由 LDP 分配；P 要存客户 VRF | RD 只保 VPNv4 前缀唯一，不选路；RT 匹配决定导入；外层 LDP、内层 MP-BGP；P 只换外层标签，不感知 VPN |
| 19 | IPv6 用 ARP 解析；OSPFv3 的 Router ID 是 IPv6 地址 | IPv6 用 NDP 的 NS/NA；SLAAC 的 RA 前缀必须 /64，DAD 用 NS（源 `::`）；OSPFv3 Router ID 仍是 32 位 IPv4，基于链路用 LLA 建邻居 |
| 20 | VXLAN 跑 TCP、VNI 12 位；NETCONF 跑 HTTP；YANG 是传输协议 | VXLAN 用 UDP 4789，VNI 24 位，开销约 50 字节；EVPN Type 2 发 MAC/IP、Type 3 头端复制、Type 5 发前缀；NETCONF 用 SSH 830/XML，YANG 只建模，RESTCONF 用 HTTPS |

## E.8 考场答题技巧

### E.8.1 通用节奏

- **先圈限制词**：圈出「不正确」「默认」「最多」「最少」等字样；反向提问别按正向习惯选。
- **选择与多选**：单选先排除「一定」「所有」「永远」等绝对化选项；多选逐项判断，改答案前写出推翻原选项的依据。
- **场景与计算**：先画简图，标角色、区域/级别/AS；子网先算块大小，Cost 先写公式，BGP 选路标走到第几步。
- **时间分配**：先易后难，单题超过 2 分钟先跳过；最后 10 分钟检查漏答和数字题。

### E.8.2 看到关键词先想什么

| 题干关键词 | 先想什么 | 一句话动作 |
|---|---|---|
| 卡在 Init / 2-Way / ExStart / Loading | OSPF 状态排错 | Init 查单向；2-Way 可能是 DROther 正常或网络类型不一致；ExStart 查 MTU 与 Router ID 冲突；Loading 查 LSA 缺失 |
| 卡在 Active / OpenSent | BGP 邻居排错 | Active 查可达性、179、AS 号、`connect-interface`、`ebgp-max-hop`；OpenSent 后回 Idle 查两端 AS 号与 Notification |
| Notification 错误码 2、子码 2 | Bad Peer AS | 检查两端 `peer x as-number` 是否互相匹配 |
| 有路由但 ping 不通 | 转发面排错 | 查去程和回程路由、ACL、NAT 与回程、MTU、ARP |
| 邻居 Full 但缺路由 | LSA 来源排错 | 缺外部路由查 ASBR 的 `import-route` 与 `filter-policy export`；缺区域间查 ABR 与区域类型 |
| 区域类型 / 默认路由 | 特殊区域 | 先判断拒绝哪些 LSA、默认路由是谁产生、是三类还是七类 |
| 双点双向 / 次优 | 重分发 | OSPF 外部 Pre 150 优于 BGP 255；用 tag 防环并调 BGP 优先级或改单点重分发 |
| 给出一张标签表 | Push / Swap / Pop | 找 In Label 与 Out Label 的衔接；收到 3 的下一跳弹标签；抓包分外层和内层标签 |
| VPN 路由没有导入 | MPLS VPN | 查 VPNv4 邻居是否 enable、RT 的 export/import 是否匹配、VRF 是否 `import-route` |
| 主机拿不到 IPv6 地址 | SLAAC | 查 LLA、`undo ipv6 nd ra halt`、RA 前缀是否 /64、M/A/O 标志、DAD |
| VXLAN 业务不通 | Overlay 排错 | 先查 Underlay 路由，再查 BGP EVPN 邻居、Type 3/Type 2、VNI 与 Peer List，最后查 UDP 4789 和 MTU 1550 |

### E.8.3 最后 30 分钟检查清单

- 遮住右列复述 E.1～E.3，重点看 OSPF 计时器、LSA 老化、BGP 选路、MPLS 标签、VXLAN 端口与 VNI、IPv6 前缀。
- 默写 OSPF 七状态、BGP 六状态、六类 LSA、四种特殊区域、BGP 选路 11 步。
- 默念 E.7 的 20 条；看到「一定」「所有」「永远」先怀疑。

:::exam 最后一句话
你已经把 30 天的内容走完了一遍。进考场后先分层：先判断题目考的是二层、三层、控制面还是转发面，再套对应的表格；数字题用 E.1～E.3 的默认值，排错题用 E.4 的状态机，选路题用 E.5 的顺序，LSA 题用 E.6 的产生者与范围。深呼吸，按平时的节奏答，先把能拿的分稳稳拿到。
:::
