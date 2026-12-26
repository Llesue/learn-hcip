# 附录 D · 高频易错点与复习路线 {#appendix-d}

<p class="chapter-sub">把 30 天的易错点收成一张总表，再配四条复习路线：7 天冲刺、14 天巩固、30 天系统重学、考前 1 天速览</p>

:::note 使用说明
本附录分四部分：**D.1 高频易错点总表**（按四周主题分组，考前每周读一遍）、**D.2 复习路线**（按剩余天数选择路线）、**D.3 错题归因与复盘动作**、**D.4 考前自测评分与补救**。错题不要只抄答案，按 D.3 的四类归因写到错题本上，一周后再做一遍。本附录是速查表，缩写全称见对应章节与附录 A。
:::

## D.1 高频易错点总表

### 第 1 周 · 基础强化

| <span class="mark-bad">常见误解</span> | <span class="mark-good">正确理解</span> | 出处 Day |
|---|---|---|
| 跨网段通信目的 MAC 填服务器 MAC | 填网关 MAC；每跳重写 MAC，IP 不变，TTL 减 1 | Day 1 |
| ARP 请求和应答都是广播 | 请求广播（全 F），应答单播 | Day 1 |
| 可用地址 = 块大小 | 可用 = 块大小 − 2；`/31`、`/32` 例外 | Day 2 |
| 两个地址前 24 位相同就在同一子网 | 各用各的掩码相与判断 | Day 2 |
| 连续网段就能汇总 | 还要边界对齐（起点是块大小整数倍） | Day 2 |
| Trunk 收到无标签帧直接丢弃 | 按 PVID 打标签，默认 PVID 是 VLAN 1 | Day 3 |
| Trunk 默认放行所有 VLAN | 默认只放行 VLAN 1 | Day 3 |
| VLANIF 配了网关 VLAN 间就安全隔离 | VLANIF 之间默认互通，隔离要 ACL | Day 3 |
| 单臂路由子接口配 IP 就能通 | 还要 `arp broadcast enable` | Day 3 |
| 根桥也要选根端口 | 根桥所有活动端口都是指定端口 | Day 4 |
| STP 端口优先级用来选根桥 | 选根桥只比桥 ID（优先级 + MAC） | Day 4 |
| RSTP 替代端口和备份端口一样 | 替代端口收别的交换机的更优 BPDU；备份端口收本机自己的 BPDU | Day 4 |
| 根保护让端口 error-down | 根保护进入 Discarding；BPDU 保护才 error-down | Day 4 |
| MSTP 建实例就自动负载分担 | 还要给不同实例指定不同根桥，改映射要 `active region-configuration` | Day 4 |
| 默认路由 Pre 调小能抢过明细 | 默认路由前缀长度 0，永远最后匹配 | Day 5 |
| 静态路由配了就生效 | 下一跳要可达、能迭代出接口 | Day 5 |
| 浮动静态路由能感知中间链路故障 | 只感知直连出接口 Down，中间故障要 BFD | Day 5 |
| ACL 规则都不匹配默认放行 | 末尾隐含 deny any，需兜底 permit | Day 6 |
| ACL 配好就生效 | 要被 traffic-filter、nat outbound 等引用 | Day 6 |
| Easy IP 靠目的端口区分会话 | 靠源端口区分 | Day 6 |
| NAT Server 配好外网就能访问 | 服务器网关必须指向 NAT 设备，回程经过 NAT | Day 6 |
| DHCP Request 是单播 | 首次获取地址时 Request 也是广播 | Day 6 |
| IPv6 地址可以有两个 `::` | 双冒号全地址只能出现一次 | Day 6 |
| IPv6 有广播地址 | 取消广播，用组播替代 | Day 6 |
| Access 口收到带标签帧会按标签转发 | Access 口一般直接丢弃带标签帧；只接收无标签帧并按 PVID 归 VLAN | Day 3 |
| Hybrid 的 tagged 与 untagged 列表可以重叠 | 同一 VLAN 不能同时出现在两个列表；PVID 对应 VLAN 通常放 untagged | Day 3 |
| VLANIF 编号随便写也能工作 | VLANIF 编号必须对应已创建且至少有一个 Up 成员口的 VLAN | Day 3 |
| STP 计时器由每台交换机各自决定 | 三个计时器以根桥为准，通过 BPDU 下发，非根交换机手工配置不生效 | Day 4 |
| 边缘端口收到 BPDU 后仍保持边缘 | 立即失去边缘身份并重新参与生成树；配 BPDU 保护则 error-down | Day 4 |
| DHCP 续租也一律用广播 | T1（租期 50%）单播向原服务器续租，T2（87.5%）未续上才广播找其他服务器 | Day 6 |

### 第 2 周 · OSPF 与 IS-IS

| <span class="mark-bad">常见误解</span> | <span class="mark-good">正确理解</span> | 出处 Day |
|---|---|---|
| OSPF 邻居建起来一定 Full | 广播网两个 DROther 之间停 2-Way 属正常 | Day 8 |
| DR 可被更高优先级抢占 | DR/BDR 不可抢占；DIS 才可抢占 | Day 8 |
| 优先级 0 只是最低，仍可能当 DR | 优先级 0 不参与选举 | Day 8 |
| Hello 时间不一致也能建邻居 | Hello/Dead、Area、认证、广播网掩码必须一致 | Day 8 |
| DD 携带完整 LSA | DD 只带 LSA 头部摘要，完整 LSA 靠 LSR/LSU | Day 8 |
| 所有网络类型都选 DR | P2P、P2MP 不选 DR | Day 8 |
| Cost 与带宽成正比 | Cost 与带宽成反比（参考带宽 ÷ 接口带宽） | Day 8 |
| 同一区域所有路由器 LSDB 一定相同 | 同一区域一致；ABR 有多个区域的 LSDB | Day 8 |
| 二类 LSA Link State ID 是网段地址 | 是 DR 在该网段的接口 IP | Day 9 |
| 三类 LSA Link State ID 是 ABR 的 Router ID | 是目的网络地址 | Day 9 |
| 四类 LSA 会算出区域间路由 | 四类只定位 ASBR，不产生路由 | Day 9 |
| 五类 LSA 只在 ASBR 所在区域泛洪 | 整个 AS 泛洪（特殊区域除外） | Day 9 |
| 七类 LSA 能直接跨区域 | 只在 NSSA 内，ABR 按 P 位翻译成五类 | Day 9 |
| 老化时间越大 LSA 越新 | 序列号相同看校验和；再相同看老化时间，小的较新，MaxAge 表示撤销、视为最新 | Day 9 |
| E2 路由 Cost 包含到 ASBR 的内部开销 | E2 只显示外部 Metric；E1 才累加内部 Cost | Day 9 |
| Stub 只是不收五类 | 同时拒绝四类和五类；Totally Stub 连三类也拒 | Day 10 |
| Stub 区域可以有 ASBR | 不允许；要引入外部路由用 NSSA | Day 10 |
| NSSA 的 ABR 自动下发默认路由 | 默认不下发，需 `nssa default-route-advertise` | Day 10 |
| 翻译后的五类 LSA 通告路由器还是原 ASBR | 变成翻译它的 ABR 的 Router ID | Day 10 |
| `abr-summary` 配在 ASBR 上 | 配在 ABR 的区域视图；`asbr-summary` 才在 ASBR 的 OSPF 视图 | Day 10 |
| 邻居停 ExStart 是链路不通 | 链路通，常见是 Router ID 冲突，或开启 `ospf mtu-enable` 后两端 MTU 不一致 | Day 11 |
| 邻居 Full 就说明 OSPF 没问题 | 区域类型、汇总、过滤、重分发都可能让路由缺失或次优 | Day 11 |
| 缺外部路由先查 ABR | 先查 ASBR 的 `import-route`、源路由、export 过滤 | Day 11 |
| 静默接口会删掉网段 | 只是不发不收 OSPF 报文，网段仍宣告进 OSPF | Day 11 |
| 千兆接口 Cost 一定比百兆小 | 默认参考带宽 100 Mbit/s 时都是 1 | Day 11 |
| IS-IS 封装在 IP 里 | 直接在数据链路层封装（协议号 89 是 OSPF） | Day 12 |
| NET 最后一段可省略 | NSEL 必须写 `00` | Day 12 |
| L1 与 L2 可直接建邻接 | 无共同级别，需 L1-2 过渡 | Day 12 |
| IS-IS 区域边界在接口上 | 在路由器上，一台路由器所有接口属于同一区域 | Day 12 |
| DIS 有 BDR、不可抢占 | 无备份、可抢占、优先级默认 64、L1/L2 各选一个 | Day 12 |
| 窄度量默认每条接口是 1 | 华为接口默认度量值 10（范围 1～63） | Day 12 |
| L1 路由器能学到其他区域明细 | 默认靠 ATT 位产生的默认路由，要明细需路由渗透 | Day 13 |
| 五类 LSA 的 FA 非 0 时一定能绕开 ASBR | 还需有区域内或区域间路由可达 FA；否则该外部路由不装入路由表 | Day 9 |
| 区域间汇总掩码随便写 | 被汇总网段要连续、边界对齐且属于该区域；常配 NULL0 防环 | Day 10 |
| 虚连接可以穿过 Stub 或 NSSA | 不能；虚连接的传输区域必须是普通区域 | Day 10 |
| IS-IS 的 DIS 优先级为 0 就不参选 | 0 仍可参选，只是最低；OSPF 的 DR 优先级 0 才不参选 | Day 12 |
| ATT 位是 L1-2 在 LSP 里写一条默认路由 | L1-2 只在 L1 LSP 置 ATT 位，默认路由由 L1 路由器自己生成 | Day 13 |

### 第 3 周 · BGP 与路由控制

| <span class="mark-bad">常见误解</span> | <span class="mark-good">正确理解</span> | 出处 Day |
|---|---|---|
| BGP 邻居状态 Active 表示正常 | Active 表示 TCP 未建立、正在重试；稳定状态是 Established | Day 15 |
| BGP 直接跑在 IP 上（协议号 89） | BGP 基于 TCP 179 | Day 15 |
| eBGP 与 iBGP 报文格式不同 | 格式相同，差别在 AS 位置与传递规则 | Day 15 |
| iBGP 也加本地 AS 号 | iBGP 不加，只有 eBGP 加 | Day 15 |
| iBGP 之间什么路由都不能传 | 本地发起、eBGP 学到的可以传；iBGP 学到的不再传 iBGP | Day 15 |
| eBGP 默认可跨多跳 | eBGP TTL 默认 1，跨跳要 `ebgp-max-hop` | Day 15 |
| `network 10.0.1.0 24` 能引入 /25 明细 | `network` 要求掩码精确匹配 | Day 15 |
| BGP 表里的路由都能转发 | 带 `*` 且带 `>` 的最优有效路由才下发路由表 | Day 15 |
| Local_Pref 越大越差 | Local_Pref 大者优，默认 100 | Day 16 |
| Local_Pref 可传给 eBGP 邻居 | 只在 iBGP 内传 | Day 16 |
| MED 可在任意两条路由间比较 | 默认只比较同一相邻 AS 的路由 | Day 16 |
| MED 会传到多个 AS 之外 | 可选非传递，默认不传其他 AS | Day 16 |
| Community 默认自动传递 | 默认不传，需 `advertise-community` | Day 16 |
| Origin 的 `?` 表示无效 | 只表示来源不完整（重分发），选路排 i、e 之后 | Day 16 |
| PrefVal 会传给 iBGP 邻居 | 仅本地有效 | Day 16 |
| 最后平局 Router ID 大者优 | 小者优（与 DR 选举相反） | Day 17 |
| 配了 `maximum load-balancing` 就能分担任意路由 | 只有 11 步打平的最优路由才能分担 | Day 17 |
| 主用链路中间断了 BGP 也立刻切 | 只感知邻居断开或下一跳不可达，需 BFD/缩短 Hold Time | Day 17 |
| 本地始发路由一定最优 | 排第 3 步，PrefVal、Local_Pref 比它更靠前 | Day 17 |
| RR 反射时加自己的 AS 号 | AS_Path 不变、Next_Hop 不变，只加 Originator ID 与 Cluster List | Day 18 |
| RR 把下一跳改成自己 | 默认不改，Client 要 IGP 可达原始下一跳 | Day 18 |
| RR 从 Non-client 学到的会给所有 Non-client | 只给 Client 和 eBGP 邻居 | Day 18 |
| Originator ID 是 RR 的 Router ID | 是原始发起者的 Router ID | Day 18 |
| 配了 RR 就不需要 IGP | RR 只做控制面反射，数据面与下一跳可达都靠 IGP | Day 18 |
| 联邦子 AS 间是纯 eBGP 不传 Local_Pref | 联邦 eBGP 保留 Local_Pref、MED | Day 18 |
| 联邦对外暴露子 AS 号 | 对外隐藏 AS_Confed_Sequence，只显示联邦 ID | Day 18 |
| filter-policy 能改 Local_Pref | 只能过滤不能改属性 | Day 19 |
| OSPF `filter-policy import` 会删 LSDB | 只影响本地路由表，LSDB 不变 | Day 19 |
| ip-prefix 不写范围也能匹配子网 | 不写范围只匹配掩码长度相等的那条 | Day 19 |
| route-policy 多个 node 是「与」 | node 之间是「或」，node 内 if-match 才是「与」 | Day 19 |
| route-policy 全不匹配默认放行 | 默认拒绝，通常需要兜底 permit node | Day 19 |
| 双点双向重分发 OSPF 外部优先级比 BGP 低 | OSPF 外部 150 优于 BGP 255，会次优 | Day 20 |
| tag 参与选路 | tag 不参与选路，只作策略记号 | Day 19 |
| PBR 会修改路由表 | PBR 只改数据包转发，不改路由表 | Day 19 |
| 过滤明细就能隔离两个网段 | 默认路由会把流量兜走，隔离要用 ACL | Day 20 |
| next-hop-local 配一端就双向生效 | 只控制本端发向指定邻居的下一跳，按需逐端配置 | Day 15 |
| AS_Set 里每个 AS 号都算 1 跳 | AS_Set 整个集合只算 1，AS_Confed_Sequence 不计入长度 | Day 16 |
| `if-match acl` 命中 ACL 的 deny 就拒绝路由 | ACL 的 deny 只表示不匹配该条件，继续匹配后续 node；拒绝要用 deny node | Day 19 |
| BGP 聚合配了 detail-suppressed 会删本地明细 | 只抑制对外发布，本地路由表里的明细仍在 | Day 19 |

### 第 4 周 · 广域与进阶

| <span class="mark-bad">常见误解</span> | <span class="mark-good">正确理解</span> | 出处 Day |
|---|---|---|
| 组播 IP 与组播 MAC 一一对应 | 32 个组播 IP 共用一个组播 MAC | Day 22 |
| 224.0.0.0/24 可被路由器转发 | 本地链路地址，路由器不转发 | Day 22 |
| IGMP 是路由器之间的协议 | 主机与本地组播路由器之间；路由器之间用 PIM | Day 22 |
| PIM 依赖 OSPF | 协议无关，有单播路由表即可做 RPF | Day 22 |
| RPF 看组播目的地址 | 看源（(*,G) 看 RP）的单播路由出接口 | Day 22 |
| PIM-SM 一开始就建 SPT | 先建 (*,G) RPT，源侧 Register 送流量，之后才切 SPT | Day 22 |
| C-RP 优先级数值越大越优 | 数值越小越优（BSR 才是大者优） | Day 22 |
| 标签端到端不变 | 标签本地有效，逐跳可换；PHP 倒数第二跳弹出 | Day 23 |
| LDP 自己算最短路 | LDP 只分发标签，路径由 IGP 算 | Day 23 |
| 标签 3 会在数据包上出现 | 隐式空标签，上一跳直接弹出 | Day 23 |
| LSP 就是 IS-IS 的 LSP | MPLS LSP 是标签交换路径；IS-IS LSP 是链路状态报文 | Day 23 |
| RD 决定路由进哪个 VRF | RD 保唯一；RT 匹配决定导入 | Day 24 |
| 内层标签由 LDP 分配 | 外层 LDP，内层 MP-BGP | Day 24 |
| P 路由器要存客户 VRF | P 只按外层标签转发，不感知 VPN | Day 24 |
| 接口先配 IP 再绑 VRF 一样 | 绑定会清 IP，必须先绑定再配 | Day 24 |
| PE-CE 静态路由写普通 `ip route-static` | 进 VRF 要写 `ip route-static vpn-instance` | Day 24 |
| 路由器接口配了 IPv6 地址就自动发 RA | 华为路由器默认抑制 RA，要 `undo ipv6 nd ra halt` 才开始发送 | Day 25 |
| fe80:: 可被路由器转发 | 链路本地地址只在本地链路有效 | Day 25 |
| SLAAC 前缀可任意长度 | 必须是 /64 | Day 25 |
| DAD 用 ARP | 用 NS/NA | Day 25 |
| OSPFv3 Router ID 是 IPv6 地址 | 仍是 32 位 IPv4 格式 | Day 25 |
| OSPFv3 Router-LSA 带前缀 | 前缀由 Link-LSA、Intra-Area-Prefix-LSA 携带 | Day 25 |
| VXLAN 封装在 TCP | 封装在 UDP 4789 | Day 26 |
| VNI 是 12 位 | 24 位，约 1677 万个 | Day 26 |
| VTEP 就是 Spine | 通常在 Leaf 上；Spine 只做 IP 转发 | Day 26 |
| EVPN Type 3 通告 MAC | Type 2 通告 MAC/IP；Type 3 做头端复制 | Day 26 |
| Type 5 用于二层转发 | IP 前缀路由，用于三层 | Day 26 |
| 不同 VNI 默认二层互通 | 二层隔离，要经三层网关 | Day 26 |
| NETCONF 跑在 HTTP | NETCONF 跑 SSH 830，RESTCONF 才用 HTTPS | Day 27 |
| YANG 是传输协议 | 是数据建模语言 | Day 27 |
| netmiko 返回结构化数据 | 返回 CLI 文本；ncclient 返回 XML | Day 27 |
| Ansible 要装 agent | 无代理 | Day 27 |
| Telemetry 是轮询 | 设备主动上报（推），SNMP 才是轮询 | Day 27 |
| 自动化层次高就不需要网络知识 | 模型驱动更要求懂数据结构与协议 | Day 27 |
| BSR 和 C-RP 选举都是优先级大者优 | BSR 数值大者优，C-RP 数值小者优 | Day 22 |
| LDP 会话传输地址可用任一接口地址 | 默认用 LSR ID（常取 LoopBack0），必须唯一且 IGP 可达 | Day 23 |
| lsp-trigger 默认为所有路由触发 LSP | 默认通常只为主机路由（/32）触发，网段路由要 `lsp-trigger all`（以版本为准） | Day 23 |
| OSPFv3 邻居 Full 时邻居缓存一定有表项 | 组播 Hello 不依赖 NDP，`display ipv6 neighbors` 可能为空，要看 OSPFv3 邻居表 | Day 25 |
| VXLAN 封装不改变 MTU 要求 | 封装增加约 50 字节，Underlay MTU 至少 1550，否则大包被丢或分片 | Day 26 |
| snetconf server enable 就会监听 830 | 它在 22 端口使能 NETCONF；830 还要配 `protocol inbound ssh port 830` | Day 27 |

## D.2 复习路线

:::note 路线怎么选
只剩一周以内选路线一；刚学完第一遍、有 14 天选路线二；时间充足或第一遍较零散选路线三；考前一天看路线四。每天按「先遮住答案回忆，再翻书核对，最后重做错题」完成清单，做完一项打一个勾。
:::

### 路线一：7 天冲刺（适合考前一周）

适用：距离考试 7 天以内，目标是保住高频考点、修补明显漏洞，不再逐章通读。每天约 2～3 小时。

| 天 | 主题 | 每日任务清单 |
|---|---|---|
| D-7 | 第 1 周基础 | 遮右列过 D.1 第 1 周表；默写 OSI 七层、ARP 请求与应答、子网块大小；重做 Day 1～3 自测题与错题 |
| D-6 | STP、路由与出口 | 默写 STP 选举与三个计时器、RSTP 角色、MSTP 三要素；默写最长前缀匹配、浮动静态、ACL/NAT/DHCP；重做 Day 4～7 自测与周测 |
| D-5 | OSPF | 默写七状态、五种报文、六类 LSA、四种特殊区域；按「邻居→LSDB→路由表→转发」口述排错；重做 Day 8～11、Day 14 |
| D-4 | IS-IS 与 BGP 基础 | 默写 NET 结构、邻接矩阵、DIS 对比、ATT 与渗透；默写 BGP 四报文六状态、eBGP/iBGP 四差别；重做 Day 12、13、15 |
| D-3 | BGP 属性、选路与 RR | 默写四类属性、11 步顺序与方向、四条反射规则、联邦规则；重做 Day 16～18 与 Day 21 |
| D-2 | 策略与第 4 周 | 默写 filter-policy、route-policy、PBR 区别与 tag 防环；默写组播、MPLS/VPN、IPv6、VXLAN/EVPN、自动化关键数字；重做 Day 19、20、22～28 错题 |
| D-1 | 总览 | 只看各章「一句话记住」、D.1 总表和附录 E；遮住右列复述错题本标记项，不做新题，早睡 |

### 路线二：14 天巩固（适合刚学完、想打牢）

适用：刚完成 30 天主线，时间还有两周。前 8 天按周回炉，接着 4 天做专题默写与对比，最后 2 天模考和补救。

| 天 | 主题 | 每日任务清单 |
|---|---|---|
| 第 1 天 | 模型、子网与 VLAN | 读 Day 1～3 考点表；重做三章自测题；错题按 D.3 归因 |
| 第 2 天 | STP、静态路由与出口 | 读 Day 4～6 考点表；重做自测题与 Day 7 周测；补默 ACL/NAT/DHCP 口诀 |
| 第 3 天 | OSPF 邻居与 LSA | 读 Day 8～9 考点表；合书画六类 LSA 表；重做自测并口述 ExStart 排查 |
| 第 4 天 | 特殊区域、排错、IS-IS | 读 Day 10～13；重做四章自测与 Day 14；默写 ATT 与渗透方向 |
| 第 5 天 | BGP 邻居、属性、选路 | 读 Day 15～17；重做三章自测；用错题本复述 11 步顺序 |
| 第 6 天 | RR、联邦与策略 | 读 Day 18～19；重做两章自测与 Day 21；默写 node 匹配与 tag 防环 |
| 第 7 天 | 组播、MPLS 与 VPN | 读 Day 22～24；重做三章自测；默写标签头、LDP 端口、两层标签、RD/RT |
| 第 8 天 | IPv6、VXLAN、自动化 | 读 Day 25～27；重做三章自测与 Day 28；默写 NDP、VNI、NETCONF 要点 |
| 第 9 天 | 专题一：子网与二层 | 用附录 B 做遮表辨析：STP/RSTP/MSTP、三种 VLAN 口；重做 Day 2、3 错题 |
| 第 10 天 | 专题二：OSPF 与 IS-IS | 画空表默写六类 LSA 与四种区域；对比 DR/DIS、OSPF/IS-IS；重做 Day 11 故障题 |
| 第 11 天 | 专题三：BGP | 默写四类属性与 11 步选路；对比 eBGP/iBGP、RR/联邦；重做 Day 17 错题 |
| 第 12 天 | 专题四：MPLS VPN 与 VXLAN | 对照 Day 24、26 默写两层标签与 EVPN 路由类型；画一次转发路径 |
| 第 13 天 | 综合实验 | 不看答案重做 Day 20 与 Day 29，记录卡壳步骤并回查对应章节 |
| 第 14 天 | 模考与回炉 | 做各章自测题与四周周测，按 D.4 评分；正确率低于 80% 的章节当天回炉 |

### 路线三：30 天系统重学（适合时间充足或第一遍较零散）

适用：距离考试约一个月，按书中 Day 1～30 同步推进。每天完成「读考点表 → 重做自测 → 写错题归因」，每 7 天用周测检查一次。

| 天数 | 对应章节 | 每日任务清单 |
|---|---|---|
| Day 1 | 网络模型与转发 | 默写分层、封装、IP/MAC/TTL 变化；重做自测与 ARP 题 |
| Day 2 | 子网划分 | 遮答案做块大小、VLSM、汇总各 3 题；重做自测 |
| Day 3 | VLAN | 默写三种端口收发规则；重做 Trunk/VLANIF 题与排错表 |
| Day 4 | STP/RSTP/MSTP | 默写选举流程与计时器；重做端口角色与保护题 |
| Day 5 | 静态路由 | 默写最长匹配与优先级；重做浮动静态和默认路由题 |
| Day 6 | ACL/NAT/DHCP/IPv6 | 默写 ACL 匹配与 NAT 方向；重做 DHCP 四步与 IPv6 简写题 |
| Day 7 | 第 1 周周测 | 限时做 Day 7 周测，按 D.3 归因，回炉错题对应小节 |
| Day 8 | OSPF 基础 | 默写七状态、DR 选举、Cost；重做自测与 network 反掩码题 |
| Day 9 | OSPF LSA | 画六类 LSA 表；默写新旧判断；重做 Link State ID 与 E1/E2 题 |
| Day 10 | 特殊区域与汇总 | 默写四种区域允许与拒绝的 LSA；重做默认路由来源与汇总题 |
| Day 11 | OSPF 排错 | 按四层管道口述故障定位；重做自测与实验排错表 |
| Day 12 | IS-IS 基础 | 默写 NET、级别、DIS、四种报文；重做自测 |
| Day 13 | IS-IS 进阶 | 默写 ATT 与渗透方向；重做次优路径计算题 |
| Day 14 | 第 2 周周测 | 限时完成 Day 14 周测，整理 OSPF 与 IS-IS 易错点 |
| Day 15 | BGP 基础 | 默写六状态、四报文、eBGP/iBGP 四差别；重做自测 |
| Day 16 | BGP 属性 | 画属性分类与传递范围表；重做属性题 |
| Day 17 | BGP 选路 | 默写 11 步与方向；重做双出口、MED、BFD 题 |
| Day 18 | RR 与联邦 | 默写四条反射规则；重做防环与会话数题 |
| Day 19 | 路由策略 | 默写 filter/route/PBR 区别与 node 匹配；重做 tag、PBR 题 |
| Day 20 | BGP 综合实验 | 不看答案重做实验，列出默认路由、聚合、NAT 的交叉影响 |
| Day 21 | 第 3 周周测 | 限时做 Day 21 周测，错题按四类归因 |
| Day 22 | 组播 | 默写组播 MAC、IGMP/PIM、RPF；重做自测 |
| Day 23 | MPLS 与 LDP | 默写标签头、LDP 端口、PHP；重做自测与抓包题 |
| Day 24 | MPLS VPN | 默写 RD/RT、两层标签、PE 配置顺序；重做自测 |
| Day 25 | IPv6 进阶 | 默写 NDP/SLAAC、OSPFv3、BGP4+；重做自测 |
| Day 26 | VXLAN 与 EVPN | 默写封装、VNI、EVPN 路由类型；重做自测 |
| Day 27 | 网络自动化 | 默写 NETCONF/YANG/RESTCONF 与工具分工；重做自测 |
| Day 28 | 第 4 周周测 | 限时完成 Day 28 周测，统计薄弱专题并按 D.4 补救 |
| Day 29 | 综合大实验 | 独立完成企业网全流程实验，逐步对照验收表 |
| Day 30 | 总复盘 | 画全书知识地图；重做错题本标记题，确定下一步方向 |

### 路线四：考前 1 天速览

只看附录 E 的数字表、端口表、默认值表、选路顺序、LSA 与特殊区域表、状态机表，以及 D.1 总表和错题本标记项；不做新题，不熬通宵，准备好证件与作息。

## D.3 错题归因与复盘动作

每道错题至少写三行：**我当时依据什么选的、正确依据是什么、下次看到什么信号要停下来检查**。错因只分四类，不同错因对应不同动作：

| 错因 | 表现 | 复盘动作 | 复测时间 |
|---|---|---|---|
| 没记住 | 数字、端口、默认值、报文名、状态名记不清 | 把「问题—答案」写成卡片，当天遮住答案口述；答错就回对应 Day 的「考点与必背」重抄一遍 | 当天、次日、第 7 天 |
| 概念混 | 相似概念分不清，如 RD/RT、DR/DIS、E1/E2 | 翻附录 B 对比表，自己画只有表头的空表默写；在错题本写一句「判断关键词」 | 第 2 天 |
| 审题错 | 没看清「不正确」「默认」「最多」「首先」等限制词 | 读题时圈出限制词和否定词；做完逐项对照题干；同类题连做 3 道并检查是否圈词 | 下次做题立即 |
| 不会算 | 子网边界、Cost、AS_Path 长度、选路步骤算错 | 固定草稿格式，写清掩码、块大小或每一步打平与胜负；口述过程并连做 3 道同类题 | 第 3 天 |

错题本每条记录只留四栏：来源 Day、错误依据、正确依据、触发检查的信号词；不抄整道长题，只记关键条件和选项差别。每周末做一次「错题二次筛选」：遮住答案重做本周错题，仍错的标一个圆点，只把带圆点的题带入下周。同一错因累计超过 3 题时停止刷题，回到对应 Day 的正文和 D.1 易错点表重学，再回来重做。

## D.4 考前自测评分与补救

自测用各章自测题、四周周测和附录 E 速览组成题组：每次 20～30 题，限时 30～40 分钟，闭卷完成；多选题全对才计分，漏选、多选都算错。先算正确率，再看错因分布，不凭「感觉会了」判断水平。

| 档位 | 正确率 | 说明 | 补救动作 |
|---|---|---|---|
| 稳固 | 90% 以上 | 主线与细节都过关 | 只看错题和附录 B 易混对比，隔 3 天做一组保持手感，不重复刷已会题 |
| 合格 | 80%～89% | 主线清楚，细节有漏 | 按错题来源 Day 回看「考点与必背」和易错点表，第二天重做同类题 5 道 |
| 临界 | 60%～79% | 主线题能做，概念混或计算慢 | 暂停刷新题，按周回炉错题与自测题，用附录 B 做遮表辨析，每天默写 1 张核心表 |
| 薄弱 | 60% 以下 | 多个专题成片失分 | 改用 D.2 的 14 天或 30 天路线；先保基础、OSPF、BGP 属性与选路三块，再补第 4 周 |

一次正确率只说明这套题的覆盖，连续两次用不同题组测同一专题都达到合格线，才算真正补上。考前 3 天的补救顺序固定为：先救必背分（协议号、端口、默认值、状态机顺序、选路顺序、LSA 与特殊区域表），再救计算分（子网块大小、OSPF Cost、BGP 选路、组播 MAC 映射，每天各练 3 题），最后救场景分（按「先二层后三层、先控制面后数据面、先看回程」复述错题），不啃新章节。若只剩 1 天，只回看错题本和 D.1 标记条目，保证睡眠。

:::exam 考试速记
复习的复利来自「回看」而不是「新学」：考前一周不要再啃新章节，把 D.1 总表和四周的错题过三遍，比看十篇新文章有用。每次回看用「遮住右列说左列」的方式主动回忆，效果远好于被动重读。考场上先写数字与顺序再排除选项，遇到场景题先画拓扑、标区域和 AS 号，回程和下一跳永远要单独检查一遍。
:::
