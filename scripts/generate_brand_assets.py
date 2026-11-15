"""
Process and generate standardized brand assets for iyou_muse.
Conforms to BRAND_ASSET_STANDARDIZATION_SPEC.md and STANDARD_UI_SPECIFICATION.md.
Archives Gemini-generated Libra+Eye source images to docs/assets/ and renders:
- static/img/logo_square_light.png (512x512)
- static/img/logo_square_dark.png (512x512)
- static/img/logo_square.png (512x512 master fallback)
- static/img/logo_square_sm.png (128x128 compact badge)
- static/img/icon-192.png (192x192)
- static/img/icon-512.png (512x512)
- static/img/favicon.ico (16x16, 32x32, 48x48)
"""

import shutil
from pathlib import Path

from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
DOCS_ASSETS = REPO_ROOT / "docs" / "assets"
STATIC_IMG = REPO_ROOT / "static" / "img"

DOCS_ASSETS.mkdir(parents=True, exist_ok=True)
STATIC_IMG.mkdir(parents=True, exist_ok=True)


def archive_source_files() -> tuple[Path, Path]:
    """Identify and archive light/dark source files into docs/assets/."""
    target_light = DOCS_ASSETS / "muse_logo_light_source.jpeg"
    target_dark = DOCS_ASSETS / "muse_logo_dark_source.jpeg"

    # Candidates in repo root
    cand_dark = REPO_ROOT / "Gemini_Generated_Image_ap5z2dap5z2dap5z.jpeg"
    cand_light = REPO_ROOT / "Gemini_Generated_Image_uaidgruaidgruaid.jpeg"

    if cand_light.exists():
        shutil.copy2(cand_light, target_light)
        cand_light.unlink()
        print(f"Archived light source to {target_light} and cleaned root.")
    elif not target_light.exists():
        # Fallback search for any existing source
        for f in REPO_ROOT.glob("Gemini_Generated_Image_*.jpeg"):
            im = Image.open(f)
            corner = im.getpixel((10, 10))
            if sum(corner[:3]) > 600:  # Light background
                shutil.copy2(f, target_light)
                f.unlink()
                print(f"Archived detected light source {f.name} to {target_light}.")
                break

    if cand_dark.exists():
        shutil.copy2(cand_dark, target_dark)
        cand_dark.unlink()
        print(f"Archived dark source to {target_dark} and cleaned root.")
    elif not target_dark.exists():
        for f in REPO_ROOT.glob("Gemini_Generated_Image_*.jpeg"):
            im = Image.open(f)
            corner = im.getpixel((10, 10))
            if sum(corner[:3]) < 200:  # Dark background
                shutil.copy2(f, target_dark)
                f.unlink()
                print(f"Archived detected dark source {f.name} to {target_dark}.")
                break

    if not target_light.exists() or not target_dark.exists():
        raise FileNotFoundError(
            f"Source images missing. Light: {target_light.exists()}, Dark: {target_dark.exists()}"
        )

    return target_light, target_dark


def generate_assets(light_src_path: Path, dark_src_path: Path) -> None:
    """Generate the standardized multi-resolution asset suite."""
    im_light = Image.open(light_src_path).convert("RGBA")
    im_dark = Image.open(dark_src_path).convert("RGBA")

    # 1. logo_square_light.png (512x512)
    light_512 = im_light.resize((512, 512), Image.Resampling.LANCZOS)
    light_512.save(STATIC_IMG / "logo_square_light.png", "PNG", optimize=True)
    light_512.save(STATIC_IMG / "logo_light.png", "PNG", optimize=True)

    # 2. logo_square_dark.png (512x512)
    dark_512 = im_dark.resize((512, 512), Image.Resampling.LANCZOS)
    dark_512.save(STATIC_IMG / "logo_square_dark.png", "PNG", optimize=True)
    dark_512.save(STATIC_IMG / "logo_dark.png", "PNG", optimize=True)

    # 3. logo_square.png (512x512 master fallback - cosmic dark)
    dark_512.save(STATIC_IMG / "logo_square.png", "PNG", optimize=True)

    # 4. logo_square_sm.png (128x128 compact header badge)
    dark_128 = im_dark.resize((128, 128), Image.Resampling.LANCZOS)
    dark_128.save(STATIC_IMG / "logo_square_sm.png", "PNG", optimize=True)

    # 5. icon-512.png & icon-192.png (PWA icons)
    dark_512.save(STATIC_IMG / "icon-512.png", "PNG", optimize=True)
    dark_192 = im_dark.resize((192, 192), Image.Resampling.LANCZOS)
    dark_192.save(STATIC_IMG / "icon-192.png", "PNG", optimize=True)

    # 6. favicon.ico (multi-resolution 16x16, 32x32, 48x48)
    favicon_img = im_dark.resize((48, 48), Image.Resampling.LANCZOS)
    favicon_img.save(
        STATIC_IMG / "favicon.ico",
        format="ICO",
        sizes=[(16, 16), (32, 32), (48, 48)],
    )

    print(f"Successfully generated brand assets in {STATIC_IMG}:")
    for f in sorted(STATIC_IMG.glob("*.*")):
        print(f" - {f.name} ({f.stat().st_size} bytes)")


def main():
    light_src, dark_src = archive_source_files()
    generate_assets(light_src, dark_src)


if __name__ == "__main__":
    main()
