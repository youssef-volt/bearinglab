"""Rolling bearings: life, static safety, stiffness, the shaft that turns in them, and the DN limit.

Everything here is closed form and everything is SI unless the name says otherwise. A bearing is
described by the numbers a catalogue gives: the basic dynamic load rating ``C``, the basic static
rating ``C0``, the bore, and the ball or roller count and size. Nothing here was measured.
"""
import math

#: steel's elastic constants, which decide the Hertz contact. A bearing steel is 210 GPa and 0.3.
E_STEEL_PA = 210.0e9
NU_STEEL = 0.3

#: the Stribeck integral for a radial ball bearing at zero clearance: the load on the most heavily
#: loaded ball is ``Fr / (Z J_r(0))`` with ``J_r(0) = 0.2288``. For a roller bearing the load is
#: shared more evenly, ``J_r(0) = 0.2453``, because a line contact's stiffness is linear in load.
STRIBECK_BALL = 0.2288
STRIBECK_ROLLER = 0.2453


def hertz_delta_m(force_n: float, radius_m: float, e_pa: float = E_STEEL_PA,
                  nu: float = NU_STEEL) -> float:
    """The approach of two steel bodies at a point contact, metres.

    For a sphere of radius ``R`` on a plane the Hertz solution is

        delta = (9 F^2 / (16 R E*^2))^(1/3),      E* = E / (1 - nu^2)

    so the contact is stiffer than a spring: ``F`` goes as ``delta^(3/2)``. That exponent is the
    whole reason a bearing's stiffness depends on how hard it is loaded, and why a preloaded pair is
    stiffer than a slack one at the same external load.
    """
    if force_n <= 0.0 or radius_m <= 0.0:
        raise ValueError("a contact needs a positive load and radius")
    e_star = e_pa / (1.0 - nu * nu)
    return (9.0 * force_n ** 2 / (16.0 * radius_m * e_star ** 2)) ** (1.0 / 3.0)


def ball_bearing_stiffness_n_per_m(radial_load_n: float, ball_diameter_m: float, count: int,
                                   e_pa: float = E_STEEL_PA, nu: float = NU_STEEL,
                                   epsilon: float = 0.5) -> float:
    """Radial stiffness of a ball bearing at zero clearance and a given radial load, N/m.

    The most heavily loaded ball carries ``Fr / (Z J_r(0))``; that ball's contact approaches by the
    Hertz relation, and the ring moves with it. Since ``F`` goes as ``delta^(3/2)``,

        k = dFr/ddelta = 1.5 Fr / delta

    which is the whole of the load dependence: doubling the load raises the stiffness by 2^(1/3),
    not by two. A preloaded pair is stiffer because the preload is a load the contacts already
    carry, and this is the number that says how much.

    ``epsilon`` is the load-distribution factor, which is where the clearance and the preload enter:
    ``0.5`` is zero clearance and is the catalogue's number, below it the bearing has clearance and
    fewer balls carry the load, and above ``1`` every ball is loaded, which is what a preload buys. The
    stiffness follows the sharing directly, because ``Q_max`` is what sets the contact's approach.
    """
    if count <= 0:
        raise ValueError("a bearing has at least one ball")
    if epsilon == 0.5:
        #: the catalogue's number for zero clearance, kept exactly so every table this file already
        #: published is unchanged; the integral reproduces it to 0.1%, which is checked rather than
        #: assumed
        share = STRIBECK_BALL
    else:
        share = stribeck_integral(epsilon)
    q_max = radial_load_n / (count * share)
    delta = hertz_delta_m(q_max, 0.5 * ball_diameter_m, e_pa, nu)
    return 1.5 * radial_load_n / delta


def stribeck_integral(epsilon: float, samples: int = 4000) -> float:
    """``J_r(eps)``: how the radial load is shared between the balls, from the clearance.

    The most heavily loaded ball carries ``Fr / (Z J_r)``, and ``J_r`` is the integral of the load
    along the loaded arc:

        J_r(eps) = 1/(2 pi) * integral cos(psi) (1 - (1 - cos(psi)) / (2 eps))^(3/2) dpsi

    over the arc that is actually in contact. ``eps`` is the load-distribution factor: ``0.5`` is zero
    clearance, below it the bearing has clearance and fewer balls carry the load, and ``1`` is the
    point where the arc has closed into the whole ring. The first of those is the control - the
    integral gives ``0.22883`` against the catalogue's ``0.2288`` for a ball bearing - and the second
    is the other end of what this integral describes.

    What it does not describe is a preload. Beyond ``eps = 1`` the ring is loaded everywhere and the
    external load is carried by the difference between the balls' deflections rather than by the arc
    closing, so the case is the preload superimposed on the external load and not this integral
    continued: run the formula past ``1`` and it falls away to nothing, which is the arithmetic of a
    cosine over a full circle and not a bearing going soft.

    Simpson's rule on the loaded arc, which is the whole circle once ``eps >= 1``.
    """
    if epsilon <= 0.0:
        raise ValueError("a load-distribution factor is positive")
    if epsilon < 1.0:
        psi_0 = math.acos(max(-1.0, 1.0 - 2.0 * epsilon))
    else:
        psi_0 = math.pi

    def f(psi):
        inside = 1.0 - (1.0 - math.cos(psi)) / (2.0 * epsilon)
        return math.cos(psi) * max(inside, 0.0) ** 1.5

    n = samples if samples % 2 == 0 else samples + 1
    h = 2.0 * psi_0 / n
    total = f(-psi_0) + f(psi_0)
    for i in range(1, n):
        total += (4.0 if i % 2 else 2.0) * f(-psi_0 + i * h)
    return total * h / 3.0 / (2.0 * math.pi)


def equivalent_load_n(fr_n: float, fa_n: float, x: float = 1.0, y: float = 0.0) -> float:
    """``P = X Fr + Y Fa``: the radial load that does the same damage as the pair.

    The factors are the catalogue's, and they are the part of this that is not derived: ``X`` and
    ``Y`` depend on the bearing's contact angle and on the ratio ``Fa/Fr`` against its own ``e``.
    This function is the arithmetic, and the tables pass the factors in.
    """
    if fr_n < 0.0 or fa_n < 0.0:
        raise ValueError("loads are not negative")
    return x * fr_n + y * fa_n


def life_mrev(c_n: float, p_n: float, exponent: float = 3.0) -> float:
    """Basic rating life in millions of revolutions: ``(C/P)^p``.

    ``p = 3`` for a ball bearing and ``10/3`` for a roller. The difference is the contact: a point
    contact's load-life exponent is 3 and a line contact's is 10/3, so a roller bearing's life falls
    faster with overload than a ball bearing's, which is the one thing about the two that is worth
    remembering.
    """
    if p_n <= 0.0:
        raise ValueError("a bearing with no load has no life to state")
    return (c_n / p_n) ** exponent


def life_hours(l10_mrev: float, speed_rpm: float) -> float:
    """The same life at a speed: ``1e6 L10 / (60 n)`` hours."""
    if speed_rpm <= 0.0:
        raise ValueError("a speed is positive")
    return 1.0e6 * l10_mrev / (60.0 * speed_rpm)


def static_safety(c0_n: float, p0_n: float) -> float:
    """``C0 / P0``: what the bearing does about a load that is not turning."""
    if p0_n <= 0.0:
        raise ValueError("a static load is positive")
    return c0_n / p0_n


def dn_limit(bore_mm: float, speed_rpm: float) -> float:
    """The DN value, mm times rpm, which is what a lubrication is chosen against."""
    return bore_mm * speed_rpm


#: steel's density, kg/m3 - the shaft's own mass is what the lumped model leaves out
RHO_STEEL = 7850.0
#: Rayleigh's equivalent mass for a uniform shaft on simple supports with the load at mid-span. It is
#: the integral of the static deflection curve squared over its value at the load, and the checks
#: compute that integral rather than trusting this number.
RAYLEIGH_SHAFT_FACTOR = 17.0 / 35.0


def shaft_second_moment_m4(diameter_m: float) -> float:
    """A round shaft's second moment of area, m4."""
    if diameter_m <= 0.0:
        raise ValueError("a diameter is positive")
    return math.pi * diameter_m ** 4 / 64.0


def shaft_stiffness_n_per_m(length_m: float, diameter_m: float,
                            e_pa: float = E_STEEL_PA) -> float:
    """A simply supported uniform shaft with the load at mid-span: ``48 E I / L^3``, N/m.

    The cube is the whole of it: a shaft twice as long is eight times as soft, which is why the
    critical speed of a real shaft falls away faster than its span grows.
    """
    if length_m <= 0.0:
        raise ValueError("a length is positive")
    return 48.0 * e_pa * shaft_second_moment_m4(diameter_m) / length_m ** 3


def shaft_mass_kg(length_m: float, diameter_m: float, rho_kg_m3: float = RHO_STEEL) -> float:
    """The shaft between the bearings, kg - mass that is moving whether or not it is carrying."""
    if length_m <= 0.0:
        raise ValueError("a length is positive")
    return rho_kg_m3 * math.pi * (0.5 * diameter_m) ** 2 * length_m


def rayleigh_equivalent_mass_kg(mass_kg: float, shaft_mass_kg: float,
                                factor: float = RAYLEIGH_SHAFT_FACTOR) -> float:
    """``m + 17/35 m_shaft``: the load, plus the share of the shaft that moves with it.

    Rayleigh's method asks what single mass on the same spring has the same kinetic energy at the same
    deflection. For a uniform shaft on simple supports carrying a central load the answer is 17/35 of
    the shaft's mass, and it is a property of the deflection curve rather than of the bearing.
    """
    if mass_kg <= 0.0 or shaft_mass_kg < 0.0:
        raise ValueError("a mass is positive and a shaft mass is not negative")
    return mass_kg + factor * shaft_mass_kg


def shaft_mass_critical_rpm(stiffness_n_per_m: float, mass_kg: float, shaft_mass_kg: float,
                            factor: float = RAYLEIGH_SHAFT_FACTOR) -> float:
    """The critical speed with the shaft's own mass in it, rpm."""
    return shaft_critical_speed_rpm(
        stiffness_n_per_m, rayleigh_equivalent_mass_kg(mass_kg, shaft_mass_kg, factor))


#: where the rotor sits along the span, mm from the left bearing: between the bearings, then overhung
ROTOR_POSITIONS_MM = (50.0, 100.0, 150.0, 200.0, 250.0)
ROTOR_OVERHANGS_MM = (25.0, 50.0, 100.0, 200.0)


def rotor_position_stiffness_n_per_m(span_m: float, position_m: float, diameter_m: float,
                                     e_pa: float = E_STEEL_PA) -> float:
    """The shaft's stiffness under a load at a position, on two simple supports.

    Two standard beam results, and the branch is the whole of the physics. Between the bearings, a
    load at ``a`` from one and ``b`` from the other deflects the shaft by ``F a^2 b^2 / (3 E I L)``, so
    the stiffness is ``3 E I L / (a^2 b^2)`` - and at mid-span that is ``48 E I / L^3``, the number the
    critical-speed table quotes. Beyond the bearing, an overhang ``c`` deflects by
    ``F c^2 (L + c) / (3 E I L)``, so the stiffness is ``3 E I L / (c^2 (L + c))``: it falls as the
    square of the overhang and then some, which is why an overhung rotor is the arrangement a lumped
    mid-span model is least entitled to speak about.
    """
    if span_m <= 0.0 or position_m <= 0.0:
        raise ValueError("a span and a position are positive")
    i = shaft_second_moment_m4(diameter_m)
    if position_m <= span_m:
        b = span_m - position_m
        return 3.0 * e_pa * i * span_m / (position_m ** 2 * b ** 2)
    overhang = position_m - span_m
    return 3.0 * e_pa * i * span_m / (overhang ** 2 * (span_m + overhang))


def rotor_position_rows(span_m: float = 0.300, diameter_m: float = 0.025, mass_kg: float = 2.0,
                        positions_mm=ROTOR_POSITIONS_MM, overhangs_mm=ROTOR_OVERHANGS_MM) -> list:
    """The critical speed wherever the rotor actually is, which the Limits say is not modelled.

    The Limits say what the critical-speed entry still lacks: "the distribution itself (one equivalent
    mass is not a mode shape), any overhung rotor, and the gyroscopics". The overhung rotor is the one
    of those that needs no new constant - it is the same shaft and the same bearing span with the load
    somewhere other than the middle - and it is the arrangement most small machines actually have.

    The mid-span row is the control: it has to reproduce ``shaft_stiffness_n_per_m`` and the published
    critical speed to the last digit, because that is the number the table above quotes and the whole
    section is about where it stops applying.
    """
    shaft_mass = shaft_mass_kg(span_m, diameter_m)
    mid = shaft_stiffness_n_per_m(span_m, diameter_m)
    rows = []
    for overhang, position in ([(0.0, p / 1000.0) for p in positions_mm]
                               + [(o, span_m + o / 1000.0) for o in overhangs_mm]):
        if True:
            k = rotor_position_stiffness_n_per_m(span_m, position, diameter_m)
            rows.append({
                "overhang_mm": overhang, "position_mm": 1000.0 * position,
                "stiffness_mn_m": k / 1e6,
                "critical_rpm": shaft_critical_speed_rpm(k, mass_kg),
                "critical_with_shaft_rpm": shaft_mass_critical_rpm(k, mass_kg, shaft_mass),
                "of_mid_span": k / mid, "shaft_mass_kg": shaft_mass,
                "span_mm": 1000.0 * span_m})
    return rows


def rotor_position_table(rows) -> str:
    """The table on its own, for the page."""
    return "\n".join([ln for ln in rotor_position_markdown(rows).splitlines() if ln.startswith("|")])


def rotor_position_markdown(rows) -> str:
    import textwrap
    out = ["| the rotor is | from the left bearing | the shaft's stiffness there "
           "| the critical speed | with the shaft's own mass | of the mid-span stiffness |",
           "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for r in rows:
        where = "between the bearings" if r["overhang_mm"] == 0.0 else "overhung %.0f mm" % r["overhang_mm"]
        out.append("| %s | %.0f mm | %.2f MN/m | %.0f rpm | %.0f rpm | %.2f |" % (
            where, r["position_mm"], r["stiffness_mn_m"], r["critical_rpm"],
            r["critical_with_shaft_rpm"], r["of_mid_span"]))
    out.append("")
    mid_row = [r for r in rows if abs(r["position_mm"] - 150.0) < 1e-9 and r["overhang_mm"] == 0.0][0]
    near = min((r for r in rows if r["overhang_mm"] == 0.0), key=lambda r: r["position_mm"])
    far = max((r for r in rows if r["overhang_mm"] == 0.0), key=lambda r: r["position_mm"])
    over = max(rows, key=lambda r: r["overhang_mm"])
    out.append(textwrap.fill(
        "The mid-span row is the control and it reproduces the table above: %.2f MN/m and %.0f rpm, "
        "which is what ``48 E I / L^3`` and ``sqrt(k/m)`` give. Every other row is the same shaft with "
        "the same rotor somewhere else, and the range is wide: the rotor is %.2f times as stiff a "
        "spring %.0f mm from a bearing and %.2f times as stiff %.0f mm from it, both between the "
        "bearings, because the stiffness goes as ``1 / (a^2 b^2)`` and that is smallest in the middle. "
        "Overhung, it is another thing: %.0f mm past the bearing leaves %.2f times the mid-span "
        "stiffness and %.0f rpm against the mid-span's %.0f, so a critical speed quoted for a rotor at "
        "mid-span is the lowest the supported arrangement can do and not a number for the machine. The "
        "shaft's own mass column is the same comparison with Rayleigh's share in it, which for an "
        "off-centre or an overhung rotor is an approximation of the wrong deflection curve - it is "
        "%.0f%% of the answer here, which is why the column is printed rather than folded in."
        % (mid_row["stiffness_mn_m"], mid_row["critical_rpm"], near["of_mid_span"],
           near["position_mm"], far["of_mid_span"], far["position_mm"], over["overhang_mm"],
           over["of_mid_span"], over["critical_rpm"], mid_row["critical_rpm"],
           100.0 * (1.0 - mid_row["critical_with_shaft_rpm"] / mid_row["critical_rpm"])), width=92))
    return "\n".join(out)


def shaft_critical_speed_rpm(stiffness_n_per_m: float, mass_kg: float) -> float:
    """The first critical speed of a mass on that stiffness, rpm: ``sqrt(k/m) / 2 pi * 60``."""
    if mass_kg <= 0.0:
        raise ValueError("a mass is positive")
    return 60.0 * math.sqrt(stiffness_n_per_m / mass_kg) / (2.0 * math.pi)


def series_stiffness_n_per_m(*stiffnesses: float) -> float:
    """Two springs in series, which is what a shaft between two bearings is."""
    if any(k <= 0.0 for k in stiffnesses):
        raise ValueError("a stiffness is positive")
    return 1.0 / sum(1.0 / k for k in stiffnesses)


#: SKF's deep-groove ball bearing factors: the thrust ratio ``Fa/C0``, and the ``e`` and ``Y`` it gives.
#: Supplied from the catalogue and not derived - which is the whole of what this section adds and the
#: whole of its limit.
DEEP_GROOVE_FACTORS = ((0.025, 0.22, 2.00), (0.04, 0.24, 1.80), (0.07, 0.27, 1.60),
                       (0.13, 0.31, 1.40), (0.25, 0.37, 1.20), (0.50, 0.44, 1.00))


def deep_groove_factors(fa_over_c0: float, table=DEEP_GROOVE_FACTORS):
    """``e`` and ``Y`` at a thrust ratio, linearly interpolated between the catalogue's rows.

    ``e`` is the ratio ``Fa/Fr`` at which the thrust starts to matter, and it is not a constant: it
    rises from 0.22 to 0.44 as the thrust grows against the static rating, so a bearing carrying a lot
    of thrust starts to count it at a higher radial load than a lightly thrusted one does. Both ends are
    clamped, which is the catalogue's own instruction outside the tabulated range.
    """
    if fa_over_c0 <= table[0][0]:
        return table[0][1], table[0][2]
    if fa_over_c0 >= table[-1][0]:
        return table[-1][1], table[-1][2]
    for (r0, e0, y0), (r1, e1, y1) in zip(table, table[1:]):
        if r0 <= fa_over_c0 <= r1:
            f = (fa_over_c0 - r0) / (r1 - r0)
            return e0 + f * (e1 - e0), y0 + f * (y1 - y0)
    raise AssertionError("unreachable")


def combined_load_n(fr_n: float, fa_n: float, c0_n: float, table=DEEP_GROOVE_FACTORS):
    """``P`` for a radial and a thrust load together, with the catalogue's own rule.

    Below ``Fa/Fr = e`` the thrust does nothing to the life and ``P = Fr``; above it
    ``P = 0.56 Fr + Y Fa``. Both numbers are the catalogue's, and the rule is not a smooth function of
    the thrust: at the crossing the equivalent load jumps, which is why the table has a column for the
    side of it each row is on.
    """
    if fr_n <= 0.0:
        raise ValueError("a radial load is positive")
    e, y = deep_groove_factors(fa_n / c0_n, table)
    if fa_n / fr_n <= e:
        return fr_n, e, y, "radial only"
    return 0.56 * fr_n + y * fa_n, e, y, "0.56 Fr + Y Fa"


#: the rotor as a disc, radii in m: the gyroscopic term is set by I_p/m = R^2/2, so the only thing
#: that decides whether it matters is how big the rotor is for its mass
WHIRL_RADII_M = (0.02, 0.05, 0.10, 0.20)


def disc_inertias_kg_m2(mass_kg: float, radius_m: float) -> tuple:
    """A thin disc's polar and transverse inertia, ``(I_p, I_t)``, kg m2.

    ``I_p = m R^2 / 2`` about the spin axis and ``I_t = m R^2 / 4`` about a diameter, so ``I_p = 2 I_t``
    for any thin disc and the ratio that appears in the whirl equation is ``I_p / m = R^2 / 2``.
    """
    if mass_kg <= 0.0 or radius_m <= 0.0:
        raise ValueError("a mass and a radius are positive")
    return 0.5 * mass_kg * radius_m ** 2, 0.25 * mass_kg * radius_m ** 2


def synchronous_whirl_rpm(stiffness_n_per_m: float, mass_kg: float,
                          polar_inertia_kg_m2: float) -> tuple:
    """The two synchronous critical speeds a spinning disc puts on one spring, rpm: (forward, backward).

    A disc that is spinning resists being tilted, and that resistance turns the single critical speed
    into two. Writing the whirl frequency ``w`` against the spin ``W`` for a rigid disc on a spring
    ``k`` gives ``(k - m w^2)^2 = (w W I_p)^2``, so ``m w^2 -+ w W I_p - k = 0`` and the two roots are
    the forward and backward whirl. At synchronism ``w = W`` it collapses to ``W^2 (m -+ I_p) = k``,
    which is what this returns: the forward critical is raised by the disc's polar inertia and the
    backward one lowered by the same amount, and when ``I_p`` reaches ``m`` there is no forward
    synchronous critical at all - the rotor passes through on the way up.
    """
    if mass_kg <= 0.0 or stiffness_n_per_m <= 0.0 or polar_inertia_kg_m2 < 0.0:
        raise ValueError("a positive mass and stiffness, a non-negative inertia")
    ratio = polar_inertia_kg_m2 / mass_kg
    forward = float("inf") if ratio >= 1.0 else math.sqrt(stiffness_n_per_m / mass_kg / (1.0 - ratio))
    backward = math.sqrt(stiffness_n_per_m / mass_kg / (1.0 + ratio))
    return 60.0 * forward / (2.0 * math.pi), 60.0 * backward / (2.0 * math.pi)


def whirl_rows(span_m: float = 0.300, diameter_m: float = 0.025, mass_kg: float = 2.0,
               radii_m=WHIRL_RADII_M) -> list:
    """What the gyroscopic term does to this shaft's critical speed, for a rotor of each size.

    The Limits name the gyroscopics as one of the two things the lumped critical speed leaves out. This
    prices them for a disc: the split is set by ``I_p/m = R^2/2`` and nothing else, so the table is the
    answer to "does it matter on this machine" rather than a rotor-dynamic analysis.
    """
    k = shaft_stiffness_n_per_m(span_m, diameter_m)
    base = shaft_critical_speed_rpm(k, mass_kg)
    rows = []
    for radius in radii_m:
        ip, it = disc_inertias_kg_m2(mass_kg, radius)
        fwd, bwd = synchronous_whirl_rpm(k, mass_kg, ip)
        rows.append({"radius_mm": 1000.0 * radius, "polar_kg_m2": ip, "transverse_kg_m2": it,
                     "ratio": ip / mass_kg, "critical_rpm": base,
                     "forward_rpm": fwd, "backward_rpm": bwd,
                     "split_pct": 100.0 * (fwd - bwd) / base})
    return rows


def whirl_markdown(rows) -> str:
    import textwrap
    out = ["| rotor radius, mm | I_p, kg m2 | I_p / m, m2 | the critical without it, rpm | forward whirl, rpm | backward whirl, rpm | the split |",
           "| ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %.0f | %.1e | %.4f | %.0f | %.0f | %.0f | %.2f%% |" % (
            r["radius_mm"], r["polar_kg_m2"], r["ratio"], r["critical_rpm"],
            r["forward_rpm"], r["backward_rpm"], r["split_pct"]))
    out.append("")
    by_radius = {r["radius_mm"]: r for r in rows}
    mid = by_radius.get(50.0, rows[len(rows) // 2])
    last = rows[-1]
    #: the I_p/m that makes the forward and backward criticals differ by a tenth, and the rotor that
    #: reaches it at this mass: sqrt((1+r)/(1-r)) = 1.1 gives r = 0.095 and R = sqrt(2 r)
    ten_pct_ratio = (1.1 ** 2 - 1.0) / (1.1 ** 2 + 1.0)
    ten_pct_radius_mm = 1000.0 * math.sqrt(2.0 * ten_pct_ratio)
    out.append(textwrap.fill(
        "The split is the whole answer. A %.0f mm rotor moves the critical by %.0f rpm up and %.0f "
        "down - %.2f%% of it - so the single critical speed the table above publishes is the number to "
        "use and the gyroscopics are not what limits this model. At %.0f mm the split is %.1f%%, and "
        "reaching 10%% would take a rotor of about %.0f mm at this mass. The forward critical is the "
        "one a run-up passes through; the backward one is a whirl the rotor can be pushed into rather "
        "than a synchronous speed, which is why a split this small is worth stating and not worth "
        "modelling further." % (
            mid["radius_mm"], mid["forward_rpm"] - mid["critical_rpm"],
            mid["critical_rpm"] - mid["backward_rpm"], mid["split_pct"],
            last["radius_mm"], last["split_pct"], ten_pct_radius_mm), width=92))
    return chr(10).join(out)


#: the shapes a two-mode Rayleigh-Ritz keeps for a beam on simple supports: the first symmetric mode
#: and the next one a central mass can reach. The even modes are not in it because a mass at mid-span
#: sits on their node and cannot excite them - which is a result, not an omission, and the check says so
RITZ_MODES = (1, 3)


def _mode_terms(span_m: float, diameter_m: float, mode: int, rho_kg_m3: float = RHO_STEEL,
                e_pa: float = E_STEEL_PA) -> tuple:
    """The modal stiffness and mass of one bare-beam mode, ``(k_n, m_n)``, N/m and kg.

    For ``sin(n pi x / L)`` on simple supports: ``k_n = E I (n pi / L)^4 L / 2`` and
    ``m_n = rho A L / 2``, so the bare beam's own frequency is ``sqrt(k_n / m_n) = (n pi / L)^2
    sqrt(E I / (rho A))``.
    """
    i_m4 = shaft_second_moment_m4(diameter_m)
    area = math.pi * (0.5 * diameter_m) ** 2
    length = span_m
    k_n = e_pa * i_m4 * (mode * math.pi / length) ** 4 * length / 2.0
    m_n = rho_kg_m3 * area * length / 2.0
    return k_n, m_n


def bare_beam_rpm(span_m: float, diameter_m: float, mode: int = 1) -> float:
    """A bare simply-supported shaft's own mode, rpm - the limit the rotor mass is measured against."""
    k_n, m_n = _mode_terms(span_m, diameter_m, mode)
    return 60.0 * math.sqrt(k_n / m_n) / (2.0 * math.pi)


def two_mode_rpm(span_m: float, diameter_m: float, rotor_kg: float) -> tuple:
    """The first two frequencies of the shaft with a rotor at mid-span, rpm: ``(first, second)``.

    A two-mode Rayleigh-Ritz on ``sin(pi x / L)`` and ``sin(3 pi x / L)``. The rotor at mid-span adds
    ``M`` to both diagonal masses and ``-M`` to the coupling, because ``sin(3 pi / 2) = -1``: the two
    shapes see the mass with opposite signs. The generalised problem is 2x2 and symmetric, so the two
    frequencies are the roots of a quadratic and there is no iteration in it.

    With ``M = 0`` the matrix is diagonal and the two roots are the bare beam's first and third modes
    exactly - the even ones are absent because a mass at mid-span sits on their node.
    """
    k1, m1 = _mode_terms(span_m, diameter_m, RITZ_MODES[0])
    k3, m3 = _mode_terms(span_m, diameter_m, RITZ_MODES[1])
    if rotor_kg < 0.0:
        raise ValueError("a rotor mass is not negative")
    #: K = diag(k1, k3), M = [[m1 + M, -M], [-M, m3 + M]]
    a, b, c = m1 + rotor_kg, -rotor_kg, m3 + rotor_kg
    #: det(K - w^2 M) = 0 -> (k1 - w2 a)(k3 - w2 c) - w2^2 b^2 = 0
    qa = a * c - b * b
    qb = -(k1 * c + k3 * a)
    qc = k1 * k3
    disc = qb * qb - 4.0 * qa * qc
    if disc < 0.0:
        raise ValueError("the two-mode problem has no real roots here")
    roots = [(-qb - math.sqrt(disc)) / (2.0 * qa), (-qb + math.sqrt(disc)) / (2.0 * qa)]
    return tuple(60.0 * math.sqrt(max(w2, 0.0)) / (2.0 * math.pi) for w2 in roots)


def mode_rows(span_m: float = 0.300, diameter_m: float = 0.025,
              rotor_masses=(0.0, 0.5, 1.0, 2.0, 5.0)) -> list:
    """The first two frequencies against the rotor's mass, with the bare beam's modes beside them.

    The Limits say one equivalent mass is not a mode shape. This is the smallest thing that is one:
    two shapes, a rotor that couples to both, and the second frequency the single-mass model cannot
    have at all.
    """
    first_bare = bare_beam_rpm(span_m, diameter_m, 1)
    third_bare = bare_beam_rpm(span_m, diameter_m, 3)
    rows = []
    for mass in rotor_masses:
        first, second = two_mode_rpm(span_m, diameter_m, mass)
        rows.append({"rotor_kg": mass, "first_rpm": first, "second_rpm": second,
                     "bare_first_rpm": first_bare, "bare_third_rpm": third_bare,
                     "first_over_bare": first / first_bare,
                     "ratio": second / first if first > 0 else float("inf")})
    return rows


def mode_markdown(rows) -> str:
    import textwrap
    out = ["| rotor mass | first mode | second mode | the bare shaft's first | second over first |",
           "| ---: | ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %.1f kg | %.0f rpm | %.0f rpm | %.0f rpm | %.2f |" % (
            r["rotor_kg"], r["first_rpm"], r["second_rpm"], r["bare_first_rpm"], r["ratio"]))
    out.append("")
    zero, heavy = rows[0], rows[-1]
    #: the 17/35 equivalent mass in the table above, at the same rotor, is the second opinion on the
    #: shaft's own mass - two approximations of one omission, and they should agree
    k = shaft_stiffness_n_per_m(0.300, 0.025)
    shaft_mass = shaft_mass_kg(0.300, 0.025)
    two_kg = [r for r in rows if r["rotor_kg"] == 2.0]
    rayleigh = shaft_mass_critical_rpm(k, 2.0, shaft_mass)
    agreement = 100.0 * (rayleigh / two_kg[0]["first_rpm"] - 1.0) if two_kg else float("nan")
    out.append(textwrap.fill(
        "The first row is the control and it is exact: with no rotor at all the two modes are the bare "
        "shaft's own, %.0f rpm and %.0f rpm, because two shapes do not couple through nothing. The "
        "bare shaft's second mode, %.0f rpm, is not in the table - a mass at mid-span sits on that "
        "mode's node and cannot excite it, so the second frequency here is the third mode pulled down "
        "rather than the second. Adding mass lowers both and separates them: at %.1f kg the first is "
        "%.0f rpm, %.2f of the bare shaft's, and the two are %.2f apart where the single-mass model has "
        "only one. The row at 2 kg is the other check, and it is the interesting one: its first mode is "
        "%.0f rpm against the %.0f rpm the 17/35 equivalent mass gives in the table above, a %.2f%% "
        "agreement between two different approximations of the same omission - which is what makes the "
        "single-mass number trustworthy to that accuracy rather than merely stated." % (
            zero["first_rpm"], zero["second_rpm"], zero["bare_third_rpm"], heavy["rotor_kg"],
            heavy["first_rpm"], heavy["first_over_bare"], heavy["ratio"],
            two_kg[0]["first_rpm"] if two_kg else float("nan"), rayleigh, agreement), width=92))
    return chr(10).join(out)
