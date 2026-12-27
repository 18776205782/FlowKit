# FlowKit · 自动化质检工具

一关只有三个梨，按 A、B、C 的顺序摘取，集齐三个才能消除。把暂存容量从 3 改为 2，会发生什么？

程序会发现，第二个梨放进去时暂存区已满，第三个梨无法摘取。这个关卡没有通关路径。两个可运行样例只改了一个数字。

## 真实项目实测

使用 FlowKit 检查个人制作的 7 分钟 RTX 5090 科普视频。

- 自动检查耗时 12.819 秒
- 标记 10 处疑似画面冻结
- 自动提取 10 段视频供人工复核
- 人工确认均无需修复，并分析了低运动画面的误报原因

[查看完整实测报告及改进思路](docs/video-review.md)

## 快速体验

需要 Python 3.10 或更高版本。在仓库根目录执行以下命令。Windows 下也可以用 `py -3` 代替 `python`。

```bash
python qa.py game examples/game.json --out reports/demo
python qa.py game examples/blocked.json --out reports/demo
```

| 样例 | 预期结果 | 解释 |
| --- | --- | --- |
| [game.json](examples/game.json) | PASS | 三个梨集齐后先消除，再判断容量 |
| [blocked.json](examples/blocked.json) | FAIL | 满两个即失败，无法完成消除 |

第二条命令故意返回退出码 2。打开 `reports/demo/` 查看 Markdown 报告和供程序读取的 JSON。退出码 0 表示所运行的检查通过，1 表示需要复核，2 表示检查失败或执行异常。

## 可用检查

| 类型 | 自动检查 | 需要另外验证 |
| --- | --- | --- |
| 图片 | 尺寸、比例、与参考图的像素差异 | 商品款式、文字含义 |
| 视频与字幕 | 解码、冻结片段、SRT 时间冲突 | 镜头是否有意静止、叙事节奏 |
| 游戏 | 固定依赖与暂存规则下的可解性 | 物理碰撞、真机触控、难度 |
| 静态网站 | 文件引用、重复 ID 和同页锚点 | 动态路由、实际交互和排版 |

## 图片对照的边界

在灯具广告模拟验收中，两张同尺寸海报均通过规格检查。指定其中一张为底稿后，另一张因像素差异被拦截。背景变化也可能触发警报。文件内容不变、只改错商品名时，图像比对无法发现错误。

## 安装与测试

图片检查和完整测试需要 Pillow。媒体检查需要将 FFmpeg 和 ffprobe 加入 PATH，提取片段还需要 libx264 和 AAC 支持。

```bash
python -m pip install -r requirements.txt
python tests/test_qa.py
python qa.py web examples/site --out reports/site
python qa.py video examples/sample.srt --out reports/subtitles
```

[检查脚本](qa.py) · [测试用例](tests/test_qa.py) · [项目流程](SOP.md) · [使用说明](USAGE.md)

## 项目分工

个人学习项目。我从游戏、视频的反复验收中提出工具需求，负责场景选择和体验反馈。AI 辅助实现脚本、编写测试与整理示例。工具在本地按规则执行，不调用在线模型。公开版移除了个人偏好记录与原项目报告。
