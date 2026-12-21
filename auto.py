"""Tradução automática por região/box, pensada para gastar pouco.

Estratégia da 0.8.3 (pedida depois do teste da 0.8.2, em que as traduções saíam unidas):
cada região é capturada/recortada separadamente, o OCR devolve as linhas com suas caixas,
linhas só são agrupadas quando são claramente o mesmo bloco de legenda e CADA box é
traduzida e exibida separadamente, rente à escrita. Nunca se junta o texto de boxes
distintos numa tradução só.

Ciclo de cada região: foto só do recorte -> o leitor compara com a anterior e só lê quando
a área mudou e parou de mudar -> só se o OCR achar palavras as boxes vão para a tradução
(antes passam pelo cache) -> o resultado é publicado box a box. Parado na mesma cena, o
intervalo cresce (1x, 2x, 4x). Há limite de traduções por minuto e pausa com bateria baixa.

0.8.4 — no teste real, Leituras ficou em 0/1 com Traduções 0: a primeira leitura pode pegar
a tela errada (QAM/configuração na frente) e depois o "sem mudança" trava o ciclo para
sempre; e numa cena animada (água/árvores do menu) a área nunca "para de mudar", então a
leitura nunca acontece. Correções, mantendo o baixo consumo: leitura forçada ao ligar o
automático e ao sair da configuração, re-leitura periódica enquanto não houver boxes, e
leitura mesmo assim se a área ficar "mudando" por muito tempo. Tradução continua só com
palavras encontradas e com cache, então re-ler não gasta tokens."""
import difflib
import json
import math
import os
import re
import threading
import time
from collections import OrderedDict, deque
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable, Deque, Dict, List, Optional, Tuple

WORD_RE = re.compile(r"[^\W\d_]{2,}")  # pelo menos uma palavra de 2 letras (qualquer alfabeto)
MIN_SCORE = 0.5  # 0.8.9.1: alinhado ao text_score do RapidOCR; 0,6 descartava linha legível do diário
SAME_RATIO = 0.95
# 7 boxes numa cena (caso relatado) precisam caber com folga; o cache evita repetir gasto.
MAX_TR_PER_MIN = 30
RETRY_S = 15.0
REGION_REFRESH_S = 5.0
MAX_BOXES = 20  # 0.8.9.1: tela densa (diário) passa de 12 boxes; cache + limite/min seguram o custo
TERMINAL = re.compile(r"[.!?…][\"'”’)]?$")
FORCE_REREAD_S = 20.0  # sem boxes, re-lê de tempos em tempos (a 1ª leitura pode ter pegado a tela errada)
MAX_CHANGING_S = 8.0  # cena animada nunca estabiliza: depois disso lê mesmo assim
# 0.8.9.2: mudança sustentada de cena limpa as boxes antigas enquanto espera a
# nova leitura (box do objetivo sobrava sobre o diálogo). O limiar evita flicker
# em animação normal: só limpa depois de ~2 ciclos mudando sem estabilizar.
STALE_CLEAR_MIN_S = 2.0
BOX_DEDUPE_IOU = 0.55  # boxes quase no mesmo lugar: fica uma só

# 0.8.6 — modos do painel: "manual" usa as regiões fixas salvas (legendas fixas,
# intervalo de cada região); "auto" adapta as boxes a cada tela com o tempo de
# captura escolhido pelo usuário. 0.8.9.1: o Automático lê SEMPRE a tela
# inteira — antes, com regiões salvas do Manual, ficava preso a elas quando a
# tela mudava (diário de missões sem nenhuma box). Gating por mudança + cache
# + limite/min seguram o consumo/tokens.
FULL_REGION: Dict[str, Any] = {"id": "auto-full", "name": "Tela inteira", "x": 0.0, "y": 0.0,
                               "w": 1.0, "h": 1.0, "lang": "english", "mode": "auto",
                               "interval": 1.5, "enabled": True}
DEFAULT_CAPTURE_TIME = 1.5


OCR_LANGUAGES = ("english", "latin", "ch", "korean", "eslav", "greek", "thai")
DEFAULT_OCR_LANGUAGE = "english"


def clean_panel_settings(raw: Any) -> Tuple[str, float, str]:
    """(modo, tempo de captura, idioma do jogo) válidos das configurações salvas."""
    raw = raw if isinstance(raw, dict) else {}
    mode = raw.get("mode") if raw.get("mode") in ("manual", "auto") else "auto"
    try:
        capture = float(raw.get("capture_time", DEFAULT_CAPTURE_TIME))
    except (TypeError, ValueError):
        capture = DEFAULT_CAPTURE_TIME
    lang = raw.get("ocr_language") if raw.get("ocr_language") in OCR_LANGUAGES else DEFAULT_OCR_LANGUAGE
    return mode, max(0.5, min(5.0, capture)), lang


def clean_mode_settings(raw: Any) -> Tuple[str, float]:
    mode, capture, _lang = clean_panel_settings(raw)
    return mode, capture


def _rect(ln: Dict[str, Any]) -> Optional[List[float]]:
    r = ln.get("rect") or []
    if len(r) != 4:
        return None
    try:
        x0, y0, x1, y1 = (float(v) for v in r)
    except (TypeError, ValueError):
        return None
    if x1 <= x0 or y1 <= y0:
        return None
    return [x0, y0, x1, y1]


def good_lines(lines: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Linhas confiáveis, com caixa e com palavras, em ordem de leitura."""
    out = []
    for ln in lines or []:
        txt = str(ln.get("text", "")).strip()
        if txt and float(ln.get("score", 0)) >= MIN_SCORE and has_words(txt) and _rect(ln):
            out.append({**ln, "text": txt, "rect": _rect(ln)})
    out.sort(key=lambda ln: (int(ln["rect"][1] * 50), ln["rect"][0]))
    return out


def norm_text(lines: List[Dict[str, Any]]) -> str:
    """Texto de UM bloco (linhas já agrupadas), em ordem de leitura.

    Não usar para juntar a região inteira: quem decide o que é um bloco é plan_boxes()."""
    items: List[Tuple[int, float, str]] = []
    for ln in lines or []:
        txt = str(ln.get("text", "")).strip()
        if not txt or float(ln.get("score", 0)) < MIN_SCORE:
            continue
        rect = ln.get("rect") or [0, 0, 0, 0]
        items.append((int(float(rect[1]) * 50), float(rect[0]), txt))
    items.sort()
    return " ".join(t for _, _, t in items)


def has_words(text: str) -> bool:
    return bool(WORD_RE.search(text or ""))


def same_text(a: str, b: str) -> bool:
    a, b = a.casefold(), b.casefold()
    return a == b or difflib.SequenceMatcher(None, a, b).ratio() >= SAME_RATIO


def tight_rect(rects: List[List[float]]) -> List[float]:
    """Retângulo [x, y, w, h] rente às escritas: só uma folga mínima para o fundo da box
    não cortar a letra (antes a folga vertical era 0,4x a altura da linha)."""
    x0, y0 = min(r[0] for r in rects), min(r[1] for r in rects)
    x1, y1 = max(r[2] for r in rects), max(r[3] for r in rects)
    pad_x = 0.004
    pad_y = min(0.006, 0.15 * (y1 - y0))
    x0, y0 = max(0.0, x0 - pad_x), max(0.0, y0 - pad_y)
    x1, y1 = min(1.0, x1 + pad_x), min(1.0, y1 + pad_y)
    return [round(x0, 4), round(y0, 4), round(x1 - x0, 4), round(y1 - y0, 4)]



# ---------------------------------------------------------------- calibração visual (0.8.10)
# Nenhum tom específico é regra: a assinatura do OCR só entra como distância
# relativa entre linhas vizinhas, junto de tamanho da letra, posição,
# alinhamento, espaçamento e pontuação.

def _style(ln: Dict[str, Any]) -> Dict[str, Any]:
    raw = ln.get("style")
    return raw if isinstance(raw, dict) else {}


def _num(raw: Any, default: float = 0.0) -> float:
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return default
    return value if math.isfinite(value) else default


def _glyph_h(ln: Dict[str, Any]) -> float:
    rect_h = max(0.001, ln["rect"][3] - ln["rect"][1])
    return max(0.001, min(rect_h, _num(_style(ln).get("glyph_h"), rect_h * 0.72) or rect_h * 0.72))


def _char_w(ln: Dict[str, Any]) -> float:
    rect_w = max(0.001, ln["rect"][2] - ln["rect"][0])
    fallback = rect_w / max(1, len(str(ln.get("text", "")).strip()))
    return max(0.0001, _num(_style(ln).get("char_w"), fallback) or fallback)


def _vec(style: Dict[str, Any], key: str) -> List[float]:
    raw = style.get(key)
    raw = raw if isinstance(raw, list) else []
    return [max(0.0, min(1.0, _num(raw[i] if i < len(raw) else 0.0))) for i in range(3)]


def _vec_dist(a: List[float], b: List[float]) -> float:
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b))) / math.sqrt(3.0)


def _style_incompatible(a: Dict[str, Any], b: Dict[str, Any]) -> bool:
    """Diferença visual clara o bastante para não serem o mesmo bloco.

    Tamanho da letra é sinal forte mesmo sem assinatura; os demais sinais só
    separam com confiança de amostragem, para ruído pequeno não quebrar um
    parágrafo. Tons entram apenas como distância relativa genérica.
    """
    ga, gb = _glyph_h(a), _glyph_h(b)
    size_ratio = max(ga, gb) / min(ga, gb)
    if size_ratio >= 1.30:
        return True
    sa, sb = _style(a), _style(b)
    if min(_num(sa.get("confidence")), _num(sb.get("confidence"))) < 0.35:
        return False
    tone_d = _vec_dist(_vec(sa, "tone"), _vec(sb, "tone"))
    ground_d = _vec_dist(_vec(sa, "ground"), _vec(sb, "ground"))
    outline_d = abs(_num(sa.get("outline")) - _num(sb.get("outline")))
    stroke_d = abs(_num(sa.get("stroke")) - _num(sb.get("stroke")))
    char_ratio = max(_char_w(a), _char_w(b)) / min(_char_w(a), _char_w(b))
    if tone_d >= 0.34 and ground_d <= 0.28:
        return True
    if outline_d >= 0.45 and (tone_d >= 0.18 or stroke_d >= 0.18):
        return True
    if stroke_d >= 0.38 and size_ratio >= 1.12:
        return True
    # Mudanças moderadas em vários sinais ao mesmo tempo também indicam outro
    # estilo/bloco; uma variação isolada pequena continua no mesmo parágrafo.
    score = (max(0.0, size_ratio - 1.0) * 1.6 + max(0.0, char_ratio - 1.0) * 0.45 +
             tone_d * 0.9 + outline_d * 0.55 + stroke_d * 0.55)
    return score >= 0.72


def _median(values: List[float], default: float) -> float:
    vals = sorted(v for v in values if v > 0)
    if not vals:
        return default
    mid = len(vals) // 2
    return vals[mid] if len(vals) % 2 else (vals[mid - 1] + vals[mid]) / 2.0


def _layout(members: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Medidas originais da box para calibrar a exibição nas duas camadas."""
    ordered = sorted(members, key=lambda ln: (ln["rect"][1], ln["rect"][0]))
    rows: List[Dict[str, Any]] = []
    for ln in ordered:
        y0, y1 = ln["rect"][1], ln["rect"][3]
        center = (y0 + y1) / 2.0
        if rows and abs(center - rows[-1]["center"]) <= 0.5 * max(y1 - y0, rows[-1]["y1"] - rows[-1]["y0"]):
            rows[-1]["y0"] = min(rows[-1]["y0"], y0)
            rows[-1]["y1"] = max(rows[-1]["y1"], y1)
            rows[-1]["center"] = (rows[-1]["y0"] + rows[-1]["y1"]) / 2.0
        else:
            rows.append({"y0": y0, "y1": y1, "center": center})
    gaps = [max(0.0, rows[i + 1]["y0"] - rows[i]["y1"]) for i in range(len(rows) - 1)]
    line_h = _median([ln["rect"][3] - ln["rect"][1] for ln in members], 0.03)
    return {
        "glyph_h": round(_median([_glyph_h(ln) for ln in members], line_h * 0.72), 5),
        "line_h": round(line_h, 5),
        "line_gap": round(_median(gaps, line_h * 0.25) if gaps else line_h * 0.25, 5),
        "char_w": round(_median([_char_w(ln) for ln in members], 0.01), 5),
        "lines": max(1, len(rows)),
    }


def _same_block(a: Dict[str, Any], b: Dict[str, Any]) -> bool:
    """True só se as duas linhas são claramente o mesmo bloco de legenda.

    Geometria continua necessária, mas não suficiente: tamanho da letra e
    assinatura visual genérica precisam ser compatíveis. Assim título maior
    ou de outro estilo não funde com o parágrafo colado nele, e itens de
    lista não viram parágrafo só por estarem alinhados.
    """
    if _style_incompatible(a, b):
        return False
    ax0, ay0, ax1, ay1 = a["rect"]
    bx0, by0, bx1, by1 = b["rect"]
    ha, hb = ay1 - ay0, by1 - by0
    hmin, hmax = min(ha, hb), max(ha, hb)
    vov = min(ay1, by1) - max(ay0, by0)
    hov = min(ax1, bx1) - max(ax0, bx0)
    hgap = max(ax0, bx0) - min(ax1, bx1)
    if vov >= 0.5 * hmin and hgap <= 1.2 * hmax:
        return True
    top, bottom = (a, b) if ay0 <= by0 else (b, a)
    vgap = bottom["rect"][1] - top["rect"][3]
    wmin = min(ax1 - ax0, bx1 - bx0)
    if 0 <= vgap <= 0.6 * hmin and hov >= 0.5 * wmin and not TERMINAL.search(top["text"]):
        return True
    # Parágrafo: linhas bem juntas e alinhadas são o mesmo bloco mesmo com
    # ponto final no meio. Rótulos curtos empilhados são lista, não parágrafo:
    # sem uma linha longa de continuação, não fundem por essa regra.
    long_line = max(len(top["text"]), len(bottom["text"])) > 48 or \
        max(len(top["text"].split()), len(bottom["text"].split())) > 8
    if long_line and 0 <= vgap <= 0.45 * hmin and abs(ax0 - bx0) <= 1.2 * hmax and hov > 0:
        return True
    return False

def _box_iou(a: List[float], b: List[float]) -> Tuple[float, float]:
    """(IoU, contenção da menor) de dois rects [x, y, w, h] em frações."""
    ax0, ay0, ax1, ay1 = a[0], a[1], a[0] + a[2], a[1] + a[3]
    bx0, by0, bx1, by1 = b[0], b[1], b[0] + b[2], b[1] + b[3]
    ix = max(0.0, min(ax1, bx1) - max(ax0, bx0))
    iy = max(0.0, min(ay1, by1) - max(ay0, by0))
    inter = ix * iy
    area_a, area_b = max(0.0, a[2] * a[3]), max(0.0, b[2] * b[3])
    union = area_a + area_b - inter
    iou = inter / union if union > 0 else 0.0
    contain = inter / min(area_a, area_b) if min(area_a, area_b) > 0 else 0.0
    return iou, contain


def dedupe_boxes(boxes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Remove boxes sobrepostas antes do teto (0.8.9.2): rects quase iguais
    (IoU alto) ou o mesmo texto contido em outra box viram uma só, ficando a
    de maior score (desempate: texto mais longo). Boxes distintas que só se
    encostam continuam separadas."""
    ranked = sorted(boxes, key=lambda b: (-float(b.get("_score", 0)),
                                          -len(str(b.get("original", "")))))
    kept: List[Dict[str, Any]] = []
    for b in ranked:
        dup = False
        for k in kept:
            iou, contain = _box_iou(b["rect"], k["rect"])
            same = " ".join(str(b.get("original", "")).casefold().split()) == \
                " ".join(str(k.get("original", "")).casefold().split())
            if iou >= BOX_DEDUPE_IOU or (same and (iou >= 0.2 or contain >= 0.6)):
                dup = True
                break
        if not dup:
            kept.append(b)
    kept.sort(key=lambda b: (int(b["rect"][1] * 50), b["rect"][0]))
    return kept


def plan_boxes(lines: List[Dict[str, Any]], prefix: str = "r") -> List[Dict[str, Any]]:
    """Decide as boxes de uma região: [{id, rect [x,y,w,h] rente ao texto, original}].

    Cada box é traduzida e exibida separadamente (mapeamento 1:1)."""
    good = good_lines(lines)
    # Mesma escrita lida duas vezes (quadrantes/bordas) não pode virar texto
    # duplicado dentro da box: fica a linha de maior score (0.8.9.2).
    deduped: List[Dict[str, Any]] = []
    for ln in sorted(good, key=lambda x: -float(x.get("score", 0))):
        r = [ln["rect"][0], ln["rect"][1],
             ln["rect"][2] - ln["rect"][0], ln["rect"][3] - ln["rect"][1]]
        if any(" ".join(ln["text"].casefold().split())
               == " ".join(k["text"].casefold().split())
               and _box_iou(r, [k["rect"][0], k["rect"][1],
                                k["rect"][2] - k["rect"][0],
                                k["rect"][3] - k["rect"][1]])[0] >= 0.35
               for k in deduped):
            continue
        deduped.append(ln)
    good = deduped
    # Sem fusão em cadeia: union-find transitivo juntaria A-B-C mesmo com A e
    # C incompatíveis. Uma linha só entra num grupo se combinar com algum
    # membro e não for visualmente incompatível com nenhum deles.
    grouped: List[List[Dict[str, Any]]] = []
    for ln in sorted(good, key=lambda x: (int(x["rect"][1] * 50), x["rect"][0])):
        for members in grouped:
            if any(_same_block(ln, member) for member in members) and \
                    not any(_style_incompatible(ln, member) for member in members):
                members.append(ln)
                break
        else:
            grouped.append([ln])
    boxes = []
    for members in grouped:
        members.sort(key=lambda ln: (int(ln["rect"][1] * 50), ln["rect"][0]))
        boxes.append({"rect": tight_rect([ln["rect"] for ln in members]),
                      "original": " ".join(ln["text"] for ln in members),
                      "layout": _layout(members),
                      "_score": max(float(ln.get("score", 0)) for ln in members)})
    boxes = dedupe_boxes(boxes)  # sobrepostas fora antes do teto de boxes
    return [{"id": f"{prefix}.{i}", "rect": b["rect"], "original": b["original"],
             "layout": b.get("layout") or {}}
            for i, b in enumerate(boxes[:MAX_BOXES])]


def to_screen_rects(lines: List[Dict[str, Any]], region: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Converte rects relativos ao recorte da região para frações da tela inteira.

    A captura por região devolve só o recorte, então o OCR mede as caixas dentro dele;
    sem esta conversão a box traduzida sairia no lugar errado (na 0.8.2 isso não
    aparecia porque a exibição usava o retângulo da região inteira)."""
    out = []
    for ln in lines or []:
        r = _rect(ln)
        if r:
            ln = {**ln, "rect": [region["x"] + r[0] * region["w"], region["y"] + r[1] * region["h"],
                                 region["x"] + r[2] * region["w"], region["y"] + r[3] * region["h"]]}
            style = _style(ln)
            if style:
                # A assinatura foi medida no recorte; altura/largura da letra
                # precisam acompanhar a conversão para frações da tela.
                style = dict(style)
                for key, factor in (("glyph_h", region["h"]), ("line_h", region["h"]),
                                    ("char_w", region["w"])):
                    if key in style:
                        style[key] = round(_num(style[key]) * float(factor), 5)
                ln["style"] = style
        out.append(ln)
    return out


class TranslationCache:
    """Frases já traduzidas (as mais recentes ficam). Pode ser salvo em disco para valer entre sessões."""

    def __init__(self, path: str = "", limit: int = 300) -> None:
        self.path, self.limit = path, limit
        self._d: "OrderedDict[str, str]" = OrderedDict()
        self._new = 0
        self._lock = threading.Lock()

    @staticmethod
    def key(text: str) -> str:
        return " ".join(text.casefold().split())

    def __len__(self) -> int:
        return len(self._d)

    def get(self, text: str) -> Optional[str]:
        with self._lock:
            k = self.key(text)
            if k in self._d:
                self._d.move_to_end(k)
                return self._d[k]
        return None

    def put(self, text: str, translation: str) -> None:
        with self._lock:
            self._d[self.key(text)] = translation
            self._d.move_to_end(self.key(text))
            while len(self._d) > self.limit:
                self._d.popitem(last=False)
            self._new += 1
        if self._new >= 20:
            self.save()

    def load(self) -> None:
        try:
            with open(self.path, encoding="utf-8") as fh:
                data = json.load(fh)
            for k, v in (data if isinstance(data, list) else [])[-self.limit:]:
                self._d[str(k)] = str(v)
        except (OSError, ValueError, TypeError):
            pass

    def save(self) -> None:
        if not self.path:
            return
        with self._lock:
            data = list(self._d.items())
            self._new = 0
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(data, fh, ensure_ascii=False)
            os.replace(tmp, self.path)
        except OSError:
            pass


def read_battery(root: str = "/sys/class/power_supply") -> Optional[Tuple[int, bool]]:
    """(porcentagem, carregando) da bateria do aparelho, ou None se não houver."""
    try:
        names = sorted(os.listdir(root))
    except OSError:
        return None
    for n in names:
        base = os.path.join(root, n)
        try:
            with open(os.path.join(base, "type"), encoding="utf-8") as fh:
                if fh.read().strip() != "Battery":
                    continue
            with open(os.path.join(base, "capacity"), encoding="utf-8") as fh:
                pct = int(fh.read().strip())
            with open(os.path.join(base, "status"), encoding="utf-8") as fh:
                status = fh.read().strip()
            return pct, status in ("Charging", "Full")
        except (OSError, ValueError):
            continue
    return None


class Deps:
    """Tudo o que o executor usa do mundo de fora (trocado nos testes)."""

    def __init__(self, capture: Callable[[List[float]], Dict[str, Any]],
                 scan: Callable[[str, str, str, Any], Dict[str, Any]],
                 read: Callable[[str, str, Any], Dict[str, Any]],
                 translate: Callable[[str], Dict[str, Any]],
                 regions: Callable[[str], List[Dict[str, Any]]],
                 battery: Callable[[], Optional[Tuple[int, bool]]] = read_battery,
                 emit: Callable[[str, Dict[str, Any]], None] = lambda n, p: None,
                 settings: Callable[[], Dict[str, Any]] = lambda: {}) -> None:
        self.capture, self.scan, self.read, self.translate = capture, scan, read, translate
        self.regions, self.battery, self.emit, self.settings = regions, battery, emit, settings


def _new_state() -> Dict[str, Any]:
    return {"state": "", "idle": 0, "next_at": 0.0, "last_text": "", "last_translation": "", "last_error": "",
            "last_items": [], "pending": [], "retry_at": 0.0, "force": False, "last_read_at": None,
            "changing_since": None, "stale_cleared": False,
            "fail_streak": 0, "ocr": 0, "translated": 0, "cached": 0,
            "no_text": 0, "same": 0, "errors": 0, "last_ms": 0}


def _new_totals() -> Dict[str, int]:
    return {"cycles": 0, "idle_cycles": 0, "ocr": 0, "translated": 0, "cached": 0, "no_text": 0, "same": 0,
            "rate_limited": 0, "errors": 0}


class AutoRunner:
    def __init__(self, deps: Deps, cache: TranslationCache, pause_pct: int = 15,
                 now: Callable[[], float] = time.monotonic, max_per_min: int = MAX_TR_PER_MIN) -> None:
        self.d, self.cache, self.pause_pct, self.now, self.max_per_min = deps, cache, pause_pct, now, max_per_min
        self.stop_ev = threading.Event()
        self.wait: Callable[[float], Any] = self.stop_ev.wait
        self._thread: Optional[threading.Thread] = None
        self._gen = 0  # geração do laço: thread velha destacada não emite mais (0.8.8)
        self._lock = threading.RLock()
        self._calls_lock = threading.Lock()
        self.key = "default"
        self.states: Dict[str, Dict[str, Any]] = {}
        self.tot = _new_totals()
        self.paused = ""
        self.error = ""
        self.started_at = 0.0
        self._calls: Deque[float] = deque()
        self._regs: List[Dict[str, Any]] = []
        self._regs_at = -1e9
        self._force_all = False
        self._force_done: set = set()
        self.suspended = False  # UI do plugin aberta (QAM/configuração): não captura nem lê
        self.transition = ""  # "" | "starting" | "stopping" (0.8.9.1: Ligando…/Desligando…)
        self._transition_lock = threading.Lock()

    # ------------------------------------------------------------ controle
    def begin_transition(self, name: str) -> bool:
        """Uma transição por vez (0.8.9.1): pedido repetido durante Ligando…/
        Desligando… é ignorado, não enfileirado — apertar 3x não alterna o estado."""
        with self._transition_lock:
            if self.transition:
                return False
            self.transition = name
            return True

    def end_transition(self, name: str = "") -> None:
        with self._transition_lock:
            if not name or self.transition == name:
                self.transition = ""

    @property
    def running(self) -> bool:
        return bool(self._thread and self._thread.is_alive())

    def start(self, key: str) -> bool:
        with self._lock:
            if self.running:
                return False
            self.key, self.states, self.tot = key, {}, _new_totals()
            self.paused, self.error, self._regs_at = "", "", -1e9
            self._force_all, self._force_done = True, set()  # 1ª leitura de cada região é forçada
            self.started_at = self.now()
            self._gen += 1
            self.stop_ev = threading.Event()  # evento novo: laço velho destacado segue parado
            self.wait = self.stop_ev.wait
            self._thread = threading.Thread(target=self._loop, args=(self._gen, self.stop_ev), daemon=True)
            self._thread.start()
            return True

    def stop(self, wait_s: float = 1.2) -> bool:
        """Para sem travar quem chamou (0.8.8: o join era de 8 s e o botão
        desligar parecia congelado). Se o ciclo estiver preso numa captura/OCR,
        a thread é destacada (daemon, geração velha não emite) e o estado já
        conta como parado; ela morre sozinha ao sair da chamada."""
        self.stop_ev.set()
        t = self._thread
        stopped = True
        if t and t.is_alive() and t is not threading.current_thread():
            t.join(max(0.0, wait_s))
            stopped = not t.is_alive()
        if stopped:
            self._thread = None
        else:
            self._gen += 1  # invalida emissões do laço preso
            self._thread = None
        try:
            self.cache.save()
        except Exception:  # noqa: BLE001
            pass
        return stopped

    def _emit(self, gen: int, name: str, payload: Dict[str, Any]) -> None:
        if gen < 0 or (gen == self._gen and not self.stop_ev.is_set()):
            self.d.emit(name, payload)

    def force_read(self) -> None:
        """Força a próxima leitura de todas as regiões (ao sair da configuração, ao salvar
        regiões): republica as boxes mesmo se a cena não mudou."""
        with self._lock:
            self._force_all, self._force_done = True, set()
            for st in self.states.values():
                st["force"] = True
                st["next_at"] = min(st["next_at"], self.now())

    def refresh_regions(self) -> None:
        """Regiões foram salvas: relê a lista já no próximo ciclo, sem esperar o refresh."""
        with self._lock:
            self._regs_at = -1e9

    def set_suspended(self, suspended: bool) -> None:
        """Pausa as checagens com a UI do plugin na frente (QAM aberto/configurando):
        capturar a tela de configurações só gastaria bateria e poderia traduzir a
        própria UI. Ao retomar, o main força uma leitura nova."""
        self.suspended = bool(suspended)

    def mode_settings(self) -> Tuple[str, float]:
        mode, capture, _lang = self.panel_settings()
        return mode, capture

    def panel_settings(self) -> Tuple[str, float, str]:
        try:
            return clean_panel_settings(self.d.settings())
        except Exception:  # noqa: BLE001 - ajuste ilegível não pode derrubar o ciclo
            return "auto", DEFAULT_CAPTURE_TIME, DEFAULT_OCR_LANGUAGE

    def _st(self, rid: str) -> Dict[str, Any]:
        return self.states.setdefault(rid, _new_state())

    def _auto_regions(self) -> List[Dict[str, Any]]:
        if self.now() - self._regs_at >= REGION_REFRESH_S:
            mode, capture, lang = self.panel_settings()
            if mode == "auto":
                # Automático (0.8.9.1): sempre a tela inteira, adaptando as
                # boxes a cada tela; regiões salvas são só do Manual. Tempo de
                # captura e idioma vêm do painel.
                regs = [{**FULL_REGION, "interval": capture, "lang": lang}]
            else:
                regs = [r for r in self.d.regions(self.key) if r.get("enabled")]
            # Manual: regiões fixas salvas, cada uma com seu intervalo e idioma
            # (o idioma do painel só entra nas regiões novas, criadas no guia/editor).
            self._regs = regs
            self._regs_at = self.now()
        return self._regs

    # ------------------------------------------------------------ laço
    def _loop(self, gen: int = 0, ev: Optional[threading.Event] = None) -> None:
        ev = ev or self.stop_ev
        while not ev.is_set():
            try:
                self.tick(gen, ev)
            except Exception as e:  # noqa: BLE001
                if gen == self._gen:
                    self.error = repr(e)[:200]
                    self.tot["errors"] += 1
                ev.wait(3)

    def tick(self, gen: int = -1, ev: Optional[threading.Event] = None) -> None:
        ev = ev or self.stop_ev
        if self.suspended:
            self.paused = "ui"
            ev.wait(0.5)
            return
        batt = self.d.battery()
        if batt and batt[0] <= self.pause_pct and not batt[1]:
            self.paused = "battery"
            ev.wait(5)
            return
        self.paused = ""
        regs = self._auto_regions()
        now = self.now()
        due = [r for r in regs if self._st(r["id"])["next_at"] <= now]
        if not due:
            soonest = min((self._st(r["id"])["next_at"] for r in regs), default=now + 2) - now
            ev.wait(max(0.2, min(soonest, 1.0)))
            return
        for r in due:
            if ev.is_set():
                return
            self.cycle(r, gen, ev)

    def cycle(self, r: Dict[str, Any], gen: int = -1,
              ev: Optional[threading.Event] = None) -> None:
        def stopped() -> bool:
            # Ciclo destacado por um desligar preso não pode recriar OCR,
            # traduzir nem publicar depois que a tradução foi desligada.
            return bool((ev is not None and ev.is_set()) or (gen >= 0 and gen != self._gen))

        if stopped():
            return
        st = self._st(r["id"])
        try:
            base = max(0.5, float(r.get("interval", 2)))
        except (TypeError, ValueError):
            base = 2.0
        self.tot["cycles"] += 1
        if st["pending"] and self.now() >= st["retry_at"]:
            self._translate_boxes(st, list(st["pending"]), r, merge_prev=True, gen=gen)
        crop = [r["x"], r["y"], r["w"], r["h"]]
        if stopped():
            return
        cap = self.d.capture(crop)
        if stopped():
            return
        if not cap.get("ok"):
            st["errors"] += 1
            self.tot["errors"] += 1
            st["last_error"] = str(cap.get("error", "gst_failed"))
            st["next_at"] = self.now() + self._fail_wait(st, base)
            return
        now = self.now()
        forced = bool(st["force"] or (self._force_all and r["id"] not in self._force_done))
        # Sem boxes há muito tempo: a leitura anterior pode ter pegado a tela errada
        # (QAM/configuração) e o "sem mudança" travaria o ciclo para sempre.
        stale_empty = (not st["last_items"] and st["last_read_at"] is not None
                       and now - st["last_read_at"] >= FORCE_REREAD_S)
        if forced or stale_empty:
            res = self._read_now(cap, r)
        else:
            res = self.d.scan(cap["file"], f"{self.key}:{r['id']}", r.get("lang", "english"), cap.get("crop"))
            if res.get("ok") and res.get("state") == "changing":
                if st["changing_since"] is None:
                    st["changing_since"] = now
                if now - st["changing_since"] >= MAX_CHANGING_S:
                    # Cena animada nunca estabiliza: lê mesmo assim, senão Leituras fica em 0.
                    if stopped():
                        return
                    res = self._read_now(cap, r)
                elif (st["last_items"] and not st.get("stale_cleared")
                        and now - st["changing_since"] >= max(STALE_CLEAR_MIN_S, 1.5 * base)):
                    # Mudança sustentada (0.8.9.2): a cena trocou e ainda não
                    # estabilizou para ler — limpa as boxes antigas em vez de
                    # deixá-las sobre a cena nova. Uma vez só por mudança, e
                    # só após ~2 ciclos, para não piscar em animação normal.
                    st["stale_cleared"] = True
                    st["last_items"] = []
                    self._emit(gen, "auto_clear", {"region": r["id"]})
            elif res.get("ok"):
                st["changing_since"] = None
        if stopped():
            return
        if not res.get("ok"):
            st["errors"] += 1
            self.tot["errors"] += 1
            st["last_error"] = str(res.get("error", "ocr_failed"))
            # Modelo do idioma não baixado / OCR não pronto: espera longa, sem
            # loop de captura nem download automático (o painel oferece baixar).
            wait = 30 if st["last_error"] in ("lang_missing", "not_ready") else self._fail_wait(st, base)
            st["next_at"] = self.now() + wait
            return
        st["fail_streak"] = 0
        if forced:
            st["force"] = False
            self._force_done.add(r["id"])
        self._force_done: set = set()
        state = res.get("state", "idle")
        st["state"], st["last_ms"] = state, int(res.get("ms", 0))
        if state == "changing":
            st["idle"] = 0
        elif state == "idle":
            st["idle"] += 1
            self.tot["idle_cycles"] += 1
        else:
            st["idle"] = 0
            st["changing_since"] = None
            self._lines(st, self._screen_lines(res.get("lines", []), cap, r), r, gen)
        mult = 1 if st["idle"] < 3 else (2 if st["idle"] < 6 else 4)
        st["next_at"] = self.now() + base * mult

    @staticmethod
    def _fail_wait(st: Dict[str, Any], base: float) -> float:
        """Circuit-breaker (0.8.8): falha repetida de captura/OCR espaça as
        tentativas 5→10→20→40→80→120 s em vez de martelar gst/OCR sem parar
        (caminho provável do congelamento do aparelho na 0.8.7)."""
        st["fail_streak"] = int(st.get("fail_streak", 0)) + 1
        return min(120.0, max(base, 5.0) * (2 ** min(5, st["fail_streak"] - 1)))

    def _read_now(self, cap: Dict[str, Any], r: Dict[str, Any]) -> Dict[str, Any]:
        """Leitura imediata (sem esperar a área estabilizar), no formato do scan."""
        res = self.d.read(cap["file"], r.get("lang", "english"), cap.get("crop"))
        if res.get("ok"):
            res = {**res, "state": "read"}
        return res

    @staticmethod
    def _screen_lines(lines: List[Dict[str, Any]], cap: Dict[str, Any], r: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Rects do OCR em frações da tela: se a foto foi só o recorte da região
        (rect_space='crop'), converte; se foi a tela inteira recortada no OCR, já estão certos."""
        if cap.get("rect_space") == "crop":
            return to_screen_rects(lines, r)
        return lines

    # ------------------------------------------------------------ texto -> tradução (por box)
    def _lines(self, st: Dict[str, Any], lines: List[Dict[str, Any]], r: Dict[str, Any], gen: int = -1) -> Dict[str, Any]:
        boxes = plan_boxes(lines, str(r["id"]))
        st["last_read_at"] = self.now()
        st["ocr"] += 1
        self.tot["ocr"] += 1
        if not boxes:  # sem palavras: nada vai para a tradução
            st["no_text"] += 1
            self.tot["no_text"] += 1
            st["state"], st["last_text"], st["last_translation"], st["last_items"], st["pending"] = \
                "no_text", "", "", [], []
            self._emit(gen, "auto_clear", {"region": r["id"]})
            return {"found": False, "items": []}
        prev = st["last_items"]
        if len(prev) == len(boxes) and all(same_text(b["original"], p["original"])
                                           for b, p in zip(boxes, prev)) and not st["pending"]:
            # Mesmas boxes (só ruído de OCR/posição): reaproveita as traduções, atualiza os rects.
            st["same"] += 1
            self.tot["same"] += 1
            items = [{**b, "text": p["text"], "cached": True} for b, p in zip(boxes, prev)]
            self._publish(st, items, r, gen)
            return {"found": True, "items": items, "same": True,
                    "text": st["last_text"], "translation": st["last_translation"]}
        return {"found": True, **self._translate_boxes(st, boxes, r, gen=gen)}

    def _translate_boxes(self, st: Dict[str, Any], boxes: List[Dict[str, Any]],
                         r: Dict[str, Any], merge_prev: bool = False, gen: int = -1) -> Dict[str, Any]:
        """Traduz cada box separadamente (cache e limite por box), em paralelo limitado,
        preservando a ordem e o mapeamento 1:1 original -> tradução."""
        results: List[Optional[Dict[str, Any]]] = [None] * len(boxes)
        todo = []
        for i, b in enumerate(boxes):
            cached = self.cache.get(b["original"])
            if cached is not None:
                results[i] = {**b, "text": cached, "cached": True}
                st["cached"] += 1
                self.tot["cached"] += 1
            else:
                todo.append(i)
        failed: List[Dict[str, Any]] = []
        error = ""
        if todo:
            def one(i: int) -> Tuple[int, Dict[str, Any]]:
                return i, self._translate_one(boxes[i]["original"])

            with ThreadPoolExecutor(max_workers=3) as pool:
                for i, res in pool.map(one, todo):
                    if res.get("ok"):
                        results[i] = {**boxes[i], "text": res["text"], "cached": False}
                        st["translated"] += 1
                        self.tot["translated"] += 1
                    else:
                        failed.append(boxes[i])
                        error = error or str(res.get("error", "unknown"))
        items = [x for x in results if x is not None]
        if failed:
            st["pending"], st["retry_at"], st["last_error"] = failed, self.now() + RETRY_S, error
            if error == "rate":
                self.tot["rate_limited"] += len(failed)
            else:
                st["errors"] += len(failed)
                self.tot["errors"] += len(failed)
        else:
            st["pending"], st["last_error"] = [], ""
        if items:
            # Boxes que falharam mantêm a tradução anterior na tela (se houver) até o retry.
            prev = {p["original"].casefold(): p for p in st["last_items"]}
            shown = list(items)
            for b in failed:
                old = prev.get(b["original"].casefold())
                if old:
                    shown.append({**b, "text": old["text"], "cached": True})
            if merge_prev:  # retry de boxes pendentes: as outras boxes continuam na tela
                cur = {b["original"].casefold() for b in boxes}
                shown += [p for p in st["last_items"] if p["original"].casefold() not in cur]
            shown.sort(key=lambda b: (int(b["rect"][1] * 50), b["rect"][0]))
            self._publish(st, shown, r, gen)
        return {"ok": not failed, "error": error, "items": items,
                "text": st["last_text"], "translation": st["last_translation"]}

    def _translate_one(self, text: str) -> Dict[str, Any]:
        with self._calls_lock:
            t = self.now()
            while self._calls and t - self._calls[0] > 60:
                self._calls.popleft()
            if len(self._calls) >= self.max_per_min:
                return {"ok": False, "error": "rate"}
            self._calls.append(t)
        res = self.d.translate(text)
        if not res.get("ok"):
            return {"ok": False, "error": str(res.get("error", "unknown"))}
        tr = str(res.get("text", ""))
        self.cache.put(text, tr)
        return {"ok": True, "text": tr}

    def _publish(self, st: Dict[str, Any], items: List[Dict[str, Any]], r: Dict[str, Any], gen: int = -1) -> None:
        st["last_items"] = items
        st["stale_cleared"] = False  # boxes novas na tela: próxima mudança pode limpar de novo
        # Compatibilidade com a UI/estado antigos: uma box por linha, nunca unidas por espaço.
        st["last_text"] = "\n".join(i["original"] for i in items)
        st["last_translation"] = "\n".join(i["text"] for i in items)
        self._emit(gen, "auto_translation", {"region": r["id"], "items": items,
                                             "text": st["last_text"], "translation": st["last_translation"]})

    def once(self, key: str, r: Dict[str, Any]) -> Dict[str, Any]:
        """Leitura imediata de uma região (diagnóstico/teste): foto do recorte, OCR e,
        só se achar palavras, tradução box a box."""
        t0 = self.now()
        self.key = key
        st = self._st(r["id"])
        cap = self.d.capture([r["x"], r["y"], r["w"], r["h"]])
        if not cap.get("ok"):
            return {"ok": False, "error": str(cap.get("error", "gst_failed")), "detail": cap.get("detail", "")}
        res = self.d.read(cap["file"], r.get("lang", "english"), cap.get("crop"))
        if not res.get("ok"):
            return {"ok": False, "error": res.get("error", "ocr_failed"), "detail": res.get("detail", "")}
        st["last_items"], st["pending"] = [], []  # leitura pedida de propósito: traduz mesmo se igual
        out = self._lines(st, self._screen_lines(res.get("lines", []), cap, r), r)
        return {"ok": True, "ms": int((self.now() - t0) * 1000), **out}

    # ------------------------------------------------------------ estado
    def status(self) -> Dict[str, Any]:
        now = self.now()
        regs = []
        for rid, st in list(self.states.items()):
            regs.append({"id": rid, "state": st["state"], "idle": st["idle"],
                         "next_in": max(0.0, round(st["next_at"] - now, 1)) if self.running else 0.0,
                         "last_text": st["last_text"], "last_translation": st["last_translation"],
                         "items": st["last_items"],
                         "last_error": st["last_error"], "pending": bool(st["pending"]), "ocr": st["ocr"],
                         "translated": st["translated"], "cached": st["cached"], "no_text": st["no_text"],
                         "last_ms": st["last_ms"]})
        batt = self.d.battery()
        mode, capture, lang = self.panel_settings()
        return {"running": self.running, "transition": self.transition, "paused": self.paused,
                "key": self.key, "error": self.error,
                "mode": mode, "capture_time": capture, "ocr_language": lang, "suspended": self.suspended,
                "totals": dict(self.tot), "regions": regs, "cache": len(self.cache),
                "uptime": int(now - self.started_at) if self.running else 0,
                "battery": {"pct": batt[0], "charging": batt[1]} if batt else None}
