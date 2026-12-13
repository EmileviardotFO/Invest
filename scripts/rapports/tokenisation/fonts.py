"""Convertit les polices Inter (OTF/CFF, installées dans /usr/share/fonts/opentype/inter) en TrueType pour ReportLab.
Usage : python3 fonts.py  → crée fonts/*.ttf à côté du script."""
from fontTools.ttLib import TTFont, newTable
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
import os
os.makedirs("fonts", exist_ok=True)
def conv(src, dst):
    f = TTFont(src); gs = f.getGlyphSet(); order = f.getGlyphOrder()
    glyf = newTable("glyf"); glyf.glyphs = {}; glyf.glyphOrder = order
    for n in order:
        pen = TTGlyphPen(gs); gs[n].draw(Cu2QuPen(pen, 1.0, reverse_direction=True)); glyf.glyphs[n] = pen.glyph()
    f["glyf"] = glyf; f["loca"] = newTable("loca"); m = f["maxp"]; m.tableVersion = 0x00010000
    for a in ("maxZones", "maxTwilightPoints", "maxStorage", "maxFunctionDefs", "maxInstructionDefs",
              "maxStackElements", "maxSizeOfInstructions", "maxComponentElements"): setattr(m, a, 0)
    m.maxZones = 1; del f["CFF "]; f["head"].glyphDataFormat = 0; f.sfntVersion = "\x00\x01\x00\x00"; f.save(dst)
d = "/usr/share/fonts/opentype/inter/"
for s, o in [("Inter-Regular", "Inter"), ("Inter-Bold", "Inter-Bold"), ("Inter-Italic", "Inter-Italic"),
             ("Inter-SemiBold", "Inter-SemiBold"), ("InterDisplay-Bold", "InterDisplay-Bold")]:
    conv(d + s + ".otf", f"fonts/{o}.ttf")
print("ok")
