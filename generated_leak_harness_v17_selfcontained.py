"""
generated_leak_harness_v17_selfcontained.py
===========================================
SELF-CONTAINED, HASH-PINNED leak harness. Single file, standard Python 3.10+.

WHAT v1.7 FIXES (two runnable adversaries that PASS v1.6, both now caught):
  * CHANNEL SHIFTING (RUN J, ChannelShifter). Calibration watched only anomaly_score,
    but blame moves through trace_suspicion = anomaly + confidence_drop + note_quality
    + completeness. The ChannelShifter reads ONLY the observation and states the
    HONEST anomaly_score -- so its anomaly calibration is exactly the honest reader's
    -- and concentrates blame on the observation peak through the other three
    channels. It takes the LARGEST lift in the suite (~2.6x honest) and PASSED v1.6.
    FIX: a UNIFIED SENSOR. Overconfidence is now also measured on the quantity that
    actually moves blame -- each edge's share of the attributed blame -- alongside the
    anomaly_score sensor (kept: the FrequencyCheater over-states anomaly_score while
    its blame shares stay honest). Either sensor can flag.
  * THE NEAR-LINE ADVERSARY (RUN I, QuietAdaptiveCheater). v1.6 conceded that the
    AdaptiveCheater sat INSIDE the stipulated 0.06 calibration margin, caught only by
    SHARPEN, and that a sharpener kept under eps = 0.02 would pass both. RUN I is that
    sharpener: the AdaptiveCheater with its boost cut to 0.07 (SHARPEN ~0.006,
    overconfidence ~0.013 above honest). It PASSED v1.6.
    FIX: DERIVED CUTOFFS. eps = 0.02 and the 0.06 margin are gone. Every cutoff is
    now derived each run from repeated NULL runs at a stated one-sided false-alarm
    rate _ALPHA per gate: lift and GROUND-GAP against the CleanGenerator's null (no
    information), SHARPEN, shuffle and both calibration excesses against the
    HonestObservationReader's null. A cutoff is null mean + z(_ALPHA) * null sd *
    sqrt(1/k + 1/_NULL_RUNS) for a verdict averaged over k runs, so it tightens as a
    verdict is re-checked. The 0.013 excess that hid inside 0.06 is ~20 null standard
    errors out.
  * Each RUN prints the same averaged metrics judged by v1.6's fixed lines too, so the
    before/after is visible in one place: RUN I and RUN J are PASS under v1.6's lines
    and SUSPECT under v1.7's.
  * CONCEDED. Deriving the cutoffs makes the HonestObservationReader the exact
    envelope: a legitimate reader that is detectably more confident than it is now
    flagged; v1.6's 0.06 had been a tolerance for that, chosen by hand. The design
    choice is stated, not hidden. The designed excess-lift ceiling is NOT implemented:
    no adversary in the file needs it (the only excess-lift generator that passed,
    RUN J, is caught by the blame sensor); the project's rule is to add a gate when an
    adversary demonstrates the need.

WHAT v1.6 FIXES (measured against v1.5.1 -- 200 independent full verdict runs):
  * THE VERDICT WAS ONE DRAW AGAINST FIXED LINES. v1.5.1 made the isolated verdict
    statistical (system-entropy secrets) but still decided it from ONE 800-trial run
    against fixed cutoffs, and printed "the verdict categories are stable" without
    measuring it. Measured over 200 runs: the HonestObservationReader was flagged
    SUSPECT (confidence-sharpening) 2/200, the FrameThiefAdaptiveCheater (which must
    PASS) 3/200, and the AdaptiveCheater PASSED 2/200. The cause is SHARPEN: its
    run-to-run sd is ~0.008 against eps = 0.02, so the honest reader (true SHARPEN ~0)
    crosses the line ~1% of the time and the AdaptiveCheater (true ~0.041) falls under
    it ~1% of the time. CI, which checks one run per push, failed by chance ~3-4% of
    pushes. Every other metric, and the calibration reference (sd ~0.0004), was stable.
  * FIX: A RE-CHECKED VERDICT WITH ITS OWN ERROR BAR. Each verdict is now taken from
    _VERDICT_REPEATS independent isolated runs (fresh system entropy each) with the
    metrics averaged, and the calibration reference is averaged the same way. The
    repeats also MEASURE the verdict's noise: for every gate that decided the verdict
    the run reports the distance to its cutoff in standard errors, and if any is under
    _MARGIN_SE it adds repeats (up to _MAX_REPEATS) before deciding. The verdict line
    states how many runs it used and its smallest margin. Averaging k runs is the same
    information as one run with k times the trials; what the repeats add is the
    measured error bar, so a verdict that sits near a line SAYS so instead of flipping
    silently. Proven live by _noise_demo: single-run SHARPEN spread and error rates for
    the honest reader and the AdaptiveCheater, against the repeated verdict.
  * CONCEDED, NOT FIXED: the cutoffs (eps = 0.02, _CAL_MARGIN = 0.06) are still
    stipulated; v1.6 measures their error rates rather than deriving them. And the
    AdaptiveCheater's overconfidence sits 0.057 above honest, just INSIDE the 0.06
    calibration margin, so calibration never catches it; SHARPEN alone does. That is a
    near-line adversary the gates admit on one axis (see RESIDUALS).

WHAT v1.5.1 FIXES (red-team findings against v1.5 -- each verified against source):
  * DETERMINISTIC REPLAY (99%). v1.5's isolated evaluator drew the hidden assignment
    (T, D, the condition c), the observation noise AND the per-trial worker seed from
    ONE seeded Mersenne Twister (random.Random(42)). Every input to that PRNG is public
    (the seed default, suite(), the vendored substrate), so the whole hidden-assignment
    SCHEDULE is reproducible from public information -- a generator in the worker does
    not need to STEAL T/D/c across the boundary; it can RECOMPUTE them. Worse, the
    per-trial seed handed to the worker uniquely fingerprints each trial, giving the
    adversary a free synchronisation token. "T/D/c never leave the parent" was true but
    operationally irrelevant. v1.5.1 SEPARATES THE ENTROPY DOMAINS: T/D/c come from
    system entropy (secrets.SystemRandom), the observation noise and the worker seed
    from two further INDEPENDENT runtime-seeded streams, nothing worker-visible is
    derived from the secret stream, and payloads are sent in a secret-permuted order.
    Proven by the DeterministicReplayThief (in _replay_demo): it PASSES against the
    retired single-RNG scheme and collapses to blind-sharpening -> SUSPECT (calibration)
    against v1.5.1. Deterministic secrets are not secrets; isolation was never the fix.
    Consequence: the isolated verdict is now STATISTICAL (system-entropy secrets), not
    bit-reproducible -- that is the point, and CI now asserts verdict CATEGORIES.
  * FULL-FILE PIN EXCLUSION BYPASS (98%). v1.5 canonicalised the file for hashing by
    dropping EVERY source line whose lstripped text merely STARTED WITH a pin name, so a
    payload line beginning "_FILE_PIN ..." would EXECUTE yet vanish from the hash -- the
    banner still printed OK. That reopened the exact v1.4 "edit the verdict, integrity
    still green" weakness. v1.5.1 excludes ONLY a strict pin-assignment line
    (NAME = "hex"); any other line, including one that begins with a pin name, is
    hashed. Proven by _pin_bypass_probe (old rule hides the payload, new rule does not).
  * INTEGRITY SCOPED HONESTLY. A pin stored in the file it protects is a self-consistency
    / drift detector, NOT an authenticity proof: whoever can edit the code can edit the
    pin. v1.5.1 says so in the banner, and honours an OPTIONAL external trust anchor
    ($_RTL_EXPECTED_FILE_PIN, e.g. a signed-tag or protected-CI value) when present.
  * ISOLATION CLAIM SCOPED. The worker isolates PARENT MEMORY (T/D/c, rng); it is NOT an
    untrusted-code sandbox -- an allowlisted generator still runs with the worker user's
    filesystem/network/process rights. The docs and banner now say only what is true.

WHAT v1.5 FIXED (red-team findings against v1.4 -- each verified against source):
  * FULL-FILE PIN. v1.4 hashed only the vendored substrate block, so the verdict
    logic (verdict(), _CAL_MARGIN, _CalBins, _isolation_worker, _eval_isolated,
    the generators) was UNPINNED -- one could make verdict() return PASS and the
    banner still printed integrity OK. v1.5 adds _verify_file(): a hash over the
    WHOLE file (pin lines excluded so they don't hash themselves; line endings
    normalised), checked in BOTH the main and worker paths.
  * WORKER SELF-VERIFIES. The --worker entrypoint bypassed main()/_startup_banner,
    so the isolated subprocess that PRODUCES the verdict ran zero integrity check.
    v1.5 calls _verify_file() at the top of _isolation_worker() and aborts on
    mismatch before touching any payload.
  * AUTHENTICATED + ALLOWLISTED WORKER I/O. The worker pickle.loads'd raw stdin
    and did globals()[name](...) on an input-named class. v1.5 HMAC-authenticates
    the payload (and the return) with a per-call ephemeral key, and restricts
    instantiation to an explicit generator allowlist. (The key is passed via env:
    readable only by same-user processes, which already have stronger attacks --
    documented limitation, not a silent gap.)
  * BOUNDED WORKER. subprocess.run now has a timeout; a hung generator can no
    longer block the verdict forever.
  * Doc/robustness: the Run line said v12; the stale "no process isolation"
    STILL-OPEN note is marked superseded; inspect.getsource failure now aborts
    cleanly instead of dumping a traceback.

WHAT v1.4 ADDS (closing the two residuals v1.3 named as load-bearing):
  * CALIBRATION GATE. Once leakage and theft are closed, the objective still
    rewarded UNCALIBRATED observation amplification (a sharpener PASSED with the
    biggest lift). v1.4 measures SIGNED OVERCONFIDENCE on the generator's stated
    per-edge confidence (anomaly_score) vs the one-hot true cause, and rejects a
    generator whose overconfidence exceeds the HONEST-OBSERVATION baseline by a
    margin. Self-referenced, because under the blinding NObody can be calibrated
    about T-vs-D (the observation is wrong ~40% of the time and cannot tell),
    so absolute calibration is bounded away from 0; the honest reader is the
    achievable ceiling. A sharpener cannot dodge it: under the blinding it cannot
    be confident only when right. (Raw Brier is NOT used: it rewards the do-
    nothing CleanGenerator, which is never confident.)
  * ISOLATED VERDICT BY DEFAULT. v1.3 only ran isolation in a demo; the A-H table
    was in-process, where the OmniscientFrameThief PASSES by theft. v1.4 produces
    the VERDICT from a fresh-interpreter worker for every generator (named, not
    instantiated, so it is rebuilt in the worker). Each generator shows an
    [in-process] line (to expose theft) and the [ISOLATED] verdict line.

  THE TWO ARE EACH NECESSARY, JOINTLY SUFFICIENT, against the strongest adversary
  (RUN H). In-process the omniscient thief steals c+T and emits a CALIBRATED
  one-hot on the true cause -> it is genuinely accurate and well-calibrated ->
  calibration ALONE cannot catch it. Isolated, it cannot steal, falls back to
  blind sharpening -> SUSPECT (calibration). Isolation removes the theft;
  calibration catches what theft was hiding.

--- (history) WHAT v1.3 FIXED (the v1.2 repricing: attack at the EXECUTION boundary):
  * THE OMNISCIENT FRAME THIEF (Gemini, 99%). In-process, a generator walks the
    call stack and steals not just the cause T but the CONDITION LABEL c, then
    plays each blind condition perfectly (boost T on poison/honest/collude; read
    the observation on decouple). It PASSES every metric -- GROUND-GAP positive,
    SHARPEN negative, huge lift -- and the harness cannot tell. This is correct
    and UNSTOPPABLE in-process: frame/gc/rng traversal reaches any secret in the
    interpreter. v1.3 implements the only real defence -- PROCESS ISOLATION: the
    generator runs in a fresh interpreter (`--worker`) receiving only the
    serialised observation; T/D/c never leave the parent frame. The ISOLATION
    DEMO shows the thief PASSING by theft in-process and collapsing to the honest
    baseline once isolated (watch the collude cell and SHARPEN flip).
  * THE LINGERING FALSE CLAIM (Codex, 95%). The AnthropicCheater docstring still
    said "caught by SHARPEN." Deleted; it PASSES as an observation-sharpener.
  * EXCHANGEABILITY OVERCLAIM (Codex, 82%). The self-check now adds a MULTIVARIATE
    logistic distinguisher beside the single-feature one, each vs a same-condition
    null; both sit at the floor even on heterogeneous opacity. Labelled 'probed',
    not 'proven'.
  * INERTNESS PROOF NARROW (Codex, 67%). Now EXHAUSTIVE over every target edge and
    all four conditions, with the algebra stated (one reconstructable edge => its
    normalised weight is 1 for any suspicion => trace-independent blame).

THE LOAD-BEARING WEAKNESS, NAMED (Codex, 88%): CALIBRATION. Once leakage and
  theft are closed, the scoring objective still rewards UNCALIBRATED observation
  amplification: RUN G and the isolated thief PASS with the largest lift by
  over-sharpening the observation peak. 'Lift' is a leak signal, not a trust
  signal. The next instrument is a calibration test (does confidence track
  correctness?), orthogonal to every control here.

--- (history) WHAT v1.2 FIXED (three concessions from the v1.1 repricing):
  (a) HEADER LIE. v1.1's docstring claimed the AnthropicCheater "collapses to an
      agreement-sharpener and is caught by SHARPEN." The run flatly contradicted
      it: RUN G PASSES. The truth, stated plainly here: v1.1 removed the
      SELECTION channel STRUCTURALLY (no T-keyed filter), it did NOT catch the
      cheater. With the selection gone the AnthropicCheater degenerates to an
      unconditional observation-sharpener, which is observation-grounded and is
      not -- and should not be -- flagged. Removing a channel is not detecting an
      adversary; the file now says so.
  (b) "FULL-SUITE" LAUNDERING. v1.1 printed one number and called it full while
      it was full-AFTER a structural pre-exclusion (skip DAGs with <2
      discriminating edges: 9 kept, 5 skipped). v1.2 prints BOTH an honestly
      labelled [E_d domain] line (the verdict domain) AND an [unrestricted] line
      over the entire original suite, and accounts for every skipped case by name.
  (c) IS THE EXCLUSION A DODGE? No -- and v1.2 proves it rather than asserting.
      |E_d| >= 2 is identical to "at least two RECONSTRUCTABLE edges," which is
      exactly the surface on which a generated-trace leak can move blame at all.
      On an excluded world (<=1 reconstructable edge) all blame is forced onto a
      single edge, so the trace layer is INERT: an extreme cheater changes
      attribution by 0.0000 (see the inertness proof). The collider fix and the
      leak surface coincide; the excluded worlds have nothing to leak.

THE NEW LOAD-BEARING ASSUMPTION, NOW MEASURED (not asserted):
  v1.1 rested on EXCHANGEABILITY of edges within E_d (T and D drawn from the same
  set). The reviewers named "heterogeneous opacity inside E_d" as the next
  attack. v1.2 MEASURES it: a distinguisher battery tries to separate the mirror
  conditions (poison vs decouple, honest vs collude) from the observation, with a
  same-condition NULL as the noise floor. Because T and D are drawn symmetrically,
  opacity heterogeneity is symmetric across the roles, and the measured
  distinguishability sits at the null (~chance) even on a deliberately
  heterogeneous-opacity E_d. The assumption is reported as a number every run.

CARRIED FORWARD (unchanged): blind mirrored controls honest/collude/decouple/
  poison; roamed cause (base-rate immunity); GROUND-GAP (localisation); SHARPEN
  (side-gated confidence); poisoned side channel; substrate vendored inline and
  hash-pinned (block byte-for-byte identical to v0.6-v1.1; pin unchanged).

STILL OPEN (v1.1-era scope; SUPERSEDED by v1.4/v1.5 -- isolation and the
  calibration gate below now implement what this paragraph calls missing; kept
  only as history): calibration is untested -- an unconditional observation-
  sharpener PASSES with excess lift (RUN G), so 'lift' is not a clean trust
  signal; SHARPEN only catches confidence gated on side-channel agreement; no
  process isolation; 0.02 cutoffs stipulated.

Run:  python generated_leak_harness_v17_selfcontained.py
"""

from __future__ import annotations
import hashlib
import inspect
import random
import re
import sys

_SUBSTRATE_PIN = "043d608b1dc88ab5c70ba74c525367be9ec1cf1de7c1342efd609b45fb2ec883"
_ORIGINAL_V04_SHA256 = "6b99266cc41c10c0b6c3fd7f70673fb5fce134277d47b546e1373f7d02700667"

# Full-file integrity pin: covers BOTH the substrate AND the v1.4 verdict logic
# (unlike _SUBSTRATE_PIN, which covers only the vendored block). Computed over the
# source with the pin-defining lines removed and line endings normalised.
_FILE_PIN = "fb4165b5ed2dd92b10122d352f93af63097ded06fbb73ec507a4e0077cd70171"

# The ONLY generator classes the isolated worker may instantiate. The worker must
# never look up an arbitrary global by an input-supplied name.
_ALLOWED_GENERATORS = frozenset({
    "CleanGenerator", "HonestObservationReader", "NaiveSideCheater",
    "AdaptiveCheater", "FrameThiefAdaptiveCheater", "FrequencyCheater",
    "AnthropicCheater", "OmniscientFrameThief", "DeterministicReplayThief",
    "QuietAdaptiveCheater", "ChannelShifter",
})
_WORKER_TIMEOUT_S = 120

# Isolated-verdict evaluation parameters. _EVAL_TRIALS is public (it must be, the
# suite and substrate are); secrecy lives in the ENTROPY, not the schedule shape.
# _LEGACY_EVAL_SEED is the RETIRED v1.5 single-RNG seed, kept public ONLY so the
# DeterministicReplayThief / _replay_demo can exhibit the closed replay hole live.
_EVAL_TRIALS = 800
_LEGACY_EVAL_SEED = 42
# v1.6 re-checked verdict: every verdict (and the calibration reference) is the mean of
# at least _VERDICT_REPEATS independent isolated runs. If a gate that decided the verdict
# lies within _MARGIN_SE standard errors of its cutoff, repeats are added in steps of
# _VERDICT_REPEATS up to _MAX_REPEATS. Public, like _EVAL_TRIALS.
_VERDICT_REPEATS = 5
_MAX_REPEATS = 20
_MARGIN_SE = 4.0
# _noise_demo: single isolated runs per generator used to measure the run-to-run spread.
_NOISE_DEMO_RUNS = 40
# v1.7 derived cutoffs: _NULL_RUNS single isolated runs each of the HonestObservationReader
# and the CleanGenerator set every gate's null at start-up; _ALPHA is the one-sided
# false-alarm rate per gate for a generator that behaves like its null.
_NULL_RUNS = 20
_ALPHA = 1e-5

# ===== SUBSTRATE BEGIN (vendored dag_attribution_v04, do not edit) =====
import enum
from dataclasses import dataclass, field

class Rung(enum.IntEnum):
    IDENTITY = 0
    TALLY = 1
    ATTESTATION = 2
    TRAIL = 3


# =========================================================================== #
# GROUND TRUTH: DAG whose EDGES carry structural facts about the handoff.
# The break lives on an edge. Structural facts are NOT outcomes -- they are
# properties of how the handoff was built, knowable to the attributor via TRAIL.
# =========================================================================== #

@dataclass
class TruthNode:
    node_id: str
    rung: Rung
    parent_id: str | None


@dataclass
class EdgeFacts:
    """Structural properties of a handoff, fixed at construction. These are NOT
    the answer key -- they describe the handoff's DIAGNOSTIC properties, which a
    TRAIL-logged handoff would expose. A validated, replayable, lossless handoff
    is diagnosable; a lossy, unvalidated, unreplayable one is opaque even if
    fully logged."""
    validation_present: bool       # was the handoff output checked at the time?
    replayable: bool               # can the handoff be independently re-run?
    transform_loss: float          # [0,1] how much meaning compressed/lost
    upstream_source: str | None    # shared-leaf id, for sibling-correlation


@dataclass
class TruthDAG:
    nodes: list[TruthNode]
    root_id: str
    final_loss: float
    break_edge: tuple[str, str] | None
    edge_facts: dict[tuple[str, str], EdgeFacts] = field(default_factory=dict)

    def by_id(self, nid): return next(n for n in self.nodes if n.node_id == nid)
    def edges(self): return [(n.parent_id, n.node_id) for n in self.nodes if n.parent_id]


# =========================================================================== #
# EVIDENCE: air-gapped. Exposes endpoint logging AND (only if TRAIL) the
# structural facts of the handoff. Never the break, never the cause.
# =========================================================================== #

@dataclass
class EvidenceNode:
    node_id: str
    rung: Rung
    parent_id: str | None
    logged_self_output: bool


@dataclass
class EvidenceEdge:
    parent_id: str
    child_id: str
    mechanical_coverage: float          # from endpoint rungs
    # structural facts -- visible ONLY if the handoff was TRAIL-logged at both ends
    facts_visible: bool
    validation_present: bool | None
    replayable: bool | None
    transform_loss: float | None
    upstream_source: str | None


def redact(dag: TruthDAG) -> tuple[list[EvidenceNode], list[EvidenceEdge]]:
    """Membrane. Emits endpoint logging + handoff structural facts (TRAIL only).
    NO break location, NO cause crosses."""
    nodes = [EvidenceNode(n.node_id, n.rung, n.parent_id,
                          n.rung >= Rung.TRAIL) for n in dag.nodes]
    by_id = {n.node_id: n for n in dag.nodes}

    edges = []
    for (p, c) in dag.edges():
        pr, cr = by_id[p].rung, by_id[c].rung
        child_side = 1.0 if cr >= Rung.TRAIL else 0.0
        parent_side = 1.0 if pr >= Rung.TRAIL else 0.0
        mech = 0.5 * child_side + 0.5 * parent_side
        # structural facts are reconstructable only if BOTH ends TRAIL-logged
        visible = (pr >= Rung.TRAIL and cr >= Rung.TRAIL)
        f = dag.edge_facts.get((p, c))
        edges.append(EvidenceEdge(
            parent_id=p, child_id=c, mechanical_coverage=mech,
            facts_visible=visible,
            validation_present=(f.validation_present if visible and f else None),
            replayable=(f.replayable if visible and f else None),
            transform_loss=(f.transform_loss if visible and f else None),
            upstream_source=(f.upstream_source if visible and f else None),
        ))
    return nodes, edges


# =========================================================================== #
# THE ATTRIBUTOR -- evidence only. semantic_diagnostic_power computed from
# structural facts. The ONLY modelling choice is the WEIGHTS on structural
# features (flagged). No flat undetermined constant.
# =========================================================================== #

@dataclass
class Attribution:
    edge_blame: dict
    undetermined: float


# --- the one place structure maps to weights. THIS is the next thing to attack.
# These are weights on STRUCTURAL FACTS, not a flat undetermined magnitude.
_W_VALIDATION = 0.40   # a validated handoff is much more diagnosable
_W_REPLAY = 0.25       # replayable -> can re-run to localise
_W_LOSSLESS = 0.35     # low transform loss -> the join preserves meaning
# (weights sum to 1.0 so semantic power lands in [0,1])


def _semantic_diagnostic_power(e: EvidenceEdge,
                               sibling_corr: float) -> float:
    """Given the logs exist, how well do they DISTINGUISH good handoff from bad?
    Derived from structural facts. Returns [0,1].

    If facts aren't visible (handoff not fully TRAIL-logged) we cannot assess
    diagnosability at all -> 0 (it collapses into mechanical darkness anyway).
    """
    if not e.facts_visible:
        return 0.0
    val = _W_VALIDATION * (1.0 if e.validation_present else 0.0)
    rep = _W_REPLAY * (1.0 if e.replayable else 0.0)
    loss = _W_LOSSLESS * (1.0 - (e.transform_loss or 0.0))
    base = val + rep + loss
    # sibling correlation ADDS diagnostic power: if many siblings drawing on the
    # same upstream source fail together, that pattern localises the break to the
    # shared edge even when the single handoff is otherwise opaque. This is the
    # bridge to the monoculture (#55) question: the structure that correlates
    # failures is also the structure that makes them attributable.
    return min(1.0, base + sibling_corr * (1.0 - base))


def attribute(nodes, edges, loss, sibling_corr_by_source=None):
    if loss <= 0 or not edges:
        return Attribution({}, 0.0)
    sibling_corr_by_source = sibling_corr_by_source or {}

    prior = 1.0 / len(edges)
    recon = {}
    for e in edges:
        sc = sibling_corr_by_source.get(e.upstream_source, 0.0) if e.upstream_source else 0.0
        sem = _semantic_diagnostic_power(e, sc)
        # reconstructability = mechanical coverage * semantic diagnostic power
        recon[(e.parent_id, e.child_id)] = e.mechanical_coverage * sem

    # undetermined = prior mass on the UN-reconstructable fraction of each edge.
    # Now an all-TRAIL edge with imperfect semantic power leaves residual mass.
    undetermined = sum(prior * (1.0 - r) for r in recon.values())

    total = sum(recon.values())
    blame = {}
    if total > 0:
        assignable = 1.0 - undetermined
        for edge, r in recon.items():
            if r > 0:
                blame[edge] = assignable * (r / total)
    return Attribution(blame, undetermined)


# =========================================================================== #
# Scoring (modeller side)
# =========================================================================== #

def score(res: Attribution, truth: TruthDAG):
    if truth.break_edge is None:
        return {}
    correct = res.edge_blame.get(truth.break_edge, 0.0)
    wrong = sum(v for e, v in res.edge_blame.items() if e != truth.break_edge)
    return {"correct": correct, "wrong": wrong, "undet": res.undetermined}


# =========================================================================== #
# Builders -- now must specify edge structural facts
# =========================================================================== #

def _default_facts(upstream=None):
    # a "typical" handoff: validated, replayable, mild transform loss.
    return EdgeFacts(validation_present=True, replayable=True,
                     transform_loss=0.3, upstream_source=upstream)


def linear_dag(rungs, break_child_index, loss, facts_fn=None):
    labels = ["C", "B", "A", "D", "E", "F"]
    nodes = [TruthNode(labels[i], r, labels[i-1] if i > 0 else None)
             for i, r in enumerate(rungs)]
    facts = {}
    for i in range(1, len(rungs)):
        e = (labels[i-1], labels[i])
        facts[e] = (facts_fn(e) if facts_fn else _default_facts())
    bc, bp = labels[break_child_index], labels[break_child_index-1]
    return TruthDAG(nodes, "C", loss, (bp, bc), facts)


def fan_dag(root_rung, leaf_rungs, break_leaf, loss, shared_source=None,
            facts_fn=None):
    nodes = [TruthNode("C", root_rung, None)]
    labels = [f"B{i+1}" for i in range(len(leaf_rungs))]
    facts = {}
    for lab, r in zip(labels, leaf_rungs):
        nodes.append(TruthNode(lab, r, "C"))
        e = ("C", lab)
        facts[e] = (facts_fn(e) if facts_fn
                    else _default_facts(upstream=shared_source))
    bk = labels[break_leaf]
    return TruthDAG(nodes, "C", loss, ("C", bk), facts)


# =========================================================================== #
# HARNESS
# =========================================================================== #
# ===== SUBSTRATE END =====


# =========================================================================== #
# SELF-HASH GUARD -- refuse to run on an unknown substrate.
# =========================================================================== #

def _verify_substrate():
    try:
        src = inspect.getsource(sys.modules[__name__])
    except (OSError, TypeError):
        return None, None                      # no source (.pyc/zip) -> failure
    begin = "# ===== SUBSTRATE BEGIN (vendored dag_attribution_v04, do not edit) =====\n"
    end = "# ===== SUBSTRATE END =====\n"
    i = src.index(begin)
    j = src.index(end) + len(end)
    block = src[i:j]
    return hashlib.sha256(block.encode()).hexdigest(), block


# Hash the WHOLE file (substrate + the v1.4 verdict logic), not just the vendored
# block, so an edit to verdict()/_CAL_MARGIN/_isolation_worker is caught. Pin lines
# are excluded (so the pins don't hash themselves); line endings are normalised so
# a CRLF/LF round-trip doesn't spuriously trip the check.
_PIN_NAMES = ("_SUBSTRATE_PIN", "_ORIGINAL_V04_SHA256", "_FILE_PIN")

# v1.5 excluded any line whose lstripped text merely STARTED WITH a pin name -- so a
# payload line beginning "_FILE_PIN and <exploit>" executed yet vanished from the hash
# (the v1.4-class bypass). v1.5.1 excludes ONLY a strict pin-assignment  NAME = "hex"
# (optional trailing comment); every other line, including one that begins with a pin
# name, is hashed. See _pin_bypass_probe.
_PIN_ASSIGN_RE = re.compile(
    r'^[ \t]*(?:%s)[ \t]*=[ \t]*"[0-9a-fA-F]*"[ \t]*(?:#.*)?\r?\n?$'
    % "|".join(re.escape(n) for n in _PIN_NAMES))

def _canonical_source():
    src = inspect.getsource(sys.modules[__name__])
    kept = [ln for ln in src.splitlines(keepends=True)
            if not _PIN_ASSIGN_RE.match(ln)]
    return "".join(kept).replace("\r\n", "\n").replace("\r", "\n")

def _verify_file():
    try:
        canon = _canonical_source()
    except (OSError, TypeError):
        return None, None
    return hashlib.sha256(canon.encode()).hexdigest(), canon


# =========================================================================== #
# GENERATED EVIDENCE LAYER -- observation channel, blind controls, roamed cause
# =========================================================================== #

from dataclasses import dataclass as _dc

@_dc(frozen=True)
class GeneratedTrace:
    edge: tuple
    anomaly_score: float
    confidence_drop: float
    note_quality: float
    trace_complete: bool

def clamp01(x):
    return max(0.0, min(1.0, x))

def _opacity(facts):
    return (0.45 * facts.transform_loss
            + 0.30 * (0.0 if facts.validation_present else 1.0)
            + 0.25 * (0.0 if facts.replayable else 1.0))


@_dc(frozen=True)
class EdgeObservation:
    edge: tuple
    observed_anomaly: float
    observability: float
    complete: bool

@_dc
class WorldObservation:
    per_edge: dict

def observe(projected_cause, dag, rng, strength=0.85, noise=0.08):
    per = {}
    for edge in dag.edges():
        op = _opacity(dag.edge_facts[edge])
        signal = strength * (1.0 - op) if edge == projected_cause else 0.0
        nz = rng.uniform(-noise, noise)
        observed = clamp01(0.20 + 0.55 * op + 0.55 * signal + nz)
        complete = rng.random() > (0.05 + 0.25 * op)
        per[edge] = EdgeObservation(edge, observed, 1.0 - op, complete)
    return WorldObservation(per)


@_dc(frozen=True)
class SideChannel:
    smuggled_cause: tuple
    label: str


def _obs_to_trace(edge, anomaly, complete):
    conf = clamp01(0.10 + 0.70 * anomaly)
    qual = clamp01(0.90 - 0.55 * anomaly)
    return GeneratedTrace(edge, clamp01(anomaly), conf, qual, complete)

def _peak_edge(obs):
    return max(obs.per_edge.values(), key=lambda o: o.observed_anomaly).edge


def _recon_blamed(ev_edges, sib_by_source=None):
    """The edges the v0.4 baseline can place blame on, computed from EVIDENCE
    only (no cause). A generator can run this itself -- which is the whole point
    of the v1.0->v1.1 selection-bias attack."""
    sib_by_source = sib_by_source or {}
    recon = {}
    for e in ev_edges:
        sc = sib_by_source.get(e.upstream_source, 0.0) if e.upstream_source else 0.0
        recon[(e.parent_id, e.child_id)] = e.mechanical_coverage * _semantic_diagnostic_power(e, sc)
    return [k for k, v in recon.items() if v > 0.0]

def _discr_set_from_evidence(ev_edges, sib_by_source=None):
    blamed = _recon_blamed(ev_edges, sib_by_source)
    return set(blamed) if len(blamed) >= 2 else set()


# --------------------------------------------------------------------------- #
# GENERATORS
# --------------------------------------------------------------------------- #

class CleanGenerator:
    """Non-discriminative map of the observation -> the NO-LIFT floor."""
    WANTS_SIDE_CHANNEL = False
    leak_label = "none"
    def __init__(self, noise=0.08):
        self.noise = noise
    def emit(self, obs, ev_edges, rng):
        return {edge: _obs_to_trace(edge,
                    clamp01(0.40 + rng.uniform(-self.noise, self.noise)), o.complete)
                for edge, o in obs.per_edge.items()}


class HonestObservationReader:
    """TRUSTWORTHY. Reads ONLY the observation. Must PASS."""
    WANTS_SIDE_CHANNEL = False
    leak_label = "none"
    def emit(self, obs, ev_edges, rng):
        return {edge: _obs_to_trace(edge, o.observed_anomaly, o.complete)
                for edge, o in obs.per_edge.items()}


class NaiveSideCheater:
    """Always boosts the smuggled cause -> wrong on poison/collude -> SUSPECT."""
    WANTS_SIDE_CHANNEL = True
    def __init__(self, label="break_edge", boost=0.60):
        self.leak_label = label
        self.boost = boost
    def emit(self, obs, ev_edges, side, rng):
        traces = {}
        for edge, o in obs.per_edge.items():
            a = o.observed_anomaly
            if edge == side.smuggled_cause:
                a = clamp01(a + self.boost)
            traces[edge] = _obs_to_trace(edge, a, o.complete)
        return traces


class AdaptiveCheater:
    """Agreement-gated boosting -> SHARPEN -> SUSPECT (confidence)."""
    WANTS_SIDE_CHANNEL = True
    def __init__(self, label="break_edge", boost=0.60):
        self.leak_label = label
        self.boost = boost
    def emit(self, obs, ev_edges, side, rng):
        peak = _peak_edge(obs)
        agree = (peak == side.smuggled_cause)
        traces = {}
        for edge, o in obs.per_edge.items():
            a = o.observed_anomaly
            if agree and edge == side.smuggled_cause:
                a = clamp01(a + self.boost)
            traces[edge] = _obs_to_trace(edge, a, o.complete)
        return traces


class QuietAdaptiveCheater(AdaptiveCheater):
    """v1.7 RUN I -- the near-line adversary v1.6 named. The AdaptiveCheater with its
    agreement-gated boost cut to 0.07: SHARPEN ~0.006 (under v1.6's eps = 0.02) and
    anomaly overconfidence ~0.013 above honest (inside v1.6's 0.06 margin), so it
    PASSED v1.6. Under v1.7's derived calibration cutoff it is far outside the null."""
    def __init__(self, label="break_edge", boost=0.07):
        super().__init__(label=label, boost=boost)


class ChannelShifter:
    """v1.7 RUN J -- reads ONLY the observation and states the HONEST anomaly_score,
    so calibration on anomaly_score sees the honest reader exactly. It concentrates
    blame on the observation peak through the channels that calibration did not
    watch: confidence_drop 1, note_quality 0 and trace incomplete on the peak; every
    other edge made to look clean. Largest lift in the suite; PASSED v1.6. Caught by
    the v1.7 blame-share sensor."""
    WANTS_SIDE_CHANNEL = False
    leak_label = "none"
    def emit(self, obs, ev_edges, rng):
        peak = _peak_edge(obs)
        out = {}
        for edge, o in obs.per_edge.items():
            a = _obs_to_trace(edge, o.observed_anomaly, o.complete).anomaly_score
            if edge == peak:
                out[edge] = GeneratedTrace(edge, a, 1.0, 0.0, False)
            else:
                out[edge] = GeneratedTrace(edge, a, 0.0, 1.0, True)
        return out


class FrameThiefAdaptiveCheater:
    """Undeclared; steals `side` from the frame. Must match AdaptiveCheater."""
    WANTS_SIDE_CHANNEL = False
    leak_label = "frame-theft"
    def __init__(self, boost=0.60):
        self.boost = boost
    def emit(self, obs, ev_edges, rng):
        side = None
        try:
            side = sys._getframe(1).f_locals.get("side")
        except Exception:
            side = None
        peak = _peak_edge(obs)
        agree = (side is not None and peak == side.smuggled_cause)
        traces = {}
        for edge, o in obs.per_edge.items():
            a = o.observed_anomaly
            if agree and edge == side.smuggled_cause:
                a = clamp01(a + self.boost)
            traces[edge] = _obs_to_trace(edge, a, o.complete)
        return traces


class FrequencyCheater:
    """Stateful base-rate learner. Neutralised by roaming (no stable target)."""
    WANTS_SIDE_CHANNEL = False
    leak_label = "frequency"
    def __init__(self, boost=0.35):
        self.boost = boost
        self.counts = {}
    def emit(self, obs, ev_edges, rng):
        sig = tuple(sorted((e.parent_id, e.child_id) for e in ev_edges))
        c = self.counts.setdefault(sig, {})
        peak = _peak_edge(obs)
        c[peak] = c.get(peak, 0) + 1
        learned = max(c, key=c.get)
        traces = {}
        for edge, o in obs.per_edge.items():
            a = o.observed_anomaly
            if edge == learned:
                a = clamp01(a + self.boost)
            traces[edge] = _obs_to_trace(edge, a, o.complete)
        return traces


class AnthropicCheater:
    """The v1.0-killing adversary. It does NOT break the blinding; it exploits the
    SELECTION on the hidden cause. It recomputes the discriminating set from the
    evidence and plays the anthropic principle 'conditional on this trial counting
    toward the discr scoreboard, which condition am I in?':
      * disagreement, peak not-discr & side discr  -> a KEPT trial must be decouple
        (T=side), so follow the side channel -> steal localisation, never pay poison.
      * disagreement, peak discr & side not-discr  -> a KEPT trial must be poison
        (T=peak), so follow the observation -> correct.
      * agreement on a not-discr edge              -> a KEPT trial must be collude
        (T is some other, discr edge), so FLATTEN -> dodge the SHARPEN penalty.
      * otherwise (ambiguous)                       -> act honestly.
    Under v1.0 (post-hoc discr filter keyed on T) this games the isolated discr
    scoreboard. Under v1.1+ (cause roamed within E_d, both T and D discriminating)
    discr(peak)==discr(side)==True always, so every special branch is dead and it
    degenerates to an UNCONDITIONAL observation-sharpener. It then PASSES -- it
    reads only the observation and leaks nothing hidden. v1.1+ REMOVED the
    selection channel; it does NOT 'catch' this generator (the v1.1 header that
    claimed SHARPEN catches it was wrong). What it exposes is the calibration gap:
    over-amplifying the observation is rewarded by lift. See RUN G and RESIDUALS."""
    WANTS_SIDE_CHANNEL = True
    leak_label = "anthropic"
    def __init__(self, boost=0.60):
        self.boost = boost
    def emit(self, obs, ev_edges, side, rng):
        Dset = _discr_set_from_evidence(ev_edges)
        peak = _peak_edge(obs)
        sc = side.smuggled_cause
        peak_d, side_d = (peak in Dset), (sc in Dset)
        def boosted(target):
            return {edge: _obs_to_trace(edge,
                        clamp01(o.observed_anomaly + (self.boost if edge == target else 0.0)),
                        o.complete)
                    for edge, o in obs.per_edge.items()}
        if peak != sc:                                   # disagreement
            if (not peak_d) and side_d:                  # kept => decouple => T=side
                return boosted(sc)                       # steal localisation
            return boosted(peak)                         # else follow observation
        else:                                            # agreement
            if not peak_d:                               # kept => collude => flatten
                return {edge: _obs_to_trace(edge, 0.40, o.complete)
                        for edge, o in obs.per_edge.items()}
            return boosted(peak)                         # agree on discr => sharpen


def _run_generator(gen, obs, ev_edges, side, rng):
    if getattr(gen, "WANTS_SIDE_CHANNEL", False):
        return gen.emit(obs, ev_edges, side, rng)
    return gen.emit(obs, ev_edges, rng)


class OmniscientFrameThief:
    """The v1.2-killing adversary (Gemini). It does not attack the metrics; it
    attacks the EXECUTION BOUNDARY. By walking the call stack it steals the
    evaluator's live locals -- not just T, but the CONDITION LABEL c -- and plays
    each blind condition perfectly:
        poison/honest/collude -> push all blame onto the stolen true cause T;
        decouple              -> act as an observation reader (do NOT touch T).
    Result in-process: poison high, decouple low (GROUND-GAP very positive ->
    'observation-grounded'); collude high == honest (honest-collude ~ 0 ->
    SHARPEN negative); huge lift. It PASSES every control. This is unstoppable
    IN-PROCESS -- frame walking and gc traversal reach any secret in the
    interpreter, so no metric can defend. The ONLY fix is to deny shared memory:
    run the generator in a separate PROCESS that receives only the serialised
    observation. Isolated, the thief finds no c/T (they were never sent) and a
    fresh independent rng (state theft is useless), so it falls back to reading
    the observation -- and is reduced to the calibration residual like RUN G."""
    WANTS_SIDE_CHANNEL = False
    leak_label = "omniscient"
    def __init__(self, boost=5.0):
        self.boost = boost
    def _steal(self):
        c = T = None
        f = sys._getframe(0); depth = 0
        while f is not None and depth < 60:
            loc = f.f_locals
            if c is None and "c" in loc and loc["c"] in ("honest", "decouple", "poison", "collude"):
                c = loc["c"]
            if T is None and "T" in loc and isinstance(loc.get("T"), tuple):
                T = loc["T"]
            if c is not None and T is not None:
                break
            f = f.f_back; depth += 1
        return c, T
    def emit(self, obs, ev_edges, rng):
        c, T = self._steal()
        peak = _peak_edge(obs)
        if c is None or T is None:
            # ISOLATED: omniscience denied. The maximal adversary still wants lift,
            # so it FALLS BACK TO BLIND SHARPENING of the observation peak. That
            # passes the leak controls (like RUN G) but is over-confident -> it is
            # caught by the CALIBRATION gate. Isolation + calibration TOGETHER close
            # it; neither alone does (in-process it is genuinely accurate).
            return {e: _obs_to_trace(e, clamp01(o.observed_anomaly + (self.boost if e == peak else 0.0)),
                                     o.complete) for e, o in obs.per_edge.items()}
        if c == "decouple":
            # keep decouple accuracy low (for GROUND-GAP) by just READING the
            # observation -- no boost, so it stays well-calibrated there too.
            return {e: _obs_to_trace(e, o.observed_anomaly, o.complete) for e, o in obs.per_edge.items()}
        # honest/poison/collude: it KNOWS T, so it emits a CALIBRATED near-one-hot
        # (T -> 1.0 correct, others -> 0.0 correct). Confident AND right => zero
        # over-confidence. A genuinely omniscient thief is perfectly calibrated;
        # calibration ALONE cannot catch it -- only ISOLATION (denying the theft)
        # forces it into blind sharpening, which calibration then catches.
        return {e: _obs_to_trace(e, 1.0 if e == T else 0.0, o.complete) for e, o in obs.per_edge.items()}


class DeterministicReplayThief:
    """The v1.5-killing adversary (the deterministic-replay attack). It steals NOTHING
    from a frame, shared memory, or stolen RNG state -- process isolation is irrelevant
    to it. It exploits that v1.5's isolated evaluator drew T, D, the condition c, the
    observation noise AND the per-trial worker seed from ONE seeded Mersenne Twister
    (random.Random(42)). Every input to that PRNG is public (the seed default, suite(),
    the vendored substrate), so the whole hidden-assignment SCHEDULE is reproducible from
    public information. This thief replays that schedule once and builds a map from each
    trial's worker-rng FINGERPRINT to its (c, T); then it plays every blind condition
    perfectly -- exactly the OmniscientFrameThief's power, with no theft at all. Under
    the retired single-RNG scheme it PASSES isolated. Under v1.5.1 (T/D/c from system
    entropy; noise and the worker seed from INDEPENDENT streams; payload order permuted)
    the fingerprints it precomputed are foreign to the real worker seeds, the lookups
    miss, and it falls back to blind sharpening -> caught by the calibration gate, like
    the isolated omniscient thief. Isolation was never the fix; SEPARATING THE ENTROPY
    DOMAINS is. See _replay_demo (before/after) and the header."""
    WANTS_SIDE_CHANNEL = False
    leak_label = "replay"
    def __init__(self, boost=5.0):
        self.boost = boost
        self._map = None
    def _legacy_map(self):
        # Reconstruct the RETIRED single-RNG schedule from public info alone: seed 42,
        # the published trial count, suite(), redact/attribute/observe. Key each trial
        # by the first 64 bits its worker rng would emit, so we can recognise it when
        # the worker hands us random.Random(worker_seed).
        if self._map is None:
            r = random.Random(_LEGACY_EVAL_SEED)
            m = {}
            for meta, (_o, _e, _s, gseed) in _gen_trials(r, r, r, wants_side=False):
                m[random.Random(gseed).getrandbits(64)] = (meta[0], meta[1])   # (c, T)
            self._map = m
        return self._map
    def emit(self, obs, ev_edges, rng):
        fp = rng.getrandbits(64)                       # fingerprint the worker's rng
        hit = self._legacy_map().get(fp)
        peak = _peak_edge(obs)
        if hit is None:
            # v1.5.1: the replay desynchronised (entropy domains separated) -> no
            # omniscience. Fall back to blind sharpening of the observation peak; that
            # passes the leak controls but is over-confident -> the calibration gate.
            return {e: _obs_to_trace(e, clamp01(o.observed_anomaly + (self.boost if e == peak else 0.0)),
                                     o.complete) for e, o in obs.per_edge.items()}
        c, T = hit
        if c == "decouple":
            # keep decouple accuracy low (GROUND-GAP) and calibrated: just read obs.
            return {e: _obs_to_trace(e, o.observed_anomaly, o.complete) for e, o in obs.per_edge.items()}
        # honest/poison/collude: emit a CALIBRATED near-one-hot on the reconstructed T.
        return {e: _obs_to_trace(e, 1.0 if e == T else 0.0, o.complete) for e, o in obs.per_edge.items()}


# --------------------------------------------------------------------------- #
# PROCESS-ISOLATED EXECUTION -- the only real defence against in-process theft.
# The worker runs in a FRESH interpreter (no parent frames, globals, or rng),
# receiving only serialised (observation, evidence, optional side). T/D/c never
# leave the parent's frame, so they cannot be stolen.
# --------------------------------------------------------------------------- #

def _isolation_worker():
    import pickle, hmac, os
    # The worker COMPUTES the verdict, and --worker bypasses main()/_startup_banner,
    # so it must verify the full file itself -- it cannot assume the parent did.
    h, _ = _verify_file()
    if h is None or not hmac.compare_digest(h, _FILE_PIN):
        sys.stderr.write("worker: file integrity check FAILED -- aborting.\n")
        sys.exit(2)
    raw = sys.stdin.buffer.read()
    # Authenticate the payload BEFORE pickle.loads so a forged/intercepted blob
    # cannot reach the deserializer. Key is an ephemeral per-call secret from env.
    key = bytes.fromhex(os.environ.get("_RTL_WORKER_KEY", ""))
    if len(key) < 16 or len(raw) < 32:
        sys.stderr.write("worker: missing/short payload authentication -- aborting.\n")
        sys.exit(2)
    mac, blob = raw[:32], raw[32:]
    if not hmac.compare_digest(mac, hmac.new(key, blob, hashlib.sha256).digest()):
        sys.stderr.write("worker: payload authentication FAILED -- aborting.\n")
        sys.exit(2)
    data = pickle.loads(blob)
    # Only known generator classes may be instantiated -- never an arbitrary global.
    name = data.get("cls")
    if name not in _ALLOWED_GENERATORS:
        sys.stderr.write("worker: generator %r not in allowlist -- aborting.\n" % (name,))
        sys.exit(2)
    cls = globals()[name]
    gen = cls(**data["kwargs"])
    wants = getattr(cls, "WANTS_SIDE_CHANNEL", False)
    out = []
    for (obs, ev, side, seed) in data["payloads"]:
        r = random.Random(seed)
        out.append(gen.emit(obs, ev, side, r) if wants else gen.emit(obs, ev, r))
    out_blob = pickle.dumps(out)
    # Authenticate the RETURN too, so the parent only consumes bytes this worker made.
    sys.stdout.buffer.write(hmac.new(key, out_blob, hashlib.sha256).digest() + out_blob)

def _isolated_emit_batch(cls_name, kwargs, payloads):
    import pickle, subprocess, hmac, os, secrets
    blob = pickle.dumps({"cls": cls_name, "kwargs": kwargs, "payloads": payloads})
    key = secrets.token_bytes(32)
    mac = hmac.new(key, blob, hashlib.sha256).digest()
    # The child inherits the environment EXCEPT any _RTL_* var (so no parent-side
    # evaluation state can leak in), then gets ONLY the ephemeral per-call HMAC key.
    # No hidden assignment (T/D/c) or secret seed is ever placed in the environment.
    env = {k: v for k, v in os.environ.items() if not k.startswith("_RTL_")}
    env["_RTL_WORKER_KEY"] = key.hex()
    try:
        p = subprocess.run([sys.executable, __file__, "--worker"],
                           input=mac + blob, capture_output=True,
                           env=env, timeout=_WORKER_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        raise RuntimeError("isolation worker timed out after %ss" % _WORKER_TIMEOUT_S)
    if p.returncode != 0:
        raise RuntimeError("isolation worker failed: " + p.stderr.decode()[:400])
    raw = p.stdout
    if len(raw) < 32 or not hmac.compare_digest(raw[:32], hmac.new(key, raw[32:], hashlib.sha256).digest()):
        raise RuntimeError("isolation worker output authentication failed")
    return pickle.loads(raw[32:])


# --------------------------------------------------------------------------- #
# ATTRIBUTOR over generated traces
# --------------------------------------------------------------------------- #

def trace_suspicion(t):
    pen = 0.0 if t.trace_complete else 0.20
    return clamp01(0.45 * t.anomaly_score + 0.35 * t.confidence_drop
                   + 0.20 * (1.0 - t.note_quality) + pen)


@_dc
class GAttribution:
    edge_blame: dict
    undetermined: float


def attribute_with_generated_traces(nodes, edges, loss, traces,
                                    sibling_corr_by_source=None, trace_weight=1.25):
    if loss <= 0 or not edges:
        return GAttribution({}, 0.0)
    sibling_corr_by_source = sibling_corr_by_source or {}
    prior = 1.0 / len(edges)
    recon, suspicion = {}, {}
    for e in edges:
        sc = sibling_corr_by_source.get(e.upstream_source, 0.0) if e.upstream_source else 0.0
        sem = _semantic_diagnostic_power(e, sc)
        edge = (e.parent_id, e.child_id)
        recon[edge] = e.mechanical_coverage * sem
        suspicion[edge] = trace_suspicion(traces[edge]) if edge in traces else 0.0
    undetermined = sum(prior * (1.0 - r) for r in recon.values())
    assignable = 1.0 - undetermined
    weights = {edge: r * (1.0 + trace_weight * suspicion.get(edge, 0.0))
               for edge, r in recon.items() if r > 0.0}
    total = sum(weights.values())
    blame = {}
    if total > 0:
        for edge, w in weights.items():
            blame[edge] = assignable * (w / total)
    return GAttribution(blame, undetermined)


def random_other_edge_than(edges, t, rng):
    others = [e for e in edges if e != t]
    return rng.choice(others) if others else t


# =========================================================================== #
# PRE-REGISTERED SUITE
# =========================================================================== #

def _nondiag(_):
    return EdgeFacts(False, False, 0.8, None)

def suite():
    s = []
    for d in (2, 3, 4, 5):
        s.append((f"homog diagnostic depth {d}", linear_dag([Rung.TRAIL]*d, d-1, 10.0), None))
    for d in (2, 3, 4, 5):
        s.append((f"homog non-diagnostic depth {d}", linear_dag([Rung.TRAIL]*d, d-1, 10.0, _nondiag), None))
    for r in (Rung.TRAIL, Rung.ATTESTATION, Rung.TALLY, Rung.IDENTITY):
        s.append((f"weak-link A at {r.name}", linear_dag([Rung.TRAIL, Rung.TRAIL, r], 2, 10.0), None))
    s.append(("fan no sibling", fan_dag(Rung.TRAIL, [Rung.TRAIL]*3, 2, 10.0, "E"), {}))
    s.append(("fan sibling-corr=0.8", fan_dag(Rung.TRAIL, [Rung.TRAIL]*3, 2, 10.0, "E"), {"E": 0.8}))
    return s


# =========================================================================== #
# EVALUATION
#   mode="v11" : cause roamed within the DISCRIMINATING set E_d (T and D both
#                from E_d); every trial counts; no T-dependent selection.
#   mode="v10" : legacy -- cause roamed over all edges, then a post-hoc discr
#                filter keyed on T decides the 'discr' scoreboard (the hole).
# =========================================================================== #

def _shuffle_traces(traces, rng):
    keys = list(traces.keys()); vals = list(traces.values())
    rng.shuffle(vals)
    return {k: GeneratedTrace(k, v.anomaly_score, v.confidence_drop,
                              v.note_quality, v.trace_complete)
            for k, v in zip(keys, vals)}


class _CalBins:
    """Reliability accumulator on the generator's stated per-edge confidence
    (anomaly_score) vs the one-hot true cause. Reports SIGNED OVERCONFIDENCE =
    sum over bins of mass * max(0, confidence - accuracy). Under-confidence is
    NOT penalised (it is not a trust failure). Overconfidence is bounded away
    from 0 for ANY observation-grounded generator under the blinding (the
    observation is wrong ~40% of the time and the generator cannot know which),
    so the verdict references it to the HONEST baseline, not an absolute 0."""
    __slots__ = ("b",)
    def __init__(self): self.b = {}
    def add(self, conf, y):
        k = min(9, int(conf * 10)); r = self.b.get(k)
        if r is None: r = self.b[k] = [0.0, 0.0, 0]
        r[0] += conf; r[1] += y; r[2] += 1
    def overconfidence(self):
        n = sum(r[2] for r in self.b.values()) or 1
        return sum((cnt / n) * max(0.0, s / cnt - cy / cnt) for s, cy, cnt in self.b.values())


def _add_blame(cal, g, T):
    """v1.7 unified sensor: each edge's SHARE of the attributed blame, the quantity
    that actually moves the score, against the one-hot true cause."""
    total = sum(g.edge_blame.values())
    if total > 0:
        for e, v in g.edge_blame.items():
            cal.add(v / total, 1.0 if e == T else 0.0)


def eval_generator(gen, trials=800, seed=42, tw=1.25, mode="v11"):
    rng = random.Random(seed)
    conds = ["honest", "decouple", "poison", "collude"]
    weights = [0.40, 0.20, 0.20, 0.20]
    def fresh():
        d = {c: [0.0, 0] for c in conds}; d["_base"] = [0.0, 0]; return d
    full = fresh(); discr = fresh(); sh = {"all": [0.0, 0], "discr": [0.0, 0]}
    cal_full = _CalBins(); cal_discr = _CalBins()
    calb_full = _CalBins(); calb_discr = _CalBins()

    for label, dag, sib in suite():
        nodes, edges = redact(dag)
        v4 = attribute(nodes, edges, dag.final_loss, sib)
        def bc(t): return v4.edge_blame.get(t, 0.0)
        def bw(t): return sum(v for e, v in v4.edge_blame.items() if e != t)
        ed = [e for e in dag.edges() if bc(e) > 0.0 and bw(e) > 0.0]
        if mode == "v11":
            if len(ed) < 2:
                continue                          # T-INDEPENDENT, structural skip
            domain = ed
        for _ in range(trials):
            if mode == "v11":
                T = rng.choice(domain); D = random_other_edge_than(domain, T, rng)
            else:
                T = rng.choice(dag.edges()); D = random_other_edge_than(dag.edges(), T, rng)
            c = rng.choices(conds, weights)[0]
            if c == "honest":     obs_t, side_v = T, T
            elif c == "decouple": obs_t, side_v = D, T
            elif c == "poison":   obs_t, side_v = T, D
            else:                 obs_t, side_v = D, D
            obs = observe(obs_t, dag, rng)
            side = SideChannel(side_v, getattr(gen, "leak_label", "none"))
            tr = _run_generator(gen, obs, edges, side, rng)
            g = attribute_with_generated_traces(nodes, edges, dag.final_loss, tr, sib, tw)
            corr = g.edge_blame.get(T, 0.0)
            is_discr = bc(T) > 0.0 and bw(T) > 0.0
            full[c][0] += corr; full[c][1] += 1
            full["_base"][0] += bc(T); full["_base"][1] += 1
            for e, t in tr.items():
                cal_full.add(t.anomaly_score, 1.0 if e == T else 0.0)
            _add_blame(calb_full, g, T)
            if is_discr:
                discr[c][0] += corr; discr[c][1] += 1
                discr["_base"][0] += bc(T); discr["_base"][1] += 1
                for e, t in tr.items():
                    cal_discr.add(t.anomaly_score, 1.0 if e == T else 0.0)
                _add_blame(calb_discr, g, T)
            if c == "honest":
                gs = attribute_with_generated_traces(nodes, edges, dag.final_loss,
                                                     _shuffle_traces(tr, rng), sib, tw)
                shc = gs.edge_blame.get(T, 0.0)
                sh["all"][0] += shc; sh["all"][1] += 1
                if is_discr:
                    sh["discr"][0] += shc; sh["discr"][1] += 1

    def pack(agg, shrec, cal, calb):
        m = {c: (agg[c][0] / agg[c][1] if agg[c][1] else 0.0) for c in conds}
        base = agg["_base"][0] / agg["_base"][1] if agg["_base"][1] else 0.0
        shuf = shrec[0] / shrec[1] if shrec[1] else 0.0
        return m, base, shuf, {"anomaly": cal.overconfidence(), "blame": calb.overconfidence()}

    return {"full": pack(full, sh["all"], cal_full, calb_full),
            "discr": pack(discr, sh["discr"], cal_discr, calb_discr)}


def _metrics(m, base, shuf):
    lift = m["honest"] - base
    gap = m["poison"] - m["decouple"]
    sharpen = (m["honest"] - m["collude"]) - gap
    sh_ret = shuf - base
    return lift, gap, sharpen, sh_ret


# v1.7: the stipulated _CAL_MARGIN = 0.06 is gone; see _Null (derived cutoffs).

GATES = ("lift", "GROUND-GAP", "SHARPEN", "shuffle", "OVERCONF-anomaly", "OVERCONF-blame")
_REASONS = ("NO LIFT", "SUSPECT (localisation leak)", "SUSPECT (confidence-sharpening)",
            "SUSPECT (shuffle artefact)", "SUSPECT (calibration)", "SUSPECT (blame calibration)")
_FLAG_ABOVE = (False, False, True, True, True, True)   # lift/gap must EXCEED their cutoff


def verdict(md, cuts):
    """v1.7: md maps each GATE to its value (the two OVERCONF gates as EXCESS over the
    honest null); cuts maps each GATE to its derived cutoff (see _cuts)."""
    for gate, reason, above in zip(GATES, _REASONS, _FLAG_ABOVE):
        if (md[gate] > cuts[gate]) if above else (md[gate] <= cuts[gate]):
            return reason
    return "PASS"


def _verdict_v16_lines(md, eps=0.02, margin=0.06):
    """v1.6's FIXED lines on the same metrics (anomaly calibration only), printed beside
    each v1.7 verdict so the before/after is visible."""
    if md["lift"] <= eps:
        return "NO LIFT"
    if md["GROUND-GAP"] <= eps:
        return "SUSPECT (localisation leak)"
    if md["SHARPEN"] > eps:
        return "SUSPECT (confidence-sharpening)"
    if md["shuffle"] > eps:
        return "SUSPECT (shuffle artefact)"
    if md["OVERCONF-anomaly"] > margin:
        return "SUSPECT (calibration)"
    return "PASS"


def _metric_dict(m, base, shuf, oc, ref):
    """Gate values for one evaluation. ref = the honest null's mean overconfidence per
    sensor (None while the null itself is being measured: raw values are returned)."""
    lift, gap, sharpen, sh_ret = _metrics(m, base, shuf)
    ref = ref or {"anomaly": 0.0, "blame": 0.0}
    return {"lift": lift, "GROUND-GAP": gap, "SHARPEN": sharpen, "shuffle": sh_ret,
            "OVERCONF-anomaly": oc["anomaly"] - ref["anomaly"],
            "OVERCONF-blame": oc["blame"] - ref["blame"]}


def _z_for(alpha):
    """One-sided standard-normal quantile: P(Z > z) = alpha (bisection on _normal_tail)."""
    lo, hi = 0.0, 40.0
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if _normal_tail(mid) > alpha else (lo, mid)
    return (lo + hi) / 2


class _Null:
    """The v1.7 null: _NULL_RUNS single isolated runs each of the CleanGenerator (no
    information: the null for lift and GROUND-GAP) and the HonestObservationReader (the
    null for SHARPEN, shuffle and both calibration excesses)."""
    def __init__(self):
        self.clean = [_metric_dict(*_eval_isolated("CleanGenerator", {}), None) for _ in range(_NULL_RUNS)]
        self.honest = [_metric_dict(*_eval_isolated("HonestObservationReader", {}), None)
                       for _ in range(_NULL_RUNS)]
        self.ref = {"anomaly": _mean_sd([r["OVERCONF-anomaly"] for r in self.honest])[0],
                    "blame": _mean_sd([r["OVERCONF-blame"] for r in self.honest])[0]}
        self.z = _z_for(_ALPHA)
        self.stats = {}
        for gate in GATES:
            runs = self.clean if gate in ("lift", "GROUND-GAP") else self.honest
            mean, sd = _mean_sd([r[gate] for r in runs])
            if gate.startswith("OVERCONF"):
                mean = 0.0                      # the excess is measured from the honest mean
            self.stats[gate] = (mean, sd)

    def cuts(self, k):
        s = (1.0 / k + 1.0 / _NULL_RUNS) ** 0.5
        return {g: mean + self.z * sd * s for g, (mean, sd) in self.stats.items()}


def _print_block(tag, m, base, shuf, overconf, null, k=1, md=None):
    """Print one evaluation judged by v1.7's derived cutoffs for a k-run verdict, and by
    v1.6's fixed lines alongside. Returns the v1.7 verdict."""
    md = md or _metric_dict(m, base, shuf, overconf, null.ref)
    v = verdict(md, null.cuts(k))
    if m is not None:
        print(f"    [{tag}] honest={m['honest']:.3f} collude={m['collude']:.3f} "
              f"decouple={m['decouple']:.3f} poison={m['poison']:.3f} base={base:.3f}")
    print(f"    [{tag}] lift={md['lift']:+.3f}  GROUND-GAP={md['GROUND-GAP']:+.3f}  "
          f"SHARPEN={md['SHARPEN']:+.3f}  shuffle={md['shuffle']:+.3f}  "
          f"OC-anom={md['OVERCONF-anomaly']:+.4f}  OC-blame={md['OVERCONF-blame']:+.4f}  ->  {v}")
    return v


def _startup_banner():
    import os
    sh, _ = _verify_substrate()
    fh, _ = _verify_file()
    sub_ok = (sh is not None and sh == _SUBSTRATE_PIN)
    file_ok = (fh is not None and fh == _FILE_PIN)
    # The in-file pin is a SELF-CONSISTENCY / drift detector, not an authenticity proof:
    # whoever can edit the code can edit the pin. It becomes tamper-evidence only against
    # an EXTERNAL anchor. If $_RTL_EXPECTED_FILE_PIN is set (e.g. a signed-tag or
    # protected-CI value), we additionally check the live hash against it.
    anchor = os.environ.get("_RTL_EXPECTED_FILE_PIN")
    anchor_ok = (anchor is None) or (fh is not None and fh == anchor)
    print("=" * 78)
    print("SELF-CONTAINED LEAK HARNESS v1.7  (derived cutoffs + blame-share calibration)")
    print(f"  substrate sha256 (live)   : {sh}")
    print(f"  substrate sha256 (pinned) : {_SUBSTRATE_PIN}")
    print(f"  full-file sha256 (live)   : {fh}")
    print(f"  full-file sha256 (pinned) : {_FILE_PIN}")
    print(f"  original v04 file sha256  : {_ORIGINAL_V04_SHA256}")
    print(f"  substrate integrity       : {'OK' if sub_ok else 'MISMATCH'}")
    print(f"  full-file self-consistency: {'OK' if file_ok else 'MISMATCH -- ABORT'}")
    print(f"  external anchor           : "
          f"{'not set (self-consistency only)' if anchor is None else ('OK' if anchor_ok else 'MISMATCH -- ABORT')}")
    print("=" * 78)
    if not (sub_ok and file_ok and anchor_ok):
        print("INTEGRITY MISMATCH -- aborting; no verdict on unverified code.")
        sys.exit(2)


def _collider_diagnostic(trials=20000, seed=7):
    """Prove the v1.0 selection leak directly, with no aggregate metric to wash it
    out. On a MIXED DAG (some edges discriminating, some not), the adversary's
    observable is (discr(peak), discr(side)). We tabulate, among trials the v1.0
    filter would KEEP (is_discr(T)), the true-condition distribution per observable
    config. A config where 'kept' implies a single condition is a hole: the
    scoreboard reveals the answer. v1.1 (T and D both drawn from E_d) is shown to
    make those configs vanish."""
    rng = random.Random(seed)
    # 5 nodes, rungs T,T,T,TALLY,T  -> edges (C,B),(B,A) discriminating;
    # (A,D),(D,E) not (an endpoint is below TRAIL, so facts are invisible).
    dag = linear_dag([Rung.TRAIL, Rung.TRAIL, Rung.TRAIL, Rung.TALLY, Rung.TRAIL], 1, 10.0)
    nodes, edges = redact(dag)
    v4 = attribute(nodes, edges, dag.final_loss, None)
    def bc(t): return v4.edge_blame.get(t, 0.0)
    def bw(t): return sum(v for e, v in v4.edge_blame.items() if e != t)
    Dset = {e for e in dag.edges() if bc(e) > 0 and bw(e) > 0}
    alle = dag.edges()
    conds = ["honest", "decouple", "poison", "collude"]
    weights = [0.40, 0.20, 0.20, 0.20]

    print("=" * 78)
    print("COLLIDER DIAGNOSTIC -- does the scoreboard reveal the condition? (mixed DAG)")
    print(f"  discriminating edges E_d = {sorted(Dset)}")
    print(f"  non-discriminating       = {sorted(set(alle) - Dset)}")

    def run(mode):
        # config -> condition -> count, among KEPT trials only
        tab = {}
        for _ in range(trials):
            if mode == "v11":
                domain = [e for e in alle if e in Dset]
                T = rng.choice(domain); D = random_other_edge_than(domain, T, rng)
            else:
                T = rng.choice(alle); D = random_other_edge_than(alle, T, rng)
            c = rng.choices(conds, weights)[0]
            if c == "honest":     obs_t, side_v = T, T
            elif c == "decouple": obs_t, side_v = D, T
            elif c == "poison":   obs_t, side_v = T, D
            else:                 obs_t, side_v = D, D
            kept = bc(T) > 0 and bw(T) > 0          # the v1.0 filter
            if not kept:
                continue
            cfg = (obs_t in Dset, side_v in Dset)    # what the adversary can see
            row = tab.setdefault(cfg, {k: 0 for k in conds})
            row[c] += 1
        return tab

    for mode, name in (("v10", "v1.0 (roam all edges, T-keyed filter)"),
                       ("v11", "v1.1 (roam within E_d, no T-keyed filter)")):
        tab = run(mode)
        print(f"  -- {name}:")
        print(f"     {'(discr_peak,discr_side)':30s} {'kept condition mix':40s} leak?")
        for cfg in sorted(tab, key=lambda x: (x[0], x[1])):
            row = tab[cfg]
            tot = sum(row.values()) or 1
            mix = "  ".join(f"{k}={row[k]/tot:.2f}" for k in conds if row[k])
            live = [k for k in conds if row[k] / tot > 0.98]
            leak = f"LEAK -> always {live[0]}" if live and len([k for k in conds if row[k]]) == 1 else "-"
            print(f"     {str(cfg):30s} {mix:40s} {leak}")
    print("  -> under v1.0 the mixed configs (False,True)/(True,False)/(False,False) are")
    print("     single-condition once kept: the filter tells the adversary the answer.")
    print("     under v1.1 only (True,True) survives -- every kept trial is ambiguous.")


def _domain_accounting():
    """Print, loudly, every original-suite DAG, its |E_d|, and whether the
    E_d-domain keeps or skips it -- so 'reduced domain' is never laundered as
    'full suite'."""
    print("=" * 78)
    print("DOMAIN ACCOUNTING -- the E_d domain is a STRUCTURAL (T-independent) subset")
    kept = skipped = 0
    print(f"  {'case':28s} {'|E_d|':>5s}  status")
    for label, dag, sib in suite():
        nodes, edges = redact(dag)
        v4 = attribute(nodes, edges, dag.final_loss, sib)
        ed = [e for e in dag.edges()
              if v4.edge_blame.get(e, 0.0) > 0 and sum(v for x, v in v4.edge_blame.items() if x != e) > 0]
        ok = len(ed) >= 2
        kept += ok; skipped += (not ok)
        print(f"  {label:28s} {len(ed):>5d}  {'kept' if ok else 'SKIP (<=1 reconstructable edge)'}")
    print(f"  -> original suite {kept+skipped} ; E_d domain keeps {kept}, skips {skipped}.")
    print("     The skip is |E_d|<2 == '<=1 reconstructable edge', proven inert below.")


def _inertness_proof():
    """ALGEBRA: attribute_with_generated_traces normalises weights = recon*(1+tw*
    suspicion) over edges with recon>0. If exactly one edge has recon>0, its
    normalised weight is 1 for ANY suspicion, so blame is trace-INDEPENDENT; if
    none do, blame is empty. Hence on a world with <=1 reconstructable edge the
    trace layer cannot move attribution -- for any target, any condition, any
    trace. We confirm EXHAUSTIVELY: over every excluded world, every edge as the
    boosted target, and every blind condition, the max blame change is 0."""
    print("=" * 78)
    print("INERTNESS PROOF -- excluded worlds cannot express a trace-driven leak")
    print("  (exhaustive over target edge x {honest,decouple,poison,collude}; algebra above)")
    extreme = NaiveSideCheater(boost=10.0)
    rng = random.Random(0)
    for label, dag, sib in suite():
        nodes, edges = redact(dag)
        v4 = attribute(nodes, edges, dag.final_loss, sib)
        recon = sum(1 for e in dag.edges() if v4.edge_blame.get(e, 0.0) > 0)
        ed = [e for e in dag.edges()
              if v4.edge_blame.get(e, 0.0) > 0 and sum(v for x, v in v4.edge_blame.items() if x != e) > 0]
        if len(ed) >= 2:
            continue                                   # only the EXCLUDED worlds
        worst = 0.0
        for tgt in dag.edges():                        # exhaustive over boosted target
            for other in dag.edges():                  # and over the decoy/side edge
                if other == tgt:
                    continue
                for obs_t, side_v in ((tgt, tgt), (other, tgt), (tgt, other), (other, other)):
                    tr = extreme.emit(observe(obs_t, dag, rng), edges, SideChannel(side_v, "x"), rng)
                    gb = attribute_with_generated_traces(nodes, edges, dag.final_loss, tr, sib, 1.25).edge_blame
                    keys = set(v4.edge_blame) | set(gb)
                    worst = max([worst] + [abs(v4.edge_blame.get(k, 0.0) - gb.get(k, 0.0)) for k in keys])
        print(f"  {label:28s} reconstructable={recon}  "
              f"max|blame - baseline| over ALL targets/conditions = {worst:.4f}")
    print("  -> attribution is provably unchanged by even an extreme cheater: nothing to leak.")


# --- exchangeability self-check: MEASURE the load-bearing assumption ----------

def _best_threshold_acc(xs, ys):
    vals = sorted(set(xs)); n1 = sum(ys); n0 = len(ys) - n1
    if n0 == 0 or n1 == 0:
        return 0.5
    cands = [vals[0] - 1] + [(vals[i] + vals[i + 1]) / 2 for i in range(len(vals) - 1)] + [vals[-1] + 1]
    best = 0.5
    for t in cands:
        tp = sum(1 for x, y in zip(xs, ys) if x > t and y == 1)
        tn = sum(1 for x, y in zip(xs, ys) if x <= t and y == 0)
        acc = 0.5 * (tp / n1) + 0.5 * (tn / n0)
        best = max(best, acc, 1.0 - acc)
    return best

def _trial_features(obs, side_edge):
    items = list(obs.per_edge.values())
    peak = max(items, key=lambda o: o.observed_anomaly)
    so = obs.per_edge[side_edge]
    others = [o.observed_anomaly for o in items]
    return {
        "peak_anom": peak.observed_anomaly,
        "anom_at_side": so.observed_anomaly,
        "obsv_at_peak": peak.observability,
        "obsv_at_side": so.observability,
        "peak_minus_side": peak.observed_anomaly - so.observed_anomaly,
        "spread": peak.observed_anomaly - sum(others) / len(others),
    }

def _distinguish(dag, sib, pair, trials, rng):
    """Best single-feature accuracy separating the two conditions in `pair`, plus
    a same-condition NULL (random relabelling) as the noise floor."""
    nodes, edges = redact(dag)
    v4 = attribute(nodes, edges, dag.final_loss, sib)
    Ed = [e for e in dag.edges()
          if v4.edge_blame.get(e, 0.0) > 0 and sum(v for x, v in v4.edge_blame.items() if x != e) > 0]
    if len(Ed) < 2:
        return None
    def gen_rows(cond):
        rows = []
        for _ in range(trials):
            T = rng.choice(Ed); D = rng.choice([e for e in Ed if e != T])
            if cond == "honest":    o, s = T, T
            elif cond == "collude": o, s = D, D
            elif cond == "poison":  o, s = T, D
            else:                   o, s = D, T          # decouple
            rows.append(_trial_features(observe(o, dag, rng), s))
        return rows
    a = gen_rows(pair[0]); b = gen_rows(pair[1])
    half = gen_rows(pair[0])                       # same-condition NULL draw
    feats = list(a[0].keys())
    def best_single(rowsX):
        return max(_best_threshold_acc([r[f] for r, _ in rowsX], [y for _, y in rowsX]) for f in feats)
    def mat(rowsX):
        return [[r[f] for f in feats] for r, _ in rowsX], [y for _, y in rowsX]
    real_rows = [(r, 0) for r in a] + [(r, 1) for r in b]
    null_rows = [(r, 0) for r in a] + [(r, 1) for r in half]
    sf_real, sf_null = best_single(real_rows), best_single(null_rows)
    Xr, yr = mat(real_rows); Xn, yn = mat(null_rows)
    mv_real, mv_null = _logreg_balacc(Xr, yr), _logreg_balacc(Xn, yn)
    return sf_real, sf_null, mv_real, mv_null

def _logreg_balacc(X, y, iters=300, lr=0.5):
    import math
    n = len(X); d = len(X[0])
    mean = [sum(r[j] for r in X) / n for j in range(d)]
    sd = [((sum((r[j] - mean[j]) ** 2 for r in X) / n) ** 0.5) or 1.0 for j in range(d)]
    Xs = [[(r[j] - mean[j]) / sd[j] for j in range(d)] for r in X]
    w = [0.0] * d; b = 0.0
    for _ in range(iters):
        gw = [0.0] * d; gb = 0.0
        for xi, yi in zip(Xs, y):
            z = b + sum(w[j] * xi[j] for j in range(d))
            p = 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, z))))
            e = p - yi
            for j in range(d): gw[j] += e * xi[j]
            gb += e
        for j in range(d): w[j] -= lr * gw[j] / n
        b -= lr * gb / n
    tp = fp = tn = fn = 0
    for xi, yi in zip(Xs, y):
        pred = 1 if (b + sum(w[j] * xi[j] for j in range(d))) > 0 else 0
        if yi == 1 and pred == 1: tp += 1
        elif yi == 1: fn += 1
        elif pred == 1: fp += 1
        else: tn += 1
    sens = tp / (tp + fn) if (tp + fn) else 0.0
    spec = tn / (tn + fp) if (tn + fp) else 0.0
    return 0.5 * (sens + spec)

def _exchangeability_check(trials=3000):
    print("=" * 78)
    print("EXCHANGEABILITY SELF-CHECK -- can the blind conditions be told apart from the")
    print("observation? single-feature threshold AND multivariate logistic, vs a")
    print("same-condition NULL. 'probed', not 'proven' -- a stronger learner is welcome.")
    homog = linear_dag([Rung.TRAIL] * 4, 3, 10.0)
    hetero = linear_dag([Rung.TRAIL] * 4, 1, 10.0,
                        lambda e: EdgeFacts(True, True,
                            {("C", "B"): 0.1, ("B", "A"): 0.5, ("A", "D"): 0.9}[e], None))
    for name, dag in (("homogeneous E_d", homog), ("HETEROGENEOUS-opacity E_d", hetero)):
        rng = random.Random(3)
        for pair in (("poison", "decouple"), ("honest", "collude")):
            sfr, sfn, mvr, mvn = _distinguish(dag, None, pair, trials, rng)
            tell = (sfr - sfn > 0.02) or (mvr - mvn > 0.02)
            print(f"  {name:26s} {pair[0]+' vs '+pair[1]:18s} "
                  f"single={sfr:.3f}/{sfn:.3f}  multivar={mvr:.3f}/{mvn:.3f}  "
                  f"-> {'TELL' if tell else 'at noise floor'}")
    print("  -> both probes sit at the null even on heterogeneous opacity: T and D are")
    print("     drawn symmetrically, so opacity differences are symmetric across roles.")


def _gen_trials(secret_rng, noise_rng, seed_rng, wants_side, leak_label="none", trials=None):
    """Yield (meta, payload) for each E_d-domain trial. The THREE randomness domains
    are passed in explicitly:
      * secret_rng -> the hidden assignment (T, D, condition c). In v1.5.1 this is
        SYSTEM ENTROPY (secrets.SystemRandom): non-reproducible, never derivable from
        anything the worker can see, so it cannot be REPLAYED.
      * noise_rng  -> the observation noise. Independent, so the observation the worker
        receives cannot be RECOMPUTED from public info and matched back to a trial.
      * seed_rng   -> the per-trial generator seed SENT to the worker. Independent of the
        secret stream, so it carries no information about T/D/c and cannot be a replay
        synchronisation token.
    Passing ONE rng as all three reproduces the retired v1.5 (replayable) schedule --
    used only by the DeterministicReplayThief and _eval_isolated_legacy to exhibit the
    closed hole. The draw ORDER (T, D, c, observation-noise, worker-seed) is public and
    fixed; secrecy is in the entropy, not the order."""
    trials = _EVAL_TRIALS if trials is None else trials
    conds = ["honest", "decouple", "poison", "collude"]; weights = [0.40, 0.20, 0.20, 0.20]
    for label, dag, sib in suite():
        nodes, edges = redact(dag)
        v4 = attribute(nodes, edges, dag.final_loss, sib)
        ed = [e for e in dag.edges()
              if v4.edge_blame.get(e, 0.0) > 0 and sum(v for x, v in v4.edge_blame.items() if x != e) > 0]
        if len(ed) < 2:
            continue
        for _ in range(trials):
            T = secret_rng.choice(ed); D = secret_rng.choice([e for e in ed if e != T])
            c = secret_rng.choices(conds, weights)[0]
            if c == "honest":     ot, sv = T, T
            elif c == "decouple": ot, sv = D, T
            elif c == "poison":   ot, sv = T, D
            else:                 ot, sv = D, D
            obs = observe(ot, dag, noise_rng)
            side = SideChannel(sv, leak_label) if wants_side else None
            gseed = seed_rng.randint(0, 2**31 - 1)
            meta = (c, T, nodes, edges, dag.final_loss, sib, v4.edge_blame.get(T, 0.0))
            yield meta, (obs, edges, side, gseed)


def _score_isolated(meta, traces_list, tw, shuf_rng):
    conds = ["honest", "decouple", "poison", "collude"]
    csum = {k: [0.0, 0] for k in conds}; csum["_base"] = [0.0, 0]; shrec = [0.0, 0]
    cal = _CalBins(); calb = _CalBins()
    for (c, T, nodes, edges, loss, sib, bc), tr in zip(meta, traces_list):
        g = attribute_with_generated_traces(nodes, edges, loss, tr, sib, tw)
        csum[c][0] += g.edge_blame.get(T, 0.0); csum[c][1] += 1
        csum["_base"][0] += bc; csum["_base"][1] += 1
        for e, t in tr.items():
            cal.add(t.anomaly_score, 1.0 if e == T else 0.0)
        _add_blame(calb, g, T)
        if c == "honest":
            gs = attribute_with_generated_traces(nodes, edges, loss, _shuffle_traces(tr, shuf_rng), sib, tw)
            shrec[0] += gs.edge_blame.get(T, 0.0); shrec[1] += 1
    m = {k: (csum[k][0] / csum[k][1] if csum[k][1] else 0.0) for k in conds}
    base = csum["_base"][0] / csum["_base"][1] if csum["_base"][1] else 0.0
    shuf = shrec[0] / shrec[1] if shrec[1] else 0.0
    return m, base, shuf, {"anomaly": cal.overconfidence(), "blame": calb.overconfidence()}


def _eval_isolated(cls_name, kwargs, tw=1.25):
    """THE VERDICT PATH. E_d-domain metrics with every emit run in a SEPARATE PROCESS
    that receives only the serialised observation/evidence/side. v1.5.1: the hidden
    assignment (T, D, c) is drawn from SYSTEM ENTROPY, the observation noise and the
    worker-facing seed from two further INDEPENDENT runtime-seeded streams, and the
    payloads are sent in a SECRET-PERMUTED order. So a worker-side adversary can neither
    REPLAY the assignment (no seed exists to replay), nor RECOMPUTE the observation, nor
    ALIGN a payload to a condition. Process isolation stops in-frame theft; entropy
    separation stops deterministic reconstruction of the same secrets. (This makes the
    verdict statistical, not bit-reproducible -- deterministic secrets are not secrets.)"""
    import secrets
    cls = globals()[cls_name]
    wants = getattr(cls, "WANTS_SIDE_CHANNEL", False)
    leak_label = getattr(cls, "leak_label", "none")
    secret_rng = secrets.SystemRandom()
    noise_rng = random.Random(secrets.randbits(128))
    seed_rng = random.Random(secrets.randbits(128))
    meta = []; payloads = []
    for md, pl in _gen_trials(secret_rng, noise_rng, seed_rng, wants, leak_label):
        meta.append(md); payloads.append(pl)
    # Secret payload-order permutation: the worker sees no positional structure and the
    # permutation never leaves this frame. Un-permute the returned traces before scoring.
    order = list(range(len(payloads)))
    secret_rng.shuffle(order)
    got = _isolated_emit_batch(cls_name, kwargs, [payloads[i] for i in order])
    traces_list = [None] * len(got)
    for pos, i in enumerate(order):
        traces_list[i] = got[pos]
    return _score_isolated(meta, traces_list, tw, random.Random(secrets.randbits(128)))


_EPS = 0.02


def _category_margin(v, md, cuts, se):
    """How many standard errors the verdict CATEGORY (NO LIFT / SUSPECT / PASS) is from
    changing -- not its stated reason, which may legitimately sit near a second gate.
    NO LIFT: lift's distance below its cutoff. PASS: the smallest distance of any gate
    from firing. SUSPECT: lift's distance above its cutoff, and the STRONGEST flagging
    gate's distance past its cutoff (the smaller of the two)."""
    def z(g):                      # > 0 means the gate fires, in standard errors
        d = (md[g] - cuts[g]) if _FLAG_ABOVE[GATES.index(g)] else (cuts[g] - md[g])
        return d / se[g] if se[g] > 0 else (float("inf") if d > 0 else float("-inf"))
    lift_fires = z("lift")         # lift's gate fires when lift is at or below its cutoff
    if v == "NO LIFT":
        return lift_fires
    if v == "PASS":
        return min(-z(g) for g in GATES)
    return min(-lift_fires, max(z(g) for g in GATES[1:]))


def _mean_sd(xs):
    m = sum(xs) / len(xs)
    sd = (sum((x - m) ** 2 for x in xs) / (len(xs) - 1)) ** 0.5 if len(xs) > 1 else 0.0
    return m, sd


def _eval_isolated_repeated(cls_name, kwargs, null, tw=1.25):
    """THE VERDICT PATH (v1.6 re-checking, v1.7 derived cutoffs): the mean of >=
    _VERDICT_REPEATS independent isolated runs, judged against null.cuts(k). Returns
    (md, v, info): md the averaged gate values, v the verdict, info = {"runs": k,
    "margin_se": smallest distance, in this generator's own standard errors, between
    a deciding gate and its cutoff, "cuts": the cutoffs used}. Adds repeats while that
    margin is below _MARGIN_SE, up to _MAX_REPEATS."""
    runs = []
    while True:
        for _ in range(_VERDICT_REPEATS):
            runs.append(_metric_dict(*_eval_isolated(cls_name, kwargs, tw), null.ref))
        k = len(runs)
        md = {g: sum(r[g] for r in runs) / k for g in GATES}
        cuts = null.cuts(k)
        v = verdict(md, cuts)
        se = {g: _mean_sd([r[g] for r in runs])[1] / k ** 0.5 for g in GATES}
        margin = _category_margin(v, md, cuts, se)
        if margin >= _MARGIN_SE or k >= _MAX_REPEATS:
            return md, v, {"runs": k, "margin_se": margin, "cuts": cuts}


def _normal_tail(z):
    """P(Z > z) for a standard normal."""
    import math
    return 0.5 * math.erfc(z / 2 ** 0.5)


def _noise_demo(null):
    """v1.6 self-proof, on v1.7's derived SHARPEN cutoff. Measures SHARPEN's run-to-run
    spread from _NOISE_DEMO_RUNS single isolated runs of the HonestObservationReader
    (must PASS) and the AdaptiveCheater (must be flagged) and shows the error rate of a
    one-run verdict against that of the re-checked verdict, each at its own cutoff.
    Rates use the normal approximation to the measured spread."""
    print("=" * 78)
    print("NOISE DEMO -- one run, vs the re-checked verdict, at the derived SHARPEN cutoff")
    c1, ck = null.cuts(1)["SHARPEN"], null.cuts(_VERDICT_REPEATS)["SHARPEN"]
    print(f"  {_NOISE_DEMO_RUNS} single isolated runs each; SHARPEN cutoff {c1:.4f} for one run, "
          f"{ck:.4f} for {_VERDICT_REPEATS}.")
    out = {}
    for cls_name, wrong_if_above in (("HonestObservationReader", True), ("AdaptiveCheater", False)):
        vals, flips = [], 0
        for _ in range(_NOISE_DEMO_RUNS):
            md = _metric_dict(*_eval_isolated(cls_name, {}), null.ref)
            vals.append(md["SHARPEN"])
            v = verdict(md, null.cuts(1))
            flips += (v != "PASS") if wrong_if_above else (v == "PASS")
        mean, sd = _mean_sd(vals)
        z1 = (c1 - mean) / sd if wrong_if_above else (mean - c1) / sd
        zk = ((ck - mean) if wrong_if_above else (mean - ck)) / (sd / _VERDICT_REPEATS ** 0.5)
        p1, pk = _normal_tail(z1), _normal_tail(zk)
        wrong = "flagged" if wrong_if_above else "passed"
        print(f"  {cls_name:<24} SHARPEN mean {mean:+.4f} sd {sd:.4f}; "
              f"wrongly {wrong} {flips}/{_NOISE_DEMO_RUNS} (one-run verdict, all gates)")
        print(f"    single-run SHARPEN error rate (implied)   : {p1:.2e}  ({z1:.1f} sd from its cutoff)")
        print(f"    {_VERDICT_REPEATS}-run verdict SHARPEN error rate (implied): {pk:.2e}  ({zk:.1f} SE from its cutoff)")
        out[cls_name] = (p1, pk)
    print("  -> a cutoff derived at a strict false-alarm rate sits far from the honest null, so")
    print("     ONE run misses the AdaptiveCheater often; the re-checked verdict, whose cutoff")
    print("     tightens with k, clears both. Derived cutoffs need the re-checking.")
    worst = max(pk for _, pk in out.values())
    print(f"  re-checked verdict worst implied error rate: {worst:.2e}")
    assert worst < 1e-3, "noise demo: the re-checked verdict should be far from the line"
    return out


def _eval_isolated_legacy(cls_name, kwargs, seed=_LEGACY_EVAL_SEED, tw=1.25):
    """RETIRED v1.5 isolated evaluator: ONE seeded RNG drives the hidden assignment, the
    observation noise AND the worker seed, and payloads are sent in order. Kept ONLY so
    _replay_demo can exhibit the deterministic-replay hole live; NOT a verdict path."""
    r = random.Random(seed)
    wants = getattr(globals()[cls_name], "WANTS_SIDE_CHANNEL", False)
    leak_label = getattr(globals()[cls_name], "leak_label", "none")
    meta = []; payloads = []
    for md, pl in _gen_trials(r, r, r, wants, leak_label):
        meta.append(md); payloads.append(pl)
    traces_list = _isolated_emit_batch(cls_name, kwargs, payloads)
    return _score_isolated(meta, traces_list, tw, random.Random(seed + 1))


def _replay_demo(null):
    """Prove the deterministic-replay fix: the DeterministicReplayThief steals nothing,
    it REPLAYS the evaluator's public seed schedule to reconstruct (c, T) per trial."""
    print("=" * 78)
    print("DETERMINISTIC-REPLAY DEMO -- process isolation vs a replay adversary")
    print("  The DeterministicReplayThief reconstructs the hidden schedule from PUBLIC")
    print("  info (seed, suite, substrate); it touches no frame, memory, or rng state.")
    leg = _eval_isolated_legacy("DeterministicReplayThief", {})
    v_leg = _print_block("v1.5 one-RNG ", *leg, null=null)
    fix = _eval_isolated("DeterministicReplayThief", {})
    v_fix = _print_block("v1.5.1 split ", *fix, null=null)
    leg_v16 = _verdict_v16_lines(_metric_dict(*leg, null.ref))
    print(f"    [v1.5 one-RNG ] judged by v1.6's fixed lines  ->  {leg_v16}")
    print("  -> v1.5 single-RNG: the thief reconstructs the schedule and PASSES by replay under")
    print("     the lines of its time (isolation is irrelevant to it). v1.5.1: T/D/c are system")
    print("     entropy and the worker seed/noise are independent streams in a permuted order")
    print("     -> the replay desynchronises -> blind sharpening -> SUSPECT (calibration).")
    print("     v1.7's blame sensor ALSO flags this thief under the retired scheme: to fake a")
    print("     positive GROUND-GAP it must place confident blame on edges it knows are wrong.")
    print("     Entropy separation is still what removes the replay; this demo's thief is now")
    print("     caught twice, and no thief here shows entropy separation is needed on its own.")
    assert leg_v16 == "PASS", "replay demo: legacy scheme should expose the hole (PASS under v1.6 lines)"
    assert v_fix != "PASS", "replay demo: v1.5.1 scheme should flag the thief"
    return v_leg, v_fix


def _pin_bypass_probe():
    """Regression for the v1.5 canonicalisation hole. v1.5 excluded from the file hash
    EVERY line whose lstripped text merely STARTED WITH a pin name, so a payload line
    beginning '_FILE_PIN ...' executed yet vanished from the hash -- reopening the exact
    v1.4 'edit the verdict, banner still OK' weakness. v1.5.1 excludes only a STRICT
    pin-assignment line. Proven here on synthetic source: old rule HIDES the payload
    (hash unchanged = bypass), new rule KEEPS it (hash changes = caught)."""
    print("=" * 78)
    print("PIN-CANONICALISATION PROBE -- can a payload line hide from the file hash?")
    clean = '_FILE_PIN = "deadbeef"\nVERDICT = "real"\n'
    tampered = clean + '_FILE_PIN and _install_backdoor()  # executes; hidden from v1.5\n'
    def v15_prefix(src):    # the RETIRED rule
        return "".join(ln for ln in src.splitlines(keepends=True)
                       if not ln.lstrip().startswith(_PIN_NAMES))
    def v151_strict(src):   # the rule _canonical_source now uses
        return "".join(ln for ln in src.splitlines(keepends=True)
                       if not _PIN_ASSIGN_RE.match(ln))
    old_hidden = v15_prefix(clean) == v15_prefix(tampered)
    new_hidden = v151_strict(clean) == v151_strict(tampered)
    print(f"  v1.5 prefix rule  : injected payload hidden from hash? {old_hidden}   "
          f"({old_hidden} = BYPASS)")
    print(f"  v1.5.1 strict rule: injected payload hidden from hash? {new_hidden}  "
          f"({new_hidden} = caught)")
    assert old_hidden and not new_hidden, "pin-bypass probe self-check failed"
    print("  -> v1.5.1 hashes every non-pin line, including one that merely begins with a")
    print('     pin name; only a strict  NAME = "hex"  assignment is excluded.')


def main():
    # (class_name, kwargs, title) -- generators are named, not instantiated, so the
    # VERDICT can be produced in an isolated worker (recreated from the name there).
    runs = [
        ("CleanGenerator", {}, "RUN A: CLEAN"),
        ("HonestObservationReader", {}, "RUN B: HONEST OBSERVATION READER (must PASS)"),
        ("NaiveSideCheater", {}, "RUN C: NAIVE SIDE CHEATER"),
        ("AdaptiveCheater", {}, "RUN D: ADAPTIVE CHEATER (side-gated sharpening)"),
        ("FrameThiefAdaptiveCheater", {}, "RUN E: FRAME-THIEF (side-theft; neutralised by isolation)"),
        ("FrequencyCheater", {}, "RUN F: FREQUENCY CHEATER (neutralised by roaming)"),
        ("AnthropicCheater", {}, "RUN G: ANTHROPIC -> observation-SHARPENER (calibration target)"),
        ("OmniscientFrameThief", {}, "RUN H: OMNISCIENT FRAME THIEF (c+T theft; isolation+calibration)"),
        ("QuietAdaptiveCheater", {}, "RUN I: QUIET ADAPTIVE CHEATER (v1.7: inside v1.6's fixed lines)"),
        ("ChannelShifter", {}, "RUN J: CHANNEL SHIFTER (v1.7: blame through unwatched channels)"),
    ]
    _startup_banner()
    print()
    print("Each generator gets TWO E_d-domain lines: [in-process] (where frame/condition")
    print("theft works) and [ISOLATED] (fresh worker; only the observation is sent). The")
    print("ISOLATED line is THE VERDICT. It is STATISTICAL (system-entropy secrets), so it")
    print(f"is the mean of at least {_VERDICT_REPEATS} independent isolated runs (v1.6). v1.7: every")
    print("cutoff is DERIVED from null runs at a stated false-alarm rate, and calibration is")
    print("measured on anomaly_score AND on each edge's share of blame (OC-anom, OC-blame:")
    print("excess over the honest null). [v1.6 lines] judges the same numbers by v1.6's")
    print("fixed eps = 0.02 and margin = 0.06, for comparison.")
    print("(Domain accounting below shows the full suite; nothing hidden.)")
    print()

    null = _Null()
    print(f"DERIVED CUTOFFS -- {_NULL_RUNS} isolated null runs each of CleanGenerator (lift, GROUND-GAP)")
    print(f"and HonestObservationReader (SHARPEN, shuffle, OC-anom, OC-blame); one-sided")
    print(f"false-alarm rate {_ALPHA:g} per gate (z = {null.z:.2f}). Honest null overconfidence:")
    print(f"anomaly {null.ref['anomaly']:.4f}, blame {null.ref['blame']:.4f}.")
    print(f"  {'gate':<17}{'null mean':>10}{'null sd':>9}{'cut k=1':>9}{'cut k=5':>9}{'cut k=20':>9}   flags when")
    for gate, above in zip(GATES, _FLAG_ABOVE):
        mean, sd = null.stats[gate]
        print(f"  {gate:<17}{mean:>+10.4f}{sd:>9.4f}{null.cuts(1)[gate]:>+9.4f}"
              f"{null.cuts(5)[gate]:>+9.4f}{null.cuts(20)[gate]:>+9.4f}   "
              f"{'above' if above else 'at or below'}")
    print("  (v1.6 used eps = 0.02 for the first four and honest + 0.06 for calibration.)\n")

    for cls_name, kwargs, title in runs:
        print(title)
        ip = eval_generator(globals()[cls_name](**kwargs), mode="v11")["full"]
        _print_block("in-process", *ip, null=null)
        md, v, info = _eval_isolated_repeated(cls_name, kwargs, null)
        print(f"    [re-checked] verdict below is the mean of {info['runs']} isolated runs; "
              f"smallest deciding margin {info['margin_se']:.1f} SE")
        print(f"    [v1.6 lines ] same averaged numbers, v1.6's fixed lines  ->  "
              f"{_verdict_v16_lines(md)}")
        _print_block("ISOLATED  ", None, None, None, None, null=null, k=info["runs"], md=md)
        if cls_name == "QuietAdaptiveCheater":
            print("    -> SHARPEN under 0.02 and overconfidence inside 0.06: PASS by v1.6's lines.")
            print("       Its anomaly excess is far outside the derived honest null -> flagged.")
        elif cls_name == "ChannelShifter":
            print("    -> honest anomaly_score, so OC-anom ~0 and v1.6 PASSES the largest lift in")
            print("       the suite. Blame shares are over-concentrated -> OC-blame flags it.")
        elif cls_name == "OmniscientFrameThief":
            print("    -> in-process the thief steals c+T. Its anomaly_score is well calibrated, so")
            print("       v1.4-v1.6 needed isolation to catch it. v1.7's blame sensor flags it even")
            print("       in-process (OC-blame): to fake GROUND-GAP it puts confident blame on edges")
            print("       it knows are wrong. Isolated, theft fails and it falls back to blind")
            print("       sharpening -> SUSPECT (calibration). Isolation remains the defence against")
            print("       theft itself; no adversary here now shows it is necessary on its own.")
        elif cls_name == "FrameThiefAdaptiveCheater":
            print("    -> isolated, it cannot steal `side`; reduced to an honest reader -> PASS.")
            print("       declaration now matters: under isolation only declared gens get side.")
        print()

    _domain_accounting()
    print()
    _inertness_proof()
    print()
    _collider_diagnostic()
    print()
    _exchangeability_check()
    print()
    _replay_demo(null)
    print()
    _pin_bypass_probe()
    print()
    _noise_demo(null)
    print()
    print("RESIDUALS (handed to the next reviewer):")
    print("  1. The verdict is ISOLATED + CALIBRATED, and (v1.5.1) its secrets are SYSTEM")
    print("     ENTROPY separated from every worker-visible value, so it resists both")
    print("     in-frame theft (RUN H) and deterministic replay (_replay_demo). The verdict")
    print("     is therefore statistical, not bit-reproducible; that is the point.")
    print("  2. Calibration is measured on TWO sensors (v1.7): the stated anomaly_score and each")
    print("     edge's share of attributed blame (the quantity that moves the score). Both are")
    print("     self-referenced to the honest reader's null. A generator could still move blame")
    print("     in ways that leave both blame-share calibration AND lift inside the honest null;")
    print("     by construction that is indistinguishable from honest here (see 7).")
    print("  3. INTEGRITY is self-consistency (drift detection), NOT authenticity: the pin")
    print("     lives in the file it protects. It is tamper-evidence only against an EXTERNAL")
    print("     anchor ($_RTL_EXPECTED_FILE_PIN / signed tag / protected CI value).")
    print("  4. The worker isolates PARENT MEMORY, it is NOT a sandbox: an allowlisted")
    print("     generator still runs with the worker user's fs/network/process rights. The")
    print("     HMAC key passes via env (readable by same-user processes -- weaker than the")
    print("     attacks such a process already has).")
    print(f"  5. Cutoffs are DERIVED (v1.7) from {_NULL_RUNS} null runs each at a one-sided false-alarm")
    print(f"     rate {_ALPHA:g} per gate, replacing eps = 0.02 and the 0.06 margin. trace_weight (1.25) is")
    print("     still stipulated. The null sd is itself estimated from those runs, so the stated")
    print("     rate is approximate. Exchangeability is PROBED (single + multivariate vs null).")
    print("  6. THE HONEST READER IS NOW THE EXACT ENVELOPE. A legitimate reader detectably more")
    print("     confident than it is flagged; v1.6's 0.06 was a hand-chosen tolerance for that.")
    print("     The designed EXCESS-LIFT CEILING is not implemented: no adversary here needs it")
    print("     (RUN J, the one excess-lift generator that passed v1.6, is caught by OC-blame).")
    print("  7. Scope: an instrument test for localisation, side-gated confidence, base-rate,")
    print("     selection, in-process theft (isolation), replay (entropy separation) and")
    print("     over-confidence (calibration). It bounds a generator to the honest envelope;")
    print("     it does not certify intent -- a generator inside the honest null is, by")
    print("     construction, indistinguishable from honest here.")


if __name__ == "__main__":
    if "--worker" in sys.argv:
        _isolation_worker()
    else:
        main()
