#!/usr/bin/env python3
"""Draw the project's mark and the icons of its apps.

    python3 make_icons.py            writes the SVG files beside this script
    python3 make_icons.py --png      also writes a PNG of 1024 by 1024 of each (needs Pillow)

Every colour is read from ../open-tests.tokens.json; every measure is here,
on a square of 1024. The pictures are full squares: each platform cuts its
own corners. No typeface is used: the labels 1, A and 2 are shapes drawn
here, so that every platform draws the same ones.

An app's icon is built like the mark: a band of the project's colour, a
white line, a field, and the test's sign in white on the field.
"""
import json
import math
import pathlib
import sys

HERE = pathlib.Path(__file__).parent
N = 1024

# The mark: the organisation's picture. Maroon, the white band, navy.
MARK_BAND_TOP, MARK_BAND_BOTTOM = 391.68, 501.76      # 38.25% and 49% of the height

# An app's icon: the band ends at 257, the white line is 20 thick.
LINE_TOP, LINE_BOTTOM = 257, 277

# The IAT: three dots, 180 from one centre to the next, about the middle.
IAT_DOTS, IAT_RADIUS = [(332, 590.5), (512, 590.5), (692, 590.5)], 62

# Trail making: the circles in the order of the trail, and their labels.
TRAIL_CIRCLES, TRAIL_RADIUS, TRAIL_WIDTH = [("1", 313, 807), ("A", 485, 495), ("2", 711, 697)], 102, 30

# Decision Tasks: two cards of the same size about the middle of the field, the first filled.
CARDS, CARD_TOP, CARD_BOTTOM, CARD_RADIUS, CARD_EDGE = [(215, 485), (539, 809)], 445, 855, 50, 30


def stroke_outline(points, weight):
    """The outline of a line of the given weight along the points, with flat ends."""
    left, right = [], []
    for i, (x, y) in enumerate(points):
        x0, y0 = points[max(i - 1, 0)]
        x1, y1 = points[min(i + 1, len(points) - 1)]
        length = math.hypot(x1 - x0, y1 - y0)
        nx, ny = -(y1 - y0) / length, (x1 - x0) / length
        left.append((x + nx * weight / 2, y + ny * weight / 2))
        right.append((x - nx * weight / 2, y - ny * weight / 2))
    return left + right[::-1]


def two():
    """The figure 2: a bowl, a diagonal and a base, of one weight."""
    bowl = [(1 + 23 * math.cos(math.radians(a)), -22 + 23 * math.sin(math.radians(a))) for a in range(172, 396, 4)]
    x, y = bowl[-1]
    return [("fill", stroke_outline(bowl + [(x - 3, y + 3), (-25, 37)], 19)),
            ("fill", [(-34, 27), (33, 27), (33, 45), (-34, 45)])]


# The labels, drawn here and taken from no typeface: filled shapes around the
# middle of a circle, 90 high. "hole" is cut out again (the inside of the A).
GLYPHS = {
    "1": [("fill", [(-27, -30), (-9, -33), (-1, -45), (17, -45), (17, 45), (-3, 45), (-3, -15), (-27, -15)])],
    "A": [("fill", [(-11, -45), (11, -45), (43, 45), (22, 45), (15.5, 25), (-15.5, 25), (-22, 45), (-43, 45)]),
          ("hole", [(0, -25), (10, 8), (-10, 8)])],
    "2": two(),
}


def colours():
    tokens = json.loads((HERE.parent / "open-tests.tokens.json").read_text())

    def hex_of(path):
        token = tokens
        for name in path.split("."):
            token = token[name]
        return token["$value"]["hex"]

    return hex_of


def shapes():
    """Each picture as a list of shapes, back to front."""
    c = colours()
    white = c("mark.band")
    project = [
        ("rect", 0, 0, N, N, c("mark.ground")),
        ("rect", 0, 0, N, MARK_BAND_TOP, c("project.hub.mark")),
        ("rect", 0, MARK_BAND_TOP, N, MARK_BAND_BOTTOM - MARK_BAND_TOP, white),
    ]

    def app(name):
        return [
            ("rect", 0, 0, N, N, c(f"project.{name}.icon.field")),
            ("rect", 0, 0, N, LINE_TOP, c(f"project.{name}.icon.band")),
            ("rect", 0, LINE_TOP, N, LINE_BOTTOM - LINE_TOP, white),
        ]

    iat = app("iat") + [("circle", x, y, IAT_RADIUS, white) for x, y in IAT_DOTS]
    trail = app("trail-making")
    trail.append(("line", [(x, y) for _, x, y in TRAIL_CIRCLES], TRAIL_WIDTH, c("project.trail-making.icon.trail")))
    for label, x, y in TRAIL_CIRCLES:
        trail.append(("circle", x, y, TRAIL_RADIUS, white))
        for kind, outline in GLYPHS[label]:
            fill = c("project.trail-making.icon.field") if kind == "fill" else white
            trail.append(("shape", [(x + dx, y + dy) for dx, dy in outline], fill))
    decision = app("decision-tasks")
    (chosen, other), height = CARDS, CARD_BOTTOM - CARD_TOP
    decision.append(("card", chosen[0], CARD_TOP, chosen[1] - chosen[0], height, CARD_RADIUS, None, white))
    decision.append(("card", other[0], CARD_TOP, other[1] - other[0], height, CARD_RADIUS, CARD_EDGE, white))
    return {"project": project, "iat": iat, "trail-making": trail, "decision-tasks": decision}


def number(value):
    return f"{value:.2f}".rstrip("0").rstrip(".")


def svg(picture, title):
    rows = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {N} {N}" role="img">', f"<title>{title}</title>"]
    for shape in picture:
        if shape[0] == "rect":
            _, x, y, w, h, fill = shape
            rows.append(f'<rect x="{number(x)}" y="{number(y)}" width="{number(w)}" height="{number(h)}" fill="{fill}"/>')
        elif shape[0] == "card":       # with an edge only its outline is drawn, inside its measures
            _, x, y, w, h, r, edge, colour = shape
            inset = edge / 2 if edge else 0
            paint = f'fill="none" stroke="{colour}" stroke-width="{edge}"' if edge else f'fill="{colour}"'
            rows.append(f'<rect x="{number(x + inset)}" y="{number(y + inset)}" width="{number(w - 2 * inset)}" '
                        f'height="{number(h - 2 * inset)}" rx="{number(r - inset)}" {paint}/>')
        elif shape[0] == "circle":
            _, x, y, r, fill = shape
            rows.append(f'<circle cx="{number(x)}" cy="{number(y)}" r="{number(r)}" fill="{fill}"/>')
        elif shape[0] == "shape":
            _, points, fill = shape
            path = "M" + " L".join(f"{number(x)} {number(y)}" for x, y in points) + " Z"
            rows.append(f'<path d="{path}" fill="{fill}"/>')
        else:
            _, points, width, stroke = shape
            path = "M" + " L".join(f"{number(x)} {number(y)}" for x, y in points)
            rows.append(f'<path d="{path}" fill="none" stroke="{stroke}" stroke-width="{width}" '
                        'stroke-linecap="round" stroke-linejoin="round"/>')
    rows.append("</svg>")
    return "\n".join(rows) + "\n"


def png(picture, path, scale=2):
    from PIL import Image, ImageDraw

    image = Image.new("RGB", (N * scale, N * scale))
    d = ImageDraw.Draw(image)
    s = scale
    for shape in picture:
        if shape[0] == "rect":
            _, x, y, w, h, fill = shape
            d.rectangle((x * s, y * s, (x + w) * s - 1, (y + h) * s - 1), fill=fill)
        elif shape[0] == "card":
            _, x, y, w, h, r, edge, colour = shape
            paint = {"outline": colour, "width": edge * s} if edge else {"fill": colour}
            d.rounded_rectangle((x * s, y * s, (x + w) * s - 1, (y + h) * s - 1), r * s, **paint)
        elif shape[0] == "circle":
            _, x, y, r, fill = shape
            d.ellipse(((x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s), fill=fill)
        elif shape[0] == "shape":
            _, points, fill = shape
            d.polygon([(x * s, y * s) for x, y in points], fill=fill)
        else:
            _, points, width, stroke = shape
            r = width * s / 2
            for (x0, y0), (x1, y1) in zip(points, points[1:]):     # a round pen along the stroke
                steps = max(1, int(math.hypot(x1 - x0, y1 - y0) * s))
                for i in range(steps + 1):
                    x, y = (x0 + (x1 - x0) * i / steps) * s, (y0 + (y1 - y0) * i / steps) * s
                    d.ellipse((x - r, y - r, x + r, y + r), fill=stroke)
    image.resize((N, N), Image.LANCZOS).save(path)


TITLES = {"project": "Open Tests Project", "iat": "Implicit Association Test", "trail-making": "Trail making",
          "decision-tasks": "Decision Tasks"}

if __name__ == "__main__":
    for name, picture in shapes().items():
        (HERE / f"{name}.svg").write_text(svg(picture, TITLES[name]))
        if "--png" in sys.argv:
            png(picture, HERE / f"{name}.png")
    print("written:", ", ".join(sorted(p.name for p in HERE.glob("*.svg")) + sorted(p.name for p in HERE.glob("*.png"))))
