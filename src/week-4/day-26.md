# Day 26 · VXLAN 与 EVPN {#day-26}

<p class="chapter-sub">VXLAN = Virtual eXtensible Local Area Network（虚拟可扩展局域网）<br/>VTEP = VXLAN Tunnel End Point（VXLAN 隧道端点）<br/>VNI = VXLAN Network Identifier（VXLAN 网络标识）<br/>EVPN = Ethernet VPN（以太网 VPN）<br/>BGP = Border Gateway Protocol（边界网关协议）<br/>MP-BGP = Multiprotocol Border Gateway Protocol（多协议边界网关协议）</p>

:::key 一句话记住
**VXLAN**（Virtual eXtensible Local Area Network，虚拟可扩展局域网）把二层以太帧整个装进 **UDP**（User Datagram Protocol，用户数据报协议，目的端口 4789）里，外层套上 VTEP（VXLAN Tunnel End Point，VXLAN 隧道端点）的 IP（Internet Protocol，互联网协议）头在物理网络上传输。它用 24 位 VNI（VXLAN Network Identifier，VXLAN 网络标识）区分租户，最多约 1677 万个二层域，远超 VLAN（Virtual Local Area Network，虚拟局域网）的 4094 个。传统 VXLAN 靠数据面泛洪学习 MAC（Media Access Control，媒体访问控制）地址；**EVPN**（Ethernet VPN，以太网 VPN）改用 **MP-BGP**（Multiprotocol Border Gateway Protocol，多协议边界网关协议）做控制面：Type 2 通告 MAC/IP、Type 3 建立 BUM（Broadcast, Unknown Unicast, Multicast，广播、未知单播、组播）头端复制列表、Type 5 通告 IP 前缀，Type 1/4 处理多归与快速收敛。**Spine-Leaf** 是推荐的物理架构：Leaf 当 VTEP，Spine 只做 IP 转发与路由反射。
:::

:::note 范围提示
Day 26 属于 H12-831（Advanced，高级方向）的数据中心网络内容，概念密度高。考试重点：VXLAN 与 VLAN 差异、封装格式与 24 位 VNI、VTEP 与 Underlay/Overlay、二层转发表与泛洪流量、EVPN 五种路由及 Type 2/3/5、租户隔离、Spine-Leaf、集中式与分布式网关。EVPN 命令在 CE12800 等 CloudEngine 交换机上有版本差异，本章实验以控制面表项为主，并说明 eNSP（Enterprise Network Simulation Platform，企业网络仿真平台）的数据面限制。
:::

## 0. 今天要解决什么问题

远航贸易新建了一个数据中心，要承载 200 台虚拟机（VM，Virtual Machine）和几十个租户，要求：**虚拟机跨机柜、跨楼层在线迁移**，迁移前后 IP 和 MAC 不变，这要求迁移前后在同一个二层域；**租户隔离**，每个租户有独立二层网络，即使地址段重叠也不能互通；**规模**，传统 VLAN 只有 4094 个可用标识；**链路利用率**，传统二层网络跑 STP（Spanning Tree Protocol，生成树协议），双上联总有一半被阻塞；**减少泛洪**，几百台虚拟机靠泛洪学 MAC、靠 ARP（Address Resolution Protocol，地址解析协议）广播解析地址会拖垮网络，最好有控制面自动同步 MAC 和路由。

VLAN 加 STP 的组合在数据中心的三层叶脊网络面前水土不服：跨设备互通要逐跳放行同一 VLAN，规模受 12 位标识限制，迁移范围也受限在同一个大二层里。**VXLAN + BGP EVPN + Spine-Leaf** 是应对这五个要求的方案：VXLAN 用 24 位 VNI 解决规模问题，把二层帧装进三层 IP 网络，让 Underlay 用路由 ECMP（Equal-Cost Multi-Path，等价多路径）分担流量；EVPN 用 MP-BGP 把「MAC 在哪、哪些 VTEP 属于同一 VNI、哪个网段在哪台 Leaf 后面」变成 BGP 路由同步；Spine-Leaf 提供任意两台服务器最多三跳的物理组网。

## 1. 来历：从 VLAN 的极限到 RFC 7348

VLAN 由 1998 年发布的 IEEE（Institute of Electrical and Electronics Engineers，电气与电子工程师协会）802.1Q 标准定义，用以太网帧里的 12 位 VID（VLAN Identifier，VLAN 标识符）区分广播域，0 和 4095 保留，可用约 4094 个。它支撑企业网十几年，但虚拟化时代暴露了天花板：VID 不够用；STP 阻塞一半冗余链路；二层广播域越大，MAC 表越大、收敛越慢；虚拟机迁移要求前后在同一 VLAN，跨机房很难。

2000 年代末，多家厂商开始推动「把二层帧封装进 IP 网络」。2014 年 **RFC 7348** 定义 **VXLAN**（RFC = Request for Comments，互联网标准文档；由 IETF，Internet Engineering Task Force，互联网工程任务组发布）：用 UDP 封装、24 位 VNI、每台主机或交换机作为 VTEP，VNI 数量约为 VLAN 的 4096 倍。2015 年的 RFC 7432 定义原本面向 MPLS（Multiprotocol Label Switching，多协议标签交换）VPN（Virtual Private Network，虚拟专用网）的 **EVPN**，2018 年的 RFC 8365 给出用 BGP EVPN 构建 VXLAN 网络的框架。EVPN 把 MAC/IP 和前缀编码成 BGP 路由（EVPN NLRI，Network Layer Reachability Information，网络层可达性信息），复用 MPLS VPN 中成熟的 RD（Route Distinguisher，路由区分符）与 RT（Route Target，路由目标），解决了传统 VXLAN 只有数据面、MAC 靠泛洪学习的问题。

## 2. 术语逐个讲

按「架构与封装 → 桥域与转发 → EVPN 与控制面」三组记，每组四个词。

### 2.1 架构与封装

:::term VXLAN | Virtual eXtensible Local Area Network（虚拟可扩展局域网）
把二层以太帧封装在 UDP/IP 里、在三层 IP 网络上构建二层虚拟网络的技术，标准是 RFC 7348。它在原始以太帧外增加 8 字节 VXLAN 头、8 字节 UDP 头、20 字节 IPv4（Internet Protocol version 4，互联网协议第 4 版）头和 14 字节外层以太头，共 50 字节；24 位 VNI 最多标识约 1677 万个二层网络。
:::

:::term VTEP | VXLAN Tunnel End Point（VXLAN 隧道端点）
VXLAN 的出入口：负责封装（加 VXLAN 头、UDP 头、外层 IP 头）和解封装。它通常运行在 Leaf 交换机（硬件 VTEP）或服务器 vSwitch（virtual switch，虚拟交换机，软件 VTEP）上，用底层 IP 地址（常取 LoopBack 环回接口地址）标识自己；VTEP 之间用「源 IP + 目的 IP + VNI」标识无状态隧道。
:::

:::term VNI | VXLAN Network Identifier（VXLAN 网络标识）
VXLAN 头里 24 位的标识，用来区分不同租户的二层网络，最多约 1677 万个（2^24）。每个 VNI 在本地对应一个二层广播域（华为 CloudEngine 上对应一个 BD，Bridge Domain，桥域）；同 VNI 内主机二层互通，不同 VNI 二层隔离。VNI 只在本地有效，两端 VTEP 各自把 VNI 映射到本地的 BD 和 VLAN。
:::

:::term Underlay / Overlay | Underlay Network / Overlay Network（底层网络 / 叠加网络）
Underlay 是 Spine-Leaf 的物理 IP 网络，跑 OSPF（Open Shortest Path First，开放最短路径优先）、IS-IS（Intermediate System to Intermediate System，中间系统到中间系统）或 eBGP（External BGP，外部边界网关协议），把 VTEP 之间的 IP 包送到；Overlay 是建在其上的虚拟网络（VXLAN 隧道和租户的二层/三层网络）。Underlay 只关心 VTEP 间 IP 可达与等价多路径，Overlay 关心租户二层域和路由；Spine 不感知 VNI 和租户 MAC。
:::

### 2.2 桥域与转发

:::term BD | Bridge Domain（桥域）
华为 CloudEngine 交换机上承载 VXLAN 二层广播域的容器，一个 BD 绑定一个 VNI，并可绑定一个或多个 VLAN。二层子接口用 `encapsulation dot1q vid 10` 匹配 VLAN 10 标签，再用 `bridge-domain 10` 送入 BD 10。三层网关在 BD 上创建 Vbdif（Virtual Bridge Domain Interface，虚拟桥域接口），相当于传统 VLAN 的 VLANIF（VLAN Interface，VLAN 接口）。
:::

:::term FDB | Forwarding Database（转发数据库）
即 MAC 地址表，记录「MAC 地址 → 本地接口或远端 VTEP」的映射。VTEP 转发时先查 FDB：本地条目从接入端口送出，远端条目封装进 VXLAN 隧道从 NVE（Network Virtualization Edge，网络虚拟化边缘）接口发出，查不到按 BUM 处理。传统 VXLAN 的远端 FDB 靠泛洪学习，EVPN 下可由 Type 2 路由写入。
:::

:::term BUM | Broadcast, Unknown Unicast, Multicast（广播、未知单播、组播）
二层网络中需要泛洪的三类流量。VXLAN 里若仍靠数据面泛洪，要么用组播复制，要么用头端复制（Ingress Replication，入口 VTEP 把报文分别单播复制给同 VNI 的其他 VTEP）。EVPN 用 Type 3 路由发现同 VNI 的 VTEP 形成头端复制列表，配合 Type 2 同步 MAC，未知单播基本消失。
:::

:::term Flood-and-Learn | Flood and Learn（泛洪学习）
传统 VXLAN 的控制面方式：没有协议同步 MAC，VTEP 收到未知单播或广播就泛洪到同 VNI 的其他 VTEP，同时从源 MAC 学习「这个 MAC 在哪个 VTEP 后面」。它配置简单、不依赖 BGP，但泛洪随租户规模增长、收敛慢，虚拟机迁移后要等流量触发才能更新，因此大规模数据中心改用 EVPN。
:::

### 2.3 EVPN 与控制面

:::term EVPN | Ethernet VPN（以太网 VPN）
用 BGP 作控制面分发二层和三层可达性信息的 VPN 技术，原为 MPLS 网络设计（RFC 7432），后被用作 VXLAN 的控制面。它把「MAC 在哪」「哪台 VTEP 属于哪个 VNI」「哪个网段在哪台 VTEP 后面」编码成几种 BGP 路由类型，经 MP-BGP 在 Leaf 间同步，取代数据面泛洪学习。EVPN 本身不定义数据面，数据面仍是 VXLAN。
:::

:::term MP-BGP | Multiprotocol Border Gateway Protocol（多协议边界网关协议）
BGP 的多协议扩展，让 BGP 携带 IPv4/IPv6（Internet Protocol version 6，互联网协议第 6 版）单播之外的路由，EVPN 使用其中的 `l2vpn-family evpn` 地址族。Leaf 与 Spine 建 BGP 邻居，Spine 作为 RR（Route Reflector，路由反射器）把 Leaf 的 EVPN 路由反射给其他 Leaf，避免全互联。RR 不承载业务，CE（CloudEngine，云引擎）上要执行 `undo policy vpn-target` 关闭 RT 过滤才能反射所有路由。
:::

:::term EVPN Route Type | Ethernet VPN Route Type（EVPN 路由类型）
EVPN 用五种路由类型（Route Type 1～5）表达可达性：Type 1（Ethernet Auto-Discovery，以太网自动发现，A-D）用于多归 ES（Ethernet Segment，以太段）快速收敛与别名；Type 2（MAC/IP Advertisement，MAC/IP 通告）通告 MAC 和可选 IP，是二层转发与 ARP 抑制核心；Type 3（Inclusive Multicast Ethernet Tag，包含组播以太标签，IMET）通告同 VNI 的 VTEP，用于 BUM 头端复制；Type 4（Ethernet Segment，以太段路由）选举 DF（Designated Forwarder，指定转发者）；Type 5（IP Prefix，IP 前缀路由）通告跨子网三层前缀。
:::

:::term ES / ESI | Ethernet Segment / Ethernet Segment Identifier（以太段 / 以太段标识）
服务器或下层设备经多条链路同时接入多台 Leaf 时，这些链路和 Leaf 集合构成一个以太段（ES），用 ESI 唯一标识。EVPN 用 Type 4 在成员 Leaf 间选举 DF，决定谁向该 ES 泛洪 BUM，避免重复转发；Type 1 用于故障时快速收敛和别名负载分担。单归接口 ESI 填 0。
:::

## 3. 核心机制一：VXLAN 封装与二层互通

### 3.1 从外到内拆一个 VXLAN 报文

```
+------------+ 外层以太头 14 字节：目的/源 MAC + EtherType 0x0800
+------------+ 外层 IP 头 20 字节：源/目的 IP 是两端 VTEP，含 TTL
+------------+ UDP 头 8 字节：源端口取内层流哈希，目的端口 4789
+------------+ VXLAN 头 8 字节：Flags 8 位 + 保留 24 位 + VNI 24 位 + 保留 8 位
+------------+ 原始以太帧：内层源/目的 MAC、内层 IP 头与载荷
```

| 部分 | 字节 | 关键字段与作用 |
|---|---|---|
| 外层以太头 | 14 | 源/目的 MAC、EtherType 0x0800；在 Underlay 每跳重写 |
| 外层 IP 头 | 20 | 源 IP 是本端 VTEP、目的 IP 是对端 VTEP，带 TTL（Time To Live，生存时间）；Underlay 路由与 ECMP 的依据 |
| UDP 头 | 8 | 目的端口 4789 标识 VXLAN；源端口由内层流哈希生成，为 ECMP 提供流熵 |
| VXLAN 头 | 8 | Flags（I 位为 1）、保留 24 位、VNI 24 位、保留 8 位；接收端校验 VNI |
| 原始以太帧 | 变长 | 虚拟机要发的帧，VTEP 不修改内层内容 |

- **8 字节 VXLAN 头**里 VNI 占 24 位，范围 0～16777215，最多约 1677 万个二层网络。
- **封装开销 50 字节**：内层以太头 14 + VXLAN 头 8 + UDP 头 8 + 外层 IP 头 20，外层以太头不计入 IP 的 MTU（Maximum Transmission Unit，最大传输单元）。内层 1500 字节 IP 包封装后外层 IP 包长 1550 字节，所以 Underlay 路径 IP MTU 至少调到 1550，工程上常开到 1600 或更大的巨型帧；外层若用 IPv6，开销为 70 字节。
- **UDP 目的端口固定 4789**，源端口由 VTEP 按内层流哈希选取。两台 VTEP 间外层 IP 只有一对，如果 ECMP 只看 IP，所有租户流量会挤在一条 Spine 链路上；变化的 UDP 源端口让不同内层流落到不同等价路径。
- **隧道是无状态的**：收到报文后检查外层目的 IP、UDP 端口 4789、VNI 在本机存在且 Up，任一不满足即丢弃；不满足时优先查 Nve 源地址与 VNI 配置。

### 3.2 同 VNI 内的二层互通

VM1（MAC-A，10.1.10.1）在 Leaf1，VM2（MAC-B，10.1.10.2）在 Leaf2，同属 VNI 10000：

1. VM1 不知道 VM2 的 MAC，先发 ARP 请求（广播，BUM）；Leaf1 在接入子接口收到帧，按 BD 10 找到 VNI 10000；
2. Leaf1 查 BD 10 的 FDB，广播或未知单播都按 BUM 处理；
3. Leaf1 按 Type 3 学到的头端复制列表复制给远端 VTEP。给 Leaf2 的一份：外层源 IP 10.255.0.1、目的 IP 10.255.0.2、UDP 目的端口 4789、VNI 10000，内层是 VM1 原始以太帧；
4. Underlay 的 Spine 只按外层 IP 做 ECMP 转发，不知道 VNI 和虚拟机 MAC；
5. Leaf2 检查 UDP 端口和 VNI，确认 VNI 10000 对应 BD 10 后解封装；
6. Leaf2 查内层目的 MAC，广播从 BD 10 的本地端口泛洪；同时从源 MAC 学到「MAC-A 在 VTEP 10.255.0.1 后面」，EVPN 下触发 Type 2 通告；
7. VM2 的 ARP 应答单播返回：Leaf2 查 FDB 发现 MAC-A 在远端，封装成单播 VXLAN 发回 Leaf1；后续单播都走隧道，不再泛洪。

第一次通信必然伴随 ARP 泛洪。EVPN 的 Type 2 若同时携带 MAC 和 IP，VTEP 可提前保存远端 IP-MAC 关系并在本地主机发 ARP 时代答，这就是 **ARP 抑制**，能减少 BUM 泛洪。

### 3.3 VXLAN 与 VLAN 的对比

| 对比项 | VLAN | VXLAN |
|---|---|---|
| 标识与规模 | 12 位 VID，约 4094 个 | 24 位 VNI，约 1677 万个 |
| 承载网络 | 二层，依赖 STP 防环 | 三层 IP 网络（UDP 封装），Underlay 用路由多路径 |
| 扩展范围 | 逐跳 Trunk 放行，大二层受限 | VTEP 间 IP 可达即可跨机房/楼层 |
| 环路与多路径 | STP 阻塞冗余链路 | Underlay 路由 ECMP 分担 |
| 网关 | VLANIF，通常集中式 | 集中式网关或分布式网关（每台 Leaf 都是网关） |
| MAC 学习 | 数据面泛洪学习 | 传统 VXLAN 泛洪学习；EVPN 控制面同步 |

### 3.4 BUM 的三种复制思路

| 方式 | 工作方式 | 优点 | 限制 |
|---|---|---|---|
| 组播复制 | Underlay 按 VNI 分配组播组，VTEP 加入组，BUM 发到组播组 | 源 VTEP 只复制一份 | Underlay 要支持 PIM（Protocol Independent Multicast，协议无关组播），运维复杂 |
| 头端复制 | 源 VTEP 把 BUM 逐一单播复制给同 VNI 的其他 VTEP | Underlay 只需 IP 路由 | 源 VTEP 维护复制列表并承担复制开销 |
| EVPN 加头端复制 | Type 3 自动学习 VTEP 列表，`head-end peer-list protocol bgp` 生成复制列表 | VTEP 增减自动更新，可配合 Type 2 抑制 ARP | 依赖 BGP EVPN 控制面，邻居、RT、RR 反射要正确 |

## 4. 核心机制二：EVPN 五种路由与 Type 2/3/5

EVPN 把二层可达性也做成 BGP 路由，在 Leaf 间通过 `l2vpn-family evpn` 地址族交换。NLRI 带 RD、ESI、Ethernet Tag（VXLAN 场景通常对应 BD/VNI）和 MAC/IP 等字段，路径属性带 RT 控制导入导出。它和 Day 24 的 MPLS VPN 结构几乎一样：MPLS VPN 传 IPv4/IPv6 前缀，EVPN 传 MAC/IP 和 IP 前缀。

| 类型 | 名称 | 关键字段 | 用途 |
|---|---|---|---|
| Type 1 | Ethernet Auto-Discovery（A-D，以太网自动发现） | RD、ESI、Ethernet Tag | 多归 ES 快速收敛、别名负载分担；故障时快速撤销路由 |
| Type 2 | MAC/IP Advertisement（MAC/IP 通告） | RD、ESI、Ethernet Tag、48 位 MAC、可选 IP | 通告「某 MAC/IP 在哪台 VTEP 后面」；二层转发、ARP 抑制、主机路由的基础 |
| Type 3 | Inclusive Multicast Ethernet Tag（IMET，包含组播以太标签） | RD、Ethernet Tag（VNI/BD）、源 VTEP IP | 通告本 VTEP 属于哪个 VNI，建立 BUM 头端复制列表 |
| Type 4 | Ethernet Segment（以太段） | RD、ESI、源 IP | 多归场景选举 DF，避免同一 ES 上多台 Leaf 重复泛洪 |
| Type 5 | IP Prefix（IP 前缀） | RD、ESI、Ethernet Tag（Layer 3 VNI，三层 VNI）、前缀与掩码、网关 IP | 通告三层前缀，用于跨子网转发（分布式网关路由） |

### 4.1 Type 2：MAC/IP 通告

Type 2 携带 48 位 MAC，可选携带 32 位 IPv4 或 128 位 IPv6，并带 RD、ESI、Ethernet Tag（标识 BD/VNI）和 RT，下一跳是发布它的 VTEP：

- **MAC 可达性**：Leaf1 学到 VM1 的 MAC 后发布 Type 2，Leaf2 收到后生成「MAC-A → 下一跳 VTEP1」的远端表项，单播直接封装。
- **ARP 抑制**：Type 2 带 IP 时，Leaf2 知道「10.1.10.1 对应 MAC-A 且在 VTEP1 后面」，可代答本地 VM 的 ARP 请求，不必头端复制。
- **虚拟机迁移**：VM 从 Leaf1 迁到 Leaf2，Leaf2 重发 Type 2 并携带 MAC 移动扩展团体属性（序号更大者优先），其他 Leaf 把下一跳改到 Leaf2，收敛快于泛洪学习。
- **主机路由**：分布式网关可按 Type 2 发布 /32 主机路由，也可用 Type 5 发布网段路由；前者粒度细，后者表项少。

### 4.2 Type 3：谁和我同一个 VNI

Type 3 按 BD/VNI 逐条发布，携带 RD、Ethernet Tag（对应 VNI/BD）、源 VTEP IP 和 RT。Leaf 把它发给 RR，RR 反射给其他 Leaf；接收方用 Import RT 匹配，并把以太网标签相同的 VTEP 加入该 VNI 的头端复制列表。CE 上 Nve1 的 `vni 10000 head-end peer-list protocol bgp` 就是根据 Type 3 自动生成 peer list。若 RT 不匹配或 RR 过滤了 Type 3，peer list 里没有对端，ARP 请求和未知单播送不到对端，表现为同网段 ping 不通。

### 4.3 Type 5：跨子网的 IP 前缀

Type 5 携带 IP 前缀和掩码（如 10.1.20.0/24）、网关 IP、RD、ESI（单归通常为 0）、Ethernet Tag（对应 L3 VNI，Layer 3 VNI）以及 RT，下一跳是发布该前缀的 VTEP。Leaf1 在租户 VRF（Virtual Routing and Forwarding，虚拟路由转发）里配置子网 10.1.10.0/24 后可发布 Type 5；Leaf2 的 VRF 匹配 RT 后把前缀装进路由表。Type 5 不携带二层 MAC，不能替代 Type 2：Type 2 解决「某台主机在哪」，Type 5 解决「某个三层网段在哪台 Leaf 后面」。实际部署常同时使用两者：Type 2 带 IP 做 ARP 抑制与主机路由，Type 5 做网段路由。

### 4.4 RD、RT 与 VRF：三者别混

- **RD（Route Distinguisher，路由区分符）**：8 字节，配在每个 BD 或 VRF 的 EVPN 实例下，常见格式为「AS（Autonomous System，自治系统）号:数字」，如 `65001:10010`。它让不同实例里可能相同的 MAC/IP 或前缀成为不同的 NLRI，避免 BGP 选路时互相覆盖；不决定路由被哪个 BD/VRF 接收，对端也不必配相同 RD。
- **RT（Route Target，路由目标）**：BGP 扩展团体属性，8 字节。发送端随路由携带 Export RT，接收端按 Import RT 匹配，匹配才导入对应 BD 或 VRF。RT 决定「谁接收路由」：同一 VNI 两端 BD 的 Export/Import RT 必须匹配，不同租户用不同 RT 隔离。
- **VRF（Virtual Routing and Forwarding，虚拟路由转发）**：设备本地的三层转发表实例，包含独立路由表和 FIB（Forwarding Information Base，转发信息库）。租户三层网关绑定 VRF 并关联 L3 VNI；VRF 负责三层隔离与转发，不做 VXLAN 封装，也不生成 BGP 路由，需要 EVPN 路由按 RT 导入后才有表项。

| 对比项 | RD（Route Distinguisher） | RT（Route Target） | VRF（Virtual Routing and Forwarding） |
|---|---|---|---|
| 本质 | 8 字节 BGP 路由标识前缀 | 8 字节 BGP 扩展团体属性 | 本地三层转发表实例 |
| 作用 | 让相同 MAC/IP 或前缀在 BGP 中唯一 | 控制路由导入哪些 BD/VRF | 租户三层隔离与网关 |
| 配置位置 | BD 或 VRF 的 EVPN 实例 | 同上，分 Export 与 Import | 全局创建，绑定 Vbdif 与 L3 VNI |
| 常见误解 | 以为 RD 决定租户隔离 | 以为 RT 就是 VNI | 以为 VRF 会做 VXLAN 封装 |

映射：VNI 标识数据面网络；BD 是本地二层广播域，绑定 VNI、VLAN 和 Vbdif；RT 控制导入导出；RD 保证唯一；VRF 是本地三层转发表。

### 4.5 分布式网关下的三层互通

VM1（VNI 10000，10.1.10.0/24）在 Leaf1，VM3（VNI 20000，10.1.20.0/24）在 Leaf2，同属租户 VRF `vpn1`，L3 VNI 为 5000：

1. 每台 Leaf 为租户创建 VRF 和 Vbdif 网关接口（Leaf1 的 Vbdif10 为 10.1.10.254/24，Leaf2 的 Vbdif20 为 10.1.20.254/24），绑定 VRF 与 BD，并配置 L3 VNI 5000；
2. VM1 发往 10.1.20.1 的报文到达 Leaf1 网关，Leaf1 在 `vpn1` 路由表查到 10.1.20.0/24 在 Leaf2 后面（来自 Type 5 或 Type 2），完成三层转发；
3. Leaf1 把报文封装进 L3 VNI 5000 的 VXLAN 隧道发往 Leaf2 的 VTEP，Leaf2 解封装后在本地 VRF 查表送给 VM3，返回流量对称处理；
4. 跨子网流量在源 Leaf 完成三层转发，不绕集中网关，每台 Leaf 都是本地虚拟机的冗余网关。

分布式网关常配合 **IRB（Integrated Routing and Bridging，综合路由与桥接）**：非对称 IRB 由源 Leaf 路由后仍用目的子网的 L2 VNI（Layer 2 VNI，二层 VNI）封装，目的 Leaf 只做二层桥接；对称 IRB 路由后统一封装进 L3 VNI，目的 Leaf 解封装后在本地 VRF 再查表。后者所有 Leaf 结构一致、扩展性更好，是主流做法。

## 5. 核心机制三：Spine-Leaf、Underlay 与 EVPN 控制面

### 5.1 Spine-Leaf 物理架构与 Underlay

```
        Spine1            Spine2
       /      \          /      \
   Leaf1      Leaf2    Leaf3    Leaf4
     │          │        │        │
   Server     Server   Server   Server
```

Spine-Leaf 是一种 Clos 架构（多级交换网络结构）：Leaf 只连接服务器和 Spine，Spine 只连接 Leaf、不接服务器，每个 Leaf 上联所有 Spine。任意两台服务器最多经过「Leaf—Spine—Leaf」三跳，不跑 STP；有两台 Spine 时每个 Leaf 有两条等价上联，Underlay 用 ECMP 按流分担；扩容靠增加 Spine 或 Leaf。

- **Underlay**：Spine 与 Leaf 的三层互联，跑 OSPF、IS-IS 或 eBGP，把每台 Leaf 的 LoopBack /32 通告出去，保证 VTEP 之间 IP 可达且有多条 ECMP 路径；不跑 VXLAN，只做 IP 转发。
- **Overlay**：Leaf 间建立 BGP EVPN 邻居，在 `l2vpn-family evpn` 下交换 Type 1～5 路由，VTEP 地址取 Leaf 的 LoopBack；Leaf 与 Spine 建 iBGP（Internal BGP，内部边界网关协议）邻居，由 Spine 作 RR 反射路由。
- **服务器接入**：服务器可双归两台 Leaf，用 LACP（Link Aggregation Control Protocol，链路聚合控制协议）聚合链路，或用 EVPN 多归（ESI）实现主主转发。

### 5.2 Overlay 控制面：BGP EVPN 与 RR 的配合

若每两台 Leaf 都建 iBGP 邻居，n 台 Leaf 需要 n(n-1)/2 条会话，配置量随规模爆炸。做法是 Leaf 只和 Spine 建邻居，由 Spine 作 RR 反射路由：

1. Leaf1、Leaf2 与 RR 建立 BGP EVPN 邻居，状态到 Established；
2. 每台 Leaf 为本地每个 BD 发布 Type 3（带 VNI、VTEP 地址和 RT），RR 反射后双方把对端 VTEP 加入该 VNI 的头端复制列表；
3. 本地虚拟机发流量后，Leaf 学到 MAC/IP 并发布 Type 2，RR 反射后对端学到远端 MAC/IP，可用于转发和 ARP 抑制；
4. 配了 VRF 和 L3 VNI 的网关为本地子网发布 Type 5，RR 反射后对端把前缀导入自己的 VRF 路由表。

最容易踩的坑在 RR 上：华为 CE 的 BGP EVPN 地址族默认启用 `policy vpn-target`，收到路由时只接收本地存在匹配 Import RT 的路由。RR 通常没有业务 BD 或 VRF，也就没有对应 Import RT，不关闭过滤会把路由全部丢掉、无法反射。因此纯 RR 上要执行 `undo policy vpn-target`，并为每个 Leaf 配 `reflect-client`；Leaf 侧保留 `policy vpn-target` 实现租户隔离。

### 5.3 CE12800 配置框架与版本差异

CE12800 使用 VRP8（Versatile Routing Platform 8，通用路由平台第 8 版）风格的命令，和 eNSP 中常见的 AR（Access Router，接入路由器）设备（VRP5 风格）差别很大。单台 Leaf 的最小框架如下，参数以设备版本为准：

```
system-view
evpn-overlay enable
bridge-domain 10
 vxlan vni 10000
 evpn
  route-distinguisher 65001:10010
  vpn-target 65001:10010 export-extcommunity
  vpn-target 65001:10010 import-extcommunity
 quit
quit
interface Nve1
 source 10.255.0.1
 vni 10000 head-end peer-list protocol bgp
quit
bgp 65001
 router-id 10.255.0.1
 peer 10.255.0.254 as-number 65001
 l2vpn-family evpn
  policy vpn-target
  peer 10.255.0.254 enable
 quit
quit
commit
```

- `evpn-overlay enable`：CE 全局前置开关，不开则 `l2vpn-family evpn` 不被识别。
- `bridge-domain 10` 创建 BD 10，`vxlan vni 10000` 把 BD 绑定到 VNI 10000；`evpn` 进入该 BD 的 EVPN 实例视图配 RD 与 Export/Import RT。BD 号本地有效，两端 BD 号可不同，但同一二层域两端 VNI 必须相同。
- `interface Nve1` 是 VTEP 的 NVE 接口；`source` 指定 VTEP 源 IP（通常为 LoopBack0，必须 Underlay 可达）；`vni ... head-end peer-list protocol bgp` 表示头端复制列表由 Type 3 自动生成。
- `l2vpn-family evpn` 在 BGP 视图下而非 `ipv4-family` 下；`policy vpn-target` 开启 RT 过滤，`peer enable` 激活邻居；RR 上换成 `undo policy vpn-target` 并加 `reflect-client`。
- `commit` 用于两阶段配置：修改先进候选配置，提交后才生效。若进入 `system-view immediately`，每条命令触发一次业务重建，容易报 `The system is busy in building service configurations`；排错时建议留在两阶段模式，改完一批 `commit` 一次。

| 差异点 | CE12800（VRP8） | AR 路由器（VRP5，eNSP 常见） |
|---|---|---|
| EVPN 全局开关 | 必须先 `evpn-overlay enable` | 通常不支持 EVPN |
| BGP 地址族 | `l2vpn-family evpn` | 不支持或命令不同 |
| 接口状态 | 物理口默认 shutdown；默认二层，配 IP 前 `undo portswitch`，建二层子接口前主接口保持 `portswitch` | 默认 Up，三层口直接配 IP |
| 配置生效 | 两阶段提交，批量 `commit` | 逐条立即生效 |
| RR 与显示 | RR 需 `undo policy vpn-target` 加 `reflect-client`；`display bgp evpn all routing-table` 不能省 `all` | 无对应 EVPN 场景 |

## 6. 核心机制四：集中式与分布式网关，以及排错方法

### 6.1 集中式网关

集中式网关把三层网关放在核心交换机或一对专用网关 Leaf 上，Leaf 只做二层 VTEP。所有租户的网关接口、ARP 表和路由都集中在网关设备；跨子网流量先从源 Leaf 封装 VXLAN 送到集中网关，路由后再封装送到目的 Leaf：

```
VM1（Leaf1 下） → Leaf1 → VXLAN → 集中网关（路由） → VXLAN → Leaf2 → VM2
```

优点是结构简单，三层策略、防火墙和网关冗余集中，常用 VRRP（Virtual Router Redundancy Protocol，虚拟路由器冗余协议）或双机保证可靠，适合规模不大、跨子网流量少的场景。缺点是路径次优，东西向流量绕行核心；网关的 ARP 表、MAC 表和路由表随虚拟机数量膨胀，扩展受限，单台网关故障影响面大。

### 6.2 分布式网关

分布式网关让每台 Leaf 都充当自己下挂虚拟机的网关：每台 Leaf 都有租户 VRF、Vbdif 网关接口和 L3 VNI，跨子网流量在源 Leaf 完成三层转发，经 L3 VNI 隧道直接送到目的 Leaf：

```
VM1（Leaf1 下） → Leaf1（查 VRF 路由、三层转发、封装 L3 VNI） → VXLAN → Leaf2 → VM2
```

每台 Leaf 都是网关，虚拟机在同租户内迁到另一台 Leaf 后网关配置不用改；转发路径短，ARP 表和路由表分布到各 Leaf，随 Leaf 数量横向扩展。代价是需统一规划 VNI、RD、RT、VRF 和 L3 VNI，控制面依赖 Type 2/5 同步路由，排错更复杂。

| 对比项 | 集中式网关 | 分布式网关 |
|---|---|---|
| 网关位置 | 核心或专用网关 Leaf，通常一对 | 每台 Leaf 都是网关 |
| 跨子网路径 | VM→Leaf→集中网关→Leaf→VM，绕行核心 | VM→源 Leaf→目的 Leaf→VM，路径短 |
| 扩展性 | 网关表项和带宽集中，受限 | 随 Leaf 数量横向扩展 |
| 网关冗余 | 依赖 VRRP/双机 | 每台 Leaf 都是网关，天然冗余 |
| 控制面要求 | 二层 VNI 延伸到集中网关 | 每台 Leaf 需要 VRF、L3 VNI，同步 Type 2/5 路由 |
| 适用场景 | 小规模、跨子网流量少、策略集中 | 中大型数据中心、东西向流量大、多租户 |

实际数据中心常组合使用：东西向流量用分布式网关，南北向出口和安全服务通过边界 Leaf 或防火墙 VRF 引流。

### 6.3 排错：从 Underlay 到 Overlay 逐层排查

| 现象 | 常见原因 | 检查与处理 |
|---|---|---|
| VTEP LoopBack 不通 | 链路 down、未 `undo shutdown`/`undo portswitch`、OSPF 未建立 | `display ospf peer brief`、`display ip routing-table` |
| `l2vpn-family evpn` 敲不进去 | 未执行 `evpn-overlay enable` 或未提交 | 补 `evpn-overlay enable` 并 `commit` |
| EVPN 邻居不是 Established | AS、Router-ID（路由器标识）、邻居地址或底层路由不对 | `display bgp evpn peer`，核对 AS 与 `peer enable` |
| 收不到对端 Type 3/Type 2 | RR 未配 `reflect-client`、未 `undo policy vpn-target` 或 RT 不匹配 | 执行 `display bgp evpn all routing-table`，核对 RD/RT |
| 有 Type 3 但 peer list 为空 | Nve1 未配 `source` 或 `head-end peer-list protocol bgp`，两端 VNI 不一致 | `display vxlan vni`，核对源地址与 VNI |
| 本地 MAC 学不到 | 子接口未 `mode l2`、`dot1q vid` 与 VLAN 不一致、BD 未绑定、主接口未 `portswitch` | `display mac-address`、`display bridge-domain` |
| 跨 VNI 三层不通 | VRF/Vbdif 未绑定、L3 VNI 或 RT 不一致、路由未导入 | 核对 `display ip routing-table vpn-instance vpn1` 与 Type 5 路由 |
| 小包通、大包不通 | 封装后超出 Underlay MTU | Underlay 路径 IP MTU 调到 1550 以上，检查巨型帧 |
| CE12800 ping 不通且无 UDP 4789 | eNSP 数据面未实现 VXLAN 封装 | 控制面正常时按第 7.8 节判定 |

## 7. 实验：CE12800 控制面验证与数据面观察

本实验在 eNSP 中选 CE12800 交换机（后文简称 CE1、CE2、CE3），命令以版本为准。目标是完成 Underlay、BGP EVPN 和双 VNI 的控制面配置，验证 Type 3/Type 2 路由、VNI 状态与头端复制列表，并观察 eNSP 数据面限制。拓扑为 3 台 CE12800（CE1 为 Leaf1，CE2 为 Spine 兼 RR，CE3 为 Leaf2）、2 台接入交换机和 4 台 PC；PC1、PC3 属 VLAN 10/VNI 10000，PC2、PC4 属 VLAN 20/VNI 20000，四台 PC 都在 `10.1.10.0/24`，用「同网段、不同 VNI」验证二层隔离。

### 7.1 拓扑与地址规划

```
PC1 10.1.10.1/24  PC2 10.1.10.2/24      PC3 10.1.10.3/24  PC4 10.1.10.4/24
     VLAN 10           VLAN 20                VLAN 10           VLAN 20
        \                 /                      \                 /
         接入交换机 S1                            接入交换机 S2
              │                                       │
        GE1/0/0（二层）                         GE1/0/1（二层）
         CE1（Leaf1，VTEP 10.255.0.1）       CE3（Leaf2，VTEP 10.255.0.2）
              GE1/0/1 ──────── CE2（Spine+RR，10.255.0.254） ──────── GE1/0/0
                          GE1/0/0 10.0.12.2      GE1/0/1 10.0.23.1
```

GE 为 GigabitEthernet（千兆以太网）接口简写。

| 设备 | 角色 | 接口 | IP 地址/掩码 | 连接 |
|---|---|---|---|---|
| CE1 | Leaf1 / VTEP | LoopBack0 | 10.255.0.1/32 | VTEP 源、Router-ID |
| CE1 | Leaf1 / VTEP | GE1/0/1 | 10.0.12.1/30 | 连 CE2（Underlay） |
| CE1 | Leaf1 / VTEP | GE1/0/0 | 二层接口 | 连 S1 |
| CE2 | Spine / RR | LoopBack0 | 10.255.0.254/32 | RR 源、Router-ID |
| CE2 | Spine / RR | GE1/0/0 | 10.0.12.2/30 | 连 CE1 |
| CE2 | Spine / RR | GE1/0/1 | 10.0.23.1/30 | 连 CE3 |
| CE3 | Leaf2 / VTEP | LoopBack0 | 10.255.0.2/32 | VTEP 源、Router-ID |
| CE3 | Leaf2 / VTEP | GE1/0/0 | 10.0.23.2/30 | 连 CE2（Underlay） |
| CE3 | Leaf2 / VTEP | GE1/0/1 | 二层接口 | 连 S2 |
| PC1 | 租户 A | — | 10.1.10.1/24 | S1 的 VLAN 10 |
| PC2 | 租户 B | — | 10.1.10.2/24 | S1 的 VLAN 20 |
| PC3 | 租户 A | — | 10.1.10.3/24 | S2 的 VLAN 10 |
| PC4 | 租户 B | — | 10.1.10.4/24 | S2 的 VLAN 20 |

| 业务 | VLAN | BD | VNI | RD | Export/Import RT | 网段 |
|---|---|---|---|---|---|---|
| 租户 A | 10 | 10 | 10000 | 65001:10010 | 65001:10010 | 10.1.10.0/24 |
| 租户 B | 20 | 20 | 20000 | 65001:10020 | 65001:10020 | 10.1.10.0/24 |

四台 PC 同网段用于验证不同 VNI 网段重叠也隔离。只验证二层控制面，不配 VRF 和三层网关，同网段互 ping 不走网关；BGP 用私有 AS 65001。

### 7.2 命令对照表

| 命令 | 视图 | 作用 |
|---|---|---|
| `evpn-overlay enable` | 系统视图 | 全局开启 EVPN Overlay，CE 前置开关 |
| `bridge-domain 10` | 系统视图 / 子接口视图 | 创建 BD 10 / 将子接口绑定到 BD 10 |
| `vxlan vni 10000` | BD 视图 | BD 10 绑定 VNI 10000 |
| `evpn` | BD 视图 | 进入 BD 的 EVPN 实例视图 |
| `route-distinguisher 65001:10010` | BD-EVPN 视图 | 配置 RD |
| `vpn-target 65001:10010 export-extcommunity` / `import-extcommunity` | BD-EVPN 视图 | 配置 Export / Import RT |
| `interface Nve1` / `source 10.255.0.1` | Nve1 视图 | 进入 NVE 接口并指定 VTEP 源 IP |
| `vni 10000 head-end peer-list protocol bgp` | Nve1 视图 | 通过 BGP EVPN 学习该 VNI 的头端复制列表 |
| `interface GE1/0/0.10 mode l2` | 系统视图 | 创建二层子接口 |
| `encapsulation dot1q vid 10` | 子接口视图 | 匹配 VLAN 10 标签 |
| `undo portswitch` / `portswitch`、`undo shutdown` | 接口视图 | 切换三层 / 二层模式、开启接口（CE 物理口默认关闭） |
| `l2vpn-family evpn` | BGP 视图 | 进入 EVPN 地址族 |
| `policy vpn-target` / `undo policy vpn-target` | BGP-EVPN 视图 | 开启 / 关闭 RT 过滤（RR 关闭） |
| `peer 10.255.0.1 reflect-client` | BGP-EVPN 视图 | 把邻居设为 RR 客户端 |
| `commit` | 配置视图 | 两阶段模式提交配置 |
| `display bgp evpn peer` / `display bgp evpn all routing-table` | 用户视图 | 查看 EVPN 邻居 / 路由（路由命令必须带 `all`） |
| `display vxlan vni` / `display vxlan tunnel` | 用户视图 | 查看 VNI 状态、Peer List 与隧道 |
| `display mac-address` / `display bridge-domain` | 用户视图 | 查看 MAC 表与 BD |

### 7.3 第 1 步：Underlay（OSPF）

**CE1：**

```
system-view
sysname CE1
evpn-overlay enable
interface LoopBack0
 ip address 10.255.0.1 32
interface GE1/0/1
 undo shutdown
 undo portswitch
 ip address 10.0.12.1 30
ospf 1
 area 0
  network 10.0.12.0 0.0.0.3
  network 10.255.0.1 0.0.0.0
commit
```

**CE2：**

```
system-view
sysname CE2
evpn-overlay enable
interface LoopBack0
 ip address 10.255.0.254 32
interface GE1/0/0
 undo shutdown
 undo portswitch
 ip address 10.0.12.2 30
interface GE1/0/1
 undo shutdown
 undo portswitch
 ip address 10.0.23.1 30
ospf 1
 area 0
  network 10.0.12.0 0.0.0.3
  network 10.0.23.0 0.0.0.3
  network 10.255.0.254 0.0.0.0
commit
```

**CE3：**

```
system-view
sysname CE3
evpn-overlay enable
interface LoopBack0
 ip address 10.255.0.2 32
interface GE1/0/0
 undo shutdown
 undo portswitch
 ip address 10.0.23.2 30
ospf 1
 area 0
  network 10.0.23.0 0.0.0.3
  network 10.255.0.2 0.0.0.0
commit
```

CE 物理接口默认二层且关闭，先 `undo shutdown`、`undo portswitch` 再配 IP；`network` 反掩码 `0.0.0.3` 匹配 /30 互联链路，`0.0.0.0` 匹配 /32 LoopBack。验证：

```
display ospf peer brief
display ip routing-table
ping -a 10.255.0.1 10.255.0.2
ping -a 10.255.0.1 10.255.0.254
```

邻居应为 `Full`，路由表里有其他设备的 /32 LoopBack，带源 ping 应通；起不来时先查接口是否 `undo shutdown`、忘了 `undo portswitch`、`network` 反掩码写错。

### 7.4 第 2 步：BD、EVPN 实例、Nve1 与二层子接口

**CE1：**

```
system-view
bridge-domain 10
 vxlan vni 10000
 evpn
  route-distinguisher 65001:10010
  vpn-target 65001:10010 export-extcommunity
  vpn-target 65001:10010 import-extcommunity
 quit
quit
bridge-domain 20
 vxlan vni 20000
 evpn
  route-distinguisher 65001:10020
  vpn-target 65001:10020 export-extcommunity
  vpn-target 65001:10020 import-extcommunity
 quit
quit
interface Nve1
 source 10.255.0.1
 vni 10000 head-end peer-list protocol bgp
 vni 20000 head-end peer-list protocol bgp
quit
interface GE1/0/0
 undo shutdown
 portswitch
interface GE1/0/0.10 mode l2
 undo shutdown
 encapsulation dot1q vid 10
 bridge-domain 10
quit
interface GE1/0/0.20 mode l2
 undo shutdown
 encapsulation dot1q vid 20
 bridge-domain 20
quit
commit
```

**CE3：**

```
system-view
bridge-domain 10
 vxlan vni 10000
 evpn
  route-distinguisher 65001:10010
  vpn-target 65001:10010 export-extcommunity
  vpn-target 65001:10010 import-extcommunity
 quit
quit
bridge-domain 20
 vxlan vni 20000
 evpn
  route-distinguisher 65001:10020
  vpn-target 65001:10020 export-extcommunity
  vpn-target 65001:10020 import-extcommunity
 quit
quit
interface Nve1
 source 10.255.0.2
 vni 10000 head-end peer-list protocol bgp
 vni 20000 head-end peer-list protocol bgp
quit
interface GE1/0/1
 undo shutdown
 portswitch
interface GE1/0/1.10 mode l2
 undo shutdown
 encapsulation dot1q vid 10
 bridge-domain 10
quit
interface GE1/0/1.20 mode l2
 undo shutdown
 encapsulation dot1q vid 20
 bridge-domain 20
quit
commit
```

两台 Leaf 各创建 BD 10、BD 20，绑定 VNI 10000、20000，并在 EVPN 实例里配 RD 与 Export/Import RT；两端同一 VNI 的 RT 必须匹配，否则 Type 3/Type 2 路由不会被导入。`Nve1` 的 `source` 填本机 LoopBack，`head-end peer-list protocol bgp` 让 NVE 按 Type 3 生成复制列表。接入侧主接口保持二层（`portswitch`），`.10`、`.20` 二层子接口按 `dot1q vid` 匹配标签并送入 BD；主接口若曾被 `undo portswitch`，建子接口会报 `Route Port` 或 `Main interface down`，切回 `portswitch` 即可。

### 7.5 第 3 步：BGP EVPN 邻居与 RR 反射

**CE1：**

```
system-view
bgp 65001
 router-id 10.255.0.1
 peer 10.255.0.254 as-number 65001
 l2vpn-family evpn
  policy vpn-target
  peer 10.255.0.254 enable
 quit
quit
commit
```

**CE3：**

```
system-view
bgp 65001
 router-id 10.255.0.2
 peer 10.255.0.254 as-number 65001
 l2vpn-family evpn
  policy vpn-target
  peer 10.255.0.254 enable
 quit
quit
commit
```

**CE2（RR）：**

```
system-view
bgp 65001
 router-id 10.255.0.254
 peer 10.255.0.1 as-number 65001
 peer 10.255.0.2 as-number 65001
 l2vpn-family evpn
  undo policy vpn-target
  peer 10.255.0.1 enable
  peer 10.255.0.1 reflect-client
  peer 10.255.0.2 enable
  peer 10.255.0.2 reflect-client
 quit
quit
commit
```

三台设备使用同一个私有 AS 65001，Router-ID 用各自 LoopBack，Leaf 只与 RR（10.255.0.254）建 iBGP 邻居。`l2vpn-family evpn` 在 BGP 视图下进入 EVPN 地址族；Leaf 上用 `policy vpn-target` 按 RT 过滤；RR 没有本地 BD，必须 `undo policy vpn-target` 关闭过滤，否则路由会被丢掉，并用 `reflect-client` 把两个 Leaf 标为客户端。

### 7.6 第 4 步：接入交换机与 PC

**S1（连接 CE1 的接入交换机）：**

```
system-view
sysname S1
vlan batch 10 20
interface GigabitEthernet0/0/1
 port link-type trunk
 port trunk allow-pass vlan 10 20
interface GigabitEthernet0/0/2
 port link-type access
 port default vlan 10
interface GigabitEthernet0/0/3
 port link-type access
 port default vlan 20
```

**S2（连接 CE3 的接入交换机）：**

```
system-view
sysname S2
vlan batch 10 20
interface GigabitEthernet0/0/1
 port link-type trunk
 port trunk allow-pass vlan 10 20
interface GigabitEthernet0/0/2
 port link-type access
 port default vlan 10
interface GigabitEthernet0/0/3
 port link-type access
 port default vlan 20
```

S1、S2 的上联口配 trunk 放行 VLAN 10、20，连 PC1、PC3 的接口划入 VLAN 10，连 PC2、PC4 的接口划入 VLAN 20。eNSP 中接口可能是 `GigabitEthernet0/0/x` 或 `Ethernet0/0/x`，按 `display interface brief` 替换，PC 地址见 7.1 节。

### 7.7 第 5 步：控制面验证

先让 PC1 执行 `ping 10.1.10.3`，ARP 请求会送到 CE1 并让其学到 PC1 的源 MAC，再检查：

| 检查项 | 命令 | 预期现象 |
|---|---|---|
| Underlay | `display ospf peer brief`、`display ip routing-table` | OSPF 邻居为 Full；各设备学到其他 LoopBack /32 |
| EVPN 邻居 | `display bgp evpn peer` | CE1、CE3 与 10.255.0.254 的邻居为 Established |
| EVPN 路由 | `display bgp evpn all routing-table` | 每台 Leaf 看到 VNI 10000 与 20000 的 Type 3（Inclusive Multicast，Ethernet Tag 对应 VNI，下一跳为对端 VTEP）；本地 MAC 学到后对端看到 Type 2（Mac-IP）路由 |
| VNI 与 Peer List | `display vxlan vni`、`display vxlan tunnel` | VNI 状态 Up；Peer List 自动出现对端 VTEP；隧道表项视版本和数据面支持 |
| 本地 MAC 与隔离 | `display mac-address`、核对路由 RT | CE1 在 BD 10 内学到 PC1 的 MAC；VNI 10000 只带 65001:10010、VNI 20000 只带 65001:10020 |

看表要点：Type 3 在 BD 和邻居建立后即发布；Type 2 依赖本地学到 MAC/IP，PC 没发报文时没有 Type 2 属正常。`all` 不能省。RR 上有路由而 Leaf 上没有时先查 Import RT 与对端 Export RT；RR 上也没有时查 `undo policy vpn-target` 与 `reflect-client`。

### 7.8 第 6 步：数据面观察与 eNSP 限制

在支持 VXLAN 数据面的设备上，预期 PC1 ping PC3、PC2 ping PC4 通，PC1 ping PC2 与 PC4 不通——同网段不同 VNI，二层隔离。在 CE1 的 GE1/0/1 抓包（过滤 `udp.port == 4789` 或 `vxlan`），应看到外层 IP 10.255.0.1→10.255.0.2、UDP 目的端口 4789、VXLAN 头 VNI 10000（租户 B 为 20000）及内层原始以太帧；Spine 只看外层 IP。首次通信前有 ARP 头端复制，开启 ARP 抑制后由 VTEP 用 Type 2 的 IP-MAC 关系代答。

在 eNSP 的 CE12800 镜像上：**控制面正常**——OSPF 互通、EVPN 邻居 Established、Type 3 互相学到、VNI Up、Peer List 自动出现对端、子接口到 BD 通道正常并学到 PC1 的 MAC。**数据面不通**——PC1 ping PC3 失败，CE1 上行抓不到任何 UDP 4789 报文，说明未做 VXLAN 封装；`assign forward nvo3 service extend enable`（NVO3，Network Virtualization Over Layer 3，三层网络虚拟化）提示命令不存在，`arp broadcast-suppress enable` 也不支持。控制面齐全却抓不到封装报文，按模拟器数据面限制处理。

## 8. 考点与必背

| 等级 | 要掌握的内容 |
|---|---|
| **★★★ 必须背** | VXLAN 封装：外层以太 + 外层 IP + UDP（4789）+ 8 字节 VXLAN 头（24 位 VNI）+ 原始以太帧，开销约 50 字节；VNI 24 位约 1677 万；VTEP 封装/解封装；Underlay/Overlay 分工；FDB 与 BUM；EVPN 五种路由及用途（Type 1 自动发现/多归、Type 2 MAC/IP、Type 3 IMET/头端复制、Type 4 ES/DF、Type 5 IP 前缀）；Spine-Leaf 与 ECMP；RD/RT/VRF 分工；分布式网关 |
| **★★ 会用** | `l2vpn-family evpn` 地址族与 RT 导入导出；Type 2 带 MAC/IP 做 ARP 抑制与 MAC 移动；Type 3 建立头端复制列表；Type 5 做跨子网路由；`display vxlan tunnel`、`display vxlan vni`、`display bgp evpn all routing-table`、`display mac-address` 的解读；MTU 增加约 50 字节；Underlay 跑 OSPF/IS-IS/eBGP，Spine 做 RR 并配 `undo policy vpn-target`；CE 上先开 `evpn-overlay enable` |
| **★ 了解** | RFC 7348、RFC 7432、RFC 8365；ESI 与多归、DF 选举；对称/非对称 IRB；集中式与分布式网关对比；组播复制与头端复制；Type 2 的 ARP 抑制与 MAC 移动检测；CE12800 与 AR 路由器差异；eNSP 数据面限制 |

### 8.1 记忆口诀

- **「UDP 4789，VNI 二十四位，八字节头，五十字节开销，MTU 至少一千五百五」**：VXLAN 三要素与开销。
- **「外层 IP 走 Underlay，内层 MAC 走 Overlay」**：Spine 只看外层 IP。
- **「1 发现、2 通告 MAC/IP、3 组播列表、4 选 DF、5 发前缀」**：五种 EVPN 路由。
- **「RD 管唯一，RT 管导入，VRF 管转发表」**：三个租户概念各管一段。
- **「先 Underlay，再邻居，再看 Type 3/2，最后查封装和 MTU」**：排错顺序。

### 8.2 高频易错点清单

| <span class="mark-bad">常见误解</span> | <span class="mark-good">正确理解</span> |
|---|---|
| VXLAN 封装在 TCP（Transmission Control Protocol，传输控制协议）里 | 封装在 **UDP** 里；目的端口 4789 |
| VNI 和 VLAN ID 一样是 12 位 | VNI 是 24 位，约 1677 万个；VLAN ID 是 12 位，约 4094 个 |
| VXLAN 封装不改变 MTU 要求 | 封装增加约 50 字节，Underlay 路径 IP MTU 至少 1550，否则大包被丢 |
| VTEP 就是 Spine 交换机 | VTEP 通常在 Leaf 上（或服务器 vSwitch 里）；Spine 只做 IP 转发和 RR |
| Type 3 路由用来通告 MAC 地址 | Type 2 才通告 MAC/IP；Type 3 是 IMET，用来发现同 VNI 的 VTEP、建立复制列表 |
| Type 5 路由用于二层转发 | Type 5 是 IP 前缀路由，用于三层转发；二层转发依靠 Type 2 |
| RD 决定租户隔离 | RD 只保证路由唯一；RT 才控制路由进入哪个 BD/VRF；三层隔离由 VRF 承担 |
| 不同 VNI 同网段可二层互通 | 不同 VNI 二层隔离，同网段也不能二层互通，必须经过三层网关与 VRF |

:::exam 考试速记
VXLAN 题抓住「UDP 4789、24 位 VNI、8 字节头、50 字节开销、VTEP 封装解封装、外层 IP 是 VTEP 地址」；EVPN 题按类型对号入座：MAC 同步答 Type 2，BUM 复制答 Type 3 加头端复制，跨子网路由答 Type 5，多归选 DF 答 Type 4，快速收敛与别名答 Type 1；VXLAN 与 VLAN 区别答 VNI 24 位、跑三层、无 STP、支持 ECMP 与分布式网关；`l2vpn-family evpn` 敲不进先想 `evpn-overlay enable`，RR 不反射先想 `undo policy vpn-target`。
:::

## 9. 自测题（3 题） {#quiz}

**1.【单选】** 在 Leaf 上联口抓到报文：外层源 IP `10.255.0.1`、目的 IP `10.255.0.2`、UDP 目的端口 4789，VXLAN 头中 VNI 字段为 `0x0003E8`。关于它，下列说法正确的是：

A. 它封装在 TCP 中，VNI 为 12 位，封装后总长不变  
B. 它封装在 UDP 中，内层是以太网帧，VTEP 负责封装与解封装，VNI 为 24 位，可标识约 1677 万个二层网络  
C. 外层目的 IP 是 VM2 的地址，VNI 与 VLAN ID 可用数量相同  
D. 它经过 Spine 时，Spine 要检查 VNI 并在 VNI 变化时重新封装

**2.【单选】** 某 Leaf 的 EVPN 路由表中有两条路由：一条带 MAC `5489:98ab:0001` 和 IP `10.1.10.1`，下一跳为 `10.255.0.1`；另一条带 VTEP 地址 `10.255.0.2` 和 Ethernet Tag `10000`。它们的类型及用途分别是：

A. Type 1 和 Type 2，分别用于多归自动发现和 MAC 地址通告  
B. Type 2 和 Type 3，分别用于通告 MAC/IP 可达性和发现同 VNI 的 VTEP、建立头端复制列表  
C. Type 3 和 Type 5，分别用于建立头端复制列表和通告 IP 前缀  
D. Type 4 和 Type 5，分别用于选举 DF 和跨子网三层路由

**3.【多选】** 远航贸易数据中心采用 Spine-Leaf 组网，Leaf 充当 VTEP 和分布式网关，Spine 充当 RR，Underlay 运行 OSPF，Overlay 运行 BGP EVPN，租户通过不同的 VNI、RD、RT 和 VRF 隔离。下列说法正确的有：

A. VXLAN 把二层以太帧封装在 UDP/IP 中，在 Underlay 的三层 IP 网络上传输，不再依赖 STP 防环；任意两台 Leaf 之间的流量最多经过「Leaf—Spine—Leaf」三跳  
B. EVPN 用 MP-BGP 作为控制面，Leaf 通过 `l2vpn-family evpn` 地址族交换 Type 1～5 路由，并用 RT 控制路由导入导出  
C. Type 5 路由携带 IP 前缀，可用于跨子网三层转发和分布式网关；Type 2 路由携带 MAC/IP，可用于二层转发和 ARP 抑制  
D. VXLAN 封装后报文变长，但分布式网关在源 Leaf 就完成三层转发，封装开销会被抵消，Underlay 的 MTU 不需要调整

## 自测题答案与解析 {#quiz-answers}

**1. 答案：B。** VXLAN 用 UDP 封装，目的端口 4789，VTEP 负责封装和解封装，VNI 为 24 位（约 1677 万个）。`0x0003E8` 换算成十进制是 1000，说明 VNI 不是 12 位；A 错在 TCP、12 位和长度不变；C 错在外层目的 IP 是远端 VTEP，VNI 与 VLAN ID 数量不同；D 错在 Spine 只按外层 IP 转发，不检查也不修改 VNI。

**2. 答案：B。** 带 MAC 和 IP 的是 Type 2（MAC/IP Advertisement），用于二层可达性、ARP 抑制和主机路由；带 VTEP 地址与 Ethernet Tag（对应 VNI）的是 Type 3（Inclusive Multicast Ethernet Tag），用于发现同 VNI 的 VTEP、建立 BUM 头端复制列表。Type 1 是 A-D 路由，Type 4 用于多归 ES 与 DF 选举，Type 5 是 IP 前缀路由，均与两条路由特征不符。

**3. 答案：A、B、C。** A 正确：VXLAN 基于 UDP/IP 承载，Underlay 用 ECMP 转发，任意两台 Leaf 间最多三跳；B 正确：EVPN 通过 `l2vpn-family evpn` 交换路由，RT 决定导入导出；C 正确：Type 5 用于跨子网三层路由，Type 2 用于 MAC/IP 可达性与 ARP 抑制；D 错误：分布式网关缩短的是转发路径，封装仍增加约 50 字节，Underlay MTU 仍需调到 1550 以上。

---

**下一章预告**：Day 27 讲网络自动化入门：NETCONF（Network Configuration Protocol，网络配置协议）、YANG（Yet Another Next Generation，数据建模语言）、RESTCONF（Representational State Transfer Configuration Protocol，配置协议）三种模型驱动接口，netmiko、ncclient、Ansible 三类工具，以及 L1–L3（Layer 1 到 Layer 3，第 1 到第 3 层）自动化层次。明天看看怎么用程序把配置采集、批量下发和合规检查自动化。
