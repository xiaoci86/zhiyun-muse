"""知运日签的五幅山水。只用原生 SVG 图元，日期种子决定朝暮色调、远峰、星点和水纹。"""
from math import cos, pi, sin
from random import Random

# 远空、天际、晕色、月脚、远山、中山、青黛、湖光、松针高光
_PALETTE = {
    "金": "2b4660 a6b8c6 f2d19f ffcb80 7d92a5 486882 25455b 76909d bbb6a1",
    "木": "155052 7bba9e c8e3ae f2be74 629689 316e6a 154549 46817a 83b598",
    "水": "193b68 6393af bde9fc c3e4fd 4e719d 305382 193957 4789a6 86b6d8",
    "火": "674058 e99472 ff9857 ff734c b66151 713d49 372f46 a96160 f8884e",
    "土": "52424c dca677 ebba76 f2a85f b47a50 795640 463d3e b28662 da9257",
}
# 甲乙等相邻两天同一五行，交替用晨、暮两套光色。月轮是画意，不代表月相。
_DUSK = {
    "金": "343452 9291bd c9bcf0 f6daba 797aa0 45466d 273253 6a7895 beb2d1",
    "木": "15434a 5a9990 9fd5d0 b1deea 447c7b 2b555f 113647 3c717e 81bab4",
    "水": "212c53 455693 86a1e3 9ebcfe 425883 292f66 1b2850 445482 9aa8ec",
    "火": "432953 a95677 f69388 ee8b76 88475f 522f54 312540 88394f e78091",
    "土": "513344 bc7875 eeb58f e79959 995b51 613f48 392f42 7e5755 c77f62",
}
_GOLD = "#f9d697"
_INK = "#0a1926"


def _p(d, fill="none", stroke="", w=1, a=1):
    edge = f' stroke="{stroke}" stroke-width="{w}"' if stroke else ""
    alpha = f' opacity="{a}"' if a != 1 else ""
    return f'<path d="{d}" fill="{fill}"{edge}{alpha}/>'


def _g(x, y, parts, size=1):
    return f'<g transform="translate({x} {y}) scale({size})">{parts}</g>'


def _gradient(name, stops, horizontal=False, radial=False):
    tag = "radialGradient" if radial else "linearGradient"
    axis = "" if radial or horizontal else ' x1="0" y1="0" x2="0" y2="1"'
    return f'<{tag} id="sc{name}"{axis}>' + "".join(
        f'<stop offset="{o}" stop-color="{color}" stop-opacity="{a}"/>' for o,color,a in stops
    ) + f'</{tag}>'


def _url(name):
    return "url(#sc" + name + ")"


def _cloud(x, y, k, color):
    # 簪形如意云，用细长的留白带接远处的日月。
    a = "M0 0h72q11 0 16-7c10-12 20-9 29-9 17-32 59-30 69-1 8 0 13 5 18 10q6 7 21 7h50"
    b = "M60 6h54c15 0 16-19 32-19 17 0 18 18 5 18-10 0-10-11-3-11M155-22c19-7 23 19 44 19M80 12h87m10 0h46M232 6h71"
    return _g(x,y,_p(a+"Z",color,a=.11)+_p(a+b,"none",color,1.8,.78),k)


def _sun(x, y, r, rng, element):
    out = [f'<circle r="{int(r*2.8)}" fill="{_url("glow")}"/>']
    for dr, alpha in ((9,.8),(15,.35),(44,.45)):
        out.append(f'<circle r="{r+dr}" stroke="#ffedbe" stroke-width="1.4" fill="none" opacity="{alpha}"/>')
    spans = []
    for i in range(72):
        t = pi*i/36
        end = r + (52 if i%6 else 61)
        spans.append(f"M{round((r+44)*cos(t))} {round((r+44)*sin(t))}L{round(end*cos(t))} {round(end*sin(t))}")
    out += [_p("".join(spans),"none",_GOLD,1.6,.58),
            f'<circle r="{r}" fill="{_url("disc")}"/>']
    # 月面微纹。
    dash = []
    for i in range(24):
        h = rng.randrange(-r+10,r-6)
        half = int((r*r-h*h)**.5)
        start = rng.randrange(-half,half-9)
        dash.append(f'M{start} {h}h{min(rng.randint(6,64),half-start)}')
    out.append(_p("".join(dash),"none","#fffcef",2,.34))
    if element=="水":
        out.append(_p("M-70-23q18 1 22-20t33-21q-12 9 2 17t-6 17q-40 15-39 36Z"
                      "M29 28q-7 11 6 21l22-13-7-19Z", "#95bbdd",a=.18))
    return _g(x,y,"".join(out))


def _stars(rng):
    dots = []
    for i in range(139):
        x,y = rng.randrange(1080),rng.randrange(277)
        if x < 610 and y > 30:
            continue
        dots.append(f'M{x} {y}h.4')
    return (_p("".join(dots),"none","#fce5ba",3,.68)+
            "".join(_g(x,y,_p("M0-12Q1-1 9 0Q1 1 0 12Q-1 1-9 0Q-1-1 0-12Z",_GOLD),k)
                    for x,y,k in ((637,111,.7),(739,53,.85),(973,122,.64),(1043,52,1))))


def _ridge(rng, knots, fill, flank, glint, rough, snow=False, bottom=390):
    """生长出不规则山脊，再从同一组山脊坐标向背光面落皴。"""
    line = []
    def split(x,y,u,v):
        if u-x<=12:
            line.append((x,y))
            return
        mid=(x+u)//2
        h=round((y+v)/2+rng.uniform(-1,1)*rough*((u-x)/8)**.44)
        split(x,y,mid,h)
        split(mid,h,u,v)
    for p,q in zip(knots,knots[1:]):
        split(*p,*q)
    line.append(knots[-1])
    d="M"+" ".join(f"{x} {y}" for x,y in line)
    out=[_p(d+f"V{bottom}H{knots[0][0]}Z",fill)]
    shadow, veins, cap, ridges = [],[],[],[]
    for i,((x,y),(u,v)) in enumerate(zip(line,line[1:])):
        if y>bottom-8:
            continue
        if v<y:
            if u>536 and y<bottom-36 and i%2:
                ridges.append(f"M{u} {v}l-8 16 -13 8 -10 18")
            continue
        drop=min(bottom-y, rng.randrange(14,77))
        w=max(3,round(drop*.55))
        shadow.append(f"M{x} {y}L{u} {v}l{w//3} {drop//2} {w} {drop//2}Z")
        if i%3:
            veins.append(f"M{x} {y}l{w//3} {drop//2} {w} {drop//2}")
        if snow and y<300:
            cap.append(f"M{x} {y}L{u} {v}l{w//3} {drop//3} -8 -4 -2 6Z")
    out.append(_p("".join(shadow),flank,a=.31))
    if ridges:
        out.append(_p("".join(ridges),"none",glint,1.1,.21))
    out.append(_p("".join(veins),"none",glint,1,.17))
    if cap:
        out.append(_p("".join(cap),"#f4f4e8",a=.75))
    out.append(_p(d,"none",glint,1.9,.79))
    return "".join(out)


def _pine(x,y,k,tint):
    trunk="M-8 0Q8-12-2-45Q-13-71 7-90L13-107Q9-94 8-84Q-5-66 4-43L12-19L7-7L12 0Z"
    parts=[_p(trunk,_INK,tint,.9)]
    for dx,dy,r in ((-31,-56,26),(40,-68,28),(-17,-89,21),(18,-108,23),(29,-38,19)):
        parts.append(_p(f"M2 {dy+18}q{dx//4} -13 {dx} -18","none",_INK,3))
        edge="M-32 1q2-5 9-4q0-7 9-6q3-7 11-3q6-8 13 1q9-3 10 4q10-1 12 5"
        parts.append(_g(dx,dy,_p(edge+"q-4 5-18 3l-10 4-4-2-8 4-7-3-8 3Z",_INK)
                        +_p(edge,"none",tint,1.35,.95)
                        +_p("M-8-5l-5 4m12-6l-3 5m6-4l4 4m4-3l6 4","none",tint,1.1,.57),round(r/29,2)))
    return _g(x,y,"".join(parts),k)


def _pagoda(x,y,s,tiers):
    structure=[_p("M-47 0h94l-6-7h-82Z",_INK,_GOLD,1.4)]
    for i in range(tiers):
        top=i==tiers-1
        roof="M-62-54Q-44-44-18-57L0-74L18-57Q44-44 62-54" if top else "M-62-54Q-44-44-20-57H20Q44-44 62-54"
        body=(_p("M-35-6V-44H35V-6Z",_INK)+
              _p("M-19-8V-39H19V-8Z","#783e29")+
              _p("M-15-10v-25h10v25ZM5-10v-25h10v25Z","#ffcc75")+
              _p("M-53-45h106l-15 10h-76Z",_INK,_GOLD,1)+
              _p("M-32-9v-29M-24-9v-30M24-9v-30M32-9v-29M-40-7h80M0-8v-29M-17-27h34","none",_GOLD,1.3)+
              _p(roof+"L51-42Q0-36-51-42Z",_INK,_GOLD,1.8)+
              _p("M-51-43v8m102-8v8","none",_GOLD,2.5))
        if top:
            body+=_p("M0-72V-91M-4-81h8M-3-85h6","none",_INK,2.2)
        structure.append(_g(0,-49*i,body,round(1-i*.065,3)))
    return _g(x,y,"".join(structure),s)


def _boat(x,y,s,sail):
    hull=(_p("M-74-11Q-42-5 37-8L76-14L55 0H-52Z",_INK,_GOLD,1.8)+
          _p("M-22-9Q-29-31-3-31H21Q32-26 35-9Z",_INK,_GOLD,1.1)+
          _p("M-11-13v-10h9v10ZM4-13v-10h10v10Z","#ffca68"))
    if sail:
        hull+=(_p("M-3-8V-143M-41-11V-86","none",_INK,3)+
               _p("M-6-133Q40-120 54-41L-6-30Q-16-72-6-133Z","#f8d9a0",_GOLD,1.8)+
               _p("M-37-83Q-75-58-74-24L-38-18Z","#f5ca8a",_GOLD,1)+
               _p("M-9-109l32 1M-11-90l47-3M-12-70l58-8M-11-51l61-10M-42-58l-19-4"
                  "M-41-39l-29-6M-3-132L54-11","none","#995f47",2,.75))
    return _g(x,y,hull,s)


def _bridge(x,y,k):
    return _g(x,y, _p("M-171 6C-76-13-94-71 0-71S76-13 171 6H51A51 51 0 0 0-51 6Z",_INK,_GOLD,2)+
              _p("M-166-3C-76-22-94-80 0-80S76-22 166-3M-39-64H39M-50 5A50 50 0 0 0 50 5","none",_GOLD,1.9,.77)+
              _p("".join(f"M{a} {b}v-16" for a,b in [(-100,-24),(-77,-48),(-52,-63),(-22,-69),
                   (0,-71),(22,-69),(52,-63),(77,-48),(100,-24)]),"none",_GOLD,3),k)


def _lake(x,rng):
    shine,light,shade=[],[],[]
    for _ in range(163):
        h=rng.randrange(129)
        length=rng.randrange(5,55)
        start=rng.randrange(1080)
        (light if rng.random()<.53 else shade).append(f'M{start} {h+390}h{length}')
    for _ in range(63):
        h=rng.randrange(111)
        width=int(h*.91)+21
        shine.append(f'M{x+rng.randrange(-width,width)} {h+387}h{rng.randrange(6,42)}')
    return (f'<rect y="386" width="1080" height="134" fill="{_url("lake")}"/>'
            f'<ellipse cx="{x}" cy="390" rx="186" ry="142" fill="{_url("glow")}" opacity=".54"/>'
            +_p("".join(light),"none","#eeefdf",1.4,.32)
            +_p("".join(shade),"none","#0d2030",1.6,.33)
            +_p("".join(shine),"none","#ffe8b0",2,.84))


def _geese(x,y,k):
    bird="M-29-13Q-17-16 0-2Q15-20 32-16Q17-14 1 5Q-10-7-29-13Z"
    return _g(x,y,"".join(_g(xx,yy,_p(bird,_INK),scale) for xx,yy,scale in [
        (-72,-11,.58),(-30,21,.40),(0,0,1),(48,-31,.7),(85,-41,.34)]),k)


def art(element: str, seed: int) -> str:
    """1080 × 520 片段。左上留作标题区。"""
    if not isinstance(element,str) or element not in _PALETTE or type(seed) is not int:
        raise ValueError("请提供天干所属五行和整数日期序号。")
    rng=Random(seed)
    sky,horizon,glow,disc,far,mid,ink,lake,tint=("#"+c for c in (_DUSK if seed%2 else _PALETTE)[element].split())
    x,y,r={"金":(821,175,97),"木":(816,190,84),"水":(832,172,109),"火":(824,189,104),"土":(821,175,91)}[element]
    if seed%2:
        x,y,r=x-41,y-38,r-25
    defs=(_gradient("sky",[(0,"#0c1c30",1),(.43,sky,1),(.78,horizon,1),(1,glow,1)])+
          _gradient("glow",[(0,"#fff1c2",.95),(.48,glow,.61),(1,glow,0)],radial=True)+
          _gradient("disc",[(0,"#fffedb",1),(.58,"#ffdfa8" if element!="水" else "#edffff",1),(1,disc,1)])+
          _gradient("mist",[(0,glow,0),(.7,glow,.37),(1,glow,.69)])+
          _gradient("lake",[(0,lake,1),(1,"#142c41",1)])+
          _gradient("shade",[(0,"#0b1c2e",.98),(.36,"#0b2134",.90),(.54,"#10283a",.82),(.70,"#0b2132",0)],horizontal=True)+
          _gradient("base",[(0,"#0d2030",0),(.42,"#0d2030",.18),(.96,"#0d2030",1)]))
    out=['<defs>',defs,'<clipPath id="scBounds"><rect width="1080" height="520"/></clipPath></defs>',
         '<g clip-path="url(#scBounds)" stroke-linecap="round" stroke-linejoin="round">',
         '<rect width="1080" height="390" fill="url(#scsky)"/>',_stars(rng),
         _sun(x,y,r,rng,element), _cloud(610,201,.62,"#ffeabd"),_cloud(901,135,.86,"#ffeabd")]
    # 每景不同的地平线。山后晴霞，前景用金线起峰。
    shapes={
        "金":[(562,262),(641,175),(687,227),(719,199),(770,264),(838,302),(989,157)],
        "木":[(574,267),(664,214),(716,287),(748,244),(798,322),(855,282),(985,191)],
        "水":[(581,286),(657,242),(734,287),(817,307),(891,263),(935,277),(1002,231)],
        "火":[(576,275),(658,249),(712,209),(746,231),(806,293),(872,315),(979,186)],
        "土":[(598,269),(610,224),(691,201),(701,248),(729,249),(756,302),(857,321),(957,251),(963,197),(1026,183)],
    }
    line=[(0,285),(169,338),(347,256),(474,308)]+shapes[element]+[(1080,223)]
    out+=[_ridge(rng,line,far,ink,"#ffebc3",5,element=="金"),
          '<rect y="240" width="1080" height="150" fill="url(#scmist)"/>',
          _cloud(688,306,.79,"#fff4cf")]
    broad = [(0,327),(199,363),(400,314),(566,278),(622,300),(662,265),(758,328),
             (809,353),(859,351),(986,248),(1080,271)]
    if element=="土":
        broad=[(0,348),(257,371),(598,294),(682,286),(698,339),(812,352),(912,281),(1011,276),(1080,229)]
    out+=[_ridge(rng,broad,mid,ink,_GOLD,4),
          '<rect y="310" width="1080" height="80" fill="url(#scmist)"/>',
          _ridge(rng,[(0,337),(251,377),(392,316),(498,362),(621,327),(681,355),(769,379),
                      (805,382),(898,370),(991,309),(1080,316)],ink,_INK,_GOLD,3),
          '<rect width="1080" height="390" fill="url(#scshade)"/>',_lake(x,rng),
          _geese(x-51,y+41,.75 if element!="火" else 1.23)]
    if element=="土":
        out.append(_bridge(763,399,.98))
    if element=="水":
        out.append(_boat(777,413,.84,True))
    else:
        out.append(_boat(738 if element=="土" else 754,423,.54,False))
    if element in ("金","木","火"):
        out.append(_pagoda(951,325,.78 if element=="金" else .95,3 if element=="金" else 1))
    if element=="木":
        out.extend([_pine(1032,333,1.72,tint),_pine(1068,332,1.23,tint)])
    elif element=="土":
        out.extend([_pine(995,339,1.05,tint),_pagoda(924,364,.62,1)])
    else:
        out.extend([_pine(1010,339,.79,tint),_pine(1046,344,1.1,tint)])
    right = [(684,527),(787,487),(852,468),(880,437),(901,395),(912,349),(921,325),(972,324),(989,338),(1080,289)]
    if element=="土":
        right=[(840,528),(892,448),(883,399),(909,364),(947,364),(969,351),(1080,272)]
    elif element=="水":
        right=[(773,530),(889,465),(925,425),(963,382),(996,328),(1080,301)]
    out.append(_ridge(rng,right,_INK,"#234358",tint,2,bottom=520))
    out.extend([_pine(423,378,.43,tint),_pine(487,384,.55,tint)])
    if element=="木":
        out.append(_pagoda(565,388,.62,1))
    out.append(_ridge(rng,[(0,347),(153,385),(263,369),(322,397),(417,366),(472,369),
                           (512,397),(560,386),(600,420),(729,461),(891,512),(1080,515)],
                      "#112c3c",_INK,tint,3,bottom=520))
    out.append(_ridge(rng,[(0,380),(135,424),(195,403),(291,454),(355,433),(461,418),(537,465),
                           (662,504),(740,521),(1080,520)],"#0d2030",_INK,tint,3,bottom=520))
    if element in ("火","土","木"):
        out.append(_pine(120,433,.84,tint))
        out.append(_pine(54,408,.74,tint))
    out += [_cloud(-44,405,1.11,tint), _cloud(232,439,.89,tint)]
    out+=['<rect y="405" width="1080" height="116" fill="url(#scbase)"/>','</g>']
    return "".join(out)
