"""FlowKit 1.0 • local QA. Python 3.10+"""
import sys,json,re,subprocess,hashlib,time,shutil,zipfile,math,argparse
from pathlib import Path
from fractions import Fraction
from urllib.parse import urlsplit,unquote
from html.parser import HTMLParser
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parent

def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def dump(p,obj):Path(p).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf8')
def run(*cmd):
    r=subprocess.run(cmd,capture_output=True,encoding='utf8',errors='replace',timeout=3600)
    if r.returncode:raise ValueError(r.stderr[-400:] or str(cmd[0])+' failed')
    return r
def digest(files):
    h=hashlib.sha256()
    for f in files:
        h.update(f.name.encode())
        with f.open('rb') as fh:
            for x in iter(lambda:fh.read(1048576),b''):h.update(x)
    return h.hexdigest()

class Report:
    def __init__(self):self.items=[]
    def check(self,k,ok,note,warn=False):
        self.items.append([k,'PASS' if ok else 'REVIEW' if warn else 'FAIL',str(note)])
    def srt(self,txt,c,prefix,duration):
        rows=re.split(r'\r?\n\s*\r?\n',txt.strip());end=0;bad=[];review=[]
        for i,row in enumerate(rows,1):
            lines=row.splitlines()
            if len(lines)<3 or not re.fullmatch(r'\d{2,}:\d\d:\d\d,\d{3} --> \d{2,}:\d\d:\d\d,\d{3}',lines[1]):
                bad.append(i);continue
            t=[]
            for v in lines[1].split(' --> '):
                h,m,s,ms=map(int,re.split('[:,]',v))
                if max(m,s)>59:bad.append(i)
                t.append(h*3600+m*60+s+ms/1000)
            a,b=t
            if b<=a or a<end-.002 or b>duration+.03:bad.append(i)
            end=b
            if any(term in row for term in c.get('avoid',[])) or b-a<c.get('minCue',.65):review.append(i)
        self.check(prefix+' 时间码',not bad,f'{len(rows)} 条，异常序号 {bad[:20]}')
        self.check(prefix+' 术语或短停留',not review,review[:20],True)
        return len(rows)
    def video(self,p,c):
        f=str(p.resolve())
        if p.suffix.lower()=='.srt':return self.srt(p.read_text(encoding='utf-8-sig'),c,'SRT',c.get('seconds',float('inf')))
        meta=json.loads(run('ffprobe','-v','error','-show_streams','-show_chapters','-show_format','-of','json',f).stdout)
        streams=lambda kind:[x for x in meta['streams'] if x['codec_type']==kind]
        v=streams('video')[0];a=streams('audio');subs=streams('subtitle')
        d=float(meta['format']['duration']);fps=float(Fraction(v['avg_frame_rate']))
        for key,val,tol in [('width',v['width'],0),('height',v['height'],0),('fps',fps,.002),('seconds',d,.08),('chapters',len(meta['chapters']),0),('subtitleTracks',len(subs),0)]:
            self.check(key,abs(val-c.get(key,val))<=tol,str(val)+(' / 目标 '+str(c[key]) if key in c else ' / 实测'))
        self.check('音轨',bool(a) or not c.get('audio',True),len(a))
        if a:
            lang=a[0].get('tags',{}).get('language','und')
            self.check('音轨语言标签',lang==c.get('lang',lang),lang)
            if 'duration' in a[0] and 'duration' in v:
                diff=abs(float(v['duration'])-float(a[0]['duration']))
                self.check('音视频时长差',diff<.12,round(diff,3),True)
        nums=[]
        for j,s in enumerate(subs):
            if s['codec_name'] not in ('mov_text','srt','subrip','webvtt','ass'):
                self.check('字幕格式',False,s['codec_name'],True);continue
            txt=run('ffmpeg','-v','error','-i',f,'-map',f'0:s:{j}','-f','srt','-').stdout
            nums.append(self.srt(txt,c,'字幕'+str(j+1),d))
        if len(nums)>1:self.check('各轨条数一致',len(set(nums))==1,nums,True)
        args=['ffmpeg','-nostdin','-hide_banner','-nostats','-xerror','-threads','4','-i',f,'-map','0:v:0','-map','0:a:0?','-vf','scale=320:-2,blackdetect=d=0.8,freezedetect=n=-55dB:d=2']
        if a:args+=['-af','silencedetect=n=-48dB:d=1.5,ebur128=peak=true:framelog=verbose']
        log=run(*args,'-f','null','-').stderr
        self.check('主画面和首音轨完整解码',True,'ffmpeg -xerror')
        for k in ['black_start','freeze_start','silence_start']:
            hits=re.findall(k+r'[:= ]+([0-9.]+)',log)
            self.check(k,not hits,'起点（秒） '+str(hits[:18]),True)
        if a:
            for key,pattern,limit in [('LUFS',r'I:\s*([-\d.inf]+) LUFS',c.get('lufs',[-20,-12])),('dBTP',r'Peak:\s*([-\d.inf]+) dBFS',[-100,c.get('peak',-1)])]:
                found=re.findall(pattern,log);val=float(found[-1]) if found else None
                self.check(key,val is not None and limit[0]<=val<=limit[1],f'{val} / {limit}',True)
    def image(self,p,c):
        from PIL import Image,ImageOps,ImageChops,ImageDraw
        with Image.open(p) as im:im.verify()
        with Image.open(p) as im:x=ImageOps.exif_transpose(im).convert('RGBA')
        w,h=x.size
        self.check('图片解码与尺寸',w==c.get('width',w) and h==c.get('height',h),x.size)
        ratio=Fraction(c.get('ratio',f'{w}/{h}').replace(':','/'))
        self.check('宽高比',abs(w/h-float(ratio))<.002,str(ratio))
        self.check('可见内容',x.getbbox() is not None and any(lo!=hi for lo,hi in x.getextrema()),'全透明或纯色需复核',True)
        if c.get('reference'):
            with Image.open(c['reference']) as im:y=ImageOps.exif_transpose(im).convert('RGBA')
            if x.size!=y.size:raise ValueError('对照图尺寸不同')
            z=ImageChops.difference(x,y);m=Image.new('L',x.size,0)
            for b in z.split():m=ImageChops.lighter(m,b)
            for a,b,u,v in c.get('ignore',[]):
                if not(0<=a<u<=w and 0<=b<v<=h):raise ValueError('蒙版越界')
                ImageDraw.Draw(m).rectangle((a,b,u-1,v-1),fill=0)
            count=sum(m.histogram()[c.get('pixelTolerance',8)+1:])
            self.check('指定区域外像素差异',count<=c.get('maxPixels',0),f'{count} 个像素')
    def game(self,p,c):
        if p.suffix.lower()=='.apk':
            with zipfile.ZipFile(p) as z:
                self.check('APK 归档 CRC',z.testzip() is None,p.name)
                self.check('Manifest','AndroidManifest.xml' in z.namelist(),'AndroidManifest.xml')
            self.check('真机运行',False,'APK 仅检查包装。另传关卡或性能日志',True);return
        obj=read(p);levels=obj.get('levels',[]);seen=set()
        if not levels and not obj.get('frame_ms'):raise ValueError('缺少 levels 或 frame_ms')
        for level in levels:
            name=str(level['id']);nodes=level['pieces'];ids=[n['id'] for n in nodes]
            self.check(name+' 唯一标识',name not in seen and len(ids)==len(set(ids)) and bool(ids),len(ids));seen.add(name)
            deps={n['id']:set(n.get('requires',[])) for n in nodes}
            missing=set().union(*deps.values())-set(ids)
            self.check(name+' 引用',not missing,sorted(missing))
            # Each removal adds a fruit. A complete group clears before capacity is evaluated.
            cap=int(level['capacity']);group=int(level.get('match',3))
            if cap<1 or group<2 or len(ids)>300:raise ValueError('容量、消除数量或关卡规模异常')
            colors={n['id']:n['fruit'] for n in nodes};stack=[(frozenset(),{},[])];visited=set();sol=None
            while stack and len(visited)<c.get('states',50000):
                done,bag,path=stack.pop()
                if done in visited:continue
                visited.add(done)
                if len(done)==len(ids) and not sum(bag.values()):sol=path;break
                for k in ids:
                    if k in done or not deps[k]<=done:continue
                    f=colors[k];b=bag.copy();b[f]=(b.get(f,0)+1)%group
                    if sum(b.values())<cap:stack.append((done|{k},b,path+[k]))
            self.check(name+' 静态规则可解',sol is not None,'移除顺序 '+str(sol) if sol is not None else ('搜索达到上限' if stack else '无解'),bool(stack))
        if obj.get('frame_ms'):
            t=sorted(obj['frame_ms'])
            if not all(math.isfinite(v) and v>0 for v in t):raise ValueError('无效帧时间')
            p95=t[math.ceil(.95*len(t))-1]
            self.check('帧时间 P95',p95<=c.get('p95ms',25),f'{p95} ms / 最慢 {max(t)} ms',True)
    def web(self,p,c):
        root=p.resolve() if p.is_dir() else p.resolve().parent
        pages=sorted(root.rglob('*.html')) if p.is_dir() else [p]
        self.check('HTML 入口',bool(pages) and (not p.is_dir() or (root/'index.html').is_file()),len(pages))
        for page in pages:
            if not page.resolve().is_relative_to(root):raise ValueError('页面在站点外')
            parser=Markup();parser.feed(page.read_text(encoding='utf8'));parser.close()
            issues=[];warn=[]
            if not parser.title.strip():issues.append('缺少标题')
            if not parser.view:warn.append('无 viewport')
            if not parser.lang:warn.append('无 lang')
            if parser.alt:warn.append(f'{parser.alt} 张图片缺 alt')
            if len(parser.ids)!=len(set(parser.ids)):issues.append('重复 ID')
            for link in parser.links:
                url=urlsplit(link)
                if url.scheme or url.netloc:continue
                if not url.path:
                    if url.fragment and unquote(url.fragment) not in parser.ids:issues.append('锚点 '+link)
                    continue
                path=unquote(url.path);dest=((root if path.startswith('/') else page.parent)/path.lstrip('/')).resolve()
                if not dest.is_relative_to(root) or not dest.exists():issues.append('路径 '+link)
            k=str(page.relative_to(root))
            self.check(k+' 结构和本地链接',not issues,issues[:20])
            self.check(k+' 可访问性',not warn,warn,True)

class Markup(HTMLParser):
    def __init__(self):
        super().__init__();self.ids=[];self.links=[];self.alt=0;self.view=self.lang=self.intitle=False;self.title=''
    def handle_starttag(self,t,attrs):
        a=dict(attrs)
        if t=='html':self.lang=bool(a.get('lang'))
        if t=='title':self.intitle=True
        if t=='meta' and a.get('name')=='viewport':self.view=True
        if t=='img' and 'alt' not in a:self.alt+=1
        if a.get('id'):self.ids.append(a['id'])
        for key in ('href','src','poster'):
            if a.get(key):self.links.append(a[key])
    def handle_endtag(self,t):
        if t=='title':self.intitle=False
    def handle_data(self,d):
        if self.intitle:self.title+=d

def main():
    ap=argparse.ArgumentParser(description='FlowKit QA')
    ap.add_argument('kind',choices=['video','image','game','web','init'])
    ap.add_argument('target',type=Path);ap.add_argument('--config',type=Path)
    ap.add_argument('--out',type=Path,default=Path('reports'));ap.add_argument('--reuse',action='store_true')
    a=ap.parse_args();p=a.target.resolve()
    if a.kind=='init':
        shutil.copytree(ROOT/'templates',p)
        for sub in ('source','assets','cache','reports','releases'):(p/sub).mkdir()
        for name in ('preferences.json','SOP.md','AGENTS.md'):shutil.copy(ROOT/name,p/name)
        print(p);return 0
    start=time.monotonic();r=Report();out=a.out.resolve()
    if a.kind=='web' and out.is_relative_to(p if p.is_dir() else p.parent):ap.error('网站报告目录须在站点外，请使用 --out')
    out.mkdir(parents=True,exist_ok=True)
    base=out/(a.kind+'-'+p.name);target=Path(str(base)+'.json')
    key=None;cfg={}
    try:
        if a.config:
            cfg=read(a.config)
            if cfg.get('reference'):cfg['reference']=str((a.config.resolve().parent/cfg['reference']).resolve())
        if a.kind!='web':
            files=[p,Path(__file__)]+([a.config] if a.config else [])+([Path(cfg['reference'])] if cfg.get('reference') else [])
            key=digest(files)
            if a.reuse and target.exists():
                old=read(target)
                if old.get('fingerprint')==key and not old['code']:
                    print('CACHE '+str(target));return 0
        getattr(r,a.kind)(p,cfg)
    except Exception as e:r.check('执行异常',False,str(e))
    code=2 if any(s=='FAIL' for _,s,_ in r.items) else 1 if any(s=='REVIEW' for _,s,_ in r.items) else 0
    data=dict(name=p.name,kind=a.kind,utc=datetime.now(timezone.utc).isoformat(),seconds=round(time.monotonic()-start,3),fingerprint=key,code=code,checks=r.items)
    dump(target,data)
    lines=['# '+p.name,'','自动检查结果　'+['通过','需人工复核','存在错误'][code],f"用时 {data['seconds']} 秒",'']
    for k,s,n in sorted(r.items,key=lambda z:z[1]=='PASS'):lines.append(f'- **{s}**　{k}　{n}')
    Path(str(base)+'.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
    print(['PASS','REVIEW','FAIL'][code],target)
    return code
if __name__=='__main__':sys.exit(main())
