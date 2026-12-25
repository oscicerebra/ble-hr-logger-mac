import unittest

from hr_logger import decode, quality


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


if __name__ == "__main__":
    unittest.main()
