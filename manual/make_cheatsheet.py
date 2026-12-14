#!/usr/bin/env python3
"""Generate the PC410 Controller Setup quick-reference (cheat sheet) PDF (reportlab).

Matches the look of make_manual.py. Documents the controller front-panel settings the
bottom-heater control relies on — above all ALo2 = Hi.AL — plus the bottom-heater wiring
(PC410 OUT2 enable + a separate REX-C100 that regulates the bottom temperature)."""
import os, struct
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, PageBreak,
                                Table, TableStyle, Image, ListFlowable, ListItem, HRFlowable)

OUT = os.environ.get("CHEAT_OUT", "BGA Reflow Studio - PC410 Controller Setup.pdf")
ICON = os.environ.get("MANUAL_ICON", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "BGAReflowStudio", "icon.ico"))
VERSION = "1.2"

INK     = colors.HexColor("#172033")
ACCENT  = colors.HexColor("#2864E8")
MUTED   = colors.HexColor("#5B6676")
LINE    = colors.HexColor("#D7DEE8")
CARDBG  = colors.HexColor("#F3F6FA")
GOOD    = colors.HexColor("#1F8A4C")
WARN    = colors.HexColor("#B4451B")

def extract_logo(ico_path, out_png):
    try:
        with open(ico_path, "rb") as f:
            data = f.read()
        count = struct.unpack_from("<H", data, 4)[0]
        best = None
        for i in range(count):
            o = 6 + i * 16
            w = data[o] or 256
            size = struct.unpack_from("<I", data, o + 8)[0]
            off = struct.unpack_from("<I", data, o + 12)[0]
            if data[off:off+4] == b"\x89PNG" and (best is None or w == 128 or (best[0] != 128 and w > best[0])):
                best = (w, off, size)
        if best:
            with open(out_png, "wb") as g:
                g.write(data[best[1]:best[1]+best[2]])
            return out_png
    except Exception:
        pass
    return None

styles = getSampleStyleSheet()

def S(name, **kw):
    parent = kw.pop("parent", styles["Normal"])
    styles.add(ParagraphStyle(name, parent=parent, **kw))

S("Body", fontName="Helvetica", fontSize=10, leading=14, textColor=INK, spaceAfter=6)
S("H1", fontName="Helvetica-Bold", fontSize=17, leading=21, textColor=INK, spaceBefore=4, spaceAfter=8)
S("H2", fontName="Helvetica-Bold", fontSize=12.5, leading=16, textColor=ACCENT, spaceBefore=11, spaceAfter=4)
S("MBullet", parent=styles["Body"], fontSize=10, leading=14, spaceAfter=2)
S("Note", fontName="Helvetica-Oblique", fontSize=9.5, leading=13, textColor=MUTED, spaceAfter=6)
S("CoverTitle", fontName="Helvetica-Bold", fontSize=24, leading=28, textColor=INK, alignment=TA_CENTER)
S("CoverSub", fontName="Helvetica", fontSize=13, leading=18, textColor=ACCENT, alignment=TA_CENTER)
S("CoverMeta", fontName="Helvetica", fontSize=10, leading=15, textColor=MUTED, alignment=TA_CENTER)
S("TblCell", fontName="Helvetica", fontSize=9.5, leading=12.5, textColor=INK)
S("TblMono", fontName="Courier-Bold", fontSize=9.5, leading=12.5, textColor=INK)
S("TblHead", fontName="Helvetica-Bold", fontSize=9.5, leading=12.5, textColor=colors.white)

def para(txt, style="Body"): return Paragraph(txt, styles[style])

def bullets(items):
    return ListFlowable([ListItem(para(t, "MBullet"), leftIndent=6, value="•") for t in items],
                        bulletType="bullet", bulletColor=ACCENT, leftIndent=14, bulletFontSize=9)

def table(rows, widths, head=True, mono_col=None):
    data = []
    for r, row in enumerate(rows):
        cells = []
        for c, txt in enumerate(row):
            st = "TblHead" if (head and r == 0) else ("TblMono" if (mono_col is not None and c == mono_col and r > 0) else "TblCell")
            cells.append(Paragraph(txt, styles[st]))
        data.append(cells)
    t = Table(data, colWidths=widths, repeatRows=1 if head else 0)
    ts = [("VALIGN", (0,0), (-1,-1), "MIDDLE"),
          ("LEFTPADDING", (0,0), (-1,-1), 7), ("RIGHTPADDING", (0,0), (-1,-1), 7),
          ("TOPPADDING", (0,0), (-1,-1), 3.6), ("BOTTOMPADDING", (0,0), (-1,-1), 3.6),
          ("LINEBELOW", (0,0), (-1,-1), 0.5, LINE)]
    if head:
        ts += [("BACKGROUND", (0,0), (-1,0), ACCENT),
               ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, CARDBG])]
    else:
        ts += [("ROWBACKGROUNDS", (0,0), (-1,-1), [colors.white, CARDBG])]
    t.setStyle(TableStyle(ts))
    return t

def callout(flowables, border=ACCENT, bg=CARDBG):
    inner = Table([[f] for f in flowables], colWidths=[163*mm])
    inner.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), bg),
        ("BOX", (0,0), (-1,-1), 1, border),
        ("LEFTPADDING", (0,0), (-1,-1), 10), ("RIGHTPADDING", (0,0), (-1,-1), 10),
        ("TOPPADDING", (0,0), (-1,-1), 8), ("BOTTOMPADDING", (0,0), (-1,-1), 8),
    ]))
    return inner

story = []

# ---------------- header ----------------
logo = extract_logo(ICON, os.path.join(os.path.dirname(OUT) or ".", "_logo.png")) if ICON else None
if logo:
    img = Image(logo, width=18*mm, height=18*mm); img.hAlign = "CENTER"
    story.append(img); story.append(Spacer(1, 4*mm))
story.append(para("PC410 Controller Setup", "CoverTitle"))
story.append(Spacer(1, 2*mm))
story.append(para("Quick Reference &amp; Cheat Sheet", "CoverSub"))
story.append(Spacer(1, 2*mm))
story.append(para("Front-panel settings the bottom-heater control depends on", "CoverMeta"))
story.append(HRFlowable(width="100%", thickness=0.6, color=LINE, spaceBefore=8, spaceAfter=10))

# ---------------- how the bottom heater works ----------------
story.append(para("How the bottom heater is wired", "H2"))
story.append(para(
    "On these stations the two heaters are driven differently, and this is the key to configuring the "
    "controller correctly:", "Body"))
story.append(bullets([
    "<b>Top heater</b> — the PC410's main output (<b>OUT1</b>) runs the reflow profile under the controller's own PID.",
    "<b>Bottom heater</b> — the PC410 only switches it <b>on and off</b> through its <b>OUT2 / Alarm-2 relay</b>. "
    "The actual bottom temperature is regulated by a <b>separate REX-C100 controller</b> with its own thermocouple "
    "and its own front-panel set point.",
]))
story.append(para(
    "The PC410 has a <b>single measuring input</b> (the board thermocouple). It cannot read the bottom temperature, "
    "so the application shows the bottom heater's <b>power / duty</b>, not a bottom temperature. Set the bottom "
    "temperature ceiling on the <b>REX-C100's</b> front panel.", "Note"))

# ---------------- the one critical setting ----------------
story.append(para("The one setting that makes or breaks it", "H2"))
story.append(callout([
    para("<b><font color='#B4451B'>ALo2 = Hi.AL</font></b>  (Alarm-2 type = full-scale high alarm)", "Body"),
    para(
        "The application enables the bottom heater by writing the Alarm-2 set value (<font name='Courier'>A2=001</font> "
        "to turn it on, <font name='Courier'>A2=500</font> to turn it off). For OUT2 to follow that set value, "
        "Alarm 2 must be a <b>process-vs-setpoint</b> alarm — <b>Hi.AL</b>. If <b>ALo2</b> is set to anything else "
        "(the factory value is often <font name='Courier'>Pout</font>, &ldquo;alarm on program halt&rdquo;), the set "
        "value is ignored and <b>OUT2 never responds</b> — the bottom heater stays dead or stuck on.", "Body"),
], border=WARN, bg=colors.HexColor("#FBF1EC")))

# ---------------- front-panel vs app start ----------------
story.append(para("Front-panel Start vs. app Start", "H2"))
story.append(para(
    "<b>Start</b> only runs the stored <b>top-heater</b> profile — from the controller's front panel <b>or</b> from "
    "the application. The bottom heater is <b>not part of the profile</b>: OUT2 closes only when the Alarm-2 set value "
    "is driven on. The <b>application</b> does that (writing <font name='Courier'>A2=001</font>/<font name='Courier'>500</font>) "
    "and switches it off at the end; a <b>front-panel Start does not</b>, so under <b>Hi.AL</b> the bottom heater won&rsquo;t "
    "come on standalone — switch to the standalone settings below.", "Body"))

# ---------------- standalone vs app switch box ----------------
story.append(para("Switching between standalone and app control", "H2"))
story.append(table([
    ["Standalone — bottom heater off at program end", "Back to app control"],
    ["Unlock: <font name='Courier'>Loc = 808</font>", "Unlock: <font name='Courier'>Loc = 808</font>"],
    ["<b>alo2: Hi.AL → Pout</b> (OUT2 follows the program, not PV). Leave <b>op2 = Alo2</b>.",
     "<b>alo2: Pout → Hi.AL</b> (so the app can switch OUT2). Leave <b>op2 = Alo2</b>."],
    ["<b>Mark the program end</b> after your last real step (step-count / END marker) so the blank 0/0 steps aren’t run.",
     "No step change — the app re-uploads all 8 steps on the next upload."],
    ["<b>End action = RESET</b> (outputs off at end) — not Hold / Continue / Repeat.",
     "The app stops the cycle itself (commands OUT2 off at the end)."],
    ["Re-lock: <font name='Courier'>Loc = 0</font>. Set the bottom-soak temp on the <b>REX-C100</b>.",
     "Re-lock: <font name='Courier'>Loc = 0</font>."],
], [82*mm, 81*mm]))
story.append(para(
    "Only <b>alo2</b> flips (Pout ↔ Hi.AL); <b>op2</b> stays <b>Alo2</b> in both modes. Test standalone with the "
    "heaters cool before a real run.", "Note"))

# ---------------- verified menu ----------------
story.append(para("Verified PC410 menu", "H2"))
story.append(para(
    "A known-good configuration for a genuine PC410 driving an ACHI bottom heater. "
    "The <b>op2</b> and <b>alo2</b> rows are the ones the bottom-heater control relies on.", "Body"))
story.append(table([
    ["Menu", "Value", "Meaning"],
    ["op1", "tp", "Output 1 (top heater) = time-proportioned"],
    ["op2", "Alo2", "Output 2 = Alarm-2 relay — the bottom-heater enable (OUT2)"],
    ["alo1", "off", "Alarm 1 unused"],
    ["alo2", "Hi.AL", "Alarm 2 type = full-scale high alarm  ← REQUIRED"],
    ["ctrl", "prog", "Programmer/controller mode (runs profiles)"],
    ["Sn", "CAtc", "Input type = K-type thermocouple (Chromel-Alumel)"],
    ["C F", "C", "Units = Celsius"],
    ["Act", "reu", "Control action = reverse (heating)"],
    ["A H", "Auto", "Auto/manual changeover locked out"],
    ["prop", "50", "Proportional band (°C)"],
    ["int.t", "124", "Integral time (s)"],
    ["der.t", "45", "Derivative time (s)"],
    ["H ct", "1.0", "Heat cycle time (s) — fast, for an SSR/logic output"],
    ["H PL", "100", "Maximum output power (%)"],
    ["Snbp", "0", "Sensor-break power 0% (heater off if the TC opens)"],
    ["SP H / SP L", "400 / 0", "Set-point high / low limits (°C)"],
    ["ofst", "0", "Input calibration offset"],
    ["Loc", "0", "Config lock — set to 0 to re-lock after setup"],
], [24*mm, 20*mm, 119*mm], mono_col=1))

# ---------------- comms ----------------
story.append(para("Serial / communication", "H2"))
story.append(para(
    "These must match the adapter driver and the application's <b>Preferences &gt; Connection</b> (the <b>Settings</b> button):", "Body"))
story.append(table([
    ["Menu", "Value", "Application setting"],
    ["baud", "9600", "Baud rate 9600"],
    ["—", "—", "Data bits 7 · Parity Even · Stop bits 1 · Flow control None"],
    ["Addr", "01", "Station address 1 (the app's select string 0011 is its doubled form)"],
], [24*mm, 20*mm, 119*mm], mono_col=1))

# ---------------- checklist ----------------
story.append(para("Setup checklist", "H2"))
story.append(bullets([
    "Enter config (<font name='Courier'>Loc = 808</font>), confirm <b>op2 = Alo2</b>, then set <b>alo2 = Hi.AL</b>.",
    "Confirm the comms values above (<b>9600 / 7 / Even / 1</b>, <b>Addr 01</b>).",
    "Set the <b>bottom temperature ceiling on the REX-C100</b> front panel — not on the PC410.",
    "In the app, choose <b>Real PC410</b> and a <b>Power bottom</b> level (or tick the threshold stages), then run a "
    "profile and confirm <b>OUT2 pulses</b> with the duty (it should be solid on at 100%).",
    "Re-lock the PC410 with <font name='Courier'>Loc = 0</font> so the settings can't be changed by accident.",
    "Optional: lower <b>SP H</b> toward your real peak (e.g. ~300&nbsp;°C) for a tighter safety ceiling.",
]))
story.append(para(
    "<b>Clone PC410</b> units often omit the Alarm-2 option entirely and cannot drive the bottom heater over the "
    "serial link at all — select <b>Clone PC410</b> in the app (the bottom-heater controls grey out) and set the "
    "bottom heater manually on the REX-C100.", "Note"))

story.append(Spacer(1, 8))
story.append(HRFlowable(width="100%", thickness=0.6, color=LINE, spaceBefore=4, spaceAfter=8))
story.append(para(f"BGA Reflow Studio — PC410 Controller Setup · Version {VERSION} · © Glow Electronics", "CoverMeta"))

def footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(LINE); canvas.setLineWidth(0.5)
    canvas.line(18*mm, 14*mm, A4[0]-18*mm, 14*mm)
    canvas.setFont("Helvetica", 8); canvas.setFillColor(MUTED)
    canvas.drawString(18*mm, 9*mm, "BGA Reflow Studio — PC410 Controller Setup")
    canvas.drawRightString(A4[0]-18*mm, 9*mm, f"Page {doc.page}")
    canvas.restoreState()

doc = SimpleDocTemplate(OUT, pagesize=A4,
                        leftMargin=18*mm, rightMargin=18*mm, topMargin=16*mm, bottomMargin=20*mm,
                        title="BGA Reflow Studio - PC410 Controller Setup", author="Glow Electronics")
doc.build(story, onFirstPage=footer, onLaterPages=footer)
print("Wrote", OUT)
