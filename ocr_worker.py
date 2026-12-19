"""Roda o OCR. É executado pelo Python do SISTEMA (não pelo do Decky), com PYTHONPATH apontando
para a pasta de pacotes que o Deck-Dub instalou. Subcomandos:
  read     --image P --models DIR --lang FAMILIA [--crop x y w h] [--threads N]
  detect   --image P                       (sugere retângulos de legenda pela cor)
  langs    --image P --models DIR --families a,b [--crop x y w h]
  selftest --models DIR --lang FAMILIA
Coordenadas de recorte e de saída são frações (0 a 1) da imagem inteira.
A última linha impressa começa com @@RESULT@@ e traz o JSON do resultado."""
import json
import os
import sys
import tempfile
import time

MARK = "@@RESULT@@"


def emit(obj):
    print(MARK + json.dumps(obj, ensure_ascii=False), flush=True)


def _seq(x):
    return [] if x is None else list(x)


def _box(b):
    return [[round(float(p[0]), 1), round(float(p[1]), 1)] for p in b]


def parse(out):
    """Aceita a saída do rapidocr 3.x (objeto com txts/boxes/scores) e a do rapidocr-onnxruntime 1.x."""
    lines = []
    if hasattr(out, "txts"):
        txts, boxes, scores = _seq(out.txts), _seq(out.boxes), _seq(out.scores)
        for i, txt in enumerate(txts):
            lines.append({"text": str(txt),
                          "score": float(scores[i]) if i < len(scores) else 0.0,
                          "box": _box(boxes[i]) if i < len(boxes) else []})
    else:
        res = out[0] if isinstance(out, tuple) else out
        for item in _seq(res):
            lines.append({"text": str(item[1]), "score": float(item[2]), "box": _box(item[0])})
    return lines


def to_rects(lines, off, size):
    """Põe em cada linha o retângulo [x0, y0, x1, y1] como fração da imagem inteira."""
    W, H = size
    for ln in lines:
        box = ln.get("box") or []
        if box:
            xs = [p[0] + off[0] for p in box]
            ys = [p[1] + off[1] for p in box]
            ln["rect"] = [round(min(xs) / W, 4), round(min(ys) / H, 4), round(max(xs) / W, 4), round(max(ys) / H, 4)]
        else:
            ln["rect"] = []
    return lines


def prepare(path, crop):
    """Recorta a região (frações) e salva um PNG temporário. Devolve (arquivo, (W, H), (dx, dy))."""
    from PIL import Image
    img = Image.open(path).convert("RGB")
    W, H = img.size
    off = (0, 0)
    if crop:
        x, y, w, h = [float(v) for v in crop]
        x0 = max(0, min(W - 1, int(round(x * W))))
        y0 = max(0, min(H - 1, int(round(y * H))))
        x1 = max(x0 + 1, min(W, int(round((x + w) * W))))
        y1 = max(y0 + 1, min(H, int(round((y + h) * H))))
        img = img.crop((x0, y0, x1, y1))
        off = (x0, y0)
    tmp = os.path.join(tempfile.gettempdir(), f"deckdub_ocr_{os.getpid()}.png")
    img.save(tmp)
    return tmp, (W, H), off


def load_engine(models, lang, threads=2):
    """Monta o RapidOCR com o detector comum e o reconhecedor da família de idioma pedida."""
    from rapidocr import EngineType, RapidOCR
    j = os.path.join
    params = {
        "Global.text_score": 0.5,
        "Det.box_thresh": 0.5,
        "Det.unclip_ratio": 1.6,
        "Det.engine_type": EngineType.ONNXRUNTIME,
        "Cls.engine_type": EngineType.ONNXRUNTIME,
        "Rec.engine_type": EngineType.ONNXRUNTIME,
        "EngineConfig.onnxruntime.intra_op_num_threads": threads,
        "EngineConfig.onnxruntime.inter_op_num_threads": 1,
        "Det.model_path": j(models, "det.onnx"),
        "Cls.model_path": j(models, "cls.onnx"),
        "Rec.model_path": j(models, f"{lang}_rec.onnx"),
        "Rec.rec_keys_path": j(models, f"{lang}_dict.txt"),
    }
    return RapidOCR(params=params)


def recognize(engine, path):
    try:
        return engine(path, use_cls=False)  # legenda é horizontal: pula o classificador de ângulo
    except TypeError:
        return engine(path)


def selftest_image(path):
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("RGB", (640, 120), "white")
    try:
        font = ImageFont.load_default(size=44)
    except TypeError:
        font = ImageFont.load_default()
    ImageDraw.Draw(img).text((20, 30), "Hello Deck-Dub 123", fill="black", font=font)
    img.save(path)


# ---------------------------------------------------------------- legenda pela cor

def _dilate(mask, r):
    out = mask.copy()
    h, w = mask.shape
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx or dy:
                out[max(0, -dy):h - max(0, dy), max(0, -dx):w - max(0, dx)] |= \
                    mask[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)]
    return out


def detect_subtitles(path, max_regions=3):
    """Acha faixas de texto claro colado em pixels escuros (contorno ou fundo), numa imagem reduzida.
    Devolve retângulos [x, y, w, h] em frações da imagem, os mais prováveis primeiro."""
    import numpy as np
    from PIL import Image
    img = Image.open(path).convert("RGB")
    Ws = 480
    Hs = max(8, int(img.height * Ws / img.width))
    a = np.asarray(img.resize((Ws, Hs), Image.BILINEAR), dtype=np.float32)
    lum = a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114
    cand = (lum > 185) & _dilate(lum < 55, 2)
    rows = cand.sum(axis=1)
    active = rows >= max(3, int(0.008 * Ws))
    gap_max = 6
    bands, start, last, gap = [], None, 0, 0
    for y, on in enumerate(active):
        if on:
            if start is None:
                start = y
            last, gap = y, 0
        elif start is not None:
            gap += 1
            if gap > gap_max:
                bands.append((start, last))
                start = None
    if start is not None:
        bands.append((start, last))
    found = []
    for y0, y1 in bands:
        bh = y1 - y0 + 1
        if bh < 4 or bh > 0.25 * Hs:
            continue
        sub = cand[y0:y1 + 1]
        xs = np.nonzero(sub.any(axis=0))[0]
        if len(xs) < 10:
            continue
        x0, x1 = int(np.percentile(xs, 1)), int(np.percentile(xs, 99))
        bw = x1 - x0 + 1
        density = float(sub[:, x0:x1 + 1].sum()) / (bw * bh)
        if bw < 0.10 * Ws or bw / bh < 2.5 or not 0.03 <= density <= 0.6:
            continue
        px = 0.02
        fx0, fx1 = max(0.0, x0 / Ws - px), min(1.0, (x1 + 1) / Ws + px)
        fy0, fy1 = max(0.0, (y0 - 0.5 * bh) / Hs), min(1.0, (y1 + 1 + 0.5 * bh) / Hs)
        found.append((int(sub.sum()), [round(fx0, 4), round(fy0, 4), round(fx1 - fx0, 4), round(fy1 - fy0, 4)]))
    found.sort(key=lambda t: -t[0])
    return [r for _, r in found[:max_regions]]


# ---------------------------------------------------------------- linha de comando

def opt(argv, name, n=1, default=None):
    if name in argv:
        i = argv.index(name)
        vals = argv[i + 1:i + 1 + n]
        if len(vals) == n:
            return vals if n > 1 else vals[0]
    return default


def score_lines(lines):
    return sum(len(l["text"]) * l["score"] for l in lines if l["score"] >= 0.6)


def main(argv):
    t0 = time.time()
    cmd = argv[0] if argv else ""
    try:
        try:
            os.nice(10)  # prioridade baixa: o jogo vem primeiro
        except (OSError, AttributeError):
            pass
        threads = int(opt(argv, "--threads", default="2"))
        os.environ.setdefault("OMP_NUM_THREADS", str(threads))
        models = opt(argv, "--models")
        crop = opt(argv, "--crop", 4)
        if cmd == "detect":
            emit({"ok": True, "rects": detect_subtitles(opt(argv, "--image")), "ms": int((time.time() - t0) * 1000)})
            return 0
        if cmd == "selftest":
            path = os.path.join(tempfile.gettempdir(), "deckdub_selftest.png")
            selftest_image(path)
            lang = opt(argv, "--lang", default="english")
            engine = load_engine(models, lang, threads)
            lines = parse(recognize(engine, path))
            emit({"ok": True, "lines": lines, "ms": int((time.time() - t0) * 1000)})
            return 0
        if cmd in ("read", "langs"):
            tmp, size, off = prepare(opt(argv, "--image"), crop)
            try:
                if cmd == "read":
                    engine = load_engine(models, opt(argv, "--lang", default="english"), threads)
                    loaded = time.time()
                    lines = to_rects(parse(recognize(engine, tmp)), off, size)
                    emit({"ok": True, "lines": lines, "size": list(size), "ms": int((time.time() - loaded) * 1000),
                          "load_ms": int((loaded - t0) * 1000)})
                else:
                    scores = []
                    for fam in [f for f in (opt(argv, "--families", default="") or "").split(",") if f]:
                        engine = load_engine(models, fam, threads)
                        lines = parse(recognize(engine, tmp))
                        scores.append({"family": fam, "score": round(score_lines(lines), 2), "lines": len(lines)})
                        del engine
                    # empate (dentro de 10%) fica com o primeiro da lista, que vem do mais leve para o mais pesado
                    best = max(scores, key=lambda s: s["score"]) if scores else None
                    if best:
                        for s in scores:
                            if s["score"] >= best["score"] * 0.9 and s["score"] > 0:
                                best = s
                                break
                    emit({"ok": True, "scores": scores, "best": best["family"] if best and best["score"] > 0 else "",
                          "ms": int((time.time() - t0) * 1000)})
            finally:
                try:
                    os.remove(tmp)
                except OSError:
                    pass
            return 0
        emit({"ok": False, "error": "uso: read | detect | langs | selftest"})
        return 2
    except Exception as e:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        emit({"ok": False, "error": repr(e)[:300]})
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
