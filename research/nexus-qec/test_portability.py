"""Archived source identity and explicit companion pin guards."""
import tempfile
import unittest
from pathlib import Path
from verify import archive_identity_report, read_pins

class Portability(unittest.TestCase):
    def test_archived_anchor_is_not_portable(self):
        report = archive_identity_report()
        self.assertFalse(report['archive_anchor_authorizes_portable_resume'])
        self.assertEqual(report['sqlite_checkpoints_in_this_checkout'], 0)
        self.assertEqual(set(report['source_identity_differences']),
                         {'geometry/adapter.py', 'optimizer/engine.py', 'optimizer/run_all.py'})

    def test_rejects_bad_pin_files(self):
        names = ('axiom-gtc', 'non-neural-program-search', 'science', 'mag-grav')
        valid = ''.join(f'{name} {i+1:040x}\n' for i, name in enumerate(names))
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / 'pins'
            path.write_text(valid)
            self.assertEqual(set(read_pins(path)), set(names))
            for bad in (valid + valid.splitlines()[0] + '\n', valid.replace('science', 'other'),
                        valid.rsplit('mag-grav', 1)[0], valid.replace('0'*39 + '1', 'stage')):
                path.write_text(bad)
                with self.assertRaises(ValueError):
                    read_pins(path)

if __name__ == '__main__':
    unittest.main()
