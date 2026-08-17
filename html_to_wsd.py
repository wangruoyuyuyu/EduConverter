# -*- coding: utf-8 -*-
"""
html_to_wsd.py — HTML 中间格式 → .wsd 文件 (转换桥梁 v2)

解析项目 HTML 中间码 (<div class="preview"> 内 <p><span style="...">文本</span></p>),
CSS 样式 → 完整格式规格 (bold/italic/strike/underline/ul_color/fg_color/bg_color/size),
调用 WsdWriter 生成 .wsd。不再丢失组合属性 (v3 writer 支持任意组合记录)。

自定义格式每文件最多 4 个 (槽位硬限制), 超出按出现顺序回退 default。
表格 <table>/<img> 暂不支持 (跳过)。

支持两种 HTML 来源:
  - WSD→HTML (parser._build_html): <div class="preview"><p><span style="...">...</span></p></div>
  - DOCX→HTML (mammoth): <p><strong>text</strong><em>...</em></p>  (语义标签, 无 preview div)

用法:
    from html_to_wsd import html_to_wsd
    w, warns = html_to_wsd(html_string, 'out.wsd')
"""

import re
from html.parser import HTMLParser

from wsd_writer import WsdWriter, CATALOG_MAP

# ── CSS → 规格 ───────────────────────────────────────────────

def _parse_style(style_attr):
    out = {}
    for part in (style_attr or '').split(';'):
        if ':' in part:
            k, v = part.split(':', 1)
            out[k.strip().lower()] = v.strip().lower()
    return out

def _hex6(c):
    m = re.match(r'#([0-9a-fA-F]{6})$', c)
    return '#' + m.group(1).upper() if m else None

def _nearest_catalog_size(pt):
    """字号(pt) -> 目录字号规格 (或 None). 槽位字号记录无法共存, 只用目录."""
    if pt is None:
        return None
    if pt >= 20: return 22.0
    if pt >= 17: return 18.0
    if pt >= 14.5: return 15.0
    if pt >= 13: return 14.0
    if pt >= 11: return 12.0
    return None

def _css_to_spec(style):
    """style dict -> 规格 (bold, italic, strike, underline, ul_color, fg_color, bg_color, size_pt).

    字号映射到目录样式 (22/18/15/14/12); 目录无对应的 (如纯12pt) 则丢弃字号."""
    bold = style.get('font-weight') in ('bold', '700', 'bolder')
    italic = style.get('font-style') == 'italic'
    deco = style.get('text-decoration', '')
    strike = 'line-through' in deco
    underline = 'underline' in deco
    ul_color = _hex6(style.get('text-decoration-color', '')) if underline else None
    fg_color = _hex6(style.get('color', ''))
    bg_color = _hex6(style.get('background-color', ''))
    size_pt = None
    m = re.match(r'([0-9.]+)pt', style.get('font-size', ''))
    if m:
        size_pt = _nearest_catalog_size(round(float(m.group(1)), 1))
    # 目录只支持: 纯字号 (22/18/15/14/12) 和 粗体+12 (目录5); 其他组合丢弃字号
    if size_pt and (bold or italic or strike or underline or fg_color or bg_color) and not (size_pt == 12.0 and bold):
        size_pt = None
    return (bold, italic, strike, underline, ul_color, fg_color, bg_color, size_pt)

# ── HTML 解析 (第一遍: 收集段落 + 规格) ──────────────────────

class _Collector(HTMLParser):
    """解析 HTML, 提取段落文本 + 格式规格.

    支持两种 HTML 来源:
    - WSD→HTML: <div class="preview"><p><span style="...">text</span></p></div>
    - DOCX→HTML: <p><strong>text</strong><em>...</em></p> (语义标签, 无 preview div)

    使用格式栈 (_fmt_stack) 支持嵌套标签的格式累积.
    当未遇到 <div class="preview"> 时, 遇到 <p> 自动进入 preview 模式 (兼容 docx).
    """

    _INLINE_TAGS = frozenset([
        'span', 'strong', 'b', 'em', 'i', 's', 'del', 'strike', 'u', 'ins',
    ])
    _BLOCK_TAGS = frozenset(['p', 'li', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6'])

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.paragraphs = []     # [ [(seg_text, spec), ...] ]
        self.in_preview = False
        self._seen_preview_div = False
        self.cur_runs = []
        self._fmt = {}           # 累积格式 dict (font-weight/font-style/text-decoration/...)
        self._fmt_stack = []     # 嵌套标签的格式快照栈
        self.unsupported = set()

    def _current_spec(self):
        """从累积格式 dict 计算当前 spec tuple."""
        return _css_to_spec(self._fmt)

    def _push_fmt(self):
        """保存当前格式快照 (进入内联标签时)."""
        self._fmt_stack.append(dict(self._fmt))

    def _pop_fmt(self):
        """恢复上一层格式 (离开内联标签时)."""
        if self._fmt_stack:
            self._fmt = self._fmt_stack.pop()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'div' and 'preview' in a.get('class', ''):
            self.in_preview = True
            self._seen_preview_div = True
        elif tag in self._BLOCK_TAGS:
            # 未见过 preview div → 遇到 <p> 自动进入 (兼容 docx HTML)
            if not self._seen_preview_div:
                self.in_preview = True
            if self.in_preview:
                self.cur_runs = []
                self._fmt = {}
                self._fmt_stack = []
                if tag.startswith('h'):
                    self._fmt['font-size'] = '22pt'
                else:
                    style = _parse_style(a.get('style'))
                    self._fmt.update(style)
        elif tag == 'span' and self.in_preview:
            self._push_fmt()
            style = _parse_style(a.get('style'))
            self._fmt.update(style)
        elif tag in ('strong', 'b') and self.in_preview:
            self._push_fmt()
            self._fmt['font-weight'] = 'bold'
        elif tag in ('em', 'i') and self.in_preview:
            self._push_fmt()
            self._fmt['font-style'] = 'italic'
        elif tag in ('s', 'del', 'strike') and self.in_preview:
            self._push_fmt()
            deco = self._fmt.get('text-decoration', '')
            parts = set(deco.split()) if deco else set()
            parts.add('line-through')
            self._fmt['text-decoration'] = ' '.join(sorted(parts))
        elif tag in ('u', 'ins') and self.in_preview:
            self._push_fmt()
            deco = self._fmt.get('text-decoration', '')
            parts = set(deco.split()) if deco else set()
            parts.add('underline')
            self._fmt['text-decoration'] = ' '.join(sorted(parts))
        elif tag in ('table', 'img') and self.in_preview:
            self.unsupported.add(tag)

    def handle_endtag(self, tag):
        if tag in self._INLINE_TAGS:
            if self.in_preview and self._fmt_stack:
                self._pop_fmt()
        elif tag in self._BLOCK_TAGS and self.in_preview:
            if ''.join(t for t, _ in self.cur_runs).strip():
                self.paragraphs.append(list(self.cur_runs))
            self.cur_runs = []
            self._fmt = {}
            self._fmt_stack = []
        elif tag == 'div' and self.in_preview:
            if self._seen_preview_div:
                self.in_preview = False
                self._seen_preview_div = False

    def handle_data(self, data):
        if not self.in_preview or not data:
            return
        spec = self._current_spec()
        if self.cur_runs and self.cur_runs[-1][1] == spec:
            self.cur_runs[-1] = (self.cur_runs[-1][0] + data, spec)
        else:
            self.cur_runs.append((data, spec))

# ── 入口 ─────────────────────────────────────────────────────

def html_to_wsd(html, out_path, writer=None):
    col = _Collector()
    col.feed(html)
    col.close()

    # 统计自定义 (非目录) 规格, 按出现顺序
    custom_order, seen = [], set()
    for runs in col.paragraphs:
        for _, spec in runs:
            if spec not in CATALOG_MAP and spec not in seen:
                seen.add(spec)
                custom_order.append(spec)
    w = writer or WsdWriter()
    max_slots = len(w.SLOTS)
    keep = set(custom_order[:max_slots])
    dropped = custom_order[max_slots:]

    for runs in col.paragraphs:
        mapped = [(seg, spec if (spec in CATALOG_MAP or spec in keep) else
                   (False, False, False, False, None, None, None, None))
                  for seg, spec in runs]
        w.add_para(mapped)

    w.save(out_path)
    warnings = []
    if dropped:
        warnings.append('自定义格式超 %d 个, 已回退 default: %s' % (max_slots, ', '.join(map(str, dropped))))
    if col.unsupported:
        warnings.append('暂不支持的标签, 已跳过: %s' % ', '.join(sorted(col.unsupported)))
    return w, warnings

def convert_html(html, out_path):
    return html_to_wsd(html, out_path)[0]

if __name__ == '__main__':
    import os
    sample = '''<div class="preview">
      <p><span style="font-weight:bold;color:#FF0000;">粗体红字</span><span style="color:#FF0000;background-color:#FFFF00;">红字黄底</span></p>
      <p><span style="font-weight:bold;font-size:16pt;">粗体16</span><span style="color:#00B0F0;">橙色</span></p>
    </div>'''
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'bridge_demo_v3.wsd')
    w, warns = html_to_wsd(sample, out)
    print('saved', out, '| slots:', sorted(map(str, w._slot_map)), '| warns:', warns)
