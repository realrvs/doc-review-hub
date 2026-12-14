"""
Тесты для сборки review/final DOCX.

Покрытие:
- TC-001: Разметка комментария распознаётся
- TC-002: Обычная цитата не считается комментарием
- TC-003: Review-DOCX содержит все комментарии
- TC-004: Final-DOCX не содержит комментариев
- TC-005: Final-DOCX сохраняет остальной текст
- TC-008: Идемпотентность сборки
"""

import hashlib
import os
import subprocess
import tempfile
from pathlib import Path

import pytest


# Путь к Lua-фильтру
LUA_FILTER = Path(__file__).resolve().parent.parent / \
    "openspec" / "changes" / "conversations" / "ci" / "strip-comments.lua"


# --- TC-001: Разметка комментария распознаётся ---

class TestCommentMarkup:
    """TC-001, TC-002"""

    def test_comment_block_recognized(self, tmp_path: Path) -> None:
        """TC-001: блок [!COMMENT] распознаётся как комментарий"""
        md_content = (
            "# Title\n\n"
            "Some text.\n\n"
            "> [!COMMENT] Иванов, 2024-06-10\n"
            "> Comment text.\n"
            ">\n"
            "> Статус: открыт\n\n"
            "More text.\n"
        )
        md_file = tmp_path / "test.md"
        md_file.write_text(md_content, encoding='utf-8')

        # Запускаем Lua-фильтр
        result = subprocess.run(
            ['pandoc', str(md_file), '--lua-filter', str(LUA_FILTER), '-t', 'json'],
            capture_output=True, text=True, encoding='utf-8'
        )

        assert result.returncode == 0, f"Pandoc error: {result.stderr}"

        import json
        doc = json.loads(result.stdout)

        # После фильтрации BlockQuote с [!COMMENT] должен быть удалён
        block_types = [b.get('t', '') for b in doc.get('blocks', [])]
        assert 'BlockQuote' not in block_types

    def test_regular_quote_not_comment(self, tmp_path: Path) -> None:
        """TC-002: обычная цитата без [!COMMENT] сохраняется"""
        md_content = (
            "# Title\n\n"
            "> This is a regular quote without marker.\n\n"
            "More text.\n"
        )
        md_file = tmp_path / "test.md"
        md_file.write_text(md_content, encoding='utf-8')

        env = os.environ.copy()
        env['PYTHONUTF8'] = '1'
        result = subprocess.run(
            ['pandoc', str(md_file), '--lua-filter', str(LUA_FILTER), '-t', 'json'],
            capture_output=True, text=True, encoding='utf-8', env=env
        )

        assert result.returncode == 0, f"Pandoc error: {result.stderr}"

        import json
        doc = json.loads(result.stdout)

        # Regular BlockQuote должен остаться
        block_types = [b.get('t', '') for b in doc.get('blocks', [])]
        assert 'BlockQuote' in block_types


# --- TC-003: Review-DOCX содержит все комментарии ---

class TestReviewBuild:
    """TC-003"""

    def test_review_contains_all_comments(self, tmp_path: Path) -> None:
        """TC-003: review-DOCX содержит все N блоков [!COMMENT]"""
        md_content = (
            "# Title\n\n"
            "Text before.\n\n"
            "> [!COMMENT] Author1, 2024-06-10\n"
            "> Comment 1.\n"
            ">\n"
            "> Статус: открыт\n\n"
            "> [!COMMENT] Author2, 2024-06-11\n"
            "> Comment 2.\n"
            ">\n"
            "> Статус: решён\n\n"
            "> [!COMMENT] Author3, 2024-06-12\n"
            "> Comment 3.\n"
            ">\n"
            "> Статус: открыт\n\n"
            "Text after.\n"
        )
        md_file = tmp_path / "test.md"
        md_file.write_text(md_content, encoding='utf-8')

        env = os.environ.copy()
        env['PYTHONUTF8'] = '1'
        output = tmp_path / "review.docx"
        result = subprocess.run(
            ['pandoc', str(md_file), '-o', str(output), '--standalone'],
            capture_output=True, text=True, encoding='utf-8', env=env
        )

        assert result.returncode == 0, f"Pandoc error: {result.stderr}"
        assert output.exists()

        # Проверяем, что DOCX содержит текст комментариев
        from docx import Document
        doc = Document(str(output))
        all_text = ' '.join(p.text for p in doc.paragraphs)

        assert 'Comment 1' in all_text
        assert 'Comment 2' in all_text
        assert 'Comment 3' in all_text


# --- TC-004, TC-005: Final-DOCX без комментариев ---

class TestFinalBuild:
    """TC-004, TC-005"""

    def test_final_has_no_comments(self, tmp_path: Path) -> None:
        """TC-004: final-DOCX не содержит блоков [!COMMENT]"""
        md_content = (
            "# Title\n\n"
            "Text before.\n\n"
            "> [!COMMENT] Author, 2024-06-10\n"
            "> Comment text.\n"
            ">\n"
            "> Статус: открыт\n\n"
            "Text after.\n"
        )
        md_file = tmp_path / "test.md"
        md_file.write_text(md_content, encoding='utf-8')

        env = os.environ.copy()
        env['PYTHONUTF8'] = '1'
        output = tmp_path / "final.docx"
        result = subprocess.run(
            [
                'pandoc', str(md_file),
                '--lua-filter', str(LUA_FILTER),
                '-o', str(output), '--standalone',
            ],
            capture_output=True, text=True, encoding='utf-8', env=env
        )

        assert result.returncode == 0, f"Pandoc error: {result.stderr}"
        assert output.exists()

        from docx import Document
        doc = Document(str(output))
        all_text = ' '.join(p.text for p in doc.paragraphs)

        assert 'Comment text' not in all_text
        assert '[!COMMENT]' not in all_text

    def test_final_preserves_content(self, tmp_path: Path) -> None:
        """TC-005: final-DOCX сохраняет 100% некомментарийного контента"""
        md_content = (
            "# Main Title\n\n"
            "Paragraph one.\n\n"
            "> [!COMMENT] Author, 2024-06-10\n"
            "> Comment.\n"
            ">\n"
            "> Статус: открыт\n\n"
            "## Section 2\n\n"
            "Paragraph two with **bold** and *italic*.\n\n"
            "![Image](image.png)\n"
            "Paragraph three.\n"
        )
        md_file = tmp_path / "test.md"
        md_file.write_text(md_content, encoding='utf-8')

        # Review-сборка
        env = os.environ.copy()
        env['PYTHONUTF8'] = '1'
        review = tmp_path / "review.docx"
        subprocess.run(
            ['pandoc', str(md_file), '-o', str(review), '--standalone'],
            capture_output=True, text=True, encoding='utf-8', env=env
        )

        # Final-сборка
        final = tmp_path / "final.docx"
        subprocess.run(
            [
                'pandoc', str(md_file),
                '--lua-filter', str(LUA_FILTER),
                '-o', str(final), '--standalone',
            ],
            capture_output=True, text=True, encoding='utf-8', env=env
        )

        from docx import Document
        review_doc = Document(str(review))
        final_doc = Document(str(final))

        review_text = ' '.join(p.text for p in review_doc.paragraphs)
        final_text = ' '.join(p.text for p in final_doc.paragraphs)

        # Основной текст должен сохраниться
        assert 'Main Title' in final_text
        assert 'Paragraph one' in final_text
        assert 'Section 2' in final_text
        assert 'Paragraph two' in final_text
        assert 'Paragraph three' in final_text

        # Комментарий должен быть удалён
        assert 'Comment' not in final_text


# --- TC-008: Идемпотентность сборки ---

class TestBuildIdempotency:
    """TC-008"""

    def test_idempotent_build(self, tmp_path: Path) -> None:
        """TC-008: повторная сборка даёт идентичный результат"""
        md_content = (
            "# Title\n\n"
            "Text.\n\n"
            "> [!COMMENT] Author, 2024-06-10\n"
            "> Comment.\n"
            ">\n"
            "> Статус: открыт\n\n"
            "End.\n"
        )
        md_file = tmp_path / "test.md"
        md_file.write_text(md_content, encoding='utf-8')

        env = os.environ.copy()
        env['PYTHONUTF8'] = '1'
        # Первая сборка
        out1 = tmp_path / "final1.docx"
        subprocess.run(
            [
                'pandoc', str(md_file),
                '--lua-filter', str(LUA_FILTER),
                '-o', str(out1), '--standalone',
            ],
            capture_output=True, text=True, encoding='utf-8', env=env
        )

        # Вторая сборка
        out2 = tmp_path / "final2.docx"
        subprocess.run(
            [
                'pandoc', str(md_file),
                '--lua-filter', str(LUA_FILTER),
                '-o', str(out2), '--standalone',
            ],
            capture_output=True, text=True, encoding='utf-8', env=env
        )

        # Вторая сборка
        out2 = tmp_path / "final2.docx"
        subprocess.run(
            [
                'pandoc', str(md_file),
                '--lua-filter', str(LUA_FILTER),
                '-o', str(out2), '--standalone',
            ],
            capture_output=True, text=True
        )

        # Сравниваем хеши (без учёта timestamp-файлов)
        def docx_hash(path: Path) -> str:
            import zipfile
            # Файлы, которые содержат timestamps/metadata и должны быть пропущены
            skip_prefixes = (
                'word/core.xml',
                'docProps/',  # app.xml, thumbnail.xml и др.
                '_rels/',
                '[Content_Types].xml',
            )
            h = hashlib.sha256()
            with zipfile.ZipFile(path, 'r') as zf:
                for name in sorted(zf.namelist()):
                    if any(name.startswith(p) for p in skip_prefixes):
                        continue
                    h.update(zf.read(name))
            return h.hexdigest()

        hash1 = docx_hash(out1)
        hash2 = docx_hash(out2)

        assert hash1 == hash2, "Builds are not idempotent"
