"""Pure byte encoding for the published IPS MAX logo upload format."""

WIDTH, HEIGHT = 960, 80
PIXELS = WIDTH * HEIGHT
RLE_LIMIT = 4070  # The reference uploader accepts lengths strictly below this.


def encode_rle(indices: bytes) -> bytes:
    if len(indices) != PIXELS or any(index > 3 for index in indices):
        raise ValueError("Expected 960×80 palette indices in the range 0–3")
    result = bytearray()
    current, length = indices[0], 0
    for index in indices:
        if length == 63 or index != current:
            result.append((current << 6) | length)
            current, length = index, 0
        length += 1
    result.append((current << 6) | length)
    return bytes(result)


def decode_rle(data: bytes) -> bytes:
    result = bytearray()
    for packed in data:
        length = packed & 63
        if length == 0 or len(result) + length > PIXELS:
            raise ValueError("Invalid RLE run")
        result.extend(bytes([packed >> 6]) * length)
    if len(result) != PIXELS:
        raise ValueError("Incomplete RLE image")
    return bytes(result)


def decode_upload(data: bytes) -> tuple[int, list[tuple[int, int, int]], bytes]:
    """Decode one captured outbound logo transfer, excluding device responses."""
    if len(data) < 17 or data[0] != 0xAA or not 0x51 <= data[1] <= 0x5F:
        raise ValueError("Expected a complete IPS MAX logo upload")
    if int.from_bytes(data[2:4], "big") != len(data) - 4:
        raise ValueError("Capture length differs from the upload header; provide one complete transfer")
    palette = [(data[offset + 2], data[offset + 1], data[offset]) for offset in range(4, 16, 3)]
    return data[1] - 0x50, palette, decode_rle(data[16:])


def upload_blocks(slot: int, palette: list[tuple[int, int, int]], rle: bytes) -> tuple[bytes, ...]:
    if not 1 <= slot <= 10:
        raise ValueError("Slot must be between 1 and 10")
    if not 1 <= len(palette) <= 4:
        raise ValueError("Expected one to four RGB colors")
    if len(rle) >= RLE_LIMIT:
        raise ValueError(f"RLE is {len(rle)} bytes. Use a simpler image or disable dithering")
    if max(decode_rle(rle)) >= len(palette):
        raise ValueError("Image refers to a missing palette color")
    bgr = bytes(channel for red, green, blue in palette for channel in (blue, green, red))
    payload = bgr.ljust(12, b"\x00") + rle
    header = bytes((0xAA, 0x50 + slot)) + len(payload).to_bytes(2, "big")
    return (header, *(payload[start:start + 128] for start in range(0, len(payload), 128)))
