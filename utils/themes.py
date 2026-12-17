"""Colour themes. The page CSS only uses these variables, so switching theme repaints the whole app."""
from __future__ import annotations

DEFAULT_THEME = "Executive Navy"

_KEYS = ("navy", "navy2", "navy3", "accent", "accent2", "accent3", "deep", "tint", "tinttext", "bg", "line", "lineh",
         "bar", "muted", "ink", "text2", "crumb", "sbtext", "sbsub", "sbmute", "navhead")

_RAW = {
    "Executive Navy": ("#0F1E3D #1B3566 #14284F #2563C9 #5B93F0 #A9C6F7 #1D4FA3 #E4EDFB #1D4FA3 #F4F6FA #DCE3EF #B8C8E6 "
                       "#E8EEF8 #56637E #101A2E #1F2A44 #6B7690 #E1E8F5 #D3DCEE #A9B6D3 #94A5C9"),
    "Slate Teal": ("#0E2A33 #14505C #12404A #0F8B8D #44B3B0 #9FDAD6 #0B6E70 #DFF3F2 #0B6E70 #F2F7F7 #D6E4E4 #A9CFCF "
                   "#E3F0F0 #4F6B6B #0F2326 #1B3538 #6A8584 #DDEEEE #CDE3E3 #9CBDBD #86ADAD"),
    "Lavender Mist": ("#232452 #343A7C #2C2F68 #6657C7 #9A8FE3 #CFC8F5 #4F42A8 #ECE9FA #4F42A8 #F6F5FB #E3E0F2 #CBC5EB "
                      "#EEEBF9 #5E5C80 #1E1F3F #2B2C52 #77759A #E4E2F6 #D6D3F0 #B0ACD9 #9D99CF"),
    "Forest Green": ("#10261F #1B4B3A #153A2E #1F7A56 #55B08A #A8DBC3 #166044 #E0F2EA #166044 #F3F7F4 #D9E6DE #AFD0BE "
                     "#E6F1EA #536B5E #10231B #1D3329 #6B8576 #E0EEE6 #CFE3D8 #9FBFAE #8DB09D"),
}
THEMES = {name: dict(zip(_KEYS, raw.split())) for name, raw in _RAW.items()}
assert all(len(t) == len(_KEYS) for t in THEMES.values())


def _rgb(hex_colour: str) -> str:
    h = hex_colour.lstrip("#")
    return ",".join(str(int(h[i:i + 2], 16)) for i in (0, 2, 4))


def names() -> list[str]:
    return list(THEMES)


def get(name: str | None) -> dict:
    return THEMES.get(name or "", THEMES[DEFAULT_THEME])


def root_css(name: str | None) -> str:
    """The :root block that defines every colour variable for a theme."""
    t = get(name)
    pairs = {k: v for k, v in t.items()}
    pairs.update(blue=t["accent"], violet=t["accent2"], cyan=t["accent3"],
                 argb=_rgb(t["accent"]), a2rgb=_rgb(t["accent2"]), a3rgb=_rgb(t["accent3"]), n2rgb=_rgb(t["navy2"]))
    pairs.update(ok="#16A34A", warn="#F59E0B", bad="#E0457B")
    return ":root{" + ";".join(f"--{k}:{v}" for k, v in pairs.items()) + "}"
