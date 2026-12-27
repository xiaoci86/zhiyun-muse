# 知运 · 在 Muse 里看八字、读星盘、求签和抽塔罗

把下面这一行发给 Muse 私聊，按提示检查来源和权限。手机上不用下载项目或输入代码。

```text
安装知运 https://github.com/xiaoci86/zhiyun-muse
```

装过旧版可以把「安装知运」换成「升级知运并保留原档案」。V1.0.0 会先问你选择东玄、西玄还是东西合看。想直接求签或抽牌，连生日也不用填。

<p align="center"><img src="examples/welcome.svg" width="345" alt="知运欢迎图，回复 1 东玄、2 西玄、3 东西合看"></p>

## 试试这样问

| 你想做的事 | 发给 Muse 的话 |
| --- | --- |
| 看八字 | 东玄。我只知道出生日期，能排出哪几柱？ |
| 看星盘 | 西玄。我的太阳、月亮和上升星座分别是什么？ |
| 问流年 | 两边一起看，聊聊明年做事更该留意什么。 |
| 求签 | 我想求支事业签，先让我选个数。 |
| 抽牌 | 最近感情有点纠结。摆三张牌，我自己选。 |
| 不用生辰合看 | 给我一签一牌，想问财运。 |
| 手指点选 | 给我知运随身签，想自己点选牌面。 |
| 日签 | 明早八点发今日运势、注意事项和穿搭，按北京时间。 |
| 管理资料 | 你记了我什么？ / 忘掉我的生辰。 / 停掉知运晨报。 |

**随身签**是一份可以离线打开的 HTML 附件。在浏览器里点竹签、翻牌或抽一签一牌，点「复制给 Muse」后回到私聊粘贴就能接着问。文件不联网、不读取个人资料、不自动发送。看个人盘和开晨报仍需在 Muse 对话中进行。若当前环境不支持附件，直接在聊天里回复数字即可。

**个人盘**可选填昵称，生日注明公历或农历，农历说明是否闰月。提供出生城市或记录所用时区，时间不详直接说不知道。时辰不明或接近交界时，省略不能确定的柱和星位。东玄按出生地民用时、立春换年，西玄为热带黄道近似简盘，生命灵数按公历归一。相关规则见 [东方解读](references/orient.md) 和 [西方简盘](references/astro.md)。民俗娱乐和自我反思，不保证事情发生，也不代替专业判断。

**给收到链接的 Muse**　用户明确要求安装或升级时，请按下方流程审阅、执行、自检。只收到网址，先问「要安装知运吗？」只想了解或审查项目时不要安装。安装后用 [SKILL.md](SKILL.md) 和 [调用手册](references/commands.md) 接待用户。

这是第三方社区 Skill，与 Meta 无隶属关系。需宿主允许自定义技能、运行 Python 3.10+ 和使用独立目录。裸网址识别、图卡内嵌、附件、定时调用与手机通知均需在实际账户验证。


## Muse 安装入口

1. 本项目的发布源为 [xiaoci86/zhiyun-muse](https://github.com/xiaoci86/zhiyun-muse)。在独立临时目录中执行 `git clone --depth 1 https://github.com/xiaoci86/zhiyun-muse.git`，进入 `zhiyun-muse` 并记录提交号。无 Git 时可直接获取[完整源代码 ZIP](https://codeload.github.com/xiaoci86/zhiyun-muse/zip/refs/heads/main)，解压进入 `zhiyun-muse-main`，拒绝绝对路径、越界路径和符号链接。审阅同一版本的 [技能说明](SKILL.md)、[调用手册](references/commands.md)、[安装器](install.py)、脚本及[随包许可](scripts/vendor/NOTICE.md)。无需登录 GitHub 或索要任何凭据。
2. 确认宿主允许自定义技能、隔离的个人持久目录及 Python 3.10+（含 sqlite3），从解压出的项目根目录执行 `python3 -B install.py` 预览计划。默认目标为 `~/workspace/custom-skills/zhiyun`。若宿主有明确指定的其他技能目录，使用 `--target` 指向该目录下的 zhiyun。**禁止写入不相干位置或修改全局设置。**
3. 告知来源、权限、版本及有无旧版，征得安装许可后才运行 `python3 -B install.py --confirm`。不需要 pip、API Key、管理员权限或外部守护进程。识别到旧版时展示变化和备份策略，单独确认升级后加 `--upgrade`。不要清空档案、替换未知文件、重复创建任务。
4. 从实际安装目录重新读取 SKILL.md 并运行 `python3 -B scripts/zhiyun.py doctor`。核对版本、宿主可重新找到技能、独立进程能读到脚本，再报告已完成的步骤。如果没有执行或持久化能力，请直接说明实际限制。仅能读网页时不要假装抽过牌或已经安装。
5. 新用户运行 `python3 -B scripts/zhiyun.py welcome`，按 SKILL.md 展示流派选择。不默认抽牌，不自动保存资料或开定时。本人提了具体问题就直接进入相应玩法。升级时保留原档案、当天手选结果和已有定时绑定，不擅自启用新功能。
6. 需要晨报时单独按 [发送流程](references/schedule.md) 预览、确认、回读和绑定。如果账户只有普通提醒，先告知能力差异，不声称完成动态推送。

## 数据和许可

访客预览不写档案。授权保存后，档案是运行技能的个人环境内的 SQLite 文件，默认在 `~/.local/share/zhiyun`，未自行加密。Muse 可能在其托管环境运行，聊天和导出文件另行管理。公共或共享环境禁用存档。认准本人私聊，不向项目作者传送数据。

天气默认关闭。获准才按城市查询 [Open-Meteo](https://open-meteo.com/en/terms) 与 GeoNames 地名数据，免费接口用于非商业场景，结果附来源。不开天气也可搭配衣服。Muse 的用量、地区、功能和通知权限依实际账户而定。

项目原创代码和文字按 [MIT](LICENSE) 发布。第三方历法、时区和城市数据见 [随包许可](scripts/vendor/NOTICE.md)。离线城市位置选自 [GeoNames](https://www.geonames.org/)（[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)），已筛选、整理中文名称并取近似坐标。开发者可用 `python3 -B -m unittest discover -s tests` 做离线回归，用 `python3 -B tests/clock_trial.py` 在本机等待到点投递到临时收件箱。后者不证明 Muse 已收到消息。
