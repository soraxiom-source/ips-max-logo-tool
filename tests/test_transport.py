import unittest

from ipsmax.transport import transfer


class FakePort:
    def __init__(self, replies, short_write=False):
        self.replies = iter(replies)
        self.writes = []
        self.short_write = short_write

    def write(self, data):
        self.writes.append(data)
        return len(data) - self.short_write

    def read(self, size):
        data = next(self.replies, b"")
        if len(data) > size:
            raise AssertionError("Fake reply exceeds the requested read")
        return data


class TransferTests(unittest.TestCase):
    blocks = (b"head", b"data", b"end")

    def test_fragmented_acks_and_final_extra_byte(self):
        port = FakePort([b"U", b"UU", b"UU", b"U", b"UUU"])
        log = []
        transfer(port, self.blocks, lambda *fields: log.append(fields))
        self.assertEqual(port.writes, list(self.blocks))
        self.assertEqual(log[-1], ("RX", 3, b"UUU"))

    def test_invalid_ack_stops_before_payload(self):
        port = FakePort([b"\x15"])
        with self.assertRaisesRegex(OSError, "Unexpected ACK"):
            transfer(port, self.blocks, lambda *fields: None)
        self.assertEqual(port.writes, [self.blocks[0]])

    def test_missing_final_ack_reports_uncertain_device_state(self):
        port = FakePort([b"U", b"UUUU", b"UUU"])
        with self.assertRaisesRegex(OSError, r"block 3 \(3/4\)"):
            transfer(port, self.blocks, lambda *fields: None, timeout=0.005)
        self.assertEqual(port.writes, list(self.blocks))

    def test_short_write_is_not_retried(self):
        port = FakePort([], short_write=True)
        with self.assertRaisesRegex(OSError, "Short write"):
            transfer(port, self.blocks, lambda *fields: None)
        self.assertEqual(port.writes, [self.blocks[0]])
