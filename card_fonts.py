"""Build the compact GenRyu WOFF2 faces used by the card templates."""

from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

from fontTools import subset
from fontTools.ttLib import TTFont


FONT_ORIGIN = "https://raw.githubusercontent.com/ButTaiwan/genryu-font/b973b7bd3210a8651131046d9e0cfb9e1aa51b36/"
FONT_CACHE = Path(__file__).parent / "dist" / "fonts" / "genryu-v2.100-core"
FONT_LICENSE = "_genryu-ofl-1.1.txt"
FONT_ASSETS = {
    "_genryumin2jp-m-core.woff2": ("otf/JP/GenRyuMin2JP-M.otf", "068ef590265f6e11b67e69b2ea1acdffed7cf9983b1efca17a7a6efed1e26a9c"),
    "_genryumin2jp-sb-core.woff2": ("otf/JP/GenRyuMin2JP-SB.otf", "6be25fed51146754027edaade1ca51893f694b4eecb2bfd71a334866c59717ae"),
    "_genryumin2jp-b-core.woff2": ("otf/JP/GenRyuMin2JP-B.otf", "3d08087317afc3abe3030bcd9928a356cd984cdedf8141ea8ce9df35589a2a2c"),
    "_genryumin2tw-m-core.woff2": ("otf/TW/GenRyuMin2TW-M.otf", "0b973e3b84b973ec280c9545cc3e70df3af771019a0911b071001fd0d3f054aa"),
    "_genryumin2tw-sb-core.woff2": ("otf/TW/GenRyuMin2TW-SB.otf", "f10bfef69da6c39edcf437a0ab1437c8b24bf358dca8bbe9738032aa040057be"),
    "_genryumin2tw-b-core.woff2": ("otf/TW/GenRyuMin2TW-B.otf", "5e7d2c11cf9860c94ac7d1fba742329f6015f7042c736232e1e69eb8ab12d5da"),
    FONT_LICENSE: ("SIL_Open_Font_License_1.1.txt", "d84b652ca46586043946969a33c1dbf5a43028440825ae744a325965bec4c8fb"),
}


def encoded_codepoints(encoding, leads, trails):
    for lead in leads:
        for trail in trails:
            character = bytes((lead, trail)).decode(encoding, errors="ignore")
            if len(character) == 1:
                yield ord(character)


def core_codepoints():
    # JIS X 0208, level 1 GB2312 and Big5, plus Latin, kana and symbols.
    return set().union(
        range(0x20, 0x250),
        range(0x2000, 0x3100),
        range(0xFE00, 0xFE10),
        range(0xFF00, 0xFFF0),
        encoded_codepoints("euc_jp", range(0xA1, 0xF5), range(0xA1, 0xFF)),
        encoded_codepoints("gb2312", range(0xA1, 0xD8), range(0xA1, 0xFF)),
        encoded_codepoints("big5", range(0xA4, 0xC7), (*range(0x40, 0x7F), *range(0xA1, 0xFF))),
    )


def font_asset(name):
    source, checksum = FONT_ASSETS[name]
    target = FONT_CACHE / name
    if target.is_file():
        return target
    with urlopen(FONT_ORIGIN + source, timeout=60) as response:
        data = response.read()
    if sha256(data).hexdigest() != checksum:
        raise ValueError(f"Unexpected GenRyu font asset content: {source}")
    FONT_CACHE.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".build-", dir=FONT_CACHE) as directory:
        staged = Path(directory) / name
        if name == FONT_LICENSE:
            staged.write_bytes(data)
        else:
            options = subset.Options(layout_features=["*"], name_IDs=["*"], name_languages=["*"])
            subsetter = subset.Subsetter(options=options)
            subsetter.populate(unicodes=core_codepoints())
            with TTFont(BytesIO(data), recalcTimestamp=False) as font:
                subsetter.subset(font)
                font.flavor = "woff2"
                font.save(staged)
        staged.replace(target)
    return target
