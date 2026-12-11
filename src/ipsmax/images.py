import colorsys

from PIL import Image, ImageColor, ImageOps

from .protocol import HEIGHT, WIDTH


def convert(path, colors: int, dither: bool, *, background="#000000", tint=None, brightness=0):
    size = (WIDTH, HEIGHT)
    with Image.open(path) as source:
        logo = ImageOps.contain(ImageOps.exif_transpose(source).convert("RGBA"), size)
    if tint or brightness:
        logo = style_logo(logo, tint, brightness)
    image = Image.new("RGB", size, background)
    image.paste(logo, ((WIDTH - logo.width) // 2, (HEIGHT - logo.height) // 2), logo)
    palette_image = image.quantize(colors=colors)
    indexed = image.quantize(
        palette=palette_image,
        dither=Image.Dither.FLOYDSTEINBERG if dither else Image.Dither.NONE,
    )
    rgb = indexed.getpalette()
    used = sorted(set(indexed.tobytes()))
    palette = [tuple(rgb[index * 3:index * 3 + 3]) for index in used]
    remap = {index: position for position, index in enumerate(used)}
    return indexed.convert("RGB"), palette, bytes(remap[index] for index in indexed.tobytes())


def style_logo(logo, tint, brightness):
    alpha = logo.getchannel("A")
    rgb = logo.convert("RGB")
    if brightness:
        rgb = rgb.point([max(0, min(255, value + brightness)) for value in range(256)] * 3)
    if tint:
        hue, _, saturation = colorsys.rgb_to_hls(*(value / 255 for value in ImageColor.getrgb(tint)))
        tables = [[], [], []]
        for lightness in range(256):
            for table, channel in zip(tables, colorsys.hls_to_rgb(hue, lightness / 255, saturation)):
                table.append(round(channel * 255))
        # HSL lightness is the midpoint of the darkest and lightest channels.
        lightness = Image.new("L", rgb.size)
        lightness.putdata([(min(pixel) + max(pixel)) // 2 for pixel in rgb.getdata()])
        rgb = Image.merge("RGB", tuple(lightness.point(table) for table in tables))
    rgb.putalpha(alpha)
    return rgb
