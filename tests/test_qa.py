import sys,unittest,tempfile,subprocess,json,shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from qa import Report,ROOT,read,dump
from PIL import Image
class QA(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d=Path(self.tmp.name)
    def runqa(self,kind,path,code,*opts):
        a=subprocess.run([sys.executable,str(ROOT/'qa.py'),kind,str(path),'--out',str(self.d/'out'),*opts],capture_output=True,text=True)
        self.assertEqual(a.returncode,code,a.stderr)
        return a.stdout
    def test_website(self):
        self.runqa('web',ROOT/'examples/site',0)
        p=self.d/'site';p.mkdir()
        (p/'index.html').write_text('<title>X</title><img src="missing.jpg">')
        self.runqa('web',p,2)
        data=read(self.d/'out/web-site.json')
        self.assertIn('missing.jpg',str(data))
    def test_game(self):
        p=self.d/'game.json';g=read(ROOT/'examples/game.json');dump(p,g)
        self.runqa('game',p,0)
        g['levels'][0]['pieces'][0]['requires']=['C'];dump(p,g)
        self.runqa('game',p,2)
        g['levels'][0]['pieces'][0]['requires']=[];g['levels'][0]['capacity']=2;dump(p,g)
        self.runqa('game',p,2)
    def test_limit(self):
        c=self.d/'limit.json';dump(c,{'states':1})
        self.runqa('game',ROOT/'examples/game.json',1,'--config',c)
    def test_perf(self):
        p=self.d/'perf.json';dump(p,{'frame_ms':[16,16,66]});self.runqa('game',p,1)
    def test_image(self):
        p=self.d/'shot.png';x=Image.new('RGB',(40,50),'white');x.putpixel((2,2),(0,1,2));x.save(p)
        self.runqa('image',p,0,'--config',ROOT/'examples/image.json')
        x.save(self.d/'base.png');c=self.d/'config.json';dump(c,{'reference':'base.png','ignore':[[0,0,10,10]]})
        x.putpixel((1,1),(0,0,0));x.save(p);self.runqa('image',p,0,'--config',c)
        x.putpixel((32,22),(0,0,0));x.save(p);self.runqa('image',p,2,'--config',c)
    def test_sub_cache(self):
        p=self.d/'a.srt';shutil.copy(ROOT/'examples/sample.srt',p)
        self.runqa('video',p,0);self.assertIn('CACHE',self.runqa('video',p,0,'--reuse'))
        p.write_text('1\n00:00:00,000 --> 00:00:02,000\na\n\n2\n00:00:01,000 --> 00:00:03,000\nb')
        self.runqa('video',p,2,'--reuse')
    def test_decode_failure(self):
        p=self.d/'broken.mp4';p.write_bytes(b'broken');self.runqa('video',p,2)
    def test_init(self):
        p=self.d/'Demo';self.runqa('init',p,0)
        self.assertTrue((p/'STATUS.md').exists())
if __name__=='__main__':unittest.main(verbosity=2)
