# 鲲鹏创新人才培养平台

学习、教学、招聘一体化的能力匹配平台。核心主张：**学习应该匹配需求，招聘应该减轻负担。**

- 四类角色：学生、教师、企业 HR、管理员
- 能力主线：课程 / 测验 / 作业 / 实验 → 能力证据 → 能力分 → 岗位匹配 → 差距与推荐课程
- AI 面试：编程 / 计组 / 网络 / 硬件四方向，出题、追问、评分、报告；企业可发布邀请链接做初筛
- 实验与工程：真实工具任务（eNSP、DS-VLAB、KiCad 等）+ 节点截图 + 录屏，按任务需求逐项评分
- 技术栈：FastAPI + SQLAlchemy 2.0 + SQLite，原生 HTML/CSS/JS 单页应用（无前端构建）
- 规模：157 个接口路由、56 张表、57 个模型类；pytest **228 项全部通过**

> 说明：平台内的“AI”目前为本地规则引擎（离线、可解释、零 API 成本），并在 `backend/app/services/llm.py` 预留了 DeepSeek（OpenAI 兼容）接口，配置 `api.deepseek.com` 与 `deepseek-chat` 后可切换为大模型。

## 目录结构

```
project2-v2/
├── 启动项目.bat / 配置环境.bat / 重置演示数据.bat / 停止服务.bat
├── backend/
│   ├── app/
│   │   ├── main.py              # 入口：路由挂载、静态页、上传目录
│   │   ├── core/                # 配置、数据库、token
│   │   ├── models/models.py     # 57 个模型类（56 张表）
│   │   ├── api/                 # 30 个模块、157 个路由
│   │   ├── services/            # 能力聚合、匹配、面试、LLM 适配
│   │   ├── seeddata.py          # 演示数据
│   │   └── static/              # app.html / admin.html / assets
│   └── static/assets/           # app.js（学生端）、admin.js（教师/HR端）、样式
├── scripts/init_db.py           # 建表 + 种子数据
├── tests/                       # 228 项 pytest 用例
├── docs/
│   ├── ppt截图/                  # 答辩与报告用真实页面截图
│   ├── 课程实践报告_鲲鹏创新人才培养平台_草稿.docx
│   └── 参考材料/                 # 老师模板与参考文档
├── db/kunpeng.db                # SQLite 演示库
├── README.md                    # 本文件（项目与文件说明）
└── requirements.txt
```

## 运行

### 本地一键启动（Windows）

双击 `启动项目.bat`，自动完成：建 `.venv` → 装依赖 → 建库 → 打开浏览器 → 启动 8030。

### 命令行

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python scripts\init_db.py
.venv\Scripts\python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8030
```

- 学习端：<http://127.0.0.1:8030/>
- 教学/招聘端：<http://127.0.0.1:8030/admin>
- 接口文档：<http://127.0.0.1:8030/docs>
- 重置演示数据：`python scripts/init_db.py --reset`

## 部署（华为云）

已部署到华为云服务器。访问地址：

- 访问地址：<https://1.92.69.88:8030/#/home>
- 部署方式：华为云 ECS；公网 IP 1.92.69.88；8030 端口；HTTPS（自签证书）
- 首次访问：浏览器提示证书不受信任时，点“高级 → 继续访问”
- 启动命令：`uvicorn backend.app.main:app --host 0.0.0.0 --port 8030`

本地演示与云端使用同一套代码，数据库为 SQLite 单文件，便于整体拷贝迁移。

## 演示账号

| 角色 | 账号 | 密码 |
|---|---|---|
| 学生 | student01 | Student@2026 |
| 学生 | student02 | Student@2026 |
| 教师 | teacher01 | Teacher@2026 |
| 企业 HR | hr01 | Hr@2026 |
| 管理员 | admin | Admin@2026 |

## 主要功能

**学生端**
- 首页 / 课程资源 / 课程详情 / 课堂（签到、资料、随堂测验）
- 能力成长（能力项、岗位方向、证据）
- 实验中心：编程沙盒、网络/计组/硬件实验任务（真实工具 + 节点截图 + 录屏）
- 求职：岗位广场、匹配度、能力差距、推荐课程、投递
- AI 面试：四方向选择、设备自检、摄像头+屏幕录制、评分报告
- 个人中心：能力雷达、证书作品、作业、积分

**教师端**
- 概览、班级管理（学员进度、作业、签到、公告）
- 课程投稿（批量上传、AI 拆解章节、文档内容解析）
- 作业库（文件/编程/工程作业）与 AI 批改建议
- 实验任务与提交检查

**企业 HR 端**
- 企业需求：发布岗位、勾选能力要求、绑定课程
- AI 面试发布：生成/复制邀请链接、发送给候选人、有效期
- AI 初筛：四方向分数、工程检测、综合建议、HR/技术岗双视角问答
- 投递管理：契合度、能力差距、建议课程、邀请面试

**管理员**
- 课程、班级、学员、项目、资源、面试邀请、投递管理

## 测试

```powershell
.venv\Scripts\python -m pytest
```

当前结果：**228 项全部通过**。覆盖认证与权限、课程与进度、班级作业签到、能力与证据、岗位匹配、AI 面试与邀请、实验任务与工程检测、上传与文件类型、评分边界等。

## GitHub 仓库

已上传：<https://github.com/ZYZSY-SYS/kunpeng-platform>

后续提交步骤：

```powershell
cd "E:\通用文件夹\学习文件\2026.9-2027.2\实践课\project2-v2"
git init
git add .
git commit -m "feat: 鲲鹏创新人才培养平台初始版本"
git branch -M main
git remote add origin https://github.com/<用户名>/<仓库名>.git
git push -u origin main
```

注意事项：

- 不要提交 `.venv/`、`db/kunpeng.db` 中的真实用户数据、`uploads/` 里的个人材料；提交前检查 `.gitignore`
- README 即仓库首页说明；报告、PPT、截图可放 `docs/`
- 仓库地址：<https://github.com/ZYZSY-SYS/kunpeng-platform>

## 文档与材料索引

| 文件 | 说明 |
|---|---|
| `README.md` | 项目说明、运行、部署、账号、目录（本文件） |
| `docs/课程实践报告_鲲鹏创新人才培养平台_草稿.docx` | 按老师模板 8 章的报告草稿 |
| `01-答辩材料/ppt/鲲鹏培养平台.pptx` | 答辩 PPT（13 页，红蓝风格） |
| `docs/ppt截图/` | 报告与 PPT 用真实页面截图 |
| `docs/参考材料/` | 老师模板与参考文档 |

## 截图清单（docs/ppt截图/）

- `01_首页.png`、`02_课程资源.png`、`04_课堂.png`
- `05_能力成长.png`、`06_实验中心.png`、`07_实验任务.png`
- `08_AI面试.png`、`09_求职岗位.png`、`10_个人中心.png`
- `11_企业AI面试发布.png`、`13_投递管理.png`
- `14_教师班级管理.png`、`15_教师课程投稿.png`
- `16_编程练习.png`、`17_企业招聘发布.png`、`18_企业发布_AI拆解能力.png`
- `匹配1_岗位详情_能力与学习资源.png`、`匹配2_企业发布_能力勾选与课程.png`

## 边界声明

1. 课程、岗位、企业、薪资等为教学演示数据，不含真实个人信息。
2. “AI”为规则引擎，非云端大模型；DeepSeek 接口为预留能力，默认未启用。
3. 面试录像保存在本机浏览器，不上传服务器；实验材料由学生主动上传。
4. 演示视频与 GitHub 提交记录为待补材料，见报告“未完成事项”。
