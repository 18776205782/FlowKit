"""Extract review windows from a FlowKit report without modifying the source."""
from qa import read,run
from pathlib import Path
import argparse,re
ap=argparse.ArgumentParser()
ap.add_argument('video',type=Path);ap.add_argument('report',type=Path)
ap.add_argument('--out',type=Path,default=Path('clips'))
a=ap.parse_args();report=read(a.report)
if report['kind']!='video' or a.video.name!=report['name']:ap.error('报告与视频文件名不符')
a.out.mkdir(parents=True,exist_ok=True)
marks=set()
for k,status,msg in report['checks']:
    if k in ('black_start','freeze_start','silence_start') and status=='REVIEW':
        marks.update(float(t) for t in re.findall(r"'([0-9.]+)'",msg))
for i,t in enumerate(sorted(marks),1):
    out=a.out/f'{i:02d}_{t:.2f}s.mp4'
    run('ffmpeg','-v','error','-n','-threads','2','-ss',str(max(0,t-2)),'-i',str(a.video.resolve()),'-t','5','-map','0:v:0','-map','0:a:0?','-map_chapters','-1','-vf','scale=640:-2','-c:v','libx264','-preset','veryfast','-threads','3','-crf','22','-c:a','aac',str(out.resolve()))
    print(out)
