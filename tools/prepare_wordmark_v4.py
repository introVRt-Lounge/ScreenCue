"""Create a new original-lettering wordmark asset from the user's source image.
Only local alpha extraction, a wordmark mask, outline, and shadow are applied.
"""
from pathlib import Path
from PySide6.QtCore import Qt,QPointF,QRectF
from PySide6.QtGui import QImage,QColor,QPainter,QPainterPath,QPolygonF
from screencue.branding import tight_image

import argparse
parser=argparse.ArgumentParser(description='Extract the undecorated original wordmark from the supplied 1536x1024 source.')
parser.add_argument('source',type=Path)
args=parser.parse_args()
source=QImage(str(args.source))
assert not source.isNull()
# Trace the wordmark boundary, excluding the arcs above and the tagline below.
polygon=[(160,458),(226,237),(372,237),(359,292),(478,292),(542,254),(607,254),
         (587,294),(850,294),(850,249),(1267,249),(1267,285),(1374,285),
         (1328,460),(1272,460),(1272,499),(1100,460)]
mask_path=QPainterPath();mask_path.addPolygon(QPolygonF([QPointF(x,y) for x,y in polygon]));mask_path.closeSubpath()
mask_path.addRect(QRectF(382,480,764,72))
mask=QImage(source.size(),QImage.Format.Format_ARGB32);mask.fill(0)
p=QPainter(mask);p.fillPath(mask_path,QColor('white'));p.end()
ink=QImage(source.size(),QImage.Format.Format_ARGB32);ink.fill(0)
for y in range(230,554):
    for x in range(155,1380):
        if not mask.pixelColor(x,y).alpha():continue
        c=source.pixelColor(x,y);rgb=(c.red(),c.green(),c.blue());peak=max(rgb)
        if peak<=35:continue
        alpha=min(255,round((peak-35)*255/80))
        # Retain opaque neon faces; unmatte only the remaining faint edge pixels.
        if alpha<255:
            rgb=tuple(min(255,round(v*255/max(1,alpha))) for v in rgb)
        ink.setPixelColor(x,y,QColor(*rgb,alpha))
ink=tight_image(ink)
pad=14
result=QImage(ink.width()+pad*2,ink.height()+pad*2,QImage.Format.Format_ARGB32);result.fill(0)
black=ink.copy();p=QPainter(black);p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn);p.fillRect(black.rect(),QColor('black'));p.end()
p=QPainter(result)
# Soft, low-opacity directional shadow, followed by a thin opaque outline.
p.setOpacity(0.12)
for dx,dy in [(8,8),(10,8),(8,10),(6,8),(8,6)]:p.drawImage(pad+dx,pad+dy,black)
p.setOpacity(0.30);p.drawImage(pad+6,pad+6,black)
p.setOpacity(1)
for dx,dy in [(-4,0),(4,0),(0,-4),(0,4),(-3,-3),(3,-3),(-3,3),(3,3)]:p.drawImage(pad+dx,pad+dy,black)
p.drawImage(pad,pad,ink);p.end()
assert tight_image(result).save('assets/wordmark-original-readability-v4.png')
print('Saved new original-lettering wordmark with reduced glow, outline, and shadow; source unchanged')
