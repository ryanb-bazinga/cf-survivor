import sys
from PIL import Image, ImageOps
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
pdfmetrics.registerFont(TTFont('Extenda','extenda_u.ttf'))
pdfmetrics.registerFont(TTFont('Aileron','aileron_u.ttf'))
from fontTools.ttLib import TTFont as FT
ft=FT('extenda_u.ttf'); CAP=ft['OS/2'].sCapHeight/ft['head'].unitsPerEm
PICS='/mnt/user-data/uploads/Survivor/Season 51/Graphics/Survivor Pictures/'
LOGO='/mnt/user-data/uploads/Survivor/Season 51/Graphics/US_S51_logo.png'
NAVY=(0x12,0x19,0x21); ORANGE='#ED8454'
TRIBES={'SAVU':'#5D2C78','TOKA':'#FEE137'}
W,H=612,792

def card(c, first, last, tribe, photo, bw=False, head=None):
    head=head or first
    # background plate: photo full height on the right, navy fading in from the left
    S=3
    plate=Image.new('RGB',(W*S,H*S),NAVY)
    im=Image.open(photo).convert('RGB')
    if bw: im=ImageOps.grayscale(im).convert('RGB')
    ph=H*S; pw=round(im.width*ph/im.height)
    im=im.resize((pw,ph),Image.LANCZOS); px=W*S-pw
    plate.paste(im,(px,0))
    # gradient: solid navy to x0, clear by x1
    x0,x1=int(90*S),int(260*S)
    grad=Image.new('L',(W*S,1),0)
    for x in range(W*S):
        a=255 if x<=x0 else 0 if x>=x1 else int(255*((x1-x)/(x1-x0))**1.6)
        grad.putpixel((x,0),a)
    grad=grad.resize((W*S,H*S))
    plate=Image.composite(Image.new('RGB',plate.size,NAVY),plate,grad)
    import io; buf=io.BytesIO(); plate.save(buf,'JPEG',quality=90); buf.seek(0)
    c.drawImage(ImageReader(buf),0,0,W,H)
    # vertical first name, reading bottom to top
    y0,y1=200,768; capmax=150
    size=min(capmax/CAP, (y1-y0)/ (pdfmetrics.stringWidth(head,'Extenda',1000)/1000))
    c.saveState(); c.translate(26+size*CAP,y0); c.rotate(90)
    c.setFillColor('#FFFFFF' if bw else ORANGE); c.setFont('Extenda',size); c.drawString(0,0,head); c.restoreState()
    # bottom-left block
    c.setFillColor('#FFFFFF'); c.setFont('Aileron',17)
    c.drawString(28,128,first); c.drawString(28,106,last)
    # tribe tag: solid tribe colour, text in whichever of white/navy reads on it
    fill={'SAVU':('#5D2C78','#FFFFFF'),'TOKA':('#FEE137','#121921')}[tribe]
    if bw: fill=('#FFFFFF','#121921')
    tw=pdfmetrics.stringWidth(tribe,'Aileron',14)
    c.setFillColor(fill[0]); c.roundRect(28,58,tw+28,28,4,stroke=0,fill=1)
    c.setFillColor(fill[1]); c.setFont('Aileron',14); c.drawString(42,67,tribe)
    # logo top right
    lg=Image.open(LOGO)
    if bw: lg=Image.merge('RGBA',(*[ImageOps.grayscale(lg.convert('RGB'))]*3, lg.getchannel('A')))
    lw=128; lh=lw*lg.height/lg.width
    c.drawImage(ImageReader(lg),W-lw-22,H-lh-22,lw,lh,mask='auto')
    c.showPage()

if __name__=='__main__':
    c=canvas.Canvas(sys.argv[1],pagesize=(W,H))
    card(c,'SHARONDA','COX','SAVU',PICS+'Sharonda Cox_full.jpg')
    card(c,'SHARONDA','COX','SAVU',PICS+'Sharonda Cox_full.jpg',bw=True)
    c.save()
