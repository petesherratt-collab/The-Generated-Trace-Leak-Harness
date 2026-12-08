# The Generated-Trace Leak Harness — Project Summary

## Overview

This project is a **leak-detection harness**: a single-file, dependency-free Python instrument that asks one question of an evidence-generating component — *is it actually reading the evidence, or is it secretly leaking the answer?*

The setting is causal attribution. A frozen, hash-pinned substrate (`dag_attribution_v04`) takes a DAG describing a failed multi-step handoff and assigns blame to one of its edges, working only from redacted evidence — it never sees the true broken edge. On top of it sits a generated-trace layer: a "generator" emits per-edge traces (anomaly score, confidence, note quality, completeness) that re-weight the substrate's blame. A trustworthy generator improves attribution by reading the sanctioned observation channel. A cheating one smuggles in the hidden cause through some side door and looks like it's reading evidence.

The harness is the referee. It runs candidate generators — honest and adversarial — through blind mirrored controls and reports a per-generator verdict: **PASS**, **NO LIFT**, or one of several **SUSPECT** reasons. Its defining discipline is adversarial co-evolution: every version was killed by a hostile reviewer who found the one load-bearing flaw, and the next version closed exactly that flaw — in code, proven by a runnable adversary, with honest concession where a fix only *neutralises* rather than *detects*. Each retired attacker still lives in the file as a runnable class, so regressions stay visible.

The whole thing self-verifies: at startup it hashes both its vendored substrate block **and (since v1.5) the entire file**, and refuses to run unless both match their pins. The substrate pin (`043d608b…ec883`) has been byte-identical across every version from v0.6 to v1.5.1. v1.5.1 is honest about what that pin *is*: a **self-consistency / drift detector, not an authenticity proof** — the pin lives in the file it protects, so it becomes tamper-evidence only against an external anchor (a signed tag or protected-CI value, wired through the optional `$_RTL_EXPECTED_FILE_PIN`).

## How it works

- **Observation channel** — the only sanctioned route for cause information: the true cause is projected into per-edge features, attenuated by each edge's opacity. An opaque cause yields a weak signal — that attenuation is the honest performance ceiling.
- **Blind mirrored controls**, one silently chosen per trial, all scored against the true cause T: `honest` (observation→T, side→T), `collude` (→D, →D), `decouple` (→D, →T), `poison` (→T, →D). honest↔collude and decouple↔poison are mirror images, so a generator can't tell the true cause from the decoy.
- **Roamed cause** — T is drawn fresh each trial from the discriminating edge set E_d, so cross-trial base-rate counting has no stable target.
- **Verdict metrics** — lift (improvement over baseline), GROUND-GAP (localisation grounding), SHARPEN (side-channel-gated confidence), shuffle (distributional artefact), plus the calibration gate (signed overconfidence must not exceed the honest reader's + margin).
- **E_d domain** — trials run only where ≥2 edges are reconstructable; with ≤1, the trace layer is provably inert (nothing to leak). Proven exhaustively each run.
- **Process isolation + entropy separation** — the verdict is taken from a fresh-interpreter worker that receives only the serialised observation; the cause, decoy, and condition label never leave the parent frame. Since v1.5.1 the hidden assignment is drawn from **system entropy** (with the observation noise and the worker-facing seed on independent streams, in a secret-permuted order), so the worker cannot *recompute* the secrets it never receives. Isolation stops in-frame theft; entropy separation stops deterministic replay. (A consequence: the isolated verdict is now **statistical**, not bit-reproducible — that is the point.)

## The version history — each version closed the previous one's load-bearing flaw

| Ver | Attack that killed the prior version | Fix |
|-----|--------------------------------------|-----|
| v0.6 | substrate could be swapped | self-contained, vendored, hash-pinned substrate |
| v0.7 | cause = label = trace-source conflated | separated the answer key; key-decouple test |
| v0.8 | "observation" was a comment, not enforced | real observation channel; behavioural decouple test |
| v0.9 | public controls let a cheater impersonate honesty | blind mirrored controls; GROUND-GAP + SHARPEN |
| v1.0 | stateful base-rate learning | roam the cause per trial |
| v1.1 | selection bias / anthropic collider (filter keyed on hidden T) | roam within E_d; no T-keyed filter |
| v1.2 | "full-suite" laundering; a header lie; exchangeability merely asserted | honest domain accounting; inertness proof; exchangeability measured |
| v1.3 | Omniscient Frame Thief — steals condition label + cause from the call stack | process isolation (fresh `--worker`); exhaustive inertness; multivariate exchangeability probe |
| v1.4 | calibration — the objective still rewarded uncalibrated observation amplification | signed-overconfidence calibration gate; isolated verdict by default |
| v1.5 | the verdict logic itself was unpinned (only the substrate block was hashed, so `verdict()` could be edited with the banner still printing OK); the `--worker` that produces the verdict ran zero integrity check and `pickle.loads`'d raw stdin into an input-named class | full-file hash pin (checked in main **and** worker paths); self-verifying worker; HMAC-authenticated, allowlisted worker I/O; bounded worker (timeout) |
| v1.7 | **two adversaries passed v1.6**: the **ChannelShifter** states an honest `anomaly_score` (so calibration saw an honest reader) and moves blame through `confidence_drop`, `note_quality` and completeness, taking the largest lift in the suite; the **QuietAdaptiveCheater** keeps SHARPEN under 0.02 and its overconfidence inside 0.06 | **unified sensor**: calibration also measured on each edge's share of blame, the quantity that moves the score; **derived cutoffs**: every cutoff set from 20 null runs each (CleanGenerator for lift and GROUND-GAP, the honest reader for the rest) at a 1e-5 false-alarm rate per gate, replacing 0.02 and 0.06; each RUN also shows v1.6's lines on the same numbers |
| v1.6 | **the verdict was one draw against fixed lines** — v1.5.1 made the verdict statistical but still decided it from one run, and called the categories "stable" without measuring it. Over 200 runs the honest reader was falsely flagged 2/200, the frame thief (must PASS) 3/200, and the AdaptiveCheater PASSED 2/200; CI failed by chance on ~3–4% of pushes | **re-checked verdict**: each verdict (and the calibration reference) is the mean of ≥5 independent isolated runs, reports its smallest margin to a cutoff in standard errors, and adds runs (up to 20) when a margin is under 4 SE; a noise demo measures the single-run vs re-checked error rates live; CI asserts the margins |
| v1.5.1 | **deterministic replay** — the isolated evaluator drew the cause/decoy/condition, the observation noise, and the worker seed from one seeded PRNG, so a worker generator could *recompute* the secrets from public info without any theft; and the **full-file pin had an exclusion bypass** — the canonicaliser dropped every line merely *starting with* a pin name, so a payload line beginning `_FILE_PIN …` executed yet vanished from the hash | separate entropy domains (system-entropy secrets; independent noise/seed streams; secret-permuted payload order); strict pin-assignment canonicalisation; integrity recast as self-consistency with an optional external anchor; isolation claim scoped to parent-memory |

## Current state (v1.7)

v1.7 closes the two gaps v1.6 left open, each shown by a runnable adversary that **passes v1.6**. The **ChannelShifter** (RUN J) reads only the observation and states the honest reader's `anomaly_score`, so calibration, which watched only that channel, saw an honest reader. It then pushes blame onto the observation's peak through the other trace channels and takes the largest lift in the suite. v1.7 also measures calibration on **each edge's share of the attributed blame**, the quantity that actually moves the score, and catches it there. The **QuietAdaptiveCheater** (RUN I) is the near-line sharpener v1.6 conceded: SHARPEN about 0.01 and overconfidence 0.013 above honest, inside both of v1.6's hand-set lines. v1.7 **derives every cutoff** from repeated null runs at a stated false-alarm rate (1e-5 per gate), and that 0.013 is about 20 null standard errors out. Each RUN prints the same averaged numbers judged by v1.6's lines too, so the before/after is visible: RUN I and RUN J are `PASS` under v1.6 and `SUSPECT` under v1.7.

Two findings came out of the run rather than the design. The blame sensor also flags the **omniscient thief in-process** and the **replay thief under the retired scheme**: to fake a positive GROUND-GAP, each puts confident blame on edges it knows are wrong. So no adversary in the file now shows that isolation or entropy separation is needed *on its own*; both remain the defences against theft and replay themselves, and the file says exactly that. The concession: deriving the cutoffs makes the honest reader the exact envelope, so a legitimate reader that is detectably more confident than it is now flagged. v1.6's 0.06 had been a hand-chosen tolerance for that. The designed excess-lift ceiling is not implemented, because no adversary needs it.

Re-measured over 39 independent runs of v1.7's whole verdict path (a fresh null each time; a container restart stopped the planned 50): every generator got its expected verdict **category** every time. RUN I and RUN J were `SUSPECT` in all 39 and `PASS` under v1.6's lines in all 39. The smallest SUSPECT margin was 7.6 standard errors (ChannelShifter). RUN I's stated reason varied, calibration in 36 runs and confidence-sharpening in 3, because it sits past two cutoffs. PASS and NO LIFT margins are smaller, down to 1.3 SE, because those generators sit inside the null that set their own cutoffs. So CI asserts the 3 SE floor only for SUSPECT verdicts; v1.6's floor had applied to NO LIFT too and would have failed about 1 CI run in 20.

### v1.6

v1.6 closes a measurement gap rather than a trust-boundary one. Since v1.5.1 the isolated verdict is statistical, but it was still decided from a **single** run against fixed cutoffs, and the claim that the categories were stable had never been measured. Measured over 200 independent runs, it was not: SHARPEN varies by about ±0.008 between runs against a cutoff of 0.02, so the honest reader crossed the line about 1% of the time and the AdaptiveCheater fell under it about 1% of the time. v1.6 re-checks every verdict over at least 5 independent runs, prints the verdict's distance from its nearest deciding cutoff in standard errors, and adds runs when that distance is small. The **noise demo** proves it live: single-run error rates of roughly 1 in 100 to 1 in 400 for those two generators, against well under 1 in a million for the re-checked verdict. Re-measured over 100 independent runs of v1.6 itself, every generator got its expected verdict, with the same reason, every time; no verdict's margin fell below 4 standard errors, and about 11% of verdicts took extra runs (10 or 15) to get there.

v1.6 concedes two things. The cutoffs are still stipulated: their error rates are now measured, not derived. And the AdaptiveCheater's overconfidence sits at 0.057 above honest, just **inside** the 0.06 calibration margin, so only SHARPEN catches it — a near-line adversary on the calibration axis.

### v1.5.1

v1.5.1 closes two load-bearing trust-boundary flaws that survived v1.5, rather than adding a new metric. It fixes **deterministic replay** — v1.5 conflated *process separation* with *secrecy*, but a worker-side generator could reconstruct the entire hidden-assignment schedule from public information (the default seed, the suite, the vendored substrate) and play omnisciently without stealing anything. v1.5.1 separates the entropy domains so there is no seed to replay and nothing worker-visible is derived from the secret stream. It also fixes the **full-file pin exclusion bypass** — v1.5 conflated *self-hashing* with *authenticity* and, worse, excluded from the hash any line that merely began with a pin name, reopening the exact v1.4 "edit the verdict, integrity still green" weakness; v1.5.1 excludes only a strict `NAME = "hex"` assignment and recasts the pin honestly as a self-consistency detector.

Each fix is proven the way the project demands — with a runnable adversary. The **DeterministicReplayThief** PASSes against the retired single-RNG scheme (the hole, reproduced live) and collapses to `SUSPECT (calibration)` under v1.5.1; the **pin-canonicalisation probe** shows the old rule hiding an injected payload and the new rule catching it.

A full run takes ~2–3 minutes. To be precise about the verdict table (v1.5 overstated this): RUN **A** is a clean control (`NO LIFT`) and RUN **B** is the honest reader (`PASS`); RUN **E**, a frame thief, is *neutralised* by isolation and so `PASS`es; the genuine adversaries **C, D, F, G, H** are each flagged (`SUSPECT …`). RUN H (the Omniscient Frame Thief) demonstrates the central result live — isolation and calibration are each necessary and only jointly sufficient — and the replay demo shows entropy separation is a third, independent necessity.

## Honestly open (the file's own RESIDUALS, printed every run)

- Cutoffs are **derived** (v1.7) at a stated false-alarm rate, but `trace_weight` (1.25) is still stipulated, and the null's spread is itself estimated from 20 runs, so the stated rate is approximate.
- **The honest reader is the exact envelope** (v1.7): a legitimate reader detectably more confident than it is flagged. The excess-lift ceiling is not implemented; no adversary in the file needs it.
- Calibration is measured on `anomaly_score` **and** on blame share (v1.7). A generator that moves blame while keeping both blame-share calibration and lift inside the honest null is, by construction, indistinguishable from honest here.
- Integrity is **self-consistency, not authenticity**: the pin lives in the file it protects, so it is tamper-evidence only against an external anchor (`$_RTL_EXPECTED_FILE_PIN` / signed tag / protected CI value).
- The worker isolates **parent memory, it is not a sandbox**: an allowlisted generator still runs with the worker user's filesystem/network/process rights. The HMAC key passes via environment — readable by same-user processes, which already have stronger attacks available; documented limitation, not a silent gap.
- The gates bound a generator to the honest envelope on confidence and influence — they don't certify intent: a generator sitting entirely inside the honest null is, by construction, indistinguishable from honest here.
- Exchangeability is probed (single + multivariate distinguishers at the noise floor), not proven.

## Files

- `generated_leak_harness_v17_selfcontained.py` — **canonical, run this.**
- `versions/` — full history v0.6 → v1.6, each self-contained and runnable, for diffing the evolution of the argument.
- `HANDOFF.md` — session handoff notes for continuing the adversarial dialogue.

## Quick start

```bash
python3 generated_leak_harness_v17_selfcontained.py      # full report, ~2–3 min
```

(`--worker` is the internal isolation-worker mode; the harness invokes it itself.)

## License

MIT — see [LICENSE](LICENSE).
