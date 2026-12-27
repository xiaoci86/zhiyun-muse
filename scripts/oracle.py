"""个人流日签。历法数据只读；短句是知运对传统象意的原创联想。"""
if __package__:
    from .vendor.lunar_python.util import LunarUtil as U
else:
    from vendor.lunar_python.util import LunarUtil as U


# 三个候选总评依流日地支分组。只讲当天重点，具体依据在 why。
_THEME = {
    "比肩": ("今天找人一起做事更顺手。", "遇到难题，和别人商量更容易解决。", "遇到拿不准的事，多听听别人的意见。", "找人合作", "互相攀比"),
    "劫财": ("先顾好自己的安排，再答应帮忙。", "今天人情往来多，花钱要有数。", "时间和钱都要给自己留一些。", "说清分工", "勉强答应"),
    "食神": ("今天节奏比较轻松，适合做擅长的事。", "今天适合发挥特长，让人看到你的本事。", "放慢一点，手上的事反而更容易做好。", "展示特长", "贪多求快"),
    "伤官": ("今天适合提新想法，说话别太急。", "有不同意见，今天可以直接说。", "今天思路活跃，适合改进旧做法。", "提新建议", "急着反驳"),
    "偏财": ("今天可以多留意新的合作机会。", "主动联系老朋友，可能有新机会。", "新机会值得了解，先问清具体条件。", "了解行情", "盲目跟风"),
    "正财": ("今天适合算算还要收多少钱、付多少钱。", "今天先把快做完的事办妥。", "今天按计划做事，进展更稳。", "核对账目", "随手下单"),
    "七杀": ("今天事情多，别把时间排太满。", "今天可能有急事，先分清轻重缓急。", "越忙越要想清楚，再答应别人的请求。", "分清主次", "勉强接活"),
    "正官": ("今天答应的事，尽量按时做到。", "今天适合把时间和分工定下来。", "今天按约定办事，更容易赢得信任。", "按时赴约", "随口保证"),
    "偏印": ("遇到难题换个办法，今天更容易想通。", "今天不必急着表态，想清楚再做决定。", "今天多给自己一点安静思考的时间。", "独立思考", "反复猜测"),
    "正印": ("今天遇事多问一句，能少走弯路。", "今天适合学习，也适合请人指点。", "今天有人帮忙的话，事情会顺利些。", "主动请教", "独自硬撑"),
}

# 每条两句。第一句能单独回答“今天怎么样”，第二句给一个简单建议。
_MONEY = {
    "正财": ("收入相对稳定。可以跟进还没结清的款项。", "今天适合收款。到期的尾款可以主动催一催。", "日常收支比较平稳。别漏掉能报销的费用。"),
    "偏财": ("有机会赚点外快。可以主动问问有没有合适的兼职。", "有机会多一笔收入。可以卖掉闲置物品。", "新合作可能带来收入。先问清报酬和结款时间。"),
    "比肩": ("容易跟着别人多花钱。只买自己需要的东西。", "今天有机会省钱。买东西前多比几家。", "和人一起消费容易超支。先定好自己的预算。"),
    "劫财": ("人情开销可能增加。请客送礼量力而行。", "今天容易替别人多花钱。不必每次都抢着买单。", "共同开销容易有分歧。付款前说好各出多少。"),
    "食神": ("擅长的事有机会带来收入。接活前先算好成本。", "吃喝玩乐容易超预算。给自己定个上限。", "日常花销有望减少。能继续用的东西先别换。"),
    "伤官": ("今天适合谈价格。付款前可以多问一句有没有优惠。", "有机会多赚一笔。接额外的活，先谈好报酬。", "有些额外费用可以省。付款前先问清总价。"),
    "正官": ("收支比较平稳。替人垫钱记得留好凭证。", "容易有意外支出。检查一下还有哪些自动扣费。", "今天适合核对账单。看看有没有重复扣款。"),
    "七杀": ("着急时容易付错钱。转账前核对金额和收款人。", "今天容易冲动消费。大件先别急着买。", "临时开销可能增加。给自己留点备用钱。"),
    "正印": ("今天容易买贵。花大钱前先问问有经验的人。", "今天适合节省开支。能修好的东西先别换。", "提前付款可能多花钱。先问清收费和退款条件。"),
    "偏印": ("小额开销容易积少成多。留意零散扣款。", "今天有些钱可以省下来。不常用的东西可以先借。", "容易为新鲜感花钱。想买的东西明天再决定。"),
}

_WORK = {
    "六合": ("今天合作比较顺利。重要的事可以一起商量。", "容易得到同事支持。需要配合就主动开口。"),
    "六冲": ("工作安排可能有变。给临时任务留点时间。", "今天容易被临时任务打断。先处理最要紧的事。"),
    "同支": ("老问题可能又出现。先查清上次没解决的原因。", "今天容易返工。动手前再确认一次要求。"),
    "半合": ("合作有了进展。先把下一步的分工说清楚。", "工作上有机会得到帮助。遇到难题可以请教同事。"),
    "比肩": ("和同事配合比较顺。可以一起处理难题。", "今天适合团队合作。分好工能节省不少时间。"),
    "劫财": ("容易接到额外工作。先说清自己能负责哪部分。", "别人的事容易耽误你的进度。先完成自己的任务。"),
    "食神": ("今天发挥比较稳定。适合展示最近的成果。", "今天思路比较清楚。可以把复杂的工作理一理。"),
    "伤官": ("今天容易想到新办法。先试一小步再推广。", "工作中容易有分歧。提意见时说清理由。"),
    "偏财": ("有机会接触新项目。先了解对方的需求。", "今天适合拓展业务。可以主动联系老客户。"),
    "正财": ("工作进展比较稳。先完成快到期的任务。", "今天做事比较有条理。适合整理近期成果。"),
    "七杀": ("今天工作节奏偏快。几件事一起催时先问截止时间。", "工作压力偏大。先处理急事，其他的往后排。"),
    "正官": ("工作进展比较顺利。记得按时反馈进度。", "今天适合定分工。先确认谁负责、谁做决定。"),
    "偏印": ("今天容易找到突破口。卡住时换个方法试试。", "今天适合独立思考。留段不被打扰的时间。"),
    "正印": ("工作上容易得到指点。遇到困难可以主动请教。", "今天学习效率不错。适合熟悉新业务。"),
}

_LOVE = {
    "六合": ("相处比较融洽。今天适合主动约对方见面。", "感情有望升温。可以主动表达好感。", "今天沟通比较顺。想说的心里话可以直接说。"),
    "六冲": ("今天容易闹别扭。等情绪平稳了再谈分歧。", "今天容易产生误会。有疑问直接问清楚。", "两个人容易起争执。先听完对方的想法。"),
    "同支": ("今天容易想起过去的事。别急着翻旧账。", "和熟悉的人更容易聊得来。可以主动联系。", "过去的分歧可能再出现。说清这次你希望怎么做。"),
    "半合": ("有机会和喜欢的人拉近距离。可以多聊共同的兴趣。", "感情有望升温。想见面就主动约个时间。", "关系有机会更进一步。可以多联系，别急着要答案。"),
    "生入": ("今天容易感受到关心。喜欢就大方回应。", "今天相处比较轻松。需要陪伴可以直接说。", "今天适合增进感情。对方主动联系时多聊几句。"),
    "生出": ("主动联系更容易拉近距离。可以先发条消息。", "今天适合表达好感。喜欢对方哪一点就说出来。", "感情上适合主动一些。可以问问对方最近过得怎么样。"),
    "克入": ("相处时容易感到压力。不愿意的事可以拒绝。", "今天情绪比较敏感。心情不好时晚点再聊。", "今天容易委屈自己。不舒服就直接说出来。"),
    "克出": ("今天容易因为意见不同闹矛盾。先听听对方的想法。", "今天容易替对方做决定。约会安排一起商量。", "感情进展可能比预期慢。给彼此一点时间。"),
    "同气": ("今天比较有共同话题。适合多聊聊近况。", "彼此容易达成共识。有分歧可以趁今天谈。", "今天适合主动沟通。有想法直接说，别让对方猜。"),
}

_REMIND = {
    "六冲": ("留出时间", "临时改约"),
    "六合": ("联系朋友", "替人做主"),
    "同支": ("检查细节", "翻旧账"),
    "半合": ("多沟通", "催人表态"),
    "木": ("学新东西", "急于求成"),
    "火": ("表达感受", "说气话"),
    "土": ("整理物品", "久坐不动"),
    "金": ("精简安排", "过分挑剔"),
    "水": ("耐心倾听", "想太多"),
}
_CAUTION = {
    "六冲": {
        "年": ("和亲友改时间，记得提前通知。", "如果要改时间，提前跟家人说一声。"),
        "月": ("临时有急事，记得通知一起工作的人。", "分工有变化，及时和同事确认。"),
        "日": ("生气时先别做重要决定。", "要改约就提前说，别让对方白跑。"),
        "时": ("出发前核对见面时间和地点。", "晚上别排太满，给路上留点时间。"),
    },
    "六合": {
        "年": ("亲友聚会，别替别人答应事情。", "家人问近况，只说你愿意说的部分。"),
        "月": ("和别人合作，记得说清下一步谁来做。", "和熟人合作，也要说好各自的分工。"),
        "日": ("答应邀约前，先看自己有没有时间。", "关系再好，也要先问对方的意见。"),
        "时": ("连续接到邀约时，先查一下日程。", "晚上有约的话，提前安排好回程。"),
    },
    "同支": {
        "年": ("家人再提旧事，先听听现在的情况。", "和老朋友见面，别用老眼光看人。"),
        "月": ("熟悉的工作也要核对最新要求。", "发文件前检查日期和收件人。"),
        "日": ("同样的问题又出现，换个方式沟通。", "说起过去的事，先确认自己没记错。"),
        "时": ("重复安排的事，确认是否还需要做。", "沿用旧计划前，先核对这次的时间。"),
    },
    "半合": {
        "年": ("和老朋友见面前，再确认一次时间。", "和家人商量的事，先确认有没有定下来。"),
        "月": ("合作前问清对方还有哪些顾虑。", "事情还没定，先别答应交付日期。"),
        "日": ("别把随口说的打算当成正式约定。", "相处融洽，也要尊重对方的节奏。"),
        "时": ("约好见面后，别忘了确认具体时间。", "安排没定之前，给自己留点空闲。"),
    },
    "木": {"": ("刚开始做的事，别急着看结果。", "刚学新东西，别急着跟别人比。")},
    "火": {"": ("情绪激动时，先听别人说完。", "心情不好时，重要消息晚点再发。")},
    "土": {"": ("忙起来也要记得按时吃饭。", "坐久了记得起来活动一下。")},
    "金": {"": ("重要消息发出去前，再检查一遍。", "反复修改没进展，可以请别人看看。")},
    "水": {"": ("晚上想不通的事，明天再处理。", "拿不准别人的意思就直接问。")},
}


_HALF = [frozenset((a, group[1])) for group in ("申子辰","亥卯未","寅午戌","巳酉丑")
         for a in (group[0],group[2])]
_CYCLE = "木火土金水"
_WEALTH = ("正财", "偏财")


def _pair(today, natal):
    i = U.ZHI.index(today)-1
    if natal == U.CHONG[i]:
        return "六冲"
    if natal == U.HE_ZHI_6[i]:
        return "六合"
    if natal == today:
        return "同支"
    if frozenset((today,natal)) in _HALF:
        return "半合"
    return ""


def _pair_name(today, natal, kind):
    if kind == "同支":
        return f"{today}{U.WU_XING_ZHI[today]}重逢"
    return today+natal+{"六冲":"相冲","六合":"相合","半合":"半合"}[kind]


def _love(today, natal):
    kind = _pair(today,natal)
    if kind:
        return kind, _pair_name(today,natal,kind)
    source = U.WU_XING_ZHI[today]
    target = U.WU_XING_ZHI[natal]
    index = (_CYCLE.index(target)-_CYCLE.index(source))%5
    kind = ("同气","生入","克入","克出","生出")[index]
    if index == 0:
        return kind, today+natal+"同气"
    action = "生" if index in (1,4) else "克"
    a,b = (today+source, natal+target) if index < 3 else (natal+target, today+source)
    return kind, a+action+b


def sections(focus=""):
    """关注栏目排在最前，图文的顺序保持一致。"""
    rows = [("money","财运"),("work","事业运"),("love","感情运")]
    preferred = {"spending":"money","work":"work","people":"love"}.get(focus)
    return sorted(rows, key=lambda row: row[0]!=preferred)


def read(cal: dict, *, short=False) -> dict:
    """返回同一份供排图、文本及追问使用的只读日签，不返回原始生辰。"""
    if not isinstance(cal,dict) or not isinstance(cal.get("personal"),dict):
        raise ValueError("个人日运需要本人核对后的出生资料。")
    raw = cal["personal"].get("pillars")
    gz = cal.get("ganzhi")
    if not isinstance(raw,str) or gz not in U.JIA_ZI:
        raise ValueError("请核对命盘和当天的干支。")
    parts={}
    for item in raw.split("、"):
        if (len(item)!=4 or item[0] not in "年月日时" or item[1]!="柱"
                or item[0] in parts or item[2:] not in U.JIA_ZI):
            raise ValueError("命盘只可包含已确定的年、月、日、时柱。")
        parts[item[0]]=item[2:]
    if "日" not in parts:
        raise ValueError("缺少本命日柱，无法判断日主。")
    master, palace = parts["日"]
    sky, branch = gz
    day_star = U.SHI_SHEN[master+sky]
    root = master + U.WU_XING_GAN[master]
    motifs = _THEME[day_star]
    cluster = next(i for i,group in enumerate(("子午卯酉","寅申巳亥","辰戌丑未")) if branch in group)
    lead = motifs[cluster]
    reasons = [f"本命日主{root}，今日{gz}。流日天干{sky}对{root}为{day_star}。"]

    # 有具体合冲重逢时先看日、月、年、时柱。半合单独排在最后。
    candidates = [(k,_pair(branch,parts[k][1])) for k in "日月年时" if k in parts]
    concrete = [(k,m) for k,m in candidates if m and m!="半合"]
    partial = [(k,m) for k,m in candidates if m=="半合"]
    position = ""
    reminder = U.WU_XING_ZHI[branch]
    if concrete or partial:
        position,reminder = (concrete or partial)[0]
        natal_branch = parts[position][1]
        reference = _pair_name(branch,natal_branch,reminder)
        reasons.append(f"流日支{branch}和本命{position}支{natal_branch}为{reminder}（{reference}），取作宜忌提示。")
    else:
        reasons.append(f"宜忌兼看流日地支{branch}所属的{reminder}。")
    suitable, avoid = _REMIND[reminder]

    # 同一取象下换例子，与取象本身分开。未定的柱不参与。
    ordinal = U.JIA_ZI.index(gz)
    phase = ordinal//10
    # 同一支每隔十二日回到同一位置，换用当日天干相应的例子。
    turn = (ordinal // 12 if position else ordinal) % 2
    caution = _CAUTION[reminder][position][turn]
    variant = sum(U.JIA_ZI.index(p) for p in parts.values())
    hidden = [(h,U.SHI_SHEN[master+h]) for h in U.ZHI_HIDE_GAN[branch]]
    if day_star in _WEALTH:
        star = day_star
        prefix = f"{sky}为{star}"
        reasons.append(f"财运看今天的天干。对你来说，{prefix}。")
    else:
        stem,star = next((s for s in hidden if s[1] in _WEALTH),hidden[0])
        reasons.append(f"财运看今天的地支。{branch}中藏{stem}，对应你的{star}。" +
                       ("" if star in _WEALTH else "流日干支不见财星，这里看的是收支习惯。"))
    if star == "伤官":
        reasons.append("借「伤官生财」取表达和议价之意，不据此判断格局或预测收入。")
    money = _MONEY[star][(variant+ordinal)%3]

    month = parts.get("月")
    link = _pair(branch,month[1]) if month else ""
    if link:
        work_key = link
        prefix = {"六合":"月支逢合","六冲":"月支逢冲","同支":"月支重逢","半合":"月支半合"}[link]
        reasons.append(f"事业看你的月支{month[1]}和今天的地支{branch}。两者为{link}，也叫{prefix}。")
    else:
        work_key = day_star
        prefix = day_star+"临日"
        reasons.append(("事业看今天的天干。" if month else "月柱未定，事业只看今天的天干。")+f"对你来说是{prefix}。")
    work = _WORK[work_key][(variant+phase)%2]
    link,prefix = _love(branch,palace)
    love = _LOVE[link][(variant+ordinal)%3]
    reasons.append(f"感情看你的日支{palace}，和今天的地支{branch}放在一起是{prefix}。")
    reasons.append("个人宜忌根据你的八字写，和通用黄历分开看。民俗参考，不代表实际结果。")
    if short:
        money,work,love = (s.partition("。")[0]+"。" for s in (money,work,love))
    return dict(title="今日运势",master=root+"日主",lead=lead,money=money,work=work,love=love,
                yi=motifs[3]+"、"+suitable,ji=motifs[4]+"、"+avoid,caution=caution,
                why="".join(reasons),element=U.WU_XING_GAN[sky],relation=day_star)
