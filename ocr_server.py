"""Processo do leitor de texto que fica ligado: evita carregar o modelo a cada leitura.

Fala com o ocr_worker.py (comando `serve`): um JSON por linha na entrada, respostas com a marca
@@RESULT@@ na saída. Se o processo morrer ou travar, ele é encerrado e recriado no próximo pedido.
Também se encerra sozinho depois de um tempo sem receber pedidos. O fechamento explícito
(desligar a tradução/sair do jogo) mata o grupo inteiro, acorda quem esperava sem contar como
falha e impede que um pedido iniciado antes do fechamento recrie o processo depois dele."""
import json
import os
import signal
import subprocess
import threading
import time
from typing import Any, Callable, Dict, List, Optional

MARK = "@@RESULT@@"


def kill_process_group(proc: Any, term_wait_s: float = 0.6, kill_wait_s: float = 0.6) -> None:
    """Encerra o processo e os filhos do grupo, com prazo curto e sem propagar erro.

    Os workers são iniciados com ``start_new_session=True``; portanto o PID do
    processo principal também é o ID do grupo. SIGTERM dá chance de saída limpa
    e SIGKILL garante que nenhum filho continue consumindo CPU/memória.
    """
    if proc is None:
        return
    for sig, wait_s in ((signal.SIGTERM, term_wait_s), (signal.SIGKILL, kill_wait_s)):
        try:
            if proc.poll() is not None:
                break
        except Exception:  # noqa: BLE001 - fake/processo já encerrado
            break
        try:
            os.killpg(proc.pid, sig)
        except (ProcessLookupError, PermissionError, OSError, AttributeError):
            try:
                proc.kill()
            except Exception:  # noqa: BLE001
                pass
        try:
            proc.wait(timeout=max(0.0, wait_s))
            break
        except Exception:  # noqa: BLE001 - prazo vencido: tenta o próximo sinal
            continue
    # Só fecha a entrada: fechar stdout aqui pode derrubar a thread leitora
    # que ainda está drenando o pipe do processo encerrado.
    for stream in (getattr(proc, "stdin", None),):
        try:
            if stream is not None:
                stream.close()
        except Exception:  # noqa: BLE001
            pass


class WorkerProcess:
    def __init__(self, cmd: List[str], env: Optional[Dict[str, str]] = None, idle_s: float = 300.0,
                 popen: Callable[..., Any] = subprocess.Popen, now: Callable[[], float] = time.monotonic) -> None:
        self.cmd, self.env, self.idle_s, self._popen, self._now = cmd, env, idle_s, popen, now
        self._lock = threading.Lock()          # serializa pedidos
        self._state_lock = threading.Lock()    # protege _proc/_epoch sem esperar um pedido travado
        self._proc: Any = None
        self._epoch = 0
        self._waiting: Dict[int, Dict[str, Any]] = {}
        self._next = 1
        self.last_used = now()
        self.starts = 0
        self.tail: List[str] = []
        self._fails = 0
        self._cooldown_until = 0.0

    def epoch(self) -> int:
        with self._state_lock:
            return self._epoch

    def alive(self) -> bool:
        with self._state_lock:
            proc = self._proc
        return proc is not None and proc.poll() is None

    def _start(self, epoch: int) -> bool:
        proc = self._popen(self.cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           env=self.env, text=True, errors="replace", bufsize=1,
                           start_new_session=True)
        with self._state_lock:
            if epoch != self._epoch:
                accepted = False
            else:
                self._proc = proc
                self.starts += 1
                accepted = True
        if not accepted:
            # Fecharam enquanto o processo subia: ele não pode ficar vivo.
            kill_process_group(proc)
            return False
        threading.Thread(target=self._reader, args=(proc,), daemon=True).start()
        return True

    def _reader(self, proc: Any) -> None:
        try:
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
        except (OSError, ValueError):
            pass
        finally:
            try:
                if proc.stdout is not None:
                    proc.stdout.close()
            except Exception:  # noqa: BLE001
                pass
            for slot in list(self._waiting.values()):  # processo terminou: acorda só quem esperava por ele
                if slot.get("proc") is proc:
                    slot["ev"].set()

    def _note_fail(self) -> None:
        """Circuit-breaker: worker que morre/trava repetido não é recriado em
        loop (carregar modelo a cada ciclo satura CPU/memória)."""
        self._fails += 1
        if self._fails >= 3:
            self._cooldown_until = self._now() + min(120.0, 15.0 * (2 ** min(3, self._fails - 3)))

    @staticmethod
    def _stopped() -> Dict[str, Any]:
        return {"ok": False, "error": "ocr_stopped",
                "detail": "leitor encerrado ao desligar a tradução ou sair do jogo"}

    def _was_intentional(self, proc: Any, epoch: int) -> bool:
        # A época basta e evita confundir um processo novo que reutilize o
        # id() de um processo encerrado.
        return epoch != self.epoch()

    def request(self, req: Dict[str, Any], timeout: float = 60.0,
                epoch: Optional[int] = None) -> Dict[str, Any]:
        # Capturar a época antes do lock é essencial: um pedido que ficou na
        # fila enquanto o OCR era fechado não pode recriá-lo ao acordar.
        request_epoch = self.epoch() if epoch is None else int(epoch)
        with self._lock:
            if request_epoch != self.epoch():
                return self._stopped()
            if self._now() < self._cooldown_until:
                wait = int(self._cooldown_until - self._now()) + 1
                return {"ok": False, "error": "ocr_failed",
                        "detail": f"leitor pausado após falhas repetidas; nova tentativa em {wait} s"}
            if not self.alive():
                try:
                    if not self._start(request_epoch):
                        return self._stopped()
                except OSError as e:
                    if request_epoch != self.epoch():
                        return self._stopped()
                    self._note_fail()
                    return {"ok": False, "error": "ocr_failed", "detail": str(e)[:300]}
            with self._state_lock:
                proc = self._proc
            if proc is None or request_epoch != self.epoch():
                return self._stopped()
            rid = self._next
            self._next += 1
            slot: Dict[str, Any] = {"ev": threading.Event(), "res": None, "proc": proc}
            self._waiting[rid] = slot
            try:
                proc.stdin.write(json.dumps({**req, "id": rid}, ensure_ascii=False) + "\n")
                proc.stdin.flush()
            except (OSError, ValueError) as e:
                self._waiting.pop(rid, None)
                if self._was_intentional(proc, request_epoch):
                    return self._stopped()
                self._note_fail()
                self._kill(proc)
                return {"ok": False, "error": "ocr_failed", "detail": f"processo caiu: {e}"[:300]}
            got = slot["ev"].wait(timeout)
            self._waiting.pop(rid, None)
            self.last_used = self._now()
            if self._was_intentional(proc, request_epoch):
                # Desligar/sair do jogo não é falha do OCR e não alimenta o
                # circuit-breaker; religar depois sobe um processo limpo.
                return self._stopped()
            if not got:
                self._note_fail()
                self._kill(proc)
                return {"ok": False, "error": "timeout", "detail": f"o leitor demorou mais de {int(timeout)} s"}
            res = slot["res"]
            if res is None:
                self._note_fail()
                self._kill(proc)
                return {"ok": False, "error": "ocr_failed", "detail": " | ".join(self.tail[-3:])[:300]}
            res.pop("id", None)
            if not res.get("ok"):
                return {"ok": False, "error": "ocr_failed", "detail": str(res.get("error", ""))[:300]}
            self._fails = 0
            self._cooldown_until = 0.0
            return res

    def _detach(self, proc: Any = None, intentional: bool = False) -> Any:
        with self._state_lock:
            current = self._proc
            if current is None or (proc is not None and current is not proc):
                return None
            self._proc = None
            return current

    def _kill(self, proc: Any = None, intentional: bool = False) -> None:
        detached = self._detach(proc, intentional=intentional)
        if detached is not None:
            kill_process_group(detached)

    def close(self) -> None:
        """Fecha já, sem pegar o lock dos pedidos.

        Um pedido travado segura ``_lock`` por até 45 s; matar o grupo acorda
        quem espera. Incrementar a época também invalida pedidos ainda na fila
        e processos que estejam subindo neste instante. Idempotente e o objeto
        pode ser reutilizado por um pedido novo iniciado depois do fechamento.
        """
        with self._state_lock:
            self._epoch += 1
            proc, self._proc = self._proc, None
        if proc is not None:
            kill_process_group(proc)

    def idle_check(self) -> bool:
        """Encerra o processo se ficou parado além do limite. Devolve True se encerrou."""
        if self.alive() and self._now() - self.last_used > self.idle_s and self._lock.acquire(blocking=False):
            try:
                self._kill(intentional=True)
                return True
            finally:
                self._lock.release()
        return False
