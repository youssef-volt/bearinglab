"""Plain asserts, no pytest: python3 tests/test_bearinglab.py

Every number the README prints is compared against the code that produces it, and the closed forms
are checked against the definitions they come from rather than against a remembered value.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import bench
from bearinglab import bearing as B

fails = []
ran = [0]


def check(name, cond, detail=""):
    ran[0] += 1
    if cond:
        print("ok   %s" % name)
    else:
        print("FAIL %s %s" % (name, detail))
        fails.append(name)


check("a load equal to the rating is one million revolutions, for either exponent",
      abs(B.life_mrev(10000.0, 10000.0) - 1.0) < 1e-12
      and abs(B.life_mrev(10000.0, 10000.0, 10.0 / 3.0) - 1.0) < 1e-12)
check("halving the load is eight times the life for a ball and 2^(10/3) for a roller",
      abs(B.life_mrev(10000.0, 5000.0) - 8.0) < 1e-12
      and abs(B.life_mrev(10000.0, 5000.0, 10.0 / 3.0) - 2.0 ** (10.0 / 3.0)) < 1e-9)
check("hours are revolutions over speed: one million revolutions at 1000 rpm is 16.67 hours",
      abs(B.life_hours(1.0, 1000.0) - 1e6 / 60000.0) < 1e-9)
check("the equivalent load with Y = 0 is the radial load itself",
      abs(B.equivalent_load_n(500.0, 2000.0, 1.0, 0.0) - 500.0) < 1e-12)
check("the static safety is C0 over P0", abs(B.static_safety(4750.0, 500.0) - 9.5) < 1e-12)
check("the DN value is bore times speed", abs(B.dn_limit(25.0, 3000.0) - 75000.0) < 1e-9)

_d1 = B.hertz_delta_m(100.0, 2.5e-3)
_d8 = B.hertz_delta_m(800.0, 2.5e-3)
check("eight times the contact force is 8^(2/3) times the approach",
      abs(_d8 / _d1 - 8.0 ** (2.0 / 3.0)) < 1e-9, _d8 / _d1)
check("and twice the radius is 2^(1/3) times it, the other way",
      abs(B.hertz_delta_m(100.0, 5.0e-3) / _d1 - 2.0 ** (-1.0 / 3.0)) < 1e-9)
check("a 5 mm ball at 100 N on steel approaches by a few microns",
      2e-6 < _d1 < 6e-6, "%.2f um" % (_d1 * 1e6))

_k1 = B.ball_bearing_stiffness_n_per_m(100.0, 7.94e-3, 9)
_k8 = B.ball_bearing_stiffness_n_per_m(800.0, 7.94e-3, 9)
check("eight times the load is 8^(1/3) times the stiffness, which is the Hertz exponent again",
      abs(_k8 / _k1 - 8.0 ** (1.0 / 3.0)) < 1e-9, _k8 / _k1)
check("stiffness is 1.5 F over the approach, by construction",
      abs(_k1 - 1.5 * 100.0 / B.hertz_delta_m(100.0 / (9 * B.STRIBECK_BALL), 0.5 * 7.94e-3)) < 1e-6)
check("two springs in series are softer than the softer one",
      B.series_stiffness_n_per_m(5e6, 1.4e8) < 5e6)

_readme = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                            "README.md"), encoding="utf-8").read()
for _name, _md in (
        ("load", bench.load_markdown(bench.load_table())),
        ("hours", bench.hours_markdown(bench.hours_table())),
        ("stiffness", bench.stiffness_markdown(bench.stiffness_table())),
        ("critical", bench.critical_markdown(bench.critical_table()))):
    check("the README quotes the %s table, row for row" % _name,
          all(ln in _readme for ln in _md.splitlines() if ln.startswith("|")))

_dn = bench.dn_table()
check("the DN value at the 6205's limiting speed is 25 mm times 18000 rpm",
      abs([r for r in _dn if r["name"] == "6205"][0]["dn"] - 450000.0) < 1e-6)
check("the three DN values are within a factor of 1.5 of each other while the speeds are not",
      max(r["dn"] for r in _dn) / min(r["dn"] for r in _dn) < 1.5
      and max(r["limiting_rpm"] for r in _dn) / min(r["limiting_rpm"] for r in _dn) > 1.5)
check("the README quotes the DN table, row for row",
      all(ln in _readme for ln in bench.dn_markdown(_dn).splitlines() if ln.startswith("|")))

_rows = bench.load_table()
check("at an eighth of the rating the roller is exactly twice the ball, 8^(1/3)",
      abs(_rows[2]["roller_mrev"] / _rows[2]["ball_mrev"] - 2.0) < 1e-9,
      _rows[2]["roller_mrev"] / _rows[2]["ball_mrev"])

_crit = bench.critical_table()
check("the bearing is the softer spring on every row, so the critical speed is below the rigid one",
      all(r["critical_rpm"] < r["rigid_rpm"] for r in _crit))
check("and a stiffer load gives a higher critical speed, monotonically",
      all(b["critical_rpm"] > a["critical_rpm"] for a, b in zip(_crit, _crit[1:])))

# --- the shaft's own mass: Rayleigh's factor comes from the deflection curve, not from a table
def _deflection(x, length):
    return x * (3.0 * length ** 2 - 4.0 * x ** 2)


_n = 20000
_h = 0.5 * 0.3 / _n
_total = 0.0
for _i in range(_n + 1):
    _x = _i * _h
    _w = 1.0 if _i in (0, _n) else (4.0 if _i % 2 else 2.0)
    _total += _w * _deflection(_x, 0.3) ** 2
_integral = 2.0 * _total * _h / 3.0   # the curve is symmetric, so twice the half-span
check("integrating the static deflection curve gives Rayleigh's 17/35 for the shaft's share",
      abs(_integral / (_deflection(0.15, 0.3) ** 2 * 0.3) - 17.0 / 35.0) < 1e-6,
      _integral / (_deflection(0.15, 0.3) ** 2 * 0.3))
check("a shaft of no mass is the lumped model, to the last digit",
      all(abs(B.shaft_mass_critical_rpm(k, m, 0.0) - B.shaft_critical_speed_rpm(k, m)) < 1e-12
          for k, m in ((7.2e6, 5.0), (0.9e6, 2.0))))
check("the shaft's stiffness falls with the cube of the span",
      abs(B.shaft_stiffness_n_per_m(0.2, 0.025) / B.shaft_stiffness_n_per_m(0.4, 0.025) - 8.0)
      < 1e-9)
_sm = bench.shaft_mass_table()
check("the shaft's mass lowers the critical speed in every row and the table says by how much",
      all(0.0 < r["drop"] < 0.5 and abs(r["drop"] - (1.0 - r["rayleigh_rpm"] / r["lumped_rpm"])) < 1e-12
          for r in _sm))
check("the README quotes the shaft-mass table",
      all(line in _readme for line in bench.shaft_mass_markdown(_sm).splitlines()
          if line.startswith("|")))
_page = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                          "docs", "index.html")).read()
check("every row on the page is a row of a table, not a paragraph that landed in one",
      all(w > 1 for w in [r.count("<td>") + r.count("<th>") for r in _page.split("<tr>")[1:]]),
      sorted({r.count("<td>") + r.count("<th>") for r in _page.split("<tr>")[1:]}))

# --- clearance, which moves the sharing --------------------------------------------------------
_clear = bench.clearance_table()
check("the sharing integral reproduces the catalogue's zero-clearance number from the geometry",
      abs(B.stribeck_integral(0.5) - B.STRIBECK_BALL) < 0.001,
      (B.stribeck_integral(0.5), B.STRIBECK_BALL))
check("the zero-clearance row is the stiffness the table above already publishes",
      abs(_clear[3]["stiffness_n_per_m"]
          - B.ball_bearing_stiffness_n_per_m(500.0, 7.94e-3, 9)) < 1e-6,
      _clear[3]["stiffness_n_per_m"])
check("the sharing integral rises with the load distribution, over the range the arc is closed in",
      all(b["j_r"] > a["j_r"] for a, b in zip(_clear, _clear[1:])),
      [round(r["j_r"], 5) for r in _clear])
check("so clearance is softer and a closed arc is stiffer, and the sweep spans both",
      _clear[0]["ratio"] < 0.7 and _clear[-1]["ratio"] > 1.05,
      (round(_clear[0]["ratio"], 3), round(_clear[-1]["ratio"], 3)))
check("and the worst ball carries more of the load the looser the bearing is",
      _clear[0]["share"] > 2.0 * _clear[-1]["share"],
      (round(_clear[0]["share"], 3), round(_clear[-1]["share"], 3)))
check("the README quotes the clearance table and the paragraph that reads it",
      bench.clearance_markdown(_clear) in open(
          os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "README.md")).read())

# --- the preloaded pair ---------------------------------------------------------------------------
_pre = bench.preload_table()
_2 = [r for r in _pre if abs(r["preload_fraction"] - 0.02) < 1e-12]
check("at no external load the pair is exactly twice one bearing at the preload",
      abs(_2[0]["pair_stiffness_n_per_m"] / _2[0]["single_at_preload_n_per_m"] - 2.0) < 1e-9,
      _2[0]["pair_stiffness_n_per_m"] / _2[0]["single_at_preload_n_per_m"])
check("the second bearing lifts off at 2*sqrt(2) times the preload and not before",
      abs(_2[3]["slack_n"]) < 1e-9 and _2[2]["slack_n"] > 0.0,
      (_2[2]["slack_n"], _2[3]["slack_n"]))
check("past lift-off the pair is one bearing: the two stiffnesses agree to the last digit",
      all(abs(r["pair_stiffness_n_per_m"] - r["single_stiffness_n_per_m"])
          < 1e-9 * r["single_stiffness_n_per_m"]
          for r in _pre if r["ratio"] >= bench.LIFT_OFF_RATIO))
check("the model is continuous at lift-off, where the two branches meet",
      abs(bench._pair_offset(bench.LIFT_OFF_RATIO) - 1.0) < 1e-12
      and abs(bench._pair_offset(bench.LIFT_OFF_RATIO + 1e-9) - 1.0) < 1e-9)
check("the shape is scale-free in Fa/F0, so every preload gives the same ratios",
      all(abs(r["against_single"] - _2[i % 5]["against_single"]) < 1e-9
          for i, r in enumerate(_pre) if r["against_single"] is not None))
check("the single bearing's stiffness is k0 (Fa/F0)^(1/3), which is the Hertz exponent",
      all(abs(r["single_stiffness_n_per_m"]
              - r["single_at_preload_n_per_m"] * r["ratio"] ** (1.0 / 3.0)) < 1e-6
          for r in _pre if r["ratio"] > 0))
check("a preload buys less as the load rises: 1.97x at the preload's own load, 1.00x at lift-off",
      1.9 < _2[1]["against_single"] < 2.0 and abs(_2[3]["against_single"] - 1.0) < 1e-9,
      (round(_2[1]["against_single"], 4), round(_2[3]["against_single"], 4)))
check("the README quotes the preload table and the paragraph that reads it",
      bench.preload_markdown(_pre) in open(
          os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "README.md")).read())

_comb = bench.combined_table()
check("no thrust is the radial load exactly, which is the control",
      _comb[0]["p_n"] == 1000.0 and _comb[0]["life_frac"] == 1.0 and _comb[0]["rule"] == "radial only")
check("the thrust is ignored below e and counted above it",
      all(r["rule"] == "radial only" for r in _comb if r["thrust_ratio"] <= r["e"])
      and all(r["rule"] != "radial only" for r in _comb if r["thrust_ratio"] > r["e"]))
check("above the crossing the equivalent load is 0.56 Fr + Y Fa to the last bit",
      all(abs(r["p_n"] - (0.56 * 1000.0 + r["y"] * r["fa_n"])) < 1e-9
          for r in _comb if r["rule"] != "radial only"))
check("e and Y come from the catalogue's rows and rise and fall as it does",
      B.deep_groove_factors(0.025) == (0.22, 2.00) and B.deep_groove_factors(0.50) == (0.44, 1.00)
      and B.deep_groove_factors(0.001) == (0.22, 2.00) and B.deep_groove_factors(9.0) == (0.44, 1.00)
      and B.deep_groove_factors(0.07)[0] == 0.27)
check("a thrust equal to the radial load costs a factor of seven in life",
      6.0 < 1.0 / _comb[4]["life_frac"] < 9.0, _comb[4]["life_frac"])
check("the README quotes the combined-load table",
      all(ln in open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                  "README.md")).read()
          for ln in bench.combined_markdown(_comb).splitlines() if ln.startswith("|")))

_rp = B.rotor_position_rows()
_mid = [r for r in _rp if r["overhang_mm"] == 0.0 and abs(r["position_mm"] - 150.0) < 1e-9][0]
check("the mid-span row is the control and it is the table's own 48 E I / L^3",
      abs(_mid["stiffness_mn_m"] * 1e6
          - B.shaft_stiffness_n_per_m(0.300, 0.025)) < 1e-9
      and abs(_mid["critical_rpm"] - B.shaft_critical_speed_rpm(
          B.shaft_stiffness_n_per_m(0.300, 0.025), 2.0)) < 1e-9,
      (_mid["stiffness_mn_m"], _mid["critical_rpm"]))
check("the supported arrangement is softest in the middle and stiffer towards either bearing",
      abs(_mid["of_mid_span"] - 1.0) < 1e-12
      and all(r["of_mid_span"] > 1.0 for r in _rp
              if r["overhang_mm"] == 0.0 and r is not _mid),
      [(r["position_mm"], round(r["of_mid_span"], 2)) for r in _rp if r["overhang_mm"] == 0.0])
_over = [r for r in _rp if r["overhang_mm"] > 0.0]
check("an overhung rotor is softer than the mid-span one and falls with the overhang",
      all(r["of_mid_span"] < 1.0 for r in _over if r["overhang_mm"] >= 50.0)
      and all(_over[k]["critical_rpm"] > _over[k + 1]["critical_rpm"] for k in range(len(_over) - 1)),
      [(r["overhang_mm"], round(r["critical_rpm"])) for r in _over])
check("and the shaft's own mass takes the same share off every row, because it is the same shaft",
      all(abs((1.0 - r["critical_with_shaft_rpm"] / r["critical_rpm"]) * 1.0
              - (1.0 - _mid["critical_with_shaft_rpm"] / _mid["critical_rpm"])) < 1e-9 for r in _rp),
      [(r["overhang_mm"], round(r["critical_with_shaft_rpm"])) for r in _rp])
check("the README quotes the rotor-position table and the paragraph that reads it",
      B.rotor_position_markdown(B.rotor_position_rows()) in open(
          os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "README.md")).read())

# --- the gyroscopics -------------------------------------------------------------------
_w = B.whirl_rows()
_k = B.shaft_stiffness_n_per_m(0.300, 0.025)
_m = 2.0
_f0, _b0 = B.synchronous_whirl_rpm(_k, _m, 0.0)
check("no polar inertia is the published critical speed, on both roots",
      abs(_f0 - B.shaft_critical_speed_rpm(_k, _m)) < 1e-12
      and abs(_b0 - _f0) < 1e-12, (_f0, _b0))
check("the two whirls satisfy 1/Wf^2 + 1/Wb^2 = 2m/k in every row",
      all(abs((60.0 / (2.0 * math.pi)) ** 2 * (1.0 / r["forward_rpm"] ** 2
                                                + 1.0 / r["backward_rpm"] ** 2)
              - 2.0 * _m / _k) < 1e-12 for r in _w),
      [(r["radius_mm"], r["forward_rpm"]) for r in _w])
check("a polar inertia equal to the mass leaves no forward synchronous critical at all",
      B.synchronous_whirl_rpm(_k, _m, _m)[0] == float("inf"))
check("the split grows with the rotor and is symmetric about the published number",
      all(b["split_pct"] > a["split_pct"] for a, b in zip(_w, _w[1:]))
      and all(abs((r["forward_rpm"] - r["critical_rpm"]) - (r["critical_rpm"] - r["backward_rpm"]))
              / r["critical_rpm"] < 0.02 for r in _w),
      [(r["radius_mm"], r["split_pct"]) for r in _w])
check("the README quotes the whirl table and the paragraph that reads it",
      B.whirl_markdown(_w) in open(
          os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "README.md")).read())

# --- the second mode ---------------------------------------------------------------------
_md = B.mode_rows()
check("with no rotor the two shapes return the bare shaft's own modes, exactly",
      abs(_md[0]["first_rpm"] - B.bare_beam_rpm(0.300, 0.025, 1)) < 1e-9
      and abs(_md[0]["second_rpm"] - B.bare_beam_rpm(0.300, 0.025, 3)) < 1e-9, _md[0])
check("adding a rotor lowers both modes and separates them",
      all(b["first_rpm"] < a["first_rpm"] and b["second_rpm"] < a["second_rpm"]
          for a, b in zip(_md, _md[1:]))
      and all(b["ratio"] > a["ratio"] for a, b in zip(_md, _md[1:])),
      [(r["rotor_kg"], round(r["ratio"], 2)) for r in _md])
_k = B.shaft_stiffness_n_per_m(0.300, 0.025)
_sm = B.shaft_mass_kg(0.300, 0.025)
check("the 2 kg first mode agrees with the 17/35 equivalent mass to a tenth of a per cent",
      abs(B.shaft_mass_critical_rpm(_k, 2.0, _sm) / _md[3]["first_rpm"] - 1.0) < 1e-3,
      (B.shaft_mass_critical_rpm(_k, 2.0, _sm), _md[3]["first_rpm"]))
check("the README quotes the mode table and the paragraph that reads it",
      B.mode_markdown(_md) in open(
          os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "README.md")).read())

# --- the fit -----------------------------------------------------------------------------
_f = B.fit_rows()
check("the reduction factor is Poisson's ratio for an infinitely thick ring and one for a thin one",
      abs(B.ring_reduction_factor(1.0, 1e4) - B.NU_STEEL) < 1e-3
      and abs(B.ring_reduction_factor(1.0, 1.001) - 1.0) < 2e-3,
      (B.ring_reduction_factor(1.0, 1e4), B.ring_reduction_factor(1.0, 1.001)))
_sizes = (("6203", 17.0, 40.0, 6.35), ("6205", 25.0, 52.0, 7.94), ("6208", 40.0, 80.0, 12.70))
_fac = {n: B.ring_reduction_factor(0.5 * d * 1e-3,
                                   0.5 * B.inner_raceway_diameter_m(d * 1e-3, o * 1e-3, bl * 1e-3))
        for n, d, o, bl in _sizes}
check("every bearing's factor sits between those two limits, and a thinner ring for its bore is nearer one",
      all(B.NU_STEEL < v < 1.0 for v in _fac.values())
      and _fac["6203"] < _fac["6205"] < _fac["6208"],
      {k: round(v, 4) for k, v in _fac.items()})
check("the raceway the wall is measured to lies between the bore and the outside diameter",
      all(d < B.inner_raceway_diameter_m(d * 1e-3, o * 1e-3, bl * 1e-3) * 1e3 < o
          for n, d, o, bl in _sizes))
check("the press costs the interference its roughness, and a clearance fit costs nothing",
      abs(B.effective_interference_um(10.0, 25.0) - 10.0 * 25.0 / 27.0) < 1e-12
      and B.effective_interference_um(-13.0, 25.0) == -13.0)
check("every row's clearance loss is the factor times the interference that survived the press",
      all(abs(r["eaten_um"] - r["factor"] * max(r["effective_um"], 0.0)) < 1e-12 for r in _f))
_loose = [r for r in _f if r["shaft_class"] == "h6" and r["corner"] == "loosest"][0]
check("the loosest class at its loosest corner is a clearance fit and takes nothing out",
      _loose["interference_um"] < 0.0 and _loose["eaten_um"] == 0.0
      and _loose["left_min_um"] == _f[0]["cn_min_um"] and _loose["left_max_um"] == _f[0]["cn_max_um"],
      _loose)
check("even the loosest class at its tightest corner leaves a CN bearing below its own minimum",
      all(r["left_min_um"] < 0.0 for r in _f if r["corner"] == "tightest"),
      [(r["shaft_class"], round(r["left_min_um"], 2)) for r in _f if r["corner"] == "tightest"])
check("the tightest class at its tightest corner takes more out than the whole CN band holds",
      max(r["eaten_um"] for r in _f) > _f[0]["cn_max_um"],
      max(r["eaten_um"] for r in _f))
check("within every class the tightest corner takes more out than the loosest one",
      all(a["eaten_um"] > b["eaten_um"] for a, b in zip(_f[0::2], _f[1::2])),
      [(a["shaft_class"], round(a["eaten_um"], 1), round(b["eaten_um"], 1))
       for a, b in zip(_f[0::2], _f[1::2])])
check("the README quotes the fit table and the paragraphs that read it",
      B.fit_markdown(_f) in open(os.path.join(
          os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "README.md")).read())

# --- the clearance a fit leaves, in stiffness --------------------------------------------
_cs = B.clearance_stiffness_rows()
_zero = [r for r in _cs if abs(r["clearance_um"]) < 1e-9][0]
_ct = bench.clearance_table()
check("zero clearance is eps = 0.5 and the number the clearance table already quotes",
      abs(_zero["epsilon"] - 0.5) < 1e-6
      and abs(_zero["stiffness_mn_m"] - [r for r in _ct if abs(r["epsilon"] - 0.5) < 1e-12][0]["stiffness_mn_m"]) < 1e-9,
      (_zero["epsilon"], _zero["stiffness_mn_m"]))
check("the arc-closed row is eps = 1 and reproduces the clearance table's own last row",
      abs(_cs[-1]["epsilon"] - 1.0) < 1e-12
      and abs(_cs[-1]["stiffness_mn_m"] - _ct[-1]["stiffness_mn_m"]) < 1e-9
      and abs(_cs[-1]["against_zero"] - _ct[-1]["ratio"]) < 1e-9,
      (_cs[-1]["stiffness_mn_m"], _ct[-1]["stiffness_mn_m"]))
check("the clearance is solved, not rearranged: the bisection inverts the relation it came from",
      all(abs(B.clearance_eps(B.clearance_at_eps_m(e, 500.0, 7.94e-3, 9), 500.0, 7.94e-3, 9) - e) < 1e-9
          for e in (0.15, 0.2, 0.35, 0.5, 0.8, 1.0)))
try:
    B.clearance_eps(-1e-5, 500.0, 7.94e-3, 9)
    _raised = False
except ValueError:
    _raised = True
check("a clearance past the arc closing raises rather than returning a number", _raised)
_open = [r for r in _cs if not r["closed"]]
check("more clearance is less stiffness, all the way down to none",
      all(b["stiffness_mn_m"] > a["stiffness_mn_m"] for a, b in zip(_open, _open[1:])),
      [round(r["stiffness_mn_m"], 1) for r in _open])
check("past the arc closing it turns round: the preloaded row is stiffer than the zero-clearance one",
      _cs[-1]["stiffness_mn_m"] > _zero["stiffness_mn_m"])
check("the README quotes the stiffness table and the paragraph that reads it",
      B.clearance_stiffness_markdown(_cs) in open(os.path.join(
          os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "README.md")).read())

# --- every section owns a block, and every block is owned by a section -------------------
import re
_readme = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                            "README.md")).read()
_markers = re.findall(r"<!-- ([a-z_]+):start -->", _readme)
check("every section the generator can write has exactly one block in the README, and none is orphaned",
      sorted(_markers) == sorted(sec[0] for sec in bench.SECTIONS)
      and len(_markers) == len(set(_markers)),
      (_markers, [sec[0] for sec in bench.SECTIONS]))
_drift = [sec[0] for sec in bench.SECTIONS if sec[2](sec[1]()).strip() not in _readme]
check("every section's table and its prose are quoted in the README, not only the ones with a test",
      not _drift, _drift)


#: the housing's half of the fit, which the Limits used to say was absent
_raceway = 0.5 * B.outer_raceway_diameter_m(0.025, 0.052, 0.00794)
check("a vanishingly thin outer ring gives the housing factor one, as the inner ring does",
      abs(B.housing_reduction_factor(_raceway - 1e-6, _raceway, 0.052) - 1.0) < 1e-3,
      B.housing_reduction_factor(_raceway - 1e-6, _raceway, 0.052))
check("a rigid housing gives the raceway radius over the outside radius, and nothing can exceed it",
      abs(B.housing_reduction_factor(_raceway, 0.026, 0.026 * 1e5) - _raceway / 0.026) < 1e-9
      and all(B.housing_reduction_factor(_raceway, 0.026, 0.026 * w) <= _raceway / 0.026 + 1e-12
              for w in (1.1, 1.5, 2.0, 3.0, 10.0)))
check("a thicker housing takes more clearance, monotonically",
      all(B.housing_reduction_factor(_raceway, 0.026, 0.026 * w1)
          < B.housing_reduction_factor(_raceway, 0.026, 0.026 * w2)
          for w1, w2 in ((1.2, 1.5), (1.5, 2.0), (2.0, 3.0), (3.0, 10.0))))
_rows = B.housing_fit_rows()
check("no interference costs no clearance, at every wall",
      all(r["eaten_um"] == 0.0 for r in
          B.housing_fit_rows(interferences_um=(0.0,))))
check("the clearance lost is the factor times the interference, row for row",
      all(abs(r["eaten_um"] - r["f_outer"] * r["interference_um"]) < 1e-12 for r in _rows))
check("the inner ring's factor is unchanged by the housing's",
      abs(B.ring_reduction_factor(0.0125, 0.5 * B.inner_raceway_diameter_m(0.025, 0.052, 0.00794))
          - 0.7685) < 1e-3)
for _bad in ((0.026, 0.026, 0.05), (0.03, 0.026, 0.05), (0.02, 0.026, 0.02)):
    try:
        B.housing_reduction_factor(*_bad)
    except ValueError:
        continue
    check("impossible ring geometry %r is refused" % (_bad,), False)
check("the README quotes the housing table, row for row",
      all(ln in _readme for ln in B.housing_fit_markdown(_rows).splitlines()
          if ln.startswith("|")))

print()
if fails:
    print("%d failure(s): %s" % (len(fails), ", ".join(fails)))
    sys.exit(1)
print("all %d checks passed" % ran[0])