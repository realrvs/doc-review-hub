"""
Тесты для обратного импорта комментариев из DOCX в Markdown.

Покрытие:
- TC-006: Импорт «живых» комментариев Word
- TC-007: Идемпотентность импорта
"""

import os
import tempfile
import zipfile
from pathlib import Path

import pytest


# Путь к скрипту импорта
IMPORT_SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "import_comments.py"


def create_docx_with_comments(output_path: Path, comments: list[dict]) -> None:
    """
    Создаёт DOCX с заданными комментариями в word/comments.xml.

    Args:
        output_path: куда сохранить DOCX
        comments: список dict с полями author, date, text
    """
    comments_xml = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:comments xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
'''
    for c in comments:
        comments_xml += f'''  <w:comment w:id="{c.get('id', '0')}" w:author="{c['author']}" w:date="{c['date']}">
    <w:p>
      <w:r>
        <w:t>{c['text']}</w:t>
      </w:r>
    </w:p>
  </w:comment>
'''
    comments_xml += '</w:comments>'

    # Создаём минимальный DOCX (ZIP с comments.xml)
    with zipfile.ZipFile(output_path, 'w') as zf:
        zf.writestr('word/comments.xml', comments_xml)
        # Минимальный document.xml
        zf.writestr('word/document.xml', '''<?xml version="1.0" encoding="UTF-8"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:body><w:p><w:r><w:t>Test document</w:t></w:r></w:p></w:body>
</w:document>''')


class TestImportComments:
    """TC-006, TC-007"""

    def test_import_adds_comment_blocks(self, tmp_path: Path) -> None:
        """TC-006: импорт из DOCX с 2 комментариями добавляет 2 блока [!COMMENT]"""
        docx = tmp_path / "with_comments.docx"
        create_docx_with_comments(docx, [
            {'id': '0', 'author': 'Иванов И.И.', 'date': '2024-06-10',
             'text': 'Предлагаю изменить формулировку.'},
            {'id': '1', 'author': 'Петрова А.С.', 'date': '2024-06-11',
             'text': 'Согласен с предыдущим комментарием.'},
        ])

        md = tmp_path / "test.md"
        md.write_text("# Title\n\nText before.\n\nText after.\n",
                      encoding='utf-8')

        # Запускаем импорт
        env = os.environ.copy()
        env['PYTHONUTF8'] = '1'
        result = __import__('subprocess').run(
            ['python', str(IMPORT_SCRIPT), '--docx', str(docx), '--md', str(md)],
            capture_output=True, text=True, encoding='utf-8', env=env
        )

        assert result.returncode == 0, f"Import error: {result.stderr}"

        # Проверяем результат
        content = md.read_text(encoding='utf-8')
        assert '[!COMMENT]' in content
        assert 'Иванов И.И.' in content
        assert 'Петрова А.С.' in content
        assert 'Предлагаю изменить формулировку' in content
        assert 'Согласен с предыдущим' in content

        # Считаем количество блоков
        comment_count = content.count('[!COMMENT]')
        assert comment_count == 2

    def test_import_skips_duplicates(self, tmp_path: Path) -> None:
        """TC-007: повторный импорт пропускает уже импортированные комментарии"""
        docx = tmp_path / "with_comments.docx"
        create_docx_with_comments(docx, [
            {'id': '0', 'author': 'Иванов И.И.', 'date': '2024-06-10',
             'text': 'Предлагаю изменить формулировку.'},
            {'id': '1', 'author': 'Петрова А.С.', 'date': '2024-06-11',
             'text': 'Согласен с предыдущим.'},
        ])

        md = tmp_path / "test.md"
        md.write_text("# Title\n\nText.\n", encoding='utf-8')

        # Первый импорт
        env = os.environ.copy()
        env['PYTHONUTF8'] = '1'
        result1 = __import__('subprocess').run(
            ['python', str(IMPORT_SCRIPT), '--docx', str(docx), '--md', str(md)],
            capture_output=True, text=True, encoding='utf-8', env=env
        )
        assert result1.returncode == 0

        first_content = md.read_text(encoding='utf-8')
        assert first_content.count('[!COMMENT]') == 2

        # Второй импорт (должен пропустить дубликаты)
        result2 = __import__('subprocess').run(
            ['python', str(IMPORT_SCRIPT), '--docx', str(docx), '--md', str(md)],
            capture_output=True, text=True, encoding='utf-8', env=env
        )
        assert result2.returncode == 0

        second_content = md.read_text(encoding='utf-8')
        assert second_content == first_content, "Duplicate comments were added"
        assert second_content.count('[!COMMENT]') == 2

    def test_import_dry_run(self, tmp_path: Path) -> None:
        """Импорт в dry-run режиме не меняет файл"""
        docx = tmp_path / "with_comments.docx"
        create_docx_with_comments(docx, [
            {'id': '0', 'author': 'Иванов', 'date': '2024-06-10',
             'text': 'Test comment.'},
        ])

        md = tmp_path / "test.md"
        original_content = "# Title\n\nText.\n"
        md.write_text(original_content, encoding='utf-8')

        env = os.environ.copy()
        env['PYTHONUTF8'] = '1'
        result = __import__('subprocess').run(
            [
                'python', str(IMPORT_SCRIPT),
                '--docx', str(docx), '--md', str(md),
                '--dry-run',
            ],
            capture_output=True, text=True, encoding='utf-8', env=env
        )

        assert result.returncode == 0
        assert '[dry-run]' in result.stdout

        # Файл не должен измениться
        assert md.read_text(encoding='utf-8') == original_content

    def test_import_missing_docx(self, tmp_path: Path) -> None:
        """Импорт с несуществующим DOCX возвращает ошибку"""
        md = tmp_path / "test.md"
        md.write_text("# Title\n\nText.\n", encoding='utf-8')

        env = os.environ.copy()
        env['PYTHONUTF8'] = '1'
        result = __import__('subprocess').run(
            ['python', str(IMPORT_SCRIPT),
             '--docx', str(tmp_path / "nonexistent.docx"),
             '--md', str(md)],
            capture_output=True, text=True, encoding='utf-8', env=env
        )

        assert result.returncode != 0
        assert 'not found' in result.stderr.lower()

    def test_import_missing_comments_xml(self, tmp_path: Path) -> None:
        """Импорт DOCX без comments.xml возвращает ошибку"""
        # Создаём DOCX без comments.xml
        docx = tmp_path / "empty.docx"
        with zipfile.ZipFile(docx, 'w') as zf:
            zf.writestr('word/document.xml', '<w:document></w:document>')

        md = tmp_path / "test.md"
        md.write_text("# Title\n\nText.\n", encoding='utf-8')

        env = os.environ.copy()
        env['PYTHONUTF8'] = '1'
        result = __import__('subprocess').run(
            ['python', str(IMPORT_SCRIPT),
             '--docx', str(docx), '--md', str(md)],
            capture_output=True, text=True, encoding='utf-8', env=env
        )

        assert result.returncode != 0
        assert 'comments.xml' in result.stderr.lower() or 'no' in result.stderr.lower()
