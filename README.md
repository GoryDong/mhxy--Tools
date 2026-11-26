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

## 运行

```bash
pip install -r requirements.txt
python main.py
```

> 全局快捷键 `Ctrl+A` 触发截图识别（Windows 需以管理员运行才能在游戏中生效；快捷键注册失败不影响手动使用）。

## 打包

```bash
pip install pyinstaller
pyinstaller --noconsole --name 梦幻工具箱 --add-data "assets;assets" --add-data "data;data" main.py
```

## 项目结构

```
main.py                     # 入口
app/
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
