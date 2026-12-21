"""Check a streaming dark-pixel pipeline against FFmpeg's blackframe metadata."""
import argparse
import json
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent

def run(video, fade, output):
    probe = subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0",
             "-show_entries","stream=width,height","-of","json",str(video)],text=True)
    stream = json.loads(probe)["streams"][0]
    width, height = stream["width"], stream["height"]
    chain = ["select='eq(n,0)+eq(n,30)+eq(n,60)+eq(n,90)'","extractplanes=y"]
    if fade:
        chain.append("fade=t=out:s=1:n=2")
    chain += ["format=gray","blackframe=amount=0:threshold=32",
              "metadata=print:key=lavfi.blackframe.pblack:file=reference.txt"]
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        subprocess.run(["ffmpeg","-nostdin","-hide_banner","-loglevel","error","-noautorotate",
                        "-i",str(video),"-map","0:v:0","-vf",",".join(chain),"-an","-frames:v","4",
                        "-fps_mode","passthrough","-pix_fmt","gray","-f","rawvideo","frames.bin"],
                       cwd=work,check=True)
        b = (work/"frames.bin").read_bytes()
        size = width*height
        records = re.findall(r"pts_time:([^\s]+)\s+lavfi.blackframe.pblack=(\d+)",
                             (work/"reference.txt").read_text())
        if not records or len(records)*size != len(b):
            raise ValueError("Frame sizes and FFmpeg metadata disagree")
        subprocess.run(["ghdl","-a","--std=08",str(HERE/"dark_pixel_pipe.vhd"),str(HERE/"tb_pixels.vhd")],
                       cwd=work,check=True)
        subprocess.run(["ghdl","--elab-run","--std=08","tb_pixels",f"-gframe_size={size}",
                        f"-gframe_total={len(records)}","--assert-level=error"],cwd=work,check=True)
        counts = [int(s) for s in (work/"counts.txt").read_text().splitlines()]
        results = []
        if len(counts)!=len(records):
            raise ValueError("Expected one hardware result per frame")
        for n,(timestamp,percent) in enumerate(records):
            exact = sum(x<32 for x in b[n*size:(n+1)*size])
            if counts[n]!=exact or 100*exact//size!=int(percent):
                raise AssertionError(f"Frame {n} disagrees with FFmpeg or the byte reference")
            results.append(dict(source_frame=30*n,pts_seconds=float(timestamp),dark_pixels=exact,
                                ffmpeg_percent=int(percent),rtl_percent=100*counts[n]//size,
                                meets_98_percent=int(percent)>=98))
    report = dict(width=width,height=height,fade_applied=fade,threshold=32,frames=results)
    output.write_text(json.dumps(report,indent=2)+"\n")
    for frame in results:
        print(f"frame {frame['source_frame']:3}  {frame['pts_seconds']:.3f}s  "
              f"{frame['dark_pixels']:6}/{size} dark  {frame['ffmpeg_percent']:3}%  "
              f"{'BLACK' if frame['meets_98_percent'] else 'picture'}")
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("video",type=Path,help="video with a luma plane (e.g. a YUV H.264 clip)")
    p.add_argument("--fade",action="store_true",help="apply a controlled fade to the four selected frames")
    p.add_argument("--output",type=Path,default=Path("frame-results.json"))
    args=p.parse_args()
    run(args.video.resolve(),args.fade,args.output)
