# Day 28 · 第 4 周周测与全月复盘 {#day-28}

<p class="chapter-sub">MPLS = Multiprotocol Label Switching（多协议标签交换）<br/>LDP = Label Distribution Protocol（标签分发协议）<br/>VPN = Virtual Private Network（虚拟专用网络）<br/>IPv6 = Internet Protocol version 6（互联网协议第 6 版）<br/>VXLAN = Virtual eXtensible Local Area Network（虚拟可扩展局域网）<br/>NETCONF = Network Configuration Protocol（网络配置协议）</p>

:::key 一句话记住
第 4 周把企业网知识延伸到广域与新型网络：组播负责一对多复制，MPLS（Multiprotocol Label Switching，多协议标签交换）用本地标签代替逐跳最长匹配，MPLS VPN（Virtual Private Network，虚拟专用网络）用 VRF（Virtual Routing and Forwarding，虚拟路由转发实例）、RD（Route Distinguisher，路由区分符）、RT（Route Target，路由目标）和两层标签隔离客户，IPv6（Internet Protocol version 6，互联网协议第 6 版）重写地址与自动配置，VXLAN（Virtual eXtensible Local Area Network，虚拟可扩展局域网）把二层装进 UDP（User Datagram Protocol，用户数据报协议）并由 EVPN（Ethernet VPN，以太网 VPN）做控制面，自动化用 NETCONF（Network Configuration Protocol，网络配置协议）、YANG（Yet Another Next Generation，数据建模语言）和 Ansible 把配置变成程序。周测后用四个概念回炉：MPLS 转发平面、两层标签、组播两种模式、自动化三个层次。
:::

:::note 范围提示
这份周测覆盖 Day 22～Day 27，并附带全月复盘清单。建议闭卷限时 25 分钟完成 10 题，再对照解析把错题归因到章节；第 4 节是“本周边错率最高的四个概念回炉”，第 8 节是全月薄弱专题清单，用来安排 Day 29、Day 30 的复习重点。
:::

## 0. 这份周测怎么用

1. **闭卷限时**：25 分钟独立完成 10 题，草稿只写依据和关键数字；
2. **只标对错**：先不看解析，核对后把错题遮住答案重做一遍；
3. **逐项读解析**：多选每个选项都要说出对在哪个机制、错在哪个条件；
4. **错因归类**：按第 7 节分成没记住、概念混、审题错、不会算；
5. **回炉与复盘**：读完第 4 节四个回炉，用第 8 节挑出 2～3 个薄弱专题留给 Day 29、Day 30。

## 1. 来历：为什么最后一周讲广域与进阶

第 1～3 周讲 HCIP-Datacom 的企业网内部知识：二层交换、子网、VLAN（Virtual Local Area Network，虚拟局域网）、STP（Spanning Tree Protocol，生成树协议）、OSPF（Open Shortest Path First，开放最短路径优先）、IS-IS（Intermediate System to Intermediate System，中间系统到中间系统）、BGP（Border Gateway Protocol，边界网关协议）与路由策略。第 4 周扩到企业网之外：组播回答一对多怎么省带宽，MPLS 与 MPLS VPN 是运营商专线的底座，IPv6 是下一代网络层，VXLAN/EVPN 是数据中心主流，自动化把配置变成程序。六天内容相对独立，混在一起容易把外层/内层标签、RD/RT、组播两种模式、自动化三个层次串味；周测打散条件再问一次，就是确认记住的是机制。

## 2. 一周知识地图

**Day 22 · 组播**：主机用 IGMP（Internet Group Management Protocol，互联网组管理协议）向网关报名，路由器之间用 PIM（Protocol Independent Multicast，协议无关组播）建树；转发前做 RPF（Reverse Path Forwarding，逆向路径转发）检查，收到包的接口必须是去往源（`(*,G)` 时去往 RP = Rendezvous Point，汇聚点）的单播出接口。PIM-DM（PIM Dense Mode，密集模式）先泛洪再剪枝，PIM-SM（PIM Sparse Mode，稀疏模式）先找 RP 按需建树；它和 Day 23 都要问“查表依据是谁”。

**Day 23 · MPLS 与 LDP**：普通 IP（Internet Protocol，互联网协议）逐跳最长匹配；MPLS 入口压标签、中间交换、出口前弹出。标签头 32 位（Label 20 位、EXP/TC（Experimental/Traffic Class，实验位/流量类别）3 位、S 位 1 位、TTL = Time To Live 生存时间 8 位），标签本地有效；LDP（Label Distribution Protocol，标签分发协议）只通告“前缀 ↔ 标签”，路径由 IGP（Interior Gateway Protocol，内部网关协议）算出，PHP（Penultimate Hop Popping，倒数第二跳弹出）用隐式空标签 3 让倒数第二跳弹标签；标签栈直接引出 Day 24。

**Day 24 · MPLS VPN**：PE（Provider Edge，运营商边缘设备）用 VRF 隔离路由表，RD（64 位）保证 VPNv4 前缀唯一，RT 控制导入导出；PE 之间用 MP-BGP（Multiprotocol BGP，多协议 BGP）传路由，外层 LDP 标签把包送到对端 PE，内层 MP-BGP 标签告诉 PE 交给哪个 VRF。P（Provider，运营商核心路由器）不感知客户路由；它把标签栈用于业务隔离。

**Day 25 · IPv6 进阶**：IPv6 取消广播，用 NDP（Neighbor Discovery Protocol，邻居发现协议）的 RS（Router Solicitation，路由器请求）、RA（Router Advertisement，路由器通告）、NS（Neighbor Solicitation，邻居请求）、NA（Neighbor Advertisement，邻居通告）替代 ARP（Address Resolution Protocol，地址解析协议）与路由器发现，用 SLAAC（Stateless Address Autoconfiguration，无状态地址自动配置）按 RA 的 /64 前缀生成 GUA（Global Unicast Address，全球单播地址）并做 DAD（Duplicate Address Detection，重复地址检测）。OSPFv3（OSPF version 3，OSPF 第 3 版）基于链路运行、用链路本地地址建邻居，Router ID 仍是 32 位 IPv4（Internet Protocol version 4，互联网协议第 4 版）格式，Router-LSA（LSA = Link State Advertisement，链路状态通告）只描述拓扑，前缀由 Link-LSA 与 Intra-Area-Prefix-LSA 携带；它与 Day 8、Day 15 的 OSPF/BGP 对照。

**Day 26 · VXLAN 与 EVPN**：VXLAN 把二层帧装进 UDP 4789，用 24 位 VNI（VXLAN Network Identifier，VXLAN 网络标识）区分租户，VTEP（VXLAN Tunnel End Point，VXLAN 隧道端点）负责封装解封装，解决 VLAN 12 位与 STP 阻塞问题。EVPN 用 MP-BGP 做控制面：Type 2 通告 MAC（Media Access Control，介质访问控制）地址与 IP，Type 3 建立 BUM（Broadcast, Unknown unicast, Multicast，广播、未知单播、组播）头端复制列表，Type 5 通告 IP 前缀；Spine-Leaf 让 Leaf 间最多三跳。它与 Day 24 的 MPLS VPN 结构对应，只是从传前缀到传 MAC/IP。

**Day 27 · 网络自动化**：NETCONF 基于 SSH（Secure Shell，安全外壳协议）830 端口、用 XML（Extensible Markup Language，可扩展标记语言）编码 RPC（Remote Procedure Call，远程过程调用）；YANG 只建模、不管传输；RESTCONF（Representational State Transfer Configuration Protocol，REST 风格配置协议）把 YANG 数据映射到 HTTPS（Hypertext Transfer Protocol Secure，超文本传输安全协议）的增删改查。netmiko 走 CLI（Command-Line Interface，命令行界面）文本，ncclient 走 NETCONF/XML，Ansible 无代理、用 YAML（YAML Ain't Markup Language，一种数据序列化格式）编排，Telemetry 主动上报而 SNMP（Simple Network Management Protocol，简单网络管理协议）轮询；它把前五天知识变成可编程对象。

## 3. 高频易错点速查

| <span class="mark-bad">常见误解</span> | <span class="mark-good">正确理解</span> |
|---|---|
| 组播 IP 与组播 MAC 一一对应 | 只取低 23 位映射，32 个组播 IP 共用一个 MAC；主机还按完整组地址过滤 |
| PIM 依赖 OSPF 才能工作 | PIM 协议无关，只要有单播路由表就能做 RPF 和建树 |
| RPF 检查看组播目的地址 | 看源（`(*,G)` 看 RP）的单播路由出接口，收到包的接口必须等于它 |
| 标签是端到端固定的 | 标签本地有效、逐跳可换；PHP 在倒数第二跳弹出，抓包看不到 3 |
| LDP 自己会算最短路 | LDP 只分发标签映射，路径由 IGP 算出，不做流量工程 |
| RD 决定路由进哪个 VRF | RD 只保证 VPNv4 前缀唯一；RT 匹配才决定导入哪个 VRF |
| 内层标签由 LDP 分配 | 外层 LDP 送到对端 PE，内层 MP-BGP 标识 VPN 路由/VRF |
| IPv6 有广播、SLAAC 前缀任意长度都行 | IPv6 取消广播；SLAAC 要求 RA 前缀必须是 /64 |
| OSPFv3 的 Router ID 是 IPv6 地址 | 仍是 32 位 IPv4 格式，需手工配置或取 LoopBack 的 IPv4 地址 |
| EVPN Type 3 通告 MAC 地址 | Type 2 通告 MAC/IP；Type 3 用于发现同 VNI 的 VTEP、建头端复制列表 |
| VXLAN 封装在 TCP（Transmission Control Protocol，传输控制协议）中、VNI 是 12 位 | 封装在 UDP（目的端口 4789）中，VNI 24 位；封装多约 50 字节，注意 MTU（Maximum Transmission Unit，最大传输单元） |
| NETCONF 跑在 HTTP（Hypertext Transfer Protocol，超文本传输协议）上、YANG 是传输协议、Telemetry 是轮询 | NETCONF 跑 SSH 830，YANG 是建模语言，RESTCONF 用 HTTPS；Telemetry 主动上报，SNMP 才轮询 |

## 4. 必背清单

| 等级 | 要掌握的内容 |
|---|---|
| **★★★ 必须背** | 组播地址范围与 MAC 映射、IGMP 三版本、PIM 协议号 103、PIM-DM/SM 流程、RPF；MPLS 标签头 20-3-1-8、标签 0/3、LDP 的 UDP 646 与会话 TCP 646、本地有效、PHP；VRF/RD/RT、MP-BGP VPNv4、两层标签、P 不感知 VPN；IPv6 地址类型、RS/RA/NS/NA、SLAAC 的 /64、DAD、OSPFv3 的链路基础与 32 位 IPv4 Router ID；VXLAN UDP 4789、VNI 24 位、VTEP、EVPN Type 2/3/5；NETCONF 830/XML/RPC、YANG 建模、RESTCONF HTTPS、netmiko/ncclient/Ansible、Telemetry 推模式、L1/L2/L3 |
| **★★ 会用** | 用 `display mpls lsp` 判 Push/Swap/Pop 与 PHP；用 `display pim routing-table` 判 `(*,G)` 与 `(S,G)`；按需求选 netmiko/ncclient/Ansible/RESTCONF；用 Wireshark 过滤 `mpls` 或 `udp.port == 4789` 验证封装 |
| **★ 了解** | 组播地址细分与 RP 选举细节；MPLS 流量工程（TE = Traffic Engineering，流量工程）、静态 LSP（Label Switched Path，标签交换路径）；跨域 MPLS VPN；IPv6 过渡技术；EVPN 多归与分布式网关；SDN（Software-Defined Networking，软件定义网络）控制器 |

### 4.1 本周边错率最高的四个概念回炉

以下四个概念最易失分；每个回炉按“定义—机制—验证与排错”展开，术语卡可遮住解释自测。

#### 回炉一：MPLS 标签作用域与转发平面

:::term MPLS | Multiprotocol Label Switching（多协议标签交换）
在链路层与网络层之间加定长标签、按标签转发的技术；IGP 算路、LDP 分标签，转发面只查 LFIB。
:::

:::term LFIB | Label Forwarding Information Base（标签转发表）
LSR（Label Switching Router，标签交换路由器）转发面按“入标签 → 出标签 + 出接口”转发的表，由 LIB（Label Information Base，标签信息库）与路由表生成。
:::

:::term PHP | Penultimate Hop Popping（倒数第二跳弹出）
出口 LER（Label Edge Router，标签边缘路由器）通告隐式空标签 3，倒数第二跳直接弹标签，让出口收到纯 IP 包、少查一次表；包里不会出现 3。
:::

控制面：IGP 算路进 RIB（Routing Information Base，路由信息库），LDP 为 FEC（Forwarding Equivalence Class，转发等价类）分标签，LIB 结合路由生成 LFIB。转发面：入口压、中间换、倒数第二跳或出口弹；**标签本地有效**——上游出标签等于下一跳入标签，下一跳可换新值，下游分配、上游使用。

| 动作 | 位置 | 标签变化 |
|---|---|---|
| Push | 入口 LER | 压入一层或多层标签 |
| Swap | 中间 LSR | 入标签换出标签，栈深不变 |
| Pop | 倒数第二跳 / 出口 LER | 弹出栈顶，多层时先弹外层 |

验证：`display mpls ldp session` 应为 `Operational`（默认 `DU` = Downstream Unsolicited，下游自主），`display mpls lsp` 看相邻设备出/入标签是否衔接，`display fib` 看是否递归到 LSP。排错：会话正常但抓不到标签，先查 `[mpls]` 视图的 `lsp-trigger all` 与接口的 `mpls`、`mpls ldp`；LDP 发现用 UDP 646、会话用 TCP 646。

#### 回炉二：两层标签各自作用

:::term VRF | Virtual Routing and Forwarding（虚拟路由转发实例）
PE 上把接口、独立路由表（含 FIB = Forwarding Information Base，转发信息库）和策略绑在一起的“虚拟路由器”；不同 VRF 可重名网段，接口只能绑一个 VRF，要先绑定再配 IP。
:::

:::term RD | Route Distinguisher（路由区分符）
64 位标识（AS（Autonomous System，自治系统）号:值 或 IP:值），加在 IPv4 前缀前组成 VPNv4 前缀，只保证唯一，不选路，也不决定导入哪个 VRF。
:::

:::term RT | Route Target（路由目标）
64 位 BGP 扩展团体属性，分 Export 打标与 Import 匹配，决定 VPNv4 路由进入哪个 VRF；不参与选路。
:::

控制面：CE（Customer Edge，客户边缘设备）把私网路由给 PE，PE 装进 VRF，加 RD 与 Export RT，经 MP-BGP 的 VPNv4 地址族发给对端，对端按 Import RT 导入。数据面：PE1 先压内层 BGP 标签、再压外层 LDP 标签；P 只看外层做 Swap；PHP 弹掉外层后，PE2 按内层标签找 VRF，弹内层交给 CE2。**RD 只在控制面，P 不保存客户路由。**

| 项目 | 外层标签 | 内层标签 |
|---|---|---|
| 分配者 | LDP 或流量工程隧道 | MP-BGP，为每条 VPNv4 路由分配 |
| 作用 | 把包从入口 PE 送到出口 PE | 标识 VPNv4 路由与 VRF |
| 谁读取 | P 与 PE 的 LFIB | 出口 PE 的内层标签表 |
| 位置 | 栈顶 S=0，PHP 弹出 | 栈底 S=1，出口 PE 查完 VRF 弹出 |

验证：`display ip routing-table vpn-instance vpn1` 看 VRF 路由，`display mpls lsp` 看带 Vrf 列的内层标签表项（列名以版本为准）。业务不通时查 RT 导入导出、下一跳是否递归到外层 LSP。

#### 回炉三：PIM-DM 与 PIM-SM 对照

:::term PIM-DM | PIM Dense Mode（密集模式）
推模式：源侧 DR（Designated Router，指定路由器）从所有接口泛洪，无接收者回 Prune；不用 RP，表项是 `(S,G)`，Assert 选出唯一转发者。
:::

:::term PIM-SM | PIM Sparse Mode（稀疏模式）
拉模式：接收侧先向 RP 建 `(*,G)` 共享树（RPT = Rendezvous Point Tree，共享树）；源侧 DR 用 Register 单播把首包交给 RP；之后可切 `(S,G)` 最短树（SPT = Shortest Path Tree，最短路径树）并 Prune RP 分支。
:::

:::term RPF | Reverse Path Forwarding（逆向路径转发）
组播入口检查：对 `(S,G)` 查去源、对 `(*,G)` 查去 RP 的单播路由出接口，收到包的接口必须等于它，否则丢弃；转发方向看组播路由表的下游接口。
:::

| 对比项 | PIM-DM | PIM-SM |
|---|---|---|
| 方式 | 推：先泛洪再剪枝 | 拉：先建共享树，按需建最短树 |
| RP | 不需要 | 需要（静态或 BSR = Bootstrap Router，引导路由器） |
| 表项 | `(S,G)` | `(*,G)` 共享树，切换后有 `(S,G)` |
| 维护 | 无接收者 Prune，约 3 分钟后重泛洪，Assert 选唯一转发者 | 接收侧 Join 到 RP，可切 SPT 并 Prune RP 分支 |

验证：`display pim neighbor`、`display pim rp-info`、`display pim routing-table`。`(*,G)` 上游为 `NULL` 或 `NIIF`（No Incoming Interface Found，找不到入接口）时，先查去 RP 的单播路由是否被 IGP 宣告；RPF 只看单播路由。

#### 回炉四：自动化 L1/L2/L3 层次与工具

:::term NETCONF | Network Configuration Protocol（网络配置协议）
IETF（Internet Engineering Task Force，互联网工程任务组）定义的配置协议（RFC = Request for Comments，互联网标准文档，RFC 6241），基于 SSH 830、用 XML 编码 RPC；常用 get-config、edit-config、commit，配置库有 running/candidate/startup。
:::

:::term YANG | Yet Another Next Generation（数据建模语言）
IETF 的数据建模语言（RFC 6020/7950），用 module、container、leaf、list 等描述数据结构；只建模、不规定传输，NETCONF 用 XML、RESTCONF 用 JSON（JavaScript Object Notation，JavaScript 对象表示法）或 XML 承载它。
:::

:::term Ansible | 开源自动化编排工具
无代理（Agentless）编排工具：通过 SSH、NETCONF 或 API（Application Programming Interface，应用程序接口）连设备，用 inventory、YAML playbook、模块描述任务；模块化任务可做到幂等，但任意命令循环不会自动幂等。
:::

| 层次 | 名称 | 工具与协议 | 数据形态 |
|---|---|---|---|
| L1 | 脚本化 | netmiko/paramiko 通过 SSH 执行 CLI | 文本 |
| L2 | 模型化 | NETCONF + YANG、RESTCONF（HTTPS）、gRPC（Google Remote Procedure Call，谷歌远程过程调用） | XML / JSON |
| L3 | 控制器与意图编排 | SDN（Software-Defined Networking，软件定义网络）控制器、Ansible 调控制器 API | 声明式意图 |

ncclient 走 NETCONF/XML（L2），Ansible 可调用 L1/L2 模块，不等于自动达到 L3。验证一段 ncclient 调用：`manager.connect(host=..., port=830, device_params={"name": "huawei"})` 建会话，`get_config(source="running")` 读配置，`edit_config(target="candidate")` 写候选库，`commit()` 才生效；排错先查管理网、SSH 830、NETCONF 服务与 hello 能力交换。

## 5. 典型题拆解

### 5.1 标签题：先分清“本地有效”和“PHP”

**例 1**：R1—R2—R3 运行 OSPF 与 LDP，查表看到 R1 入 NULL、出 1025；R2 入 1025、出 3；R3 入 3、出 NULL。PC1 ping R3 的 LoopBack（`10.255.0.3`），下列说法哪些对？A. 标签 1025 在三条链路不变；B. R2 把带标签 3 的包发给 R3；C. R1 压入 1025，R2 查到隐式空标签后执行 PHP 弹出，R3 收到纯 IP 包；D. LDP 根据 1025 算路径。

拆解：先看位置——R1 入 NULL 出标签是入口，执行 Push；R2 出 3 是倒数第二跳，执行 Pop；R3 是出口，通告隐式空 3。再排除——A 违背标签本地有效；B 把控制平面通告当成包内容；D 把 LDP 当路由协议。答案 C；看到“入 NULL”想压标签，看到“出 3”想倒数第二跳弹出。

### 5.2 两层标签题：先问“谁分配、谁读取”

**例 2**：PE1 收到 CE1 发往 `192.168.2.10` 的包，压入外层 1028、内层 2050；中间是 P，出口是 PE2。下列说法正确的是：A. 外层 LDP 分配、送到 PE2，内层 MP-BGP 分配、PE2 用来找 VRF；B. 外层 MP-BGP 标识 VRF，内层 LDP 送包；C. P 按内层标签查 VRF；D. RD 封装在包里供 PE2 选 VRF。

拆解：先画栈——外层 1028 在栈顶（S=0），内层 2050 在栈底（S=1）；再问三层：外层 LDP 把包送到对端 PE，内层 MP-BGP 标识 VPNv4 路由与 VRF，P 只看外层做 Swap。B 把分配者说反；C 把 P 当 PE；D 把控制面的 RD 放进数据面。答案 A。

### 5.3 自动化层次题：先分层，再配工具

**例 3**：60 台交换机中 40 台只支持 SSH CLI、20 台支持 NETCONF；要求设备不装客户端、用声明式 YAML，未来接控制器做意图编排。下列说法正确的是：A. netmiko 返回 XML，ncclient 返回 CLI 文本；B. L2 是控制器意图编排，L3 是模型驱动；C. CLI 设备用 netmiko 在 L1 脚本层采文本，NETCONF 设备用 ncclient 在 L2 模型层读写 XML，Ansible 无代理并用 YAML 与 inventory 编排；D. NETCONF 基于 HTTPS 443，RESTCONF 基于 SSH 830。

拆解：按数据形态分层——CLI 文本是 L1，XML/模型是 L2，控制器意图是 L3；再配工具——netmiko 是 L1，ncclient 是 L2，Ansible 是编排工具，RESTCONF 是 HTTPS + JSON/XML。A 把输出形态说反；B 把 L2/L3 说反；D 把 NETCONF（SSH 830/XML）与 RESTCONF（HTTPS/JSON 或 XML）说反。答案 C。

## 6. 答题节奏与检查方法

- **第一遍（约 12 分钟）**：单选每题 1 分钟内，多选 1.5～2 分钟；拿不准的标记，不死磕；
- **第二遍（约 8 分钟）**：回看标记题，用排除法与机制复述；多选逐项独立判断，不因为前两项对就顺手选第三项；
- **第三遍（约 5 分钟）**：只查数字（830、4789、646、24 位、/64）、角色（P/PE、PIM-DM/SM、L1/L2/L3）、方向（外层/内层、导出/导入、源/RP）和否定词；
- **草稿与改答案**：数字写在题边，流程题按“谁先谁后、每步查哪张表”画三行；只有能说出原选项错在哪才改，字母分布不是线索。

## 7. 错题复盘表

| 错误类型 | 典型表现 | 对应动作 | 回看位置 |
|---|---|---|---|
| **没记住** | 端口号、位数、协议号、EVPN 路由类型、NETCONF 操作记不清 | 默写空白表：左列名称，右列补英文全称、默认值或作用，隔天再默一次 | 第 2 节、各章必背清单 |
| **概念混** | 标签本地有效与端到端不变混、PIM 两种模式混、RD 与 RT 混、L1/L2/L3 混 | 每对概念写三栏：作用对象、谁分配或谁读取、一个反例，口述一遍 | 第 3 节、第 4 节回炉 |
| **审题错** | 没看见“外层/内层”“不正确的是”“同 VNI”，把 P 当 PE | 作答前圈条件词与角色词，把题干压缩成一句自己的话 | 第 5 节拆解题 |
| **不会算** | 组播 MAC 映射、标签头位数、VNI 容量、/64 子网数算错 | 写出公式或位段再代入，同类题连做三道并口述 | Day 22/23/25/26 数字部分 |

每道错题写三行：当时依据、正确依据、下次要停的信号；只写“粗心”没有用。

| 题号 | 我的答案 | 正确答案 | 错因分类 | 对应知识点 | 回看章节 |
|---|---|---|---|---|---|
| 1 |  |  |  |  |  |
| 2 |  |  |  |  |  |
| 3 |  |  |  |  |  |
| 4 |  |  |  |  |  |
| 5 |  |  |  |  |  |
| 6 |  |  |  |  |  |
| 7 |  |  |  |  |  |
| 8 |  |  |  |  |  |
| 9 |  |  |  |  |  |
| 10 |  |  |  |  |  |

## 8. 考点与必背

### 8.1 全月复盘：四周知识地图

第一周从转发基础走到 VLAN、STP、ACL（Access Control List，访问控制列表）、NAT（Network Address Translation，网络地址转换）、DHCP（Dynamic Host Configuration Protocol，动态主机配置协议）；第三周的反射器是 RR（Route Reflector，路由反射器）。先看地图定位，再往薄弱专题表填错题数。

```
第 1 周 基础强化：模型与转发 → 子网划分 → VLAN → STP → 静态路由 → ACL/NAT/DHCP/IPv6 基础 → 周测
第 2 周 路由协议：OSPF 基础 → LSA → 特殊区域与汇总 → 故障排查 → IS-IS 基础 → IS-IS 进阶 → 周测
第 3 周 路由控制：BGP 基础 → 属性 → 选路原则 → RR 与联邦 → 路由策略 → 综合实验 → 周测
第 4 周 广域与进阶：组播 → MPLS → MPLS VPN → IPv6 进阶 → VXLAN/EVPN → 自动化 → 周测
冲刺：Day 29 企业网综合大实验 → Day 30 总复盘与下一步
```

### 8.2 薄弱专题回炉清单

把四周错题按专题归类，错得最多的 2～3 个专题就是 Day 29、Day 30 要重点回炉的内容：

| 专题 | 回看章节 | 回炉动作 |
|---|---|---|
| 子网划分与掩码计算 | Day 2 | 重做 Day 2 自测题，限时 3 分钟/题 |
| VLAN 与 STP | Day 3、Day 4 | 重画 Hybrid 收发规则、STP 选举步骤 |
| 静态路由与 ACL/NAT/DHCP/IPv6 基础 | Day 5、Day 6 | 重做 Day 5 故障练习；默写 ACL 编号、NAT 两种方向、DHCP 四步 |
| OSPF 邻居、LSA 与特殊区域 | Day 8～Day 11 | 默写七状态、六类 LSA、四种区域过滤；重看状态定位表 |
| IS-IS | Day 12、Day 13 | 默写 NET（Network Entity Title，网络实体标题）结构、邻接矩阵、DIS（Designated Intermediate System，指定中间系统）与 DR 的区别 |
| BGP 邻居、属性与选路 | Day 15～Day 17 | 默写四种报文、六状态、四类属性、11 步顺序 |
| BGP RR 与路由策略 | Day 18～Day 20 | 默写 RR 三条反射规则、tag 防环实验、filter-policy 与 route-policy 区别 |
| 组播 | Day 22 | 默写 PIM-SM 流程、RPF 规则 |
| MPLS 与 MPLS VPN | Day 23、Day 24 | 默写标签头、RD/RT 区别、两层标签分工 |
| IPv6 进阶 / VXLAN 与 EVPN / 自动化 | Day 25～Day 27 | 默写地址前缀、NDP、EVPN 路由类型、NETCONF/YANG/RESTCONF 关系 |

### 8.3 记忆口诀

- **“标签本地有效，逐跳进出不同；下游分、上游用，PHP 倒数第二跳”**：标签作用域、分配方向与 PHP。
- **“外层送 PE，内层认 VRF；先压内后压外，先弹外后弹内”**：两层标签的分工与栈顺序。
- **“PIM-DM 先推后剪、不用 RP；PIM-SM 先找 RP、Register 到 RP、SPT 切换”**：两种 PIM 模式。
- **“RPF 看源，(*,G) 看 RP；入接口等于去树根出接口”**：RPF 的查表对象与通过条件。
- **“L1 脚本文本、L2 模型 YANG、L3 控制器意图；NETCONF 830 XML、RESTCONF 443 JSON”**：自动化层次与关键数字。
- **“VXLAN UDP 4789，VNI 二十四；Type 2 管 MAC、Type 3 管复制、Type 5 管前缀”**：数据中心高频数字与路由类型。

### 8.4 跨专题易混点清单

| <span class="mark-bad">常见误解</span> | <span class="mark-good">正确理解</span> |
|---|---|
| OSPF 和 BGP 的 `network` 都是圈接口 | OSPF 的 `network` 圈接口；BGP 的 `network` 从路由表精确挑掩码匹配的路由 |
| OSPFv3 和 OSPFv2 一样用 `network` 宣告网段 | OSPFv3 在接口下用 `ospfv3 1 area 0` 启用，基于链路运行，用链路本地地址建邻居 |
| filter-policy 能改属性，PBR（Policy-Based Routing，策略路由）能改路由表 | filter-policy 只过滤，route-policy 才能改属性；PBR 只改转发、不改路由表 |
| IPv6 地址解析继续用 ARP | IPv6 没有 ARP，NDP 用 NS/NA 解析邻居链路层地址；DAD 也用 NS |

:::exam 考试速记
第 4 周题眼速记：UDP 4789 想 VXLAN、SSH 830 想 NETCONF、TCP 646 想 LDP 会话、IP 协议号 103 想 PIM、协议号 89 想 OSPFv3；隐式空标签 3 想 PHP，显式空标签 0 想保留标签；VNI 24 位、VLAN ID 12 位、RD/RT 64 位、标签头 20-3-1-8；Type 2 想 MAC/IP、Type 3 想头端复制、Type 5 想 IP 前缀；RA 前缀 /64 想 SLAAC；RPF 看源、`(*,G)` 看 RP；自动化 L1 脚本文本、L2 模型 YANG、L3 控制器意图。全月复盘抓三条主线：二层与地址基础看“表怎么建”，OSPF/BGP/路由策略看“路由怎么选、怎么传”，第 4 周看“标签、树、隧道、模型怎么封装与分工”。
:::

## 9. 周测题（10 题） {#quiz}

以下十题中，第 1 至 7 题为单选，第 8 至 10 题为多选。先独立完成并写下选择依据，再对照章末解析。

**1.【单选】** 远航贸易总部用 `239.1.1.1` 做培训直播，财务部主机加入该组；交换机抓包看到 `01-00-5E-01-01-01`。下列说法正确的是：

A. `224.0.0.0/24` 可跨网段转发，`239.1.1.1` 与 `224.1.1.1` 映射不同 MAC  
B. IGMPv2 没有 Leave，离开只能等约 3 分钟  
C. `239.1.1.1` 与 `224.1.1.1` 低 23 位相同、映射同一 MAC；IGMPv2 离开发 Leave，查询器再发特定组查询  
D. IGMP 建路由器之间的分发树，PIM 管主机加入与离开

**2.【单选】** 园区 A 每个网段都有视频会议接收者，管理员不想部署 RP；园区 B 接收者稀疏。关于 PIM 两种模式，正确的是：

A. PIM-DM 需先选 RP，PIM-SM 不需要 RP  
B. PIM-DM 泛洪—剪枝—断言并周期重试；PIM-SM 先向 RP 建 `(*,G)` RPT，源侧 DR 用 Register 单播给 RP，再切 `(S,G)` SPT  
C. PIM-SM 一开始就建 `(S,G)` SPT，不用共享树  
D. 两种模式的 RPF 都查组播目的地址

**3.【单选】** PE1—P—PE2 的 LSP 已建立：PE1 入 NULL、出 1028；P 入 1028、出 3；PE2 为该 FEC 通告隐式空标签。正确的是：

A. 标签由 PE1 统一分配且端到端不变  
B. P 必须保存客户 VRF 路由表，按内层标签转发  
C. 1028 全局生效，所以 PE1 与 P 的标签必须相同  
D. 标签本地有效：PE1 压 1028，P 查到隐式空 3 后执行 PHP，PE2 收到纯 IP；P 只按外层转发

**4.【单选】** 客户 A 总部 CE1 经 PE1—P—PE2 访问 CE2。PE1 为 `192.168.2.0/24` 分配内层标签 2050，LDP 为到 PE2 的隧道分配外层标签 1028。正确的是：

A. 外层 LDP 分配送包到 PE2，内层 MP-BGP 分配供 PE2 找 VRF；PHP 后 PE2 只收到带内层标签的包  
B. 外层 MP-BGP 分配标识 VRF，内层 LDP 分配送包  
C. P 按内层 2050 查 VRF 路由表  
D. RD 封装在包中，PE2 按 RD 决定 VRF

**5.【单选】** 总部 IPv6 终端通过网关 R1 的 RA 获取 `2001:db8:1::/64` 前缀（A 标志为 1）；R1 与 R2 运行 OSPFv3。正确的是：

A. 终端用 ARP 解析网关，OSPFv3 用接口 IPv4 地址建邻居  
B. SLAAC 可用 /48 或 /56 前缀，生成 GUA 后不用 DAD  
C. 终端向 `ff02::2` 发 RS 或等 RA，用 /64 前缀与接口标识生成 GUA 并做 DAD；OSPFv3 用链路本地地址建邻居，Router ID 仍为 32 位 IPv4 格式  
D. OSPFv3 的 Router-LSA 携带全部 IPv6 前缀，不需要 Link-LSA 与 Intra-Area-Prefix-LSA

**6.【单选】** 数据中心 Leaf1 下虚拟机属于 VNI 5010，Leaf2 下虚拟机同属 5010，Leaf3 下虚拟机属于 5020；EVPN 邻居已建立。正确的是：

A. VXLAN 封装在 TCP 中、端口 4789，VNI 为 12 位  
B. Leaf1 未学到远端 MAC 时，可按 Type 3 的头端复制列表复制 BUM 流量；MAC/IP 由 Type 2 通告；跨子网靠 Type 5 前缀路由  
C. Type 3 通告 MAC，Type 2 用于多归选举指定转发者  
D. VTEP 在 Spine 上，Leaf 只做二层转发

**7.【单选】** 60 台接入交换机需每周备份配置：40 台只支持 SSH CLI，20 台支持 NETCONF；要求设备不装客户端、用声明式 YAML，另有用 YANG 模型下发配置的项目。正确的是：

A. CLI 设备用 netmiko 在 L1 采文本，NETCONF 设备用 ncclient 在 L2 读写 XML；Ansible 无代理，用 YAML 与 inventory 编排  
B. netmiko 返回 XML，ncclient 返回 CLI 文本  
C. NETCONF 基于 HTTPS 443 用 JSON；RESTCONF 基于 SSH 830 用 XML  
D. L2 是控制器意图编排，L3 是模型驱动，Ansible 属于 L2

**8.【多选】** 运营商 MPLS 骨干 PE1—P—PE2 运行 OSPF、LDP，PE 间运行 MP-BGP VPNv4。下列说法正确的有：

A. 标签下游分配、上游使用；本地有效，每跳入/出标签由该跳 LFIB 决定  
B. LDP 发现用 UDP 646、会话用 TCP 646；LDP 依赖 IGP 提供路由，不自己算路  
C. 外层标签由 MP-BGP 分配、内层由 LDP 分配，P 按内层标签查 VRF  
D. 出口 LER 通告隐式空标签 3，倒数第二跳执行 PHP，出口收到纯 IP 包

**9.【多选】** 总部 IPv6 运行 OSPFv3，数据中心采用 Spine-Leaf + VXLAN + EVPN。下列说法正确的有：

A. IPv6 取消广播，NDP 用 RS/RA 做路由器发现、NS/NA 做地址解析和 DAD；链路本地地址不能跨路由器转发  
B. OSPFv3 的 Router ID 必须用 IPv6 全球单播地址，Router-LSA 携带全部前缀  
C. VXLAN 是 MAC-in-UDP（4789），VNI 24 位；封装多约 50 字节，底层 MTU 不足会丢大包  
D. EVPN Type 5 是 IP 前缀路由，可用于跨子网转发；VTEP 通常在 Leaf，Leaf 间最多三跳，可用 ECMP（Equal-Cost Multipath，等价多路径）负载分担

**10.【多选】** 计划把 100 台设备配置备份与巡检自动化：老设备只支持 SSH CLI，新设备支持 NETCONF，未来接控制器做意图编排。下列说法正确的有：

A. YANG 是传输协议，定义了 NETCONF 的 830 端口和 XML 编码  
B. NETCONF 基于 SSH 830，用 XML 编码 RPC，常用操作有 get-config、edit-config、commit；配置库有 running、candidate、startup  
C. RESTCONF 基于 HTTPS，把 YANG 数据映射为 GET/POST/PUT/PATCH/DELETE，可返回 JSON 或 XML；Telemetry 是设备主动上报（gRPC），不同于 SNMP 轮询  
D. 自动化分 L1 脚本化（netmiko/paramiko 走 CLI 文本）、L2 模型化（NETCONF/YANG、RESTCONF）、L3 控制器与意图编排；Ansible 无代理，用 YAML playbook 和 inventory

## 周测题答案与解析 {#quiz-answers}

**1. 答案：C。** 组播 MAC 取组播 IP 低 23 位，`239.1.1.1` 与 `224.1.1.1` 低 23 位相同，映射同一 MAC；IGMPv2 新增 Leave 与特定组查询，C 正确。A 错在 `224.0.0.0/24` 是本地链路、路由器不转发；B 错在 Leave 是 v2 新增、v1 才靠超时；D 把 IGMP 与 PIM 角色说反。

**2. 答案：B。** PIM-DM 先泛洪再剪枝并周期重试；PIM-SM 先向 RP 建 `(*,G)` RPT，源侧 DR 用 Register 单播给 RP，再切 `(S,G)` SPT，B 正确。A 把是否需要 RP 说反；C 错在先共享树后最短树；D 错在 RPF 查源（`(*,G)` 查 RP）。

**3. 答案：D。** 标签本地有效，PE1 压 1028，P 查到出标签为隐式空 3 后执行 PHP，PE2 收到纯 IP；P 只看外层、不保存客户 VRF，D 正确。A 错在标签端到端不变；B 错在 P 不感知 VPN；C 错在标签无需全网相同。

**4. 答案：A。** 外层 LDP 分配送到 PE2，内层 MP-BGP 分配标识 VRF；P 只按外层交换，PHP 后 PE2 按内层找 VRF，A 正确。B 把分配者说反；C 错在 P 不查 VRF；D 错在 RD 只在控制面，数据面靠内层标签。

**5. 答案：C。** SLAAC 要求 /64 前缀，终端生成 GUA 后做 DAD；OSPFv3 用链路本地地址建邻居、Router ID 仍是 32 位 IPv4 格式，C 正确。A 错在 IPv6 无 ARP、OSPFv3 不用 IPv4 接口地址；B 错在 /48、/56 不能用于 SLAAC；D 错在 Router-LSA 只描述拓扑，前缀由另两类 LSA 携带。

**6. 答案：B。** VXLAN 是 MAC-in-UDP（4789）、VNI 24 位；Type 3 建头端复制列表，Type 2 通告 MAC/IP，Type 5 通告前缀，B 正确。A 错在 TCP 与 12 位；C 把 Type 2/3 说反；D 错在 VTEP 在 Leaf，Spine 做 IP 转发与路由反射。

**7. 答案：A。** netmiko 走 CLI 返回文本属 L1，ncclient 走 NETCONF 返回 XML 属 L2，Ansible 无代理用 YAML 与 inventory 编排，A 正确。B 把输出形态说反；C 把 NETCONF（SSH 830/XML）与 RESTCONF（HTTPS/JSON 或 XML）说反；D 把 L2 与 L3 说反。

**8. 答案：A、B、D。** A 正确：标签下游分配、本地有效、逐跳可变；B 正确：LDP 发现 UDP 646、会话 TCP 646，依赖 IGP、不算路；D 正确：标签 3 是隐式空，倒数第二跳 PHP。C 错：外层 LDP、内层 MP-BGP，P 只按外层转发、不查 VRF。

**9. 答案：A、C、D。** A 正确：IPv6 取消广播，NDP 用 RS/RA/NS/NA，链路本地地址不能跨路由；C 正确：VXLAN 用 UDP 4789、24 位 VNI，开销约 50 字节；D 正确：Type 5 是 IP 前缀路由，VTEP 在 Leaf，Leaf 间最多三跳并可 ECMP。B 错：OSPFv3 Router ID 仍是 32 位 IPv4 格式。

**10. 答案：B、C、D。** B 正确：NETCONF 跑 SSH 830、XML RPC，操作与配置库描述无误；C 正确：RESTCONF 用 HTTPS 映射 YANG 数据，可返回 JSON/XML，Telemetry 推、SNMP 拉；D 正确：L1 脚本文本、L2 模型、L3 控制器意图，Ansible 无代理用 YAML 与 inventory。A 错：YANG 只建模、不规定传输。

---

**下一章预告**：Day 29 是冲刺阶段第一天——企业网综合大实验：总部 VLAN 与三层网关、OSPF 内网、双运营商 eBGP（External BGP，外部 BGP）主备、NAT 上网、分支接入、DMZ（Demilitarized Zone，隔离区）服务器发布，把整月知识放进同一张拓扑，从需求分析、地址规划到配置、验证、排错全流程走一遍。今天先用第 4 节回炉四个高频概念，再按全月复盘表挑出 2～3 个薄弱专题。
