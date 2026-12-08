# -*- coding: utf-8 -*-
"""
地市×车型×渠道 深度下钻 → drill_data.json + drill_out.txt
复用 extract_fcx.metrics 口径（纯函数内联，避免重跑覆盖fcx.json）。
三块恒等式: cl_lr(已决赔付率) = cl_avg(案均·理赔) × cl_rate(结案强度≈承保频率) ÷ pp(件均保费·承保价)
  → 对数乘性拆解 国寿 vs 同层市场: 定价块 / 频率块 / 定损块
  → 承保端 = 定价+频率 ; 理赔端 = 定损(案均)
叠加 claims_cube(公司×地市×险种): 未决占比/时效/续保率/新单占比/出险率
"""
import pandas as pd, json, io, math, glob
import os
import paths
B = paths.CARTYPE_DIR + os.sep
MAP = json.load(open("fcx_codemap.json", encoding="utf-8"))
ME = "国寿财险"; W = 1e4
NUM = ['本年度累计保单数','上年同期','本年度累计保费','上年同期.1','累计基础保费','上年同期.2',
       '当月保单数','上年同期.3','当月签单保费','上年同期.4','当月基础保费','上年同期.5',
       '结案件数','累计已决赔款']
DIMS = ['地市名称','区县机构','车辆使用性质','车辆种类','渠道','公司']

def metrics(g):
    p_cum=g['本年度累计保费']/W; b_cum=g['累计基础保费']/W; n_cum=g['本年度累计保单数']
    cl_n=g['结案件数']; cl_a=g['累计已决赔款']/W
    return dict(cum=round(p_cum,1), base=round(b_cum,1),
        disc=(p_cum/b_cum) if b_cum else None,
        pp=(g['本年度累计保费']/n_cum) if n_cum else None,
        n=int(n_cum), cl_n=int(cl_n),
        cl_lr=(cl_a/p_cum) if p_cum else None,
        cl_avg=(g['累计已决赔款']/cl_n) if cl_n else None,
        cl_rate=(cl_n/n_cum) if n_cum else None)

def agg(df, keys):
    g=df.groupby(keys, dropna=False)[NUM].sum().reset_index()
    out=[]
    for _,r in g.iterrows():
        d={k:(r[k] if not isinstance(r[k],str) else r[k]) for k in (keys if isinstance(keys,list) else [keys])}
        d.update(metrics(r)); out.append(d)
    return out

def load(tag):
    fn = "全量_投保分地市商业.xlsx" if tag=='sy' else "全量_投保分地市交强.xlsx"
    df=pd.read_excel(B+fn, sheet_name='分地市全量(分公司)', header=1)
    for c in NUM: df[c]=pd.to_numeric(df[c],errors='coerce').fillna(0.0)
    for c in DIMS: df[c]=df[c].astype(str).str.strip()
    df['简称']=df['公司'].map(MAP)
    return df

def decomp(a, b):
    """a=国寿, b=市场基准; 返回定价/频率/定损三块对数贡献(占LR差)与pp近似分摊"""
    if not (a and b and a.get('cl_lr') and b.get('cl_lr') and a.get('pp') and b.get('pp')
            and a.get('cl_rate') and b.get('cl_rate') and a.get('cl_avg') and b.get('cl_avg')):
        return None
    lrgap=math.log(a['cl_lr']/b['cl_lr'])
    c_price=math.log(b['pp']/a['pp'])       # 国寿件均保费低→正→卖便宜
    c_freq =math.log(a['cl_rate']/b['cl_rate'])  # 国寿结案强度(频率近似)高→正
    c_sev  =math.log(a['cl_avg']/b['cl_avg'])    # 国寿案均高→正→理赔定损
    if lrgap==0: return None
    return dict(pp_me=round(a['pp'],0), pp_mkt=round(b['pp'],0),
                cr_me=round(a['cl_rate']*100,2), cr_mkt=round(b['cl_rate']*100,2),
                av_me=round(a['cl_avg'],0), av_mkt=round(b['cl_avg'],0),
                lr_me=round(a['cl_lr']*100,2), lr_mkt=round(b['cl_lr']*100,2),
                share_price=c_price/lrgap, share_freq=c_freq/lrgap, share_sev=c_sev/lrgap,
                pp_gap=round((a['cl_lr']-b['cl_lr'])*100,2))

# claims_cube overlay (公司×地市×险种)
cube=json.load(open("claims_cube.json",encoding="utf-8"))
def cube_row(kind, city):
    for r in cube[kind]:
        if r.get("company")==ME and r.get("city")==city: return r
    return None
def overlay(kind, city):
    r=cube_row(kind, city)
    if not r: return {}
    sn=r.get("sign_n"); ca=r.get("closed_amt"); un=r.get("undecided_n"); ua=r.get("undecided_amt")
    undec_amt_share = (ua/(ca+ua)) if (ua and ca and (ca+ua)) else None
    undec_n_share = (un/sn) if (un and sn) else None
    cyc = r.get("cycle_days_avg_normal") if kind=='jq' else r.get("cycle_days_avg_le10k")
    return dict(undec_n_share=None if undec_n_share is None else round(undec_n_share*100,2),
                undec_amt_share=None if undec_amt_share is None else round(undec_amt_share*100,2),
                renew_rate=None if r.get("renew_rate") is None else round(r["renew_rate"]*100,2),
                new_share=None if not sn or not r.get("new_n") else round(r["new_n"]/sn*100,2),
                cycle_days=None if cyc is None else round(cyc,2),
                claim_rate=None if r.get("claim_rate") is None else round(r["claim_rate"]*100,2))

DATA={"cities":[],"prov_vt":{},"prov_ch":{},"city_vt":{},"city_ch":{},"overlay":{}}
for tag in ['sy','jq']:
    df=load(tag)
    city_me={x['地市名称']:x for x in agg(df[df['简称']==ME],'地市名称')}
    city_mkt={x['地市名称']:x for x in agg(df,'地市名称')}
    # 省层 车型 / 渠道
    vt_me={x['车辆种类']:x for x in agg(df[df['简称']==ME],'车辆种类')}
    vt_mkt={x['车辆种类']:x for x in agg(df,'车辆种类')}
    ch_me={x['渠道']:x for x in agg(df[df['简称']==ME],'渠道')}
    ch_mkt={x['渠道']:x for x in agg(df,'渠道')}
    DATA['prov_vt'][tag]={k:decomp(vt_me.get(k),vt_mkt.get(k)) for k in vt_me}
    DATA['prov_ch'][tag]={k:decomp(ch_me.get(k),ch_mkt.get(k)) for k in ch_me}
    # 地市×车型, 地市×渠道 (市场基准用 city_x)
    cv_me={ (x['地市名称'],x['车辆种类']):x for x in agg(df[df['简称']==ME],['地市名称','车辆种类'])}
    cv_mkt={ (x['地市名称'],x['车辆种类']):x for x in agg(df,['地市名称','车辆种类'])}
    DATA['city_vt'][tag]= {f"{c}|{v}":decomp(cv_me[(c,v)],cv_mkt.get((c,v))) for (c,v) in cv_me if (c,v) in cv_mkt}
    cc_me={ (x['地市名称'],x['渠道']):x for x in agg(df[df['简称']==ME],['地市名称','渠道'])}
    cc_mkt={ (x['地市名称'],x['渠道']):x for x in agg(df,['地市名称','渠道'])}
    DATA['city_ch'][tag]= {f"{c}|{v}":decomp(cc_me[(c,v)],cc_mkt.get((c,v))) for (c,v) in cc_me if (c,v) in cc_mkt}
    # 地市行
    for city in sorted(city_me):
        if city in ('nan','','河北省','zz全省'): continue
        d=decomp(city_me[city],city_mkt.get(city))
        if d: d['city']=city; d['cum_me']=city_me[city]['cum']
        DATA['cities'].append({'tag':tag,'city':city,'dec':d,'ov':overlay(tag,city)})
    # 省层
    p_me=metrics(df[df['简称']==ME][NUM].sum()); p_mkt=metrics(df[NUM].sum())
    DATA['prov']=DATA.get('prov',{}); DATA['prov'][tag]=decomp(p_me,p_mkt)

# ---- 新车 vs 续保 (国寿): 全量 - 新车 = 续保 ----
def load_new():
    df=pd.read_excel(B+"新车_投保.xlsx", sheet_name='分地市新车(分公司)', header=1)
    for c in NUM:
        if c in df.columns: df[c]=pd.to_numeric(df[c],errors='coerce').fillna(0.0)
    for c in DIMS:
        if c in df.columns: df[c]=df[c].astype(str).str.strip()
    df['简称']=df['公司'].map(MAP)
    return df
DATA['new_renew']={}
try:
    ndf=load_new()
    for tag in ['sy','jq']:
        kind = 'iaci' if tag=='jq' else 'iaca'
        # 险种列区分交强/商业
        full=load(tag); nrow=ndf[ndf['险种'].astype(str).str.strip()==kind] if '险种' in ndf.columns else ndf
        me_full=full[full['简称']==ME][NUM].sum()
        me_new=nrow[nrow['简称']==ME][NUM].sum() if '简称' in nrow.columns else nrow[NUM].sum()*0
        me_ren=me_full-me_new
        DATA['new_renew'][tag]={
            'new':metrics(me_new),'renew':metrics(me_ren),'all':metrics(me_full),
            'new_lr':None,'renew_lr':None}
        nd=metrics(me_new); rd=metrics(me_ren)
        DATA['new_renew'][tag]['new_lr']=None if not nd['cl_lr'] else round(nd['cl_lr']*100,2)
        DATA['new_renew'][tag]['renew_lr']=None if not rd['cl_lr'] else round(rd['cl_lr']*100,2)
        DATA['new_renew'][tag]['new_share_n']=None if not (me_full['本年度累计保单数']) else round(me_new['本年度累计保单数']/me_full['本年度累计保单数']*100,1)
except Exception as e:
    DATA['new_renew']['error']=str(e)

json.dump(DATA, open("drill_data.json","w",encoding="utf-8"), ensure_ascii=False)

# 文本底稿
o=io.StringIO()
def showdec(t,d):
    if not d: o.write(f"    [{t}] 不可算(样本/字段缺失)\n"); return
    main=max([('定价',d['share_price']),('频率',d['share_freq']),('定损',d['share_sev'])],key=lambda x:x[1])
    o.write(f"    [{t}] 国寿LR{d['lr_me']}% vs 市场{d['lr_mkt']}% 差{d['pp_gap']:+}pp | "
            f"件均{d['pp_me']}/市{d['pp_mkt']} 结案强{d['cr_me']}/市{d['cr_mkt']} 案均{d['av_me']}/市{d['av_mkt']} | "
            f"贡献 定价{d['share_price']*100:.0f}% 频率{d['share_freq']*100:.0f}% 定损{d['share_sev']*100:.0f}% →主因{main[0]}\n")
for tag,nm in [('sy','商业'),('jq','交强')]:
    o.write(f"\n######### {nm} 省级 #########\n"); showdec('全省',DATA['prov'][tag])
    ov=overlay(tag,'河北省'); o.write("    叠加(全省): "+json.dumps(ov,ensure_ascii=False)+"\n")
    o.write(f"\n---- {nm} 分车型(省) TOP ----\n")
    for k,d in sorted(DATA['prov_vt'][tag].items(), key=lambda x:-(x[1]['pp_gap'] if x[1] else 0)):
        showdec(k,d)
    o.write(f"\n---- {nm} 分渠道(省) ----\n")
    for k,d in sorted(DATA['prov_ch'][tag].items(), key=lambda x:-(x[1]['pp_gap'] if x[1] else 0)):
        showdec(k,d)
    o.write(f"\n---- {nm} 分地市 ----\n")
    for c in DATA['cities']:
        if c['tag']!=tag: continue
        o.write(f"  [{c['city']}]\n"); showdec('',c['dec']) if False else None
        if c['dec']:
            d=c['dec']; main=max([('定价',d['share_price']),('频率',d['share_freq']),('定损',d['share_sev'])],key=lambda x:x[1])
            o.write(f"    LR 国寿{d['lr_me']}% 市场{d['lr_mkt']}% 差{d['pp_gap']:+}pp | 定价{d['share_price']*100:.0f}% 频率{d['share_freq']*100:.0f}% 定损{d['share_sev']*100:.0f}% →{main[0]} | 保费{c['dec']['pp_me'] and ''}{c['dec']['pp_me']}元\n")
        o.write("    叠加: "+json.dumps(c['ov'],ensure_ascii=False)+"\n")
open("drill_out.txt","w",encoding="utf-8").write(o.getvalue())
print("BUILD_DONE prov_sy=",DATA['prov'].get('sy'))
print("NEWRENEW=",json.dumps(DATA.get('new_renew',{}),ensure_ascii=False,default=str)[:600])
