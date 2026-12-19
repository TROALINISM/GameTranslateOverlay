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
    # Leave room for the reticle to extend beyond the cap height.
    d.arc(points(10, 29, 44, 67), 2, 320, WHITE, 30)
    line(28, 49, 44, 49, width=7)
    line(47, 33, 75, 33, width=8)
    line(61, 33, 61, 67, width=8)
    d.ellipse(points(79, 29, 117, 67), outline=accent, width=24)
    for x, y in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
        line(98+x*10, 48+y*10, 98+x*23, 48+y*23, color=accent, width=4)
    d.ellipse(points(95, 45, 101, 51), WHITE)
    if size >= 32:
        d.rounded_rectangle(points(20, 81, 39, 88), 12, accent)
        for y in (80, 86):
            d.ellipse(points(45, y, 48, y+3), WHITE)
        d.rounded_rectangle(points(54, 81, 108, 88), 12, "#8497AF")
    return im.resize((size, size), Image.Resampling.LANCZOS)


if __name__ == "__main__":
    icon(512).save("assets/icon.png")
    sizes = [16, 20, 24, 32, 40, 48, 64, 128, 256]
    icon().save("assets/icon.ico", sizes=[(s, s) for s in sizes],
                append_images=[icon(s) for s in sizes[:-1]])
