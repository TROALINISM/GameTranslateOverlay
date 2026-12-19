"""Vector-style artwork shared by the installer, tray and control panel."""
from PIL import Image, ImageDraw

NAVY = "#090F19"
MINT = "#17E9AD"
WHITE = "#F6FAFF"


def icon(size=256, active=True):
    # Work in a 128-unit grid. Draw the letterforms so the mark needs no font.
    im = Image.new("RGBA", (512, 512))
    d = ImageDraw.Draw(im)
    accent = MINT if active else "#B1BDCC"

    def points(*coords):
        return tuple(4 * v for v in coords)

    def line(*coords, color=WHITE, width=6):
        d.line(points(*coords), fill=color, width=4 * width, joint="curve")

    d.rounded_rectangle(points(2, 4, 126, 108), 88, NAVY, accent, 12)
    d.polygon(points(23, 100, 23, 126, 54, 100), accent)
    if size >= 32:
        for y, end in [(23, 83), (89, 106)]:
            d.rounded_rectangle(points(20, y, 35, y+5), 9, accent)
            for dy in (0, 4):
                d.ellipse(points(40, y+dy, 42, y+dy+2), WHITE)
            d.rounded_rectangle(points(48, y, end, y+5), 9, "#8497AF")
    d.ellipse(points(12, 40, 46, 74), outline=accent, width=21)
    for x, y in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
        line(29+x*10, 57+y*10, 29+x*22, 57+y*22, color=accent, width=4)
    d.ellipse(points(26, 54, 32, 60), WHITE)
    d.arc(points(53, 39, 83, 75), 43, 317, WHITE, 26)
    line(90, 75, 90, 42, 105, 42, width=7)
    d.arc(points(92, 39, 116, 63), 270, 450, WHITE, 26)
    line(90, 60, 105, 60)
    line(102, 59, 115, 75, width=7)
    return im.resize((size, size), Image.Resampling.LANCZOS)


if __name__ == "__main__":
    icon(512).save("assets/icon.png")
    sizes = [16, 20, 24, 32, 40, 48, 64, 128, 256]
    icon().save("assets/icon.ico", sizes=[(s, s) for s in sizes],
                append_images=[icon(s) for s in sizes[:-1]])
