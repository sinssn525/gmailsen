from docx import Document


def load_template(docx_path: str) -> str:
    """读取 Word 文档，返回纯文本内容。"""
    doc = Document(docx_path)
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    return "\n".join(paragraphs)


def render_template(template: str, contact: dict) -> str:
    """替换模板中的占位符。支持 %NAME%、%COMPANY%、%COUNTRY%。"""
    result = template
    result = result.replace("%NAME%", contact.get("name", ""))
    result = result.replace("%COMPANY%", contact.get("company", ""))
    result = result.replace("%COUNTRY%", contact.get("country", ""))
    return result
