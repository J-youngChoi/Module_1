"""ID 검사(문제 2 · 3 공통) — 매핑(notes/FEATURE_MAP.md)과 테스트의 기능 ID · 테스트 ID가 맞는지 본다."""

from django.test import SimpleTestCase

from catalog.tests import ids


class IdChecks(SimpleTestCase):
    def test_id_format_and_no_duplicates(self):
        self.assertEqual(ids.check_format_and_duplicates(), [])

    def test_id_no_dangling_test_references(self):
        self.assertEqual(ids.check_dangling_references(), [])

    def test_id_comments_match_mapping(self):
        self.assertEqual(ids.check_comment_ids(), [])
