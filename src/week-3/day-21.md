# Day 21 · 第 3 周周测与复盘 {#day-21}

<p class="chapter-sub">BGP = Border Gateway Protocol（边界网关协议）<br/>AS = Autonomous System（自治系统）<br/>RR = Route Reflector（路由反射器）<br/>MED = Multi-Exit Discriminator（多出口鉴别器）</p>

:::key 一句话记住
第三周的主线是「邻居怎么建、属性怎么比、路由怎么传、策略怎么落」。BGP（Border Gateway Protocol，边界网关协议）先靠 TCP（Transmission Control Protocol，传输控制协议）179 建立邻居，再按「值 → 偏好 → 自己 → 路径 → 来源 → 建议」比出最优路由，最后用路由反射器、策略和聚合决定这条路由传给谁、数据包按哪条路走。
:::

:::note 范围提示
BGP、路由属性、选路原则与路由策略属于 HCIP-Datacom Core（核心方向 H12-821）的核心内容，也是 Advanced（高级方向 H12-831）里路由控制、跨域和虚拟专用网专题的地基。第三周第一次把「最短路径」换成「策略优先」：答案往往取决于从哪种邻居学来、往哪个方向改、哪个属性还在，而不是只算一个度量值。
:::

## 0. 这份周测怎么用

六天里既有大量成对概念（eBGP 与 iBGP、Local_Pref 与 MED、filter-policy 与 route-policy），又有一步步淘汰的选路过程，还夹着重分发和默认路由的交叉影响。这份周测用十道场景题把这四类知识拉到一起：前七道单选，后三道多选，覆盖 Day 15 到 Day 20。先合上后面的答案解析，限时独立做完，把犹豫的题圈出来；核对后不要只记正确字母，按第 7 节把每道错题归到「没记住、概念混、审题错、不会算」四类里，再回到对应小节补洞。

## 1. 来历：为什么要有周测

前两周的很多题有唯一算法：先比最长匹配，再比优先级；先算块大小，再写可用范围。第三周开始，正确答案取决于条件：同一条路由从 eBGP（External Border Gateway Protocol，外部边界网关协议）还是 iBGP（Internal Border Gateway Protocol，内部边界网关协议）学来，Local_Pref（Local Preference，本地优先级）能不能带过去，MED 是哪个邻居给的，出方向还是入方向改，都会改写结论。只靠顺着书看一遍，很容易把「这次配置生效」误当成「规则本来如此」。周测把条件拆开、换一组地址和方向再问一次，就是逼自己确认：我记住的是机制，还是上一道题的结果。

## 2. 一周知识地图

**Day 15：邻居与状态机。** BGP 是 AS（Autonomous System，自治系统）之间的路径矢量协议，用 TCP 179 建可靠会话，解决 OSPF（Open Shortest Path First，开放最短路径优先）这类 IGP（Interior Gateway Protocol，内部网关协议）扛不住的规模、策略和拓扑隐藏需求。四种报文分工明确：Open 协商参数，Keepalive 保活，Update 新增或撤销路由并携带属性，Notification 报错并断连；六个状态从 Idle 起步，TCP 不通时在 Connect 与 Active 之间反复，TCP 建立后经 OpenSent、OpenConfirm 到达 Established。eBGP 与 iBGP 的四个差别是本周所有题的基础：TTL（Time To Live，生存时间）默认 1 与 255、Next_Hop 改与不改、AS_Path 加与不加、iBGP 学到的路由不再转给 iBGP 邻居；最后一条逼出了全连接问题，也把读者引向 Day 18 的反射器。

**Day 16：六类属性与方向。** Next_Hop 告诉邻居下一跳是谁，eBGP 默认改成自己，iBGP 默认保留，配置不当会出现「路由收得到、下一跳不可达」。Local_Pref 默认 100、大者优、只在 iBGP 邻居间传递，用来统一整个 AS 的出口；MED（Multi-Exit Discriminator，多出口鉴别器）默认 0、小者优、只影响相邻 AS，并且只在来自同一相邻 AS 的多条路由之间比较。Origin 的优先顺序是 i 优于 e 优于 ?，`network` 注入为 i，重分发进来为 ?；Community（团体属性）是 32 位的附加标签，默认不随 Update 传出，要配 `peer advertise-community`，`no-export` 等知名团体决定路由能不能离开本 AS。

**Day 17：十一步选路。** BGP 选路是逐级淘汰，前一步打平才看下一步。前六步要背：最大的 Preferred Value、最大的 Local_Pref、本地产生的路由、最短的 AS_Path、最小的 Origin（i 优于 e 优于 ?）、最小的 MED；再往后才是 eBGP 优于 iBGP、到下一跳的 IGP 度量最小、等条件继续往下比。出口实战里，双运营商默认条件完全相同时会靠 Router ID 这种「运气」分胜负，配一条入方向 route-policy 把主线的 Local_Pref 提到 200，才有稳定的主备。只有最优路由会对外通告，备选则以非最优形式留在本地表里待命。

**Day 18：反射器与联邦。** 十台路由器的 iBGP 全连接要 45 条会话，规模一大就无法维护。RR（Route Reflector，路由反射器）把邻居分成 RR、Client、Non-client 三种角色：Client 学到的路由反射给所有 Client、Non-client 和 eBGP 邻居；Non-client 学到的只反射给 Client 和 eBGP 邻居，不再给其他 Non-client；eBGP 学到的可以给全部。Originator ID 记录原始发起者，Cluster List 记录经过的簇，用来防环。联邦把一个大 AS 拆成多个使用私有 AS 号的子 AS，对外隐藏子 AS 号；它和 RR 都解决全连接之痛，但今天 RR 才是主流。反射器不修改 Next_Hop，所以 AS 内部仍要靠 IGP 先把下一跳跑通。

**Day 19：过滤、改属性与重分发。** 路由策略和策略路由是两件事：filter-policy、route-policy 作用在路由表上，PBR（Policy-Based Routing，策略路由）作用在数据包上且能按源地址分流。ACL（Access Control List，访问控制列表）适合粗筛，ip-prefix 用前缀加掩码长度范围做精确匹配，route-policy 把匹配和修改属性串起来。filter-policy 只能挡不能改，route-policy 既能挡也能改；OSPF 的 `filter-policy import` 只影响本机路由表，不动 LSDB（Link State Database，链路状态数据库），export 才会影响外部 LSA（Link State Advertisement，链路状态通告）的生成。双点双向重分发时，给 BGP 进 OSPF 的路由打 tag、在 OSPF 进 BGP 时拒绝该 tag，防止路由回灌；重分发进 BGP 的路由 AS_Path 可能为空，优先级也倒挂（OSPF 外部 150 压过 BGP 255），需要用 preference 或策略校正。

**Day 20：综合场景里的交叉影响。** 把默认路由、NAT（Network Address Translation，网络地址转换）、ACL 过滤、BGP 聚合和出口过滤放进同一张图，才看到机制会互相拆台：给内网过滤了对方明细，但只要还存在 0.0.0.0/0，最长匹配照样把流量兜走，隔离不会生效；出口 route-policy 过滤私网后，外网学不到私网路由，但内网经 NAT 仍能出网，说明 NAT 与 export 过滤分属数据平面和控制平面；汇总 192.168.6.0/23 要在两台边界都配 `aggregate ... detail-suppressed`，否则其中一台仍会向外发自己的明细。每加一条需求，都要检查它是否给别的需求造出了一条更宽的兜底路由。

## 3. 高频易错点速查

| <span class="mark-bad">常见误解</span> | <span class="mark-good">正确理解</span> |
|---|---|
| BGP 邻居建立后的稳定状态是 Active | 稳定状态是 Established；Active 表示 TCP 还在尝试或重试，Idle 才相当于断开起点 |
| BGP 用 UDP 179 发 Hello，撤销路由用 Notification | BGP 用 TCP 179；四种报文是 Open、Keepalive、Update、Notification，Update 既新增也撤销路由，Notification 报错断连 |
| BGP 的 network 和 OSPF 的 network 都是圈接口 | OSPF 的 network 圈出参与协议的接口；BGP 的 network 从路由表里精确挑选已存在的路由，掩码不匹配就不生效 |
| eBGP 和 iBGP 的 TTL、Next_Hop、AS_Path 处理都一样 | eBGP 默认 TTL 为 1、改 Next_Hop 为自己、加本地 AS 号；iBGP 默认 255、两样都不改，且学到的路由不再转发给 iBGP 邻居 |
| Local_Pref 小者优，MED 大者优 | Local_Pref 大者优（默认 100，只在 iBGP 传）；MED 小者优（默认 0，只在同一相邻 AS 间比较） |
| 只要 Origin 是 i 就优先于更短的 AS_Path | 选路按步骤走，AS_Path 在第 4 步，Origin 在第 5 步；AS_Path 分出胜负时轮不到 Origin |
| 团体属性默认会随 Update 传给邻居 | 默认不传，要配 `peer advertise-community`；no-export 让路由不能离开本 AS，但仍可在本 AS 内通过 iBGP 传递 |
| RR 从 Non-client 学到的路由会反射给所有 iBGP 邻居 | 只反射给 Client 和 eBGP 邻居，不反射给其他 Non-client；Client 学到的才反射给所有角色 |
| 联邦内部子 AS 都用公有 AS 号 | 子 AS 号必须用私有 AS 号；对外 AS_Path 隐藏子 AS，但内部仍用子 AS 号防环 |
| filter-policy 能改属性，ip-prefix 的 greater-equal 是地址范围 | filter-policy 只过滤，route-policy 才能改属性；greater-equal/less-equal 限制的是掩码长度；OSPF 的 `filter-policy import` 只影响本机路由表，不动 LSDB |
| 重分发进 BGP 的路由会继承原来的 AS_Path | `import-route` 进 BGP 的路由 AS_Path 可能为空，配合打 tag 防回灌，并留意 OSPF 外部 150 压过 BGP 255 |
| 有路由表就能保证 PBR 改道成功 | PBR/MQC 的 redirect 下一跳不可达时直接丢包，不会回退路由表；它只改转发不改路由表 |
| export 过滤了私网路由，NAT 出网也会被挡住 | NAT 在数据平面改写地址，export 在控制平面决定告不告诉邻居；两者层面不同，NAT 不能替代 export |
| 过滤掉对方明细网段后隔离就生效 | 只要还有 0.0.0.0/0 匹配，最长匹配就会把流量送走；要挡住必须连默认路由或数据包本身一起处理 |

## 4. 必背清单

| 等级 | 要掌握的内容 |
|---|---|
| **★★★ 必须背** | BGP 用 TCP 179；四种报文与六个状态；eBGP/iBGP 四差别（TTL、Next_Hop、AS_Path、不转发）；BGP network 精确匹配路由表；Local_Pref 大者优默认 100 只在 iBGP 传；MED 小者优默认 0 只比同邻 AS；Origin i>e>?；选路前六步「值→偏好→自己→路径→来源→建议」；RR 三角色与四条规则、Originator ID、Cluster List；filter-policy 只过滤、route-policy 能改属性；PBR redirect 不改路由表；重分发 tag 防回灌；NAT 与 export 层面不同；默认路由会绕过前缀过滤 |
| **★★ 会用** | 根据状态和报文判断邻居故障；用 next-hop-local 修复 iBGP 下一跳；用 route-policy 在 import/export 设置 Local_Pref、MED、Community、tag；写出 ip-prefix 的前缀与掩码范围；配置 RR 的 reflect-client；计算全连接会话数；双点双向重分发与 preference 校正；BGP 聚合 aggregate 与 detail-suppressed；NAT Server 与 NAPT 的方向判断 |
| **★ 了解** | BGP 路径矢量思想与 AS 号来源；Preferred Value 本地有效；11 步选路的后半段；联邦子 AS 与 AS_Path 括号显示；E1/E2 与 O_ASE 优先级；BGP 与 IGP 分工；路由反射器的标准 RFC 1966/4456；MQC 三件套（classifier、behavior、policy） |

## 5. 典型题拆解

### 5.1 选路题：先定位在选路第几步

题目给两条同一前缀：运营商 A 的 AS_Path 有 3 个 AS 号、Local_Pref 200、MED 50；运营商 B 的 AS_Path 有 1 个 AS 号、Local_Pref 100、Origin i。审题第一步不是数 AS_Path 长度，而是按前六步排序：本地设置的值优先（Preferred Value 不在题里），接着比 Local_Pref，200 大于 100，第 2 步已分胜负。AS_Path 长度、Origin、MED 都排在后面，没机会上场。如果题目改成两条都从同一个相邻 AS 来，Local_Pref 和 AS_Path 也相同，才轮到 MED 小者胜；如果来自不同相邻 AS，MED 根本不参与比较。这就是同一个 AS_Path 长度在不同条件下答案不同的原因。

### 5.2 反射题：先标角色，再看来源

题干给 RR、Client、Non-client 和一条 eBGP 路由，问谁收得到。先画三行来源表：来自 eBGP，可以反射给全部 iBGP 邻居；来自 Client，反射给除该 Client 外的 Client、Non-client 和 eBGP；来自 Non-client，只给 Client 和 eBGP，不给其他 Non-client。然后把「反射时是否修改属性」单独看：AS_Path 和 Next_Hop 都不改，靠 Originator ID 和 Cluster List 防环。常见干扰项会把「Client 学到」和「Non-client 学到」的规则对调，或者声称反射器会给 AS_Path 加本 AS 号；把来源角色写在题边，基本一眼可排。

### 5.3 交叉题：一条 /0 让所有明细过滤失效

场景是总部两台边界都有默认路由，管理员在出口用 route-policy 过滤对方网段，结果业务仍然能互访。审题不要停在「export 过滤明明生效」，要继续问转发时匹配到哪条路由：最长前缀匹配先选更精确的，但更精确的明细被过滤之后，0.0.0.0/0 仍然覆盖对方地址，于是数据包走默认路由出去。结论有两层：route-policy 能决定「路由表里有没有这条路由」，不能决定「包不能走」；要真正隔离，必须同时处理默认路由（过滤 /0，或换成更精确的黑洞与 ACL）。第二层是查 NAT 与过滤的边界：NAT 改的是数据包地址，export 管的是路由通告，NAT 出网正常不能反过来证明 export 没生效。

## 6. 答题节奏与检查方法

1. **先标邻居类型和方向。** 看到 BGP 题，在题干旁写三件事：eBGP 还是 iBGP、从谁学来、在 import 还是 export 设置。三件事一写，TTL、Next_Hop、AS_Path、Local_Pref、MED 的适用条件就不会混。
2. **选路题按步骤编号。** 把前六步写在草稿上，逐条给每条路由打分，哪一步分出胜负就停；不要凭「AS_Path 短一定优」或「Origin i 一定优」直接下结论。
3. **多选题逐项独立判断。** 每个选项都要能说出「对在哪个机制」或「错在哪个条件」，选项之间不要互相推理。遇到「一定、所有、不能不」这类绝对词，回到机制找反例。
4. **检查只查四类词。** 方向（import/export、入/出）、邻居（eBGP/iBGP）、数值（Local_Pref 100、MED 0、TTL 1/255、preference 150/255）、否定词（不正确、不会）。改答案前先写出能推翻原选项的依据；答案字母的分布不作为判断线索。

## 7. 错题复盘表

| 错误类型 | 典型表现 | 对应动作 | 回看位置 |
|---|---|---|---|
| **没记住** | 状态名、四种报文、RR 四条规则、前六步顺序、默认值想不起来 | 默写空白表：左列写名称，右列补全英文全称和默认值；隔天再默一次 | 第 2 节地图、各章考点与必背 |
| **概念混** | eBGP 与 iBGP、Local_Pref 与 MED、filter-policy 与 route-policy、NAT 与 export 混用 | 每对概念写三栏：作用对象、方向、谁优/谁生效；各配一个反例 | 第 3 节易错点、Day 15/16/19/20 易错清单 |
| **审题错** | 没看见「同一相邻 AS」「入方向」「不正确的是」，或把 Non-client 看成 Client | 作答前圈条件词与角色词；把题干压缩成一句自己的话再选 | 第 5 节拆解题 |
| **不会算** | 全连接会话数、ip-prefix 掩码范围、AS_Path 长度、preference 比较算错 | 写出公式或范围再代入（N(N−1)/2、greater-equal/less-equal 是掩码长度）；同类题连做三道并口述 | Day 16/17/18/19 的数值与匹配部分 |

复盘时不要只抄正确答案。每道错题写三行：当时依据什么选的、正确依据是什么、下次看到什么信号要停一下。只写「粗心」没有用，要继续追问粗心发生在哪一步：是没圈条件，还是把方向看反。

## 8. 考点与必背

### 8.1 记忆口诀

- **「TCP 179 建邻居，Open 谈、Keep 保、Update 报、Notification 断」**：四种报文的分工和端口一句话带走。
- **「eBGP 改跳加 AS 跳数 1，iBGP 三样都不动、TTL 255、学到不再传」**：四个差别压缩成一句。
- **「值、偏好、自己、路径、来源、建议；Local_Pref 管出只走 iBGP，MED 管进只比同邻 AS」**：选路前六步顺序，以及两个易混属性的方向与范围。
- **「Client 全网发，Non-client 只发 Client；Originator、Cluster List 防环」**：RR 的反射范围和两个防环属性。
- **「重分发打 tag，BGP 怕 OSPF 150；redirect 不改表，下一跳挂就黑洞；/0 一在，明细过滤白干」**：Day 19 与 Day 20 的四个高频坑。
- **「BGP 只通告最优路由，备选带星号留在本地；network 要求路由表里已有精确匹配的路由，import-route 直接引入」**：路由发布与选路结果的高频考点。
- **「实验排错先看邻居状态，再查 LSDB 与路由表，最后看回程路由与策略」**：先确认控制面协议通了，再查转发面是否被过滤、NAT 或缺少回程路由挡住。

:::exam 考试速记
BGP 题先看邻居类型和方向，再谈属性和策略：eBGP 改 Next_Hop、加 AS 号、TTL 默认 1；iBGP 都不改、TTL 255、学到的路由不再传 iBGP。选路题按「值→偏好→自己→路径→来源→建议」逐级淘汰，Local_Pref 是第 2 步且只在 iBGP 传，MED 是第 6 步且只在同一相邻 AS 之间比较。RR 题画三角色：Client 学到的反射给全部，Non-client 学到的只给 Client 和 eBGP；防环看 Originator ID 与 Cluster List。策略题区分控制平面与数据平面：filter-policy 只过滤，route-policy 能改属性，PBR/MQC redirect 改转发不改路由表，NAT 改地址不能替代 export 过滤。看到 0.0.0.0/0 就要警觉，最长匹配会让明细过滤失效。
:::

## 9. 周测题（10 题） {#quiz}

**1.【单选】** 远航贸易总部 R1（AS 65001）与 ISP-A 的 R2（AS 65100）对接，R1 上已配置 `peer 10.0.12.2 as-number 65100` 并指向正确接口。过了一分钟，R2 上 `display bgp peer` 看到邻居一直停在 `Active` 状态。下列判断和排查方向正确的是：

A. TCP 已经建立，R2 正在等待 R1 的 Open 报文  
B. Active 表示 BGP 正在尝试建立 TCP 连接或连接失败后重试；应先查去往 10.0.12.1 的路由和 TCP 179 是否可达  
C. Active 是邻居稳定后的正常状态，说明 Keepalive 正在周期发送  
D. Active 说明 AS 号不匹配，R2 已发出 Notification 并退回 Idle

**2.【单选】** R1 与 R2 的 BGP 会话已经处于 Established。某次 R2 收到 R1 发来的 Update，检查发现其中 AS_Path 格式非法；会话正常运行时双方还需要周期性发送保活报文。R2 此时发送的报文和日常保活报文分别是：

A. Open；Update  
B. Update；Keepalive  
C. Notification；Keepalive  
D. Notification；Open

**3.【单选】** R1 与 R2 同属 AS 65001，建立 iBGP 邻居（R1 地址 10.0.12.1，R2 地址 10.0.12.2）；R2 与 R3（AS 65100）建立 eBGP 邻居，互联地址 10.0.23.0/24，R3 的 LoopBack0 为 203.0.113.3。R3 把 `203.0.113.3/32` 发给 R2，R2 再转发给 R1。默认配置下，下列描述正确的是：

A. R1 收到的 AS_Path 是 `65001 65100`，Next_Hop 是 10.255.0.2  
B. R1 收到的 AS_Path 是 `65100`，Next_Hop 仍是 10.0.23.3；在 R2 上配置 `peer 10.0.12.1 next-hop-local` 后可改为 R2 的更新源地址  
C. R2 发给 R3 的报文 TTL 默认是 255，发给 R1 的报文 TTL 默认是 1  
D. R2 转发给 R1 时会把自己的 AS 号 65001 加在 AS_Path 最前面，因此 R1 看到 `65001 65100`

**4.【单选】** R1 从 ISP-A 和 ISP-B 学到同一条 `203.0.113.0/24`。ISP-A 的路由 AS_Path 为 `65100 65200`，R1 在入方向对它应用了 `apply local-preference 200`，Origin 为 e，MED 为 100；ISP-B 的路由 AS_Path 为 `65201`，Local_Pref 为默认值，Origin 为 i，MED 为 0。其他条件相同，R1 的选路结果和依据是：

A. 选 ISP-B，因为它的 AS_Path 更短  
B. 选 ISP-B，因为它的 Origin 是 i 且 MED 更小  
C. 选 ISP-A，因为 Local_Pref 200 大于默认 100，在第 2 步已分出胜负，后面的 AS_Path、Origin、MED 不再比较  
D. 选 ISP-A，因为 MED 100 大于 MED 0，大者优先

**5.【单选】** 远航贸易出口 R1 向 ISP-A 发布 `203.0.113.0/24`，在 route-policy 中给它附加了 `no-export` 团体（写作 `65535:65281`），并在邻居下配置了 `peer 10.0.12.2 advertise-community`。下列说法正确的是：

A. `no-export` 表示不向任何 BGP 邻居通告，ISP-A 连自己 AS 内的 iBGP 邻居也不能转发  
B. 即使不配 `advertise-community`，团体属性也会默认随 Update 传给 ISP-A，`no-export` 照样生效  
C. 团体属性只能用 0–255 的十进制数表示，`65535:65281` 不是合法写法  
D. 不配 `advertise-community` 时团体属性不会随 Update 传给 ISP-A；收到 `no-export` 后，ISP-A 可在本 AS 内继续传给 iBGP 邻居，但不能再通告给其他 AS

**6.【单选】** AS 65001 内有一台 RR（Router ID 1.1.1.1），Client 为 R2、R3（同属一个 Cluster，Cluster ID 为 1.1.1.1），Non-client 为 R4。R4 从 eBGP 学到 `198.51.100.0/24` 后发给 RR。下列说法正确的是：

A. RR 把该路由反射给 R2、R3 和 RR 的 eBGP 邻居，不反射给其他 Non-client；反射时附加 Originator ID 为 R4 的 Router ID  
B. RR 把该路由反射给所有 iBGP 邻居，包括其他 Non-client  
C. RR 从 Client 学到的路由只反射给 eBGP 邻居，不再反射给其他 Client  
D. 该路由经过 RR 后，AS_Path 会被加上 AS 65001，Client 依靠 AS_Path 长度防环

**7.【单选】** 远航贸易在 R1 上配置了如下前缀列表，用来匹配要汇总发布的明细路由：

```
ip ip-prefix FIN index 10 permit 172.16.0.0 16 greater-equal 24 less-equal 26
```

下列路由中，能被这条 ip-prefix 匹配的是：

A. `172.16.0.0/16`  
B. `172.16.8.0/23`  
C. `172.17.4.0/24`  
D. `172.16.12.0/25`

**8.【多选】** 关于 BGP 属性与选路，下列说法正确的有：

A. MED 大者优，默认 100，只在来自同一相邻 AS 的路由之间比较；可在出方向用 `apply cost` 设置  
B. Origin 的优先顺序是 i 优于 e 优于 ?，`network` 注入的路由 Origin 为 i，重分发进来的为 ?  
C. AS_Path 越短越优；eBGP 发送时在 AS_Path 最前面加入本地 AS 号，iBGP 发送时不加  
D. Local_Pref 大者优，默认 100；只在 iBGP 邻居间传递，eBGP 邻居发来的路由不携带 Local_Pref

**9.【多选】** 关于路由过滤、重分发与转发控制，下列说法正确的有：

A. 双点双向重分发时，给 BGP 到 OSPF 的路由打 tag，并在 OSPF 到 BGP 方向拒绝带该 tag 的路由，可防止路由回灌；`import-route ospf` 进 BGP 的路由 AS_Path 可能为空，需要配合优先级或 tag 防环  
B. OSPF 的 `filter-policy import` 会把被过滤的 LSA 从 LSDB 中删除，所以邻居也学不到这些路由  
C. `filter-policy` 只能过滤不能改属性，`route-policy` 能匹配并修改属性；PBR/MQC 的 redirect 只改转发不改路由表，下一跳不可达时会丢包而不回退  
D. 联邦把大 AS 拆成多个子 AS，子 AS 号用私有 AS 号，子 AS 之间是 eBGP 邻居；向外通告时 AS_Path 中的子 AS 号会被隐藏

**10.【多选】** 远航贸易两台总部边界 R1、R2 同属 AS 65001，R1 本地有 `192.168.6.0/24`、R2 本地有 `192.168.7.0/24`，都已用 `network` 发布，两台也都从 ISP 收到默认路由 `0.0.0.0/0`。下列说法正确的有：

A. 只在 R1 上配 `aggregate 192.168.6.0 255.255.254.0 detail-suppressed`，只能抑制 R1 本机的明细；R2 仍会向外发布自己那条 `192.168.7.0/24`，所以两台边界都要配聚合  
B. 出口用 `route-policy ... export` 过滤掉私网明细后，外网学不到私网路由；但内网主机经 R1 的 NAT 出网仍正常，说明控制平面过滤与数据平面转换是两回事  
C. 只要在 R1 的 export 方向过滤掉 R2 侧的 `192.168.7.0/24`，即使网络里还有 `0.0.0.0/0` 默认路由，两个网段之间的互访也一定会被阻断  
D. BGP 的 `network` 要求路由表中已经存在掩码精确匹配的路由；两端都直连的互联网段用 BGP 互相通告没有意义，通常交给 IGP 通告即可

## 周测题答案与解析 {#quiz-answers}

**1. 答案：B。** Active 表示 BGP 正在发起或重试 TCP 连接，连接被拒或对端不可达时会停在 Active 或回到 Connect，因此先查路由和 TCP 179 是否可达。TCP 建立后、等待对端 Open 才是 OpenSent，A 错；稳定状态是 Established，C 错；AS 号不匹配会收到 Notification 后退回 Idle，D 错。

**2. 答案：C。** Notification 用于报告错误并终止 BGP 会话，AS_Path 格式非法会触发它；Established 状态下双方周期发送 Keepalive 保活。Open 只在建连初期协商版本、AS 号、Hold Time 等参数，A、D 错；Update 负责新增或撤销路由，不承担报错断连，B 错。

**3. 答案：B。** R3 是 eBGP 邻居，发给 R2 时 AS_Path 为 65100；R2 向 iBGP 邻居 R1 转发时不加自己的 AS 号，也不改 Next_Hop，所以 R1 看到下一跳仍是 10.0.23.3，要配 `next-hop-local` 才换成 R2 的更新源地址。A 错在 AS_Path 不应加 65001；C 把 TTL 默认值说反了（eBGP 为 1、iBGP 为 255）；D 错在 iBGP 发送不加 AS 号。

**4. 答案：C。** 选路按步骤比较，Local_Pref 在第 2 步、默认 100，R1 把 ISP-A 的路由设为 200 后此时已胜出，后续 AS_Path 长度、Origin、MED 都不再比较。A、B 只看到了后面的属性，忽略了更靠前的 Local_Pref；D 把 MED 的方向说反了，MED 是小者优。

**5. 答案：D。** 团体属性默认不向邻居传递，需要 `peer advertise-community` 才会随 Update 携带；`no-export` 的含义是不把路由通告给其他 AS，但在本 AS 内仍可传给 iBGP 邻居。A 把 no-export 与 no-advertise 混了；B 错在默认不携带；C 错在团体属性是 32 位，写成 `AS:value` 的两段形式是标准写法。

**6. 答案：A。** RR 从 Non-client 学到的路由只反射给 Client 和 eBGP 邻居，不再反射给其他 Non-client；反射时用 Originator ID 记录原始发起者 R4 的 Router ID，并靠 Cluster List 防环。B 违反了 Non-client 不向 Non-client 反射的规则；C 把 Client 的规则说反了，Client 学到的可以反射给所有 Client、Non-client 和 eBGP；D 错在 RR 不修改 AS_Path，防环不靠加 AS 号。

**7. 答案：D。** 该 ip-prefix 要求前 16 位匹配 `172.16.0.0`，且掩码长度在 24 到 26 之间（含 24 和 26，greater-equal/less-equal 限制的是掩码长度）。`172.16.12.0/25` 前缀匹配且长度 25 落在范围内，D 正确。A 的掩码长度 16 不足 24；B 的掩码长度 23 不在范围内；C 的前 16 位是 `172.17`，与 `172.16` 不匹配。

**8. 答案：B、C、D。** B 正确：Origin 优先级 i 高于 e 高于 ?，network 注入为 i，重分发进来为 ?；C 正确：AS_Path 越短越优，eBGP 加本地 AS 号、iBGP 不加；D 正确：Local_Pref 大者优、默认 100、只在 iBGP 间传递。A 错误：MED 是小者优、默认 0，而且只比较来自同一相邻 AS 的路由。

**9. 答案：A、C、D。** A 正确：打 tag 并在反向拒绝 tag 可防路由回灌，重分发进 BGP 的路由 AS_Path 可能为空；C 正确：filter-policy 只过滤，route-policy 能改属性，PBR/MQC redirect 改转发不改路由表，下一跳不可达会黑洞；D 正确：联邦子 AS 用私有 AS 号，子 AS 间是 eBGP 关系，对外隐藏子 AS 号。B 错误：OSPF 的 `filter-policy import` 只影响本机路由表，不删除 LSDB 中的 LSA，邻居仍能学到。

**10. 答案：A、B、D。** A 正确：`aggregate ... detail-suppressed` 只抑制本机明细，R2 自己 network 的 `192.168.7.0/24` 仍会发出，所以两台边界都要聚合；B 正确：export 过滤作用于路由通告，NAT 作用于数据包地址转换，内网经 NAT 出网正常不能说明 export 无效；D 正确：BGP 的 network 从路由表精确挑选路由，直连互联网段用 IGP 通告更合适。C 错误：过滤掉一条明细并不等于阻断流量，只要还有 0.0.0.0/0 匹配，最长匹配仍会把流量交给默认路由，隔离不会自动成立。

---

**下一章预告**：Day 22 进入组播（Multicast）基础。第三周解决的是「单播路由怎么选、怎么控」，下一章要回答「一个源怎样同时把同一份流量送给一组接收者」：主机与路由器之间用 IGMP（Internet Group Management Protocol，互联网组管理协议）报名，路由器之间用 PIM（Protocol Independent Multicast，协议无关组播）建立组播分发树。
