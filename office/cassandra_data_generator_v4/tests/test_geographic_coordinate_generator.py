import unittest
from random import Random

from data_generation.generator_registry import GeneratorRegistry


def samples(kind="latitude", n=1, **settings):
    rule = dict(generator="geographic", coordinate_type=kind, **settings)
    gen = GeneratorRegistry().build("text", rule, n)
    rng = Random(17)
    return [gen.take(rng).draw(rng) for _ in range(n)]


class CoordinateTests(unittest.TestCase):
    def test_same_point_in_three_formats(self):
        bounds = dict(
            min_latitude=16.5062, max_latitude=16.5062, min_longitude=-80.648, max_longitude=-80.648
        )
        for fmt, expected in [
            ("DD", "16.506200° N, 80.648000° W"),
            ("DDM", "16° 30.372′ N, 80° 38.880′ W"),
            ("DMS", "16° 30′ 22.32″ N, 80° 38′ 52.80″ W"),
        ]:
            with self.subTest(fmt=fmt):
                self.assertEqual(samples("lat_long", format=fmt, **bounds), [expected])

    def test_poles_and_date_line(self):
        for sign, suffix in ((1, ("N", "E")), (-1, ("S", "W"))):
            lat, lon = sign * 90, sign * 180
            pair = samples(
                "lat_long",
                min_latitude=lat,
                max_latitude=lat,
                min_longitude=lon,
                max_longitude=lon,
                format="DMS",
                decimal_places=0,
                separator=" | ",
            )
            self.assertEqual(pair, [f"90° 00′ 00″ {suffix[0]} | 180° 00′ 00″ {suffix[1]}"])

    def test_signed_subdegree_and_zero(self):
        self.assertEqual(
            samples(
                "lat_long",
                min_latitude=-0.25,
                max_latitude=-0.25,
                min_longitude=0,
                max_longitude=0,
                direction="signed",
                format="DDM",
                include_symbols=False,
            ),
            ["-0 15.000, 0 00.000"],
        )
        self.assertEqual(samples(min_latitude=0, max_latitude=0, decimal_places=0), ["0° N"])

    def test_bounds_round_inward(self):
        values = samples(
            n=100,
            min_latitude=-0.009,
            max_latitude=0.019,
            decimal_places=2,
            include_symbols=False,
            direction="signed",
        )
        self.assertEqual(set(values), {"0.00", "0.01"})

    def test_no_invalid_minutes_or_seconds(self):
        values = samples(n=200, format="DMS", include_symbols=False, direction="signed")
        for value in values:
            degrees, minutes, seconds = value.split()
            self.assertTrue(0 <= int(minutes) < 60 and 0 <= float(seconds) < 60)
            self.assertLessEqual(abs(int(degrees)) + int(minutes) / 60 + float(seconds) / 3600, 90)

    def test_hemisphere_filter(self):
        for direction in "NSEW":
            axis = "latitude" if direction in "NS" else "longitude"
            self.assertTrue(
                all(x.endswith(" " + direction) for x in samples(axis, 80, direction=direction))
            )

    def test_null_empty_and_populated_quotas(self):
        values = samples("lat_long", 100, null_percentage=12, empty_percentage=3)
        self.assertEqual(
            (values.count(None), values.count(""), sum(map(bool, values))), (12, 3, 85)
        )

    def test_invalid_settings(self):
        for changes in [
            dict(kind="height"),
            dict(format="invalid"),
            dict(min_latitude=-91),
            dict(kind="longitude", max_longitude=181),
            dict(max_latitude=float("nan")),
            dict(max_latitude=True),
            dict(min_latitude=3, max_latitude=2),
            dict(direction="E"),
            dict(direction="S", min_latitude=2),
            dict(min_latitude=0.1, max_latitude=0.2, decimal_places=0),
            dict(include_symbols="false"),
            dict(decimal_places=-1),
            dict(decimal_places=10),
            dict(decimal_places=True),
            dict(separator=","),
            dict(kind="lat_long", separator=""),
            dict(min_longitude=0),
            dict(empty_percentage=40, null_percentage=70),
        ]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                samples(**changes)
