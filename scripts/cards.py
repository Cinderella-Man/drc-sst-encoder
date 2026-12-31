"""Generate solder-side views and capacitor placements for the 30 December reader."""
from pathlib import Path
from math import cos, sin, radians
import os
import subprocess
import re
import sys

from pypdf import PdfReader
from reportlab import rl_config
rl_config.useA85 = 0
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfbase import pdfmetrics as fonts
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

base = Path(__file__).resolve().parents[1]
# Keep the image resource name independent of the checkout path.
os.chdir(base)
links = {
    'manual': 'https://files.waveshare.com/upload/9/95/RS485-Board-UserManual.pdf',
    'schem': 'https://files.waveshare.com/upload/b/bf/RS485-Board-Schematic.pdf',
    'max': 'https://www.maxlinear.com/ds/sp3485.pdf',
}
links['ceramic'] = 'https://www.murata.com/en-global/support/faqs/capacitor/ceramiccapacitor/mnt/0032'
for name, weight in [('m', 'Semibold'), ('b', 'Bold'), ('x', 'Black')]:
    fonts.registerFont(TTFont(name, f"/usr/share/fonts/truetype/lato/Lato-{weight}.ttf"))
W, H = landscape(A4)
scale = W / 1000
navy, ink, muted, teal = '#0B2538', '#163948', '#436070', '#006A64'
white, pale, edge = '#FFFFFF', '#EDF5F6', '#BBCED3'
warn, red = '#FFEFE3', '#983411'
gnd, power, a, b = '#16344F', '#802DB0', '#C05808', '#00836E'
target = base / 'docs/bench-cards.pdf'
pdf = Canvas(str(target), pagesize=(W,H), pageCompression=1, lang='en', invariant=1)
pdf.setTitle('DRC SST | E1 cable and ESP32 reader')
pdf.setAuthor('DRC SST encoder project')


def label(x, y, value, size=13, font='b', color=ink, align='l', limit=999):
    width = fonts.stringWidth(value, font, size)
    assert width <= limit, (value, width, limit)
    x -= width * {'c': .5, 'l': 0, 'r': 1}[align]
    assert x >= 0 and x+width <= 1000, value
    pdf.setFillColor(HexColor(color))
    pdf.setFont(font, size)
    pdf.drawString(x, H/scale-y, value)
    return width


def box(x, y, w, h, color, outline=None, radius=0):
    pdf.setFillColor(HexColor(color))
    if outline:
        pdf.setStrokeColor(HexColor(outline))
        pdf.setLineWidth(1)
    pdf.roundRect(x, H/scale-y-h, w, h, radius, fill=1, stroke=int(bool(outline)))


def dot(x, y, r, color):
    pdf.setFillColor(HexColor(color))
    pdf.circle(x, H/scale-y, r, stroke=0, fill=1)


def wire(points, color, width=4):
    path = pdf.beginPath()
    for i, (x, y) in enumerate(points):
        (path.lineTo if i else path.moveTo)(x, H/scale-y)
    pdf.setLineCap(1)
    pdf.setLineJoin(1)
    for w, c in ((width+3, white), (width, color)):
        pdf.setStrokeColor(HexColor(c))
        pdf.setLineWidth(w)
        pdf.drawPath(path)


def lines(x, y, items, width=276, size=13.3, spacing=17.5, color=ink):
    for line in items:
        label(x, y, line, size, 'm', color, limit=width)
        y += spacing


def heading(y, text, color=navy):
    box(678, y, 294, 26, color, radius=3)
    label(690, y+18, text, 14.3, 'x', white, limit=271)


def start(num, title, lead):
    pdf.scale(scale, scale)
    pdf.bookmarkPage(str(num))
    pdf.addOutlineEntry(title, str(num))
    box(0, 0, 1000, 6, teal)
    label(28, 29, 'DRC SST    /    SST-10-N4-96C-S558    •    UNIT E1', 11.6, 'x', teal)
    label(972, 29, f'BENCH CARDS    /    0{num} OF 05', 11.6, 'x', teal, 'r')
    label(27, 62, title, 26.5, 'x', navy, limit=947)
    label(28, 85, lead, 14.2, 'b', muted, limit=946)


def end(text, capacitor_page=False):
    box(28, 623, 944, 34, warn, radius=3)
    label(40, 645, text, 13.6, 'x', red, limit=922)
    x = 28
    sources = [('Waveshare • pins', 'manual'), ('Schematic • 120 Ω', 'schem'),
               ('SP3485 • 3.3 V', 'max')]
    if capacitor_page:
        sources[1] = ('Murata • polarity', 'ceramic')
    for desc, key in sources:
        size = label(x, 685, desc, 11.8, 'b', teal)
        pdf.linkURL(links[key], (x,H/scale-688,x+size,H/scale-672), relative=1, thickness=0)
        x += size + 22
    label(972, 685, 'M1 = A, farther from ESP32     /     M2 = B, closer to ESP32', 11.6, 'b', muted, 'r')
    pdf.showPage()


# Count x from the left and y from the top of the solder-side photo.
# The copper rectangles at the edges are not counted. The lettered rows are A..Z.
rows = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
modules = {'M1': ['VCC', 'GND', 'RO', 'DI', 'RSE'], 'M2': ['RSE', 'DI', 'RO', 'GND', 'VCC']}
esp_p = 'VIN GND D13 D12 D14 D27 D26 D25 D33 D32 D35 D34 VN VP EN'.split()
esp_z = '3V3 GND D15 D2 D4 RX2 TX2 D5 D18 D19 D21 RX0 TX0 D22 D23'.split()
pad = {}
for mod, x, y in [('M1',14,1), ('M2',1,10)]:
    for i, pin in enumerate(modules[mod]):
        pad[mod+'.'+pin] = (x,y+i)
for letter, order in [('P',esp_p), ('Z',esp_z)]:
    for i, pin in enumerate(order):
        pad[letter+'.'+pin] = (31-i,rows.index(letter)+1)
assert len(pad)==len(set(pad.values()))==40
assert pad['P.D32']==(22,16) and pad['P.D33']==(23,16) and pad['P.D25']==(24,16)
assert pad['Z.3V3']==(31,26) and pad['P.VIN']==(31,16)
fw = (base/'firmware/encoder_probe/encoder_probe.ino').read_text()
assert re.search(r'PIN_A = 32, PIN_B = 33', fw) and 'PIN_Z = 25' in fw
photo = Path('assets/photos/underside.jpg')
photo_pins = dict(zip(['M1.'+s for s in modules['M1']]+['M2.'+s for s in modules['M2']],
                      [(1697,263),(1697,354),(1697,441),(1697,530),(1697,616),
                       (582,1055),(584,1140),(586,1225),(589,1310),(592,1395)],strict=True))
# Two short leads to existing joints. These are components, never wire links.
caps = {'C1': ('M1.VCC','M1.GND'), 'C2': ('M2.GND','M2.VCC')}
assert [[pad[p] for p in caps[name]] for name in caps]==[[(14,1),(14,2)],[(1,13),(1,14)]]

# Bend coordinates only guide insulated leads. Only named ends touch the board.
wires = [
    ('M1.DI','M1.RSE',gnd,[]),
    ('M2.DI','M2.RSE',gnd,[]),
    ('M1.DI','M1.GND',gnd,[(12.6,4),(12.6,2)]),
    ('M2.DI','M2.GND',gnd,[(0,11),(0,13)]),
    ('P.D25','P.GND',gnd,[(24,17.4),(30,17.4)]),
    ('M1.GND','P.GND',gnd,[(14.7,2.7),(28,2.7),(30,4.7)]),
    ('M2.GND','Z.GND',gnd,[(1.7,12.3),(7,12.3),(14.7,20),(26,20),(30,24)]),
    ('M1.VCC','Z.3V3',power,[(14,0),(28.7,0),(32,3.3),(32,25)]),
    ('M2.VCC','Z.3V3',power,[(1,15),(7,15),(13.2,21.2),(25.2,21.2),(29.2,25.2),(31,25.2)]),
    ('M1.RO','P.D32',a,[(14.6,3.6),(16.3,3.6),(22,9.3)]),
    ('M2.RO','P.D33',b,[(1.6,11.4),(21.2,11.4),(23,13.2)]),
]
# The two GND pins are common on the ESP32. Verify that link before using this plan.
nets = {power:{'Z.3V3','M1.VCC','M2.VCC'},a:{'P.D32','M1.RO'},b:{'P.D33','M2.RO'},
        gnd:{'P.GND','Z.GND','P.D25'} | {k for k in pad if k.split('.')[1] in ('DI','RSE','GND')}}
for net, ends in nets.items():
    pairs=[(u,v) for u,v,c,_ in wires if c==net]
    if net==gnd:
        pairs.append(('P.GND','Z.GND'))
    found={pairs[0][0]}
    for _ in pairs:
        for u,v in pairs:
            if u in found or v in found:
                found.update((u,v))
    assert found==ends
assert len(set.union(*nets.values())) == sum(map(len,nets.values()))
assert all(u in nets[c] and v in nets[c] for u,v,c,_ in wires)
assert all(len(set(ends) & nets[power]) == len(set(ends) & nets[gnd]) == 1 for ends in caps.values())


def badge(x, y, text, color, width, size=12):
    box(x-width/2, y-9, width, 18, color, radius=4)
    label(x,y+size*.34,text,size,'x',white,'c',width-3)


def ring(x,y,r,color):
    dot(x,y,r+1.4,white)
    dot(x,y,r,color)
    dot(x,y,r*.33,white)


def ceramic(name, points, large=False):
    """Draw the two leads separately, with the ceramic body to the right."""
    top, bottom = (points[k] for k in caps[name])
    assert top[1] < bottom[1]
    cx = max(top[0],bottom[0]) + (113 if large else 40)
    cy = (top[1]+bottom[1])/2
    half_w, half_h = (43,42) if large else (15,12)
    for (x,y),sign in [(top,-1),(bottom,1)]:
        wire([(x,y),(cx-half_w,cy+sign*(28 if large else 7))],
             '#A55B08',5 if large else 2.8)
    box(cx-half_w-1,cy-half_h-1,half_w*2+2,half_h*2+2,white,radius=6)
    box(cx-half_w,cy-half_h,2*half_w,2*half_h,'#FFCB4E','#77400A',5)
    if large:
        label(cx,cy-5,name,22,'x',navy,'c')
        label(cx,cy+20,'104',19,'b',navy,'c')
    else:
        label(cx,cy+4,name,11.5,'x',navy,'c')


def first():
    start(3, 'Four short links set both receivers to listen',
          'Disconnect USB, power and probe. Face the solder side exactly as shown. Find the two rows of 15 joints on the lower right.')
    # The PDF embeds the entire original JPEG. Overlay registration uses fractions of its frame.
    w=640
    h=w*.75
    x0=24
    y0=117
    pdf.drawImage(str(photo),x0,H/scale-y0-h,w,h)
    def pt(x,y):
        return x0+w*x/3669, y0+h*y/2752
    pts = {pin:pt(*p) for pin,p in photo_pins.items()}
    for n,(one,two,net,_) in enumerate(wires[:4],1):
        p,q=pts[one],pts[two]
        path=[p,q] if n<3 else [p,(p[0]-23,p[1]),(q[0]-23,q[1]),q]
        wire(path,net,4.4)
    for name,(x,y) in pts.items():
        mod,kind=name.split('.')
        color={'VCC':power,'RO':a if mod=='M1' else b}.get(kind,gnd)
        ring(x,y,5.25,color)
        shift=(modules[mod].index(kind)-2)*5
        if name != 'M2.RO':
            wire([(x+7,y),(x+31,y+shift)],color,1.3)
        badge(x+52,y+shift,kind,color,42,11.3)
    badge(232,181,'M1   /   CH A',a,117,12.5)
    badge(286,301,'M2   /   CH B',b,117,12.5)
    # Open inspection marks keep the two extra solder spots visible.
    for x,y in [pt(676,1223),pt(3055,1625)]:
        for radius, color, width in [(6,white,3.8),(6,'#FFB000',2.2)]:
            pdf.setStrokeColor(HexColor(color))
            pdf.setLineWidth(width)
            pdf.circle(x,H/scale-y,radius,fill=0,stroke=1)
    badge(283,334,"Inspect yellow rings",red,145,10.6)
    badge(493,452,'ESP32    /    LEAVE FOR CARD 4',navy,236,12.2)
    box(300,536,308,37,navy,radius=5)
    label(454,551,'Route around the centre RO pad.',12.2,'x',white,'c')
    label(454,566,'Solder only the ends of each wire.',12.2,'b',white,'c')
    heading(116,'1    Confirm every pin with a meter')
    lines(681,162,['Touch the labelled pin on the module',
                   'and find its joint underneath. Count',
                   'each set of five from the top. Each',
                   'board measured 120 Ω across A and B.'])
    heading(233,'2    M1   /   top centre',a)
    lines(681,279,['Link pads 4 and 5 (DI and RSE, D to E).',
                   'Use insulated wire from 4 to 2',
                   '(DI to GND). Route around RO.'])
    heading(337,'3    M2   /   left edge',b)
    lines(681,383,['Link pads 1 and 2 (RSE and DI, J to K).',
                   'Use insulated wire from 2 to 4',
                   '(DI to GND). Route around RO.'])
    heading(441,'4    Check before moving on')
    lines(681,487,['On each module, GND, DI and RSE',
                   'must have continuity. Check for shorts',
                   'to RO or VCC. Inspect stray solder at',
                   'the pad beside the centre of M2 in',
                   'row L and the pad below VIN on this',
                   'example. Look over your own joints.'])
    end('Keep RO free of these links. Card 4 shows the insulated wires to the ESP32. Card 5 shows where to fit the capacitors.')


def at(x,y):
    return 66+(x-1)*18.55, 134+(y-1)*18.0


def board():
    box(26,107,636,502,'#DFEEE8','#82A79A',9)
    for x in range(1,32):
        for y in range(1,27):
            px,py=at(x,y)
            dot(px,py,5.8,'#A9C6BB')
            dot(px,py,3.8,'#F9FCFA')
    for x in [41,649]:
        for y in [120,597]:
            dot(x,y,9,'#7B9C93')
            dot(x,y,6,white)
    for y in range(1,27):
        if y in [1,16,26]:
            continue
        label(652,at(1,y)[1]+3.7,rows[y-1],10.4,'x',muted,'c')
    for i in range(1,16):
        label(at(32-i,1)[0],604,str(i),10.2,'x',navy,'c')
    for u,v,col,bends in wires:
        wire([at(*pad[u])]+[at(*p) for p in bends]+[at(*pad[v])],col,4.4)
    for name in caps:
        ceramic(name, {k:at(*pad[k]) for k in caps[name]})
    for name, pos in pad.items():
        x,y=at(*pos)
        color=next((k for k, members in nets.items() if name in members),None)
        if color:
            ring(x,y,6.1,color)
        else:
            dot(x,y,5.7,'#849991')
            dot(x,y,2.1,white)
    for pin in modules['M1']:
        key='M1.'+pin
        x,y=at(*pad[key])
        col=next(k for k,v in nets.items() if key in v)
        badge(x-66,y,pin,col,44,11.0)
    badge(175,170,'M1   /   A',a,81,12.4)
    badge(129,260,'M2   /   B',b,83,12.4)
    badge(125,296,'1   RSE',gnd,59,11)
    badge(125,315,'2   DI',gnd,59,11)
    box(43,413,136,68,white,edge,5)
    for j,(s,col) in enumerate([('3    RO',b),('4    GND',gnd),('5    VCC',power)]):
        label(54,431+j*19,s,12.4,'x',col)
    label(169,431,'→ D33',11.7,'x',b,'r')
    label(169,450,'→ GND',11.7,'x',gnd,'r')
    label(169,469,'→ 3V3',11.7,'x',power,'r')
    # Pin numbers in the 15-pad ESP32 rows are counted from the right, at USB.
    box(354,433,279,17,white,edge,3)
    for i in range(1,16):
        x,y=at(32-i,16)
        if i==1:
            dot(x,y,6,red)
            label(x,y+3,'×',11,'x',white,'c')
        label(x,y+41,str(i),10.8,'x',navy,'c')
    label(646,407,'P',11.4,'x',navy,'c')
    label(646,587,'Z',11.4,'x',navy,'c')
    badge(144,540,'Solder ends only',navy,170,12.3)
    badge(144,562,'Use insulated wire',navy,170,12.3)
    box(271,508,251,61,white,edge,5)
    label(396,524,'ESP32    /    USB AT RIGHT',11.6,'x',navy,'c')
    for xx,value,color in [(285,'P10   D32',a),(366,'P9   D33',b),(448,'P8   D25',gnd)]:
        label(xx,543,value,11.9,'x',color)
    label(285,561,'Z2   GND',11.9,'x',gnd)
    label(366,561,'Z1   3V3',11.9,'x',power)
    label(448,561,'P2   GND',11.9,'x',gnd)
    badge(549,370,'P2  GND',gnd,66,11.8)
    badge(549,342,'P1   VIN   ×',red,69,11.5)
    badge(367,288,'RO  →  D32',a,96)
    badge(249,303,'RO  →  D33',b,96)


def second():
    start(4,'Solder side   /   Wire the reader',
          'Count the 15 joints in P and Z from the right, starting at USB. Check the names on your own board with a meter before soldering.')
    board()
    heading(111,'5    Ground   /   navy wires')
    lines(681,156,['Test P2 to Z2 for continuity. Both are',
                   'ground. Wire P2 to P8 (D25) and',
                   'P2 to M1 GND. Connect Z2 to M2 GND.',
                   'Keep VIN (P1) free.'])
    heading(231,'6    Signals   /   centre pads')
    lines(681,276,['M1   RO  →  P10  (D32, channel A)'],color=a)
    lines(681,295,['M2   RO  →  P9    (D33, channel B)'],color=b)
    lines(681,315,['Keep crossings insulated.'])
    heading(337,'7    Power   /   purple wires',power)
    lines(681,382,['Check the chip markings. This plan',
                   'uses the 3.3 V SP3485 version.',
                   'Connect Z1 (3V3) to both VCC pins.',
                   'VCC is at the top on M1, bottom on M2.',
                   'The yellow parts are 100 nF capacitors.',
                   'See card 5 for close-ups.'])
    heading(494,'8    Meter   /   power off')
    lines(681,538,['Check each wire end to end. Rule out',
                   'shorts from 3V3 to GND, VIN and RO.',
                   'Check that the two RO pins are separate.',
                   'Inspect neighbouring joints.'])
    end('After card 5 and all continuity checks, use USB alone. Expect about 3.3 V from VCC to GND on each module. Keep VIN free.')


def zoom(x0, mod, name, title, caption, col):
    # Show the original photo through two PDF viewports, without rotating the board.
    w, h, y0 = 462, 286, 145
    box(x0,109,w,36,col,radius=4)
    label(x0+14,133,title,16,'x',white,limit=w-22)
    mx,my = photo_pins[mod+'.RO']
    z = .515
    left = x0+186-mx*z
    top = y0+h/2-my*z
    pdf.saveState()
    clip = pdf.beginPath()
    clip.rect(x0,H/scale-y0-h,w,h)
    pdf.clipPath(clip,stroke=0,fill=0)
    pdf.drawImage(str(photo),left,H/scale-top-2752*z,3669*z,2752*z)
    points = {k:(left+px*z,top+py*z) for k,(px,py) in photo_pins.items() if k.startswith(mod+'.')}
    ceramic(name,points,True)
    for i,kind in enumerate(modules[mod],1):
        x,y = points[mod+'.'+kind]
        important = kind in ('VCC','GND')
        color = {'VCC':power,'GND':gnd}.get(kind,muted)
        if important:
            ring(x,y,13.4,color)
        else:
            pdf.setStrokeColor(HexColor(white))
            pdf.setLineWidth(1.7)
            pdf.circle(x,H/scale-y,12,fill=0,stroke=1)
        box(x0+45,y-14,114,28,color,white,4)
        label(x0+60,y+5.3,f'{i}     {kind}',15.5,'x' if important else 'b',white)
    pdf.restoreState()
    box(x0,431,w,38,pale)
    label(x0+w/2,456,caption,16,'x',ink,'c',w-10)


def third():
    start(5,'Three ceramic capacitors   /   100 nF each',
          'Disconnect USB, supply and encoder. Use the same solder-side orientation as card 3. Count each column of five joints from the top.')
    zoom(28,'M1','C1','C1    /    M1 at the top centre',
         'Top two pads     •     1 VCC   and   2 GND',a)
    zoom(510,'M2','C2','C2    /    M2 at the left edge',
         'Bottom two pads     •     4 GND   and   5 VCC',b)
    label(28,500,'At each module    /    one lead per joint',17,'x',navy)
    lines(28,525,['Use two 100 nF ceramic capacitors, often marked 104.',
                  'Either way round works. Confirm the VCC and GND pads.',
                  'Keep the leads short and solder to the existing joints.',
                  'Leave clearance to nearby pads and between the leads.',
                  'Keep the power wires from card 4 on the same joints.'],
          width=459,size=14,spacing=19)
    box(510,484,462,126,'#F1F4F7',edge,5)
    label(524,506,'C3    /    where the encoder cable enters the reader',15.8,'x',navy)
    label(524,527,'Fit the third 100 nF capacitor across the probe supply.',13.6,'b',muted)
    for y,c,txt in [(551,'#AD2E1F','Red     •   pin 1   •   +5 V'),
                    (590,'#1954A0','Blue    •   pin 2   •   0 V')]:
        label(524,y+4,txt,13.5,'x',c)
        wire([(733,y),(939,y)],c,3.8)
    for y,dy in [(551,566),(590,575)]:
        wire([(829,y),(829,dy)],navy,2.7)
        wire([(815,dy),(843,dy)],navy,3.1)
        dot(829,y,4.6,'#AD2E1F' if y==551 else '#1954A0')
    label(852,575,'C3',13,'x',navy)
    end('Never bridge a capacitor with solder or wire. Check each supply for sustained shorts to ground before connecting power.',True)


def plug():
    start(1, 'Which side of the connector am I looking at?',
          'Hold the key at 12 o’clock. E1 contact numbers are workshop labels. Prove the pinout independently on your unit before using this plan.')
    for cx,sign,title,desc in [(183,1,'Encoder pins','Look at the outside of E1'),
                               (500,1,'Loose plug • solder side','Look into the wire cups'),
                               (817,-1,'Loose plug • socket face','Look into the holes')]:
        box(cx-155,108,310,299,pale,edge,7)
        label(cx,138,title,19,'x',navy,'c')
        label(cx,159,desc,13,'m',muted,'c')
        dot(cx,287,100,navy)
        dot(cx,287,90,'#C6DAE0')
        box(cx-12,182,24,24,navy,radius=3)
        label(cx,178,'KEY',11,'x',teal,'c')
        for n in range(1,10):
            angle = radians(-67.5-(n-1)*45)
            x = cx + (73*cos(angle)*sign if n<9 else 0)
            y = 287 + (73*sin(angle) if n<9 else 0)
            colour = {1:'#B52E25',2:gnd,3:a,8:a,4:b,7:b,9:navy}.get(n,muted)
            dot(x,y,19,colour)
            label(x,y+6,str(n),18,'x',white,'c')
    box(28,424,944,26,navy,radius=4)
    for x,title in [(43,'PIN'),(109,'FUNCTION'),(317,'LAPP 0035802'),(557,'READER END'),(791,'PAIR')]:
        label(x,442,title,12.5,'x',white)
    for i,(pin,fn,core,where,pair,c) in enumerate([
            ('1 / 2','+5 V / return','Red / blue','Supply + / shared 0 V','Power',navy),
            ('3 / 8','A+ / A−','Grey / pink','M1 screws A / B','Channel A',a),
            ('4 / 7','B+ / B−','Green / yellow','M2 screws A / B','Channel B',b),
            ('9','Shield','Braid via pigtail','Insulate braid','Shield',navy),
            ('5 / 6','Leave empty','White / brown unused','Insulate at both ends','Spare',muted)]):
        y=451+i*31
        if not i%2:
            box(28,y,944,31,pale)
        for x,s in zip([43,109,317,557,791],[pin,fn,core,where,pair],strict=True):
            label(x,y+21,s,14.4,'b',c)
    end('Strip 15 mm of outer jacket for this plug. Check all nine positions. Keep 2 and 9 separate in the loose cable. Never power pins 4 and 7.')


def system():
    start(2,'Two supplies share a return',
          'Follow the labels at the screw terminals. Each module receives one differential pair. Only its 3.3 V logic output goes to the ESP32.')
    def panel(x,y,w,h,title,items,col):
        box(x,y,w,h,pale,edge,6)
        box(x,y,w,34,col,radius=5)
        label(x+12,y+23,title,15,'x',white,limit=w-22)
        lines(x+13,y+58,items,width=w-24,size=14,spacing=22)
    panel(28,116,253,104,'Encoder supply',['Regulated +5 V DC','Use a verified current limit.'],red)
    panel(715,116,257,104,'Reader supply',['USB data and power','Computer to ESP32 Micro-B'],navy)
    panel(28,291,253,224,'SST   /   E1',['1     Red     +5 V supply','2     Blue    supply return','3     Grey    A+','8     Pink     A−','4     Green  B+','7     Yellow  B−','9     Braid   plug end only'],navy)
    panel(402,244,197,122,'M1   /   A     •     120 Ω',['A   grey       B   pink','RO to GPIO32','DI and RSE to GND'],a)
    panel(402,393,197,122,'M2   /   B     •     120 Ω',['A   green    B   yellow','RO to GPIO33','DI and RSE to GND'],b)
    panel(715,291,257,224,'ESP32   /   USB powered',['3V3 to both VCC pins','GND to both GND pins','D32   channel A','D33   channel B','D25   tied to GND','VIN    leave free','D26 and D27   leave free'],navy)
    for x,c in [(90,'#B52E25'),(205,gnd),(844,navy)]:
        wire([(x,220),(x,291)],c,4)
    for x,s,c in [(90,'+5 V',red),(205,'0 V',gnd),(844,'USB',navy)]:
        badge(x,255,s,c,61)
    for y,dy,col in [(389,298,a),(411,322,a),(433,447,b),(455,471,b)]:
        wire([(281,y),(308,y),(375,dy),(402,dy)],col,3.8)
    for y,dy,col in [(320,389,a),(469,411,b)]:
        wire([(599,y),(625,y),(687,dy),(715,dy)],col,4)
    box(28,531,944,76,pale,edge,6)
    label(45,554,'COMMON RETURN',13.5,'x',navy)
    label(210,554,'Supply −  ↔  blue wire to pin 2  ↔  ESP32 GND  ↔  both module grounds. Use a dedicated return wire.',14,'b',ink)
    label(45,578,'CAPACITORS',13.5,'x',navy)
    label(210,578,'C1 and C2 across 3V3 and GND at the receivers. C3 across red and blue at the cable entry.',14,'b',ink)
    label(210,597,'Each is 100 nF in parallel with its supply. Keep the two positive rails separate.',13.2,'m',muted)
    end('Keep 5 V away from VIN, 3V3, receiver VCC and GPIO. Switch both supplies off before plugging in the probe. Power USB first, then E1.')


plug()
system()
first()
second()
third()
pdf.save()
doc=PdfReader(target,strict=True)
assert len(doc.pages)==5
assert doc.pages[2].images[0].data==doc.pages[4].images[0].data==photo.read_bytes()
assert all(name in doc.pages[i].extract_text() for name in caps for i in [3,4])
assert 'C3' in doc.pages[4].extract_text()
for p in doc.pages:
    assert len(p['/Annots'])==3
print('Verified 40 pins, 11 jumpers, four nets, C1/C2 connections, five pages and original JPEG.')
subprocess.run(['pdftoppm', '-png', '-scale-to', '1550', str(target),
                str(base/'assets/diagrams/card')],check=True)
