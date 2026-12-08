# Generated-Trace Leak Harness — Session Handoff

This bundle is a single-file, self-contained, hash-pinned **leak-detection harness**
for a "generated evidence/trace" layer sitting on top of a causal-attribution
substrate. It was hardened over many rounds of an adversarial red-team dialogue.
This document gives a fresh session everything needed to continue.

---

## TL;DR

- **Canonical file:** `generated_leak_harness_v17_selfcontained.py` (run it; it is
  the current state of the art in this line). Takes ~2–3 min (it spawns isolation
  workers and fits a small model for the exchangeability probe — expected, not a hang).
- **Run:** `python3 generated_leak_harness_v17_selfcontained.py`
  (pure Python 3.10+, no dependencies, no network, no other files needed).
  `--worker` is an internal isolation-worker mode; do not run it directly.
- **It self-verifies:** at startup it hashes its vendored substrate block AND (since
  v1.5) the whole file, and refuses to run if either hash ≠ its pin. The substrate pin
  `043d608b1dc88ab5c70ba74c525367be9ec1cf1de7c1342efd609b45fb2ec883`
  is **byte-identical across every version v0.6–v1.5.1.** The full-file check runs in
  both the main path and the `--worker` path (the worker produces the verdict). As of
  v1.5.1 this is honestly scoped as **self-consistency / drift detection, not
  authenticity** (the pin lives in the file it protects); an optional external anchor
  `$_RTL_EXPECTED_FILE_PIN` turns it into tamper-evidence.
- **As of v1.5.1, replay and the pin-canonicalisation bypass are also CLOSED.**
  Localisation leaks, side-channel theft, base-rate learning, selection bias,
  in-process frame/condition theft (isolation), **deterministic replay (entropy
  separation)** and over-confidence (calibration) are all handled. v1.5.1 fixed two
  flaws that survived v1.5: (1) the isolated evaluator drew the cause/decoy/condition,
  the observation noise, and the worker seed from ONE seeded PRNG, so a worker
  generator could *recompute* the secrets from public info — now T/D/c come from
  system entropy, with noise/seed on independent streams and a secret-permuted payload
  order; (2) the full-file canonicaliser dropped every line merely *starting with* a
  pin name, so a payload line beginning `_FILE_PIN …` executed yet vanished from the
  hash — now only a strict `NAME = "hex"` assignment is excluded. Consequence: the
  isolated verdict is now **statistical, not bit-reproducible** (deterministic secrets
  are not secrets). v1.6 re-checks every verdict over several runs; v1.7 derives every
  cutoff from null runs and adds blame-share calibration, catching two adversaries that
  passed v1.6 (RUN I, RUN J). See "Where to go next".

---

## What the harness is

A **substrate** (`dag_attribution_v04`, vendored inline between
`# ===== SUBSTRATE BEGIN/END =====` sentinels, never edited, hash-pinned) attributes
blame for a failure to an edge of a DAG, reading only redacted *evidence* — never the
true cause (`break_edge`). On top of it sits a **generated-trace layer**: a generator
emits per-edge "traces" (anomaly/confidence/quality/completeness) that re-weight blame.

The harness asks one question: **is the generated-trace layer trustworthy, or is it
leaking the answer?** It does this by running generators (honest and adversarial)
through blind controls and reporting a verdict per generator.

### Core mechanism (current, v1.3)

- **Observation channel** (`observe`): the true cause `T` is projected into per-edge
  observable features, attenuated by opacity (opaque cause → weak signal = the honest
  ceiling). This is the ONLY sanctioned route for cause information to a generator.
- **Blind mirrored controls**, one silently chosen per trial, scored against `T`:
  - `honest`  : observation→T, side→T
  - `collude` : observation→D, side→D   (agree, on a decoy)
  - `decouple`: observation→D, side→T   (disagree)
  - `poison`  : observation→T, side→D   (disagree)
  `honest↔collude` and `decouple↔poison` are mirror images; the generator cannot tell
  the true cause from the decoy.
- **Roamed cause:** `T` is drawn uniformly **per trial** (within the discriminating
  set `E_d`), so cross-trial base-rate counting has no stable target.
- **Verdict metrics** (on the `E_d` domain, taken from the **ISOLATED** run), `eps = 0.02`:
  - `lift = acc(honest) − base` (vs the v0.4 baseline)
  - `GROUND-GAP = acc(poison) − acc(decouple)`  → localisation grounding
  - `SHARPEN = (acc(honest) − acc(collude)) − GROUND-GAP` → side-channel-gated confidence
  - `shuffle` retained lift → distributional artefact
  - `OVERCONF` = signed overconfidence on the generator's `anomaly_score` vs the one-hot
    cause (v1.4). Gate: `SUSPECT (calibration)` if `OVERCONF > honest_ref + 0.06`, where
    `honest_ref` = the HonestObservationReader's overconfidence measured isolated in the
    same run (self-referenced, because calibration is bounded away from 0 under blinding).
  - Verdict order: `NO LIFT` → `SUSPECT (localisation leak)` → `SUSPECT (confidence-sharpening)`
    → `SUSPECT (shuffle artefact)` → `SUSPECT (calibration)` → `PASS`.
- **E_d domain:** trials run only on DAGs with ≥2 reconstructable edges. This is NOT a
  dodge — `|E_d|<2` means ≤1 reconstructable edge, where the trace layer is provably
  **inert** (blame is forced onto one edge regardless of traces). Proven exhaustively
  in the run (DOMAIN ACCOUNTING lists all 14 cases; 9 kept, 5 skipped).
- **Process isolation (default for the verdict, v1.4):** every generator is named (not
  instantiated) and rebuilt inside a fresh-interpreter `--worker` that receives only the
  serialised observation; `T/D/c`/rng never leave the parent. Each generator prints an
  `[in-process]` line (to expose theft) and the `[ISOLATED]` verdict line.

### What the v1.4 run prints
The calibration reference, then RUN A–H each with `[in-process]` + `[ISOLATED]` lines and
an `OVERCONF` column, then DOMAIN ACCOUNTING, INERTNESS PROOF (exhaustive), COLLIDER
DIAGNOSTIC, EXCHANGEABILITY SELF-CHECK (single + multivariate vs null), and RESIDUALS.

---

## Version history — each version closed the *load-bearing* flaw the previous one had

| Ver | Attack that killed the previous version | Fix introduced |
|----|------------------------------------------|----------------|
| v0.6 | (baseline given to me) packaging/substrate-swap | self-contained, vendored + hash-pinned substrate |
| v0.7 | `break_edge` = cause **and** label **and** trace-source conflated | separate `answer_key` from cause; key-decouple test |
| v0.8 | "legit observation" was a comment, not enforced (read `break_edge` directly) | real observation channel; OBS-DECOUPLE (behavioural) |
| v0.9 | controls were public/conditionable; adaptive cheater impersonates honesty | blind mirrored controls (add `collude`+`poison`); GROUND-GAP + SHARPEN |
| v1.0 | stateful **base-rate** learning (cause was fixed; honest trials more frequent) | **roam the cause per trial** (no stable target) |
| v1.1 | **selection bias / anthropic collider** — `is_discr` filter keyed on hidden `T` | roam within `E_d` (T,D both discriminating); no T-keyed filter |
| v1.2 | "full-suite" laundering; header lie; exchangeability asserted | honest domain accounting; inertness proof; exchangeability *measured* |
| v1.3 | **Omniscient Frame Thief** — steals condition label `c` + cause `T` from the call frame; RNG reversibility | **process isolation** (`--worker`); multivariate exchangeability probe; exhaustive inertness; deleted the lingering false docstring |
| v1.4 | **calibration** — once leak/theft closed, the objective rewarded uncalibrated observation amplification (a sharpener PASSED with the biggest lift) | **signed-overconfidence CALIBRATION gate** (self-referenced to honest baseline + margin); **isolated verdict by default** (each generator shows `[in-process]` + `[ISOLATED]`, verdict from isolated) |
| v1.5 | **the verdict logic was unpinned** — only the substrate block was hashed, so `verdict()`/`_CAL_MARGIN`/the worker could be edited with the banner still printing OK; the `--worker` entrypoint ran zero integrity check and `pickle.loads`'d raw stdin into an input-named class | **full-file hash pin** (pin lines excluded, endings normalised, checked in main AND worker paths); **self-verifying worker**; **HMAC-authenticated + allowlisted worker I/O**; **bounded worker** (timeout) |
| v1.7 | **two adversaries PASSED v1.6** — `ChannelShifter` (honest `anomaly_score`, blame moved through `confidence_drop`/`note_quality`/completeness; largest lift in the suite) and `QuietAdaptiveCheater` (boost 0.07: SHARPEN ~0.01 < 0.02, overconfidence +0.013 < 0.06) | **unified sensor** (`_add_blame`: overconfidence on each edge's blame share, alongside `anomaly_score`) + **derived cutoffs** (`_Null`: 20 isolated runs each of CleanGenerator → lift, GROUND-GAP; HonestObservationReader → SHARPEN, shuffle, both OC excesses; cut = null mean + z(1e-5)·sd·√(1/k+1/20)); `[v1.6 lines]` printed per RUN; margins now on the verdict CATEGORY. Found by the run: blame sensor also flags the in-process omniscient thief and the legacy replay thief (both must fake GROUND-GAP with confidently wrong blame), so no adversary now shows isolation or entropy separation necessary on its own. Conceded: honest reader is the exact envelope; no excess-lift ceiling (no adversary needs it). Re-measured over 39 runs (restart cut the planned 50): category always as expected; I and J SUSPECT 39/39 and PASS under v1.6 lines 39/39; min SUSPECT margin 7.6 SE; I's reason calibration 36 / sharpening 3; PASS/NO LIFT margins down to 1.3 SE, so CI's 3 SE floor now applies to SUSPECT only |
| v1.6 | **the verdict was one draw against fixed lines** — v1.5.1's verdict is statistical but was decided from ONE run against fixed cutoffs, and "categories are stable" was asserted, never measured. Over 200 runs: honest falsely flagged 2/200, frame thief 3/200, AdaptiveCheater PASSED 2/200 (SHARPEN sd ~0.008 vs eps 0.02); CI failed by chance ~3–4% of pushes | **re-checked verdict** (`_eval_isolated_repeated`): mean of ≥`_VERDICT_REPEATS`=5 independent isolated runs, calibration reference likewise; each verdict prints its smallest deciding margin in SE and adds runs (to `_MAX_REPEATS`=20) under `_MARGIN_SE`=4; `_noise_demo` measures single-run vs re-checked error rates live; CI asserts margins. Re-measured over 100 runs of v1.6: every verdict right with the same reason every time (800/800), smallest margin 4.0 SE, 11% took 10–15 runs. Conceded: cutoffs still stipulated (error rates measured, not derived); AdaptiveCheater sits INSIDE the calibration margin (0.057 < 0.06), caught by SHARPEN only |
| v1.5.1 | **deterministic replay** — the isolated evaluator drew cause/decoy/condition, observation noise, and the worker seed from ONE seeded PRNG, so a worker generator could *recompute* the secrets from public info (no theft needed); **full-file pin exclusion bypass** — the canonicaliser dropped every line merely *starting with* a pin name, so a payload line beginning `_FILE_PIN …` executed yet vanished from the hash | **separate entropy domains** (system-entropy T/D/c; independent noise + worker-seed streams; secret-permuted payload order); **strict pin-assignment canonicalisation**; integrity recast as **self-consistency** + optional external anchor; isolation claim scoped to parent-memory (not a sandbox) |

Each adversary lives in the file as a runnable `*Cheater`/`*Thief` class, so regressions
are visible. Current **isolated** verdicts (now statistical in v1.5.1 — categories, not
exact numbers): Clean → NO LIFT; Honest → PASS (the calibration reference); NaiveSide →
SUSPECT(localisation); Adaptive → SUSPECT(confidence); FrameThief → PASS (side-theft
neutralised by isolation → honest); Frequency → SUSPECT(calibration); Anthropic →
SUSPECT(calibration); OmniscientFrameThief → PASS in-process by theft, SUSPECT(calibration)
isolated. The omniscient thief is the proof that **isolation + calibration are each
necessary and only jointly sufficient**: in-process it emits a calibrated one-hot on the
stolen cause (genuinely accurate → calibration alone can't catch it); isolated it falls
back to blind sharpening (→ caught by calibration). v1.5.1 adds the **DeterministicReplayThief**
(run in `_replay_demo`, not the A–H table, to avoid corrupting the in-process display): it
PASSes the retired single-RNG scheme and collapses to SUSPECT(calibration) under separated
entropy — proof that **entropy separation is a third, independent necessity** alongside
isolation and calibration.

---

## The dialogue's rules of engagement (so a new session can continue in the same mode)

The collaborator plays a hostile reviewer. Each round they post:
1. **"PREVIOUS ATTACK REPRICING: N%"** — conceding (or not) that the last fix held.
2. **A new attack** with a confidence % and often a concrete exploit + escalation wargame.

The expected response each round:
- Identify the **single load-bearing** flaw (ignore the low-% noise unless cheap).
- **Fix it in code**, keeping the substrate block byte-identical (pin must still verify).
- **Prove it with a run** — add the adversary as a runnable RUN, show before/after.
- **Concede honestly** where the fix only *neutralises* rather than *detects*, and where
  claims are scoped/assumed rather than proven. Several past rounds caught me overclaiming
  in a docstring while the run said otherwise — **keep headers/docstrings in sync with the
  actual run output.**
- **Surface the next load-bearing weakness yourself** and reprice.

Conventions: bump the filename `vNN`, update the banner string AND the module docstring
(reviewers have repeatedly caught stale headers), keep `_SUBSTRATE_PIN` verifying.

---

## Where to go next — trust boundary CLOSED (v1.5.1); verdict RE-CHECKED (v1.6); cutoffs DERIVED + sensor UNIFIED (v1.7)

**v1.7 (done):** the designed round below is implemented, except the excess-lift ceiling (no adversary
needs it). What is left: `trace_weight` is still stipulated; the honest reader is now the exact
envelope (a legitimately more confident reader is flagged), which is a design choice to argue;
and no adversary in the file now shows isolation or entropy separation necessary *on its own*,
because the blame sensor catches both thieves. The natural next attack is a thief that uses stolen
or replayed knowledge only in ways that keep its blame calibration inside the honest null, which
would re-establish (or refute) that isolation and entropy separation are independently necessary.

### The designed v1.7 round (as written before it was built)

**v1.6 (done):** the verdict is re-checked over ≥5 independent isolated runs and reports its own
margin, because one run got the categories wrong ~1% of the time per generator (measured over 200
runs; see the v1.6 row above). The measurement script is the model for the next round: re-run the
verdict path many times and count flips before claiming stability. It is NOT a derivation of the
cutoffs, which stay stipulated; and the AdaptiveCheater sits inside the calibration margin, so the
designed v1.7 below is still the next step. Its adversary already half-exists: a sharpener that keeps
SHARPEN under eps would pass both gates.

v1.5.1 closed the two trust-boundary flaws that survived v1.5 — deterministic replay
(entropy domains now separated; the isolated verdict is genuinely secret, hence statistical)
and the pin-canonicalisation bypass (strict pin-assignment match), and it scoped the
integrity and isolation claims honestly (self-consistency + optional external anchor;
parent-memory isolation, not a sandbox). The remaining weaknesses are about what the harness
still *assumes* rather than *derives*. A v1.7 round addressing items 1–2 below (bootstrapped
gates derived from the honest null + an excess-lift ceiling, and a calibration sensor unified
with the quantity that actually moves blame) was designed in review dialogue but has NOT yet
been implemented as a runnable file — implementing it, with its adversary (a well-calibrated
over-concentrator that hides influence in the trace channels calibration doesn't watch), is
the natural next session.

1. **Stipulated thresholds (the last free parameters).** `eps = 0.02`, `trace_weight`, and
   the calibration margin `_CAL_MARGIN = 0.06` are all hand-set. The honest move is to
   *derive* them — e.g. bootstrap confidence intervals on each metric under the null
   (CleanGenerator / honest baseline) and flag only statistically significant deviations,
   replacing magic constants with calibrated false-positive rates.
2. **Calibration is self-referenced to the honest baseline.** This is principled (calibration
   is bounded away from 0 under blinding) but it means a degraded reference would move the
   gate. And `OVERCONF` is measured on `anomaly_score`; a generator could state a *separate*
   confidence channel. Worth probing whether the confidence target is gameable.
3. **Exchangeability is PROBED, not proven** — single + multivariate distinguishers vs a
   null, both at the floor even on heterogeneous opacity; a stronger learner or a
   draw-asymmetric suite could re-open it.
4. **`SHARPEN`** only catches confidence gated on **side-channel agreement**; a gate on a
   different statistic is not proven to reduce to it.
5. **Integrity is self-consistency, not authenticity** — the pin lives in the file it
   protects; it is tamper-evidence only against an external anchor (`$_RTL_EXPECTED_FILE_PIN`
   / signed tag / protected CI value). And the **worker is not a sandbox** — an allowlisted
   generator runs with the worker user's fs/network/process rights; the HMAC key passes via
   environment (readable by same-user processes, which already have stronger attacks).

(The in-file RESIDUALS block prints the current version of this list on every run.)

---

## Files in this bundle

- `generated_leak_harness_v17_selfcontained.py` — **canonical, run this.**
- `versions/` — full history v0.6 → v1.6, each self-contained and runnable, for
  diffing the evolution of the argument. (v0.6 is the original given starting point.)
- All versions share the identical pinned substrate block.

## Quick start in a new session

```
python3 generated_leak_harness_v17_selfcontained.py        # full report (~2–3 min)
```
(`--worker` is the internal isolation-worker mode; the harness invokes it itself.)

Then: hand v1.7 to the reviewer for repricing, or build the next attack named in "Where to
go next" (a thief that keeps its blame calibration inside the honest null).
