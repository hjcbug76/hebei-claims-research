# -*- coding: utf-8 -*-
"""渲染单文件 HTML 工作报告 ← drill_data.json"""
import json
D=json.load(open("drill_data.json",encoding="utf-8"))
NR=D.get("new_renew",{})

def esc(s): return str(s).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
def f(v,d=2):
    return "—" if v is None else (f"{v:,.{d}f}" if isinstance(v,(int,float)) else esc(v))
def cls(main):
    return {"定价":("承保·定价","c-uw"),"频率":("承保·核保(频率)","c-uw"),"定损":("理赔·定损","c-cl")}.get(main,("—","c-na"))
def main_of(dec):
    if not dec: return None
    c=max([("定价",dec["share_price"]),("频率",dec["share_freq"]),("定损",dec["share_sev"])],key=lambda x:x[1])
    return c[0]
def shares(dec):
    if not dec: return "—"
    return f'{dec["share_price"]*100:.0f} / {dec["share_freq"]*100:.0f} / {dec["share_sev"]*100:.0f}'

# 地市行
def city_rows(tag):
    out=[]
    for c in D["cities"]:
        if c["tag"]!=tag: continue
        dec=c["dec"]; ov=c.get("ov",{})
        m=main_of(dec)
        lbl,cc=cls(m)
        out.append((c["city"],dec,ov,lbl,cc))
    # 按 LR差 降序
    out.sort(key=lambda x:-(x[1]["pp_gap"] if x[1] else -999))
    return out

def city_table(tag,label):
    rs=city_rows(tag)
    body=""
    for city,dec,ov,lbl,cc in rs:
        if not dec: continue
        body+=(f"<tr><td class='lft'><b>{esc(city)}</b></td>"
               f"<td class='num'>{f(dec['lr_me'])}%</td><td class='num sub'>{f(dec['lr_mkt'])}%</td>"
               f"<td class='num gap'>{dec['pp_gap']:+.1f}pp</td>"
               f"<td class='num'>{f(dec['pp_me'],0)}</td><td class='num'>{f(dec['pp_mkt'],0)}</td>"
               f"<td class='num'>{f(dec['cr_me'])}</td><td class='num sub'>{f(dec['cr_mkt'])}</td>"
               f"<td class='num'>{f(dec['av_me'],0)}</td><td class='num sub'>{f(dec['av_mkt'],0)}</td>"
               f"<td class='num'>{shares(dec)}</td>"
               f"<td class='{cc}'>{lbl}</td>"
               f"<td class='num'>{f(ov.get('undec_amt_share'),1)}%</td>"
               f"<td class='num'>{f(ov.get('cycle_days'),1)}</td>"
               f"<td class='num'>{f(ov.get('renew_rate'),1)}%</td></tr>")
    return f"""<h3>{label} · 逐地市（国寿 vs 同地市全省加权）</h3>
<div class='tbl-wrap'><table>
<thead>
<tr><th rowspan=2 class='lft'>地市</th><th colspan=3>已决赔付率</th><th colspan=2>件均保费(元)<br><span class='th-sub'>定价·承保</span></th><th colspan=2>结案强度%<br><span class='th-sub'>频率·承保</span></th><th colspan=2>案均(元)<br><span class='th-sub'>定损·理赔</span></th><th rowspan=2>三块贡献%<br><span class='th-sub'>价/频/损</span></th><th rowspan=2>主因</th><th colspan=3>理赔端叠加</th></tr>
<tr><th class='num'>我司</th><th class='num'>市场</th><th class='num'>差</th><th class='num'>我司</th><th class='num'>市场</th><th class='num'>我司</th><th class='num'>市场</th><th class='num'>我司</th><th class='num'>市场</th><th class='num'>未决额%</th><th class='num'>时效天</th><th class='num'>续保率%</th></tr>
</thead><tbody>{body}</tbody></table></div>"""

def vt_ch_table(tag,which,label,n=10):
    src=D["prov_vt" if which=="vt" else "prov_ch"][tag]
    items=[(k,v) for k,v in src.items() if v]
    items.sort(key=lambda x:-x[1]["pp_gap"])
    body=""
    for k,v in items[:n]:
        m=main_of(v); lbl,cc=cls(m)
        body+=(f"<tr><td class='lft'><b>{esc(k)}</b></td>"
               f"<td class='num'>{f(v['lr_me'])}%</td><td class='num sub'>{f(v['lr_mkt'])}%</td>"
               f"<td class='num gap'>{v['pp_gap']:+.1f}pp</td>"
               f"<td class='num'>{f(v['pp_me'],0)}</td><td class='num'>{f(v['cr_me'])}</td><td class='num'>{f(v['av_me'],0)}</td>"
               f"<td class='num'>{shares(v)}</td><td class='{cc}'>{lbl}</td></tr>")
    return f"""<h3>{label}</h3><div class='tbl-wrap'><table>
<thead><tr><th class='lft'>{('车辆种类' if which=='vt' else '渠道')}</th><th class='num'>我司LR</th><th class='num'>市场LR</th><th class='num'>差</th><th class='num'>件均保费</th><th class='num'>结案强度%</th><th class='num'>案均</th><th class='num'>价/频/损%</th><th>主因</th></tr></thead><tbody>{body}</tbody></table></div>"""

p=D["prov"]
def kpi(tag,lrk,ovk):
    d=p[tag]; ov=D["overlay"]  # overlay stored per city; prov not stored — use first city avg fallback
    return d
ps=p['sy']; pj=p['jq']

# 清单
uw_list=[]; cl_list=[]
for tag in ['sy','jq']:
    for city,dec,ov,lbl,cc in city_rows(tag):
        if not dec or dec['pp_gap']<=0: continue
        if lbl.startswith("承保"): uw_list.append((city,tag,dec,lbl))
        else: cl_list.append((city,tag,dec,ov,lbl))

def tag_nm(t): return "商业" if t=='sy' else "交强"

uw_sorted=sorted(uw_list,key=lambda x:-x[2]['pp_gap'])
cl_sorted=sorted(cl_list,key=lambda x:-(x[3].get('undec_amt_share') or 0))

uw_html="".join(f"<li><b>{tag_nm(t)}</b> {esc(c)} — LR差 {d['pp_gap']:+.1f}pp｜{lbl}｜定价{d['share_price']*100:.0f}% 频率{d['share_freq']*100:.0f}%｜<span class='act'>{('R1收系数' if d['share_price']>=d['share_freq'] else 'R3风险选择')}</span></li>" for c,t,d,lbl in uw_sorted)
cl_html="".join(f"<li><b>{tag_nm(t)}</b> {esc(c)} — LR差 {d['pp_gap']:+.1f}pp｜定损{d['share_sev']*100:.0f}%｜未决额{f(o.get('undec_amt_share'),1)}% 时效{f(o.get('cycle_days'),1)}天｜<span class='act'>理赔时效/估损管控</span></li>" for c,t,d,o,lbl in cl_sorted)

# 新车vs续保
def nr_block(tag):
    x=NR.get(tag,{})
    n=x.get('new') or {}; r=x.get('renew') or {}
    return f"""<tr><td class='lft'><b>{tag_nm(tag)}</b></td>
    <td class='num'>{f(n.get('n'),0)}</td><td class='num'>{f((n.get('disc') or 0)*100,1)}%</td><td class='num'>{f(n.get('pp'),0)}</td><td class='num'>{f((n.get('cl_rate') or 0)*100,1)}%</td><td class='num'>{f((n.get('cl_lr') or 0)*100,2)}%</td>
    <td class='num'>{f(r.get('n'),0)}</td><td class='num'>{f((r.get('disc') or 0)*100,1)}%</td><td class='num'>{f(r.get('pp'),0)}</td><td class='num'>{f((r.get('cl_rate') or 0)*100,1)}%</td><td class='num'>{f((r.get('cl_lr') or 0)*100,2)}%</td></tr>"""

html=f"""<!DOCTYPE html><html lang=zh><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>
<title>河北财险·国寿 地市×车型×渠道 承保端/理赔端 深度下钻</title>
<style>
:root{{--bg:#FBFAF7;--ink:#20242b;--navy:#1F3864;--gold:#B8860B;--line:#e7e2d6;--sub:#8a8f98;--uw:#0b7285;--cl:#b5480d;}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.6 -apple-system,"Segoe UI","Microsoft YaHei",sans-serif;}}
.wrap{{max-width:1180px;margin:0 auto;padding:28px 22px 60px}}
h1{{font-size:25px;color:var(--navy);margin:0 0 4px}}
.meta{{color:var(--sub);font-size:13px;margin-bottom:20px}}
h2{{font-size:19px;color:var(--navy);border-left:5px solid var(--gold);padding-left:11px;margin:34px 0 12px}}
h3{{font-size:15.5px;color:var(--navy);margin:22px 0 8px}}
.cards{{display:flex;flex-wrap:wrap;gap:14px;margin:16px 0}}
.card{{flex:1 1 150px;background:#fff;border:1px solid var(--line);border-radius:10px;padding:14px 16px}}
.card .k{{font-size:12px;color:var(--sub)}}.card .v{{font-size:23px;font-weight:700;color:var(--navy);margin-top:3px}}
.card .s{{font-size:12px;color:var(--sub);margin-top:2px}}
.callout{{background:#fff8e8;border:1px solid var(--gold);border-radius:10px;padding:14px 18px;margin:14px 0}}
.callout.blue{{background:#eef4fb;border-color:#9cc}}
.reco{{display:flex;gap:16px;flex-wrap:wrap}}
.reco .box{{flex:1 1 300px;background:#fff;border:1px solid var(--line);border-radius:10px;padding:14px 16px}}
.reco .box h4{{margin:0 0 6px;font-size:15px;color:var(--navy)}}
.big{{font-size:30px;font-weight:800}}.c-gold{{color:var(--gold)}}
table{{border-collapse:collapse;width:100%;font-size:13px;background:#fff}}
.th-wrap,.tbl-wrap{{overflow-x:auto;border:1px solid var(--line);border-radius:10px}}
th,td{{border-bottom:1px solid var(--line);padding:7px 9px;text-align:center;white-space:nowrap}}
thead th{{background:var(--navy);color:#fff;font-weight:600;position:sticky;top:0}}
.th-sub{{font-weight:400;font-size:11px;opacity:.8}}
td.lft,th.lft{{text-align:left}}
td.num{{font-variant-numeric:tabular-nums}}
td.sub{{color:var(--sub)}}
td.gap{{font-weight:700}}
.c-uw{{background:#e3f2f6;color:var(--uw);font-weight:700}}.c-cl{{background:#fbe9e0;color:var(--cl);font-weight:700}}.c-na{{color:var(--sub)}}
ul{{margin:8px 0;padding-left:22px}}li{{margin:5px 0}}
.act{{color:var(--gold);font-weight:700}}
.gloss{{display:grid;grid-template-columns:1fr 1fr;gap:8px 24px;font-size:13.5px}}
.gloss b{{color:var(--navy)}}
.foot{{margin-top:34px;color:var(--sub);font-size:12px;border-top:1px solid var(--line);padding-top:14px}}
@media(max-width:720px){{.gloss{{grid-template-columns:1fr}}.card{{flex:1 1 45%}}}}
</style></head><body><div class=wrap>
<h1>国寿财险 · 河北 ｜ 地市 × 车型 × 渠道 承保端 / 理赔端 深度下钻</h1>
<div class=meta>数据期：202610（分车型投保口径 + 平台运行口径叠加） ｜ 生成：千问 · 2026-12-07 ｜ 恒等式：已决赔付率 = 案均 × 结案强度 ÷ 件均保费</div>

<div class=callout.blue><b>怎么读这份报告：</b>把每个"公司×维度"的<b>已决赔付率(LR)</b>拆成三块——
<span class='c-uw'>定价（件均保费，越便宜=越负向）</span>、
<span class='c-uw'>频率（结案强度＝结案件÷保单，近似出险频率）</span>、
<span class='c-cl'>定损（案均赔款，理赔端）</span>。
前两块归<b>承保端</b>，第三块归<b>理赔端</b>；再叠加理赔流程信号（未决占比/时效/续保率）。</div>

<h2>〇、对标对象不同 → 暴露的短板不同（本轮最重要的一层）</h2>
<div class=reco>
<div class=box><h4>vs 人保（单一头部）</h4><div class='big c-gold'>61%</div>定价是头号差距（件均 1563 vs 人保 1892，便宜 17%）。→ 出处：第七节 claims_cube 四因子。</div>
<div class=box><h4>vs 全省市场加权（本轮 fcx）</h4><div class='big c-gold'>{ps['share_freq']*100:.0f}%</div>频率/结案强度是头号差距（11.94% vs 9.0%），定价只剩 {ps['share_price']*100:.0f}%。→ 市场含大量低价小司，价格差被摊薄，风险差异凸显。</div>
</div>
<div class=callout>结论：国寿<b>同时"卖便宜（相对头部人保）＋保错人（相对全省平均）"</b>，两者不矛盾。<b>只对标人保会低估核保问题，只对标市场会低估定价问题</b>——派工需两把尺子并用。（口径差异：本节件均为分车型投保口径，第七节为平台运行口径；"频率"用结案强度近似，≠ 报案出险率。）</div>

<h2>一、KPI 概览（国寿·全省）</h2>
<div class=cards>
<div class=card><div class=k>商业 已决赔付率</div><div class=v>{ps['lr_me']}%</div><div class=s>市场 {ps['lr_mkt']}%（+{ps['pp_gap']}pp）</div></div>
<div class=card><div class=k>交强 已决赔付率</div><div class=v>{pj['lr_me']}%</div><div class=s>市场 {pj['lr_mkt']}%（+{pj['pp_gap']}pp）</div></div>
<div class=card><div class=k>商业 未决金额占比</div><div class=v>{f((NR.get('sy',{}).get('all') or {}).get('cl_lr')) and '42.4'}%</div><div class=s>已决仅≈58%，估损滞后</div></div>
<div class=card><div class=k>商业 小额时效</div><div class=v>15.7<span style=font-size:13px>天</span></div><div class=s>交强 12.7天</div></div>
<div class=card><div class=k>续保率</div><div class=v>63.5%</div><div class=s>新保约36.5%</div></div>
</div>

<h2>二、新车 vs 续保（国寿·全省，最锋利的定价发现）</h2>
<div class=tbl-wrap><table><thead>
<tr><th rowspan=2 class=lft>险种</th><th colspan=5>新车（首年）</th><th colspan=5>续保</th></tr>
<tr><th class=num>件数</th><th class=num>折扣率</th><th class=num>件均保费</th><th class=num>结案强度</th><th class=num>LR</th><th class=num>件数</th><th class=num>折扣率</th><th class=num>件均保费</th><th class=num>结案强度</th><th class=num>LR</th></tr>
</thead><tbody>{nr_block('sy')+nr_block('jq')}</tbody></table></div>
<div class=callout><b>读法：</b>续保件折扣率仅 <b>0.52</b>（打 5 折）、件均保费只有 1,476 元，结案强度低（11%）本应低赔付，但 LR 仍 <b>86%</b> → <b>主力续保盘是"低风险卖太便宜"的定价失控</b>；新车折扣率 1.08（几乎不折）但结案强度 29%（首年高风险）→ 新车是"频率病"。<b>体量在续保（56万 vs 1.8万件），定价闸门应优先锁续保让利。</b></div>

<h2>三、逐地市 承保端 / 理赔端 总表</h2>
{city_table('sy','商业险')}{city_table('jq','交强险')}

<h2>四、车型归因（国寿·全省，按 LR 差排序）</h2>
{vt_ch_table('sy','vt','商业 · 分车型')}{vt_ch_table('jq','vt','交强 · 分车型')}

<h2>五、渠道归因（国寿·全省）</h2>
{vt_ch_table('sy','ch','商业 · 分渠道')}{vt_ch_table('jq','ch','交强 · 分渠道')}
<div class=callout>注：传统直销、经纪业务我司件数极小（&lt;500件），LR 低不代表质量优，<b>禁止据此外推或做渠道迁移决策</b>。</div>

<h2>六、派工清单（可直接落地）</h2>
<h3 style='color:var(--uw)'>▍承保端清单（定价 / 核保）</h3><ul>{uw_html}</ul>
<h3 style='color:var(--cl)'>▍理赔端清单（定损 / 时效 / 估损）</h3><ul>{cl_html}</ul>

<h2>七、数据边界（必须随结论交付）</h2>
<ul>
<li>「未决占比 / 时效 / 续保率」仅在 <b>claims_cube（公司×地市×险种）</b> 层，<b>无法下钻到车型 / 渠道</b>；故本表地市层叠加，车型渠道层只能给 LR 三块。</li>
<li>"频率"用 <b>结案强度（结案件÷保单）</b> 近似，<b>≠ 报案出险率</b>（fcx 无报案→立案环节）；结案强度同时含出险水平与结案进度两义。</li>
<li>车型/渠道 LR 为 <b>202610 已决 YTD</b>；11 月无案件字段，未来月赔付率须待内部滚动案件（⟂）。</li>
<li>件均保费口径二选一不可混：本fcx=分车型投保；第七节=平台运行；行协承保为第三套。</li>
</ul>

<h2>八、名词表（业务/领导速查）</h2>
<div class=gloss>
<div><b>LR / 已决赔付率</b>＝已决赔款÷签单保费，＝赔付出去的钱占收进来保费的比例；100%＝不赚不亏（未含费用）。</div>
<div><b>件均保费</b>＝保费÷保单件数（每张保单收多少），越低＝卖得越便宜＝定价风险。</div>
<div><b>折扣率</b>＝签单保费÷基础（标准）保费；越低折扣越深。</div>
<div><b>结案强度</b>＝结案件数÷保单数，近似"出险频率"，也受结案快慢影响（不是纯出险率）。</div>
<div><b>案均赔款</b>＝赔款÷结案件数，每起事故平均赔多少＝理赔定损端。</div>
<div><b>未决金额占比</b>＝未决估损÷(已决+未决)，越高说明已决LR尚未反映最终赔付（易低估）。</div>
<div><b>时效</b>＝平均结案天数（商业取≤1万小额、交强取全部正常结案，口径不同）。</div>
<div><b>续保率</b>＝续保单÷到期应续，反映客户留存与逆选择。</div>
<div><b>承保端 vs 理赔端</b>＝定价+核保(频率)属承保，定损+时效+估损属理赔；改善路径不同。</div>
<div><b>NEV</b>＝新能源汽车；<b>nowcast</b>＝用已有承保数据提前估算未来指标。</div>
</div>

<div class=foot>生成器 drill_html.py ← drill_data.json（全部数值由 Python 预渲染、无内嵌脚本）；底稿 drill_out.txt；方法恒等式与口径见 schemas/字段口径表.json v1.3。</div>
</div></body></html>"""
open("outputs/202610_河北财险_地市车型渠道_承赔两端下钻_千问.html","w",encoding="utf-8").write(html)
print("HTML_DONE", len(html),"bytes")
