# -*- coding: utf-8 -*-
"""新车 vs 续保 × 头部同业对标（国寿/人保/太保/平安/市场前8合计/全省市场）
承保端(件数/折扣率/件均保费) 可比；理赔端(结案强度/案均/LR) 同业口径可比性弱，标注。
"""
import pandas as pd, json, io
import os
import paths
B=paths.CARTYPE_DIR + os.sep
MAP=json.load(open("fcx_codemap.json",encoding="utf-8"))
W=1e4
NUM=['本年度累计保单数','上年同期','本年度累计保费','上年同期.1','累计基础保费','上年同期.2',
     '当月保单数','上年同期.3','当月签单保费','上年同期.4','当月基础保费','上年同期.5','结案件数','累计已决赔款']
def metrics(g):
    p=g['本年度累计保费']/W; b=g['累计基础保费']/W; n=g['本年度累计保单数']; cn=g['结案件数']; a=g['累计已决赔款']/W
    return dict(cum=round(p,1),n=int(n),disc=(p/b) if b else None,
        pp=(g['本年度累计保费']/n) if n else None,
        cl_rate=(cn/n) if n else None, cl_avg=(a*W/cn) if cn else None, cl_lr=(a/p) if p else None,
        cl_n=int(cn))
def prep(fn,sh):
    df=pd.read_excel(B+fn,sheet_name=sh,header=1)
    for c in NUM: df[c]=pd.to_numeric(df[c],errors='coerce').fillna(0.0)
    for c in ['地市名称','车辆使用性质','车辆种类','渠道','公司','险种']:
        if c in df.columns: df[c]=df[c].astype(str).str.strip()
    df['简称']=df['公司'].map(MAP)
    return df
full={'sy':prep("全量_投保分地市商业.xlsx",'分地市全量(分公司)'),
      'jq':prep("全量_投保分地市交强.xlsx",'分地市全量(分公司)')}
ndf=prep("新车_投保.xlsx",'分地市新车(分公司)')
KIND={'sy':'iaca','jq':'iaci'}
# 市场前8（按该险种累计保费）
top8={t:[x['简称'] for _,x in full[t].groupby('简称')[NUM].sum().reset_index()
        .sort_values('本年度累计保费',ascending=False).head(8).iterrows() if x['简称']] for t in ['sy','jq']}
names={'国寿财险':'国寿','人保财险':'人保','太保财险':'太保','平安财险':'平安'}
def block(t,co):  # co=简称 or None=全省市场
    F=full[t]; N=ndf[(ndf['险种']==KIND[t])]
    if co: F=F[F['简称']==co]; N=N[N['简称']==co]
    new=metrics(N[NUM].sum()); ren=metrics(F[NUM].sum()-N[NUM].sum()); al=metrics(F[NUM].sum())
    return dict(new=new,renew=ren,all=al)
def blockset(t,co):
    b=block(t,co); b['new_share_n']=round(b['new']['n']/b['all']['n']*100,1) if b['all']['n'] else None
    return b
out={}
for t in ['sy','jq']:
    out[t]={}
    for co,nm in names.items(): out[t][nm]=blockset(t,co)
    # 前8合计
    F8=full[t][full[t]['简称'].isin(top8[t])]; N8=ndf[(ndf['险种']==KIND[t])&(ndf['简称'].isin(top8[t]))]
    b=dict(new=metrics(N8[NUM].sum()),renew=metrics(F8[NUM].sum()-N8[NUM].sum()),all=metrics(F8[NUM].sum()))
    b['new_share_n']=round(b['new']['n']/b['all']['n']*100,1) if b['all']['n'] else None
    out[t]['前8合计']=b; out[t]['前8名单']=top8[t]
    out[t]['全省市场']=blockset(t,None)
json.dump(out,open("peer_newrenew.json","w",encoding="utf-8"),ensure_ascii=False)
# 文本
o=io.StringIO()
for t,nm in [('sy','商业'),('jq','交强')]:
    o.write(f"\n==== {nm} 新车vs续保 同业 (承保端可比 | 理赔端谨慎) 前8={out[t]['前8名单']}\n")
    o.write(f"{'主体':<8}{'新件数':>9}{'新车占比':>8}{'新折扣':>8}{'新件均':>8}{'新结案':>7}{'新LR':>8} | {'续件数':>8}{'续折扣':>8}{'续件均':>8}{'续结案':>7}{'续LR':>8}\n")
    for who in ['国寿','人保','太保','平安','前8合计','全省市场']:
        b=out[t][who]; n=b['new']; r=b['renew']
        o.write(f"{who:<8}{n['n']:>9}{b['new_share_n']:>7}%{(n['disc'] or 0)*100:>7.1f}%{(n['pp'] or 0):>8.0f}{(n['cl_rate'] or 0)*100:>6.1f}%{(n['cl_lr'] or 0)*100:>7.1f}% | {r['n']:>8}{(r['disc'] or 0)*100:>7.1f}%{(r['pp'] or 0):>8.0f}{(r['cl_rate'] or 0)*100:>6.1f}%{(r['cl_lr'] or 0)*100:>7.1f}%\n")
open("peer_newrenew.txt","w",encoding="utf-8").write(o.getvalue());print("PEER_DONE")
