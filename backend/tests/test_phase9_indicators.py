from datetime import date
from pathlib import Path
import tempfile
import unittest

from app.ai.document_indicators import analyze_document_indicators

class Phase9IndicatorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.file = Path(self.tmp.name)/'sample.txt'
        self.file.write_text('fixture')
    def tearDown(self):
        self.tmp.cleanup()

    def test_date_order_and_expiry(self):
        text = 'Issue Date: 01/01/2020\nValid Until: 01/01/2022'
        result = analyze_document_indicators(
            str(self.file),
            'certificate',
            text,
            today=date(2023, 1, 1)
        )
        codes = [x['code'] for x in result['indicators']]
        expiry = [x for x in result['indicators'] if x['code'] == 'expiry_status']
        order = [x for x in result['indicators'] if x['code'] == 'date_order']
        self.assertIn('expiry_status', codes)
        self.assertEqual(expiry[0]['status'], 'WARNING')
        self.assertEqual(order[0]['status'], 'PASS')

    def test_future_issue_and_reversed_dates(self):
        text = 'Issued: 01/01/2030\nExpires: 01/01/2025'
        result = analyze_document_indicators(
            str(self.file),
            'certificate',
            text,
            today=date(2026, 1, 1)
        )
        codes = [x['code'] for x in result['indicators']]
        self.assertIn('future_issue_date', codes)
        self.assertEqual(
            next(x for x in result['indicators'] if x['code'] == 'date_order')['status'],
            'WARNING'
        )

    def test_no_dates_or_identifier_is_graceful(self):
        result = analyze_document_indicators(
            str(self.file),
            'unknown',
            'random text',
            today=date(2026, 1, 1)
        )
        self.assertTrue(result['summary'])
        self.assertTrue(any(x['status'] == 'UNAVAILABLE' for x in result['indicators']))
        self.assertEqual(result['trustedIssuerVerification'], 'NOT_PERFORMED')

if __name__ == '__main__':
    unittest.main()
