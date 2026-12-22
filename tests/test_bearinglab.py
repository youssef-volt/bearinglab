"""Plain asserts, no pytest: python3 tests/test_bearinglab.py

Every number the README prints is compared against the code that produces it, and the closed forms
are checked against the definitions they come from rather than against a remembered value.
"""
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

print()
if fails:
    print("%d failure(s): %s" % (len(fails), ", ".join(fails)))
    sys.exit(1)
print("all %d checks passed" % ran[0])
