"""Hat: cümle → komutlar → güvenlik kapısı → yürütücü."""
from __future__ import annotations

import asyncio
from collections import deque
import re
from dataclasses import dataclass, field
from typing import Awaitable, Callable, Literal

from .executors.controls import choices
from .parts import Progress, banned, bans, split_parts
from .duzelt import Learned, fix_heard, parse_correction, parse_teach
from .context import CLOSE, REOPEN, REPEAT, ContextMemory, resolve as resolve_context
from .understanding import misread
from .recovery import BLOCKING, MESSAGES as RECOVERY_MESSAGES, classify, recovery_for, security_dialog_open
from .verify import expectation, met
from .summary import GENERIC as GENERIC_MESSAGES, summarize
from .trace import is_loop
from .commands import Command, format_command, parse_line
from .executors import StepResult
from .providers import AllProvidersFailed, ProviderError
from .router import opens_then_reads, is_noise, is_read_only, is_stop_word, only_dictated_reads
from .safety import Decision, check, secret_reason, is_risky_name
from .workflows import parse_workflow_command
from . import research as rs
from .textnorm import normalize, tr_lower
from .vision import ScreenCapture

Confirm = Callable[[str], Awaitable[bool]]
NO_MODEL_MSG = "Model şu an yok, yalnızca basit komutlar çalışır"
MAX_ROUNDS = 8
MAX_ROUNDS_COMPLEX = 12
_LOOK_FIRST = re.compile(r"(?<!tam )\bekran(?:ım|ı|a|da|dan|ımı|ıma|ımda|ımdan|daki|ımdaki)\b(?!\s+(?:biraz\s+)?(?:kaydır|aşağı|yukarı|kapat|böl|paylaş|kilitle|yansıt|büyüt|küçült))")
CHOICE_SECONDS = 30.0
_CHOICE_WORDS = {w: i for i, ws in enumerate((("bir", "birinci", "birincisi", "ilki", "1"), ("iki", "ikinci", "ikincisi", "2"),
                                              ("üç", "üçüncü", "üçüncüsü", "3"), ("dört", "dördüncü", "dördüncüsü", "4"),
                                              ("beş", "beşinci", "beşincisi", "5"))) for w in ws}
_FOLLOW = re.compile(r"\b(?:bir de|birde|bi de|orada|orda|oradan|ordan|oraya|onu|onun|onları|bunu|şunu|aynısını|aynı şeyi|öbürü\w*|öteki\w*|diğeri\w*|bir daha|tekrar|yine)\b")
REPEAT_PHRASES = CLOSE | REOPEN | REPEAT
MAX_RECOVERIES = 3     # bir istekte toplam yerel kurtarma sınırı (adım sınırını yemesin)
_CONNECTORS = {"sonra", "ardından", "ardindan", "ve", "sonrasında", "ayrıca", "ondan", "bitince"}


def _deeds(steps) -> int:
    return sum(r.ok and c.verb not in OBSERVE_VERBS for c, r in steps)


def rounds_for(text: str) -> int:
    """Basit işte hız (8 tur); uzun/çok adımlı işte daha çok tur (en çok 12, sabit üst sınır)."""
    toks = normalize(text).split()
    return MAX_ROUNDS_COMPLEX if len(toks) >= 12 or sum(t in _CONNECTORS for t in toks) >= 2 else MAX_ROUNDS

MAX_STEPS = 20
OBSERVE_VERBS = frozenset({"list_controls", "read", "wait", "selection", "look"})
FORMAT_VERBS = frozenset({"volume", "tab", "zoom", "yt", "nav", "media", "wheel"})      # ret nedeni yalnızca biçim olabilen fiiller
MAX_CALLS = 10      # istek başına plan + kontrol + görsel çağrısı (ücretsiz dakika sınırı)
MAX_TIMERS = 10
MAX_LOOK_STEPS = 8
MAX_RETRIES = 2
# Bunları yinelemek yinelenen gönderime veya veri değişikliğine yol açabilir.
NO_REPLAY = {"type", "type_native", "notepad_write", "uia", "key", "drag", "spotify", "close_tab", "launch"}
_ACTIONS = {"click": "tıklama", "click_name": "düğmeye basma", "click_at": "tıklama",
            "scroll": "sayfayı kaydırma", "wheel": "kaydırma", "key": "tuş gönderme",
            "type_native": "yazma", "type": "yazma", "open": "sayfayı açma",
            "search": "arama", "spotify": "Spotify işlemi", "look": "ekranı okuma", "submit_search": "aramayı başlatma",
            "notepad_write": "Not Defteri’ne yazma", "uia": "uygulama kısayolu",
            "click_nth": "sonucu açma", "clipboard_set": "panoya kopyalama",
            "clipboard_paste": "yapıştırma", "drag": "sürükleme", "hold": "tuşu basılı tutma",
            "window_close": "pencereyi kapatma", "window_move": "pencereyi taşıma",
            "window_resize": "pencere boyutlandırma", "launch": "uygulamayı açma"}


def action_name(cmd: Command) -> str:
    return _ACTIONS.get(cmd.verb, "işlem")


def explain(cmd: Command, detail: str, uncertain: bool = False) -> str:
    """Ham kitaplık hatası, URL, pano içeriği veya dikte metnini ekrana taşıma."""
    if cmd.verb == "spotify":
        if "403" in detail:
            return "Spotify erişimi reddetti (403). Uygulama iznini kontrol edin."
        if "SPOTIFY_CLIENT_ID" in detail:
            return "Spotify için SPOTIFY_CLIENT_ID ayarlanmamış."
    for marker, hint in (
        ("Chrome'a bağlan", "Chrome bağlantısı kurulamadı."),
        ("bulunamadı", "Hedef bulunamadı."),
        ("ekran dış", "Hedef ekran dışında."),
        ("parola", "Yazma alanı güvenli değil."),
        ("odağı", "Not Defteri için odak doğrulanamadı."),
        ("değişti", "İşlem sırasında hedef değişti."),
        ("sistemde yok", "Masaüstü denetimi kullanılamıyor."),
    ):
        if marker in detail:
            return f"Adım başarısız. {hint}"
    if uncertain:
        return f"{action_name(cmd).capitalize()} sonucu belirsiz. Otomatik tekrar yapılmadı."
    return f"Adım başarısız. Denenen işlem: {action_name(cmd)}."


async def inspect_target(pre, cmd):
    try:
        return await pre(cmd)
    except Exception:
        return Decision("deny", "hedef denetlenemedi")


def _human(secs: int) -> str:
    if secs % 3600 == 0:
        return f"{secs // 3600} saat"
    if secs % 60 == 0:
        return f"{secs // 60} dakika"
    return f"{secs} saniye"


@dataclass
class RunReport:
    steps: list[tuple[Command, StepResult]] = field(default_factory=list)
    source: Literal["router", "planner", "none"] = "none"
    stopped: bool = False
    message: str = ""
    status: Literal["ok", "failed", "stopped", "denied", "declined", "noop", "busy"] = "noop"


class Pipeline:
    def __init__(self, router, planner, dispatcher, watcher, on_event: Callable[[str, str], None] | None = None,
                 vision=None, screenshot_fn=None, sleep=asyncio.sleep, workflows=None, notes=None, projects=None, relay_fn=None, researcher=None, trace=None, profiles=None, learned=None):
        self.router, self.planner, self.dispatcher, self.watcher = router, planner, dispatcher, watcher
        self.vision, self.screenshot_fn = vision, screenshot_fn
        self._on_event = on_event
        self._stop = asyncio.Event()
        self._active: asyncio.Task | None = None
        self._sleep, self.workflows, self.notes = sleep, workflows, notes
        self.projects, self.relay_fn, self.researcher = projects, relay_fn, researcher
        self.trace = trace
        self.profiles = profiles
        self.ctx = ContextMemory()
        self.learned = learned if learned is not None else Learned(None)
        self.recent: deque[tuple[str, str, str, str]] = deque(maxlen=3)     # yalnızca RAM
        self._corrected: tuple[str, str] | None = None
        self._choice: tuple[str, list[str], float] | None = None
        self._choice_seen = ("", None)
        self._open_and_read = self._page_read = self._listed = False
        self._bans: frozenset[str] = frozenset()
        self._progress = Progress([])
        self._calls = 0
        self.timers: dict[int, asyncio.Task] = {}
        self._timer_seq = 0
        self._in_workflow = False

    def cancel_timers(self) -> None:
        for t in self.timers.values():
            t.cancel()
        self.timers.clear()

    def stop(self) -> None:
        self.cancel_timers()
        self._stop.set()
        if self._active is not None and self._active is not asyncio.current_task():
            self._active.cancel()

    async def cancel_and_wait(self) -> None:
        task = self._active
        self.stop()
        if task and task is not asyncio.current_task():
            await asyncio.gather(task, return_exceptions=True)

    async def _watch_corner(self, native) -> None:
        while not self._stop.is_set():
            await asyncio.sleep(.05)
            try:
                if not native.at_corner():
                    continue
            except Exception:
                pass  # Acil durdurma algılanamıyorsa güvenli tarafta kal.
            self.stop()
            return

    def _emit(self, state: str, text: str = "") -> None:
        if self._on_event:
            self._on_event(state, text)

    async def handle_text(self, text: str, confirm: Confirm, *, read_only: bool = False) -> RunReport:
        if is_stop_word(text):
            self.stop()
            self._emit("idle", "Durduruldu")
            return RunReport(source="none", stopped=True, message="Durduruldu", status="stopped")
        if is_noise(text):
            return RunReport()
        reason = secret_reason(text)
        if reason:
            self._emit("idle", reason)
            return RunReport(message=reason, status="denied")
        said = text
        if self._active is None and not read_only and not self._in_workflow:
            answer = self._teaching(text)
            if answer:
                self._emit("idle", answer)
                return RunReport(message=answer, status="ok")
            text = self._interpret(text)
            if is_stop_word(text):                 # "hayır durdur hepsini": zamanlayıcılar dahil gerçekten durdur
                self.stop()
                self._emit("idle", "Durduruldu")
                return RunReport(source="none", stopped=True, message="Durduruldu", status="stopped")
            reason = secret_reason(text)
            if reason:
                self._emit("idle", reason)
                return RunReport(message=reason, status="denied")
        if self._active is not None:
            return RunReport(message="Bir işlem sürüyor. Önce dur diyebilirsiniz.", status="busy")
        self._stop.clear()
        self._task = text
        steps: list[tuple[Command, StepResult]] = []
        notes: list[str] = []
        native = getattr(self.dispatcher, "native", None)
        guard = None
        if hasattr(native, "at_corner"):
            try:
                corner = native.at_corner()
            except Exception:
                self._emit("idle", "Ekran köşesi denetlenemedi. Durduruldu.")
                return RunReport(stopped=True, message="Ekran köşesi denetlenemedi. Durduruldu.", status="stopped")
            if corner:
                self._emit("idle", "Durduruldu")
                return RunReport(stopped=True, message="Durduruldu", status="stopped")
            guard = asyncio.create_task(self._watch_corner(native))
        self._active = asyncio.create_task(self._execute(text, confirm, steps, notes, read_only))
        try:
            source, outcome = await self._active
        except asyncio.CancelledError:
            if not self._stop.is_set():
                raise
            source, outcome = "none", "stopped"
        finally:
            self._active = None
            if guard:
                guard.cancel()
                await asyncio.gather(guard, return_exceptions=True)
        if outcome == "noise":
            return RunReport()
        stopped = self._stop.is_set() or outcome == "stopped"
        if stopped:
            message = "Durduruldu"
        elif notes:
            message = " ".join(notes)
        elif steps and steps[-1][0].verb == "spotify" and steps[-1][0].arg.startswith("merge") and steps[-1][1].ok:
            message = steps[-1][1].detail or "Özel playlist oluşturuldu."
        else:
            message = "Tamam" if outcome in ("ok", "done") else "Başarısız"
        if stopped:
            status = "stopped"
        elif outcome in ("ok", "done"):
            status = "ok"
        elif outcome in ("denied", "declined"):
            status = outcome
        else:
            status = "failed"
        if not read_only and not self._in_workflow:
            self.recent.append((said, text, " ".join(dict.fromkeys(c.verb for c, _ in steps))[:60], status))
        if status == "failed":
            self._forget_plan(text)
        if status == "ok" and steps and normalize(text) not in REPEAT_PHRASES:
            self.ctx.set_last_turn([c for c, _ in steps])
        if message in GENERIC_MESSAGES and status in ("ok", "failed"):
            message = summarize(status, message, steps, action_name)   # açıklayıcı not varsa onu bozma
        self._emit("idle", message)
        return RunReport(steps, source, stopped, message, status)

    def _teaching(self, text: str) -> str:
        """"X deyince Y yap", "bunu öğren", "X sözünü unut". Cevap metni ya da ''."""
        t = parse_teach(text)
        if t is None:
            return ""
        kind, said, means = t
        if kind == "list":
            return self.learned.listing()
        if kind == "forget":
            return self.learned.forget(said)
        if kind == "learn":
            if self._corrected is None:
                return "Neyi öğreneceğimi bilmiyorum. Örnek: \"ders sitesi deyince eba'yı aç\"."
            said, means = self._corrected
        return self.learned.teach(said, means)

    def _interpret(self, text: str) -> str:
        """Öğrenilen karşılık, "hayır, … demek istedim" düzeltmesi ve yanlış duyulan sözcükler."""
        fixed = parse_correction(text)
        if fixed and self.recent:
            wrong = self.recent[-1][0]
            self._corrected = (wrong, fixed)
            self._forget_plan(self.recent[-1][1])
            text = fixed
        return fix_heard(self.learned.apply(text))

    def _has_model(self) -> bool:
        return self.planner is not None and bool(getattr(getattr(self.planner, "chain", None), "providers", True))

    def _forget_plan(self, text: str) -> None:
        """Yanlış ya da eksik çıkan plan bir daha önbellekten kullanılmasın."""
        cache = getattr(self.planner, "cache", None)
        if hasattr(cache, "drop"):
            cache.drop(text)

    def _refers_back(self, text: str) -> bool:
        return bool(self.recent) and bool(_FOLLOW.search(tr_lower(text)))

    async def _workflow(self, wf, text, confirm, steps, notes, force_read_only):
        kind, name, body = wf
        store = self.workflows
        if store is None:
            notes.append("Kayıtlı işler kapalı.")
            return "none", "failed"
        if kind == "list":
            names = store.names()
            notes.append("Kayıtlı işler: " + ", ".join(names) if names else "Kayıtlı iş yok.")
            return "none", "ok"
        if kind == "save":
            ok = store.save(name, body)
            notes.append(f"'{name}' kaydedildi." if ok else "Kaydedilemedi (hassas içerik, çok uzun ya da iç içe iş olamaz).")
            return "none", "ok" if ok else "failed"
        if kind == "delete":
            ok = store.delete(name)
            notes.append(f"'{name}' silindi." if ok else f"'{name}' bulunamadı.")
            return "none", "ok" if ok else "failed"
        saved = store.get(name)
        if saved is None:
            notes.append(f"'{name}' bulunamadı.")
            return "none", "failed"
        self._in_workflow = True
        try:
            return await self._execute(saved, confirm, steps, notes, force_read_only)
        finally:
            self._in_workflow = False

    async def _execute(self, text, confirm, steps, notes, force_read_only):
        if not self._in_workflow and not force_read_only:
            wf = parse_workflow_command(text)
            if wf is not None:
                return await self._workflow(wf, text, confirm, steps, notes, force_read_only)
        picked = None if force_read_only else self.choice_index(text)
        if picked is not None:             # kilit, okundu bilgisi ve yasaklar sorunun sorulduğu andaki gibi kalır
            self._start_task(self._choice[0])
            return "planner", await self._choose(picked, confirm, steps, notes)
        self._choice = None
        self._read_only = force_read_only or is_read_only(text)
        # "gmail'i aç ilk maili oku": izinler yalnızca bu ilk cümleden çıkar ve değişmez.
        self._open_and_read = self._read_only and not force_read_only and opens_then_reads(text)
        self._page_read = self._listed = False
        self._start_task(text)
        if not self._read_only and self.researcher is not None and self.projects is not None:
            handled = await self._research_flow(text, confirm, steps, notes)
            if handled is not None:
                return "router", handled
        if not self._read_only:
            ref = resolve_context(text, self.ctx)
            if isinstance(ref, str):
                notes.append(ref)
                return "none", "failed"
            if ref:
                source, outcome = "router", "ok"
                for c in ref:
                    outcome = await self._step(c, confirm, steps, notes)
                    if outcome != "ok":
                        break
                return source, outcome
        cmds = self.router(text)
        if cmds and not self._read_only and (rs.suspicious(cmds) or misread(text, cmds)) and self.planner is not None:
            cmds = None   # karışık cümleyi arama/ad sanmış olabilir: planlayıcı anlasın
        back = not self._read_only and self._has_model() and self._refers_back(text)
        if cmds and back and any(c.verb in {"search", "open"} for c in cmds):
            cmds = None   # "bir de tarkan ara": nerede arayacağını önceki istek belirler
        if self.planner is not None:
            self.planner.recent = "\n".join(f"- {t} ({v or 'adım yok'}; {'oldu' if s == 'ok' else 'olmadı'})" for _, t, v, s in self.recent) if back else ""
        if cmds is None and not self._read_only and self.profiles is not None:
            native = getattr(self.dispatcher, "native", None)
            exe = native.foreground_app() if hasattr(native, "foreground_app") else ""
            cmds = self.profiles.lookup(exe, text) if exe else None
        if self._read_only and not force_read_only:
            # Açıkça dikte edilen metin içindeki "oku" vb. yeni bir istek değildir.
            if cmds and only_dictated_reads(text) and cmds[-1].verb in {"notepad_write", "type_native", "clipboard_set"} and all(
                    c.verb in {"launch", "type_native", "notepad_write", "clipboard_set"} for c in cmds):
                self._read_only = False
            elif not (cmds and all(c.verb in {"note_list", "selection", "project_show"} for c in cmds)):
                cmds = None
        if cmds == []:
            return "none", "noise"
        if cmds is not None:
            source = "router"
            outcome = "ok"
            for c in cmds:
                if c.verb != "say" and self._uac_open():
                    notes.append(RECOVERY_MESSAGES["dialog"])    # tek adımlı hızlı yolda da UAC'ye dokunma
                    outcome = "failed"
                    break
                outcome = await self._step(c, confirm, steps, notes)
                if outcome != "ok":
                    break
        elif not self._read_only and len(normalize(text).split()) < 2:
            return "none", "noise"
        else:
            source = "planner"
            if force_read_only and not is_read_only(text):
                self._task = f"Salt okuma, oku ve yanıtla: {text}"
            outcome = await self._plan(self._task, confirm, steps, notes)
        return source, outcome

    async def _research_flow(self, text: str, confirm: Confirm, steps, notes) -> str | None:
        """'X hakkında araştır' / 'prompt yaz' ve bunları içeren uzun cümleler. None: bu akış değil."""
        r, store, n = self.researcher, self.projects, normalize(text)
        if n in rs.PROMPT_PHRASES:
            name = store.active or (list(store._p)[-1] if store._p else "")
            if not name:
                notes.append("Önce bir proje ya da araştırma gerekli.")
                return "failed"
            return await self._prompt_step(name, "", confirm, steps, notes)
        if "araştır" not in n and "arastir" not in n:
            return None
        if not r.ready():
            notes.append("Araştırma için eğitimde veri kullanmayan bir model (Groq anahtarı) gerekli.")
            return "failed"
        plan = await r.plan(text) if len(n.split()) > 6 else None
        if plan is None:
            t = rs.topic(text)
            if t is None:
                return None
            plan = rs.Plan("", t, "", False)
        name = plan.project or plan.topic
        if not store.set_active(name):
            notes.append("Proje adı geçersiz.")
            return "failed"
        name = store.active
        self._emit("working", f"araştırma: {plan.topic}")
        res = await r.run(plan.topic, lambda s, t: self._emit(s, t))
        if self._stop.is_set():
            return "stopped"
        if res is None:
            notes.append("Yeterli kaynak bulup özetleyemedim (model ya da internet yanıt vermedi).")
            return "failed"
        if plan.purpose:
            store.add_note(name, f"Amaç: {plan.purpose}")
        store.add_note(name, f"Araştırma: {plan.topic}")
        for note in res.notes:
            store.add_note(name, note)
        store.add_note(name, ("Kaynaklar: " + ", ".join(res.sources[:4]))[:290])
        notes.append(f"{len(res.notes)} not kaydettim (proje: {name}). {res.spoken}".strip())
        steps.append((Command("project_note", name), StepResult(True)))
        if plan.prompt and not self._stop.is_set():
            return await self._prompt_step(name, plan.purpose, confirm, steps, notes)
        notes.append('İstersen "prompt yaz" de.')
        return "ok"

    async def _prompt_step(self, name: str, purpose: str, confirm: Confirm, steps, notes) -> str:
        store = self.projects
        p = await self.researcher.write_prompt(name, store.context(name), purpose)
        if not p:
            notes.append("Prompt yazılamadı.")
            return "failed"
        p = p[:3000]
        store.add_note(name, f"Prompt hazırlandı ({len(p)} karakter)")
        notes.append("Prompt: " + p[:400] + ("…" if len(p) > 400 else ""))
        # Panoya kopyalama onay ister (güvenlik kapısı); ardından Claude sayfası açılır, yapıştırmayı kullanıcı yapar.
        out = await self._step(Command("clipboard_set", p), confirm, steps, notes)
        if out == "ok":
            await self._step(Command("open", "https://claude.ai/new"), confirm, steps, notes)
            notes.append("Prompt panoya kopyalandı; Claude sayfasına Ctrl+V ile yapıştır.")
        return "ok" if out in ("ok", "declined") else out

    def _start_task(self, text: str) -> None:
        self._bans, self._progress, self._calls = bans(text), Progress(split_parts(text)), 0

    def _may_open(self, cmd: Command) -> bool:
        """Aç-ve-oku isteğinde gezinme izni. Sayfa okunduktan sonra yeni adres açılmaz; riskli adlı öğeye hiç basılmaz."""
        if not self._open_and_read or self._page_read:
            return False                 # sayfa içeriği görüldü: artık yalnızca okuma
        if cmd.verb in {"open", "search", "launch"}:
            return not self._listed
        return cmd.verb in {"scroll", "click_nth", "wait"} or (cmd.verb in {"click", "click_name"} and not is_risky_name(cmd.arg))

    async def _step(self, cmd: Command, confirm: Confirm, steps, notes) -> str:
        if self._stop.is_set():
            return "stopped"
        if len(steps) >= MAX_STEPS and cmd.verb != "done":
            notes.append(f"Adım sınırına ({MAX_STEPS}) ulaşıldı.")
            return "limit"
        if self._read_only and not self._may_open(cmd) and cmd.verb not in {"read", "selection", "note_list", "project_show", "list_controls", "look", "answer", "done"} | ({"scroll"} if self._open_and_read else set()):
            notes.append("Salt okuma modunda bu işleme izin verilmedi.")
            steps.append((Command(cmd.verb), StepResult(False, "salt okuma")))
            return "denied"
        if cmd.verb == "answer":
            answer = " ".join(cmd.arg.split())[:500]
            if not self._read_only or not answer or secret_reason(answer):
                notes.append("Yanıt gösterilemedi.")
                return "denied"
            notes.append(answer)
            return "done"
        no = banned(cmd, self._bans)
        if no:
            notes.append(f"\"{no}\" yapma dediğin için bu adımı yapmadım.")
            steps.append((cmd, StepResult(False, "kullanıcı yasakladı")))
            return "denied"
        d = check(cmd)
        if cmd.verb == "submit_search" and not (steps and steps[-1][0].verb == "type_native" and steps[-1][1].ok):
            d = Decision("confirm", "Enter'a basılacak")       # yazma ile Enter arasına adım girdi
        pre = getattr(self.dispatcher, "preflight", None)
        initial = None
        if d.action != "deny" and pre:
            initial = await inspect_target(pre, cmd)
            if initial.action == "deny" or d.action == "allow":
                d = initial
        if self._stop.is_set() or d.reason == "acil durdurma":
            return "stopped"
        if d.action == "confirm":
            self._emit("confirm", d.reason)
            try:
                accepted = await asyncio.wait_for(confirm(d.reason), timeout=15)
            except Exception:  # Zaman aşımı veya onay arayüzü hatası izin sayılmaz.
                accepted = False
            if accepted is not True:
                notes.append("Onay verilmedi, durdu.")
                steps.append((cmd, StepResult(False, "onaylanmadı")))
                return "declined"
            if pre:
                current = await inspect_target(pre, cmd)
                if current.action == "deny":
                    d = current
                elif current != initial:
                    notes.append("Onay sırasında hedef değişti, durdu.")
                    steps.append((cmd, StepResult(False, "hedef değişti")))
                    return "denied"
        if self._stop.is_set() or d.reason == "acil durdurma":
            return "stopped"
        if d.action == "deny":
            notes.append(f"Atlandı ({cmd.verb}): {d.reason}.")
            if self.trace is not None:
                self.trace.add("denied", cmd.verb, cmd.arg, d.reason)
            steps.append((cmd, StepResult(False, d.reason)))
            return "denied"
        if cmd.verb == "done":
            if self._read_only:
                notes.append("Okuma için yeterli bilgi alınamadı.")
                return "failed"
            return "done"
        private = cmd.verb in {"type", "type_native", "notepad_write", "uia", "clipboard_set", "clipboard_paste"}
        self._emit("working", self._progress.label + (action_name(cmd) if private else format_command(cmd)))
        if cmd.verb == "look":
            return await self._look(confirm, steps, notes)
        if cmd.verb in {"project_note", "project_set", "project_show"}:
            return self._project_step(cmd, steps, notes)
        if cmd.verb == "relay":
            return await self._relay_step(cmd, steps, notes)
        if cmd.verb == "say":
            if check(cmd).action == "deny":
                return "denied"
            notes.append(cmd.arg)
            steps.append((cmd, StepResult(True)))
            return "ok"
        if cmd.verb in {"note_add", "note_list"}:
            return self._note_step(cmd, steps, notes)
        if cmd.verb in {"later", "notify", "timers_cancel"}:
            return self._timer_step(cmd, steps, notes)
        if cmd.verb == "wait":
            try:
                await asyncio.wait_for(self._stop.wait(), float(cmd.arg))
                return "stopped"
            except asyncio.TimeoutError:
                res = StepResult(True)
        else:
            try:
                res = await self.dispatcher.run(cmd)
            except Exception:
                res = StepResult(False, "işlem sonucu alınamadı")
        steps.append((cmd, res))
        if cmd.verb in {"read", "selection"}:
            self._page_read = True
        elif cmd.verb == "list_controls":
            self._listed = True
        if res.ok:
            self.ctx.note(cmd)
        if self.trace is not None:
            self.trace.add("step", cmd.verb, cmd.arg, "ok" if res.ok else "failed")
        if res.abort:
            notes.append("Acil durdurma.")
            return "stopped"
        if self._stop.is_set():
            return "stopped"
        if not res.ok:
            if cmd.verb == "click_name" and res.observation.startswith("Belirsiz eşleşmeler"):
                notes.append(res.detail if not secret_reason(res.detail) else "Birden fazla eşleşme var, daha belirgin söyle.")
                return "ambiguous"          # hiçbir şeye tıklanmadı
            if not res.retryable or d.action == "confirm" or cmd.verb in NO_REPLAY:
                notes.append(explain(cmd, res.detail, uncertain=True))
                return "uncertain"
            notes.append(explain(cmd, res.detail))
            return "failed"
        return "ok"

    def _project_step(self, cmd: Command, steps, notes) -> str:
        store = self.projects
        if store is None:
            notes.append("Proje belleği kapalı.")
            steps.append((cmd, StepResult(False, "proje belleği kapalı")))
            return "failed"
        ok = True
        if cmd.verb == "project_note":
            name, _, text = cmd.arg.partition("|")
            ok = store.add_note(name, text)
            notes.append(f"'{name.strip()}' projesine not eklendi." if ok else "Not eklenemedi (uzun ya da hassas içerik).")
        elif cmd.verb == "project_set":
            ok = store.set_active(cmd.arg)
            notes.append(f"Aktif proje: {store.active}" if ok else "Proje adı geçersiz.")
        else:
            name = cmd.arg.strip() or store.active
            ctx = store.context(name) if name else ""
            notes.append(ctx or "Proje belleği boş ya da aktif proje yok.")
        steps.append((cmd, StepResult(ok)))
        return "ok" if ok else "failed"

    async def _relay_step(self, cmd: Command, steps, notes) -> str:
        rounds_s, _, rest = cmd.arg.partition("|")
        project, _, topic = rest.partition("|")
        project, topic = project.strip(), topic.strip()
        store = self.projects
        project = project or (store.active if store else "")
        if not topic and not project:
            notes.append("Önce bir proje adı söyle (örn. 'aktif proje X') ya da konu ver.")
            steps.append((cmd, StepResult(False, "proje/konu yok")))
            return "failed"
        context = store.context(project) if (store and project) else ""
        topic = topic or f"'{project}' projesini bir adım ilerletin: mevcut durumu değerlendirin ve sıradaki en önemli adımı birlikte belirleyin"
        if self.relay_fn is None:
            notes.append("Claude/ChatGPT köprüsü kapalı.")
            steps.append((cmd, StepResult(False, "köprü kapalı")))
            return "failed"
        res = await self.relay_fn(topic, context, int(rounds_s), self._stop.is_set, lambda s, t: self._emit(s, t))
        notes.append(res.message)
        if store and project and res.transcript:
            store.add_log(project, res.log_text())
        steps.append((cmd, StepResult(res.ok, "" if res.ok else res.message)))
        return "ok" if res.ok else "failed"

    def _note_step(self, cmd: Command, steps, notes) -> str:
        store = self.notes
        if store is None:
            notes.append("Notlar kapalı.")
            steps.append((cmd, StepResult(False, "notlar kapalı")))
            return "failed"
        if cmd.verb == "note_add":
            ok = store.add(cmd.arg)
            notes.append("Not eklendi." if ok else "Not eklenemedi.")
            steps.append((cmd, StepResult(ok)))
            return "ok" if ok else "failed"
        items = store.all()
        text = ("Notlar: " + " | ".join(items[-10:])) if items else "Kayıtlı not yok."
        notes.append(text)
        steps.append((cmd, StepResult(True, "", observation=text)))
        return "ok"

    def _timer_step(self, cmd: Command, steps, notes) -> str:
        if cmd.verb == "timers_cancel":
            self.cancel_timers()
            notes.append("Zamanlayıcılar iptal edildi.")
        elif cmd.verb == "notify":
            self._emit("alert", cmd.arg)
            notes.append(cmd.arg)
        else:
            self.timers = {k: t for k, t in self.timers.items() if not t.done()}
            if len(self.timers) >= MAX_TIMERS:
                notes.append(f"Zamanlayıcı sınırına ({MAX_TIMERS}) ulaşıldı.")
                steps.append((cmd, StepResult(False, "zamanlayıcı sınırı")))
                return "failed"
            secs, _, rest = cmd.arg.partition(" ")
            inner = parse_line(rest)
            if inner is None:
                return "failed"
            self._timer_seq += 1
            self.timers[self._timer_seq] = asyncio.create_task(self._fire(float(secs), inner))
            notes.append(f"{_human(int(secs))} sonra yapılacak.")
        steps.append((cmd, StepResult(True)))
        return "ok"

    async def _fire(self, delay: float, inner: Command) -> None:
        try:
            await self._sleep(delay)
            if inner.verb == "notify":
                self._emit("alert", inner.arg)
                return
            if check(inner).action != "allow":
                return
            pre = getattr(self.dispatcher, "preflight", None)
            if pre is not None and (await pre(inner)).action != "allow":
                return
            await self.dispatcher.run(inner)
        except asyncio.CancelledError:
            raise
        except Exception:  # noqa: BLE001
            self._emit("idle", "Zamanlanmış işlem yapılamadı.")

    async def _look(self, confirm: Confirm, steps, notes, failures: int = 0) -> str:
        """Yeni gözlem başına tek eylem. Hatalar tur ve adım bütçesini sıfırlamaz."""
        if not getattr(self.vision, "enabled", False) or not self.screenshot_fn:
            notes.append("Ekran görme kapalı: GROQ_API_KEY gerekir ve .env içinde KUS_VISION=0 olmamalı.")
            steps.append((Command("look"), StepResult(False, "ekran görme kapalı")))
            return "failed"
        self._page_read = True           # görsel model ekranı gördü: okuma kilidi kapanır
        feedback = ""
        tried = "ekranı okuma"
        view = ""
        for _ in range(MAX_LOOK_STEPS):
            if self._stop.is_set():
                return "stopped"
            if len(steps) >= MAX_STEPS:
                notes.append(f"Adım sınırına ({MAX_STEPS}) ulaşıldı.")
                return "limit"
            try:
                capture = await self.screenshot_fn()
                png = capture.png if isinstance(capture, ScreenCapture) else capture
            except Exception:
                png = None
            if self._stop.is_set():
                return "stopped"
            cmds = []
            if self._calls >= MAX_CALLS:
                notes.append("Bu istek için model çağrısı sınırına ulaştım, durdum.")
                return "limit"
            self._calls += 1
            if png:
                try:
                    controls = await self.dispatcher.run(Command("list_controls"))
                    if controls.abort:
                        return "stopped"
                    view = controls.observation[:3000]
                except Exception:
                    view = ""
                if self._stop.is_set():
                    return "stopped"
                extra = "\n".join(filter(None, [view, feedback]))
                try:
                    cmds = await self.vision.suggest(self._task, png, extra=extra)
                except Exception:
                    cmds = []
            if self._stop.is_set():
                return "stopped"
            cmd = next((c for c in cmds if c.verb != "look"), None)
            if cmd and isinstance(capture, ScreenCapture):
                cmd = capture.desktop(cmd)
            if cmd is None:
                feedback = "Model adım önermedi" if png else "Görüntü alınamadı"
            elif cmd.verb == "done":
                if self._read_only:
                    notes.append("Görüntüden yanıt alınamadı.")
                    return "denied"
                steps.append((Command("look"), StepResult(True)))
                return "done"
            else:
                tried = action_name(cmd)
                outcome = await self._step(cmd, confirm, steps, notes)
                if outcome == "ok":
                    feedback = f"Son adım: {cmd.verb} tamamlandı. Sonucu kontrol et."
                    failures = 0
                    continue
                if outcome not in ("failed", "ambiguous"):
                    return outcome
                notes.pop()
                feedback = f"Son adım: {cmd.verb} başarısız. Hedefi yeniden değerlendir."
            failures += 1
            if failures > MAX_RETRIES:
                break
        else:
            notes.append(f"Ekran turu sınırına ({MAX_LOOK_STEPS}) ulaşıldı.")
        seen = " ".join(view.split())[:60] or "öğe okunamadı"
        if secret_reason(view):
            seen = "hassas içerik gizlendi"
        notes.append(f"Yapamadım. Denediğim: {tried}. Gördüğüm: {seen}.")
        if len(steps) < MAX_STEPS:
            steps.append((Command("look"), StepResult(False, feedback)))
        return "failed"

    def _uac_open(self) -> bool:
        w = self.watcher
        return bool(w is not None and security_dialog_open(w.snapshot()))

    async def _await_expectation(self, exp, tries: int = 5, gap: float = 0.4) -> bool | None:
        """Ekranın beklenen duruma gelmesini kısa süre bekle. None: durum bilinmiyor (doğrulanamaz)."""
        result = None
        for i in range(tries):
            result = met(exp, self.watcher.snapshot())
            if result is not False:
                return result
            if i < tries - 1:
                await self._sleep(gap)
        return False

    def choice_index(self, text: str) -> int | None:
        """Bekleyen "Hangisi?" sorusuna cevap mı? 0 tabanlı sıra; değilse None."""
        if self._choice is None or asyncio.get_running_loop().time() > self._choice[2]:
            return None
        i = _CHOICE_WORDS.get(normalize(text))
        return i if i is not None and i < len(self._choice[1]) else None

    def _choice_state(self, name: str):
        fn = getattr(getattr(self.dispatcher, "native", None), "choice_state", None)
        return fn(name) if fn else None

    async def _choose(self, index: int, confirm: Confirm, steps, notes) -> str:
        task, opts, _ = self._choice
        self._choice = None
        name, seen = self._choice_seen
        now = self._choice_state(name)
        if seen != now or (now is None and hasattr(getattr(self.dispatcher, "native", None), "choice_state")):
            notes.append("Ekran değişti, tıklamadım. İsteği tekrar söyle.")
            return "failed"
        cmd = Command("click_name", opts[index])
        outcome = await self._step(cmd, confirm, steps, notes)      # risk denetimi ve onay aynen geçerli
        if outcome != "ok":
            return "failed" if outcome == "ambiguous" else outcome
        self._task = task
        return await self._plan(task, confirm, steps, notes, done=[(cmd, "")])

    async def _plan(self, text: str, confirm: Confirm, steps, notes, done=None) -> str:
        history: list[tuple[Command, str]] = list(done or [])
        failure: str | None = None
        replans, max_replans = 0, (3 if rounds_for(text) > MAX_ROUNDS else 1)     # uzun işte birden çok adım aksayabilir
        verified = False
        ambiguous = 0
        bad_lines = 0
        shown = ""
        missing_note, deeds_then, unchecked = "", 0, False
        if not self._read_only and not history and _LOOK_FIRST.search(tr_lower(text)):
            # "ekranıma bak…": öğe listesi ilk istekle birlikte gitsin (bir model çağrısı kazanılır)
            first = Command("list_controls")
            if await self._step(first, confirm, steps, notes) == "ok":
                history.append((first, steps[-1][1].observation))
            elif self._stop.is_set():
                return "stopped"
            elif notes:
                notes.pop()                 # liste alınamadı: planlayıcı yine de denesin
        expect_fail = 0
        recovered: set[tuple[str, str]] = set()
        expect_msg: str | None = None
        limit = rounds_for(text)
        for _ in range(limit):
            if self._calls >= MAX_CALLS:
                notes.append(self._progress.summary() or "Bu istek için model çağrısı sınırına ulaştım, durdum.")
                return "failed"
            self._calls += 1
            kw = {"history": history} if history else {}
            gen = self.planner.plan(text, self.watcher.snapshot(), failure, **kw)
            restart: str | None = None
            received = False
            try:
                async for cmd in gen:
                    received = True
                    heard = getattr(self.planner, "understood", "")
                    if heard and heard != shown:
                        shown = heard
                        self._emit("working", "Anladım: " + heard)
                    self._progress.mark(getattr(self.planner, "part", 0))
                    if cmd.verb != "done" and self._uac_open():
                        notes.append(RECOVERY_MESSAGES["dialog"])   # UAC/güvenlik penceresine asla dokunma
                        return "failed"
                    if cmd.verb in FORMAT_VERBS and check(cmd).action == "deny":
                        bad_lines += 1               # yalnızca biçim hatası ("volume azalt"): güvenlik reddi değil
                        if bad_lines >= 2:
                            notes.append("Model anlaşılmayan bir adım yazdı, iş yarım kaldı.")
                            return "failed"
                        failure = f"geçersiz biçim: {format_command(cmd)!r} ({check(cmd).reason})"
                        restart = "format"
                        break
                    if verified and cmd.verb in {"type", "type_native", "notepad_write"} and any(c == cmd and r.ok for c, r in steps):
                        history.append((cmd, "Bu metin zaten yazıldı, yeniden yazılmadı."))
                        continue
                    outcome = await self._step(cmd, confirm, steps, notes)
                    if outcome == "done" and cmd.verb == "done" and not self._read_only and not steps:
                        notes.append("Ne yapacağımı çıkaramadım, başka türlü söyler misin?")
                        return "failed"          # hiçbir şey yapılmadan "bitti" başarı değildir
                    if outcome == "done" and cmd.verb == "done" and not self._read_only and steps:
                        break   # bitti denildi: aşağıda ekrandan kontrol edilecek
                    if outcome == "done" and cmd.verb == "look" and not self._read_only:
                        history.append((cmd, ""))
                        break   # görsel model kendi kısmını bitirdi: bütün istek için iş sonu kontrolü yapılsın
                    if outcome == "ambiguous":
                        ambiguous += 1
                        if ambiguous >= 2:
                            opts = choices(steps[-1][1].observation)
                            if len(opts) > 1:
                                notes.pop()
                                self._choice = (text, opts, asyncio.get_running_loop().time() + CHOICE_SECONDS)
                                self._choice_seen = (cmd.arg, self._choice_state(cmd.arg))
                                shown = steps[-1][1].observation.partition(": ")[2].replace("; ", "  ")
                                notes.append(f'Hangisi? {shown}  "Birinci" ya da "ikinci" de.')
                            return "failed"            # not: adaylar HUD'da
                        notes.pop()
                        history.append((cmd, steps[-1][1].observation + ". Hiçbirine tıklanmadı; türünü ekleyerek seç, örn. click_name Ara (Edit)"))
                        restart = "observe"
                        break
                    if outcome not in ("ok", "failed"):
                        return outcome
                    if outcome == "failed" and cmd.verb in {"done", "look"}:
                        return "failed"   # ekran turu başarısızsa aynı işi yeniden planlayıp tekrar döndürme
                    res = steps[-1][1]
                    if outcome == "failed":
                        cls = classify(res.detail)
                        if cls in BLOCKING:
                            notes.pop()
                            notes.append(RECOVERY_MESSAGES[cls])
                            return "failed"
                        key = (cmd.verb, cmd.arg)
                        fix = recovery_for(cmd, cls) if res.retryable and key not in recovered and len(recovered) < MAX_RECOVERIES and check(cmd).action == "allow" else []
                        if fix:
                            recovered.add(key)
                            notes.pop()
                            for rc in fix:
                                await self._step(rc, confirm, steps, notes)
                            outcome = await self._step(cmd, confirm, steps, notes)
                            if outcome not in ("ok", "failed"):
                                return outcome
                            res = steps[-1][1]
                    if cmd.verb in OBSERVE_VERBS:
                        self._progress.look()
                    elif cmd.verb != "done":
                        self._progress.step(outcome == "ok")
                    if outcome == "failed":
                        restart = f"{format_command(cmd)}: {res.detail}"
                        notes.pop()
                        break
                    history.append((cmd, res.observation))
                    if is_loop([(c.verb, c.arg) for c, _ in history]):
                        notes.append("Aynı adımı tekrar tekrar deniyorum, durdum.")
                        return "failed"
                    if res.observation:
                        restart = "observe"
                        break
                    exp = expectation(cmd) if not self._read_only else None
                    if exp is not None and await self._await_expectation(exp) is False:
                        expect_fail += 1
                        if expect_fail >= 2:
                            notes.append(f"Beklenen sonuç görülmedi ({exp.desc}); iki denemeden sonra durdum.")
                            return "failed"
                        expect_msg = f"Beklenen sonuç görülmedi: {exp.desc}. Ekranı yeniden değerlendir."
                        restart = "expect"
                        break
            except (AllProvidersFailed, ProviderError):
                notes.append(NO_MODEL_MSG)
                return "failed"
            finally:
                await gen.aclose()
            bad = getattr(self.planner, "bad_line", "")
            if bad and restart is None:
                bad_lines += 1
                if bad_lines >= 2:
                    notes.append("Model anlaşılmayan bir adım yazdı, iş yarım kaldı.")
                    return "failed"
                failure = f"geçersiz komut satırı: {bad!r}. Yalnızca listedeki komutları yaz"
                continue
            if getattr(self.planner, "withheld", False) and restart is None:
                notes.append("Ekranı bu sağlayıcıya göndermiyorum (veriyi eğitimde kullanabilir). Bu iş için Groq anahtarı gerekli.")
                return "failed"
            if not received or (restart is None and self._read_only):
                notes.append("Modelden kullanılabilir yanıt alınamadı.")
                return "failed"
            if restart is None:
                if (not self._read_only and not verified and steps and hasattr(self.planner, "verify")
                        and len(normalize(text).split()) > 5):
                    verified = True
                    self._calls += 1
                    try:
                        missing = await self.planner.verify(text, self.watcher.snapshot(), [c for c, _ in steps])
                    except (AllProvidersFailed, ProviderError):
                        missing, unchecked = None, True
                    if missing:
                        self._forget_plan(text)
                        missing_note = "Tam bitiremedim, kalan: " + ("(gizlendi)" if secret_reason(missing) else missing[:100])
                        deeds_then = _deeds(steps)
                        failure = f"Kontrol: iş tamamlanmamış — {missing}"
                        continue
                if not self._read_only and steps and all(c.verb in {"list_controls", "read", "wait", "selection"} for c, _ in steps):
                    notes.append("Ekrana baktım ama yapılacak adımı bulamadım. Düğmenin ya da kutunun adını söyler misin?")
                    return "failed"
                if missing_note and _deeds(steps) == deeds_then:
                    notes.append(missing_note)       # kontrol eksik dedi, model yeni bir şey yapmadan "bitti" yazdı
                    return "failed"
                left = self._progress.summary() if not self._read_only and not getattr(self.planner, "verify_ran", False) else ""
                if left:                    # kontrol edecek model yok ve işaretlere göre parça eksik: "Yaptım" deme
                    notes.append(left)
                    return "failed"
                if missing_note:
                    notes.append("Devam ettim ama ikinci kez kontrol edemedim. Şuna bak: " + missing_note.partition("kalan: ")[2])
                elif unchecked:
                    notes.append("Adımları yaptım ama sonucu kontrol edemedim (ücretsiz model sınırı dolmuş olabilir).")
                return "done" if not self._read_only and steps and received and verified else "ok"
            if restart == "format":
                continue
            if restart == "observe":
                failure = None
                continue
            if restart == "expect":
                failure = expect_msg
                continue
            if replans >= max_replans:
                failure = restart
                break
            replans += 1
            failure = restart
        else:
            notes.append(f"Tur sınırına ({limit}) ulaşıldı.")
            return "failed"
        if getattr(self.vision, "enabled", False) and self.screenshot_fn:
            # İlk plan ve yeniden planlama zaten denendi. Aynı hataya tek hak kaldı.
            outcome = await self._look(confirm, steps, notes, failures=MAX_RETRIES)
            if outcome != "failed":
                return outcome
        last, result = steps[-1]
        notes.append(explain(last, result.detail))
        return "failed"
