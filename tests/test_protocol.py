import unittest

from ipsmax.protocol import PIXELS, decode_rle, encode_rle, upload_blocks


class LogoProtocolTests(unittest.TestCase):
    def test_round_trip_and_header(self):
        pixels = bytes([2]) * PIXELS
        rle = encode_rle(pixels)
        self.assertEqual(rle[0], 0xBF)
        self.assertEqual(decode_rle(rle), pixels)
        header, *data = upload_blocks(10, [(1, 2, 3), (4, 5, 6), (7, 8, 9)], rle)
        self.assertEqual(header, bytes.fromhex("aa 5a 04 d0"))
        self.assertEqual(data[0][:12], bytes.fromhex("03 02 01 06 05 04 09 08 07 00 00 00"))
        self.assertTrue(all(len(block) == 128 for block in data[:-1]))
        self.assertEqual(b"".join(data)[12:], rle)

    def test_reject_noise(self):
        rle = encode_rle(bytes([0, 1]) * (PIXELS // 2))
        with self.assertRaisesRegex(ValueError, "simpler"):
            upload_blocks(1, [(0, 0, 0), (255, 255, 255)], rle)

    def test_reject_malformed_runs(self):
        for rle in (b"\x00", b"\x3f", b"\x3f" * PIXELS):
            with self.subTest(size=len(rle)), self.assertRaises(ValueError):
                decode_rle(rle)
