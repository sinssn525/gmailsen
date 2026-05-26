from docx import Document


def load_template(docx_path: str) -> str:
    """读取 Word 文档，返回纯文本内容（同时读取段落和表格）。保留空行。"""
    doc = Document(docx_path)
    paragraphs = [p.text for p in doc.paragraphs]

    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    paragraphs.append(p.text)

    return "\n".join(paragraphs)


def render_template(template: str, contact: dict) -> str:
    """替换模板中的占位符。支持 %NAME%、%COMPANY%、%COUNTRY%。"""
    result = template
    result = result.replace("%NAME%", contact.get("name", ""))
    result = result.replace("%COMPANY%", contact.get("company", ""))
    result = result.replace("%COUNTRY%", contact.get("country", ""))
    return result
