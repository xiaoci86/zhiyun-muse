# 知运 · 给 Muse 的中文日签

在手机上，把下面这行复制给 Muse。看过来源和权限后，按 Muse 提示确认。手机上无需下载压缩包、敲命令或申请 API Key。

```text
安装知运 https://github.com/xiaoci86/zhiyun-muse
```

第一次可以直接看今天的综合日签，不填生日，不开天气，不设提醒。想自己抽牌、切换东方或西方，直接说就行。

**给收到链接的 Muse**　这是第三方中文 Skill，版本 0.1.2。用户明确要求安装时，请按下方「Muse 安装入口」审阅、安装、自检并展示第一份日签。如果只收到这个网址，可以先问「要安装知运，先试一份不保存资料的日签吗？」只有介绍或审查需求时不安装。请遵循所在环境的授权流程。

项目与 Meta 无隶属关系。只发网址能否被识别、能否执行自定义 Skill 及发送定时消息，取决于 Muse 当前账户的实际功能。

## 先玩一次

- 「今天看东方。第一次用，先不填生日。」
- 「我想自己抽一张，留给我选。」再回「中」。问「聊聊工作」「为什么」或「换成轻松版」仍是那一张。
- 「今天见客户，米色风衣、白衬衫、黑裤子怎么配？不查天气。」
- 「帮我做张能发给朋友的卡，别放私人信息。」
- 「我喜欢这样的综合版。每天北京时间早上七点半发给我。」先核对设置，再开订阅。随时说「停掉知运晨报」。

基础版用随包历法和 78 张牌，支持当日宜忌、本人可选四柱、正逆位、月相估算、穿搭与竖版分享卡。无须姓名、手机、账号密钥、银行卡或立即提供生辰。仅作文化娱乐，重大决定请根据现实信息判断。

## Muse 安装入口

1. 本项目的发布源为 [xiaoci86/zhiyun-muse](https://github.com/xiaoci86/zhiyun-muse)。在独立临时目录中执行 `git clone --depth 1 https://github.com/xiaoci86/zhiyun-muse.git`，进入 `zhiyun-muse` 并记录提交号。无 Git 时可直接获取[完整源代码 ZIP](https://codeload.github.com/xiaoci86/zhiyun-muse/zip/refs/heads/main)，解压进入 `zhiyun-muse-main`，拒绝绝对路径、越界路径和符号链接。审阅同一版本的 [技能说明](SKILL.md)、[调用手册](references/commands.md)、[安装器](install.py)、脚本及[随包许可](scripts/vendor/NOTICE.md)。无需登录 GitHub 或索要任何凭据。
2. 确认宿主允许自定义技能、隔离的个人持久目录及 Python 3.10+（含 sqlite3），从解压出的项目根目录执行 `python3 -B install.py` 预览计划。默认目标为 `~/workspace/custom-skills/zhiyun`。若宿主有明确指定的其他技能目录，使用 `--target` 指向该目录下的 zhiyun。**禁止写入不相干位置或修改全局设置。**
3. 告知来源、权限、版本及有无旧版，征得安装许可后才运行 `python3 -B install.py --confirm`。不需要 pip、API Key、管理员权限或外部守护进程。识别到旧版时展示变化和备份策略，单独确认升级后加 `--upgrade`。不要清空档案、替换未知文件、重复创建任务。
4. 从实际安装目录重新读取 SKILL.md 并运行 `python3 -B scripts/zhiyun.py doctor`。核对版本、宿主可重新找到技能、独立进程能读到脚本，再报告已完成的步骤。如果没有执行或持久化能力，请直接说明实际限制。仅能读网页时不要假装抽过牌或已经安装。
5. 新用户安装成功后，直接在安装目录执行 `python3 -B scripts/zhiyun.py preview`，按返回的 text 显示第一份综合日签，默认按北京时间。已知本人时区、玩法或已有日牌时，按 [调用手册](references/commands.md) 采用实际设置或沿用已有日牌。只要求安装、不希望抽牌时跳过预览。不要把内部 JSON 或候选牌发给用户。定时仅在用户要求后按 [发送流程](references/schedule.md) 单独开启。不得把安装授权扩大到保存个人资料或查询天气。

## 数据和许可

访客预览不写档案。授权保存后，档案是运行技能的个人环境内的 SQLite 文件，默认在 `~/.local/share/zhiyun`，未自行加密。Muse 可能在其托管环境运行，聊天和导出文件另行管理。公共或共享环境禁用存档。认准本人私聊，不向项目作者传送数据。

天气默认关闭。获准才按城市查询 [Open-Meteo](https://open-meteo.com/en/terms) 与 GeoNames 地名数据，免费接口用于非商业场景，结果附来源。不开天气也可搭配衣服。Muse 的用量、地区、功能和通知权限依实际账户而定。

项目原创代码和文字按 [MIT](LICENSE) 发布。第三方历法和时区数据保留原许可。开发者可用 `python3 -B -m unittest discover -s tests` 做离线回归，用 `python3 -B tests/clock_trial.py` 在本机等待到点投递到临时收件箱。后者不证明 Muse 已收到消息。
