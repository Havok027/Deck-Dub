"""Roda o OCR. É executado pelo Python do SISTEMA (não pelo do Decky), com PYTHONPATH apontando
para a pasta de pacotes que o Deck-Dub instalou. Uso:
  python ocr_worker.py --image caminho.png
  python ocr_worker.py --selftest
A última linha impressa começa com @@RESULT@@ e traz o JSON do resultado."""
import json
import sys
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


def load_engine():
    try:
        from rapidocr import RapidOCR
    except ImportError:
        from rapidocr_onnxruntime import RapidOCR
    return RapidOCR()


def selftest_image(path):
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("RGB", (640, 120), "white")
    try:
        font = ImageFont.load_default(size=44)
    except TypeError:
        font = ImageFont.load_default()
    ImageDraw.Draw(img).text((20, 30), "Hello Deck-Dub 123", fill="black", font=font)
    img.save(path)


def main(argv):
    t0 = time.time()
    try:
        if "--selftest" in argv:
            import os
            import tempfile
            path = os.path.join(tempfile.gettempdir(), "deckdub_selftest.png")
            selftest_image(path)
        elif "--image" in argv:
            path = argv[argv.index("--image") + 1]
        else:
            emit({"ok": False, "error": "uso: --image caminho | --selftest"})
            return 2
        engine = load_engine()
        loaded = time.time()
        lines = parse(engine(path))
        emit({"ok": True, "lines": lines, "ms": int((time.time() - loaded) * 1000),
              "load_ms": int((loaded - t0) * 1000)})
        return 0
    except Exception as e:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        emit({"ok": False, "error": repr(e)[:300]})
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
