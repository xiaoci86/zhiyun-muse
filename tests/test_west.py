"""Offline validation of the Chinese tarot deck and phase approximation."""
import sys
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import west


class DeckTests(unittest.TestCase):
    def test_draw_without_replacement(self):
        draw = west.draw(78)
        self.assertEqual(len({x.split(':')[0] for x in draw}), 78)
        cards = west.draw(78, False)
        self.assertTrue(all(x.endswith(':U') for x in cards))
        self.assertEqual(len(west.draw()), 1)
        self.assertEqual(len(west.draw(3)), 3)

    def test_all_faces(self):
        ids = ['M%02d' % n for n in range(22)]
        ids.extend(f'{s}{i:02d}' for s in 'WCSP' for i in range(1, 15))
        fields = ('meaning', 'action', 'caution', 'work', 'people', 'spending')
        names = set()
        for token in ids:
            direct = west.interpret(token + ':U')
            reverse = west.interpret(token + ':R')
            names.add(direct['name'])
            self.assertEqual(direct['name'], reverse['name'])
            for key in fields:
                self.assertTrue(direct[key].strip())
                self.assertTrue(reverse[key].strip())
                self.assertNotEqual(direct[key], reverse[key])
            for face, label, code in [(direct, '正位', 'U'), (reverse, '逆位', 'R')]:
                self.assertEqual(face['direction'], label)
                self.assertEqual(west.token_for(face['name'], label), f'{token}:{code}')
        self.assertEqual(len(names), 78)

    def test_stable_tokens(self):
        self.assertEqual(west.token_for('节制', '正位'), 'M14:U')
        west.interpret('M14:U')['name'] = 'test'
        self.assertEqual(west.interpret('M14:U')['name'], '节制')

    def test_invalid_inputs(self):
        for count in (0, 79, True, 1.5, -3):
            with self.assertRaises((ValueError, TypeError)):
                west.draw(count)
        with self.assertRaises((ValueError, TypeError)):
            west.draw(1, 'no')
        for invalid in ('W00:U', 'M00', 'P01:X', 'M22:R'):
            with self.assertRaises(ValueError):
                west.interpret(invalid)


class MoonTests(unittest.TestCase):
    def test_primary_phases(self):
        # UTC instants from https://aa.usno.navy.mil/api/moon/phases/year?year=2026
        for day, h, m, phase, angle in [
            (3, 10, 3, '满月', 180), (10, 15, 48, '下弦月', 270),
            (18, 19, 52, '新月', 0), (26, 4, 47, '上弦月', 90),
        ]:
            dt = datetime(2026, 1, day, h, m, tzinfo=timezone.utc)
            result = west.moon(dt)
            self.assertEqual(result['name'], phase)
            self.assertLess(abs((result['longitude_difference'] - angle + 180) % 360 - 180), .3)
            self.assertEqual(result, west.moon(dt.astimezone(timezone(timedelta(hours=8)))))

    def test_invalid_dates(self):
        for dt in [datetime(2026, 1, 1), datetime(2110, 1, 1, tzinfo=timezone.utc)]:
            with self.assertRaises(ValueError):
                west.moon(dt)


if __name__ == '__main__':
    unittest.main()
