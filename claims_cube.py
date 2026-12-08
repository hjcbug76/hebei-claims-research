# -*- coding: utf-8 -*-
"""完整接入 公司地市--商业险(51列) 与 --交强险(45列)：13 个地市分块 + 全部未用列"""
import pandas as pd, io, json, math

P = r'D:/河北财险行业分析工作台/数据/202610/IAHB_01-2026年10月份车险平台运行情况-20261105145134868.xlsx'
W = 1e4
MAP = json.load(io.open('fcx_codemap.json', encoding='utf-8'))


def num(v):
    try:
        if v is None or (isinstance(v, float) and math.isnan(v)):
            return None
        return float(v)
    except Exception:
        return None


# 全列映射（列号来自表头三行解析）
JQ_COLS = {
    'inquiry_y': 2, 'inquiry_m': 3, 'confirm_y': 4, 'confirm_m': 5, 'q2c': 6,
    'sign_n': 7, 'renew_n': 8, 'sign_n_yoy': 9, 'renew_rate': 10,
    'claim_renew_n': 11, 'claim_n_last': 12, 'claim_renew_rate': 13,
    'pv_renew_n': 14, 'pv_sign_n_yoy': 15, 'pv_renew_rate': 16,
    'sign_prem': 17, 'sign_prem_last': 18, 'sign_prem_yoy': 19,
    'matured_2025': 20, 'matured_2026': 21, 'new_n': 22, 'new_prem': 23,
    'report_n': 24, 'case_n': 25, 'cancel_n': 26, 'closed_n': 27,
    'normal_closed_n': 28, 'small_n': 29, 'small_thr': '2k', 'zero_n': 30, 'closed_amt': 31,
    'undecided_n': 32, 'undecided_amt': 33, 'avg_closed_amt': 34,
    'claim_rate': 35, 'simple_lr': 36,
    'undec_m_2025': 37, 'undec_m_2026': 38, 'dec_m_2025': 39, 'dec_m_2026': 40,
    'matured_lr_2025': 41, 'matured_lr_2026': 42,
    'cycle_sum': 43, 'cycle_avg': 44,
}
SY_COLS = {
    'inquiry_y': 2, 'inquiry_m': 3, 'confirm_y': 4, 'confirm_m': 5, 'q2c': 6,
    'sign_n': 7, 'renew_n': 8, 'sign_n_yoy': 9, 'renew_rate': 10,
    'claim_renew_n': 11, 'claim_n_last': 12, 'claim_renew_rate': 13,
    'renew_n_eff': 14, 'sign_n_yoy_eff': 15, 'renew_rate_eff': 16,
    'pv_renew_n': 17, 'pv_sign_n_yoy': 18, 'pv_renew_rate': 19,
    'sign_prem': 20, 'sign_prem_last': 21, 'sign_prem_yoy': 22,
    'matured_2025': 23, 'matured_2026': 24, 'new_n': 25, 'new_prem': 26,
    'report_n': 27, 'case_n': 28, 'cancel_n': 29, 'closed_n': 30,
    'normal_closed_n': 31, 'normal_10k_n': 32, 'normal_5k_n': 33, 'zero_n': 34,
    'closed_amt': 35, 'undecided_n': 36, 'undecided_amt': 37, 'avg_closed_amt': 38,
    'claim_rate': 39, 'simple_lr': 40,
    'undec_m_2025': 41, 'undec_m_2026': 42, 'dec_m_2025': 43, 'dec_m_2026': 44,
    'matured_lr_2025': 45, 'matured_lr_2026': 46,
    'cycle_sum_10k': 47, 'cycle_avg_10k': 48, 'cycle_sum_5k': 49, 'cycle_avg_5k': 50,
}
MONEY_KEYS = {'sign_prem', 'sign_prem_last', 'closed_amt', 'undecided_amt', 'matured_2025',
              'matured_2026', 'dec_m_2025', 'dec_m_2026', 'undec_m_2025', 'undec_m_2026',
              'new_prem'}


def parse(sheet, cols):
    df = pd.read_excel(P, sheet_name=sheet, header=None)
    rows, buf = [], []
    for ri in range(4, len(df)):
        a, b = df.iat[ri, 0], df.iat[ri, 1]
        if pd.isna(b):
            label = str(a).replace('合计', '')
            for rec in buf:
                rec['city'] = label
            rows.extend(buf)
            buf = []
            continue
        rec = {'company': str(b).strip()}
        for k, ci in cols.items():
            if isinstance(ci, str) or ci >= df.shape[1]:
                continue
            v = num(df.iat[ri, ci])
            rec[k] = (v / W if (k in MONEY_KEYS and v is not None) else v)
        buf.append(rec)
    for rec in buf:
        rec['city'] = '其他'
    rows.extend(buf)
    return rows


OUT = {'jq': parse('公司地市--交强险', JQ_COLS), 'sy': parse('公司地市--商业险', SY_COLS)}

# PL 源表用中文简称（非代码），需归一到全报告统一简称；否则这些主体在 cube 章节会被静默跳过
PL_NAME_FIX = {
    '平安财险': '平安产险',
    '安华农业': '安华农险',
    '众诚保险': '众诚财险',
    '鑫安保险': '鑫安财险',
    '建信': '建信财险',
    '安心财险': '安心财险',
    '英大泰和': '英大泰和',
}
for t in ('jq', 'sy'):
    for r in OUT[t]:
        r['short'] = PL_NAME_FIX.get(r['company'], MAP.get(r['company'], r['company']))
    OUT[t + '_cities'] = sorted({r['city'] for r in OUT[t]})

# ---------- 字段命名统一（12/4 整改）----------
# 背景：jq 用 cycle_avg/small_n，sy 用 cycle_avg_10k/normal_10k_n，dash 又是第三套
#      （cycle_avg 在 dash.商业 里指 ≤1万元子集，在 jq 里指全部正常结案——同名不同义）。
# 原则：新名为主键 + **保留旧名为别名**，避免打断 20+ 下游脚本；别名在 meta 中登记。
CANON = {
    'jq': {'normal_closed_n': 'closed_normal_cnt', 'small_n': 'closed_normal_le2k_cnt',
           'cycle_sum': 'cycle_days_sum_normal', 'cycle_avg': 'cycle_days_avg_normal'},
    'sy': {'normal_closed_n': 'closed_normal_cnt', 'normal_10k_n': 'closed_normal_le10k_cnt',
           'normal_5k_n': 'closed_normal_le5k_cnt',
           'cycle_sum_10k': 'cycle_days_sum_le10k', 'cycle_avg_10k': 'cycle_days_avg_le10k',
           'cycle_sum_5k': 'cycle_days_sum_le5k', 'cycle_avg_5k': 'cycle_days_avg_le5k'},
}
for t in ('jq', 'sy'):
    for r in OUT[t]:
        for old, new in CANON[t].items():
            if old in r:
                r[new] = r[old]          # 新名为准；旧名保留 = 别名
        r['small_thr'] = '2k' if t == 'jq' else '10k/5k'
    OUT[t + '_alias_map'] = CANON[t]
OUT['canon_version'] = 'canonical-v1-20261204'

json.dump(OUT, io.open('claims_cube.json', 'w', encoding='utf-8'), ensure_ascii=False, default=float)

o = io.open('cube_chk.txt', 'w', encoding='utf-8')
for t, nm in [('jq', '交强'), ('sy', '商业')]:
    o.write('\n=== %s：分块 %s\n' % (nm, OUT[t + '_cities']))
    for c in OUT[t + '_cities']:
        rs = [r for r in OUT[t] if r['city'] == c]
        tp = sum(r['sign_prem'] or 0 for r in rs)
        me = [r for r in rs if r['short'] == '国寿财险']
        me = me[0] if me else {}

        def g(key, fmt='%s'):
            v = me.get(key)
            if v is None:
                return '-'
            try:
                return fmt % v
            except Exception:
                return str(v)
        o.write('  %-8s 主体%2d 签单合计%12.1f万 我司%12s 简单LR=%8s 满期LR25=%8s 满期LR26=%8s 周期=%6s\n' % (
            c, len(rs), tp, g('sign_prem', '%.1f'), g('simple_lr'), g('matured_lr_2025'),
            g('matured_lr_2026'), g('cycle_avg', '%.1f')))
    hb = [r for r in OUT[t] if r['city'] == '河北省']
    o.write('  河北省块主体数 %d，签单合计 %.1f 万\n' % (len(hb), sum(r['sign_prem'] or 0 for r in hb)))
    # 满期赔付率同比变化（我司）
    hme = [r for r in hb if r['short'] == '国寿财险']
    if hme:
        r = hme[0]
        if r.get('matured_lr_2025') and r.get('matured_lr_2026'):
            o.write('  我司满期赔付率 2025→2026：%.2f%% → %.2f%%（%+.2fpp）\n' % (
                r['matured_lr_2025'] * 100, r['matured_lr_2026'] * 100,
                (r['matured_lr_2026'] - r['matured_lr_2025']) * 100))
o.close()
print('ok')
