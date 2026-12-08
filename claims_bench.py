# -*- coding: utf-8 -*-
"""车险理赔深度对标：我司 vs 人保 vs 太保（平安口径验证）"""
import io, json

D = json.load(io.open('dash.json', encoding='utf-8'))
R = json.load(io.open('fcx.json', encoding='utf-8'))
o = io.open('claims_bench.txt', 'w', encoding='utf-8')

jq = {r['short']: r for r in D['pl_jq_prov']}
sy = {r['short']: r for r in D['pl_sy_prov']}
ME, PICC, CPIC, PAIC = '国寿财险', '人保财险', '太保财险', '平安产险'
TGT = [ME, PICC, CPIC, PAIC]

# 全省口径（合计行）
def prov(dd):
    s = {}
    for k in ['sign_prem', 'sign_n', 'renew_n', 'report_n', 'case_n', 'cancel_n', 'closed_n',
              'normal_closed_n', 'zero_n', 'closed_amt', 'undecided_n', 'undecided_amt',
              'matured_2026', 'dec_matured_2026', 'undec_matured_2026', 'new_n', 'new_prem',
              'inquiry_y', 'confirm_y']:
        s[k] = sum((r.get(k) or 0) for r in dd.values())
    return s

pj, ps = prov(jq), prov(sy)
o.write('=== 全省（平台运行口径） ===\n')
o.write('  交强 签单 %.0f万 报案 %d 立案 %d 结案 %d 注销 %d 零结 %d 已决赔款 %.0f万 未决 %d件/%.0f万\n' % (
    pj['sign_prem'], pj['report_n'], pj['case_n'], pj['closed_n'], pj['cancel_n'], pj['zero_n'],
    pj['closed_amt'], pj['undecided_n'], pj['undecided_amt']))
o.write('  商业 签单 %.0f万 报案 %d 立案 %d 结案 %d 注销 %d 零结 %d 已决赔款 %.0f万 未决 %d件/%.0f万\n' % (
    ps['sign_prem'], ps['report_n'], ps['case_n'], ps['closed_n'], ps['cancel_n'], ps['zero_n'],
    ps['closed_amt'], ps['undecided_n'], ps['undecided_amt']))

# ---- 1. 平安口径验证：PL 简单赔付率 vs 分车型已决赔付率 ----
o.write('\n=== 口径一致性验证：平台运行简单赔付率 vs 分车型已决赔付率 ===\n')
fcx_jq = {x['company'] if 'company' in x else x.get('简称'): x for x in R['jq']['by_co']}
fcx_sy = {x.get('简称'): x for x in R['sy']['by_co']}
o.write('%-10s %10s %10s %8s | %10s %10s %8s\n' % ('公司', 'PL交强LR', '分车型交强LR', '差', 'PL商业LR', '分车型商业LR', '差'))
for nm in TGT + ['中华联合', '大地财险', '阳光财险']:
    j, s = jq.get(nm), sy.get(nm)
    fj, fs = fcx_jq.get(nm), fcx_sy.get(nm)
    if not (j and fj and s and fs):
        continue
    o.write('%-10s %9.2f%% %11.2f%% %+6.2fpp | %9.2f%% %11.2f%% %+6.2fpp\n' % (
        nm, j['simple_lr'] * 100, fj['cl_lr'] * 100, (j['simple_lr'] - fj['cl_lr']) * 100,
        s['simple_lr'] * 100, fs['cl_lr'] * 100, (s['simple_lr'] - fs['cl_lr']) * 100))

# ---- 2. 核心对标表 ----
FIELDS = [
    ('简单赔付率', lambda r: r['simple_lr'], 'pct'),
    ('满期赔付率', lambda r: (r.get('matured_lr_2026') or 0), 'pct'),
    ('出险率', lambda r: r['claim_rate'], 'pct'),
    ('案均结案金额(元)', lambda r: r['avg_closed_amt'], 'num'),
    ('续保率', lambda r: r['renew_rate'], 'pct'),
    ('出险车辆续保率', lambda r: r.get('claim_renew_rate'), 'pct'),
    ('私家车续保率', lambda r: r.get('pv_renew_rate'), 'pct'),
    ('询价→确认率', lambda r: r['q2c'], 'pct'),
    ('案均未决估损(元)', lambda r: (r['undecided_amt'] * 1e4 / r['undecided_n']) if r.get('undecided_n') else None, 'num'),
    ('未决/已决金额比', lambda r: (r['undecided_amt'] / r['closed_amt']) if r.get('closed_amt') else None, 'ratio'),
    ('注销率(注销/立案)', lambda r: (r['cancel_n'] / r['case_n']) if r.get('case_n') else None, 'pct'),
    ('零结率(零结/结案)', lambda r: (r['zero_n'] / r['closed_n']) if r.get('closed_n') else None, 'pct'),
    ('小额结案占比', lambda r: ((r.get('normal2k_n') or r.get('normal5k_n') or 0) / r['normal_closed_n']) if r.get('normal_closed_n') else None, 'pct'),
    ('案均报案支付周期(天)', lambda r: r.get('cycle_avg'), 'day'),
    ('件均保费(元)', lambda r: (r['sign_prem'] * 1e4 / r['sign_n']) if r.get('sign_n') else None, 'num'),
    ('新车件数占比', lambda r: (r['new_n'] / r['sign_n']) if r.get('sign_n') else None, 'pct'),
]

def fmt(v, kind):
    if v is None:
        return '—'
    if kind == 'pct':
        return '%.2f%%' % (v * 100)
    if kind == 'ratio':
        return '%.3f' % v
    if kind == 'day':
        return '%.1f' % v
    return '%.0f' % v

for tag, dd, nm in [('jq', jq, '交强险'), ('sy', sy, '商业险')]:
    o.write('\n=== %s：核心理赔指标对标 ===\n' % nm)
    o.write('%-20s %11s %11s %11s %11s %11s %11s\n' % ('指标', '我司', '人保', '太保', '平安', '全省', '我司-人保'))
    # 全省加权
    def prov_val(fn, kind):
        if kind == 'pct' and '率' in str(fn) and '赔付' in str(fn):
            return None
        return None
    for label, fn, kind in FIELDS:
        vals = {n: fn(dd[n]) if n in dd else None for n in TGT}
        # 全省基准
        if tag == 'jq':
            allv = {
                '简单赔付率': pj['closed_amt'] / pj['sign_prem'],
                '案均结案金额(元)': pj['closed_amt'] * 1e4 / pj['closed_n'],
                '案均未决估损(元)': pj['undecided_amt'] * 1e4 / pj['undecided_n'],
                '未决/已决金额比': pj['undecided_amt'] / pj['closed_amt'],
                '注销率(注销/立案)': pj['cancel_n'] / pj['case_n'],
                '零结率(零结/结案)': pj['zero_n'] / pj['closed_n'],
                '件均保费(元)': pj['sign_prem'] * 1e4 / pj['sign_n'],
                '新车件数占比': pj['new_n'] / pj['sign_n'],
            }
        else:
            allv = {
                '简单赔付率': ps['closed_amt'] / ps['sign_prem'],
                '案均结案金额(元)': ps['closed_amt'] * 1e4 / ps['closed_n'],
                '案均未决估损(元)': ps['undecided_amt'] * 1e4 / ps['undecided_n'],
                '未决/已决金额比': ps['undecided_amt'] / ps['closed_amt'],
                '注销率(注销/立案)': ps['cancel_n'] / ps['case_n'],
                '零结率(零结/结案)': ps['zero_n'] / ps['closed_n'],
                '件均保费(元)': ps['sign_prem'] * 1e4 / ps['sign_n'],
                '新车件数占比': ps['new_n'] / ps['sign_n'],
            }
        pv = allv.get(label)
        gap = None
        if vals[ME] is not None and vals[PICC] not in (None, 0):
            gap = vals[ME] - vals[PICC]
        o.write('%-20s %11s %11s %11s %11s %11s %11s\n' % (
            label, fmt(vals[ME], kind), fmt(vals[PICC], kind), fmt(vals[CPIC], kind),
            fmt(vals[PAIC], kind), fmt(pv, kind),
            ('%+.2fpp' % (gap * 100)) if (gap is not None and kind == 'pct') else
            ('%+.0f' % gap if gap is not None and kind == 'num' else
             ('%+.3f' % gap if gap is not None and kind == 'ratio' else
              ('%+.1f' % gap if gap is not None and kind == 'day' else '—')))))
o.close()
print('ok')
