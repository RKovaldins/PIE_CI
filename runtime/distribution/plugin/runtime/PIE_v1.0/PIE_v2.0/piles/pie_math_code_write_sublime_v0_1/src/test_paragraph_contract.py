"""Mechanical paragraph admission controls; fixtures are not model witnesses."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import write_sublime as writing
from common import save


class ParagraphContract(unittest.TestCase):
    original = ('The observation determines the requested consequence while the source '
                'retains a distinction that the current task does not require. '
                'Its value is \\(q\\).')

    def apply(self, transform):
        with tempfile.TemporaryDirectory() as directory:
            def propose(text, purpose, out, **options):
                save(Path(out)/'PROPOSAL.json', {'fixture': True, 'text': text})
                return {'text': transform(text), 'status': 'PROPOSED_PROSE'}
            with patch.object(writing, 'rewrite', propose):
                result = writing.paragraph_successor(self.original, 'retain distinction', directory)
            rows = json.loads((Path(directory)/'PARAGRAPH_COMPOSITION.json').read_text())['paragraph_returns']
            return result, rows

    def test_identity_is_lawful_without_improvement_claim(self):
        result, rows = self.apply(lambda x: x)
        self.assertEqual(result['text'], self.original)
        self.assertEqual(result['changed_paragraphs'], 0)
        self.assertEqual(rows[0]['disposition'], 'CANDIDATE')

    def test_missing_math_lock_withholds_entire_paragraph(self):
        result, rows = self.apply(lambda x: x.split('@@PIE_LOCK')[0])
        self.assertEqual(result['text'], self.original)
        self.assertEqual(rows[0]['disposition'], 'WITHHELD')

    def test_new_equation_is_rejected(self):
        result, rows = self.apply(lambda x: x + ' \\(q=0\\)')
        self.assertEqual(result['text'], self.original)
        self.assertEqual(rows[0]['reason'], 'NEW_OR_CHANGED_FORMAL_MATERIAL')

    def test_unresolved_json_wrapper_is_withheld(self):
        result, rows = self.apply(lambda x: json.dumps({'unknown': x}))
        self.assertEqual(result['text'], self.original)
        self.assertEqual(rows[0]['reason'], 'UNRESOLVED_OUTPUT_ENVELOPE')

    def test_model_withholding_preserves_source(self):
        result, rows = self.apply(lambda x: '')
        self.assertEqual(result['text'], self.original)
        self.assertEqual(rows[0]['reason'], 'MODEL_WITHHELD_OR_UNAVAILABLE')

    def test_real_prose_change_preserves_math(self):
        result, rows = self.apply(lambda x: x.replace('The observation determines', 'Observation determines'))
        self.assertIn('\\(q\\)', result['text'])
        self.assertEqual(result['changed_paragraphs'], 1)


if __name__ == '__main__':
    unittest.main()
