import io
import zipfile


def _docx_bytes(text: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("word/document.xml",
                   f'<w:document><w:body><w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:body></w:document>')
    return buf.getvalue()


def test_parse_docx_extracts_text(client, ht):
    up = client.post("/api/uploads", headers=ht,
                     files={"file": ("parse.docx", _docx_bytes("第一章 测试内容"), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")})
    assert up.status_code == 200, up.text
    r = client.post("/api/admin/parse-doc", headers=ht, json={"url": up.json()["url"]})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["chars"] > 0 and "测试内容" in d["text"]


def test_parse_rejects_external_url(client, ht):
    r = client.post("/api/admin/parse-doc", headers=ht, json={"url": "http://example.com/a.docx"})
    assert r.status_code == 400
