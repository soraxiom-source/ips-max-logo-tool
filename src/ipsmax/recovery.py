"""Offline image recovery from a previously saved upload."""

import re

from PIL import Image

from .protocol import HEIGHT, WIDTH, decode_upload


def capture_from_log(log: str) -> bytes:
    blocks = []
    for line in log.splitlines():
        toolkit = re.search(r"\sTX\s+\d+\s+(\d+)\s+([0-9a-f ]+)\s*$", line, re.IGNORECASE)
        web = re.search(r">>\s*\[([0-9a-f ]+)\]", line, re.IGNORECASE)
        if toolkit:
            block = bytes.fromhex(toolkit[2])
            if len(block) != int(toolkit[1]):
                raise ValueError("A TX block was truncated or has an invalid length")
            blocks.append(block)
        elif web:
            blocks.append(bytes.fromhex(web[1]))
    return b"".join(blocks)


def image_from_capture(data: bytes) -> tuple[int, Image.Image]:
    slot, palette, indices = decode_upload(data)
    image = Image.frombytes("P", (WIDTH, HEIGHT), indices)
    image.putpalette(bytes(component for rgb in palette for component in rgb))
    return slot, image
