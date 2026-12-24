exec(open('card2.py').read().split("if __name__")[0])
CAST=[l.split('|') for l in """AALIYAH|AALIYAH|PUGLIA|TOKA|Aaliyah Puglia
ALEXIS|ALEXIS|LEVINE|SAVU|Alexis Levine
ANA|ANA|SANI|SAVU|Ana Sani
JELLY|ANGELICA "JELLY"|LOBLACK|TOKA|Angelica Jelly Loblack
BRADY|BRADY|BOOKER|TOKA|Brady Booker
CARTER|CARTER|KRULL|SAVU|Carter Krull
CRISTIAN|CRISTIAN|CHAVEZ|SAVU|Cristian Chavez
KILBY|DANNY|KILBY|TOKA|Danny Kilby
DEVIN|DEVIN|WAY|TOKA|Devin Way
ERIC|ERIC|MACKSOUD|SAVU|Eric Macksoud
JENNA|JENNA|DOORE|TOKA|Jenna Doore
KRISTIN|KRISTIN|FLICKINGER|SAVU|Kristin Flickinger
LEWIS|LEWIS|KELLY|TOKA|Lewis Kelly
LINNEA|LINNEA|CAPOBIANCO|SAVU|Linnea Capobianco
MAGGIE|MAGGIE|NESTOR|TOKA|Maggie Nestor
MIKE|MIKE|PINSKY|TOKA|Mike Pinsky
ORI|ORI|JEAN-CHARLES|SAVU|Ori Jean-Charles
PATT|PATT|CANNADAY|TOKA|Patt Cannaday
ROB|ROB|ANTONSON|SAVU|Rob Antonson
SHARONDA|SHARONDA|COX|SAVU|Sharonda Cox
THIEN AN|THIEN AN|NGUYEN|TOKA|Thien An Nguyen""".splitlines()]
import glob,os
KEYS={'Aaliyah Puglia':'AaliyahPuglia','Alexis Levine':'AlexisLevine','Ana Sani':'AnaSani','Angelica Jelly Loblack':'Angelica_Jelly_Loblack','Brady Booker':'BradyBooker','Carter Krull':'CarterKrull','Cristian Chavez':'CristianChavez','Danny Kilby':'Danny_Kilby_Kilby','Devin Way':'DevinWay','Eric Macksoud':'EricMacksoud','Jenna Doore':'JennaDoore','Kristin Flickinger':'KristinFlickinger','Lewis Kelly':'LewisKelly','Linnea Capobianco':'LinneaCapobianco','Maggie Nestor':'MaggieNestor','Mike Pinsky':'MikePinsky','Ori Jean-Charles':'Ori-JeanCharles','Patt Cannaday':'PattCannaday','Rob Antonson':'RobAntonson','Sharonda Cox':'SharondaCox','Thien An Nguyen':'TheinAnNguyen'}
def hires(fn):
    # the tall 1280-wide full-body shot from the CBS set for this castaway
    hits=[p for p in glob.glob(PICS+f'3197255_SRVR_S51_{KEYS[fn]}_*.webp') if Image.open(p).height>1500]
    assert len(hits)==1,(fn,hits); return hits[0]
for bw,name in ((False,'Color'),(True,'BW')):
    c=canvas.Canvas(f'Survivor 51 Cast Photos {name}.pdf',pagesize=(W,H))
    for head,first,last,tribe,fn in CAST:
        card(c,first,last,tribe,hires(fn),bw=bw,head=head)
    c.save()
