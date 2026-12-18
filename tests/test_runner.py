import unittest
import server


class RunnerEffect(unittest.TestCase):
    def lit(self, t, speed=1.0, n=15):
        p = dict(server.DEFAULT, effect="runner", colors=[[255, 200, 80]], speed=speed)
        return [i for i, c in enumerate(server.render(p, t, n)) if c != [0, 0, 0]]

    def test_one_bulb_at_a_time(self):
        for t in (0, 0.3, 1.7, 5.2):
            self.assertEqual(len(self.lit(t)), 1)

    def test_travels_end_to_end_in_two_seconds(self):
        self.assertEqual(self.lit(0), [0])
        self.assertEqual(self.lit(1.0), [7])
        self.assertEqual(self.lit(1.99), [14])
        self.assertEqual(self.lit(2.0), [0])

    def test_speed_scales_lap(self):
        self.assertEqual(self.lit(1.0, speed=2.0), [0])
        self.assertEqual(self.lit(0.5, speed=2.0), [7])


if __name__ == "__main__":
    unittest.main()
