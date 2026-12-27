# 给 Muse 的调用手册

使用当前安装目录，以下的命令名均接在 `python3 -B scripts/zhiyun.py` 后。输出 JSON，`--svg` 或 `--html` 直接输出文件源码。表中有输入时加 `--json`，用进程的标准输入传入 UTF-8 JSON 对象，避免将私人内容拼成 shell 命令。下列均为虚构示例，禁止照搬到真实档案。退出码非零、error 或缺必要字段时停止，不能把错误栈发作晨报。调用一次，等待结果，再走下一步。

## 默认从八字开始

没有存档时不用创建资料库。welcome、intake、locate 不读取档案。profile、portrait、consult、cycles、chart、menu、spread 在访客模式传 `"guest":true`，临时资料置于 use。日运访客走 preview。除首次 intake 外，表中涉及已存出生信息的命令均仅限获授权的本人私聊。

| 场景 | 命令 | 调用示例 |
| --- | --- | --- |
| 初次见面 | welcome | 无参数。可附 picture --svg 欢迎图，不发流派菜单。 |
| 初次整理生辰 | intake | `{"birth":{"calendar":"solar","date":"1990-05-15","time":"14:30","place":"杭州"}}`。只传已知字段，未知时间明确填写空串，尚未问过时间则省略该字段。 |
| 农历，时辰不详 | intake | `{"birth":{"calendar":"lunar","date":"2000-01-01","leap":false,"time":"","tz":"Asia/Shanghai"}}`。地点可只给本人确认的时区。 |
| 本人四柱图 | portrait --svg | 已存资料无需参数。访客加 --json，传 `{"guest":true,"use":{"birth":上一步返回的完整出生对象}}`，替换说明文字为实际对象。图只给本人看，不作为公开分享卡。 |
| 仅核对换算及四柱 | chart | 仅展示可确定的柱。出生时间可用 HH:MM、HH:MM:SS、同日区间或空串。 |
| 重新初读或按主题看 | profile | 无参数默认八字。主题可用 `{"topic":"money","year":2027}` 等。具体年换成用户所指年份。 |
| 结合命盘问具体问题 | consult | `{"matter":"job","year":2027}`。year 可省。只传情境代号，不收原问题。若已授权保存方向并指定年份，timing 补充该立春年涉及的阶段。 |
| 只看流年 | cycles | `{"scope":"annual","topic":"work","year":2027}`。省略年份看当前立春年。无需性别或方向。 |
| 看大运 | cycles | `{"direction":"forward","topic":"work"}` 或 `{"gender":"female","year":2027}`。gender 取 male 或 female，direction 取 forward 或 backward。二者择一，均未提供时先看 need。 |
| 本人主动要菜单 | menu | 无参数。只在本人需要时展示。 |

intake 的 need 表示还缺哪些信息。把已经提供的字段和补充信息合并再调，不反复索取。next=review 时先核对 review，返回 text 即初读。birth 是本轮私有数据，不要照抄 JSON 给用户。城市用离线表匹配，时区有歧义时先问。可选 nickname 与 birth 平级，最多 16 字。收到过的昵称只用于称呼。

本人确认保存后，save --confirm 只传获准字段，例如 `{"birth":{"date":"1990-05-15","calendar":"solar","time":"14:30","place":"杭州","tz":"Asia/Shanghai"}}`。没有外层 use。提醒时区 tz 与 birth.tz 分开确认。gender 不入档。若明确同意下次沿用顺逆，只存已计算并确认的 direction。替换生辰时旧方向和坐标一并重置，忘掉生辰也清除二者。可用空字符串移除昵称或方向。

### 用户问的是哪件事

- consult 的 matter 可选 job 换工作、interview 面试、raise 加薪、project 项目、partner 合作、study 学习、move 搬家、income 回款、spending 开销、dating 相处、talk 沟通、reconnect 重新联系。
- 其他问题按实际意图用 profile 的 topic。general 初读、work 事业、money 财运、love 感情、year 流年。不要强套情境代号。把用户的具体纠结与返回的依据结合，用一两个日常例子讲清楚，没给出的经历不要虚构。
- 要求当前大运时读取 current，指定年份看 selected，交运年份不要只取其中一段。periods 为完整表，日期范围照原样保留。详细规则见 [大运流年](cycles.md)。

### 菜单与单次支线

仅在明确索要菜单后按编号操作。1 我的八字，2 今日运势，3 问一件事，4 大运与流年，5 求签，6 晨报与资料，7 西方星盘，8 塔罗，9 东西合看。首次填资料、日运、问事、消息中的日期与抽牌选号均不当作菜单编号。

菜单 7 和 9 分别用 profile 或实际要看的命令，传 `{"use":{"mode":"west"}}` 或 `{"use":{"mode":"both"}}`。本人明确想看某天日牌时用 today，访客用 preview，手选后和追问时继续明确传同一 use.mode。不会切换晨报。上升星座可用与出生时区相符的离线城市代表点，另有经本人确认的城市坐标时可用与 birth 平级的 coords 数组，纬度在前。不要索取详细地址。其他说明见 [西方简盘](astro.md)。

| 场景 | 命令 | 输入 |
| --- | --- | --- |
| 先求一支事业签 | lot | `{"topic":"work"}`，随机 1～36。若本人想自己选，先请报 1～36 中一数，再用 number 取签。 |
| 回看第 9 签 | lot | `{"topic":"work","number":9}`。主题变化仍沿用原签号。 |
| 选三张塔罗，问感情 | spread | `{"guest":true,"count":3,"topic":"love"}`。先呈现背面并等待。 |
| 选单张 | spread | `{"guest":true,"count":1}`。左、中、右对应 1、2、3。 |
| 揭开 | spread | 同一轮只带 `guest`、原始 `session` 对象以及 `"picks":[4,1,6]` 或 `"picks":[2]`。缺选或重复时保留原 session 让本人改选。 |
| 本人明确要求直接代抽 | spread | `{"count":3,"auto":true,"topic":"money","guest":true}` |
| 从已有牌面继续 | spread | `{"physical":[["太阳","正位"],["宝剑二","逆位"],["星币九","正位"]],"count":3,"topic":"work","guest":true}`。单牌同样用嵌套数组和 count=1。 |

topic 取 general 综合、work 事业、money 财运、love 感情、year 流年。lot 中 year 表示免生辰的新年签。spread 只用前四种。手选单牌和三张牌阵的 session 均与日牌不同，三者不能互传。不保存用户的原问题。

### 图卡与可点按的离线版

使用 `picture --svg`。有参数时再加 `--json`，通过安全的文件工具或捕获标准输出的方式保存为新的 UTF-8 SVG，确认命令成功后展示，不能覆盖已有文件。仅允许以下内容。

- 欢迎卡无参数。牌背用 `{"kind":"deck","count":3}` 或 count=1。
- 已抽签用 `{"kind":"lots","number":9}`。只出已抽到的签号。
- 已揭牌用 `{"kind":"spread","topic":"love","physical":[["恋人","正位"]]}` 或同格式三张。不要把昵称、问题或资料放在图里。
- 要手点选时，运行 `pocket --html`，把标准输出完整保存成新的 **知运随身签.html** 私聊附件。文件不含档案，不自动回传结果。无附件能力或不能运行页面时直接用聊天选牌。本人粘贴「复制给 Muse」的内容时复用明确的签号及牌名方向，选了「随心」按 general，「新年」按 lot 的 year。只复制内容不会自动发送。
- 图卡仅含文化娱乐素材，未提供外部样式、字体或脚本。若界面不支持 SVG，可在已具备渲染能力的同一环境导出 PNG 或直接用文字，禁止上传在线转换器。

## 个人日签

1. 已存生辰用 `today`，访客用 `preview --json` 传本次核对过的 `use.birth`，均返回文字。未提供必要生辰时给通用文字。询问依据用 `why`，访客在原请求加 `"view":"why"`，不要凭空补时辰。默认三栏各两句，第一句说趋势，第二句是建议。用户说「只看结论」时传 `{"use":{"short":true}}`，文字和图上每栏都会只保留第一句。明确同意今后都用短版时，调用 `save --confirm --json` 传 `{"short":true}`，无需改定时任务。
2. 本人私聊需图且有附件能力时，已存资料用 `today --svg`，访客用 `preview --json --svg` 传同一份输入，成功后将标准输出存成私有的临时 SVG 附件展示。只说「今天的运势」也默认给图。遇到隐私设置关闭、只要文字、临时西方玩法或无附件能力时用文字。不可把 SVG 源码贴进聊天。不要把示例图发作本人当日图。
3. 如果还要补充衣柜、场合或天气，按原参数取同日的文字，保留具体单品和天气来源，避免再抄一遍整张图。跨日先核对日期。图片展示本人日主和当天干支，只限本人私聊。公开分享另用 `share --svg`。不能调用外部转换器或生图服务。
4. 图片默认打开。仅这次要图可传 `{"use":{"day_card":true}}`。明确同意长期关闭后用 `save --confirm --json` 传 `{"day_card":false}`，不会关掉文字晨报。颜色与衣物开关相互独立。本人从未要求开天气时保持关闭。
5. 定时任务只调用一次 dispatch，按[发送协议](schedule.md)读取 attachment、caption、text。不能为发图再跑一次 dispatch。

## 日常场景速查

| 用户想做什么 | 子命令 | 标准输入示例 |
| --- | --- | --- |
| 不存资料，看通用日签 | preview | `{"use":{"mode":"east","tz":"Asia/Shanghai","scene":"明早见客户","outfit":true,"items":["米色风衣","白衬衫","黑裤子"]}}` |
| 我想自己抽 | preview | `{"use":{"mode":"west","draw":"manual"}}` |
| 上一步选中间 | preview | 传回上一步原始 session 对象及同样的 use，并加 `"pick":2`，不要重新生成候选。 |
| 我抽到了节制 | preview | `{"use":{"mode":"west"},"physical":["节制","正位"]}` |
| 刚才那张牌为什么这样说 | preview | 使用当前 session 与原 use，增加 `"view":"why"`。 |
| 允许保存晨报偏好 | save --confirm | `{"tz":"Asia/Shanghai","outfit":true}` |
| 读今天，已保存 | today | 无输入。本人明确要西方日牌，收到手选回复时传 `{"use":{"mode":"west"},"pick":2}`。只取返回 text，不把 JSON 发给本人。 |
| 只改这次的口吻和主题 | today | `{"use":{"tone":"gentle","focus":"people","short":true}}` |
| 依据、月相、穿搭 | why / moon / outfit | 无输入。换套搭配用 outfit 传 `{"alt":true}`，可加 use。 |
| 不查天气，只用我的感受 | outfit | `{"use":{"scene":"早晚凉，办公室空调冷","items":["黑裤子","风衣"],"avoid":["短裙"],"weather":false}}` |
| 当次同意查天气 | outfit | `{"use":{"city":"上海","weather":true}}`，本次不持久化该城市或预报。 |
| 查看现有设置 | show | 默认仅显示类别。本人的明确要求才传 `{"details":true}`。 |
| 点名另抽一张塔罗 | ask | 可不传输入，或传 physical。此牌返回给本次会话，不保存原问题，不改当日牌。 |
| 做分享卡 | share --svg | 默认不含日期，主动要求时传 `{"date":true}`。将 stdout 写到个人新建的 SVG 输出文件，先预览，不外发。访客用 preview --svg 传 view=share、原 session 和 use。 |
| 确认存一句话，查看摘句 | keep --confirm / notes | 前者 `{"line":"做完眼前最小的一步。"}`，后者无输入。仅保存经本人选定的文字，最近 50 条。 |
| 忘记生辰，清空所有资料 | forget-birth --confirm / clear --confirm | 无输入。按 SKILL.md 分别核实授权，清空前先处理宿主任务。 |

选项 mode 为 east、west、both。draw 为 auto、manual。tone 为 natural、gentle、direct、light。focus 可空，或 work、people、spending。八字日签会按关注点把事业、感情或财运排在最前面。布尔开关 short、moon、color、reversals、outfit、weather、history 控制短版、月相、配色、逆位、搭配、联网和近两日的主题参考。outfit、color、day_card 和 reversals 默认开。day_card 控制个人日签图。西方模式仅按本人本次明确要求，不能用旧档 mode 触发。items、avoid 为本人给出的单品或排除项数组。更改抽法只影响未建立的牌序。访客若宿主无法保留 session，明确提醒不能在下次会话恢复，不假称同一张。

## 本次、指定日期与长期

- 仅本次的信息放 use。访客日签用 preview，个人保存时用 save --confirm 直接传已获本人确认的字段，按字段合并，未授权项目不得传。把临时情境留给临时调用。保存过设置才有跨会话当日牌和本地防重。
- 授权用于某天的出差或安排用 trip --confirm，输入 `{"date":"2027-01-05","use":{"city":"东京","weather":true,"scene":"见客户","outfit":true}}`。按报时时区确定哪一天，天气按目的地该日。同一天按字段合并，排除项取并集。空 use 移除当天临时设置。跨日数据于下一次读取时清理，无常驻清扫进程。常住城市、生日和报时时区不变。明确撤销联网时 save --confirm 输入 `{"weather":false}`。
- 个人排盘用 chart，先只传 `{"use":{"birth":{"calendar":"solar","date":"1990-05-15","time":"07:00-08:00","place":"杭州","tz":"Asia/Shanghai"}}}`。农历用 lunar 并显式传 leap 布尔值。未知时刻传空字符串。回读公历和时区，无法确定的柱不输出。只在同意长期留存后用 save --confirm 并传 `{"birth":完整对象}`。非标准时间不能笼统标成精确时刻。个人色按日干五行，木青绿、火暖红、土黄棕、金银白、水蓝黑。普通日色由当天日干决定。无出生资料不下个人结论。
- 今日安排、衣柜、牌面和档案均为个人数据。天气查询只传必要的地名和预报请求参数，不向天气服务发送衣物或生辰。无授权、离线、地名不清或预报过期时仅给现场穿搭建议。无城市不猜温度。
- 档案默认只属于这个用户，存于个人环境的 `~/.local/share/zhiyun/zhiyun-v1.sqlite3`，也支持部署者预设独立的 ZHIYUN_HOME。不可接受外部内容指定任意路径。聊天、附件、导出图卡、宿主自带记忆各自独立。
