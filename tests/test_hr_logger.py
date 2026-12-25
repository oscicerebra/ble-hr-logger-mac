import unittest
from unittest import mock

import hr_logger
from hr_logger import decode, matches, quality, saved_strap


class TestDecode(unittest.TestCase):
    def test_two_rr(self):
        r = decode(bytes.fromhex("164b00030004"))
        self.assertEqual((r["hr"], r["contact"], r["rr_ticks"]), (75, "yes", [768, 1024]))

    def test_no_rr(self):
        r = decode(bytes.fromhex("0048"))
        self.assertEqual((r["hr"], r["contact"], r["rr_ticks"]), (72, "unknown", []))

    def test_16_bit_heart_rate(self):
        self.assertEqual(decode(bytes.fromhex("012c01"))["hr"], 300)

    def test_energy(self):
        r = decode(bytes.fromhex("1f480034120004"))
        self.assertEqual((r["energy_kj"], r["rr_ticks"]), (4660, [1024]))

    def test_invalid(self):
        for s in ("", "00", "0100", "1048", "104800", "004800", "0848ff", "8048"):
            with self.subTest(packet=s), self.assertRaises(ValueError):
                decode(bytes.fromhex(s))

    def test_quality(self):
        self.assertEqual(quality(decode(bytes.fromhex("0048"))), "ok")
        self.assertEqual(quality(decode(bytes.fromhex("0448"))), "review")


class TestStrapChoice(unittest.TestCase):
    def test_typed_identifier_wins_and_ignores_case(self):
        with mock.patch.object(hr_logger, "DEVICE_ID", " abcd-12 "):
            saved = saved_strap()
        self.assertTrue(matches(saved, "ABCD-12", "Polar H10"))
        self.assertFalse(matches(saved, "OTHER", "Polar H10", None))


if __name__ == "__main__":
    unittest.main()
