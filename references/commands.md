# 给 Muse 的调用手册

使用当前安装目录，以下的命令名均接在 `python3 -B scripts/zhiyun.py` 后。输出 JSON，唯独 `--svg` 直接输出图卡源。表中有输入时加 `--json`，用进程的标准输入传入 UTF-8 JSON 对象，避免将私人内容拼成 shell 命令。下列均为虚构示例，禁止照搬到真实档案。退出码非零、error 或缺必要字段时停止，不能把错误栈发作晨报。调用一次，等待结果，再走下一步。

## 场景速查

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
