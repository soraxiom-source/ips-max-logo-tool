import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

from ipsmax.slot_records import SlotRecord, SlotRecords


class SlotRecordTests(unittest.TestCase):
    def test_unknown_slot_and_persisted_provenance(self):
        with TemporaryDirectory() as directory:
            slots = SlotRecords(Path(directory))
            self.assertIsNone(slots.load(1))
            preview = Image.new("RGB", (960, 80), "red")
            slots.save(1, SlotRecord(preview, "以前のロゴ", "manual"))
            self.assertEqual(slots.load(1).source, "manual")
            slots.save(1, SlotRecord(preview, "新しいロゴ", "upload"))
            record = SlotRecords(Path(directory)).load(1)
            self.assertEqual((record.label, record.source), ("新しいロゴ", "upload"))
            self.assertEqual(record.image.getpixel((0, 0)), (255, 0, 0))
            self.assertIsNone(slots.load(2))

    def test_reject_out_of_range_and_ignore_invalid_cache_file(self):
        with TemporaryDirectory() as directory:
            slots = SlotRecords(Path(directory))
            slots.path(1).write_bytes(b"invalid PNG")
            self.assertIsNone(slots.load(1))
            with self.assertRaises(ValueError):
                slots.path(11)
