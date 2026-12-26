# Day 27 · 网络自动化入门 {#day-27}

<p class="chapter-sub">NETCONF = Network Configuration Protocol（网络配置协议）<br/>YANG = Yet Another Next Generation（数据建模语言）<br/>RESTCONF = Representational State Transfer Configuration Protocol（表述性状态转移配置协议）<br/>Telemetry = Network Telemetry（网络遥测）<br/>SDN = Software-Defined Networking（软件定义网络）<br/>SNMP = Simple Network Management Protocol（简单网络管理协议）</p>

:::key 一句话记住
网络自动化的价值是**一致性、可追溯、可回滚**。L1 脚本化用脚本登录设备敲命令行（CLI = Command Line Interface，命令行界面）；L2 模型化用 NETCONF（Network Configuration Protocol，网络配置协议）+ YANG（Yet Another Next Generation，数据建模语言）传结构化数据，或用 RESTCONF 走 HTTPS（Hypertext Transfer Protocol Secure，超文本传输安全协议）传 JSON（JavaScript Object Notation，JavaScript 对象表示法）；L3 意图驱动由 SDN（Software-Defined Networking，软件定义网络）控制器把业务意图翻译成配置并持续校验。配置管理记 NETCONF（SSH = Secure Shell，安全外壳协议，830 端口，XML = Extensible Markup Language，可扩展标记语言），监控记 SNMP（Simple Network Management Protocol，简单网络管理协议）拉、Telemetry 推。
:::

:::note 范围提示
Day 27 对应 H12-821（Core，核心方向）的「网络自动化」考点，属于题量不大的概念模块。考试重点：NETCONF 的端口与操作、YANG 的定位、RESTCONF 的协议与格式、L1/L2/L3 三层次、netmiko 与 ncclient 的区别、Ansible 的无代理与幂等、SNMP 与 Telemetry 的拉推差异，以及 SDN 三平面、南北向接口和华为 iMaster NCE（NCE = Network Cloud Engine，网络云引擎）的定位。考试不要求写完整程序，但会给场景选工具、判对错；今天的协议与模型是后续用控制器管理大型网络的基础，更高等级认证中自动化占比会明显增加。
:::

## 0. 今天要解决什么问题

远航贸易的网络已经扩张到 120 台路由器、交换机和防火墙。网管小张每周要逐台登录巡检端口、IP（Internet Protocol，互联网协议）地址和 CPU（Central Processing Unit，中央处理器）；备份 120 台设备的 `display current-configuration`；给所有接入交换机加一条 NTP（Network Time Protocol，网络时间协议）配置；检查有没有设备漏配 `stp edged-port`（STP = Spanning Tree Protocol，生成树协议）或使用弱密码。

120 台 × 每台 5 分钟 = 10 小时，每周重复一次。人工粘贴还容易出错：有人把接入层的 VLAN（Virtual Local Area Network，虚拟局域网）配置贴到了汇聚层设备上，整栋楼断网半天；三个月后审计要查「谁改了什么」，只能翻聊天记录和零散备份。**网络自动化**就是把这些重复劳动交给程序：一次编写，批量执行，结果可校验、可回滚、可审计。

手工运维的代价有三点：**一致性差**，命令敲 120 遍难免漏一台、拼错参数；**难以追溯**，CLI 操作没有结构化记录，回退只能凭印象；**无法验证**，`display` 输出是给人看的文本，程序只能靠文本匹配检查。自动化真正交付的是**批量执行**、**幂等与校验**、**变更管理**。今天沿着「协议 → 模型 → 工具 → 控制器」四步走，并在管理主机上用 Python 和 Ansible 完成配置采集、批量下发与排错演练。

## 1. 来历：从脚本到模型驱动

早期网络管理靠人敲 CLI，但 CLI 是给「人看」的：提示符会变、输出会换行、版本间命令不同，脚本只能屏幕抓取，非常脆弱。1990 年发布的 RFC（Request for Comments，互联网标准文档）1157 标准化了 SNMP，它用 SMI（Structure of Management Information，管理信息结构）定义对象、用 MIB（Management Information Base，管理信息库）组织数据，通过 UDP（User Datagram Protocol，用户数据报协议）161 端口轮询；它也能 SET，但逐对象修改、没有事务、锁和候选配置，不适合批量配置，于是形成「SNMP 管监控、CLI 管配置」的分工。

2003 年前后，斯坦福大学提出 SDN 思想，把控制平面抽到控制器统一编排；2008 年 OpenFlow 协议定义了控制器与交换机的流表交互。控制器要管理多厂商设备，还需要标准配置协议与数据模型，于是 IETF（Internet Engineering Task Force，互联网工程任务组）陆续发布：**2006 年 RFC 4741**（NETCONF 1.0），用 XML 承载 RPC（Remote Procedure Call，远程过程调用）；**2011 年 RFC 6241**（NETCONF 1.1）；**2010 年 RFC 6020**（YANG 1.0）和 **2016 年 RFC 7950**（YANG 1.1）给数据提供强类型、可校验的模型；**2017 年 RFC 8040**（RESTCONF）把 YANG 数据映射为 HTTP（Hypertext Transfer Protocol，超文本传输协议）上的 REST（Representational State Transfer，表述性状态转移）资源，用 JSON 或 XML 交互。

工具侧，2012 年 **Ansible** 开源，用 YAML（YAML Ain't Markup Language，一种数据序列化格式）写剧本、通过 SSH 无代理执行，把「批量 + 幂等 + 报告」工程化；Python 生态出现 netmiko 与 ncclient；华为推出 iMaster NCE 控制器和基于 gRPC（Google Remote Procedure Call，谷歌远程过程调用）的 Telemetry。规律是：**协议负责可靠地传，模型负责数据长什么样，工具负责批量用起来，控制器负责按业务意图持续用**。

## 2. 术语逐个讲

按「协议与建模 / 自动化工具 / 架构与平台」三组记，共 10 张卡。

### 2.1 协议与建模

:::term NETCONF | Network Configuration Protocol（网络配置协议）
IETF 定义的配置协议（RFC 6241），基于 SSH 默认端口 830，报文用 XML 编码，操作抽象成 RPC：`get`、`get-config`、`edit-config`、`copy-config`、`delete-config`、`lock`、`unlock`、`commit` 等。会话开始时双方交换 `<hello>` 声明能力（如支持的 YANG 模块），之后客户端发 `<rpc>`、设备回 `<rpc-reply>`。
:::

:::term YANG | Yet Another Next Generation（数据建模语言）
IETF 定义的数据建模语言（RFC 6020 / RFC 7950），用 `module`、`container`、`leaf`、`leaf-list`、`list` 描述数据的树形结构、类型、默认值与约束。**YANG 只描述数据长什么样，不规定怎么传输**：NETCONF 用 XML 承载，RESTCONF 用 JSON 或 XML。华为还有 `huawei-` 开头的扩展模块。
:::

:::term RESTCONF | Representational State Transfer Configuration Protocol（表述性状态转移配置协议）
RFC 8040 定义，把 YANG 数据映射为 HTTP/HTTPS 资源：URL（Uniform Resource Locator，统一资源定位符）形如 `https://设备/restconf/data/<模块>:<容器>/<列表>=<键>`，用 GET/POST/PUT/PATCH/DELETE 操作，返回 JSON 或 XML。它无状态、对防火墙友好；事务、锁、候选配置等能力通常不如 NETCONF 完整。
:::

:::term SNMP | Simple Network Management Protocol（简单网络管理协议）
早期的网络管理协议，用 UDP 161 轮询、UDP 162 接收告警，操作有 GET、GETNEXT、GETBULK、SET、TRAP。强项是监控和告警，不是批量配置：缺少事务、锁和候选配置，SET 逐对象修改，改到一半失败很难回滚。
:::

### 2.2 自动化工具

:::term netmiko | Multi-vendor SSH CLI Automation Library（多厂商 SSH 命令行自动化库）
基于 paramiko 封装的 Python 库，解决「用 SSH 登录设备敲 CLI」的问题：内置华为、Cisco、H3C、Juniper 等厂商的提示符识别、分页处理和配置模式切换。用法是 `ConnectHandler(device_type="huawei", host=..., username=..., password=...)`，再 `send_command(...)` 或 `send_config_set([...])`。**拿到的是文本，不是结构化数据**。
:::

:::term ncclient | NETCONF Client Library（NETCONF 客户端库）
Python 的 NETCONF 客户端库，用来和开启 NETCONF 的设备建立会话、发送 XML RPC：`manager.connect(...)` 后调用 `get_config(...)`、`edit_config(...)`、`commit()` 等，返回结构化 XML。对华为设备通常要指定 `device_params={"name": "huaweiyang"}`，否则可能解析失败连不上。
:::

:::term Ansible | Ansible（开源自动化编排工具）
用 Python 编写、**无代理**（Agentless）的编排工具：设备不装客户端，Ansible 通过 SSH、NETCONF 或 API（Application Programming Interface，应用程序编程接口）连过去执行任务。四个概念：**Inventory**（清单，设备、分组和变量）、**Playbook**（YAML 剧本，任务顺序）、**Task**（任务，调用一个模块做一件事）、**Module**（模块，封装具体操作）。YAML 用缩进表示层级，键值写 `key: value`、列表项写 `- item`，必须用空格缩进；配置类模块比较现有配置、只下发缺少部分，因此**幂等**（重复执行结果不变），并报告 `changed` 或 `ok`。
:::

### 2.3 架构与平台

:::term SDN | Software-Defined Networking（软件定义网络）
把控制平面从设备中分离、集中到控制器的网络架构。设备负责转发，控制器掌握全局拓扑并按业务策略计算转发规则，通过南向接口下发；上层业务通过北向接口调用控制器。SDN 集中的是**控制平面**，不是转发平面。
:::

:::term Telemetry | Network Telemetry（网络遥测）
设备主动、周期性地把运行数据（接口流量、CPU、队列、路由变化等）**上报**给采集器的机制，通常基于 gRPC 和 Protobuf（Protocol Buffers，协议缓冲区）编码，可做到秒级上报。相比 SNMP 的轮询（拉），Telemetry 是设备主动上报（推），实时性高、数据模型更丰富。
:::

:::term NCE | Network Cloud Engine（网络云引擎）
华为 SDN 控制器与自治网络管理平台的品牌，产品名为 **iMaster NCE**。向南通过 NETCONF、SNMP、Telemetry、OpenFlow 等接口管理设备，向北通过 REST API 开放能力；按场景分为 CloudCampus（园区）、CloudFabric（数据中心）、CloudWAN（广域），属于 L3 意图编排的代表。
:::

## 3. 核心机制一：NETCONF 会话与常用操作

### 3.1 四层架构

| 层次 | 作用 | 关键点 |
|---|---|---|
| 传输层 | 建立安全连接，承载会话 | 基于 SSH；标准端口 **830**（TCP = Transmission Control Protocol，传输控制协议）；使用 `netconf` 子系统 |
| 消息层 | 封装请求、响应、通知 | XML 编码；`<hello>`、`<rpc>`、`<rpc-reply>`、`<notification>`；`message-id` 匹配请求与响应 |
| 操作层 | 定义对配置数据库做什么 | `get`、`get-config`、`edit-config`、`copy-config`、`lock`、`commit` 等 |
| 内容层 | 承载配置和状态数据 | 由 YANG 模型定义结构，XML 用命名空间标识模块 |

考试记 **SSH 830/XML**。注意华为 VRP（Versatile Routing Platform，通用路由平台）里 `snetconf server enable` 开 **22** 端口，`protocol inbound ssh port 830` 才开 **830** 端口，两个都配才能都连。

### 3.2 一次会话的完整流程

1. **建立 SSH 连接**：连设备 830 端口，完成密钥交换和用户认证；
2. **打开 netconf 子系统**：在 SSH 会话里请求 `netconf` 子系统；
3. **交换 hello**：双方各发 `<hello>`，用 `<capabilities>` 列出能力（如 `base:1.1`、`candidate:1.0` 和各 YANG 模块命名空间），据此判断设备支持哪些操作和模型；
4. **RPC 交互**：发 `<rpc message-id="101">`，收 `<rpc-reply message-id="101">`；成功返回 `<ok/>` 或 `<data>`，失败返回 `<rpc-error>`（含错误类型、标签和出错路径）；
5. **关闭会话**：`close-session`。

```xml
<rpc message-id="101" xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">
  <get-config><source><running/></source></get-config>
</rpc>
```

要点：`message-id` 必须成对；`<hello>` 决定后续能做什么，设备不支持 `candidate` 就不能发 `commit`；错误是结构化的，看 `error-path`/`error-message` 比 CLI 报错精准。

### 3.3 常用操作与配置数据库

| 操作 | 作用 | 类比 CLI |
|---|---|---|
| `get` | 读取 running 库的**配置和状态数据** | `display ...` |
| `get-config` | 读取指定数据库（running/candidate/startup）的**配置** | `display current-configuration` |
| `edit-config` | 修改配置，支持 `merge`/`replace`/`create`/`delete` | 进视图敲配置 |
| `copy-config` | 把一份配置复制到另一个数据库或文件 | `save` |
| `delete-config` | 删除配置数据库（如 startup） | — |
| `lock` / `unlock` | 锁定/解锁配置数据库，防止并发冲突 | — |
| `validate` | 按 YANG 模型校验候选配置 | — |
| `commit` / `discard-changes` | 候选配置生效 / 丢弃 | `commit` |
| `close-session` | 正常关闭会话 | `quit` |

高频考点：`get` 含状态和配置；`get-config` 只返回配置，更适合备份和合规比对。

**`edit-config` 的四种操作属性**：

| 操作属性 | 含义 | 目标已存在 | 目标不存在 |
|---|---|---|---|
| `merge`（默认） | 合并进现有配置 | 合并/覆盖同名节点 | 创建 |
| `replace` | 用新数据替换目标子树 | 替换，未出现的子节点被删 | 创建 |
| `create` | 仅创建 | **报错** | 创建 |
| `delete` | 删除目标节点 | 删除 | **报错** |

**配置数据库**：

| 数据库 | 含义 | 立即生效 | 说明 |
|---|---|---|---|
| `running` | 当前运行配置 | 是 | 改后重启不一定保留 |
| `candidate` | 候选配置 | 否，`commit` 后生效 | 支持校验、批量提交和丢弃 |
| `startup` | 下次启动加载的配置 | 否 | 保存配置的目标库 |
| `intended` | 期望的意图配置（概念库） | 否 | 来自 RFC 8342 的 NMDA（Network Management Datastore Architecture，网络管理数据存储架构），设备不一定提供 |

核心安全机制建立在候选库上：**锁定 → 编辑 → 校验 → 提交**，失败可回退；确认提交支持超时未确认自动回滚。华为设备是否支持 `candidate` 看机型和版本，连上后看 `<hello>` 能力；不支持只能改 `running`，更需要备份和幂等检查。

### 3.4 NETCONF 与 SNMP 对比

| 对比项 | SNMP | NETCONF |
|---|---|---|
| 主要定位 | 监控、告警、性能采集 | 配置管理、结构化查询 |
| 传输与端口 | UDP 161（轮询）、UDP 162（Trap） | SSH，默认 TCP 830（华为可另开 22） |
| 编码 | BER（Basic Encoding Rules，基本编码规则），二进制 | XML，文本 |
| 数据模型 | SMI / MIB，树形 OID（Object Identifier，对象标识符） | YANG，强类型数据树 |
| 配置方式 | SET 逐对象修改 | `edit-config` 按子树批量修改 |
| 事务与锁 | 无候选库、无全局锁、无提交/回滚 | `lock`、`candidate`、`validate`、`commit`、`discard-changes` |

两者互补：SNMP 仍用于基础监控，NETCONF 用于配置自动化和控制器南向协议，实时监控可叠加 Telemetry。

### 3.5 华为设备开启 NETCONF 的关键命令

| 命令 | 视图 | 作用 |
|---|---|---|
| `stelnet server enable` | 系统视图 | 使能 SSH 服务器 |
| `snetconf server enable` | 系统视图 | 在 TCP 22 端口使能 NETCONF |
| `netconf` | 系统视图 | 进入 NETCONF 用户界面视图 |
| `protocol inbound ssh port 830` | NETCONF 视图 | 在 TCP 830 端口使能 NETCONF |
| `ssh user netops service-type snetconf` | 系统视图 | 允许该用户使用 NETCONF（`all` 为全部服务） |
| `display ssh server status` | 用户视图 | 查看 SSH 状态与 830 端口 |

## 4. 核心机制二：YANG 与 RESTCONF 怎么配合

### 4.1 YANG 的五个关键字

YANG 描述的是一棵**数据树**：根下分模块，模块里用容器和列表组织节点，叶子存具体值。可以把 YANG 想成模板：规定有哪些字段、什么类型、默认值和取值范围；XML 或 JSON 数据是按模板填好的表，设备收到请求时可用 YANG 校验数据是否合法。

| 关键字 | 作用 | 特征 | 例子 |
|---|---|---|---|
| `module` | 模型文件，定义命名空间和前缀 | 一个 `.yang` 文件一个模块，可 `import` | `ietf-interfaces`、`huawei-*` |
| `container` | 容器，组织一组相关节点 | 只有层级、没有值，可嵌套 | `system`、`interfaces` |
| `leaf` | 叶子节点，存一个简单值 | 有 `type`、`default`、`mandatory` 约束 | `hostname`、`mtu`、`enabled` |
| `leaf-list` | 同类型的简单值列表 | 多个值，同一简单类型，没有 `key` | 多个 NTP 服务器地址 |
| `list` | 结构化列表 | 多个条目，条目有子叶子，用 `key` 唯一标识 | `interface` 列表 |

**`leaf-list` 与 `list` 的区别**是常考点：`leaf-list` 是「简单值的列表」，如多个 NTP 服务器地址，没有键；`list` 是「带结构的条目列表」，如每个接口有名字、MTU（Maximum Transmission Unit，最大传输单元）、启用状态，必须用 `key`（如接口名）区分条目。

```yang
module example-net {
  namespace "urn:example:net";
  prefix ex;

  container system {
    leaf hostname { type string; }
    leaf-list ntp-server { type string; }
    list interface {
      key "name";
      leaf name { type string; }
      leaf enabled { type boolean; default true; }
      leaf mtu { type uint16; default 1500; }
    }
  }
}
```

同一份数据用 XML 和 JSON 表示：

```xml
<system xmlns="urn:example:net">
  <hostname>R1</hostname>
  <ntp-server>10.0.27.100</ntp-server>
  <interface><name>GigabitEthernet0/0/0</name><mtu>1500</mtu></interface>
</system>
```

```json
{
  "example-net:system": {
    "hostname": "R1",
    "ntp-server": ["10.0.27.100"],
    "interface": [{"name": "GigabitEthernet0/0/0", "mtu": 1500}]
  }
}
```

三个细节：XML 用命名空间标识模块，JSON 用模块名前缀；`leaf-list` 是简单值数组；`list` 是对象数组，每个对象靠 `key` 区分。标准模块（`ietf-interfaces`、`ietf-ip`、`ietf-routing`、`ietf-system`）覆盖通用配置，其余由 `huawei-` 等厂商模块补充；发 RPC 前先看 `<hello>` 里有哪些模块和命名空间。

### 4.2 RESTCONF：YANG 数据的 HTTP 接口

RESTCONF（RFC 8040）把 YANG 数据树映射成 HTTP 资源：容器、列表、叶子对应 URL，操作对应 HTTP 方法；默认 HTTPS 443 端口，支持 JSON 和 XML，无长会话、每个请求独立认证。资源 URL 形如 `/restconf/data/<模块>:<容器>/<列表>=<键>`，动作形如 `/restconf/operations/<模块>:<操作>`；列表用 `=键值` 定位，接口名里的 `/` 要编码成 `%2F`。请求头 `Accept` 指定返回格式、`Content-Type` 指定请求体格式，常用 `application/yang-data+json`（或 `+xml`）。

| 方法 | 作用 | 请求体 | 成功状态码 |
|---|---|---|---|
| GET | 读取资源 | 无 | 200 OK |
| POST | 在列表/容器下创建子资源或调用操作 | 有 | 201 Created / 200 OK / 204 No Content |
| PUT | 创建或整体替换目标资源 | 有 | 201 Created（新建）/ 204 No Content（替换） |
| PATCH | 只修改请求体里出现的字段（合并补丁） | 有 | 200 OK 或 204 No Content |
| DELETE | 删除目标资源 | 无 | 204 No Content |

| 状态码 | 含义 | 常见原因 |
|---|---|---|
| 200 / 201 / 204 | 成功 | 查询成功 / 创建成功 / 成功无响应体 |
| 400 Bad Request | 请求或数据错误 | JSON 语法错、字段类型不符、YANG 约束不满足 |
| 401 / 403 | 未认证 / 无权限 | 密码错、服务类型不含 http、权限不足 |
| 404 Not Found | 资源或模块不存在 | URL 路径、模块名或键值写错 |
| 405 / 409 / 415 | 方法不允许 / 冲突 / 媒体类型不支持 | 对只读资源发 PUT、创建已存在条目、`Content-Type` 写错 |
| 500 Internal Server Error | 设备内部失败 | 实现缺陷或资源不足，查看错误响应体 |

先看状态码再看响应体：4xx 是请求有问题，5xx 是设备侧失败；错误响应体含 `error-type`、`error-tag`、`error-message`、`error-path`，能定位到节点。

**NETCONF 与 RESTCONF 对比**：

| 对比项 | NETCONF | RESTCONF |
|---|---|---|
| 传输与编码 | SSH，TCP 830，XML | HTTP/HTTPS，默认 443，JSON 或 XML |
| 会话与操作 | 有状态长连接；RPC：get/get-config/edit-config/lock/commit 等 | 无状态，每请求独立认证；GET/POST/PUT/PATCH/DELETE |
| 事务与锁 | 强，候选库、锁、校验、确认提交 | 较弱，取决于设备实现 |
| 适合场景 | 严格配置管理、批量变更、回滚 | Web/云集成、轻量查询、跨平台调用 |

华为设备开启 RESTCONF：较新 VRP 进入 `http` → `service restconf`，执行 `secure-server enable` 和 `server-source <接口>`，按需绑定 SSL（Secure Sockets Layer，安全套接层）策略；AAA（Authentication, Authorization, and Accounting，认证、授权和计费）用户的 `service-type` 需包含 `http`。旧版本命令可能不同或不支持，以 `?` 为准。生产必须用 HTTPS，明文 HTTP 会暴露账号、密码和配置。

## 5. 核心机制三：工具、层次与 SDN 控制器

### 5.1 自动化的三个层次

| 层次 | 做法 | 代表工具 | 优点 | 局限 |
|---|---|---|---|---|
| L1 脚本化 | SSH 登录设备敲 CLI、抓文本 | paramiko、netmiko | 门槛低，几乎任何设备都能用 | 依赖提示符和输出格式；无事务；幂等要自己写 |
| L2 模型化 | NETCONF/YANG、RESTCONF、gRPC 按模型读写结构化数据 | ncclient、requests、Telemetry 采集器 | 字段有类型和约束，可校验、可结构化查询 | 设备要支持协议和模型；要懂 YANG 路径 |
| L3 意图驱动 | 声明业务意图，控制器翻译成配置并持续校验、闭环修复 | SDN 控制器（如 iMaster NCE） | 全局视图、策略下发、自动闭环 | 平台依赖强、维护复杂、故障影响面大 |

L1 是命令式，写清每一步怎么做；L2 把「命令」换成「数据」（如把某接口 `mtu` 设为 1500），由 YANG 约束、设备校验；L3 把「数据」换成「意图」（如财务部与研发部隔离），控制器翻译成策略并持续验证。**用了 Ansible 不等于 L3**：判断意图驱动看有没有把业务意图自动翻译并闭环验证。简单需求用 netmiko 或 Ansible 就够，硬上控制器反而增加成本。

### 5.2 Python 三条路：netmiko、ncclient、requests

| 工具 | 通信与数据 | 适合场景 | 局限 |
|---|---|---|---|
| netmiko | SSH + CLI，文本 | 设备只支持 CLI、批量巡检、过渡脚本 | 屏幕抓取易受提示符和输出格式影响 |
| ncclient | NETCONF（SSH 830），XML | 设备支持 NETCONF、需要结构化配置与校验 | 设备要开 NETCONF；要熟悉 YANG 命名空间 |
| requests | HTTPS（RESTCONF），JSON/XML | Web/云集成、轻量查询、跨语言调用 | 设备 RESTCONF 支持度不一；事务能力弱 |

**netmiko 批量采集接口状态**：

```python
import os
from netmiko import ConnectHandler

os.makedirs("logs", exist_ok=True)
devices = [
    {"device_type": "huawei", "host": "10.0.27.1", "username": "netops", "password": "Example@123"},
    {"device_type": "huawei", "host": "10.0.27.2", "username": "netops", "password": "Example@123"},
]

for dev in devices:
    params = dict(dev, session_log=f"logs/{dev['host']}.log")
    try:
        with ConnectHandler(**params) as conn:
            output = conn.send_command("display interface brief")
            print(dev["host"], "lines:", len(output.splitlines()))
    except Exception as exc:
        print(dev["host"], "failed:", exc)
```

逐段解释：`device_type="huawei"` 选华为提示符、分页和配置模式规则；`session_log` 记录原始交互供排错；`with` 保证退出关闭 SSH 会话；`send_command` 自动翻页并返回**字符串**；`try/except` 隔离单台失败。下发用 `send_config_set([...])`，保存用 `conn.save_config()`。崩溃点：提示符变了（`base_prompt` 或 `send_command_timing`）、分页卡住、输出格式随版本变化（改用 TextFSM 或结构化协议）。

**ncclient 读取运行配置**：

```python
from ncclient import manager

with manager.connect(
    host="10.0.27.1",
    port=830,
    username="netops",
    password="Example@123",
    hostkey_verify=False,
    allow_agent=False,
    look_for_keys=False,
    device_params={"name": "huaweiyang"},
    timeout=30,
) as m:
    reply = m.get_config(source="running")
    print(reply.xml[:500])
```

逐段解释：`manager.connect` 连 830、打开 `netconf` 子系统并完成 hello 交换；`hostkey_verify=False` **只适合实验**；`allow_agent=False`、`look_for_keys=False` 强制用密码认证；`device_params={"name": "huaweiyang"}` 按华为实现处理 hello/RPC，不指定常解析失败或连不上；`timeout=30` 防挂起。`get_config` 读指定库并返回原始 XML，可用 `filter=("subtree", ...)` 只取子树；写配置用 `edit_config(target="candidate", ...)` → `validate` → `commit`，失败看 `<rpc-error>` 的 `error-path`；XML 必须用设备支持的 YANG 命名空间。

**requests 调用 RESTCONF**：

```python
import requests

base = "https://10.0.27.1/restconf/data"
url = f"{base}/ietf-interfaces:interfaces/interface=GigabitEthernet0%2F0%2F0"
headers = {
    "Accept": "application/yang-data+json",
    "Content-Type": "application/yang-data+json",
}
resp = requests.get(url, auth=("netops", "Example@123"),
                    headers=headers, verify=False, timeout=10)
print(resp.status_code)
if resp.status_code == 200:
    print(resp.json())
```

逐段解释：URL 里 `ietf-interfaces:` 是模块名前缀，`interface=` 后是列表键值，接口名里的 `/` 必须编码成 `%2F`，否则 404；`Accept` 管返回格式、`Content-Type` 管请求体格式；`auth` 是 HTTPS 下的 Basic 认证；`verify=False` **只用于实验自签证书**，生产应校验 CA（Certificate Authority，证书颁发机构），可传 `verify="ca.pem"`，直接关闭会暴露在中间人攻击下；`timeout` 防挂起；先判断 `status_code` 再 `resp.json()`，204 无响应体。修改用 `requests.patch(..., json=body)`，成功返回 204。

### 5.3 Ansible：无代理、声明式与幂等

| 概念 | 作用 | 例子 |
|---|---|---|
| Inventory（清单） | 定义设备、分组和连接变量 | `[huawei]` 列 R1、R2；`[huawei:vars]` 放连接变量 |
| Playbook（剧本） | YAML 文件，描述对哪些主机按顺序做哪些任务 | `- hosts: huawei`、`tasks:` |
| Task（任务） | 调用一个模块完成一个动作 | `name:` + 模块调用 |
| Module（模块） | 封装连接、命令执行和结果解析 | `cli_command`、`ar_config`、`copy` |

两个标签：**无代理**，设备不装软件，通过 SSH、NETCONF 或 HTTPS 连接；**幂等**，配置模块比较现有配置只下发缺失行，第二次报告 `changed=0`；`cli_command`/`command` 每次都执行，只适合查询。

连接变量：`ansible_host` 指向管理地址，`ansible_network_os=huawei` 决定提示符和命令处理，`ansible_connection=ansible.netcommon.network_cli` 表示 SSH CLI（NETCONF 用 `netconf`，HTTP API 用 `httpapi`），`gather_facts: false` 必须关闭，网络设备不是 Linux，开启事实采集容易超时。华为模块：`community.network.ce_config`/`ce_command` 面向 CE（CloudEngine，云引擎数据中心交换机系列），`community.network.ar_config`/`ar_command` 面向 AR（Access Router，接入路由器）系列，`ansible.netcommon.cli_config` 通用兜底；模块名随 collection 版本变化，用 `ansible-doc -l | grep huawei` 确认。

五个优势：幂等、并发（`forks`）、报告（ok/changed/failed/skipped）、模块化（提示符/分页/配置模式由插件处理）、少写代码（YAML 便于评审）。脚本运行在能访问管理网的主机（跳板机、管理服务器或虚拟机），形态有手动、cron、控制器平台、持续集成流水线；只有新设备没有管理 IP、配置失联、硬件故障才需要接 Console 口。前提是管理网可达，很多项目先建带外管理（OOB = Out-of-Band，带外管理）网络。

### 5.4 SDN：三平面与南向/北向接口

SDN 的核心是**控制平面与转发平面分离，控制平面集中到控制器**。

| 平面 | 职责 | 传统网络 | SDN 网络 |
|---|---|---|---|
| 管理平面 | 管理员配置、监控、审计 | 逐台登录或网管 | 控制器北向界面统一管理 |
| 控制平面 | 计算路径、生成转发表、维护拓扑 | 每台设备各自运行路由协议 | 控制器集中计算，设备接受下发 |
| 转发平面（数据平面） | 按转发表转发报文 | 设备本地查表转发 | 设备本地查表转发，规则由控制器下发 |

**转发平面仍留在设备上**，控制器集中的是控制平面，控制器不在数据转发路径上（集中式网关等特殊设计除外）。

| 接口 | 连接对象 | 常见协议/形式 | 作用 |
|---|---|---|---|
| 南向接口（Southbound） | 控制器与网络设备之间 | OpenFlow、NETCONF/YANG、SNMP、gRPC/Telemetry | 下发配置和转发表、采集状态 |
| 北向接口（Northbound） | 控制器与上层应用之间 | REST API、JSON/XML、消息队列 | 调用控制器，提交业务意图和策略 |

**OpenFlow** 是早期 SDN 代表性南向协议，控制器把流表（match + action，匹配字段 + 动作）下发给交换机。**SDN 不等于自动化**：SDN 是架构，自动化是手段；没有控制器也能用脚本做 L1/L2 自动化，有控制器也不代表变更会自动闭环。

### 5.5 华为 iMaster NCE 与 CloudCampus / CloudFabric / CloudWAN

**iMaster NCE** 是华为的 SDN 控制器与自治网络管理平台：南向通过 NETCONF、SNMP、Telemetry、OpenFlow 纳管设备，北向通过 REST API 开放能力，提供配置编排、策略下发、采集分析和闭环校验。

| 方案/产品 | 场景 | 主要能力 |
|---|---|---|
| **CloudCampus**（iMaster NCE-Campus） | 园区网络 | 交换机、无线接入点纳管，认证、VLAN 与策略自动下发 |
| **CloudFabric**（iMaster NCE-Fabric） | 数据中心网络 | 设备纳管、Underlay/Overlay 自动化、租户网络编排 |
| **CloudWAN**（iMaster NCE-WAN） | 广域网络 | 分支与总部互联、广域选路、策略编排、链路质量监测 |

闭环示例：北向输入业务意图（如财务部与研发部隔离）→ 控制器翻译成策略并按 YANG 模型生成配置 → NETCONF 下发 → Telemetry 验证 → 漂移告警或修复。考试记：iMaster NCE 是华为 SDN 控制器，南向管设备、北向开放应用，分园区 CloudCampus、数据中心 CloudFabric、广域 CloudWAN；全局视图也意味着错误会被放大，需要分权、审批、备份、灰度和回滚。

## 6. 实验：配置采集、批量下发与幂等检查

本实验以「读懂、改写、能排错」为目标：管理主机模拟运维工作站，通过管理网连接 R1、R2，先手动开启 SSH 和 NETCONF，再用 netmiko、ncclient 和 Ansible 完成巡检、备份、批量下发 NTP 和幂等验证。平台以 eNSP（Enterprise Network Simulation Platform，企业网络仿真平台）中的 AR（Access Router，接入路由器）系列为例，命令以常见 VRP（Versatile Routing Platform，通用路由平台）版本为准，不同版本用 `?` 核对。

### 6.1 实验目标与拓扑地址规划

拓扑如下（管理主机可以用一台 Linux 虚拟机代替）：

```
                  ┌──────────────────────────┐
                  │ PC-Admin 管理主机         │
                  │ 10.0.27.10/24            │
                  │ Python 3 / Ansible       │
                  └────────────┬─────────────┘
                               │
                      管理网 10.0.27.0/24
                     ┌─────────┴─────────┐
                ┌────┴────┐         ┌────┴────┐
                │   R1    │         │   R2    │
                │ .1      │         │ .2      │
                └─────────┘         └─────────┘
```

| 设备 | 接口 | IP 地址 | 说明 |
|---|---|---|---|
| PC-Admin | 管理网卡 | `10.0.27.10/24`，网关 `10.0.27.1` | 管理主机，运行脚本和 Ansible |
| R1 | GE0/0/0 | `10.0.27.1/24` | 管理接口，SSH/NETCONF 从这里接入 |
| R1 | LoopBack0 | `10.255.0.1/32` | 设备标识 |
| R2 | GE0/0/0 | `10.0.27.2/24` | 管理接口 |
| R2 | LoopBack0 | `10.255.0.2/32` | 设备标识 |
| 模拟 NTP 服务器 | — | `10.0.27.100` | 仅用于验证配置下发与幂等，不要求时钟真正同步 |

实验验证：开启 SSH 与 830 端口 NETCONF；netmiko 采集配置并幂等下发 NTP；ncclient 读取 running 配置；Ansible 巡检与幂等下发；并故意制造故障，学会看日志、状态码和 hello 能力定位问题。实验前在 PC-Admin 上准备 Python 3、netmiko、ncclient、requests 和 Ansible，确保能 ping 通两台设备。

### 6.2 命令对照表

| 命令 | 视图 | 作用 |
|---|---|---|
| `stelnet server enable` | 系统视图 | 开启 SSH 服务器 |
| `aaa` | 系统视图 | 进入 AAA 视图 |
| `local-user netops service-type ssh` | AAA 视图 | 允许本地用户通过 SSH 登录 |
| `local-user netops privilege level 15` | AAA 视图 | 设置用户权限级别（新版本也常用 `level 3`） |
| `ssh user netops authentication-type password` | 系统视图 | 指定 SSH 用户使用密码认证 |
| `ssh user netops service-type all` | 系统视图 | 允许该用户使用 stelnet、snetconf 等全部服务 |
| `netconf` | 系统视图 | 进入 NETCONF 用户界面视图 |
| `protocol inbound ssh port 830` | NETCONF 视图 | 在 TCP 830 端口使能 NETCONF 服务 |
| `display ssh server status` | 用户视图 | 查看 SSH 服务与 830 端口状态 |
| `display ssh user-information` | 用户视图 | 查看 SSH 用户的服务类型 |
| `display current-configuration` 加 `include ntp-service` 过滤 | 用户视图 | 过滤查看 NTP 配置 |

高频的 `sys`、`int`、`ip add`、`dis`、`q`、`undo` 不再列出。

### 6.3 第 1 步：配置 R1 和 R2 的 SSH 与 NETCONF

**R1：**

```
system-view
sysname R1
interface GigabitEthernet0/0/0
 ip address 10.0.27.1 24
interface LoopBack0
 ip address 10.255.0.1 32
stelnet server enable
aaa
 local-user netops password cipher Example@123
 local-user netops privilege level 15
 local-user netops service-type ssh
quit
ssh user netops authentication-type password
ssh user netops service-type all
user-interface vty 0 4
 authentication-mode aaa
 protocol inbound ssh
quit
netconf
 protocol inbound ssh port 830
quit
```

**R2：**

```
system-view
sysname R2
interface GigabitEthernet0/0/0
 ip address 10.0.27.2 24
interface LoopBack0
 ip address 10.255.0.2 32
stelnet server enable
aaa
 local-user netops password cipher Example@123
 local-user netops privilege level 15
 local-user netops service-type ssh
quit
ssh user netops authentication-type password
ssh user netops service-type all
user-interface vty 0 4
 authentication-mode aaa
 protocol inbound ssh
quit
netconf
 protocol inbound ssh port 830
quit
```

逐段解释：`ip address 10.0.27.1 24` 中 `24` 是掩码长度，等价于 `255.255.255.0`；`LoopBack0` 用于稳定标识设备。`stelnet server enable` 打开 SSH 服务器，部分版本写作 `ssh server enable` 或需先生成密钥对，以 `?` 为准。`aaa` 下三行创建本地用户、设置密码、权限和 SSH 服务类型；`password cipher` 在新版本推荐 `irreversible-cipher`，`privilege level 15` 可能是 `level 3`。`ssh user ... authentication-type password` 指定用密码认证（由 AAA 校验），`service-type all` 允许 stelnet、sftp、snetconf 等服务，生产建议只开需要的。`netconf` 视图下 `protocol inbound ssh port 830` 开 830 端口；只配 `snetconf server enable` 监听的是 22 端口，ncclient 连 830 会失败。VTY（Virtual Teletype，虚拟终端）下 `authentication-mode aaa` 和 `protocol inbound ssh` 缺一不可。配完回用户视图 `save` 并确认。

### 6.4 第 2 步：验证 SSH 和 NETCONF 服务

在 PC-Admin 上执行：

```
ping 10.0.27.1
ping 10.0.27.2
ssh netops@10.0.27.1
ssh -p 830 -s netops@10.0.27.1 netconf
```

预期现象：两个 ping 都通；SSH 登录后看到 `<R1>` 提示符；最后一条 `ssh -p 830 ... netconf` 命令进入 NETCONF 子系统，终端收到设备发来的 `<hello>` XML（内容较长，可按 `Ctrl+C` 退出），说明 830 端口服务已通。若被拒绝，在 R1 上执行 `display ssh server status` 看 830 是否使能，执行 `display ssh user-information` 看 `netops` 服务类型是否包含 snetconf，执行 `display tcp status` 看本地 830 是否 LISTEN。

### 6.5 第 3 步：netmiko 批量采集接口状态与配置备份

在 PC-Admin 上新建 `collect.py`：

```python
import os
from netmiko import ConnectHandler

os.makedirs("backup", exist_ok=True)
devices = [
    {"device_type": "huawei", "host": "10.0.27.1", "username": "netops", "password": "Example@123"},
    {"device_type": "huawei", "host": "10.0.27.2", "username": "netops", "password": "Example@123"},
]

ok, failed = [], []
for dev in devices:
    try:
        with ConnectHandler(**dev) as conn:
            brief = conn.send_command("display interface brief")
            config = conn.send_command("display current-configuration")
        with open(f"backup/{dev['host']}_interface.txt", "w", encoding="utf-8") as f:
            f.write(brief)
        with open(f"backup/{dev['host']}_config.txt", "w", encoding="utf-8") as f:
            f.write(config)
        ok.append(dev["host"])
    except Exception as exc:
        failed.append((dev["host"], str(exc)))

print("ok:", ok)
print("failed:", failed)
```

运行后 `backup/` 下生成四个文件，检查内容完整、没有被分页截断。只读命令重复执行天然幂等；每台单独 `try/except` 并汇总成功/失败，就是最朴素的「批量 + 报告」；写文件时指定编码避免乱码，真实项目应记录采集时间和设备名便于审计。

### 6.6 第 4 步：netmiko 批量下发 NTP 并做幂等检查

脚本 `push_ntp.py`：

```python
from netmiko import ConnectHandler

devices = [
    {"device_type": "huawei", "host": "10.0.27.1", "username": "netops", "password": "Example@123"},
    {"device_type": "huawei", "host": "10.0.27.2", "username": "netops", "password": "Example@123"},
]
target = "ntp-service unicast-server 10.0.27.100"
command = "display current-configuration | include ntp-service"

for dev in devices:
    try:
        with ConnectHandler(**dev) as conn:
            current = conn.send_command(command)
            if target in current:
                print(dev["host"], "already configured, skip")
                continue
            conn.send_config_set([target])
            conn.save_config()
            print(dev["host"], "configured")
    except Exception as exc:
        print(dev["host"], "failed:", exc)
```

连续执行两次：第一次两台都打印 `configured`；第二次都打印 `already configured, skip`；设备上 `display current-configuration | include ntp-service` 只有一条目标配置。

解释：`send_command(command)` 先查当前配置有没有目标行，再决定是否下发，这就是脚本层的**幂等检查**——用「读—判断—写」代替「无脑写」。`send_config_set([target])` 自动进出系统视图执行命令，`save_config()` 处理保存确认。有的命令重复执行会覆盖、追加多条或报错，把幂等放在脚本层比赌设备行为可靠；字符串匹配受注释、换行和格式影响，更稳的是用 NETCONF 按 YANG 模型判断列表条目。单台失败由 `except` 打印并继续，批量变更前先跑只读巡检确认全部可达。

### 6.7 第 5 步：用 ncclient 通过 NETCONF 读取配置

脚本 `nc_read.py`：

```python
from ncclient import manager

with manager.connect(
    host="10.0.27.1",
    port=830,
    username="netops",
    password="Example@123",
    hostkey_verify=False,
    allow_agent=False,
    look_for_keys=False,
    device_params={"name": "huaweiyang"},
    timeout=30,
) as m:
    reply = m.get_config(source="running")
    print("len:", len(reply.xml))
    print("ntp found:", "ntp-service" in reply.xml)
    for cap in m.server_capabilities:
        if "candidate" in cap or "base" in cap:
            print("capability:", cap)
```

运行后应打印 `ntp found: True` 和 base/candidate 能力。ncclient 返回的 XML 有明确层级和命名空间，可按「模块 → 容器 → 列表 → 叶子」遍历，不用正则解析表格；设备有 `candidate` 能力时可尝试 `edit_config` → `validate` → `commit`，不支持就不要发 `commit`，否则会收到 `<rpc-error>`。`get_config` 可加 `filter=("subtree", ...)` 只取子树，命名空间必须与设备模型一致。

### 6.8 第 6 步：Ansible 巡检与幂等下发

在 PC-Admin 上准备 `inventory.ini`：

```ini
[huawei]
R1 ansible_host=10.0.27.1
R2 ansible_host=10.0.27.2

[huawei:vars]
ansible_network_os=huawei
ansible_user=netops
ansible_password=Example@123
ansible_connection=ansible.netcommon.network_cli
```

`collect.yml`：

```yaml
- name: collect interface brief
  hosts: huawei
  gather_facts: false
  tasks:
    - name: run display command
      ansible.netcommon.cli_command:
        command: display interface brief
      register: result
    - name: save output
      ansible.builtin.copy:
        content: "{{ result.stdout }}"
        dest: "./backup/{{ inventory_hostname }}_interface.txt"
```

`config.yml`：

```yaml
- name: ensure ntp server
  hosts: huawei
  gather_facts: false
  tasks:
    - name: configure ntp server
      community.network.ar_config:
        lines:
          - ntp-service unicast-server 10.0.27.100
      register: cfg_result
    - name: show changed status
      ansible.builtin.debug:
        msg: "{{ inventory_hostname }} changed={{ cfg_result.changed }}"
```

执行：

```
ansible-playbook -i inventory.ini collect.yml
ansible-playbook -i inventory.ini config.yml
ansible-playbook -i inventory.ini config.yml
ansible-playbook -i inventory.ini collect.yml --limit R1
```

预期：`collect.yml` 在两台设备上各生成一个接口状态文件，任务状态为 `changed`；`config.yml` 第一次两台都 `changed=True`，第二次两台都 `changed=False`（状态 `ok`），配置不重复下发；`--limit R1` 只对 R1 执行，用于灰度验证。

解释：`inventory.ini` 的 `[huawei]` 定义主机、`[huawei:vars]` 定义组变量；`network_cli` 表示 SSH CLI，`ansible_network_os=huawei` 让 Ansible 按华为提示符和配置模式处理。`collect.yml` 用 `register` 保存返回值，`copy` 用 Jinja2 的 `{{ result.stdout }}` 和 `{{ inventory_hostname }}` 写到文件；`cli_command` 只读、每次都会执行。`config.yml` 的 `community.network.ar_config` 把 `lines` 与当前配置比较，只下发缺失行，因此幂等；没有该模块时用 `ansible.netcommon.cli_config`（同样用 `lines`）或 `ansible-doc -l` 查本机模块。`gather_facts: false` 必须保留，`debug` 打印 `changed` 便于确认第二次是否无改动。

### 6.9 验证与排错清单

验证标准：830 能收到 `<hello>`、`backup/` 有两台备份、`push_ntp.py` 第二次 skip 且设备上只有一条 NTP 配置、`nc_read.py` 输出 `ntp found: True`、Ansible 第二次 `changed=False`。排错顺序：22 端口拒绝查 `stelnet server enable`/VTY/ACL（Access Control List，访问控制列表）；认证失败查 AAA 与 `ssh user` 认证方式和服务类型；netmiko 超时看 `session_log` 与提示符/分页；830 连不上补 `protocol inbound ssh port 830`；ncclient 异常查 `huaweiyang` 参数、服务类型和 `<hello>`；`edit-config` 报错看 `<rpc-error>` 的命名空间和路径；Ansible 第二次仍 `changed` 改用带 `lines` 的配置模块；RESTCONF 按 401/403/404/415 查认证、URL 编码和请求头。安全上，凭据不写死、变更前备份并灰度、管理面限运维网段、自动化账号最小权限并留审计日志。

## 7. 考点与必背

| 等级 | 要掌握的内容 |
|---|---|
| **★★★ 必须背** | 自动化价值：一致性、可追溯、可回滚；L1 脚本化、L2 模型化、L3 意图驱动；NETCONF 基于 SSH 默认端口 830、XML 编码、hello 能力交换、`rpc`/`rpc-reply`；操作 `get`/`get-config`/`edit-config`/`copy-config`/`lock`/`commit`；数据库 running/candidate/startup（intended 为概念库）；YANG 只建模不传输，module/container/leaf/leaf-list/list；RESTCONF 基于 HTTPS、用 GET/POST/PUT/PATCH/DELETE、返回 JSON 或 XML；netmiko 是 SSH+CLI 文本、ncclient 是 NETCONF 客户端库、Ansible 无代理、YAML、inventory/playbook/task/module、幂等；SNMP 拉、Telemetry 推（gRPC）；SDN 控制平面集中、转发平面留在设备，南向连设备、北向连应用；iMaster NCE 分 CloudCampus/CloudFabric/CloudWAN |
| **★★ 会用** | NETCONF 四层架构；`get` 与 `get-config` 的区别；`edit-config` 四种操作属性；candidate + validate + commit；RESTCONF URL、请求头和常见状态码（200/201/204/400/401/403/404/409/415/500）；华为 22/830 端口命令；netmiko 的 `ConnectHandler`/`send_command`/`send_config_set`/`session_log`；ncclient 的 `get_config` 与 `device_params={"name": "huaweiyang"}`；requests 与 `verify` 安全注意；Ansible 变量、`gather_facts: false`、`network_cli`、`ce_config`/`ar_config`/`cli_config` 的幂等边界；工具选型；SDN 三平面与南北向接口；排错顺序 |
| **★ 了解** | RFC 4741 → RFC 6241、RFC 6020 → RFC 7950、RFC 8040；SNMP 的 SMI/MIB/BER；intended 库来自 NMDA（RFC 8342）；gRPC/Protobuf；OpenFlow 流表 match+action；TextFSM；Jinja2 与 collection；控制器闭环、分权与灰度；配置漂移 |

### 7.1 记忆口诀

- **「NETCONF 跑 SSH 830，XML 说 RPC；YANG 建模，RESTCONF 用 HTTP 说 JSON」**：四名词关系。
- **「get 看状态和配置，get-config 只看配置；edit-config 改数据，commit 才生效」**：NETCONF 操作。
- **「netmiko 敲 CLI 拿文本，ncclient 说 NETCONF 拿 XML，Ansible 写 YAML 做幂等」**：三工具。
- **「SNMP 是拉，Telemetry 是推」**：监控模式。
- **「L1 脚本、L2 模型、L3 意图；南向连设备，北向连应用」**：层次与接口。

:::exam 考试速记
抓关键词：830 想 NETCONF、HTTPS + JSON/XML + HTTP 方法想 RESTCONF、模型想 YANG、无代理 YAML 幂等想 Ansible、文本 CLI 想 netmiko、XML 想 ncclient、推想 Telemetry、拉想 SNMP、控制面集中想 SDN、园区/数据中心/广域想 CloudCampus/CloudFabric/CloudWAN。常见坑：NETCONF 不是 HTTP/80；YANG 不是传输协议；RESTCONF 支持 JSON；Telemetry 是设备上报；Ansible 无代理；L2 是模型驱动、L3 才是意图驱动；SDN 集中控制平面而非转发平面。
:::

### 7.2 高频易错点清单

| <span class="mark-bad">常见误解</span> | <span class="mark-good">正确理解</span> |
|---|---|
| NETCONF 跑在 HTTP 上，端口 80 | NETCONF 基于 SSH，默认端口 830；RESTCONF 才基于 HTTP/HTTPS |
| YANG 是一种传输协议 | YANG 是数据建模语言，只描述数据结构，不规定怎么传输 |
| RESTCONF 只能返回 XML | RESTCONF 可返回 JSON 或 XML，用 `Accept` 头指定 |
| `snetconf server enable` 就一定会监听 830 | 它在 22 端口使能 NETCONF；830 端口要用 `netconf` 视图下的 `protocol inbound ssh port 830` |
| 只要设备开了 SSH，ncclient 就能连上 | 设备还必须使能 NETCONF 服务，且 SSH 用户服务类型包含 snetconf |
| Ansible 需要在被管设备上安装 agent | Ansible 无代理，通过 SSH、NETCONF 或 API 连接设备 |
| Telemetry 和 SNMP 一样是轮询 | SNMP 是采集器定时拉取；Telemetry 是设备主动上报（通常基于 gRPC） |
| SDN 把转发平面也集中到控制器 | SDN 集中控制平面，转发平面仍在设备上按规则转发 |

## 8. 自测题（3 题） {#quiz}

**1.【单选】** 关于 NETCONF、YANG 与 RESTCONF，下列说法正确的是：

A. NETCONF 基于 HTTP，默认端口 80；YANG 是一种传输协议  
B. NETCONF 基于 SSH，默认端口 830，用 XML 编码 RPC；YANG 是数据建模语言；RESTCONF 把 YANG 数据映射为 HTTPS 的 RESTful 操作，可返回 JSON  
C. RESTCONF 只能使用 XML，不能使用 JSON  
D. YANG 规定了 NETCONF 的加密算法

**2.【单选】** 某网络有 80 台设备需要每周批量备份配置并检查 NTP 配置，管理员希望用声明式 YAML 编写任务、设备上不安装任何客户端。最合适的工具是：

A. paramiko  
B. netmiko  
C. Ansible  
D. ncclient

**3.【多选】** 关于网络自动化工具与 Telemetry，下列说法正确的有：

A. netmiko 基于 SSH 与设备 CLI 交互，返回的是文本，需要自行解析  
B. ncclient 是 Python 的 NETCONF 客户端库，配合 YANG 模型可以得到结构化的 XML 数据  
C. Ansible 是无代理的自动化工具，通过 inventory 定义设备清单、playbook 描述任务，模块封装具体操作  
D. Telemetry 是设备主动上报运行数据的机制，通常基于 gRPC，实时性高于 SNMP 轮询

## 自测题答案与解析 {#quiz-answers}

**1. 答案：B。** NETCONF 基于 SSH、端口 830、用 XML 编码 RPC；YANG 是数据建模语言；RESTCONF 把 YANG 数据映射为 HTTPS 的 REST 操作，可返回 JSON 或 XML。A 错在 NETCONF 不是 HTTP、YANG 不是传输协议；C 错在 RESTCONF 支持 JSON；D 错在 YANG 不规定加密算法，加密由 SSH/HTTPS 负责。

**2. 答案：C。** Ansible 用 YAML playbook 声明任务、inventory 管理设备清单、模块封装操作，而且无代理，设备无需装客户端，最适合批量备份与合规检查。paramiko 要自己处理全部 SSH 交互；netmiko 是命令式 Python 脚本，不是声明式 YAML；ncclient 是 NETCONF 客户端库，也要写代码。

**3. 答案：A、B、C、D。** A 正确：netmiko 走 SSH CLI，返回文本；B 正确：ncclient 发 NETCONF RPC，返回按 YANG 模型组织的 XML；C 正确：Ansible 无代理，核心就是 inventory、playbook、task、module；D 正确：Telemetry 由设备主动上报，不靠轮询。注意 RESTCONF 基于 HTTPS（TCP）且可下发配置，「用 UDP、不能下发配置」的说法是错的。

---

**下一章预告**：Day 28 是第 4 周的周测与全月复盘，覆盖组播、多协议标签交换、虚拟专用网、第六版互联网协议、虚拟扩展局域网与以太网虚拟专用网以及网络自动化六块内容，并给出全月薄弱专题的回炉建议。今天先把「NETCONF 830/XML、YANG 建模、RESTCONF HTTPS/JSON、Telemetry 推模式、L1/L2/L3 三层」记牢。
