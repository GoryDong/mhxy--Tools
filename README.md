# 梦幻西游工具箱

本地运行的 Windows 桌面小工具（Python + PySide6），数据全部保存在本机。

## 功能

### 🗺 小鬼预测
- 框选任务栏区域 → 截图自动识别「地图名 + 坐标」（OpenCV 模板匹配，无需联网）
- 在地图上绘制 ±50 坐标预测框与象限高亮，一眼看清小鬼范围
- 支持色盲模式（对应游戏内设置）、手动输入坐标、Ctrl+A 全局快捷键
- 游戏内建议：字体设为「宋体」，任务栏关闭大字体模式

### 📒 跑环记账
- 宠物环（100 环）/ 人物环（300 环）逐环记录：交付物品、花费、奖励及估值
- 自动结算：总成本、总收入、利润、ROI、时薪
- 支持多轮历史会话、CSV 导出，数据本地 JSON 保存

### 🧮 工具箱
- 点卡成本计算（时长 × 点/小时 × 单价）
- 跑环收益估算（成本 + 点卡 vs 奖励估值 → 利润 / ROI / 时薪）
- 梦幻币万↔亿换算

### 🔍 知识库搜索
- 内置 42+ 条：18 门派、常用任务、装备特技特效、召唤兽、系统知识
- 关键词加权搜索（标题 > 分类 > 正文）+ 高亮命中
- 分类筛选、自定义条目增删

## Windows 运行（推荐）

前置：安装 [Python 3.10+](https://www.python.org/downloads/)（安装时勾选 "Add python.exe to PATH"）。

**方式一：一键运行源码** —— 双击 `run_windows.bat`（首次运行自动创建虚拟环境并装依赖）。

**方式二：手动**

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

### Windows 适配说明

- **高分屏 DPI**：框选截图范围时自动按屏幕缩放（125% / 150% 等）换算为物理像素，识别坐标准确；若之后修改了系统缩放比例，请重新框选一次。
- **全局快捷键 `Ctrl+A`**：keyboard 库全局注册，后台线程经 Qt 信号安全转发。若游戏以管理员身份运行，工具箱也需以管理员运行才能收到热键；注册失败不影响手动点击「截图识别」。
- **中文用户名兼容**：模板图片使用 `np.fromfile + imdecode` 读取，`C:\Users\中文名` 路径下可正常识别。
- **打包后数据位置**：用户数据（配置 / 跑环记录 / 自定义知识）保存在 `%APPDATA%\mhxy-toolbox`，不再写入程序目录。

## 打包成 exe

双击 `build_windows.bat`，或手动：

```bat
pip install pyinstaller
pyinstaller --clean --noconfirm mhxy-toolbox.spec
```

产物：`dist\MHXY-Toolbox.exe`（单文件、无控制台窗口、内嵌图标与资源）。

> 单文件 exe 每次启动会先自解压运行库（约几秒，属正常现象）；若追求秒开可把 `mhxy-toolbox.spec` 改为 onedir 模式（去掉 `a.binaries, a.datas` 传给 EXE 即可），分发时携带整个 `dist\MHXY-Toolbox\` 目录。

## 项目结构

```
main.py                     # 入口
mhxy-toolbox.spec           # PyInstaller 打包配置（Windows）
build_windows.bat           # 一键打包脚本
run_windows.bat             # 一键运行脚本
app/
├── paths.py                # 资源/用户数据路径解析（开发态与打包态）
├── main_window.py          # 主窗口 + 侧边导航 + 全局快捷键
├── core/                   # 识别核心
│   ├── maps.py             #   11 张地图数据与坐标换算
│   ├── recognizer.py       #   HSV 抠字 + 多尺度模板匹配
│   └── capture.py          #   mss 截屏
├── modules/
│   ├── xiaogui/            # 小鬼预测（象限算法 + 绘图 + 页面）
│   ├── paohuan/            # 跑环记账（模型 + 存储 + 页面）
│   ├── calculator/         # 计算器页面
│   └── knowledge/          # 知识库（数据 + 搜索 + 页面）
├── ui/theme.py             # 暗色主题
└── utils/config.py         # JSON 配置
assets/                     # 地图底图 + 识别模板
data/                       # 知识库 / 用户数据
```

## 免责声明

仅供学习交流。请勿用于任何商业用途或破坏游戏公平性的行为。

## 数据来源与版权说明

- **召唤兽属性公式**：采用社区公开推导的机制公式（参考开源项目 `elzforever/mhxy_bb_equ_smlt`，MIT 许可），本项目为独立 Python 实现，结果为**模拟估算值**，不代表网易官方精确数据。
- **知识库（`data/knowledge_skills.json`）**：由开源项目 `MikiVision/xyq-skills`（MIT 许可）的 SKILL.md 转换生成，版权归原作者所有。
- **经验数值表（`data/expcalc.json`）**：游戏机制数值数据，仅供个人学习研究使用。
- 本项目不内置、不分发网易官网的图鉴、页面等原始素材；相关数据版权归网易公司所有。
