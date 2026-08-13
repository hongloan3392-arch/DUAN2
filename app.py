
from flask import Flask, render_template, request, jsonify, send_file
from PIL import Image, ImageEnhance, ImageFilter, ImageOps, ImageChops
import io, os, traceback

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 12 * 1024 * 1024
MAX_SIDE = 1600
ALLOWED = {"jpg","jpeg","png","webp"}

def num(v, default, lo, hi):
    try: return max(lo, min(hi, float(v)))
    except: return default

def read_image(raw):
    im = Image.open(io.BytesIO(raw))
    im.load()
    if im.mode == "RGBA":
        bg = Image.new("RGB", im.size, "white")
        bg.paste(im, mask=im.getchannel("A"))
        im = bg
    else:
        im = im.convert("RGB")
    im.thumbnail((MAX_SIDE, MAX_SIDE), Image.Resampling.LANCZOS)
    return im

def digital_paint(im, strength=70):
    s = num(strength,70,10,100)/100
    smooth = im.filter(ImageFilter.GaussianBlur(1 if s < .75 else 2))
    reduced = ImageOps.posterize(smooth, 5 if s < .4 else 4 if s < .8 else 3)
    reduced = ImageEnhance.Color(reduced).enhance(1.05+.65*s)
    reduced = ImageEnhance.Contrast(reduced).enhance(1.05+.60*s)
    edges = reduced.convert("L").filter(ImageFilter.FIND_EDGES)
    edges = ImageOps.invert(ImageOps.autocontrast(edges))
    edge = ImageOps.colorize(edges, black=(20,20,20), white=(255,255,255)).convert("RGB")
    result = Image.blend(reduced, ImageChops.multiply(reduced,edge), .30+.35*s)
    return result.filter(ImageFilter.SHARPEN)

def effect(im, style, strength):
    s = num(strength,70,10,100)/100
    if style == "digital_paint": return digital_paint(im,strength)
    if style == "watercolor":
        x=im.filter(ImageFilter.GaussianBlur(1)); x=ImageOps.posterize(x,5 if s<.7 else 4)
        return ImageEnhance.Color(x).enhance(1.05+.35*s)
    if style == "oil":
        x=im.filter(ImageFilter.MedianFilter(5)); x=ImageOps.posterize(x,4 if s<.75 else 3)
        return ImageEnhance.Color(x).enhance(1.1+.4*s).filter(ImageFilter.EDGE_ENHANCE)
    if style == "pencil":
        g=ImageOps.grayscale(im); inv=ImageOps.invert(g)
        return ImageOps.colorize(ImageOps.autocontrast(ImageChops.screen(g,inv.filter(ImageFilter.GaussianBlur(8)))),
                                 black=(40,40,40),white=(255,252,245)).convert("RGB")
    if style == "cartoon":
        x=ImageOps.posterize(ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.2+.4*s)).enhance(1.1+.2*s),4 if s<.75 else 3)
        e=ImageOps.invert(ImageOps.autocontrast(x.convert("L").filter(ImageFilter.FIND_EDGES)))
        return ImageChops.multiply(x,ImageOps.colorize(e,black=(0,0,0),white=(255,255,255)).convert("RGB"))
    if style == "pixel":
        block=max(4,min(13,int(13-9*s))); w,h=im.size
        x=im.resize((max(1,w//block),max(1,h//block)),Image.Resampling.BILINEAR)
        return ImageOps.posterize(x,4).resize((w,h),Image.Resampling.NEAREST)
    if style == "vintage":
        return ImageOps.colorize(ImageOps.grayscale(im),black=(45,30,25),white=(245,225,180)).convert("RGB")
    if style == "neon":
        x=ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.4+.7*s)).enhance(1.1+.2*s)
        e=ImageOps.autocontrast(x.convert("L").filter(ImageFilter.FIND_EDGES))
        return Image.blend(x,ImageOps.colorize(e,black=(0,0,20),white=(255,255,255)).convert("RGB"),.2)
    if style == "grayscale": return ImageOps.grayscale(im).convert("RGB")
    if style == "sharpen": return ImageEnhance.Sharpness(im).enhance(1+num(strength,70,10,100)/35)
    if style == "scan":
        x=ImageOps.autocontrast(ImageOps.grayscale(im),cutoff=2)
        return ImageEnhance.Contrast(x).enhance(1.1+.35*s).filter(ImageFilter.SHARPEN).convert("RGB")
    return digital_paint(im,strength)

def rgb(im,r,g,b):
    fs=[num(r,100,0,200)/100,num(g,100,0,200)/100,num(b,100,0,200)/100]
    ch=im.convert("RGB").split()
    return Image.merge("RGB",[c.point(lambda p,f=f:max(0,min(255,int(p*f)))) for c,f in zip(ch,fs)])

@app.get("/")
def home(): return render_template("index.html")

@app.get("/health")
def health(): return jsonify(status="ok",service="PhotoLab STEM")

@app.post("/api/process")
def process():
    try:
        if "image" not in request.files: return jsonify(error="Không nhận được ảnh."),400
        f=request.files["image"]
        ext=f.filename.rsplit(".",1)[-1].lower() if "." in f.filename else ""
        if ext not in ALLOWED: return jsonify(error="Chỉ hỗ trợ JPG, PNG, WEBP."),400
        raw=f.read()
        if not raw: return jsonify(error="File ảnh rỗng."),400
        im=read_image(raw)
        result=effect(im,request.form.get("style","digital_paint"),request.form.get("strength","70"))
        result=rgb(result,request.form.get("r","100"),request.form.get("g","100"),request.form.get("b","100"))
        rot=int(num(request.form.get("rotation","0"),0,-360,360))%360
        if rot: result=result.rotate(rot,expand=True,resample=Image.Resampling.BICUBIC)
        out=io.BytesIO(); result.save(out,"PNG",optimize=True); out.seek(0)
        return send_file(out,mimetype="image/png",download_name="tranh_so_hoa.png",max_age=0)
    except Exception as e:
        print("PHOTO_PROCESS_ERROR:",repr(e),flush=True); traceback.print_exc()
        return jsonify(error="Máy chủ không xử lý được ảnh.",detail=str(e)),500

@app.errorhandler(413)
def too_large(e): return jsonify(error="Ảnh quá lớn. Hãy chọn ảnh dưới 12 MB."),413

if __name__=="__main__":
    app.run(host="0.0.0.0",port=int(os.environ.get("PORT",5000)))
