# -*- coding: utf-8 -*-
"""生成给 WB 的字段口径映射交接件（机器可读 + 数值锚点 + MD5 自证）"""
import io, json, hashlib, re

C = json.load(io.open('claims_cube.json', encoding='utf-8'))
D = json.load(io.open('dash.json', encoding='utf-8'))

# 源表列位（0-based），从提取脚本源码里读，不手抄
src = io.open('claims_cube.py', encoding='utf-8').read()


def colmap(name):
    i = src.find(name + ' = {')
    blk = src[i:src.find('}', i)]
    return {k: int(v) for k, v in re.findall(r"'(\w+)':\s*(\d+)", blk)}


SRC_COLS = {'cube.jq': colmap('JQ_COLS'), 'cube.sy': colmap('SY_COLS')}

ANCHOR = {}
for tag in ('jq', 'sy'):
    r = [x for x in C[tag] if x['city'] == '河北省' and x['short'] == '国寿财险'][0]
    ANCHOR['cube.' + tag] = {k: r[k] for k in sorted(r) if isinstance(r[k], (int, float))}
for k in ('pl_jq_prov', 'pl_sy_prov'):
    r = [x for x in D[k] if x['short'] == '国寿财险'][0]
    ANCHOR['dash.' + k] = {x: r[x] for x in sorted(r) if isinstance(r[x], (int, float))}

OUT = {
    '_meta': {
        'artifact': 'canonical_field_map_qwen',
        'version': 'v1.0-20261204',
        'period': '202610',
        'owner': 'QwenWork（快照轨）',
        'purpose': '供 WorkBuddy 并入 schemas/字段口径表.json；并表后回签 MD5',
        'canon_version_in_data': C.get('canon_version') or D.get('canon_version'),
        'anchor_subject': '国寿财险 · 河北省 · 交强(jq)/商业(sy)',
        'index_base': 0,
        'units': {'money': '万元（cube/dash 已 ÷1e4）', 'ratio': '0-1 小数',
                  'diff': '_pp 后缀为百分数数值（-8.84 而非 -0.0884）', 'days': '天', 'count': '件'},
    },
    '_meta_md5_note': '本文件生成后由外部再算 MD5，此处不填以免自引用',

    'alias_maps': {
        'cube.jq': C.get('jq_alias_map', {}),
        'cube.sy': C.get('sy_alias_map', {}),
        'dash.pl_jq_prov': D.get('pl_jq_prov_alias_map', {}),
        'dash.pl_sy_prov': D.get('pl_sy_prov_alias_map', {}),
    },

    'source_columns_0based': SRC_COLS,

    'semantic_conflicts': [
        {
            'id': 'SC-1', 'severity': 'high', 'kind': '同名不同义',
            'field': 'cycle_avg',
            'detail': 'dash.pl_sy_prov.cycle_avg = ≤1万元子集；dash.pl_jq_prov.cycle_avg = 全部正常结案（源表仅一组）',
            'resolution': 'canonical 拆为 cycle_days_avg_le10k / cycle_days_avg_normal；旧名仅作兼容别名',
            'evidence': {'dash.pl_sy_prov.cycle_avg': ANCHOR['dash.pl_sy_prov'].get('cycle_avg'),
                         'dash.pl_jq_prov.cycle_avg': ANCHOR['dash.pl_jq_prov'].get('cycle_avg')},
            'already_caused': 'wb_mods2 曾据两者写"商业显著长于交强"，口径不可比，已修正',
        },
        {
            'id': 'SC-2', 'severity': 'high', 'kind': '同名不同分母（派生率）',
            'fields': {'结案率': {'over_report': 0.9159, 'over_register': 0.9888},
                       '注销率': {'over_report': 0.0773, 'over_register': 0.0835},
                       '小额占比': {'over_paid': 0.6860, 'over_closed': 0.5520},
                       '未决率': {'over_report': 0.1284, 'over_stock': 0.1230}},
            'resolution': 'canonical 禁止裸名，一律 rate_<分子>_over_<分母>',
        },
        {
            'id': 'SC-3', 'severity': 'high', 'kind': '跨表同名不同范围（金额单位）',
            'detail': 'WB 侧四种并存：kinds.premium=元、cartype_byco.prem=元、channel.prem=万元、c1.prem=万元',
            'resolution': 'canonical 一律万元 + _wan 后缀 + extract 层量级断言',
        },
        {
            'id': 'SC-4', 'severity': 'mid', 'kind': 'policies 四口径',
            'fields': {'policy_cnt_signed': 618753, 'policy_cnt_applied': 582222,
                       'policy_cnt_applied_std15': 582157, 'policy_cnt_incepted': None,
                       'policy_cnt_underwritten_c1': 'WB 确认另计'},
            'detail': '签单 vs 投保 差 36,531 件(5.9%)；applied 与 WB std15 差 65 件 = 4 类非主流车种（特种车二挂车51/低速载货汽车14/五吨至十吨挂车0/电动摩托车0）',
            'resolution': '四列并存；车种默认 std15，另存 full19',
        },
        {
            'id': 'SC-5', 'severity': 'mid', 'kind': '结案件数含/不含零结',
            'fields': {'closed_incl_zero_cnt': 85673, 'zero_closed_cnt': 16726,
                       'paid_cnt': 68947, 'fcx_closed_excl_zero_applied': 68606,
                       'fcx_closed_excl_zero_incepted': 68628},
            'resolution': '三字段并存 + caliber_warning；换算 分车型 ≈ 平台 − 零结（0.3–0.8% 系统正偏，非雄安）',
        },
    ],

    'known_gaps': [
        'dash.pl_sy_prov 缺 closed_normal_le10k_cnt（cube 有 48406）→ 建议 build_dash 补列',
        '交强源表只有一组支付周期（无 ≤1万/≤5千 子集）→ canonical 勿为交强假造 le10k/le5k',
        'cube.jq 比 cube.sy 少 renew_n_eff / renew_rate_eff / sign_n_yoy_eff（源表仅商业报送有效续保）',
        'dash.pl_jq_prov.new_prem 与 cube 差 1.9e-06（取整路径，可忽略）',
    ],

    'gate_refs': [
        'assert_names.py（第9道闸门：canonical 存在性/别名等值/跨文件同义同名/裸名禁用）',
        'cl_verify.py（回源24 + 禁用7 + 更正语6 + 方向11 + 金额闸门5 + 占位符）',
        'WB: schemas/字段口径表.json（含 policies 歧义）→ 待并表，避免两份清单',
    ],
}

p = 'outputs/canonical_field_map_qwen_202610.json'
io.open(p, 'w', encoding='utf-8').write(json.dumps(OUT, ensure_ascii=False, indent=2, sort_keys=False))
b = io.open(p, 'rb').read()
io.open('handover_md5.txt', 'w', encoding='utf-8').write(
    '文件 %s\n字节 %d\nMD5 %s\nSHA256 %s\n锚点字段数 cube.jq=%d cube.sy=%d dash.jq=%d dash.sy=%d\n' % (
        p, len(b), hashlib.md5(b).hexdigest(), hashlib.sha256(b).hexdigest()[:32],
        len(ANCHOR['cube.jq']), len(ANCHOR['cube.sy']),
        len(ANCHOR['dash.pl_jq_prov']), len(ANCHOR['dash.pl_sy_prov'])))
print('ok')
