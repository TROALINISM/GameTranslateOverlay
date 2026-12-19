"""Scalable artwork for the tray, control panel and Windows icon."""
from PIL import Image, ImageDraw

NAVY = "#090F19"
MINT = "#17E9AD"
WHITE = "#F6FAFF"


def icon(size=256, active=True):
    # Two offset speech bubbles represent the incoming chat and its translation.
    im = Image.new("RGBA", (1024, 1024))
    draw = ImageDraw.Draw(im)
    accent = MINT if active else "#C4D1E2"

    def grid(*coords):
        return tuple(round(v * 4) for v in coords)

    def polygon(color, *coords):
        draw.polygon(grid(*coords), fill=color)

    def box(color, radius, *coords):
        draw.rounded_rectangle(grid(*coords), radius * 4, fill=color)

    box("#6464EF", 34, 42, 76, 250, 223)
    polygon("#6464EF", 162, 209, 226, 250, 226, 208)
    box(NAVY, 38, 1, 6, 240, 185)
    polygon(NAVY, 25, 161, 25, 231, 108, 175)
    box(accent, 31, 7, 12, 234, 179)
    polygon(accent, 31, 163, 31, 220, 104, 169)

    if size >= 32:
        # Cut the G and T from a common block grid, then shear both together.
        letters = Image.new("RGBA", im.size)
        pen = ImageDraw.Draw(letters)
        pen.polygon(grid(82, 60, 42, 60, 25, 77, 25, 116, 39, 130,
                         82, 130, 82, 89, 54, 89, 54, 103, 65, 103,
                         65, 114, 48, 114, 43, 109, 43, 84, 51, 76, 82, 76), NAVY)
        pen.polygon(grid(88, 60, 145, 60, 145, 77, 126, 77, 126, 130,
                         107, 130, 107, 77, 88, 77), NAVY)
        im.alpha_composite(letters.transform(im.size, Image.Transform.AFFINE,
                                             (1, 0.16, -0.16*95*4, 0, 1, 0)))

    # The O stays circular so its four sight marks align with screen axes.
    cx, cy, r = (182, 95, 34) if size >= 32 else (120, 95, 61)
    draw.ellipse(grid(cx-r, cy-r, cx+r, cy+r), outline=NAVY, width=round(r*1.5))
    for x, y in ((1, 0), (0, 1)):
        for sign in (-1, 1):
            draw.line(grid(cx+x*sign*r*.44, cy+y*sign*r*.44,
                           cx+x*sign*r*1.25, cy+y*sign*r*1.25),
                      fill=NAVY, width=round(r*1.1))
    dot = r*.17
    draw.ellipse(grid(cx-dot, cy-dot, cx+dot, cy+dot), NAVY)
    return im.resize((size, size), Image.Resampling.LANCZOS)


if __name__ == "__main__":
    icon(512).save("assets/icon.png")
    sizes = [16, 20, 24, 32, 40, 48, 64, 128, 256]
    icon().save("assets/icon.ico", sizes=[(s, s) for s in sizes],
                append_images=[icon(s) for s in sizes[:-1]])
