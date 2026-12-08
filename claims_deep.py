# -*- coding: utf-8 -*-
"""理赔深度：赔付率三因子分解 + 渠道/车型/地市定位 + 改善金额量化"""
import io, json

D = json.load(io.open('dash.json', encoding='utf-8'))
R = json.load(io.open('fcx.json', encoding='utf-8'))
o = io.open('claims_deep.txt', 'w', encoding='utf-8')

jq = {r['short']: r for r in D['pl_jq_prov']}
sy = {r['short']: r for r in D['pl_sy_prov']}
ME, PICC, CPIC = '国寿财险', '人保财险', '太保财险'
NAMES = [ME, PICC, CPIC]

# ---- 1. 赔付率三因子分解：赔付率 = 结案强度 × 案均赔款 ÷ 件均保费 ----
o.write('=== 商业险 赔付率三因子分解（平台运行口径） ===\n')
o.write('%-10s %9s %9s %9s %9s %9s %9s\n' % ('公司', '简单赔付率', '结案件数', '保单件数', '结案强度', '案均(元)', '件均(元)'))
fac = {}
for n in NAMES + ['平安产险']:
    r = sy[n]
    intensity = r['closed_n'] / r['sign_n']
    avg_case = r['closed_amt'] * 1e4 / r['closed_n']
    avg_prem = r['sign_prem'] * 1e4 / r['sign_n']
    recon = intensity * avg_case / avg_prem
    fac[n] = dict(intensity=intensity, avg_case=avg_case, avg_prem=avg_prem, recon=recon, lr=r['simple_lr'])
    o.write('%-10s %8.2f%% %9d %9d %8.2f%% %9.0f %9.0f  还原=%.2f%% 实际=%.2f%%\n' % (
        n, r['simple_lr'] * 100, r['closed_n'], r['sign_n'], intensity * 100, avg_case, avg_prem,
        recon * 100, r['simple_lr'] * 100))

# 差距归因：以人保为基准
me, base = fac[ME], fac[PICC]
gap_pp = (me['lr'] - base['lr']) * 100
# 固定案均，只改件均/强度
alt1 = me['intensity'] * base['avg_case'] / base['avg_prem']   # 我司强度 + 人保价格
alt2 = base['intensity'] * me['avg_case'] / me['avg_prem']     # 人保强度 + 我司价格
o.write('\n差距归因（我司商业赔付率高人保 %.2fpp）：\n' % gap_pp)
o.write('  若件均保费提到人保水平(1,892元)、强度与案均不变 → 赔付率 %.2f%%，可收窄 %.2fpp\n' % (
    me['lr'] * (me['avg_prem'] / base['avg_prem']) * 100,
    (me['lr'] - me['lr'] * me['avg_prem'] / base['avg_prem']) * 100))
o.write('  若结案强度降到人保水平、件均与案均不变 → 赔付率 %.2f%%，可收窄 %.2fpp\n' % (
    me['lr'] * base['intensity'] / me['intensity'] * 100,
    (me['lr'] - me['lr'] * base['intensity'] / me['intensity']) * 100))
o.write('  若案均赔款降到人保水平 → 赔付率 %.2f%%，可收窄 %.2fpp（案均已低于人保，此项为负贡献）\n' % (
    me['lr'] * base['avg_case'] / me['avg_case'] * 100,
    (me['lr'] - me['lr'] * base['avg_case'] / me['avg_case']) * 100))

# 交强同样分解
o.write('\n=== 交强险 三因子分解 ===\n')
fj = {}
for n in NAMES:
    r = jq[n]
    it = r['closed_n'] / r['sign_n']; ac = r['closed_amt'] * 1e4 / r['closed_n']
    ap = r['sign_prem'] * 1e4 / r['sign_n']
    fj[n] = dict(intensity=it, avg_case=ac, avg_prem=ap)
    o.write('%-10s 赔付率%7.2f%% 结案强度%6.2f%% 案均%6.0f 件均%5.0f\n' % (
        n, r['simple_lr'] * 100, it * 100, ac, ap))

# ---- 2. 立案把关：注销率 / 零结率 / 结案结构 ----
o.write('\n=== 案件流转与把关（商业险） ===\n')
o.write('%-10s %9s %9s %9s %9s %9s %9s %9s\n' % (
    '公司', '报案件数', '立案件数', '注销件数', '结案件数', '零结件数', '注销率', '零结率'))
for n in NAMES + ['平安产险']:
    r = sy[n]
    o.write('%-10s %9d %9d %9d %9d %9d %8.2f%% %8.2f%%\n' % (
        n, r['report_n'], r['case_n'], r['cancel_n'], r['closed_n'], r['zero_n'],
        r['cancel_n'] / r['case_n'] * 100, r['zero_n'] / r['closed_n'] * 100))
allc = sum(r['cancel_n'] for r in sy.values()); alla = sum(r['case_n'] for r in sy.values())
allz = sum(r['zero_n'] for r in sy.values()); allcl = sum(r['closed_n'] for r in sy.values())
o.write('%-10s %9s %9s %9s %9s %9s %8.2f%% %8.2f%%\n' % ('全省', '', '', '', '', '',
                                                         allc / alla * 100, allz / allcl * 100))
# 零结的经济含义：若我司零结率提到全省水平，可减少多少赔款
me_r = sy[ME]
dz = me_r['closed_n'] * (allz / allcl - me_r['zero_n'] / me_r['closed_n'])
o.write('\n  若我司商业零结率提至全省 %.2f%%，相当于多核减 %.0f 件（占结案 %.2f%%）\n' % (
    allz / allcl * 100, dz, dz / me_r['closed_n'] * 100))
o.write('  按我司案均 %.0f 元估算，理论可少付约 %.0f 万元（口径上限，实际免赔比例需打折）\n' % (
    me_r['closed_amt'] * 1e4 / me_r['closed_n'], dz * me_r['closed_amt'] * 1e4 / me_r['closed_n'] / 1e4))

# ---- 3. 渠道定位（分车型：我司 vs 人保 vs 太保，商业） ----
def chmap(rows):
    return {x['渠道']: x for x in rows}
co_ch = {}
for x in R['sy']['co_x_ch']:
    co_ch.setdefault(x['简称'], {})[x['渠道']] = x
o.write('\n=== 商业险 渠道定位（分车型口径：已决赔付率/案均/结案强度/折扣率） ===\n')
CHS = ['专业代理业务', '个人代理业务', '兼业代理业务', '传统直销业务', '经纪业务', '电子商务业务']
o.write('%-12s | %s\n' % ('渠道', ' | '.join('%-34s' % n for n in NAMES)))
o.write('%-12s + %s\n' % ('', '-' * 120))
for c in CHS:
    line = '%-12s | ' % c
    for n in NAMES:
        x = co_ch.get(n, {}).get(c)
        if not x or not x['cum']:
            line += '%-36s' % '—'
            continue
        line += '%-36s' % ('赔%6.2f%% 案%6.0f 强%5.2f%% 折%5.1f%% 模%9.0f万' % (
            x['cl_lr'] * 100, x['cl_avg'] or 0, (x['cl_rate'] or 0) * 100, x['disc'] * 100, x['cum']))
    o.write(line + '\n')

# ---- 4. 车型定位（商业，重点车型） ----
co_vt = {}
for x in R['sy']['co_x_vt']:
    co_vt.setdefault(x['简称'], {})[x['车辆种类']] = x
KEYVT = ['六座以下客车', '六座至十座客车', '十吨以上货车', '二吨以下货车', '五吨至十吨货车', '特种车二', '特种车三']
o.write('\n=== 商业险 重点车型定位（分车型口径） ===\n')
for v in KEYVT:
    line = '%-14s | ' % v
    for n in NAMES:
        x = co_vt.get(n, {}).get(v)
        if not x or not x['cum']:
            line += '%-32s' % '—'
            continue
        line += '%-32s' % ('赔%6.2f%% 案%6.0f 强%5.2f%% 件均%5.0f' % (
            x['cl_lr'] * 100, x['cl_avg'] or 0, (x['cl_rate'] or 0) * 100, x['pp'] or 0))
    o.write(line + '\n')

# ---- 5. 我司地市赔付定位（分车型） ----
o.write('\n=== 我司 商业险 分地市赔付（分车型口径，按已决赔付率降序） ===\n')
mc = R['sy']['me_by_city']
allc2 = {x['简称']: {y['地市名称']: y for y in R['sy']['co_x_vt'] if 0} for x in []}
picc_city = {}
for x in R['sy']['by_city']:
    pass
city_all = {x['地市名称']: x for x in R['sy']['by_city']}
o.write('%-10s %12s %9s %9s %9s | %9s %9s\n' % ('地市', '我司保费(万)', '赔付率', '案均', '结案强度', '全省赔付率', '差'))
for x in sorted(mc, key=lambda y: -(y['cl_lr'] or 0)):
    ca = city_all.get(x['地市名称'], {})
    o.write('%-10s %12.1f %8.2f%% %9.0f %8.2f%% | %8.2f%% %+7.2fpp\n' % (
        x['地市名称'].replace('市', ''), x['cum'], (x['cl_lr'] or 0) * 100, x['cl_avg'] or 0,
        (x['cl_rate'] or 0) * 100, (ca.get('cl_lr') or 0) * 100,
        ((x['cl_lr'] or 0) - (ca.get('cl_lr') or 0)) * 100))

# ---- 6. 改善金额量化 ----
o.write('\n=== 改善金额量化（商业险） ===\n')
me_cum = me_r['sign_prem']
for label, target_lr in [('降到全省水平', 0.6401), ('降到太保水平', 0.6357), ('降到人保水平', 0.6199)]:
    save = (me_r['simple_lr'] - target_lr) * me_cum
    o.write('  %s（%.2f%%）→ 可释放赔款空间 %.0f 万元（占我司商业签单 %.2f%%）\n' % (
        label, target_lr * 100, save, save / me_cum * 100))
o.write('\n=== 改善金额量化（交强险） ===\n')
mjr = jq[ME]
for label, target_lr in [('降到全省水平', 0.6721), ('降到太保水平', 0.7206), ('降到人保水平', 0.6594)]:
    save = (mjr['simple_lr'] - target_lr) * mjr['sign_prem']
    o.write('  %s（%.2f%%）→ 可释放 %.0f 万元\n' % (label, target_lr * 100, save))
o.close()
print('ok')
