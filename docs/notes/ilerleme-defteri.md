# SDD ledger — plan: /home/claude/kus-bakisi/docs/superpowers/plans/2026-12-20-kus-bakisi.md
Pre-flight: tasks share interfaces as listed in plan Interfaces blocks; checked, no conflicts found (Command/StepResult/ScreenState names consistent).
Ruling: reviews limited to 3 fresh reviewers (after T3, T8, T11) per user's 1.2x cost cap — plan section 'Çalıştırma yöntemi' — more cost if wrong
Task 1: complete (tests: pytest → 24 passed)
Task 2: complete (tests: pytest → 40 passed)
Task 3: complete (tests: pytest → all passed; Ruling: URL/key/launch use ASCII lower() since tr_lower maps I→ı and broke '.MSI' — none)
Ruling: fresh-reviewer checkpoints (T3/T8/T11) delegated to the background control agent (cheaper; user asked for it, 1.2x cap) — slightly less independent than fresh per-point reviewers
Task 4: complete (tests: pytest → 88 passed; model names unverified, env-overridable)
Task 5: complete (tests: pytest → all passed; Step 5 manual Windows check pending with user)
Task 6: complete (tests: pytest → 111 passed; Step 5 manual Windows check pending)
Task 7: complete (tests: pytest → 114 passed)
Task 8: complete (tests: pytest → 143 passed; Ruling: added is_noise() to router + planner needs >=2 tokens, plan Review Focus 1 required noise to not reach LLM — none; wait handled in pipeline so Dur can interrupt it)
Task 9: complete (tests: pytest → 149 passed; sherpa-onnx/sounddevice/keyboard code unverified here — Windows manual check pending; LM kwargs (lm/lodr) unverified for installed sherpa-onnx version, falls back to greedy on TypeError)
Ruling (control order 10:39): safety hardened (numbers anywhere, win+r/win+x/ctrl+alt+delete confirm, non-http(s) open deny, .exe launch deny) — applied after Task 8, tests added — none
Ruling (control order 10:39): ProviderChain.stream(safe_user=) + Planner withholds screen state from trains_on_data providers — applied, RED→GREEN
Ruling (control order 10:40): voice confirm timeout 15s (plan said 8s), Dur forwarded directly to Pipeline.stop() in __main__ — applied; ChromeExecutor.open adds https:// to schemeless URLs
Task 10: complete (tests: pytest → 191 passed; Step 5 manual Windows end-to-end pending with user)
Task 11: complete (tests: pytest → 198 passed)
Ruling (control order 10:43): listen(bypass=) so bare 'dur' and pending-confirm answers pass without PTT/wake word; screenshot_fn wrapped in try/except; on_text task errors shown in strip — applied, RED(3 failed)→GREEN, suite 201/201
Final review: continuous background control agent (reads every commit, ran tests, issued 6 orders, all applied) + author self-check; no separate fresh whole-branch reviewer (cost cap). Suite 201/201.
Task 12: complete (tests: pytest → 210 passed; READ_JS unverified in real Chrome — Windows check pending)
Task 13: complete (pytest → 228 passed; Spotify Dev Mode 403 riski gerçek hesapta doğrulanmadı; Ruling: onay metni genel (N/M sayıları onaydan önce bilinmiyor))
Task 14: complete (pytest → 262 passed; WindowsBackend/UIA/SendInput yalnızca Windows'ta elle doğrulanacak)
Final2: self-review yok; kontrol agenti inceliyor
Astra incelemesi uygulandı: look tur-başı gözlem, deny→dur (model kaynaklı), onay sonrası preflight, drag denetimi, görüntü zincirde filtre, safe_user argümansız. pytest 280 passed.
