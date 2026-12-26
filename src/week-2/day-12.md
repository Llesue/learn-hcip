# Day 12 · IS-IS 基础 {#day-12}

<p class="chapter-sub">IS-IS = Intermediate System to Intermediate System（中间系统到中间系统）<br/>NET = Network Entity Title（网络实体标题）<br/>DIS = Designated Intermediate System（指定中间系统）<br/>IIH = IS-IS Hello（IS-IS 问候报文）<br/>LSP = Link State PDU（链路状态协议数据单元）<br/>CSNP = Complete Sequence Number PDU（完全序列号协议数据单元）<br/>PSNP = Partial Sequence Number PDU（部分序列号协议数据单元）</p>

:::key 一句话记住
IS-IS 是直接在**数据链路层**承载的链路状态协议，不依赖 IP（Internet Protocol，互联网协议）；它用 **NET（Network Entity Title，网络实体标题）** 标识路由器，按 **L1（Level 1，第一级）/ L2（Level 2，第二级）** 分层，广播网选 **DIS（Designated Intermediate System，指定中间系统）**（无备份、可抢占、L1/L2 各选一个）。L1 只知道本区域，靠 **L1-2（Level-1-2，第一二级）** 在 L1 LSP 中置 **ATT（Attachment bit，附着位）** 产生默认路由；L2 组成骨干，负责区域间转发；它和 OSPF（Open Shortest Path First，开放最短路径优先）同属链路状态思路。
:::

:::note 范围提示
Day 12 是第 2 周的第二块硬骨头，对应 H12-821（Core，核心方向）的 IS-IS 部分。考试对 IS-IS 的要求比 OSPF 略「概念化」：NET 地址的组成与换算、L1/L2/L1-2 的邻接规则、DIS 与 OSPF DR（Designated Router，指定路由器）的区别、IIH/LSP/CSNP/PSNP 四种报文、窄度量与宽度量，是最常出题的点。今天先打基础，Day 13 再讲 ATT 位细节、次优路径和路由渗透。
:::

## 0. 今天要解决什么问题

远航贸易的运营商客户最近提了一个需求：他们的骨干网准备从 OSPF 迁移到 IS-IS，希望运维团队能看懂 IS-IS 的配置和状态。运维工程师小张第一次打开一台核心路由器的配置，看到的是这样的东西：

```
isis 1
 is-level level-1-2
 network-entity 49.0001.0000.0000.0001.00
```

他冒出四个问题：

- `49.0001.0000.0000.0001.00` 这串数字是什么？为什么不是 IP 地址？`0000.0000.0001` 又是什么？
- 为什么有的路由器是 `level-1`、有的是 `level-1-2`、有的是 `level-2`？它们之间谁能和谁建邻居？
- OSPF 有 DR（Designated Router，指定路由器）/BDR（Backup Designated Router，备份指定路由器），IS-IS 的 DIS 和它有什么不一样？为什么说 DIS 可以抢占？
- 为什么 L1 路由器的路由表里常常只有一条默认路由，看不到其他区域的明细？想看明细要做什么？

学完这一章，你要能：

1. 写出 NET 地址的组成，会根据 System ID 规则把 MAC（Media Access Control，媒体访问控制）地址或 IPv4（Internet Protocol version 4，互联网协议第 4 版）地址转成 System ID；
2. 画出 L1、L2、L1-2 三种路由器的邻接关系图，说出「谁和谁能建什么级别的邻接」；
3. 说清 IIH、LSP、CSNP、PSNP 四种报文各自的作用，以及它们如何完成 LSDB（Link State Database，链路状态数据库）同步；
4. 在 eNSP（Enterprise Network Simulation Platform，企业网络仿真平台）里用三台路由器搭出 L1 + L2 组网，用 `display isis` 系列命令验证并排错。

## 1. 来历：从 OSI 网络层里长出来的路由协议

IS-IS 长这样，和 20 世纪 80 年代 OSI 与 IP 的路线之争有关。

ISO（International Organization for Standardization，国际标准化组织）在制定 OSI（Open Systems Interconnection，开放系统互连）七层模型的同时，也定义了一整套 OSI 网络层协议：网络层服务叫 CLNS（Connectionless-mode Network Service，无连接网络服务），网络层协议叫 CLNP（Connectionless Network Protocol，无连接网络协议），地址体系叫 NSAP（Network Service Access Point，网络服务访问点）。为了让 CLNP 网络里的路由器能自动算路，ISO 在 **1990 年**发布了 **ISO 10589**，定义了 **IS-IS**——全称 Intermediate System to Intermediate System Routing Information Exchange Protocol（中间系统到中间系统路由信息交换协议）。

IS-IS 最初只给 CLNP 用，跟 IP 没关系。但 90 年代初互联网爆发，IETF（Internet Engineering Task Force，互联网工程任务组）在 **RFC 1195**（Request for Comments，互联网标准文档；1990 年）里定义了 **Integrated IS-IS**（集成 IS-IS，也叫 Dual IS-IS）：让 IS-IS 同时承载 CLNP 和 IP 两种网络层的路由信息，把 IP 网段塞进 IS-IS 的 LSP（Link State PDU，链路状态协议数据单元）里。后来 IPv6（Internet Protocol version 6，互联网协议第 6 版）的 IS-IS 扩展（RFC 5308 等）也沿用了同一套机制。华为设备上配置的 `isis` 默认就是集成 IS-IS。

和 OSPF 对比一下就能看出「出身」带来的差别：OSPF 封装在 IP 报文里，IP 头里的协议号是 89，所以接口没有 IP 地址就无法建立 OSPF 邻居；IS-IS 直接在数据链路层封装，以太网上使用 802.3 帧格式、LLC（Logical Link Control，逻辑链路控制）服务访问点字段固定为 `0xFE`，报文里根本没有 IP 头。接口没有配 IP 地址，甚至 IP 地址配错了，只要二层链路是通的、接口上启用了 IS-IS，邻居仍然可以建立起来。

今天 IS-IS 在运营商骨干网、大型数据中心和部分企业核心网里用得很多，原因有几个：

- **直接在数据链路层封装**，不依赖 IP，IP 配置错了也不影响邻居建立，排错更独立；
- **扩展性好**：TLV（Type-Length-Value，类型-长度-值）结构让新特性容易加，大规模路由时比 OSPF 更稳；
- **分层简单**：只有 L1、L2 两层，L1 区域可以做得很大，L2 骨干只负责区域间转发。

## 2. 术语逐个讲

这一章术语多，但可以按「地址与标识」「层次与角色」「报文与度量」三组来记，不要一口气硬背。

### 2.1 地址与标识

:::term IS / ES | Intermediate System / End System（中间系统 / 端系统）
OSI 术语：IS 指路由器，负责转发数据包；ES 指主机（终端），不参与路由计算，只把数据交给最近的 IS。IS-IS 的邻居关系和路由计算只发生在 IS 与 IS 之间。
:::

:::term NET | Network Entity Title（网络实体标题）
IS-IS 用来标识路由器的地址，格式来自 OSI 的 NSAP 地址。NET 由三部分组成：**Area ID（Area Identifier，区域标识符，1～13 字节）+ System ID（System Identifier，系统标识，固定 6 字节）+ NSEL（1 字节，固定为 0x00）**。例如 `49.0001.0000.0000.0001.00` 中 `49.0001` 为 Area ID、`0000.0000.0001` 为 System ID、`00` 为 NSEL，总长 8～20 字节，`49` 开头为私有地址。
:::

:::term System ID | System Identifier（系统标识）
IS-IS 域内唯一标识一台路由器的 6 字节字段，相当于 OSPF 的 Router ID（Router Identifier，路由器标识），通常写成三组四位十六进制，例如 `0000.0000.0001`。工程上常从接口 MAC 地址或 LoopBack（环回接口）的 IPv4 地址转换而来。**同一个域内 System ID 必须唯一。**
:::

:::term NSEL | Network Service Access Point Selector（网络服务访问点选择符）
NET 的最后一个字节，标识网络层服务，配置时固定填 `00`（表示「就是路由器本身」）。非 `00` 的地址表示路由器上的某个上层服务，那是 NSAP 而不是 NET。
:::

### 2.2 层次与角色

:::term Level 1 / Level 2 | Level 1 / Level 2（第一级 / 第二级）
IS-IS 的两级层次。**Level 1** 是区域内路由：L1 路由器只和本区域的 L1 建邻接，只维护 L1 LSDB（Link State Database，链路状态数据库），区域间流量交给 L1-2。**Level 2** 是区域间骨干路由：L2 路由器（以及 L1-2 的 L2 部分）维护 L2 LSDB，负责区域间转发。IS-IS 的区域边界在**路由器上**，不在接口上。
:::

:::term L1 / L2 / L1-2 | Level-1 / Level-2 / Level-1-2 Router（第一级 / 第二级 / 第一二级路由器）
**Level-1 路由器**只维护 L1 LSDB，只和同区域的 L1 建邻接；**Level-2 路由器**只维护 L2 LSDB，可以和不同区域的 L2 建邻接；**Level-1-2 路由器**同时维护两份 LSDB，既和同区域的 L1 建 L1 邻接，也和 L2 建 L2 邻接。华为设备默认级别是 `level-1-2`，可用 `is-level` 修改。
:::

:::term DIS | Designated Intermediate System（指定中间系统）
广播网络（如以太网）上选一台路由器当 **DIS**，负责代表本网段生成**伪节点**（Pseudonode）的 LSP，并周期性发送 CSNP 做数据库同步。和 OSPF 的 DR 相比：**DIS 没有备份（没有 BDR）、可抢占**，优先级默认 64（范围 0～127，0 仍可参选）；广播网上 L1 和 L2 各自独立选一个 DIS。P2P（Point-to-Point，点对点）链路不选 DIS。
:::

### 2.3 报文与度量

:::term IIH | IS-IS Hello（IS-IS 问候报文）
IS-IS 用来发现邻居、维持邻接的报文。分三种：**Level-1 LAN（Local Area Network，局域网）IIH**、**Level-2 LAN IIH**（广播网络）和 **P2P IIH**（点对点链路）。IIH 周期性发送，默认 Hello 间隔 10 秒、Hold 时间 30 秒，报文里带 Circuit Type、System ID、优先级、LAN ID 等字段。
:::

:::term LSP | Link State PDU（链路状态协议数据单元）
IS-IS 的链路状态通告（PDU，Protocol Data Unit，协议数据单元），注意别和 MPLS（Multiprotocol Label Switching，多协议标签交换）的 LSP（Label Switched Path，标签交换路径）混淆。每台路由器以及 DIS 伪节点都产生自己的 LSP，用 TLV 编码携带邻接、接口、IP 网段和度量值，并带序列号、校验和、剩余生存时间（默认 1200 秒，每 900 秒刷新一次）。L1 LSP 只在区域内泛洪，L2 LSP 在骨干内泛洪。
:::

:::term CSNP | Complete Sequence Number PDU（完全序列号协议数据单元）
IS-IS 用来同步 LSDB 的全量摘要报文，携带 LSDB 中所有 LSP 的摘要。广播网由 DIS 周期发送（默认 10 秒），P2P 链路上在邻接建立时互发一次；收到后与自己的 LSDB 比较，缺哪条就发 PSNP 请求。
:::

:::term PSNP | Partial Sequence Number PDU（部分序列号协议数据单元）
IS-IS 用来同步 LSDB 的部分摘要报文，携带部分 LSP 的摘要。它有两个用途：**请求**缺失或更新的 LSP；对收到的 LSP 做**确认**。P2P 链路上 LSP 需要 PSNP 明确确认；广播网上确认通常由 DIS 的周期性 CSNP 统一完成。
:::

:::term Metric | IS-IS Metric（IS-IS 度量值）
IS-IS 接口开销的统称。**窄度量**（narrow metric，默认）：每条接口 1～63，整条路径最大 1023，华为接口默认 10；**宽度量**（wide metric）：每条接口最大 16,777,215，路径最大 4,261,412,864，适合大规模网络和流量工程。华为设备用 `cost-style` 切换（默认 `narrow`，配 `cost-style wide` 用宽度量，同一区域/骨干内要统一）。
:::

## 3. 核心机制一：NET 地址怎么读、怎么写

### 3.1 拆解一个 NET

`49.0001.0000.0000.0001.00` 按字节数拆开：

| 部分 | 内容 | 字节数 | 说明 |
|---|---|---|---|
| Area ID | `49.0001` | 3 | `49` 是私有地址标识（AFI，Authority and Format Identifier，权限与格式标识符），`0001` 是区域编号；Area ID 长度 1～13 字节可变 |
| System ID | `0000.0000.0001` | 6 | 固定 6 字节，写成三组四位十六进制 |
| NSEL | `00` | 1 | 固定 00，表示路由器自身 |

这个例子一共 10 字节。NET 总长 8～20 字节：最短是 Area ID 1 字节 + System ID 6 字节 + NSEL 1 字节，最长是 Area ID 13 字节 + System ID 6 字节 + NSEL 1 字节。计算 Area ID 字节数时，把去掉点号后的十六进制位数除以 2 即可，例如 `49.0001` 是 `490001` 六位，正好 3 字节。

为什么不是 IP 地址？因为 IS-IS 出身于 OSI 网络层，用的是 OSI 的 NSAP 地址体系，和 IP 地址没有任何关系。这也解释了 IS-IS 的一个「超能力」：**邻居建立和 IP 配置无关**——接口上只要启用了 IS-IS，哪怕 IP 地址配错、没配 IP，邻居照样能建起来。

### 3.2 常见写法与换算

- **私有 NET**：以 `49` 开头，例如 `49.0001.0000.0000.0001.00`，企业内部随便用，不经过运营商分配。
- **从 MAC 地址转换**：最直接、最不容易出歧义。MAC `00e0-fc12-3456` 去掉分隔符，写成三组四位：`00e0.fc12.3456`。
- **从 IPv4 地址转换**：常见约定是把四段十进制每段补足 3 位，拼成 12 位十进制数字，再按每 4 位分组写成三组四位。例如 `10.0.0.1` → `010.000.000.001` → `0100.0000.0001`；`192.168.1.1` → `192.168.001.001` → `1921.6800.1001`。这只是方便人记的**编号约定**，不是协议强制的数学换算，管理员完全可以手工编号，只要保证 6 字节、域内唯一即可；考试里更常考 MAC 地址直接转换。
- **同一区域的路由器 Area ID 必须相同**，System ID 各自唯一；不同区域的 L2 邻接不要求 Area ID 一致，但 System ID 仍建议全网唯一。
- **一台路由器可以配多个 NET**（多条 `network-entity`，华为通常最多 3 个，以版本为准），典型用途是**平滑迁移**：改区域号或 System ID 时新旧 NET 同时存在，邻居不会立刻断；多个 NET 的 System ID 通常一致，区域号可以不同，LSP ID 使用主 NET 的 System ID。

### 3.3 配置语法

在系统视图下创建一个 IS-IS 进程，进入 IS-IS 视图配置级别和 NET：

```
isis 1
 is-level level-1
 network-entity 49.0001.0000.0000.0001.00
```

逐行理解：

- `isis 1`：启动 IS-IS 进程，`1` 是**本地进程号**，和 OSPF 的 `ospf 1` 一样，两端不必相同。
- `is-level level-1`：把路由器级别设为 Level-1。可取值是 `level-1`、`level-2`、`level-1-2`，不配时默认 `level-1-2`。
- `network-entity 49.0001.0000.0000.0001.00`：配置 NET。注意它只是给路由器**起名字、定区域**，并不宣告任何 IP 网段；宣告网段靠接口视图下的 `isis enable 1`。

和 OSPF 对比着记：OSPF 是「在进程里用 `network` 圈接口」，IS-IS 是「在接口上用 `isis enable` 投靠进程」，方向正好反过来。所以 IS-IS 接口下看不到 `area` 参数，区域号写在 NET 里，属于整台设备的属性。

几个常见的 NET 配置错误：

| 错误写法 | 问题 | 结果 |
|---|---|---|
| `49.0001.0000.0000.0001` | 漏了最后的 NSEL | 不是合法 NET，配置被拒绝或邻居无法建立 |
| `49.0001.0000.0000.0001.01` | NSEL 不是 `00` | 这是 NSAP 而不是 NET，设备不用它做身份 |
| 两台设备 System ID 相同 | 域内标识冲突 | 邻居异常，LSDB 中 LSP ID 冲突，路由混乱 |

## 4. 核心机制二：邻居建立、邻接关系与 DIS

### 4.1 邻接关系矩阵

IS-IS 的邻接规则比 OSPF 多一个「级别」维度，记这张表就够了：

| 本端级别 | 对端级别 | 能否建邻接 | 说明 |
|---|---|---|---|
| L1 | L1 | 同区域建 L1 邻接；不同区域不建 | 区域边界在路由器上 |
| L2 | L2 | 建 L2 邻接（Area ID 不要求相同） | L2 组成骨干 |
| L1-2 | L1 | 建 L1 邻接 | 双方都参与 L1，要求同区域 |
| L1-2 | L2 | 建 L2 邻接 | 双方都参与 L2，不要求 Area ID 相同 |
| L1-2 | L1-2 | 同区域建 L1 邻接，同时建 L2 邻接 | 一份 IIH 可同时建两种邻接 |
| L1 | L2 | 不能直接建邻接 | 级别没有交集 |

一句话：**看双方级别有没有交集，有交集才建邻接；L1 邻接要求 Area ID 相同，L2 邻接不要求。** 放到今天的实验里，R1（L1）与 R2（L1-2）只建 L1 邻接，R2 与 R3（L2）只建 L2 邻接，R1 与 R3 不能直接建邻接。

### 4.2 邻居是怎么建起来的

IS-IS 在数据链路层直接发 IIH 报文（不经过 IP）。以广播网为例：

1. 路由器每隔 Hello 间隔向组播地址发 LAN IIH，带自己的 System ID、Area ID、Circuit Type、优先级、LAN ID（DIS 的 System ID + 伪节点编号）等；L1-2 接口同时发 L1 和 L2 两种 IIH。
2. 收到 IIH 后检查级别、Circuit Type、区域（L1 时检查）、认证等参数，把对方加入邻居表。邻居状态从 `Down` 到 `Initial`，再在 IIH 里看到自己的 System ID 后进入 `Up`。
3. 邻接建立后进入 LSDB 同步：广播网由 DIS 周期发 CSNP，P2P 链路两端互发 CSNP，缺 LSP 用 PSNP 请求、用 LSP 补齐（见 6.3 节）。

默认 Hello 10 秒、Hold 30 秒（3 倍关系）。Hold 时间到期还没收到新 IIH，邻居就会被拆除；`display isis interface` 可以查看接口上的 Hello、Hold、Circuit Type 和 DIS 信息。

### 4.3 DIS 与 OSPF DR 的对比

| 对比项 | OSPF DR | IS-IS DIS |
|---|---|---|
| 备份 | 有 BDR | **没有备份**，DIS 失效后重新选 |
| 抢占 | **不可抢占** | **可抢占**：优先级更高的路由器加入立刻成为 DIS |
| 优先级默认值 | 1（0 不参选） | 64（范围 0～127，0 仍可参选） |
| 选举维度 | 每个广播网段一个 DR | 广播网段上 **L1、L2 各选一个 DIS** |
| 选举平局 | Router ID 大者当选 | 优先级相同通常比较接口 MAC 地址，大者当选（以设备版本为准） |
| 伪节点 | DR 生成二类 Network-LSA | DIS 生成伪节点 LSP（LSP ID 形如 `xxxx.xxxx.xxxx.01-00`） |
| 数据库同步 | DD（Database Description，数据库描述）主从协商（ExStart/Exchange） | DIS 周期发 CSNP（默认 10 秒） |
| 邻接关系 | DROther 之间停 2-Way | 同级路由器之间都建立邻接，LSP 泛洪由 DIS 协调 |

:::note 为什么 IS-IS 的邻接看起来「全连接」
OSPF 里 DROther 之间不建邻接是为了减少邻接数量；IS-IS 广播网上所有同级路由器之间都会建立邻接（都到 Up），但 LSP 泛洪和数据库同步由 DIS 统一协调（DIS 发 CSNP、生成伪节点 LSP），所以开销同样可控。IS-IS 用伪节点 LSP 表示「这个网段连接了哪些路由器」，不必每台路由器都描述整个网状邻居关系，这一差异考试常拿来对比。
:::

DIS 可抢占的实际影响：新接入一台优先级更高的路由器后，它会在几次 Hello 交互后抢走 DIS 角色，原 DIS 停止生成伪节点 LSP，新 DIS 生成新的伪节点 LSP，网段拓扑短暂变化。生产上通常把核心设备的 DIS 优先级调高（如 `isis dis-priority 100`）；只有两台设备时可以在两端都配 `isis circuit-type p2p`，不选 DIS。

### 4.4 路由泄漏：让 L1 看到区域外明细

L1 路由器只维护 L1 LSDB，默认只能通过 ATT 位触发的默认路由访问其他区域。如果业务确实需要 L1 看到其他区域的明细路由（比如做策略路由、精确选路，或让 L2 侧看到 L1 网段），可以在 L1-2 路由器上配置**路由泄漏**（route leaking）：

```
isis 1
 import-route isis level-2 into level-1
 import-route isis level-1 into level-2
```

- `import-route isis level-2 into level-1`：把 L2 路由引入 L1，让 L1 路由器在 L1 LSP 里学到其他区域的明细；
- `import-route isis level-1 into level-2`：把 L1 路由引入 L2，让 L2 路由器学到 L1 区域的明细；
- 两条命令都只能配在 **L1-2 路由器**上；可配合 `filter-policy` 或 `route-policy` 只泄漏需要的前缀，避免 LSDB 膨胀和次优路径。

详细过程和副作用 Day 13 再讲；先记住：**默认情况下 L1 不知道区域外明细，L2 也未必知道 L1 内部明细；需要双向互通明细时，要在 L1-2 上按需泄漏并做好过滤。**

## 5. 核心机制三：LSP、ATT 位与路由计算

### 5.1 L1 与 L2 的 LSDB

| 数据库 | 内容 | 谁维护 | 泛洪范围 |
|---|---|---|---|
| L1 LSDB | 本区域所有 L1 路由器的 L1 LSP + 广播网伪节点的 L1 LSP | L1、L1-2 | L1 区域内 |
| L2 LSDB | 所有 L2/L1-2 路由器的 L2 LSP + 广播网伪节点的 L2 LSP | L2、L1-2 | 整个 L2 骨干 |

- **L1 路由器**只有 L1 LSDB，通过 SPF（Shortest Path First，最短路径优先）算出区域内路由；
- **L2 路由器**只有 L2 LSDB，算出区域间路由；
- **L1-2 路由器**同时维护两份 LSDB，既参与 L1 的 SPF 也参与 L2 的 SPF。

每条 LSP 用一个 **LSP ID（LSP Identifier，LSP 标识符）** 唯一标识，格式是「6 字节 System ID + 1 字节伪节点 ID（Pseudonode ID）+ 1 字节 LSP 编号」：`0000.0000.0001.00-00` 是 R1 自己的路由器 LSP；`0000.0000.0001.01-00` 是 R1 作为 DIS 生成的伪节点 LSP（伪节点 ID 非 0）；`0000.0000.0001.00-01` 是第一条 LSP 装不下时产生的第一个分片。

LSP 带有序列号（每更新一次递增）、校验和、剩余生存时间。默认剩余生存时间 1200 秒，路由器每 900 秒（15 分钟）刷新一次自己的 LSP；1200 秒内一直没收到刷新，LSP 会老化到 0 并被清除，然后触发重新计算。这和 OSPF 的 LSA（Link State Advertisement，链路状态通告）老化类似，只是计时器和字段名不同。

### 5.2 ATT 位与默认路由

L1 路由器不知道其他区域的网段，靠 **ATT 位**访问外部：

- L1-2 在自己产生的 **L1 LSP** 里把 ATT 位置 1，表示「我连着 L2 骨干，本区域可以去我这儿出区」；
- L1 收到带 ATT 位置 1 的 L1 LSP 后，自动生成一条**指向该 L1-2 的默认路由**（`0.0.0.0/0`）；
- 多个 L1-2 都置了 ATT 位时，L1 选距离最近（度量最小）的那个作为默认路由下一跳；
- L1-2 的 L2 邻接断了就不再置 ATT 位，L1 会撤销这条默认路由。

ATT 位只表示「我能连到外面」，并不表示「外面有什么」，所以 L1 去其他区域都靠默认路由兜底。副作用是：如果某台 L1-2 在 L2 侧没有到达某个区域的路由，L1 的流量会被它黑洞掉；有多个 L1-2 时，还可能因为某台 L1-2 的 L1 度量更小而把流量吸过去，产生次优路径。Day 13 会讲怎么用路由渗透和过滤优化。

### 5.3 度量与 SPF

IS-IS 的 SPF 和 OSPF 一样是 Dijkstra 算法，以自己为根在 LSDB 上跑最短路，把到每个网段的最短路径写入路由表（RIB，Routing Information Base，路由信息库）。区别在于度量：

| 项目 | 窄度量（narrow） | 宽度量（wide） |
|---|---|---|
| 每条接口度量范围 | 1～63 | 1～16,777,215 |
| 整条路径最大度量 | 1023 | 4,261,412,864 |
| 华为接口默认度量 | 10 | 10 |
| 是否按带宽自动变化 | 不会，默认所有接口一样 | 不会，仍需手工 `isis cost` 或按版本自动计算 |
| 典型用途 | 小型网络 | 大型网络、按带宽选路、流量工程扩展 |
| 配置方式 | 默认 | IS-IS 视图下 `cost-style wide` |

默认的**窄度量**下所有接口度量都是 10，选路基本变成「比跳数」，千兆链路和百兆链路一样「贵」。要按带宽选路，可以手工改窄度量接口度量（上限 63，大网容易不够用），或者切到**宽度量**（`cost-style wide`）并在接口下用 `isis cost` 按带宽设置。注意 `cost-style` 要在同一区域/骨干内统一，宽窄度量不匹配会导致邻居虽然 Up、但路由学不全。

```
isis 1
 cost-style wide
interface GigabitEthernet0/0/0
 isis cost 100
```

这两段分别是在 IS-IS 视图切宽度量、在接口视图把 IS-IS 度量设为 100。`isis cost` 的上限由度量风格决定：窄度量 1～63，宽度量可到 16,777,215；不同 VRP（Versatile Routing Platform，通用路由平台）版本可能有差异，敲之前用 `?` 核对。

最后补一个选路细节：华为设备上不同路由来源有默认优先级（Preference），数值越小越优先，常见值为直连 0、OSPF 10、IS-IS 15、静态路由 60，所以同一前缀同时被 OSPF 和 IS-IS 通告时通常选 OSPF。

## 6. 核心机制四：四种报文与数据库同步

### 6.1 PDU 类型与公共头部

IS-IS 的所有报文统称 **PDU（Protocol Data Unit，协议数据单元）**。虽然报文名字很多，但公共头部是统一的 8 字节，后面再按类型接各自的固定头和 TLV：

| 字段 | 长度 | 说明 |
|---|---|---|
| 域内路由协议鉴别符 | 1 字节 | 固定 `0x83`，抓包看到 `0x83` 开头基本可判断是 IS-IS |
| ID 长度 | 1 字节 | 固定为 6，对应 6 字节 System ID |
| PDU 类型 | 1 字节 | 高 3 位保留，低 5 位是类型码，如 15、18、24 |
| 最大区域地址数 | 1 字节 | 华为常见为 3 |

按 PDU 类型码，可以把 IS-IS 的报文整理成下表：

| PDU 类型 | 类型码 | 谁发 | 作用 |
|---|---|---|---|
| L1/L2 LAN IIH | 15/16 | 广播网上的对应级别路由器 | 发现和维持 L1/L2 邻居、选举本级别 DIS |
| P2P IIH | 17 | 点对点链路两端 | 发现和维持点对点邻居，不选 DIS |
| L1/L2 LSP | 18/20 | 对应区域内每台路由器和 DIS 伪节点 | 携带拓扑、邻接、IP 网段和度量 |
| L1/L2 CSNP | 24/25 | 对应级别的 DIS（P2P 建邻接时也发） | 携带对应级别 LSDB 全量摘要 |
| L1/L2 PSNP | 26/27 | 对应级别路由器按需发送 | 请求缺失/更新的 LSP，或确认收到的 LSP |

### 6.2 IIH：打招呼、建邻居、选 DIS

IIH 是 IS-IS 的 Hello 报文，承担三件事：发现邻居、协商邻接级别、在广播网上携带 DIS 选举信息。它在广播网上发的组播 MAC 与级别一一对应：

| 报文 | 目的 MAC | 说明 |
|---|---|---|
| L1 LAN IIH | `0180-c200-0014` | All L1 ISs（所有 L1 中间系统） |
| L2 LAN IIH | `0180-c200-0015` | All L2 ISs（所有 L2 中间系统） |
| P2P IIH | `0900-2b00-0005` | All ISs（所有中间系统），P2P 链路使用 |

广播网 IIH 的关键字段有 Circuit Type（接口级别类型）、Source ID（发送者 System ID）、Holding Time（Hold 时间）、Priority（DIS 优先级）和 LAN ID（DIS 的 System ID + 伪节点编号）。L1-2 接口同时发 L1 和 L2 两种 IIH，所以同一对 L1-2 可以同时建立两个邻接。

P2P 链路的 IIH 不选 DIS，没有 LAN ID、优先级等选举字段，两端协商 Circuit Type 和级别、确认双向可达后进入 Up；因为没有伪节点，数据库同步也更简单。

### 6.3 CSNP、PSNP 与 LSP：数据库怎么同步

IS-IS 的数据库同步可以概括为「**CSNP 摘要 → PSNP 请求 → LSP 补齐 → PSNP 确认**」四步，和 OSPF 的「DD（Database Description，数据库描述）→ LSR（Link State Request，链路状态请求）→ LSU（Link State Update，链路状态更新）→ LSAck（Link State Acknowledgment，链路状态确认）」一一对应，只是报文名字不同：

```
R1（普通路由器）                DIS（例如 R2）                  R3
      |                              |                          |
      |<--------- CSNP（10 秒）------|  （携带 LSDB 全量 LSP 摘要）
      |                              |                          |
      | 比较后发现缺少某条 LSP        |                          |
      |-------- PSNP（请求）-------->|                          |
      |<-------- LSP（补齐）---------|                          |
      |                              |                          |
      |  广播网：等下一轮 CSNP 统一确认                            |
      |  P2P：收到 LSP 后回 PSNP 确认                            |
```

两种链路上的同步行为略有不同：

| 场景 | 摘要怎么发 | 缺 LSP 怎么办 | 怎么确认 |
|---|---|---|---|
| 广播网 | DIS 每 10 秒发一次 CSNP | 路由器发 PSNP 向 DIS 请求，DIS 回 LSP | 由 DIS 的周期性 CSNP 统一确认，减少确认风暴 |
| P2P | 邻接建立时两端互发一次 CSNP | 路由器发 PSNP 请求，对端回 LSP | 收到 LSP 后用 PSNP 明确确认 |

除了 CSNP/PSNP，LSP 本身的泛洪也要可靠：接口状态、网段或度量变化时，路由器把 LSP 序列号加 1 并重新泛洪；邻居比较序列号，新的就更新 LSDB 并继续泛洪，相同或更旧的丢弃。LSP 里的 TLV 让 IS-IS 可以灵活携带 IPv4、IPv6、流量工程等信息，这是它扩展性好的根本原因。

### 6.4 和 OSPF 报文对照

| 作用 | IS-IS 报文 | OSPF 对应报文 |
|---|---|---|
| 发现邻居、保活、选 DIS/DR | IIH | Hello |
| 携带链路状态信息 | LSP | LSA |
| 交换数据库摘要 | CSNP | DD |
| 请求缺失条目 | PSNP | LSR |
| 确认收到 | PSNP | LSAck |

注意两点：IS-IS 的 PSNP 身兼「请求」和「确认」两职，OSPF 则分成 LSR 和 LSAck；IS-IS 的 CSNP 是 DIS 单向周期发的，OSPF 的 DD 是主从协商、双向交互的。

## 7. 实验：三台路由器 L1 / L2 组网

这个实验用 eNSP 中的 AR（Access Router，接入路由器）系列路由器，命令以常见的 VRP 版本为准。目标有四个：核对邻居级别、对比 L1/L2 两份 LSDB、观察 ATT 位触发默认路由、验证 DIS 抢占与路由泄漏前后的变化。

### 7.1 拓扑与地址规划

远航贸易总部核心机房用 IS-IS 串起三个区域：PC1 模拟办公终端，R1 是区域 49.0001 内部的 L1 路由器，R2 是连接本区域和骨干的 L1-2，R3 是骨干侧的 L2。`GE0/0/0` 即 `GigabitEthernet0/0/0`，`Lo0` 即 `LoopBack0`。

```
PC1 10.0.1.10/24
   |
   | GE0/0/1 10.0.1.1/24
[R1] L1   LoopBack0 10.255.0.1/32
   |
   | GE0/0/0 10.0.12.1/24 ==== 10.0.12.2/24 GE0/0/0
[R2] L1-2 LoopBack0 10.255.0.2/32
   |
   | GE0/0/1 10.0.23.2/24 ==== 10.0.23.3/24 GE0/0/0
[R3] L2   LoopBack0 10.255.0.3/32
```

| 设备 | 级别 | Area ID | System ID | NET | 接口 |
|---|---|---|---|---|---|
| R1 | level-1 | 49.0001 | 0000.0000.0001 | 49.0001.0000.0000.0001.00 | GE0/0/0 10.0.12.1/24，GE0/0/1 10.0.1.1/24，Lo0 10.255.0.1/32 |
| R2 | level-1-2 | 49.0001 | 0000.0000.0002 | 49.0001.0000.0000.0002.00 | GE0/0/0 10.0.12.2/24，GE0/0/1 10.0.23.2/24，Lo0 10.255.0.2/32 |
| R3 | level-2 | 49.0002 | 0000.0000.0003 | 49.0002.0000.0000.0003.00 | GE0/0/0 10.0.23.3/24，Lo0 10.255.0.3/32 |

PC1 的 IP 配 `10.0.1.10/24`，网关配 `10.0.1.1`。R1 与 R2 同区域，建 L1 邻接；R2 与 R3 建 L2 邻接（R3 是 L2-only，Area ID 不同不影响 L2 邻接）；R1 与 R3 不能直接建邻接。

### 7.2 命令对照表

| 命令 | 作用 | 视图 |
|---|---|---|
| `isis 1` | 启动 IS-IS 进程 1 | 系统视图 |
| `is-level level-1\|level-2\|level-1-2` | 设置路由器级别（默认 level-1-2） | IS-IS 视图 |
| `network-entity 49.0001.0000.0000.0001.00` | 配置 NET | IS-IS 视图 |
| `isis enable 1` | 接口启用 IS-IS 进程 1 | 接口视图 |
| `isis circuit-type p2p` | 接口按 P2P 方式建邻接 | 接口视图 |
| `isis dis-priority 100` | 修改 DIS 优先级（范围 0～127） | 接口视图 |
| `isis cost 100` | 修改接口 IS-IS 度量值 | 接口视图 |
| `cost-style wide` | 切换为宽度量 | IS-IS 视图 |
| `import-route isis level-2 into level-1` | 把 L2 路由泄漏到 L1（仅 L1-2） | IS-IS 视图 |
| `import-route isis level-1 into level-2` | 把 L1 路由泄漏到 L2（仅 L1-2） | IS-IS 视图 |
| `display isis peer` | 查看 IS-IS 邻居和级别 | 任意视图 |
| `display isis interface` | 查看接口 IS-IS 参数、DIS 信息 | 任意视图 |
| `display isis lsdb` | 查看 LSDB（可加 `level-1` / `level-2`） | 任意视图 |
| `display isis lsdb verbose` | 查看 LSP 明细（含 ATT 等字段） | 任意视图 |
| `display isis route` | 查看 IS-IS 算出的路由 | 任意视图 |

### 7.3 第 1 步：配置 R1（L1）

```
system-view
sysname R1
isis 1
 is-level level-1
 network-entity 49.0001.0000.0000.0001.00
quit
interface GigabitEthernet0/0/0
 ip address 10.0.12.1 24
 isis enable 1
interface GigabitEthernet0/0/1
 ip address 10.0.1.1 24
 isis enable 1
interface LoopBack0
 ip address 10.255.0.1 32
 isis enable 1
quit
```

这段配置创建 IS-IS 进程 `1`，级别 `level-1`，NET 区域号 `49.0001`、System ID `0000.0000.0001`；随后在三个接口上配 IP 并执行 `isis enable 1`。关键点：IS-IS 靠接口 `isis enable` 宣告网段，不是靠 `network` 命令；路由器级别是设备级的，三个接口都属于 `49.0001`；LoopBack0 配成 `/32` 并通告后可作为稳定测试地址。

### 7.4 第 2 步：配置 R2（L1-2）

```
system-view
sysname R2
isis 1
 is-level level-1-2
 network-entity 49.0001.0000.0000.0002.00
quit
interface GigabitEthernet0/0/0
 ip address 10.0.12.2 24
 isis enable 1
interface GigabitEthernet0/0/1
 ip address 10.0.23.2 24
 isis enable 1
interface LoopBack0
 ip address 10.255.0.2 32
 isis enable 1
quit
```

R2 的级别是 `level-1-2`（也是华为默认级别），NET 区域号同样是 `49.0001`，所以能和 R1 建 L1 邻接。GE0/0/1 连接区域号为 `49.0002` 的 R3，但 L2 邻接不检查对方 Area ID，因此这条链路建立 L2 邻接。R2 同时维护两份 LSDB，在 L1 LSP 中把 ATT 位置 1，并在 L2 中通告自己的直连网段。

### 7.5 第 3 步：配置 R3（L2）

```
system-view
sysname R3
isis 1
 is-level level-2
 network-entity 49.0002.0000.0000.0003.00
quit
interface GigabitEthernet0/0/0
 ip address 10.0.23.3 24
 isis enable 1
interface LoopBack0
 ip address 10.255.0.3 32
 isis enable 1
quit
```

R3 只做 L2 路由器，NET 区域号是 `49.0002`。它只与 R2 建 L2 邻接，不维护 L1 LSDB，也不会收到区域 49.0001 内部的 L1 LSP。LoopBack0 `10.255.0.3/32` 放进 R3 的 L2 LSP，由 R2 泛洪到整个 L2 骨干。

### 7.6 验证

在 R2 上：

```
display isis peer
display isis lsdb
display isis route
```

预期：

- `display isis peer`：R2 看到 R1 的 L1 邻接和 R3 的 L2 邻接，均为 `Up`；R1 只看到 L1 邻居 R2，R3 只看到 L2 邻居 R2。
- `display isis lsdb`：R2 同时有 Level-1 和 Level-2 两个数据库；R1 只有 L1 LSP，R3 只有 L2 LSP。
- `display isis route`：R2 既有 L1 路由（如 10.0.1.0/24、10.255.0.1/32），也有 L2 路由（如 10.255.0.3/32）。

在 R1 上：

```
display isis peer
display isis lsdb verbose
display isis route
display ip routing-table protocol isis
```

预期 R1 只看到 L1 邻居 R2；路由表里除本区域直连和 R2 通告进 L1 的网段（如 10.0.12.0/24、10.255.0.2/32）外，还有一条指向 10.0.12.2 的 `0.0.0.0/0` 默认路由，由 R2 的 L1 LSP 中 ATT 位置 1 触发；`display isis lsdb verbose` 中可看到 ATT 字段为 1。

在 R3 上：

```
display isis peer
display isis route
display ip routing-table protocol isis
```

预期 R3 有到 R2 直连网段和两台 L2 路由器 LoopBack 的 L2 路由，但**没有 10.0.1.0/24、10.255.0.1/32**（这些是区域 49.0001 的 L1 路由，没有渗透到 L2）。

提前说明：**默认配置下 PC1 直接 `ping 10.255.0.3` 不通。** 去程没问题：PC1 的请求经 R1 默认路由到 R2，再由 R2 经 L2 转给 R3；但 R3 没有 10.0.1.0/24 的回程路由，ICMP（Internet Control Message Protocol，互联网控制报文协议）应答回不来。可在 R1 上用源地址验证去程：

```
ping -a 10.0.12.1 10.255.0.3
```

`10.0.12.0/24` 是 R2 的直连网段并在 L2 中通告，所以 R3 有回程路由，这个 ping 能通；用 `10.0.1.10` 作源就不通。R3 上 `ping 10.255.0.1` 也不通，因为 R3 没有到该地址的路由。这证明 L1 路由不会自动进入 L2，7.7 节用路由泄漏解决。

### 7.7 验证路由泄漏

在 R2 的 IS-IS 视图下配置双向泄漏：

```
isis 1
 import-route isis level-2 into level-1
 import-route isis level-1 into level-2
```

第一条把 L2 明细引入 L1，R1 因此学到 `10.255.0.3/32`；第二条把 L1 明细引入 L2，R3 因此学到 `10.0.1.0/24`、`10.255.0.1/32`。两条命令都只能配在 L1-2 上。

验证：

```
display isis route
display ip routing-table protocol isis
```

此时 R1 能看到 `10.255.0.3/32` 的明细，R3 能看到 `10.0.1.0/24` 和 `10.255.0.1/32`；PC1 `ping 10.255.0.3`、R3 `ping 10.255.0.1` 应该都能通。生产上不应不加过滤地全量泄漏，否则 LSDB 膨胀、可能次优，Day 13 会讲过滤。

### 7.8 观察 DIS

在 R2 的 GE0/0/0 上执行 `display isis interface GE0/0/0`，能看到 `Circuit Type`、`Level-1 DIS`、`Priority`（默认 64）、Hello 与 Hold 时间。R1—R2 是以太网广播网，两台 L1 路由器会选出一个 DIS；把某台接口的 `isis dis-priority` 调大（如 100），几秒内它就会抢占成为新 DIS，`Level-1 DIS` 和伪节点 LSP 的 LSP ID 随之变化。

### 7.9 排错清单

| 现象 | 可能原因 | 检查与处理 |
|---|---|---|
| `display isis peer` 看不到邻居 | 接口没执行 `isis enable 1`；NET 没配或 NSEL 不是 `00`；链路本身 Down | 检查接口配置和物理状态；用 `display isis interface` 确认接口已参与 IS-IS |
| 邻居起不来或只有单向 | 级别没有交集；L1 邻接 Area ID 不同；Circuit Type 一边 P2P 一边广播；认证不一致 | 对照 4.1 检查级别和区域；`display isis interface` 看参数 |
| 邻居 Up 但学不到对方路由 | 宽窄度量不一致；接口未启用；有过滤策略；L1-only 看不到 L2 明细 | 统一 `cost-style`；看 `display isis lsdb` 有无对方 LSP；查 `filter-policy` |
| L1 路由表没有默认路由 | R2 的 L2 邻接断了，ATT 位没有置 1 | 在 R2 上看 L2 邻居是否 Up；在 R1 上 `display isis lsdb verbose` 看 ATT 字段 |
| R1 有默认路由但业务不通 | R2 在 L2 侧没有明细路由，或对端区域没有回程路由 | 分段 ping、逐跳看路由表；必要时配置路由泄漏 |
| 路由混乱或邻居异常 | System ID 冲突；NET 配错 | 检查 System ID 唯一；修正后重新建立邻居 |

## 8. 考点与必背

| 等级 | 要掌握的内容 |
|---|---|
| **★★★ 必须背** | NET 组成：Area ID（1～13 字节）+ System ID（6 字节）+ NSEL（1 字节，00），总长 8～20 字节；System ID 从 MAC/IP 转换；三种级别与邻接矩阵（L1-L1 同区域、L2-L2 任意区域、L1-2 两边都建、L1 与 L2 不建）；DIS 与 DR 的区别（无 BDR、可抢占、L1/L2 各一个、优先级默认 64 范围 0～127、0 仍参选）；四种报文与同步流程；ATT 位与 L1 默认路由；窄度量（接口 1～63、路径 1023、默认 10）与宽度量；默认级别 level-1-2；数据链路层封装、不依赖 IP；区域边界在路由器上 |
| **★★ 会用** | 华为配置：`isis 1`、`is-level`、`network-entity`、接口 `isis enable 1`、`isis dis-priority`、`isis circuit-type p2p`、`isis cost`、`cost-style wide`；`import-route isis level-2 into level-1` 与 `import-route isis level-1 into level-2`；`display isis peer/interface/lsdb/route` 解读；L1 靠默认路由访问其他区域；路由泄漏前 R3 看不到 L1 网段、PC1 ping R3 不通的原因 |
| **★ 了解** | ISO 10589 与 RFC 1195（Integrated IS-IS）、RFC 5308（IPv6）；CLNP/CLNS/NSAP 背景；PDU 类型码 15/16/17/18/20/24/25/26/27；伪节点 LSP ID 形如 `xxxx.xxxx.xxxx.01-00`；P2P 不选 DIS、用 CSNP/PSNP 同步；LSP 刷新 900 秒、剩余生存时间 1200 秒；Hello 10 秒、Hold 30 秒 |

### 8.1 记忆口诀

- **「区域 + 系统 + 选择符，1 到 13、6、1」**：NET 三部分字节数，总长 8～20 字节。
- **「L1 同区，L2 通吃，L1-2 两头建，L1 和 L2 不见面」**：邻接矩阵。
- **「DIS 没备份、能抢占、L1/L2 各一个、优先级 64」**：DIS 与 DR 的区别。
- **「CSNP 摘要，PSNP 请求确认，LSP 送货」**：数据库同步三件套。
- **「ATT 置一，L1 得默认；想看明细，L1-2 上做泄漏」**：L1 默认路由来源与路由泄漏。

### 8.2 高频易错点清单

| <span class="mark-bad">常见误解</span> | <span class="mark-good">正确理解</span> |
|---|---|
| IS-IS 和 OSPF 一样封装在 IP 报文里 | IS-IS 直接在数据链路层封装，以太网上使用 802.3 帧、LLC 服务访问点为 `0xFE`，不经过 IP 头，邻居建立不依赖 IP 地址 |
| NET 最后一段可以省略 | NSEL 必须写 `00`，NET 总长 8～20 字节；非 `00` 是 NSAP 不是 NET |
| L1 路由器和 L2 路由器可以直接建邻接 | L1 与 L2 没有共同级别，不能直接建邻接，需要 L1-2 过渡 |
| IS-IS 的区域边界在接口上 | IS-IS 的区域边界在路由器上：一台路由器的所有接口属于同一个区域 |
| DIS 像 DR 一样不可抢占、有 BDR | DIS 可抢占、没有 BDR；优先级默认 64，范围 0～127，0 仍可参选；同网段 L1、L2 各选一个 |
| L1 路由器能自动学到其他区域的明细路由 | 默认只能靠 ATT 位触发的默认路由访问外部；要明细必须在 L1-2 上配置路由泄漏并做好过滤 |

:::exam 考试速记
NET 题先拆字节：前段是 Area ID（可变长）、后 7 字节是 System ID（6）+ NSEL（1，固定 00）；问「哪两台能建邻接」查级别交集和 Area ID；问「DIS 和 DR 区别」答无 BDR、可抢占、优先级 64、L1/L2 各选一个；问「L1 怎么访问其他区域」答靠 L1-2 的 ATT 位产生的默认路由；问「报文缩写」对号入座：IIH 打招呼、LSP 送链路状态、CSNP 全量摘要、PSNP 部分请求确认。记住 IS-IS 在数据链路层封装、邻居建立不依赖 IP。
:::

## 9. 自测题（3 题） {#quiz}

**1.【单选】** 下列关于 IS-IS NET 地址的说法，正确的是：

A. NET 由 Area ID、System ID、NSEL 三部分组成，其中 System ID 固定 6 字节，NSEL 固定为 00  
B. NET 就是 IPv6 地址的另一种写法  
C. Area ID 固定 6 字节，System ID 长度可变  
D. 路由器可以省略 NET 末尾的 00 不写

**2.【单选】** 关于 IS-IS 的 DIS 与 OSPF 的 DR，下列说法正确的是：

A. 两者都有备份（BDR），且都不可抢占  
B. IS-IS 的 DIS 没有备份、可抢占，同一广播网段上 L1 和 L2 各选一个 DIS  
C. IS-IS 的 DIS 优先级默认是 1，范围 0～255，0 表示不参选  
D. OSPF 的 DR 和 IS-IS 的 DIS 都只在整个广播网段选一个，不区分级别

**3.【多选】** 关于 IS-IS 的邻居、报文与路由，下列说法正确的有：

A. L1 路由器与同区域的 L1 路由器建立 L1 邻接，与 L2 路由器不能直接建立邻接  
B. L1-2 路由器同时维护 Level-1 和 Level-2 两份 LSDB  
C. IS-IS 的 CSNP 携带 LSDB 中所有 LSP 的摘要，DIS 周期性发送，用于数据库同步  
D. L1 路由器根据 L1-2 路由器 L1 LSP 中的 ATT 位产生默认路由，访问其他区域

## 自测题答案与解析 {#quiz-answers}

**1. 答案：A。** NET = Area ID（1～13 字节）+ System ID（固定 6 字节）+ NSEL（1 字节，固定 00），总长 8～20 字节，A 正确。B 错在 NET 是 OSI NSAP 体系的地址，与 IPv6 无关；C 把两个字段的长度说反；D 错在 NSEL 必须写 `00`。

**2. 答案：B。** IS-IS 的 DIS 没有备份、可抢占，且广播网段上 L1 和 L2 各选一个 DIS，B 正确。A 把 DIS 说成有备份且不可抢占；C 把 OSPF DR 的优先级默认值和范围套到了 DIS 上（DIS 默认 64、范围 0～127，0 仍可参选）；D 错在 IS-IS 按级别各选一个。

**3. 答案：A、B、C、D。** A 正确：L1 与 L2 无共同级别，不能直接建邻接；B 正确：L1-2 同时维护两份 LSDB，并分别参与 L1 和 L2 的 SPF；C 正确：CSNP 是 LSDB 全量摘要，广播网上由 DIS 周期发送；D 正确：L1 靠 L1-2 的 L1 LSP 中 ATT 位触发的默认路由出区域。补充：P2P 链路不选 DIS，两端互发 CSNP 并用 PSNP 请求、确认。

---

**下一章预告**：Day 13 讲 IS-IS 进阶：ATT 位的完整过程、L1/L2 次优路径是怎么产生的、路由渗透（`import-route isis level-2 into level-1` 与 `import-route isis level-1 into level-2`）与过滤（`filter-policy`）怎么做，以及 LSP ID、控制位与度量细节。今天先把「L1 只知本区、L2 管骨干、ATT 给默认、泄漏看需求」这四句话记牢。
