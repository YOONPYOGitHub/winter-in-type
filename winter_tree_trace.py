"""Winter in Type: a procedural 3D glyph tree. Requires NumPy, Pillow and ffmpeg.



"""
import argparse
import inspect
import math
import os
from pathlib import Path
import random
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

W, H, FPS, DURATION = 720, 1280, 30, 15
S = 1.5
SIZE = (int(W*S), int(H*S))
OUT = Path(__file__).resolve().parent
FONT = os.environ.get('WINTER_FONT', str(OUT / 'fonts' / 'RobotoMono.ttf'))
F = {n: ImageFont.truetype(FONT, round(n*S)) for n in (12, 14, 16, 18, 19, 21, 28, 37, 46)}
COLS, DX, DY = 111, 6, 9
X0, Y0 = 30, 92
rng = np.random.default_rng(625)

def pine_cloud():
    shoots = []
    for k, base in enumerate(np.linspace(.105,.98,24)):
        radius = (1-base)**.85 * (.77 + .23*math.cos(k*1.17))
        for j in range(10):
            angle = j*math.tau/10 + k*.91 + rng.uniform(-.14,.14)
            u = rng.uniform(.07,1,215)
            length = radius * rng.uniform(.83,1.10)
            r = length*u
            width = (.012+.13*radius)*np.sin(math.pi*u)**.73
            side = rng.normal(0,.48,len(u))*width
            z = base - .105*(1-base)*u + .038*u**5
            z += rng.normal(0,.32,len(u))*width
            x = r*np.cos(angle)-side*np.sin(angle)
            y = r*np.sin(angle)+side*np.cos(angle)
            shoots.append(np.column_stack((x,y,np.clip(z,.02,1))))
    cloud = np.concatenate(shoots)
    return cloud, rng.random(len(cloud))

POINTS, VAR = pine_cloud()
BULB = np.array([(255,162,100),(255,226,155),(180,228,238),(255,200,119)])
NEEDLES = '.:;=xv+#'
spiral_z = np.linspace(.075,.942,960)
spiral_a = spiral_z*math.tau*5.2
spiral_r = (.83 + .055*np.cos(spiral_z*math.tau*5.2))*(1-spiral_z)**.84
STRING = np.column_stack((spiral_r*np.cos(spiral_a),spiral_r*np.sin(spiral_a),spiral_z))


def project(points, angle):
    x, y, z = points.T
    ca, sa = np.cos(angle), np.sin(angle)
    x, depth = x*ca-y*sa, x*sa+y*ca
    scale = 1/(1-.15*depth)
    col = np.rint(55 + 47*x*scale).astype(int)
    row = np.rint(73 - 68*z - 7.0*depth).astype(int)
    return row, col, depth


def grow(z, t):
    p = np.clip((t-.72)/2.45, 0, 1)
    front = .018 + 1.03*p**1.19
    born = (t >= .72) & (z <= front)
    rim = np.clip(1-abs(front-z)/.082, 0, 1)
    return born, rim


def frost(z, variation, light, t):
    settled = np.clip((t-5.8-z*1.1)/2.1, 0, 1)
    ice = (variation > .91) * settled * (.29+.38*light)
    green = np.array([68,175,96]) * (.36+.88*light[:,None])
    return green + ice[:,None]*(np.array([190,221,222])-green)


def ribbon_light(u, t):
    front = (t - 3.12) / 2.45
    if u > front: return 0., 0.
    leading = max(0., 1 - (front-u)*27)
    pulse = .5 + .5*math.cos(26*u - 5*t)
    return min(1., .63 + .18*pulse + .36*leading), leading


snow_rng = random.Random(906)
FLAKES = [(snow_rng.uniform(0,67),snow_rng.uniform(0,55),snow_rng.uniform(.95,5.9),snow_rng.random()*math.tau) for _ in range(190)]
class ScaledDraw:
    def __init__(self, im): self.d = ImageDraw.Draw(im)
    def text(self, xy, *args, **kw): self.d.text(tuple(round(v*S) for v in xy), *args, **kw)
    def shape(self, method, xy, **kw):
        for key in ('width', 'radius'):
            if key in kw: kw[key] = max(1, round(kw[key]*S))
        getattr(self.d, method)(tuple(round(v*S) for v in xy), **kw)
    def line(self, xy, **kw): self.shape('line', xy, **kw)
    def ellipse(self, xy, **kw): self.shape('ellipse', xy, **kw)
    def rounded_rectangle(self, xy, **kw): self.shape('rounded_rectangle', xy, **kw)
    def rectangle(self, xy, **kw): self.shape('rectangle', xy, **kw)

BASE = Image.new('RGB',SIZE); bg = ScaledDraw(BASE)
for y in range(H):
    a = math.exp(-((y-420)/486)**2)
    bg.line((0,y,W,y),width=2,fill=(int(5+5*a),int(8+11*a),int(16+15*a)))
bg.rounded_rectangle((24,942,696,1230),radius=15,fill='#10171f',outline='#344854',width=2)
bg.line((24,991,696,991),fill='#344854')
for j,col in enumerate(('#e4948e','#e7c384','#7bd0ad')): bg.ellipse((41+17*j,961,49+17*j,969),fill=col)


def snow(d, t, foreground):
    layer = FLAKES[146:] if foreground else FLAKES[:146]
    for i,(x,y,v,phase) in enumerate(layer):
        xx = (x + 2.45*math.sin(t*.84+phase)+t*.29) % 66
        yy = (y+t*v) % 55
        far = '.' if i%7 else ':'
        ch = ('·' if i%4 else '+') if foreground else far
        size = 16 if foreground else 12
        ink = '#acccd0' if foreground else '#4c6875'
        xy = (X0+xx*10, Y0+yy*15)
        d.text(xy, ch, font=F[size], anchor='mm', fill=ink)


def trunk(t, angle):
    growth = min(1,max(0,(t-.03)/.85))
    for row in range(int(10*growth)):
        radius = 4-row*.17
        for col in range(-int(radius),int(radius)+1):
            face = math.asin(col/radius)-angle
            grain = .5+.5*math.sin(9*face+row*.53)
            yield row,col,grain


def gift_layout(t, angle):
    for i,phase in enumerate((.28, 2.72, 1.14)):
        age=t-7.35-i*.2
        if age<0: continue
        phase += .14*math.sin(angle)
        depth = math.sin(phase)
        hop = 59*math.exp(-5*age)*abs(math.cos(11*age))
        x = 360+142*math.cos(phase)
        y = 775+18*depth-hop
        yield depth, i, x, y


BLOCK = dict(zip('MERYCHISTA', [
    (17,27,21,21,17,17,17), (31,16,16,30,16,16,31),
    (30,17,17,30,20,18,17), (17,17,10,4,4,4,4),
    (14,17,16,16,16,17,14), (17,17,17,31,17,17,17),
    (31,4,4,4,4,4,31), (15,16,16,14,1,1,30),
    (31,4,4,4,4,4,4), (14,17,17,31,17,17,17),
]))


def title_glyphs(label):
    offset = 0
    for letter in label:
        for y, bits in enumerate(BLOCK.get(letter, ())):
            for x in range(5):
                if bits & (16 >> x):
                    yield offset + x, y
        offset += 6 if letter != ' ' else 4


def bauble(t, i):
    appear = np.clip((t-5.00-i*.084)*4, 0, 1)
    shimmer = .84 + .16*math.cos(2.6*t+i)
    return appear*shimmer


orn_z = np.linspace(.13,.88,27)
orn_a = np.arange(len(orn_z))*2.399963
orn_r = (.89+.10*np.cos(orn_z*math.tau*4.65))*(1-orn_z)**.82
ORN = np.column_stack((orn_r*np.cos(orn_a),orn_r*np.sin(orn_a),orn_z))
ORN_COLOR = ((255,68,72),(255,175,69),(116,206,228),(230,49,82))

ground_rng = random.Random(175)
GROUND = [(x,y,ground_rng.random()) for y in range(731,834,7)
          for x in range(60,667,8)]


def snow_floor(t):
    reach = min(1., max(0., (t-1.08)/2.2))
    for x,y,k in GROUND:
        r = math.hypot((x-360)/312, (y-779)/55)
        if r > reach or k < .33+.30*r: continue
        shadow = math.exp(-((x-378)/133)**2-((y-778)/15)**2)
        tone = (1-r)**.73*(.65+.35*k)*(1-.86*shadow)
        yield x,y, k, tone

TITLE = tuple(title_glyphs('MERRY CHRISTMAS'))
TITLE_CENTER = max(x for x,y in TITLE)/2


def star_pose(t):
    age = t - 9
    fall = max(0, 1-age/.38)**2
    height = 119 - 61*fall
    pulse = .87 + .13*math.cos(age*4.5)
    return age, height, pulse


STAGES = ((0.,trunk),(.82,grow),(3.12,ribbon_light),(5.36,bauble),
          (7.35,gift_layout),(9.,star_pose),(10.3,title_glyphs))
CODE = {fn: inspect.getsourcelines(fn) for _,fn in STAGES}


class CodeTrace:
    """Capture one real renderer call per frame, then replay its line events visibly."""
    def __init__(self,t):
        self.started,self.target = next(s for s in reversed(STAGES) if t>=s[0])
        self.elapsed = t-self.started
        self.events = []

    def call(self,fn,*args):
        def evaluate():
            value = fn(*args)
            return tuple(value) if inspect.isgenerator(value) else value

        if fn is not self.target or self.events:
            return evaluate()

        def on_line(frame,event,arg):
            if event == 'line': self.events.append(frame.f_lineno)
            return on_line

        def on_call(frame,event,arg):
            return on_line if frame.f_code is fn.__code__ else None

        previous = sys.gettrace()
        sys.settrace(on_call)
        try:
            return evaluate()
        finally:
            sys.settrace(previous)

    def position(self):
        lines = list(dict.fromkeys(self.events))
        if not lines:
            raise RuntimeError(f'No renderer trace for {self.target.__name__}')
        return lines[int(self.elapsed*5.0+1e-8)%len(lines)]

    def paint(self,d):
        src,first = CODE[self.target]
        active = self.position()
        offset = min(max(0,active-first-2),max(0,len(src)-7))
        lit_y = 1004 + (active-first-offset)*29
        d.rounded_rectangle((36,lit_y-2,682,lit_y+24),radius=4,fill='#24443f')
        d.rectangle((36,lit_y-2,39,lit_y+24),fill='#99f7b7')
        d.text((111,965),Path(__file__).name,font=F[16],anchor='lm',fill='#b5c8ca')
        d.text((674,965),f'{self.target.__name__}() :{active}',font=F[14],anchor='rm',fill='#a8f4bc')
        for i,line in enumerate(src[offset:offset+7],offset):
            y = 1004+(i-offset)*29
            font = F[16] if F[16].getlength(line.rstrip()) <= 588*S else F[14]
            assert y+23<1230 and font.getlength(line.rstrip())<=588*S
            current = first+i==active
            d.text((57,y),str(first+i),font=F[14],anchor='mt',fill=('#a8f4bc' if current else '#759099'))
            d.text((85,y),line.rstrip(),font=font,fill=('#ecfff3' if current else '#bfd0d9'))


def scene(t, audit=None):
    trace = CodeTrace(t)
    im = BASE.copy(); d = ScaledDraw(im)
    glow = Image.new('RGB',SIZE); gl = ScaledDraw(glow)
    def text(x,y,s,n,color,anchor='mm'):
        d.text((x,y),s,font=F[n],anchor=anchor,fill=color)
    def cell(row,col,ch,color,lit=False):
        x,y=X0+col*DX,Y0+row*DY
        text(x,y,ch,14 if lit else 12,color)
        if lit: gl.ellipse((x-10,y-10,x+10,y+10),fill=color)
    snow(d,t,False)
    for x,y,k,tone in snow_floor(t):
        ink = tuple(int(v*tone) for v in (148,194,228))
        text(x,y,'+' if k>.94 else ':' if k>.74 else '.',12,ink)
    angle=t*.32+.4
    def bark(row,col,grain):
        lit = max(0,1-abs(col-.5)*.16)*(.54+.46*grain)
        rgb = tuple(int(a+(b-a)*lit) for a,b in zip((111,64,43),(229,174,113)))
        x=360+col*8+row*.48*math.sin(angle)
        glyph='|:#%'[min(3,int(grain*4))]
        text(x,792-row*8,glyph,14,rgb)
    for row,col,grain in trace.call(trunk,t,angle): bark(row,col,grain)
    rr,cc,dep=project(POINTS,angle)
    born,edge=trace.call(grow,POINTS[:,2],t)
    sweep=.14*np.sin(POINTS[:,2]*27+POINTS[:,0]*8)
    screenx=(cc-55)/47
    light=np.clip(.43+.44*dep-.34*screenx+.30*VAR+sweep,0,1)
    ink=frost(POINTS[:,2],VAR,light,t)
    rim=(edge*(POINTS[:,2]>.045)*(t<3.22))[:,None]
    ink=np.clip(ink+rim*[150,143,143],0,255).astype(int)
    ramp=np.clip(((light+edge*.38)*len(NEEDLES)).astype(int),0,len(NEEDLES)-1)
    ids=np.flatnonzero(born); ids=ids[np.argsort(-dep[ids],kind='stable')]
    _,pick=np.unique(rr[ids]*COLS+cc[ids],return_index=True)
    zbuf={}
    for i in ids[pick]:
        zbuf[rr[i],cc[i]]=dep[i]
        cell(rr[i],cc[i],NEEDLES[ramp[i]],tuple(ink[i]))

    sr,sc,sd=project(STRING,angle)
    chosen={}
    for i,(row,col,depth) in enumerate(zip(sr,sc,sd)):
        amp,head=trace.call(ribbon_light,i/(len(sr)-1),t)
        if not amp or depth < zbuf.get((row,col),-2)-.10: continue
        major = i%24 < 4
        rank = (major or head>.52, depth)
        if (row,col) not in chosen or rank>chosen[row,col][0]:
            chosen[row,col] = (rank,i,amp,head,major)
    for (row,col),(_,i,amp,head,major) in chosen.items():
        if major: amp = min(1., amp + .12 + .14*math.sin(4.4*t+i)**2)
        rgb=BULB[i//24%4] if major else (255,195,103)
        color=tuple(int(c*amp) for c in rgb)
        tangent = int(sr[min(i+8,len(sr)-1)])-int(sr[max(0,i-8)])
        glyph='*' if head>.52 else '+' if major else '/' if tangent<0 else '='
        cell(row,col,glyph,color,major or head>.52)
    ar,ac,ad=project(ORN,angle)
    for i in np.argsort(ad):
        row,col,depth=ar[i],ac[i],ad[i]
        amp=trace.call(bauble,t,i)
        if amp<.05 or depth<zbuf.get((row,col),-2)-.14: continue
        x,y=X0+col*DX,Y0+row*DY
        c=tuple(int(v*amp) for v in ORN_COLOR[i%4])
        for oy, line in ((-8,'·o·'),(0,'O@O'),(8,'·o·')):
            for ox, g in zip((-7,0,7),line):
                tone=.64 if (ox>0 or oy>0) else .96
                text(x+ox,y+oy,g,14,tuple(int(v*tone) for v in c))
        text(x-4,y-6,'+',12,(255,239,205))
        gl.ellipse((x-7,y-7,x+7,y+7),fill=tuple(int(v*.63) for v in c))
    snow(d,t,True)
    if t>=9.0:
        age,ty,strength=trace.call(star_pose,t)
        star=tuple(int(c*strength) for c in (255,223,150))
        text(360,ty,'*',46,star)
        gl.ellipse((341,ty-19,379,ty+19),fill=(242,180,86))
        if .25 < age < 1.5:
            p=(age-.25)/1.25
            for j in range(22):
                a=j*2.399963
                rad=12+p*(28+(j%8)*9)
                x,y=360+math.cos(a)*rad,ty+math.sin(a)*rad
                c=tuple(int(v*(1-p)) for v in (255,231,173))
                text(x,y,'+' if j%3==0 else '.',14,c)
        reach=24+6*math.sin(t*3)
        for j in range(4):
            a=angle+j*math.pi/2
            text(360+reach*math.cos(a),ty+reach*math.sin(a),'+',16,'#eecb86')
    for depth,i,x,y in sorted(trace.call(gift_layout,t,angle)):
        c=((243,102,108),(109,207,194),(230,159,83))[i]
        shade=.82+.18*depth
        c=tuple(int(v*shade) for v in c)
        text(x,y-19,r'\+/',16,'#f5cb91')
        for dy,line in ((-9,'+==+==+'),(2,'|##|##|'),(13,'+==+==+')):
            text(x,y+dy,line,14,c)
        text(x,y+2,'|',14,'#f5c382')
    near=glow.filter(ImageFilter.GaussianBlur(7*S))
    far=glow.filter(ImageFilter.GaussianBlur(19*S))
    im=ImageChops.screen(ImageChops.screen(im,near),far)
    d=ScaledDraw(im)
    if t>=10.3:
        front=(t-10.3)*61
        for x,y in trace.call(title_glyphs,'MERRY CHRISTMAS'):
            if x>front: continue
            shine=max(0,1-abs(x-((t-11.65)*46)%125)/13)
            ch='*' if shine>.65 or (x+3*y)%5==0 else '+'
            ink=(255, min(249,183+int(66*shine)+3*y), 102+int(111*shine))
            d.text((360+(x-TITLE_CENTER)*7,838+y*9),ch,font=F[12],anchor='mm',fill=ink)

    trace.paint(d)
    if audit is not None:
        audit(trace.target.__name__,trace.position(),sorted(set(trace.events)))
    return im


def main():
    import shutil
    import tempfile

    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--preview',action='store_true',help='render PNG stills instead of video')
    p.add_argument('-o','--output',type=Path,help='MP4 path (default: winter-in-type-trace-silent.mp4)')
    p.add_argument('--preview-dir',type=Path,help='PNG directory (default: current directory)')
    p.add_argument('--overwrite',action='store_true',help='replace existing output files')
    a=p.parse_args()
    if a.preview and a.output is not None:
        p.error('--output is for MP4 rendering; use --preview-dir with --preview')
    if not a.preview and a.preview_dir is not None:
        p.error('--preview-dir requires --preview')

    def check_existing(path):
        if not a.overwrite and (path.exists() or path.is_symlink()):
            p.error(f'{path} already exists; use --overwrite to replace it')

    def publish(staged,path):
        if a.overwrite:
            staged.replace(path)
        else:
            # Publish only complete output without clobbering a concurrent file.
            os.link(staged,path)

    if a.preview:
        folder=a.preview_dir or Path.cwd()
        frames=[(t,folder/f'trace-preview-{i}.png')
                for i,t in enumerate((.47,1.65,3.98,5.24,8.45,9.43,12.7))]
        for _,path in frames: check_existing(path)
        try:
            folder.mkdir(parents=True,exist_ok=True)
            with tempfile.TemporaryDirectory(prefix='.winter-preview-',dir=folder) as temp:
                staged=Path(temp)/'preview.png'
                for t,path in frames:
                    scene(t).save(staged)
                    publish(staged,path)
                    # In no-overwrite mode hard linking leaves the staging name in place.
                    if not a.overwrite: staged.unlink()
        except OSError as exc:
            p.exit(1,f'Could not write PNG previews: {exc}\n')
        return

    dest=a.output or Path('winter-in-type-trace-silent.mp4')
    if dest.suffix.lower()!='.mp4': p.error('--output must end in .mp4')
    check_existing(dest)
    ffmpeg=shutil.which('ffmpeg')
    if ffmpeg is None: p.error('Install FFmpeg with libx264 and add it to PATH')
    try:
        dest.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='.winter-render-',dir=dest.parent) as temp:
            staged=Path(temp)/'render.mp4'
            cmd=[ffmpeg,'-hide_banner','-loglevel','error','-f','rawvideo',
                 '-pix_fmt','rgb24','-s',f'{SIZE[0]}x{SIZE[1]}','-r',str(FPS),'-i','-',
                 '-an','-c:v','libx264','-preset','fast','-crf','17','-pix_fmt','yuv420p',
                 '-movflags','+faststart',str(staged.absolute())]
            with subprocess.Popen(cmd,stdin=subprocess.PIPE) as enc:
                try:
                    with enc.stdin as pipe:
                        for i in range(DURATION*FPS): pipe.write(scene(i/FPS).tobytes())
                except BrokenPipeError:
                    p.exit(1,'FFmpeg encoding failed; check the error above and libx264 support.\n')
                if enc.wait(): p.exit(1,'FFmpeg encoding failed; see the error above.\n')
            publish(staged,dest)
    except FileExistsError:
        p.exit(1,f'{dest} already exists; use --overwrite to replace it.\n')
    except OSError as exc:
        p.exit(1,f'Could not write MP4: {exc}\n')
    print(dest)


if __name__=='__main__': main()
