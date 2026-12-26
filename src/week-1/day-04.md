# Day 4 · 生成树 STP / RSTP / MSTP {#day-04}

<p class="chapter-sub">STP = Spanning Tree Protocol（生成树协议）<br/>RSTP = Rapid Spanning Tree Protocol（快速生成树协议）<br/>MSTP = Multiple Spanning Tree Protocol（多生成树协议）</p>

:::key 一句话记住
IP（Internet Protocol，互联网协议）包有 TTL（Time To Live，生存时间），绕圈总有消失的时候；以太网帧没有 TTL，物理上一旦成环，广播帧就会永远复制下去。STP（Spanning Tree Protocol，生成树协议）让交换机用 BPDU（Bridge Protocol Data Unit，桥协议数据单元）互相交换信息，逻辑上阻塞多余端口，把有环的物理拓扑剪成一棵无环的树；RSTP 把收敛压到秒级，MSTP 再让不同 VLAN（Virtual Local Area Network，虚拟局域网）按实例各走各的树。
:::

:::note 范围提示
生成树是园区以太网交换的基础内容，在 HCIA-Datacom 阶段就会接触；在 HCIP-Datacom 体系里，它属于园区网与二层高可用的基础，也是后续学习网关冗余、堆叠、园区网设计的前提。考试里常见的是概念选择题（根桥选举、端口角色、三个计时器、RSTP 与 MSTP 的区别）和命令辨析题。它紧接 Day 3 的 VLAN 与 Trunk：VLAN 解决“广播域怎么切”，今天的生成树解决“链路冗余了怎么不成环”，两件事合起来，二层网络才算真正可用。
:::

## 0. 今天要解决什么问题

远航贸易总部搬进新办公楼，财务部、研发部和销售部各有一台接入交换机，机房放两台汇聚交换机。网管小陈担心单点上联故障，于是给接入交换机各拉了两条上联，一条接汇聚 A、一条接汇聚 B；两台汇聚交换机之间也保留了一条互联链路。从“冗余”两个字看，这个设计没有问题。可设备上电后，财务部先报障：报销系统时断时续，打印机半天拿不到地址，能打开的网页过几秒又打不开。

小陈在一条上联上抓包，看到的是一模一样的 ARP（Address Resolution Protocol，地址解析协议）广播帧在反复出现，一秒几十帧，而且越来越多；登录交换机看 MAC（Media Access Control，介质访问控制）地址表，某台电脑的 MAC 一会儿出现在 GE0/0/1，一会儿出现在 GE0/0/2；交换机的 CPU（Central Processing Unit，中央处理器）占用也冲到很高。设备没有坏，是那几条“多出来”的网线在二层连成了环。

回忆 Day 1：IP 包头里有 TTL 字段，每经过一台路由器减 1，减到 0 就丢弃，所以三层的临时环路可以靠 TTL 自愈。以太网帧头里没有类似的东西——目的 MAC、源 MAC、类型、数据、校验，没有任何“寿命计数器”。交换机对广播帧的处理是“从除入端口以外的所有端口复制发出去”。一旦这些端口在物理上首尾相连，这一帧就会沿环走一圈回到起点，再被复制一遍，周而复始。

那把多余网线全拔掉行不行？不行，冗余本来就是为了断一条线时业务不中断。STP 的思路是：线可以都接上，但交换机之间互相商量，在每个时刻只让一部分端口转发数据，其余端口在逻辑上阻塞；当正在转发的链路断了，被阻塞的端口再顶上来。物理上有环，逻辑上永远是一棵无环的树——这就是“生成树”名字的由来。

学完这一章，应当能做到：

- 说清二层环路为什么会把网络拖垮，以及它和三层环路为什么不同；
- 独立完成根桥、根端口、指定端口、阻塞端口的选举，包括每一级平局怎么比；
- 记住 BPDU 的关键字段和三个计时器，能算出 802.1D 的收敛时间；
- 说清 RSTP 为什么快、三种状态和各类端口角色、边缘端口起什么作用；
- 说清 MSTP 的域与实例，说得清 BPDU 保护与根保护分别防什么；
- 会用华为命令查看和调整生成树，在实验里亲手制造一次环路、调整根桥、验证边缘端口。

## 1. 来历：从 Perlman 的分布式算法到 802.1D

20 世纪 80 年代，局域网从同轴电缆总线、集线器向网桥（Bridge）和交换机演进。网桥按 MAC 地址转发帧，接上就能透明地扩展网络，不需要改主机配置。但网桥和路由器不一样：路由器有 TTL、有路由协议，网桥什么都没有。一旦有人把两根网线多接了一根，形成环路，广播帧就会在网桥之间来回打转，整个局域网被拖垮。当时的土办法是拔线，网络越大越不可靠。

1985 年，在 DEC（Digital Equipment Corporation，数字设备公司）工作的 Radia Perlman 发表论文《An Algorithm for Distributed Computation of a Spanning Tree in an Extended LAN》，给出了一个不需要中心控制器的分布式算法：每台网桥周期性地发送配置消息，先选出一台“根”，再各自算出到根的最短路径；不在树上的端口只监听不转发。Perlman 后来常被称为“互联网之母”，她写的《Interconnections》也是网桥与路由领域的经典书。

1990 年，IEEE（Institute of Electrical and Electronics Engineers，电气与电子工程师协会）把这套机制标准化为 **IEEE 802.1D**，也就是我们今天说的 STP。标准里的默认参数——Hello 2 秒、Forward Delay 15 秒、Max Age 20 秒——是按网络直径不超过 7 台网桥来设计的；为了保证不同厂商设备互通，这些数值几十年几乎没变，也成了 STP 慢的根源。

后来的演进沿着两条线：

| 时间 | 标准或事件 | 解决了什么 |
|---|---|---|
| 1985 | Perlman 的分布式生成树论文（DEC） | 网桥可以自动把有环的 LAN 剪成无环树，不必人工拔线 |
| 1990 | IEEE 802.1D | STP 成为标准，根桥、端口角色、三个计时器沿用至今 |
| 2001 | IEEE 802.1w（RSTP） | 用协商代替干等计时器，收敛从几十秒缩短到秒级 |
| 2002 | IEEE 802.1s（MSTP） | VLAN 分组映射到实例，多棵树并行，冗余链路可以分担流量 |
| 2004 | IEEE 802.1D-2004 | 把 RSTP 合并进 802.1D，成为一份完整标准 |

为什么还要 MSTP？在 802.1D 和 RSTP 里，一台交换机无论有多少个 VLAN，都只算一棵树。三角形拓扑里阻塞一个端口，所有 VLAN 都只能绕开那条链路，那条链路的带宽就纯粹浪费了。厂商各自想过办法，比如按 VLAN 各算一棵树，但 VLAN 一多，实例数量和维护量都上去了。IEEE 802.1s 的做法是把多个 VLAN 打包映射到少量“实例”里，每个实例算一棵树：同一实例里的 VLAN 共享同一条路径，不同实例可以走不同的路径，既实现负载分担，又不至于每个 VLAN 都维护一棵树。

三者的关系可以记成一句话：**MSTP 包含 RSTP 的全部快速机制，RSTP 包含 STP 的选举规则，MSTP 只是在上面加了多实例**。华为交换机默认运行 MSTP；如果不配任何域参数，所有 VLAN 都在实例 0 里，行为上看起来和一棵普通的树没什么区别。

## 2. 术语逐个讲

这一章术语集中在“选谁当根、哪个口转发、等多久、怎么保护”四件事上，下面按三组来记。

### 2.1 选举与端口角色

:::term STP | Spanning Tree Protocol（生成树协议）
运行在二层交换机上的防环协议，由 IEEE 802.1D 定义。交换机之间交换 BPDU，选出一台根桥，把有环的物理拓扑剪成无环的树，不在树上的端口被逻辑阻塞。被阻塞的端口并没有坏，链路发生变化时它可以重新参与计算、接替转发。
:::

:::term BPDU | Bridge Protocol Data Unit（桥协议数据单元）
交换机之间交换生成树信息的报文，目的 MAC 是组播地址 01-80-C2-00-00-00。配置 BPDU 里装着根桥 ID、到根桥的开销、发送者桥 ID、发送端口 ID 和三个计时器；RSTP 还用标志位携带端口角色、提议与同意。在模拟器里抓包时过滤 `stp` 就能看到。
:::

:::term Bridge ID | Bridge Identifier（桥标识，常叫桥 ID）
一台交换机在生成树里的“身份证”，共 8 字节：2 字节优先级加 6 字节 MAC 地址。默认优先级 32768，可在 0 到 61440 之间按 4096 的步长修改。比较时先比优先级，小者更优；优先级相同再比 MAC，小者更优。桥 ID 最小的交换机当选根桥。
:::

:::term Root Bridge | Root Bridge（根桥）
整棵生成树的逻辑中心，也就是桥 ID 最小的交换机。根桥上的所有端口都是指定端口，全部处于转发状态；它也是配置 BPDU 的源头。根桥只由桥 ID 决定，和设备的型号、性能、带宽大小无关，所以工程上要手工指定，而不是靠默认值碰运气。
:::

:::term RP | Root Port（根端口）
非根交换机上通往根桥的开销最小的端口，每台非根交换机有且只有一个根端口。它是这台交换机接收根桥方向 BPDU 的端口，也是二层意义上认定的“上行口”。根桥自己不需要选根端口。
:::

:::term DP | Designated Port（指定端口）
每一条二层链路上负责向该链路转发 BPDU 和业务流量的端口，每条链路有且只有一个指定端口。根桥上的所有端口都是指定端口；非根交换机上，先选出根端口，剩下的端口按链路去竞争指定端口。既不是根端口也不是指定端口的端口会被阻塞，在 RSTP 中称为替代端口（Alternate Port）。
:::

### 2.2 开销与计时

:::term RPC | Root Path Cost（根路径开销）
从本端口所在交换机到根桥的路径总开销，等于沿路各入端口开销之和，数值越小说明越“近”。华为设备默认采用 IEEE 802.1t 的计算标准：10 Mb/s 为 2,000,000，100 Mb/s 为 200,000，1 Gb/s 为 20,000，10 Gb/s 为 2,000。比较端口时先看 RPC 大小，相同再比对端桥 ID 和端口 ID。
:::

:::term Timer | Hello Time · Max Age · Forward Delay（三个计时器）
Hello Time 默认 2 秒，根桥每隔 2 秒发出配置 BPDU，用来维持拓扑；Max Age 默认 20 秒，端口保存的 BPDU 超过这个时间没更新就认为失效，用来发现间接故障；Forward Delay 默认 15 秒，端口在 Listening 和 Learning 状态各停留这么久，等全网拓扑达成一致后再开始转发和学习 MAC。三个值由根桥在 BPDU 里下发，全网以根桥的取值为准。
:::

### 2.3 快速与多实例

:::term RSTP | Rapid Spanning Tree Protocol（快速生成树协议）
IEEE 802.1w 定义的生成树改进版，后来并入 IEEE 802.1D-2004。它保留了根桥、开销、桥 ID 这些选举规则，但把端口状态压缩成 Discarding、Learning、Forwarding 三种，新增替代端口、备份端口两种角色，用 P/A（Proposal/Agreement，提议/同意）握手机制让点对点链路上的端口不必等待计时器就能进入转发，收敛从几十秒缩短到秒级。
:::

:::term MSTP | Multiple Spanning Tree Protocol（多生成树协议）
IEEE 802.1s 定义，华为交换机的默认生成树模式。它把多个 VLAN 映射到多个生成树实例（MSTI = Multiple Spanning Tree Instance，多生成树实例），每个实例独立计算一棵树，不同实例的流量可以走不同路径；每个实例内部沿用 RSTP 的快速收敛、边缘端口等机制。未显式映射的 VLAN 默认都归实例 0。
:::

:::term MST Region | Multiple Spanning Tree Region（MST 域）
一组 MSTP 配置完全相同的交换机。域内设备必须具有相同的域名（region-name）、修订级别（revision-level）和 VLAN 到实例的映射表，三者缺一不可；BPDU 里会带配置摘要用于校验。对域外来说，整个域看起来像一台虚拟交换机，域与域之间通过实例 0（CIST = Common and Internal Spanning Tree，公共和内部生成树）互通。
:::

:::term Edge Port | Edge Port（边缘端口）
直接连接终端（电脑、服务器、打印机）而不连接交换机的端口。边缘端口在链路 Up 后立刻进入 Forwarding，不经过等待计时器，也不会因为终端插拔引发全网拓扑变更；它不参与生成树计算。它的前提是这个口后面真的只有终端，所以通常要和 BPDU 保护一起使用。
:::

把上面这些词串起来：交换机用 BPDU 亮出手里的桥 ID，比出根桥；每台非根交换机按 RPC 选出一个根端口，每条链路选出一个指定端口，剩下的端口被阻塞。STP 用三个计时器慢慢等；RSTP 用 P/A 握手和边缘端口把手等待省掉；MSTP 再把一棵树扩展成每个实例一棵树。

## 3. 核心机制一：环路是怎么把网络拖垮的

### 3.1 三种典型故障

环路的危害在教材里有标准的三条，每一条都对应一个可以直接观察到的现象：

| 危害 | 发生的机制 | 现场会看到什么 |
|---|---|---|
| **广播风暴** | 广播帧（如 ARP 请求、DHCP Discover）从交换机的所有其他端口复制出去，环上的帧绕一圈回来又被复制，数量呈指数增长 | 抓包软件里同一个帧反复出现，带宽被占满，交换机 CPU 升高，管理界面卡顿甚至登录不上 |
| **MAC 地址表震荡** | 交换机根据“源 MAC 从哪个口进来”学习表项；同一个源发出的帧绕环后从另一个口进来，表项就被反复改写 | 同一个 MAC 在多个端口之间来回跳，单播转发忽通忽断，设备可能打印 MAC 漂移日志 |
| **重复帧** | 同一份数据沿不同路径或绕环多次到达目的主机 | 同一内容收到多份，业务时好时坏；DHCP 场景里客户端可能收到多个服务器的回应 |

广播风暴是最先让人感觉到的，也是危害最大的：它把三台交换机之间链路的可用带宽全部吃掉，并且把大量广播帧送到每台交换机的 CPU 去处理。MAC 地址表震荡和重复帧往往被风暴掩盖，但即使风暴不严重，只要环路存在，单播的转发位置也会变得不可信。

### 3.2 为什么三层不怕、二层怕

| 对比项 | 三层 IP 转发 | 二层以太网交换 |
|---|---|---|
| 防环字段 | IP 头有 TTL，每跳减 1，到 0 丢包并回 ICMP 超时报文 | 以太网帧头没有 TTL，也没有跳数限制 |
| 广播/未知单播的处理 | 路由器不转发广播，按路由表逐跳转发 | 交换机在同一 VLAN 内泛洪，从除入端口外的所有端口复制 |
| 环路后果 | 临时环路会因 TTL 到期自然消失 | 广播帧永久循环并不断复制 |
| 防环机制 | 路由协议本身（如 OSPF 的 SPF、BGP 的 AS_Path）以及 TTL | 需要 STP/RSTP/MSTP 之类的专门协议 |

所以二层不是“没有 TTL 所以凑合用”，而是必须在协议层面额外加一个机制，把逻辑拓扑限制成一棵树，让任意两台设备之间只有一条活动路径。

### 3.3 STP 的解法：物理有环，逻辑成树

以三台交换机两两相连为例：

```
        SW1（根桥）
       /          \
   GE0/0/1      GE0/0/2
     |              |
   SW2 ------------ SW3
        GE0/0/2   GE0/0/1
      （SW3 的 GE0/0/1 被逻辑阻塞）

物理拓扑：三角形，有环        逻辑拓扑：SW1—SW2、SW1—SW3 两段，无环
```

STP 的收敛过程是分布式的，没有一台“总指挥”：

1. 所有交换机一开始都认为自己是根桥，各自从端口发出根桥 ID 为自己桥 ID、开销为 0 的 BPDU。
2. 收到更优的 BPDU 后，交换机承认对方，并把根桥 ID、开销等信息记下来，再从自己的指定端口往更下游发。
3. 根桥选出来之后，每台非根交换机选出根端口，每条链路选出指定端口；既不是根端口也不是指定端口的端口进入阻塞状态。
4. 阻塞端口不转发用户流量、不学习 MAC，但仍然接收 BPDU。它随时准备在活动路径失效时被重新选举。

阻塞端口是“待命”而不是“损坏”，这是后面看 `display stp brief` 时最重要的心态：看到 `ALTE DISCARDING` 先想到生成树在正常工作，而不是马上怀疑端口坏了。

## 4. 核心机制二：BPDU 与四步选举

### 4.1 BPDU 里装了什么

802.1D 的配置 BPDU 是交换机之间选举的全部依据，字段如下（长度按标准报文）：

| 字段 | 长度 | 说明 |
|---|---|---|
| 协议 ID、版本、类型 | 2 + 1 + 1 字节 | 协议 ID 固定 0x0000；版本 0 表示 STP、2 表示 RSTP、3 表示 MSTP；类型 0x00 是配置 BPDU、0x80 是 TCN BPDU、0x02 是 RSTP/MSTP 的 BPDU |
| 标志 Flags | 1 字节 | 802.1D 只用 TC（Topology Change，拓扑变更）与 TCA（Topology Change Acknowledgment，拓扑变更确认）位；RSTP/MSTP 还用来携带端口角色、Proposal、Agreement、Learning、Forwarding |
| 根桥 ID Root ID | 8 字节 | 发送者认为的当前根桥的桥 ID |
| 根路径开销 RPC | 4 字节 | 发送者所在交换机到根桥的路径开销 |
| 发送者桥 ID | 8 字节 | 发出这个 BPDU 的交换机自己的桥 ID |
| 发送者端口 ID | 2 字节 | 4 位端口优先级加 12 位端口号，默认端口优先级 128，步长 16；端口号小的优先 |
| Message Age | 2 字节 | 这个 BPDU 已经“走”了多久，根桥刚发出时为 0 |
| Max Age、Hello Time、Forward Delay | 各 2 字节 | 三个计时器，以根桥的数值为准 |

看 BPDU 时的几个要点：

- **BPDU 不穿越交换机。** 交换机终结收到的配置 BPDU，不会原样转发；每个指定端口每 2 秒按自己掌握的根桥信息发送一份新的配置 BPDU，非根交换机不会从根端口把 BPDU 发回去。
- **根桥的三条铁证**：一台设备自己的 `Root ID` 等于自己的 `Bridge ID`、`RPC` 为 0、发出的配置 BPDU `Message Age` 为 0。满足这三点，它就是根桥。
- **MSTP 的 BPDU 更长**：除了公共部分，还带有域名、修订级别、配置摘要和与 CIST 相关的字段，用来判断邻居是不是在同一个域里。

### 4.2 选举第 1 步：选根桥

全网桥 ID 最小的交换机当选根桥。比较顺序固定为：

1. 先比**优先级**，数值小的胜出。默认 32768；可配范围 0–61440，必须是 4096 的整数倍。
2. 优先级相同，再比 **MAC 地址**，数值小的胜出。

例如三台交换机都用默认优先级 32768，MAC 分别为 00E0-FC00-0001、00E0-FC00-0002、00E0-FC00-0003，那么第一台就是根桥。如果把第二台的优先级改成 4096，第二台立刻成为根桥；如果把第一台也改成 4096，两者优先级相同，再比 MAC，第一台仍然胜出。

华为提供了两条省事的命令：`stp root primary` 把本机优先级设成 0，`stp root secondary` 设成 4096。注意如果两台设备都被配成 primary，优先级都是 0，最终仍要按 MAC 比大小，所以主备根桥应当分别配 primary 和 secondary。

### 4.3 选举第 2 步：每台非根交换机选根端口

每台非根交换机有且只有一个根端口，选举看的是“从哪个口出去到根桥最划算”。每个端口拿到邻桌发来的 BPDU 后，会把 BPDU 里的 RPC 加上**本端口自己的开销**，得到经过这个口到根桥的总开销。比较顺序是：

1. **根路径开销 RPC 最小**；
2. RPC 相同，比收到 BPDU 里的**对端桥 ID**，小者优；
3. 仍相同，比**对端端口 ID**（发送这个 BPDU 的端口），小者优；
4. 仍相同，比**本端端口 ID**，小者优。

这里的“对端”指的是给本机发 BPDU 的那台指定交换机。前两条最好记成一条链：`RPC → 对端桥 ID → 对端端口 ID → 本端端口 ID`，从小到大，能比出唯一结果为止。

### 4.4 选举第 3 步：每条链路选指定端口

每一条二层链路（网段）上必须有且只有一个指定端口，由它向这段链路转发 BPDU 和业务数据。规则是：

- **根桥上的所有端口都是指定端口**，不用竞争。
- 其他链路上，比较链路两端端口各自“到根桥的总开销”，小的一侧成为指定端口；若相同，比两侧交换机的桥 ID，小者优；再相同，比端口 ID。
- 一条链路上若一端是指定端口，另一端要么是根端口，要么被阻塞；不会出现两端都是根端口的情况。

### 4.5 选举第 4 步：剩下的端口阻塞

既不是根端口也不是指定端口的端口，进入阻塞状态（Blocking）。在 802.1D 里它不转发、不学习 MAC，只接收 BPDU；在 RSTP 里它通常被称为替代端口（Alternate Port）。被阻塞的端口仍然保存着收到的 BPDU，一旦当前路径失效或者收到更优的 BPDU，它会重新参与选举。

### 4.6 完整例子：三台交换机组成三角形

假设三台交换机优先级都是 32768，MAC 依次为 00E0-FC00-0001、00E0-FC00-0002、00E0-FC00-0003，链路全为千兆，默认开销 20000：

```
                  SW1（根桥，32768.00E0-FC00-0001）
              GE0/0/1                   GE0/0/2
                /                           \
      GE0/0/1 /                               \ GE0/0/2
              SW2 --------------------------- SW3
                   GE0/0/2           GE0/0/1
                （SW3 的 GE0/0/1 被逻辑阻塞）

连线对应：SW1 GE0/0/1—SW2 GE0/0/1，SW1 GE0/0/2—SW3 GE0/0/2，SW2 GE0/0/2—SW3 GE0/0/1。
```

用一张表说明每条链路两端的角色：

| 链路 | SW1 侧 | SW2 侧 | SW3 侧 | 结果 |
|---|---|---|---|---|
| SW1—SW2 | GE0/0/1：DESI，转发 | GE0/0/1：ROOT，转发（RPC=20000） | — | 活动链路 |
| SW1—SW3 | GE0/0/2：DESI，转发 | — | GE0/0/2：ROOT，转发（RPC=20000） | 活动链路 |
| SW2—SW3 | — | GE0/0/2：DESI，转发 | GE0/0/1：ALTE，阻塞 | 逻辑断开 |

一步步看：

- SW1 优先级与 SW2、SW3 相同，但 MAC 最小，当选根桥，两个互联口都是指定端口。
- SW2 从 GE0/0/1 直连根桥，RPC 是 20000；从 GE0/0/2 经 SW3 到根桥，开销是 40000。所以 GE0/0/1 选为根端口。
- SW3 同理，直连 SW1 的 GE0/0/2 是根端口，RPC 为 20000。
- 剩下的 SW2—SW3 链路：SW2 到根桥的总开销是 20000，SW3 经这条链路到根桥的总开销是 40000，SW2 更优，所以 SW2 的 GE0/0/2 成为指定端口。
- SW3 的 GE0/0/1 既不是根端口，也没有争到指定端口，进入阻塞。

另外一种常见场景是两台交换机之间拉了两条并行网线，又没有做链路聚合：SW1 为根桥，SW2 的两个口到根桥的开销都是 20000，按“本端端口 ID 小者优”，GE0/0/1 成为根端口，GE0/0/2 被阻塞。此时两条网线里只有一条在转发——**若想两条同时用，应该配置链路聚合，而不是指望 STP**。

## 5. 核心机制三：端口状态、三个计时器与拓扑变更

### 5.1 端口状态机

802.1D 共有五种端口状态，每种状态允许做的事情不同：

| 状态 | 收 BPDU | 发 BPDU | 学 MAC | 转发用户数据 | 说明 |
|---|---|---|---|---|---|
| Disabled | 否 | 否 | 否 | 否 | 端口被关闭，或链路未接通 |
| Blocking | 是 | 否 | 否 | 否 | 阻塞状态，只监听 BPDU，等待是否被选为根端口或指定端口 |
| Listening | 是 | 是 | 否 | 否 | 开始参与选举，但不学习、不转发，停留一个 Forward Delay（15 秒） |
| Learning | 是 | 是 | 是 | 否 | 学习源 MAC 构建地址表，仍不转发，再停留一个 Forward Delay（15 秒） |
| Forwarding | 是 | 是 | 是 | 是 | 正常转发 |

端口从开始工作到真正转发用户流量，典型路径是 `Blocking → Listening（15 秒）→ Learning（15 秒）→ Forwarding`。也就是说，一台电脑插到没有配边缘端口的交换机上，通常要等 30 秒左右才能正常上网。

为什么要绕这两圈？Listening 是为了让 BPDU 在新的拓扑上充分传播，确保没有别的交换机在同时把这条链路当阻塞口，避免出现两处同时转发形成临时环路；Learning 是为了先把源 MAC 学进地址表，等开始转发时少泛洪一些未知单播。

### 5.2 三个计时器

| 计时器 | 默认值 | 作用 | 谁的值生效 |
|---|---|---|---|
| **Hello Time** | 2 秒 | 根桥每隔这么久发一次配置 BPDU，也用作邻居存活的判断节奏 | 根桥的值写进 BPDU，全网跟随 |
| **Max Age** | 20 秒 | 端口上的 BPDU 超过这么久没有更新就失效，用来发现“不是直连链路断了”的间接故障 | 同上 |
| **Forward Delay** | 15 秒 | 端口在 Listening 和 Learning 各停留的时间，保证拓扑同步 | 同上 |

几个考点和常识：

- 三个计时器是**由根桥决定**的。非根交换机上手工配了不同的值，也不会按自己的来；抓包看到的 BPDU 里带的就是根桥的数值。
- 标准把默认值固定死，是为了兼容早期实现。即使现在的网络直径只有两台交换机，STP 也要按 7 台网桥的保守值去等。
- 在华为设备上可以用 `stp timer hello`、`stp timer max-age`、`stp timer forward-delay` 调整，但除非有明确设计，不建议改大改小；调错计时器会带来震荡甚至临时环路。

### 5.3 收敛时间：慢在哪

把计时器代进几种典型场景，就能算出 802.1D 的收敛时间：

| 场景 | 要等的计时器 | 大致时间 |
|---|---|---|
| 终端插到未配边缘端口的接口 | Listening 15 秒 + Learning 15 秒 | 约 30 秒 |
| 根端口的直连链路故障，阻塞口接替 | 接替口进 Listening 15 秒 + Learning 15 秒 | 约 30 秒 |
| 上游设备故障，本机 BPDU 中断（间接故障） | Max Age 20 秒 + Listening 15 秒 + Learning 15 秒 | 约 50 秒 |
| 交换机刚启动重新选举 | 根桥选举 + 端口状态迁移 | 30–50 秒 |

慢的原因不是 CPU 慢，而是机制决定的：STP 没有“我要切换”的握手，也没有链路故障之外的快速失效通知，任何可能改变活动拓扑的事件都必须等计时器走完，才能保证全网对于“现在谁该转发、谁该阻塞”达成一致。

### 5.4 拓扑变更：TCN 与 TC

端口状态真正发生变化时，STP 还要处理地址表老化问题。如果某台主机从交换机 A 的端口挪到了交换机 B，A 和沿途交换机的 MAC 地址表里还留着旧端口，发往该主机的帧会被送错地方，直到老表项老化（默认 300 秒）为止。

802.1D 的处理流程是：

1. 交换机检测到拓扑变化（例如某个转发端口 Down 了，或者某个端口变成了 Forwarding），从自己的根端口向根桥方向发送 **TCN**（Topology Change Notification，拓扑变更通知）BPDU，每 Hello 时间发一次，直到收到上游的 TCA（Topology Change Acknowledgment，拓扑变更确认）。
2. 根桥收到 TCN 后，在之后一段时间（Max Age + Forward Delay，即 35 秒）发出的配置 BPDU 里把 **TC** 标志置位。
3. 所有交换机收到带 TC 标志的 BPDU 后，把 MAC 地址表的老化时间临时缩短为 Forward Delay（15 秒），让旧表项尽快过期，重新泛洪学习。

这套机制能解决问题，但代价是每次拓扑变化都会带来一段时间的泛洪。如果链路质量不好反复震荡，TCN 一个接一个，网络就会长时间处于泛洪状态。RSTP 后来把这块也做了优化：TC 只在非边缘端口进入 Forwarding 时产生，并沿树快速传播，收到 TC 的交换机直接刷新（删除）相应端口之外的 MAC 表项，不再靠长时间泛洪“熬”过去。

### 5.5 RSTP：把「等计时器」改成「握手确认」

802.1D 的慢，根源在于它是「被动等待」：端口想转发，必须等够两个 Forward Delay，等全网对拓扑达成一致。2001 年发布的 **802.1w**（RSTP，Rapid Spanning Tree Protocol，快速生成树协议）改了思路——**不等时间，改为相邻交换机之间主动握手**。它和 802.1D 一样是生成树，只是收敛快得多，在华为交换机上对应 `stp mode rstp`。

RSTP 的第一处改动是**端口角色**。802.1D 只有根端口、指定端口和阻塞端口三种；RSTP 把「阻塞」拆成两种有明确含义的备份角色：

| 角色 | 含义 | 什么时候出现 |
|---|---|---|
| Root Port（根端口，RP） | 本机去根桥开销最小的端口 | 每台非根交换机一个 |
| Designated Port（指定端口，DP） | 本网段负责向根桥方向转发、并发送 BPDU 的端口 | 每条链路一个 |
| Alternate Port（替代端口，AP） | 收到的 BPDU 来自「别的交换机」，是根端口的备份 | 某端口收到比自己根端口更优的 BPDU，但本机在别的口上已经有更好的路径 |
| Backup Port（备份端口，BP） | 收到的 BPDU 来自「本机自己的另一个端口」，是指定端口的备份 | 一台交换机用两个端口接到同一个共享网段（如经集线器） |

第二处改动是**端口状态**从 5 种压缩成 3 种：Discarding（不学习、不转发，相当于原来的 Disabled、Blocking、Listening 合并）、Learning（学 MAC、不转发）、Forwarding（正常转发）。角色和状态是两回事：Alternate 端口和 Backup 端口永远停在 Discarding；根端口、指定端口才可能在 Learning 和 Forwarding 之间迁移。

第三处、也是最关键的改动是 **P/A（Proposal / Agreement，提议 / 同意）机制**。RSTP 的 BPDU 里带了标志位，可以携带「Proposal」和「Agreement」：

1. 交换机刚启动，或者一条链路刚接通时，它的指定端口以 Discarding 状态发出带 **Proposal** 置位的 BPDU，意思是「我这边想立刻转发，你同意吗？同意之前先把你其他口都堵上，别出环」。
2. 下游交换机收到 Proposal 后，把**除收到 Proposal 的端口和边缘端口之外**的所有端口先进入 Discarding（这一步叫同步，sync），然后在这个根端口上回一个带 **Agreement** 置位的 BPDU，意思是「我这边已经堵好了，你转吧」。
3. 上游收到 Agreement，立刻把该指定端口置为 Forwarding；下游的根端口也在同步完成后直接进入 Forwarding。

这样，一次「提议—同意」的往返（毫秒级到几十毫秒级）就替代了两个 15 秒的 Forward Delay。逐段向下游推进，整条路径可以在很短时间内全部收敛，不再依赖网络直径和计时器。

第四处是**边缘端口**（Edge Port）。连终端的端口不可能接交换机、不会参与生成树，RSTP 允许把它配成边缘端口：链路一 Up 就直接进入 Forwarding，**省掉 30 秒等待**，而且端口 Up/Down 不会触发拓扑变更（终端开关机不应该让全网刷新 MAC 表）。华为设备在接口视图下配 `stp edged-port enable`。边缘端口一旦收到 BPDU，说明接的不是终端而是交换机，会退回普通端口参与生成树——为了防止有人私接交换机捣乱，可以再配全局的 **BPDU 保护**（`stp bpdu-protection`）：边缘端口收到 BPDU 时直接被置为 error-down，相当于把违规接入的端口关掉。

第五处是**拓扑变更（TC）的处理**。802.1D 需要 TCN 一路传到根桥、根桥再等 35 秒下发 TC；RSTP 不再绕道根桥：任何交换机检测到拓扑变更（非边缘端口进入 Forwarding，或端口状态变化），就直接从自己的根端口向外泛洪带 TC 置位的 BPDU，其他交换机收到后**直接删除除接收端口和边缘端口之外学到的 MAC 表项**，让流量按新拓扑重新学习。TC 的确认（TC Ack）由邻居在下一个 BPDU 里带回，发 TC 的交换机如果没收到确认会继续重发。整个刷新过程同样是「按跳传播」，不再等计时器。

最后要记住**兼容性**：RSTP 的 BPDU 和 802.1D 的 BPDU 结构兼容。如果 RSTP 端口收到了 802.1D 的 BPDU，该端口会退化为按 802.1D 的方式工作；一个网络里只要有一台老设备，整棵树的快速收敛就会打折扣。所以工程上要么全网统一 RSTP（或 MSTP），要么把老设备划到独立区域。

### 5.6 MSTP：多实例生成树，让不同 VLAN 走不同根桥

RSTP 解决了「快」的问题，但还有一个结构性的浪费：**所有 VLAN 共用一棵生成树**。在典型的双核心组网里，SW1、SW2 两台核心交换机互相冗余，接入交换机 SW3 同时上联 SW1 和 SW2。只跑一棵树时，无论怎么调，总有一条上联链路会被阻塞——要么 SW3→SW2 闲着，要么 SW3→SW1 闲着，两条上联永远只能「一主一备」，带宽利用率只有一半。

**MSTP**（Multiple Spanning Tree Protocol，多生成树协议，标准 **802.1s**，后来并入 802.1Q-2003）的思路是：**把 VLAN 分组映射到多个生成树实例（MSTI = Multiple Spanning Tree Instance），每个实例独立选根、独立算树**。这样就能让 VLAN 10 的流量走 SW1、VLAN 20 的流量走 SW2，两条上联同时转发，实现**负载分担**。

MSTP 的几个关键概念：

| 概念 | 含义 |
|---|---|
| MST 域（MST Region） | 一组配置完全相同的交换机：域名（region-name）、修订级别（revision-level）、VLAN 与实例的映射表三项必须一致，缺一不可 |
| MSTI（多生成树实例） | 域内的生成树实例，编号 0～15（部分型号更多）；实例 0 是默认实例，也叫 IST |
| IST（Internal Spanning Tree） | 实例 0，负责域内所有未映射 VLAN，同时承担和域外设备的互联 |
| CST（Common Spanning Tree） | 把每个 MST 域压缩成一台「大交换机」后，域间形成的一棵公共生成树 |
| CIST（Common and Internal Spanning Tree） | CST + IST 的合体，是整个二层网络的总生成树 |
| 总根（CIST Root） | 整张网络 CIST 的根桥 |
| 域根（Regional Root） | 每个实例在域内的根桥；实例 0 的域根叫 IST 域根 |
| 主桥（Master Bridge） | 域内离总根最近的交换机，负责把 IST 接到 CST 上 |

配置上，MST 域配置必须**在所有域内交换机上写成完全一致**，改完映射表要执行 `active region-configuration` 才会生效。华为设备的 STP 默认模式就是 MSTP（`stp mode mstp`），但默认域里只有实例 0，所有 VLAN 都映射到实例 0，效果等价于一棵树；要做负载分担必须手工建实例。

:::note 为什么不是 PVST+
很多读者听说过思科的 PVST+（Per-VLAN Spanning Tree Plus，每 VLAN 一棵生成树）：每个 VLAN 一个独立 STP 实例，天然可以负载分担。但 VLAN 多了以后实例数量线性增长，BPDU 和控制开销都很大。MSTP 用「几个 VLAN 共享一个实例」的折中，把实例数量控制在十来个，既支持负载分担又不会让交换机被 BPDU 淹没，这也是它成为 IEEE 标准的原因。
:::

## 6. 三种协议对比与常用命令

### 6.1 STP / RSTP / MSTP 对比

| 对比项 | STP（802.1D） | RSTP（802.1w） | MSTP（802.1s） |
|---|---|---|---|
| 端口角色 | 根、指定、阻塞 | 根、指定、替代、备份 | 根、指定、替代、备份、主端口（Master） |
| 端口状态 | 5 种（含 Listening） | 3 种（Discarding、Learning、Forwarding） | 3 种，同 RSTP |
| 收敛速度 | 慢，30～50 秒 | 快，P/A 握手，亚秒到数秒 | 快，每个实例独立 RSTP |
| 拓扑变更 | TCN 上报根桥，根桥发 TC，等待计时器 | 直接沿树泛洪 TC，收到即刷新 MAC | 每个实例内同 RSTP |
| VLAN 与实例 | 不区分 VLAN，一棵树 | 不区分 VLAN，一棵树 | 多实例，不同 VLAN 可走不同树 |
| 兼容性 | — | 向下兼容 802.1D | 兼容 STP / RSTP（按域内协商） |
| 适用场景 | 老设备、教学 | 小型二层网 | 现代园区网默认选择 |

### 6.2 华为 VRP 常用命令

| 命令 | 作用 | 视图 |
|---|---|---|
| `stp mode stp\|rstp\|mstp` | 设置生成树工作模式 | 系统视图 |
| `stp enable` / `undo stp enable` | 全局或接口开启/关闭 STP（S 系列默认开启） | 系统视图 / 接口视图 |
| `stp root primary` / `stp root secondary` | 把本机设为实例 0 的主根（优先级 0）/ 备根（优先级 4096） | 系统视图 |
| `stp instance 1 root primary` | 指定实例的主根 | 系统视图 |
| `stp priority 8192` | 手工设桥优先级（0～61440，步长 4096） | 系统视图 |
| `stp edged-port enable` | 接口设为边缘端口 | 接口视图 |
| `stp bpdu-protection` | 全局开启 BPDU 保护（边缘口收 BPDU 后 error-down） | 系统视图 |
| `stp root-protection` | 接口开启根保护（指定端口收到更优 BPDU 进入 discarding） | 接口视图 |
| `stp loop-protection` | 接口开启环路保护（根端口/替代端口收不到 BPDU 时保持阻塞） | 接口视图 |
| `stp tc-protection` | 开启 TC 保护，限制单位时间处理 TC BPDU 的次数 | 系统视图 |
| `stp region-configuration` | 进入 MST 域视图，配 `region-name`、`revision-level`、`instance 1 vlan 10` | 系统视图 |
| `active region-configuration` | 激活 MST 域配置 | MST 域视图 |
| `display stp` | 查看 STP 全局信息、端口详细状态 | 任意视图 |
| `display stp brief` | 查看各端口角色、状态、保护类型 | 任意视图 |
| `display stp region-configuration` | 查看 MST 域配置摘要 | 任意视图 |

保护机制容易混，记住各自防的是什么：

- **BPDU 保护**防的是「边缘口被私接交换机」：收到 BPDU → 端口 error-down（可配自动恢复）。
- **根保护**防的是「下游设备抢根」：根保护配在根桥的指定端口上，端口一旦收到更优的 BPDU，不转发、直接进入 Discarding，让下游无法成为根。
- **环路保护**防的是「单向链路导致根端口收不到 BPDU 却还在转发」：配在根端口或替代端口上，收不到 BPDU 时保持阻塞，不贸然转发。
- **TC 保护**防的是「大量 TC BPDU 把交换机 CPU 和 MAC 表刷新拖垮」：在一个保护间隔内只处理规定数量的 TC BPDU，超出的丢弃或延后，具体默认值以设备版本为准。

## 7. 实验：STP / RSTP 收敛对比与 MSTP 负载分担

实验用三台 S5700 交换机组成三角形，四台 PC 挂在 SW2、SW3 下，验证四件事：STP 的选举与阻塞、根桥调整后的收敛、RSTP 的快速收敛与边缘端口、MSTP 多实例负载分担。

### 7.1 拓扑与规划

```
                 SW1（核心 A）
              GE0/0/1      GE0/0/2
             /                    \
     GE0/0/1/                      \GE0/0/2
          SW2（接入 A）── GE0/0/2 ── GE0/0/1 ── SW3（接入 B）
          GE0/0/3                              GE0/0/3
            │                                     │
           PC1                                   PC2
        VLAN 10 / 20                         VLAN 10 / 20
```

| 链路 | 两端接口 | 说明 |
|---|---|---|
| SW1—SW2 | SW1 GE0/0/1 — SW2 GE0/0/1 | 千兆，STP 开销 20000 |
| SW1—SW3 | SW1 GE0/0/2 — SW3 GE0/0/2 | 千兆，STP 开销 20000 |
| SW2—SW3 | SW2 GE0/0/2 — SW3 GE0/0/1 | 千兆，STP 开销 20000，会被阻塞 |
| SW2—PC1 | SW2 GE0/0/3 | Access VLAN 10，边缘端口 |
| SW3—PC2 | SW3 GE0/0/3 | Access VLAN 10，边缘端口 |

所有交换机先建好 VLAN 10、20，互联口配成 Trunk 放行 VLAN 10、20，接 PC 的口配成 Access（配法同 Day 3）。PC1 地址 `10.0.10.10/24`，PC2 地址 `10.0.10.20/24`，网关先不配（本实验只观察二层生成树，不测三层）。

### 7.2 第 1 步：STP 模式，观察默认选举

三台交换机都执行：

```
system-view
stp mode stp
stp enable
```

`stp mode stp` 让设备运行 802.1D。默认优先级都是 32768，此时比较 MAC 地址，MAC 最小的那台成为根桥（eNSP 里通常是第一台启动的 SW1，以实际 `display stp` 为准）。在 SW3 上查看：

```
display stp brief
```

预期看到 GE0/0/2 是 `ROOT`、`FORWARDING`；GE0/0/1 是 `ALTE`、`DISCARDING`；接 PC 的 GE0/0/3 是 `DESI`、`FORWARDING`（此时还没配边缘端口）。在 SW1 上，两个互联口都是 `DESI`、`FORWARDING`，没有根端口。这正是前面第 4 节分析的三角形选举结果。

### 7.3 第 2 步：指定根桥与备份根桥

在 SW1 上把实例 0 设为主根，SW2 设为备根：

```
[SW1] stp root primary
[SW2] stp root secondary
```

`stp root primary` 把优先级设为 0，`stp root secondary` 设为 4096，SW3 仍是默认的 32768。等 30～50 秒收敛后在各台交换机上 `display stp brief`：

- SW1 两个互联口都是 `DESI`、`FORWARDING`；
- SW2 的 GE0/0/1 是 `ROOT`、`FORWARDING`，GE0/0/2 是 `DESI`、`FORWARDING`；
- SW3 的 GE0/0/2 是 `ROOT`、`FORWARDING`，GE0/0/1 仍是 `ALTE`、`DISCARDING`（SW2 优先级 4096 比 SW3 的 32768 小，SW2—SW3 链路的指定端口在 SW2 侧）。

在 SW1 上 `display stp` 可以核对 `CIST Bridge`、`CIST Root/ERPC` 等字段，确认 SW1 自己就是根桥。

### 7.4 第 3 步：STP 故障切换有多慢

在 PC1 上持续 ping PC2（eNSP 的 PC 命令行是 `ping 10.0.10.20 -c 200` 或连续 ping），然后在 SW1 上把 GE0/0/1 关掉：

```
[SW1] interface GigabitEthernet0/0/1
[SW1-GigabitEthernet0/0/1] shutdown
```

观察 PC1 的 ping：SW3 的替代端口要等到 SW1—SW2 的 BPDU 中断被检测到，再走完 Listening、Learning 两个 15 秒，才会进入 Forwarding 接替根端口——**中断大约 30～50 秒**，期间 ping 大量丢包。恢复端口后，再用同样的方式关掉 SW2—SW3 链路，或者直接把 SW1 整机断电，观察差异。

### 7.5 第 4 步：切到 RSTP，配边缘端口，再测一次

三台交换机都改跑 RSTP：

```
[SW1] stp mode rstp
[SW2] stp mode rstp
[SW3] stp mode rstp
```

在 SW2、SW3 接 PC 的端口上配边缘端口，并在全局开启 BPDU 保护：

```
[SW2] stp edged-port default          （全局把新端口设为边缘端口）
或
[SW2-GigabitEthernet0/0/3] stp edged-port enable

[SW2] stp bpdu-protection
[SW3] stp bpdu-protection
```

`stp edged-port default` 是把交换机所有端口默认设为边缘端口，之后需要参与生成树的互联口再单独 `stp edged-port disable`；实验里更稳妥的做法是只在接 PC 的口上 `stp edged-port enable`。验证：

```
display stp brief
```

此时 GE0/0/3 的 `STP State` 一插上网线就是 `FORWARDING`；角色列会显示 `DESI`，保护列显示 `EDGE`。再重复 7.4 的关端口测试：PC1 的 ping 只会丢一两个包（甚至不丢），**收敛从几十秒降到亚秒级**——这就是 P/A 握手和替代端口预阻塞带来的差别。

还可以验证 BPDU 保护：在 SW2 的 GE0/0/3 上临时接一台交换机的口（或者把 PC 换成 SW3 的另一个互联口），SW2 的 GE0/0/3 收到 BPDU 后会立刻变成 error-down，`display stp brief` 里能看到端口消失、`display interface brief` 里状态变为 down(error)。实验结束记得 `shutdown` 再 `undo shutdown` 或 `error-down auto-recovery cause bpdu-protection interval 300` 配置自动恢复。

### 7.6 第 5 步：MSTP 多实例负载分担

三台交换机切到 MSTP，并配置同一个 MST 域：

```
[SW1] stp mode mstp
[SW1] stp region-configuration
[SW1-mst-region] region-name YUANHANG
[SW1-mst-region] revision-level 1
[SW1-mst-region] instance 1 vlan 10
[SW1-mst-region] instance 2 vlan 20
[SW1-mst-region] active region-configuration
[SW1-mst-region] quit
```

SW2、SW3 配完全相同的域名、修订级别、实例映射，并各自 `active region-configuration`。然后设置不同实例的根桥：

```
[SW1] stp instance 1 root primary
[SW1] stp instance 2 root secondary
[SW2] stp instance 1 root secondary
[SW2] stp instance 2 root primary
```

验证：

```
display stp region-configuration
display stp instance 1 brief
display stp instance 2 brief
```

预期在实例 1 中，SW1 是根桥，SW3 的 GE0/0/2 是根端口、GE0/0/1 被阻塞；在实例 2 中，SW2 是根桥，SW3 的 GE0/0/1 变成根端口、GE0/0/2 被阻塞。同一个物理拓扑，两个实例的阻塞口正好相反——**VLAN 10 的流量走 SW1、VLAN 20 的流量走 SW2**，两条上联同时被利用。

:::note 实验里为什么只映射 VLAN 10、20
实例 0（IST）默认承载所有未显式映射的 VLAN（包括 VLAN 1）。实验里把 VLAN 10、20 分别映射到实例 1、2，其余 VLAN 留在实例 0。生产网络中通常把管理 VLAN、服务器 VLAN 映射到单独的实例或留在实例 0，避免业务实例的拓扑变化影响管理面。
:::

## 8. 考点与必背

| 等级 | 要掌握的内容 |
|---|---|
| **★★★ 必须背** | STP 选举顺序：桥 ID（优先级 + MAC）最小为根桥；根端口、指定端口的选举依据（根路径开销、发送者桥 ID、发送者端口 ID、接收者端口 ID）；802.1D 端口状态与三个计时器（Hello 2 秒、Max Age 20 秒、Forward Delay 15 秒）；RSTP 端口角色（根、指定、替代、备份）与 3 种状态；RSTP 边缘端口与 P/A 机制；MSTP 的 MST 域三要素（域名、修订级别、VLAN 映射）、实例 0 是 IST、CIST、总根、域根、主桥 |
| **★★ 会用** | `stp mode`、`stp root primary/secondary`、`stp priority`、`stp edged-port enable`、`stp bpdu-protection`、`stp root-protection`、`stp loop-protection`、`stp tc-protection`、MST 域配置与 `active region-configuration`；`display stp brief` 解读；根端口/指定端口故障时替代端口接替的时间差异（STP 慢、RSTP 快） |
| **★ 了解** | STP 由 Radia Perlman 在 DEC 设计、1990 年成为 802.1D；RSTP 802.1w（2001）、MSTP 802.1s（2002 并入 802.1Q）；PVST+ 与 MSTP 的取舍；GVRP 与 STP 的相互影响；RSTP 与 STP 混跑时的兼容退化 |

### 8.1 记忆口诀

- **「先比优先级，再比 MAC；根桥全指定，非根找根口」**：桥 ID 选举与端口角色。
- **「根口比开销，指定比桥 ID；都同再比端口 ID」**：根端口看根路径开销，指定端口看发送者桥 ID 和端口 ID。
- **「2、20、15，三十秒起步」**：Hello 2 秒、Max Age 20 秒、Forward Delay 15 秒，STP 收敛 30～50 秒。
- **「RSTP 三状态：D、L、F；边缘口直通，P/A 握手」**：Discarding、Learning、Forwarding；边缘端口直接转发；Proposal/Agreement 快速收敛。
- **「MSTP 三要素：域名、修订、映射；实例 0 是 IST」**：MST 域配置必须三样一致并激活。

:::exam 考试速记
选举题按「桥 ID 选根 → 根路径开销选根端口 → 发送者桥 ID、发送者端口 ID、接收者端口 ID 选指定端口」的顺序逐条排除；计时器题记住三个数（2、20、15）和「计时器由根桥决定」；RSTP 题抓住「替代端口=根端口的备份、备份端口=指定端口的备份、边缘端口收到 BPDU 会失去边缘身份」；MSTP 题记住「同一域三要素必须完全一致、修改映射后要 `active region-configuration`、实例 0 是 IST 承载未映射 VLAN」。保护机制题用关键词对应：边缘口私接交换机 → BPDU 保护；下游抢根 → 根保护；单向链路收不到 BPDU → 环路保护；TC 泛洪过多 → TC 保护。
:::

### 8.2 高频易错点清单

| <span class="mark-bad">常见误解</span> | <span class="mark-good">正确理解</span> |
|---|---|
| 优先级相同就比端口优先级 | 选根桥只比桥 ID（优先级 + MAC）；端口优先级只在选根端口/指定端口时用到 |
| 根桥也会选举根端口 | 根桥所有活动端口都是指定端口，根桥不选根端口 |
| 根端口就是开销最大的端口 | 根端口是本机到根桥根路径开销最小的端口 |
| RSTP 的替代端口和备份端口是一回事 | 替代端口收到的是别的交换机的更优 BPDU（根端口的备份）；备份端口收到的是本机自己的 BPDU（指定端口的备份） |
| RSTP 所有端口都不需要等待，直接转发 | 只有边缘端口直接转发；普通端口靠 P/A 握手逐段确认，仍要经历 Discarding → Learning → Forwarding |
| 配了 `stp edged-port enable` 就一劳永逸 | 边缘端口收到 BPDU 会失去边缘身份；要防私接交换机需配合 `stp bpdu-protection` |
| 根保护会让端口 error-down | 根保护是让端口进入 Discarding（不转发 BPDU）；BPDU 保护才会让端口 error-down |
| MSTP 建好实例就自动负载分担 | 必须给不同实例指定不同的根桥，否则所有实例的阻塞口仍在同一处；映射表修改后要 `active region-configuration` |
| MST 域里一台设备配错也能成域 | 域名、修订级别、VLAN 映射表三项必须完全一致，任何一项不同都会分裂成不同域，各自独立算树 |

## 9. 自测题（3 题） {#quiz}

**1.【单选】** 三台交换机 SW1、SW2、SW3 两两互联，链路开销相同，桥 ID 为：SW1 优先级 4096、MAC `00e0-fc00-0001`；SW2 优先级 4096、MAC `00e0-fc00-0002`；SW3 优先级 32768、MAC `00e0-fc00-0003`。根桥和 SW3 的阻塞端口分别是：

A. SW1 是根桥；SW3 到 SW2 的端口被阻塞  
B. SW1 是根桥；SW3 到 SW1 的端口被阻塞  
C. SW3 是根桥；没有端口被阻塞  
D. SW2 是根桥；SW3 到 SW1 的端口被阻塞

**2.【单选】** 关于 RSTP，下列说法正确的是：

A. RSTP 共有 5 种端口状态，和 802.1D 相同  
B. 边缘端口正常转发后收到 BPDU，会立即失去边缘端口属性并参与生成树计算  
C. RSTP 的备份端口（Backup Port）收到的 BPDU 来自其他交换机  
D. RSTP 必须等两个 Forward Delay 才能把根端口置为 Forwarding

**3.【多选】** 关于 MSTP 与生成树保护机制，下列说法正确的有：

A. MST 域由域名、修订级别、VLAN 与实例的映射表三项共同标识，三项都相同才属于同一域  
B. 实例 0 称为 IST，默认承载未显式映射到其他实例的 VLAN  
C. 要让 VLAN 10 和 VLAN 20 走不同的根桥，只需把两个 VLAN 映射到不同实例，不需要为实例分别指定根桥  
D. `stp root-protection` 配在根桥的指定端口上，端口收到更优 BPDU 时进入 Discarding 状态

## 自测题答案与解析 {#quiz-answers}

**1. 答案：A。** 先比优先级：SW1、SW2 都是 4096，低于 SW3 的 32768；再比 MAC，SW1 的 MAC 更小，所以 SW1 是根桥。SW3 到根桥走直连 SW1 的路径开销 20000，经 SW2 是 40000，所以直连 SW1 的口是根端口。SW2 与 SW3 之间的链路：SW2 优先级 4096 低于 SW3 的 32768，SW2 侧是指定端口，SW3 到 SW2 的端口成为阻塞端口（RSTP 中为替代端口）。B 把根端口和阻塞端口弄反；C 错误，SW3 优先级最高；D 忽略了 SW1 的 MAC 更小。

**2. 答案：B。** 边缘端口一旦收到 BPDU，说明链路对端是交换机，端口会失去边缘属性，重新参与生成树计算（配了 BPDU 保护则直接 error-down），B 正确。A 错：RSTP 只有 Discarding、Learning、Forwarding 3 种状态；C 错：备份端口收到的是本机自己发出的 BPDU，来自其他交换机的更优 BPDU 对应的是替代端口；D 错：RSTP 用 P/A 握手快速进入 Forwarding，不需要等两个 Forward Delay。

**3. 答案：A、B、D。** A 正确：MST 域三要素必须一致；B 正确：实例 0 是 IST；D 正确：根保护配在根桥的指定端口，收到更优 BPDU 时进入 Discarding。C 错误：只映射实例不够，必须给不同实例指定不同的根桥（如实例 1 用 SW1 做主根、实例 2 用 SW2 做主根），否则各实例仍选同一台根桥，阻塞口不会改变。

---

**下一章预告**：Day 5 回到三层，讲路由基础与静态路由。前面四天把「同一网段内怎么送帧」和「怎么用 VLAN、STP 把二层理顺」讲完了；明天开始跨网段：路由器收到包只看目的 IP 查路由表，最长前缀匹配、默认路由、浮动静态路由这三件事会贯穿后面所有动态路由协议。

