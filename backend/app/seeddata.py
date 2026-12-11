"""种子内容：能力项、依赖、课程与贡献映射、里程碑、岗位与要求、演示账号。

领域口径：鲲鹏计算生态（ARM/openEuler/openGauss/DevKit/昇腾），课程内容为教学演示用原创摘要。
"""

DOMAINS = [
    {"code": "系统", "name": "系统与操作系统", "emoji": "🐧"},
    {"code": "数据库", "name": "数据库", "emoji": "🗄️"},
    {"code": "迁移", "name": "应用迁移", "emoji": "🔄"},
    {"code": "性能", "name": "性能与工程", "emoji": "⚡"},
    {"code": "AI", "name": "AI 与云原生", "emoji": "🧠"},
]

# 学科维度：多领域人才画像
DISCIPLINES = [
    {"code": "软件", "name": "软件", "emoji": "🧩", "desc": "数据库、迁移适配、工程与性能"},
    {"code": "AI", "name": "AI", "emoji": "🧠", "desc": "昇腾推理、CANN、大模型应用"},
    {"code": "硬件", "name": "硬件", "emoji": "🔧", "desc": "服务器硬件、固件带外、边缘设备"},
    {"code": "系统云", "name": "系统云", "emoji": "☁️", "desc": "openEuler、容器与云原生"},
]

# 能力项 -> 学科归属
COMP_DISCIPLINE = {
    "KP-SYS-01": "系统云", "KP-SYS-02": "系统云", "KP-SYS-03": "系统云", "KP-SYS-04": "系统云",
    "KP-DB-01": "软件", "KP-DB-02": "软件", "KP-DB-03": "软件", "KP-DB-04": "软件", "KP-DB-05": "软件",
    "KP-MIG-01": "软件", "KP-MIG-02": "软件", "KP-MIG-03": "软件",
    "KP-PERF-01": "软件", "KP-PERF-02": "软件", "KP-PERF-03": "软件",
    "KP-AI-01": "AI", "KP-AI-02": "AI", "KP-AI-03": "AI",
    "KP-CLOUD-01": "系统云", "KP-CLOUD-02": "系统云",
    "KP-SW-01": "软件", "KP-SW-02": "软件",
    "KP-HW-01": "硬件", "KP-HW-02": "硬件", "KP-HW-03": "硬件", "KP-HW-04": "硬件",
}

# 课程层级与学科归属（多选）
COURSE_META = {
    "K-C1": {"level": "入门", "disciplines": ["硬件", "系统云"]},
    "K-C2": {"level": "入门", "disciplines": ["系统云"]},
    "K-C3": {"level": "进阶", "disciplines": ["系统云"]},
    "K-C4": {"level": "入门", "disciplines": ["软件"]},
    "K-C5": {"level": "进阶", "disciplines": ["软件"]},
    "K-C6": {"level": "实战", "disciplines": ["软件", "系统云"]},
    "K-C7": {"level": "进阶", "disciplines": ["软件", "系统云"]},
    "K-C8": {"level": "入门", "disciplines": ["AI", "系统云"]},
    "K-C9": {"level": "实战", "disciplines": ["软件"]},
    "K-C10": {"level": "实战", "disciplines": ["软件"]},
    "K-C11": {"level": "入门", "disciplines": ["硬件", "系统云"]},
    "K-C12": {"level": "实战", "disciplines": ["硬件", "系统云"]},
    "K-C13": {"level": "进阶", "disciplines": ["AI", "软件"]},
    "K-C14": {"level": "进阶", "disciplines": ["系统云", "软件"]},
    "K-C15": {"level": "进阶", "disciplines": ["软件"]},
    "K-C16": {"level": "实战", "disciplines": ["AI", "硬件"]},
}


# code, domain, title, level, description, prereq codes
COMPETENCIES = [
    ("KP-SYS-01", "系统", "鲲鹏 / ARM 架构基础", "基础",
     "能说明鲲鹏处理器与 x86 的架构差异，识别应用的架构依赖。", []),
    ("KP-SYS-02", "系统", "openEuler 安装与系统管理", "基础",
     "能独立完成 openEuler 安装、用户权限、包管理三大基础运维。", ["KP-SYS-01"]),
    ("KP-SYS-03", "系统", "openEuler 服务与网络配置", "进阶",
     "能配置网络、防火墙与常用服务，支撑业务上线。", ["KP-SYS-02"]),
    ("KP-SYS-04", "系统", "系统性能观测与排查", "进阶",
     "能读懂 CPU/内存/IO/网络指标，定位一次系统级高负载。", ["KP-SYS-02"]),
    ("KP-DB-01", "数据库", "SQL 与数据建模", "基础",
     "能写规范 SQL，设计满足范式与业务约束的表结构。", []),
    ("KP-DB-02", "数据库", "openGauss 部署与对象管理", "基础",
     "能部署 openGauss，管理库表视图与权限。", ["KP-DB-01"]),
    ("KP-DB-03", "数据库", "openGauss 事务与并发", "进阶",
     "能解释 MVCC 与隔离级别，排查锁等待与死锁。", ["KP-DB-02"]),
    ("KP-DB-04", "数据库", "openGauss 备份恢复与高可用", "进阶",
     "能设计备份策略并完成 PITR 与主备切换演练。", ["KP-DB-02"]),
    ("KP-DB-05", "数据库", "数据库性能调优", "高级",
     "能读懂执行计划，完成 SQL/参数/架构三层调优。", ["KP-DB-03", "KP-DB-04"]),
    ("KP-MIG-01", "迁移", "迁移评估与依赖扫描", "基础",
     "能输出迁移可行性评估与工作量估算。", ["KP-SYS-02"]),
    ("KP-MIG-02", "迁移", "编译适配与架构差异处理", "进阶",
     "能处理字节序、SIMD、依赖缺失等 ARM 适配问题。", ["KP-MIG-01"]),
    ("KP-MIG-03", "迁移", "迁移验证与回归", "进阶",
     "能设计功能与性能回归方案并输出迁移报告。", ["KP-MIG-02"]),
    ("KP-PERF-01", "性能", "性能基线建立", "基础",
     "能设计压测方案，建立可对比的性能基线。", ["KP-SYS-04"]),
    ("KP-PERF-02", "性能", "热点定位与调优", "高级",
     "能用采样与火焰图定位热点，完成调优并验证。", ["KP-PERF-01", "KP-MIG-02"]),
    ("KP-PERF-03", "性能", "交付文档与方案表达", "通用",
     "能把技术过程写成可评审的方案与报告。", []),
    ("KP-AI-01", "AI", "昇腾推理基础", "基础",
     "能完成模型转换并在昇腾环境跑通推理。", []),
    ("KP-AI-02", "AI", "CANN 与模型部署", "进阶",
     "能用 CANN 工具链部署推理服务并做精度比对。", ["KP-AI-01"]),
    ("KP-CLOUD-01", "AI", "容器化与云原生部署", "基础",
     "能编写 Dockerfile，用容器方式部署鲲鹏/昇腾应用。", ["KP-SYS-03"]),
    ("KP-SW-01", "软件", "代码工程与版本管理", "基础",
     "能用 Git 管理代码、写清楚的提交信息，并跑通一次 CI 流程。", []),
    ("KP-SW-02", "软件", "接口设计与联调", "进阶",
     "能设计 REST 接口、写接口文档，并用联调工具验证。", ["KP-SW-01"]),
    ("KP-AI-03", "AI", "大模型应用与 RAG", "进阶",
     "能把大模型接进业务：Prompt、检索增强、工具调用与评测。", ["KP-AI-01"]),
    ("KP-HW-01", "硬件", "服务器硬件架构与部件", "基础",
     "认识鲲鹏整机部件（CPU/内存/硬盘/网卡/电源），能看懂硬件配置单。", []),
    ("KP-HW-02", "硬件", "BMC 与固件带外管理", "进阶",
     "能通过 BMC 完成开局、固件升级与带外巡检。", ["KP-HW-01"]),
    ("KP-HW-03", "硬件", "硬件故障定位与替换", "进阶",
     "能根据告警与日志判断故障部件，完成安全替换与记录。", ["KP-HW-01"]),
    ("KP-HW-04", "硬件", "边缘设备部署与远程运维", "进阶",
     "能完成边缘设备初始化、批量升级与远程应急处理。", ["KP-SYS-03"]),
    ("KP-CLOUD-02", "AI", "Kubernetes 编排基础", "进阶",
     "能说明 Pod/Service/Deployment，并完成一次滚动发布。", ["KP-CLOUD-01"]),
]

# code, title, subtitle, domain, kind, hours, emoji, colors, tags, summary, outcomes,
# chapters: (章名, 章概述, [(课时, 类型, 分钟)])
COURSES = [
    {
        "code": "K-C1", "title": "鲲鹏计算与 ARM 架构导论", "subtitle": "先看懂生态，再谈迁移",
        "domain": "系统", "kind": "理论", "hours": 12, "emoji": "🐧",
        "from": "#08313a", "to": "#14b8a6",
        "tags": "鲲鹏,ARM,TaiShan,生态",
        "summary": "从鲲鹏计算产业版图讲起，对比 ARM 与 x86 的架构差异，"
                   "再落到 TaiShan 服务器与 openEuler 软件栈，为后续运维与迁移打底。",
        "outcomes": "说清鲲鹏生态分工;识别应用的架构依赖;理解 DevKit 工具链作用",
        "chapters": [
            ("第一章 鲲鹏生态全景", "生态地图与架构差异", [
                ("鲲鹏计算产业与生态版图", "video", 20),
                ("ARM 与 x86 架构差异", "video", 28),
                ("实验：识别应用的架构依赖", "lab", 35),
            ]),
            ("第二章 处理器与服务器", "从芯片到整机", [
                ("鲲鹏处理器微架构", "video", 26),
                ("TaiShan 服务器硬件形态", "video", 22),
                ("实验：查看 CPU 与内存拓扑", "lab", 30),
            ]),
            ("第三章 软件栈与工具链", "软件从哪来", [
                ("openEuler 与鲲鹏软件栈", "video", 24),
                ("DevKit 工具链总览", "video", 22),
                ("自测：架构与生态", "quiz", 25),
            ]),
        ],
    },
    {
        "code": "K-C2", "title": "openEuler 系统管理实战", "subtitle": "从装系统到托管服务",
        "domain": "系统", "kind": "实验", "hours": 20, "emoji": "🧰",
        "from": "#0b3d91", "to": "#4f8ef7",
        "tags": "openEuler,系统管理,dnf,systemd",
        "summary": "以一台空白服务器为起点，完成 openEuler 安装、权限治理、包管理到服务托管，"
                   "所有步骤都在实验环境跑通。",
        "outcomes": "独立安装与初始化 openEuler;用 dnf/systemd 管理软件与服务;按最小权限做安全基线",
        "chapters": [
            ("第一章 安装与初始化", "把系统装对、网络通", [
                ("openEuler 版本与安装", "video", 22),
                ("分区与文件系统规划", "video", 26),
                ("实验：最小化安装与网络配置", "lab", 40),
            ]),
            ("第二章 用户与权限", "权限是安全的第一道门", [
                ("用户、组与权限模型", "video", 24),
                ("sudo 与安全基线", "video", 22),
                ("实验：权限排查与加固", "lab", 35),
            ]),
            ("第三章 服务与包管理", "把软件装起来、跑起来", [
                ("dnf 包管理与仓库配置", "video", 24),
                ("systemd 服务管理", "video", 26),
                ("实验：部署并托管一个服务", "lab", 45),
            ]),
        ],
    },
    {
        "code": "K-C3", "title": "openEuler 服务与网络运维", "subtitle": "业务上线的最后一公里",
        "domain": "系统", "kind": "实验", "hours": 18, "emoji": "🌐",
        "from": "#123f5a", "to": "#22b8cf",
        "tags": "网络,firewalld,Nginx,监控",
        "summary": "围绕「把一个 Web 服务发布出去」这条主线，讲网络配置、防火墙策略、"
                   "Nginx 反代与日志监控，并完成一次高负载排障。",
        "outcomes": "配置多网卡与防火墙策略;部署 Nginx 反向代理;用日志与指标定位问题",
        "chapters": [
            ("第一章 网络配置", "先通，再稳", [
                ("网卡与路由配置", "video", 24),
                ("firewalld 与端口策略", "video", 24),
                ("实验：多网卡与防火墙策略", "lab", 40),
            ]),
            ("第二章 常用服务", "把服务发布出去", [
                ("Nginx 部署与反向代理", "video", 28),
                ("数据库服务托管", "video", 26),
                ("实验：LNMP 环境搭建", "lab", 45),
            ]),
            ("第三章 监控与排障", "出问题怎么找", [
                ("日志体系 journald / rsyslog", "video", 24),
                ("资源观测：top / vmstat / iostat", "video", 26),
                ("实验：定位一次高负载", "lab", 40),
            ]),
        ],
    },
    {
        "code": "K-C4", "title": "openGauss 数据库核心与 SQL", "subtitle": "从建表到执行计划",
        "domain": "数据库", "kind": "理论+实验", "hours": 22, "emoji": "🗄️",
        "from": "#1b3a2f", "to": "#22c55e",
        "tags": "openGauss,SQL,索引,执行计划",
        "summary": "以电商订单库为案例，从建库建表讲到索引与执行计划，"
                   "每个知识点都配一次 SQL 练习。",
        "outcomes": "写规范 SQL 并解释执行计划;设计合理索引;完成备份恢复基础操作",
        "chapters": [
            ("第一章 数据库与 SQL", "先建对", [
                ("openGauss 架构与部署形态", "video", 24),
                ("DDL 与数据类型", "video", 26),
                ("实验：安装并建库建表", "lab", 40),
            ]),
            ("第二章 查询与索引", "再查快", [
                ("多表连接与子查询", "video", 28),
                ("索引原理与执行计划", "video", 30),
                ("实验：慢查询分析", "lab", 40),
            ]),
            ("第三章 对象管理", "库是有生命周期的", [
                ("视图、序列与权限", "video", 24),
                ("备份与恢复基础", "video", 26),
                ("自测：SQL 与索引", "quiz", 30),
            ]),
        ],
    },
    {
        "code": "K-C5", "title": "openGauss 事务、备份与高可用", "subtitle": "数据不能丢，服务不能停",
        "domain": "数据库", "kind": "实验", "hours": 24, "emoji": "🛡️",
        "from": "#2a1b3d", "to": "#a855f7",
        "tags": "事务,MVCC,备份,PITR,主备",
        "summary": "从一次并发写冲突与一次误删表事故切入，讲清 MVCC、锁、备份恢复与主备切换。",
        "outcomes": "解释隔离级别与锁等待;完成 PITR 恢复;演练主备切换",
        "chapters": [
            ("第一章 事务与并发", "并发下数据为什么不乱", [
                ("MVCC 与隔离级别", "video", 28),
                ("锁与死锁排查", "video", 26),
                ("实验：复现并发冲突", "lab", 40),
            ]),
            ("第二章 备份恢复", "丢了怎么救", [
                ("物理备份与逻辑备份", "video", 28),
                ("PITR 时间点恢复", "video", 30),
                ("实验：误删表恢复演练", "lab", 50),
            ]),
            ("第三章 高可用", "机器挂了服务还在", [
                ("主备与 switchover", "video", 30),
                ("容灾与演练", "video", 24),
                ("综合实验：主备切换", "lab", 50),
            ]),
        ],
    },
    {
        "code": "K-C6", "title": "应用 x86→鲲鹏迁移全流程", "subtitle": "评估、适配、验证三步走",
        "domain": "迁移", "kind": "实验", "hours": 28, "emoji": "🔄",
        "from": "#3b1d1d", "to": "#ef4444",
        "tags": "迁移,DevKit,交叉编译,兼容性",
        "summary": "以一个 Java + C 混合应用为对象，按「评估—适配—验证」三段完成迁移，"
                   "产出可评审的迁移评估报告。",
        "outcomes": "输出迁移评估与工作量;处理 ARM 适配问题;设计回归方案并写报告",
        "chapters": [
            ("第一章 迁移评估", "先算清能不能迁", [
                ("迁移方法论与阶段", "video", 24),
                ("依赖扫描与兼容性矩阵", "video", 28),
                ("实验：扫描一个 Java 应用依赖", "lab", 45),
            ]),
            ("第二章 编译适配", "真正跑起来", [
                ("交叉编译与本地编译", "video", 26),
                ("常见问题：字节序 / SIMD / 依赖缺失", "video", 30),
                ("实验：编译并修复 ARM 适配问题", "lab", 55),
            ]),
            ("第三章 验证与交付", "证明迁对了", [
                ("功能回归与性能基线", "video", 26),
                ("迁移报告与交付物", "video", 22),
                ("综合实验：输出迁移评估报告", "lab", 50),
            ]),
        ],
    },
    {
        "code": "K-C7", "title": "鲲鹏性能分析与调优", "subtitle": "从基线到火焰图",
        "domain": "性能", "kind": "实验", "hours": 24, "emoji": "⚡",
        "from": "#3b2f0b", "to": "#f59e0b",
        "tags": "性能,perf,火焰图,NUMA",
        "summary": "用一套「上线后 TPS 掉一半」的故障场景，走完基线建立、热点定位、"
                   "调优验证的全过程。",
        "outcomes": "建立可对比性能基线;用火焰图定位热点;输出调优报告",
        "chapters": [
            ("第一章 性能基线", "先有尺子再量", [
                ("指标体系与压测方法", "video", 26),
                ("时延分解与瓶颈假设", "video", 24),
                ("实验：建立压测基线", "lab", 45),
            ]),
            ("第二章 热点定位", "找到那 5%", [
                ("perf 采样与火焰图", "video", 30),
                ("内存与 IO 分析", "video", 26),
                ("实验：定位热点函数", "lab", 50),
            ]),
            ("第三章 调优与验证", "改完要有证据", [
                ("编译选项与 NUMA 亲和", "video", 28),
                ("调优前后对比与回归", "video", 24),
                ("综合实验：输出调优报告", "lab", 45),
            ]),
        ],
    },
    {
        "code": "K-C8", "title": "昇腾 AI 推理与容器化部署", "subtitle": "从模型转换到容器上线",
        "domain": "AI", "kind": "实验", "hours": 20, "emoji": "🧠",
        "from": "#0b2f5e", "to": "#38bdf8",
        "tags": "昇腾,CANN,ATC,推理,容器",
        "summary": "把训练好的模型转成昇腾可用的离线模型，部署成推理 API，再用容器交付。",
        "outcomes": "完成 ATC 模型转换与精度比对;部署推理 API;容器化交付",
        "chapters": [
            ("第一章 昇腾推理基础", "模型怎么跑在昇腾上", [
                ("昇腾硬件与推理场景", "video", 24),
                ("CANN 与 ATC 模型转换", "video", 28),
                ("实验：模型转换与精度比对", "lab", 40),
            ]),
            ("第二章 推理服务", "从脚本到服务", [
                ("推理服务部署", "video", 28),
                ("服务化与批处理", "video", 24),
                ("实验：部署一个推理 API", "lab", 45),
            ]),
            ("第三章 容器化", "交付给环境", [
                ("Docker 与镜像分层", "video", 26),
                ("鲲鹏 + 昇腾容器化实践", "video", 28),
                ("综合实验：容器化部署推理服务", "lab", 45),
            ]),
        ],
    },
    {
        "code": "K-C9", "title": "项目实战：鲲鹏迁移交付", "subtitle": "以交付物为目标做一遍完整迁移",
        "domain": "迁移", "kind": "项目", "hours": 30, "emoji": "📦",
        "from": "#1e293b", "to": "#64748b",
        "tags": "项目实战,迁移方案,回归测试,交付",
        "summary": "以真实交付节奏组织：范围澄清 → 方案设计 → 适配攻关 → 回归验证 → 交付汇报，"
                   "产出一份可评审的迁移报告。",
        "outcomes": "独立设计迁移方案;组织回归与性能对比;完成交付汇报",
        "chapters": [
            ("第一章 项目启动", "先把范围和验收说清楚", [
                ("需求澄清与范围界定", "video", 24),
                ("迁移方案设计", "video", 28),
                ("里程碑与验收标准", "video", 22),
            ]),
            ("第二章 实施与验证", "真正把坑填掉", [
                ("适配问题攻关", "video", 30),
                ("全量回归测试", "lab", 45),
                ("性能基线对比", "lab", 40),
            ]),
            ("第三章 交付", "让结果可被验收", [
                ("迁移报告撰写", "video", 26),
                ("客户汇报与答疑", "video", 24),
                ("项目复盘", "quiz", 30),
            ]),
        ],
    },
    {
        "code": "K-C10", "title": "项目实战：openGauss 高可用演练", "subtitle": "把备份、恢复、切换练成肌肉记忆",
        "domain": "数据库", "kind": "项目", "hours": 24, "emoji": "🧪",
        "from": "#14532d", "to": "#4ade80",
        "tags": "项目实战,高可用,PITR,演练",
        "summary": "围绕「数据不能丢、服务不能停」两个目标，完成主备切换与时间点恢复的完整演练，"
                   "输出演练报告与改进项。",
        "outcomes": "设计高可用与备份策略;完成切换与恢复演练;输出演练报告",
        "chapters": [
            ("第一章 方案设计", "先想清楚失败场景", [
                ("高可用架构选型", "video", 28),
                ("备份与恢复策略", "video", 26),
                ("演练脚本设计", "lab", 30),
            ]),
            ("第二章 演练", "按脚本真的切一次", [
                ("主备切换演练", "lab", 50),
                ("数据恢复演练", "lab", 45),
            ]),
            ("第三章 交付", "把演练变成资产", [
                ("演练报告与改进项", "video", 24),
                ("复盘答辩", "quiz", 30),
            ]),
        ],
    },
    {
        "code": "K-C11", "title": "服务器硬件与固件基础", "subtitle": "从部件认知到带外管理",
        "domain": "硬件", "kind": "理论+实验", "hours": 18, "emoji": "🔧",
        "from": "#334155", "to": "#94a3b8",
        "tags": "服务器硬件,BMC,RAID,固件",
        "summary": "以鲲鹏整机为对象，认识 CPU/内存/硬盘/网卡/电源，掌握 BMC 带外开局、"
                   "固件升级与 RAID 配置，最后落到故障定位与部件替换。",
        "outcomes": "看懂硬件配置单;通过 BMC 完成开局与巡检;定位并替换故障部件",
        "chapters": [
            ("第一章 服务器硬件认知", "先认识盒子里的东西", [
                ("鲲鹏整机与关键部件", "video", 24),
                ("BMC 带外管理与开局", "video", 26),
                ("实验：通过 BMC 完成开局", "lab", 40),
            ]),
            ("第二章 固件与存储", "固件不对，一切白费", [
                ("固件升级与回滚", "video", 26),
                ("RAID 与磁盘管理", "video", 28),
                ("实验：磁盘故障替换", "lab", 45),
            ]),
            ("第三章 故障定位", "告警怎么读", [
                ("硬件告警解读", "video", 24),
                ("现场排障流程", "video", 26),
                ("自测：硬件与固件", "quiz", 30),
            ]),
        ],
    },
    {
        "code": "K-C12", "title": "边缘计算设备部署与运维", "subtitle": "设备在千里之外，也要能管",
        "domain": "硬件", "kind": "项目", "hours": 20, "emoji": "📡",
        "from": "#0f766e", "to": "#5eead4",
        "tags": "边缘计算,远程运维,批量升级,交付",
        "summary": "面向边缘交付场景：设备初始化、远程接入与批量升级、现场验收与应急，"
                   "完成一次完整的边缘项目交付演练。",
        "outcomes": "完成边缘设备初始化;做远程批量升级;输出交付与应急方案",
        "chapters": [
            ("第一章 边缘场景", "边缘和机房有什么不同", [
                ("边缘计算与鲲鹏", "video", 24),
                ("设备形态与选型", "video", 26),
                ("实验：边缘设备初始化", "lab", 40),
            ]),
            ("第二章 远程运维", "人不到现场怎么修", [
                ("远程接入与安全", "video", 28),
                ("批量配置与升级", "video", 26),
                ("实验：远程批量升级", "lab", 45),
            ]),
            ("第三章 现场交付", "最后一公里", [
                ("交付清单与验收", "video", 24),
                ("现场故障应急", "video", 26),
                ("综合实验：边缘项目交付", "lab", 45),
            ]),
        ],
    },
    {
        "code": "K-C13", "title": "大模型应用开发入门", "subtitle": "Prompt → RAG → Agent",
        "domain": "AI", "kind": "实验", "hours": 22, "emoji": "🤖",
        "from": "#4c1d95", "to": "#a78bfa",
        "tags": "大模型,Prompt,RAG,Agent",
        "summary": "面向「会调用 API 但做不出应用」的常见问题，按 Prompt、RAG、Agent 三段递进，"
                   "最终交付一个能跑的学习助手。",
        "outcomes": "写出稳定的 Prompt;搭一个 RAG 知识库;设计多工具 Agent",
        "chapters": [
            ("第一章 Prompt 与 RAG", "先把答案变准", [
                ("提示工程与结构化输出", "video", 26),
                ("检索增强 RAG 原理", "video", 28),
                ("实验：搭一个知识库问答", "lab", 45),
            ]),
            ("第二章 Agent", "从问答到多步任务", [
                ("工具调用与函数签名", "video", 28),
                ("多步任务编排", "video", 26),
                ("实验：学习助手 Agent", "lab", 45),
            ]),
            ("第三章 部署与评测", "上线前先把尺子做好", [
                ("推理服务与限流", "video", 24),
                ("评测集与回归", "video", 26),
                ("综合自测：大模型应用", "quiz", 30),
            ]),
        ],
    },
    {
        "code": "K-C14", "title": "Kubernetes 容器编排实战", "subtitle": "从 Pod 到灰度发布",
        "domain": "系统", "kind": "实验", "hours": 18, "emoji": "☸️",
        "from": "#0f172a", "to": "#38bdf8",
        "tags": "K8s,容器,发布,排障",
        "summary": "以真实部署任务驱动：把应用容器化、用 Deployment 管理、做滚动与灰度发布，"
                   "最后用 Helm 交付并处理线上排障。",
        "outcomes": "能独立部署一个可回滚的服务;会看 Pod 事件定位问题;能用 Helm 交付",
        "chapters": [
            ("第一章 容器与 Pod", "先把应用装进盒子", [
                ("容器运行时与镜像", "video", 22),
                ("Pod 与 Deployment", "video", 26),
                ("实验：部署第一个应用", "lab", 40),
            ]),
            ("第二章 服务与发布", "让流量可控", [
                ("Service 与 Ingress", "video", 24),
                ("滚动更新与回滚", "video", 24),
                ("实验：灰度发布", "lab", 40),
            ]),
            ("第三章 排障与交付", "出问题怎么查", [
                ("常见故障排查", "video", 26),
                ("用 Helm 交付", "video", 26),
                ("综合自测：容器编排", "quiz", 30),
            ]),
        ],
    },
    {
        "code": "K-C15", "title": "数据仓库与湖仓一体入门", "subtitle": "从建模到看板",
        "domain": "数据库", "kind": "实验", "hours": 20, "emoji": "🏛️",
        "from": "#7c2d12", "to": "#f59e0b",
        "tags": "数仓,维度建模,ETL,指标",
        "summary": "从维度建模讲到湖仓与 ETL，最终做一个能讲清口径的指标看板。",
        "outcomes": "能设计订单数仓模型;能搭一条离线数据管道;能定义并解释指标口径",
        "chapters": [
            ("第一章 数仓建模", "先把表设计对", [
                ("维度建模基础", "video", 24),
                ("事实表与维度表", "video", 26),
                ("实验：设计订单数仓", "lab", 40),
            ]),
            ("第二章 湖仓与管道", "数据怎么流", [
                ("数据湖与湖仓一体", "video", 24),
                ("ETL 与数据管道", "video", 26),
                ("实验：搭一条离线管道", "lab", 45),
            ]),
            ("第三章 指标与看板", "让数字能解释", [
                ("指标口径设计", "video", 24),
                ("看板与数据故事", "video", 24),
                ("综合自测：数据仓库", "quiz", 30),
            ]),
        ],
    },
    {
        "code": "K-C16", "title": "边缘 AI 推理部署", "subtitle": "把模型送到设备上",
        "domain": "AI", "kind": "项目", "hours": 16, "emoji": "📡",
        "from": "#064e3b", "to": "#34d399",
        "tags": "边缘AI,昇腾,模型部署,远程运维",
        "summary": "面向边缘场景：模型转换与量化、设备选型、远程部署与升级，最后做性能与效果评估。",
        "outcomes": "能把模型部署到边缘设备;会做远程批量升级;能评估推理效果",
        "chapters": [
            ("第一章 边缘推理", "模型怎么上设备", [
                ("边缘 AI 场景与约束", "video", 22),
                ("模型转换与量化", "video", 26),
                ("实验：模型上边缘", "lab", 40),
            ]),
            ("第二章 设备与远程", "人不到现场", [
                ("边缘设备选型", "video", 24),
                ("远程部署与升级", "video", 26),
                ("实验：远程批量部署", "lab", 45),
            ]),
            ("第三章 运维与评估", "效果怎么量化", [
                ("推理性能观测", "video", 24),
                ("效果评估与回归", "video", 24),
                ("综合自测：边缘 AI", "quiz", 30),
            ]),
        ],
    },
]

# 课程 -> 能力贡献
COURSE_COMPETENCIES = {
    "K-C1": [("KP-SYS-01", 40), ("KP-MIG-01", 10)],
    "K-C2": [("KP-SYS-01", 30), ("KP-SYS-02", 50), ("KP-SYS-03", 20)],
    "K-C3": [("KP-SYS-02", 20), ("KP-SYS-03", 50), ("KP-SYS-04", 30)],
    "K-C4": [("KP-DB-01", 50), ("KP-DB-02", 40)],
    "K-C5": [("KP-DB-02", 20), ("KP-DB-03", 40), ("KP-DB-04", 50), ("KP-DB-05", 25)],
    "K-C6": [("KP-MIG-01", 40), ("KP-MIG-02", 45), ("KP-MIG-03", 25), ("KP-SYS-01", 10)],
    "K-C7": [("KP-PERF-01", 50), ("KP-PERF-02", 45), ("KP-SYS-04", 25), ("KP-PERF-03", 30)],
    "K-C8": [("KP-AI-01", 60), ("KP-AI-02", 50), ("KP-CLOUD-01", 40)],
    "K-C9": [("KP-MIG-01", 30), ("KP-MIG-02", 40), ("KP-MIG-03", 45),
             ("KP-PERF-01", 20), ("KP-PERF-02", 40), ("KP-PERF-03", 30),
             ("KP-SYS-01", 10), ("KP-SW-02", 30)],
    "K-C10": [("KP-DB-02", 20), ("KP-DB-03", 30), ("KP-DB-04", 35), ("KP-DB-05", 30)],
    "K-C11": [("KP-HW-01", 50), ("KP-HW-02", 45), ("KP-HW-03", 30), ("KP-SYS-01", 10)],
    "K-C12": [("KP-HW-04", 55), ("KP-HW-01", 15), ("KP-CLOUD-01", 10)],
    "K-C13": [("KP-AI-03", 60), ("KP-AI-01", 20), ("KP-SW-02", 20), ("KP-PERF-03", 10)],
    "K-C14": [("KP-CLOUD-02", 50), ("KP-CLOUD-01", 20), ("KP-SYS-03", 10), ("KP-PERF-03", 10)],
    "K-C15": [("KP-DB-01", 30), ("KP-DB-05", 20), ("KP-SW-01", 20), ("KP-PERF-03", 10)],
    "K-C16": [("KP-AI-02", 30), ("KP-HW-04", 25), ("KP-AI-01", 15), ("KP-CLOUD-01", 10)],
}

# 随堂测验：每门课 2 题，挂在课时上（lesson 为课程内课时序号，0 起）
QUIZZES = {
    "K-C1": [
        {"lesson": 2, "comp": "KP-SYS-01", "stem": "ARM 与 x86 最本质的差异是什么？",
         "options": ["主板尺寸不同", "指令集架构不同", "内存容量不同", "网卡速率不同"], "answer": 1,
         "explain": "鲲鹏基于 ARM 指令集，x86 是另一套指令集；移植问题多源于此。"},
        {"lesson": 8, "comp": "KP-SYS-01", "stem": "openEuler 在鲲鹏软件栈中属于哪一层？",
         "options": ["应用层", "操作系统层", "数据库层", "硬件层"], "answer": 1,
         "explain": "openEuler 是操作系统，向上支撑应用与数据库，向下对接硬件。"},
    ],
    "K-C2": [
        {"lesson": 2, "comp": "KP-SYS-02", "stem": "openEuler 上安装软件包的常用命令是？",
         "options": ["apt install", "dnf install", "brew install", "yum install"], "answer": 1,
         "explain": "openEuler 使用 dnf 作为包管理器。"},
        {"lesson": 5, "comp": "KP-SYS-02", "stem": "发现某用户无法读取文件，第一步应做什么？",
         "options": ["重装系统", "查看文件属主与权限位", "清空日志", "重启服务"], "answer": 1,
         "explain": "先看 ls -l 的属主/组与权限位，再判断是否需要用 sudo 或改权限。"},
    ],
    "K-C3": [
        {"lesson": 2, "comp": "KP-SYS-03", "stem": "服务器防火墙的正确默认策略是？",
         "options": ["全部放行", "拒绝入站、按需放行端口", "只放行 22 端口", "关闭防火墙"], "answer": 1,
         "explain": "默认拒绝入站、按业务放行，是基本安全基线。"},
        {"lesson": 5, "comp": "KP-SYS-03", "stem": "Nginx 反向代理的主要作用是？",
         "options": ["加快磁盘读写", "对外统一入口并转发到后端服务", "压缩数据库", "管理用户密码"], "answer": 1,
         "explain": "反向代理统一入口、做负载均衡与转发，后端可隐藏在内网。"},
    ],
    "K-C4": [
        {"lesson": 2, "comp": "KP-DB-01", "stem": "联合索引 (a,b) 能命中下列哪种查询？",
         "options": ["只查 b", "查 a、或 a+b", "只查 c", "任意字段"], "answer": 1,
         "explain": "最左前缀原则：必须从 a 开始，单独查 b 用不上该索引。"},
        {"lesson": 5, "comp": "KP-DB-02", "stem": "看执行计划时最该关注什么？",
         "options": ["SQL 颜色", "扫描方式与预估行数", "表名字数", "数据库版本号"], "answer": 1,
         "explain": "全表扫描 vs 索引扫描、预估行数差异，决定慢在哪里。"},
    ],
    "K-C5": [
        {"lesson": 2, "comp": "KP-DB-03", "stem": "MVCC 的主要收益是？",
         "options": ["减少磁盘容量", "读不加锁，读写互不阻塞", "提高网络带宽", "自动建索引"], "answer": 1,
         "explain": "多版本并发控制让读操作看到一致性快照，不必等写锁。"},
        {"lesson": 5, "comp": "KP-DB-04", "stem": "PITR（时间点恢复）能做到什么？",
         "options": ["只恢复整库到昨天", "恢复到指定时间点", "自动优化 SQL", "扩容磁盘"], "answer": 1,
         "explain": "基于全量备份 + WAL 日志，可恢复到误操作之前的时刻。"},
    ],
    "K-C6": [
        {"lesson": 2, "comp": "KP-MIG-01", "stem": "应用迁移的第一步应该是？",
         "options": ["直接改代码", "依赖扫描与兼容性评估", "先上线再说", "换数据库"], "answer": 1,
         "explain": "先评估依赖与工作量，再决定迁移路径和排期。"},
        {"lesson": 5, "comp": "KP-MIG-02", "stem": "x86 迁 ARM 最常见的代码问题是？",
         "options": ["缩进不一致", "字节序、SIMD 指令与依赖缺失", "注释太少", "变量命名"], "answer": 1,
         "explain": "字节序、内联汇编/SIMD、平台专属依赖是主要适配点。"},
    ],
    "K-C7": [
        {"lesson": 2, "comp": "KP-PERF-01", "stem": "性能调优的正确顺序是？",
         "options": ["先改参数", "先建立基线再定位热点", "先加机器", "先重写代码"], "answer": 1,
         "explain": "没有基线和度量，调优无法验证效果。"},
        {"lesson": 5, "comp": "KP-PERF-02", "stem": "火焰图主要用来观察什么？",
         "options": ["磁盘容量", "调用栈耗时占比", "网络拓扑", "用户增长"], "answer": 1,
         "explain": "火焰图按调用栈聚合采样，宽度代表耗时占比。"},
    ],
    "K-C8": [
        {"lesson": 2, "comp": "KP-AI-02", "stem": "ATC 模型转换的作用是？",
         "options": ["训练模型", "把模型转成昇腾可用的离线模型", "压缩图片", "管理数据库"], "answer": 1,
         "explain": "ATC 把训练框架模型转成昇腾推理可执行的 om 模型。"},
        {"lesson": 8, "comp": "KP-CLOUD-01", "stem": "容器化交付最大的好处是？",
         "options": ["代码变短", "环境一致、可复制、易回滚", "不需要测试", "自动写文档"], "answer": 1,
         "explain": "镜像把依赖一起打包，环境一致，升级回滚都更简单。"},
    ],
    "K-C9": [
        {"lesson": 2, "comp": "KP-MIG-03", "stem": "迁移方案的三个必备要素是？",
         "options": ["范围、验收标准、回滚方案", "口号、预算、人员", "PPT、截图、视频", "服务器、域名、证书"], "answer": 0,
         "explain": "没有验收标准无法证明迁移成功，没有回滚方案无法兜底。"},
        {"lesson": 5, "comp": "KP-PERF-03", "stem": "一份合格的迁移报告应包含？",
         "options": ["只写结论", "环境、步骤、数据对比与结论", "只有截图", "只写风险"], "answer": 1,
         "explain": "可复核是迁移报告的核心：别人照着能复现。"},
    ],
    "K-C10": [
        {"lesson": 2, "comp": "KP-DB-04", "stem": "做高可用演练的首要目的是？",
         "options": ["截图表功", "验证切换与恢复真的可用", "省磁盘", "提升 TPS"], "answer": 1,
         "explain": "演练是为了发现预案中的缺口，而不是走流程。"},
        {"lesson": 5, "comp": "KP-DB-04", "stem": "演练报告里最关键的部分是？",
         "options": ["漂亮的封面", "问题清单、改进项与责任人", "目录结构", "字数"], "answer": 1,
         "explain": "没有改进项和责任人，演练不会带来任何改变。"},
    ],
    "K-C11": [
        {"lesson": 2, "comp": "KP-HW-02", "stem": "BMC 的核心价值是？",
         "options": ["跑业务程序", "带外管理，系统未启动也能操作", "存储数据", "做防火墙"], "answer": 1,
         "explain": "BMC 独立于业务系统，可在开机前做开关机、装系统、看硬件状态。"},
        {"lesson": 5, "comp": "KP-HW-03", "stem": "RAID1 的特点是？",
         "options": ["条带化提速", "镜像冗余，坏一块盘仍可用", "校验盘容错", "只做备份"], "answer": 1,
         "explain": "RAID1 写两份，容量减半但单盘故障不影响业务。"},
    ],
    "K-C12": [
        {"lesson": 2, "comp": "KP-HW-04", "stem": "边缘设备初始化第一件事通常是？",
         "options": ["装业务软件", "确认网络与远程接入通道", "刷机", "换硬盘"], "answer": 1,
         "explain": "边缘设备在远端，先把远程通道打通，后续才有可运维性。"},
        {"lesson": 5, "comp": "KP-HW-04", "stem": "批量升级最应该避免的是？",
         "options": ["分批灰度", "一次性全量升级且无回滚", "先小范围验证", "保留旧镜像"], "answer": 1,
         "explain": "一次全量升级一旦失败，远端设备可能全部失联。"},
    ],
    "K-C13": [
        {"lesson": 2, "comp": "KP-AI-03", "stem": "RAG 主要解决大模型的什么问题？",
         "options": ["推理速度", "答案缺乏依据与时效", "显存不足", "模型太大"], "answer": 1,
         "explain": "检索增强让答案有外部依据，可溯源、可更新。"},
        {"lesson": 5, "comp": "KP-AI-03", "stem": "Agent 与普通问答的关键区别是？",
         "options": ["回答更长", "能选择并调用外部工具完成多步任务", "不需要模型", "只能聊天"], "answer": 1,
         "explain": "Agent 通过工具调用与循环规划，把任务拆成多步执行。"},
    ],
}

# 知识圈（知识星球式社区）：任何登录用户都能建自己的话题
COMMUNITY = [
    {
        "owner": "teacher01", "title": "鲲鹏迁移实战答疑", "emoji": "🔄",
        "competency": "KP-MIG-02", "tags": "迁移,DevKit,答疑",
        "desc": "迁移过程中遇到的编译、依赖、字节序问题都可以在这里问，我会挑典型问题整理成帖。",
        "posts": [
            {"author": "teacher01",
             "content": "提问模板：1）什么应用/语言；2）报错原文；3）已试过什么。\n"
                        "按这三条写，我基本能一次给出定位方向。", "comments": [
                 {"author": "student01", "content": "收到，下次按模板发。"}]},
            {"author": "student01",
             "content": "编译时报 incompatible implicit declaration，查了是用了 x86 的内联汇编。"
                        "想确认一下：这类代码是不是必须重写成通用实现？",
             "comments": [
                 {"author": "teacher01",
                  "content": "优先找官方或开源替代实现；实在没有，用 C 内建函数 + 条件编译保住 x86 分支。"},
                 {"author": "student02", "content": "同遇到，按老师说的加了 #ifdef 就好了。"}]},
        ],
    },
    {
        "owner": "student01", "title": "openGauss 调优笔记", "emoji": "🗄️",
        "competency": "KP-DB-05", "tags": "openGauss,SQL,执行计划",
        "desc": "记录我做慢 SQL 治理时踩过的坑，欢迎补充。",
        "posts": [
            {"author": "student01",
             "content": "坑 1：以为加了索引就会走。实际是统计信息太旧，ANALYZE 之后计划才变。\n"
                        "坑 2：联合索引只用了第二列，最左前缀没命中。", "comments": [
                 {"author": "teacher02", "content": "很好，补充一条：隐式类型转换也会让索引失效。"}]},
        ],
    },
    {
        "owner": "teacher02", "title": "大模型应用踩坑录", "emoji": "🤖",
        "competency": "KP-AI-03", "tags": "RAG,Prompt,评测",
        "desc": "Prompt、RAG、Agent 落地中的真实问题与解决思路。",
        "posts": [
            {"author": "teacher02",
             "content": "RAG 效果不好，八成不是模型问题：先看切分粒度，再看召回，最后才怀疑生成。\n"
                        "评估要有一份 50 条的人工标注集，否则调参全靠感觉。", "comments": []},
        ],
    },
    {
        "owner": "teacher01", "title": "鲲鹏迁移高频坑位合集（CSDN 整理）", "emoji": "🧰",
        "competency": "KP-MIG-02", "tags": "迁移,踩坑,CSDN,glibc",
        "desc": "把 CSDN 上问得最多的迁移问题整理成帖，欢迎补充你踩过的坑。",
        "posts": [
            {"author": "student01",
             "content": "迁移后进程启动报 GLIBC_2.28 not found，CentOS 7 上怎么处理？",
             "comments": [
                 {"author": "teacher01",
                  "content": "两条路：迁到 openEuler/新系统，或在目标机编译兼容的 glibc。先把依赖清单拉出来再动手。"},
                 {"author": "student02", "content": "我们最后是整机迁到 openEuler 解决的。"}]},
            {"author": "teacher02",
             "content": "经验：x86 迁 ARM，先把纯 Python 依赖和带 C 扩展的包分开处理，前者通常直接可用，后者重点看编译选项。",
             "comments": []},
        ],
    },
    {
        "owner": "student02", "title": "openGauss 慢 SQL 调优实战（CSDN 常见案例）", "emoji": "🐢",
        "competency": "KP-DB-05", "tags": "openGauss,SQL,执行计划,索引",
        "desc": "照着 CSDN 案例练手后整理的笔记：先看执行计划，再谈加索引。",
        "posts": [
            {"author": "student02",
             "content": "案例：一条 join 查询 3 秒，EXPLAIN 发现全表扫描；补了联合索引 (a,b) 后降到 200ms。注意最左前缀。",
             "comments": [
                 {"author": "teacher02",
                  "content": "补充：统计信息过期也会让优化器选错计划，定期 ANALYZE。"}]},
        ],
    },
    {
        "owner": "teacher02", "title": "昇腾 CANN 环境配置避坑指南", "emoji": "⚙️",
        "competency": "KP-AI-02", "tags": "昇腾,CANN,驱动,版本匹配",
        "desc": "驱动、固件、CANN、torch_npu 的版本关系，装之前先看这张表。",
        "posts": [
            {"author": "teacher02",
             "content": "驱动/固件/CANN 三者版本必须匹配，torch_npu 要和 torch 版本对应。装之前先查官方兼容矩阵。",
             "comments": [
                 {"author": "student01",
                  "content": "我遇到过驱动装了但 npu-smi 看不到卡，最后发现是固件没升级。"}]},
        ],
    },
    {
        "owner": "teacher01", "title": "openEuler 替代 CentOS 迁移清单", "emoji": "📋",
        "competency": "KP-SYS-02", "tags": "openEuler,CentOS,迁移,运维",
        "desc": "从 CSDN 高频问题里提炼的检查项，迁移前逐条过一遍。",
        "posts": [
            {"author": "teacher01",
             "content": "清单：包管理换 dnf；firewalld 默认开启；SELinux 策略；systemd 服务名；cron 时区。先跑兼容性扫描再切。",
             "comments": [
                 {"author": "student02", "content": "还有 ntp/chrony 的配置，时间不同步会影响集群。"}]},
        ],
    },
    {
        "owner": "teacher02", "title": "服务器 BMC 固件升级翻车记录", "emoji": "🖥️",
        "competency": "KP-HW-02", "tags": "BMC,固件,硬件,排障",
        "desc": "升级固件把机器搞挂过一次，记录一下流程和回滚。",
        "posts": [
            {"author": "teacher02",
             "content": "教训：升级前先导出配置、确认电源冗余、准备回滚包；升级中不要断电。我们那次是升级到一半网络抖了。",
             "comments": [
                 {"author": "teacher01", "content": "对，BMC 升级最好走带外，别在业务高峰期做。"}]},
        ],
    },
]
# 积分商城（积分可以兑换的权益）
REWARDS = [
    ("ARCHIVE", "能力档案精致模板", "解锁更正式的求职档案排版", 50, "perk"),
    ("GROUP", "创建专属学习小组", "在知识圈建一个只属于你们班的小组", 100, "social"),
    ("PIN", "帖子置顶券", "让一条帖子在话题内置顶 7 天", 150, "social"),
    ("MOCK", "模拟面试材料包", "岗位常见问题与自我介绍模板", 300, "career"),
]

# 项目实战：综合多个能力项，交付物审核通过后生成项目证据
PROJECTS = [
    {
        "code": "P-01", "title": "鲲鹏迁移交付实战", "difficulty": "实战", "hours": 24,
        "team": "个人", "emoji": "🔄", "tags": "迁移,交付,验收",
        "subtitle": "从评估到验收，完整走一遍迁移交付",
        "scenario": "某业务系统要迁到鲲鹏服务器：你需要完成依赖评估、迁移实施、验收与回滚方案，"
                    "并形成一套能交给客户的材料。项目综合迁移、性能与交付表达能力。",
        "tasks": [
            ("迁移评估与依赖清单", "扫描应用依赖，输出兼容性结论与改造清单", "提交评估表链接或报告"),
            ("迁移实施与问题记录", "完成代码/依赖适配，把踩坑与解决过程记录下来", "提交实施记录"),
            ("验收与回滚方案", "给出验收指标与回滚步骤，说明风险", "提交验收文档"),
        ],
        "comps": [("KP-MIG-01", 30), ("KP-MIG-02", 35), ("KP-PERF-03", 20), ("KP-SYS-01", 10)],
    },
    {
        "code": "P-02", "title": "openGauss 高可用演练", "difficulty": "进阶", "hours": 16,
        "team": "个人", "emoji": "🗄️", "tags": "高可用,主备,演练",
        "subtitle": "设计一次主备切换，并把演练讲清楚",
        "scenario": "为教学系统设计 openGauss 主备方案，完成一次真实切换演练，"
                    "输出复盘报告，证明系统在故障下仍可用。",
        "tasks": [
            ("架构与切换方案", "画出主备架构，写清切换触发条件与步骤", "提交方案文档"),
            ("主备切换演练", "实际执行一次切换，记录耗时与数据一致性", "提交演练记录"),
            ("演练复盘报告", "总结问题、改进项与责任人", "提交复盘报告"),
        ],
        "comps": [("KP-DB-04", 40), ("KP-DB-02", 20), ("KP-PERF-03", 10)],
    },
    {
        "code": "P-03", "title": "云原生部署交付实战", "difficulty": "实战", "hours": 18,
        "team": "个人", "emoji": "☸️", "tags": "K8s,交付,发布,回滚",
        "subtitle": "把一个服务部署上 K8s，并能回滚",
        "scenario": "为教学平台做一次容器化交付：镜像、部署、灰度、回滚，并留下可复现的交付文档。",
        "tasks": [
            ("容器化与镜像", "写 Dockerfile，构建可运行镜像", "提交镜像与构建说明"),
            ("部署与发布", "用 Deployment + Service 上线，做一次灰度", "提交发布记录"),
            ("回滚与交付文档", "演示一次回滚，写清交付步骤", "提交交付文档"),
        ],
        "comps": [("KP-CLOUD-02", 35), ("KP-SYS-03", 20), ("KP-PERF-03", 10)],
    },
    {
        "code": "P-04", "title": "数据看板与指标项目", "difficulty": "进阶", "hours": 14,
        "team": "个人", "emoji": "📊", "tags": "数仓,指标,看板",
        "subtitle": "把业务问题变成一个可解释的看板",
        "scenario": "围绕订单业务设计 3 个核心指标，完成建模、口径说明和看板展示。",
        "tasks": [
            ("指标与口径设计", "定义指标、分子分母和数据来源", "提交指标文档"),
            ("建模与数据准备", "设计表结构并准备样例数据", "提交模型与数据说明"),
            ("看板与解读", "做一页看板，并解释每个数字", "提交看板与解读"),
        ],
        "comps": [("KP-DB-01", 30), ("KP-SW-01", 20), ("KP-PERF-03", 10)],
    },
    {
        "code": "P-05", "title": "openGauss 性能调优实战", "difficulty": "实战", "hours": 12,
        "team": "个人", "emoji": "🚀", "tags": "SQL,索引,执行计划",
        "subtitle": "把一条 3 秒的 SQL 优化到 200ms",
        "scenario": "线上报表查询变慢，需要定位瓶颈、设计索引并给出可复现的优化前后对比。",
        "tasks": [
            ("执行计划分析", "用 EXPLAIN 找出全表扫描与高代价算子", "提交执行计划与结论"),
            ("索引与改写", "设计索引或改写 SQL，并说明取舍", "提交优化方案"),
            ("压测对比", "给出优化前后耗时对比与风险", "提交对比报告"),
        ],
        "comps": [("KP-DB-05", 30), ("KP-PERF-01", 20), ("KP-DB-01", 10)],
    },
    {
        "code": "P-06", "title": "RAG 企业知识库实战", "difficulty": "实战", "hours": 16,
        "team": "个人", "emoji": "🧠", "tags": "RAG,向量检索,评测",
        "subtitle": "让模型回答有依据，并能评测",
        "scenario": "把一份企业文档做成问答知识库：切分、召回、生成、评测，形成可解释的链路。",
        "tasks": [
            ("文档切分与召回", "设计切分策略并验证召回效果", "提交切分与召回记录"),
            ("生成与引用", "让回答带出处，减少幻觉", "提交示例与说明"),
            ("评测集与结论", "构造 20 条评测并给出结论", "提交评测报告"),
        ],
        "comps": [("KP-AI-03", 35), ("KP-AI-01", 20), ("KP-SW-02", 10)],
    },


]

# 代码沙盒任务：浏览器内执行，提交通过后计入能力证据
SANDBOX_TASKS = [
    {"id": "SB-1", "title": "统计字符出现次数", "lang": "js", "level": "入门",
     "comp": "KP-SW-01", "course": "K-C6",
     "desc": "实现 countChars(s)，返回每个字符出现次数。字符串可能为空。",
     "starter": "function countChars(s) {\n  // 返回对象，例如 'aab' -> {a:2,b:1}\n}\n",
     "fn": "countChars",
     "tests": [{"args": ["aab"], "expect": {"a": 2, "b": 1}},
               {"args": [""], "expect": {}},
               {"args": ["aba"], "expect": {"a": 2, "b": 1}}],
     "solution": "function countChars(s) {\n  const m = {};\n  for (const c of s) m[c] = (m[c] || 0) + 1;\n  return m;\n}",
     "explain": "遍历字符串，用对象累计每个字符；空字符串自然返回空对象。"},
    {"id": "SB-2", "title": "数组去重并保持顺序", "lang": "js", "level": "入门",
     "comp": "KP-SW-01", "course": "K-C9",
     "desc": "实现 dedupe(arr)，去掉重复元素并保持首次出现顺序。",
     "starter": "function dedupe(arr) {\n  // 返回新数组\n}\n",
     "fn": "dedupe",
     "tests": [{"args": [[1, 2, 2, 3, 1]], "expect": [1, 2, 3]},
               {"args": [[]], "expect": []},
               {"args": [["a", "b", "a"]], "expect": ["a", "b"]}],
     "solution": "function dedupe(arr) {\n  const seen = new Set();\n  const out = [];\n  for (const x of arr) {\n    if (!seen.has(x)) { seen.add(x); out.push(x); }\n  }\n  return out;\n}",
     "explain": "用 Set 记录出现过的值，再按原顺序收集，复杂度 O(n)。"},
    {"id": "SB-4", "title": "统计字符（Python）", "lang": "python", "level": "入门",
     "comp": "KP-SW-01", "course": "K-C6",
     "desc": "读入一行字符串，按字符首次出现顺序输出 c:count，用空格分隔；空输入输出空行。",
     "starter": "import sys\ns = sys.stdin.readline().rstrip(\"\\n\")\n# 在这里实现\n",
     "fn": None,
     "tests": [{"stdin": "aab\n", "expect": "a:2 b:1"},
               {"stdin": "\n", "expect": ""},
               {"stdin": "aba\n", "expect": "a:2 b:1"}],
     "solution": "import sys\ns = sys.stdin.readline().rstrip(\"\\n\")\nseen = []\ncounts = {}\nfor c in s:\n    if c not in counts:\n        seen.append(c)\n    counts[c] = counts.get(c, 0) + 1\nprint(\" \".join(f\"{c}:{counts[c]}\" for c in seen))",
     "explain": "用 dict 计数、list 记录首次出现顺序，最后按顺序拼接输出。"},
    {"id": "SB-3", "title": "合并区间", "lang": "js", "level": "进阶",
     "comp": "KP-PERF-01", "course": "K-C7",
     "desc": "实现 merge(intervals)，合并所有重叠区间，返回按起点排序的结果。",
     "starter": "function merge(intervals) {\n  // intervals: [[1,3],[2,6],[8,10]] -> [[1,6],[8,10]]\n}\n",
     "fn": "merge",
     "tests": [{"args": [[[1, 3], [2, 6], [8, 10]]], "expect": [[1, 6], [8, 10]]},
               {"args": [[[1, 4], [4, 5]]], "expect": [[1, 5]]},
               {"args": [[]], "expect": []}],
     "solution": "function merge(intervals) {\n  if (!intervals.length) return [];\n  const a = intervals.slice().sort((x, y) => x[0] - y[0]);\n  const out = [a[0].slice()];\n  for (const [s, e] of a.slice(1)) {\n    const last = out[out.length - 1];\n    if (s <= last[1]) last[1] = Math.max(last[1], e);\n    else out.push([s, e]);\n  }\n  return out;\n}",
     "explain": "先按起点排序，再逐个合并：与上一个区间重叠就扩右端点，否则开新区间。"},

    {"id": "SB-5", "title": "单词计数（Python）", "lang": "python", "level": "入门",
     "comp": "KP-SW-01", "course": "K-C9",
     "desc": "读入一行英文，按首次出现顺序输出 word:count，用空格分隔。",
     "starter": "import sys\ns = sys.stdin.readline().strip()\n# 在这里实现\n",
     "fn": None,
     "tests": [{"stdin": "hello world hello\n", "expect": "hello:2 world:1"},
               {"stdin": "\n", "expect": ""},
               {"stdin": "a b a c b\n", "expect": "a:2 b:2 c:1"}],
     "solution": 'import sys\ns = sys.stdin.readline().strip()\nseen = []\nc = {}\nfor w in s.split():\n    if w not in c:\n        seen.append(w)\n    c[w] = c.get(w, 0) + 1\nprint(" ".join(f"{w}:{c[w]}" for w in seen))', "explain": "按空白切分，用 dict 计数并用 list 记录顺序。"},
    {"id": "SB-6", "title": "最长无重复子串", "lang": "js", "level": "进阶",
     "comp": "KP-PERF-01", "course": "K-C7",
     "desc": "实现 lengthOfLongestSubstring(s)：返回不含重复字符的最长子串长度。",
     "starter": "function lengthOfLongestSubstring(s) {\n  // 返回长度\n}\n",
     "fn": "lengthOfLongestSubstring",
     "tests": [{"args": ["abcabcbb"], "expect": 3},
               {"args": [""], "expect": 0},
               {"args": ["bbbbb"], "expect": 1}],
     "solution": "function lengthOfLongestSubstring(s) {\n  const m = new Map();\n  let l = 0, best = 0;\n  for (let r = 0; r < s.length; r++) {\n    if (m.has(s[r])) l = Math.max(l, m.get(s[r]) + 1);\n    m.set(s[r], r);\n    best = Math.max(best, r - l + 1);\n  }\n  return best;\n}",
     "explain": "滑动窗口：右指针扩展，遇到重复就把左指针跳到重复字符之后。"},
]

# 演示账号的起点与学科画像
PROFILE_DEMO = {
    "student01": ("beginner", "软件", "AI"),
    "student02": ("foundation", "软件", "系统云"),
    "teacher01": ("experienced", "软件", ""),
    "teacher02": ("experienced", "软件", "AI"),
}

# 里程碑：code, title, level, emoji, cert_hint, description, [(能力, 阈值)]
MILESTONES = [
    ("M1", "openEuler 运维入门", "入门", "🐧", "鲲鹏/openEuler 生态入门",
     "能独立完成 openEuler 安装、初始化与基础服务托管，具备入门级运维能力。",
     [("KP-SYS-01", 70), ("KP-SYS-02", 70), ("KP-SYS-03", 60)]),
    ("M2", "openGauss 数据库工程师", "熟练", "🗄️", "openGauss / GaussDB 方向",
     "能部署 openGauss、写高效 SQL，并完成事务排查与备份恢复。",
     [("KP-DB-01", 50), ("KP-DB-02", 60), ("KP-DB-03", 60), ("KP-DB-04", 60)]),
    ("M3", "鲲鹏迁移工程师", "熟练", "🔄", "鲲鹏应用迁移方向",
     "能独立完成从 x86 到鲲鹏的迁移评估、适配与验证交付。",
     [("KP-MIG-01", 70), ("KP-MIG-02", 70), ("KP-MIG-03", 60), ("KP-SYS-01", 60)]),
    ("M4", "鲲鹏性能调优专家", "专家", "⚡", "鲲鹏性能调优方向",
     "能建立基线、定位热点并交付可复现的调优结果。",
     [("KP-PERF-01", 70), ("KP-PERF-02", 75), ("KP-SYS-04", 45), ("KP-MIG-02", 70)]),
    ("M5", "硬件运维入门", "入门", "🔧", "鲲鹏服务器硬件方向",
     "能看懂整机配置、用 BMC 开局与巡检、定位并替换常见故障部件。",
     [("KP-HW-01", 60), ("KP-HW-02", 60), ("KP-HW-03", 50)]),
    ("M6", "AI 应用工程师", "熟练", "🤖", "大模型应用方向",
     "能把大模型接进业务：写稳定 Prompt、搭 RAG、编排 Agent，并做基础评测。",
     [("KP-AI-01", 60), ("KP-AI-03", 60), ("KP-SW-02", 50)]),
    ("M7", "云原生工程师", "熟练", "☁️", "云与容器方向",
     "能容器化交付、用 K8s 部署与回滚，并处理常见服务与发布问题。",
     [("KP-CLOUD-01", 60), ("KP-CLOUD-02", 60), ("KP-SYS-03", 50)]),
    ("M8", "数据平台工程师", "熟练", "🏛️", "数据仓库方向",
     "能设计数仓模型、搭离线管道，并把指标口径讲清楚。",
     [("KP-DB-01", 70), ("KP-DB-05", 60), ("KP-SW-01", 50)]),
]

# 岗位：title, company, city, smin, smax, edu, exp, tags, desc, hr, requirements[(能力, 阈值)]
JOBS = [
    ("鲲鹏迁移工程师", "深圳市鹏芯计算科技有限公司", "深圳", 18, 30, "本科", "1-3 年",
     "鲲鹏,迁移,DevKit,Linux",
     "负责政企客户应用从 x86 迁移到鲲鹏，完成评估、适配、验证与交付。",
     "赵敏", [("KP-MIG-01", 70), ("KP-MIG-02", 70), ("KP-MIG-03", 60), ("KP-SYS-01", 60)]),
    ("openEuler 系统运维工程师", "广州云栈信息技术有限公司", "广州", 12, 20, "大专", "应届",
     "openEuler,Linux,运维,网络",
     "负责 openEuler 服务器开局、日常巡检、服务托管与故障处理。",
     "周涛", [("KP-SYS-02", 70), ("KP-SYS-03", 60), ("KP-SYS-04", 50)]),
    ("openGauss 数据库工程师", "西安云数科技有限公司", "西安", 15, 26, "本科", "应届",
     "openGauss,SQL,备份,高可用",
     "负责 openGauss 部署、SQL 优化、备份恢复与主备运维。",
     "赵敏", [("KP-DB-01", 50), ("KP-DB-02", 60), ("KP-DB-03", 60)]),
    ("云原生平台工程师", "北京鲲鹏创新中心", "北京", 16, 28, "本科", "1-3 年",
     "K8s,Docker,openEuler,鲲鹏",
     "负责鲲鹏平台上的容器化改造与云原生基础设施运维。",
     "周涛", [("KP-CLOUD-01", 40), ("KP-SYS-03", 50)]),
    ("昇腾推理部署工程师", "杭州智算科技有限公司", "杭州", 20, 35, "本科", "1-3 年",
     "昇腾,CANN,推理,容器",
     "负责模型在昇腾平台的转换、推理服务部署与性能调优。",
     "赵敏", [("KP-AI-01", 60), ("KP-AI-02", 50)]),
    ("性能调优工程师", "上海鹏云软件有限公司", "上海", 18, 32, "本科", "3-5 年",
     "perf,火焰图,NUMA,性能",
     "负责核心业务在鲲鹏平台的性能分析、热点定位与调优交付。",
     "周涛", [("KP-PERF-01", 70), ("KP-PERF-02", 60)]),
    ("硬件运维工程师", "深圳市鹏芯计算科技有限公司", "深圳", 12, 20, "大专", "应届",
     "BMC,服务器硬件,固件,RAID",
     "负责鲲鹏服务器硬件巡检、BMC 开局、固件升级与故障部件替换。",
     "赵敏", [("KP-HW-01", 60), ("KP-HW-02", 60), ("KP-HW-03", 50)]),
    ("边缘计算交付工程师", "广州云栈信息技术有限公司", "广州", 14, 22, "本科", "1-3 年",
     "边缘计算,远程运维,交付,openEuler",
     "负责边缘设备初始化、批量升级与现场交付验收。",
     "周涛", [("KP-HW-04", 60), ("KP-SYS-03", 50)]),
    ("AI 应用开发工程师", "杭州智算科技有限公司", "杭州", 18, 32, "本科", "应届",
     "大模型,RAG,Agent,Python",
     "负责把大模型能力接入业务系统，做 RAG 与 Agent 应用并持续评测。",
     "赵敏", [("KP-AI-01", 60), ("KP-AI-03", 60), ("KP-SW-02", 50)]),
    ("容器平台工程师", "广州云栈信息技术有限公司", "广州", 15, 26, "本科", "1-3 年",
     "K8s,容器,CI/CD,Linux",
     "负责容器平台建设与维护：镜像、部署、发布与线上排障。",
     "周涛", [("KP-CLOUD-02", 60), ("KP-CLOUD-01", 50), ("KP-SYS-03", 50)]),
    ("数据平台工程师", "深圳数联科技有限公司", "深圳", 16, 28, "本科", "1-3 年",
     "数仓,SQL,ETL,指标",
     "负责数据仓库建模、离线管道与指标体系，支撑业务看板。",
     "周涛", [("KP-DB-01", 60), ("KP-DB-05", 50), ("KP-SW-01", 40)]),
    ("边缘 AI 工程师", "东莞智造科技有限公司", "东莞", 18, 30, "本科", "应届",
     "边缘计算,昇腾,模型部署,远程运维",
     "负责边缘设备上的 AI 模型部署、远程升级与效果评估。",
     "赵敏", [("KP-AI-02", 60), ("KP-HW-04", 50), ("KP-AI-01", 40)]),

    ("云平台运维工程师", "广州云栈信息技术有限公司", "广州", 12, 20, "本科", "1-3 年",
     "openEuler,容器,监控,Ansible", "负责云平台日常运维、监控告警与自动化脚本。",
     "周涛", [("KP-SYS-03", 45), ("KP-CLOUD-01", 45), ("KP-PERF-03", 30)]),
    ("测试开发工程师", "深圳数联科技有限公司", "深圳", 14, 22, "本科", "应届",
     "Python,自动化测试,接口,CI", "负责接口与端到端自动化测试，维护 CI 流水线。",
     "周涛", [("KP-SW-01", 50), ("KP-PERF-03", 35), ("KP-SW-02", 35)]),
    ("嵌入式软件工程师", "东莞智造科技有限公司", "东莞", 16, 26, "本科", "1-3 年",
     "C,Linux,驱动,ARM", "负责边缘设备上的驱动开发与系统调试。",
     "赵敏", [("KP-HW-04", 45), ("KP-SYS-01", 35), ("KP-HW-02", 25)]),
    ("算法工程师（推荐）", "杭州智算科技有限公司", "杭州", 22, 38, "硕士", "应届",
     "Python,推荐,特征工程,评测", "负责推荐算法迭代与离线评测。",
     "赵敏", [("KP-AI-01", 55), ("KP-AI-02", 35), ("KP-SW-02", 30)]),
    ("数据开发工程师", "上海数启信息技术有限公司", "上海", 15, 25, "本科", "1-3 年",
     "SQL,数仓,ETL,调度", "负责数据仓库开发、任务调度与数据质量。",
     "刘洋", [("KP-DB-01", 55), ("KP-DB-05", 40), ("KP-SW-01", 30)]),
    ("解决方案工程师", "北京鲲云科技有限公司", "北京", 14, 24, "本科", "1-3 年",
     "方案,售前,迁移,沟通", "面向客户输出迁移与算力方案，支撑售前与交付。",
     "刘洋", [("KP-MIG-01", 40), ("KP-MIG-03", 35), ("KP-SW-02", 30)]),
    ("交付工程师", "南京云基科技有限公司", "南京", 12, 20, "本科", "应届",
     "Linux,数据库,部署,沟通", "负责项目交付、部署实施与客户培训。",
     "周涛", [("KP-SYS-02", 40), ("KP-DB-02", 30), ("KP-MIG-02", 25)]),
    ("SRE 工程师", "成都云脉科技有限公司", "成都", 18, 30, "本科", "1-3 年",
     "Linux,K8s,监控,故障处理", "负责服务稳定性、容量与故障应急。",
     "刘洋", [("KP-CLOUD-02", 50), ("KP-SYS-03", 45), ("KP-PERF-03", 35)]),
    ("AI 产品经理", "武汉智联科技有限公司", "武汉", 16, 28, "本科", "1-3 年",
     "AI,RAG,需求分析,评测", "负责 AI 应用需求定义、效果评测与迭代。",
     "赵敏", [("KP-AI-01", 45), ("KP-AI-03", 45), ("KP-SW-02", 30)]),
    ("后端开发工程师", "苏州云栈科技有限公司", "苏州", 15, 26, "本科", "应届",
     "Java,Spring,MySQL,Redis", "负责业务服务开发与接口性能优化。",
     "周涛", [("KP-SW-02", 50), ("KP-DB-02", 40), ("KP-PERF-03", 30)]),
    ("前端开发工程师", "西安云创科技有限公司", "西安", 13, 22, "本科", "应届",
     "JavaScript,Vue,性能,工程化", "负责 Web 前端开发与性能优化。",
     "刘洋", [("KP-SW-02", 45), ("KP-SW-01", 35), ("KP-PERF-01", 25)]),
    ("数据库运维工程师", "合肥数安科技有限公司", "合肥", 12, 20, "本科", "1-3 年",
     "openGauss,备份,高可用,SQL", "负责数据库日常运维、备份恢复与高可用演练。",
     "周涛", [("KP-DB-02", 45), ("KP-DB-04", 45), ("KP-DB-05", 30)]),
]

USERS = [
    ("admin", "Admin@2026", "平台管理员", "admin", "鲲鹏创新人才培养基地", "-", "-"),
    ("teacher01", "Teacher@2026", "王建国", "teacher", "鲲鹏创新人才培养基地", "系统与迁移", "认证讲师"),
    ("teacher02", "Teacher@2026", "陈静", "teacher", "鲲鹏创新人才培养基地", "数据库与 AI", "认证讲师"),
    ("student01", "Student@2026", "张明", "student", "深圳职业技术大学", "计算机应用技术", "大二"),
    ("student02", "Student@2026", "李雨桐", "student", "广东工业大学", "软件工程", "大三"),
    ("hr01", "Hr@2026", "赵敏", "hr", "鹏芯计算 · 招聘", "HR", "招聘负责人"),
]

# 学习资源：挂在能力项下。provider / kind / title / url / level / note
# kind: syntax 语法速查 · doc 官方文档 · repo 开源仓库 · course 体系课程 · blog 社区实践
RESOURCES = {
    "KP-SYS-01": [
        ("鲲鹏社区", "doc", "鲲鹏社区 · 开发者入口", "https://www.hikunpeng.com/cn", "入门",
         "生态、工具与案例的统一入口"),
        ("openEuler", "doc", "openEuler 文档中心", "https://docs.openeuler.org/zh/", "入门",
         "系统安装、工具链与迁移指南"),
        ("GitHub", "repo", "openEuler 镜像仓库", "https://github.com/openeuler-mirror", "进阶",
         "源码、issue 与版本发布"),
    ],
    "KP-SYS-02": [
        ("openEuler", "doc", "openEuler 安装与系统管理", "https://docs.openeuler.org/zh/", "入门",
         "按版本查安装与基础运维"),
        ("华为人才在线", "course", "华为人才培养 · ICT 学院", "https://e.huawei.com/cn/talent/", "入门",
         "体系化课程与认证路径"),
        ("CSDN", "blog", "openEuler 实践笔记（搜索）", "https://so.csdn.net/so/search?q=openEuler", "进阶",
         "社区踩坑记录，注意甄别版本"),
    ],
    "KP-SYS-03": [
        ("openEuler", "doc", "systemd 与网络配置", "https://docs.openeuler.org/zh/", "进阶",
         "服务托管、防火墙与网卡配置"),
        ("MDN", "doc", "HTTP 基础", "https://developer.mozilla.org/zh-CN/docs/Web/HTTP", "入门",
         "发布服务前先理解协议与状态码"),
        ("CSDN", "blog", "Nginx 反代实践（搜索）", "https://so.csdn.net/so/search?q=Nginx%20%E5%8F%8D%E5%90%91%E4%BB%A3%E7%90%86", "进阶",
         "配置模板与排错思路"),
    ],
    "KP-SYS-04": [
        ("openEuler", "doc", "性能观测工具", "https://docs.openeuler.org/zh/", "进阶",
         "top/vmstat/iostat 的官方说明"),
        ("CSDN", "blog", "高负载排查（搜索）", "https://so.csdn.net/so/search?q=Linux%20%E9%AB%98%E8%B4%9F%E8%BD%BD%E6%8E%92%E6%9F%A5", "进阶",
         "真实案例与排查顺序"),
    ],
    "KP-DB-01": [
        ("W3School", "syntax", "SQL 教程 · 语法速查", "https://www.w3school.com.cn/sql/index.asp", "入门",
         "SELECT/JOIN/索引语法边查边写"),
        ("openGauss", "doc", "SQL 参考手册", "https://docs.opengauss.org/zh/", "入门",
         "以官方语法为准"),
        ("MDN", "doc", "Web 数据与接口", "https://developer.mozilla.org/zh-CN/docs/Learn", "入门",
         "理解前后端数据交换"),
    ],
    "KP-DB-02": [
        ("openGauss", "doc", "安装与对象管理", "https://docs.opengauss.org/zh/", "入门",
         "部署参数、库表视图与权限"),
        ("Gitee", "repo", "openGauss 仓库", "https://gitee.com/opengauss", "进阶",
         "源码与社区版本"),
    ],
    "KP-DB-03": [
        ("openGauss", "doc", "事务与并发控制", "https://docs.opengauss.org/zh/", "进阶",
         "MVCC、隔离级别与锁"),
        ("CSDN", "blog", "MVCC 原理（搜索）", "https://so.csdn.net/so/search?q=openGauss%20MVCC", "进阶",
         "图文解释，配合实验看"),
        ("GitHub", "repo", "openGauss 镜像仓库", "https://github.com/opengauss-mirror", "进阶",
         "issue 里常有并发问题讨论"),
    ],
    "KP-DB-04": [
        ("openGauss", "doc", "备份恢复与高可用", "https://docs.opengauss.org/zh/", "进阶",
         "物理/逻辑备份、PITR、主备"),
        ("Gitee", "repo", "openGauss 高可用脚本", "https://gitee.com/opengauss", "进阶",
         "演练脚本与部署模板"),
    ],
    "KP-DB-05": [
        ("openGauss", "doc", "性能调优指南", "https://docs.opengauss.org/zh/", "高级",
         "执行计划、参数与并行"),
        ("CSDN", "blog", "执行计划分析（搜索）", "https://so.csdn.net/so/search?q=openGauss%20%E6%89%A7%E8%A1%8C%E8%AE%A1%E5%88%92", "高级",
         "结合慢 SQL 一起看"),
    ],
    "KP-MIG-01": [
        ("鲲鹏社区", "doc", "DevKit 迁移工具", "https://www.hikunpeng.com/cn/developer/devkit", "入门",
         "依赖扫描与兼容性报告"),
        ("华为人才在线", "course", "鲲鹏方向体系课程", "https://e.huawei.com/cn/talent/", "入门",
         "按认证方向补齐知识面"),
        ("CSDN", "blog", "迁移评估实践（搜索）", "https://so.csdn.net/so/search?q=%E9%B2%B2%E9%B9%8F%20%E8%BF%81%E7%A7%BB", "进阶",
         "真实迁移记录"),
    ],
    "KP-MIG-02": [
        ("鲲鹏社区", "doc", "DevKit 代码迁移", "https://www.hikunpeng.com/cn/developer/devkit", "进阶",
         "编译适配与常见问题"),
        ("GitHub", "repo", "openEuler 源码", "https://github.com/openeuler-mirror", "进阶",
         "遇到依赖缺失时查上游"),
    ],
    "KP-MIG-03": [
        ("鲲鹏社区", "doc", "迁移案例与最佳实践", "https://www.hikunpeng.com/cn", "进阶",
         "看别人怎么验收"),
        ("华为人才在线", "course", "迁移方向课程", "https://e.huawei.com/cn/talent/", "进阶",
         "体系化补迁移方法论"),
    ],
    "KP-PERF-01": [
        ("鲲鹏社区", "doc", "性能分析工具", "https://www.hikunpeng.com/cn/developer/devkit", "进阶",
         "建基线与压测"),
        ("CSDN", "blog", "压测方案设计（搜索）", "https://so.csdn.net/so/search?q=%E5%8E%8B%E6%B5%8B%20%E5%9F%BA%E7%BA%BF%20%E6%8C%87%E6%A0%87", "进阶",
         "指标选取与场景设计"),
    ],
    "KP-PERF-02": [
        ("鲲鹏社区", "doc", "热点定位与火焰图", "https://www.hikunpeng.com/cn/developer/devkit", "高级",
         "采样、调用栈与优化验证"),
        ("openEuler", "doc", "perf 使用说明", "https://docs.openeuler.org/zh/", "高级",
         "perf record/report 参数"),
        ("CSDN", "blog", "火焰图实战（搜索）", "https://so.csdn.net/so/search?q=perf%20%E7%81%AB%E7%84%B0%E5%9B%BE", "高级",
         "读图方法与常见误区"),
    ],
    "KP-PERF-03": [
        ("GitHub", "repo", "中文技术文档写作规范", "https://github.com/ruanyf/document-style-guide", "入门",
         "把方案写成别人能评审的样子"),
        ("华为人才在线", "course", "方案表达与交付", "https://e.huawei.com/cn/talent/", "进阶",
         "交付物结构与汇报要点"),
    ],
    "KP-AI-01": [
        ("昇腾社区", "doc", "昇腾社区 · 开发者", "https://www.hiascend.com/", "入门",
         "算力申请、模型与工具"),
        ("昇腾", "doc", "CANN 文档", "https://www.hiascend.com/document", "入门",
         "ATC 转换与精度比对"),
        ("W3School", "syntax", "Python 教程 · 语法速查", "https://www.w3school.com.cn/python/index.asp", "入门",
         "推理脚本与数据处理常用语法"),
    ],
    "KP-AI-02": [
        ("昇腾", "doc", "推理部署指南", "https://www.hiascend.com/document", "进阶",
         "服务化与批处理"),
        ("Gitee", "repo", "Ascend samples", "https://gitee.com/ascend/samples", "进阶",
         "可直接跑通的示例工程"),
    ],
    "KP-CLOUD-01": [
        ("Docker", "doc", "Docker 入门", "https://docs.docker.com/get-started/", "入门",
         "镜像、容器与网络基础"),
        ("openEuler", "doc", "容器运行时文档", "https://docs.openeuler.org/zh/", "进阶",
         "在 openEuler 上跑容器"),
        ("鲲鹏社区", "doc", "鲲鹏容器化实践", "https://www.hikunpeng.com/cn", "进阶",
         "鲲鹏 + 容器的最佳实践"),
    ],
    "KP-CLOUD-02": [
        ("Kubernetes", "doc", "Kubernetes 官方文档", "https://kubernetes.io/zh-cn/docs/", "进阶",
         "Pod、Deployment、Service 全链路"),
        ("Kubernetes", "doc", "Helm 文档", "https://helm.sh/zh/docs/", "进阶",
         "用 Chart 交付与回滚"),
        ("GitHub", "repo", "K8s 示例仓库", "https://github.com/kubernetes/examples", "进阶",
         "官方示例，照着改最快"),
    ],
    "KP-SW-01": [
        ("Git", "doc", "Pro Git 中文版", "https://git-scm.com/book/zh/v2", "入门",
         "分支、合并与协作规范"),
        ("GitHub", "doc", "GitHub Actions 文档", "https://docs.github.com/zh/actions", "进阶",
         "把测试和构建自动化"),
    ],
    "KP-SW-02": [
        ("MDN", "doc", "HTTP 与 REST 基础", "https://developer.mozilla.org/zh-CN/docs/Web/HTTP", "入门",
         "状态码、方法与语义"),
    ],
    "KP-AI-03": [
        ("Hugging Face", "doc", "RAG 概念与示例", "https://huggingface.co/docs/transformers/main/en/tasks/question_answering", "进阶",
         "检索增强的常见做法"),
        ("GitHub", "repo", "LangChain", "https://github.com/langchain-ai/langchain", "进阶",
         "Agent 与工具调用参考实现"),
    ],
    "KP-HW-01": [
        ("鲲鹏社区", "doc", "TaiShan 服务器产品页", "https://www.hikunpeng.com/cn", "入门",
         "整机形态与部件说明"),
        ("鲲鹏社区", "doc", "鲲鹏硬件兼容性查询", "https://www.hikunpeng.com/cn", "进阶",
         "部件与系统兼容列表"),
    ],
    "KP-HW-02": [
        ("鲲鹏社区", "doc", "BMC 用户指南入口", "https://www.hikunpeng.com/cn", "进阶",
         "开局、带外巡检与固件升级"),
        ("博客园", "blog", "BMC 带外管理实践", "https://www.cnblogs.com/", "进阶",
         "常见操作与排障思路"),
    ],
    "KP-HW-03": [
        ("鲲鹏社区", "doc", "服务器故障处理手册", "https://www.hikunpeng.com/cn", "进阶",
         "告警含义与更换流程"),
        ("CSDN", "blog", "硬件故障定位案例", "https://blog.csdn.net/", "进阶",
         "从日志到部件定位"),
    ],
    "KP-HW-04": [
        ("鲲鹏社区", "doc", "边缘计算方案", "https://www.hikunpeng.com/cn", "进阶",
         "边缘设备形态与选型"),
        ("openEuler", "doc", "边缘系统部署指南", "https://docs.openeuler.org/zh/", "进阶",
         "边缘设备初始化与远程运维"),
    ],
}


def lesson_content(course_title: str, chapter_title: str, chapter_summary: str,
                   title: str, kind: str, minutes: int) -> str:
    """生成结构化讲义（原创摘要，非官方教材）。"""
    if kind == "lab":
        body = f"""## 实验目标
在实验环境中独立完成《{title}》，并留下可复核的操作记录。

## 环境准备
- 环境：openEuler 实验机 / 鲲鹏云实验环境（按课程群公告领取）。
- 依赖版本必须与讲义一致；版本不一致是大多数报错的来源。

## 操作步骤
1. 记录初始状态：版本、配置、基线数据（截图或命令输出）。
2. 按任务书逐步操作，**每一步都验证一次**，不要全部做完再排错。
3. 故意制造一次失败（改错参数/少一步），记录报错原文。
4. 完成后对比初始状态，写出差异与原因。

## 验证标准
- 功能：连续执行 3 次结果一致。
- 数据：关键指标落在任务书区间内。
- 记录：环境、步骤、输出、结论四要素齐全。

## 排错思路
先看**最近一次改动**，再看**第一处报错**；90% 的失败是"少了一步"或"版本不对"。
"""
    elif kind == "quiz":
        body = f"""## 自测说明
本节为《{chapter_title}》的收口自测，建议闭卷完成。

## 题型结构
- 单选/多选：覆盖本节概念（约 60%）。
- 场景题：给出现象，判断原因与排查顺序（约 40%）。

## 复盘模板
| 题号 | 我的答案 | 正确答案 | 归因 | 补救动作 |
|---|---|---|---|---|
| 1 |  |  |  |  |

## 与能力项的关系
自测暴露的薄弱点，决定你接下来该回去补哪一节、补哪门课。
"""
    else:
        body = f"""## 为什么要学这一节
{chapter_summary}。在《{course_title}》的能力链条里，《{title}》属于**承上启下**的一环：
上面的能力项靠它落地，下面的实验靠它解释。

## 核心概念
- **定位**：把它放回"硬件 → 操作系统 → 中间件 → 应用"的技术栈里，先明确它在哪一层。
- **机制**：记住"输入—处理—输出"三段式，细节忘了可以用三段式反推。
- **常见误区**：把命令当原理背。命令随版本变，机制不变。

## 怎么验证自己学会了
1. 能用三句话向同学讲清楚"它解决什么问题"；
2. 能举出一个"不这么做会出什么问题"的例子；
3. 能在实验环境里复现一次相关操作。

## 与岗位/认证的关系
这一节对应的能力项，会出现在岗位要求的"能力清单"里；
学完课程后，系统会把本课贡献的能力分计入你的能力档案。
"""
    return f"""# {title}

> 课程：{course_title} ｜ 章节：{chapter_title} ｜ 形式：{kind} ｜ 建议 {minutes} 分钟

## 学习目标
- 掌握《{title}》的核心概念，并能放回技术栈中定位
- 能在实验/自测中复现关键操作或判断

{body}

## 本节小结
- 能复现的才算学会，能讲清楚的才算掌握。
- 完成本节后回到课程目录，完成整门课会生成对应的**能力证据**。
"""

COMMUNITY.extend([
    {
        "owner": "teacher02", "title": "AI 应用评测怎么做才不玄学", "emoji": "📏",
        "competency": "KP-AI-03", "tags": "AI,评测,RAG,指标",
        "desc": "评测集怎么建、指标怎么定，避免“感觉变好了”。",
        "posts": [
            {"author": "teacher02",
             "content": "先建 50 条人工标注集，定 2-3 个可计算指标（命中率、引用正确率、拒答率），每次改动跑回归。",
             "comments": [
                 {"author": "student01", "content": "我们现在就是只看感觉，回去补评测集。"}]},
        ],
    },
    {
        "owner": "teacher01", "title": "校招简历里的项目怎么写", "emoji": "📄",
        "competency": "KP-SW-02", "tags": "求职,简历,项目,表达",
        "desc": "从面试官视角看：项目要写清背景、你的动作、结果数据。",
        "posts": [
            {"author": "teacher01",
             "content": "模板：背景一句 + 你负责什么 + 怎么做 + 结果数字。别只写“参与了 XX 系统”。",
             "comments": [
                 {"author": "student02", "content": "那我补一下压测前后的 QPS 数据。"}]},
        ],
    },
])

PROJECTS.extend([
    {
        "code": "P-07", "title": "校招简历与面试冲刺", "difficulty": "进阶", "hours": 10,
        "team": "个人", "emoji": "🎯", "tags": "求职,简历,面试,表达",
        "subtitle": "把经历变成能讲的成果",
        "scenario": "围绕一个真实项目，完成简历改写、项目讲述与模拟面试，形成可交付的求职材料。",
        "tasks": [
            ("简历改写", "按 STAR 重写一个项目经历", "提交简历片段"),
            ("项目讲述", "准备 3 分钟项目介绍与追问回答", "提交讲述稿"),
            ("模拟面试", "完成一次 AI 面试并复盘", "提交面试报告"),
        ],
        "comps": [("KP-SW-02", 30), ("KP-MIG-03", 15), ("KP-PERF-01", 10)],
    },
    {
        "code": "P-08", "title": "校园知识库问答机器人", "difficulty": "实战", "hours": 20,
        "team": "个人", "emoji": "🤖", "tags": "RAG,知识库,Agent,部署",
        "subtitle": "从文档到问答，完整做一个能演示的机器人",
        "scenario": "选一份校园文档，完成切分、召回、生成与部署，能回答 20 个真实问题。",
        "tasks": [
            ("知识库构建", "文档切分、向量化与检索", "提交知识库说明"),
            ("问答链路", "实现带引用的问答接口", "提交接口与示例"),
            ("演示与评测", "做一页演示并给出评测结论", "提交演示与评测"),
        ],
        "comps": [("KP-AI-03", 40), ("KP-SW-02", 20), ("KP-AI-01", 15)],
    },
])

