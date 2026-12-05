"""Programmatic multi-resolution application icon generator.

Generates ``assets/app_icon.ico`` with crisp Dark-Slate (#0F172A) and
Amber (#D97706) regex-tag / file-rename badge art at 16x16, 32x32,
48x48, and 256x256 resolutions.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

SLATE_BG = (15, 23, 42, 255)        # #0F172A
SLATE_CARD = (30, 41, 59, 255)      # #1E293B
SLATE_BORDER = (51, 65, 85, 255)    # #334155
AMBER = (217, 119, 6, 255)          # #D97706
AMBER_LIGHT = (245, 158, 11, 255)   # #F59E0B
EMERALD = (16, 185, 129, 255)       # #10B981
WHITE = (248, 250, 252, 255)        # #F8FAFC


def _render_badge(size: int) -> Image.Image:
    """Render the File Renaming & Regex Studio icon at the requested square size."""
    # Supersample 4x for crisp anti-aliased edges on smaller icon sizes.
    scale = 4
    s = size * scale
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    pad = int(s * 0.06)
    radius = int(s * 0.20)

    # Outer dark-slate rounded badge
    draw.rounded_rectangle(
        [pad, pad, s - pad, s - pad],
        radius=radius,
        fill=SLATE_BG,
        outline=SLATE_BORDER,
        width=max(2, int(s * 0.025)),
    )

    # Stylized document card on the left-top
    doc_l = int(s * 0.18)
    doc_t = int(s * 0.18)
    doc_r = int(s * 0.68)
    doc_b = int(s * 0.78)
    fold = int(s * 0.14)

    doc_poly = [
        (doc_l, doc_t),
        (doc_r - fold, doc_t),
        (doc_r, doc_t + fold),
        (doc_r, doc_b),
        (doc_l, doc_b),
    ]
    draw.polygon(doc_poly, fill=SLATE_CARD, outline=SLATE_BORDER)
    # Folded corner highlight
    fold_poly = [
        (doc_r - fold, doc_t),
        (doc_r - fold, doc_t + fold),
        (doc_r, doc_t + fold),
    ]
    draw.polygon(fold_poly, fill=AMBER)

    # Horizontal text/pattern bars inside the document
    bar_h = max(3, int(s * 0.055))
    bar_r = max(2, bar_h // 2)
    draw.rounded_rectangle(
        [int(s * 0.25), int(s * 0.34), int(s * 0.56), int(s * 0.34) + bar_h],
        radius=bar_r,
        fill=WHITE,
    )
    draw.rounded_rectangle(
        [int(s * 0.25), int(s * 0.47), int(s * 0.61), int(s * 0.47) + bar_h],
        radius=bar_r,
        fill=AMBER_LIGHT,
    )
    draw.rounded_rectangle(
        [int(s * 0.25), int(s * 0.60), int(s * 0.50), int(s * 0.60) + bar_h],
        radius=bar_r,
        fill=EMERALD,
    )

    # Foreground amber regex pill tag on bottom-right (represents .* / rename)
    pill_l = int(s * 0.40)
    pill_t = int(s * 0.54)
    pill_r = int(s * 0.86)
    pill_b = int(s * 0.86)
    draw.rounded_rectangle(
        [pill_l, pill_t, pill_r, pill_b],
        radius=int(s * 0.10),
        fill=AMBER,
        outline=SLATE_BG,
        width=max(2, int(s * 0.025)),
    )

    # Draw crisp geometric ".*" regex glyph inside the amber pill
    # Dot "."
    dot_cx = int(s * 0.53)
    dot_cy = int(s * 0.74)
    dot_rad = max(2, int(s * 0.042))
    draw.ellipse(
        [dot_cx - dot_rad, dot_cy - dot_rad, dot_cx + dot_rad, dot_cy + dot_rad],
        fill=SLATE_BG,
    )

    # Asterisk "*" (3 intersecting strokes)
    ast_cx = int(s * 0.71)
    ast_cy = int(s * 0.69)
    arm = int(s * 0.085)
    diag = int(arm * 0.78)
    stroke = max(2, int(s * 0.036))
    draw.line([(ast_cx, ast_cy - arm), (ast_cx, ast_cy + arm)], fill=SLATE_BG, width=stroke)
    draw.line([(ast_cx - diag, ast_cy - diag), (ast_cx + diag, ast_cy + diag)], fill=SLATE_BG, width=stroke)
    draw.line([(ast_cx - diag, ast_cy + diag), (ast_cx + diag, ast_cy - diag)], fill=SLATE_BG, width=stroke)

    return img.resize((size, size), Image.Resampling.LANCZOS)


def generate_icon(output_path: Path | None = None) -> Path:
    """Generate and save the multi-resolution Windows .ico file."""
    project_root = Path(__file__).resolve().parent.parent
    target = output_path or (project_root / "assets" / "app_icon.ico")
    target.parent.mkdir(parents=True, exist_ok=True)

    sizes = [16, 32, 48, 256]
    frames = [_render_badge(sz) for sz in sizes]
    # Save largest frame as base and append all sizes so Windows picks crisply.
    frames[-1].save(
        target,
        format="ICO",
        sizes=[(sz, sz) for sz in sizes],
        append_images=frames[:-1],
    )
    return target


if __name__ == "__main__":
    out = generate_icon()
    print(f"Generated multi-resolution icon at: {out} ({out.stat().st_size} bytes)")
