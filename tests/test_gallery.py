import unittest

from ipsmax.gallery import PRESETS, available
from ipsmax.images import convert
from ipsmax.protocol import encode_rle, upload_blocks


@unittest.skipUnless(len(available()) == len(PRESETS), "gallery images are not bundled (see src/ipsmax/gallery_assets/NOTICE.md)")
class GalleryTests(unittest.TestCase):
    def test_all_default_presets_fit_the_device_format(self):
        self.assertEqual(len(PRESETS), 14)
        self.assertEqual(len({preset.path for preset in PRESETS}), 13)
        for preset in PRESETS:
            with self.subTest(preset=preset.label):
                preview, palette, indices = convert(
                    preset.path, preset.colors, False, background=preset.background,
                    tint=preset.tint, brightness=preset.brightness,
                )
                self.assertEqual(preview.size, (960, 80))
                self.assertLessEqual(len(palette), preset.colors)
                self.assertGreater(len(upload_blocks(1, palette, encode_rle(indices))), 1)
