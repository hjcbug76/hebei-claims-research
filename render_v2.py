# -*- coding: utf-8 -*-
"""渲染 详解版 单文件 HTML 工作报告 v2 ← drill_data.json + peer_newrenew.json"""
import json
D=json.load(open("drill_data.json",encoding="utf-8"))
P=json.load(open("peer_newrenew.json",encoding="utf-8"))
def esc(s): return str(s).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
def num(v,d=2): return "—" if v is None else (f"{v:,.{d}f}" if isinstance(v,(int,float)) else esc(v))
def main_of(dec):
    if not dec: return None
    return max([("定价",dec["share_price"]),("频率",dec["share_freq"]),("定损",dec["share_sev"])],key=lambda x:x[1])[0]
LBL={"定价":("承保·定价(R1)","c-uw"),"频率":("承保·核保/频率(R3)","c-uw"),"定损":("理赔·定损","c-cl")}

def city_rows(tag):
    out=[]
    for c in D["cities"]:
        if c["tag"]!=tag or not c["dec"]: continue
        d=c["dec"]; ov=c.get("ov",{}); m=main_of(d); lbl,cc=LBL[m]
        out.append((c["city"],d,ov,lbl,cc))
    out.sort(key=lambda x:-x[1]["pp_gap"]); return out
def shares(d): return f'{d["share_price"]*100:.0f}/{d["share_freq"]*100:.0f}/{d["share_sev"]*100:.0f}'

def city_table(tag,label):
    body=""
    for city,d,ov,lbl,cc in city_rows(tag):
        body+=(f"<tr><td class='lft'><b>{esc(city)}</b></td>"
               f"<td class='num'>{num(d['lr_me'])}</td><td class='num sub'>{num(d['lr_mkt'])}</td><td class='num gap'>{d['pp_gap']:+.1f}</td>"
               f"<td class='num'>{num(d['pp_me'],0)}</td><td class='num'>{num(d['cr_me'],1)}</td><td class='num'>{num(d['av_me'],0)}</td>"
               f"<td class='num'>{shares(d)}</td><td class='{cc}'>{lbl}</td>"
               f"<td class='num'>{num(ov.get('undec_amt_share'),1)}</td><td class='num'>{num(ov.get('cycle_days'),1)}</td><td class='num'>{num(ov.get('renew_rate'),1)}</td>"
               f"<td class='num'>{num(ov.get('claim_rate'),1)}</td></tr>")
    return f"""<h3>{label} · 逐地市</h3><div class=tw><table><thead>
<tr><th rowspan=2 class=lft>地市</th><th colspan=3>已决赔付率%</th><th colspan=3>我司三块(件均保费/结案强度/案均)</th><th rowspan=2>价/频/损%</th><th rowspan=2>主因</th><th colspan=4>叠加信号</th></tr>
<tr><th class=num>我司</th><th class=num>市场</th><th class=num>差pp</th><th class=num>件均</th><th class=num>结案%</th><th class=num>案均</th><th class=num>未决额%</th><th class=num>时效天</th><th class=num>续保率%</th><th class=num>出险率%</th></tr>
</thead><tbody>{body}</tbody></table></div>"""

def vt_ch(tag,which,label,n=12):
    src=D["prov_vt" if which=="vt" else "prov_ch"][tag]
    it=sorted([(k,v) for k,v in src.items() if v],key=lambda x:-x[1]["pp_gap"])
    body=""
    for k,v in it[:n]:
        m=main_of(v);lbl,cc=LBL[m]
        body+=(f"<tr><td class=lft><b>{esc(k)}</b></td><td class='num'>{num(v['lr_me'])}</td><td class='num sub'>{num(v['lr_mkt'])}</td>"
               f"<td class='num gap'>{v['pp_gap']:+.1f}</td><td class='num'>{num(v['pp_me'],0)}</td><td class='num'>{num(v['cr_me'],1)}</td>"
               f"<td class='num'>{num(v['av_me'],0)}</td><td class='num'>{shares(v)}</td><td class='{cc}'>{lbl}</td></tr>")
    return f"<h3>{label}</h3><div class=tw><table><thead><tr><th class=lft>{'车辆种类' if which=='vt' else '渠道'}</th><th class=num>我司LR%</th><th class=num>市场LR%</th><th class=num>差pp</th><th class=num>件均保费</th><th class=num>结案强度%</th><th class=num>案均</th><th class=num>价/频/损%</th><th>主因</th></tr></thead><tbody>{body}</tbody></table></div>"

# 新车vs续保 同业
def nr_table(tag,label):
    t=P[tag]; order=["国寿","人保","太保","平安","前8","全省"]
    def cell(seg,who):
        b=t[who].get(seg,{})
        if not b or b.get("n") is None: return "<td class='num'>—</td>"*5
        ns=t[who].get("new_share") if seg=="new" else None
        return (f"<td class='num'>{b['n']:,}</td><td class='num'>{(b['disc'] or 0)*100:.1f}</td>"
                f"<td class='num'>{b['pp']:.0f}</td><td class='num'>{b['cr'] if b['cr'] is not None else 0}</td>"
                f"<td class='num hl'>{b['lr']}</td>")
    body=""
    for who in order:
        hl=" class=me" if who=="国寿" else ""
        body+=f"<tr{hl}><td class=lft><b>{who}</b></td>{cell('new',who)}{cell('renew',who)}</tr>"
    return f"""<h3>{label}：新车 vs 续保 × 头部同业</h3><div class=tw><table><thead>
<tr><th rowspan=2 class=lft>主体</th><th colspan=5>新车（首年）</th><th colspan=5>续保</th></tr>
<tr><th class=num>件数</th><th class=num>折扣%</th><th class=num>件均保费</th><th class=num>结案强度%</th><th class=num>LR%</th><th class=num>件数</th><th class=num>折扣%</th><th class=num>件均保费</th><th class=num>结案强度%</th><th class=num>LR%</th></tr>
</thead><tbody>{body}</tbody></table></div>"""

ps=D["prov"]["sy"]
html=f"""<!DOCTYPE html><html lang=zh><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>
<title>国寿财险·河北 地市×车型×渠道 承赔两端 详解版</title>
<style>
:root{{--bg:#FBFAF7;--ink:#20242b;--navy:#1F3864;--gold:#B8860B;--line:#e7e2d6;--sub:#8a8f98;--uw:#0b7285;--cl:#b5480d;}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.62 -apple-system,"Segoe UI","Microsoft YaHei",sans-serif}}
.wrap{{max-width:1200px;margin:0 auto;padding:26px 20px 64px}}
h1{{font-size:24px;color:var(--navy);margin:0 0 4px}}.meta{{color:var(--sub);font-size:13px;margin-bottom:18px}}
h2{{font-size:19px;color:var(--navy);border-left:5px solid var(--gold);padding-left:11px;margin:32px 0 10px}}
h3{{font-size:15px;color:var(--navy);margin:20px 0 6px}}
h4{{font-size:14px;color:var(--navy);margin:14px 0 4px}}
.tw{{overflow-x:auto;border:1px solid var(--line);border-radius:10px;background:#fff}}
table{{border-collapse:collapse;width:100%;font-size:12.5px}}
th,td{{border-bottom:1px solid var(--line);padding:6px 8px;text-align:center;white-space:nowrap}}
thead th{{background:var(--navy);color:#fff;font-weight:600}}th.num{{text-align:center}}
td.lft,th.lft{{text-align:left}}td.num{{font-variant-numeric:tabular-nums}}td.sub{{color:var(--sub)}}
td.gap{{font-weight:700}}td.hl{{font-weight:700;color:var(--navy)}}tr.me{{background:#fff6e0}}
.c-uw{{background:#e3f2f6;color:var(--uw);font-weight:700}}.c-cl{{background:#fbe9e0;color:var(--cl);font-weight:700}}
.callout{{background:#fff8e8;border:1px solid var(--gold);border-radius:10px;padding:13px 17px;margin:12px 0;font-size:14px}}
.callout.blue{{background:#eef4fb;border-color:#9cc}}.callout.red{{background:#fdecea;border-color:#d99}}
.reco{{display:flex;gap:14px;flex-wrap:wrap;margin:12px 0}}.reco .box{{flex:1 1 320px;background:#fff;border:1px solid var(--line);border-radius:10px;padding:13px 15px}}
.big{{font-size:30px;font-weight:800;color:var(--gold)}}.step{{background:#fff;border:1px solid var(--line);border-left:4px solid var(--navy);border-radius:8px;padding:10px 14px;margin:8px 0;font-size:13.5px}}
ul{{margin:6px 0;padding-left:22px}}li{{margin:4px 0}}.act{{color:var(--gold);font-weight:700}}
.gloss{{display:grid;grid-template-columns:1fr 1fr;gap:7px 22px;font-size:13.5px}}.gloss b{{color:var(--navy)}}
.src td{{text-align:left;white-space:normal;font-size:12px}}
.foot{{margin-top:32px;color:var(--sub);font-size:12px;border-top:1px solid var(--line);padding-top:12px}}
code{{background:#f0ede4;padding:1px 5px;border-radius:4px;font-size:12px}}
@media(max-width:720px){{.gloss{{grid-template-columns:1fr}}}}
</style></head><body><div class=wrap>
<h1>国寿财险 · 河北 ｜ 地市 × 车型 × 渠道 承保端/理赔端 深度解析（详解版）</h1>
<div class=meta>数据期 202610 ｜ 生成 千问 · 2026-12-07 ｜ 用途：车险部 & 领导层自学 ｜ 恒等式：已决赔付率 = 案均 × 结案强度 ÷ 件均保费</div>

<h2>〇 阅读指引（先懂方法，再看结论）</h2>
<div class=callout.blue><b>一句话方法：</b>把每个"对象（地市/车型/渠道/新旧车）"的<b>已决赔付率(LR)</b>拆成三块——
<span class='c-uw'>① 件均保费（承保·定价）</span>
<span class='c-uw'>② 结案强度（承保·频率近似）</span>
<span class='c-cl'>③ 案均赔款（理赔·定损）</span>。
①②归<b>承保端</b>，③归<b>理赔端</b>；再用「未决占比 / 时效 / 续保率 / 出险率」四个叠加信号判断理赔流程健康度。</div>
<h4>逐步推演（用一个真实格子演示：商业·全省）</h4>
<div class=step><b>第1步</b>：国寿商业 已决赔付率 LR = 累计已决赔款 ÷ 累计保费 = <b>85.95%</b>；同期全省加权 = 62.84% → 我司高 <b>+23.11pp</b>。</div>
<div class=step><b>第2步</b>：拆三块。件均保费 我司1578 vs 市场1668（我司低5.4%）→ 定价块；结案强度 我司11.94% vs 市场9.0%（高33%）→ 频率块；案均 我司11356 vs 市场11648（略低）→ 定损块（负贡献）。</div>
<div class=step><b>第3步</b>：对数乘性分摊到 LR 差：定价{ps['share_price']*100:.0f}% / 频率{ps['share_freq']*100:.0f}% / 定损{ps['share_sev']*100:.0f}% → <b>主因＝频率</b>。</div>
<div class=step><b>第4步</b>：叠加信号——未决金额占比42.4%（已决只≈58%，说明85.95%还会往上走）、小额时效15.7天、续保率63.5%、出险率16.22%。<b>结论：已决LR已偏高，且因未决占比高而"尚未见顶"。</b></div>
<div class=callout red><b>为什么"频率90%"和第七节"定价61%"不矛盾：</b>对标对象不同。第七节 vs <b>人保</b>（头部高价，件均1892），定价差被放大→定价主因；本节 vs <b>全省市场加权</b>（含大量低价小司，件均1668），定价差缩小→频率主因。<b>两把尺子都得用：说明国寿相对最优质头部"卖便宜了"，相对全市场"保错人"。</b></div>

<h2>一 数据血缘（每个数从哪来，便于日后单独复算）</h2>
<div class=tw><table class=src><thead><tr><th class=lft>本报告用途</th><th class=lft>源文件</th><th class=lft>工作表</th><th class=lft>关键字段/列</th><th class=lft>取数脚本</th></tr></thead><tbody>
<tr><td class=lft>地市/车型/渠道 承保量价+已决LR 三块</td><td class=lft>分车型/解包/全量_投保分地市商业.xlsx、…交强.xlsx</td><td class=lft>分地市全量(分公司)（表头第2行）</td><td class=lft>本年度累计保费/累计基础保费/本年度累计保单数/结案件数/累计已决赔款；维度 公司/地市名称/车辆种类/渠道/车辆使用性质</td><td class=lft>drill_build.py（metrics 口径同 extract_fcx.py）</td></tr>
<tr><td class=lft>新车 vs 续保 拆分</td><td class=lft>分车型/解包/新车_投保.xlsx</td><td class=lft>分地市新车(分公司)</td><td class=lft>同上5列 + 险种(iaca商业/iaci交强)；续保=全量−新车</td><td class=lft>peer_newrenew.py（分文件dump后组装）</td></tr>
<tr><td class=lft>公司代码→简称</td><td class=lft>fcx_codemap.json</td><td class=lft>—</td><td class=lft>GPIC=国寿/PICC=人保/CPIC=太保/PAIC=平安</td><td class=lft>同上</td></tr>
<tr><td class=lft>未决占比/时效/续保率/出险率（仅地市×险种）</td><td class=lft>claims_cube.json（源自车险平台运行表）</td><td class=lft>—</td><td class=lft>undecided_n/amt、closed_amt、cycle_days_*、renew_rate、claim_rate、sign_n</td><td class=lft>overlay()（无车型/渠道维度）</td></tr>
<tr><td class=lft>11月整月承保量价+分市系数/NEV占比</td><td class=lft>IAHB_01-2026年11.23--11.29车险承保情况统计*.xlsx（末张=整月）</td><td class=lft>签单口径（117列）</td><td class=lft>c81/c86/c91 月系数(全车型/非新能源/新能源)、c96 折扣率、c29-43 家用车×新能源结构</td><td class=lft>nov_extract.py / nov_struct2.py / city_drill.py</td></tr>
<tr><td class=lft>10月已实现LR+新单隐含赔付率 nowcast</td><td class=lft>claims_cube.json + …10月承保情况统计.xlsx</td><td class=lft>—/签单口径(94列)</td><td class=lft>simple_lr、sign_prem/n、c77/c82/c87 年系数、c58/c63/c68 月系数</td><td class=lft>nowcast.py / decomp.py</td></tr>
<tr><td class=lft>行业专家基准</td><td class=lft>联网检索（中国精算师协会/银保信/中保研零整比第21期/经济观察网/新浪财经/华安保险精算）</td><td class=lft>—</td><td class=lft>NEV COR 104.7%、手续费自律上限、系数区间[0.55,1.45]、未决÷满期保费法等</td><td class=lft>qwenwork_web_search</td></tr>
</tbody></table></div>
<div class=callout><b>三条不可混的口径红线：</b>① 金额源表=元，本报告件均/案均用<b>元</b>、保费规模用<b>万元</b>；② 件均保费有"分车型投保"(本节fcx)与"平台运行"(第七节)两套，<b>不可跨节直接比数值</b>；③ 未决/时效/续保只在<b>地市×险种</b>层，<b>无法下钻到车型/渠道</b>（两套立方维度不交叉）。</div>

<h2>二 新车 vs 续保 × 头部同业（本轮核心）</h2>
{nr_table('sy','商业险')}{nr_table('jq','交强险')}
<div class=callout blue><b>读法（同业修正了单公司结论）：</b>
① <b>续保价格并不比市场低</b>——国寿续保件均保费1,476≈全省续保均价1,478、折扣0.52=市场0.52；但国寿续保<b>结案强度11.4% 远高于市场续保8.2%</b> → <b>续保高LR主要是"留住了高风险老客户"（核保/续保风控病），不是折扣比同行狠</b>。<br>
② <b>新车更糟且更罕见</b>——国寿新车LR 84.67%(商业)/111.63%(交强) vs 同业约57%/92%，且新车件均保费与同业持平(4630)、折扣1.08 也正常 → 差距全在<b>出险频率</b>（结案强度29.4% vs 前8约22%）。同时国寿新车只占3.2%（同业8-9%）→ <b>新车获客弱、且来的新车质量差</b>。<br>
③ <b>交强新车LR 111.63% 已穿底</b>，而交强费率统一无定价杠杆 → 只能<b>收紧新保车核保</b>。</div>
<div class=callout>同业口径提醒：承保端（件均保费/折扣率/件数）各公司可比；<b>结案强度与已决LR 受各家报案→立案→结案进度差异影响，同业比"高低"可靠、比"绝对值"谨慎</b>。</div>

<h2>三 逐地市 承保端/理赔端</h2>
{city_table('sy','商业险')}{city_table('jq','交强险')}
<div class=callout><b>读法：</b>「主因」= 价/频/损 三块中占比最大者。<b>承保·定价</b>→R1收系数；<b>承保·频率</b>→R3风险选择；<b>理赔·定损</b>→案均管控。叠加列里：<b>未决额%高＋时效天数长＝理赔端"赔得慢、估得轻"，真实最终LR比表观已决LR更高</b>（如石家庄商业时效23.2天+未决41.6%，改善空间被低估）。注意：全省对标下多数市<b>频率</b>为主，仅唐山/邢台/衡水定价块也偏高（既有价格病也有核保病）。</div>

<h2>四 车型归因（国寿·全省）</h2>
{vt_ch('sy','vt','商业·分车型')}{vt_ch('jq','vt','交强·分车型')}
<div class=callout red><b>特种车是极端黑洞：</b>商业"特种车一挂车"LR <b>397%</b>、"特种车一"194%（定损块64%/频率块63%双高），交强"特种车一"142% → 小体量但极端亏损，<b>应单独核保规则/限赔或退出</b>。主力家用车（六座以下客车）LR 93.9%、主因频率87% → <b>家用车问题在"保错人"，不在价格</b>。</div>

<h2>五 渠道归因（国寿·全省）</h2>
{vt_ch('sy','ch','商业·分渠道')}{vt_ch('jq','ch','交强·分渠道')}
<div class=callout><b>专业代理</b>是最大风险渠道：商业LR 105.7%（vs市场61.4%）、交强91.0%，主因频率72-79% → 印证"先修后扩"。<b>传统直销、经纪</b>我司件数&lt;500，LR低≠质量优，<b>禁止据此做渠道迁移决策</b>（小样本保护）。</div>

<h2>六 派工清单（可直接落地）</h2>
"""
# 清单
uw=[];cl=[]
for tag in ['sy','jq']:
    for city,d,ov,lbl,cc in city_rows(tag):
        if d['pp_gap']<=0: continue
        if lbl.startswith("承保·定价"): uw.append((tag,city,d,lbl,'R1 收系数/停价'))
        elif lbl.startswith("承保·核保"): uw.append((tag,city,d,lbl,'R3 风险选择'))
        else: cl.append((tag,city,d,ov,'案均管控'))
for tag in ['sy','jq']:
    for city,d,ov,lbl,cc in city_rows(tag):
        if d['pp_gap']>0 and (ov.get('undec_amt_share') or 0)>=40:
            cl.append((tag,city,d,ov,'未决占比高→估损/结案管控'))
uw=sorted(set(uw),key=lambda x:-x[2]['pp_gap']); cl=sorted(set(cl),key=lambda x:-(x[4]=='案均管控' and x[2]['pp_gap'] or 0))
tn=lambda t:"商业" if t=='sy' else "交强"
html+="<h3 style='color:var(--uw)'>▍承保端（定价/核保）</h3><ul>"+("".join(f"<li><b>{tn(t)}</b> {esc(c)}｜LR差{d['pp_gap']:+.1f}pp｜{lbl}｜价/频/损 {shares(d)}｜<span class=act>{act}</span></li>" for t,c,d,lbl,act in uw) or "无")+"</ul>"
html+="<h3 style='color:var(--cl)'>▍理赔端（定损/时效/估损）</h3><ul>"+("".join(f"<li><b>{tn(t)}</b> {esc(c)}｜LR差{d['pp_gap']:+.1f}pp｜{act}｜未决额{num(ov.get('undec_amt_share'),1)}% 时效{num(ov.get('cycle_days'),1)}天</li>" for t,c,d,ov,act in cl) or "无")+"</ul>"

html+=f"""
<h2>七 数据边界与内部缺口（必须随结论交付）</h2>
<ul>
<li>「频率」用<b>结案强度（结案件÷保单）</b>近似，<b>≠报案出险率</b>；要真出险率需内部报案数据（⟂）。</li>
<li>未决/时效/续保仅<b>地市×险种</b>，<b>无法到车型×时效、渠道×未决</b>（fcx 与 claims_cube 维度不交叉）。</li>
<li>已决LR为 <b>YTD-through-Oct 未完全成熟</b>；叠加未决额占比高 → 真实最终LR大概率<b>高于</b>表中已决值。</li>
<li>11月无案件字段 → 11月新单真实赔付率不可算，nowcast 为<b>下限</b>（降价经逆选择还会抬出险率）。</li>
<li>需补内部数据：分车型×地市<b>真实出险率</b>、<b>NEV分账</b>、逐案未决账龄、<b>实付手续费率</b>、续保×出险交叉。</li>
</ul>

<h2>八 名词表（业务/领导速查）</h2>
<div class=gloss>
<div><b>已决赔付率 LR</b>＝已决赔款÷保费；100%＝不赚不亏（未含费用）。</div>
<div><b>件均保费</b>＝保费÷保单件数；越低＝卖越便宜（定价风险）。</div>
<div><b>折扣率</b>＝签单保费÷基础保费；越低折扣越深。</div>
<div><b>结案强度</b>＝结案件÷保单，近似出险频率（也含结案快慢）。</div>
<div><b>案均赔款</b>＝赔款÷结案件＝理赔定损端。</div>
<div><b>未决金额占比</b>＝未决÷(已决+未决)；高=已决LR未反映最终赔付。</div>
<div><b>时效</b>＝平均结案天数（商业≤1万、交强全部正常，口径不同）。</div>
<div><b>续保率</b>＝续保÷到期应续；反映留存与逆选择。</div>
<div><b>出险率</b>＝报案件数÷保单件数（本表用claims_cube口径）。</div>
<div><b>新车/续保</b>＝首年投保 vs 转保续保；风险与让利结构不同。</div>
<div><b>承保端 vs 理赔端</b>＝定价+核保 vs 定损+时效+估损，改善路径不同。</div>
<div><b>NEV</b>＝新能源汽车；<b>nowcast</b>＝用承保数据提前估未来赔付。</div>
<div><b>前8</b>＝该险种累计保费排名前8家（人保/平安/太保/中华/阳光/国寿/…）。</div>
<div><b>pp</b>＝百分点；<b>R1/R3</b>＝本报告可落地规则编号（收系数/风险选择）。</div>
</div>
<div class=foot>生成器 render_v2.py ← drill_data.json + peer_newrenew.json（全部数值 Python 预渲染、无内嵌脚本）。底稿 drill_out.txt；口径见 schemas/字段口径表.json v1.3。取数因沙箱限制分文件dump后组装（peer_newrenew.py / biz_full.json / jq_full.json / new_by.json）。</div>
</div></body></html>"""
open("outputs/202610_河北财险_承赔两端下钻_详解版_千问.html","w",encoding="utf-8").write(html)
print("V2_DONE",len(html),"bytes")
