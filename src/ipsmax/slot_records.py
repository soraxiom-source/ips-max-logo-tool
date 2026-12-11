"""Locally remembered slot artwork. The hardware provides no image readback."""

from dataclasses import dataclass
from os import replace, unlink
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Optional

from PIL import Image, PngImagePlugin


SLOTS = range(1, 11)


@dataclass(frozen=True)
class SlotRecord:
    image: Image.Image
    label: str
    source: str


class SlotRecords:
    def __init__(self, directory: Path):
        self.directory = directory

    @classmethod
    def local(cls):
        return cls(Path.home() / "Library" / "Application Support" / "SORAXIOM IPS MAX Toolkit" / "slots")

    def path(self, slot: int) -> Path:
        if slot not in SLOTS:
            raise ValueError("Slot must be between 1 and 10")
        return self.directory / f"slot-{slot:02d}.png"

    def load(self, slot: int) -> Optional[SlotRecord]:
        try:
            with Image.open(self.path(slot)) as image:
                source = image.info.get("ipsmax_source")
                label = image.info.get("ipsmax_label")
                if source not in ("manual", "upload") or not isinstance(label, str):
                    return None
                return SlotRecord(image.convert("RGB"), label, source)
        except (OSError, ValueError):
            return None

    def save(self, slot: int, record: SlotRecord) -> None:
        target = self.path(slot)
        if record.source not in ("manual", "upload"):
            raise ValueError("Unknown record source")
        metadata = PngImagePlugin.PngInfo()
        metadata.add_itxt("ipsmax_label", record.label)
        metadata.add_text("ipsmax_source", record.source)
        self.directory.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=self.directory, suffix=".png", delete=False) as stream:
            temporary = stream.name
            try:
                record.image.save(stream, format="PNG", pnginfo=metadata)
                stream.close()
                replace(temporary, target)
            except Exception:
                unlink(temporary)
                raise
