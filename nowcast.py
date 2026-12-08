# -*- coding: utf-8 -*-
"""
新单隐含赔付率 nowcast (原 R3)
方法：恒等式 LR = 件均赔款 / 件均保费。
  已实现LR^10(YTD,claims_cube) 内嵌的是 10月年累计系数(定价水平)。
  把同一承保cohort的赔付成本(件均赔款，取决于风险不取决于价)保留，
  仅按价格漂移重估 → 隐含LR^11 = 已实现LR^10 × (系数^10 / 系数^11)。
  交强无自主定价系数 → 价格杠杆=0 → 隐含LR^11 = 已实现LR^10。
前提(显式)：标准保费与车型/NCD结构不变；件均赔款用10月已决近似11月新单风险。
输出单位：赔付率为小数(×100=%)；件均保费/赔款为元；系数/折扣率为原值。
"""
import pandas as pd, glob, json, io

GLOB_NOV = r"D:\河北财险行业分析工作台\数据\202610\*11.23--11.29*.xlsx"
GLOB_OCT = r"D:\河北财险行业分析工作台\数据\202610\*10月*车险承保情况统计*.xlsx"
ME = "中国人寿财产保险股份有限公司"

def num(v):
    try:
        if v is None or (isinstance(v, float) and pd.isna(v)):
            return None
        return float(str(v).replace(",", "").replace("%", "").strip())
    except Exception:
        return None

def find_row(df, block, name):
    for r in range(6, len(df)):
        if str(df.iat[r, 0]) == block and str(df.iat[r, 1]) == name:
            return r
    return None

# ---------- 1) 10月已实现 (claims_cube, 公司×地市×险种, 单位: 万元/件/元) ----------
cube = json.load(open("claims_cube.json", encoding="utf-8"))
def city_row(kind, city):
    for r in cube[kind]:
        if r.get("company") == "国寿财险" and r.get("city") == city:
            return r
    return None

# ---------- 2) 系数：10月年累计(定价基准) + 11月本期月(新单价) ----------
oct_f = glob.glob(GLOB_OCT)[0]
odf = pd.read_excel(oct_f, sheet_name="签单口径", header=None)
o_me = find_row(odf, "zz全省", ME)
OCT_YTD = {  # 年累计系数 = 已实现LR内嵌的定价水平
    "全车型": num(odf.iat[o_me, 77]), "非新能源": num(odf.iat[o_me, 82]), "新能源": num(odf.iat[o_me, 87]),
}
OCT_MON = {  # 10月单月系数(参考)
    "全车型": num(odf.iat[o_me, 58]), "非新能源": num(odf.iat[o_me, 63]), "新能源": num(odf.iat[o_me, 68]),
}
OCT_DISC = num(odf.iat[o_me, 92])  # 年折扣率

nov_f = glob.glob(GLOB_NOV)[0]
ndf = pd.read_excel(nov_f, sheet_name="签单口径", header=None)
n_me = find_row(ndf, "zz全省", ME)
NOV_MON = {  # 11月本期月系数 = 新单实际定价水平
    "全车型": num(ndf.iat[n_me, 81]), "非新能源": num(ndf.iat[n_me, 86]), "新能源": num(ndf.iat[n_me, 91]),
}
NOV_DISC = num(ndf.iat[n_me, 96])

o = io.StringIO()
o.write("============ 新单隐含赔付率 nowcast (国寿财险 · 河北全省) ============\n")
o.write(f"已实现LR 来源=claims_cube 202610; 系数 10月年累计={OCT_YTD}; 11月本期月={NOV_MON}\n")
o.write(f"折扣率 10月年={OCT_DISC} → 11月月={NOV_DISC}\n\n")

def nowcast(kind, city, label):
    r = city_row(kind, city)
    if not r:
        return
    prem = r.get("sign_prem"); n = r.get("sign_n"); lr = r.get("simple_lr"); ca = r.get("closed_amt")
    avg_claim = (ca*1e4/n) if (ca and n) else r.get("avg_closed_amt")
    per_prem = (prem*1e4/n) if (prem and n) else None
    o.write(f"[{label}] 件均保费^10={None if per_prem is None else round(per_prem,1)}元 "
            f"件均赔款^10={None if avg_claim is None else round(avg_claim,1)}元 "
            f"已实现LR^10={None if lr is None else round(lr*100,2)}%\n")
    if kind == "sy":  # 商业：有三种系数档
        for seg in ["全车型", "非新能源", "新能源"]:
            c10 = OCT_YTD[seg]; c11 = NOV_MON[seg]
            if not (c10 and c11):
                continue
            imp = lr * (c10 / c11)
            new_pp = per_prem * (c11 / c10)
            o.write(f"    隐含LR(11月·{seg}档): 系数{c10}→{c11} | 重定价件均保费 {per_prem:.0f}→{new_pp:.0f}元 "
                    f"| 隐含LR={imp*100:.2f}%  ({'恶化' if imp>lr else '改善'} {abs((imp-lr)*100):.2f}pp)\n")
    else:  # 交强：无自主系数 → 价格杠杆0
        o.write(f"    交强险：无自主定价系数 → 价格杠杆=0 → 隐含LR^11 = 已实现LR^10 = {lr*100:.2f}%\n")
        o.write(f"    (改善交强唯一路径=风险选择/不续劣质车，非提价)\n")
    o.write("\n")

# 全省两险
nowcast("sy", "河北省", "商业·全省合计")
nowcast("jq", "河北省", "交强·全省合计")

# 逐地市 商业 + 交强 已实现LR（结构分化观察）
o.write("---- 逐地市 已实现LR^10 (下钻定位，11月隐含LR需该地市系数才能算，见脚本尾) ----\n")
o.write("  地市        商业LR^10   交强LR^10   商业件均保费  商业件均赔款\n")
for city in ["石家庄市","唐山市","秦皇岛市","邯郸市","邢台市","保定市","张家口市","承德市","沧州市","廊坊市","衡水市"]:
    s = city_row("sy", city); j = city_row("jq", city)
    if not s: continue
    pp = (s["sign_prem"]*1e4/s["sign_n"]) if s.get("sign_prem") and s.get("sign_n") else None
    ac = (s["closed_amt"]*1e4/s["sign_n"]) if s.get("closed_amt") and s.get("sign_n") else None
    o.write(f"  {city:<8}  {s['simple_lr']*100:>6.2f}%   {j['simple_lr']*100 if j else 0:>6.2f}%   "
            f"{pp if pp is None else round(pp,0)}元   {ac if ac is None else round(ac,0)}元\n")

o.write("\n==== 前提与缺口（务必随结论一起交付）====\n")
o.write("1) 件均赔款用10月已决近似11月新单风险(假设同质)；真实11月赔付须待案件数据(⟂无)。\n")
o.write("2) 系数漂移代理价格；标准保费/车型结构假设不变——若新能源占比变动大，须做结构再加权(⟂-4)。\n")
o.write("3) 车型/新能源层的『赔付率』需内部NEV分账(⟂-8)，本脚本仅给价格侧nowcast。\n")
o.write("4) 已实现LR为YTD-through-Oct；与11月单月cohort非完全同期，属领先指标非结算值。\n")

open("nowcast_out.txt", "w", encoding="utf-8").write(o.getvalue())
print("NOWCAST_DONE")
