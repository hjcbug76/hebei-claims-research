# -*- coding: utf-8 -*-
"""
LR 因子拆解 + 折扣变化 vs 出险率变化 对比
恒等式: LR = 出险率 × 案均赔款 ÷ 件均保费  (件均赔款 = 出险率×案均)
A) 横截面(202610,河北省): 国寿/人保/太保/平安 + 全省加权 → 三因子并排
B) 国寿 vs 人保 商业LR差 乘性拆解: 定价 / 出险率 / 案均 三块贡献占比
C) 时间维(10→11月): 折扣(系数)漂移可观测→直接给LR贡献; 出险率漂移无11月案件数据→不可观测, 给逆选择敏感性区间
单位: 金额=元; 赔付率/出险率=%; 系数=原值。
"""
import json, io, glob
import pandas as pd

cube = json.load(open("claims_cube.json", encoding="utf-8"))
ME, RB, TB, PA = "国寿财险", "人保财险", "太保财险", "平安财险"
W = 1e4  # 万元→元

def rows(kind):
    return {r["company"]: r for r in cube[kind] if r.get("city") == "河北省"}

def metrics(r):
    prem = r.get("sign_prem"); n = r.get("sign_n"); amt = r.get("closed_amt")
    if not (prem and n and amt):
        return None
    per_prem = prem * W / n                 # 件均保费 元
    lr = amt / prem                         # 已决赔付率(=simple_lr口径)
    cr = r.get("claim_rate") or 0           # 出险率(件均口径,已含在claims_cube)
    per_paid = amt * W / n                  # 件均赔款 元
    avg_case = (per_paid / cr) if cr else None  # 案均赔款 元
    return dict(per_prem=per_prem, lr=lr, cr=cr, per_paid=per_paid, avg_case=avg_case)

def market(kind):
    P = N = A = 0.0; CRn = 0.0
    for r in rows(kind).values():
        if r.get("sign_prem") and r.get("sign_n") and r.get("closed_amt"):
            P += r["sign_prem"]; N += r["sign_n"]; A += r["closed_amt"]
            CRn += (r.get("claim_rate") or 0) * r["sign_n"]
    if not (P and N): return None
    cr = CRn / N
    per_prem = P * W / N; per_paid = A * W / N
    return dict(per_prem=per_prem, lr=A / P, cr=cr, per_paid=per_paid, avg_case=per_paid / cr if cr else None)

o = io.StringIO()
def tbl(kind, label):
    o.write(f"\n===== 表A [{label}] 河北省 三因子 (202610已决口径) =====\n")
    o.write(f"{'主体':<8}{'出险率%':>9}{'件均保费':>10}{'案均赔款':>10}{'件均赔款':>10}{'已决LR%':>9}{'校验恒等式':>12}\n")
    m = rows(kind)
    order = [(ME,"国寿"),(RB,"人保"),(TB,"太保"),(PA,"平安")]
    for co,nm in order:
        v = metrics(m.get(co)) if co in m else None
        if not v: continue
        chk = v["cr"]*v["avg_case"]/v["per_prem"]*100  # 应=LR
        o.write(f"{nm:<8}{v['cr']*100:>9.2f}{v['per_prem']:>10.0f}{v['avg_case']:>10.0f}{v['per_paid']:>10.0f}{v['lr']*100:>9.2f}{chk:>11.2f}%\n")
    mv = market(kind)
    chk = mv["cr"]*mv["avg_case"]/mv["per_prem"]*100
    o.write(f"{'全省加权':<7}{mv['cr']*100:>8.2f}{mv['per_prem']:>10.0f}{mv['avg_case']:>10.0f}{mv['per_paid']:>10.0f}{mv['lr']*100:>9.2f}{chk:>11.2f}%\n")
    return m, mv

mSy, mvSy = tbl("sy", "商业险")
mJq, mvJq = tbl("jq", "交强险")

# 表B 国寿vs人保 商业LR差乘性拆解
def decomp(m, co_a, co_b, label):
    a = metrics(m[co_a]); b = metrics(m[co_b])
    if not a or not b: return
    lr_a, lr_b = a["lr"], b["lr"]
    # LR = cr*avg/per_prem ; ln差可加性拆解
    import math
    ln_gap = math.log(lr_a/lr_b)
    c_price = math.log(b["per_prem"]/a["per_prem"])   # 我司件均保费低→LR高, 正贡献
    c_freq  = math.log(a["cr"]/b["cr"])               # 我司出险率高→LR高
    c_sev   = math.log(a["avg_case"]/b["avg_case"])   # 我司案均高→LR高
    tot = c_price+c_freq+c_sev
    o.write(f"\n===== 表B [{label}] 国寿 vs 人保 LR差拆解 (对数乘性) =====\n")
    o.write(f"  国寿LR={lr_a*100:.2f}%  人保LR={lr_b*100:.2f}%  差={ (lr_a-lr_b)*100:+.2f}pp\n")
    o.write(f"  定价(件均保费 国寿{a['per_prem']:.0f} vs 人保{b['per_prem']:.0f}): 贡献 {c_price/tot*100:5.1f}%  ({c_price/ln_gap if ln_gap else 0*100:.1f}% of ln gap)\n")
    o.write(f"  出险率(国寿{a['cr']*100:.2f}% vs 人保{b['cr']*100:.2f}%): 贡献 {c_freq/tot*100:5.1f}%\n")
    o.write(f"  案均赔款(国寿{a['avg_case']:.0f} vs 人保{b['avg_case']:.0f}): 贡献 {c_sev/tot*100:5.1f}%\n")
    # 折算成 pp：把每块按比例摊到实际LR差(用线性近似)
    pp = (lr_a-lr_b)*100
    o.write(f"  → 折算pp: 定价≈{c_price/tot*pp:+.2f}pp  出险率≈{c_freq/tot*pp:+.2f}pp  案均≈{c_sev/tot*pp:+.2f}pp\n")
    o.write(f"  (注: '定价'块 = 折扣/系数差异; '出险率'块 = 风险选择差异; 两者是'卖便宜' vs '保错人'的区分)\n")

decomp(mSy, ME, RB, "商业")

# 表C 时间维: 折扣漂移(可观测) vs 出险率漂移(不可观测)
o.write("\n===== 表C 10月→11月：折扣变化(可观测) vs 出险率变化(不可观测) =====\n")
oct_f = glob.glob(r"D:\河北财险行业分析工作台\数据\202610\*10月*车险承保情况统计*.xlsx")[0]
nov_f = glob.glob(r"D:\河北财险行业分析工作台\数据\202610\*11.23--11.29*.xlsx")[0]
MEC = "中国人寿财产保险股份有限公司"
odf = pd.read_excel(oct_f, sheet_name="签单口径", header=None)
ndf = pd.read_excel(nov_f, sheet_name="签单口径", header=None)
def find(df,nm):
    for r in range(6,len(df)):
        if str(df.iat[r,1])==nm and str(df.iat[r,0])=='zz全省': return r
    return None
def nn(v):
    try:
        return None if (v is None or (isinstance(v,float) and pd.isna(v))) else float(str(v).replace(',','').replace('%','').strip())
    except: return None
orow=fidx=find(odf,MEC); nrow=find(ndf,MEC)
# 10月年累计系数 vs 11月本期月系数; 折扣率同理
coef = {
 '全车型': (nn(odf.iat[orow,77]), nn(ndf.iat[nrow,81])),
 '非新能源': (nn(odf.iat[orow,82]), nn(ndf.iat[nrow,86])),
 '新能源': (nn(odf.iat[orow,87]), nn(ndf.iat[nrow,91])),
}
disc = (nn(odf.iat[orow,92]), nn(ndf.iat[nrow,96]))
base_lr = metrics(mSy[ME])["lr"]
o.write(f"  [折扣/价格 = 可观测]  已实现商业LR^10 = {base_lr*100:.2f}%\n")
for seg,(c10,c11) in coef.items():
    if not(c10 and c11): continue
    d = (c11/c10-1)*100
    imp = base_lr*(c10/c11)
    o.write(f"    系数{seg}: {c10}→{c11} ({d:+.1f}%) → 隐含LR={imp*100:.2f}%  折扣对LR贡献={ (imp-base_lr)*100:+.2f}pp\n")
o.write(f"    折扣率: {disc[0]}→{disc[1]} ({(disc[1]/disc[0]-1)*100:+.1f}%)\n")
o.write("  [出险率 = 不可观测] 11月周表无案件字段, 出险率^11无法直接得.\n")
o.write(f"    10月我司商业出险率={metrics(mSy[ME])['cr']*100:.2f}%, 人保={metrics(mSy[RB])['cr']*100:.2f}% (我司已高{ (metrics(mSy[ME])['cr']-metrics(mSy[RB])['cr'])*100:+.2f}pp)\n")
o.write("    逆选择敏感性: 燃油深折扣(系数-7%)通常伴随高风险流入, 若出险率额外+3%:\n")
c10n,c11n=coef['非新能源']; imp0=base_lr*(c10n/c11n)
for dcr in (0.03,0.05):
    imp2=imp0*(1+dcr)
    o.write(f"      出险率+{dcr*100:.0f}% → 非新能源隐含LR {imp0*100:.2f}%→{imp2*100:.2f}% (再+{ (imp2-imp0)*100:.2f}pp)\n")
o.write("\n  结论: 折扣效应是【确定且已量化】(非新能源+6.39pp); 出险率效应【方向必恶化、幅度待内部案件数据坐实(⟂)】。\n")
o.write("        降价与出险率非独立——价格战通过逆选择同时抬高分子(出险率), 现nowcast按出险率不变, 属【下限估计】。\n")

open("decomp_out.txt","w",encoding="utf-8").write(o.getvalue())
print("DECOMP_DONE")
