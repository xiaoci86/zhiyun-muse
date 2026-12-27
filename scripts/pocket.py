"""无需网络、账户或生辰的互动随身签。渲染只使用内置公开素材。"""
import json
import orient
import panel
import west
import reading
import romance


def render():
    topics=("general","work","money","love","year")
    lots=[]
    for i in range(1,orient.LOT_COUNT+1):
        item=orient.lot(number=i)
        lots.append([item["title"],item["poem"],item["meaning"],
                     [orient.lot(t,i)["advice"] for t in topics]])
    faces={name:panel._card(96,152,1,name) for name in [x["name"] for x in west._deck().values()]}
    deck=[]
    for x in west._deck().values():
        item={"name":x["name"]}
        for face in ("U","R"):
            block=[reading.obstacle({"name":x["name"],**x[face]},t) for t in topics[:4]]
            love=romance.advice(x["name"],"正位" if face=="U" else "逆位")
            item[face]=dict(x[face],block=block,people=love)
        deck.append(item)
    payload=json.dumps({"lots":lots,"deck":deck,"faces":faces,
                        "back":panel._card(96,152,1),
                        "icons":[panel._symbol(i) for i in range(3)]},
                       ensure_ascii=False,separators=(",",":")).replace("<",r"\u003c")
    return PAGE.replace("{{sky}}",panel._DEFS+panel._landscape()).replace("{{data}}",payload)


PAGE=r'''<!doctype html>
<html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="theme-color" content="#0c1a2a"><title>知运 · 随身签</title>
<style>
*{box-sizing:border-box}html{background:#071320;color-scheme:dark;--gold:#f4d39c;--serif:"Noto Serif CJK SC","Songti SC",STSong,SimSun,serif}
body{margin:0;font:16px/1.68 -apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif;color:#fbf1db;background:radial-gradient(ellipse at top,#1e4356,transparent 65%);min-height:100svh}
main{max-width:500px;min-height:100svh;margin:0 auto;text-align:center;overflow:hidden;background:linear-gradient(#102336 32%,#0b1b2b 75%,#091725);box-shadow:0 0 70px #03122060}
#sky{width:100%;display:block;margin-bottom:2px}#view{padding:4px clamp(17px,6vw,32px) 0}h1,h2,p{margin:0}h1:focus{outline:none}h1,h2{font-family:var(--serif);line-height:1.4}h1{font-size:clamp(23px,6vw,28px);letter-spacing:.07em;margin:9px 0 10px}h2{font-size:21px}
small,.soft{font-size:14px;color:#b3c8ce}.brand,footer{letter-spacing:.23em;font-size:12px;color:var(--gold)}.brand:before,.brand:after{content:"✦";margin:0 9px;font-size:11px}footer{padding:28px 8px calc(24px + env(safe-area-inset-bottom));font-size:12px;color:#91abb8;letter-spacing:.09em}
button{color:inherit;font:inherit;cursor:pointer;padding:0;border:0;background:none;-webkit-tap-highlight-color:transparent;touch-action:manipulation;transition:background .25s,transform .18s,border-color .25s}button:active{transform:scale(.96)}button:focus-visible{outline:2px solid var(--gold);outline-offset:3px}
.paths{margin:26px 0 21px;border-bottom:1px solid #aac3c434}.path{display:grid;grid-template-columns:50px 1fr 16px;gap:14px;align-items:center;text-align:left;width:100%;min-height:94px;border-top:1px solid #aac3c434}.path:hover{background:#83c8d10b}.path svg{width:47px}.path strong{display:block;font:bold 21px/1.6 var(--serif);letter-spacing:.1em}.path small{display:block;font-size:14px;letter-spacing:.02em}.path i{font-style:normal;color:var(--gold);font-size:26px;font-weight:200}
.sub{color:#eacb94;letter-spacing:.04em;font-size:14px;min-height:42px}.toolbar{display:flex;justify-content:space-between;align-items:center;min-height:42px;border-bottom:1px solid #adc3c333;margin-bottom:18px}.toolbar button{min-width:58px}.toolbar span{font-family:var(--serif);font-weight:600;letter-spacing:.14em;color:#d3e1df}
main.compact #sky{margin-top:-1%;clip-path:inset(0 0 0 0);width:70%;margin-left:15%;mask-image:linear-gradient(to right,transparent,#000 23%,#000 77%,transparent)}
.topics,.kinds{display:flex;justify-content:center;gap:6px;margin:18px auto}.topics button{border:1px solid #93b8c641;flex:1;border-radius:24px;padding:7px 0;font-size:14px;white-space:nowrap}button[aria-pressed=true]{color:var(--gold);background:#f7d08c13;border-color:#ddb97eaf}
.kinds{gap:26px;margin:6px auto 19px}.kinds button{font-size:15px;min-height:37px;padding:1px 4px;background:none;border-bottom:2px solid transparent;color:#adc3d0;border-radius:0}.kinds button[aria-pressed=true]{border-bottom-color:var(--gold);color:var(--gold)}
.gold,.outline{border-radius:100px;background:linear-gradient(110deg,#fce4ae,#e5b980);color:#152b36;padding:11px 22px;min-height:47px;letter-spacing:.09em;font-weight:600;border:1px solid #f7dfae}.outline{color:var(--gold);background:none;border-color:#edd2a55e}.actions{display:flex;justify-content:center;gap:12px;flex-wrap:wrap;margin:20px auto 7px}
#cards{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px 16px;margin:20px auto 8px;width:min(92%,338px)}.card{position:relative;display:block}.card svg{display:block;width:100%;filter:drop-shadow(0 7px 5px #03142270)}.card[aria-pressed=true]{transform:translateY(-5px);background:none}.card[aria-pressed=true] svg{filter:brightness(1.42)}.picked{position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);border-radius:100%;background:#ffdeb0;color:#163142;width:32px;line-height:32px;font-weight:600}
.sticks{display:flex;gap:clamp(9px,3.4vw,18px);justify-content:center;margin:35px auto 34px;padding:0 6px;background:radial-gradient(ellipse closest-side,#a6d4cc2d,transparent 100%)}
.stick{height:166px;max-width:45px;flex:1;position:relative;transform:rotate(var(--r)) translateY(var(--y));border-radius:50% 50% 7px 7px / 13px 13px 7px 7px;background:linear-gradient(0deg,#d4a364,#fedba5 62%,#ffebc0 84%,#a63e35 84%,#cd684a);box-shadow:inset 0 0 0 3px #96512c45,0 12px 20px #03162585;color:#8c482d;font:600 19px var(--serif)}.stick:before{content:"✧";display:block;margin:11px 0 9px}.stick:after{content:"";display:block;width:1px;height:27px;background:#85452273;margin:12px auto 1px}.stick:hover,.stick:focus{transform:rotate(var(--r)) translateY(-15px)}
.paper{margin:16px 0 18px;padding:22px 19px 17px;border-radius:12px;color:#253849;outline:1px solid #a4844f8f;outline-offset:-6px;background:radial-gradient(ellipse at top,#fff5d7,#f5dfba);box-shadow:0 15px 22px #04132260}
.poem{font:600 24px/1.65 var(--serif);letter-spacing:.16em;margin:16px auto}.seal{font:600 15px var(--serif);color:#993f2c;letter-spacing:.08em}.story{border-top:1px solid #a4844f64;text-align:left;padding:14px 3px 5px}.story p+p{margin-top:7px}
.turn{display:flex;align-items:center;gap:16px;text-align:left;padding:17px 0;border-bottom:1px solid #aac3c434}.turn svg{width:24%;max-width:87px;flex-shrink:0}.turn h2{font-size:19px;margin:4px 0}.turn p{font-size:15px;color:#d1e1e0}.turn small{font-size:13px;color:#f3c88e}
aside{background:#f6dda806;border-radius:10px;border:1px solid #f6dda82c;padding:16px 15px;font-size:15px;color:#d1e1e0;margin-top:14px;text-align:left}aside strong{display:block;color:var(--gold);margin-bottom:6px}
textarea{width:100%;border-radius:9px;background:#0a1927;color:#edddbc;font:inherit;min-height:135px;padding:12px}#msg{font-size:14px;color:var(--gold)}.arrive{animation:arrive .34s ease-out}
@keyframes arrive{from{opacity:.4;transform:translateY(5px)}}@media(prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}
@media(min-width:550px){body{padding:24px}main{min-height:0;border-radius:20px;border:1px solid #c9e4e324}}
</style></head>
<body><main><svg id="sky" viewBox="0 0 1080 540" role="img" aria-label="知运，群山之上的月亮">{{sky}}</svg>
<section id="view"><noscript>请用支持 JavaScript 的浏览器打开。也可以回 Muse 说「知运，求一支签」。</noscript></section>
<footer>仅供文化娱乐　·　离线运行　·　不保存记录</footer>
</main>
<script>
"use strict";
const {lots,deck,faces,back,icons}={{data}};
const view=document.querySelector("#view"),main=document.querySelector("main");
const names=["东玄求签","西玄塔罗","东西合看"],topics=["随心","事业","财运","感情","新年"];
const hints=["求一支签，读一句签诗","抽一张塔罗，或摆三张牌阵","同一件事，听听签和牌怎么说"];
let mode,theme,count,picked=[],cards=[],lotIndex=null,copyText="";
const button=(text,act,cls="",attr="")=>'<button class="'+cls+'" data-act="'+act+'" '+attr+'>'+text+'</button>';
function show(html,compact=true){
 main.classList.toggle("compact",compact);
 view.innerHTML=html;
 view.classList.remove("arrive");void view.offsetHeight;view.classList.add("arrive");
 const h=view.querySelector("h1");if(h){h.tabIndex=-1;h.focus({preventScroll:true})}
 window.scrollTo(0,0)
}
function menu(){
 view.savedScreen=view.innerHTML;
 view.savedCompact=main.classList.contains("compact");
 show('<div class="brand">随 身 签</div><h1>菜单</h1><div class="paths">'+
 names.map((name,i)=>button('<svg viewBox="-67 -67 134 134" aria-hidden="true">'+icons[i]+'</svg><span><strong>'+name+'</strong><small>'+hints[i]+'</small></span><i>›</i>',"start"+i,"path")).join("")+
 '</div><div class="soft">36 支原创签　·　78 张塔罗牌</div><div class="actions">'+
 button("如何看八字？","about","sub")+button("返回","resume","outline")+'</div>',false)
}
function bar(title){
 return '<div class="toolbar">'+button('☰　菜单','menu','sub')+'<span>'+title+'</span>'+button('说明','about','sub')+'</div>'
}
function rnd(size){
 let buf=new Uint32Array(1),limit=4294967296-4294967296%size;
 do{crypto.getRandomValues(buf)}while(buf[0]>=limit);return buf[0]%size
}
function deal(){
 picked=[];lotIndex=null;cards=[];copyText="";
 const pool=deck.slice();
 if(mode!==0)for(let i=0;i<(count===1?3:6);i++)cards.push([pool.splice(rnd(pool.length),1)[0],rnd(2)?"U":"R"]);
 arrange()
}
function arrange(){
 const east=mode===0, combined=mode===2;
 const title=east?"凭直觉，选一支签":count===3?"依次选三张牌":"选一张你有感觉的牌";
 const subtitle=east?"先想好要问的事，轻触一支竹签。":combined?"选好后，同时揭开一支签和一张牌。":count===3?"选牌顺序代表现状、阻力、下一步。":"先想一个问题，再选一张。";
 const top=topics.slice(0,east?5:4).map((t,i)=>button(t,"theme"+i,"",'aria-pressed="'+(theme===i)+'"')).join("");
 let s=bar(names[mode])+'<h1>'+title+'</h1><p class="soft">'+subtitle+'</p><div class="topics">'+top+'</div>';
 if(mode===1)s+='<div class="kinds">'+[1,3].map(i=>button(i===1?"单张塔罗":"三张牌阵","count"+i,"",'aria-pressed="'+(count===i)+'"')).join("")+'</div>';
 if(east){
    const pool=lots.map((_,i)=>i);cards=[];
    s+='<div class="sticks">'+Array.from("壹贰叁肆伍",(word,i)=>{
     cards.push(pool.splice(rnd(pool.length),1)[0]);
     return button(word,"stick"+i,"stick",'aria-label="选第'+(i+1)+'支签" style="--r:'+((i-2)*4)+'deg;--y:'+([9,-3,-10,-3,9][i])+'px"')
    }).join("")+'</div>';
 }else{
    s+='<div id="cards">'+cards.map((_,i)=>button('<svg viewBox="0 0 192 304">'+back+'</svg>',"pick"+i,"card",'aria-label="选第'+(i+1)+'张牌" aria-pressed="false"')).join("")+'</div>';
 }
 show(s+'<div id="msg" aria-live="polite"></div>'+button('重新洗'+(east?'签':'牌'),'deal','sub')+
      (east?'<div class="soft">看八字和大运流年，请回 Muse 私聊。</div>':''),!east)
}
function choose(i){
 const j=picked.indexOf(i);
 if(j>=0)picked.splice(j,1);else picked.push(i);
 if(picked.length===count){if(mode===2)lotIndex=rnd(lots.length);return result()}
 view.querySelectorAll(".card").forEach((el,k)=>{
  const n=picked.indexOf(k);el.setAttribute("aria-pressed",String(n>=0));el.querySelector(".picked")?.remove();
  if(n>=0)el.insertAdjacentHTML("beforeend",'<span class="picked">'+(n+1)+'</span>')
 });
 document.querySelector("#msg").textContent=picked.length?"已选 "+picked.length+" 张，轻触已选牌可取消。":""
}
function result(){
 const label=topics[theme],key=["action","work","spending","people"][theme];
 let s=bar(names[mode])+'<h1>'+label+' · '+(mode===0?"解签":mode===2?"一签一牌":count===1?"一张牌":"三张牌阵")+'</h1>';
 let copy="知运，我在随身签里选了「"+label+"」。";
 if(lotIndex!==null){
  const [title,poem,meaning,advice]=lots[lotIndex];
  s+='<div class="paper"><div class="seal">第 '+(lotIndex+1)+' 签　·　'+title+'</div><div class="poem">'+poem.replace("，","<br>").replace("。","")+'</div><div class="story"><p>'+meaning+'</p><p>'+advice[theme]+'</p></div></div>';
  copy+="第 "+(lotIndex+1)+" 签「"+title+"」。"
 }
 picked.forEach((idx,i)=>{
  const [card,f]=cards[idx],r=card[f],pos=count===1?"此刻":["现状","阻力","下一步"][i];
  const face=card.name+" · "+(f==="U"?"正位":"逆位");
  const msg=count===1?r.meaning+r[key]:[r.meaning,r.block[theme],r[key]][i];
  s+='<div class="turn"><svg viewBox="0 0 192 304" style="transform:rotate('+(f==="R"?180:0)+'deg)">'+faces[card.name]+'</svg><div><small>'+pos+'</small><h2>'+face+'</h2><p>'+msg+'</p></div></div>';
  copy+=pos+"「"+face+"」。"
 });
 if(mode===2)s+='<aside><strong>放在一起想想</strong>'+["签说的是眼前处境，牌给了一个动作。哪一句最像你心里的那件事？","把签里的提醒和牌上的做法放回同一个项目，哪一步明天就能试？","想想最近一笔犹豫的支出。签和牌分别提醒你核对什么？","回到最近一次对话，哪一句你想换个说法？"][theme]+'</aside>';
 copyText=copy+"请沿用这次结果解读，不要重抽。";
 const lastResult=s+'<div class="actions">'+button('复制给 Muse','copy','gold')+button('再问一件','deal','outline')+'</div><div id="msg" aria-live="polite"></div>';
 show(lastResult)
}
async function copy(value=copyText){
 const msg=document.querySelector("#msg");
 try{await navigator.clipboard.writeText(value);msg.textContent="已复制，回到 Muse 粘贴就能接着问。"}
 catch{const t=document.createElement("textarea");t.readOnly=true;t.value=value;msg.textContent="长按下方文字复制，再粘贴到 Muse。";msg.append(t);t.select()}
}
function about(){
 show('<h1>随身签怎么用？</h1><aside>这里不用填生日。选择主题，在心里想好问题，再轻触一支竹签。更多玩法在菜单里。关掉页面后，本次结果就会消失。<br><br>想继续问，把结果复制到装有知运的 Muse 私聊里。想看个人命盘，请在 Muse 私聊里告诉知运出生日期（注明公历或农历）、出生城市和时间，时间不详也能看。</aside><aside><strong>复制给 Muse</strong>安装知运 https://github.com/<wbr>xiaoci86/zhiyun-muse</aside><div class="actions">'+button("复制安装指令","install","gold")+button("返回","back","outline")+'</div><div id="msg" aria-live="polite"></div>')
}
view.addEventListener("click",e=>{
 const btn=e.target.closest("[data-act]");if(!btn)return;
 const a=btn.dataset.act,i=Number(a.slice(-1));
 if(a==="menu")menu();
 else if(a==="resume"){show(view.savedScreen,view.savedCompact)}
 else if(a==="about"){view.beforeHelp=view.innerHTML;view.compact=main.classList.contains("compact");about()}
 else if(a==="back"){show(view.beforeHelp,view.compact)}
 else if(a==="install"){copy("安装知运 https://github.com/xiaoci86/zhiyun-muse")}
 else if(a.startsWith("start")){mode=i;theme=0;count=1;deal()}
 else if(a.startsWith("theme")){theme=i;view.querySelectorAll(".topics button").forEach((el,n)=>el.setAttribute("aria-pressed",String(n===theme)))}
 else if(a.startsWith("count")){if(i!==count){count=i;deal()}}
 else if(a==="deal")deal();
 else if(a.startsWith("stick")){lotIndex=cards[i];result()}
 else if(a.startsWith("pick"))choose(i);
 else if(a==="copy")copy()
});
mode=0;theme=0;count=1;deal()
</script></body></html>'''
