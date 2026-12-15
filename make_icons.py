from PIL import Image, ImageDraw
from pathlib import Path
p=Path(__file__).resolve().parent
im=Image.new('RGB',(512,512),'#A65332')
d=ImageDraw.Draw(im)
def line(points):
    d.line([(round(x*512/108),round(y*512/108)) for x,y in points],fill='#FFF7EB',width=38,joint='curve')
line([(54,37),(27,37),(20,44),(20,76),(27,83),(59,83),(66,76),(66,64)])
line([(48,71),(81,71),(88,64),(88,32),(81,25),(49,25),(42,32),(42,44)])
im.save(p/'icon-512.png')
im.resize((192,192),Image.Resampling.LANCZOS).save(p/'icon-192.png')
im.save(p/'LiveAusschnitt.ico',sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])
