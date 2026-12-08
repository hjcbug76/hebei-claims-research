# -*- coding: utf-8 -*-
"""
逐地市 卖便宜(定价) vs 保错人(出险率) vs 定损(案均) 分类
方法: 对每个地市, 国寿 vs 同地市全省加权, 恒等式 LR=出险率×案均÷件均保费 的对数乘性拆解
      → 定价块 = ln(件均保费_基准/件均保费_国寿) (国寿卖便宜→正)
      → 出险率块 = ln(出险率_国寿/出险率_基准)   (国寿保错人→正)
      → 案均块  = ln(案均_国寿/案均_基准)         (国寿赔多→正)
      主因=三块中最大者。R1停价=定价主因; R3风险选择=出险率主因。
叠加: 国寿该地市 11月本期月 全车型自主定价系数 + 10→11方向(是否还在降价)。
"""
import json, io, glob, math
import pandas as pd

cube = json.load(open("claims_cube.json", encoding="utf-8"))
ME, MEC = "国寿财险", "中国人寿财产保险股份有限公司"
W = 1e4
CITIES = ["石家庄市","唐山市","秦皇岛市","邯郸市","邢台市","保定市","张家口市","承德市","沧州市","廊坊市","衡水市"]

def city_rows(kind):
    d = {}
    for r in cube[kind]:
        c = r.get("city")
        if c: d.setdefault(c, []).append(r)
    return d

def m_company(r):
    if not (r and r.get("sign_prem") and r.get("sign_n") and r.get("closed_amt")): return None
    prem=r["sign_prem"]; n=r["sign_n"]; amt=r["closed_amt"]; cr=r.get("claim_rate") or 0
    per_prem=prem*W/n; per_paid=amt*W/n; lr=amt/prem; avg=per_paid/cr if cr else None
    return dict(per_prem=per_prem, lr=lr, cr=cr, avg=avg)

def m_market(rs):  # 该地市全省加权
    P=N=A=CRn=0.0
    for r in rs:
        if r.get("sign_prem") and r.get("sign_n") and r.get("closed_amt"):
            P+=r["sign_prem"]; N+=r["sign_n"]; A+=r["closed_amt"]; CRn+=(r.get("claim_rate") or 0)*r["sign_n"]
    if not (P and N): return None
    cr=CRn/N; per_prem=P*W/N; per_paid=A*W/N; avg=per_paid/cr if cr else None
    return dict(per_prem=per_prem, lr=A/P, cr=cr, avg=avg)

# 11月各地市 国寿 本期月 全车型系数
nov_f = glob.glob(r"D:\河北财险行业分析工作台\数据\202610\*11.23--11.29*.xlsx")[0]
ndf = pd.read_excel(nov_f, sheet_name="签单口径", header=None)
def nov_coef(block):
    for r in range(6,len(ndf)):
        if str(ndf.iat[r,0])==block and str(ndf.iat[r,1])==MEC:
            def nn(c):
                v=ndf.iat[r,c]
                try: return None if (v is None or (isinstance(v,float) and pd.isna(v))) else float(str(v).replace(',','').strip())
                except: return None
            return nn(81), nn(96)   # 系数全车型, 折扣率
    return None, None

o=io.StringIO()
def run(kind,label):
    d=city_rows(kind)
    me_by={r.get("city"):r for r in cube[kind] if r.get("company")==ME}
    prov=m_market(d.get("河北省",[]))
    o.write(f"\n############ {label} ############\n")
    o.write(f"{'地市':<7}{'国寿LR%':>8}{'全省LR%':>8}{'LR差pp':>8}{'件均保出国寿/全省':>15}{'出险率 国寿/全省':>15}{'主因':>10}{'11系数':>8}{'11折扣':>8}{'派工':>14}\n")
    rows=[]
    for city in CITIES:
        a=m_company(me_by.get(city)); b=m_market(d.get(city,[]))
        if not a or not b or not a["avg"] or not b["avg"] or not b["cr"] or not a["cr"]: continue
        # 对数乘性拆解 国寿 vs 全省
        c_price=math.log(b["per_prem"]/a["per_prem"])   # >0 国寿卖便宜
        c_freq =math.log(a["cr"]/b["cr"])                # >0 国寿出险多
        c_sev  =math.log(a["avg"]/b["avg"])              # >0 国寿赔多
        pos=[("定价",c_price),("出险率",c_freq),("案均",c_sev)]
        pos=[x for x in pos if x[1]>0] or [("无超额",0)]
        main=max(pos,key=lambda x:x[1])[0]
        pp=(a["lr"]-b["lr"])*100
        coef,disc=nov_coef(city)
        # 派工：仅对 LR高于全省(pp>0) 的机构给动作
        task=""
        if pp>0:
            if main=="定价": task="R1 停价/收系数"
            elif main=="出险率": task="R3 风险选择"
            else: task="定损管控"
        rows.append((city,a,b,pp,main,coef,disc,task))
        o.write(f"{city:<7}{a['lr']*100:>7.1f}{b['lr']*100:>7.1f}{pp:>+8.1f}"
                f"{a['per_prem']/b['per_prem']*100:>14.0f}%{a['cr']/b['cr']*100:>14.0f}%"
                f"{main:>10}{('%.3f'%coef) if coef else '—':>8}{('%.3f'%disc) if disc else '—':>8}{task:>14}\n")
    # 汇总清单
    sell=[r for r in rows if r[7].startswith("R1")]; risk=[r for r in rows if r[7].startswith("R3")]; sev=[r for r in rows if r[7].startswith("定损")]
    def j(lst, fmt):
        items=[fmt(r) for r in sorted(lst,key=lambda x:-x[3])]
        return "、".join(items) if items else "无"
    o.write("\n  >> R1 停价/收系数（卖便宜主因）: "+j(sell, lambda r: "%s(%+.1fpp,11系数%s)"%(r[0],r[3],("%.3f"%r[5] if r[5] else "-")))+"\n")
    o.write("  >> R3 风险选择（保错人主因）: "+j(risk, lambda r: "%s(%+.1fpp,出险率%.1f%%vs%.1f%%)"%(r[0],r[3],r[1]["cr"]*100,r[2]["cr"]*100))+"\n")
    o.write("  >> 定损管控（案均主因）: "+j(sev, lambda r: "%s(%+.1fpp)"%(r[0],r[3]))+"\n")
    o.write("  >> LR低于/持平全省（暂不处置）: "+("、".join("%s(%+.1fpp)"%(r[0],r[3]) for r in rows if not r[7]) or "无")+"\n")

run("sy","商业险")
run("jq","交强险")
o.write("\n[口径] 主因=对数乘性三块中最大项; 件均保出国寿/全省<100%=更便宜, 出险率比>100%=更高频。\n")
o.write("[注意] 11月系数为该地市国寿本期月全车型系数, 用于叠加判断'是否仍在降价'(R1紧迫度)。交强无自主系数, 其11系数列仅供参考(交强问题恒为出险率侧)。\n")
open("city_drill.txt","w",encoding="utf-8").write(o.getvalue())
print("CITY_DONE")
