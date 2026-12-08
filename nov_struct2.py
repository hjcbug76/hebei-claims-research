import pandas as pd, glob, io
out=io.StringIO()
f=glob.glob(r"D:\河北财险行业分析工作台\数据\202610\*11.23--11.29*.xlsx")[0]
df=pd.read_excel(f, sheet_name='签单口径', header=None)
def num(v):
    try:
        if v is None or (isinstance(v,float) and pd.isna(v)): return None
        return float(str(v).replace(',','').replace('%','').strip())
    except: return None
def rid(block,name):
    for r in range(6,len(df)):
        if str(df.iat[r,0])==block and str(df.iat[r,1])==name: return r
    return None
def g(r,c): return num(df.iat[r,c]) if r is not None else None
def pct(a,b): return round(a/b*100,2) if (a and b) else None
tg={'国寿':'中国人寿财产保险股份有限公司','人保':'中国人民财产保险股份有限公司','全省合计':None}
out.write("月累计家用车承保结构 (W4=全月) — 家用车c29-33 / 新能源c34-38 / 非新能源c39-43\n")
out.write("系数细分: 月 全车型[整体c81 家新车c82 家旧车c83] 新能源[整体c91 家新c92 家旧c93] 非新[整体c86 家新c87 家旧c88]\n\n")
for t,co in tg.items():
    r=rid('zz全省', co if co else 'zz合计')
    if r is None: continue
    jia=g(r,29); xin=g(r,34); fx=g(r,39)
    out.write(f"[{t}] 家用车保费={jia} 新能源={xin} 非新能源={fx} 新能源占家用车={pct(xin,jia)}%\n")
    out.write(f"   系数: 全车型 整体{g(r,81)}/家新{g(r,82)}/家旧{g(r,83)} | 新能源 整体{g(r,91)}/家新{g(r,92)}/家旧{g(r,93)} | 非新 整体{g(r,86)}/家新{g(r,87)}/家旧{g(r,88)}\n")
out.write("\n[石家庄-国寿] ")
r=rid('石家庄市','中国人寿财产保险股份有限公司')
if r:
    jia=g(r,29); xin=g(r,34)
    out.write(f"月保费{g(r,6)} 同比{g(r,8)} 系数全车型{g(r,81)} 新能源{g(r,91)} 折扣率{g(r,96)} 新能源占家用车={pct(xin,jia)}%\n")
open("nov_struct2.txt","w",encoding="utf-8").write(out.getvalue())
print("DONE")
