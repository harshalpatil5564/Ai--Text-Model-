"""Mock menu renderer. Swap for a real one as long as the signature stays the same."""
from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 800, 1200
MARGIN = 50
FONT_DIR = "/usr/share/fonts/truetype/dejavu/"
DARK_RED = "#8B0000"


def _font(bold: bool, size: int):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    try:
        return ImageFont.truetype(FONT_DIR + name, size)
    except OSError:
        return ImageFont.load_default()


def _price_text(item: dict) -> str:
    variants = item.get("price_variants")
    if variants:
        return " / ".join(variants)
    return str(item.get("price") or "")


def _fit(draw, text, font, max_width):
    if draw.textlength(text, font=font) <= max_width:
        return text
    while text and draw.textlength(text + "...", font=font) > max_width:
        text = text[:-1]
    return text + "..."


def render(menu: dict, out_path: str) -> str:
    img = Image.new("RGB", (WIDTH, HEIGHT), "white")
    d = ImageDraw.Draw(img)
    title_f, section_f, item_f = _font(True, 36), _font(True, 24), _font(False, 20)

    y = 40
    name = menu.get("restaurant_name") or "Menu"
    d.text((WIDTH / 2, y), name, font=title_f, fill="black", anchor="mt")
    y += 80

    for section in menu.get("sections", []):
        if y > HEIGHT - 60:
            break
        d.text((MARGIN, y), section.get("title", ""), font=section_f, fill=DARK_RED)
        y += 36
        d.line([(MARGIN, y), (WIDTH - MARGIN, y)], fill=DARK_RED, width=2)
        y += 14

        for item in section.get("items", []):
            if y > HEIGHT - 40:
                break
            # veg / non-veg indicator (drawn, so no emoji font is needed)
            color = "#16a34a" if item.get("veg", True) else "#dc2626"
            d.ellipse([MARGIN, y + 5, MARGIN + 14, y + 19], fill=color)

            price = _price_text(item)
            price_w = d.textlength(price, font=item_f)
            d.text((WIDTH - MARGIN, y), price, font=item_f, fill="black", anchor="ra")

            max_name_w = WIDTH - 2 * MARGIN - 30 - price_w - 20
            d.text((MARGIN + 28, y), _fit(d, item.get("name", ""), item_f, max_name_w),
                   font=item_f, fill="black")
            y += 34
        y += 18

    img.save(out_path)
    return out_path
