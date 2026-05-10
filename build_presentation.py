"""Build Presentation.pptx for the DairyBot project (warm dairy palette).

20 slides at 16:9, light cream background, native PowerPoint shapes only
(everything is editable). Slides 1-6 keep their content; slides 7+ are
rewritten with two new user-journey slides and the deeper rewrites
requested by the user.

Run:
    python build_presentation.py
Output:
    Presentation.pptx in the same directory.
"""
from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt
from lxml import etree


# ---------------------------------------------------------------------------
# Dairy palette (warm, agricultural, professional)
# ---------------------------------------------------------------------------
CREAM       = RGBColor(0xFA, 0xF3, 0xE0)   # background base
WARM_WHITE  = RGBColor(0xF5, 0xEF, 0xE6)   # alt background / cards
BROWN       = RGBColor(0x6B, 0x4F, 0x3A)   # primary (earthen brown)
DEEP_BROWN  = RGBColor(0x4A, 0x36, 0x27)   # darker headings
GOLD        = RGBColor(0xD4, 0xA2, 0x4C)   # secondary (golden harvest)
SAGE        = RGBColor(0x8A, 0x9A, 0x5B)   # highlight
TERRACOTTA  = RGBColor(0xA0, 0x52, 0x2D)   # supporting (barn red)
CHARCOAL    = RGBColor(0x3A, 0x2E, 0x26)   # body text
MUTED       = RGBColor(0x8B, 0x77, 0x6B)   # captions
WHITE       = RGBColor(0xFF, 0xFF, 0xFF)
DIVIDER     = RGBColor(0xD9, 0xCB, 0xB8)   # divider on cream
CARD_BG     = RGBColor(0xFF, 0xF8, 0xE8)   # card background (very light)
SOFT_CARD   = RGBColor(0xF7, 0xEE, 0xD9)   # alt card background
PLACEHOLDER = RGBColor(0xEC, 0xE0, 0xC8)   # photo placeholder

# tinted backgrounds for "good vs bad" cards
GOOD_BG     = RGBColor(0xEE, 0xF1, 0xDF)   # sage tint
BAD_BG      = RGBColor(0xF6, 0xE2, 0xD7)   # terracotta tint

TEXT = CHARCOAL

# Slide geometry (16:9, 13.333" x 7.5")
SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)

PROJECT_NAME  = "DairyBot  ·  Indian Dairy Supply-Chain Assistant"
AUTHOR_FOOTER = "D. V. Jawkhede  ·  IIT Kharagpur  ·  Spring 2025–26"


# ---------------------------------------------------------------------------
# Generic helpers
# ---------------------------------------------------------------------------
def set_fill(shape, rgb: RGBColor):
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb


def set_no_fill(shape):
    shape.fill.background()


def set_line(shape, rgb: RGBColor | None, width_pt: float = 0.75):
    if rgb is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = rgb
        shape.line.width = Pt(width_pt)


def set_dashed(connector):
    sppr = connector.line._get_or_add_ln()
    prst = etree.SubElement(sppr, qn('a:prstDash'))
    prst.set('val', 'dash')


def set_text(tf, text, *, size=14, bold=False, color=TEXT,
             align=PP_ALIGN.LEFT, font="Calibri", italic=False):
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    for r in list(p.runs):
        r.text = ""
    run = p.add_run()
    run.text = text
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color


def add_textbox(slide, left, top, width, height, text, **kwargs):
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame
    tf.margin_left = Pt(0); tf.margin_right = Pt(0)
    tf.margin_top = Pt(0); tf.margin_bottom = Pt(0)
    set_text(tf, text, **kwargs)
    return tb


def add_paragraph(tf, text, *, size=14, bold=False, color=TEXT,
                  font="Calibri", italic=False, level=0,
                  align=PP_ALIGN.LEFT, space_before=None):
    p = tf.add_paragraph()
    p.alignment = align
    p.level = level
    if space_before is not None:
        p.space_before = Pt(space_before)
    run = p.add_run()
    run.text = text
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    return p


def add_bullets(slide, left, top, width, height, items, *, size=14,
                color=TEXT, bullet_color=None, bold_first_word=False,
                bullet_glyph="▸  "):
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Pt(2); tf.margin_right = Pt(2)
    tf.margin_top = Pt(2); tf.margin_bottom = Pt(2)
    bc = bullet_color or BROWN
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        p.space_after = Pt(4)
        r0 = p.add_run()
        r0.text = bullet_glyph
        r0.font.name = "Calibri"
        r0.font.size = Pt(size)
        r0.font.bold = True
        r0.font.color.rgb = bc
        if bold_first_word and " " in item:
            head, _, tail = item.partition(" ")
            r1 = p.add_run(); r1.text = head + " "
            r1.font.name = "Calibri"; r1.font.size = Pt(size)
            r1.font.bold = True; r1.font.color.rgb = color
            r2 = p.add_run(); r2.text = tail
            r2.font.name = "Calibri"; r2.font.size = Pt(size)
            r2.font.color.rgb = color
        else:
            r1 = p.add_run(); r1.text = item
            r1.font.name = "Calibri"; r1.font.size = Pt(size)
            r1.font.color.rgb = color
    return tb


def add_rounded_card(slide, left, top, width, height, *,
                     fill=CARD_BG, line=DIVIDER, line_width=0.75):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height
    )
    shape.adjustments[0] = 0.08
    set_fill(shape, fill)
    set_line(shape, line, line_width)
    if shape.has_text_frame:
        shape.text_frame.clear()
    return shape


def add_speaker_notes(slide, text):
    notes_tf = slide.notes_slide.notes_text_frame
    notes_tf.clear()
    p = notes_tf.paragraphs[0]
    run = p.add_run()
    run.text = text
    run.font.name = "Calibri"
    run.font.size = Pt(11)


def set_slide_background(slide, rgb):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = rgb


# ---------------------------------------------------------------------------
# Dairy-themed icon discs
# ---------------------------------------------------------------------------
def add_icon_disc(slide, cx, cy, diameter, glyph, *,
                  fill=BROWN, glyph_color=GOLD, glyph_size=18, glyph_bold=True):
    """A circular badge with a single glyph (Unicode char)."""
    disc = slide.shapes.add_shape(
        MSO_SHAPE.OVAL,
        cx - diameter / 2, cy - diameter / 2,
        diameter, diameter
    )
    set_fill(disc, fill); set_line(disc, None)
    tf = disc.text_frame
    tf.margin_left = Pt(0); tf.margin_right = Pt(0)
    tf.margin_top = Pt(0); tf.margin_bottom = Pt(0)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    set_text(tf, glyph, size=glyph_size, bold=glyph_bold,
             color=glyph_color, align=PP_ALIGN.CENTER)
    return disc


def add_image_placeholder(slide, left, top, width, height, label):
    """A cream rectangle reading 'Image: <label>' for later real photos."""
    ph = add_rounded_card(slide, left, top, width, height,
                          fill=PLACEHOLDER, line=DIVIDER)
    tf = ph.text_frame
    tf.margin_left = Pt(8); tf.margin_right = Pt(8)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    set_text(tf, "📷  Image: " + label,
             size=12, italic=True, color=MUTED, align=PP_ALIGN.CENTER)
    return ph


def add_corner_motif(slide):
    """Small wheat-leaf decorative motif in the bottom-right corner."""
    # tiny golden leaf cluster (3 small triangles)
    base_x = SLIDE_W - Inches(0.55)
    base_y = SLIDE_H - Inches(0.55)
    for dx in (-0.12, 0.0, 0.12):
        leaf = slide.shapes.add_shape(
            MSO_SHAPE.ISOSCELES_TRIANGLE,
            base_x + Inches(dx), base_y - Inches(0.18),
            Inches(0.08), Inches(0.18)
        )
        set_fill(leaf, GOLD); set_line(leaf, None)
    # dot at base
    dot = slide.shapes.add_shape(
        MSO_SHAPE.OVAL,
        base_x - Inches(0.04), base_y - Inches(0.02),
        Inches(0.10), Inches(0.10)
    )
    set_fill(dot, BROWN); set_line(dot, None)


# ---------------------------------------------------------------------------
# Master chrome
# ---------------------------------------------------------------------------
def add_chrome(slide, page_no, total, title=None):
    set_slide_background(slide, CREAM)
    # Top accent bar (brown)
    strip = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, 0, 0, SLIDE_W, Inches(0.18)
    )
    set_fill(strip, BROWN); set_line(strip, None)
    # Gold underline
    under = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, 0, Inches(0.18), SLIDE_W, Inches(0.04)
    )
    set_fill(under, GOLD); set_line(under, None)

    # Footer divider
    fd = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0.5), Inches(7.05),
        Inches(12.333), Emu(9525)
    )
    set_fill(fd, DIVIDER); set_line(fd, None)

    # Footer left -- project label
    add_textbox(slide, Inches(0.5), Inches(7.12), Inches(8.0), Inches(0.3),
                PROJECT_NAME, size=10, color=MUTED)
    add_textbox(slide, Inches(8.6), Inches(7.12), Inches(4.2), Inches(0.3),
                f"{AUTHOR_FOOTER}        {page_no} / {total}",
                size=10, color=MUTED, align=PP_ALIGN.RIGHT)

    # Title bar
    if title is not None:
        add_textbox(slide, Inches(0.6), Inches(0.4), Inches(11.5), Inches(0.7),
                    title, size=28, bold=True, color=DEEP_BROWN)
        # gold accent dash under the title
        dash = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE, Inches(0.6), Inches(1.05),
            Inches(0.6), Emu(38100)
        )
        set_fill(dash, GOLD); set_line(dash, None)

    add_corner_motif(slide)


# ---------------------------------------------------------------------------
# Slide 1 — Title
# ---------------------------------------------------------------------------
def slide_title(prs, total):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide, CREAM)

    # Top brown band (60%)
    band = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, 0, 0, SLIDE_W, Inches(4.5)
    )
    set_fill(band, BROWN); set_line(band, None)
    # Gold accent line
    line = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, 0, Inches(4.5), SLIDE_W, Inches(0.06)
    )
    set_fill(line, GOLD); set_line(line, None)

    # Project name
    add_textbox(slide, Inches(0.8), Inches(1.3), Inches(11.7), Inches(1.0),
                "DairyBot", size=72, bold=True, color=CREAM)
    # tagline
    add_textbox(slide, Inches(0.8), Inches(2.5), Inches(11.7), Inches(1.0),
                "A Multi-Specialist Retrieval-Augmented Conversational",
                size=24, color=CREAM)
    add_textbox(slide, Inches(0.8), Inches(2.95), Inches(11.7), Inches(1.0),
                "Assistant for the Indian Dairy Supply Chain",
                size=24, color=CREAM)
    # subtitle pill
    pill = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(3.85),
        Inches(3.6), Inches(0.45)
    )
    pill.adjustments[0] = 0.5
    set_fill(pill, GOLD); set_line(pill, None)
    pt = pill.text_frame
    pt.margin_left = Pt(8); pt.margin_right = Pt(8)
    pt.margin_top = Pt(2); pt.margin_bottom = Pt(2)
    set_text(pt, "BTP-2 Report",
             size=14, bold=True, color=DEEP_BROWN, align=PP_ALIGN.CENTER)

    # Bottom block
    add_textbox(slide, Inches(0.8), Inches(5.1), Inches(8.5), Inches(0.4),
                "Submitted by", size=12, color=MUTED)
    add_textbox(slide, Inches(0.8), Inches(5.4), Inches(8.5), Inches(0.5),
                "Divyesh V. Jawkhede   ·   Roll No. 22AG36027",
                size=20, bold=True, color=DEEP_BROWN)
    add_textbox(slide, Inches(0.8), Inches(5.85), Inches(8.5), Inches(0.4),
                "Dual Degree, Agricultural and Food Engineering",
                size=14, color=BROWN)
    add_textbox(slide, Inches(0.8), Inches(6.3), Inches(8.5), Inches(0.4),
                "Supervisor", size=12, color=MUTED)
    add_textbox(slide, Inches(0.8), Inches(6.6), Inches(8.5), Inches(0.4),
                "Prof. Brajesh Kumar Panda   ·   IIT Kharagpur",
                size=16, bold=True, color=DEEP_BROWN)

    # Logo
    logo_path = Path(__file__).parent / "iit_kgp_logo.png"
    if logo_path.exists():
        slide.shapes.add_picture(
            str(logo_path),
            Inches(10.6), Inches(5.1),
            width=Inches(2.0), height=Inches(2.0)
        )
    else:
        ph = add_rounded_card(slide, Inches(10.6), Inches(5.1),
                              Inches(2.0), Inches(2.0),
                              fill=PLACEHOLDER, line=DIVIDER)
        ph.text_frame.margin_left = Pt(6); ph.text_frame.margin_right = Pt(6)
        ph.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        set_text(ph.text_frame, "Institution Logo",
                 size=12, color=MUTED, align=PP_ALIGN.CENTER)

    add_textbox(slide, Inches(0.8), Inches(7.1), Inches(11.7), Inches(0.3),
                "Spring 2025–26 Session", size=11, color=MUTED)

    add_speaker_notes(slide,
        "Open with one sentence: 'DairyBot is a nine-specialist conversational "
        "assistant for the Indian dairy supply chain, built end to end as my "
        "dual-degree project.' Acknowledge Prof. Panda. Mention the talk will "
        "cover the problem, the approach, the architecture, and what was "
        "actually built and tested."
    )


# ---------------------------------------------------------------------------
# Slide 2 — Agenda
# ---------------------------------------------------------------------------
def slide_agenda(prs, total, page_no):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(slide, page_no, total, "What we will cover")

    items = [
        ("1", "Why this matters",     "The information gap on Indian dairy farms"),
        ("2", "What DairyBot is",     "Nine specialists in one chat window"),
        ("3", "How it works",         "Architecture, models, and the live web"),
        ("4", "Your journey",         "Normal mode and Deep Research mode"),
        ("5", "What's inside",        "Tech stack, pipeline, achievements"),
        ("6", "Did it work?",         "Evaluation, comparisons, results"),
        ("7", "Hard parts solved",    "Challenges and lessons learned"),
        ("8", "What's next",          "Future scope and closing thoughts"),
    ]
    card_w = Inches(5.6); card_h = Inches(0.75)
    col_x = [Inches(0.8), Inches(7.0)]
    row_y = [Inches(1.5), Inches(2.45), Inches(3.4), Inches(4.35)]
    for idx, (num, title, sub) in enumerate(items):
        col = idx // 4
        row = idx % 4
        x = col_x[col]; y = row_y[row]
        add_rounded_card(slide, x, y, card_w, card_h, fill=CARD_BG,
                         line=DIVIDER, line_width=0.5)
        add_icon_disc(slide, x + Inches(0.4), y + Inches(0.38),
                      Inches(0.5), num, fill=BROWN, glyph_color=CREAM,
                      glyph_size=14)
        add_textbox(slide, x + Inches(0.85), y + Inches(0.08),
                    card_w - Inches(1.0), Inches(0.32),
                    title, size=15, bold=True, color=DEEP_BROWN)
        add_textbox(slide, x + Inches(0.85), y + Inches(0.40),
                    card_w - Inches(1.0), Inches(0.32),
                    sub, size=11, color=BROWN)

    add_textbox(slide, Inches(0.8), Inches(5.6), Inches(11.7), Inches(0.4),
                "About fifteen minutes total — feel free to interrupt for questions.",
                size=13, italic=True, color=MUTED)

    add_speaker_notes(slide,
        "Walk through the agenda quickly. Tell the panel where the talk is "
        "going so they can map your later points back to this list."
    )


# ---------------------------------------------------------------------------
# Slide 3 — Introduction
# ---------------------------------------------------------------------------
def slide_introduction(prs, total, page_no):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(slide, page_no, total, "What is DairyBot, in one line?")

    add_textbox(slide, Inches(0.8), Inches(1.5), Inches(11.7), Inches(1.0),
                "Nine dairy experts in one chat window — every answer backed by a real source.",
                size=28, bold=True, color=DEEP_BROWN)

    add_textbox(slide, Inches(0.8), Inches(2.7), Inches(11.7), Inches(1.4),
                ("DairyBot is an AI assistant designed specifically for the Indian dairy supply "
                 "chain. It routes each question to one of nine connected specialists — from herd "
                 "& welfare through to breeding — and uses a hybrid retrieval pipeline to back "
                 "the answer with a real document. A safety perimeter outside the language "
                 "model defers clinical animal-health decisions to a registered veterinarian."),
                size=15, color=TEXT)

    tiles = [
        ("9",     "specialists",  "one per stage of the chain"),
        ("EN/HI", "bilingual",    "translated end to end"),
        ("6",     "calculators",  "for quantitative decisions"),
        ("Real",  "citations",    "every link resolves on click"),
    ]
    tile_w = Inches(2.85); tile_h = Inches(1.7); gap = Inches(0.15)
    start_x = Inches(0.8); y = Inches(4.5)
    for i, (num, label, sub) in enumerate(tiles):
        x = start_x + i * (tile_w + gap)
        add_rounded_card(slide, x, y, tile_w, tile_h, fill=CARD_BG,
                         line=DIVIDER, line_width=0.5)
        strip = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE, x, y, Inches(0.10), tile_h
        )
        set_fill(strip, GOLD); set_line(strip, None)
        add_textbox(slide, x + Inches(0.25), y + Inches(0.18),
                    tile_w - Inches(0.4), Inches(0.55),
                    num, size=30, bold=True, color=DEEP_BROWN)
        add_textbox(slide, x + Inches(0.25), y + Inches(0.78),
                    tile_w - Inches(0.4), Inches(0.32),
                    label, size=15, bold=True, color=BROWN)
        add_textbox(slide, x + Inches(0.25), y + Inches(1.12),
                    tile_w - Inches(0.4), Inches(0.5),
                    sub, size=11, color=MUTED)

    add_speaker_notes(slide,
        "Lead with the one-line headline. The four tiles encode what makes "
        "DairyBot different: focused specialists, true bilingual support, "
        "built-in calculators, and citations that always resolve."
    )


# ---------------------------------------------------------------------------
# Slide 4 — The Problem
# ---------------------------------------------------------------------------
def slide_problem(prs, total, page_no):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(slide, page_no, total, "Why does Indian dairy need this?")

    # Left column
    add_textbox(slide, Inches(0.8), Inches(1.5), Inches(5.5), Inches(0.4),
                "Indian dairy at scale",
                size=18, bold=True, color=BROWN)

    stats = [
        ("~25%", "of global milk output — India is the world's largest producer"),
        ("~5%",  "of national GDP, tens of millions of livelihoods"),
        ("< 5",  "animals owned by the median Indian dairy farmer"),
    ]
    for i, (k, v) in enumerate(stats):
        y = Inches(2.0 + i * 1.05)
        add_rounded_card(slide, Inches(0.8), y, Inches(5.6),
                         Inches(0.95), fill=CARD_BG,
                         line=DIVIDER, line_width=0.5)
        add_textbox(slide, Inches(1.0), y + Inches(0.18), Inches(1.5),
                    Inches(0.65), k, size=24, bold=True, color=DEEP_BROWN)
        add_textbox(slide, Inches(2.55), y + Inches(0.22), Inches(3.7),
                    Inches(0.7), v, size=12, color=TEXT)

    # Right column
    add_textbox(slide, Inches(7.0), Inches(1.5), Inches(5.5), Inches(0.4),
                "Knowledge exists — access does not",
                size=18, bold=True, color=BROWN)

    add_textbox(slide, Inches(7.0), Inches(2.0), Inches(5.6), Inches(1.4),
                ("Regulators (FSSAI, BIS), industry research bodies (NDDB, ICAR, NDRI), "
                 "international standards (Codex, FAO), and peer-reviewed dairy science "
                 "all hold the relevant knowledge — but it is scattered, paywalled, "
                 "and unread by the people who need it."),
                size=12, color=TEXT)

    add_textbox(slide, Inches(7.0), Inches(3.6), Inches(5.6), Inches(0.4),
                "Where this hurts every day",
                size=14, bold=True, color=DEEP_BROWN)
    pain = [
        "A farmer at 6 AM cannot reach a veterinarian.",
        "An entrepreneur cannot read 50-page bulletins before placing an order.",
        "A cooperative officer cannot cross-check four PDFs in real time.",
    ]
    add_bullets(slide, Inches(7.0), Inches(4.0), Inches(5.6), Inches(2.0),
                pain, size=12, color=TEXT, bullet_color=GOLD)

    callout = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(6.2),
        Inches(11.7), Inches(0.65)
    )
    callout.adjustments[0] = 0.3
    set_fill(callout, BROWN); set_line(callout, None)
    ct = callout.text_frame
    ct.margin_left = Pt(12); ct.margin_right = Pt(12)
    ct.vertical_anchor = MSO_ANCHOR.MIDDLE
    set_text(ct,
        "The bottleneck is not knowledge in the world. It is access to that knowledge at the right moment by the right person.",
        size=14, bold=True, color=CREAM, align=PP_ALIGN.CENTER)

    add_speaker_notes(slide,
        "Frame in two halves: the scale on the left, the access gap on the right. "
        "Land the bottom callout slowly — it is the line the rest of the talk "
        "argues against."
    )


# ---------------------------------------------------------------------------
# Slide 5 — Objectives
# ---------------------------------------------------------------------------
def slide_objectives(prs, total, page_no):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(slide, page_no, total, "What we set out to build")

    add_textbox(slide, Inches(0.8), Inches(1.4), Inches(11.7), Inches(0.5),
                "Six concrete goals shaped every design decision in the project.",
                size=15, italic=True, color=MUTED)

    objectives = [
        ("01", "Nine-specialist routing",
         "An architecture that mirrors the actual structure of the Indian dairy chain."),
        ("02", "Real, citable sources",
         "Every answer anchored to a real document — never an invented URL."),
        ("03", "Currency by retrieval",
         "Curated corpus + restricted live web, not training-time knowledge."),
        ("04", "India-anchored framing",
         "Indian regulators surface ahead of foreign material when both exist."),
        ("05", "Bilingual, end to end",
         "English and Hindi treated as first-class users."),
        ("06", "Safety perimeter outside the LLM",
         "Vet-deferral and out-of-domain checks immune to prompt injection."),
    ]
    card_w = Inches(3.85); card_h = Inches(1.85); gap = Inches(0.18)
    start_x = Inches(0.6); start_y = Inches(2.0)
    for i, (num, title, body) in enumerate(objectives):
        col = i % 3; row = i // 3
        x = start_x + col * (card_w + gap)
        y = start_y + row * (card_h + gap)
        add_rounded_card(slide, x, y, card_w, card_h,
                         fill=CARD_BG, line=DIVIDER, line_width=0.5)
        band = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE, x + Inches(0.2), y + Inches(0.18),
            Inches(0.6), Inches(0.4)
        )
        band.adjustments[0] = 0.4
        set_fill(band, BROWN); set_line(band, None)
        bt = band.text_frame
        bt.margin_left = Pt(0); bt.margin_right = Pt(0)
        bt.margin_top = Pt(0); bt.margin_bottom = Pt(0)
        bt.vertical_anchor = MSO_ANCHOR.MIDDLE
        set_text(bt, num, size=11, bold=True, color=GOLD,
                 align=PP_ALIGN.CENTER)
        add_textbox(slide, x + Inches(0.95), y + Inches(0.18),
                    card_w - Inches(1.1), Inches(0.45),
                    title, size=15, bold=True, color=DEEP_BROWN)
        add_textbox(slide, x + Inches(0.25), y + Inches(0.75),
                    card_w - Inches(0.5), card_h - Inches(0.85),
                    body, size=11, color=TEXT)

    add_speaker_notes(slide,
        "Read out the three on top, then the three on the bottom. Mention that "
        "each objective maps to a design decision shown in the slides ahead."
    )


# ---------------------------------------------------------------------------
# Slide 6 — Background / existing solutions
# ---------------------------------------------------------------------------
def slide_background(prs, total, page_no):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(slide, page_no, total, "Why generic AI is not enough")

    add_textbox(slide, Inches(0.8), Inches(1.4), Inches(11.7), Inches(0.5),
                ("Generic chatbots are fluent — but four specific weaknesses make them "
                 "unsuitable as the primary advisor for a dairy operation."),
                size=14, italic=True, color=MUTED)

    left_x = Inches(0.6); right_x = Inches(6.95)
    col_w = Inches(5.85)

    head_l = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, left_x, Inches(2.05),
        col_w, Inches(0.45)
    )
    head_l.adjustments[0] = 0.25
    set_fill(head_l, TERRACOTTA); set_line(head_l, None)
    set_text(head_l.text_frame, "  Generic chatbot — limitations",
             size=14, bold=True, color=CREAM)

    head_r = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, right_x, Inches(2.05),
        col_w, Inches(0.45)
    )
    head_r.adjustments[0] = 0.25
    set_fill(head_r, SAGE); set_line(head_r, None)
    set_text(head_r.text_frame, "  DairyBot's response",
             size=14, bold=True, color=CREAM)

    pairs = [
        ("Not current",      "Knows only training-time data; blind to new rules.",
         "Currency by retrieval", "Curated corpus + restricted live-web layer."),
        ("Invented sources", "Produces plausible URLs that 404 on click.",
         "Honest citations",      "Every source is real; if no source, no source shown."),
        ("Foreign framing",  "Defaults to USDA / EU norms instead of FSSAI / BIS.",
         "India-anchored",        "Indian regulators rank ahead of foreign material."),
        ("No safety boundary","Will prescribe medicines a vet should call.",
         "Outside the LLM",       "Vet-deferral enforced in code, immune to prompts."),
    ]
    row_h = Inches(0.95)
    for i, (lt, lb, rt, rb) in enumerate(pairs):
        y = Inches(2.65) + i * (row_h + Inches(0.08))
        add_rounded_card(slide, left_x, y, col_w, row_h,
                         fill=BAD_BG, line=DIVIDER, line_width=0.5)
        add_textbox(slide, left_x + Inches(0.25), y + Inches(0.10),
                    col_w - Inches(0.5), Inches(0.32),
                    lt, size=13, bold=True, color=TERRACOTTA)
        add_textbox(slide, left_x + Inches(0.25), y + Inches(0.42),
                    col_w - Inches(0.5), row_h - Inches(0.5),
                    lb, size=11, color=TEXT)
        add_rounded_card(slide, right_x, y, col_w, row_h,
                         fill=GOOD_BG, line=DIVIDER, line_width=0.5)
        add_textbox(slide, right_x + Inches(0.25), y + Inches(0.10),
                    col_w - Inches(0.5), Inches(0.32),
                    rt, size=13, bold=True, color=SAGE)
        add_textbox(slide, right_x + Inches(0.25), y + Inches(0.42),
                    col_w - Inches(0.5), row_h - Inches(0.5),
                    rb, size=11, color=TEXT)

    add_speaker_notes(slide,
        "Walk down the four pairs. Left = generic chatbot's failure; right = "
        "the DairyBot principle that fixes it."
    )


# ---------------------------------------------------------------------------
# Slide 7 — Proposed Solution (REWRITTEN: creative one-pager)
# ---------------------------------------------------------------------------
def slide_proposed_solution(prs, total, page_no):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(slide, page_no, total,
               "DairyBot in one picture: a team of nine experts in your pocket")

    add_textbox(slide, Inches(0.8), Inches(1.35), Inches(11.7), Inches(0.4),
                "You ask once; the right specialist answers — with a real source you can open.",
                size=14, italic=True, color=MUTED)

    # ----- LEFT HALF: hub-and-spoke conceptual visual -----
    panel_l = add_rounded_card(slide, Inches(0.55), Inches(1.85),
                               Inches(7.05), Inches(4.0),
                               fill=CARD_BG, line=DIVIDER, line_width=0.5)
    add_textbox(slide, Inches(0.8), Inches(1.95), Inches(6.6), Inches(0.4),
                "How a question travels", size=14, bold=True, color=BROWN)

    # User node (left)
    user_cx = Inches(1.35); user_cy = Inches(3.85)
    add_icon_disc(slide, user_cx, user_cy, Inches(0.95), "👤",
                  fill=GOLD, glyph_color=DEEP_BROWN, glyph_size=24)
    add_textbox(slide, Inches(0.55), Inches(4.4), Inches(1.6), Inches(0.32),
                "You ask", size=11, bold=True, color=DEEP_BROWN,
                align=PP_ALIGN.CENTER)
    add_textbox(slide, Inches(0.55), Inches(4.7), Inches(1.6), Inches(0.32),
                "(EN or HI)", size=10, color=MUTED, align=PP_ALIGN.CENTER)

    # Central DairyBot brain
    brain_cx = Inches(3.95); brain_cy = Inches(3.85)
    brain = slide.shapes.add_shape(
        MSO_SHAPE.OVAL,
        brain_cx - Inches(0.85), brain_cy - Inches(0.85),
        Inches(1.7), Inches(1.7)
    )
    set_fill(brain, BROWN); set_line(brain, GOLD, 2.0)
    bt = brain.text_frame
    bt.margin_left = Pt(0); bt.margin_right = Pt(0)
    bt.margin_top = Pt(0); bt.margin_bottom = Pt(0)
    bt.vertical_anchor = MSO_ANCHOR.MIDDLE
    set_text(bt, "DairyBot",
             size=15, bold=True, color=CREAM, align=PP_ALIGN.CENTER)
    add_paragraph(bt, "router + brain", size=10, color=GOLD,
                  align=PP_ALIGN.CENTER, space_before=2)

    # Arrow user -> brain
    a1 = slide.shapes.add_connector(1, user_cx + Inches(0.48), user_cy,
                                    brain_cx - Inches(0.85), brain_cy)
    a1.line.color.rgb = BROWN; a1.line.width = Pt(2)

    # 9 specialists in a 3x3 grid on the right of the panel
    specs = [
        "Herd & Welfare", "Nutrition & Fodder", "Milking & Hygiene",
        "Cold Chain", "Process Engineer", "Quality & Safety",
        "Packaging", "Sustainability", "Breeding",
    ]
    grid_x = Inches(5.25); grid_y = Inches(2.20)
    cell_w = Inches(0.72); cell_h = Inches(0.55)
    cell_gap = Inches(0.06)
    for idx, name in enumerate(specs):
        c = idx % 3; r = idx // 3
        x = grid_x + c * (cell_w + cell_gap)
        y = grid_y + r * (cell_h + cell_gap)
        cell = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE, x, y, cell_w, cell_h
        )
        cell.adjustments[0] = 0.3
        set_fill(cell, SOFT_CARD); set_line(cell, GOLD, 0.5)
        ct = cell.text_frame
        ct.margin_left = Pt(2); ct.margin_right = Pt(2)
        ct.margin_top = Pt(2); ct.margin_bottom = Pt(2)
        ct.word_wrap = True; ct.vertical_anchor = MSO_ANCHOR.MIDDLE
        set_text(ct, name, size=8, bold=True, color=DEEP_BROWN,
                 align=PP_ALIGN.CENTER)
    # arrow brain -> grid
    a2 = slide.shapes.add_connector(1, brain_cx + Inches(0.85), brain_cy,
                                    grid_x - Inches(0.05),
                                    grid_y + Inches(0.85))
    a2.line.color.rgb = BROWN; a2.line.width = Pt(2)

    # Caption under brain
    add_textbox(slide, Inches(2.8), Inches(4.85),
                Inches(2.4), Inches(0.3),
                "picks the right expert", size=10, italic=True, color=MUTED,
                align=PP_ALIGN.CENTER)

    # Bottom of left panel: small reassurance row
    rea = add_rounded_card(slide, Inches(0.75), Inches(5.20),
                           Inches(6.6), Inches(0.55),
                           fill=GOOD_BG, line=SAGE, line_width=0.5)
    add_textbox(slide, Inches(0.95), Inches(5.30), Inches(6.3), Inches(0.4),
                "Every reply carries clickable, real sources — opened in one tap.",
                size=11, bold=True, color=DEEP_BROWN, align=PP_ALIGN.CENTER)

    # ----- RIGHT HALF: three promise pillars -----
    panel_r = add_rounded_card(slide, Inches(7.78), Inches(1.85),
                               Inches(5.0), Inches(4.0),
                               fill=CARD_BG, line=DIVIDER, line_width=0.5)
    add_textbox(slide, Inches(8.0), Inches(1.95), Inches(4.6), Inches(0.4),
                "Three promises to the user",
                size=14, bold=True, color=BROWN)

    promises = [
        ("◆", "One question, the right expert",
         "Nine specialists, not a single chatbot. Routing in milliseconds."),
        ("✓", "Real sources, never invented",
         "Every link resolves; Indian regulators rank ahead of foreign sites."),
        ("ॐ", "Your language, your context",
         "English and Hindi end-to-end, with India-first defaults."),
    ]
    py = Inches(2.40)
    for icon, title, body in promises:
        add_icon_disc(slide, Inches(8.25), py + Inches(0.42),
                      Inches(0.55), icon,
                      fill=GOLD, glyph_color=DEEP_BROWN, glyph_size=18)
        add_textbox(slide, Inches(8.7), py + Inches(0.10),
                    Inches(4.0), Inches(0.32),
                    title, size=13, bold=True, color=DEEP_BROWN)
        add_textbox(slide, Inches(8.7), py + Inches(0.42),
                    Inches(4.0), Inches(0.7),
                    body, size=10, color=TEXT)
        py += Inches(1.10)

    # ----- BOTTOM banner (punchline) -----
    banner = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.55), Inches(6.0),
        Inches(12.23), Inches(0.85)
    )
    banner.adjustments[0] = 0.2
    set_fill(banner, BROWN); set_line(banner, GOLD, 1.5)
    bt = banner.text_frame
    bt.margin_left = Pt(14); bt.margin_right = Pt(14)
    bt.margin_top = Pt(8); bt.margin_bottom = Pt(8)
    bt.vertical_anchor = MSO_ANCHOR.MIDDLE
    set_text(bt,
        "From hours of searching across PDFs and websites to a vet-grade answer in seconds.",
        size=16, bold=True, color=CREAM, align=PP_ALIGN.CENTER)

    add_speaker_notes(slide,
        "Walk left to right. The hub-and-spoke shows the user → DairyBot → "
        "right specialist flow. The right panel translates the architecture "
        "into three promises a non-technical reviewer can verify in the demo. "
        "Land the bottom banner as the slide's punchline."
    )


# ---------------------------------------------------------------------------
# Slide 8 — User Journey: Normal Mode (NEW)
# ---------------------------------------------------------------------------
def slide_journey_normal(prs, total, page_no):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(slide, page_no, total,
               "Your journey: a normal question")

    # Example
    ex = add_rounded_card(slide, Inches(0.55), Inches(1.30),
                          Inches(12.23), Inches(0.6),
                          fill=SOFT_CARD, line=GOLD, line_width=0.75)
    et = ex.text_frame
    et.margin_left = Pt(14); et.margin_right = Pt(14)
    et.vertical_anchor = MSO_ANCHOR.MIDDLE
    set_text(et,
        "Example   ❝  How often should I clean the milking machine?  ❞",
        size=14, italic=True, color=DEEP_BROWN, align=PP_ALIGN.CENTER)

    # Six-step horizontal flow with cards + arrows
    steps = [
        ("👤", "1. You ask",
         "in plain English or Hindi"),
        ("🎯", "2. Right expert picked",
         "Milking & Hygiene specialist"),
        ("📚", "3. Search the library",
         "curated FSSAI / NDDB / NDRI passages"),
        ("⭐", "4. Best passages chosen",
         "smart re-ranking sharpens the top"),
        ("💬", "5. Answer is written",
         "in the expert's voice, plain language"),
        ("🔗", "6. Sources shown",
         "every link is real and clickable"),
    ]
    card_w = Inches(1.95); card_h = Inches(2.05); gap = Inches(0.10)
    start_x = Inches(0.55); y = Inches(2.20)
    for i, (icon, title, body) in enumerate(steps):
        x = start_x + i * (card_w + gap)
        add_rounded_card(slide, x, y, card_w, card_h,
                         fill=CARD_BG, line=BROWN, line_width=1.0)
        # icon
        add_icon_disc(slide, x + card_w / 2, y + Inches(0.55),
                      Inches(0.7), icon,
                      fill=GOLD, glyph_color=DEEP_BROWN, glyph_size=22)
        # title
        add_textbox(slide, x + Inches(0.05), y + Inches(1.05),
                    card_w - Inches(0.1), Inches(0.45),
                    title, size=12, bold=True, color=DEEP_BROWN,
                    align=PP_ALIGN.CENTER)
        # body
        add_textbox(slide, x + Inches(0.1), y + Inches(1.45),
                    card_w - Inches(0.2), Inches(0.55),
                    body, size=10, color=TEXT, align=PP_ALIGN.CENTER)
        # arrow to next
        if i < len(steps) - 1:
            ax1 = x + card_w
            ax2 = x + card_w + gap
            ay = y + card_h / 2
            arr = slide.shapes.add_connector(1, ax1, ay, ax2, ay)
            arr.line.color.rgb = GOLD; arr.line.width = Pt(2)

    # Bottom strip — time + reassurance
    timer = add_rounded_card(slide, Inches(0.55), Inches(4.55),
                             Inches(5.95), Inches(1.15),
                             fill=GOOD_BG, line=SAGE, line_width=0.75)
    add_textbox(slide, Inches(0.75), Inches(4.65), Inches(5.5), Inches(0.4),
                "⏱   Total time", size=12, bold=True, color=SAGE)
    add_textbox(slide, Inches(0.75), Inches(4.95), Inches(5.5), Inches(0.7),
                "About 1 to 2 seconds — fast enough to feel instant.",
                size=15, bold=True, color=DEEP_BROWN)

    promise = add_rounded_card(slide, Inches(6.78), Inches(4.55),
                               Inches(6.0), Inches(1.15),
                               fill=SOFT_CARD, line=GOLD, line_width=0.75)
    add_textbox(slide, Inches(6.98), Inches(4.65), Inches(5.6), Inches(0.4),
                "✦   What you see at the end",
                size=12, bold=True, color=BROWN)
    add_textbox(slide, Inches(6.98), Inches(4.95), Inches(5.6), Inches(0.7),
                "A specialist-shaped answer + a side panel of clickable real sources.",
                size=13, color=TEXT)

    # Bottom strip — analogy
    callout = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.55), Inches(5.85),
        Inches(12.23), Inches(0.85)
    )
    callout.adjustments[0] = 0.18
    set_fill(callout, BROWN); set_line(callout, None)
    bt = callout.text_frame
    bt.margin_left = Pt(14); bt.margin_right = Pt(14)
    bt.vertical_anchor = MSO_ANCHOR.MIDDLE
    set_text(bt,
        "Think of it as walking into a dairy library where the right librarian instantly hands you the exact paragraph you need.",
        size=14, italic=True, color=CREAM, align=PP_ALIGN.CENTER)

    add_speaker_notes(slide,
        "This is the everyday path. Read the example out loud, then walk "
        "across the six cards. End on the timer card to show this is "
        "interactive-fast. Use the analogy at the bottom for non-technical "
        "panel members."
    )


# ---------------------------------------------------------------------------
# Slide 9 — User Journey: Deep Research Mode (NEW)
# ---------------------------------------------------------------------------
def slide_journey_deep(prs, total, page_no):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(slide, page_no, total,
               "Your journey: when you need the very latest answer")

    # Example
    ex = add_rounded_card(slide, Inches(0.55), Inches(1.30),
                          Inches(12.23), Inches(0.6),
                          fill=SOFT_CARD, line=GOLD, line_width=0.75)
    et = ex.text_frame
    et.margin_left = Pt(14); et.margin_right = Pt(14)
    et.vertical_anchor = MSO_ANCHOR.MIDDLE
    set_text(et,
        "Example   ❝  What is the new FSSAI rule for milk packaging in 2026?  ❞",
        size=14, italic=True, color=DEEP_BROWN, align=PP_ALIGN.CENTER)

    # Trigger row above the flow
    trig_l = add_rounded_card(slide, Inches(0.55), Inches(2.05),
                              Inches(6.0), Inches(0.65),
                              fill=GOOD_BG, line=SAGE, line_width=0.5)
    add_textbox(slide, Inches(0.75), Inches(2.13), Inches(5.6), Inches(0.5),
                "①   You click  Deep Research  before sending",
                size=12, bold=True, color=SAGE)
    trig_r = add_rounded_card(slide, Inches(6.78), Inches(2.05),
                              Inches(6.0), Inches(0.65),
                              fill=GOOD_BG, line=SAGE, line_width=0.5)
    add_textbox(slide, Inches(6.98), Inches(2.13), Inches(5.6), Inches(0.5),
                "②   OR  DairyBot detects low confidence and triggers it",
                size=12, bold=True, color=SAGE)

    # Six-step flow with the third step being the live-web branch
    steps = [
        ("👤", "1. You ask",
         "with Deep Research on"),
        ("🎯", "2. Right expert picked",
         "as in normal mode"),
        ("🌐", "3. Live web fetched",
         "Tavily on a trusted dairy allowlist"),
        ("🇮🇳", "4. Indian sources first",
         "FSSAI / NDDB / BIS ranked higher"),
        ("💬", "5. Answer is written",
         "with the freshest passages"),
        ("🔗", "6. Live links shown",
         "ahead of the local-corpus links"),
    ]
    card_w = Inches(1.95); card_h = Inches(2.05); gap = Inches(0.10)
    start_x = Inches(0.55); y = Inches(2.95)
    for i, (icon, title, body) in enumerate(steps):
        x = start_x + i * (card_w + gap)
        is_web = (i == 2 or i == 3)
        edge = TERRACOTTA if is_web else BROWN
        fill = SOFT_CARD if is_web else CARD_BG
        add_rounded_card(slide, x, y, card_w, card_h,
                         fill=fill, line=edge, line_width=1.0)
        add_icon_disc(slide, x + card_w / 2, y + Inches(0.55),
                      Inches(0.7), icon,
                      fill=(TERRACOTTA if is_web else GOLD),
                      glyph_color=(CREAM if is_web else DEEP_BROWN),
                      glyph_size=22)
        add_textbox(slide, x + Inches(0.05), y + Inches(1.05),
                    card_w - Inches(0.1), Inches(0.45),
                    title, size=12, bold=True, color=DEEP_BROWN,
                    align=PP_ALIGN.CENTER)
        add_textbox(slide, x + Inches(0.1), y + Inches(1.45),
                    card_w - Inches(0.2), Inches(0.55),
                    body, size=10, color=TEXT, align=PP_ALIGN.CENTER)
        if i < len(steps) - 1:
            ax1 = x + card_w; ax2 = x + card_w + gap
            ay = y + card_h / 2
            arr = slide.shapes.add_connector(1, ax1, ay, ax2, ay)
            arr.line.color.rgb = (TERRACOTTA if (i == 1 or i == 2 or i == 3)
                                  else GOLD)
            arr.line.width = Pt(2)
            if i in (1, 2, 3):
                set_dashed(arr)

    # Bottom strip — timer
    timer = add_rounded_card(slide, Inches(0.55), Inches(5.30),
                             Inches(5.95), Inches(1.15),
                             fill=BAD_BG, line=TERRACOTTA, line_width=0.75)
    add_textbox(slide, Inches(0.75), Inches(5.40), Inches(5.5), Inches(0.4),
                "⏱   Total time", size=12, bold=True, color=TERRACOTTA)
    add_textbox(slide, Inches(0.75), Inches(5.70), Inches(5.5), Inches(0.7),
                "12 to 25 seconds — visibly indicated in the chat.",
                size=15, bold=True, color=DEEP_BROWN)

    promise = add_rounded_card(slide, Inches(6.78), Inches(5.30),
                               Inches(6.0), Inches(1.15),
                               fill=SOFT_CARD, line=GOLD, line_width=0.75)
    add_textbox(slide, Inches(6.98), Inches(5.40), Inches(5.6), Inches(0.4),
                "✦   What you see at the end",
                size=12, bold=True, color=BROWN)
    add_textbox(slide, Inches(6.98), Inches(5.70), Inches(5.6), Inches(0.7),
                "Fresh-from-the-internet sources at the top of the references panel.",
                size=13, color=TEXT)

    # Bottom callout
    callout = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.55), Inches(6.55),
        Inches(12.23), Inches(0.50)
    )
    callout.adjustments[0] = 0.3
    set_fill(callout, BROWN); set_line(callout, None)
    bt = callout.text_frame
    bt.margin_left = Pt(14); bt.margin_right = Pt(14)
    bt.vertical_anchor = MSO_ANCHOR.MIDDLE
    set_text(bt,
        "The slower wait is part of the contract — the UI says \"searching live web sources\" so the user knows why.",
        size=12, italic=True, color=CREAM, align=PP_ALIGN.CENTER)

    add_speaker_notes(slide,
        "This is the path for regulation-sensitive or very recent questions. "
        "Point out the two trigger paths at the top, then walk across the "
        "flow noting the terracotta-coloured live-web steps. End on the "
        "timer to show the trade-off is visible to the user."
    )


# ---------------------------------------------------------------------------
# Slide 10 — System Architecture
# ---------------------------------------------------------------------------
def slide_architecture(prs, total, page_no):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(slide, page_no, total, "How DairyBot is built — three tiers")

    add_textbox(slide, Inches(0.8), Inches(1.4), Inches(11.7), Inches(0.5),
                ("A classic three-tier web app glued together by a retrieval-augmented "
                 "pipeline. Every layer is swappable."),
                size=14, italic=True, color=MUTED)

    tiers = [
        (
            "Browser tier",
            "Single-page application",
            ["React 19", "Vite", "Tailwind CSS",
             "Framer Motion", "marked + DOMPurify"],
            BROWN,
        ),
        (
            "Application tier",
            "Python backend",
            ["FastAPI", "Pydantic", "CORS", "LangChain orchestration",
             "/chat · /calculate · /transcribe · /summarize"],
            DEEP_BROWN,
        ),
        (
            "Data and model tier",
            "Storage + ML services",
            ["Chroma vector store",
             "rank_bm25 lexical sidecar",
             "BAAI/bge-large-en-v1.5 embeddings",
             "Synthesis: llama-3.3-70b-versatile (Groq) → gemini-1.5-flash fallback",
             "Vision: pixtral-12b-2409 · Voice: whisper-large-v3-turbo · Live web: Tavily"],
            SAGE,
        ),
    ]

    tier_w = Inches(11.7); tier_h = Inches(1.55); gap = Inches(0.18)
    start_y = Inches(2.05)
    centres_y = []
    for i, (title, sub, items, color) in enumerate(tiers):
        y = start_y + i * (tier_h + gap)
        add_rounded_card(slide, Inches(0.8), y, tier_w, tier_h,
                         fill=CARD_BG, line=color, line_width=1.25)
        strip = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE, Inches(0.8), y, Inches(0.2), tier_h
        )
        set_fill(strip, color); set_line(strip, None)
        add_textbox(slide, Inches(1.15), y + Inches(0.15), Inches(3.5),
                    Inches(0.4), title, size=16, bold=True, color=color)
        add_textbox(slide, Inches(1.15), y + Inches(0.55), Inches(3.5),
                    Inches(0.32), sub, size=11, italic=True, color=MUTED)
        chip_x = Inches(4.9); chip_y = y + Inches(0.18)
        cur_x = chip_x; cur_y = chip_y
        max_x = Inches(0.8) + tier_w - Inches(0.3)
        for chip in items:
            chip_w = Inches(0.18 + 0.085 * len(chip))
            if cur_x + chip_w > max_x:
                cur_x = chip_x
                cur_y += Inches(0.42)
            ch = slide.shapes.add_shape(
                MSO_SHAPE.ROUNDED_RECTANGLE, cur_x, cur_y,
                chip_w, Inches(0.34)
            )
            ch.adjustments[0] = 0.45
            set_fill(ch, CREAM); set_line(ch, color, 0.5)
            ct = ch.text_frame
            ct.margin_left = Pt(6); ct.margin_right = Pt(6)
            ct.margin_top = Pt(0); ct.margin_bottom = Pt(0)
            ct.vertical_anchor = MSO_ANCHOR.MIDDLE
            set_text(ct, chip, size=10, color=color, align=PP_ALIGN.CENTER)
            cur_x += chip_w + Inches(0.08)
        centres_y.append((y, y + tier_h))

    for i in range(len(tiers) - 1):
        y1 = centres_y[i][1]; y2 = centres_y[i + 1][0]
        a = slide.shapes.add_connector(1,
                                       Inches(6.65), y1,
                                       Inches(6.65), y2)
        a.line.color.rgb = BROWN; a.line.width = Pt(2)
        label_text = "HTTP / JSON" if i == 0 else "Python calls"
        add_textbox(slide, Inches(6.85), (y1 + y2) / 2 - Inches(0.18),
                    Inches(2.2), Inches(0.35), label_text,
                    size=10, color=MUTED)

    add_speaker_notes(slide,
        "No single black-box model does the heavy lifting — routing, "
        "retrieval, fusion, reranking, and safety all live in inspectable "
        "code. The LLM writes only on top of already-vetted passages."
    )


# ---------------------------------------------------------------------------
# Slide 11 — Key Features
# ---------------------------------------------------------------------------
def slide_features(prs, total, page_no):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(slide, page_no, total, "What you actually get — six features")

    add_textbox(slide, Inches(0.8), Inches(1.4), Inches(11.7), Inches(0.4),
                "Six features carry the entire user-visible value of the system.",
                size=14, italic=True, color=MUTED)

    features = [
        ("🐄", "Nine specialists",
         "Each stage of the dairy chain has its own expert, vocabulary, and tone."),
        ("🔎", "Hybrid retrieval",
         "Library search + keyword search, sharpened by a re-ranker."),
        ("🌐", "Deep Research (live web)",
         "Live search of trusted dairy sites; Indian regulators surface first."),
        ("✓",  "Honest citations",
         "Every reference is a real, clickable document. No invented URLs."),
        ("🛡", "Safety first",
         "Clinical animal-health questions are redirected to a registered vet."),
        ("🧮", "Six built-in calculators",
         "Ration, pasteurisation, SCC, cold-chain, adulteration, CIP."),
    ]
    card_w = Inches(3.85); card_h = Inches(2.0); gap = Inches(0.18)
    start_x = Inches(0.6); start_y = Inches(2.05)
    for i, (icon, title, body) in enumerate(features):
        col = i % 3; row = i // 3
        x = start_x + col * (card_w + gap)
        y = start_y + row * (card_h + gap)
        add_rounded_card(slide, x, y, card_w, card_h,
                         fill=CARD_BG, line=DIVIDER, line_width=0.5)
        add_icon_disc(slide, x + Inches(0.55), y + Inches(0.55),
                      Inches(0.65), icon,
                      fill=BROWN, glyph_color=GOLD, glyph_size=18)
        add_textbox(slide, x + Inches(1.05), y + Inches(0.30),
                    card_w - Inches(1.2), Inches(0.5),
                    title, size=15, bold=True, color=DEEP_BROWN)
        add_textbox(slide, x + Inches(0.25), y + Inches(0.95),
                    card_w - Inches(0.5), card_h - Inches(1.0),
                    body, size=11, color=TEXT)

    add_speaker_notes(slide,
        "Six cards, three on top and three on the bottom. Top row covers the "
        "intelligence; bottom row covers the trustworthiness and the "
        "out-of-the-box tools the user gets."
    )


# ---------------------------------------------------------------------------
# Slide 12 — Tech Stack (REWRITTEN)
# ---------------------------------------------------------------------------
def slide_tech_stack(prs, total, page_no):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(slide, page_no, total, "What powers DairyBot — six layers")

    add_textbox(slide, Inches(0.8), Inches(1.4), Inches(11.7), Inches(0.5),
                ("Like a dairy plant, the system has six working sections — each with one job, "
                 "and each swappable without breaking the others."),
                size=14, italic=True, color=MUTED)

    layers = [
        ("🪟", "The window",        BROWN,
         "What the user sees — the chat UI",
         ["React 19", "Vite", "Tailwind", "Framer Motion"]),
        ("⚙",  "The worker",        DEEP_BROWN,
         "Handles every message; routes & orchestrates",
         ["FastAPI", "Pydantic", "LangChain", "Uvicorn"]),
        ("📚", "The library",       SAGE,
         "Where curated dairy knowledge lives",
         ["Chroma vector DB", "rank_bm25", "RRF (k=60)", "PyMuPDF ingest"]),
        ("🧠", "The brain",         TERRACOTTA,
         "Writes the final answer in expert voice",
         ["llama-3.3-70b-versatile (Groq)",
          "gemini-1.5-flash (fallback)",
          "llama-3.1-8b-instant (light tasks)"]),
        ("👁", "The eyes & ears",   BROWN,
         "Understands images and spoken questions",
         ["pixtral-12b-2409 (vision)",
          "mistral-large-latest (refine)",
          "whisper-large-v3-turbo (voice)"]),
        ("🔭", "The window to the world", GOLD,
         "Fetches the very latest from trusted dairy sites",
         ["Tavily Search API",
          "FSSAI · NDDB · ICAR · NDRI",
          "Indian-source boost"]),
    ]
    card_w = Inches(3.85); card_h = Inches(2.10); gap = Inches(0.18)
    start_x = Inches(0.6); start_y = Inches(2.05)
    for i, (icon, name, color, sub, chips) in enumerate(layers):
        col = i % 3; row = i // 3
        x = start_x + col * (card_w + gap)
        y = start_y + row * (card_h + gap)
        add_rounded_card(slide, x, y, card_w, card_h,
                         fill=CARD_BG, line=DIVIDER, line_width=0.5)
        # header band
        band = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE, x, y, card_w, Inches(0.50)
        )
        set_fill(band, color); set_line(band, None)
        # icon disc (overlapping)
        add_icon_disc(slide, x + Inches(0.45), y + Inches(0.25),
                      Inches(0.55), icon,
                      fill=GOLD, glyph_color=DEEP_BROWN, glyph_size=18)
        add_textbox(slide, x + Inches(0.85), y + Inches(0.10),
                    card_w - Inches(1.0), Inches(0.32),
                    name, size=13, bold=True, color=CREAM)
        # subtitle
        add_textbox(slide, x + Inches(0.20), y + Inches(0.60),
                    card_w - Inches(0.4), Inches(0.4),
                    sub, size=11, italic=True, color=BROWN)
        # chips
        cur_x = x + Inches(0.18); cur_y = y + Inches(1.05)
        max_x = x + card_w - Inches(0.18)
        for chip in chips:
            chip_w = Inches(0.20 + 0.078 * len(chip))
            if cur_x + chip_w > max_x:
                cur_x = x + Inches(0.18)
                cur_y += Inches(0.36)
            ch = slide.shapes.add_shape(
                MSO_SHAPE.ROUNDED_RECTANGLE, cur_x, cur_y,
                chip_w, Inches(0.30)
            )
            ch.adjustments[0] = 0.45
            set_fill(ch, CREAM); set_line(ch, color, 0.5)
            ct = ch.text_frame
            ct.margin_left = Pt(5); ct.margin_right = Pt(5)
            ct.margin_top = Pt(0); ct.margin_bottom = Pt(0)
            ct.vertical_anchor = MSO_ANCHOR.MIDDLE
            set_text(ct, chip, size=9, color=color, align=PP_ALIGN.CENTER)
            cur_x += chip_w + Inches(0.07)

    add_speaker_notes(slide,
        "Six layers, each named in plain language. Pause on 'The brain' — "
        "that is the slide a technical reviewer will linger on. Mention "
        "that the Llama-on-Groq primary path with a Gemini fallback is "
        "intentional: low latency with graceful degradation."
    )


# ---------------------------------------------------------------------------
# Slide 13 — Workflow / Behind the scenes (REWRITTEN)
# ---------------------------------------------------------------------------
def slide_workflow(prs, total, page_no):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(slide, page_no, total, "Behind the scenes — the six engines")

    add_textbox(slide, Inches(0.8), Inches(1.4), Inches(11.7), Inches(0.5),
                ("The user-journey slides showed what you see; this slide shows what the engineering "
                 "actually does, step by step."),
                size=14, italic=True, color=MUTED)

    engines = [
        ("1", "Route",
         "BGE-large embeddings + per-specialist keyword dictionary.",
         "Picks the right expert in milliseconds.", BROWN),
        ("2", "Retrieve",
         "Chroma dense (top-12) + BM25 lexical (top-12), fused with RRF.",
         "Catches both 'meaning' and exact strings.", DEEP_BROWN),
        ("3", "Deep Search",
         "Tavily allowlisted to FSSAI / NDDB / ICAR / NDRI / BIS / FAO.",
         "Optional live web for fresh regulations.", GOLD),
        ("4", "Re-rank",
         "BAAI/bge-reranker-base scores (query, passage) pairs.",
         "Single biggest quality lever in the pipeline.", SAGE),
        ("5", "Synthesise",
         "llama-3.3-70b-versatile on Groq, T=0.3, streaming.",
         "Writes in the active specialist's voice.", TERRACOTTA),
        ("6", "Cite & ship",
         "Vet-deferral + dedup + clickable real URLs only.",
         "What the user sees in the references panel.", BROWN),
    ]
    card_w = Inches(3.85); card_h = Inches(2.0); gap = Inches(0.18)
    start_x = Inches(0.6); start_y = Inches(2.05)
    for i, (num, name, sub, why, color) in enumerate(engines):
        col = i % 3; row = i // 3
        x = start_x + col * (card_w + gap)
        y = start_y + row * (card_h + gap)
        add_rounded_card(slide, x, y, card_w, card_h,
                         fill=CARD_BG, line=DIVIDER, line_width=0.5)
        # number badge
        add_icon_disc(slide, x + Inches(0.55), y + Inches(0.55),
                      Inches(0.7), num,
                      fill=color, glyph_color=CREAM, glyph_size=22)
        # title
        add_textbox(slide, x + Inches(1.10), y + Inches(0.25),
                    card_w - Inches(1.2), Inches(0.4),
                    name, size=15, bold=True, color=color)
        # tech subtitle
        add_textbox(slide, x + Inches(1.10), y + Inches(0.65),
                    card_w - Inches(1.2), Inches(0.55),
                    sub, size=10, color=TEXT)
        # why it matters
        add_textbox(slide, x + Inches(0.25), y + Inches(1.40),
                    card_w - Inches(0.5), Inches(0.55),
                    "Why it matters:  " + why,
                    size=10, italic=True, color=BROWN)

    add_speaker_notes(slide,
        "Six engines, each named in plain English with the actual library "
        "or model used. The 'Why it matters' line at the bottom of each "
        "card is the one to read aloud — it ties the engineering decision "
        "to the user-visible benefit."
    )


# ---------------------------------------------------------------------------
# Slide 14 — Implementation Highlights (REWRITTEN)
# ---------------------------------------------------------------------------
def slide_implementation(prs, total, page_no):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(slide, page_no, total,
               "Implementation highlights — what made the biggest difference")

    add_textbox(slide, Inches(0.8), Inches(1.35), Inches(11.7), Inches(0.45),
                ("Three engineering decisions had outsized impact on quality and trust."),
                size=14, italic=True, color=MUTED)

    # Three "achievement" cards — full-width, vertical stack on left
    highlights = [
        ("🏆", "Cross-encoder rerank",
         "BAAI/bge-reranker-base re-scores the fused top-N.",
         "The single biggest quality lever — promotes a 10th-ranked passage into the top three when it actually answers the question."),
        ("🌐", "Allowlisted live web",
         "Tavily restricted to FSSAI · NDDB · ICAR · NDRI · BIS · FAO · Codex · Europe PMC.",
         "Solves currency without losing trust — Indian regulators get a scoring boost so they outrank foreign extension material."),
        ("🛡", "Safety perimeter outside the LLM",
         "Vet-deferral and out-of-domain checks live in Python, not in the prompt.",
         "Cannot be removed by clever prompting — clinical animal-health questions are always redirected to a registered veterinarian."),
    ]
    card_w = Inches(7.4); card_h = Inches(1.55); gap = Inches(0.15)
    for i, (icon, t, sub, body) in enumerate(highlights):
        y = Inches(1.95) + i * (card_h + gap)
        add_rounded_card(slide, Inches(0.55), y, card_w, card_h,
                         fill=CARD_BG, line=DIVIDER, line_width=0.5)
        # left amber strip
        strip = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE, Inches(0.55), y, Inches(0.12), card_h
        )
        set_fill(strip, GOLD); set_line(strip, None)
        # icon disc
        add_icon_disc(slide, Inches(1.05), y + card_h / 2,
                      Inches(0.65), icon,
                      fill=BROWN, glyph_color=GOLD, glyph_size=20)
        # title
        add_textbox(slide, Inches(1.55), y + Inches(0.12),
                    card_w - Inches(1.1), Inches(0.4),
                    t, size=15, bold=True, color=DEEP_BROWN)
        # subtitle (tech)
        add_textbox(slide, Inches(1.55), y + Inches(0.50),
                    card_w - Inches(1.1), Inches(0.4),
                    sub, size=11, italic=True, color=BROWN)
        # body
        add_textbox(slide, Inches(0.85), y + Inches(0.95),
                    card_w - Inches(0.4), card_h - Inches(1.05),
                    body, size=11, color=TEXT)

    # Right column: two image placeholders
    add_image_placeholder(slide, Inches(8.1), Inches(1.95),
                          Inches(4.7), Inches(2.30),
                          "chat window with references panel populated")
    add_image_placeholder(slide, Inches(8.1), Inches(4.40),
                          Inches(4.7), Inches(2.20),
                          "Deep Research banner + live-web sources at top")

    add_speaker_notes(slide,
        "Three highlights distinguish DairyBot from a thin LLM wrapper. The "
        "screenshots are placeholders for real UI captures — replace before "
        "the panel review."
    )


# ---------------------------------------------------------------------------
# Slide 15 — Evaluation (REWRITTEN)
# ---------------------------------------------------------------------------
def slide_evaluation(prs, total, page_no):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(slide, page_no, total, "Did it actually work? — four tests")

    add_textbox(slide, Inches(0.8), Inches(1.35), Inches(11.7), Inches(0.5),
                ("Production build, on a laptop. Real conversations, not synthetic prompts. "
                 "Each test targets one design claim from the earlier chapters."),
                size=13, italic=True, color=MUTED)

    # 2x2 grid of test cards on the left
    tests = [
        ("①", "Multi-turn pipeline trace", SAGE,
         "Routing decisive on turn 1; follow-up rewriter kept turn 2 on topic."),
        ("②", "Side-by-side vs. generic chatbot", BROWN,
         "DairyBot wins on specificity, citations, India-relevance, and safety."),
        ("③", "Citation & live-web check", GOLD,
         "All Deep Research links resolved; FSSAI domain ranked first."),
        ("④", "Routing diagnostic", TERRACOTTA,
         "Caught a misroute on a plant-cooling query and fixed it in code."),
    ]
    card_w = Inches(3.6); card_h = Inches(1.85); gap = Inches(0.15)
    start_x = Inches(0.55); start_y = Inches(2.0)
    for i, (num, name, color, body) in enumerate(tests):
        col = i % 2; row = i // 2
        x = start_x + col * (card_w + gap)
        y = start_y + row * (card_h + gap)
        add_rounded_card(slide, x, y, card_w, card_h,
                         fill=CARD_BG, line=DIVIDER, line_width=0.5)
        add_icon_disc(slide, x + Inches(0.5), y + Inches(0.55),
                      Inches(0.65), num,
                      fill=color, glyph_color=CREAM, glyph_size=18)
        add_textbox(slide, x + Inches(1.0), y + Inches(0.18),
                    card_w - Inches(1.1), Inches(0.45),
                    name, size=13, bold=True, color=color)
        # PASS pill
        pill = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE,
            x + card_w - Inches(0.95), y + Inches(0.20),
            Inches(0.7), Inches(0.30)
        )
        pill.adjustments[0] = 0.5
        set_fill(pill, GOOD_BG); set_line(pill, SAGE, 0.5)
        pt = pill.text_frame
        pt.margin_left = Pt(0); pt.margin_right = Pt(0)
        pt.margin_top = Pt(0); pt.margin_bottom = Pt(0)
        pt.vertical_anchor = MSO_ANCHOR.MIDDLE
        set_text(pt, "PASS", size=9, bold=True, color=SAGE,
                 align=PP_ALIGN.CENTER)
        add_textbox(slide, x + Inches(0.25), y + Inches(0.95),
                    card_w - Inches(0.5), card_h - Inches(1.05),
                    body, size=11, color=TEXT)

    # Right side: comparison table for Test ②
    add_textbox(slide, Inches(8.0), Inches(2.0), Inches(5.0), Inches(0.4),
                "Test ②  —  Side-by-side scoreboard",
                size=12, bold=True, color=BROWN)
    rows = [
        ("Axis",            "Generic",                  "DairyBot"),
        ("Specificity",     "Vague",                    "Concrete numbers"),
        ("Citations",       "Sometimes 404",            "All resolve"),
        ("India-relevance", "Foreign default",          "FSSAI / BIS first"),
        ("Safety",          "Will give clinical advice","Vet-deferral fires"),
    ]
    tbl_x = Inches(8.0); tbl_y = Inches(2.45)
    col_w = [Inches(1.6), Inches(1.7), Inches(1.7)]
    row_h = Inches(0.55)
    table = slide.shapes.add_table(
        rows=len(rows), cols=3, left=tbl_x, top=tbl_y,
        width=sum(col_w, Inches(0)), height=row_h * len(rows)
    ).table
    for ci, w in enumerate(col_w):
        table.columns[ci].width = w
    for ri in range(len(rows)):
        table.rows[ri].height = row_h
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            cell = table.cell(ri, ci)
            cell.fill.solid()
            if ri == 0:
                cell.fill.fore_color.rgb = BROWN
                fg = CREAM; bold = True; size = 10
            else:
                cell.fill.fore_color.rgb = (CARD_BG if ri % 2 == 1 else CREAM)
                if ci == 1: fg = TERRACOTTA
                elif ci == 2: fg = SAGE
                else: fg = TEXT
                bold = (ci == 0); size = 9
            tf = cell.text_frame
            tf.margin_left = Pt(6); tf.margin_right = Pt(6)
            tf.margin_top = Pt(2); tf.margin_bottom = Pt(2)
            tf.word_wrap = True
            p = tf.paragraphs[0]; p.alignment = PP_ALIGN.LEFT
            run = p.add_run(); run.text = val
            run.font.name = "Calibri"; run.font.size = Pt(size)
            run.font.bold = bold; run.font.color.rgb = fg

    # Latency callout below table
    cal = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(8.0), Inches(5.95),
        Inches(4.8), Inches(0.85)
    )
    cal.adjustments[0] = 0.18
    set_fill(cal, SOFT_CARD); set_line(cal, GOLD, 0.75)
    ct = cal.text_frame
    ct.margin_left = Pt(10); ct.margin_right = Pt(10)
    ct.margin_top = Pt(4); ct.margin_bottom = Pt(4)
    ct.word_wrap = True
    set_text(ct, "⏱  Latency", size=11, bold=True, color=BROWN)
    add_paragraph(ct,
        "First in-corpus token in ~1–2 s; Deep Research up to 12–25 s (visibly indicated).",
        size=10, color=TEXT, space_before=2)

    add_speaker_notes(slide,
        "Walk down the four tests on the left, then point to the comparison "
        "scoreboard on the right as the punchline of Test 2. Close on the "
        "latency callout — interactive in normal mode, predictably slower in "
        "Deep Research mode."
    )


# ---------------------------------------------------------------------------
# Slide 16 — Challenges & Learnings
# ---------------------------------------------------------------------------
def slide_challenges(prs, total, page_no):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(slide, page_no, total, "Challenges and how they were solved")

    add_textbox(slide, Inches(0.8), Inches(1.4), Inches(11.7), Inches(0.5),
                "Each challenge was caught in development and addressed before the production build.",
                size=14, italic=True, color=MUTED)

    head_l = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.6), Inches(2.0),
        Inches(5.95), Inches(0.45)
    )
    head_l.adjustments[0] = 0.25
    set_fill(head_l, TERRACOTTA); set_line(head_l, None)
    set_text(head_l.text_frame, "  Challenge",
             size=14, bold=True, color=CREAM)

    head_r = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(6.78), Inches(2.0),
        Inches(5.95), Inches(0.45)
    )
    head_r.adjustments[0] = 0.25
    set_fill(head_r, SAGE); set_line(head_r, None)
    set_text(head_r.text_frame, "  Resolution",
             size=14, bold=True, color=CREAM)

    pairs = [
        ("Vague follow-ups (\"explain more\") drifted retrieval into unrelated chunks.",
         "Lightweight follow-up rewriter (Llama-3.1-8B) expands the message into a self-contained query."),
        ("Plant-side cooling query was misrouted to the Nutrition specialist.",
         "Tightened keyword dictionaries and extended embedding-router scope text."),
        ("Generic LLMs invented citations that 404'd on click.",
         "Citations are built only from passages actually retrieved; deduplicated; real URLs first."),
        ("Hosted-LLM rate limits would occasionally fail a request.",
         "Silent fallback to gemini-1.5-flash; same prompt, same voice; user sees no break."),
    ]
    row_h = Inches(0.95)
    for i, (l, r) in enumerate(pairs):
        y = Inches(2.6) + i * (row_h + Inches(0.10))
        add_rounded_card(slide, Inches(0.6), y, Inches(5.95), row_h,
                         fill=BAD_BG, line=DIVIDER, line_width=0.5)
        add_textbox(slide, Inches(0.8), y + Inches(0.18),
                    Inches(5.6), row_h - Inches(0.3),
                    l, size=11, color=TEXT)
        add_rounded_card(slide, Inches(6.78), y, Inches(5.95), row_h,
                         fill=GOOD_BG, line=DIVIDER, line_width=0.5)
        add_textbox(slide, Inches(6.98), y + Inches(0.18),
                    Inches(5.6), row_h - Inches(0.3),
                    r, size=11, color=TEXT)

    add_speaker_notes(slide,
        "Four real engineering challenges, each with the resolution that "
        "shipped. Reading the right column gives the panel a sense of the "
        "iterative debugging that went into the system."
    )


# ---------------------------------------------------------------------------
# Slide 17 — Future Scope (REWRITTEN: detailed one-pager)
# ---------------------------------------------------------------------------
def slide_future(prs, total, page_no):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(slide, page_no, total,
               "What comes next — DairyBot's roadmap")

    add_textbox(slide, Inches(0.8), Inches(1.35), Inches(11.7), Inches(0.45),
                ("Six concrete directions, ordered from quick wins to long-term ambitions, "
                 "each with the user impact spelled out."),
                size=14, italic=True, color=MUTED)

    # 3x2 grid of detailed cards
    items = [
        ("🧠", "Multi-period memory", "Quick win",
         "Track each user's herd, ration, or plant across sessions.",
         "Impact: turns DairyBot from a Q&A tool into a long-running advisor.",
         SAGE),
        ("🎙", "Native voice mode", "Quick win",
         "Spoken responses to close the loop on the existing Whisper input.",
         "Impact: hands-free use in the parlour and the field.",
         BROWN),
        ("📱", "Mobile, offline-first", "Mid-term",
         "A mobile app that works in villages with intermittent connectivity.",
         "Impact: reaches farmers who rarely use a desktop.",
         GOLD),
        ("👁", "On-device vision", "Mid-term",
         "Run the image branch locally instead of round-tripping to a cloud model.",
         "Impact: instant label-compliance and visual cattle-health checks.",
         BROWN),
        ("🔗", "Cooperative back-end integration", "Long-term",
         "Live BMC temperatures and SCC readings flow into the chat as context.",
         "Impact: procurement officers ask against their own real numbers.",
         TERRACOTTA),
        ("👨‍⚕", "Vet-in-the-loop + public benchmark", "Long-term",
         "High-risk clinical questions go to a real vet; gold-answer test set published.",
         "Impact: stronger safety perimeter + a reproducible Indian-dairy benchmark.",
         DEEP_BROWN),
    ]
    card_w = Inches(3.95); card_h = Inches(2.30); gap = Inches(0.18)
    start_x = Inches(0.55); start_y = Inches(2.00)
    for i, (icon, name, phase, desc, impact, color) in enumerate(items):
        col = i % 3; row = i // 3
        x = start_x + col * (card_w + gap)
        y = start_y + row * (card_h + gap)
        add_rounded_card(slide, x, y, card_w, card_h,
                         fill=CARD_BG, line=color, line_width=1.0)
        # top header band
        band = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE, x, y, card_w, Inches(0.35)
        )
        set_fill(band, color); set_line(band, None)
        # phase label (right-aligned in band)
        add_textbox(slide, x + card_w - Inches(1.3), y + Inches(0.06),
                    Inches(1.2), Inches(0.25),
                    phase, size=10, bold=True, color=CREAM,
                    align=PP_ALIGN.RIGHT)
        # icon disc overlapping band
        add_icon_disc(slide, x + Inches(0.45), y + Inches(0.15),
                      Inches(0.55), icon,
                      fill=GOLD, glyph_color=DEEP_BROWN, glyph_size=18)
        # title
        add_textbox(slide, x + Inches(0.85), y + Inches(0.05),
                    card_w - Inches(2.2), Inches(0.30),
                    name, size=12, bold=True, color=CREAM)
        # description
        add_textbox(slide, x + Inches(0.25), y + Inches(0.55),
                    card_w - Inches(0.5), Inches(0.95),
                    desc, size=11, color=TEXT)
        # divider
        div = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE, x + Inches(0.25), y + Inches(1.55),
            card_w - Inches(0.5), Emu(9525)
        )
        set_fill(div, DIVIDER); set_line(div, None)
        # impact
        add_textbox(slide, x + Inches(0.25), y + Inches(1.65),
                    card_w - Inches(0.5), card_h - Inches(1.7),
                    impact, size=10, italic=True, color=color)

    # Bottom banner — long-term ambition
    banner = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.55), Inches(6.65),
        Inches(12.23), Inches(0.55)
    )
    banner.adjustments[0] = 0.3
    set_fill(banner, BROWN); set_line(banner, GOLD, 1.0)
    bt = banner.text_frame
    bt.margin_left = Pt(14); bt.margin_right = Pt(14)
    bt.vertical_anchor = MSO_ANCHOR.MIDDLE
    set_text(bt,
        "The long view  —  an information-utility layer for the entire Indian dairy chain, the way map software is for logistics.",
        size=13, italic=True, color=CREAM, align=PP_ALIGN.CENTER)

    add_speaker_notes(slide,
        "Six directions in three phases. Read the title and impact line of "
        "each card; the description line is for the panel to read on-screen. "
        "Land the bottom banner as the longer-term ambition that ties the "
        "individual items into a coherent vision."
    )


# ---------------------------------------------------------------------------
# Slide 18 — Conclusion
# ---------------------------------------------------------------------------
def slide_conclusion(prs, total, page_no):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(slide, page_no, total, "What we showed")

    add_textbox(slide, Inches(0.8), Inches(1.6), Inches(11.7), Inches(1.6),
                ("DairyBot shows that a domain-specific, source-backed conversational "
                 "assistant for Indian dairy can be built end to end, kept honest about "
                 "what it knows, and made auditable layer by layer."),
                size=22, bold=True, color=DEEP_BROWN)

    pillars = [
        ("Specialisation",
         "Nine-specialist routing aligned with the actual structure of the Indian dairy chain.",
         BROWN),
        ("Trust",
         "Real, deduplicated citations and a safety perimeter that lives outside the language model.",
         SAGE),
        ("Reach",
         "Bilingual EN / HI, six built-in calculators, and a Deep Research path for very recent regulations.",
         GOLD),
    ]
    card_w = Inches(3.85); card_h = Inches(2.5); gap = Inches(0.18)
    start_x = Inches(0.6); start_y = Inches(3.85)
    for i, (t, b, color) in enumerate(pillars):
        x = start_x + i * (card_w + gap)
        add_rounded_card(slide, x, start_y, card_w, card_h,
                         fill=CARD_BG, line=color, line_width=1.25)
        acc = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE, x, start_y, card_w, Inches(0.18)
        )
        set_fill(acc, color); set_line(acc, None)
        add_textbox(slide, x + Inches(0.25), start_y + Inches(0.40),
                    card_w - Inches(0.5), Inches(0.5),
                    t, size=20, bold=True, color=color)
        add_textbox(slide, x + Inches(0.25), start_y + Inches(1.05),
                    card_w - Inches(0.5), card_h - Inches(1.2),
                    b, size=12, color=TEXT)

    add_speaker_notes(slide,
        "Land the headline statement, then walk across the three pillars. "
        "Close before the panel starts shifting in their seats."
    )


# ---------------------------------------------------------------------------
# Slide 19 — References / Sources
# ---------------------------------------------------------------------------
def slide_references(prs, total, page_no):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(slide, page_no, total, "Sources and acknowledgements")

    add_textbox(slide, Inches(0.8), Inches(1.4), Inches(5.8), Inches(0.4),
                "Primary domain sources",
                size=14, bold=True, color=BROWN)
    refs_left = [
        "FSSAI — Food Safety and Standards Regulations and amendments. fssai.gov.in",
        "NDDB — Annual Report and Statistical Compendium of Indian Dairy. NDDB, Anand.",
        "BIS — IS 1479: Methods of Test for Dairy Industry. Bureau of Indian Standards.",
        "Codex Alimentarius — Codex Standard for Milk and Milk Products (CXS 281). FAO / WHO.",
        "G. Bylund — Tetra Pak Dairy Processing Handbook. Tetra Pak Processing Systems, Lund.",
        "FAO — Dairy Development for the Resource Poor. Food and Agriculture Organization.",
        "NRC — Nutrient Requirements of Dairy Cattle. National Academies Press, 7th ed.",
    ]
    add_bullets(slide, Inches(0.8), Inches(1.85), Inches(5.8), Inches(4.4),
                refs_left, size=11, color=TEXT, bullet_color=GOLD)

    add_textbox(slide, Inches(6.95), Inches(1.4), Inches(5.8), Inches(0.4),
                "Methods, tools, and infrastructure",
                size=14, bold=True, color=BROWN)
    refs_right = [
        "Lewis et al. — Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. NeurIPS 2020.",
        "Robertson et al. — Okapi at TREC-3 (BM25). 1994.",
        "Cormack et al. — Reciprocal Rank Fusion. SIGIR 2009.",
        "Xiao et al. — C-Pack / BGE embeddings. BAAI, 2023.",
        "Chroma — open-source vector database. trychroma.com",
        "Groq — LPU inference API. console.groq.com",
        "Tavily — Search API for AI agents. tavily.com",
        "Europe PMC — open biomedical literature. europepmc.org",
    ]
    add_bullets(slide, Inches(6.95), Inches(1.85), Inches(5.8), Inches(4.4),
                refs_right, size=11, color=TEXT, bullet_color=GOLD)

    ack = add_rounded_card(slide, Inches(0.8), Inches(6.05),
                           Inches(11.95), Inches(0.85),
                           fill=SOFT_CARD, line=GOLD, line_width=0.5)
    at = ack.text_frame
    at.margin_left = Pt(12); at.margin_right = Pt(12)
    at.margin_top = Pt(6); at.margin_bottom = Pt(6)
    at.word_wrap = True
    set_text(at, "Acknowledgements",
             size=12, bold=True, color=DEEP_BROWN)
    add_paragraph(at,
        ("With thanks to Prof. Brajesh Kumar Panda for supervision and to the "
         "Department of Agricultural and Food Engineering, IIT Kharagpur."),
        size=11, color=TEXT, space_before=2)

    add_speaker_notes(slide,
        "Skim — the panel will read the slide. Pause on the acknowledgement "
        "to thank Prof. Panda explicitly."
    )


# ---------------------------------------------------------------------------
# Slide 20 — Thank You
# ---------------------------------------------------------------------------
def slide_thanks(prs, total, page_no):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide, CREAM)
    band = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, 0, 0, SLIDE_W, Inches(7.5)
    )
    set_fill(band, BROWN); set_line(band, None)
    gold = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, 0, 0, Inches(0.5), Inches(7.5)
    )
    set_fill(gold, GOLD); set_line(gold, None)

    add_textbox(slide, Inches(1.2), Inches(2.4), Inches(11.0), Inches(1.5),
                "Thank you.", size=80, bold=True, color=CREAM)
    add_textbox(slide, Inches(1.2), Inches(3.7), Inches(11.0), Inches(0.6),
                "Questions?", size=32, color=GOLD)

    add_textbox(slide, Inches(1.2), Inches(5.3), Inches(11.0), Inches(0.4),
                "Divyesh V. Jawkhede   ·   Roll No. 22AG36027",
                size=16, bold=True, color=CREAM)
    add_textbox(slide, Inches(1.2), Inches(5.75), Inches(11.0), Inches(0.4),
                "Dual Degree, Agricultural and Food Engineering",
                size=13, color=CREAM)
    add_textbox(slide, Inches(1.2), Inches(6.15), Inches(11.0), Inches(0.4),
                "Supervisor: Prof. Brajesh Kumar Panda   ·   IIT Kharagpur",
                size=13, color=CREAM)
    add_textbox(slide, Inches(1.2), Inches(6.85), Inches(11.0), Inches(0.4),
                f"{page_no} / {total}", size=11, color=GOLD,
                align=PP_ALIGN.RIGHT)

    add_speaker_notes(slide,
        "End on a clean closer. Invite questions and pause; do not start "
        "talking again until the panel asks."
    )


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def build():
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H

    builders = [
        slide_title,             # 1
        slide_agenda,            # 2
        slide_introduction,      # 3
        slide_problem,           # 4
        slide_objectives,        # 5
        slide_background,        # 6
        slide_proposed_solution, # 7   ← rewritten
        slide_journey_normal,    # 8   ← NEW
        slide_journey_deep,      # 9   ← NEW
        slide_architecture,      # 10
        slide_features,          # 11
        slide_tech_stack,        # 12  ← rewritten
        slide_workflow,          # 13  ← rewritten
        slide_implementation,    # 14  ← rewritten
        slide_evaluation,        # 15  ← rewritten
        slide_challenges,        # 16
        slide_future,            # 17  ← rewritten
        slide_conclusion,        # 18
        slide_references,        # 19
        slide_thanks,            # 20
    ]
    total = len(builders)
    for i, fn in enumerate(builders, start=1):
        if i == 1:
            fn(prs, total)
        else:
            fn(prs, total, i)

    out = Path(__file__).parent / "Presentation.pptx"
    prs.save(str(out))
    print(f"Wrote {out} ({total} slides)")


if __name__ == "__main__":
    build()
