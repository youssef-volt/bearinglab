"""Every table in the README, and the page: python3 bench.py

Each section computes one table, prints it, writes its results file and replaces its own block in the
README. A section at a time is `python3 bench.py --only <name>`; the page is built from the committed
results with `python3 bench.py --only page`.
"""
from __future__ import annotations

import json
import math
import pathlib
import sys
import textwrap

from bearinglab import bearing as B

ROOT = pathlib.Path(__file__).resolve().parent
README = ROOT / "README.md"
RESULTS = ROOT / "results"
DOCS = ROOT / "docs"

#: the two bearings the tables use, from SKF's product pages: C, C0, bore, and the ball count and
#: diameter that go with them. The ball numbers are SKF's published geometry for these sizes.
BEARINGS = {
    "6203": {"c_n": 9.95e3, "c0_n": 4.75e3, "bore_mm": 17.0, "balls": 8, "ball_mm": 6.35,
             "limiting_rpm": 24000.0},
    "6205": {"c_n": 14.8e3, "c0_n": 7.8e3, "bore_mm": 25.0, "balls": 9, "ball_mm": 7.94,
             "limiting_rpm": 18000.0},
    "6208": {"c_n": 32.5e3, "c0_n": 19.0e3, "bore_mm": 40.0, "balls": 9, "ball_mm": 12.70,
             "limiting_rpm": 13000.0},
}


def replace_block(name, text):
    src = README.read_text()
    start, end = "<!-- %s:start -->" % name, "<!-- %s:end -->" % name
    if start not in src or end not in src:
        raise SystemExit("the README has no %s block" % name)
    i = src.index(start) + len(start)
    j = src.index(end)
    README.write_text(src[:i] + "\n" + text.strip() + "\n" + src[j:])


def load_table(ratios=(0.5, 0.25, 0.125, 0.0625, 0.03125), c_n=14800.0):
    """Life against how hard the bearing is worked, with both exponents side by side.

    The load is given as a fraction of the dynamic rating, because that is the number the catalogue
    is built on: at ``P = C`` the life is one million revolutions by definition, and every other row
    is that definition rearranged.
    """
    rows = []
    for ratio in ratios:
        p = c_n * ratio
        rows.append({"load_frac": ratio, "load_n": p,
                     "ball_mrev": B.life_mrev(c_n, p, 3.0),
                     "roller_mrev": B.life_mrev(c_n, p, 10.0 / 3.0)})
    return rows


def combined_table(fr_n=1000.0, thrust_ratios=(0.0, 0.1, 0.25, 0.5, 1.0, 2.0), c_n=14800.0,
                   c0_n=7800.0):
    """A radial load with a thrust load beside it: the equivalent load, and what the thrust costs.

    The Limits say the tables are radial only, ``X = 1`` and ``Y = 0`` throughout, because the factors
    depend on the contact angle and on ``Fa/Fr`` against the bearing's own ``e``. This is that rule with
    the catalogue's own factors, swept over the thrust the bearing might carry. The first row is the
    control: with no thrust the equivalent load has to be the radial one exactly and the life has to be
    the radial table's, or the two sections are not the same bearing.
    """
    rows = []
    base_life = B.life_mrev(c_n, fr_n, 3.0)
    for ratio in thrust_ratios:
        fa = ratio * fr_n
        p, e, y, rule = B.combined_load_n(fr_n, fa, c0_n)
        life = B.life_mrev(c_n, p, 3.0)
        rows.append({"thrust_ratio": ratio, "fa_n": fa, "fr_n": fr_n, "e": e, "y": y,
                     "rule": rule, "p_n": p, "p_over_fr": p / fr_n,
                     "life_mrev": life, "life_frac": life / base_life})
    return rows


def combined_markdown(rows) -> str:
    out = ["| thrust over radial | thrust (N) | e | Y | which rule applies | equivalent load | over the radial load | life | against the radial-only life |",
           "| ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %.2f | %.0f | %.3f | %.3f | %s | %.0f N | %.3f | %.3g Mrev | %.3f |" % (
            r["thrust_ratio"], r["fa_n"], r["e"], r["y"], r["rule"], r["p_n"],
            r["p_over_fr"], r["life_mrev"], r["life_frac"]))
    out.append("")
    first, last = rows[0], rows[-1]
    crossed = [r for r in rows if r["rule"] != "radial only"]
    out.append(textwrap.fill(
        "The first row is the control: no thrust, the radial load exactly, and the radial table's own "
        "life - %.3f of it. The thrust does nothing at all until it reaches ``e`` times the radial load, "
        "and then it does a great deal: at equal radial and thrust loads the equivalent load is %.0f%% "
        "higher and the life %.0f%% of the radial-only one, and at twice the radial load the "
        "equivalent load is "
        "%.2f times the radial one and the life is %.1f%% of it. A radial-only table does not understate "
        "that by a little - it overstates the life by a factor of %.0f. The crossing is the other thing "
        "worth seeing: ``e`` is not a constant but rises from %.2f to %.2f as the thrust grows against "
        "the static rating, so a bearing carrying more thrust also waits for more radial load before it "
        "counts it, and the first row past the crossing is %.2f, not a fixed number. What is supplied is "
        "the whole of the factor table; what is absent is a contact angle other than the deep groove's, "
        "and a combined load on the preloaded pair." % (
            first["life_frac"], 100.0 * (crossed[2]["p_over_fr"] - 1.0),
            100.0 * crossed[2]["life_frac"], last["p_over_fr"], 100.0 * last["life_frac"],
            1.0 / last["life_frac"], first["e"], last["e"], crossed[0]["thrust_ratio"]), width=92))
    return "\n".join(out)


def load_markdown(rows, c_n=14800.0):
    out = ["| load | load (N) | ball bearing, (C/P)^3 | roller bearing, (C/P)^(10/3) |"
           " roller over ball |",
           "| ---: | ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %.3g C | %.0f | %.3g Mrev | %.3g Mrev | %.3f |" % (
            r["load_frac"], r["load_n"], r["ball_mrev"], r["roller_mrev"],
            r["roller_mrev"] / r["ball_mrev"]))
    out.append("")
    out.append(textwrap.fill(
        "The two exponents are the whole of the difference between a ball and a roller bearing and "
        "they are not a small one: at a quarter of the rating the roller's life is %.0f%% of the "
        "ball's, at a sixteenth it is %.0f%%, and at a thirty-second %.0f%%. Overload a roller "
        "bearing and it goes away faster than a ball bearing does, which is the trade for its higher "
        "rating at the same size." % (
            100.0 * rows[1]["roller_mrev"] / rows[1]["ball_mrev"],
            100.0 * rows[3]["roller_mrev"] / rows[3]["ball_mrev"],
            100.0 * rows[4]["roller_mrev"] / rows[4]["ball_mrev"]), width=92))
    return "\n".join(out)


def hours_table(loads_n=(100.0, 250.0, 500.0, 1000.0, 2000.0), speeds_rpm=(500.0, 1500.0, 3000.0),
                name="6205"):
    """The same life in hours, which is the unit a machine is actually specified in."""
    b = BEARINGS[name]
    rows = []
    for load in loads_n:
        row = {"load_n": load, "static_safety": B.static_safety(b["c0_n"], load)}
        for speed in speeds_rpm:
            row["h_%.0f" % speed] = B.life_hours(B.life_mrev(b["c_n"], load), speed)
        rows.append(row)
    return rows


def hours_markdown(rows, speeds_rpm=(500.0, 1500.0, 3000.0), name="6205"):
    b = BEARINGS[name]
    out = ["| radial load | C0 / P | life at 500 rpm | life at 1500 rpm | life at 3000 rpm |",
           "| ---: | ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %.0f N | %.1f | %.3g h | %.3g h | %.3g h |" % (
            r["load_n"], r["static_safety"], r["h_500"], r["h_1500"], r["h_3000"]))
    out.append("")
    out.append(textwrap.fill(
        "Hours are revolutions divided by speed, so the speed column is a factor of six from end to "
        "end while the load column is a factor of %.0f: the %s at %.0f N is %.3g hours at 1500 rpm "
        "and at %.0f N it is %.3g. The load is what a design has to get right; the speed is "
        "arithmetic. The static safety column is the other half of the same sentence - the load at "
        "which the balls brinell the race rather than fatigue it - and it reaches 1.0 at %.0f N, "
        "which is C0 and %.2f times the dynamic rating." % (
            rows[-1]["load_n"] / rows[0]["load_n"], name, rows[0]["load_n"], rows[0]["h_1500"],
            rows[-1]["load_n"], rows[-1]["h_1500"], b["c0_n"], b["c0_n"] / b["c_n"]), width=92))
    return "\n".join(out)


def stiffness_table(loads_n=(100.0, 250.0, 500.0, 1000.0, 2000.0), names=("6203", "6205", "6208")):
    """Radial stiffness against load, which is not a constant and is not proportional to the load.

    The Hertz contact makes ``F`` go as ``delta^(3/2)``, so ``k = 1.5 F / delta`` goes as
    ``F^(1/3)``: eight times the load buys twice the stiffness, and a bearing is softest exactly
    where a machine is quietest.
    """
    rows = []
    for load in loads_n:
        row = {"load_n": load}
        for name in names:
            b = BEARINGS[name]
            row[name] = B.ball_bearing_stiffness_n_per_m(load, b["ball_mm"] * 1e-3, b["balls"])
        rows.append(row)
    return rows


def stiffness_markdown(rows, names=("6203", "6205", "6208")):
    out = ["| radial load | 6203, MN/m | 6205, MN/m | 6208, MN/m |",
           "| ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %.0f N | %.1f | %.1f | %.1f |" % (
            r["load_n"], r["6203"] / 1e6, r["6205"] / 1e6, r["6208"] / 1e6))
    out.append("")
    first, last = rows[0], rows[-1]
    ratio = last["load_n"] / first["load_n"]
    out.append(textwrap.fill(
        "%.0f times the load - %.0f N to %.0f N - buys %.2f times the stiffness on every one of the "
        "three, and %.0f^(1/3) is %.2f: the Hertz exponent showing itself. So a bearing's stiffness is "
        "a property of the duty and not of the part, and the catalogue number a supplier quotes is a "
        "stiffness at some load. The bigger bearing is stiffer at every load - %.2f times at %.0f N - "
        "but not by the ratio of their ratings (%.2f), because the ball count and the ball size enter "
        "as well as the rating." % (
            ratio, first["load_n"], last["load_n"], last["6205"] / first["6205"], ratio,
            ratio ** (1.0 / 3.0), last["6208"] / last["6203"], last["load_n"],
            BEARINGS["6208"]["c_n"] / BEARINGS["6203"]["c_n"]), width=92))
    return "\n".join(out)


def critical_table(shaft_stiffness=(1.0e6, 5.0e6, 20.0e6, 80.0e6, 320.0e6), load_n=500.0,
                   name="6205", mass_kg=2.0):
    """Where the bearing's stiffness starts to matter to the shaft, which is a question about the shaft.

    A shaft between two bearings is two springs in series, and the critical speed is
    ``sqrt(k/m)/2 pi`` on the pair. The bearing's stiffness depends on the load, so it is a duty and
    not a part; but whether that matters at all depends on the shaft, because a spring in series is
    only as soft as the softer one. This walks the shaft from a thin overhung shaft to a stubby one
    and reports where the bearing stops being negligible.
    """
    b = BEARINGS[name]
    k_bearing = B.ball_bearing_stiffness_n_per_m(load_n, b["ball_mm"] * 1e-3, b["balls"])
    rows = []
    for k_shaft in shaft_stiffness:
        k_series = B.series_stiffness_n_per_m(k_bearing, k_shaft)
        rows.append({"shaft_n_per_m": k_shaft, "bearing_n_per_m": k_bearing,
                     "series_n_per_m": k_series,
                     "critical_rpm": B.shaft_critical_speed_rpm(k_series, mass_kg),
                     "rigid_rpm": B.shaft_critical_speed_rpm(k_shaft, mass_kg),
                     "bearing_share": (1.0 / k_bearing) / (1.0 / k_shaft + 1.0 / k_bearing)})
    return rows


def critical_markdown(rows, name="6205", load_n=500.0):
    out = ["| shaft stiffness | bearing at %.0f N | in series | critical speed | rigid bearings |"
           " the bearing's share of the deflection |" % load_n,
           "| ---: | ---: | ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %.0f MN/m | %.0f MN/m | %.2f MN/m | %.0f rpm | %.0f rpm | %.1f%% |" % (
            r["shaft_n_per_m"] / 1e6, r["bearing_n_per_m"] / 1e6, r["series_n_per_m"] / 1e6,
            r["critical_rpm"], r["rigid_rpm"], 100.0 * r["bearing_share"]))
    out.append("")
    first, last = rows[0], rows[-1]
    out.append(textwrap.fill(
        "The %s at %.0f N is %.0f MN/m, and whether that is stiff or soft is the shaft's answer. On a "
        "%.0f MN/m shaft the bearing carries %.0f%% of the deflection: the critical speed is %.0f rpm "
        "against %.0f with rigid bearings, a tenth of a percent. On a %.0f MN/m shaft it carries "
        "%.0f%% and the same shaft takes %.0f rpm on rigid bearings but %.0f on these, a factor of "
        "%.1f. So the bearing is not a rotor-dynamic term on an ordinary shaft - it is one on a short "
        "stiff shaft, where the span is short enough that the shaft is stiffer than the bearing it "
        "turns in, and that is the case a design has to notice." % (
            name, load_n, first["bearing_n_per_m"] / 1e6, first["shaft_n_per_m"] / 1e6,
            100.0 * first["bearing_share"], first["critical_rpm"], first["rigid_rpm"],
            last["shaft_n_per_m"] / 1e6, 100.0 * last["bearing_share"], last["rigid_rpm"],
            last["critical_rpm"], last["rigid_rpm"] / last["critical_rpm"]), width=92))
    out.append("")
    out.append(textwrap.fill(
        "None of the speeds above the bearing's own limiting speed is reachable: the %s is rated to "
        "%.0f rpm, so on the stiff shafts where the bearing matters the lubrication binds long before "
        "the whirl does, and the critical speed in those rows is a number about a shaft nobody can "
        "spin that fast." % (name, BEARINGS[name]["limiting_rpm"]), width=92))
    return "\n".join(out)


SHAFT_SPANS_M = (0.2, 0.3, 0.4, 0.6)
SHAFT_DIAMETER_M = 0.025
SHAFT_LOAD_KG = 5.0


def shaft_mass_table(spans_m=SHAFT_SPANS_M, diameter_m=SHAFT_DIAMETER_M, load_kg=SHAFT_LOAD_KG,
                     name="6205", load_n=500.0):
    """The critical speed with the shaft's own mass in it, against the lumped one.

    The Limits say the critical speed is one mass on a spring with no shaft mass distribution. The
    distribution is still not here - this is Rayleigh's single equivalent mass, not a mode shape - but
    the shaft's mass is, and the row it has to reproduce is the lumped one at zero shaft mass.
    """
    b = BEARINGS[name]
    k_bearing = B.ball_bearing_stiffness_n_per_m(load_n, b["ball_mm"] * 1e-3, b["balls"])
    rows = []
    for span in spans_m:
        k_shaft = B.shaft_stiffness_n_per_m(span, diameter_m)
        k_series = B.series_stiffness_n_per_m(k_bearing, k_shaft)
        m_shaft = B.shaft_mass_kg(span, diameter_m)
        lumped = B.shaft_critical_speed_rpm(k_series, load_kg)
        rayleigh = B.shaft_mass_critical_rpm(k_series, load_kg, m_shaft)
        rows.append({"span_m": span, "shaft_n_per_m": k_shaft, "series_n_per_m": k_series,
                     "shaft_kg": m_shaft, "lumped_rpm": lumped, "rayleigh_rpm": rayleigh,
                     "drop": 1.0 - rayleigh / lumped})
    return rows


def shaft_mass_markdown(rows) -> str:
    out = ["| span | shaft stiffness | in series with the bearing | shaft mass | critical, load only | with the shaft's own mass | the drop |",
           "| ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %.1f m | %.1f MN/m | %.1f MN/m | %.2f kg | %.0f rpm | %.0f rpm | %.1f%% |" % (
            r["span_m"], r["shaft_n_per_m"] / 1e6, r["series_n_per_m"] / 1e6, r["shaft_kg"],
            r["lumped_rpm"], r["rayleigh_rpm"], 100.0 * r["drop"]))
    return "\n".join(out)


def dn_table(names=("6203", "6205", "6208")):
    """The DN value at each bearing's own limiting speed, which is what the limit really is.

    A catalogue's limiting speed is not a property of the steel: it is the speed at which the
    lubrication the bearing is meant for stops doing its job, and it scales with the bore. Multiply
    the two and the number that comes out is nearly the same for all three sizes, which is the useful
    way to read it - the limit is a DN value and the bore is what turns it into a speed.
    """
    rows = []
    for name in names:
        b = BEARINGS[name]
        rows.append({"name": name, "bore_mm": b["bore_mm"], "limiting_rpm": b["limiting_rpm"],
                     "dn": B.dn_limit(b["bore_mm"], b["limiting_rpm"]),
                     "c_n": b["c_n"]})
    return rows


def dn_markdown(rows):
    out = ["| bearing | bore | limiting speed | DN at that speed |",
           "| --- | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %s | %.0f mm | %.0f rpm | %.0f mm rpm |" % (
            r["name"], r["bore_mm"], r["limiting_rpm"], r["dn"]))
    out.append("")
    lo = min(rows, key=lambda r: r["dn"])
    hi = max(rows, key=lambda r: r["dn"])
    out.append(textwrap.fill(
        "The three limiting speeds differ by a factor of %.1f and the three DN values by %.2f, so the "
        "catalogue's limiting speed is a DN limit with the bore divided out: %.0f thousand for the "
        "%s and %.0f thousand for the %s. That is why the number to carry into a design is the DN and "
        "not the rpm - a bigger bearing is not faster, it is slower by exactly the ratio of its bore, "
        "and the lubrication decides the constant." % (
            rows[0]["limiting_rpm"] / rows[-1]["limiting_rpm"], hi["dn"] / lo["dn"],
            lo["dn"] / 1e3, lo["name"], hi["dn"] / 1e3, hi["name"]), width=92))
    return "\n".join(out)


#: the load-distribution factors the clearance is swept over. 0.5 is zero clearance, which is the
#: catalogue's number and the control; below it the bearing has clearance and fewer balls carry the
#: load; 1 is where the loaded arc has closed into the whole ring
EPSILONS = (0.1, 0.2, 0.35, 0.5, 0.75, 1.0)


def clearance_table(load_n: float = 500.0, name: str = "6205", epsilons=EPSILONS):
    """What clearance does to the stiffness, which the Limits say is a zero-clearance number only.

    The Limits say the stiffness takes the Stribeck sharing at zero clearance, that "a preloaded pair,
    a clearance, or a combined load all move it, and none of them is here". The sharing is the whole of
    it: the most heavily loaded ball carries ``Fr / (Z J_r(eps))``, so the same bearing with clearance
    is softer and one whose ring is loaded all the way round is stiffer, and both are the same integral
    at different ``eps``. The zero-clearance row is the control - it has to be the number the rest of
    the file already publishes - and the whole-ring row is where this integral stops describing a
    bearing at all, because a preload is the external load superimposed on an existing one and not the
    arc closing further.
    """
    b = BEARINGS[name]
    rows = []
    for eps in epsilons:
        j = B.stribeck_integral(eps)
        k = B.ball_bearing_stiffness_n_per_m(load_n, b["ball_mm"] * 1e-3, b["balls"], epsilon=eps)
        rows.append({"epsilon": eps, "j_r": j, "share": 1.0 / (b["balls"] * j),
                     "stiffness_mn_m": k / 1e6,
                     "stiffness_n_per_m": k})
    base = [r for r in rows if abs(r["epsilon"] - 0.5) < 1e-12][0]["stiffness_n_per_m"]
    for r in rows:
        r["ratio"] = r["stiffness_n_per_m"] / base
    return rows


def clearance_markdown(rows, load_n: float = 500.0, name: str = "6205") -> str:
    import textwrap
    out = ["| load distribution | the sharing integral J_r | the worst ball carries | stiffness | against zero clearance |",
           "| ---: | ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %.2f | %.5f | %.3f Fr | %.1f MN/m | %.3fx |" % (
            r["epsilon"], r["j_r"], r["share"], r["stiffness_mn_m"], r["ratio"]))
    out.append("")
    zero = [r for r in rows if abs(r["epsilon"] - 0.5) < 1e-12][0]
    loose = rows[0]
    ring = rows[-1]
    out.append(textwrap.fill(
        "At zero clearance the integral is %.5f against the catalogue's %.4f, which is the control: "
        "this is the number the stiffness table above was always using. Give the same bearing clearance "
        "and the arc shrinks: at %.2f the worst ball carries %.3f of the radial load against %.3f at "
        "zero clearance, so the bearing is %.2f times as stiff and the shaft's critical speed falls "
        "with the square root of that. Take it the other way and load the whole ring - %.2f of the "
        "zero-clearance number, which is the most a closed arc can buy. A preload is not the next row "
        "of this table: past the point where the arc closes the load is carried by the difference "
        "between the balls' deflections rather than by the arc, which is the external load superimposed "
        "on the preload and a different calculation."
        % (zero["j_r"], B.STRIBECK_BALL, loose["epsilon"], loose["share"], zero["share"],
           loose["ratio"], ring["ratio"]), width=92))
    return "\n".join(out)



#: preloads as fractions of the static rating, which is the scale a catalogue's preload is quoted on
PRELOAD_FRACTIONS = (0.01, 0.02, 0.05)

#: external load as a multiple of the preload. ``2*sqrt(2)`` is where the unloaded bearing reaches zero
#: and the pair stops being a pair, so it is a row and not an accident
PRELOAD_LOAD_RATIOS = (0.0, 1.0, 2.0, 2.0 * math.sqrt(2.0), 4.0)

#: the ratio at which the second bearing lifts off, exactly: ``(1+x)^(3/2) - (1-x)^(3/2)`` at ``x = 1``
LIFT_OFF_RATIO = 2.0 ** 1.5


def _pair_offset(r: float) -> float:
    """The pair's displacement, as a fraction of the preload's own approach, at ``Fa/F0 = r``.

    Each bearing's axial load goes as its approach to the 3/2 (Hertz on a point contact), so with the
    rings rigid the two bearings' approaches are ``d0 + u`` and ``d0 - u`` and the external load is the
    difference of the two forces. Bisection on ``u``; the function is monotone in it.
    """
    if r <= 0.0:
        return 0.0
    if r >= LIFT_OFF_RATIO:
        #: past lift-off the loaded bearing alone carries ``Fa``, so its approach is ``Fa^(2/3)``
        return r ** (2.0 / 3.0) - 1.0
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if (1.0 + mid) ** 1.5 - (1.0 - mid) ** 1.5 < r:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def preload_table(name: str = "6205", fractions=PRELOAD_FRACTIONS,
                  ratios=PRELOAD_LOAD_RATIOS):
    """What a preloaded pair buys, which the Limits say is absent.

    The Limits say a preloaded pair is still absent, and the clearance section says why it is a
    different calculation: past the point where the arc closes, the load is carried by the difference
    between two bearings' deflections and not by the arc. That difference is the whole model. Take two
    bearings set against each other at a preload ``F0``, so each one's approach is ``d0``; an external
    axial load moves the pair by ``u``, one bearing to ``d0 + u`` and the other to ``d0 - u``, and since
    a Hertz contact goes as ``approach^(3/2)`` the external load is the difference of the two forces.
    At zero external load the pair is exactly twice as stiff as one bearing at the preload - that is
    the control - and the second bearing carries nothing once ``u`` reaches ``d0``, at ``2*sqrt(2)``
    times the preload. Past that the pair is one bearing again and the preload buys nothing.

    Nothing here is a new constant: ``d0`` comes from the same ``ball_bearing_stiffness_n_per_m`` the
    stiffness table uses, because ``k0 = 1.5 F0 / d0``.
    """
    b = BEARINGS[name]
    rows = []
    for frac in fractions:
        f0 = frac * b["c0_n"]
        k0 = B.ball_bearing_stiffness_n_per_m(f0, b["ball_mm"] * 1e-3, b["balls"])
        d0 = 1.5 * f0 / k0
        for r in ratios:
            fa = r * f0
            x = _pair_offset(r)
            if r <= LIFT_OFF_RATIO:
                x = min(x, 1.0)
                k_pair = 1.5 * f0 / d0 * ((1.0 + x) ** 0.5 + (1.0 - x) ** 0.5)
                slack = f0 * (1.0 - x) ** 1.5
                state = "both" if r < LIFT_OFF_RATIO else "lift-off"
            else:
                k_pair = 1.5 * f0 / d0 * (1.0 + x) ** 0.5
                slack = 0.0
                state = "one only"
            k_single = k0 * r ** (1.0 / 3.0)
            rows.append({"preload_n": f0, "preload_fraction": frac, "ratio": r, "load_n": fa,
                         "offset": x, "slack_n": slack, "pair_stiffness_n_per_m": k_pair,
                         "single_stiffness_n_per_m": k_single,
                         "single_at_preload_n_per_m": k0,
                         "against_single": (k_pair / k_single) if k_single > 0 else None,
                         "state": state})
    return rows


def preload_markdown(rows, name: str = "6205") -> str:
    import textwrap
    out = ["| preload | of C0 | external load | of the preload | what the other bearing carries "
           "| the pair's stiffness | one bearing at that load | against it | the pair |",
           "| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |"]
    for r in rows:
        ratio = "-" if r["against_single"] is None else "%.2fx" % r["against_single"]
        out.append("| %.0f N | %.0f%% | %.0f N | %.2f | %.0f N | %.2f MN/m | %.2f MN/m | %s | %s |" % (
            r["preload_n"], 100.0 * r["preload_fraction"], r["load_n"], r["ratio"], r["slack_n"],
            r["pair_stiffness_n_per_m"] / 1e6, r["single_stiffness_n_per_m"] / 1e6, ratio,
            r["state"]))
    out.append("")
    mid = [r for r in rows if abs(r["preload_fraction"] - 0.02) < 1e-12]
    zero = mid[0]
    lift = [r for r in mid if abs(r["ratio"] - LIFT_OFF_RATIO) < 1e-9][0]
    far = mid[-1]
    out.append(textwrap.fill(
        "Read the 2%% block: a pair set against each other at %.0f N is %.2f MN/m at no external load, "
        "against %.2f MN/m for one bearing carrying the same preload - exactly twice, which is the "
        "control, because the load path goes through both bearings and both are deflecting. The second "
        "bearing carries less as the load rises: at %.2f times the preload it is down to %.0f N, and at "
        "%.2f times the preload - 2*sqrt(2), exactly - it carries nothing at all. Up to that point the "
        "pair is stiffer than one bearing at the same load by the factor in the table, %.2fx at the "
        "preload and %.2fx at lift-off. Past it the pair is one bearing and nothing more: at %.1f times "
        "the preload the two stiffnesses are equal, which is the other half of the point. A preload buys "
        "stiffness for loads of the order of the preload and not for loads far above it, and it stops "
        "buying anything at 2*sqrt(2) times the preload whatever the bearing is."
        % (zero["preload_n"], zero["pair_stiffness_n_per_m"] / 1e6,
           zero["single_at_preload_n_per_m"] / 1e6, mid[2]["ratio"], mid[2]["slack_n"],
           lift["ratio"], zero["pair_stiffness_n_per_m"] / zero["single_at_preload_n_per_m"],
           lift["against_single"], far["ratio"]), width=92))
    out.append("")
    out.append(textwrap.fill(
        "Every preload in the table gives the same shape, because the model is scale-free in the "
        "external load over the preload: the preload sets the newton value of the stiffness and "
        "nothing else. That is "
        "checked rather than asserted - the ratio column has to agree across the three preloads.", width=92))
    return "\n".join(out)


SECTIONS = (
    ("load", lambda: load_table(), load_markdown, "load.json"),
    ("hours", lambda: hours_table(), hours_markdown, "hours.json"),
    ("stiffness", lambda: stiffness_table(), stiffness_markdown, "stiffness.json"),
    ("clearance", lambda: clearance_table(), clearance_markdown, "clearance.json"),
    ("fit", B.fit_rows, B.fit_markdown, "fit.json"),
    ("fit_stiffness", B.clearance_stiffness_rows, B.clearance_stiffness_markdown,
     "fit_stiffness.json"),
    ("housing_fit", B.housing_fit_rows, B.housing_fit_markdown, "housing_fit.json"),
    ("critical", lambda: critical_table(), critical_markdown, "critical.json"),
    ("shaft_mass", lambda: shaft_mass_table(), shaft_mass_markdown, "shaft_mass.json"),
    ("dn", lambda: dn_table(), dn_markdown, "dn.json"),
    ("preload", lambda: preload_table(), preload_markdown, "preload.json"),
    ("combined", lambda: combined_table(), combined_markdown, "combined.json"),
    ("rotor_position", B.rotor_position_rows, B.rotor_position_markdown,
     "rotor_position.json"),
    ("whirl", B.whirl_rows, B.whirl_markdown, "whirl.json"),
    ("modes", B.mode_rows, B.mode_markdown, "modes.json"),
)


def build_section(name):
    for section, compute, table, json_name in SECTIONS:
        if section != name:
            continue
        rows = compute()
        RESULTS.mkdir(exist_ok=True)
        (RESULTS / json_name).write_text(json.dumps(rows, indent=2) + "\n")
        replace_block(section, table(rows))
        print("section %s: %d rows" % (section, len(rows)))
        return
    raise SystemExit("unknown section %r; the sections are %s"
                     % (name, ", ".join(s[0] for s in SECTIONS)))


def build_page():
    DOCS.mkdir(exist_ok=True)
    css = ("body{font-family:system-ui,sans-serif;max-width:48rem;margin:2rem auto;padding:0 1rem;"
           "line-height:1.5;color:#16181d}h1{font-size:1.6rem}h2{font-size:1.1rem;margin-top:2rem}"
           "table{border-collapse:collapse;width:100%;font-size:.9rem;margin:1rem 0}"
           "th,td{border-bottom:1px solid #e3e5ea;padding:.35rem .5rem;text-align:right}"
           "th:first-child,td:first-child{text-align:left}")
    html = ["<!doctype html><meta charset='utf-8'><title>bearinglab</title><style>%s</style>" % css,
            "<h1>bearinglab</h1>",
            "<p>What a bearing is chosen by, in closed form: the life the catalogue rating buys, the "
            "static safety beside it, and the stiffness that decides what the shaft does.</p>"]
    for section, _c, table, json_name in SECTIONS:
        rows = json.loads((RESULTS / json_name).read_text())
        html.append("<h2>%s</h2>" % TITLES[section])
        html.append(md_to_html(table(rows)))
    (DOCS / "index.html").write_text("\n".join(html) + "\n")
    print("page: docs/index.html from %d sections" % len(SECTIONS))


TITLES = {
    "load": "Life against load, and the two exponents",
    "hours": "The same life in hours",
    "stiffness": "Stiffness, which is a property of the duty",
    "clearance": "Clearance, which moves the sharing",
    "fit": "The fit, which is a clearance the drawing does not show",
    "fit_stiffness": "What the clearance the fit leaves does to the stiffness",
    "housing_fit": "The housing's half of the fit",
    "critical": "What the bearing does to the shaft's critical speed",
    "shaft_mass": "The shaft's own mass, which the lumped model leaves out",
    "dn": "The DN limit, which is what a limiting speed really is",
    "preload": "A preloaded pair, which is the difference between two bearings",
    "combined": "A radial load with a thrust load beside it",
    "rotor_position": "Where the rotor actually is",
    "whirl": "The gyroscopics, which the lumped model leaves out",
    "modes": "A second mode, which one equivalent mass cannot have",
}


def md_to_html(md):
    rows = [ln for ln in md.strip().splitlines() if ln.strip()]
    table = []
    for ln in rows:
        if not ln.startswith("|"):
            break
        table.append(ln)
    prose = [ln.strip() for ln in rows[len(table):]]
    out = ["<table>"]
    for i, ln in enumerate(table):
        if i == 1:
            continue
        cells = [c.strip() for c in ln.strip("|").split("|")]
        tag = "th" if i == 0 else "td"
        out.append("<tr>" + "".join("<%s>%s</%s>" % (tag, c, tag) for c in cells) + "</tr>")
    out.append("</table>")
    if prose:
        out.append("<p>%s</p>" % " ".join(prose))
    return "".join(out)


def main(argv):
    globals()["B"] = B
    if "--only" in argv:
        name = argv[argv.index("--only") + 1]
        build_page() if name == "page" else build_section(name)
        return
    for section, _c, _t, _j in SECTIONS:
        build_section(section)
    build_page()


if __name__ == "__main__":
    main(sys.argv[1:])
