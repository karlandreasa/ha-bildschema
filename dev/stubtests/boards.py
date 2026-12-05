import asyncio, sys, types, datetime as dt, os, tempfile
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from fakeplatform import FakePlatform, NOW, TZ
import bildschema_core.boards as B
tmp=tempfile.mkdtemp(); os.makedirs(f"{tmp}/media/Foton/Sub")
from PIL import Image
Image.new("RGB",(4000,3000),(200,50,50)).save(f"{tmp}/media/Foton/a.jpg"); Image.new("RGB",(800,600)).save(f"{tmp}/media/Foton/Sub/b.png"); open(f"{tmp}/media/Foton/x.txt","w").write("x")
P = FakePlatform(media_dirs={"local": f"{tmp}/media"}, folder=tmp)
class M:
    def async_add_listener(s,l): return lambda: None
    def image_path(s,i): return i=="img1" or None
async def main():
    bm=B.BoardManager(P,M()); await bm.async_load()
    await bm.async_set([{"id":"c","type":"checklist","title":"Hem","items":[{"id":"i1","text":"Jacka"}],"reset":"daily","reset_time":"03:00"},
                        {"id":"h","type":"highscore","title":"Läsning","rows":[]},
                        {"id":"p","type":"photos","folder":"local/Foton","images":["img1"],"seconds":8}],
                       {"http:full":{"mode":"idle","boards":["c","h"]},"screen:tv":{"mode":"schedule","boards":["p"],"schedule":[{"days":[0,1,2,3,4],"from":"15:00","to":"23:00"}],"turn_on":True}},
                       {"enabled":True,"from":"22:00","to":"06:00"})
    await bm.async_check("c","jacka",None); print("done", bm.boards[0]["items"][0]["done"])
    # panel re-save keeps tick
    await bm.async_set([{"id":"c","type":"checklist","title":"Hem","items":[{"id":"i1","text":"Jacka"}],"reset":"daily","reset_time":"03:00"}]+bm.boards[1:], bm.places, bm.night)
    print("kept", bm.boards[0]["items"][0]["done"])
    await bm._tick(); print("after tick same day", bm.boards[0]["items"][0]["done"], bm.boards[0]["last_reset"])
    NOW[0]=dt.datetime(2026,12,5,3,30,tzinfo=TZ); await bm._tick(); print("next day reset", bm.boards[0]["items"][0]["done"])
    await bm.async_score("h","Elsa",5,"add"); await bm.async_score("h","elsa",2,"add"); print("score", bm.boards[1]["rows"])
    NOW[0]=dt.datetime(2026,12,4,16,0,tzinfo=TZ)
    print("active http idle", bm.place_active(bm.places["http:full"]), "tv sched", bm.place_active(bm.places["screen:tv"]))
    NOW[0]=dt.datetime(2026,12,4,22,30,tzinfo=TZ)
    print("night", bm.night_now(), "http", bm.place_active(bm.places["http:full"]), "tv", bm.place_active(bm.places["screen:tv"]))
    NOW[0]=dt.datetime(2026,12,4,14,0,tzinfo=TZ)
    print("windows", [(s.isoformat(),e.isoformat()) for s,e in bm.screen_windows("tv", dt.timedelta(days=1))])
    print("place_for", bm.place_for("http","full","tv") is bm.places["screen:tv"], bm.place_for("https","now",None))
    st=await bm.async_board_state(bm.places["screen:tv"], lambda i: f"image/{i}", lambda b,k: f"photo/{b}/{k}")
    print("photos", st["list"][0]["photos"])
    key=st["list"][0]["photos"][1].split("/")[-1]; path=await bm.async_photo("p",key); print("photo", path, Image.open(path).size)
    print("folders", await bm.async_media_folders())
    print("outside", bm._folder_path("local/../../etc"))
    print(B.in_window(dt.datetime(2026,12,5,1,0,tzinfo=TZ), dt.time(22), dt.time(6), [4]), B.in_window(dt.datetime(2026,12,5,1,0,tzinfo=TZ), dt.time(22), dt.time(6), [5]))
asyncio.run(main())
