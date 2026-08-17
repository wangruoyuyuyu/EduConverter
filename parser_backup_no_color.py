"""
WSTUDIO5 (.wsd) 文件解析器
解析 EduEditer 的二进制格式，提取字体表和带字体信息的文本。
"""

from dataclasses import dataclass, field
from typing import List, Optional
import struct

SEP = b'\xff\xfe\xff'  # 记录分隔符


@dataclass
class Font:
    """字体定义"""
    index: int
    cn_name: str          # 中文名 (宋体, 微软雅黑)
    en_name: str          # 英文名 (SimSun, Microsoft YaHei)
    property_val: int = 0 # 属性值


@dataclass
class TextRun:
    """格式化运行: 一段使用相同字体的连续文本"""
    text: str
    font: Optional[Font] = None


@dataclass
class WsdDocument:
    """解析后的 WSD 文档"""
    fonts: List[Font] = field(default_factory=list)
    text_runs: List[TextRun] = field(default_factory=list)
    raw_text: str = ""

    def to_html(self) -> str:
        """生成带字体样式的 HTML"""
        if not self.text_runs:
            return f"<p>{self.raw_text}</p>"
        parts = []
        for run in self.text_runs:
            font_name = run.font.cn_name if run.font else "宋体"
            escaped = (run.text
                       .replace("&", "&amp;")
                       .replace("<", "&lt;")
                       .replace(">", "&gt;"))
            parts.append(
                f'<span style="font-family:\'{font_name}\';">{escaped}</span>'
            )
        return "<p>" + "".join(parts) + "</p>"


# ── 低层工具 ──────────────────────────────────────────────

def _read_utf16_str(data: bytes, offset: int, length: int) -> str:
    """读取指定偏移处 length 个 UTF-16LE 字符"""
    return data[offset:offset + length * 2].decode('utf-16-le')


def _find_all(data: bytes, pattern: bytes) -> List[int]:
    """返回 pattern 在 data 中所有出现位置"""
    positions = []
    start = 0
    while True:
        pos = data.find(pattern, start)
        if pos == -1:
            break
        positions.append(pos)
        start = pos + 1
    return positions


# ── 字体表解析 ────────────────────────────────────────────

def _parse_font_table(data: bytes) -> List[Font]:
    """解析字体声明表, 返回 Font 列表"""
    fonts = []

    # 找到字体表的起点: 搜索记录类型 0x02 后紧跟宋体 UTF-16LE 的位置
    # 宋体 = U+5B8B U+4F53 → LE bytes: 8B 5B 53 4F
    songti_le = bytes([0x8B, 0x5B, 0x53, 0x4F])
    positions = _find_all(data, songti_le)

    for songti_pos in positions:
        # 往前找记录类型 0x02
        if songti_pos >= 1 and data[songti_pos - 1] == 0x02:
            record_type_pos = songti_pos - 1
            # 再往前找分隔符 ff fe ff
            if record_type_pos >= 3 and data[record_type_pos - 3:record_type_pos] == SEP:
                # 再往前: padding(1 byte) + 字体数量(1 byte)
                count_pos = record_type_pos - 5
                if count_pos >= 0:
                    font_count = data[count_pos]
                    if 1 <= font_count <= 16:
                        return _parse_font_table_at(data, count_pos)
    return fonts


def _parse_font_table_at(data: bytes, pos: int) -> List[Font]:
    """
    从指定位置解析字体表。

    结构 (所有字符串 UTF-16LE, 由 ff fe ff 分隔):
      [count] [00 padding] SEP [02 table_marker] [raw_cn_name_4B]
        SEP [len en_name] [en_name] [prop_u16]
        SEP [len cn_name] [cn_name]
        SEP [len en_name] [en_name] [prop_u16]
        ...
        SEP [len type_str] [type_str]
        SEP [00 end]
    """
    fonts = []
    font_count = data[pos]
    pos += 1
    if data[pos] == 0x00:
        pos += 1

    # 跳到第一个 SEP
    while pos < len(data) - 3 and data[pos:pos + 3] != SEP:
        pos += 1
    if pos >= len(data):
        return fonts

    # 读表标记 (应该 0x02)
    pos += 3  # skip SEP
    table_marker = data[pos]
    if table_marker != 0x02:
        return fonts
    pos += 1

    # ── 字体 1: 中文名是原始 4 字节 (2 字符) ──
    cn1 = _read_utf16_str(data, pos, 2)
    pos += 4

    # SEP + 英文名
    if data[pos:pos + 3] == SEP:
        pos += 3
    en_len = data[pos]; pos += 1
    en1 = _read_utf16_str(data, pos, en_len)
    pos += en_len * 2
    prop1 = struct.unpack_from('<H', data, pos)[0]
    pos += 2
    fonts.append(Font(index=0, cn_name=cn1, en_name=en1, property_val=prop1))

    # ── 后续字体: SEP + 长度 + 中文名, SEP + 长度 + 英文名 + 属性 ──
    while len(fonts) < font_count and pos + 3 < len(data):
        # SEP
        if data[pos:pos + 3] == SEP:
            pos += 3
        else:
            break

        b = data[pos]
        if b == 0x00:
            break  # 表结束

        # 中文名 (长度前缀)
        cn_len = b; pos += 1
        cn = _read_utf16_str(data, pos, cn_len)
        pos += cn_len * 2

        # SEP + 英文名
        if data[pos:pos + 3] == SEP:
            pos += 3
        en_len = data[pos]; pos += 1
        en = _read_utf16_str(data, pos, en_len)
        pos += en_len * 2

        # 属性值 (uint16 LE)
        prop = struct.unpack_from('<H', data, pos)[0]
        pos += 2

        fonts.append(Font(index=len(fonts), cn_name=cn,
                          en_name=en, property_val=prop))

    return fonts[:font_count]


# ── 文本记录解析 ──────────────────────────────────────────

def _find_text_record(data: bytes) -> Optional[tuple]:
    """
    找到文本记录 (record type 0x0380), 返回 (offset, text, text_offset, text_len)
    """
    # 搜索记录类型 0x0380 的位置 (LE: 80 03)
    pattern = struct.pack('<H', 0x0380)
    positions = _find_all(data, pattern)

    for pos in positions:
        # 0x0380 后面是 8 个 uint16 header 字段
        header_start = pos + 2
        if header_start + 16 + 4 > len(data):
            continue
        # 文本长度 (uint32 LE) 在 header 之后
        text_len_offset = header_start + 16
        text_len = struct.unpack_from('<I', data, text_len_offset)[0]

        # 合理性检查
        if text_len == 0 or text_len > 10000:
            continue
        text_offset = text_len_offset + 4
        if text_offset + text_len * 2 > len(data):
            continue

        # 尝试解码文本
        try:
            text = _read_utf16_str(data, text_offset, text_len)
            # 检查是否都是可打印字符
            if all(c.isprintable() or c in '\r\n\t' for c in text):
                return (pos, text, text_offset, text_len)
        except (UnicodeDecodeError, ValueError):
            continue

    return None


def _parse_formatting_runs(data: bytes, text_end: int,
                           fonts: List[Font], text_len: int) -> list:
    """
    从文本内容之后解析格式化运行表, 返回 [(char_count, font), ...]。

    布局 (uint16 LE 序列):
      run1_char_count, 0x0009, run2_char_count, 0x000A, ...
    每个 run 的 char_count 依次对应字体表中的字体。
    """
    runs = []
    pos = text_end
    total = 0
    font_idx = 0

    while pos + 4 <= len(data) and total < text_len:
        char_count = struct.unpack_from('<H', data, pos)[0]
        pos += 2
        _skip = struct.unpack_from('<H', data, pos)[0]
        pos += 2

        if char_count == 0 or char_count > text_len:
            break

        font = fonts[font_idx] if font_idx < len(fonts) else None
        runs.append((char_count, font))
        total += char_count
        font_idx += 1

    return runs


# ── 主解析入口 ────────────────────────────────────────────

def parse_wsd(data: bytes) -> WsdDocument:
    """
    解析 WSTUDIO5 (.wsd) 二进制数据, 返回 WsdDocument。
    """
    doc = WsdDocument()

    # 检查文件头
    if not data.startswith(b'\x00WSTUDIO'):
        return doc

    # 1. 解析字体表
    doc.fonts = _parse_font_table(data)

    # 2. 找到文本记录
    result = _find_text_record(data)
    if result is None:
        return doc

    record_offset, raw_text, text_offset, text_len = result
    doc.raw_text = raw_text

    # 3. 解析格式化运行
    text_end = text_offset + text_len * 2
    raw_runs = _parse_formatting_runs(data, text_end, doc.fonts, text_len)

    # 4. 用 raw_text 按 char_count 切分, 组合 TextRun
    char_pos = 0
    for char_count, font in raw_runs:
        if char_pos + char_count > len(raw_text):
            break
        segment = raw_text[char_pos:char_pos + char_count]
        doc.text_runs.append(TextRun(text=segment, font=font))
        char_pos += char_count

    # 未覆盖的尾部文本
    if char_pos < len(raw_text):
        fallback = doc.fonts[0] if doc.fonts else None
        doc.text_runs.append(TextRun(text=raw_text[char_pos:], font=fallback))

    return doc


# ── 旧接口兼容 ────────────────────────────────────────────

def parse_ee_bin(bin_: bytes) -> str:
    """兼容旧接口: 返回纯文本字符串"""
    doc = parse_wsd(bin_)
    if doc.raw_text:
        return doc.raw_text
    return "nonfile"


# ── 命令行测试 ────────────────────────────────────────────

if __name__ == "__main__":
    import sys
    import tkinter.filedialog

    path = tkinter.filedialog.askopenfilename(
        filetypes=[("WSD files", "*.wsd"), ("All", "*.*")]
    )
    if not path:
        sys.exit(0)

    with open(path, "rb") as f:
        data = f.read()

    doc = parse_wsd(data)

    print(f"字体数量: {len(doc.fonts)}")
    for font in doc.fonts:
        print(f"  [{font.index}] {font.cn_name} / {font.en_name}  "
              f"(property=0x{font.property_val:04x})")

    print(f"\n原始文本: \"{doc.raw_text}\"")
    print(f"格式化运行数: {len(doc.text_runs)}")
    for run in doc.text_runs:
        fname = run.font.cn_name if run.font else "?"
        print(f"  \"{run.text}\" → 字体: {fname}")

    print(f"\nHTML 输出:")
    print(doc.to_html())
