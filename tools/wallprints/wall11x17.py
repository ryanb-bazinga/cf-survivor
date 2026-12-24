# Survivor 51 wall headers at 11x17 landscape: logo sheet + SAVU / TOKA / JURY
import io
from PIL import Image, ImageFilter
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
from fontTools.ttLib import TTFont as FT
pdfmetrics.registerFont(TTFont('Extenda','extenda_u.ttf'))
ft=FT('extenda_u.ttf'); CAP=ft['OS/2'].sCapHeight/ft['head'].unitsPerEm
LOGO='/mnt/user-data/uploads/Survivor/Season 51/Graphics/US_S51_logo.png'
W,H=17*72,11*72
NAVY='#121921'

def logo_img():
    lg=Image.open(LOGO).convert('RGBA')
    big=lg.resize((lg.width*5,lg.height*5),Image.LANCZOS)
    rgb=big.convert('RGB').filter(ImageFilter.SMOOTH_MORE).filter(ImageFilter.UnsharpMask(3,90,2))
    a=big.getchannel('A').filter(ImageFilter.GaussianBlur(1.5))
    rgb.putalpha(a); return rgb

def logo_page(c):
    c.setFillColor(NAVY); c.rect(0,0,W,H,stroke=0,fill=1)
    lg=logo_img()
    lw=W-2*72; lh=lw*lg.height/lg.width
    if lh>H-2*72: lh=H-2*72; lw=lh*lg.width/lg.height
    buf=io.BytesIO(); lg.save(buf,'PNG'); buf.seek(0)
    c.drawImage(ImageReader(buf),(W-lw)/2,(H-lh)/2,lw,lh,mask='auto')
    c.showPage()

ROT=[-4,3,-2,4,-3,2]; DY=[0,10,-6,8,-4,6]
def header(c,name,bg,fg):
    c.setFillColor(bg); c.rect(0,0,W,H,stroke=0,fill=1)
    track=0.06
    maxw=W-2*80; capmax=H*0.52
    sz=capmax/CAP
    def total(s): return sum(pdfmetrics.stringWidth(ch,'Extenda',s) for ch in name)+track*s*(len(name)-1)
    if total(sz)>maxw: sz*=maxw/total(sz)
    x=(W-total(sz))/2; y=(H-sz*CAP)/2
    c.setFillColor(fg); c.setFont('Extenda',sz)
    for i,ch in enumerate(name):
        w=pdfmetrics.stringWidth(ch,'Extenda',sz)
        c.saveState(); c.translate(x+w/2,y+sz*CAP/2+DY[i%6]); c.rotate(ROT[i%6])
        c.drawString(-w/2,-sz*CAP/2,ch); c.restoreState()
        x+=w+track*sz
    c.showPage()

c=canvas.Canvas('out/Survivor 51 Wall Headers 11x17.pdf',pagesize=(W,H))
c.setTitle('Survivor 51 Wall Headers 11x17'); c.setAuthor('Ryan Bicker')
logo_page(c)
header(c,'SAVU','#5D2C78','#FFFFFF')
header(c,'TOKA','#FEE137',NAVY)
header(c,'JURY',NAVY,'#F9D002')
c.save()
