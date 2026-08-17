"""PDF 转换模块 (xhtml2pdf / pisa).

xhtml2pdf 默认只识别内置西文字体(Helvetica等), 遇到中文 `font-family:'宋体'`
或特殊字体(FS Math Type)找不到对应字体 → 退回 Helvetica → 中文字符渲染成
黑色方块(tofu)。

修复: 注册 Windows 系统中文字体到 reportlab(含粗/斜变体), 转换前把 HTML 里
的 font-family 值替换为无空格注册名, 并把注册名写进 xhtml2pdf 的 DEFAULT_FONT。

关键坑:
- xhtml2pdf 的 CSS 解析不认带引号的中文 font-family, 须替换为 ASCII 注册名
- 多词字体名(FS Math Type)去掉引号会解析失败, 故映射到单词注册名(宋体兜底)
- 粗体/斜体需要注册 _10/_01/_11 变体并 registerFontFamily, 否则粗斜中文回退 Helvetica
"""

import os
import re

from xhtml2pdf import pisa
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import xhtml2pdf.default as _xhtml2pdf_default

# Windows 系统中文字体 (文件名, ttc内下标)
_CN_FONT_FILES = {
    "SimSun": ("simsun.ttc", 0),  # 宋体
    "MSYaHei": ("msyh.ttc", 0),  # 微软雅黑
    "SimHei": ("simhei.ttf", 0),  # 黑体
    "KaiTi": ("simkai.ttf", 0),  # 楷体
    "FangSong": ("simfang.ttf", 0),  # 仿宋
    "DengXian": ("Deng.ttf", 0),  # 等线
}

# CSS 字体名/特殊字体 -> reportlab 注册名 (无空格)
_CN_NAME_MAP = {
    "宋体": "SimSun",
    "黑体": "SimHei",
    "微软雅黑": "MSYaHei",
    "楷体": "KaiTi",
    "仿宋": "FangSong",
    "等线": "DengXian",
    "FS Math Type": "SimSun",  # 数学字体 PDF 环境常缺, 用宋体兜底
}

_registered = False


def _ensure_fonts() -> None:
    """注册中文字体(含粗/斜变体)到 reportlab, 写入 xhtml2pdf 字体映射."""
    global _registered
    if _registered:
        return
    _registered = True

    win = os.environ.get("WINDIR", "C:/Windows")
    fonts_dir = os.path.join(win, "Fonts")

    for reg, (fname, idx) in _CN_FONT_FILES.items():
        path = os.path.join(fonts_dir, fname)
        if not os.path.exists(path):
            continue
        try:
            variants = ["00", "10", "01", "11"]  # (bold,italic) 组合
            for v in variants:
                pdfmetrics.registerFont(TTFont(f"{reg}_{v}", path, subfontIndex=idx))
            pdfmetrics.registerFontFamily(
                f"{reg}_00",
                normal=f"{reg}_00",
                bold=f"{reg}_10",
                italic=f"{reg}_01",
                boldItalic=f"{reg}_11",
            )
            # xhtml2pdf: CSS 名(小写) -> reportlab 注册名
            _xhtml2pdf_default.DEFAULT_FONT[reg.lower()] = f"{reg}_00"
            for v in variants:
                _xhtml2pdf_default.DEFAULT_FONT[f"{reg.lower()}_{v}"] = f"{reg}_{v}"
        except Exception:
            pass

    for cn, reg in _CN_NAME_MAP.items():
        face = f"{reg}_00"
        _xhtml2pdf_default.DEFAULT_FONT[cn] = face
        _xhtml2pdf_default.DEFAULT_FONT[cn.lower()] = face


def _fix_font_family(html: str) -> str:
    """把 font-family:'X' 值替换为 reportlab 注册名(无空格), 使 xhtml2pdf 能识别."""

    def _repl(m):
        name = m.group(1).strip()
        reg = _CN_NAME_MAP.get(name)
        if reg:
            return "font-family:" + reg + "_00"
        # 未映射的(如已注册的英文名) 去掉引号
        return "font-family:" + name

    return re.sub(r"font-family:\s*'([^']+)'", _repl, html, flags=re.IGNORECASE)


class Converter:
    def __init__(self):
        _ensure_fonts()
        self.html = None

    def setHTML(self, html: str):
        self.html = html

    def convertToPdf(self, dest: str):
        if self.html is None:
            raise ValueError("No HTML set. Call setHTML() first.")
        html = _fix_font_family(self.html)
        with open(dest, "wb+") as f:
            pisa.CreatePDF(html, f)

    def outputHtml(self, dest: str):
        with open(dest, "w+", encoding="utf-8") as f:
            f.write(self.html)

    def convertToDocx(self, dest: str):
        from spire.doc import Document, FileFormat
        doc = Document()
        para = doc.AddSection().AddParagraph()
        para.AppendHTML(self.html)
        doc.SaveToFile(dest, FileFormat.Docx)

    def convertToWSD(self, dest: str):
        import html_to_wsd
        html_to_wsd.html_to_wsd(self.html, dest)
