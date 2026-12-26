# Day 3 · 交换基础：VLAN {#day-03}

<p class="chapter-sub">VLAN = Virtual Local Area Network（虚拟局域网）<br/>PVID = Port Default VLAN ID（端口默认 VLAN ID）</p>

:::key 一句话记住
VLAN 把一台物理交换机在逻辑上切成多个互不干扰的广播域：同一 VLAN 内二层可以互通，跨 VLAN 必须经过三层网关。帧在交换机之间传递时靠 802.1Q 标签区分 VLAN；Access、Trunk、Hybrid 三种端口对标签的收发规则不同，PVID 只决定「无标签帧进来算哪个 VLAN」。跨 VLAN 互通的主流做法是在三层交换机上用 VLANIF 做网关，单臂路由是低成本的替代方案。
:::

:::note 范围提示
VLAN 是局域网交换的基础内容，在 HCIA-Datacom 阶段就会考，也是 HCIP-Datacom Core（H12-821）交换与路由部分的前提。考试的高频点集中在三处：802.1Q 标签格式与 VLAN ID 范围、三种端口的收发标签规则、Hybrid 口配置后的出向标签判断。Day 2 的子网划分解决的是三层边界，今天解决二层边界，两者合起来才是「一个 VLAN 配一个子网」的园区网常见规划；Day 4 的 STP（Spanning Tree Protocol，生成树协议）也建立在 VLAN 之上。
:::

## 0. 今天要解决什么问题

远航贸易总部一楼有一台 24 口二层交换机，财务部、研发部以及来访客户最初都接在同一个网段 10.0.0.0/24 里。网络刚搭好时一切正常，问题很快暴露出来：

- **广播很难受。** 财务部一台电脑中了招，连续发送 ARP（Address Resolution Protocol，地址解析协议）广播，整层楼所有电脑都被迫处理这份广播，研发部的文件传输明显变慢。
- **谁都能进谁的地盘。** 客户把笔记本插进会议室墙上的网口，立刻就能访问研发部的共享服务器和财务的打印服务器。管理员想靠「换个子网」解决，但只改 IP（Internet Protocol，互联网协议）地址并不能拦住同一条网线下面的二层流量。
- **策略没有落点。** 管理员想给财务和研发分别定规则，却发现所有终端在交换机眼里属于同一个广播域，广播、未知单播和 ARP 请求都会泛洪到所有端口。

关键点是：**子网（Subnet）只是三层的逻辑划分，VLAN 才是二层真正的隔离边界。** 一台交换机默认把所有端口放在 VLAN 1 里，所以所有端口属于同一个广播域；把财务口划进 VLAN 10、研发口划进 VLAN 20、访客口划进 VLAN 30 之后，广播只在本 VLAN 内泛洪，跨 VLAN 的流量默认二层完全不通，连 ARP 请求都传不过去。再给每个 VLAN 配一个三层网关，才能按需让它们互通。

学完这一章要能回答四个问题：

1. 同一台交换机上两台主机配了同一网段的 IP，为什么仍然可能 ping 不通？
2. 两台交换机之间、以及一个 Hybrid 口上，帧什么时候带 802.1Q 标签、什么时候不带？
3. VID、PVID、Tagged、Untagged 这四个词分别描述谁、在哪个方向生效？
4. 单臂路由与 VLANIF 都能让不同 VLAN 互通，为什么企业网主流选择 VLANIF？

## 1. 来历：从共享总线到虚拟局域网

要理解 VLAN 为什么长成今天的样子，得先看以太网早期是怎么工作的。

20 世纪 70 年代到 80 年代初，以太网使用同轴电缆作为共享传输介质，所有主机接在同一根总线上，采用 **CSMA/CD**（Carrier Sense Multiple Access with Collision Detection，载波侦听多路访问/冲突检测）机制：发送前先听信道是否空闲，发送过程中还要检测是否发生冲突，一旦冲突就退避重发。这种网络是半双工的，任意时刻只能有一台主机成功发送，所有主机处在同一个**冲突域**（Collision Domain）里。后来集线器（Hub）把多台设备汇到一根线上，本质上还是共享介质，冲突域没有变小。

二层交换机出现后，情况变了：交换机每个端口都独立学习对端的 MAC（Media Access Control，介质访问控制）地址，把每个端口划成独立的冲突域，并支持全双工通信，冲突问题基本消失。但交换机对广播帧的处理方式仍然是**泛洪**：收到目的地址为广播地址、或者自己没学过的未知单播帧，就从同一 VLAN 的其他所有端口发出去。于是，整个交换机仍然是一个广播域。

到了 20 世纪 90 年代，局域网规模越来越大，一栋楼里几百台主机接成一堆交换机，广播域随之扩大。工程师想要一种**与物理位置无关**的分组方式：财务部在二楼和三楼各有一排工位，它们的端口应该属于同一个逻辑网络；会议室的网口明天给访客用，不应该因为插上线就进入研发网络。早期各厂商分别推出了自己的标签封装方案，例如有些厂商使用私有协议在交换机之间携带 VLAN 信息，互通性很差。

**1998 年，IEEE（Institute of Electrical and Electronics Engineers，电气与电子工程师协会）发布 IEEE 802.1Q 标准**，定义了在以太网帧中插入 4 字节标签的通用格式，VLAN 从此有了多厂商互通的基础。标准把 VLAN 编号定为 12 位，可用编号为 1–4094，这个数字沿用至今；802.1Q 后来经过多次修订，但帧格式和 VID 范围保持兼容。名字里的「802.1」是 IEEE 802 局域网标准体系中负责高层局域网协议的编号，「Q」只是项目代号，没有特殊含义，不要望文生义把它当成 QoS（Quality of Service，服务质量）。

华为 VRP（Versatile Routing Platform，通用路由平台）在标准端口模型之外提供了 **Hybrid** 端口：Access 和 Trunk 能做的事它都能做，还能对每个 VLAN 单独指定出方向是否带标签。在华为的配置模型里，Access 和 Trunk 都可以看成 Hybrid 的简化预设；其他厂商的设备则常用「Trunk + 本征 VLAN（Native VLAN）」实现相近效果。这是考试里 Hybrid 出现频率特别高的原因。

## 2. 术语逐个讲

这一章的术语可以分三组：广播域与 VLAN 编号、标签与端口、虚拟接口与链路聚合。先把词认准，再看收发规则和配置。

### 2.1 广播域与 VLAN 编号

:::term VLAN | Virtual Local Area Network（虚拟局域网）
在交换机上用逻辑方式划分出来的虚拟局域网，每个 VLAN 是一个独立的二层广播域。VLAN 与物理位置无关，同一 VLAN 的主机可以分布在不同的交换机上，不同 VLAN 的主机即使接在同一台交换机上也不能直接二层通信。实验中 VLAN 10 给财务、VLAN 20 给研发、VLAN 30 给访客。
:::

:::term 广播域 | Broadcast Domain（广播域）
一个广播帧能够到达的所有设备的集合。普通二层交换机默认把所有端口放在 VLAN 1 里，因此整台交换机就是一个广播域；划分 VLAN 后，每个 VLAN 是一个广播域，ARP 请求、DHCP（Dynamic Host Configuration Protocol，动态主机配置协议）发现这类广播只在本 VLAN 内泛洪。路由器的一个三层接口也是一个广播域的边界。
:::

:::term VID | VLAN Identifier（VLAN 标识符）
写在 802.1Q 标签里的 12 位编号，用来标识这个帧属于哪个 VLAN。12 位能表示 0–4095，其中 0 和 4095 保留，真正可以分配给业务的编号是 1–4094。VID 跟着帧走，交换机内部转发时同样按 VID 判断帧属于哪个广播域；VLAN 1 是设备默认存在、通常不能删除的 VLAN。
:::

:::term PVID | Port Default VLAN ID（端口默认 VLAN ID）
端口自己的属性，表示从这个端口进来的**无标签帧**默认归入哪个 VLAN。PVID 只对无标签入帧生效，带标签的帧按标签里的 VID 处理，PVID 不参与。华为交换机端口默认 PVID 为 1；Access 口的 PVID 等于其所属 VLAN，Trunk 和 Hybrid 口可以用命令单独修改。
:::

### 2.2 标签与端口类型

:::term 802.1Q | IEEE 802.1Q（虚拟局域网标签标准）
IEEE 制定的 VLAN 标签标准，做法是在以太网帧的源 MAC 地址字段之后插入 4 字节标签。标签里包含 12 位 VID 和优先级等字段，使不同厂商的交换机能用同一种格式识别帧属于哪个 VLAN。抓包时看到的 `81 00 00 0a` 就是 802.1Q 标签，其中 VID 为 10。
:::

:::term Tagged | Tagged Frame（带标签帧）
在以太网帧里携带 802.1Q 标签的帧，常见于交换机与交换机、交换机与支持 VLAN 的设备之间的链路。交换机收到带标签帧时按 VID 判断所属 VLAN，并要求该 VLAN 在端口允许的范围内。标签只在链路上有意义，发往普通终端的 Access 口或 Hybrid 口 untagged 列表中的帧会剥掉标签。
:::

:::term Untagged | Untagged Frame（不带标签帧）
不带 802.1Q 标签的普通以太网帧。普通 PC（Personal Computer，个人电脑）的网卡默认不认识 802.1Q 标签，所以接终端的端口在出方向必须把标签剥掉，否则终端会把帧丢弃。无标签帧进入交换机时，由端口的 PVID 决定它归入哪个 VLAN。
:::

:::term Access | Access Port（接入口）
用于连接 PC、打印机、服务器等终端的端口，只属于一个 VLAN。收到无标签帧时按 PVID 打上 VLAN 标签，收到带标签帧一般直接丢弃；发出的帧一律剥掉标签。典型配置是 `port link-type access` 加 `port default vlan 10`，实验中 PC1、PC2 连接的端口就是 Access 口。
:::

:::term Trunk | Trunk Port（干道口）
用于连接两台交换机或交换机与路由器的端口，可以同时承载多个 VLAN。收到带标签帧时按 VID 判断是否在 `port trunk allow-pass vlan` 放行的列表中，不在就丢弃；收到无标签帧时按 PVID 打标。出方向大多数放行的 VLAN 保留标签，只有 PVID 对应的 VLAN 不带标签。
:::

:::term Hybrid | Hybrid Port（混合口）
华为设备上的端口类型，可以同时承载多个 VLAN，并且能对每个 VLAN 分别指定出方向带标签还是不带标签。入方向规则与 Trunk 相同：无标签帧按 PVID 打标，带标签帧按 VID 处理。`port hybrid untagged vlan` 与 `port hybrid tagged vlan` 两个列表不能有交集；实验中访客口用它同时服务 VLAN 30 的普通终端，并预留 VLAN 10、20 的带标签流量。
:::

### 2.3 虚拟接口与链路聚合

:::term VLANIF | VLAN Interface（VLAN 虚拟接口）
三层交换机上为某个 VLAN 创建的虚拟三层接口，通常作为该 VLAN 内主机的默认网关。配置 `interface Vlanif10` 并分配 IP 地址后，交换机就能在 VLAN 10 与其他 VLAN 之间做三层转发。VLANIF 只有在其对应 VLAN 存在、且该 VLAN 内至少有一个成员端口处于 Up 状态时才能真正工作。
:::

:::term Eth-Trunk | Ethernet Trunk（链路聚合组）
把两台设备之间多条物理链路捆绑成一条逻辑链路的技术，目的包括增加带宽、链路冗余和流量负载分担。成员口必须连接同一对设备、速率和双工相同、VLAN 与 Trunk 配置一致。可以用 LACP（Link Aggregation Control Protocol，链路聚合控制协议，IEEE 802.3ad）动态协商，也可以手工模式；这里先知道概念，主实验不展开。
:::

## 3. 广播域、冲突域与 VLAN 的边界

### 3.1 广播域与冲突域不是一回事

这两个词在初学时最容易混，用一张表把它们钉死：

| 对比项 | 冲突域（Collision Domain） | 广播域（Broadcast Domain） |
|---|---|---|
| 定义 | 同一时刻只能有一台设备发送、否则会冲突的范围 | 一个广播帧能够到达的所有设备的集合 |
| 隔离设备 | 二层交换机的每个端口、网桥 | 路由器接口、VLAN |
| 交换机默认行为 | 每个端口是一个冲突域 | 整台交换机是一个广播域（VLAN 1） |
| 典型帧 | 冲突检测与退避相关的信号 | ARP 请求、DHCP Discover、广播式发现报文 |
| 今天是否常见 | 交换式全双工以太网中基本不再发生 | 仍是局域网设计要处理的核心问题 |

一句话：**交换机隔离冲突域，VLAN 隔离广播域；路由器两者都隔离。** 早期集线器既不隔离冲突域也不隔离广播域；现代交换机每个端口全双工，冲突域已经缩到一个端口，但如果不划 VLAN，整台交换机仍是一个广播域，广播照样会送到所有端口。

### 3.2 一个广播帧在划分 VLAN 后怎么走

假设 LSW2 的 GE0/0/2 属于 VLAN 10、GE0/0/3 属于 VLAN 20，PC1 要解析网关 10.0.10.1 的 MAC 地址：

1. PC1 发出 ARP 请求，目的 MAC 是全 1 的广播地址，帧本身不带 802.1Q 标签。
2. LSW2 从 GE0/0/2 收到这个无标签帧，按该口的 PVID 给帧打上 VLAN 10 的标签，并在内部记录「源 MAC 对应 VLAN 10」。
3. ARP 请求是广播，交换机只在 **VLAN 10 的成员口** 之间泛洪；属于 VLAN 20 的 GE0/0/3 和属于 VLAN 30 的 GE0/0/4 不会收到这个请求。
4. 交换机从 GE0/0/2 以外的 VLAN 10 成员口发出帧之前，按端口的 untagged/tagged 规则决定是否保留标签；PC1 所在的 Access 口侧不需要标签，发往其他交换机的 Trunk 口则需要保留标签。
5. 二层交换机的 MAC 地址表在华为设备里实际上按「VLAN + MAC」记录转发关系；同一个 MAC 地址在两个 VLAN 里可以各有一条表项。

这解释了 VLAN 的核心特征：**划分 VLAN 之后，交换机内部的转发决定按 VLAN 隔离，广播不会跨 VLAN，未知单播不会跨 VLAN，ARP 也不会跨 VLAN。** 所以同一台交换机上分属 VLAN 10 和 VLAN 20 的两台主机，即使手动配成同一网段，也互相 ARP 不到，ping 不通。

### 3.3 VLAN ID 的范围与远航贸易规划

802.1Q 的 VID 占 12 位，能表示 0–4095 共 4096 个值：

| 取值范围 | 用途 | 能否作为业务 VLAN |
|---|---|---|
| 0 | 优先级标签（Priority Tagged），只携带优先级、不指明 VLAN | 否 |
| 1–4094 | 可分配的 VLAN，其中 VLAN 1 为设备默认 VLAN，通常不能删除 | 是，4094 个可用编号 |
| 4095 | 标准保留值 | 否 |

华为交换机上用 `vlan batch 10 20 30` 可以一次创建多个 VLAN；删除时用 `undo vlan 10`，但如果该 VLAN 下仍有端口或被其他配置引用，需要先解除引用。VLAN 1 默认存在，所有端口最初都属于 VLAN 1，可以保留但不能删除；实际工程里通常不用 VLAN 1 承载业务，避免和 Trunk 的默认 PVID 混在一起。

远航贸易总部按部门规划三个业务 VLAN，每个 VLAN 配一个同号段的子网：

| VLAN ID | 使用部门 | 网段 | 网关 | 说明 |
|---|---|---|---|---|
| 10 | 财务部 | 10.0.10.0/24 | 10.0.10.1 | 只有财务终端，后续加 ACL 限制访问 |
| 20 | 研发部 | 10.0.20.0/24 | 10.0.20.1 | 办公终端与研发服务器 |
| 30 | 访客 | 10.0.30.0/24 | 10.0.30.1 | 划分 VLAN 只是第一步，限制访客访问内网还要靠 ACL（Access Control List，访问控制列表） |

**一个 VLAN 配一个子网**是管理上最省心的惯例：VLAN 是二层边界，子网是三层边界，两者一一对应后，网关地址、DHCP 地址池和排错都容易对应。VLAN 编号本身只是二层标识，和 IP 网段没有技术上的绑定关系；把 VLAN 10 配成 192.168.99.0/24 设备一样能工作，只是会给排错添麻烦。

## 4. 802.1Q 标签与四个关键词

### 4.1 标签插在哪里、长什么样

802.1Q 标签有 4 字节，插在以太网帧的源 MAC 地址字段之后、原来的类型字段之前：

```
普通以太网帧： 目的MAC | 源MAC | 类型 | 数据 | FCS
802.1Q 帧：    目的MAC | 源MAC | 802.1Q标签(4B) | 类型 | 数据 | FCS

802.1Q 标签的 4 字节：
┌────────────────┬──────────────┬──────┬──────────────┐
│  TPID（16 位）  │ PCP（3 位）   │ DEI  │  VID（12 位）  │
│  固定 0x8100    │ 优先级 0–7    │ 1 位 │  0–4095      │
└────────────────┴──────────────┴──────┴──────────────┘
```

| 字段 | 全称 | 长度 | 作用 |
|---|---|---|---|
| TPID | Tag Protocol Identifier（标签协议标识符） | 16 位 | 固定为 `0x8100`，告诉接收方后面 4 字节是 802.1Q 标签 |
| PCP | Priority Code Point（优先级码点） | 3 位 | 取值 0–7，用于二层优先级，配合 QoS 使用，不影响 VLAN 归属 |
| DEI | Drop Eligible Indicator（丢弃合格指示符） | 1 位 | 拥塞时可优先丢弃的标记，普通场景一般为 0 |
| VID | VLAN Identifier（VLAN 标识符） | 12 位 | 标识帧属于哪个 VLAN，可用值 1–4094 |

抓包时最容易验证的十六进制是帧里紧跟源 MAC 的 4 个字节：

- `81 00 00 0a`：TPID = 0x8100，PCP = 0，DEI = 0，VID = `0x00a` = 10。
- `81 00 00 14`：VID = `0x014` = 20。
- `81 00 00 1e`：VID = `0x01e` = 30。

带 802.1Q 标签后，帧在链路上多出 4 字节，常见最大帧长从 1518 字节变成 1522 字节。标签只在交换机之间的链路上有存在的意义：普通终端不认识它，所以接终端的端口必须把它剥掉；如果某个端口把发往终端的帧标成 tagged，终端会直接丢弃该帧。

### 4.2 四个关键词：谁属于帧、谁属于端口、谁管哪个方向

这组词是本章最容易混的地方，分开看：

| 词 | 属于谁 | 生效环节 | 一句话理解 |
|---|---|---|---|
| **VID** | 帧里的标签 | 带标签帧进入交换机、交换机内部转发 | 帧的 VLAN 身份编号 |
| **PVID** | 端口 | 无标签帧**进入**端口时 | 给进门没标签的帧指定默认 VLAN |
| **Tagged** | 端口对某个 VLAN 的出向动作 | 帧从端口**发出**时 | 出门继续带着 802.1Q 标签 |
| **Untagged** | 端口对某个 VLAN 的出向动作 | 帧从端口**发出**时 | 出门把 802.1Q 标签剥掉 |

需要特别强调两点：

1. **Tagged 和 Untagged 不是端口类型。** 端口类型只有 Access、Trunk、Hybrid 三种；Tagged/Untagged 是端口对某个 VLAN 的配置动作。一个 Hybrid 口可以对 VLAN 10 是 untagged、对 VLAN 20 是 tagged，两种行为在同一个端口上共存。
2. **PVID 只管进门，Tagged/Untagged 只管出门。** 带标签的帧进入端口时，交换机直接读标签里的 VID，PVID 不参与；无标签帧进入时才用 PVID 打标。反过来，端口配置的 untagged/tagged 列表决定的是出方向要不要保留标签，不影响帧怎么进入交换机。

### 4.3 三种端口的收发规则总表

把 Access、Trunk、Hybrid 放在一张表里对比，考试和排错都靠它：

| 端口类型 | 入方向：无标签帧 | 入方向：带标签帧 | 出方向 |
|---|---|---|---|
| **Access** | 打上本口 PVID，归入端口唯一所属的 VLAN | 一般直接丢弃 | 永远剥掉标签，不带标签发出 |
| **Trunk** | 按 PVID 打标，归入 PVID 对应的 VLAN | 读 VID，若该 VLAN 在 `allow-pass` 列表中则接收，否则丢弃 | `allow-pass` 列表内的 VLAN 带标签发出；**PVID 对应的 VLAN 不带标签** |
| **Hybrid** | 按 PVID 打标，归入 PVID 对应的 VLAN | 读 VID，若该 VLAN 在端口已配置的 VLAN 列表中则接收，否则丢弃 | 在 `untagged` 列表里的 VLAN 剥标发出；在 `tagged` 列表里的 VLAN 带标签发出 |

:::warn 易错点｜Trunk 上不是「放行的 VLAN 全都带标签」
<span class="mark-bad">误解</span>　Trunk 口放行了 VLAN 1、10、20，所以这三个 VLAN 的帧从 Trunk 口出去时都带着 802.1Q 标签。

<span class="mark-good">正解</span>　Trunk 口出方向只有**非 PVID 的放行 VLAN** 才带标签；**PVID 对应的 VLAN 出方向是不带标签的**。华为 Trunk 口默认 PVID = 1，所以 VLAN 1 的帧从 Trunk 出去时不带标签；如果放行列表里有 VLAN 10 且 PVID 仍是 1，VLAN 10 的帧才带标签。把 Trunk 口的 PVID 改成 10，VLAN 10 就变成不带标签出方向，VLAN 1 反而要带标签——这也是两端 PVID 不一致会串 VLAN 的根源。
:::

## 5. 三种端口类型与 Hybrid 混合口

### 5.1 Access：只服务一个 VLAN 的终端口

Access 口的配置最简单：

```
interface GigabitEthernet0/0/2
 port link-type access
 port default vlan 10
```

这段配置做两件事：`port link-type access` 把端口类型设为接入口；`port default vlan 10` 把端口划入 VLAN 10，同时端口 PVID 变为 10。参数里唯一需要变的是 VLAN 编号，换成 20 就归入 VLAN 20。关键点：

- 华为交换机端口默认就是 Access 类型、默认 VLAN 1，所以**不配任何 VLAN 命令的新端口，插上就能在 VLAN 1 里通信**。这是「明明配了 VLAN 10，PC 却还是 ping 不通」的常见原因之一：忘了把接入口从 VLAN 1 改过去。
- Access 口只属于一个 VLAN，收到带 802.1Q 标签的帧通常直接丢弃，不会把带标签帧透传给其他 VLAN。
- 出方向永远剥掉标签，所以 PC 抓包看不到 802.1Q，也不会因为不认识标签而丢包。

### 5.2 Trunk：交换机之间的多 VLAN 干道

Trunk 口用来在交换机之间（或交换机与路由器之间）承载多个 VLAN：

```
interface GigabitEthernet0/0/1
 port link-type trunk
 port trunk allow-pass vlan 10 20 30
```

`port link-type trunk` 把端口改为干道模式；`port trunk allow-pass vlan 10 20 30` 把 VLAN 10、20、30 加入放行列表。两条关键规则：

- **两端都要配，放行的 VLAN 要一致。** 只在一端放行 VLAN 20、另一端没放行，跨交换机的 VLAN 20 流量就会断，哪怕物理链路是 Up 的。
- **PVID 默认是 1，VLAN 1 默认就在放行范围内。** 如果只是用 `port trunk allow-pass vlan 10 20 30`，端口实际允许的 VLAN 包含 1、10、20、30；查 `display port vlan` 时看到 VLAN 1 是正常的。业务 VLAN 不要依赖 PVID，应该显式写进 allow-pass 列表。

Trunk 两端 PVID 不一致是现网排错里的经典场景。看一个具体例子：

```
SW1（Trunk，PVID 1） ── VLAN 1 的帧不带标签发出 ──► SW2（Trunk，PVID 10）
                                                     └─ 收到无标签帧，按 PVID 10 打标，归入 VLAN 10
```

SW1 上 VLAN 1 的帧从 Trunk 出去时不带标签；SW2 收到无标签帧后按自己的 PVID 10 打标，这批流量就进了 VLAN 10。后果是：本该在 VLAN 1 里的终端莫名其妙能访问 VLAN 10 的资源，而 VLAN 1 的流量跨交换机反而不通。规避办法有三条：两端 Trunk 的 PVID 保持一致（通常都保持默认 1）；业务 VLAN 一律写进 `allow-pass`，不要用 PVID 承载业务；排错时用 `display port vlan` 同时核对两端的 PVID、端口类型和 VLAN 列表。

### 5.3 Hybrid：按 VLAN 单独控制出方向标签

Hybrid 口是华为设备上最灵活的端口类型：

```
interface GigabitEthernet0/0/4
 port link-type hybrid
 port hybrid pvid vlan 30
 port hybrid untagged vlan 30
 port hybrid tagged vlan 10 20
```

逐行理解：`port link-type hybrid` 把端口设为混合口；`port hybrid pvid vlan 30` 表示从该口进来的无标签帧归入 VLAN 30；`port hybrid untagged vlan 30` 表示 VLAN 30 的帧从该口出去时剥掉标签；`port hybrid tagged vlan 10 20` 表示 VLAN 10、VLAN 20 的帧从该口出去时保留 802.1Q 标签，同时这两个 VLAN 也成为该口的成员。几条易错规则：

- `untagged` 列表和 `tagged` 列表**不能有交集**，同一个 VLAN 不能同时出现在两边，设备会拒绝冲突的配置。
- PVID 对应的 VLAN 一般要放进 `untagged` 列表。如果 PVID = 30 却只配了 `tagged vlan 30`，从 PC3 这类普通终端进来的无标签帧虽然能进入 VLAN 30，但回程帧会带着标签发出，终端不认识标签，表现为 ping 不通。
- 切换 `port link-type` 时，端口原有 VLAN 相关配置通常会被清掉；改完类型要重新检查 `display port vlan`，不要假设旧配置还在（以具体版本行为为准）。

把 Hybrid 的配置换成「等价理解」，考试里非常实用：

| 端口类型 | 等价于 Hybrid 的配置 |
|---|---|
| Access（属于 VLAN 10） | `pvid vlan 10` + `untagged vlan 10` |
| Trunk（PVID = 1，放行 VLAN 10、20、30） | `pvid vlan 1` + `untagged vlan 1` + `tagged vlan 10 20 30` |

所以 Hybrid 是「完整版」，Access 和 Trunk 是它的两个常用预设。区别只在：Trunk 除了 PVID 对应的那一个 VLAN 外，其余放行的 VLAN 一律带标签；Hybrid 可以指定多个 VLAN 都不带标签，也可以指定任意多个 VLAN 带标签。

### 5.4 Hybrid 的典型用法：一个口干两件事

Hybrid 的现实价值在于「同一个物理口下挂多种设备，它们对标签的要求不同」：

| 场景 | 不带标签的设备/流量 | 带标签的设备/流量 | Hybrid 配置思路 |
|---|---|---|---|
| 办公电话 + PC | PC 的数据流量（VLAN 10） | IP 话机的语音流量（VLAN 20） | PVID 10，untagged 10，tagged 20 |
| 无线 AP 上联 | 本地的管理/访客 VLAN | 多个业务 SSID 对应的 VLAN | PVID 指向管理 VLAN，管理 VLAN untagged，业务 VLAN tagged |
| 本实验预留口 | PC3 的访客流量（VLAN 30） | 预留给 AP 的 VLAN 10、20 | PVID 30，untagged 30，tagged 10 20 |

以 IP 话机为例：交换机口接话机的上联口，话机再通过自己的 PC 口下接办公电脑。话机本身支持 802.1Q，能识别带标签的语音 VLAN 20；电脑不认识标签，需要收到不带标签的数据 VLAN 10。Access 口做不到（它只能属于一个 VLAN，且无法同时传带标签流量），Trunk 口也做不到（它只能让一个 PVID VLAN 不带标签，没法同时让两个 VLAN untagged）。只有 Hybrid 能同时满足两边。无线 AP 的场景同理：AP 上联口要带标签传多个业务 VLAN，而本地管理流量常常要求不带标签。

### 5.5 链路聚合一瞥：Eth-Trunk

当两台交换机之间需要更大带宽或冗余时，可以把多条物理链路捆成一条 Eth-Trunk。几个要点知道即可：

- **成员口条件**：同一对设备之间、相同速率和双工、相同端口类型与 VLAN 配置；任何成员口配置不一致都可能导致加入失败或转发异常。
- **两种模式**：手工负载分担模式 `mode manual load-balance` 不需要协议协商；LACP 模式 `mode lacp-static` 两端都配才能协商成功，LACP 是 IEEE 802.3ad 标准。
- **作用**：带宽叠加、断一条链路不中断、按流做负载分担；它和 VLAN 是两件独立的事，聚合链路可以同时是 Trunk 口。

今天的主线仍然是 VLAN，Eth-Trunk 只需要能说出用途和「两端配置要一致」这个条件，具体实验后续遇到再展开。

## 6. 跨 VLAN 互通：三种方案与 VLANIF

### 6.1 为什么跨 VLAN 一定要有三层网关

VLAN 把广播域切开后，VLAN 10 里的主机发出的 ARP 请求到不了 VLAN 20，所以它拿不到 VLAN 20 主机的 MAC 地址，也拿不到 VLAN 20 网关的 MAC 地址——前提是它把网关配成了与本机同 VLAN 的地址。要让 VLAN 10 访问 VLAN 20，必须有一个三层设备同时拥有两边的三层接口：

- 每台终端要把自己的默认网关指向**本 VLAN 内的三层接口地址**，例如 VLAN 10 的网关 10.0.10.1；
- 三层设备上要有一个属于 VLAN 10 的接口（一个 VLANIF 或一个子接口）和另一个属于 VLAN 20 的接口；
- 两个接口的 IP 各自属于对应 VLAN 的子网，互为直连路由，三层设备才能把包从一个 VLAN 转发到另一个 VLAN。

换句话说，**VLAN 是二层边界，网关是跨出这条边界的门。** 跨 VLAN 互通有三种常见搭法：多臂路由、单臂路由和 VLANIF 三层交换。

### 6.2 多臂路由：每个 VLAN 一个物理口

多臂路由最直观：路由器为每个 VLAN 准备一个物理接口。

```
PC1（VLAN 10）── Access ── SW ── Access ── R1 GE0/0/0（10.0.10.1/24）
PC2（VLAN 20）── Access ── SW ── Access ── R1 GE0/0/1（10.0.20.1/24）
```

每条交换机到路由器的链路都是 Access 口，只传一个 VLAN 的无标签流量，路由器物理接口直接配对应网段的网关地址。优点是配置直觉、不需要标签；缺点是**每个 VLAN 都要占用路由器一个物理接口和一条连线**，VLAN 一多接口就不够用，扩展性差。它适合极小的网络或教学演示，不是企业网的主流方案。

### 6.3 单臂路由：一条物理链路承载所有 VLAN

单臂路由让路由器只用一个物理接口，通过子接口（Sub-interface）分别终结多个 VLAN：

```
PC1（VLAN 10）─┐
PC2（VLAN 20）─┼─ SW ── Trunk ── R1 GE0/0/0
PC3（VLAN 30）─┘                  ├─ GE0/0/0.10：dot1q termination vid 10，IP 10.0.10.1/24
                                  ├─ GE0/0/0.20：dot1q termination vid 20，IP 10.0.20.1/24
                                  └─ GE0/0/0.30：dot1q termination vid 30，IP 10.0.30.1/24
```

华为设备上的典型子接口配置：

```
interface GigabitEthernet0/0/0.10
 dot1q termination vid 10
 ip address 10.0.10.1 24
 arp broadcast enable
interface GigabitEthernet0/0/0.20
 dot1q termination vid 20
 ip address 10.0.20.1 24
 arp broadcast enable
```

逐条看：`GigabitEthernet0/0/0.10` 是物理接口的逻辑子接口；`dot1q termination vid 10` 让子接口终结 VID 10 的 802.1Q 标签，收到时剥掉标签交给三层处理，发出时再打上 VID 10 的标签；`ip address` 给这个子接口配 VLAN 10 的网关地址；`arp broadcast enable` 打开子接口的 ARP 广播功能，**没有这条命令，子接口无法正常完成 ARP 解析**，现象往往是能收到 ARP 请求却不回，或者「通一半」。交换机侧的对应端口必须配成 Trunk 并放行这些 VLAN。

单臂路由的名字来自它的转发路径：PC1 到 PC2 的流量先从交换机走 Trunk 到路由器，再从同一根 Trunk 返回交换机，再送到 PC2；一个来回都挤在这一条物理链路上。它的优点是省钱、路由器就能做网关；缺点也明显：**所有 VLAN 间流量共享一条物理链路，且依赖路由器 CPU 软件转发**，VLAN 多、流量大时链路带宽和路由器处理能力都会成为瓶颈。

### 6.4 VLANIF 三层交换：企业网的主流做法

三层交换机把交换模块和三层路由能力做在同一台设备里，每个 VLAN 可以创建一个虚拟三层接口 VLANIF：

```
PC1（VLAN 10）── Access ──┐
PC2（VLAN 20）── Access ──┼─ LSW1（三层交换机）
PC3（VLAN 30）── Hybrid ──┘
     VLANIF10：10.0.10.1/24
     VLANIF20：10.0.20.1/24
     VLANIF30：10.0.30.1/24
```

核心配置：

```
vlan batch 10 20 30
interface Vlanif10
 ip address 10.0.10.1 24
interface Vlanif20
 ip address 10.0.20.1 24
interface Vlanif30
 ip address 10.0.30.1 24
```

`interface Vlanif10` 创建 VLAN 10 的虚拟三层接口，`ip address 10.0.10.1 24` 让它成为 VLAN 10 主机的网关。VLAN 间的流量在交换机内部完成路由，由专用硬件芯片（ASIC = Application-Specific Integrated Circuit，专用集成电路）线速转发，不需要把流量送到外部路由器。终端看到的网关 MAC 就是三层交换机自己的 MAC 地址；三层交换机为每个 VLANIF 生成一条直连路由，路由表中能看到 10.0.10.0/24、10.0.20.0/24、10.0.30.0/24 三条 Direct 路由。

两个常见前提要记牢：

- **VLANIF 依赖 VLAN 存在和成员口 Up。** 只创建 VLANIF 不够，对应 VLAN 内至少有一个处于 Up 状态的成员端口（Access 口、Trunk 口放行该 VLAN 都算），VLANIF 的协议状态才会上来；物理链路断开时 VLANIF 也会 Down，网关地址随之不可达。
- **VLANIF 只解决本设备内的直连 VLAN 互通。** 如果 VLAN 分布在多台接入交换机、网关分别在不同三层交换机上，跨设备部分还需要配置静态路由或动态路由协议（Day 5 及以后展开）。

### 6.5 三种方案怎么选

| 方案 | 网关位置 | 链路与标签 | 主要瓶颈 | 适用场景 |
|---|---|---|---|---|
| **多臂路由** | 路由器每个 VLAN 一个物理接口 | 每 VLAN 一条 Access 链路，无标签 | 占用路由器物理接口数量与设备成本 | 极小网络、教学演示 |
| **单臂路由** | 路由器子接口 | 单条 Trunk 承载全部 VLAN | 单条物理链路带宽 + 路由器 CPU | 小型网络、分支临时出口、路由器兼做网关 |
| **VLANIF** | 三层交换机虚拟接口 | 交换机内部按 VLAN 转发，上联按需 Trunk | 依赖三层交换机硬件；跨设备需另配路由 | 中大型企业园区网、楼宇汇聚与核心 |

最后补一个容易忽略的事实：**VLAN 只隔离二层广播域，不是安全边界。** 一旦给 VLAN 30 建了 VLANIF 网关，访客就能通过网关访问 VLAN 10、20 的网段，因为直连路由默认互通。要限制访客只能访问外网或指定服务器，必须在 VLANIF 或接口上配置 ACL。这个结论在实验里会亲眼看到：配好 VLANIF 后，访客 PC3 能 ping 通财务 PC1，这属于正常现象，安全策略是下一步的事。

## 7. 实验：VLAN 划分、Trunk、Hybrid 与跨 VLAN 互通

这个实验在 eNSP（Enterprise Network Simulation Platform，企业网络仿真平台）中用两台 S5700 交换机和三台 PC 完成，验证五件事：VLAN 二层隔离、Access 与 Hybrid 的收发规则、Trunk 带标签跨交换机转发、VLANIF 三层互通、抓包看到的 VID。命令以常见 VRP（Versatile Routing Platform，通用路由平台）版本为例，不同版本的显示列名可能略有差异，拿不准时用 `?` 查看当前视图支持的命令。

### 7.1 拓扑与地址规划

```
PC1 财务 10.0.10.10/24 ── GE0/0/2 [Access VLAN 10] ─┐
PC2 研发 10.0.20.20/24 ── GE0/0/3 [Access VLAN 20] ─┼─ LSW2 ── GE0/0/1 [Trunk] ── GE0/0/1 LSW1
PC3 访客 10.0.30.30/24 ── GE0/0/4 [Hybrid] ─────────┘                               │
                                                                       VLANIF10 10.0.10.1/24
                                                                       VLANIF20 10.0.20.1/24
                                                                       VLANIF30 10.0.30.1/24
```

| 设备 | 接口 | IP 地址/掩码 | 网关 | 说明 |
|---|---|---|---|---|
| PC1 | — | 10.0.10.10/24 | 10.0.10.1 | 财务部终端 |
| PC2 | — | 10.0.20.20/24 | 10.0.20.1 | 研发部终端 |
| PC3 | — | 10.0.30.30/24 | 10.0.30.1 | 访客终端，接 Hybrid 口 |
| LSW2 | GE0/0/1 | 二层口 | — | Trunk 上联 LSW1 |
| LSW2 | GE0/0/2 | 二层口 | — | Access VLAN 10，接 PC1 |
| LSW2 | GE0/0/3 | 二层口 | — | Access VLAN 20，接 PC2 |
| LSW2 | GE0/0/4 | 二层口 | — | Hybrid，接 PC3 |
| LSW1 | GE0/0/1 | 二层口 | — | Trunk 接 LSW2 |
| LSW1 | VLANIF10 | 10.0.10.1/24 | — | VLAN 10 网关 |
| LSW1 | VLANIF20 | 10.0.20.1/24 | — | VLAN 20 网关 |
| LSW1 | VLANIF30 | 10.0.30.1/24 | — | VLAN 30 网关 |

场景说明：财务 PC1 与研发 PC2 分属两个 VLAN；LSW2 的 GE0/0/4 规划给一台支持 802.1Q 的无线 AP（AP = Access Point，无线接入点），管理/访客流量走 VLAN 30 不带标签，业务 VLAN 10、20 带标签。本实验先在 GE0/0/4 上接一台普通 PC3：PC3 自己只按 VLAN 30 的 untagged 方式通信，同时在这个口上抓包，观察该口发出的 VLAN 10、20 广播是否带标签。

### 7.2 命令对照表

只列本次新出现或不常用的命令；`sys`、`int`、`ip add`、`dis`、`q`、`undo` 这些高频简写不再重复。

| 命令 | 作用 | 所在视图 |
|---|---|---|
| `vlan batch 10 20 30` | 一次创建 VLAN 10、20、30 | 系统视图 |
| `port link-type access` | 把端口设为接入口 | 接口视图 |
| `port default vlan 10` | 把 Access 口划入 VLAN 10，PVID 同步变为 10 | 接口视图 |
| `port trunk allow-pass vlan 10 20 30` | Trunk 口放行 VLAN 10、20、30 | 接口视图 |
| `port trunk pvid vlan 10` | 修改 Trunk 口 PVID（默认 1，本实验不改） | 接口视图 |
| `port hybrid pvid vlan 30` | 修改 Hybrid 口 PVID 为 30 | 接口视图 |
| `port hybrid untagged vlan 30` | Hybrid 口 VLAN 30 出方向剥标签 | 接口视图 |
| `port hybrid tagged vlan 10 20` | Hybrid 口 VLAN 10、20 出方向保留标签 | 接口视图 |
| `interface Vlanif10` | 进入/创建 VLAN 10 的虚拟三层接口 | 系统视图 |
| `display port vlan` | 查看端口类型、PVID 与 Tagged/Untagged 列表 | 任意视图 |
| `display vlan` | 查看 VLAN 是否存在以及成员端口 | 任意视图 |

### 7.3 第 1 步：在两台交换机上创建 VLAN

**LSW1：**

```
system-view
sysname LSW1
vlan batch 10 20 30
```

**LSW2：**

```
system-view
sysname LSW2
vlan batch 10 20 30
```

`vlan batch 10 20 30` 在系统视图执行，一次创建三个 VLAN，编号之间用空格分隔，也可以写 `vlan batch 10 to 20` 表示连续范围。这一步只是把 VLAN 建出来，**还没有任何端口加入它们**；所有物理口仍然是默认的 Access 类型、属于 VLAN 1。VLAN 1 是出厂就存在的，不需要也不能用 `vlan batch` 去创建。

验证：

```
display vlan
```

预期能看到 VLAN 1、10、20、30 都存在，其中 VLAN 10、20、30 的成员端口列表为空（或只有 UT: 标记没有实际端口），这说明 VLAN 已创建但尚未划入端口。

### 7.4 第 2 步：配置 LSW2 的 Access 口与 Hybrid 口

**LSW2：**

```
interface GigabitEthernet0/0/2
 port link-type access
 port default vlan 10
interface GigabitEthernet0/0/3
 port link-type access
 port default vlan 20
interface GigabitEthernet0/0/4
 port link-type hybrid
 port hybrid pvid vlan 30
 port hybrid untagged vlan 30
 port hybrid tagged vlan 10 20
```

这段配置在做什么：

- GE0/0/2 接财务 PC1：`port link-type access` 明确写成 Access 类型（虽然是默认值，写出来更清楚），`port default vlan 10` 把端口划入 VLAN 10，端口 PVID 自动变为 10；PC1 发出的无标签帧进来后归入 VLAN 10。
- GE0/0/3 接研发 PC2：同理划入 VLAN 20，PVID 变为 20。
- GE0/0/4 接访客 PC3：先用 `port link-type hybrid` 改类型，避免沿用默认的 Access；`port hybrid pvid vlan 30` 让 PC3 的无标签帧进来归入 VLAN 30；`port hybrid untagged vlan 30` 让 VLAN 30 的回程帧剥掉标签发给 PC3；`port hybrid tagged vlan 10 20` 让该口同时成为 VLAN 10、20 的成员，这两个 VLAN 的帧从这个口出去时保留标签。

哪些参数可以变：所有 VLAN 编号按规划替换即可；GE0/0/4 的 `tagged vlan 10 20` 可以按 AP 实际需要增减业务 VLAN，但不要和 `untagged` 列表写同一个 VLAN。

PC 侧配置：PC1 配 `10.0.10.10/24`、网关 `10.0.10.1`；PC2 配 `10.0.20.20/24`、网关 `10.0.20.1`；PC3 配 `10.0.30.30/24`、网关 `10.0.30.1`。

验证：

```
display port vlan
display vlan
```

预期现象：`display port vlan` 里 GE0/0/2 是 access、PVID 10；GE0/0/3 是 access、PVID 20；GE0/0/4 是 hybrid、PVID 30，untagged 列表含 30，tagged 列表含 10、20；GE0/0/1 此时还是默认的 access、PVID 1。`display vlan` 里 VLAN 10 的成员口有 GE0/0/2，VLAN 20 有 GE0/0/3，VLAN 30 有 GE0/0/4。

此时在 PC1 上 `ping 10.0.20.20` 应该**不通**，在 PC1 上 `ping 10.0.30.30` 也不通。这是正常现象：VLAN 之间二层隔离，ARP 请求根本到不了对方；此时 LSW1 还没有配任何网关，跨 VLAN 没有三层出口。

### 7.5 第 3 步：配置 LSW1 与 LSW2 之间的 Trunk

**LSW1：**

```
interface GigabitEthernet0/0/1
 port link-type trunk
 port trunk allow-pass vlan 10 20 30
```

**LSW2：**

```
interface GigabitEthernet0/0/1
 port link-type trunk
 port trunk allow-pass vlan 10 20 30
```

两端必须都配成 Trunk 并放行同样的 VLAN 列表。`port trunk allow-pass vlan 10 20 30` 把三个业务 VLAN 加进放行列表；Trunk 口默认 PVID 仍是 1，VLAN 1 默认仍在允许范围内，所以带标签通过的是 10、20、30，VLAN 1 则不带标签。此处不要修改 PVID，两端保持一致。

验证：

```
display port vlan
```

预期 GE0/0/1 在两端都显示为 trunk，PVID 为 1，通过的 VLAN 列表包含 1、10、20、30；其中 VLAN 1 属于 untagged，VLAN 10、20、30 属于 tagged。若只在一端放行，对应 VLAN 的流量会在那一端被丢掉。

### 7.6 第 4 步：在 LSW1 上配置 VLANIF 网关

**LSW1：**

```
interface Vlanif10
 ip address 10.0.10.1 24
interface Vlanif20
 ip address 10.0.20.1 24
interface Vlanif30
 ip address 10.0.30.1 24
```

`interface Vlanif10` 中的 10 必须和 VLAN 编号对应，不能用 `interface Vlanif 100` 这种不存在的 VLAN 来当 VLAN 10 的网关；IP 地址配成该 VLAN 子网内的网关地址，掩码 24 与终端一致。三条 VLANIF 接口分别作为三个 VLAN 的网关，三层交换机为每个接口生成一条直连路由，不需要额外写静态路由。

验证：

```
display ip interface brief
display ip routing-table
```

预期 `display ip interface brief` 中 Vlanif10、Vlanif20、Vlanif30 的 physical 和 protocol 状态都是 up，IP 分别是 10.0.10.1、10.0.20.1、10.0.30.1；`display ip routing-table` 中能看到三条 Direct 路由：10.0.10.0/24、10.0.20.0/24、10.0.30.0/24。若某个 VLANIF 是 down，依次检查：该 VLAN 是否已创建、Trunk 是否放行该 VLAN、物理链路是否 Up、VLAN 内是否有 Up 的成员端口。

### 7.7 第 5 步：验证与抓包

三层网关配好之后，回到 PC 上做三组 ping，结果和解释要能一一对上：

| 测试 | 结果 | 解释 |
|---|---|---|
| PC1（VLAN 10）ping PC2（VLAN 20） | 通 | 双方把包交给各自网关 VLANIF，LSW1 在 VLAN 10 与 VLAN 20 之间做三层转发 |
| PC1（VLAN 10）ping PC3（VLAN 30） | 通 | VLANIF30 同样是直连网段，三层默认互通；**VLAN 隔离的是广播域，不是安全边界** |
| PC1 ping 自己的网关 10.0.10.1 | 通 | 网关 VLANIF10 的物理、协议状态都是 up |

再在 LSW1 的 GE0/0/1（Trunk 口）上抓包，在 PC1 上 `ping 10.0.20.20`，能看到两类帧：

- PC1 发出的 ARP 请求，进 LSW2 的 Access 口时被打上 VLAN 10 标签，经 Trunk 传给 LSW1 时**带 802.1Q 标签、VID = 10**；
- PC2 的应答从 LSW1 的 VLANIF20 发出，经 Trunk 到 LSW2 时**带标签、VID = 20**；到 LSW2 的 Access 口 GE0/0/3 出方向被剥掉标签，PC2 收到普通以太帧。

在 LSW2 的 GE0/0/4（Hybrid 口）上抓包，可以看到：PC3 自己的流量不带标签；而 VLAN 10、20 的广播帧（例如 PC1、PC2 发出的 ARP 广播）从该口出来时**带着 VID 10 或 20 的标签**。这正是 `port hybrid tagged vlan 10 20` 的效果：这个口同时属于三个 VLAN，只有 VLAN 30 以无标签方式送给 PC3。

验证命令汇总：

```
display vlan                 （VLAN 是否存在、成员端口、Tagged/Untagged 标记）
display port vlan            （每个端口的类型、PVID、放行列表）
display ip interface brief   （VLANIF 是否 up）
display mac-address          （MAC 地址表：同一 VLAN 内的 MAC 学在对应端口上）
```

`display mac-address` 里一个细节值得看：LSW1 从 GE0/0/1 学到 PC1、PC2、PC3 的 MAC 时，它们属于不同的 VLAN；MAC 地址表是「VLAN + MAC → 端口」的组合，同一个 MAC 在 VLAN 10 和 VLAN 20 里是两条不同的表项。如果换一台 PC 插到同一个口、MAC 变了，老表项要等老化（默认 300 秒）或被新流量刷新。

### 7.8 排错：按层次查

VLAN 实验里最常见的问题都可以按「二层通不通 → 三层通不通」的顺序定位：

| 现象 | 最可能的原因 | 检查命令 |
|---|---|---|
| 同 VLAN 的 PC ping 不通 | Access 口没划进正确 VLAN，或 Trunk 没放行该 VLAN，或两端 VLAN 编号不一致 | `display port vlan`、`display vlan` |
| 跨 VLAN ping 不通，但各自 ping 网关通 | 某一侧 VLANIF 没配或 down；终端网关填错 | `display ip interface brief` |
| 跨交换机同 VLAN 不通 | Trunk 只在一端放行；或 Trunk 被配成 Access；或 PVID 改错导致无标签帧归错 VLAN | `display port vlan` |
| VLANIF 一直 down | 该 VLAN 没有任何 up 的成员端口（Access 口没接设备，或 Trunk 没放行） | `display vlan`、`display ip interface brief` |
| Hybrid 口接 AP 后部分业务不通 | tagged 与 untagged 名单配错，或 PVID 不是管理 VLAN | `display port vlan` |
| PC 能 ping 通网关但 ping 不通别的 VLAN 的 PC | 别的主机网关没配、掩码不匹配；或者 ACL 已经生效 | `display ip routing-table`、`display acl all` |

:::warn 易错提醒
「VLAN 1 是默认 VLAN」不等于「VLAN 1 一定放行所有流量」。Trunk 口默认只放行 VLAN 1，业务 VLAN 必须手工 `port trunk allow-pass vlan`；Access 口的 PVID 改到别的 VLAN 后，无标签帧就归新 VLAN，不再归 VLAN 1。另外，VLANIF 的编号必须和 VLAN 编号一致，`interface Vlanif 100` 不会自动创建 VLAN 100，也不会把流量送进 VLAN 100。
:::

## 8. 考点与必背

| 等级 | 要掌握的内容 |
|---|---|
| **★★★ 必须背** | VLAN 隔离广播域；Access / Trunk / Hybrid 三种端口的收发规则；PVID 的含义（无标签帧进哪个 VLAN）；802.1Q 标签 4 字节：TPID 0x8100 + PRI 3 位 + CFI/DEI 1 位 + VID 12 位，可用 VLAN 1～4094；Trunk 默认 PVID 1、默认只放行 VLAN 1；Hybrid 的 tagged/untagged 名单决定出方向标签；VLANIF 是三层接口，编号与 VLAN 一致 |
| **★★ 会用** | 单臂路由子接口 `dot1q termination vid` 与 `arp broadcast enable`；三种跨 VLAN 互通方案（多臂路由、单臂路由、VLANIF）的适用场景；`display vlan` / `display port vlan` / `display ip interface brief` 的输出解读；VLAN 不是安全边界，要隔离得配 ACL |
| **★ 了解** | 802.1Q 标准与 ISL 的区别；VLAN 划分方式（基于端口、MAC、IP 子网、协议）；GVRP 与 MUX VLAN、Voice VLAN 的用途；VLAN 1 不能删除、VLAN 4095 保留 |

### 8.1 记忆口诀

- **「进站看 PVID，出站看名单」**：入方向无标签帧按端口 PVID 归 VLAN；出方向 Access 剥标签、Trunk 只有 PVID 剥标签、Hybrid 按 tagged/untagged 名单办。
- **「Access 只认一个，Trunk 认一串，Hybrid 最灵活」**：三种端口的本质区别。
- **「VLANIF 编号对 VLAN，没成员口就 down」**：VLANIF 的编号必须等于 VLAN 编号，VLAN 里没有 up 的成员端口时三层接口也 down。
- **「VLAN 隔广播不隔三层，要隔离找 ACL」**：VLAN 是二层广播域划分，不是安全隔离手段。

:::exam 考试速记
端口类型题先画两个方向：入方向看有没有标签（无标签 → PVID，有标签 → 保留）；出方向看端口类型和名单（Access 剥，Trunk 看是不是 PVID 且是否放行，Hybrid 看 tagged/untagged）。计算题记 802.1Q：4 字节标签，VID 12 位，可用 1～4094，默认 VLAN 1。实验题常问「VLANIF 为什么 down」「单臂路由为什么要 `arp broadcast enable`」，前者查成员端口和 Trunk 放行，后者是因为子接口默认不处理广播，不开启 ARP 广播转发就学不到终端 MAC。
:::

### 8.2 高频易错点清单

| <span class="mark-bad">常见误解</span> | <span class="mark-good">正确理解</span> |
|---|---|
| Trunk 口收到无标签帧会直接丢弃 | 无标签帧会按 PVID 打上归属 VLAN 的标签，PVID 默认是 VLAN 1 |
| Trunk 口会把所有 VLAN 的帧都放行 | 默认只放行 VLAN 1，业务 VLAN 需要 `port trunk allow-pass vlan` 明确放行 |
| Access 口可以同时属于多个 VLAN | Access 口只属于一个 VLAN，PVID 就是它；需要多 VLAN 用 Trunk 或 Hybrid |
| Hybrid 口的 untagged 名单里的 VLAN 不需要是端口成员 | 配了 `port hybrid untagged vlan 30` 端口才成为 VLAN 30 的成员，名单本身就是成员声明 |
| 配了 VLANIF 网关，VLAN 之间就安全隔离了 | 恰恰相反，VLANIF 一配，VLAN 之间默认就能互通；要限制必须加 ACL 或防火墙策略 |
| 单臂路由子接口配好 IP 就能通 | 华为设备子接口默认不转发 ARP 广播，需要 `arp broadcast enable` 才能学到终端 MAC |
| 同一台交换机上不同 VLAN 的 PC 一定不通 | 如果交换机上有三层接口（VLANIF）或外部路由器，跨 VLAN 就可以互通；VLAN 只管二层广播域 |

## 9. 自测题（3 题） {#quiz}

**1.【单选】** 802.1Q 标签中 VLAN ID 字段的位数和可用的 VLAN 编号范围分别是：

A. 12 位，1～4094  
B. 12 位，0～4095  
C. 10 位，1～1024  
D. 16 位，1～4095

**2.【单选】** 华为交换机 GE0/0/8 接口配置如下：

```
port link-type hybrid
port hybrid pvid vlan 30
port hybrid tagged vlan 10 20
port hybrid untagged vlan 30
```

从该口收到一个无标签帧，以及 VLAN 20、VLAN 10 的帧从该口发出时，处理方式是：

A. 无标签帧进入 VLAN 30；VLAN 20、VLAN 10 发出时都带标签  
B. 无标签帧进入 VLAN 1；VLAN 20、VLAN 10 发出时都带标签  
C. 无标签帧进入 VLAN 30；VLAN 20 发出时不带标签，VLAN 10 发出时带标签  
D. 无标签帧直接丢弃；VLAN 20、VLAN 10 发出时都不带标签

**3.【多选】** 关于跨 VLAN 互通与端口行为，下列说法正确的有：

A. 单臂路由的子接口需要配置 `dot1q termination vid` 并开启 `arp broadcast enable`  
B. VLANIF 的编号必须与对应 VLAN 的编号一致；VLAN 内没有 up 的成员端口时，VLANIF 的协议状态通常为 down  
C. 三层交换机的 VLANIF 接口之间默认互相隔离，必须配置 ACL 才能互通  
D. Trunk 口默认 PVID 为 VLAN 1，且默认只放行 VLAN 1

## 自测题答案与解析 {#quiz-answers}

**1. 答案：A。** 802.1Q 标签共 4 字节：TPID 2 字节（0x8100）、PRI 3 位、CFI/DEI 1 位、VID 12 位。12 位可表示 0～4095，其中 0 和 4095 保留，可分配的 VLAN 是 1～4094，VLAN 1 是默认 VLAN。

**2. 答案：A。** 无标签帧进入时按 PVID 归入 VLAN 30；VLAN 10、20 都在 tagged 名单里，出方向都保留标签；VLAN 30 在 untagged 名单里，出方向剥标签。B 错在忽略了 PVID 30；C 把 VLAN 20 当成 untagged；D 错在 Hybrid 口不会丢弃无标签帧，会按 PVID 接收。

**3. 答案：A、B、D。** A 正确：子接口用 `dot1q termination vid` 终结 VLAN 标签，`arp broadcast enable` 让子接口转发 ARP 广播；B 正确：VLANIF 编号对应 VLAN，VLAN 没有 up 成员口时接口 down；D 正确：Trunk 默认 PVID 为 1、默认只放行 VLAN 1。C 错误：VLANIF 之间是直连路由，默认互通，不是默认隔离。

---

**下一章预告**：Day 4 讲 STP（Spanning Tree Protocol，生成树协议）。今天用 VLAN 把广播域切小了，可只要交换机之间还连着冗余链路，二层环路就会让广播风暴把整个网络拖垮；明天看交换机怎么用生成树把自己「堵」成一棵没有环的树。
