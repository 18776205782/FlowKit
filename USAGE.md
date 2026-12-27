# FlowKit 1.0 ｜ AI 协作项目工具包
先读 SOP.md 和 preferences.json。templates 存放新项目空表。无须将全部历史对话交给新项目。

## 直接交给 AI
把本包解压到工作目录，或将 ZIP 附给新对话。复制下面这一段。

> 按 FlowKit 的 AGENTS.md 和 SOP.md 执行。先读项目状态、已确认决定和偏好，把我的口述整理成需求，定位最高返工风险并先做代表性样品。已批准的部分直接继续，只汇报新增变化、异常和必须由我决定的事项。每轮运行适用检查并记录复核结果。项目目标为……

## Windows 本地使用
需要 Python 3.10 或更高版本。图片及工具自测用 Pillow，音视频需要 PATH 中有 ffmpeg 和 ffprobe，提取短片需要 libx264 和 AAC。工具本身不调用在线模型。只在可信本地项目上运行。安装依赖可能需要联网。
在工具包目录打开 PowerShell。若电脑使用 python 命令，以下 py -3 可替换为 python。macOS / Linux 可用 python3。

    py -3 -m pip install -r requirements.txt
    ffmpeg -version
    ffprobe -version
    py -3 tests/test_qa.py
    py -3 qa.py init MyProject

双击 start.cmd 输入一个不存在的项目目录名即可创建模板。把一个媒体文件、APK、游戏 JSON 或静态网站文件夹拖到 start.cmd 上可做基础检查。拖入目录一律按网站处理。首次运行按下列命令行方式设置具体阈值。未指定时仅记录尺寸、帧率等实测值，不代表符合特定项目规格。
    
    py -3 qa.py video examples/sample.srt
    py -3 qa.py game examples/game.json --config examples/game-profile.json
    py -3 qa.py web examples/site --out reports/site-v1
    py -3 qa.py image "poster.png" --config examples/image.json
    py -3 qa.py video "RTX5090-V7-Heart.mp4" --config templates/qa.json --out reports/V7
    py -3 review.py "RTX5090-V7-Heart.mp4" "reports/V7/video-RTX5090-V7-Heart.mp4.json" --out clips/V7

大文件、个人录音和原工程不在包内。最后三条需要自己的输入文件。每版使用独立 --out，防止同名报告被覆盖。网站报告目录应在被检目录外。脚本生成 Markdown 和 JSON；看报告先读异常，交付前再复核关键路径。退出码 0 代表全部自动项通过，1 代表需复核，2 代表出错或用法错误。缺少依赖时检查执行异常。
加 --reuse 可在同一报告目录复用通过的单文件报告，输入、脚本、配置与对照图参与哈希。外部运行环境或依赖变化、正式交付时请完整重跑。站点每次重扫。该开关只缓存检查结果，不负责渲染或自动制作。init 不覆盖已有文件夹。

## 各检查器的范围
- video 对主画面和首音轨完整解码，用平均帧率对照配置。black_start 为至少 0.8 秒黑场，freeze_start 为缩至 320 宽后变化小于 -55 dB 且持续 2 秒，silence_start 为至少 1.5 秒低于 -48 dB。各显示前 18 处。review.py 按这些起点分别截取前 2 秒和后 3 秒，目录已有同名片段时停止。每次使用新目录。检测不能证明恒帧率、口型同步或真实听感。SRT 支持常规编号、逗号毫秒时间码和 UTF-8，avoid 是区分大小写的文本匹配，不检查烧录文字，语言标签也不能证明实际语种。LUFS 和 dBTP 阈值按作品调整。
- image 检查可解码、宽高、比例、疑似纯色或透明。对比模式在 JSON 写入 {"reference":"base.png","ignore":[[10,5,100,80]],"pixelTolerance":8,"maxPixels":0}。参考图相对配置文件，矩形为左上及右下像素，右下不含。区域外任一 RGBA 通道差值超过容差就计数。两图先对齐；光晕、压缩误差应预留合理容差。不会识别产品造型。
- game 读取 examples/game.json 格式。每关每件只能取一次，requires 为前置 ID 列表，相同水果累计 match 件立即消除，清除后篮内件数达到 capacity 即失败，所有物件取完且篮子为空才成功。仅限固定依赖关系，搜索状态超限会报告复核。frame_ms 是实测帧间隔数组，不提供时不评性能。APK 只检查 ZIP 完整性和清单存在。实际碰撞、存档、触控与安卓机型均需另测。
- web 传静态站点根目录时查 index.html 和所有 .html 页面。检查标题、重复 ID、同页锚点、站内 href/src/poster 文件、lang、viewport 和图片 alt 存在性。单文件模式以所在目录为根。不联网，不执行 JS，不验证外部链接、动态路由、实际排版或键盘行为。
- preferences.json 是协作参考，qa.py 只读取显式 --config 的检查标准。templates/qa.json 是空白配置模板。阈值之外的审美决定记入 DECISIONS，便于复用。
