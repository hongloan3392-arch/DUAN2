from flask import Flask,render_template,request,jsonify,send_file
from PIL import Image,ImageEnhance,ImageFilter,ImageOps,ImageChops
import io,os
app=Flask(__name__);app.config["MAX_CONTENT_LENGTH"]=12*1024*1024

def load(b):
    im=Image.open(io.BytesIO(b));im.load()
    if im.mode=="RGBA":
        bg=Image.new("RGB",im.size,"white");bg.paste(im,mask=im.getchannel("A"));im=bg
    else: im=im.convert("RGB")
    im.thumbnail((1600,1600),Image.Resampling.LANCZOS);return im
def ed(im,s=1):
    x=ImageOps.autocontrast(im.convert("L").filter(ImageFilter.FIND_EDGES))
    return ImageOps.invert(x).point(lambda p:max(0,min(255,int(p*(1+s)))))
def digital(im,s):
    x=ImageOps.posterize(im.filter(ImageFilter.GaussianBlur(1)),5 if s<45 else 4 if s<80 else 3)
    x=ImageEnhance.Color(x).enhance(1.15+s/150);x=ImageEnhance.Contrast(x).enhance(1.08+s/170)
    e=ImageOps.colorize(ed(x,s/100),(20,20,25),(255,255,255)).convert("RGB")
    return Image.blend(x,ImageChops.multiply(x,e),.30+s/250).filter(ImageFilter.SHARPEN)
def watercolor(im,s): return ImageEnhance.Color(ImageOps.posterize(im.filter(ImageFilter.GaussianBlur(1)),5 if s<60 else 4)).enhance(1.05+s/250).filter(ImageFilter.SMOOTH_MORE)
def oil(im,s): return ImageEnhance.Color(ImageOps.posterize(im.filter(ImageFilter.MedianFilter(5)),5 if s<55 else 4 if s<85 else 3)).enhance(1.1+s/200).filter(ImageFilter.EDGE_ENHANCE)
def pencil(im,s):
    g=ImageOps.grayscale(im);x=ImageChops.screen(g,ImageOps.invert(g).filter(ImageFilter.GaussianBlur(5+int(s/20))))
    return ImageOps.colorize(ImageOps.autocontrast(x),(35,35,40),(255,250,242)).convert("RGB")
def ink(im,s): return ImageOps.colorize(ed(im,s/100),(15,15,18),(250,248,240)).convert("RGB")
def cartoon(im,s):
    x=ImageOps.posterize(ImageEnhance.Color(im).enhance(1.2+s/150),5 if s<60 else 4 if s<85 else 3)
    return ImageChops.multiply(x,ImageOps.colorize(ed(x,s/100),(15,15,15),(255,255,255)).convert("RGB"))
def comic(im,s): return cartoon(im,s)
def pixel(im,s):
    b=max(3,min(16,int(16-s*.12)));w,h=im.size;x=im.resize((max(1,w//b),max(1,h//b)),Image.Resampling.BILINEAR)
    return ImageOps.posterize(x,4 if s<80 else 3).resize((w,h),Image.Resampling.NEAREST)
def vintage(im,s): return ImageEnhance.Contrast(ImageOps.colorize(ImageOps.grayscale(im),(55,35,25),(248,225,180))).enhance(1+s/400).convert("RGB")
def sepia(im,s): return ImageOps.colorize(ImageOps.grayscale(im),(55,35,20),(255,238,195)).convert("RGB")
def neon(im,s):
    x=ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.4+s/100)).enhance(1.15+s/250)
    return Image.blend(x,ImageOps.colorize(ed(x,1+s/100),(0,0,25),(255,255,255)).convert("RGB"),.25)
def hdr(im,s): return ImageEnhance.Sharpness(ImageEnhance.Color(ImageEnhance.Contrast(im).enhance(1.15+s/250)).enhance(1.1+s/300)).enhance(1.3+s/80)
def soft(im,s): return Image.blend(im,im.filter(ImageFilter.GaussianBlur(2)),.20+s/500)
def dream(im,s): return Image.blend(im,ImageEnhance.Color(im.filter(ImageFilter.GaussianBlur(1))).enhance(1.15+s/220),.65)
def bw(im,s): return ImageEnhance.Contrast(ImageOps.autocontrast(ImageOps.grayscale(im))).enhance(1+s/200).convert("RGB")
def duo(im,s): return ImageOps.colorize(ImageOps.grayscale(im),(25,35,75),(245,220,150)).convert("RGB")
def sketch(im,s): return Image.blend(ImageEnhance.Color(im).enhance(1.1),pencil(im,s),.45+s/500)
def poster(im,s): return ImageEnhance.Contrast(ImageEnhance.Color(ImageOps.posterize(im,3 if s>75 else 4)).enhance(1.15+s/250)).enhance(1.1)
FX={"digital":digital,"watercolor":watercolor,"oil":oil,"pencil":pencil,"ink":ink,"cartoon":cartoon,"comic":comic,"pixel":pixel,"vintage":vintage,"sepia":sepia,"neon":neon,"hdr":hdr,"soft":soft,"dream":dream,"bw":bw,"duo":duo,"sketch":sketch,"poster":poster}
@app.get("/")
def home(): return render_template("index.html")
@app.get("/health")
def health(): return jsonify(status="ok")
@app.post("/api/process")
def process():
    try:
        if "image" not in request.files:return jsonify(error="Không nhận được ảnh"),400
        im=load(request.files["image"].read());s=float(request.form.get("strength",70));style=request.form.get("style","digital")
        out=io.BytesIO();FX.get(style,digital)(im,s).save(out,"PNG");out.seek(0)
        return send_file(out,mimetype="image/png",download_name="photolab_stem.png")
    except Exception as e:return jsonify(error="Không xử lý được ảnh",detail=str(e)),500
@app.errorhandler(413)
def big(e):return jsonify(error="Ảnh quá lớn. Tối đa 12 MB."),413
if __name__=="__main__":app.run(host="0.0.0.0",port=int(os.environ.get("PORT",5000)))
