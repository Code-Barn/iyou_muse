"""Generate canonical brand assets and favicons for iyou_muse with indigo/purple palette."""
from pathlib import Path

from PIL import Image, ImageDraw

STATIC_IMG = Path(__file__).resolve().parent.parent / "static" / "img"
STATIC_IMG.mkdir(parents=True, exist_ok=True)

# Colors
INDIGO_500 = (99, 102, 241)     # #6366F1
INDIGO_600 = (79, 70, 229)     # #4F46E5
INDIGO_700 = (67, 56, 202)     # #4338CA
PURPLE_500 = (168, 85, 247)    # #A855F7
ONYX_DARK = (11, 15, 25)       # #0B0F19
WHITE = (255, 255, 255)
SLATE_100 = (241, 245, 249)


def draw_squircle_stamp(size=512, bg_color=ONYX_DARK, fg_color=INDIGO_500, dark_theme=True):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Rounded rectangle background
    corner_radius = int(size * 0.22)
    padding = int(size * 0.05)
    rect = [padding, padding, size - padding, size - padding]
    draw.rounded_rectangle(rect, radius=corner_radius, fill=bg_color)

    # Inner subtle border
    border_width = max(2, int(size * 0.015))
    draw.rounded_rectangle(rect, radius=corner_radius, outline=fg_color, width=border_width)

    # Archival Exhibition / Museum Frame & Canvas symbol
    cx, cy = size // 2, size // 2
    frame_w = int(size * 0.25)
    frame_h = int(size * 0.28)

    # Outer museum easel / gallery frame
    frame_rect = [cx - frame_w, cy - frame_h, cx + frame_w, cy + frame_h]
    frame_corner = int(size * 0.04)
    draw.rounded_rectangle(
        frame_rect,
        radius=frame_corner,
        outline=fg_color,
        width=max(2, int(size * 0.02)),
        fill=None,
    )

    # Inner artwork canvas motif: diagonal brush stroke / diamond
    art_margin = int(size * 0.06)
    inner_rect = [
        cx - frame_w + art_margin,
        cy - frame_h + art_margin,
        cx + frame_w - art_margin,
        cy + frame_h - art_margin,
    ]
    draw.rounded_rectangle(
        inner_rect,
        radius=int(frame_corner * 0.7),
        fill=PURPLE_500 if dark_theme else INDIGO_600,
    )

    # Sovereign dot / star atop the frame
    dot_radius = int(size * 0.035)
    dot_x = cx
    dot_y = cy - frame_h - int(size * 0.05)
    draw.ellipse(
        [dot_x - dot_radius, dot_y - dot_radius, dot_x + dot_radius, dot_y + dot_radius],
        fill=WHITE if dark_theme else fg_color,
    )

    return img


def main():
    # 512x512
    img_512 = draw_squircle_stamp(512, bg_color=ONYX_DARK, fg_color=INDIGO_500, dark_theme=True)
    img_512.save(STATIC_IMG / "icon-512.png")
    img_512.save(STATIC_IMG / "logo_square_dark.png")
    img_512.save(STATIC_IMG / "logo_square.png")
    img_512.save(STATIC_IMG / "logo_dark.png")

    # Light version
    img_light = draw_squircle_stamp(512, bg_color=SLATE_100, fg_color=INDIGO_600, dark_theme=False)
    img_light.save(STATIC_IMG / "logo_square_light.png")
    img_light.save(STATIC_IMG / "logo_light.png")

    # 192x192
    img_192 = draw_squircle_stamp(192, bg_color=ONYX_DARK, fg_color=INDIGO_500, dark_theme=True)
    img_192.save(STATIC_IMG / "icon-192.png")

    # 64x64
    img_64 = draw_squircle_stamp(64, bg_color=ONYX_DARK, fg_color=INDIGO_500, dark_theme=True)
    img_64.save(STATIC_IMG / "logo_square_sm.png")

    # Favicon.ico
    img_32 = draw_squircle_stamp(32, bg_color=ONYX_DARK, fg_color=INDIGO_500, dark_theme=True)
    img_32.save(STATIC_IMG / "favicon.ico", format="ICO")

    print(f"Generated brand assets in {STATIC_IMG}")


if __name__ == "__main__":
    main()
