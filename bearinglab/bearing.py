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


#: ISO 286-2, the 18-30 mm size band: the shaft tolerance zones this section can put on the journal,
#: as (class, upper deviation es, lower deviation ei) in micrometres. Supplied from the standard's
#: table, which is what this section spends.
JOURNAL_FITS_UM = (("h6", 0.0, -13.0), ("k6", 15.0, 2.0), ("m6", 21.0, 8.0), ("n6", 28.0, 15.0))

#: ISO 492 normal class, 18-30 mm bore: the bearing's own bore is 0 to -10 um. It is not an H7 hole,
#: and that 10 um is half the clearance band the fit is spending.
BEARING_BORE_UM = (0.0, -10.0)

#: ISO 5753-1, normal (CN) radial internal clearance at a 24-30 mm bore: 5 to 20 um before mounting.
CN_CLEARANCE_UM = (5.0, 20.0)

#: NSK's effective interference: the roughness peaks that flatten when the ring is pressed on, about
#: 2 um on a ground seat whatever the diameter, so the interference a micrometer reads is scaled by
#: ``d / (d + 2)``. The one supplied number in the chain, and the checks print both ends of it.
SEAT_ROUGHNESS_UM = 2.0

#: the housing interferences the sweep prices, µm. Supplied rather than derived: a housing class is a
#: design decision, and the section reports what it costs rather than which one to use.
HOUSING_INTERFERENCE_UM = (5.0, 10.0, 20.0, 30.0)

#: the housing's wall, as a multiple of the bearing's outside radius. The last is the rigid limit.
HOUSING_WALLS = (1.5, 2.0, 3.0, 10.0)


def ring_reduction_factor(inner_radius_m: float, outer_radius_m: float,
                          nu: float = NU_STEEL) -> float:
    """``f``: the share of a diametral interference that comes off the bearing's internal clearance.

    Press an inner ring onto a solid shaft and two things happen at the interface: the ring's bore
    grows and the shaft's surface sinks. With the contact pressure ``p`` the Lamé solution gives

        u_ring  = p a / E ((b^2 + a^2)/(b^2 - a^2) + nu),     u_shaft = p a (1 - nu) / E

    so the interference is ``delta = 2 (u_ring + u_shaft)`` and the clearance lost is
    ``2 (u_ring - u_shaft)``. Their ratio is a pure number in the ring's wall:

        f = ((b^2 + a^2)/(b^2 - a^2) + 2 nu - 1) / ((b^2 + a^2)/(b^2 - a^2) + 1)

    The two limits are the controls and neither is a fitted number: an infinitely thick ring gives
    ``f = nu``, because the shaft's own compression is then all the interference there is and only
    Poisson's ratio of it can come back as clearance, and a vanishingly thin ring gives ``f = 1``,
    because the ring grows and the shaft does not. Every real bearing sits between them, and the
    0.8 that the catalogues print as a rule of thumb is one number inside that bracket.
    """
    if not 0.0 < inner_radius_m < outer_radius_m:
        raise ValueError("a ring's wall has a positive thickness")
    wall = ((outer_radius_m / inner_radius_m) ** 2 + 1.0) / ((outer_radius_m / inner_radius_m) ** 2 - 1.0)
    return (wall + 2.0 * nu - 1.0) / (wall + 1.0)


def inner_raceway_diameter_m(bore_m: float, outside_m: float, ball_m: float) -> float:
    """The inner ring's outer surface, from the catalogue's three published diameters.

    The balls run on the pitch circle ``(d + D)/2`` and the inner raceway is one ball diameter inside
    it, so the surface the ring's wall runs out to is ``(d + D)/2 - d_ball``. Nothing here is a new
    constant: ``d``, ``D`` and the ball diameter are the three numbers the stiffness table already
    uses, and the wall they imply is what the Lamé factor needs.
    """
    return 0.5 * (bore_m + outside_m) - ball_m


def outer_raceway_diameter_m(bore_m: float, outside_m: float, ball_m: float) -> float:
    """The outer ring's inner surface: one ball diameter outside the pitch circle.

    The mirror of `inner_raceway_diameter_m`, and made of the same three published diameters, so the
    wall the Lamé factor needs is not a new constant.
    """
    return 0.5 * (bore_m + outside_m) + ball_m


def housing_reduction_factor(raceway_radius_m: float, outside_radius_m: float,
                             housing_outer_radius_m: float, nu: float = NU_STEEL) -> float:
    """``f`` for an outer ring pressed into a housing: the share of the interference that is clearance.

    The inner ring's arithmetic run the other way round. With the contact pressure ``p`` at the
    housing bore, Lamé gives the bore's growth and the ring's own compression

        u_housing = p b / E ((c^2 + b^2)/(c^2 - b^2) + nu),   u_ring(b) = -p b / E ((b^2 + a^2)/(b^2 - a^2) - nu)

    and the raceway's shrink, which is what the clearance actually loses,

        u_ring(a) = -2 p a b^2 / (E (b^2 - a^2))

    so the interference is ``2 (u_housing + |u_ring(b)|)`` and the ratio is a pure number in the
    ring's wall and the housing's:

        f = 2 a b / (b^2 - a^2)  /  ( (b^2 + a^2)/(b^2 - a^2) + (c^2 + b^2)/(c^2 - b^2) )

    Two limits, and they are the controls rather than fitted numbers. A vanishingly thin ring
    (``a -> b``) gives ``f = 1``, because the ring compresses and the housing does not. A housing of
    infinite wall (``c -> inf``) gives ``f = a / b``, the raceway radius over the outside radius,
    because the bore cannot move and the ring takes all of the interference itself - which is the one
    place the outer ring is not the inner ring's mirror: the inner ring's rigid limit is Poisson's
    ratio, not a radius ratio.
    """
    if not 0.0 < raceway_radius_m < outside_radius_m < housing_outer_radius_m:
        raise ValueError("the ring and the housing have to have positive walls, in that order")
    a2, b2, c2 = raceway_radius_m ** 2, outside_radius_m ** 2, housing_outer_radius_m ** 2
    return (2.0 * raceway_radius_m * outside_radius_m / (b2 - a2)) / (
        (b2 + a2) / (b2 - a2) + (c2 + b2) / (c2 - b2))


def housing_fit_rows(name: str = "6205", bore_mm: float = 25.0, outside_mm: float = 52.0,
                     ball_mm: float = 7.94, interferences_um=HOUSING_INTERFERENCE_UM,
                     walls=HOUSING_WALLS) -> list:
    """What the housing's half of the fit costs, swept over the interference and the housing's wall.

    The Limits said only the inner ring was in the table. This is the other half, and it is priced
    the same way: the interference is supplied, because which housing class a design uses is the
    designer's decision and not this model's, and what the section reports is the clearance it costs.
    """
    raceway = 0.5 * outer_raceway_diameter_m(bore_mm * 1e-3, outside_mm * 1e-3, ball_mm * 1e-3)
    outside = 0.5 * outside_mm * 1e-3
    inner = 0.5 * bore_mm * 1e-3
    inner_raceway = 0.5 * inner_raceway_diameter_m(bore_mm * 1e-3, outside_mm * 1e-3, ball_mm * 1e-3)
    f_inner = ring_reduction_factor(inner, inner_raceway)
    rows = []
    for wall in walls:
        f_outer = housing_reduction_factor(raceway, outside, outside * wall)
        for delta in interferences_um:
            rows.append({"name": name, "wall": wall, "interference_um": delta,
                         "f_outer": f_outer, "eaten_um": f_outer * delta,
                         "f_inner": f_inner, "eaten_inner_um": f_inner * delta,
                         "raceway_mm": 2.0 * raceway * 1e3, "outside_mm": outside_mm})
    return rows


def effective_interference_um(interference_um: float, bore_mm: float,
                              roughness_um: float = SEAT_ROUGHNESS_UM) -> float:
    """The interference that survives the press: the roughness flattens, the rest is real.

    NSK's correction, and it is the one supplied number in the chain - about 2 um comes off a ground
    seat whatever the diameter, so the interference scales by ``d / (d + 2)``. A clearance fit has no
    interference to lose and this returns it unchanged, negative and all.
    """
    if interference_um <= 0.0:
        return interference_um
    return interference_um * bore_mm / (bore_mm + roughness_um)


def fit_rows(name: str = "6205", bore_mm: float = 25.0, outside_mm: float = 52.0, ball_mm: float = 7.94,
             fits=JOURNAL_FITS_UM, bore_um=BEARING_BORE_UM, cn_um=CN_CLEARANCE_UM) -> list:
    """What each shaft class costs the bearing's clearance, at both ends of its tolerance zone.

    The Limits say the fits are not modelled. This is the fit: the journal's tolerance zone against
    the bearing's own bore tolerance, through Lamé to the clearance, and against the clearance band
    the catalogue prints. Two corners per class, because a tolerance zone is a zone - the tightest
    corner is the shaft at its upper limit with the bore at its lower one, and the loosest is both at
    the other end.
    """
    inner = 0.5 * bore_mm * 1e-3
    raceway = 0.5 * inner_raceway_diameter_m(bore_mm * 1e-3, outside_mm * 1e-3, ball_mm * 1e-3)
    factor = ring_reduction_factor(inner, raceway)
    rows = []
    for cls, es, ei in fits:
        for corner, shaft_um, bearing_um in (("tightest", es, bore_um[1]),
                                             ("loosest", ei, bore_um[0])):
            interference = shaft_um - bearing_um
            effective = effective_interference_um(interference, bore_mm)
            eaten = factor * max(effective, 0.0)
            rows.append({"name": name, "shaft_class": cls, "corner": corner, "shaft_um": shaft_um,
                         "bore_um": bearing_um, "interference_um": interference,
                         "effective_um": effective, "eaten_um": eaten,
                         "left_min_um": cn_um[0] - eaten, "left_max_um": cn_um[1] - eaten,
                         "factor": factor, "raceway_mm": 2.0 * raceway * 1e3,
                         "bore_mm": bore_mm, "cn_min_um": cn_um[0], "cn_max_um": cn_um[1]})
    return rows


def housing_fit_markdown(rows) -> str:
    import textwrap
    out = ["| housing wall, of the outside radius | interference | the outer ring's factor "
           "| clearance it takes | the inner ring, same interference |",
           "| ---: | ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %.1fx | %.0f µm | %.3f | %.1f µm | %.1f µm |"
                   % (r["wall"], r["interference_um"], r["f_outer"], r["eaten_um"],
                      r["eaten_inner_um"]))
    out.append("")
    thinnest = min(rows, key=lambda r: r["wall"])
    rigid = max(rows, key=lambda r: r["wall"])
    a_b = (0.5 * rigid["raceway_mm"]) / (0.5 * rigid["outside_mm"])
    raceway = 0.5 * rigid["raceway_mm"] * 1e-3
    outside = 0.5 * rigid["outside_mm"] * 1e-3
    #: the wall that would make the factor 0.7, which is what the catalogues print as a rule of
    #: thumb for an outer ring - found by bisection on the wall, and the answer is thinner than any
    #: row in the table, which is the point of quoting it
    lo, hi = 1.0001, 10.0            # the factor falls as the wall thickens, so bisect downward
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if housing_reduction_factor(raceway, outside, outside * mid) > 0.7:
            hi = mid
        else:
            lo = mid
    wall_07 = 0.5 * (lo + hi)
    out.append(textwrap.fill(
        "The outer ring is the inner ring's arithmetic run the other way round, and it is not its "
        "mirror. The inner ring's factor is bracketed by Poisson's ratio and one; the outer ring's is "
        "bracketed by zero and the raceway radius over the outside radius, %.4f here, because the "
        "housing's own growth can only ever take a share. A housing of ten times the outside radius - "
        "as good as rigid - gives %.3f, within %.2f%% of that ceiling: the bore cannot move, so the "
        "ring takes all of the interference and gives it up at its raceway. Thin the housing and the "
        "factor falls - %.3f at one and a half times the outside radius - because the bore grows and "
        "absorbs some of it, and a vanishingly thin housing would absorb all of it. The other end of "
        "the bracket is the ring itself: a vanishingly thin outer ring gives 1.000."
        % (a_b, rigid["f_outer"], 100.0 * (a_b - rigid["f_outer"]) / a_b, thinnest["f_outer"]),
        width=92))
    out.append("")
    out.append(textwrap.fill(
        "So the housing's half is not a small correction, and the wall is the reason. The same 20 µm "
        "of interference costs %.1f µm of clearance in a rigid housing and %.1f µm at a wall of one "
        "and a half, and the catalogue's rule of thumb for an outer ring - 0.7 - is a housing wall of "
        "about %.1f times the outside radius, thinner than any row here: the 0.7 is a thin housing "
        "and not a property of the ring. The inner ring's column is the same interference for "
        "comparison, not the same fit, because the two halves are different tolerance zones on "
        "different diameters; what this table gives is what each costs per micrometre, which is the "
        "number a clearance budget adds up. It does not say which housing class to call out on the "
        "drawing, because that is a decision and not an arithmetic."
        % ([r for r in rows if r["wall"] == rigid["wall"] and r["interference_um"] == 20.0][0]["eaten_um"],
           [r for r in rows if r["wall"] == thinnest["wall"] and r["interference_um"] == 20.0][0]["eaten_um"],
           wall_07), width=92))
    return "\n".join(out)


def fit_markdown(rows) -> str:
    import textwrap
    out = ["| shaft class | the shaft | the bearing's bore | interference | after the press "
           "| clearance it takes | left of a CN minimum | left of a CN maximum |",
           "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %s, %s | %+.0f µm | %+.0f µm | %.1f µm | %.1f µm | %.1f µm | %+.1f µm | %+.1f µm |"
                   % (r["shaft_class"], r["corner"], r["shaft_um"], r["bore_um"],
                      r["interference_um"], r["effective_um"], r["eaten_um"],
                      r["left_min_um"], r["left_max_um"]))
    out.append("")
    tight = [r for r in rows if r["corner"] == "tightest"]
    loose = [r for r in rows if r["corner"] == "loosest"]
    worst = max(rows, key=lambda r: r["eaten_um"])
    least = min(rows, key=lambda r: r["eaten_um"])
    over = [r for r in tight if r["left_min_um"] < 0.0]
    others = " and ".join("%.3f for the %s" % (ring_reduction_factor(
        0.5 * b * 1e-3, 0.5 * inner_raceway_diameter_m(b * 1e-3, o * 1e-3, d * 1e-3)) , n)
        for n, b, o, d in (("6203", 17.0, 40.0, 6.35), ("6208", 40.0, 80.0, 12.70)))
    out.append(textwrap.fill(
        "The bearing is a %s: its bore is %.0f mm and its inner ring's wall runs from %.2f to %.2f mm, "
        "so the reduction factor is %.3f - computed from Lamé and not taken from a rule of thumb. It "
        "lands inside the 0.7 to 0.9 the catalogues print, just under the 0.8 they give as general, "
        "and that 0.8 is not a constant of the arithmetic: the same calculation gives %s, because a "
        "bigger bearing has a thinner ring for its bore. The controls are the two limits of the "
        "factor - a vanishingly thin ring gives 1 and an infinitely thick one gives Poisson's ratio, "
        "%.2f - and no bearing can be outside them."
        % (rows[0]["name"], rows[0]["bore_mm"], rows[0]["bore_mm"] / 2.0,
           rows[0]["raceway_mm"] / 2.0, rows[0]["factor"], others, NU_STEEL), width=92))
    out.append("")
    rest = [r for r in over if r["shaft_class"] != worst["shaft_class"]]
    out.append(textwrap.fill(
        "The corners are the ends of the stack and nobody gets both at once. The bearing's own bore is "
        "0 to -10 µm, so the bore at its lower limit is worth %.0f µm of interference on its own, "
        "before the shaft class is counted - half the clearance band this table is spending, and the "
        "reason the tightest corner of even the loosest class is not free. Read the %s block: at its "
        "tightest corner the fit takes %.1f µm out of a clearance that starts at %.0f and ends at "
        "%.0f, so the bearing has none left before it turns. It is not only the tight class - %s. The "
        "control is the other end of the loosest class: %s at its loosest corner takes %.1f µm, "
        "because there the shaft is smaller than the bore and the fit is a clearance, and its last two "
        "columns are the catalogue's own %.0f and %.0f. Nothing here says which class a design should "
        "have. It says what each one costs, and what it costs is the bearing's clearance: a tolerance "
        "on a drawing is a term in the stiffness."
        % (abs(BEARING_BORE_UM[1]), worst["shaft_class"], worst["eaten_um"], rows[0]["cn_min_um"],
           rows[0]["cn_max_um"],
           ", ".join("%s at %.1f µm" % (r["shaft_class"], r["eaten_um"]) for r in rest[:-1])
           + (" and %s at %.1f µm" % (rest[-1]["shaft_class"], rest[-1]["eaten_um"]) if len(rest) > 1 else ""),
           least["shaft_class"], least["eaten_um"], rows[0]["cn_min_um"], rows[0]["cn_max_um"]),
        width=92))
    return "\n".join(out)


def max_ball_approach_m(epsilon: float, load_n: float, ball_diameter_m: float, count: int,
                        e_pa: float = E_STEEL_PA, nu: float = NU_STEEL) -> float:
    """``delta_max``: how far the most heavily loaded ball approaches, at a given sharing."""
    share = STRIBECK_BALL if epsilon == 0.5 else stribeck_integral(epsilon)
    return hertz_delta_m(load_n / (count * share), 0.5 * ball_diameter_m, e_pa, nu)


def clearance_at_eps_m(epsilon: float, load_n: float, ball_diameter_m: float, count: int) -> float:
    """The radial clearance that leaves the load distributed at ``epsilon``, metres.

    A ball at angle ``psi`` carries nothing until its approach beats the clearance, which puts the end
    of the loaded arc at ``1 - cos(psi) = 2 eps``; the same geometry gives ``c = delta_max (1/eps - 2)``.
    ``eps = 0.5`` is zero clearance exactly and ``eps = 1`` is ``c = -delta_max``, the point where the
    arc has closed - which is where this relation stops describing a bearing and starts describing a
    preload.
    """
    return max_ball_approach_m(epsilon, load_n, ball_diameter_m, count) * (1.0 / epsilon - 2.0)


def clearance_eps(clearance_m: float, load_n: float, ball_diameter_m: float, count: int) -> float:
    """The load-distribution factor a residual clearance leaves, solved rather than rearranged.

    The clearance table goes from ``eps`` to the sharing. This is the same relation the other way and
    it is not a rearrangement, because ``delta_max`` is itself a function of ``eps`` through
    ``Q_max = Fr / (Z J_r(eps))``: the softer the sharing, the harder the worst ball is worked, the
    deeper it sits, and the more clearance the same ``eps`` implies. It is monotonic, so it is
    bisected. A clearance more negative than ``-delta_max(1)`` has closed the arc and this raises
    instead of returning a number - a preload is the pair section's calculation, not this integral's.
    """
    if clearance_m < clearance_at_eps_m(1.0, load_n, ball_diameter_m, count):
        raise ValueError("the clearance has closed the arc: that is a preload, not a clearance")
    lo, hi = 1e-6, 1.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if clearance_at_eps_m(mid, load_n, ball_diameter_m, count) > clearance_m:
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-14:
            break
    eps = 0.5 * (lo + hi)
    #: zero clearance is ``eps = 0.5`` by construction, and the stiffness has an exact branch there
    #: (the catalogue's 0.2288 rather than the integral's 0.22883), so a bisection that lands two ulp
    #: away is snapped back onto it instead of being carried as a slightly different bearing
    return 0.5 if abs(eps - 0.5) < 1e-9 else eps


def clearance_stiffness_rows(ball_mm: float = 7.94, count: int = 9, load_n: float = 500.0,
                             clearances_um=(20.0, 12.5, 5.0, 2.0, 0.0)) -> list:
    """What a clearance in micrometres does to the stiffness, which the fit now produces in micrometres.

    The clearance table is indexed by ``eps``, and nobody measures ``eps``; a fit is measured in
    micrometres. This is the same table reached from the number a drawing produces. The last row is
    the arc closing, which is the clearance table's own 1.074x row and the end of what this describes.
    """
    rows = []
    k0 = ball_bearing_stiffness_n_per_m(load_n, ball_mm * 1e-3, count, epsilon=0.5)
    for c_um in clearances_um:
        eps = clearance_eps(c_um * 1e-6, load_n, ball_mm * 1e-3, count)
        k = ball_bearing_stiffness_n_per_m(load_n, ball_mm * 1e-3, count, epsilon=eps)
        rows.append({"clearance_um": c_um, "epsilon": eps, "stiffness_mn_m": k / 1e6,
                     "against_zero": k / k0, "closed": False})
    closed = clearance_at_eps_m(1.0, load_n, ball_mm * 1e-3, count)
    k1 = ball_bearing_stiffness_n_per_m(load_n, ball_mm * 1e-3, count, epsilon=1.0)
    rows.append({"clearance_um": closed * 1e6, "epsilon": 1.0, "stiffness_mn_m": k1 / 1e6,
                 "against_zero": k1 / k0, "closed": True})
    return rows


def clearance_stiffness_markdown(rows, load_n: float = 500.0) -> str:
    import textwrap
    out = ["| what is left of the clearance | the load distribution factor | the stiffness at %.0f N "
           "| against zero clearance |" % load_n,
           "| ---: | ---: | ---: | ---: |"]
    for r in rows:
        label = "%.1f µm, the arc closed" % r["clearance_um"] if r["closed"] else "%.1f µm" % r["clearance_um"]
        out.append("| %s | %.3f | %.1f MN/m | %.3f |" % (label, r["epsilon"],
                                                         r["stiffness_mn_m"], r["against_zero"]))
    out.append("")
    zero = [r for r in rows if not r["closed"] and abs(r["clearance_um"]) < 1e-9][0]
    last = rows[-1]
    wide = max((r for r in rows if not r["closed"]), key=lambda r: r["clearance_um"])
    out.append(textwrap.fill(
        "The zero row is the control: no clearance is ``eps = 0.5``, which is the number the stiffness "
        "table has always quoted - %.1f MN/m at %.0f N - and it comes back out of the bisection rather "
        "than being put in. The last row is the other end, the arc just closed at %.1f µm of preload, "
        "and it reproduces the clearance table's own 1.074x. Between them a clearance is worth what "
        "the section above says it is worth, now in the micrometres a drawing produces: %.1f µm leaves "
        "%.1f MN/m, %.0f%% of the zero-clearance number, and that %.1f µm is ``eps`` %.3f, which is "
        "the clearance table's own 0.20 row. Every clearance a fit can leave is in this part of the "
        "table, between 20 µm and nothing. Past the last row the ring is preloaded and the stiffness "
        "stops falling - a preload is stiffer than no clearance, not softer - which is a different "
        "calculation and the reason this table stops here."
        % (zero["stiffness_mn_m"], load_n, -last["clearance_um"], wide["clearance_um"],
           wide["stiffness_mn_m"], 100.0 * wide["against_zero"], wide["clearance_um"],
           wide["epsilon"]), width=92))
    return "\n".join(out)
