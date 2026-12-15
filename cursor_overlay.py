"""Draw the visible Windows cursor into the captured image, using its real hotspot."""
import os
import ctypes as C
from ctypes import wintypes as W
from PIL import Image

def draw_cursor(image, region):
    if os.name != 'nt':
        return image
    u, g = C.windll.user32, C.windll.gdi32
    class CursorInfo(C.Structure):
        _fields_=[('cbSize',W.DWORD),('flags',W.DWORD),('hCursor',W.HANDLE),('pt',W.POINT)]
    class IconInfo(C.Structure):
        _fields_=[('fIcon',W.BOOL),('xHotspot',W.DWORD),('yHotspot',W.DWORD),('hbmMask',W.HANDLE),('hbmColor',W.HANDLE)]
    class Bitmap(C.Structure):
        _fields_=[('bmType',W.LONG),('bmWidth',W.LONG),('bmHeight',W.LONG),('bmWidthBytes',W.LONG),('bmPlanes',W.WORD),('bmBitsPixel',W.WORD),('bmBits',C.c_void_p)]
    class Header(C.Structure):
        _fields_=[('size',W.DWORD),('width',W.LONG),('height',W.LONG),('planes',W.WORD),('bpp',W.WORD),('compression',W.DWORD),('sizeImage',W.DWORD),('xppm',W.LONG),('yppm',W.LONG),('used',W.DWORD),('important',W.DWORD)]
    def bind(dll,name,args,result):
        fn=getattr(dll,name); fn.argtypes=args; fn.restype=result; return fn
    getcur=bind(u,'GetCursorInfo',[C.POINTER(CursorInfo)],W.BOOL)
    geticon=bind(u,'GetIconInfo',[W.HANDLE,C.POINTER(IconInfo)],W.BOOL)
    getobj=bind(g,'GetObjectW',[W.HANDLE,C.c_int,C.c_void_p],C.c_int)
    delete=bind(g,'DeleteObject',[W.HANDLE],W.BOOL)
    dcnew=bind(g,'CreateCompatibleDC',[W.HANDLE],W.HANDLE)
    dcdel=bind(g,'DeleteDC',[W.HANDLE],W.BOOL)
    dibnew=bind(g,'CreateDIBSection',[W.HANDLE,C.POINTER(Header),W.UINT,C.POINTER(C.c_void_p),W.HANDLE,W.DWORD],W.HANDLE)
    select=bind(g,'SelectObject',[W.HANDLE,W.HANDLE],W.HANDLE)
    draw=bind(u,'DrawIconEx',[W.HANDLE,C.c_int,C.c_int,W.HANDLE,C.c_int,C.c_int,W.UINT,W.HANDLE,W.UINT],W.BOOL)
    ci=CursorInfo(); ci.cbSize=C.sizeof(ci)
    if not getcur(C.byref(ci)) or not ci.flags&1:
        return image
    px=ci.pt.x-region['left']; py=ci.pt.y-region['top']
    if not (0<=px<image.width and 0<=py<image.height):
        return image
    ii=IconInfo()
    if not geticon(ci.hCursor,C.byref(ii)):
        return image
    dc=dib=old=None
    try:
        bm=Bitmap()
        if not getobj(ii.hbmColor or ii.hbmMask,C.sizeof(bm),C.byref(bm)):
            return image
        w=bm.bmWidth; h=bm.bmHeight if ii.hbmColor else bm.bmHeight//2
        if not (0<w<=512 and 0<h<=512):
            return image
        x=px-int(ii.xHotspot); y=py-int(ii.yHotspot)
        l=max(0,x); t=max(0,y); r=min(image.width,x+w); b=min(image.height,y+h)
        if l>=r or t>=b:
            return image
        tw,th=r-l,b-t
        tile=image.crop((l,t,r,b)).convert('RGBA')
        dc=dcnew(None)
        if not dc: return image
        bits=C.c_void_p()
        hdr=Header(C.sizeof(Header),tw,-th,1,32,0,tw*th*4,0,0,0,0)
        dib=dibnew(dc,C.byref(hdr),0,C.byref(bits),None,0)
        if not dib or not bits.value: return image
        old=select(dc,dib)
        if not old or old==C.c_void_p(-1).value: return image
        C.memmove(bits,tile.tobytes('raw','BGRA'),tw*th*4)
        if draw(dc,x-l,y-t,ci.hCursor,w,h,0,None,3):
            result=Image.frombytes('RGB',(tw,th),C.string_at(bits,tw*th*4),'raw','BGRX')
            image.paste(result,(l,t))
        return image
    finally:
        if dc and old and old!=C.c_void_p(-1).value: select(dc,old)
        if dib: delete(dib)
        if dc: dcdel(dc)
        if ii.hbmColor: delete(ii.hbmColor)
        if ii.hbmMask: delete(ii.hbmMask)
