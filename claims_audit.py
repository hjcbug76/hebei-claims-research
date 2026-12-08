# -*- coding: utf-8 -*-
"""抽取报告中所有结论块(callout)的文本，供因果方向反证审计"""
import io, re

h = io.open('outputs/202610_河北财险车险理赔深度分析报告.html', encoding='utf-8').read()
def extract_callouts(h):
    """深度感知：从每个 <div class="callout..."> 起点配平到其闭合 </div>"""
    out, pos = [], 0
    while True:
        i = h.find('<div class="callout', pos)
        if i < 0:
            return out
        j, depth = i, 0
        while True:
            nd = h.find('<div', j + 1)
            cd = h.find('</div>', j + 1)
            if cd < 0:
                break
            if 0 <= nd < cd:
                depth += 1
                j = nd + 4
            else:
                if depth == 0:
                    break
                depth -= 1
                j = cd + 6
        out.append(h[i:cd + 6])
        pos = cd + 6


blocks = extract_callouts(h)
o = io.open('claims_audit.txt', 'w', encoding='utf-8')
o.write('共 %d 个 callout\n\n' % len(blocks))
for i, b in enumerate(blocks, 1):
    t = re.sub(r'<[^>]+>', ' ', b)
    t = re.sub(r'\s+', ' ', t).strip()
    o.write('===== %02d =====\n%s\n\n' % (i, t))
o.close()

# 同时抽取正文中的因果连接词句子
full = re.sub(r'<[^>]+>', ' ', re.sub(r'<script[\s\S]*?</script>', '', h))
full = re.sub(r'\s+', ' ', full)
KW = ['主因', '导致', '根因', '源于', '来自', '指向', '说明', '因为', '由于', '所致', '原因是', '不是', '而非']
o2 = io.open('claims_kw.txt', 'w', encoding='utf-8')
sents = re.split(r'(?<=[。；])', full)
hit = [s.strip() for s in sents if any(k in s for k in KW) and 12 < len(s.strip()) < 220]
o2.write('因果句 %d 条\n\n' % len(hit))
for s in hit:
    o2.write('- ' + s + '\n')
o2.close()
print('callouts', len(blocks), 'causal-sents', len(hit))
