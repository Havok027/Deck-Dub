"""Processo do leitor de texto que fica ligado: evita carregar o modelo a cada leitura.

Fala com o ocr_worker.py (comando `serve`): um JSON por linha na entrada, respostas com a marca
@@RESULT@@ na saída. Se o processo morrer ou travar, ele é encerrado e recriado no próximo pedido.
Também se encerra sozinho depois de um tempo sem receber pedidos."""
import json
import os
import signal
import subprocess
import threading
import time
from typing import Any, Callable, Dict, List, Optional

MARK = "@@RESULT@@"


class WorkerProcess:
    def __init__(self, cmd: List[str], env: Optional[Dict[str, str]] = None, idle_s: float = 300.0,
                 popen: Callable[..., Any] = subprocess.Popen, now: Callable[[], float] = time.monotonic) -> None:
        self.cmd, self.env, self.idle_s, self._popen, self._now = cmd, env, idle_s, popen, now
        self._lock = threading.Lock()
        self._proc: Any = None
        self._waiting: Dict[int, Dict[str, Any]] = {}
        self._next = 1
        self.last_used = now()
        self.starts = 0
        self.tail: List[str] = []
        self._fails = 0
        self._cooldown_until = 0.0

    def alive(self) -> bool:
        return self._proc is not None and self._proc.poll() is None

    def _start(self) -> None:
        self._proc = self._popen(self.cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 env=self.env, text=True, errors="replace", bufsize=1,
                                 start_new_session=True)
        self.starts += 1
        threading.Thread(target=self._reader, args=(self._proc,), daemon=True).start()

    def _reader(self, proc: Any) -> None:
        for line in proc.stdout or []:
            line = line.rstrip()
            if line.startswith(MARK):
                try:
                    res = json.loads(line[len(MARK):])
                except ValueError:
                    continue
                slot = self._waiting.get(res.get("id"))
                if slot is not None:
                    slot["res"] = res
                    slot["ev"].set()
            elif line:
                self.tail = (self.tail + [line[:200]])[-20:]
        for slot in list(self._waiting.values()):  # processo terminou: acorda só quem esperava por ele
            if slot.get("proc") is proc:
                slot["ev"].set()

    def _note_fail(self) -> None:
        """Circuit-breaker: worker que morre/trava repetido não é recriado em
        loop (carregar modelo a cada ciclo satura CPU/memória)."""
        self._fails += 1
        if self._fails >= 3:
            self._cooldown_until = self._now() + min(120.0, 15.0 * (2 ** min(3, self._fails - 3)))

    def request(self, req: Dict[str, Any], timeout: float = 60.0) -> Dict[str, Any]:
        with self._lock:
            if self._now() < self._cooldown_until:
                wait = int(self._cooldown_until - self._now()) + 1
                return {"ok": False, "error": "ocr_failed",
                        "detail": f"leitor pausado após falhas repetidas; nova tentativa em {wait} s"}
            if not self.alive():
                try:
                    self._start()
                except OSError as e:
                    self._note_fail()
                    return {"ok": False, "error": "ocr_failed", "detail": str(e)[:300]}
            rid = self._next
            self._next += 1
            proc = self._proc
            slot: Dict[str, Any] = {"ev": threading.Event(), "res": None, "proc": proc}
            self._waiting[rid] = slot
            try:
                proc.stdin.write(json.dumps({**req, "id": rid}, ensure_ascii=False) + "\n")
                proc.stdin.flush()
            except (OSError, ValueError) as e:
                self._waiting.pop(rid, None)
                self._note_fail()
                self._kill()
                return {"ok": False, "error": "ocr_failed", "detail": f"processo caiu: {e}"[:300]}
            got = slot["ev"].wait(timeout)
            self._waiting.pop(rid, None)
            self.last_used = self._now()
            if not got:
                self._note_fail()
                self._kill()
                return {"ok": False, "error": "timeout", "detail": f"o leitor demorou mais de {int(timeout)} s"}
            res = slot["res"]
            if res is None:
                self._note_fail()
                self._kill()
                return {"ok": False, "error": "ocr_failed", "detail": " | ".join(self.tail[-3:])[:300]}
            res.pop("id", None)
            if not res.get("ok"):
                return {"ok": False, "error": "ocr_failed", "detail": str(res.get("error", ""))[:300]}
            self._fails = 0
            self._cooldown_until = 0.0
            return res

    def _kill(self) -> None:
        proc, self._proc = self._proc, None
        if proc is not None:
            # Grupo inteiro: filho do worker não fica órfão segurando CPU (0.8.8).
            for sig in (signal.SIGTERM, signal.SIGKILL):
                try:
                    os.killpg(proc.pid, sig)
                except (ProcessLookupError, PermissionError, OSError, AttributeError):
                    try:
                        proc.kill()
                    except OSError:
                        pass
                    break
                try:
                    proc.wait(timeout=0.6)
                    break
                except Exception:  # noqa: BLE001
                    continue

    def close(self) -> None:
        # Sem pegar o lock: um request travado segura o lock por até 45 s e o
        # unload não pode ficar preso nele. Matar o processo acorda quem espera.
        self._kill()

    def idle_check(self) -> bool:
        """Encerra o processo se ficou parado além do limite. Devolve True se encerrou."""
        if self.alive() and self._now() - self.last_used > self.idle_s and self._lock.acquire(blocking=False):
            try:
                self._kill()
                return True
            finally:
                self._lock.release()
        return False
