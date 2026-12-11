"""Decode user-supplied raster images and produce metadata-free WebP variants."""
from io import BytesIO
from django.core.exceptions import ValidationError
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_BYTES = 10 * 1024 * 1024
MAX_PIXELS = 24_000_000
WIDTHS = (320, 640, 1280, 1600)
TARGETS = (80 * 1024, 150 * 1024, 250 * 1024, 350 * 1024)
FORMATS = {"JPEG", "PNG", "WEBP"}

def optimize_image(upload, widths=WIDTHS, targets=TARGETS):
    raw = upload.read(MAX_BYTES + 1)
    if not raw or len(raw) > MAX_BYTES:
        raise ValidationError("Image vide ou supérieure à 10 Mo.")
    try:
        with Image.open(BytesIO(raw)) as probe:
            if probe.format not in FORMATS or getattr(probe, "is_animated", False):
                raise ValidationError("Formats autorisés : JPEG, PNG et WebP non animés.")
            if probe.width * probe.height > MAX_PIXELS:
                raise ValidationError("L’image dépasse 24 mégapixels.")
            probe.verify()
        with Image.open(BytesIO(raw)) as source:
            source.load()
            oriented = ImageOps.exif_transpose(source)
            mode = "RGBA" if "A" in oriented.getbands() or "transparency" in oriented.info else "RGB"
            converted = oriented.convert(mode)
            # Fresh pixel buffer: no EXIF, GPS, ICC, or XMP inherited.
            clean = Image.new(mode, converted.size)
            clean.paste(converted)
        variants = []
        seen = set()
        for width, target in zip(widths, targets):
            variant = clean.copy()
            variant.thumbnail((width, width), Image.Resampling.LANCZOS)
            if variant.size in seen:
                continue
            seen.add(variant.size)
            for quality in (78, 70, 62, 54):
                buf = BytesIO()
                variant.save(buf, format="WEBP", quality=quality, method=4)
                data = buf.getvalue()
                if len(data) <= target:
                    break
            variants.append({"width": variant.width, "height": variant.height,
                "size": len(data), "data": data})
        # The public endpoint and srcset identify variants by actual width.
        # For extremely narrow portraits, keep only the tallest rendition at a repeated width.
        return list({variant['width']: variant for variant in variants}.values())
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError, SyntaxError) as exc:
        raise ValidationError("Image illisible ou invalide.") from exc
