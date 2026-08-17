from PySide6 import QtWidgets, QtCore, QtGui
from uip import ui_mainWindow
import os
import parser
import converter
import base64


class MainWindow(QtWidgets.QMainWindow, ui_mainWindow.Ui_MainWindow):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        self.setupSignal()
        self.converter = converter.Converter()

    def setupSignal(self):
        self.action_Open_File.triggered.connect(self.open_file)
        self.actionExport_as_PDF.triggered.connect(self.export_as_pdf)
        self.actionExport_as_HTML.triggered.connect(self.export_as_html)
        self.actionExport_as_Word_docx.triggered.connect(self.export_as_docx)
        self.actionExport_as_WSD.triggered.connect(self.export_as_wsd)

    def export_as_pdf(self):
        path = QtWidgets.QFileDialog.getSaveFileName(
            self, "Save to PDF...", filter="PDF File(*.pdf)"
        )[0]
        if path:
            self.converter.convertToPdf(path)

    def export_as_html(self):
        path = QtWidgets.QFileDialog.getSaveFileName(
            self, "Save to HTML...", filter="HTML File(*.html)"
        )[0]
        if path:
            self.converter.outputHtml(path)

    def export_as_docx(self):
        path = QtWidgets.QFileDialog.getSaveFileName(
            self, "Save to Word...", filter="Word File(*.docx)"
        )[0]
        if path:
            self.converter.convertToDocx(path)

    def export_as_wsd(self):
        path = QtWidgets.QFileDialog.getSaveFileName(
            self, "Save to WSD...", filter="WSD File(*.wsd)"
        )[0]
        if path:
            self.converter.convertToWSD(path)

    def open_file(self):
        name = QtWidgets.QFileDialog.getOpenFileName(
            self,
            QtCore.QCoreApplication.translate("MainWindow", "Select file..."),
            filter=(
                f"EduEditer {QtCore.QCoreApplication.translate('MainWindow', 'Files')} (*.wsd);;"
                f"Word Documents (*.docx);;"
                f"PDF (*.pdf);;"
                f"HTML {QtCore.QCoreApplication.translate('MainWindow', 'Files')} (*.html;*.htm);;"
                f"{QtCore.QCoreApplication.translate('MainWindow', 'All Files')} (*.*)"
            ),
        )[0]
        if not name:
            return

        ext = os.path.splitext(name)[1].lower()

        if ext == ".docx":
            self._open_docx(name)
        elif ext == ".pdf":
            self._open_pdf(name)
        elif ext == ".html" or ext == ".htm":
            self._open_html(name)
        else:
            self._open_wsd(name)

    def _open_html(self, path: str):
        with open(path, "r+", encoding="utf-8") as f:
            data = f.read()
        self.webEngineView_preview.setHtml(data)
        self.converter.setHTML(data)

    def _open_wsd(self, path: str):
        with open(path, "rb") as f:
            data = f.read()

        doc = parser.parse_wsd(data)

        if not doc.raw_text:
            self.webEngineView_preview.setHtml("<p><i>No content parsed.</i></p>")
            return

        # 生成带字体样式的 HTML
        html = self._build_html(doc)
        self.webEngineView_preview.setHtml(html)
        self.converter.setHTML(html)

    def _open_docx(self, path: str):
        """把 .docx 转成 HTML 并预览/存储到 converter."""
        import mammoth

        with open(path, "rb") as f:
            result = mammoth.convert_to_html(f)

        html = result.value  # mammoth 输出的 HTML 片段
        # 包装成完整页面 (converter/预览用)
        full_html = (
            "<html><head>"
            '<meta charset="utf-8">'
            "<style>body{font-family:sans-serif;font-size:12pt;}</style>"
            "</head><body>" + html + "</body></html>"
        )
        self.webEngineView_preview.setHtml(full_html)
        self.converter.setHTML(full_html)

    def _open_pdf(self, path: str):
        """把 .pdf 转成 HTML 并预览/存储到 converter."""
        import pymupdf  # PyMuPDF

        doc = pymupdf.open(path)
        body_parts = []

        for page in doc:
            blocks = page.get_text("dict")["blocks"]
            for block in blocks:
                if block["type"] != 0:  # 只处理文本块
                    continue
                lines_html = []
                for line in block["lines"]:
                    spans_html = []
                    for span in line["spans"]:
                        text = span["text"]
                        if not text.strip():
                            continue
                        # 转义 HTML 特殊字符
                        text = (
                            text.replace("&", "&amp;")
                            .replace("<", "&lt;")
                            .replace(">", "&gt;")
                        )
                        font_size = span["size"]
                        font_name = span["font"]
                        color_int = span["color"]
                        # PyMuPDF 颜色是 0xRRGGBB 整数
                        r = (color_int >> 16) & 0xFF
                        g = (color_int >> 8) & 0xFF
                        b = color_int & 0xFF
                        color_hex = f"#{r:02X}{g:02X}{b:02X}"

                        style = f"font-size:{font_size:.1f}pt;"
                        # 检测中文字体（简化：用 font 名判断）
                        if any(
                            cn in font_name
                            for cn in ["Song", "Hei", "Kai", "Fang", "YaHei", "Ming"]
                        ):
                            style += f"font-family:'{font_name}';"
                        elif font_name not in ("Arial", "Helvetica", "Times"):
                            style += f"font-family:'{font_name}';"
                        # 检测粗体（通过字体名或 flags）
                        if "Bold" in font_name or span.get("flags", 0) & 2**4:
                            style += "font-weight:bold;"
                        # 检测斜体
                        if (
                            "Italic" in font_name
                            or "Oblique" in font_name
                            or span.get("flags", 0) & 2**1
                        ):
                            style += "font-style:italic;"
                        # 颜色（非黑色时才加）
                        if color_hex != "#000000":
                            style += f"color:{color_hex};"

                        spans_html.append(f'<span style="{style}">{text}</span>')
                    if spans_html:
                        lines_html.append("".join(spans_html))
                if lines_html:
                    body_parts.append("<br>".join(lines_html))

        doc.close()

        body = "\n".join(f"<p>{line}</p>" for line in body_parts)
        full_html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  body {{ margin: 24px; font-family: sans-serif; }}
  p {{ margin: 4px 0; }}
</style>
</head>
<body>
{body}
</body>
</html>"""

        self.webEngineView_preview.setHtml(full_html)
        self.converter.setHTML(full_html)

    def _build_html(self, doc: parser.WsdDocument) -> str:
        """构建完整的 HTML 页面, 只显示带字体/颜色的格式化文本和图片预览"""

        def _esc(s):
            return (
                str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            )

        # 生成每个 span
        def run_html(run):
            fname = run.font.cn_name if run.font else "宋体"
            style = f"font-family:'{fname}';"
            base_pt = run.font_size_pt if run.font_size_pt else 10.5
            # 用编辑器一致的原始字号 pt (之前 *1.7 导致预览比编辑器大 1.7 倍)
            style += f"font-size:{base_pt:.2f}pt;"
            if run.color:
                style += f"color:{run.color};"
            if run.bgcolor:
                style += f"background-color:{run.bgcolor};"
            # text-decoration 是单一属性, 删除线和下划线须合并, 否则后者覆盖前者
            deco_parts = []
            if run.strikethrough:
                deco_parts.append("line-through")
            if run.underline:
                deco_parts.append("underline")
            if deco_parts:
                style += f"text-decoration:{' '.join(deco_parts)};"
                if run.underline and run.underline_color:
                    style += f"text-decoration-color:{run.underline_color};"
            if run.bold:
                style += "font-weight:bold;"
            if run.italic:
                style += "font-style:italic;"
            escaped = (
                run.text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            )
            return f'<span style="{style}">{escaped}</span>'

        def img_html(img):
            b64 = base64.b64encode(img.data).decode("ascii")
            mime = f"image/{img.data_format.lower()}"
            if img.actual_width and img.actual_height:
                w = img.width or img.actual_width
                h = max(1, round(w * img.actual_height / img.actual_width))
            else:
                w, h = img.width, img.height
            return (
                f'<img src="data:{mime};base64,{b64}" '
                f'alt="图片{img.index}" style="width:{w}px;height:{h}px;">'
            )

        # 按段落分组: 每段一个 <p> 换行, 图片插入对应段落
        # 表格单元格 run 不单独显示 (in_table), 由 <table> 渲染
        by_para = {}
        table_para = {}  # id(table) -> 段落号 (表格渲染位置)
        for run in doc.text_runs:
            if run.in_table:
                continue
            by_para.setdefault(run.paragraph, []).append(("text", run))
        for img in doc.images:
            by_para.setdefault(img.paragraph, []).append(("image", img))
        # 表格渲染位置 = 第一个单元格所在段落
        for tbl in doc.tables:
            if tbl.cell_offsets:
                first_off = tbl.cell_offsets[0]
                for run in doc.text_runs:
                    if run.offset == first_off and run.in_table:
                        table_para[id(tbl)] = run.paragraph
                        break
            if id(tbl) not in table_para:
                table_para[id(tbl)] = 0
        # 表格的段落也加入 (即使没有普通文本)
        for para in table_para.values():
            by_para.setdefault(para, [])

        def table_html(tbl):
            rows = []
            for r in range(tbl.row):
                tds = []
                for c in range(tbl.col):
                    run = None
                    if r < len(tbl.cell_runs) and c < len(tbl.cell_runs[r]):
                        run = tbl.cell_runs[r][c]
                    content = run_html(run) if run else _esc(tbl.cells[r][c])
                    tds.append(f"<td>{content}</td>")
                rows.append(f"<tr>{''.join(tds)}</tr>")
            return (
                '<table class="tbl" style="border-collapse:collapse;'
                'margin:10px 0;">'
                f'<tbody>{"".join(rows)}</tbody></table>'
            )

        # 先收集每个段落的内容、列表类型和对齐
        para_info = []  # [(para, list_type, align, parts_html)]
        for para in sorted(by_para.keys()):
            # 该段落中的表格
            for tbl in doc.tables:
                if table_para.get(id(tbl)) == para:
                    para_info.append((para, None, None, table_html(tbl)))
            parts = []
            para_list_type = None
            para_align = None
            for kind, item in by_para[para]:
                if kind == "text":
                    if item.list_type:
                        para_list_type = item.list_type
                    if item.align:
                        para_align = item.align
                parts.append(img_html(item) if kind == "image" else run_html(item))
            if parts:
                para_info.append((para, para_list_type, para_align, "".join(parts)))

        # 按段落顺序渲染，连续同类型列表项合并为 <ul>/<ol> (单项目也渲染为列表)
        paras = []
        i = 0
        while i < len(para_info):
            para, lt, align, content = para_info[i]
            align_style = f' style="text-align:{align};"' if align else ""
            if lt in ("ul", "ol"):
                # 收集连续同类型列表项
                items = [content]
                j = i + 1
                while j < len(para_info) and para_info[j][1] == lt:
                    items.append(para_info[j][3])
                    j += 1
                tag = "ol" if lt == "ol" else "ul"
                lis = "".join(f"<li>{it}</li>" for it in items)
                paras.append(f"<{tag}>{lis}</{tag}>")
                i = j
            else:
                p_style = "margin:6px 0;"
                if align:
                    p_style += f"text-align:{align};"
                paras.append(f'<p style="{p_style}">{content}</p>')
                i += 1

        body = "\n".join(paras) if paras else doc.raw_text

        return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  body {{ margin: 24px; }}
  .preview {{ font-size: 18pt; }}
  img {{ vertical-align: middle; }}
  table.tbl td {{ border: 1px solid #666; padding: 6px 14px; text-align: center; }}
</style>
</head>
<body>
  <div class="preview">{body}</div>
</body>
</html>"""


if __name__ == "__main__":
    qa = QtWidgets.QApplication(list())
    mw = MainWindow()
    mw.show()
    qa.exec()
