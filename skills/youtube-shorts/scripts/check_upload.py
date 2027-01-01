"""Read-only checks for a video, its metadata and optional YouTube readback."""
import argparse, hashlib, json, subprocess, re, math
from pathlib import Path
from urllib.parse import urlsplit

def require(value, problem):
    if not value:
        raise ValueError(problem)

def check(spec, watch=None):
    data=json.loads(spec.read_text())
    path=spec.parent/data["file"]
    sha=hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda:stream.read(2**20), b""):
            sha.update(block)
    require(sha.hexdigest()==data["sha256"], "승인 영상과 해시가 다릅니다.")
    require(re.fullmatch(r'UC[\w-]{22}',data['channel_id'],re.ASCII), "채널 ID를 확인하세요.")
    require(data["visibility"] in ("UNLISTED","PRIVATE","PUBLIC"),"공개 범위를 확인하세요.")
    require(0<len(data["title"].strip())<=100 and len(data["description"])<=5000, "제목이나 설명의 길이를 확인하세요.")
    require(not re.search(r"[<>]|/User[s]/|[A-Z]:\\Users\\|gh[pousr]_[a-zA-Z0-9]{16,}", data["title"]+data["description"]), "금지 문자 또는 민감 정보가 있습니다.")
    av=json.loads(subprocess.check_output(["ffprobe","-v","error","-of","json","-show_entries","stream=codec_type,duration,width,height",str(path)]))['streams']
    v=next(x for x in av if x['codec_type']=='video')
    a=next(x for x in av if x['codec_type']=='audio')
    dur=float(v['duration'])
    require(abs(dur-float(a['duration']))<.1,'영상과 음성 길이가 다릅니다.')
    def chapter(line):
        clock,title=line.split(maxsplit=1)
        require(re.fullmatch(r'(?:\d+:)?\d+:[0-5]\d',clock) and title.strip(),'챕터 표기를 확인하세요.')
        parts=list(map(int,clock.split(':')))
        require(parts[-2]<60 or len(parts)==2,'분 표기를 확인하세요.')
        return (sum(x*60**i for i,x in enumerate(reversed(parts))),title.strip())
    chapters=[chapter(x) for x in data['chapters']]
    if chapters:
        require(len(chapters)>=3 and chapters[0][0]==0,'첫 챕터는 00:00이며 3개 이상이어야 합니다.')
        require([s for s in data['description'].splitlines() if re.match(r'^\d+:\d\d',s)]==data['chapters'],'설명과 타임라인이 다릅니다.')
        starts=[t for t,_ in chapters]+[dur]
        require(all(y-x>=10 for x,y in zip(starts,starts[1:])),'챕터 사이가 10초보다 짧습니다.')
    report=dict(action_type="youtube_upload",target=data["channel_id"],artifact=path.name,payload_sha256=sha.hexdigest())
    if watch:
        w=json.loads(watch.read_text())
        require(w["channel_id"]==data["channel_id"] and w['availability']==data['visibility'].lower(),"채널 또는 공개 범위 불일치")
        require(w['title']==data['title'] and w.get('title_match') is True and w.get('description_match') is True,'제목 또는 설명 불일치')
        require(abs(w['duration']-dur)<=1 and w['maxheight']>=v['height'],'길이 불일치 또는 화질 처리 중')
        require([(c['start_time'],c['title']) for c in (w.get('chapters') or [])]==chapters,'챕터 불일치')
        require(re.fullmatch(r'[\w-]{11}',w['id'],re.ASCII) and w['url']=='https://youtu.be/'+w['id'],'영상 ID 불일치')
    return report

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec",type=Path)
    parser.add_argument("--watch",type=Path)
    args=parser.parse_args()
    try:
        print(json.dumps(check(args.spec,args.watch),ensure_ascii=False))
    except (KeyError,ValueError,StopIteration,OSError,subprocess.CalledProcessError) as e:
        raise SystemExit("검증 실패 "+(str(e) or '필수 스트림 누락'))
