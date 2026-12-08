import pandas as pd, glob, io, re
out=io.StringIO()
files={
 'W1(11.2-8)':'*11.2--11.8*',
 'W2(11.9-15)':'*11.9--11.15*',
 'W3(11.16-22)':'*11.16--11.22*',
 'W4(11.23-29)':'*11.23--11.29*',
}
def num(v):
    try:
        if v is None or (isinstance(v,float) and pd.isna(v)): return None
        s=str(v).replace(',','').replace('%','').strip()
        return float(s)
    except: return None
def rowidx(df, block, name):
    for r in range(6,len(df)):
        if str(df.iat[r,0])==block and str(df.iat[r,1])==name: return r
    return None
def get(df,r,c):
    if r is None: return None
    return num(df.iat[r,c])
# column sets
COLS={
 '月保费c6':6,'月同比c8':8,'月份额c9':9,
 '年保费c10':10,'年同比c12':12,'年份额c13':13,
 '商业月保费c79':79,'商业月同比c80':80,
 '系数全车型c81':81,'系数非新能源c86':86,'系数新能源c91':91,
 '折扣率c96':96,'手续费最高c97':97,
 '年系数全车型c100':100,'年系数新能源c110':110,
 '年折扣率c115':115,'年手续费c116':116,
}
targets={'国寿':'中国人寿财产保险股份有限公司','人保':'中国人民财产保险股份有限公司','太保':'中国太平洋财产保险股份有限公司','全省合计':None}
for label,pat in files.items():
    try: f=glob.glob(r"D:\河北财险行业分析工作台\数据\202610\\"+pat)[0]
    except: out.write(f"{label}: 文件未找到 {pat}\n"); continue
    df=pd.read_excel(f, sheet_name='签单口径', header=None)
    out.write(f"\n===== {label}  统计区间 本期月 =====\n")
    try:
        si=pd.read_excel(f, sheet_name='统计区间', header=None)
        for r in range(len(si)):
            v=[str(x) for x in si.iloc[r].tolist() if pd.notna(x)]
            if v: out.write("   "+" | ".join(v)+"\n")
    except Exception as e: out.write(f"   统计区间读取失败 {e}\n")
    for tname,tco in targets.items():
        if tco is None:
            r=rowidx(df,'zz全省','zz合计')
        else:
            r=rowidx(df,'zz全省',tco)
        out.write(f"  [{tname}]")
        if r is None: out.write(" 行未找到\n"); continue
        parts=[]
        for k,c in COLS.items():
            parts.append(f"{k}={get(df,r,c)}")
        out.write("  "+" ; ".join(parts)+"\n")
open("nov_trend.txt","w",encoding="utf-8").write(out.getvalue())
print("DONE")
