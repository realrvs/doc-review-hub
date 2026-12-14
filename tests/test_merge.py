"""
Тесты для мёржа комментариев из DOCX в threads.yaml.

Покрытие:
- TC-013: Мёрж по w:id — обновление существующего
- TC-014: Мёрж по w:id — новый комментарий
- TC-015: Мёрж — orphaned thread
- TC-016: Идемпотентный мёрж
"""

import os
import tempfile
import zipfile
from pathlib import Path

import pytest
import yaml


MERGE_SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "merge_comments.py"


def create_docx_with_comments(output_path: Path, comments: list, anchors: list) -> None:
    """
    Создаёт DOCX с заданными комментариями и привязками.
    
    Args:
        output_path: куда сохранить DOCX
        comments: список dict с полями id, author, text
        anchors: список anchor-текстов для параграфов
    """
    comments_xml = '<?xml version="1.0" encoding="UTF-8"?>\n<w:comments xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">\n'
    for c in comments:
        comments_xml += f'''  <w:comment w:id="{c['id']}" w:author="{c['author']}">
    <w:p>
      <w:r>
        <w:t>{c['text']}</w:t>
      </w:r>
    </w:p>
  </w:comment>
'''
    comments_xml += '</w:comments>'
    
    # Content types для валидного DOCX
    content_types = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/comments.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.comments+xml"/>
</Types>'''
    
    # Создаём document.xml с параграфами и commentReference
    doc_xml = '<?xml version="1.0" encoding="UTF-8"?>\n<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">\n<w:body>\n'
    for i, anchor in enumerate(anchors):
        comment_refs = ''
        for c in comments:
            # Проверяем, привязан ли этот комментарий к этому параграфу
            if c.get('para_index') == i:
                comment_refs += f'''<w:r>
          <w:commentReference w:id="{c['id']}" w:paraId="{i:012x}" w:paraText="{anchor[:20]}"/>
        </w:r>'''
        doc_xml += f'''<w:p>{comment_refs}<w:r><w:t>{anchor}</w:t></w:r></w:p>\n'''
    doc_xml += '</w:body>\n</w:document>'
    
    with zipfile.ZipFile(output_path, 'w') as zf:
        zf.writestr('[Content_Types].xml', content_types)
        zf.writestr('word/comments.xml', comments_xml)
        zf.writestr('word/document.xml', doc_xml)


def create_threads_yaml(threads: list) -> Path:
    """Создаёт временный threads.yaml."""
    tmp = Path(tempfile.mkdtemp()) / 'threads.yaml'
    with open(tmp, 'w', encoding='utf-8') as f:
        yaml.dump({'threads': threads}, f, allow_unicode=True)
    return tmp


class TestMergeById:
    """TC-013: Мёрж по w:id — обновление существующего"""
    
    def test_update_existing_entry(self, tmp_path: Path) -> None:
        """TC-013: комментарий с существующим w:id обновляется"""
        # Исходный threads.yaml
        yaml_file = create_threads_yaml([{
            'id': 'TH-001',
            'anchor': 'Test anchor',
            'anchor_hash': 'sha256:abc',
            'status': 'open',
            'created': '2024-06-10T10:00:00Z',
            'source_ids': ['0'],
            'entries': [{
                'id': 'C-001',
                'source_id': '0',
                'author': 'Иванов',
                'timestamp': '2024-06-10T10:00:00Z',
                'text': 'Old text',
                'parent_id': None,
            }],
        }])
        
        # DOCX с тем же w:id=0, но новым текстом
        docx = tmp_path / 'test.docx'
        create_docx_with_comments(docx, [
            {'id': '0', 'author': 'Иванов', 'text': 'New text', 'para_index': 0},
        ], ['Test anchor'])
        
        # Запускаем мёрж
        env = os.environ.copy()
        env['PYTHONUTF8'] = '1'
        result = __import__('subprocess').run(
            ['python', str(MERGE_SCRIPT), '--docx', str(docx), '--yaml', str(yaml_file)],
            capture_output=True, text=True, encoding='utf-8', env=env
        )
        assert result.returncode == 0
        
        # Проверяем результат
        with open(yaml_file, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
        
        entry = data['threads'][0]['entries'][0]
        assert entry['text'] == 'New text', "Text should be updated"
        assert entry['source_id'] == '0'


class TestMergeNewComment:
    """TC-014: Мёрж по w:id — новый комментарий"""
    
    def test_add_new_entry_to_existing_thread(self, tmp_path: Path) -> None:
        """TC-014: новый w:id добавляется в существующий thread"""
        yaml_file = create_threads_yaml([{
            'id': 'TH-001',
            'anchor': 'Test anchor',
            'anchor_hash': 'sha256:abc',
            'status': 'open',
            'created': '2024-06-10T10:00:00Z',
            'source_ids': ['0'],
            'entries': [{
                'id': 'C-001',
                'source_id': '0',
                'author': 'Иванов',
                'timestamp': '2024-06-10T10:00:00Z',
                'text': 'First comment',
                'parent_id': None,
            }],
        }])
        
        docx = tmp_path / 'test.docx'
        create_docx_with_comments(docx, [
            {'id': '0', 'author': 'Иванов', 'text': 'First comment', 'para_index': 0},
            {'id': '5', 'author': 'Петрова', 'text': 'New comment', 'para_index': 0},
        ], ['Test anchor'])
        
        env = os.environ.copy()
        env['PYTHONUTF8'] = '1'
        result = __import__('subprocess').run(
            ['python', str(MERGE_SCRIPT), '--docx', str(docx), '--yaml', str(yaml_file)],
            capture_output=True, text=True, encoding='utf-8', env=env
        )
        assert result.returncode == 0
        
        with open(yaml_file, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
        
        thread = data['threads'][0]
        assert len(thread['entries']) == 2, "Should have 2 entries"
        assert '5' in thread['source_ids'], "New source_id should be added"


class TestOrphanedThread:
    """TC-015: Мёрж — orphaned thread"""
    
    def test_orphaned_when_source_id_missing(self, tmp_path: Path) -> None:
        """TC-015: thread помечается orphaned когда source_id пропал"""
        yaml_file = create_threads_yaml([{
            'id': 'TH-001',
            'anchor': 'Test anchor',
            'anchor_hash': 'sha256:abc',
            'status': 'open',
            'created': '2024-06-10T10:00:00Z',
            'source_ids': ['99'],  # source_id, которого не будет в DOCX
            'entries': [{
                'id': 'C-001',
                'source_id': '99',
                'author': 'Иванов',
                'timestamp': '2024-06-10T10:00:00Z',
                'text': 'Old comment',
                'parent_id': None,
            }],
        }])
        
        # DOCX без w:id=99
        docx = tmp_path / 'test.docx'
        create_docx_with_comments(docx, [], ['Test anchor'])
        
        env = os.environ.copy()
        env['PYTHONUTF8'] = '1'
        result = __import__('subprocess').run(
            ['python', str(MERGE_SCRIPT), '--docx', str(docx), '--yaml', str(yaml_file)],
            capture_output=True, text=True, encoding='utf-8', env=env
        )
        assert result.returncode == 0
        
        with open(yaml_file, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
        
        assert data['threads'][0]['status'] == 'orphaned', \
            "Thread should be marked orphaned"


class TestIdempotentMerge:
    """TC-016: Идемпотентный мёрж"""
    
    def test_repeated_merge_no_duplicates(self, tmp_path: Path) -> None:
        """TC-016: повторный мёрж не создаёт дубликатов"""
        yaml_file = create_threads_yaml([{
            'id': 'TH-001',
            'anchor': 'Test anchor',
            'anchor_hash': 'sha256:abc',
            'status': 'open',
            'created': '2024-06-10T10:00:00Z',
            'source_ids': ['0'],
            'entries': [{
                'id': 'C-001',
                'source_id': '0',
                'author': 'Иванов',
                'timestamp': '2024-06-10T10:00:00Z',
                'text': 'Comment',
                'parent_id': None,
            }],
        }])
        
        docx = tmp_path / 'test.docx'
        create_docx_with_comments(docx, [
            {'id': '0', 'author': 'Иванов', 'text': 'Comment', 'para_index': 0},
        ], ['Test anchor'])
        
        env = os.environ.copy()
        env['PYTHONUTF8'] = '1'
        # Первый мёрж
        __import__('subprocess').run(
            ['python', str(MERGE_SCRIPT), '--docx', str(docx), '--yaml', str(yaml_file)],
            capture_output=True, text=True, encoding='utf-8', env=env
        )
        
        # Второй мёрж
        result = __import__('subprocess').run(
            ['python', str(MERGE_SCRIPT), '--docx', str(docx), '--yaml', str(yaml_file)],
            capture_output=True, text=True, encoding='utf-8', env=env
        )
        assert result.returncode == 0
        
        with open(yaml_file, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
        
        assert len(data['threads'][0]['entries']) == 1, \
            "Should still have only 1 entry (no duplicates)"
        assert len(data['threads'][0]['source_ids']) == 1, \
            "Should still have only 1 source_id"
