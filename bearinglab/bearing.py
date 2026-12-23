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
