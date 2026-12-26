# Day 24 · MPLS VPN {#day-24}

<p class="chapter-sub">MPLS = Multiprotocol Label Switching（多协议标签交换）<br/>VPN = Virtual Private Network（虚拟专用网络）<br/>VRF = Virtual Routing and Forwarding（虚拟路由转发实例）<br/>RD = Route Distinguisher（路由区分符）<br/>RT = Route Target（路由目标，一种扩展团体属性）<br/>MP-BGP = Multiprotocol BGP（多协议边界网关协议）<br/>CE = Customer Edge（客户边缘）<br/>PE = Provider Edge（运营商边缘）<br/>P = Provider（运营商核心）</p>

:::key 一句话记住
MPLS（Multiprotocol Label Switching，多协议标签交换）VPN（Virtual Private Network，虚拟专用网络）让运营商在一张共享骨干网上为多个客户做逻辑隔离的专网。**VRF**（Virtual Routing and Forwarding，虚拟路由转发实例）隔离 PE（Provider Edge，运营商边缘）上的路由表；**RD**（Route Distinguisher，路由区分符）加在 IPv4（Internet Protocol version 4，互联网协议第 4 版）前缀前，让重叠私网前缀在 BGP 里不冲突，只区分、不选路；**RT**（Route Target，路由目标）决定路由导入导出哪个 VRF。PE 之间用 **MP-BGP**（Multiprotocol BGP，多协议边界网关协议）传 VPNv4（VPN-IPv4，VPN 第 4 版地址族）路由；数据面带**两层标签**：外层 LDP（Label Distribution Protocol，标签分发协议）标签把包送到对端 PE，内层 MP-BGP 标签告诉对端 PE 交给哪个 VRF。
:::

:::note 范围提示
Day 24 属于 H12-831（Advanced，高级方向）的 MPLS VPN 内容，是 MPLS 部分最容易出大题的一章。考试重点：VRF、RD、RT 的作用与区别；MP-BGP 的 VPNv4 地址族；两层标签的分工与转发过程；PE 上的配置思路。它直接建立在 Day 23 的 LDP 与标签转发之上，如果 PHP（Penultimate Hop Popping，倒数第二跳弹出）、标签栈还不清楚，先回看 Day 23。
:::

## 0. 今天要解决什么问题

假设运营商 A 的骨干网同时承载两家客户。客户 A 是远航贸易：总部 `192.168.1.0/24`，分公司 `192.168.2.0/24`，财务部的小张在总部，要访问分公司服务器 `192.168.2.10`。客户 B 是一家物流公司，它的站点也用 `192.168.1.0/24`。运营商有三个要求：

1. **隔离**：客户 A 和 B 的路由不互相泄露，地址重叠也不互相影响；
2. **私网地址可复用**：两家都用 `192.168.1.0/24`，骨干必须能区分「这条前缀是谁的」；
3. **只在 PE（Provider Edge，运营商边缘）上感知客户**：核心 P（Provider，运营商核心）路由器只做高速标签转发，不保存客户路由。

物理专线太贵，客户自建 GRE（Generic Routing Encapsulation，通用路由封装）或 IPSec（IP Security，IP 安全）隧道属于重叠模型（Overlay），要自己维护全网隧道，运营商也无法参与路由。**MPLS VPN** 用对等模型（Peer Model）：PE 用 VRF 隔离客户路由，用 RD 给前缀加唯一标识，用 RT 决定路由发给谁，用 MP-BGP 在 PE 之间传递，用两层标签在数据面转发。学完你要能配出「A 总部与 A 分公司通、A 与地址重叠的 B 隔离、P 上没有任何客户路由」的小型运营商网。

## 1. 来历：从 RFC 2547 到 RFC 4364

90 年代，运营商做 VPN 主要靠专线或帧中继/ATM（Asynchronous Transfer Mode，异步传输模式）虚电路，成本高、扩展差。1999 年，Cisco 的工程师 Rosen 和 Rekhter 提出 BGP（Border Gateway Protocol，边界网关协议）/MPLS VPN，发表在 RFC（Request for Comments，请求评论；互联网标准文档）2547 中：客户 CE（Customer Edge，客户边缘）与运营商 PE 交换路由，PE 之间用 MP-BGP 传 VPN 路由，核心 P 只按标签转发，这就是**对等模型**。2006 年 RFC 4364 修订 RFC 2547，理清 RD、RT 的定义并明确 VPN-IPv4 地址族，成为今天 MPLS 三层 VPN（L3VPN = Layer 3 Virtual Private Network，三层虚拟专用网）的基础；后来 MPLS 又扩展到二层 VPN（L2VPN = Layer 2 Virtual Private Network，二层虚拟专用网）的 VLL（Virtual Leased Line，虚拟租用线）、VPLS（Virtual Private LAN Service，虚拟专用局域网服务）和 EVPN（Ethernet Virtual Private Network，以太网虚拟专用网），Day 26 会讲 EVPN 与 VXLAN（Virtual eXtensible Local Area Network，可扩展虚拟局域网）。

| 方案 | 运营商参与客户路由吗 | 主要问题 |
|---|---|---|
| 物理专线 / 帧中继虚电路 | 不参与三层路由 | 贵、开通慢、点对点扩展差 |
| 重叠模型（GRE / IPSec 隧道） | 只提供 IP（Internet Protocol，互联网协议）承载 | 客户要自建全网隧道，运营商无法帮做路由策略 |
| 对等模型（BGP/MPLS VPN） | PE 与 CE 交换路由 | PE 要维护 VRF 与 VPN 信令，核心 P 保持简单 |

## 2. 术语逐个讲

### 2.1 角色与业务

:::term L3VPN | Layer 3 Virtual Private Network（三层虚拟专用网）
运营商在共享网络上提供三层路由隔离的业务。MPLS VPN 是 L3VPN 的典型实现：PE 参与客户三层路由，客户站点像通过一台虚拟路由器互连；二层 VPN 的 PE 只透传二层帧，不看客户三层前缀。
:::

:::term CE / PE / P | Customer Edge / Provider Edge / Provider（客户边缘 / 运营商边缘 / 运营商核心）
**CE** 是客户设备，不需要懂 MPLS VPN，只把 PE 当普通邻居（静态、OSPF（Open Shortest Path First，开放最短路径优先）、BGP 都行）；**PE** 是运营商边缘，负责 VRF、MP-BGP、标签压入弹出，是 VPN 的大脑；**P** 是运营商核心，只跑 IGP（Interior Gateway Protocol，内部网关协议）和 LDP，按外层标签转发，不感知 VPN、不保存客户路由、不需要为每个 VPN 建 VRF。
:::

:::term VRF | Virtual Routing and Forwarding（虚拟路由转发实例）
PE 上把一个或多个接口、一张独立路由表（含 FIB = Forwarding Information Base，转发信息库）、独立 ARP（Address Resolution Protocol，地址解析协议）表和一组策略绑定在一起的虚拟路由器。不同 VRF 路由表互相隔离，可以有相同网段。华为命令：系统视图 `ip vpn-instance <名称>` 创建，接口下 `ip binding vpn-instance <名称>` 绑定。一个接口只能绑一个 VRF；绑定会清除接口原 IP，必须先绑定再配 IP。VRF 不是线路，它管的是「怎么转」，不是「怎么传」。
:::

### 2.2 标识与协议

:::term RD | Route Distinguisher（路由区分符）
64 位值，常见格式是「AS（Autonomous System，自治系统）号:自定义值」（如 `65001:100`）或「IP 地址:自定义值」。PE 把从 CE 学到的 IPv4 路由变成 **VPNv4 路由**（RD + IPv4 前缀）再发给对端 PE，RD 让不同 VRF 的相同前缀在 BGP 表里成为两条不同路由。**RD 只保证唯一性，不决定路由发给谁，不参与选路，数据面也不出现 RD。**
:::

:::term RT | Route Target（路由目标）
一种 BGP 扩展团体属性（64 位），配在 VRF 上，分两个方向：**Export RT** 是 PE 发布本 VRF 路由时打上的标记；**Import RT** 用于 PE 收到 VPNv4 路由后比对，匹配才导入该 VRF 路由表。同一个 VRF 可以配多个 Import/Export RT，用来做 Hub-Spoke（中心-分支）或 Extranet（外联网）拓扑。
:::

:::term MP-BGP | Multiprotocol BGP（多协议边界网关协议）
BGP 的多协议扩展（RFC 4760）：在原有 BGP 上增加 `MP_REACH_NLRI`（Multiprotocol Reachable Network Layer Reachability Information，多协议可达网络层可达信息）和 `MP_UNREACH_NLRI`（Multiprotocol Unreachable Network Layer Reachability Information，多协议不可达网络层可达信息）两个路径属性，用来承载不同地址族。MPLS VPN 用 **VPNv4 地址族**（AFI = Address Family Identifier，地址族标识符 = 1，SAFI = Subsequent Address Family Identifier，子地址族标识符 = 128）：NLRI 携带「RD + IPv4 前缀」，路径属性携带 RT 和内层标签。华为命令：在 `bgp 65001` 的 `ipv4-family vpnv4` 视图里用 `peer x enable` 激活邻居。
:::

:::term VPNv4 | VPN-IPv4（VPN 第 4 版地址族）
由 8 字节 RD 加 4 字节 IPv4 地址组成的 12 字节 VPN-IPv4 地址，加前缀长度后写成 `65001:100:192.168.1.0/24`。它只存在于 MP-BGP 控制平面，不是数据包格式；它的作用就是让两个客户的 `192.168.1.0/24` 能在同一张 BGP 表里共存。
:::

### 2.3 转发与表项

:::term LDP | Label Distribution Protocol（标签分发协议）
在 LSR（Label Switching Router，标签交换路由器）之间交换「FEC（Forwarding Equivalence Class，转发等价类）与标签绑定关系」的协议，用 UDP（User Datagram Protocol，用户数据报协议）646 发现邻居、TCP（Transmission Control Protocol，传输控制协议）646 建会话。LDP 不计算路由，路径跟随 IGP；在 MPLS VPN 里负责分配**外层标签**，为 PE 之间的 LoopBack `/32` 建立外层 LSP（Label Switched Path，标签交换路径）。
:::

:::term 两层标签 | Two-Label Stack（两层标签栈）
**外层标签**由 LDP（或 SR = Segment Routing，段路由）分配，把报文从入口 PE 送到出口 PE，P 只看它做标签交换；**内层标签**由 MP-BGP 分配，标识这条 VPN 路由属于哪个 VRF，出口 PE 用它找到 VRF 并转发给 CE。外层在倒数第二跳被 PHP 弹出，出口 PE 收到只带内层标签的包，查内层标签表（ILM = Incoming Label Map，入标签映射表）交给对应 VRF。
:::

:::term PHP | Penultimate Hop Popping（倒数第二跳弹出）
出口 PE 通过 LDP 向上一跳通告隐式空标签 3，上一跳把包交给出口 PE 前先弹掉栈顶标签。在 MPLS VPN 中弹出的是**外层 LDP 标签**，内层 BGP 标签保留给出口 PE，这样出口 PE 少查一次外层标签表，直接按内层标签找 VRF。
:::

:::term ILM | Incoming Label Map（入标签映射表）
出口 PE 上「收到某个标签值 → 对应哪条路由/哪个 VRF → 做什么动作」的映射表。LDP 标签进外层标签转发表（LFIB = Label Forwarding Information Base，标签转发表），MP-BGP 内层标签进 ILM 并关联 VRF。PE 收到只带内层标签的报文时查 ILM，弹出标签并还原成普通 IP 包转发。
:::

## 3. 核心机制一：VRF、RD、RT 各管什么

先把三者定位分清：**VRF 是表，RD 是前缀的一部分，RT 是路由的标记**。一句话：**RD 管唯一，RT 管给谁，VRF 管存在哪张表。**

| 对比项 | VRF | RD | RT |
|---|---|---|---|
| 本质 | PE 上的虚拟路由器/独立路由表 | 64 位前缀标识 | 64 位 BGP 扩展团体属性 |
| 配在哪 | 系统视图 `ip vpn-instance`；接口 `ip binding vpn-instance` | VRF 的 `ipv4-family` 视图 `route-distinguisher` | 同视图 `vpn-target ... export/import-extcommunity` |
| 作用 | 隔离接口、路由表与 FIB | 让不同 VRF 的相同前缀变成不同 VPNv4 前缀 | Export 打标、Import 匹配，决定路由进入哪个 VRF |
| 是否参与选路 | 不参与，只决定查哪张表 | 不参与 | 不参与，只控制分发范围 |
| 数据面是否出现 | 查表时选 VRF | 不出现 | 不出现 |

### 3.1 用重叠地址看 RD 的作用

客户 A 总部和客户 B 都用 `192.168.1.0/24`。客户 A 的路由在 PE2 上看是 `65001:100:192.168.1.0/24`，客户 B 本地路由是 `65001:200:192.168.1.0/24`。普通 BGP 只看 IPv4 前缀，两个 `192.168.1.0/24` 只能留一条；VPNv4 加上 RD 后是两个不同前缀，可以共存。注意 RD 保证的是「RD + 前缀」组合唯一，不是 RD 本身全局唯一：同一客户同一 VPN 在不同 PE 上可以用相同 RD（本实验 VRF A 两端都是 `65001:100`），因为两个站点前缀不同；前缀可能重叠的两个 VRF 必须用不同 RD。RD 格式有 `AS:NN`（如 `65001:100`）和 `IP:NN`（如 `10.255.0.1:100`），总长都是 64 位；RT 也是 64 位、格式相似，但 RD 在 NLRI 里，RT 在扩展团体属性里，是不同字段。

### 3.2 用例子看 RT 的导入导出

RT 的规则只有两句话：**导出时给路由贴上 Export RT；导入时拿路由携带的 RT 与本 VRF 的 Import RT 列表比对，有交集就导入。**

| 路由 | 携带的 RT | 对端 VRF 的 Import RT | 结果 |
|---|---|---|---|
| PE1 VRF A 的 `192.168.1.0/24` | 65001:100 | PE2 VRF A：65001:100 | 导入 PE2 VRF A |
| PE1 VRF A 的 `192.168.1.0/24` | 65001:100 | PE2 VRF B：65001:200 | 不匹配，不导入 VRF B |
| PE2 VRF B 的 `192.168.1.0/24` | 65001:200 | PE1 没有导入 65001:200 的 VRF | 被过滤，不进入任何 VRF |

Hub-Spoke 用 RT 组合实现：总部 VRF 配 Export `65001:100`、Import `65001:200`；两个分支各配 Export `65001:200`、Import `65001:100`。于是总部路由被分支导入，分支路由被总部导入，分支之间不导入对方的 RT 200，所以只能分支到总部、分支之间不通。Export RT 与 Import RT 可以不同，只有简单全网互通时才像本实验这样两边都配同一个值。

:::warn 易错点｜RD 和 RT 都不参与数据面
<span class="mark-bad">误解</span>　数据包标签里带着 RD，PE 按 RD 把包交给某个 VRF。

<span class="mark-good">正解</span>　RD 只出现在控制平面的 VPNv4 路由里；数据面没有 RD 也没有 RT，出口 PE 靠**内层标签**找到 VRF。RT 只决定路由进不进某张 VRF 路由表，不参与选路，也不参与逐包转发。
:::

## 4. 核心机制二：MP-BGP 与 VPNv4 的控制面

### 4.1 普通 BGP 为什么不够

普通 BGP 的 IPv4 单播地址族，NLRI 里只有 IPv4 前缀和长度，没地方放「属于哪个客户」「该发给哪些站点」「用哪个内层标签」。MP-BGP 扩展出多张地址族子表：

| 地址族 | AFI | SAFI | 用途 |
|---|---|---|---|
| IPv4 单播 | 1 | 1 | 普通 IPv4 路由 |
| IPv6（Internet Protocol version 6，互联网协议第 6 版）单播 | 2 | 1 | 普通 IPv6 路由 |
| VPNv4 | 1 | 128 | MPLS L3VPN 的 IPv4 客户路由 |
| EVPN | 25 | 70 | 以太网 VPN（Day 26） |

华为 BGP 默认只激活 IPv4 单播地址族；要传 VPNv4 路由，必须在 `ipv4-family vpnv4` 视图下对每个邻居执行 `peer x enable`。漏掉这一步，IPv4 单播邻居可能已建立，但 VPNv4 邻居没有建立或学不到路由。

### 4.2 一条 VPNv4 路由里有什么

PE1 用 `import-route static` 把 VRF A 的静态路由引入 BGP 后，生成的 VPNv4 路由包含：

| 字段 | 示例 | 作用 |
|---|---|---|
| RD + 前缀 | `65001:100:192.168.1.0/24` | 保证前缀唯一 |
| Next Hop（下一跳） | PE1 的 LoopBack `10.255.0.1` | 对端 PE 递归到外层 LSP 的依据 |
| 扩展团体 RT | `65001:100` | 决定对端哪些 VRF 导入 |
| 内层标签 | 如 `1025`（由 PE1 分配） | 对端 PE 反向发往本端该路由时使用 |
| 常规 BGP 属性 | AS_PATH、Local_Pref、MED（Multi-Exit Discriminator，多出口判别符）等 | 按 BGP 规则参与选路 |

重要方向：**每个出口 PE 为自己的本地 VPN 路由分配内层标签，通过 MP-BGP 通告给其他 PE；入口 PE 使用从出口 PE 学到的标签。** CE1 → CE2 用 PE2 为 `192.168.2.0/24` 分配的标签，CE2 → CE1 用 PE1 为 `192.168.1.0/24` 分配的标签，两个方向各自分配。

### 4.3 控制面全过程

1. CE1 通过静态路由、OSPF 或 BGP 把 `192.168.1.0/24` 告诉 PE1，PE1 把它装进 VRF A 路由表。
2. PE1 在 `bgp 65001` 的 `ipv4-family vpn-instance A` 视图用 `import-route static`（或 `direct`、`ospf`）把 VRF 路由引入 BGP，为它分配内层标签，加上 RD `65001:100` 和 Export RT `65001:100`，生成 VPNv4 路由。
3. PE1 通过 iBGP（internal BGP，内部边界网关协议）的 VPNv4 邻居把路由发给 PE2，下一跳是 PE1 的 LoopBack `10.255.0.1`。前提：两端 LoopBack 通过 IGP 互通，且 LDP 为对方 LoopBack `/32` 建好外层 LSP。
4. PE2 收到后检查 RT：PE2 的 VRF A Import RT 是 `65001:100`，匹配成功，于是去掉 RD，把 `192.168.1.0/24` 装进 VRF A 路由表，下一跳 PE1 的 `10.255.0.1`。华为设备接收 VPNv4 路由时默认可能启用 RT 过滤（`policy vpn-target`，以版本为准），没有本地 VRF 导入该 RT 的路由会被过滤。
5. PE2 通过 VRF A 下的静态路由、OSPF 或 BGP 把 `192.168.1.0/24` 告诉 CE2；CE2 只当 PE2 是普通邻居，不需要知道 VPNv4、RD、RT。
6. 反向同理：PE2 发布 `192.168.2.0/24`（RD/RT 65001:100）被 PE1 导入 VRF A；PE2 发布的 B 路由（RD/RT 65001:200）在 PE1 没有匹配的 VRF，不会进入 PE1 任何客户路由表。

PE 数量多时用路由反射器（RR = Route Reflector，路由反射器）反射 VPNv4 路由；华为 RR 通常要在 VPNv4 视图配 `undo policy vpn-target` 关闭 RT 过滤，否则 RR 没有本地 VRF 会把路由滤掉（以版本为准，★ 了解）。

## 5. 核心机制三：两层标签与数据面全过程

### 5.1 外层与内层各管什么

```
| 以太网头 | 外层标签 LDP（S=0） | 内层标签 MP-BGP（S=1） | IP 头 | 载荷 |
```

MPLS 的 S（Bottom of Stack，栈底位）在外层是 0，最内层是 1。入口 PE **先压内层再压外层**，外层才在栈顶；弹出时相反，**先弹外层再弹内层**。

| 对比项 | 外层标签 | 内层标签 |
|---|---|---|
| 谁分配 | LDP 沿 IGP 最短路径逐跳分配（或 RSVP-TE = Resource Reservation Protocol - Traffic Engineering，资源预留协议-流量工程 / SR） | 出口 PE 为本地 VPN 路由分配，MP-BGP 通告 |
| 作用 | 把报文从入口 PE 送到出口 PE（隧道标签） | 告诉出口 PE 交给哪个 VRF |
| 中间 LSR | P 逐跳交换外层，倒数第二跳用 PHP 弹出 | P 不认识也不弹，只看栈顶外层 |
| 依赖 | IGP 到对端 PE LoopBack + LDP 会话 | MP-BGP VPNv4 邻居 + RT 导入 |

### 5.2 一个包从头到尾的旅程

PC（Personal Computer，个人电脑）终端 PC1（`192.168.1.10`）ping PC2（`192.168.2.10`），路径 `PC1 → CE1 → PE1 → P → PE2 → CE2 → PC2`：

| 阶段 | 报文形态 | 发生了什么 |
|---|---|---|
| PC1 → CE1 → PE1 | 普通 IP 包 | CE1 按路由把包送往 PE1 的 VRF A 接口 `10.1.1.2` |
| PE1 查表压标签 | 两层标签：内层 = PE2 为 `192.168.2.0/24` 分配的 BGP 标签；外层 = LDP 去 `10.255.0.3/32` 的标签 | PE1 查 VRF A 路由表，下一跳是 PE2 的 LoopBack `10.255.0.3`，递归到 LSP，先压内层再压外层 |
| PE1 → P | 两层标签 | P 只处理栈顶外层标签 |
| P 转发 | 外层换成去 PE2 方向的标签，内层不变 | P 的 LFIB 只含 LDP 外层表项，不关心内层值 |
| P → PE2 | PHP：外层被弹出，只剩内层标签 | PE2 为 LoopBack `10.255.0.3/32` 通告隐式空标签 3，P 在发出前弹掉外层 |
| PE2 → CE2 | 弹出内层，还原成普通 IP 包 | PE2 用内层标签查 ILM，找到 VRF A 路由，再按 VRF A 的 FIB 从连接 CE2 的接口发给 CE2 |

反向 PC2 → PC1 是另一条独立路径：PE2 压入 PE1 通告的内层标签和去 `10.255.0.1/32` 的外层标签，P 在反向 LSP 上同样执行 PHP；来回方向的外层 LSP、标签值各自独立。

:::key 为什么需要两层标签
外层标签解决「**送到哪个 PE**」，由 LDP 按 IGP 最短路径建立，P 只认它；内层标签解决「**到了 PE 交给哪个 VRF**」，由 MP-BGP 为 VPN 路由分配。P 不需要知道任何 VPN 信息，这就是 MPLS VPN 能在运营商骨干上扩展的原因。
:::

### 5.3 PHP 与标签生存时间的细节

- PHP 只作用于栈顶的外层 LDP 标签，P 弹出外层后，内层 BGP 标签原封不动交给 PE2。
- 在 PE1—P—PE2 拓扑里，P 是去 PE2 LoopBack 的外层 LSP 的倒数第二跳，所以 P→PE2 链路上只有一层标签；如果 PE1 与 PE2 直连，PE1 就是倒数第二跳，发出时外层已经弹掉，PE2 直接收到单层内层标签，这不是配置丢失。
- 如果配置了显式空标签 0，PE2 会收到「外层 0 + 内层」，先处理外层 0 再处理内层，用于把 QoS（Quality of Service，服务质量）信息带到最后一跳，属于正常行为。
- tracert 显示的某跳可能是出口 PE 的 VRF 接口地址（如 `10.2.2.1`），因为边缘设备在 VRF 里生成 ICMP（Internet Control Message Protocol，互联网控制报文协议）超时报文时，源地址取出接口（VRF 接口）地址。MPLS 域内跳数是否显示取决于 IP TTL（Time To Live，生存时间）向标签 TTL 的传播设置，默认行为以版本为准。

## 6. 核心机制四：PE 的三类表、角色分工与配置框架

### 6.1 PE 上只有三类表

刚学配置时最容易迷糊：这么多命令到底在改什么？**PE 上只有三类表，每条命令都在往某一张表里写东西。**

| 表 | 谁来写 | 作用 |
|---|---|---|
| 全局路由表（含全局 FIB） | OSPF/IS-IS（Intermediate System to Intermediate System，中间系统到中间系统）等 IGP、直连、公网静态 | PE 间 LoopBack 互通；为 LDP 提供路由建外层 LSP；BGP 邻居可达 |
| VRF 路由表（每个 VRF 一张，含 FIB、ARP） | 绑定接口的直连、`ip route-static vpn-instance`、BGP 的 `ipv4-family vpn-instance` | 保存客户私网路由；隔离不同客户；PE-CE 路由交换 |
| 标签表（LIB = Label Information Base，标签信息库 / LFIB / ILM） | LDP 写外层标签表；MP-BGP 写内层标签表 | 数据面压、换、弹标签；BGP LSP 表项关联 `Vrf` |

| 角色 | 设备主人 | 需要 VRF / MP-BGP 吗 | 保存哪些表 | 核心职责 |
|---|---|---|---|---|
| CE | 客户 | 不需要 | 客户自己的路由表 | 把 PE 当普通邻居，不知道自己在用 VPN |
| PE | 运营商 | 需要 VRF、MP-BGP、LDP | 全局路由表 + 每个 VRF 路由表 + 标签表 | 客户隔离、RD/RT、发布 VPNv4、压入/弹出两层标签 |
| P | 运营商 | 不需要 VRF 和 MP-BGP | 全局路由表 + 外层标签表 | 只按外层标签转发，不感知客户 |

结论：**骨干网保持简单，复杂逻辑全推到边缘。**

### 6.2 配置框架四步与命令视图

1. **建 VRF 并配 RD/RT**：

```
ip vpn-instance A
 ipv4-family
  route-distinguisher 65001:100
  vpn-target 65001:100 export-extcommunity
  vpn-target 65001:100 import-extcommunity
```

2. **接口绑定 VRF 并配地址**（先绑定、再配 IP）：

```
interface GigabitEthernet0/0/0
 ip binding vpn-instance A
 ip address 10.1.1.2 24
```

3. **PE 之间建 MP-BGP 邻居并激活 VPNv4**：

```
bgp 65001
 router-id 1.1.1.1
 peer 10.255.0.3 as-number 65001
 peer 10.255.0.3 connect-interface LoopBack0
 ipv4-family vpnv4
  peer 10.255.0.3 enable
```

4. **在 VRF 地址族下引入 CE 侧路由**：

```
bgp 65001
 ipv4-family vpn-instance A
  import-route static
```

| 视图 | 命令 | 作用 |
|---|---|---|
| 系统视图 | `ip vpn-instance A` | 创建 VRF（VRP = Versatile Routing Platform，通用路由平台，这里是 VRP8 风格），进入 VRF 视图 |
| VRF 视图 | `ipv4-family` | 进入 VRF 的 IPv4 地址族视图 |
| VRF 地址族视图 | `route-distinguisher 65001:100` | 配 RD（旧版 `rd`） |
| VRF 地址族视图 | `vpn-target 65001:100 export-extcommunity` / `import-extcommunity` | 配导出/导入 RT（旧版 `route-target`） |
| 接口视图 | `ip binding vpn-instance A` | 接口划入 VRF，在 `ip address` 之前配 |
| 系统视图 | `ip route-static vpn-instance A 192.168.1.0 24 10.1.1.1` | 往 VRF A 写静态路由 |
| BGP VPNv4 视图 | `ipv4-family vpnv4`、`peer x enable` | 激活 VPNv4 邻居 |
| BGP VRF 视图 | `ipv4-family vpn-instance A`、`import-route static` | 把 VRF 路由引入 BGP |
| `[mpls]` 视图 | `lsp-trigger all` | 让所有路由触发 LSP |

**`lsp-trigger all` 的视图是高频踩坑点**：先在系统视图输入 `mpls` 进入 `[mpls]` 视图，再配 `lsp-trigger all`；不要进 `[mpls-ldp]`，那里没有这条命令：

```
system-view
mpls
 lsp-trigger all
 quit
```

LDP 默认通常只为 `/32` 主机路由触发 LSP，本实验外层隧道目标是对端 PE 的 LoopBack `/32`，默认也够用，但统一配 `lsp-trigger all` 可避免后续测试网段路由时抓不到标签。

### 6.3 VRP8 与旧版命令差异

eNSP（Enterprise Network Simulation Platform，企业网络仿真平台）里 AR（Access Router，接入路由器）常见的是 VRP8 风格，和老文档的 VRP5 写法不同：

| 功能 | VRP8（eNSP AR 常见） | 旧版 VRP5 风格 |
|---|---|---|
| 创建 VRF | `ip vpn-instance A` + `ipv4-family` | `ip vrf A` |
| 配 RD | `route-distinguisher 65001:100` | `rd 65001:100` |
| 配 RT | `vpn-target 65001:100 export-extcommunity` / `import-extcommunity` | `route-target export/import 65001:100` |
| 绑定接口 | `ip binding vpn-instance A` | 同名 |
| 触发 LSP | `[mpls]` 视图 `lsp-trigger all` | 同 |

在 eNSP AR 上 `display ip interface brief vpn-instance A` 可能不支持，验证 VRF 改用 `display ip routing-table vpn-instance A` 或 `display ip vpn-instance`。拿不准版本时敲 `display version` 或 `?` 查看当前视图命令。

## 7. 实验：多站点 MPLS VPN 互通与租户隔离

本实验把 Day 23 的一层标签扩展成两层：远航贸易总部与分公司通过 MPLS VPN 互通，同时加入地址重叠的客户 B，验证 VRF 隔离、RD 唯一性、RT 筛选和两层标签转发。设备为 eNSP 的 AR 路由器，命令按 VRP8 风格。

### 7.1 拓扑与地址规划

```
PC1 ── CE1 ── 10.1.1.0/24 ── PE1 ── 10.0.12.0/24 ── P ── 10.0.23.0/24 ── PE2 ── 10.2.2.0/24 ── CE2 ── PC2
                                                                          │
                                                                      10.3.3.0/24
                                                                          │
                                                                         CE3 ── PC3
```

客户 A（远航贸易）总部 LAN（Local Area Network，局域网）`192.168.1.0/24`、分公司 LAN `192.168.2.0/24`，PE 上用 VRF A，RD = `65001:100`，Export/Import RT 都是 `65001:100`。客户 B 只有 CE3 一个站点，LAN 也叫 `192.168.1.0/24`，故意与 A 总部重叠，PE2 上用 VRF B，RD = `65001:200`，RT 都是 `65001:200`。运营商骨干 AS 65001，PE1、P、PE2 运行 OSPF 1 和 MPLS LDP；CE1、CE2 属于远航贸易，本实验 CE-PE 用静态路由。

| 设备 | 角色 | 接口 | 地址/掩码 | 说明 |
|---|---|---|---|---|
| PC1 | 远航贸易总部终端 | — | `192.168.1.10/24`，网关 `192.168.1.1` | 测试源 |
| CE1 | 远航贸易总部边缘 | GE0/0/0 | `10.1.1.1/24` | 接 PE1 |
| CE1 | 远航贸易总部边缘 | GE0/0/1 | `192.168.1.1/24` | 总部 LAN |
| PE1 | 运营商边缘 | GE0/0/0 | `10.1.1.2/24`（VRF A） | 先绑定再配 IP |
| PE1 | 运营商边缘 | GE0/0/1 | `10.0.12.1/24` | 接 P，开 MPLS/LDP |
| PE1 | 运营商边缘 | LoopBack0 | `10.255.0.1/32` | LSR ID / BGP 更新源 |
| P | 运营商核心 | GE0/0/0 | `10.0.12.2/24` | 接 PE1 |
| P | 运营商核心 | GE0/0/1 | `10.0.23.2/24` | 接 PE2 |
| P | 运营商核心 | LoopBack0 | `10.255.0.2/32` | LSR ID |
| PE2 | 运营商边缘 | GE0/0/0 | `10.2.2.1/24`（VRF A） | 接 CE2 |
| PE2 | 运营商边缘 | GE0/0/1 | `10.0.23.3/24` | 接 P |
| PE2 | 运营商边缘 | GE0/0/2 | `10.3.3.1/24`（VRF B） | 接 CE3 |
| PE2 | 运营商边缘 | LoopBack0 | `10.255.0.3/32` | LSR ID / BGP 更新源 |
| CE2 | 远航贸易分公司边缘 | GE0/0/0 | `10.2.2.2/24` | 接 PE2 |
| CE2 | 远航贸易分公司边缘 | GE0/0/1 | `192.168.2.1/24` | 分公司 LAN |
| PC2 | 远航贸易分公司终端 | — | `192.168.2.10/24`，网关 `192.168.2.1` | 测试目的端 |
| CE3 | 客户 B 站点边缘 | GE0/0/0 | `10.3.3.2/24` | 接 PE2 |
| CE3 | 客户 B 站点边缘 | GE0/0/1 | `192.168.1.1/24` | 与 A 总部同网段 |
| PC3 | 客户 B 终端 | — | `192.168.1.11/24`，网关 `192.168.1.1` | 重叠地址终端 |

`GE0/0/0` 是 `GigabitEthernet0/0/0` 的简写，LoopBack0 是虚拟环回接口，稳定 Up，适合做 LSR ID 和 BGP 更新源。验证目标：① PC1 ping 通 PC2；② PC3 ping 通网关，PE2 在 VRF B 内能 ping 通 PC3；③ PE2 的 VRF A、VRF B 都有 `192.168.1.0/24` 但下一跳不同，VPNv4 表里 RD 不同、前缀相同的两条 `192.168.1.0/24` 共存；④ P 上没有 192.168.x 路由，抓包在 PE1→P 看到两层标签、P→PE2 只剩内层标签。

### 7.2 命令对照表

| 命令 | 所在视图 | 作用 |
|---|---|---|
| `ip vpn-instance A` | 系统视图 | 创建 VRF A（VRP8） |
| `ipv4-family` | VRF 视图 | 进入 VRF 的 IPv4 地址族视图 |
| `route-distinguisher 65001:100` | VRF 地址族视图 | 配 RD（旧版 `rd`） |
| `vpn-target 65001:100 export-extcommunity` / `import-extcommunity` | VRF 地址族视图 | 配导出/导入 RT（旧版 `route-target`） |
| `ip binding vpn-instance A` | 接口视图 | 接口绑定 VRF A，先于 IP 配置 |
| `ip route-static vpn-instance A ...` | 系统视图 | 往 VRF A 写静态路由 |
| `ipv4-family vpnv4`、`peer x enable` | BGP 视图 / VPNv4 视图 | 激活 VPNv4 邻居 |
| `ipv4-family vpn-instance A`、`import-route static` | BGP 视图 / BGP VRF 视图 | 把 VRF A 路由引入 BGP |
| `peer x connect-interface LoopBack0` | BGP 视图 | 指定 BGP 更新源接口 |
| `lsp-trigger all` | `[mpls]` 视图（先敲 `mpls`） | 让所有路由触发 LSP |
| `ping -vpn-instance A 192.168.2.10` | 用户视图 | 在 VRF A 内 ping |
| `display ip vpn-instance`、`display ip routing-table vpn-instance A`、`display bgp vpnv4 all peer`、`display bgp vpnv4 all routing-table`、`display mpls lsp` | 任意视图 | 查看三类表与邻居 |

### 7.3 第 1 步：骨干 IGP 与 MPLS LDP

PE1：

```
system-view
sysname PE1
interface GigabitEthernet0/0/1
 ip address 10.0.12.1 24
 mpls
 mpls ldp
interface LoopBack0
 ip address 10.255.0.1 32
quit
mpls lsr-id 10.255.0.1
mpls
 lsp-trigger all
 quit
mpls ldp
 quit
ospf 1 router-id 1.1.1.1
 area 0
  network 10.0.12.0 0.0.0.255
  network 10.255.0.1 0.0.0.0
 quit
quit
```

P：

```
system-view
sysname P
interface GigabitEthernet0/0/0
 ip address 10.0.12.2 24
 mpls
 mpls ldp
interface GigabitEthernet0/0/1
 ip address 10.0.23.2 24
 mpls
 mpls ldp
interface LoopBack0
 ip address 10.255.0.2 32
quit
mpls lsr-id 10.255.0.2
mpls
 lsp-trigger all
 quit
mpls ldp
 quit
ospf 1 router-id 2.2.2.2
 area 0
  network 10.0.12.0 0.0.0.255
  network 10.0.23.0 0.0.0.255
  network 10.255.0.2 0.0.0.0
 quit
quit
```

PE2：

```
system-view
sysname PE2
interface GigabitEthernet0/0/1
 ip address 10.0.23.3 24
 mpls
 mpls ldp
interface LoopBack0
 ip address 10.255.0.3 32
quit
mpls lsr-id 10.255.0.3
mpls
 lsp-trigger all
 quit
mpls ldp
 quit
ospf 1 router-id 3.3.3.3
 area 0
  network 10.0.23.0 0.0.0.255
  network 10.255.0.3 0.0.0.0
 quit
quit
```

`mpls lsr-id` 在系统视图配，取 LoopBack0 地址，三台必须互不相同；`mpls` 进入 `[mpls]` 视图配 `lsp-trigger all`，`mpls ldp` 是另一条全局命令，别把 `lsp-trigger all` 写进 `[mpls-ldp]`。接口下同时配 `mpls` 和 `mpls ldp`；面向客户的接口不配 MPLS。OSPF 只宣告骨干互联段和 LoopBack，`10.2.2.0/24`、`10.3.3.0/24` 属于 VRF，不在全局 OSPF 中。

验证：`display ospf peer brief` 邻居为 `Full`；`display mpls ldp session` 状态 `Operational`；`display mpls lsp` 中 PE1 有去 `10.255.0.3/32` 的 LSP，P 有去 `10.255.0.1/32` 和 `10.255.0.3/32` 的 LSP。

### 7.4 第 2 步：PE 上创建 VRF 并绑定接口

PE1：

```
system-view
ip vpn-instance A
 ipv4-family
  route-distinguisher 65001:100
  vpn-target 65001:100 export-extcommunity
  vpn-target 65001:100 import-extcommunity
  quit
 quit
interface GigabitEthernet0/0/0
 ip binding vpn-instance A
 ip address 10.1.1.2 24
 quit
```

PE2：

```
system-view
ip vpn-instance A
 ipv4-family
  route-distinguisher 65001:100
  vpn-target 65001:100 export-extcommunity
  vpn-target 65001:100 import-extcommunity
  quit
 quit
ip vpn-instance B
 ipv4-family
  route-distinguisher 65001:200
  vpn-target 65001:200 export-extcommunity
  vpn-target 65001:200 import-extcommunity
  quit
 quit
interface GigabitEthernet0/0/0
 ip binding vpn-instance A
 ip address 10.2.2.1 24
 quit
interface GigabitEthernet0/0/2
 ip binding vpn-instance B
 ip address 10.3.3.1 24
 quit
```

`ip vpn-instance A` 创建本地 VRF，名字本地有效；`ipv4-family` 进入 VRF 的 IPv4 地址族视图，RD/RT 配在这里。两端 VRF A 的 RT 必须匹配（都 `65001:100`），RD 可以相同（本实验 A 两站点前缀不同不冲突）；B 用 `65001:200`，让 B 的 `192.168.1.0/24` 与 A 总部的同前缀以不同 RD 共存。接口必须先绑定再配 IP，否则地址会被清掉；一个接口只能绑一个 VRF。

验证：`display ip vpn-instance` 能看到 A（及 B）的 RD 与绑定接口；`display ip routing-table vpn-instance A` 在 PE1 有直连 `10.1.1.0/24`，在 PE2 有直连 `10.2.2.0/24`，B 有直连 `10.3.3.0/24`。这些网段不出现在全局路由表。

### 7.5 第 3 步：CE 配置与 PE-CE 静态路由

CE1：

```
system-view
sysname CE1
interface GigabitEthernet0/0/0
 ip address 10.1.1.1 24
interface GigabitEthernet0/0/1
 ip address 192.168.1.1 24
quit
ip route-static 192.168.2.0 24 10.1.1.2
```

CE2：

```
system-view
sysname CE2
interface GigabitEthernet0/0/0
 ip address 10.2.2.2 24
interface GigabitEthernet0/0/1
 ip address 192.168.2.1 24
quit
ip route-static 192.168.1.0 24 10.2.2.1
```

CE3：

```
system-view
sysname CE3
interface GigabitEthernet0/0/0
 ip address 10.3.3.2 24
interface GigabitEthernet0/0/1
 ip address 192.168.1.1 24
```

PE1：

```
ip route-static vpn-instance A 192.168.1.0 24 10.1.1.1
```

PE2：

```
ip route-static vpn-instance A 192.168.2.0 24 10.2.2.2
ip route-static vpn-instance B 192.168.1.0 24 10.3.3.2
```

CE 不需要懂 MPLS、VRF 或 BGP：CE1 去 A 分公司 `192.168.2.0/24` 经 PE1 的 VRF A 接口 `10.1.1.2`；CE2 去 A 总部 `192.168.1.0/24` 经 PE2 的 VRF A 接口 `10.2.2.1`；CE3 只有直连网段。PE 上 `ip route-static vpn-instance A ...` 写入 VRF A 路由表；如果不带 `vpn-instance`，路由会写进全局路由表，下一跳 `10.1.1.1` 在全局不可达，也不会被 `ipv4-family vpn-instance A` 引入 BGP。前缀写错（如把 `192.168.2.0` 写成 `192.168.3.0`）是常见故障，排错先查 VRF 路由表。

验证：PE1 的 VRF A 有静态 `192.168.1.0/24` 与直连 `10.1.1.0/24`；PE2 的 VRF A 有静态 `192.168.2.0/24`，VRF B 有静态 `192.168.1.0/24`。此时 PC1 只通本地网关，跨站点还不通。

### 7.6 第 4 步：PE 之间的 MP-BGP

PE1：

```
bgp 65001
 router-id 1.1.1.1
 peer 10.255.0.3 as-number 65001
 peer 10.255.0.3 connect-interface LoopBack0
 ipv4-family vpnv4
  peer 10.255.0.3 enable
  quit
 ipv4-family vpn-instance A
  import-route static
  quit
 quit
```

PE2：

```
bgp 65001
 router-id 3.3.3.3
 peer 10.255.0.1 as-number 65001
 peer 10.255.0.1 connect-interface LoopBack0
 ipv4-family vpnv4
  peer 10.255.0.1 enable
  quit
 ipv4-family vpn-instance A
  import-route static
  quit
 ipv4-family vpn-instance B
  import-route static
  quit
 quit
```

两端 AS 相同是 iBGP；`connect-interface LoopBack0` 指定更新源，所以对端 LoopBack 必须 IGP 可达且有外层 LSP。默认 BGP 不在 VPNv4 地址族交换路由，必须进入 `ipv4-family vpnv4` 执行 `peer x enable`，否则 VPNv4 邻居建不起来。`ipv4-family vpn-instance A` 进入 VRF A 的 BGP 地址族，`import-route static` 把 VRF 静态路由引入 BGP，PE 随后为它们分配内层标签并生成 VPNv4 路由发布。若 PE-CE 跑 BGP，则在这个视图里 `peer <CE地址> as-number <客户AS>`，而不是 `import-route`。PE1 只有 VRF A，PE2 发布的 RT `65001:200` 路由不会被 PE1 导入任意 VRF，这是隔离的正常现象。

### 7.7 第 5 步：验证控制平面与转发平面

```
display bgp vpnv4 all peer
display bgp vpnv4 all routing-table
display ip routing-table vpn-instance A
display ip routing-table vpn-instance B
display mpls lsp
```

PE1 上执行前两项和 VRF A 的路由表命令，PE2 上执行前两项以及 VRF A、VRF B 的路由表命令。预期：

- VPNv4 邻居 `10.255.0.3` / `10.255.0.1` 状态 `Established`。
- PE1 的 VPNv4 表能看到 `65001:100:192.168.2.0/24`（从 PE2 学来），条目带 RT 和内层标签；PE2 能看到 `65001:100:192.168.1.0/24`（从 PE1 学来）以及本地 A 分公司、B 站点路由。**PE2 上重点看两条前缀相同、RD 不同的路由**：`65001:100:192.168.1.0/24` 与 `65001:200:192.168.1.0/24` 共存，分别属于客户 A 总部和客户 B；不同版本显示格式不同，可能把 RD 与前缀分列。
- PE1 的 VRF A：`192.168.1.0/24` 为本地静态；`192.168.2.0/24` 协议 `IBGP`，下一跳 `10.255.0.3`。下一跳可能显示 BGP 原始下一跳并带 `Flags=R`（Relay），表示需要递归到 IGP 和 LSP，属于正常现象。
- PE2 的 VRF A：`192.168.2.0/24` 本地静态，`192.168.1.0/24` 为 IBGP、下一跳 `10.255.0.1`（A 总部）。PE2 的 VRF B：只有 B 的 `192.168.1.0/24` 静态和 `10.3.3.0/24` 直连，**没有 A 的 `192.168.2.0/24`**。同一个 `192.168.1.0/24` 在 VRF A 指向 PE1、在 VRF B 指向 CE3（`10.3.3.2`），这就是 VRF 隔离 + RD 区分 + RT 筛选的证据。
- `display mpls lsp`：PE1 有去 `10.255.0.3/32` 的 LDP 外层 LSP，以及带 `Vrf` 字段的 BGP LSP（如 `192.168.2.0/24` 对应 VRF A 的内层标签）；PE2 有去 `10.255.0.1/32` 的 LDP LSP 和带 `Vrf A`、`Vrf B` 的 BGP LSP。P 上只有 LDP LSP，没有 `Vrf` 表项，`display ip routing-table` 只有 10.x/10.255.x 骨干路由，**没有任何 192.168.x 客户路由**。

连通性测试：

```
PC1> ping 192.168.2.10
PC3> ping 192.168.1.1
<PE2> ping -vpn-instance B 192.168.1.11
```

PC1 ping PC2 应通（首包可能因 ARP 超时），PC2 ping `192.168.1.10` 回程也应通；PC3 ping 网关通；PE2 在 VRF B 内 ping PC3 通。tracert 的跳地址可能是各设备的入接口或 VRF 接口地址（例如出口 PE 回 ICMP 超时时用 `10.2.2.1` 作为源），MPLS 域内跳数是否显示取决于 TTL 传播设置，路径正确看逻辑拓扑，不要死记某一跳 IP。

隔离测试的注意点：不要在 PC1 上 ping PC3（`192.168.1.11`），PC1 与 PC3 同在 `192.168.1.0/24`，PC1 会直接本地 ARP，包根本不会进 PE，失败不能证明 VPN 隔离。PC2 ping `192.168.1.11` 也不通，但那只是把包送到 A 总部 LAN 后找不到主机。可靠证据是 PE2 的两张 VRF 路由表和 VPNv4 表。

### 7.8 第 6 步：抓包看两层标签与 PHP

让 PC1 持续 ping PC2，Wireshark 过滤 `mpls` 或 `eth.type == 0x8847`，抓 PE1 的 GE0/0/1（面向 P）和 P 的 GE0/0/1（面向 PE2）：

| 抓包链路 | PC1 → PC2（正向） | PC2 → PC1（反向） |
|---|---|---|
| PE1—P 链路 | 两层：外层 LDP（去 PE2）+ 内层 BGP | 只有内层：P 已对去 PE1 的外层 LSP 执行 PHP |
| P—PE2 链路 | 只有内层：P 对去 PE2 的外层 LSP 执行 PHP | 两层：外层 LDP（去 PE1）+ 内层 BGP |

P 在入接口收到两层标签、查外层 LFIB，出接口前弹出外层，内层 BGP 标签原样保留给 PE2；PE2 收到单层内层标签后查 ILM，弹出内层，再按 VRF A 路由表把纯 IP 包发给 CE2。如果 P→PE2 仍是两层标签，先看 P 的 `display mpls lsp` 中去 `10.255.0.3/32` 的出标签是否为 `3` 或 `NULL`；若设备配置了显式空标签 0，会看到外层标签 0 加内层标签，用于携带 QoS，属于正常行为。

### 7.9 排错清单与常见故障

| 现象 | 优先检查什么 | 处理 / 命令 |
|---|---|---|
| OSPF 邻居不是 Full | 接口地址、掩码、`network`、接口状态 | `display ospf peer brief` |
| LDP 会话不是 Operational | LoopBack 是否被 IGP 通告且互通、接口是否同时有 `mpls` 和 `mpls ldp`、LSR ID 是否冲突 | `display mpls ldp session`、`display current-configuration interface` |
| 没有去对端 LoopBack 的 LSP | LoopBack `/32` 路由是否存在、`lsp-trigger all` 是否误配到 `[mpls-ldp]` | 在 `[mpls]` 视图重配；`display mpls lsp` |
| VPNv4 邻居不是 Established | 对端 LoopBack 可达性、`connect-interface`、AS 号、是否 `peer x enable`、router-id 冲突 | `display bgp vpnv4 all peer` |
| VPNv4 邻居正常但学不到 VPNv4 路由 | 是否 `import-route static`、静态路由是否漏配或前缀写错、两端 RT 是否匹配 | 对照 VRF 路由表与 VPNv4 表 |
| VPNv4 有路由但 VRF 路由表没有 | Import RT 与对端 Export RT 不匹配、只配了 export 没配 import | `display ip routing-table vpn-instance A` |
| VRF 有路由但 PC 不通 | CE 回程路由、PC 网关、先配 IP 后绑定导致地址被清空、ARP 首包超时 | `display ip routing-table vpn-instance A` 与 CE 路由表 |
| PE 上 `ping -vpn-instance A` 探测对端客户 LAN 不通 | 回程路由不存在：PE 的源地址可能是 VRF 接口地址，对端没有回该地址的路由 | 用两端 PC 互 ping 验收，不要用 PE ping 对端客户 LAN |
| 关闭模拟器后配置丢失 | eNSP 不自动保存配置 | 每台设备 `save` 并保存拓扑 |

## 8. 考点与必背

| 等级 | 要掌握的内容 |
|---|---|
| **★★★ 必须背** | VRF 隔离路由表与接口；RD 64 位，保证 VPNv4 前缀唯一、不参与选路；RT 64 位扩展团体，Export 打标、Import 匹配决定路由进哪个 VRF、不参与选路；MP-BGP VPNv4 地址族（AFI 1、SAFI 128）；CE/PE/P 分工（P 不感知 VPN）；两层标签分工（外层 LDP 到对端 PE，内层 BGP 标识 VRF，入口 PE 使用出口 PE 分配的标签）；PHP 弹外层；PE 三类表（全局路由表、VRF 路由表、标签表）；配置四步（建 VRF 配 RD/RT、绑定接口、VPNv4 邻居 enable、VRF 地址族 import-route）；`ip route-static vpn-instance`；先绑定再配 IP |
| **★★ 会用** | `ip vpn-instance` + `ipv4-family`、`ip binding vpn-instance`、`route-distinguisher`、`vpn-target ... export/import-extcommunity`、`ipv4-family vpnv4`、`peer x enable`、`ipv4-family vpn-instance`、`import-route static`、`lsp-trigger all` 在 `[mpls]` 视图；`display ip vpn-instance`、`display ip routing-table vpn-instance`、`display bgp vpnv4 all peer/routing-table`、`display mpls lsp`；VRP8 与旧版命令差异 |
| **★ 了解** | RFC 2547 → RFC 4364；重叠模型与对等模型；Hub-Spoke、Extranet 用 RT 实现；跨域 MPLS VPN 的 Option A/B/C；RR 的 `undo policy vpn-target`；MPLS L2VPN（VLL/VPLS）与 EVPN（Day 26）；TTL 传播对 traceroute 的影响 |

### 8.1 记忆口诀

- `VRF 管隔离，RD 管唯一，RT 管给谁`：VRF 是表，RD 是前缀的一部分，RT 决定路由导入哪个 VRF。
- `RD 不进选路，RT 不选路只导入导出，数据面两样都不看`：RD/RT 只在控制平面，转发靠 VRF 和内层标签。
- `外层送到 PE，内层认准 VRF；压栈先内后外，弹栈先外后内`：两层标签的顺序与分工。
- `CE 不懂 VPN，PE 是大脑，P 只换外层标签`：复杂逻辑全在边缘。
- `先绑定再配 IP，静态路由带 vpn-instance，邻居要 enable，VRF 路由要 import-route`：PE 配置高频失分点。
- `lsp-trigger all 进 [mpls]，不进 [mpls-ldp]`：先敲 `mpls` 再配触发策略。

### 8.2 高频易错点清单

| <span class="mark-bad">常见误解</span> | <span class="mark-good">正确理解</span> |
|---|---|
| RD 决定路由进入哪个 VRF | RD 只保证 VPNv4 前缀唯一、不参与选路；决定导入哪个 VRF 的是 RT 匹配 |
| RT 相同才能互通，所有 VRF 的 RT 都要配成一样 | 本端 Export RT 与对端 Import RT 有交集即可；不同组合可做 Hub-Spoke 与隔离 |
| RD 或 RT 会出现在数据包里用来区分客户 | 数据面只有两层标签和 VRF 查表，没有 RD/RT；RD/RT 只在控制平面 |
| P 路由器要保存客户 VRF 路由表或为每个 VPN 建 VRF | P 只跑 IGP 和 LDP，只看外层标签转发，不感知 VPN，不需要 BGP |
| 内层标签是 LDP 分配的 | 内层标签由出口 PE 通过 MP-BGP 分配并通告；外层才是 LDP 分配 |
| 入口 PE 使用自己分配的标签发往对端 | 每个出口 PE 为自己本地 VPN 路由分配标签，入口 PE 使用从出口 PE 学到的标签 |
| 配了 VRF 和 RD/RT 就能互通 | 还要在 `ipv4-family vpnv4` 下 `peer x enable`，并在 `ipv4-family vpn-instance` 下 `import-route` |
| 接口先配 IP 再绑定 VRF 也一样 | 绑定 VRF 会清掉接口原 IP，必须先 `ip binding vpn-instance` 再配 `ip address` |
| PE-CE 静态路由用普通 `ip route-static` 就行 | 进 VRF 要写 `ip route-static vpn-instance <名称> ...`，否则写进全局路由表 |
| 同网段两台 PC ping 不通就证明隔离生效 | 同网段先做本地 ARP，不经过 VPN；隔离要用跨网段测试和 VRF/VPNv4 表项验证 |
| `ip vrf A` 和 `lsp-trigger all` 可照老文档随便放 | eNSP AR 的 VRP8 用 `ip vpn-instance` + `ipv4-family` + `route-distinguisher` + `vpn-target`；`lsp-trigger all` 只在 `[mpls]` 视图 |

:::exam 考试速记
概念题抓住「VRF 隔离、RD 唯一不选路、RT 匹配管导入，数据面只有两层标签」；配置题注意 `ip binding vpn-instance` 在 `ip address` 之前、PE 之间要在 `ipv4-family vpnv4` 下 `peer x enable`、PE-CE 静态路由要带 `vpn-instance`、VRF 路由要 `import-route` 进 BGP 才会变成 VPNv4 发布。数据面题记住「外层 LDP、内层 BGP、P 只看外层、倒数第二跳 PHP 弹外层、出口 PE 查内层标签交 VRF」，并记住内层标签由出口 PE 分配、入口 PE 使用；版本题注意 eNSP AR 的 VRP8 命令名与旧版不同。
:::

## 9. 自测题（3 题） {#quiz}

**1.【单选】** 运营商在同一张 MPLS 骨干网上承载两家客户：PE1 的 VRF A 从 CE 学到 `192.168.1.0/24`，配置 RD `65001:100`；PE2 的 VRF B 也学到 `192.168.1.0/24`，配置 RD `65001:200`。关于 RD 和 RT 的说法正确的是：

A. RD 决定 VPNv4 路由被导入哪个 VRF，RT 用于保证前缀唯一  
B. RD 用于保证不同 VRF 中相同 IPv4 前缀在 BGP 表中的唯一性，不参与选路；RT 是扩展团体属性，通过 Export/Import 匹配决定路由进入哪个 VRF  
C. RD 和 RT 都是 32 位，作用相同  
D. RT 参与 BGP 选路，Local_Pref 用于控制路由导入哪个 VRF

**2.【单选】** CE1 访问 CE2 的报文经过 PE1—P—PE2 的 MPLS 骨干网，下列说法正确的是：

A. P 路由器根据内层标签把报文转发给 PE2  
B. PE1 压入两层标签：外层是 LDP 分配的到 PE2 的标签，内层是 MP-BGP 分配的标识 VPN 路由的标签；P 只看外层标签，出口 PE 根据内层标签交给对应 VRF  
C. 内层标签由 LDP 分配，外层标签由 MP-BGP 分配  
D. PE2 收到报文后直接根据目的 IP 查公网路由表转发

**3.【多选】** 关于 MPLS VPN 的配置与角色，下列说法正确的有：

A. CE 设备不需要支持 MPLS VPN，只需像普通邻居一样与 PE 交换路由  
B. PE 上创建 VRF 后，接口要用 `ip binding vpn-instance` 绑定，且应在绑定之后再配置接口 IP 地址  
C. PE 之间需要在 BGP 的 `ipv4-family vpnv4` 视图下用 `peer x enable` 激活 VPNv4 对等体，且 VRF 里的路由要通过 `import-route` 引入 BGP 才会生成 VPNv4 路由发布给对端 PE  
D. P 路由器上必须为每个 VPN 创建对应的 VRF 实例

## 自测题答案与解析 {#quiz-answers}

**1. 答案：B。** RD 是 64 位，用于把 IPv4 前缀变成唯一的 VPNv4 前缀，不参与选路；RT 是 64 位扩展团体属性，通过 Export/Import 匹配控制路由导入哪个 VRF，B 正确。A 把两者作用说反；C 错在两者都是 64 位且作用不同，并非 32 位、作用相同；D 错在 RT 不参与选路。

**2. 答案：B。** PE1 压入两层标签：外层由 LDP 分配（把包送到 PE2），内层由 MP-BGP 分配（标识 VPN 路由/VRF）；P 只看外层标签做标签交换，出口 PE 根据内层标签找到 VRF 转发，B 正确。A 错在 P 不看内层；C 把内外层分配者说反；D 错在 PE2 收到后按内层标签交给 VRF，而不是查公网路由表。

**3. 答案：A、B、C。** A 正确：CE 只把 PE 当普通邻居，不需要懂 MPLS VPN；B 正确：接口要先绑定 VRF 再配 IP，否则绑定会清掉地址；C 正确：VPNv4 邻居必须在 `ipv4-family vpnv4` 下 `peer x enable` 激活，VRF 路由也要 `import-route` 引入 BGP 才能变成 VPNv4 路由发布给对端。D 错误：P 路由器只跑 IGP 和 LDP，按外层标签转发，不需要也不应该为每个 VPN 建 VRF。

---

**下一章预告**：Day 25 讲 IPv6 进阶：地址类型（全球单播、链路本地、唯一本地、组播）、NDP（Neighbor Discovery Protocol，邻居发现协议）、SLAAC（Stateless Address Autoconfiguration，无状态地址自动配置）、OSPFv3（Open Shortest Path First version 3，开放最短路径优先第 3 版）、BGP4+（Multiprotocol Extensions for BGP-4，BGP-4 多协议扩展）与 GRE 过渡。Day 6 只学了 IPv6 地址写法，明天把 IPv6 的协议机制补齐，看看它和 IPv4 的对应关系（ARP → NDP、DHCP（Dynamic Host Configuration Protocol，动态主机配置协议） → SLAAC、OSPFv2（Open Shortest Path First version 2，开放最短路径优先第 2 版） → OSPFv3）。
