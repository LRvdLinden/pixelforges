import asyncio, subprocess, os
from playwright.async_api import async_playwright
FPS=30
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(args=["--no-sandbox","--allow-file-access-from-files"])
        pg=await b.new_page(viewport={"width":1080,"height":1920})
        await pg.goto("" + (__import__("pathlib").Path(__file__).parent / "reel.html").as_uri() + ""); await pg.evaluate("window.__ready")
        bounds=await pg.evaluate("SC.map(s=>[s[0],s[1]])")
        os.makedirs("parts",exist_ok=True); names=[]
        for i,(a,c) in enumerate(bounds):
            f0,f1=round(a*FPS),round(c*FPS)
            tmp=f"parts/s{i:02d}.tmp.mp4"; out=f"parts/s{i:02d}.mp4"
            ff=subprocess.Popen(["ffmpeg","-v","error","-y","-f","image2pipe","-framerate",str(FPS),"-c:v","mjpeg","-i","-",
                "-c:v","libx264","-crf","18","-preset","veryfast","-pix_fmt","yuv420p","-r",str(FPS),tmp],stdin=subprocess.PIPE)
            for f in range(f0,f1):
                await pg.evaluate(f"render({f/FPS})")
                ff.stdin.write(await pg.screenshot(type="jpeg",quality=92))
            ff.stdin.close()
            assert ff.wait()==0; os.replace(tmp,out); names.append(out); print("scene",i,f1-f0,"frames")
        await b.close()
    open("parts/list.txt","w").write("".join(f"file '{os.path.basename(n)}'\n" for n in names))
asyncio.run(main())
