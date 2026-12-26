# Day 16 · BGP 属性 {#day-16}

<p class="chapter-sub">BGP = Border Gateway Protocol（边界网关协议）<br/>AS = Autonomous System（自治系统）<br/>eBGP / iBGP = External / Internal Border Gateway Protocol（外部 / 内部边界网关协议）<br/>AS_Path = Autonomous System Path（自治系统路径）<br/>Local_Pref = Local Preference（本地优先级）<br/>MED = Multi-Exit Discriminator（多出口鉴别器）<br/>NLRI = Network Layer Reachability Information（网络层可达性信息）</p>

:::key 一句话记住
BGP 属性是写在 Update 报文里的「路由标签」，既决定选路，也是策略的抓手。按「是否所有实现都认识」和「能否跨 AS 继续传」分四类：**公认必遵**（Origin、AS_Path、Next_Hop）、**公认自决**（Local_Pref、Atomic Aggregate）、**可选传递**（Community、Aggregator）、**可选非传递**（MED、Originator ID、Cluster List）。**Local_Pref 大者优、默认 100、只在 iBGP 内传；MED 小者优、默认 0、默认只比较来自同一相邻 AS 的路由；AS_Path 短者优；Origin 优先级 i > e > ?；Next_Hop 必须可达；Community 默认不带出去，要配 `advertise-community`。**
:::

:::note 范围提示
Day 16 是 BGP 部分的核心，在华为数通认证体系中对应 Core Technology（核心方向，考试代号 H12-821）的高频考点，也对 Advanced（高级方向，H12-831）的 BGP 策略题有帮助。考试常考属性分类、方向、默认值、传递范围，以及 Community 用法和 Origin 优先级。它上承 Day 15 的邻居建立与路由传递，下接 Day 17 的 11 步选路和 Day 18 的 RR（Route Reflector，路由反射器）防环属性（Originator ID、Cluster List）。今天把六七个常用属性的「谁设、怎么传、怎么比、怎么配」四件事记清楚。
:::

## 0. 今天要解决什么问题

远航贸易总部通过边界路由器 R1 接了两家运营商（运营商 A 的设备 R2，AS 65002；运营商 B 的设备 R3，AS 65003）。两家都通告了同一条模拟外部报销平台网段 `203.0.113.0/24`，财务部员工访问 `203.0.113.10` 时，流量从哪个出口走，取决于 R1 的 BGP 选路结果。R1 的 BGP 表里出现两条候选：

```
 *>  203.0.113.0/24   10.0.12.2   0   100   0   65002i
 *   203.0.113.0/24   10.0.13.3   0   100   0   65003i
```

先学会读这张简表。每列含义如下（以常见 VRP（Versatile Routing Platform，通用路由平台）输出为例）：

| 列 | 含义 | 本例取值 |
|---|---|---|
| `*` / `>` | `*` 表示路由有效（下一跳可达、防环通过）；`>` 表示当前最优，会写入路由表 | 第一条同时有 `*` 和 `>` |
| Network | NLRI（Network Layer Reachability Information，网络层可达性信息），即目的前缀和掩码 | `203.0.113.0/24` |
| NextHop | 这条 BGP 路由的下一跳地址 | `10.0.12.2`、`10.0.13.3` |
| MED | Multi-Exit Discriminator（多出口鉴别器），给相邻 AS 的入口建议 | 默认 `0` |
| LocPrf | LocPrf（Local Preference，本地优先级），AS 内部的口味 | 默认 `100` |
| PrefVal | PrefVal（Preferred Value，首选值），华为设备私有、只在本机有效 | 默认 `0` |
| Path/Ogn | AS_Path 加 Origin：`65002i` 表示路径只经过 AS 65002、Origin 为 i | `65002i`、`65003i` |

R1 把 `>` 给了第一条，是因为两条路由的 Local_Pref、AS_Path 长度、Origin、MED 都打平，最后按 Router ID（Router Identifier，路由器标识）等后续规则分出胜负（R2 的 2.2.2.2 小于 R3 的 3.3.3.3）。现在管理员有三个需求：

1. 运营商 B 的链路带宽更大，希望财务部去 `203.0.113.0/24` 走 R3；
2. 如果不改优先级，能不能让 R2 通告过来的路由「看起来更长」，让 R1 自然不选它；
3. 为什么有的属性在 R4 能看到、在 eBGP 邻居看不到？为什么 Community 配了不生效？

这些问题都指向同一个东西：**BGP 属性**。今天把四类属性、六个常用属性逐个拆开。

## 1. 来历：属性是 BGP-4 的「策略语言」

1989 年的 BGP-1 对应 RFC（Request for Comments，互联网标准文档）1105，只带最基本的距离和路径信息；1995 年的 BGP-4（RFC 1771）正式把**路径属性**（Path Attributes）作为 Update 报文的核心结构，定义了「公认 / 可选」「传递 / 非传递」的分类。2006 年 RFC 4271 对 BGP-4 做了修订和整理，是现在最常引用的标准。这些 RFC 由 IETF（Internet Engineering Task Force，互联网工程任务组）发布。

属性在报文里用「标志 + 类型码 + 长度 + 值」编码，前几个字节是头部：

```
 0 1 2 3 4 5 6 7 0 1 2 3 4 5 6 7 0 1 2 3 4 5 6 7 ...
+---------------+---------------+
|  Attr. Flags  | Attr. Type    |  ← 1 字节标志 + 1 字节类型码
+---------------+---------------+
|  Length (1 或 2 字节)          |  ← E 位置 1 时长度占 2 字节
+-------------------------------+
|  Value ...                    |
+-------------------------------+
```

标志字节里的 4 个关键位，正好对应四类属性：

| 标志位 | 含义 | 与分类的关系 |
|---|---|---|
| Optional（O，可选位） | 0 = 公认，1 = 可选 | 区分「公认」与「可选」 |
| Transitive（T，传递位） | 1 = 传递，0 = 非传递 | 区分「传递」与「非传递」 |
| Partial（P，部分位） | 可选传递属性若中途设备不认识，转发时置 1 | 提醒下游「这个属性我没看懂，但按规则带过来了」 |
| Extended Length（E，扩展长度位） | 1 = 长度字段 2 字节，0 = 1 字节 | 只是编码长度，不影响分类 |

1996 年的 RFC 1997 定义了 **Community**（团体属性），让路由可以被打上标签用于跨 AS 的策略匹配；RFC 1998 又定义了知名团体的用法。MED 在 BGP-2/BGP-3 时代就已出现，用来在多个入口之间告诉邻居「从我这里哪个入口更好」。后来 RFC 3065 定义了联邦、RFC 4456 定义了路由反射器，它们引入的 Originator ID、Cluster List 被归入可选非传递；RFC 4893 和 RFC 6793 又把 AS 号扩展到 4 字节。

为什么要分「公认」和「可选」、「传递」和「非传递」？因为 BGP 要连接全世界几万个 AS（Autonomous System，自治系统），不同厂商、不同年代的路由器支持的特性不一样。分类规则保证了**向后兼容**：公认属性所有实现都必须认识；可选属性如果对端不认识，传递属性继续往下传（同时置 Partial 位），非传递属性就地丢弃，不会因一台老设备看不懂就搞坏整条路由，也不会把局部信息误传到远方。

## 2. 术语逐个讲

分三组记：分类、六个常用属性、辅助概念与观察用属性。

### 2.1 属性分类

:::term 公认必遵 | Well-known Mandatory
每条 BGP Update 都必须携带、所有 BGP 实现都必须能识别的属性：**Origin、AS_Path、Next_Hop**。缺其中任何一个，Update 就被视为格式错误（发 Notification 断邻居）。
:::

:::term 公认自决 | Well-known Discretionary
所有 BGP 实现都认识，但 Update 里**可以不带**的属性：**Local_Pref、Atomic Aggregate**。收到就要正确处理；没收到按默认值（Local_Pref 默认 100；Atomic Aggregate 没带就表示没发生「丢失聚合细节」）。「自决」即发送方可自行决定带不带。
:::

:::term 可选传递 | Optional Transitive
不要求所有实现都认识；如果对端不认识，**仍然要带着它继续传给下一个邻居**，并把 Partial 位置 1：**Community、Aggregator** 以及扩展团体属性等。新特性可以逐步部署，中间有老路由器也不影响两端支持的路由器使用它。
:::

:::term 可选非传递 | Optional Non-transitive
不要求所有实现都认识；如果对端不认识，**直接丢弃，不再传递**：**MED、Originator ID（Originator Identifier，发起者标识）、Cluster List（簇列表）**（后两者与 RR 有关，Day 18 讲）。这些属性只在「相邻的两台 / 同一簇」内有局部意义，传远了反而误导选路。
:::

### 2.2 六个常用属性

:::term Origin | Origin（起源属性）
公认必遵。说明路由是怎么进入 BGP 的。类型码 1，值占 1 字节：**i（IGP = Interior Gateway Protocol，内部网关协议）**——用 `network` 命令从本机路由表注入；**e（EGP = Exterior Gateway Protocol，外部网关协议）**——从早期 EGP 协议学来，现在几乎不产生；**?（incomplete）**——用 `import-route` 重分发进来。默认必须携带，eBGP 和 iBGP 都原样传，选路时 **i 优于 e 优于 ?**。
:::

:::term AS_Path | Autonomous System Path（AS 路径）
公认必遵。路由经过的 AS 号序列，类型码 2，长度可变，用来防环和选路。最左边是最近经过的 AS，最右边是最初通告的 AS。常见四种形态：**AS_Sequence**（有序 AS 号列表，普通情况）、**AS_Set**（无序集合，用于聚合路由，长度只算 1）、**AS_Confed_Sequence** / **AS_Confed_Set**（联邦子 AS 的序列 / 集合，长度不计入选路）。默认本地始发为空；发给 eBGP 邻居时在最前面加本端 AS 号，发给 iBGP 邻居不加。选路时 **AS_Path 越短越优**。
:::

:::term Next_Hop | Next Hop（下一跳属性）
公认必遵。告诉接收方「去这条路由的下一跳地址是谁」，类型码 3，IPv4（Internet Protocol version 4，互联网协议第 4 版）下占 4 字节。默认本地始发路由在本机显示下一跳 `0.0.0.0`；发给 eBGP 邻居时改为本端与对端互联的接口地址；发给 iBGP 邻居时默认不改。接收方必须能在自己的路由表里到达这个下一跳，否则路由无效（没有 `*`）。iBGP 场景常用 `peer x next-hop-local` 让本端在出方向把下一跳改成自己。
:::

:::term Local_Pref | Local Preference（本地优先级）
公认自决。只在**同一个 AS 内部**有效的属性，类型码 5，占 4 字节，**数值越大越优，默认 100**。它表达本 AS 的出口偏好：边界路由器给 eBGP 路由打上不同 Local_Pref，再经 iBGP 传给 AS 内所有路由器，大家就会一致选同一个出口。它只在 iBGP 邻居之间传递：发给 eBGP 邻居时不携带，收到 eBGP 路由时按本机默认值处理（通常是 100，可用 `default local-preference` 改本机默认）。
:::

:::term MED | Multi-Exit Discriminator（多出口鉴别器）
可选非传递。用来告诉**同一个相邻 AS**「从我这里进我的 AS，走哪个入口更好」。类型码 4，占 4 字节，**数值越小越优，默认 0**。默认只在**来自同一个相邻 AS 的多条路由之间比较**；不同相邻 AS 发来的 MED 默认不比，除非配 `compare-different-as-med`。MED 默认只对相邻 AS 有意义，不会继续传到第三个 AS。配置时通常在边界路由器的**出方向**用 route-policy 的 `apply cost` 设置；`default med` 只改本机 `import-route` 和聚合路由的默认 MED。
:::

:::term Community | Community（团体属性）
可选传递。给路由贴的「标签」，类型码 8，占 4 字节（32 位），常写成 `AS号:自定义值`（如 `65002:100`），高 16 位习惯写自己 AS 号但不是硬性规定。它本身不参与选路，只给策略提供匹配依据：对端可按团体值过滤、改 Local_Pref、改 MED。**默认不向邻居传递**，要在邻居上配 `peer x advertise-community` 才会随 Update 带出去。知名团体包括 `internet`、`no-export`、`no-advertise`、`no-export-subconfed`。
:::

### 2.3 辅助概念与观察用属性

:::term Atomic Aggregate | Atomic Aggregate（原子聚合）
公认自决。路由聚合时，如果聚合结果丢掉了部分明细信息（例如 AS_Path 细节被合并成 AS_Set），BGP 会在聚合路由上带这个标志，类型码 6，没有值（长度为 0），提醒下游「这条聚合路由不如明细精确」。
:::

:::term Aggregator | Aggregator（聚合者）
可选传递。记录是哪台路由器做的聚合，类型码 7，内容包含发起聚合的 AS 号和 Router ID（4 字节 AS 号时占 8 字节）。它属于可选传递，遇到不认识的设备也会继续往下传。Atomic Aggregate 和 Aggregator 都只用于聚合场景，考试了解即可。
:::

:::term PrefVal | Preferred Value（首选值）
华为私有。华为设备本地的一个选路权重，默认 0，**数值越大越优**，只在本机有效、不会写进 Update 传给任何邻居。它在选路时排在 Local_Pref 之前，配置方式有 BGP 视图下的 `peer x preferred-value` 或 route-policy 里的 `apply preferred-value`。因为不跨设备，只适合在本机强制某个邻居优先，不能替代 Local_Pref 做全网策略。
:::

:::term Well-known Community | Well-Known Community（知名团体）
RFC 1997 预定义的一组特殊团体值，含义全网统一：`internet` = 0x00000000，可通告给任意邻居；`no-export` = 0xFFFFFF01（十进制 65535:65281），不向本 AS 以外的邻居通告（联邦内另有规则）；`no-advertise` = 0xFFFFFF02（65535:65282），不向任何邻居通告；`no-export-subconfed` = 0xFFFFFF03（65535:65283），连联邦内其他子 AS 也不通告。前 16 位的 65535 是 IANA（Internet Assigned Numbers Authority，互联网号码分配机构）保留值，标准借它避免和自定义团体冲突。
:::

:::term NLRI | Network Layer Reachability Information（网络层可达性信息）
Update 报文里真正要通告的目的前缀和掩码，例如 `203.0.113.0/24`。属性描述「这条路怎么走、有什么特点」，NLRI 回答「到哪去」。一条 Update 可以携带多条共享同一组属性的 NLRI；聚合路由只带聚合后的前缀，明细的变化靠 Atomic Aggregate 等属性提示。
:::

## 3. 核心机制一：属性怎么传、传给谁

先看六个常用属性的总表，把字段、默认值、方向、范围一次对齐：

| 属性 | 分类 / 类型码 | 字段与取值 | 默认值 | 谁设、在哪个方向 | 传递范围 | 选路规则 |
|---|---|---|---|---|---|---|
| Origin | 公认必遵 / 1 | 1 字节：0=i，1=e，2=? | 必带，由引入方式决定 | 本机注入路由时确定；一般不改 | eBGP、iBGP 都原样携带 | i > e > ? |
| AS_Path | 公认必遵 / 2 | 可变长 AS 号序列，四种形态 | 本地始发为空 | eBGP 出方向自动加本地 AS；可用 `apply as-path` 加长 | eBGP、iBGP 都携带 | 越短越优 |
| Next_Hop | 公认必遵 / 3 | IPv4 地址 4 字节 | 本地始发显示 0.0.0.0 | eBGP 出方向改为本端接口地址；iBGP 默认不改 | eBGP、iBGP 都携带 | 必须可达，不参与大小比较 |
| Local_Pref | 公认自决 / 5 | 4 字节无符号整数 | 100 | 通常在 eBGP 入方向用 `apply local-preference` 打标 | 只在 AS 内（iBGP）传，不传给 eBGP 邻居 | 越大越优 |
| MED | 可选非传递 / 4 | 4 字节无符号整数 | 0 | 通常在 eBGP 出方向用 `apply cost` 设置 | 只对相邻 AS 有意义，不传到第三个 AS | 越小越优，默认只比同一相邻 AS |
| Community | 可选传递 / 8 | 4 字节（32 位） | 无 | 用 `apply community` 打标，并配 `advertise-community` | 可跨 AS 传，但默认不带，要显式打开 | 不直接参与选路 |

再把 eBGP 和 iBGP 两个方向的行为分开看：

| 属性 | 本机发起时 | 发给 eBGP 邻居 | 发给 iBGP 邻居 | 收到 eBGP 路由时 | 收到 iBGP 路由时 |
|---|---|---|---|---|---|
| Origin | 必有（i 或 ?） | 携带 | 携带 | 保留 | 保留 |
| AS_Path | 空 | **加本地 AS 号** | 不加 | 保留并防环 | 保留 |
| Next_Hop | 0.0.0.0 或自身 | **改为本端地址** | 默认不改（可 `next-hop-local`） | 保留 | 保留 |
| Local_Pref | 100（可改） | **不携带** | 携带 | 按本机默认处理 | 保留 |
| MED | 0（可改） | 默认只对相邻 AS 有意义 | 携带 | 仅同相邻 AS 比较 | 保留 |
| Community | 可设 | 配 `advertise-community` 才带 | 配了才带 | 配了才收得到 | 同左 |
| Originator ID / Cluster List | RR 产生 | 不传出 AS | 簇内 / AS 内 | — | 用于 RR 防环 |

记忆要点：

- **Local_Pref 是「AS 内部的口味」**：只在 iBGP 内传，作用范围是一个 AS；eBGP 邻居看不到它，也不能用它影响邻居。
- **MED 是「对相邻 AS 的入口建议」**：只对同一个相邻 AS 有意义，默认不跨 AS 继续传；默认只比较来自同一相邻 AS 的路由。
- **Community 是「贴纸」**：默认不带出去，配了才传；传出去之后对方可以按贴纸做任何策略。
- **AS_Path 和 Next_Hop 是 eBGP 改、iBGP 不改**（Day 15 的四个差别）。
- **谁在前谁决定胜负**：Local_Pref 比 AS_Path 先出场，所以「改 Local_Pref 一定能压过改 AS_Path」；MED 排在 AS_Path 和 Origin 后面，只有前面都打平才轮到它。

## 4. 核心机制二：六大属性逐个加深

### 4.1 Origin：路由的「出身证明」

Origin 由路由进入 BGP 的方式决定，通常不用手工改：

| 进入方式 | Origin 值 | 典型场景 |
|---|---|---|
| `network 203.0.113.0 255.255.255.0` | i | 路由表里已有精确的 /24 路由（直连、静态或 IGP） |
| `import-route static` / `import-route ospf 1` | ? | 把其他协议或静态路由重分发进 BGP |
| 从早期 EGP 学来 | e | 历史遗留，现网几乎见不到 |
| 聚合路由 | ? 或继承 | `aggregate` 生成聚合路由时按设备实现确定 |

关键点：

- `network` 要求路由表里存在**完全匹配前缀和掩码**的路由，否则不生效；实验里 R2、R3 先写静态路由，就是为了让 `network` 有东西可注入。
- `import-route` 不要求精确匹配，但会把 Origin 置为 `?`，选路时排在 i 后面。能用 `network` 精确注入时优先用 `network`。
- 要改可用 route-policy 的 `apply origin igp|egp|incomplete`，实际很少用，了解即可。
- 排错时看 Path/Ogn 列：`65002i` 末尾的 i 是 Origin，不是状态码里的 i（内部路由）。

### 4.2 AS_Path：防环与「路径长度」

AS_Path 同时干两件事：**防环**和**选路**。

防环规则：收到路由发现 AS_Path 里已有自己的 AS 号就丢弃。eBGP 在最左边加本地 AS 号，路由绕一圈回到始发 AS 就会被认出丢掉；iBGP 发送**不加** AS 号，AS 内靠水平分割或 RR 防环。

四种形态的长度计算要分清：

| 形态 | 含义 | 计入 AS_Path 长度吗 | 出现在什么场景 |
|---|---|---|---|
| AS_Sequence | 有序 AS 号列表 | 每个 AS 号算 1 | 普通路由 |
| AS_Set | 无序 AS 号集合 | 整个集合只算 1 | 路由聚合 |
| AS_Confed_Sequence | 联邦子 AS 的有序序列 | 不计入 | 联邦内部 |
| AS_Confed_Set | 联邦子 AS 的无序集合 | 不计入 | 联邦内部聚合 |

加长 AS_Path 的操作只在**出方向**做，并且只追加**自己的 AS 号**：

```
[R2] route-policy PRE permit node 10
[R2-route-policy] apply as-path 65002 65002 additive
[R2-route-policy] quit
[R2] bgp 65002
[R2-bgp] peer 10.0.12.1 route-policy PRE export
```

`additive` 表示在原有 AS_Path 前面追加，不写就是替换成你给的值。原来 R2 本地始发、AS_Path 为空，出方向策略先加成 `65002 65002`，eBGP 发送时再自动加一个本地 AS 号，R1 看到的就是 `65002 65002 65002i`，长度为 3。**不要填别的 AS 号**：既不符合「只加自己 AS 号」的常规，也可能让对端误判环路丢路由。

### 4.3 Next_Hop：下一跳不可达，路由就是废的

Next_Hop 的规则只有三句话，但排错时最常遇到：

1. **eBGP 出方向改**：R2 向 R1 发路由时，下一跳写成 R2 的接口地址 `10.0.12.2`；R1 上该地址直连可达。
2. **iBGP 出方向不改**：R1 把从 R2 学来的路由发给 R4 时，下一跳仍然是 `10.0.12.2`。如果 R4 没有到 `10.0.12.0/24` 的路由，这条 BGP 路由在 R4 上就是无效的，`display bgp routing-table` 里没有 `*`，也不会进 R4 的路由表。
3. **本地始发特殊**：本机 `network` 或 `import-route` 产生的路由，本机 BGP 表里的下一跳通常显示 `0.0.0.0`，发给邻居时再按 eBGP/iBGP 规则处理。

解决 iBGP 下一跳问题的两种常规做法：

- 在 iBGP 邻居的出方向配 `peer 10.255.0.4 next-hop-local`，R1 发给 R4 时把下一跳改成自己的地址 `10.255.0.1`（R4 通过 OSPF（Open Shortest Path First，开放最短路径优先）可达）；
- 或者把 `10.0.12.0/24`、`10.0.13.0/24` 也通告进 IGP，让 R4 自己能到达原来的下一跳。

实验采用第一种做法（真实网络里边界链路地址一般不进 IGP）。验证时先 `display ip routing-table 10.0.12.2` 看下一跳是否可达，再看 BGP 表有没有 `*`。

### 4.4 Local_Pref：决定本 AS 从哪个出口出去

Local_Pref 的方向最容易搞反。记住一句话：**Local_Pref 大者优，管的是本 AS 的出口**。边界路由器从多个 eBGP 邻居学到同一目的网段时，给每条路由打不同的 Local_Pref，再通过 iBGP 告诉 AS 内所有路由器「大家统一走这个出口」。

| 对比项 | Local_Pref | PrefVal | MED |
|---|---|---|---|
| 数值方向 | 越大越优 | 越大越优 | 越小越优 |
| 默认值 | 100 | 0 | 0 |
| 作用范围 | 整个 AS（iBGP 内传播） | 仅本机 | 相邻 AS 之间 |
| 配置方向 | 通常在 eBGP 入方向 import | 本机入方向 import | 通常在 eBGP 出方向 export |
| 传播 | 随 iBGP 传，不传给 eBGP | 不传 | 不跨 AS 继续传 |

配置语法：

```
[R1] route-policy LP permit node 10
[R1-route-policy] if-match ip-prefix TO-R3
[R1-route-policy] apply local-preference 200
[R1-route-policy] quit
[R1] bgp 65001
[R1-bgp] peer 10.0.13.3 route-policy LP import
```

- `route-policy LP permit node 10`：创建名为 LP 的策略，节点号 10，匹配后允许通过。
- `if-match ip-prefix TO-R3`：只匹配前缀列表 TO-R3 中的路由。没有 `if-match` 的 permit 节点匹配所有路由。
- `apply local-preference 200`：把匹配路由的 Local_Pref 改成 200。参数范围 0–4294967295。
- `peer 10.0.13.3 route-policy LP import`：在从 R3 学入的方向应用策略。**方向错了就看不到效果**：发给 eBGP 邻居时 Local_Pref 根本不会被携带。
- 策略末尾默认拒绝，未匹配路由会被过滤；生产环境要习惯追加空的 `route-policy LP permit node 20` 放行其余路由。

### 4.5 MED：告诉相邻 AS「进我的 AS 走哪个入口」

MED 是可选非传递属性，**小者优、默认 0**，作用对象是相邻 AS 的入口。发送方在出方向设置 MED，接收方在同一条相邻 AS 的多条路由之间比较。记方向和用途时把它和 Local_Pref 对照：

- Local_Pref：本 AS 的边界路由器设，**决定本 AS 从哪个出口出去**；大者优；只在 AS 内传播。
- MED：本 AS 的边界路由器设，**建议相邻 AS 从哪个入口进来**；小者优；只在相邻 AS 之间有效。

```
[R2] route-policy MED permit node 10
[R2-route-policy] apply cost 100
[R2-route-policy] quit
[R2] bgp 65002
[R2-bgp] peer 10.0.12.1 route-policy MED export
```

`apply cost 100` 把发给 R1 的路由 MED 设为 100。注意 `apply cost` 在 BGP 的 route-policy 里改的是 MED，不是 IGP Metric。

三个容易忽略的细节：

- R2 和 R3 属于**两个不同的相邻 AS**，默认不比较 MED；即使 R2 的 MED 为 100、R3 为 0，R1 也不会因此选 R3。
- 需要跨相邻 AS 比较时，在 BGP 视图配 `compare-different-as-med`；可能选出绕远路的路径，生产环境慎用。
- `deterministic-med` 按相邻 AS 分组、固定顺序比较 MED，避免注入顺序影响结果；`default med` 只影响本机 `import-route` 和聚合路由，对收到的路由不起作用。

### 4.6 Community：给路由贴一张可跨 AS 传递的标签

Community 是 32 位数，`AS号:自定义值` 只是方便人读的拆写：高 16 位习惯写自己 AS 号，低 16 位自定义含义（如 100 表示「贵链路」）。对端按约定解释，不需要知道定义方内部细节。

| 知名团体 | 十六进制 | 十进制写法 | 含义 |
|---|---|---|---|
| internet | 0x00000000 | 0:0 | 可通告给任意邻居（默认行为） |
| no-export | 0xFFFFFF01 | 65535:65281 | 不向本 AS 以外的邻居通告（联邦内除外） |
| no-advertise | 0xFFFFFF02 | 65535:65282 | 不向任何邻居通告 |
| no-export-subconfed | 0xFFFFFF03 | 65535:65283 | 连联邦内其他子 AS 也不通告，只在本地子 AS 内有效 |

配置分两步：发送方打标签并允许携带，接收方匹配标签做策略。

```
[R2] route-policy COM permit node 10
[R2-route-policy] apply community 65002:100
[R2-route-policy] quit
[R2] bgp 65002
[R2-bgp] peer 10.0.12.1 route-policy COM export
[R2-bgp] peer 10.0.12.1 advertise-community
```

```
[R1] ip community-list 1 permit 65002:100
[R1] route-policy BY-COMM permit node 10
[R1-route-policy] if-match community 1
[R1-route-policy] apply local-preference 50
[R1-route-policy] quit
[R1] route-policy BY-COMM permit node 20
[R1-route-policy] quit
[R1] bgp 65001
[R1-bgp] peer 10.0.12.2 route-policy BY-COMM import
```

要点：

- `advertise-community` 不开，自定义团体不会写进 Update，对端根本看不到。这是「配了不生效」第一大原因。
- 知名团体是协议约定的行为，路由器打到路由上后按规则处理通告范围；自定义团体才是纯粹给对端做策略的贴纸，必须靠 `advertise-community` 带出去。
- 不同 VRP 版本匹配团体的命令略有差异：老版本常见 `ip community-list` + `if-match community`，新版本常见 `ip community-filter` + `if-match community-filter`，用 `?` 查看当前版本支持哪一种。
- `apply community` 默认替换原有团体；要保留并追加需看版本是否支持 `additive`（以 `?` 为准）。
- 排错时看详细输出里的 `Community:` 字段，确认团体是否带过来。

## 5. 核心机制三：选路前 6 步详解

Day 17 会完整讲 11 步选路原则。今天先掌握前 6 步，因为六个常用属性全部在这 6 步里出场。选路的前提是：只有有效路由（`*`）才参与比较；逐级淘汰，前一步分出胜负就不再看后面；全部打平才看后续步骤或形成等价路由。

| 步骤 | 比较项 | 规则 | 默认值 / 来源 | 这一步常用配置 |
|---|---|---|---|---|
| 1 | PrefVal | 越大越优 | 默认 0，仅本机 | `apply preferred-value` / `peer x preferred-value` |
| 2 | Local_Pref | 越大越优 | 默认 100，仅 AS 内 | route-policy `apply local-preference` |
| 3 | 本地始发路由 | 本地产生的路由优先 | `network`、`import-route`、聚合路由 | 无 |
| 4 | AS_Path | 越短越优 | 每条路由自带 | `apply as-path ... additive` |
| 5 | Origin | i > e > ? | 由引入方式决定 | `network` 得 i，`import-route` 得 ? |
| 6 | MED | 越小越优 | 默认 0，默认只比同一相邻 AS | `apply cost`、`compare-different-as-med` |

逐步解释：

1. **PrefVal**：华为私有，只在本地生效，默认 0，越大越优。可在本机强制某邻居优先，不用改其他设备，但无法形成全网一致的策略。
2. **Local_Pref**：默认 100，越大越优。它是 AS 内统一的出口偏好：边界路由器改一次，经 iBGP 带给 AS 内所有设备。它在第 2 步就分胜负，能压过第 4 步的 AS_Path。
3. **本地始发路由**：本机用 `network`、`import-route` 或聚合产生的路由优先于从邻居学来的同前缀路由。实验中 R1 自己不会产生 `203.0.113.0/24`，这一步打平。
4. **AS_Path 长度**：越短越优。长度按前面的规则算：AS_Sequence 每个 AS 号算 1，AS_Set 整个集合算 1，联邦两种形态不算。注意 AS_Path 比较的是长度，不是字母或数字大小；同长度才继续下一步。
5. **Origin**：i > e > ?。用 `network` 注入的 i 最优先，`import-route` 引入的 ? 最靠后。这一条很少单独决定选路，更多用于排错时判断路由来源；实验中两条路由都是 i，打平。
6. **MED**：越小越优。这里有两个限制：第一，默认只比较来自**同一个相邻 AS** 的路由，R2 和 R3 不同 AS，默认不比；第二，即使配了 `compare-different-as-med` 让它们可比，MED 也在 AS_Path 和 Origin 之后，前面打平才轮得到。

后面的第 7–11 步先留个印象：**eBGP 优于 iBGP** → 到 BGP 下一跳的 **IGP Metric** 小者优 → **Cluster List** 短者优 → **Router ID** 小者优 → **邻居地址** 小者优（不同版本 / 文档最后一步的表述略有差异）。在实验里，前 6 步全部打平时，就是靠 Router ID 小者优把 `>` 给了 R2。

## 6. 实验：用属性影响选路

实验先观察默认选路，再用 route-policy 依次改 Local_Pref、AS_Path、MED 和 Community，每次看 `display bgp routing-table` 的字段变化。平台用 eNSP（Enterprise Network Simulation Platform，企业网络仿真平台），命令以常见 AR（Access Router，接入路由器）系列 VRP 版本为例，不同版本用 `?` 核对。

### 6.1 拓扑与地址规划

```
R2(AS 65002) ── 10.0.12.0/24 ── R1(AS 65001) ── 10.0.13.0/24 ── R3(AS 65003)
  Lo0 10.255.0.2/32               │ Lo0 10.255.0.1/32               Lo0 10.255.0.3/32
  （引入 203.0.113.0/24）          │ GE0/0/2 10.0.14.1/24            （引入 203.0.113.0/24）
                                  │
                              R4(AS 65001) Lo0 10.255.0.4/32（iBGP 邻居，观察 Local_Pref 传递）
```

`GE0/0/0` 是 `GigabitEthernet0/0/0`（千兆以太网接口 0/0/0）的简写，`Lo0` 是 `LoopBack0` 的简写，LoopBack 是只要设备运行就保持 Up 的环回接口。

| 设备 | AS | 接口 | 地址/掩码 | 说明 |
|---|---|---|---|---|
| R1 | 65001 | GE0/0/0 | 10.0.12.1/24 | 接 R2 |
| R1 | 65001 | GE0/0/1 | 10.0.13.1/24 | 接 R3 |
| R1 | 65001 | GE0/0/2 | 10.0.14.1/24 | 接 R4，OSPF |
| R1 | 65001 | LoopBack0 | 10.255.0.1/32 | iBGP 更新源 |
| R2 | 65002 | GE0/0/0 | 10.0.12.2/24 | 接 R1 |
| R2 | 65002 | LoopBack0 | 10.255.0.2/32 | Router ID |
| R3 | 65003 | GE0/0/0 | 10.0.13.3/24 | 接 R1 |
| R3 | 65003 | LoopBack0 | 10.255.0.3/32 | Router ID |
| R4 | 65001 | GE0/0/0 | 10.0.14.4/24 | 接 R1，OSPF |
| R4 | 65001 | LoopBack0 | 10.255.0.4/32 | iBGP 邻居 |

业务场景：财务部的一台 PC（Personal Computer，个人计算机）访问外部报销平台 `203.0.113.10`。R2、R3 各用静态路由加 BGP `network` 模拟两家运营商都有去报销平台的路由；R4 代表总部内网路由器，用来观察 iBGP 邻居能看到哪些属性。

### 6.2 基础配置

R1：

```
system-view
sysname R1
interface GigabitEthernet0/0/0
 ip address 10.0.12.1 24
interface GigabitEthernet0/0/1
 ip address 10.0.13.1 24
interface GigabitEthernet0/0/2
 ip address 10.0.14.1 24
interface LoopBack0
 ip address 10.255.0.1 32
quit
ospf 1 router-id 1.1.1.1
 area 0
  network 10.0.14.0 0.0.0.255
  network 10.255.0.1 0.0.0.0
 quit
quit
bgp 65001
 router-id 1.1.1.1
 peer 10.0.12.2 as-number 65002
 peer 10.0.13.3 as-number 65003
 peer 10.255.0.4 as-number 65001
 peer 10.255.0.4 connect-interface LoopBack0
 peer 10.255.0.4 next-hop-local
quit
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
ip route-static 203.0.113.0 255.255.255.0 NULL0
bgp 65002
 router-id 2.2.2.2
 peer 10.0.12.1 as-number 65001
 network 203.0.113.0 255.255.255.0
quit
```

R3：

```
system-view
sysname R3
interface GigabitEthernet0/0/0
 ip address 10.0.13.3 24
interface LoopBack0
 ip address 10.255.0.3 32
quit
ip route-static 203.0.113.0 255.255.255.0 NULL0
bgp 65003
 router-id 3.3.3.3
 peer 10.0.13.1 as-number 65001
 network 203.0.113.0 255.255.255.0
quit
```

R4：

```
system-view
sysname R4
interface GigabitEthernet0/0/0
 ip address 10.0.14.4 24
interface LoopBack0
 ip address 10.255.0.4 32
quit
ospf 1 router-id 4.4.4.4
 area 0
  network 10.0.14.0 0.0.0.255
  network 10.255.0.4 0.0.0.0
 quit
quit
bgp 65001
 router-id 4.4.4.4
 peer 10.255.0.1 as-number 65001
 peer 10.255.0.1 connect-interface LoopBack0
quit
```

逐段说明：

- R1 与 R4 通过 OSPF 通告 `10.0.14.0/24` 和各自 LoopBack0，保证 iBGP 用 LoopBack 建邻居可达；R1 未通告 `10.0.12.0/24`、`10.0.13.0/24`，所以 R4 到不了 R2、R3 的接口地址。
- `peer 10.255.0.4 next-hop-local` 在 R1 向 iBGP 邻居 R4 发路由时，把下一跳改写为 R1 的 LoopBack0 `10.255.0.1`，否则 R4 看到 `10.0.12.2` / `10.0.13.3` 不可达，路由无效。
- R2、R3 的静态路由只是给 `network` 提供路由表项，`NULL0` 是丢弃接口，不是真转发；路由被选中后靠 BGP 把流量交给邻居。
- 两台运营商的 `peer ... as-number 65001` 指定对端 AS 号，直连接口默认用接口地址建邻居。

验证：

```
display bgp peer
display bgp routing-table 203.0.113.0
display ip routing-table 203.0.113.0
```

R1 上两条路由的 `*>` 落在 R2 那条：PrefVal 0、Local_Pref 100、AS_Path 长度 1、Origin i、MED 0 全部相同，按 Router ID 小者优（2.2.2.2 < 3.3.3.3）选 R2。R4 上只看到**一条**带 `i` 标记的路由（BGP 只向邻居通告最优路由，R1 只把选中的 R2 路径发给 R4），下一跳 `10.255.0.1`，LocPrf 100，Path/Ogn 为 `65002i`。

### 6.3 第 2 步：改 Local_Pref，让 R1 优选 R3

```
[R1] ip ip-prefix TO-R3 index 10 permit 203.0.113.0 24
[R1] route-policy LP permit node 10
[R1-route-policy] if-match ip-prefix TO-R3
[R1-route-policy] apply local-preference 200
[R1-route-policy] quit
[R1] bgp 65001
[R1-bgp] peer 10.0.13.3 route-policy LP import
```

说明：`ip ip-prefix TO-R3 index 10 permit 203.0.113.0 24` 定义前缀列表，只匹配 `203.0.113.0/24`；`apply local-preference 200` 把从 R3 学到的这条路由本地优先级改成 200；策略配在 `import` 方向，因为 Local_Pref 是「收到路由时」打上的。如果配到 `export` 方向，对 eBGP 邻居不会携带。

验证：

```
[R1] display bgp routing-table 203.0.113.0
```

预期简表：

```
 *>  203.0.113.0/24   10.0.13.3   0   200   0   65003i
 *   203.0.113.0/24   10.0.12.2   0   100   0   65002i
```

LocPrf 列从 100 变成 200，`>` 移到 R3 这一条；`display ip routing-table 203.0.113.0` 的下一跳变成 `10.0.13.3`。R4 上 `display bgp routing-table 203.0.113.0` 看到的那一条 `i` 路由变成 R3 的路径（下一跳 `10.255.0.1`，Path/Ogn `65003i`），LocPrf 是 200——**Local_Pref 随 iBGP 传给了 R4**；但 R1 如果把路由发给 eBGP 邻居，Local_Pref 不会带出去。

### 6.4 第 3 步：用 AS_Path 加长让 R2 的路由「变长」

先撤掉第 2 步的策略：

```
[R1] bgp 65001
[R1-bgp] undo peer 10.0.13.3 route-policy LP import
[R1-bgp] quit
```

再在 R2 上配置出方向加长：

```
[R2] route-policy PRE permit node 10
[R2-route-policy] apply as-path 65002 65002 additive
[R2-route-policy] quit
[R2] bgp 65002
[R2-bgp] peer 10.0.12.1 route-policy PRE export
```

`additive` 是在原有 AS_Path 前面追加，不写就是替换。R2 本地始发时 AS_Path 为空，策略先加两个 `65002`，eBGP 发送时再自动加一个本地 AS 号，R1 看到 `65002 65002 65002i`，长度为 3；R3 仍是 `65003i`，长度为 1。两条 Local_Pref 都是 100，于是第 4 步 AS_Path 让 R3 胜出。

```
 *>  203.0.113.0/24   10.0.13.3   0   100   0   65003i
 *   203.0.113.0/24   10.0.12.2   0   100   0   65002 65002 65002i
```

验证完在 R2 上 `undo peer 10.0.12.1 route-policy PRE export` 和 `undo route-policy PRE`，退出系统视图后执行 `refresh bgp all export` 让策略立即失效。

### 6.5 第 4 步：设置 MED 并观察「默认不跨 AS 比较」

先确认 R1 上没配 `compare-different-as-med`，在 R2 上设置 MED：

```
[R2] route-policy MED permit node 10
[R2-route-policy] apply cost 100
[R2-route-policy] quit
[R2] bgp 65002
[R2-bgp] peer 10.0.12.1 route-policy MED export
```

`apply cost 100` 把发给 R1 的路由 MED 改为 100，R3 的路由 MED 仍是默认 0。R1 上：

```
 *>  203.0.113.0/24   10.0.12.2   100   100   0   65002i
 *   203.0.113.0/24   10.0.13.3   0     100   0   65003i
```

MED 列变了，但 `>` 仍在 R2 那一条。原因：R2（AS 65002）和 R3（AS 65003）是**不同相邻 AS**，默认不比较两者的 MED；两条路由在前 5 步全部打平，最后仍按 Router ID 选出 R2。可见「MED 小者优」不是无条件的：先看能不能比。

接着在 R1 的 BGP 视图打开跨 AS 比较：

```
[R1] bgp 65001
[R1-bgp] compare-different-as-med
```

再看 `display bgp routing-table 203.0.113.0`，R3 的 MED 0 小于 R2 的 100，`>` 移到 R3 那条，路由表下一跳变成 `10.0.13.3`。验证完 `undo compare-different-as-med`，并撤掉 R2 的 MED 策略，恢复默认。

### 6.6 第 5 步：用 Community 贴标签并验证默认不传

R2 给路由贴 `65002:100`：

```
[R2] route-policy COM permit node 10
[R2-route-policy] apply community 65002:100
[R2-route-policy] quit
[R2] bgp 65002
[R2-bgp] peer 10.0.12.1 route-policy COM export
[R2-bgp] peer 10.0.12.1 advertise-community
```

R1 上不需要立刻配置策略，先用详细输出确认收到了团体：

```
[R1] display bgp routing-table 203.0.113.0
```

在详细输出里找到来自 `10.0.12.2` 的那条，应能看到 `Community: 65002:100`。简表默认列不一定显示 Community，别误以为没传过来。

再在 R1 上按团体值把 R2 的路由 Local_Pref 降到 50：

```
[R1] ip community-list 1 permit 65002:100
[R1] route-policy BY-COMM permit node 10
[R1-route-policy] if-match community 1
[R1-route-policy] apply local-preference 50
[R1-route-policy] quit
[R1] route-policy BY-COMM permit node 20
[R1-route-policy] quit
[R1] bgp 65001
[R1-bgp] peer 10.0.12.2 route-policy BY-COMM import
```

R1 上来自 R2 的路由 LocPrf 变成 50，R3 胜出。最后在 R2 上去掉 `advertise-community`：

```
[R2] bgp 65002
[R2-bgp] undo peer 10.0.12.1 advertise-community
```

在 R2 上退出系统视图后执行 `refresh bgp all export`（若版本不支持可用 `reset bgp 10.0.12.1` 重建邻居，命令以 `?` 为准），等路由刷新后再看 R1：自定义团体 `65002:100` 不再随 Update 传来，`if-match community 1` 匹配失败；因为配了空的 permit node 20，R2 路由仍被放行，LocPrf 回到默认 100，R1 又按 Router ID 选回 R2。若没有 node 20，这条路由会因默认拒绝被过滤，R1 只剩 R3 一条，所以生产上应补放行节点。

### 6.7 排错清单

| 现象 | 先查什么 | 常见原因与处理 |
|---|---|---|
| 路由在 BGP 表里但没有 `*` | `display ip routing-table <下一跳>` | 下一跳不可达；iBGP 邻居加 `next-hop-local`，或把下一跳网段引入 IGP |
| 配了 Local_Pref 但 LocPrf 没变 | 看策略配在哪个 peer、import 还是 export；用 `display route-policy` 核对 | 配到 export 给 eBGP 不携带；peer 地址写错；ip-prefix 没匹配上 |
| AS_Path 没变长或变成只剩一个值 | 看是否写了 `additive`、策略方向和 peer | 没写 `additive` 会替换原值；策略配在 import 方向不影响邻居 |
| MED 改了但选路不变 | 看两条路由是否来自同一相邻 AS、前面几步是否已分胜负 | 不同 AS 默认不比 MED，需要 `compare-different-as-med`；AS_Path 或 Origin 已分出胜负 |
| 邻居完全收不到路由 | 检查 route-policy 是否有匹配的 permit 节点 | route-policy 末尾默认拒绝，未匹配路由被丢弃；补空 permit node 20 或修正 if-match |
| 对端看不到 Community | 看发送方是否 `advertise-community`、详细输出是否有 `Community:` | 漏配 advertise-community；简表看不到 Community 易误判；community-list 写错 |

### 6.8 四个操作的对照小结

| 目标 | 改哪个属性 | 配在哪个设备 / 方向 | 验证字段 | 默认值 |
|---|---|---|---|---|
| 本 AS 统一优选某个出口 | Local_Pref | 边界路由器，从 eBGP 邻居 import | LocPrf 列、R4 的 LocPrf | 100 |
| 让邻居觉得某条路由「更长」 | AS_Path | 发送方，向 eBGP 邻居 export，加本地 AS 并 `additive` | Path/Ogn 列 | 本地始发为空 |
| 告诉邻居从哪个入口进本 AS | MED | 本 AS 边界，向 eBGP 邻居 export，`apply cost` | MED 列 | 0 |
| 给路由贴标签供对端做策略 | Community | 发送方 export，并 `advertise-community`；接收方 import 匹配 | 详细输出的 `Community:` | 无 |

## 7. 考点与必背

| 等级 | 要掌握的内容 |
|---|---|
| **★★★ 必须背** | 四类属性及代表：公认必遵（Origin、AS_Path、Next_Hop）、公认自决（Local_Pref、Atomic Aggregate）、可选传递（Community、Aggregator）、可选非传递（MED、Originator ID、Cluster List）；Local_Pref 大者优、默认 100、只在 iBGP 内传；MED 小者优、默认 0、默认只比较同一相邻 AS、默认不跨 AS 传递；Origin 优先级 i > e > ?；AS_Path 短者优、eBGP 加本地 AS、左近右远、防环；Next_Hop eBGP 改 iBGP 不改、必须可达；Community 默认不传需 `advertise-community`、格式 AS:值、四个知名团体；选路前 6 步顺序（PrefVal → Local_Pref → 本地始发 → AS_Path → Origin → MED） |
| **★★ 会用** | 属性标志位 O/T/P/E 与四类属性的对应；route-policy 的 `if-match ip-prefix / community` 与 `apply local-preference / as-path ... additive / cost / community / preferred-value`；`ip ip-prefix`、`ip community-list`；`peer x route-policy ... import/export`、`peer x advertise-community`、`peer x next-hop-local`；`display bgp routing-table <前缀>` 各列（Status、NextHop、MED、LocPrf、PrefVal、Path/Ogn）；`compare-different-as-med`、`deterministic-med`、`default med`、`default local-preference` |
| **★ 了解** | 各属性类型码与长度（Origin 1、AS_Path 2、Next_Hop 3、MED 4、Local_Pref 5、Atomic Aggregate 6、Aggregator 7、Community 8）；AS_Path 四种形态及长度计算；Atomic Aggregate 与 Aggregator；RFC 1771 / 4271 / 1997 / 1998 / 3065 / 4456 / 4893；Origin 的 `apply origin`；PrefVal 是华为私有属性 |

### 7.1 记忆口诀

- **「必遵三件套：起源、路径、下一跳；自决两个：本地优先、原子聚合」**：公认必遵与公认自决的成员。
- **「传递两个：团体、聚合者；非传递三个：MED、发起者、簇列表」**：可选的传递与非传递成员。
- **「Local_Pref 大优只内传，管出去；MED 小优只比同邻 AS，管进来」**：方向、默认值和范围一次记。
- **「i 好于 e 好于问号；AS_Path 短的好；团体是贴纸，默认不出门」**：Origin、AS_Path、Community。
- **「值 → 偏好 → 自己 → 路径 → 来源 → 建议」**：选路前 6 步依次是 PrefVal、Local_Pref、本地始发、AS_Path、Origin、MED；只有「路径」和「建议」是小者优。

### 7.2 高频易错点清单

| <span class="mark-bad">常见误解</span> | <span class="mark-good">正确理解</span> |
|---|---|
| R1 有两条候选，R4 也一定看到两条 | BGP 只通告最优路由，R4 只收到 R1 选中的一条；全部候选在 R1 的 BGP 表里 |
| Local_Pref 可以传给 eBGP 邻居 | Local_Pref 只在 iBGP 邻居间传递，eBGP 邻居发来的路由不带 Local_Pref |
| MED 可以在任意两条路由之间比较 | 默认只比较来自同一相邻 AS 的路由；跨 AS 比较需要 `compare-different-as-med` |
| MED 会一直传到好几个 AS 之外 | MED 是可选非传递属性，只对相邻 AS 有意义，默认不继续传 |
| Community 会随 Update 自动传给邻居 | 默认不传，需要在邻居上配 `peer x advertise-community` |
| AS_Path 长度把 AS_Set 里的每个 AS 号都算进去 | AS_Set 是无序集合，长度只算 1；AS_Confed_Sequence / AS_Confed_Set 不计入长度 |
| Next_Hop 不可达的路由也能被优选 | 下一跳不可达的路由无效（没有 `*`），不参与选路 |
| AS_Path 加长是在末尾追加 | 加长是在 AS_Path 最前面追加（最左边是最近经过的 AS） |

:::exam 考试速记
属性分类题按「必遵 / 自决 / 可选传递 / 可选非传递」对号；数值方向题记住「Local_Pref 大优、MED 小优、AS_Path 短优、Origin i>e>?、PrefVal 大优」；范围题记住「Local_Pref 只在 iBGP 传、MED 默认不跨 AS 传不比不同 AS、Community 要 `advertise-community` 才传」；配置题注意 Local_Pref 配在入方向（import）、AS_Path 加长和 MED 设置配在出方向（export），route-policy 末尾默认拒绝要留 permit 节点放行其他路由；选路顺序题记住前 6 步口诀「值 → 偏好 → 自己 → 路径 → 来源 → 建议」，Local_Pref 在 AS_Path 之前、MED 在 Origin 之后。
:::

## 8. 自测题（3 题） {#quiz}

**1.【单选】** 下列 BGP 属性中，全部属于「公认自决」和「可选非传递」的一组是：

A. Origin、AS_Path；Local_Pref、MED  
B. Local_Pref、Atomic Aggregate；MED、Originator ID、Cluster List  
C. Next_Hop、Community；MED、Aggregator  
D. Local_Pref、Community；Origin、MED

**2.【单选】** R1（AS 65001）从 R2（AS 65002）和 R3（AS 65003）各学到一条 203.0.113.0/24 的路由，其他属性相同。管理员在 R1 上对来自 R3 的路由设置 `apply local-preference 200`，在 R2 上对发往 R1 的路由 `apply as-path 65002 65002 additive`。R1 最终优选：

A. R2 的路由，因为 AS_Path 短  
B. R3 的路由，因为 Local_Pref 200 比 100 先比较  
C. R2 的路由，因为 MED 更小  
D. 两条形成等价路由

**3.【多选】** 关于 BGP 属性，下列说法正确的有：

A. MED 数值越小越优，默认值为 0，默认只在来自同一相邻 AS 的路由之间比较  
B. Origin 属性的优先级是 i 优于 e 优于 ?，`import-route` 引入的路由 Origin 为 ?  
C. Local_Pref 只在 iBGP 邻居之间传递，默认值 100，数值越大越优  
D. Community 属性默认会随 Update 传给所有邻居，无需额外配置

## 自测题答案与解析 {#quiz-answers}

**1. 答案：B。** 公认自决有 Local_Pref、Atomic Aggregate；可选非传递有 MED、Originator ID、Cluster List。A 把 Origin、AS_Path 归错且 MED 不是公认自决；C 的 Next_Hop 是公认必遵、Community 是可选传递；D 的 Community 是可选传递、Origin 是公认必遵。

**2. 答案：B。** 选路时先比 Local_Pref（第 2 步）再比 AS_Path（第 4 步）。R3 的路由 Local_Pref 被改成 200，高于 R2 的默认 100，所以 R3 胜出，后面的 AS_Path 长度不再比较。A 只看 AS_Path 忽略了更靠前的 Local_Pref；C 的 MED 排在更后面且这里没有改 MED；D 错在两条路由已分出优劣，不会等价。

**3. 答案：A、B、C。** A、B、C 分别是 MED、Origin、Local_Pref 的正确描述。D 错误：Community 默认不随 Update 传给邻居，需要在邻居上配置 `peer x advertise-community`。

---

**下一章预告**：Day 17 讲 BGP 选路原则：11 步选路（PrefVal、Local_Pref、本地始发、AS_Path、Origin、MED、eBGP/iBGP、IGP Metric、Cluster List、Router ID、邻居地址），并做「双出口主备 + 分支接入」实战。今天先把每个属性的方向和传递范围记牢，明天把它们按顺序串起来。
