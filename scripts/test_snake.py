"""Regression tests for the public contribution animation."""
from datetime import date, timedelta
from random import Random
from unittest import TestCase, main
from xml.etree import ElementTree

from snake import grid, render_snake, route


class SnakeTest(TestCase):
    def test_routes(self):
        rng = Random(7)
        for offset in range(7):
            first = date(2026, 1, 4) + timedelta(days=offset)
            for probability in (0, .02, .25, .95, 1):
                days = {first + timedelta(days=i): int(rng.random() < probability)
                        for i in range(365)}
                cells = grid(days)
                points = route(cells)
                self.assertEqual(len(points), len(set(points)))
                self.assertTrue(all(p in points for p, v in cells.items() if v))
                for (x, y), (a, b) in zip(points, points[1:]):
                    self.assertEqual(abs(x-a) + abs(y-b), 1)
                    self.assertIn(y, range(7))

    def test_frames(self):
        first = date(2026, 1, 4)
        for values in ([0]*365, [0]*364+[4], [1, 0, 2, 3, 4]*73):
            days = {first + timedelta(days=i): v for i, v in enumerate(values)}
            animated = render_snake(days, True)
            still = render_snake(days, False)
            for svg in (animated, still):
                ElementTree.fromstring(svg)
            self.assertIn('@keyframes crawl', animated)
            self.assertNotIn('animation:', still)
            count = sum(map(bool, values))
            self.assertEqual(animated.count('animation:eat'), count)
            self.assertEqual(animated.count('animation:collect'), count)


if __name__ == '__main__':
    main()
