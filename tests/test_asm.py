from pathlib import Path
import unittest
from asm import assemble

class AssemblerTest(unittest.TestCase):
    def test_encoding(self):
        self.assertEqual(assemble('start: LI r15, 0xff00\nADD r1, r2, r3\nJMP start'),
                         [0x01f0ff00,0x02123000,0x0c000000])

    def test_bad_operands(self):
        for source in ('LI r16, 0', 'STAT_DECAY r1, r2, 256', 'JMP missing', 'x: NOP\nx: HALT'):
            with self.subTest(source=source), self.assertRaises(ValueError):
                assemble(source)

    def test_manual_sort_matches(self):
        manual = Path('fw/sort_manual.hex').read_text(encoding='ascii').split()
        actual = assemble(Path('fw/sort.asm').read_text(encoding='utf-8'))
        self.assertEqual([int(word,16) for word in manual], actual)
