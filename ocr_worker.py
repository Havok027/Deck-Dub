"""Roda o OCR. É executado pelo Python do SISTEMA (não pelo do Decky), com PYTHONPATH apontando
para a pasta de pacotes que o Deck-Dub instalou. Subcomandos:
  read     --image P --models DIR --lang FAMILIA [--crop x y w h] [--threads N]
  detect   --image P                       (sugere retângulos de legenda pela cor)
  find     --image P --models DIR [--max N] (acha todos os lugares com texto, lendo a tela)
  langs    --image P --models DIR --families a,b [--crop x y w h]
  selftest --models DIR --lang FAMILIA
  serve    [--threads N]                   (fica rodando; recebe um JSON por linha na entrada padrão)
Coordenadas de recorte e de saída são frações (0 a 1) da imagem inteira.
A última linha impressa começa com @@RESULT@@ e traz o JSON do resultado."""
import json
import math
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


def crop_box(W, H, crop):
    """Retângulo (x0, y0, x1, y1) em pixels para um recorte em frações [x, y, w, h]."""
    x, y, w, h = [float(v) for v in crop]
    x0 = max(0, min(W - 1, int(round(x * W))))
    y0 = max(0, min(H - 1, int(round(y * H))))
    x1 = max(x0 + 1, min(W, int(round((x + w) * W))))
    y1 = max(y0 + 1, min(H, int(round((y + h) * H))))
    return x0, y0, x1, y1


def prepare(path, crop):
    """Recorta a região (frações) e salva um PNG temporário. Devolve (arquivo, (W, H), (dx, dy))."""
    from PIL import Image
    img = Image.open(path).convert("RGB")
    W, H = img.size
    off = (0, 0)
    if crop:
        x0, y0, x1, y1 = crop_box(W, H, crop)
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



# ---------------------------------------------------------------- assinatura visual (0.8.10)
# A assinatura é deliberadamente genérica: nenhum tom específico é regra.
# Ela só descreve, para comparação relativa entre linhas vizinhas, tamanho
# estimado da letra, largura média por caractere, traço, contraste, contorno
# provável e confiança da amostragem. Os vetores de tom/fundo são distâncias
# relativas, não nomes de cores nem decisões isoladas de agrupamento.

def _median_rgb(pixels):
    import numpy as np
    if len(pixels) == 0:
        return np.zeros(3, dtype=np.float32)
    return np.median(pixels, axis=0).astype(np.float32)


def _dilate_bool(mask, radius):
    out = mask.copy()
    h, w = mask.shape
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            if dx or dy:
                out[max(0, -dy):h - max(0, dy), max(0, -dx):w - max(0, dx)] |= \
                    mask[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)]
    return out


def _mean_run(mask):
    """Comprimento médio das sequências horizontais verdadeiras."""
    total = count = 0
    for row in mask:
        run = 0
        for value in row:
            if value:
                run += 1
            elif run:
                total += run
                count += 1
                run = 0
        if run:
            total += run
            count += 1
    return (total / count) if count else 0.0


def visual_signature(img, line):
    """Assinatura visual de uma linha, amostrada da imagem original.

    `img` é uma imagem PIL RGB e `line["rect"]` está em frações dessa imagem.
    Retorna None se o rect não for utilizável. O custo é limitado por linha:
    recortes grandes são subamostrados antes das contas.
    """
    import numpy as np
    rect = line.get("rect") or []
    if len(rect) != 4:
        return None
    try:
        fx0, fy0, fx1, fy1 = (float(v) for v in rect)
    except (TypeError, ValueError):
        return None
    W, H = img.size
    if W <= 0 or H <= 0 or fx1 <= fx0 or fy1 <= fy0:
        return None
    x0 = max(0, min(W - 1, int(math.floor(fx0 * W))))
    y0 = max(0, min(H - 1, int(math.floor(fy0 * H))))
    x1 = max(x0 + 1, min(W, int(math.ceil(fx1 * W))))
    y1 = max(y0 + 1, min(H, int(math.ceil(fy1 * H))))
    rect_w, rect_h = x1 - x0, y1 - y0
    pad_x = max(2, int(round(rect_h * 0.45)))
    pad_y = max(2, int(round(rect_h * 0.45)))
    ex0, ey0 = max(0, x0 - pad_x), max(0, y0 - pad_y)
    ex1, ey1 = min(W, x1 + pad_x), min(H, y1 + pad_y)
    crop = np.asarray(img.crop((ex0, ey0, ex1, ey1)), dtype=np.float32)
    # Limita o trabalho em linhas muito largas sem mudar as proporções.
    step = max(1, int(math.ceil(max(crop.shape[0] / 160.0, crop.shape[1] / 640.0))))
    if step > 1:
        crop = crop[::step, ::step]
    ix0, iy0 = (x0 - ex0) // step, (y0 - ey0) // step
    ix1 = max(ix0 + 1, int(math.ceil((x1 - ex0) / step)))
    iy1 = max(iy0 + 1, int(math.ceil((y1 - ey0) / step)))
    ix1, iy1 = min(crop.shape[1], ix1), min(crop.shape[0], iy1)
    inner = crop[iy0:iy1, ix0:ix1]
    if inner.size == 0:
        return None
    ring_mask = np.ones(crop.shape[:2], dtype=bool)
    ring_mask[iy0:iy1, ix0:ix1] = False
    ring = crop[ring_mask]
    # Fundo local: mediana do anel ao redor; se o rect ocupa a imagem toda,
    # usa a mediana interna (confiança cairá pelo contraste baixo).
    ground = _median_rgb(ring if len(ring) >= 12 else inner.reshape(-1, 3))
    dist = np.sqrt(((inner - ground) ** 2).sum(axis=2))
    flat_dist = dist.reshape(-1)
    high = float(np.percentile(flat_dist, 98)) if len(flat_dist) else 0.0
    threshold = max(24.0, min(72.0, high * 0.38)) if high > 0 else 24.0
    fg = dist >= threshold
    fg_count = int(fg.sum())
    text = str(line.get("text", "")).strip()
    visible_chars = max(1, len([c for c in text if not c.isspace()]))
    char_w = (fx1 - fx0) / max(1, len(text)) if text else (fx1 - fx0) / visible_chars
    base = {
        "glyph_h": round(max(0.001, (fy1 - fy0) * 0.72), 5),
        "line_h": round(max(0.001, fy1 - fy0), 5),
        "char_w": round(max(0.0001, char_w), 5),
        "stroke": 0.0,
        "density": 0.0,
        "contrast": 0.0,
        "outline": 0.0,
        "confidence": 0.0,
        "tone": [round(float(v / 255.0), 4) for v in ground],
        "ground": [round(float(v / 255.0), 4) for v in ground],
    }
    if fg_count < max(6, int(0.002 * inner.shape[0] * inner.shape[1])) or high < 28.0:
        return base
    # Núcleo da letra (longe da borda) define o tom principal; a faixa de
    # borda é onde um contorno desenhado aparece. Sem separar os dois, letra
    # clara com contorno escuro viraria um tom médio inútil para comparar.
    core = fg & ~_dilate_bool(~fg, 2)
    if int(core.sum()) < max(6, int(fg_count * 0.08)):
        core = fg
    tone = _median_rgb(inner[core])
    contrast = float(np.sqrt(((tone - ground) ** 2).sum()) / 441.673)
    rows = np.nonzero(core.any(axis=1))[0]
    cols = np.nonzero(core.any(axis=0))[0]
    if len(rows) and len(cols):
        # Percentis evitam um pixel solto/ícone vizinho inflar a letra.
        gy0, gy1 = np.percentile(rows, [2, 98])
        glyph_px = max(1.0, float(gy1 - gy0 + 1) * step)
    else:
        glyph_px = rect_h * 0.72
    glyph_h = max(0.001, min(fy1 - fy0, glyph_px / H))
    density = fg_count / max(1, inner.shape[0] * inner.shape[1])
    run = _mean_run(fg) * step
    stroke = max(0.0, min(1.0, (run / max(1.0, glyph_px)) * 1.8 + density * 0.55))
    # Contorno provável: faixa de borda do traço distinta tanto do núcleo da
    # letra quanto do fundo. Sem contorno, a borda é a própria letra (com
    # antialiasing intermediário); com contorno, ela forma outra faixa.
    boundary = fg & ~core
    outline = 0.0
    if int(boundary.sum()) >= 6:
        boundary_pixels = inner[boundary]
        d_ground = np.sqrt(((boundary_pixels - ground) ** 2).sum(axis=1))
        d_tone = np.sqrt(((boundary_pixels - tone) ** 2).sum(axis=1))
        distinct = (d_ground >= max(30.0, high * 0.25)) & (d_tone >= max(30.0, high * 0.25))
        outline = float(distinct.mean()) if len(distinct) else 0.0
    sample_quality = min(1.0, fg_count / 180.0)
    confidence = max(0.0, min(1.0, 0.25 + contrast * 0.85)) * (0.45 + 0.55 * sample_quality)
    if rect_h < 7 or rect_w < 18:
        confidence *= 0.65
    base.update({
        "glyph_h": round(float(glyph_h), 5),
        "stroke": round(float(stroke), 4),
        "density": round(float(density), 4),
        "contrast": round(float(max(0.0, min(1.0, contrast))), 4),
        "outline": round(float(max(0.0, min(1.0, outline))), 4),
        "confidence": round(float(confidence), 4),
        "tone": [round(float(v / 255.0), 4) for v in tone],
    })
    return base


def annotate_visual_signatures(img, lines):
    """Acrescenta `style` a cada linha; falha de amostragem não derruba o OCR."""
    for line in lines or []:
        try:
            style = visual_signature(img, line)
        except Exception:  # noqa: BLE001 - assinatura é refinamento, não requisito
            style = None
        if style:
            line["style"] = style
    return lines


def annotate_from_path(path, lines):
    try:
        from PIL import Image
        with Image.open(path) as img:
            return annotate_visual_signatures(img.convert("RGB"), lines)
    except Exception:  # noqa: BLE001
        return lines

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


def detect_subtitles(path, max_regions=12):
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
        px = 0.004
        fx0, fx1 = max(0.0, x0 / Ws - px), min(1.0, (x1 + 1) / Ws + px)
        fy0, fy1 = max(0.0, (y0 - 0.15 * bh) / Hs), min(1.0, (y1 + 1 + 0.15 * bh) / Hs)
        found.append((int(sub.sum()), [round(fx0, 4), round(fy0, 4), round(fx1 - fx0, 4), round(fy1 - fy0, 4)]))
    found.sort(key=lambda t: -t[0])
    return [r for _, r in found[:max_regions]]


# ---------------------------------------------------------------- achar todos os textos (0.7.1)

def _unit(a, b, aspect):
    """Distâncias entre dois retângulos [x0, y0, x1, y1] (frações), com x corrigido pela proporção da tela."""
    ax0, ay0, ax1, ay1 = a[0] * aspect, a[1], a[2] * aspect, a[3]
    bx0, by0, bx1, by1 = b[0] * aspect, b[1], b[2] * aspect, b[3]
    return (max(ax0, bx0) - min(ax1, bx1),  # folga horizontal (negativa = sobrepõe)
            max(ay0, by0) - min(ay1, by1),  # folga vertical (negativa = sobrepõe)
            min(ax1, bx1) - max(ax0, bx0),  # sobreposição horizontal
            min(ay1, by1) - max(ay0, by0),  # sobreposição vertical
            min(ax1 - ax0, bx1 - bx0), min(ay1 - ay0, by1 - by0), max(ay1 - ay0, by1 - by0))


def group_lines(lines, aspect=1.6, max_areas=12, min_score=0.5):
    """Agrupa linhas em boxes rentes às escritas (0.8.3).

    Só junta o que é claramente o mesmo bloco de legenda: fragmentos da mesma linha ou
    linhas empilhadas com folga vertical pequena, sobreposição horizontal forte e sem
    pontuação final na linha de cima. Botões de menu e legendas distintas da cena ficam
    em boxes separadas (antes o menu inteiro virava uma área só e as traduções se uniam).
    Devolve [{"rect": [x, y, w, h], "lines": n, "chars": n}] em ordem de leitura."""
    import re as _re
    items = []
    for ln in lines:
        r = ln.get("rect") or []
        txt = str(ln.get("text", "")).strip()
        if len(r) == 4 and float(ln.get("score", 0)) >= min_score and sum(c.isalnum() for c in txt) >= 2 \
                and r[2] > r[0] and r[3] > r[1]:
            items.append((r, txt, ln.get("style") if isinstance(ln.get("style"), dict) else {}))
    terminal = _re.compile(r"[.!?…][\"\'”’)]?$")

    def glyph(item):
        r, _txt, style = item
        try:
            return max(0.001, float(style.get("glyph_h") or (r[3] - r[1]) * 0.72))
        except (TypeError, ValueError):
            return max(0.001, (r[3] - r[1]) * 0.72)

    def style_incompatible(a, b):
        ga, gb = glyph(a), glyph(b)
        if max(ga, gb) / min(ga, gb) >= 1.30:
            return True
        sa, sb = a[2], b[2]
        try:
            conf = min(float(sa.get("confidence", 0)), float(sb.get("confidence", 0)))
            if conf < 0.35:
                return False
            def vec(style, key):
                v = style.get(key) or []
                return [float(v[i]) if i < len(v) else 0.0 for i in range(3)]
            tone_d = math.sqrt(sum((x - y) ** 2 for x, y in zip(vec(sa, "tone"), vec(sb, "tone")))) / math.sqrt(3)
            ground_d = math.sqrt(sum((x - y) ** 2 for x, y in zip(vec(sa, "ground"), vec(sb, "ground")))) / math.sqrt(3)
            outline_d = abs(float(sa.get("outline", 0)) - float(sb.get("outline", 0)))
            stroke_d = abs(float(sa.get("stroke", 0)) - float(sb.get("stroke", 0)))
        except (TypeError, ValueError):
            return False
        return ((tone_d >= 0.34 and ground_d <= 0.28) or
                (outline_d >= 0.45 and (tone_d >= 0.18 or stroke_d >= 0.18)) or
                (stroke_d >= 0.38 and max(ga, gb) / min(ga, gb) >= 1.12))

    def same_area(a, b):
        if style_incompatible(a, b):
            return False
        (ra, ta, _sa), (rb, tb, _sb) = a, b
        ha, hb = ra[3] - ra[1], rb[3] - rb[1]
        hmin, hmax = min(ha, hb), max(ha, hb)
        vov = min(ra[3], rb[3]) - max(ra[1], rb[1])
        hov = min(ra[2], rb[2]) - max(ra[0], rb[0])
        hgap = max(ra[0], rb[0]) - min(ra[2], rb[2])
        if vov >= 0.5 * hmin and hgap <= 1.2 * hmax:
            return True
        top, bottom = ((ra, ta), (rb, tb)) if ra[1] <= rb[1] else ((rb, tb), (ra, ta))
        vgap = bottom[0][1] - top[0][3]
        wmin = min(ra[2] - ra[0], rb[2] - rb[0])
        return 0 <= vgap <= 0.6 * hmin and hov >= 0.5 * wmin and not terminal.search(top[1])

    # Agrupamento guloso sem fusão em cadeia: para entrar num grupo, a linha
    # precisa combinar com algum membro e não ser incompatível com nenhum.
    grouped = []
    for item in sorted(items, key=lambda it: (int(it[0][1] * 50), it[0][0])):
        placed = False
        for group in grouped:
            if any(same_area(item, member) for member in group) and \
                    not any(style_incompatible(item, member) for member in group):
                group.append(item)
                placed = True
                break
        if not placed:
            grouped.append([item])
    groups = {i: [(r, txt) for r, txt, _style in group] for i, group in enumerate(grouped)}
    out = []
    for members in groups.values():
        x0 = min(r[0] for r, _ in members)
        y0 = min(r[1] for r, _ in members)
        x1 = max(r[2] for r, _ in members)
        y1 = max(r[3] for r, _ in members)
        # Folga mínima: rente à escrita, só para a captura/OCR não cortar a letra.
        pad_x, pad_y = 0.004, min(0.006, 0.15 * (y1 - y0))
        fx0, fx1 = max(0.0, x0 - pad_x), min(1.0, x1 + pad_x)
        fy0, fy1 = max(0.0, y0 - pad_y), min(1.0, y1 + pad_y)
        out.append({"rect": [round(fx0, 4), round(fy0, 4), round(fx1 - fx0, 4), round(fy1 - fy0, 4)],
                    "lines": len(members), "chars": sum(sum(c.isalnum() for c in t) for _, t in members)})
    if len(out) > max_areas:  # excesso é ruído: fica com as boxes com mais texto
        out = sorted(out, key=lambda g: -g["chars"])[:max_areas]
    out.sort(key=lambda g: (int(g["rect"][1] * 50), g["rect"][0]))
    return out


def find_text_areas(path, models, threads=2, max_areas=12):
    """Lê a tela inteira (reduzida a 1280 px de largura) e marca todos os lugares com texto.
    Se a leitura não achar nada, tenta a detecção pela cor."""
    from PIL import Image
    img = Image.open(path).convert("RGB")
    aspect = img.width / max(1, img.height)
    tmp = path
    made = False
    if img.width > 1280:
        small = img.resize((1280, max(8, int(img.height * 1280 / img.width))), Image.BILINEAR)
        tmp = os.path.join(tempfile.gettempdir(), f"deckdub_find_{os.getpid()}.png")
        small.save(tmp)
        made = True
    try:
        engine = load_engine(models, "english", threads)
        W, H = Image.open(tmp).size
        lines = to_rects(parse(recognize(engine, tmp)), (0, 0), (W, H))
    finally:
        if made:
            try:
                os.remove(tmp)
            except OSError:
                pass
    annotate_from_path(path, lines)
    areas = group_lines(lines, aspect, max_areas)
    if areas:
        return [a["rect"] for a in areas], "text"
    return detect_subtitles(path, max_areas), "color"


# ---------------------------------------------------------------- modo persistente

THUMB_W = 48
CHANGE_THRESHOLD = 6.0  # diferença média (0 a 255) entre duas miniaturas que conta como "mudou"
IDLE_UNLOAD = 60.0      # segundos sem ler: descarrega o modelo da memória


def thumb_of(img):
    """Miniatura em tons de cinza, usada só para saber se a área mudou."""
    import numpy as np
    from PIL import Image
    g = img.convert("L")
    h = max(4, int(g.height * THUMB_W / max(1, g.width)))
    return np.asarray(g.resize((THUMB_W, h), Image.BILINEAR), dtype=np.float32)


def thumb_diff(a, b):
    import numpy as np
    if a is None or b is None or a.shape != b.shape:
        return 255.0
    return float(np.abs(a - b).mean())

# ---------------------------------------------------------------- 2ª passada em quadrantes (0.8.9.1)
QUADRANT_OVERLAP = 0.12  # sobreposição entre quadrantes: linha na borda aparece inteira num deles
FEW_LINES = 2  # 1ª leitura com até isto de linhas boas dispara a 2ª passada


def quadrant_boxes(W, H, overlap=QUADRANT_OVERLAP):
    """4 quadrantes sobrepostos (x0, y0, x1, y1) em pixels."""
    mx, my = int(W * (0.5 + overlap / 2)), int(H * (0.5 + overlap / 2))
    nx, ny = W - mx, H - my
    return [(0, 0, mx, my), (nx, 0, W, my), (0, ny, mx, H), (nx, ny, W, H)]


def _norm_txt(t):
    return " ".join(str(t).casefold().split())


def _iou(a, b):
    ax0, ay0, ax1, ay1 = a
    bx0, by0, bx1, by1 = b
    ix, iy = max(0.0, min(ax1, bx1) - max(ax0, bx0)), max(0.0, min(ay1, by1) - max(ay0, by0))
    inter = ix * iy
    union = (ax1 - ax0) * (ay1 - ay0) + (bx1 - bx0) * (by1 - by0) - inter
    return inter / union if union > 0 else 0.0


def dedupe_lines(lines):
    """Remove duplicatas da sobreposição dos quadrantes (mesmo texto, caixa
    praticamente no mesmo lugar), ficando a de maior score."""
    out = []
    for ln in sorted(lines or [], key=lambda x: -float(x.get("score", 0))):
        r = ln.get("rect") or []
        dup = False
        for kept in out:
            kr = kept.get("rect") or []
            if len(r) == 4 and len(kr) == 4 and _norm_txt(ln.get("text")) == _norm_txt(kept.get("text")) \
                    and _iou(r, kr) >= 0.35:
                dup = True
                break
        if not dup:
            out.append(ln)
    out.sort(key=lambda ln: (int((ln.get("rect") or [0, 0])[1] * 50), (ln.get("rect") or [0])[0]))
    return out


def enhance_for_ocr(img):
    """Imagem reforçada para a 2ª passada (0.8.9.2): campo translúcido com
    texto branco sobre fundo claro não aparece no detector porque falta
    contraste — recortar em quadrantes não muda isso. Autocontraste estica a
    faixa de tons e contraste/nitidez separam a letra do fundo. Só OCR local,
    sem tokens."""
    from PIL import ImageEnhance, ImageOps
    out = ImageOps.autocontrast(img.convert("RGB"), cutoff=0)  # texto é minoria: cutoff cortaria a letra
    out = ImageEnhance.Contrast(out).enhance(1.8)
    out = ImageEnhance.Sharpness(out).enhance(2.0)
    return out


def good_count(lines, min_score=0.5):
    import re
    return sum(1 for ln in lines or []
               if float(ln.get("score", 0)) >= min_score and re.search(r"[^\W\d_]{2,}", str(ln.get("text", "")))
               and len(ln.get("rect") or []) == 4)


class Server:
    """Mantém o modelo carregado entre leituras e lembra a última miniatura de cada área."""

    def __init__(self, threads=2, now=time.time):
        self.threads = threads
        self.now = now
        self.engine = None
        self.lang = ""
        self.models = ""
        self.last_ocr = 0.0
        self.areas = {}

    def engine_for(self, models, lang):
        if self.engine is None or self.lang != lang or self.models != models:
            self.engine = None
            import gc
            gc.collect()
            self.engine = load_engine(models, lang, self.threads)
            self.lang, self.models = lang, models
        return self.engine

    def maybe_unload(self):
        if self.engine is not None and self.now() - self.last_ocr > IDLE_UNLOAD:
            self.engine = None
            self.lang = self.models = ""
            import gc
            gc.collect()

    def ocr(self, path, crop, models, lang):
        t0 = time.time()
        tmp, size, off = prepare(path, crop)
        passes = 1
        try:
            engine = self.engine_for(models, lang)
            loaded = time.time()
            lines = to_rects(parse(recognize(engine, tmp)), off, size)
            # 2ª passada em quadrantes (0.8.9.1): tela larga/densa com texto
            # pequeno (diário) some quando a tela inteira é reduzida para o
            # detector. Se a 1ª leitura achou zero/pouquíssimas linhas boas,
            # relê 4 quadrantes sobrepostos na resolução original da foto
            # (sem ampliar imagem já reduzida) e deduplica as bordas.
            # 0.8.9.2: os quadrantes vão com contraste reforçado — no campo
            # translúcido (branco sobre fundo claro) a mesma imagem recortada
            # continuava sem contraste para o detector.
            area = 1.0
            if crop:
                try:
                    area = float(crop[2]) * float(crop[3])
                except (TypeError, ValueError, IndexError):
                    area = 1.0
            if area >= 0.5 and size[0] >= 800 and good_count(lines) <= FEW_LINES:
                extra = self._quadrant_lines(engine, path, crop, size)
                if extra:
                    passes = 2
                    lines = dedupe_lines(lines + extra)
        finally:
            try:
                os.remove(tmp)
            except OSError:
                pass
        annotate_from_path(path, lines)  # assinatura da foto original, não do quadrante reforçado
        self.last_ocr = self.now()
        return {"lines": lines, "passes": passes,
                "ms": int((time.time() - loaded) * 1000), "load_ms": int((loaded - t0) * 1000)}

    def _quadrant_lines(self, engine, path, crop, size):
        from PIL import Image
        img = Image.open(path).convert("RGB")
        W, H = img.size
        base = crop_box(W, H, crop) if crop else (0, 0, W, H)
        sub = enhance_for_ocr(img.crop(base))  # contraste reforçado (translúcido)
        out = []
        for i, (x0, y0, x1, y1) in enumerate(quadrant_boxes(sub.width, sub.height)):
            tmp = os.path.join(tempfile.gettempdir(), f"deckdub_ocr_{os.getpid()}_q{i}.png")
            try:
                sub.crop((x0, y0, x1, y1)).save(tmp)
                lines = parse(recognize(engine, tmp))
                for ln in lines:
                    ln["pass"] = 2
                out += to_rects(lines, (base[0] + x0, base[1] + y0), size)
            except Exception:  # noqa: BLE001 - quadrante que falha não derruba a leitura
                continue
            finally:
                try:
                    os.remove(tmp)
                except OSError:
                    pass
        return out

    def scan(self, req):
        """Só lê quando a área mudou e depois ficou parada (texto terminou de aparecer)."""
        from PIL import Image
        path, key = req.get("image"), str(req.get("key", "default"))
        img = Image.open(path).convert("RGB")
        crop = req.get("crop")
        if crop:
            img = img.crop(crop_box(img.width, img.height, crop))
        th = thumb_of(img)
        st = self.areas.get(key) or {"thumb": None, "pending": False}
        diff = thumb_diff(st["thumb"], th)
        thr = float(req.get("threshold", CHANGE_THRESHOLD))
        st["thumb"] = th
        self.areas[key] = st
        if diff > thr:
            st["pending"] = True
            return {"ok": True, "state": "changing", "diff": round(diff, 2)}
        if not st["pending"]:
            return {"ok": True, "state": "idle", "diff": round(diff, 2)}
        st["pending"] = False
        res = self.ocr(path, crop, req.get("models"), str(req.get("lang", "english")))
        return {"ok": True, "state": "read", "diff": round(diff, 2), **res}

    def handle(self, req):
        cmd = req.get("cmd")
        if cmd == "ping":
            return {"ok": True}
        if cmd == "scan":
            return self.scan(req)
        if cmd == "read":
            res = self.ocr(req.get("image"), req.get("crop"), req.get("models"), str(req.get("lang", "english")))
            return {"ok": True, **res}
        if cmd == "forget":
            self.areas.pop(str(req.get("key", "")), None)
            return {"ok": True}
        return {"ok": False, "error": "comando desconhecido"}


def serve(threads=2, stdin=None):
    server = Server(threads)
    for line in (stdin or sys.stdin):
        line = line.strip()
        if not line:
            continue
        rid = None
        try:
            req = json.loads(line)
            rid = req.get("id")
            if req.get("cmd") == "bye":
                emit({"id": rid, "ok": True})
                return 0
            res = server.handle(req)
        except Exception as e:  # noqa: BLE001
            res = {"ok": False, "error": repr(e)[:300]}
        res["id"] = rid
        emit(res)
        server.maybe_unload()
    return 0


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
        if cmd == "serve":
            return serve(threads)
        if cmd == "detect":
            emit({"ok": True, "rects": detect_subtitles(opt(argv, "--image")), "ms": int((time.time() - t0) * 1000)})
            return 0
        if cmd == "find":
            rects, how = find_text_areas(opt(argv, "--image"), models, threads, int(opt(argv, "--max", default="12")))
            emit({"ok": True, "rects": rects, "how": how, "ms": int((time.time() - t0) * 1000)})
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
                    annotate_from_path(opt(argv, "--image"), lines)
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
        emit({"ok": False, "error": "uso: read | detect | find | langs | selftest"})
        return 2
    except Exception as e:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        emit({"ok": False, "error": repr(e)[:300]})
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
