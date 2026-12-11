"""Local copy of the Chip of Theseus logo gallery and its preset settings."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


ASSETS = Path(__file__).with_name("gallery_assets")


@dataclass(frozen=True)
class Preset:
    label: str
    asset: str
    colors: int = 4
    background: str = "#000000"
    tint: str | None = None
    brightness: int = 0

    @property
    def path(self) -> Path:
        return ASSETS / f"Logo_{self.asset}.png"


PRESETS = (
    Preset("Game Boy Advance", "GameBoyAdvance", colors=3),
    Preset("Game Boy Advance · アウトライン", "GameBoyAdvance_Outlined", tint="#4f427e"),
    # A two-color default keeps this preset within the native encoder's capacity.
    Preset("Game Boy Advance · Pokémon 1", "GameBoyAdvance_Pkmn_1", colors=2),
    Preset("Game Boy Advance · Pokémon 2", "GameBoyAdvance_Pkmn_2", colors=2, tint="#f9fe2b"),
    Preset("Game Boy Advance · Pokémon 3", "GameBoyAdvance_Pkmn_3", colors=2, tint="#f9fe2b"),
    Preset("Game Boy · グレー背景", "DMG", background="#868394"),
    Preset("Game Boy · 黒背景", "DMG", brightness=-6),
    Preset("NES · 横向き", "NES_Horizontal", colors=3, tint="#cc2131"),
    Preset("NES · 縦向き", "NES_Vertical", tint="#cc2131"),
    Preset("Famicom · 1", "Famicom_1"),
    Preset("Famicom · 2", "Famicom_2", colors=2, tint="#e6361e"),
    Preset("Super Nintendo", "SNES", colors=2, tint="#ff0000"),
    Preset("Nintendo", "Nintendo", tint="#cc2131"),
    Preset("Metal Gear · GBC", "MGGBC", colors=2),
)


def available() -> tuple[Preset, ...]:
    """Presets whose image is present. The images are not bundled in the public repository."""
    return tuple(preset for preset in PRESETS if preset.path.is_file())
