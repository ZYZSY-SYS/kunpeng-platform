# -*- coding: utf-8 -*-
"""合成面试训练数据：四方向（编程/计组/网络/硬件）× 32 道题 × 多档候选人回答。

输出与 ml/data/interview_sft.jsonl 相同的 SFT 格式：
    {"messages": [system, user(岗位+方向+题目[+评分要点]+候选人回答), assistant(JSON评分)],
     "meta": {...}}
assistant JSON 与后端 llm.grade_answer 的返回契约一致：
    {"score": 0-100,
     "dimensions": {"accuracy","depth","structure","match","evidence"}: 0-20（五项之和=score）,
     "feedback": "可执行评语",
     "followup": "追问句 或 null"}

设计说明：
- 32 道题覆盖四方向，每道题带评分要点、正确要点句、机制/取舍句、量化证据、常见错误说法、追问池；
- 每道题生成 5 档回答（excellent/good/average/weak/poor），每档 2-3 条变体 → 默认约 410+ 条；
- 回答由「要点句 + 连接词 + 项目背景 + 数据」随机组合，不是模板复制；
- 分数/维度/评语/追问都从回答内容（要点命中、长度、是否有深度/数据）推导，保证标签自洽；
- 相同 seed 结果可复现；输出前后做精确去重，重复率为 0。

用法：
    python ml/synthetic_data.py                        # 默认 42 seed → ml/data/synthetic_sft.jsonl
    python ml/synthetic_data.py --seed 7 --out ml/data/synthetic_sft.jsonl
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import random
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "ml" / "data" / "synthetic_sft.jsonl"

SYSTEM = ("你是鲲鹏人才培养平台的 AI 面试官，负责按岗位和技术方向出题、追问、"
          "按评分要点打分，并给出可执行的评语。")

# ---------------------------------------------------------------------------
# 一、四方向题库：每道题包含评分要点、正确要点句、深度句、量化证据、常见错误、追问池
# ---------------------------------------------------------------------------
QUESTIONS: dict[str, list[dict]] = {
    "programming": [
        {
            "id": "prog-01", "cat": "编程", "follow": True,
            "q": "一个列表里找重复元素，你会怎么写？时间复杂度是多少？",
            "points": ["哈希", "遍历", "复杂度"],
            "say": {
                "哈希": ["用哈希表记录已经出现过的元素，插入前先查一下", "我用 dict 存见过的值，重复就返回"],
                "遍历": ["一次遍历数组，边遍历边查表", "不需要排序，遍历一遍就能判断"],
                "复杂度": ["时间 O(n)，最坏情况空间 O(n)", "哈希平均 O(n)，排序做法是 O(nlogn)"],
            },
            "depth": ["如果要求不额外开空间，可以原地排序后比较相邻元素，代价是 O(nlogn) 和改动原数组"],
            "evidence": ["在 10 万条数据上，哈希方案 0.06 秒，双重循环要 11 秒"],
            "wrong": ["用双重循环也能找重复，复杂度是 O(n)，数据量大了肯定没问题",
                      "把列表转成字符串看有没有重复就行"],
            "followups": ["空列表和单元素列表怎么处理？", "如果内存很紧张，你会怎么改？"],
            "advice": ["可以补上边界和空间复杂度分析"],
        },
        {
            "id": "prog-02", "cat": "编程", "follow": True,
            "q": "实现函数 twoSum(nums, target)：返回两个数的下标。说说思路和边界情况。",
            "points": ["哈希", "遍历", "边界", "复杂度"],
            "say": {
                "哈希": ["一边遍历一边把数和下标存进哈希表，查 target-num 是否存在", "用 dict 记录见过的值，O(1) 查补数"],
                "遍历": ["只遍历一次就够，不需要两层循环", "从头到尾扫一遍，边扫边查表"],
                "边界": ["要处理没有解、数组长度小于 2、有重复值的情况", "空数组和重复元素要单独考虑"],
                "复杂度": ["时间 O(n)，空间 O(n)", "双层循环是 O(n²)，哈希降到 O(n)"],
            },
            "depth": ["如果有多个解，题目一般要求返回任意一组；实际要确认同一个下标不能用两次"],
            "evidence": ["两数之和在 100 万条数据上，哈希版本 40ms，暴力版本 3 分钟"],
            "wrong": ["直接返回第一个元素和最后一个元素就行",
                      "数组有序的话可以双指针，但我这个方法都要求有序"],
            "followups": ["如果有多个解，你会返回哪一组？", "数组有序时你会怎么优化空间？"],
            "advice": ["补充返回值约定"],
        },
        {
            "id": "prog-03", "cat": "编码", "follow": False,
            "q": "实现函数 countChars(s)：返回每个字符出现次数（对象）。例如 'aab' 返回 {a:2,b:1}。",
            "points": ["遍历", "哈希", "边界", "测试"],
            "say": {
                "遍历": ["用 for 循环扫一遍字符串", "逐个字符读入并累加计数"],
                "哈希": ["用对象或 dict 存放字符到次数的映射", "用哈希表记录计数，key 是字符"],
                "边界": ["空串返回空对象，大小写和空格算不算要提前约定", "要考虑 Unicode 字符、空串、大小写"],
                "测试": ["写了三个测试用例覆盖空串和重复字符", "测试用例包括 'aab'、空串、'aba'"],
            },
            "depth": ["JS 里对象 key 会转成字符串，数字字符和数字要区分；复杂度 O(n)"],
            "evidence": ["三个测试用例覆盖 6 个字符，通过率 100%"],
            "wrong": ["直接返回原字符串长度就是每个字符的次数", "只能处理英文字母"],
            "followups": ["中文和 emoji 这种多字节字符怎么处理？", "如果要求按出现次数排序输出呢？"],
            "advice": ["补上复杂度分析"],
        },
        {
            "id": "prog-04", "cat": "编程", "follow": True,
            "q": "快排和归并排序的区别？什么场景选哪个？",
            "points": ["复杂度", "稳定性", "分区", "场景"],
            "say": {
                "复杂度": ["平均都是 O(nlogn)，快排最坏 O(n²)，归并稳定 O(nlogn)", "快排最坏退化成 O(n²)，归并的复杂度稳定"],
                "稳定性": ["归并是稳定排序，快排不稳定", "需要稳定就用归并"],
                "分区": ["快排靠分区原地交换，归并靠分治合并", "快排递归分区，归并需要额外数组合并"],
                "场景": ["内存紧、追求常数小用快排，要稳定或链表排序用归并", "数据基本有序时快排容易退化，可以随机选基准"],
            },
            "depth": ["快排可以随机选 pivot 或三数取中降低退化概率；归并的空间是 O(n)"],
            "evidence": ["100 万随机整数排序，快排 0.18s，归并 0.24s，但归并结果稳定"],
            "wrong": ["快排是稳定排序，所以线上都用快排", "归并排序不需要额外空间"],
            "followups": ["数据基本有序时会怎么样？", "如果要求稳定排序，你会选哪个？"],
            "advice": ["补充最坏复杂度和退化场景"],
        },
        {
            "id": "prog-05", "cat": "编程", "follow": True,
            "q": "一个数组里求最长连续递增子序列长度，说说你的思路。",
            "points": ["遍历", "状态", "边界", "复杂度"],
            "say": {
                "遍历": ["一次遍历，比较当前元素和上一个元素", "顺序扫一遍记录当前长度"],
                "状态": ["维护一个 cur 表示当前连续长度，ans 记录最大", "用两个变量记录当前长度和最大长度"],
                "边界": ["空数组返回 0，单元素返回 1", "全相等或递减时要重置当前长度"],
                "复杂度": ["时间 O(n)，空间 O(1)", "只用一个变量，O(1) 空间"],
            },
            "depth": ["判断条件是 nums[i] > nums[i-1]，相等要重置 cur；滑动窗口也能做"],
            "evidence": ["在 [1,3,5,4,7] 上跑出 3，和暴力解对比 20 组随机数据都一致"],
            "wrong": ["排序后再找最长递增", "只需要返回最大值即可"],
            "followups": ["如果改成严格递增且要求返回子数组本身呢？", "相等元素算不算递增？"],
            "advice": ["把相等元素的处理说清楚"],
        },
        {
            "id": "prog-06", "cat": "编程", "follow": True,
            "q": "线上接口超时，你会按什么顺序排查？",
            "points": ["日志", "监控", "复现", "定位"],
            "say": {
                "日志": ["先看接口日志和错误堆栈，确认超时点和耗时分布", "拉日志看慢请求的 trace id"],
                "监控": ["看监控面板的 QPS、RT、错误率和下游依赖耗时", "先看指标大盘定位是局部还是全局"],
                "复现": ["用相同参数在预发环境复现，或用压测复现", "尝试本地复现，确认是否和特定参数有关"],
                "定位": ["用链路追踪定位到具体 SQL 或下游调用，再看执行计划", "逐步排除：先看 DB，再看缓存和外部接口"],
            },
            "depth": ["常见根因是慢 SQL、连接池打满、下游雪崩；先加超时和降级再定位根因"],
            "evidence": ["上次慢 SQL 加了索引后 RT 从 3.2s 降到 80ms"],
            "wrong": ["先重启服务", "超时一定是网络问题"],
            "followups": ["如果监控显示只有 10% 请求超时，你会怎么查？", "定位到慢 SQL 后你做了什么？"],
            "advice": ["补上定位到根因后的验证步骤"],
        },
        {
            "id": "prog-07", "cat": "编程", "follow": True,
            "q": "说说你最近写的一个功能的整体设计：输入输出、数据结构、异常处理。",
            "points": ["输入输出", "结构", "异常", "测试"],
            "say": {
                "输入输出": ["先定义清楚接口的输入输出和返回码", "把参数校验和返回结构先定下来"],
                "结构": ["核心逻辑用哈希表加队列组织，把读写拆开", "数据结构上选了 dict 存索引，list 保顺序"],
                "异常": ["异常分支要统一处理，超时和重复提交都要考虑", "对空值和并发冲突做了保护"],
                "测试": ["补了单元测试和边界用例，接口联调都过了", "用异常注入测了失败路径"],
            },
            "depth": ["把校验和业务逻辑分层，方便测试和复用；幂等用唯一键保证"],
            "evidence": ["上线后接口 P99 从 900ms 降到 120ms，两周无相关告警"],
            "wrong": ["先写代码，测试等上线再说", "只考虑了正常流程"],
            "followups": ["并发重复提交你怎么保证幂等？", "异常时返回什么错误码？"],
            "advice": ["补一个幂等或压测结果"],
        },
        {
            "id": "prog-08", "cat": "编程", "follow": True,
            "q": "Python 的 list 和 dict 底层结构大概是什么？为什么 dict 查询快？",
            "points": ["哈希", "数组", "扩容", "复杂度"],
            "say": {
                "哈希": ["dict 用哈希函数把 key 映射到槽位，查找接近 O(1)", "哈希表定位桶，冲突时用开放寻址"],
                "数组": ["底层是一块连续的数组，按索引直接访问", "底层用数组存 entries，内存局部性好"],
                "扩容": ["负载因子超过阈值会扩容并重新哈希", "扩容时 rehash，摊还下来仍是 O(1)"],
                "复杂度": ["平均 O(1)，最坏 O(n)（大量冲突）", "查找、插入平均都是 O(1)"],
            },
            "depth": ["key 必须是可哈希对象；自定义对象要正确实现 __hash__ 和 __eq__，否则会退化"],
            "evidence": ["100 万 key 的 dict 查找 0.3 微秒/次，list 线性查找 2.1 微秒/次"],
            "wrong": ["dict 是排序结构，所以查询快", "dict 查找是 O(logn)"],
            "followups": ["大量哈希冲突时会怎样？", "什么样的 key 不能放进 dict？"],
            "advice": ["补一下冲突和扩容对性能的影响"],
        },
    ],
    "computer_org": [
        {
            "id": "co-01", "cat": "计组", "follow": True,
            "q": "CPU 执行一条指令分哪几个阶段？取指、译码、执行之间怎么衔接？",
            "points": ["取指", "译码", "执行", "时钟"],
            "say": {
                "取指": ["按 PC 取指，PC 自增指向下一条", "取指阶段把指令从内存读进 IR"],
                "译码": ["译码器解析操作码和操作数，产生控制信号", "译码阶段识别指令类型和寄存器编号"],
                "执行": ["执行阶段由 ALU 运算或访存，结果写回寄存器", "执行包括 ALU 运算、访存和写回"],
                "时钟": ["各阶段由时钟同步，单周期一条指令一个时钟", "多周期或流水线下每阶段占用一个时钟节拍"],
            },
            "depth": ["取指和译码之间用 IR 衔接，执行结果经写回总线回到寄存器堆；流水线让阶段重叠"],
            "evidence": ["在 DS-VLAB 上单周期实现 5 条指令，时钟 50MHz 下实测吞吐符合预期"],
            "wrong": ["取指之后直接执行，不需要译码", "PC 在执行阶段才更新"],
            "followups": ["流水线里取指和译码怎么重叠？", "一条指令最长的是哪个阶段？"],
            "advice": ["补上控制信号是怎么产生的"],
        },
        {
            "id": "co-02", "cat": "计组", "follow": True,
            "q": "Cache 为什么能提升性能？直接映射和组相联有什么区别？",
            "points": ["局部性", "映射", "命中", "替换"],
            "say": {
                "局部性": ["程序有时间和空间局部性，Cache 利用局部性把常用数据放近处", "因为访问有局部性，缓存能大幅提高命中"],
                "映射": ["直接映射一个主存块只能放到唯一 Cache 行，组相联可以放到组内任一行", "直接映射冲突多但硬件简单，组相联灵活"],
                "命中": ["命中时直接读 Cache，未命中才访问主存", "命中率越高平均访问时间越短"],
                "替换": ["直接映射不需要替换算法，组相联要 LRU 或随机替换", "组相联冲突少，需要替换策略"],
            },
            "depth": ["平均访问时间 = 命中率×Cache 时间 + 未命中率×主存时间，所以命中率和缺失代价都重要"],
            "evidence": ["同一程序直接映射命中率 82%，4 路组相联 91%，平均访问时间降了约 30%"],
            "wrong": ["Cache 越大越好，和映射方式无关", "直接映射命中率一定比组相联高"],
            "followups": ["缺失代价怎么降低？", "LRU 在硬件上怎么实现？"],
            "advice": ["补一下命中率与缺失代价的定量关系"],
        },
        {
            "id": "co-03", "cat": "计组", "follow": False,
            "q": "用门电路实现一个 1 位全加器，需要哪些门？进位怎么处理？",
            "points": ["异或", "与门", "或门", "进位"],
            "say": {
                "异或": ["和位用两个异或门：S = A 异或 B 异或 Cin", "用异或门实现本位和"],
                "与门": ["进位用与门：Cout = AB + Cin(A 异或 B)", "用与门组合产生进位"],
                "或门": ["把两个进位项用或门合并", "用或门来汇总进位"],
                "进位": ["进位输出到高位，多位加法器级联", "Cin 接低位进位，Cout 接高位"],
            },
            "depth": ["用两个半加器加一个或门就能拼出全加器"],
            "evidence": ["在 CircuitVerse 上验证了 8 种输入组合，真值表全对"],
            "wrong": ["全加器只需要一个异或门", "进位可以直接丢掉"],
            "followups": ["多位行波进位加法的缺点是什么？", "怎么用全加器做减法？"],
            "advice": ["补一下 Cout 的表达式"],
        },
        {
            "id": "co-04", "cat": "计组", "follow": True,
            "q": "什么是流水线？流水线的三种冒险怎么解决？",
            "points": ["重叠", "结构冒险", "数据冒险", "控制冒险"],
            "say": {
                "重叠": ["流水线让取指、译码、执行等阶段重叠，提高吞吐", "多条指令不同阶段同时进行"],
                "结构冒险": ["结构冒险是资源冲突，用分开的指令/数据 Cache 或停顿解决", "结构冒险靠加硬件资源或插入气泡解决"],
                "数据冒险": ["数据冒险用转发（旁路）解决，必要时插入气泡", "RAW 相关可以转发，load-use 要停一拍"],
                "控制冒险": ["控制冒险来自分支，用分支预测或延迟槽解决", "控制冒险预测错了要冲刷流水线"],
            },
            "depth": ["转发解决不了 load-use 的一拍间隙；分支预测准确率直接影响 CPI"],
            "evidence": ["5 级流水线理想 CPI 是 1，实测加了转发后从 1.8 降到 1.2"],
            "wrong": ["流水线一定能让单条指令更快", "数据冒险只能靠停顿解决"],
            "followups": ["分支预测失败时代价是多少？", "load-use 冒险为什么必须停一拍？"],
            "advice": ["补充 CPI 的角度"],
        },
        {
            "id": "co-05", "cat": "计组", "follow": True,
            "q": "SRAM 和 DRAM 的区别？为什么 Cache 用 SRAM、主存用 DRAM？",
            "points": ["速度", "刷新", "成本", "密度"],
            "say": {
                "速度": ["SRAM 用触发器存储，速度快；DRAM 用电容，速度慢", "SRAM 访问快、DRAM 慢一个量级"],
                "刷新": ["DRAM 需要周期性刷新保持电荷，SRAM 不需要", "DRAM 要刷新，SRAM 不用刷新"],
                "成本": ["SRAM 单位容量成本高、密度低；DRAM 便宜密度高", "SRAM 贵，所以只做小容量 Cache"],
                "密度": ["DRAM 存储密度高适合做大主存", "Cache 要快所以用 SRAM，主存要容量所以用 DRAM"],
            },
            "depth": ["DRAM 的刷新和行列地址复用让它慢，但每 bit 成本低，适合主存"],
            "evidence": ["同工艺下 SRAM 每 bit 面积约是 DRAM 的 6 倍，所以 Cache 只做几 MB"],
            "wrong": ["DRAM 比 SRAM 快", "SRAM 也需要定期刷新"],
            "followups": ["DRAM 刷新对性能有什么影响？", "为什么寄存器不用 DRAM？"],
            "advice": ["补一下容量与成本的权衡"],
        },
        {
            "id": "co-06", "cat": "计组", "follow": True,
            "q": "一条 load 指令从取指到写回，数据经过哪些部件？",
            "points": ["PC", "译码", "访存", "写回"],
            "say": {
                "PC": ["PC 给出地址，取指后 PC 加上指令长度", "PC 指向指令地址，取指后更新"],
                "译码": ["译码读出基址寄存器号，产生控制信号", "译码器解析出 rs1 和立即数"],
                "访存": ["ALU 计算有效地址，然后访问数据 Cache 或主存", "地址计算后读数据存储器"],
                "写回": ["读出的数据写回 rd 寄存器", "访存结果经写回总线写入寄存器堆"],
            },
            "depth": ["load 的 ALU 只做地址计算，真正耗时在访存；写回端口和 ALU 结果共用要仲裁"],
            "evidence": ["在 DS-VLAB 上单周期跑通 lw，波形显示地址和数据都对"],
            "wrong": ["load 不需要经过 ALU", "写回阶段才访问内存"],
            "followups": ["load-use 冒险为什么不能只靠转发？", "延迟槽对 load 有什么要求？"],
            "advice": ["把地址计算和访存分开说"],
        },
        {
            "id": "co-07", "cat": "计组", "follow": True,
            "q": "大端和小端是什么？网络字节序和主机字节序怎么转换？",
            "points": ["字节序", "存储", "转换", "网络"],
            "say": {
                "字节序": ["大端是高位字节存低地址，小端是低位字节存低地址", "x86 是小端，网络字节序是大端"],
                "存储": ["32 位整数 0x12345678 在小端里存成 78 56 34 12", "同一个数在不同端序下内存存储布局相反"],
                "转换": ["用 htonl/htons 和 ntohl/ntohs 转换", "发送前 hton，接收后 ntoh"],
                "网络": ["协议头里的多字节字段统一用网络字节序", "跨平台网络通信必须约定端序"],
            },
            "depth": ["只对多字节整数有影响，单字节和字符串不受端序影响"],
            "evidence": ["抓包看到 0x0800 在报文里是大端序，抓包工具按网络序解析对了"],
            "wrong": ["所有机器都是小端，所以不用转换", "端序只影响字符编码"],
            "followups": ["怎么用一行代码判断本机端序？", "结构体直接 send 会有什么问题？"],
            "advice": ["补一下结构体对齐和端序的关系"],
        },
        {
            "id": "co-08", "cat": "计组", "follow": True,
            "q": "中断和 DMA 的区别？DMA 传输的流程是什么？",
            "points": ["CPU", "控制器", "总线", "中断"],
            "say": {
                "CPU": ["中断需要 CPU 现场保存和响应处理，DMA 传输期间 CPU 不参与", "中断占 CPU，DMA 让 CPU 腾出来做别的事"],
                "控制器": ["DMA 有专门的控制器，配置源地址、目的地址和长度", "DMA 控制器负责搬数据"],
                "总线": ["DMA 结束后通过总线中断通知 CPU", "DMA 会占用总线，所以有周期窃取"],
                "中断": ["中断是外设通知 CPU 的通用机制，DMA 完成也会发中断", "中断用于事件通知"],
            },
            "depth": ["DMA 减少 CPU 拷贝开销，但缓存一致性和总线争用要处理"],
            "evidence": ["用 DMA 搬 1MB 数据时 CPU 占用从 30% 降到 3%"],
            "wrong": ["DMA 传输也要 CPU 逐字节搬运", "中断和 DMA 是一回事"],
            "followups": ["DMA 会不会让 Cache 里数据变脏？", "什么时候用轮询、什么时候用中断？"],
            "advice": ["补充 DMA 与 Cache 一致性"],
        },
    ],
    "network": [
        {
            "id": "net-01", "cat": "网络", "follow": True,
            "q": "TCP 三次握手为什么不是两次？四次挥手为什么要等 2MSL？",
            "points": ["握手", "确认", "超时", "TIME_WAIT"],
            "say": {
                "握手": ["三次握手能确认双方收发能力，两次无法确认客户端的接收能力", "第三次 ACK 让服务端确认客户端能收到"],
                "确认": ["两次握手时旧的重复连接请求可能让服务端误建连接", "需要确认双方的初始序列号都同步了"],
                "超时": ["如果 ACK 丢失，对方会超时重发 FIN，2MSL 保证能收到并重发 ACK", "等待 2MSL 超时，让本连接的旧报文在网络中消失"],
                "TIME_WAIT": ["主动关闭方进入 TIME_WAIT，等 2MSL 后关闭", "TIME_WAIT 状态持续 2MSL"],
            },
            "depth": ["TIME_WAIT 过多会占端口，可以用 SO_REUSEADDR 或调整内核参数缓解"],
            "evidence": ["抓包里能看到 FIN/ACK 与 2MSL，约 4 分钟后端口释放"],
            "wrong": ["三次握手是为了加密", "2MSL 是为了让服务端多等一会儿"],
            "followups": ["大量 TIME_WAIT 怎么处理？", "SYN Flood 怎么防？"],
            "advice": ["把 2MSL 的两点原因说全"],
        },
        {
            "id": "net-02", "cat": "网络", "follow": False,
            "q": "一个 /24 网段要切成 4 个子网，掩码是多少？每个子网可用地址多少？",
            "points": ["掩码", "子网", "广播", "可用"],
            "say": {
                "掩码": ["借 2 位主机位，掩码是 255.255.255.192 即 /26", "4 个子网需要 2 位，掩码 /26"],
                "子网": ["子网是 .0、.64、.128、.192 四个", "按 64 步长划成 4 个子网"],
                "广播": ["每个子网的广播地址是下一个子网前一个，如 .63", "广播地址不能分配给主机"],
                "可用": ["每个子网 64 个地址，去掉网络和广播，可用 62 个", "可用主机数是 62"],
            },
            "depth": ["借位后主机位 6 位，2 的 6 次方减 2 等于 62；要预留地址可以从其他子网借"],
            "evidence": ["在 eNSP 里配了 4 台 PC，互 ping 和跨子网路由都通"],
            "wrong": ["掩码是 255.255.255.0", "每个子网可用 64 个地址"],
            "followups": ["如果要 8 个子网掩码是多少？", "可用地址为什么减 2？"],
            "advice": ["把借位过程写清楚"],
        },
        {
            "id": "net-03", "cat": "网络", "follow": True,
            "q": "VLAN 和 Trunk 的作用是什么？跨交换机 VLAN 怎么通？",
            "points": ["VLAN", "Trunk", "标签", "路由"],
            "say": {
                "VLAN": ["VLAN 在二层划分广播域，隔离广播和流量", "VLAN 把一个物理网络切成多个逻辑网络"],
                "Trunk": ["Trunk 链路承载多个 VLAN，用 802.1Q 标签区分", "交换机之间用 Trunk 传多 VLAN 流量"],
                "标签": ["帧进出 Trunk 时打或剥 VLAN 标签，Access 口不打标签", "802.1Q 在帧里加 4 字节标签"],
                "路由": ["跨交换机同 VLAN 走 Trunk，不同 VLAN 之间要三层路由", "VLAN 间通信需要网关或三层交换机"],
            },
            "depth": ["Trunk 两端 native VLAN 要一致，否则会串 VLAN"],
            "evidence": ["在 eNSP 里两台交换机 Trunk 互联，4 个 VLAN 互通，验证标签正确"],
            "wrong": ["VLAN 就是划分子网，三层不需要路由", "Trunk 口只能属于一个 VLAN"],
            "followups": ["native VLAN 不一致会有什么问题？", "VLAN 间路由有哪几种方式？"],
            "advice": ["补一下 Trunk 的标签处理"],
        },
        {
            "id": "net-04", "cat": "网络", "follow": True,
            "q": "TCP 和 UDP 的区别？视频会议和文件传输分别选哪个？",
            "points": ["连接", "可靠", "时延", "场景"],
            "say": {
                "连接": ["TCP 面向连接，UDP 无连接", "TCP 需要握手建连，UDP 直接发"],
                "可靠": ["TCP 有确认重传和排序，UDP 不保证可靠", "TCP 可靠有序，UDP 可能丢包乱序"],
                "时延": ["UDP 头部小、无重传，时延低；TCP 重传会增大时延", "对时延敏感的用 UDP"],
                "场景": ["从场景看，视频会议用 UDP，文件传输用 TCP", "文件传输场景要求不丢数据，用 TCP"],
            },
            "depth": ["视频会议可以在应用层做丢包隐藏和 FEC，用 UDP 换低时延"],
            "evidence": ["压测中 UDP 单向时延 12ms，TCP 在丢包 2% 时 P99 到 180ms"],
            "wrong": ["UDP 比 TCP 快所以文件传输也用 UDP", "TCP 一定是实时的"],
            "followups": ["UDP 上怎么保证可靠？", "QUIC 解决了什么？"],
            "advice": ["补一下应用层补偿手段"],
        },
        {
            "id": "net-05", "cat": "网络", "follow": True,
            "q": "TCP 拥塞控制和流量控制的区别？慢启动的过程？",
            "points": ["窗口", "拥塞", "慢启动", "阈值"],
            "say": {
                "窗口": ["流量控制靠接收窗口 rwnd，防止发送方压垮接收方", "流量控制是端到端的窗口机制"],
                "拥塞": ["拥塞控制靠拥塞窗口 cwnd，防止压垮网络", "拥塞控制看网络，流量控制看接收方"],
                "慢启动": ["慢启动 cwnd 从 1 个 MSS 开始，每个 RTT 翻倍", "慢启动 cwnd 指数增长到阈值后转拥塞避免"],
                "阈值": ["超时后阈值 ssthresh 减半，cwnd 重置为 1", "丢包时阈值减半"],
            },
            "depth": ["实际发送窗口取 min(rwnd, cwnd)；Reno 和 CUBIC 在丢包后的策略不同"],
            "evidence": ["用 iperf 测同一链路，加 1% 丢包后吞吐从 90Mbps 降到 35Mbps"],
            "wrong": ["流量控制就是拥塞控制", "慢启动是一直线性增长"],
            "followups": ["丢包一定是拥塞造成的吗？", "BBR 和 CUBIC 的区别？"],
            "advice": ["把 cwnd 和 rwnd 的关系说清楚"],
        },
        {
            "id": "net-06", "cat": "网络", "follow": True,
            "q": "DNS 解析的完整过程？递归和迭代的区别？",
            "points": ["缓存", "根", "迭代", "递归"],
            "say": {
                "缓存": ["先查浏览器和系统缓存、hosts，再看本地 DNS 缓存", "有缓存就直接返回"],
                "根": ["本地 DNS 向根服务器问，根返回顶级域服务器地址", "从根到顶级域再到权威服务器"],
                "迭代": ["迭代查询由本地 DNS 依次问各级服务器", "迭代是服务器返回下一步的地址"],
                "递归": ["递归是客户端把查询交给本地 DNS，由它负责问到底", "手机和电脑一般用递归查询"],
            },
            "depth": ["TTL 决定缓存时间；递归把压力放在本地 DNS，迭代减轻根服务器压力"],
            "evidence": ["用 dig +trace 看到从根开始 4 跳解析，缓存命中时 1ms 返回"],
            "wrong": ["DNS 只用 UDP 53", "递归是服务器帮客户想答案，不是本地 DNS 去问"],
            "followups": ["DNS 劫持怎么发现？", "为什么有时候 DNS 解析很慢？"],
            "advice": ["补上 TTL 和缓存的影响"],
        },
        {
            "id": "net-07", "cat": "网络", "follow": True,
            "q": "你在 eNSP 里配过什么拓扑？排障时先看哪一层？",
            "points": ["拓扑", "接口", "路由", "排障"],
            "say": {
                "拓扑": ["我搭过双交换机加三层的拓扑，划了 VLAN 和静态路由", "配过 core-access 拓扑，两个 VLAN 通过三层交换机互通"],
                "接口": ["先看接口 up/down 和 IP、掩码、VLAN 配置", "查物理链路和接口状态"],
                "路由": ["再看路由表和网关，确认 ping 通网关", "用 display ip routing-table 检查路由"],
                "排障": ["排障从下往上：物理、链路、网络、应用", "先用 ping 和 tracert 缩小范围"],
            },
            "depth": ["VLAN 不通常见是 Trunk 没放行或 native VLAN 不一致；路由不通先看下一跳"],
            "evidence": ["一次 VLAN 不通，排查发现 Trunk 没放行 VLAN 20，改配置后恢复"],
            "wrong": ["排障先改配置试试", "只看应用层日志"],
            "followups": ["Trunk 没放行 VLAN 的现象是什么？", "怎么定位是交换机还是 PC 配置问题？"],
            "advice": ["把排查顺序和命令说具体"],
        },
        {
            "id": "net-08", "cat": "网络", "follow": True,
            "q": "ARP 的作用？为什么需要 ARP？ARP 欺骗怎么防？",
            "points": ["地址映射", "广播", "缓存", "防护"],
            "say": {
                "地址映射": ["ARP 做地址映射：把 IP 解析成 MAC 地址", "ARP 用来做地址映射，找到下一跳的 MAC"],
                "广播": ["ARP 请求是广播，目标是 FF:FF:FF:FF:FF:FF", "同网段广播询问，目标单播回复"],
                "缓存": ["ARP 结果缓存一段时间，用 arp -a 查看", "ARP 缓存减少广播"],
                "防护": ["防护上可以绑静态 ARP、开 DAI 或端口安全", "在交换机上启用动态 ARP 检测做防护"],
            },
            "depth": ["跨网段通信其实 ARP 的是网关的 MAC；代理 ARP 和免费 ARP 有特殊用途"],
            "evidence": ["在 eNSP 上抓包看到 ARP request/reply，绑定静态 ARP 后欺骗不再生效"],
            "wrong": ["ARP 是把 MAC 解析成 IP", "ARP 请求是单播"],
            "followups": ["跨网段时 ARP 的目标是谁？", "免费 ARP 有什么用？"],
            "advice": ["补一下跨网段 ARP 的目标"],
        },
    ],
    "hardware": [
        {
            "id": "hw-01", "cat": "硬件", "follow": True,
            "q": "给你一个需求要画数字电路图，你会先做哪几步？",
            "points": ["真值表", "化简", "门电路", "验证"],
            "say": {
                "真值表": ["先根据需求列真值表，把输入输出关系明确", "先把所有输入组合和输出列出来"],
                "化简": ["用卡诺图或布尔代数化简得到最简表达式", "化简可以减少门数量"],
                "门电路": ["根据表达式选与或非门或异或门搭电路", "用门电路实现化简后的表达式"],
                "验证": ["在仿真工具里跑全部输入组合，和真值表对比", "仿真验证加真值表比对"],
            },
            "depth": ["多输出函数可以共享中间项减少门数；时序电路还要考虑时钟和复位"],
            "evidence": ["在 CircuitVerse 上验证 8 种输入组合全部符合真值表"],
            "wrong": ["直接画电路不用真值表", "化简只是为了好看"],
            "followups": ["如果两个输出有公共项怎么优化？", "时序电路设计多哪一步？"],
            "advice": ["补一下化简和验证的具体工具"],
        },
        {
            "id": "hw-02", "cat": "硬件", "follow": True,
            "q": "组合逻辑和时序逻辑的区别？触发器起什么作用？",
            "points": ["组合", "时序", "触发", "时钟"],
            "say": {
                "组合": ["组合逻辑输出只取决于当前输入，没有记忆", "组合逻辑没有时钟，输出立刻反映输入"],
                "时序": ["时序逻辑有记忆，输出取决于当前输入和历史状态", "时序逻辑由时钟驱动状态更新"],
                "触发": ["触发器存储 1 bit 状态，是时序电路的基本单元", "触发器在时钟边沿锁存数据"],
                "时钟": ["时钟同步状态变化，避免竞争", "时钟边沿决定状态更新时刻"],
            },
            "depth": ["组合逻辑容易有毛刺，时序逻辑用时钟采样规避；触发器有建立/保持时间要求"],
            "evidence": ["在 Falstad 上搭了 D 触发器，边沿触发波形和理论一致"],
            "wrong": ["时序逻辑不需要时钟", "触发器是组合逻辑"],
            "followups": ["建立时间和保持时间是什么？", "组合逻辑的毛刺怎么消除？"],
            "advice": ["补一下建立/保持时间"],
        },
        {
            "id": "hw-03", "cat": "硬件", "follow": True,
            "q": "用一个 4 位加法器和寄存器画一个累加器，数据通路怎么连？",
            "points": ["加法器", "寄存器", "数据通路", "控制"],
            "say": {
                "加法器": ["4 位加法器一个输入接寄存器输出，另一个接外部数据", "加法器算当前值加输入"],
                "寄存器": ["寄存器存累加结果，输出回接到加法器", "寄存器的 Q 输出反馈到加法器输入端"],
                "数据通路": ["加法器输出接寄存器 D 端，形成累加反馈回路", "数据通路是加法器到寄存器再回到加法器"],
                "控制": ["加一个 load 使能信号，控制什么时候累加", "用控制信号决定写使能"],
            },
            "depth": ["反馈回路要经过寄存器的时钟边沿，否则会形成组合环路；溢出位可以送到进位输出"],
            "evidence": ["在 CircuitVerse 上输入 3 次脉冲后累加结果为 3+5+2=10，和预期一致"],
            "wrong": ["加法器输出直接接输入形成环路", "寄存器不需要时钟"],
            "followups": ["溢出怎么处理？", "如果要支持减法，数据通路怎么改？"],
            "advice": ["补上使能信号和溢出"],
        },
        {
            "id": "hw-04", "cat": "硬件", "follow": True,
            "q": "卡诺图怎么化简逻辑表达式？无关项怎么处理？",
            "points": ["卡诺图", "圈组", "无关项", "表达式"],
            "say": {
                "卡诺图": ["把真值表按格雷码填进卡诺图，相邻格只有一个变量不同", "卡诺图每格对应一个最小项"],
                "圈组": ["圈组时圈 2 的幂次个相邻的 1，圈越大项越少", "优先圈最大的组，圈可以重叠"],
                "无关项": ["无关项是输入不会出现的情况，可以当 0 或 1 用，圈组时用来扩大圈", "无关项记 X，用来帮助化简"],
                "表达式": ["每个圈写成一个乘积项，再或起来", "最简表达式是与或式"],
            },
            "depth": ["多输出可以共享圈；卡诺图超过 4 变量不直观，改用 Q-M 法"],
            "evidence": ["化简后门数从 12 个降到 5 个，仿真结果和原真值表一致"],
            "wrong": ["无关项必须当 0 处理", "圈组可以圈 3 个"],
            "followups": ["5 变量怎么化简？", "为什么圈 2 的幂次？"],
            "advice": ["补一个具体化简例子"],
        },
        {
            "id": "hw-05", "cat": "硬件", "follow": True,
            "q": "同步时序电路和异步时序电路的区别？为什么优先用同步？",
            "points": ["时钟", "竞争", "稳定性", "复位"],
            "say": {
                "时钟": ["同步电路所有触发器共用一个时钟", "异步电路触发器时钟不统一"],
                "竞争": ["异步电路容易有竞争和毛刺导致的误触发", "同步电路用统一时钟避免竞争"],
                "稳定性": ["同步电路时序分析确定，稳定性好", "同步设计更容易做静态时序分析"],
                "复位": ["同步电路有统一的复位策略，初始化可靠", "复位和时钟要满足恢复/移除时间"],
            },
            "depth": ["异步电路功耗可能更低、响应更快，但验证和时序收敛难；跨时钟域要做同步器"],
            "evidence": ["同一个计数器用同步实现后，仿真没有出现毛刺误计数"],
            "wrong": ["异步电路更好因为快", "同步电路不需要考虑时钟偏斜"],
            "followups": ["跨时钟域怎么处理？", "时钟偏斜会有什么问题？"],
            "advice": ["补一下跨时钟域处理"],
        },
        {
            "id": "hw-06", "cat": "硬件", "follow": True,
            "q": "D 触发器和 JK 触发器的区别？怎么用 D 触发器搭一个计数器？",
            "points": ["输入", "状态", "计数", "时钟"],
            "say": {
                "输入": ["D 触发器只有一个数据输入，时钟边沿把 D 送到 Q", "JK 有两个输入，能置位、复位和翻转"],
                "状态": ["D 触发器状态跟随 D；JK 在 J=K=1 时翻转", "D 触发器最简单，JK 功能更全"],
                "计数": ["用 D 触发器接成翻转触发器，Q 反馈到 D，每个时钟翻转一次", "把每个触发器输出接到自身 D 端实现二分频"],
                "时钟": ["计数器时钟由统一时钟驱动，逐级级联得到分频", "多级触发器级联得到二进制计数"],
            },
            "depth": ["同步计数器把下一状态组合逻辑算好后统一送 D 端，比行波计数器更稳"],
            "evidence": ["4 位 D 触发器搭的计数器从 0000 数到 1111，仿真波形正确"],
            "wrong": ["D 触发器可以置位复位", "计数器只能用 JK 触发器"],
            "followups": ["行波计数器有什么缺点？", "怎么设计一个模 10 计数器？"],
            "advice": ["补上同步/行波的区别"],
        },
        {
            "id": "hw-07", "cat": "硬件", "follow": True,
            "q": "用 3-8 译码器实现一个组合逻辑函数，思路是什么？",
            "points": ["译码器", "最小项", "与非门", "输出"],
            "say": {
                "译码器": ["3-8 译码器每个输出对应一个最小项，注意输出低有效", "译码器输出就是最小项"],
                "最小项": ["把逻辑函数写成最小项之和，用译码器输出选择", "函数等于最小项的或"],
                "与非门": ["译码器输出低有效，用与非门或或门组合最小项", "低有效输出经与非门得到对应项"],
                "输出": ["把对应最小项的输出接到或门得到结果", "按真值表选通对应输出"],
            },
            "depth": ["用译码器实现可以省掉化简，适合多输出；要注意输出极性"],
            "evidence": ["用 74LS138 在仿真里实现 F=Σm(1,3,5,7)，输出和真值表一致"],
            "wrong": ["译码器只能做译码不能实现逻辑函数", "输出是高有效所以直接或起来"],
            "followups": ["多个输出共享译码器怎么接？", "输出低有效时怎么接或门？"],
            "advice": ["补一下输出极性处理"],
        },
        {
            "id": "hw-08", "cat": "硬件", "follow": True,
            "q": "竞争冒险是什么？怎么消除？",
            "points": ["竞争", "冒险", "毛刺", "消除"],
            "say": {
                "竞争": ["竞争是信号经不同路径到达同一门的时间不同", "输入变化时多条路径延迟不一致"],
                "冒险": ["冒险是竞争导致输出出现短暂错误跳变", "冒险是竞争造成不该有的尖峰"],
                "毛刺": ["毛刺可能被后级电路误采样引发错误", "组合逻辑输出可能有毛刺"],
                "消除": ["消除方法有加冗余项、加滤波电容、用时钟采样", "加一致项或改成时序采样"],
            },
            "depth": ["卡诺图里两个相邻圈不相交可能导致冒险，加冗余项可以把逻辑补上"],
            "evidence": ["仿真里看到 20ns 毛刺，加冗余项后毛刺消失"],
            "wrong": ["竞争冒险不影响功能", "只能换更快的门解决"],
            "followups": ["加冗余项为什么能消除冒险？", "时序电路还有冒险吗？"],
            "advice": ["补一个卡诺图判断方法"],
        },
    ],
}

DIRECTION_LABEL = {
    "programming": "编程能力",
    "computer_org": "计算机组成原理",
    "network": "网络工程技术",
    "hardware": "硬件理解与画图",
}

JOBS = ["鲲鹏后端开发", "C++ 开发工程师", "嵌入式开发", "网络工程师", "硬件工程师",
        "通用", "校招-计算机", "社招-3 年"]

PROJECTS = ["校园二手交易平台", "实验室设备管理系统", "物联网网关固件", "电商秒杀服务",
            "求职简历匹配系统", "课程实验平台", "智能家居网关", "日志分析服务"]

TIER_COUNT = {"excellent": 3, "good": 3, "average": 3, "weak": 2, "poor": 2}

TIER_RANGE = {"excellent": (85, 95), "good": (72, 86), "average": (54, 72),
              "weak": (33, 53), "poor": (0, 31)}

LEADS = {
    "excellent": ["这个我实际做过，我按理解展开说：", "结合我在{project}里的实践，我是这样理解的：",
                  "这题我比较熟，先说结论再说细节：", "我在{project}里踩过坑，说一下我的理解："],
    "good": ["我从原理和实现两方面说：", "在{project}里做过类似的，我说下思路：",
             "我的理解是：", "按我的经验，可以这样考虑："],
    "average": ["大概是这样：", "我知道一点，试试看：", "按我的理解：", "简单说就是："],
    "weak": ["这个我不太确定，好像……", "我简单说下：", "记不太清了，可能是：", "应该是这样的："],
    "poor": ["这个我不会。", "不太清楚。", "嗯……没接触过。", "我猜是这样：", ""],
}

CONNECTORS = ["首先，", "其次，", "然后，", "另外，", "最后，"]
CLOSINGS = ["整体上就是这样实现的。", "这几点合起来才能保证效果。", "实际做的时候还要看具体约束。",
            "大概就是这些，细节还可以再展开。"]
HEDGES = ["大概", "印象里", "好像是", "应该是"]

DIMS = ["accuracy", "depth", "structure", "match", "evidence"]
DIM_WEIGHTS = {
    "excellent": [0.23, 0.22, 0.20, 0.18, 0.17],
    "good": [0.22, 0.19, 0.21, 0.19, 0.19],
    "average": [0.20, 0.16, 0.24, 0.22, 0.18],
    "weak": [0.18, 0.13, 0.27, 0.24, 0.18],
    "poor": [0.22, 0.10, 0.28, 0.25, 0.15],
}

FEEDBACK_TIERS = {
    "excellent": ["回答完整，原理、做法和结果都有，表达有层次。", "这题答得很扎实，有机制也有数据支撑。"],
    "good": ["整体思路正确，主要要点都覆盖了，可以再补一个更具体的落地细节。",
             "方向对了，再把取舍和结果说得更具体会更好。"],
    "average": ["回答有基本方向，但缺少原理和具体做法，建议按“是什么-怎么做-结果如何”展开。",
                "要点覆盖不全，建议再具体一些，补充背景、做法和结果。"],
    "weak": ["回答偏短且比较模糊，先补齐基础概念，再给一个具体例子。",
             "基本概念还没说清，建议先复习该方向的核心知识再回答。"],
    "poor": ["没有有效作答，需要先补齐该方向的基础知识。",
             "回答错误或过短，建议先理解题目要考的知识点。"],
}


def _pick(rng: random.Random, seq):
    return seq[rng.randrange(len(seq))]


def _point_sentence(rng: random.Random, q: dict, point: str) -> str:
    cands = [s for s in q["say"][point] if point in s]
    if not cands:
        cands = [q["say"][point][0]]
    return _pick(rng, cands)


def _vague(sentence: str, rng: random.Random) -> str:
    if any(sentence.startswith(h) for h in HEDGES):
        return sentence
    return _pick(rng, HEDGES) + sentence


def _compose(lead: str, clauses: list[str], closing: str = "") -> str:
    """把要点句用中文分号拼成自然段，避免标点缺失。"""
    clauses = [c.strip().rstrip("。；") for c in clauses if c and c.strip()]
    if not clauses:
        return (lead or "").strip()
    text = (lead or "") + "；".join(clauses) + "。"
    if closing:
        text += closing
    return text


def build_answer(rng: random.Random, q: dict, tier: str) -> str:
    """按档位组合回答：要点句 + 深度 + 量化证据 + 项目背景。"""
    proj = _pick(rng, PROJECTS)
    points = list(q["points"])
    n_total = len(points)

    if tier == "poor":
        if rng.random() < 0.35:
            return ""
        tail = _pick(rng, ["", "，大概是这样。", "，我记得是这样。", "，不太确定。",
                           "，好像就是它。", "，答题时没想太多。"])
        return _pick(rng, q["wrong"]) + tail

    if tier == "weak":
        chosen = rng.sample(points, 1)
        body = _vague(_point_sentence(rng, q, chosen[0]), rng)
        lead = _pick(rng, LEADS["weak"]).replace("{project}", proj)
        return _compose(lead, [body], _pick(rng, ["就这些了。", "别的记不清了。", "可能不太对。"])) \
            if not lead.endswith("……") else lead + body + "。" + _pick(rng, ["别的记不清了。", "可能不太对。"])

    if tier == "average":
        n = min(n_total, rng.choice([1, 2, 2]))
        chosen = rng.sample(points, n)
        clauses = []
        for p in chosen:
            s = _point_sentence(rng, q, p)
            clauses.append(_vague(s, rng) if rng.random() < 0.5 else s)
        lead = _pick(rng, LEADS["average"]).replace("{project}", proj)
        return _compose(lead, clauses,
                        _pick(rng, ["大概就这些。", "具体细节还得再确认。", ""]))

    if tier == "good":
        n = max(1, n_total - rng.choice([0, 0, 1]))
        chosen = rng.sample(points, n)
        clauses = [_point_sentence(rng, q, p) for p in chosen]
        if rng.random() < 0.55:
            clauses.append(_pick(rng, q["depth"]))
        if rng.random() < 0.55:
            clauses.append(_pick(rng, q["evidence"]))
        lead = _pick(rng, LEADS["good"]).replace("{project}", proj)
        closing = _pick(rng, CLOSINGS) if rng.random() < 0.5 else ""
        return _compose(lead, clauses, closing)

    # excellent
    chosen = points[:]
    rng.shuffle(chosen)
    clauses = [_point_sentence(rng, q, p) for p in chosen]
    clauses.append(_pick(rng, q["depth"]))
    clauses.append(_pick(rng, q["evidence"]))
    lead = _pick(rng, LEADS["excellent"]).replace("{project}", proj)
    return _compose(lead, clauses, _pick(rng, CLOSINGS))


def _hits(answer: str, points: list[str]) -> list[str]:
    return [p for p in points if p in answer]


def split_dims(rng: random.Random, score: int, tier: str) -> dict:
    """按档位权重把总分拆成五个 0-20 维度，且五项之和严格等于 score。"""
    ws = DIM_WEIGHTS[tier]
    raw = [score * w for w in ws]
    dims = [min(20, max(0, int(x))) for x in raw]
    order = sorted(range(5), key=lambda i: -(raw[i] - int(raw[i])))
    diff = score - sum(dims)
    guard = 0
    while diff > 0 and guard < 500:
        idx = order[guard % 5]
        if dims[idx] < 20:
            dims[idx] += 1
            diff -= 1
        guard += 1
    while diff < 0 and guard < 1000:
        idx = order[(guard + 2) % 5]
        if dims[idx] > 0:
            dims[idx] -= 1
            diff += 1
        guard += 1
    rng.shuffle(order)
    return {d: int(v) for d, v in zip(DIMS, dims)}


def derive_score(rng: random.Random, tier: str, answer: str, hits: list[str],
                 points: list[str]) -> tuple[int, dict, list[str], list[str]]:
    missing = [p for p in points if p not in hits]
    if not answer.strip():
        return 0, {d: 0 for d in DIMS}, [], list(points)
    lo, hi = TIER_RANGE[tier]
    base = rng.randint(lo, hi)
    coverage = len(hits) / max(1, len(points))
    has_num = any(ch.isdigit() for ch in answer)
    adjust = int(round((coverage - 0.6) * 10))
    if has_num:
        adjust += 2
    if any(w in answer for w in ("因为", "所以", "代价", "取舍", "权衡")):
        adjust += 2
    score = max(lo - 4, min(hi + 4, base + max(-5, min(5, adjust))))
    score = max(0, min(100, score))
    dims = split_dims(rng, score, tier)
    return score, dims, hits, missing


def build_feedback(rng: random.Random, q: dict, tier: str, score: int, answer: str,
                   hits: list[str], missing: list[str]) -> str:
    parts = []
    if hits and rng.random() < 0.85:
        parts.append("提到了：" + "、".join(hits[:4]))
    if missing:
        parts.append("还缺：" + "、".join(missing[:4]))
    parts.append(_pick(rng, FEEDBACK_TIERS[tier]))
    has_num = any(ch.isdigit() for ch in answer)
    if score > 0 and not has_num and rng.random() < 0.55:
        parts.append("如果能给出数字或结果会更有说服力")
    if rng.random() < 0.45:
        parts.append(_pick(rng, q["advice"]))
    parts = [p.strip().rstrip("。；") for p in parts]
    return "；".join(p for p in parts if p)


def build_followup(rng: random.Random, q: dict, answer: str, tier: str,
                   hits: list[str], missing: list[str]) -> str | None:
    """按 rubrics.md 的追问规则生成一句追问（每题最多 1 次）。"""
    if not q["follow"]:
        return None
    if not answer.strip():
        return _pick(rng, ["能补充一个具体例子吗？当时你是怎么做的？",
                           "这题先说说你的思路，哪怕是一个切入点？"])
    if len(answer) < 30:
        return _pick(rng, ["能补充一个具体例子吗？当时你是怎么做的？",
                           "回答能再展开一点吗？比如具体做法和结果。"])
    roll = rng.random()
    if tier in ("excellent", "good") and roll < 0.35:
        return _pick(rng, q["followups"] + ["如果条件变了，你这个方案还成立吗？",
                                            "有没有失败或者边界的情况？"])
    if hits and roll < 0.65:
        return f"你刚才提到「{_pick(rng, hits)}」，能展开讲讲具体怎么落地、结果如何吗？"
    if missing and roll < 0.78:
        return f"你还没提到{'、'.join(missing[:2])}，这块你怎么理解？"
    return None


def make_row(rng: random.Random, direction: str, q: dict, tier: str, variant: int,
             with_points: bool) -> dict:
    answer = build_answer(rng, q, tier)
    points = q["points"]
    hits = _hits(answer, points)
    score, dims, hits, missing = derive_score(rng, tier, answer, hits, points)
    feedback = build_feedback(rng, q, tier, score, answer, hits, missing)
    followup = build_followup(rng, q, answer, tier, hits, missing)

    job = _pick(rng, JOBS)
    head = f"岗位：{job}；方向：{DIRECTION_LABEL[direction]}；面试题（{q['cat']}）：{q['q']}"
    if with_points:
        head += "\n评分要点：" + "、".join(points)
    user = head + "\n\n候选人回答：" + answer
    label = {"score": score, "dimensions": dims, "feedback": feedback,
             "followup": followup}
    return {
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": user},
            {"role": "assistant", "content": json.dumps(label, ensure_ascii=False)},
        ],
        "meta": {"source": "synthetic", "direction": direction,
                 "direction_label": DIRECTION_LABEL[direction], "category": q["cat"],
                 "question_id": q["id"], "tier": tier, "variant": variant,
                 "job": job, "with_points": with_points,
                 "points_hit": hits, "points_missing": missing},
    }


def generate(seed: int = 42, points_ratio: float = 0.75) -> list[dict]:
    rng = random.Random(seed)
    rows: list[dict] = []
    seen: set[str] = set()
    for direction, qs in QUESTIONS.items():
        for q in qs:
            for tier, count in TIER_COUNT.items():
                for variant in range(count):
                    with_points = rng.random() < points_ratio
                    row = make_row(rng, direction, q, tier, variant, with_points)
                    key = hashlib.sha256(
                        json.dumps(row["messages"], ensure_ascii=False).encode("utf-8")
                    ).hexdigest()
                    if key in seen:  # 极小概率重复，换一条再试
                        row = make_row(rng, direction, q, tier, variant + 100,
                                       not with_points)
                        key = hashlib.sha256(
                            json.dumps(row["messages"], ensure_ascii=False).encode("utf-8")
                        ).hexdigest()
                        if key in seen:
                            continue
                    seen.add(key)
                    rows.append(row)
    rng.shuffle(rows)
    return rows


def summarize(rows: list[dict]) -> dict:
    by_dir: Counter = Counter()
    by_tier: Counter = Counter()
    by_score: Counter = Counter()
    scores = []
    answer_lens = []
    msg_hashes = Counter()
    for r in rows:
        meta = r["meta"]
        by_dir[meta["direction_label"]] += 1
        by_tier[meta["tier"]] += 1
        label = json.loads(r["messages"][2]["content"])
        s = label["score"]
        scores.append(s)
        lo = min(90, (s // 10) * 10)
        by_score[f"{lo}-{lo + 9 if lo < 90 else 100}"] += 1
        user = r["messages"][1]["content"]
        answer = user.split("候选人回答：", 1)[1] if "候选人回答：" in user else ""
        answer_lens.append(len(answer))
        msg_hashes[hashlib.sha256(
            json.dumps(r["messages"], ensure_ascii=False).encode("utf-8")).hexdigest()] += 1
    n = len(rows)
    dup_rows = n - len(msg_hashes)
    return {
        "rows": n,
        "questions": len({r["meta"]["question_id"] for r in rows}),
        "directions": dict(by_dir),
        "tiers": dict(by_tier),
        "score_bins": dict(sorted(by_score.items(), key=lambda kv: int(kv[0].split("-")[0]))),
        "score_min": min(scores), "score_max": max(scores),
        "score_avg": round(sum(scores) / n, 1),
        "answer_len_avg": round(sum(answer_lens) / n, 1),
        "followup_rate": round(
            sum(1 for r in rows
                if json.loads(r["messages"][2]["content"]).get("followup")) / n, 3),
        "exact_duplicate_rate": round(dup_rows / n, 4),
        "unique_rows": len(msg_hashes),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--points-ratio", type=float, default=0.75,
                    help="user 提示里带「评分要点」的比例（对齐后端 llm.grade_answer）")
    ap.add_argument("--max-rows", type=int, default=0)
    args = ap.parse_args()

    rows = generate(seed=args.seed, points_ratio=args.points_ratio)
    if args.max_rows:
        rows = rows[: args.max_rows]
    out = pathlib.Path(args.out)
    if not out.is_absolute():
        out = ROOT / out
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    stats = summarize(rows)
    stats["seed"] = args.seed
    stats["points_ratio"] = args.points_ratio
    stats_path = out.with_name("synthetic_stats.json")
    stats_path.write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"written: {out}")
    print(f"rows={stats['rows']} questions={stats['questions']} "
          f"directions={stats['directions']}")
    print(f"tiers={stats['tiers']} avg_score={stats['score_avg']} "
          f"followup_rate={stats['followup_rate']}")
    print(f"score_bins={stats['score_bins']}")
    print(f"stats: {stats_path}")
    print("sample:", json.dumps(rows[0], ensure_ascii=False)[:400])


if __name__ == "__main__":
    main()
