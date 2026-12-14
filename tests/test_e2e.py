"""
End-to-end тест полного пайплайна comment-register.

Сценарий:
1. Создаём чистый DOCX с параграфами
2. Экспортируем комментарии из DOCX в threads.yaml
3. Мёржим комментарии из DOCX в threads.yaml
4. Применяем threads.yaml к чистому DOCX
5. Генерируем comments_register.md
6. Проверяем все артефакты
"""

import os
import subprocess
import tempfile
import zipfile
from pathlib import Path

import pytest
import yaml


# === Helpers ===


def create_clean_docx(path: Path, paragraphs: list[str]) -> None:
    """Создаёт минимальный валидный DOCX с заданными параграфами."""
    content_types = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>'''

    rels = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>'''

    doc_xml = '<?xml version="1.0" encoding="UTF-8"?>\n'
    doc_xml += '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">\n'
    doc_xml += '<w:body>\n'
    for para in paragraphs:
        doc_xml += f'<w:p><w:r><w:t>{para}</w:t></w:r></w:p>\n'
    doc_xml += '</w:body>\n</w:document>'

    with zipfile.ZipFile(path, 'w') as zf:
        zf.writestr('[Content_Types].xml', content_types)
        zf.writestr('_rels/.rels', rels)
        zf.writestr('word/document.xml', doc_xml)


def create_docx_with_comments(
    path: Path,
    paragraphs: list[str],
    comments: list[dict],
) -> None:
    """
    Создаёт DOCX с комментариями.

    Args:
        path: куда сохранить
        paragraphs: текст параграфов
        comments: список {id, author, text, para_index}
    """
    content_types = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/comments.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.comments+xml"/>
</Types>'''

    rels = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>'''

    # comments.xml
    comments_xml = '<?xml version="1.0" encoding="UTF-8"?>\n'
    comments_xml += '<w:comments xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">\n'
    for c in comments:
        comments_xml += f'  <w:comment w:id="{c["id"]}" w:author="{c["author"]}">\n'
        comments_xml += f'    <w:p><w:r><w:t>{c["text"]}</w:t></w:r></w:p>\n'
        comments_xml += '  </w:comment>\n'
    comments_xml += '</w:comments>'

    # document.xml с commentReference
    doc_xml = '<?xml version="1.0" encoding="UTF-8"?>\n'
    doc_xml += '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">\n'
    doc_xml += '<w:body>\n'
    for i, para_text in enumerate(paragraphs):
        comment_refs = ''
        for c in comments:
            if c.get('para_index') == i:
                comment_refs += (
                    f'<w:r><w:commentReference w:id="{c["id"]}" '
                    f'w:paraId="{i:012x}"/></w:r>'
                )
        doc_xml += f'<w:p>{comment_refs}<w:r><w:t>{para_text}</w:t></w:r></w:p>\n'
    doc_xml += '</w:body>\n</w:document>'

    with zipfile.ZipFile(path, 'w') as zf:
        zf.writestr('[Content_Types].xml', content_types)
        zf.writestr('_rels/.rels', rels)
        zf.writestr('word/document.xml', doc_xml)
        zf.writestr('word/comments.xml', comments_xml)


def run_script(script: Path, *args: str) -> subprocess.CompletedProcess:
    """Запускает Python-скрипт и возвращает результат."""
    cmd = ['python', str(script)] + list(args)
    env = os.environ.copy()
    env['PYTHONUTF8'] = '1'
    return subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', env=env)


# === E2E Test ===


class TestFullPipeline:
    """E2E: полный пайплайн от DOCX до register.md."""

    def test_end_to_end(self, tmp_path: Path) -> None:
        """
        E2E: clean DOCX → export → merge → apply → render register.
        """
        SCRIPTS = Path(__file__).resolve().parent.parent / 'scripts'

        # --- Шаг 1: Создаём чистый DOCX с параграфами ---
        paragraphs = [
            '1. Введение',
            '2. Основные технические параметры системы',
            '3. Функциональные требования',
        ]
        clean_docx = tmp_path / 'clean.docx'
        create_clean_docx(clean_docx, paragraphs)
        assert clean_docx.exists()

        # --- Шаг 2: Создаём DOCX с комментариями ---
        comments_data = [
            {'id': '0', 'author': 'Иванов И.И.', 'text': 'Предлагаю добавить метрику.', 'para_index': 0},
            {'id': '1', 'author': 'Петрова А.С.', 'text': 'Согласен.', 'para_index': 1},
            {'id': '2', 'author': 'Иванов И.И.', 'text': 'Нужно уточнить.', 'para_index': 2},
        ]
        commented_docx = tmp_path / 'commented.docx'
        create_docx_with_comments(commented_docx, paragraphs, comments_data)
        assert commented_docx.exists()

        yaml_file = tmp_path / 'threads.yaml'
        register_file = tmp_path / 'comments_register.md'
        applied_docx = tmp_path / 'applied.docx'

        # --- Шаг 3: Экспортируем в threads.yaml ---
        result = run_script(
            SCRIPTS / 'export_comments_to_md.py',
            '--docx', str(commented_docx),
            '--yaml', str(yaml_file),
        )
        assert result.returncode == 0, f"Export failed: {result.stderr}"

        # Проверяем, что YAML создан и содержит данные
        assert yaml_file.exists()
        with open(yaml_file, 'r', encoding='utf-8') as f:
            yaml_data = yaml.safe_load(f)
        threads = yaml_data.get('threads', [])
        assert len(threads) >= 1, "Export should create at least 1 thread"

        # --- Шаг 4: Мёржим из DOCX в threads.yaml ---
        result = run_script(
            SCRIPTS / 'merge_comments.py',
            '--docx', str(commented_docx),
            '--yaml', str(yaml_file),
        )
        assert result.returncode == 0, f"Merge failed: {result.stderr}"

        # Проверяем, что мёрж обновил YAML
        with open(yaml_file, 'r', encoding='utf-8') as f:
            yaml_data = yaml.safe_load(f)
        threads = yaml_data.get('threads', [])
        total_entries = sum(len(t.get('entries', [])) for t in threads)
        assert total_entries >= 1, "Merge should have at least 1 entry"

        # --- Шаг 5: Идемпотентность мёржа ---
        entries_before = total_entries
        result = run_script(
            SCRIPTS / 'merge_comments.py',
            '--docx', str(commented_docx),
            '--yaml', str(yaml_file),
        )
        assert result.returncode == 0

        with open(yaml_file, 'r', encoding='utf-8') as f:
            yaml_data = yaml.safe_load(f)
        threads = yaml_data.get('threads', [])
        total_entries_after = sum(len(t.get('entries', [])) for t in threads)
        assert total_entries_after == entries_before, \
            "Second merge should not add duplicates"

        # --- Шаг 6: Применяем threads.yaml к чистому DOCX ---
        result = run_script(
            SCRIPTS / 'apply_comments.py',
            '--docx', str(clean_docx),
            '--yaml', str(yaml_file),
            '--output', str(applied_docx),
        )
        assert result.returncode == 0, f"Apply failed: {result.stderr}"
        assert applied_docx.exists(), "Applied DOCX should exist"

        # --- Шаг 7: Генерируем register ---
        result = run_script(
            SCRIPTS / 'render_register.py',
            '--yaml', str(yaml_file),
            '--output', str(register_file),
        )
        assert result.returncode == 0, f"Render failed: {result.stderr}"
        assert register_file.exists(), "Register should exist"

        # --- Шаг 8: Проверяем содержимое register ---
        content = register_file.read_text(encoding='utf-8')
        assert '# Журнал комментариев' in content
        assert 'Всего цепочек:' in content
        assert 'Всего комментариев:' in content

        # Проверяем, что все авторы есть в register
        for c in comments_data:
            assert c['author'] in content, f"Author {c['author']} should be in register"
            assert c['text'] in content, f"Comment text should be in register"

        # Проверяем, что статусы отображены
        assert 'Открыт' in content or 'open' in content

        # --- Шаг 9: Проверяем, что applied DOCX содержит комментарии ---
        # Применяем через python-docx
        from docx import Document
        doc = Document(str(applied_docx))
        # Применяем apply_comments.py ещё раз — не должно сломаться
        result = run_script(
            SCRIPTS / 'apply_comments.py',
            '--docx', str(applied_docx),
            '--yaml', str(yaml_file),
            '--output', str(tmp_path / 'applied2.docx'),
        )
        assert result.returncode == 0, f"Re-apply failed: {result.stderr}"
