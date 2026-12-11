import unittest

from ipsmax.protocol import PIXELS, decode_upload, encode_rle, upload_blocks
from ipsmax.recovery import capture_from_log, image_from_capture


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.blocks = upload_blocks(10, [(12, 67, 108)], encode_rle(bytes(PIXELS)))
        self.capture = b"".join(self.blocks)

    def test_recover_rgb_and_slot(self):
        slot, image = image_from_capture(self.capture)
        self.assertEqual(slot, 10)
        self.assertEqual(image.size, (960, 80))
        self.assertEqual(image.convert("RGB").getpixel((959, 79)), (12, 67, 108))

    def test_recover_from_browser_and_toolkit_log(self):
        browser = "\n".join(f"LogoUploader.tsx:88 >> [{block.hex(' ')}]\n<< [55]" for block in self.blocks)
        terminal = "\n".join(f"TIME TX {index:02d} {len(block)} {block.hex(' ')}\nTIME RX 01 1 55"
                             for index, block in enumerate(self.blocks, 1))
        for log in (browser, terminal):
            self.assertEqual(capture_from_log(log), self.capture)

    def test_reject_partial_or_multiple_uploads(self):
        for payload in (self.capture[:-1], self.capture * 2):
            with self.assertRaisesRegex(ValueError, "Capture length"):
                decode_upload(payload)
