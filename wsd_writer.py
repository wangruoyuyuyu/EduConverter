# -*- coding: utf-8 -*-
"""
wsd_writer.py — WSTUDIO5 (.wsd) 文件生成器 (正式版 v4 (combo 9槽模板))

规格驱动: 样式 = (bold, italic, strike, underline, ul_color, fg_color, bg_color, size_pt)。
记录按编辑器权威结构 (combo_native/all_formats_native) 构造:
  b3 = 0x18 if fg_color else 0x08;  key = 02 00;  fg 颜色出现两次 (中间夹 34 00)。
目录样式 (default=0/bold=6/red=7/blue=8/字号1-5) 匹配时零开销, 其余进槽位 (上限4)。
"""

import base64
import struct

SEP = b'\xff\xfe\xff'

_TEMPLATE_B64 = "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"
_TEMPLATE = base64.b64decode(_TEMPLATE_B64)

# ── 规格: (bold, italic, strike, underline, ul_color, fg_color, bg_color, size_pt) ──
# 目录样式 (模板自带, 零 patch)
CATALOG_SPECS = [
    ((False, False, False, False, None, None, None, None), 0),        # default
    ((False, False, False, False, None, None, None, 22.0), 1),        # size_big (近似大字号)
    ((False, False, False, False, None, None, None, 18.0), 2),        # 小二
    ((False, False, False, False, None, None, None, 15.0), 3),        # 小三
    ((False, False, False, False, None, None, None, 14.0), 4),        # 四号
    ((True, False, False, False, None, None, None, 12.0), 5),         # 小四(带粗)
    ((True, False, False, False, None, None, None, None), 6),         # bold
    ((False, False, False, False, None, '#FF0000', None, None), 7),   # red_cat
    ((False, False, False, False, None, '#0070C0', None, None), 8),   # blue_cat
]
CATALOG_MAP = {spec: sid for spec, sid in CATALOG_SPECS}
SLOTS = [11, 14, 15, 16, 34, 35, 36, 37, 38]
_SLOT_OLD = {
    11: bytes.fromhex('0b 00 06 18 02 00 00 00 01 00 00 00 ff ff 34 00 00 00 ff ff'),
    14: bytes.fromhex('0e 00 06 18 02 00 02 00 02 00 c0 70 00 ff 34 00 c0 70 00 ff'),
    15: bytes.fromhex('0f 00 08 08 02 00 00 ff ff ff 34 00'),
    16: bytes.fromhex('10 00 0c 18 02 00 00 00 ff ff 00 ff ff ff 34 00 00 00 ff ff'),
    34: bytes.fromhex('22 00 2a 08 02 00 00 00 01 00 02 ff 00 00 40 06 00 00 00 00 34 00'),
    35: bytes.fromhex('23 00 2a 04 34 00 00 00 01 00 02 ff 00 00 40 06 00 00 00 00 02 00'),
    36: bytes.fromhex('24 00 2a 08 02 00 00 00 02 00 02 ff 00 00 98 08 00 00 00 00 34 00'),
    37: bytes.fromhex('25 00 2a 04 34 00 00 00 02 00 02 ff 00 00 98 08 00 00 00 00 02 00'),
    38: bytes.fromhex('26 00 0a 08 02 00 00 10 03 00 02 ff 00 00 34 00'),
}

class StyleError(Exception):
    pass

# ── 记录构造 (combo_native 权威结构) ─────────────────────────

def _bgr(hexcolor):
    r = int(hexcolor[1:3], 16); g = int(hexcolor[3:5], 16); b = int(hexcolor[5:7], 16)
    return bytes([b, g, r])

def build_record(sid, bold=False, italic=False, strike=False, underline=False,
                 ul_color=None, fg_color=None, bg_color=None, size_pt=None):
    has_deco = bold or italic or strike or underline
    attr = 0
    if has_deco: attr |= 0x02
    if ul_color: attr |= 0x10
    if fg_color: attr |= 0x04
    if bg_color: attr |= 0x08
    if size_pt:  attr = 0x2a   # 字号记录 attr 固定 0x2a (combo 权威)
    b3 = 0x18 if fg_color else 0x08
    out = bytearray([sid, 0x00, attr, b3]) + b'\x02\x00'
    if has_deco or ul_color or size_pt:
        out += bytes([0x10 if strike else 0, 0x10 if underline else 0,
                      (1 if bold else 0) | (2 if italic else 0), 0])
    if ul_color:
        out += _bgr(ul_color) + b'\xff' + b'\x00\x00'
    if fg_color:
        out += _bgr(fg_color) + b'\xff'
    if bg_color:
        out += _bgr(bg_color) + b'\xff'
    if size_pt:
        out += b'\x02\xff\x00\x00' + struct.pack('<H', int(round(size_pt * 100))) + b'\x00\x00\x00\x00'
    if fg_color:
        out += b'\x34\x00' + _bgr(fg_color) + b'\xff'
    else:
        out += b'\x34\x00'
    return bytes(out)

def spec_from_format(fmt):
    """旧格式名 -> 规格 (兼容)."""
    legacy = {
        'default': (False, False, False, False, None, None, None, None),
        'bold': (True, False, False, False, None, None, None, None),
        'italic': (False, True, False, False, None, None, None, None),
        'underline': (False, False, False, True, None, None, None, None),
        'strike': (False, False, True, False, None, None, None, None),
        'ul_red': (False, False, False, True, '#FF0000', None, None, None),
        'ul_green': (False, False, False, True, '#3CB371', None, None, None),
        'ul_blue': (False, False, False, True, '#0070C0', None, None, None),
        'red': (False, False, False, False, None, '#FF0000', None, None),
        'red_cat': (False, False, False, False, None, '#FF0000', None, None),
        'blue_cat': (False, False, False, False, None, '#0070C0', None, None),
        'size_big': (False, False, False, False, None, None, None, 22.0),
        'size_18': (False, False, False, False, None, None, None, 18.0),
        'size_15': (False, False, False, False, None, None, None, 15.0),
        'size_14': (False, False, False, False, None, None, None, 14.0),
        'size_12': (True, False, False, False, None, None, None, 12.0),
    }
    return legacy[fmt]

# ── 低层生成 ─────────────────────────────────────────────────

def _u16(v): return struct.pack('<H', v)
def _u32(v): return struct.pack('<I', v)
def _utf16(s): return s.encode('utf-16-le')

def _extract_static(d):
    try:
        import parser
    except ImportError:
        import sys, os
        sys.path.insert(0, r'E:\harness\EduConverter')
        import parser
    fonts, font_end = parser._parse_font_table(d)
    p_text = d.find(b'\x80\x03')
    tail_cat = bytes.fromhex('18 02 00 c0 70 00 ff 34 00 c0 70 00 ff')
    mid_end = d.rfind(tail_cat, font_end, p_text) + len(tail_cat)
    style9 = bytes.fromhex('09 00 00 04 34 00 02 00')
    stream_start = mid_end + 8 if d[mid_end:mid_end + 8] == style9 else p_text
    objs = parser._find_all_text_objects(d)
    ln, t, rs = objs[-1]
    runs = parser._parse_text_object_runs(d, rs, ln)
    tail_start = rs + len(runs) * 4 + 2 + 4 + 5
    assert d[tail_start:tail_start + 2] == b'\xff\xff'
    closing = d[tail_start + 2:len(d) - 8]
    assert d[len(d) - 4:] == b'\xff\xff\xff\xff'
    return {
        'head': d[0x000:0x19B], 'gap': d[0x19C:0x1A1],
        'preset': d[font_end:mid_end], 'stream': d[stream_start:p_text],
        'closing': closing, 'mid_full': d[font_end:p_text],
    }

def _build_font_table(fonts, type_str='FS Math Type'):
    out = bytearray()
    out += bytes([len(fonts) + 1])
    out += b'\x00\xa3\x00\x02\x00'
    cn, en, prop = fonts[0]
    out += SEP + b'\x02' + _utf16(cn)
    out += SEP + bytes([len(en)]) + _utf16(en) + _u16(prop)
    for cn, en, prop in fonts[1:]:
        out += SEP + bytes([len(cn)]) + _utf16(cn)
        out += SEP + bytes([len(en)]) + _utf16(en) + _u16(prop)
    out += SEP + bytes([len(type_str)]) + _utf16(type_str)
    out += SEP + b'\x00'
    return bytes(out)

def _build_text_section(paragraphs):
    out = bytearray()
    n = len(paragraphs)
    for i, (text, runs, tail) in enumerate(paragraphs):
        if i == 0:
            out += b'\x80\x03'
            out += struct.pack('<8H', 1, 0, 1, 1, 0, n, 0, 0)
        out += _u32(len(text))
        out += _utf16(text)
        total = 0
        for cc, sid in runs:
            out += _u16(cc) + _u16(sid)
            total += cc
        assert total == len(text)
        out += _u16(tail)
        out += b'\x32\x00\x96\x00'
        out += b'\x00' * (7 if i < n - 1 else 5)
    return bytes(out)

# ── 写入口 ──────────────────────────────────────────────────

class WsdWriter:
    SLOTS = SLOTS  # 槽位ID列表 (桥用它决定自定义格式上限)

    def __init__(self):
        self.static = _extract_static(_TEMPLATE)
        self.fonts = [('宋体', 'SimSun', 0x0034)]  # F_NATIVE (combo 模板约定)
        self.paragraphs = []          # [(text, [(cc, spec), ...], align)]
        self._slot_map = {}           # spec -> slot
        self._slots_used = set()

    def add_para(self, runs, align=0x01):
        """runs: [(text, spec_or_format_name), ...]"""
        mapped = []
        text_parts = []
        for t, f in runs:
            spec = f if isinstance(f, tuple) else spec_from_format(f)
            mapped.append((len(t), spec))
            text_parts.append(t)
        self.paragraphs.append((''.join(text_parts), mapped, align))

    def _style_id(self, spec):
        if spec in CATALOG_MAP:
            return CATALOG_MAP[spec]
        if spec not in self._slot_map:
            if len(self._slots_used) >= len(SLOTS):
                raise StyleError('样式槽位已满 (最多 %d 个自定义格式)' % len(SLOTS))
            slot = next(s for s in SLOTS if s not in self._slots_used)
            self._slot_map[spec] = slot
            self._slots_used.add(slot)
        return self._slot_map[spec]

    def save(self, path):
        paragraphs = [(t, [(cc, self._style_id(s)) for cc, s in m], a)
                      for t, m, a in self.paragraphs]
        mid = self.static['mid_full']
        for spec, slot in self._slot_map.items():
            rec = build_record(slot, *spec)
            assert _SLOT_OLD[slot] in mid, 'slot %d not found' % slot
            mid = mid.replace(_SLOT_OLD[slot], rec, 1)
        body = (self.static['head'] + _build_font_table(self.fonts) + mid
                + _build_text_section(paragraphs) + b'\xff\xff' + self.static['closing'])
        total = len(body) + 8
        data = body + _u32(total) + b'\xff\xff\xff\xff'
        assert len(data) == total
        with open(path, 'wb') as f:
            f.write(data)
        return path

W = WsdWriter

if __name__ == '__main__':
    import os
    w = WsdWriter()
    # 9 槽演示
    w.add_para([('默认', 'default'), ('粗体', 'bold')])
    w.add_para([('粗体红字', (True, False, False, False, None, '#FF0000', None, None)),
                ('斜体蓝字', (False, True, False, False, None, '#0070C0', None, None)),
                ('黄底', (False, False, False, False, None, None, '#FFFF00', None)),
                ('红字黄底', (False, False, False, False, None, '#FF0000', '#FFFF00', None))])
    w.add_para([('粗体下划', (True, False, False, True, None, None, None, None)),
                ('删除线', (False, False, True, False, None, None, None, None)),
                ('粗斜体', (True, True, False, False, None, None, None, None)),
                ('红下划线', (False, False, False, True, '#FF0000', None, None, None)),
                ('全组合', (True, True, True, True, None, None, None, None))])
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'writer_demo_v4.wsd')
    w.save(out)
    print('saved', out)
