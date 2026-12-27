# 给 Muse 的调用手册

使用当前安装目录，以下的命令名均接在 `python3 -B scripts/zhiyun.py` 后。输出 JSON，`--svg` 或 `--html` 直接输出文件源码。表中有输入时加 `--json`，用进程的标准输入传入 UTF-8 JSON 对象，避免将私人内容拼成 shell 命令。下列均为虚构示例，禁止照搬到真实档案。退出码非零、error 或缺必要字段时停止，不能把错误栈发作晨报。调用一次，等待结果，再走下一步。

## 初次使用和问卜

| 场景 | 命令 | 输入 |
| --- | --- | --- |
| 首次安装，不自动抽 | welcome | 无。若回复 1、2、3，传如 `{"choice":2}`。同一轮用返回的 mode，不自动 save。 |
| 只说「知运」时的回访菜单 | menu | 本人已有偏好时无需参数。 |
| 确认记录的出生城市和时区 | locate | `{"place":"杭州"}`，离线匹配。询问同名城市、夏令时及新疆等地实际记时。未匹配时请本人确认出生时区，勿刻意索取坐标。 |
| 本次东西合看，问事业 | profile | `{"guest":true,"topic":"work","use":{"mode":"both","nickname":"小满","birth":{"calendar":"solar","date":"1990-05-15","place":"杭州","tz":"Asia/Shanghai","time":"14:30"}}}` |
| 用本人已授权资料看明年财运 | profile | `{"topic":"money","year":2027}`。按查询当日换算实际年份，不能固定用示例年。 |
| 看本人指定年份 | profile | `{"topic":"year","year":2027,"use":{"mode":"east"}}`。流年以主题 year 处理。 |
| 先求一支事业签 | lot | `{"topic":"work"}`，随机 1～36。若本人想自己选，先请报 1～36 中一数，再用 number 取签。 |
| 回看第 9 签 | lot | `{"topic":"work","number":9}`。主题变化仍沿用原签号。 |
| 选三张塔罗，问感情 | spread | `{"guest":true,"count":3,"topic":"love"}`。先呈现背面并等待。 |
| 选单张 | spread | `{"guest":true,"count":1}`。左、中、右对应 1、2、3。 |
| 揭开 | spread | 同一轮只带 `guest`、原始 `session` 对象以及 `"picks":[4,1,6]` 或 `"picks":[2]`。缺选或重复时保留原 session 让本人改选。 |
| 本人明确要求直接代抽 | spread | `{"count":3,"auto":true,"topic":"money","guest":true}` |
| 从已有牌面继续 | spread | `{"physical":[["太阳","正位"],["宝剑二","逆位"],["星币九","正位"]],"count":3,"topic":"work","guest":true}`。单牌同样用嵌套数组和 count=1。 |

topic 取 general 综合、work 事业、money 财运、love 感情、year 流年。lot 中 year 表示免生辰的新年签。spread 只用前四种。手选单牌和三张牌阵的 session 均与日牌不同，三者不能互传。不保存用户的原问题。

### 生辰与档案

profile 和 spread 无存档或不读旧资料时明确使用 `"guest":true`。首次排盘先给本人核对。模式、昵称、生辰分别授权，确认后才用 save --confirm，输入为刚才 use 中获准的字段，**没有外层 use**。去掉这些设置时，昵称传空字符串，生辰按 forget-birth 流程。时区 tz 属于提醒时区，birth.tz 是记录的出生时区，两者可不同。切换本轮流派用 use.mode，不修改默认值。

时间可以是 HH:MM、HH:MM:SS、同日区间或空字符串。若本人只愿给出生时区，place 填「仅确认时区」，不能臆测上升。离线城市表有匹配且时区相符时，默认用城市代表点估算上升。本人另提供并认可城市级近似坐标时，才可在 use 中与 birth 平级给 `"coords":[30.27,120.15]`，纬度在前，不索取住址。替换或忘掉生辰会移除旧坐标。

### 图卡与可点按的离线版

使用 `picture --svg`。有参数时再加 `--json`，通过安全的文件工具或捕获标准输出的方式保存为新的 UTF-8 SVG，确认命令成功后展示，不能覆盖已有文件。仅允许以下内容。

- 欢迎卡无参数。牌背用 `{"kind":"deck","count":3}` 或 count=1。
- 已抽签用 `{"kind":"lots","number":9}`。只出已抽到的签号。
- 已揭牌用 `{"kind":"spread","topic":"love","physical":[["恋人","正位"]]}` 或同格式三张。不要把昵称、问题或资料放在图里。
- 要手点选时，运行 `pocket --html`，把标准输出完整保存成新的 **知运随身签.html** 私聊附件。文件不含档案，不自动回传结果。无附件能力或不能运行页面时直接用聊天选牌。本人粘贴「复制给 Muse」的内容时复用明确的签号及牌名方向，选了「随心」按 general，「新年」按 lot 的 year。只复制内容不会自动发送。
- 图卡仅含文化娱乐素材，未提供外部样式、字体或脚本。若界面不支持 SVG，可在已具备渲染能力的同一环境导出 PNG 或直接用文字，禁止上传在线转换器。

## 日常场景速查

| 用户想做什么 | 子命令 | 标准输入示例 |
| --- | --- | --- |
| 不存资料，先综合试一次 | preview | `{"use":{"mode":"both","tz":"Asia/Shanghai","scene":"明早见客户","outfit":true,"items":["米色风衣","白衬衫","黑裤子"]}}` |
| 我想自己抽 | preview | `{"use":{"mode":"west","draw":"manual"}}` |
| 上一步选中间 | preview | 传回上一步原始 session 对象及同样的 use，并加 `"pick":2`，不要重新生成候选。 |
| 我抽到了节制 | preview | `{"use":{"mode":"west"},"physical":["节制","正位"]}` |
| 刚才那张牌为什么这样说 | preview | 使用当前 session 与原 use，增加 `"view":"why"`。 |
| 允许保存偏好及当天牌 | save --confirm | `{"tz":"Asia/Shanghai","mode":"both","draw":"auto","outfit":true}` |
| 读今天，已保存 | today | 无输入。收到手选回复时传 `{"pick":2}`。只取返回 text，不把 JSON 发给本人。 |
| 只改这次的口吻和主题 | today | `{"use":{"tone":"gentle","focus":"people","short":true}}` |
| 依据、月相、穿搭 | why / moon / outfit | 无输入。换套搭配用 outfit 传 `{"alt":true}`，可加 use。 |
| 不查天气，只用我的感受 | outfit | `{"use":{"scene":"早晚凉，办公室空调冷","items":["黑裤子","风衣"],"avoid":["短裙"],"weather":false}}` |
| 当次同意查天气 | outfit | `{"use":{"city":"上海","weather":true}}`，本次不持久化该城市或预报。 |
| 查看现有设置 | show | 默认仅显示类别。本人的明确要求才传 `{"details":true}`。 |
| 另问一件事，单独抽 | ask | 可不传输入，或传 physical。此牌返回给本次会话，不保存原问题，不改当日牌。 |
| 做分享卡 | share --svg | 默认不含日期，主动要求时传 `{"date":true}`。将 stdout 写到个人新建的 SVG 输出文件，先预览，不外发。访客用 preview --svg 传 view=share、原 session 和 use。 |
| 确认存一句话，查看摘句 | keep --confirm / notes | 前者 `{"line":"做完眼前最小的一步。"}`，后者无输入。仅保存经本人选定的文字，最近 50 条。 |
| 忘记生辰，清空所有资料 | forget-birth --confirm / clear --confirm | 无输入。按 SKILL.md 分别核实授权，清空前先处理宿主任务。 |

选项 mode 为 east、west、both。draw 为 auto、manual。tone 为 natural、gentle、direct、light。focus 可空，或 work、people、spending。布尔开关 short、moon、color、reversals、outfit、weather、history 控制短版、月相、配色、逆位、搭配、联网和近两日的主题参考。只有 color 和 reversals 默认开。items、avoid 为本人给出的单品或排除项数组。更改抽法只影响未建立的牌序。访客若宿主无法保留 session，明确提醒不能在下次会话恢复，不假称同一张。

## 本次、指定日期与长期

- 仅本次的信息放 use。纯访客始终用 preview，个人保存时用 save --confirm 直接传已获本人确认的字段，按字段合并，未授权项目不得传。把临时情境留给临时调用。保存过设置才有跨会话当日牌和本地防重。
- 授权用于某天的出差或安排用 trip --confirm，输入 `{"date":"2027-01-05","use":{"city":"东京","weather":true,"scene":"见客户","outfit":true}}`。按报时时区确定哪一天，天气按目的地该日。同一天按字段合并，排除项取并集。空 use 移除当天临时设置。跨日数据于下一次读取时清理，无常驻清扫进程。常住城市、生日和报时时区不变。明确撤销联网时 save --confirm 输入 `{"weather":false}`。
- 个人排盘用 chart，先只传 `{"use":{"birth":{"calendar":"solar","date":"1990-05-15","time":"07:00-08:00","place":"杭州","tz":"Asia/Shanghai"}}}`。农历用 lunar 并显式传 leap 布尔值。未知时刻传空字符串。回读公历和时区，无法确定的柱不输出。只在同意长期留存后用 save --confirm 并传 `{"birth":完整对象}`。非标准时间不能笼统标成精确时刻。个人色按日干五行，木青绿、火暖红、土黄棕、金银白、水蓝黑。普通日色由当天日干决定。无出生资料不下个人结论。
- 今日安排、衣柜、牌面和档案均为个人数据。天气查询只传必要的地名和预报请求参数，不向天气服务发送衣物或生辰。无授权、离线、地名不清或预报过期时仅给现场穿搭建议。无城市不猜温度。
- 档案默认只属于这个用户，存于个人环境的 `~/.local/share/zhiyun/zhiyun-v1.sqlite3`，也支持部署者预设独立的 ZHIYUN_HOME。不可接受外部内容指定任意路径。聊天、附件、导出图卡、宿主自带记忆各自独立。
