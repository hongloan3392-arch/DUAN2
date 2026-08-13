from flask import Flask, render_template, request, send_file, jsonify
from PIL import Image, ImageEnhance, ImageFilter, ImageOps, ImageChops
import io
import os
import uuid

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 12 * 1024 * 1024
ALLOWED = {"jpg", "jpeg", "png", "webp"}


def clamp(value, low, high):
    return max(low, min(high, value))


def digital_paint(img, strength=65):
    """Tạo tranh số hóa bằng giảm mức màu + làm mịn + tăng cạnh."""
    strength = clamp(float(strength), 0, 100)
    original = img.convert("RGB")
    smooth = original.filter(ImageFilter.GaussianBlur(0.7))
    bits = 5 if strength < 45 else 4 if strength < 80 else 3
    painted = ImageOps.posterize(smooth, bits)
    painted = ImageEnhance.Color(painted).enhance(1.15 + strength / 170)
    painted = ImageEnhance.Contrast(painted).enhance(1.05 + strength / 260)
    painted = painted.filter(ImageFilter.EDGE_ENHANCE_MORE)
    painted = ImageEnhance.Sharpness(painted).enhance(1.1 + strength / 180)
    return Image.blend(original, painted, 0.30 + strength / 100 * 0.70)


def watercolor(img, strength=65):
    x = img.convert("RGB").filter(ImageFilter.GaussianBlur(0.8))
    x = ImageEnhance.Color(x).enhance(1.05 + strength / 190)
    x = ImageEnhance.Contrast(x).enhance(0.95 + strength / 300)
    x = ImageOps.posterize(x, 5 if strength < 70 else 4)
    return x.filter(ImageFilter.SMOOTH_MORE)


def oil_paint(img, strength=65):
    x = img.convert("RGB")
    x = x.filter(ImageFilter.MedianFilter(5))
    x = ImageOps.posterize(x, 4 if strength < 75 else 3)
    x = ImageEnhance.Color(x).enhance(1.15 + strength / 180)
    x = ImageEnhance.Contrast(x).enhance(1.08)
    return x.filter(ImageFilter.EDGE_ENHANCE)


def pencil(img):
    gray = ImageOps.grayscale(img)
    inv = ImageOps.invert(gray)
    blur = inv.filter(ImageFilter.GaussianBlur(8))
    # Công thức dodge đơn giản cho hiệu ứng chì.
    result = ImageChops.screen(gray, blur)
    result = ImageOps.autocontrast(result)
    return ImageOps.colorize(result, black="#303030", white="#fffdf5").convert("RGB")


def cartoon(img, strength=65):
    x = ImageEnhance.Color(img.convert("RGB")).enhance(1.25 + strength / 250)
    x = ImageEnhance.Contrast(x).enhance(1.12)
    x = ImageOps.posterize(x, 4 if strength < 75 else 3)
    edges = ImageOps.autocontrast(x.convert("L").filter(ImageFilter.FIND_EDGES))
    edges = ImageOps.invert(edges)
    edges = ImageOps.colorize(edges, black="black", white="white").convert("RGB")
    return Image.blend(x, ImageOps.multiply(x, edges), 0.50)


def pixel_art(img, strength=65):
    """Pixel art đơn giản, dễ giải thích trong dự án STEM."""
    w, h = img.size
    factor = int(clamp(14 - strength / 10, 3, 13))
    nw, nh = max(1, w // factor), max(1, h // factor)
    small = img.resize((nw, nh), Image.Resampling.BILINEAR)
    small = ImageOps.posterize(small, 4)
    return small.resize((w, h), Image.Resampling.NEAREST)


def vintage(img, strength=65):
    x = ImageOps.grayscale(img.convert("RGB"))
    x = ImageOps.colorize(x, black="#2b201b", white="#f3dfb4").convert("RGB")
    x = ImageEnhance.Contrast(x).enhance(0.9 + strength / 250)
    return x


def neon(img, strength=65):
    x = ImageEnhance.Color(img.convert("RGB")).enhance(1.5 + strength / 180)
    x = ImageEnhance.Contrast(x).enhance(1.15)
    edges = x.convert("L").filter(ImageFilter.FIND_EDGES)
    edges = ImageOps.autocontrast(edges)
    edges = ImageOps.colorize(edges, black="#050515", white="#f5f5ff").convert("RGB")
    return Image.blend(x, edges, 0.35)


def grayscale(img):
    return ImageOps.grayscale(img.convert("RGB")).convert("RGB")


def sharpen(img, strength=65):
    return ImageEnhance.Sharpness(img.convert("RGB")).enhance(
        1 + clamp(float(strength), 0, 100) / 28
    )


def scan_document(img, strength=65):
    """Làm sạch ảnh chụp tài liệu thành ảnh tài liệu số rõ hơn."""
    x = ImageOps.grayscale(img.convert("RGB"))
    x = ImageOps.autocontrast(x, cutoff=2)
    x = ImageEnhance.Contrast(x).enhance(1.15 + strength / 220)
    x = ImageEnhance.Brightness(x).enhance(1.03 + strength / 300)
    x = x.filter(ImageFilter.SHARPEN)
    return x.convert("RGB")


def apply_rgb(img, r=100, g=100, b=100):
    """Điều chỉnh hệ số từng kênh RGB."""
    x = img.convert("RGB")
    channels = list(x.split())
    factors = [clamp(float(r), 0, 200) / 100,
               clamp(float(g), 0, 200) / 100,
               clamp(float(b), 0, 200) / 100]
    channels = [
        channels[i].point(lambda p, f=factors[i]: int(clamp(p * f, 0, 255)))
        for i in range(3)
    ]
    return Image.merge("RGB", channels)


def process(img, style, strength=65, r=100, g=100, b=100, rotation=0):
    img = img.convert("RGB")

    if style == "digital_paint":
        result = digital_paint(img, strength)
    elif style == "watercolor":
        result = watercolor(img, strength)
    elif style == "oil":
        result = oil_paint(img, strength)
    elif style == "pencil":
        result = pencil(img)
    elif style == "cartoon":
        result = cartoon(img, strength)
    elif style == "pixel":
        result = pixel_art(img, strength)
    elif style == "vintage":
        result = vintage(img, strength)
    elif style == "neon":
        result = neon(img, strength)
    elif style == "grayscale":
        result = grayscale(img)
    elif style == "sharpen":
        result = sharpen(img, strength)
    elif style == "scan":
        result = scan_document(img, strength)
    else:
        result = img

    # RGB được áp dụng sau hiệu ứng để học sinh quan sát tác động của từng kênh màu.
    result = apply_rgb(result, r, g, b)

    rotation = int(rotation) % 360
    if rotation:
        result = result.rotate(rotation, expand=True, resample=Image.Resampling.BICUBIC)

    return result


@app.get("/")
def home():
    return render_template("index.html")


@app.post("/api/process")
def api_process():
    if "image" not in request.files:
        return jsonify(error="Chưa chọn ảnh."), 400

    file = request.files["image"]
    if not file.filename:
        return jsonify(error="Chưa có tên ảnh."), 400

    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in ALLOWED:
        return jsonify(error="Chỉ hỗ trợ JPG, JPEG, PNG và WEBP."), 400

    try:
        img = Image.open(io.BytesIO(file.read()))
        result = process(
            img,
            request.form.get("style", "digital_paint"),
            request.form.get("strength", 65),
            request.form.get("r", 100),
            request.form.get("g", 100),
            request.form.get("b", 100),
            request.form.get("rotation", 0),
        )

        output = io.BytesIO()
        result.save(output, format="PNG", optimize=True)
        output.seek(0)

        return send_file(
            output,
            mimetype="image/png",
            as_attachment=False,
            download_name=f"PhotoLab_{request.form.get('style','art')}_{uuid.uuid4().hex[:8]}.png"
        )
    except Exception as exc:
        return jsonify(error=f"Không thể xử lý ảnh: {exc}"), 500


@app.errorhandler(413)
def too_large(_):
    return jsonify(error="Ảnh vượt quá giới hạn 12 MB."), 413


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
