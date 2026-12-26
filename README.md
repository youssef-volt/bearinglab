# bearinglab

<p align="center">
  <img alt="ci" src="https://github.com/youssef-volt/bearinglab/actions/workflows/ci.yml/badge.svg">
</p>

A rolling bearing is chosen by four numbers and a shaft. The life the catalogue rating buys at the
load it actually carries, the static safety beside it for a load that is not turning, the stiffness
that decides what the shaft does, and the DN value that decides whether the lubrication is asked to
do something it cannot. Every one of them is closed form, and this repository writes them down,
computes them, and checks them against each other.

Nothing here was measured and no bearing was run. The ratings are SKF's published values for three
deep groove ball bearings, and the arithmetic is the standard one: `L10 = (C/P)^p` in millions of
revolutions with `p = 3` for a ball and `10/3` for a roller, `P = X Fr + Y Fa`, the Hertz contact
underneath the stiffness, and `sqrt(k/m)` for the shaft.

## Life against load, and the two exponents

The basic rating life is `L10 = (C/P)^p` in millions of revolutions, and the two exponents are the
whole of the difference between a ball bearing and a roller one. It is a definition at `P = C`: one
million revolutions, and every other row is that definition rearranged.

```bash
python3 -c "import bench; print(bench.load_markdown(bench.load_table()))"
```
```
<!-- load:start -->
| load | load (N) | ball bearing, (C/P)^3 | roller bearing, (C/P)^(10/3) | roller over ball |
| ---: | ---: | ---: | ---: | ---: |
| 0.5 C | 7400 | 8 Mrev | 10.1 Mrev | 1.260 |
| 0.25 C | 3700 | 64 Mrev | 102 Mrev | 1.587 |
| 0.125 C | 1850 | 512 Mrev | 1.02e+03 Mrev | 2.000 |
| 0.0625 C | 925 | 4.1e+03 Mrev | 1.03e+04 Mrev | 2.520 |
| 0.0312 C | 462 | 3.28e+04 Mrev | 1.04e+05 Mrev | 3.175 |

The two exponents are the whole of the difference between a ball and a roller bearing and
they are not a small one: at a quarter of the rating the roller's life is 159% of the
ball's, at a sixteenth it is 252%, and at a thirty-second 317%. Overload a roller bearing
and it goes away faster than a ball bearing does, which is the trade for its higher rating
at the same size.
<!-- load:end -->
```

## The same life in hours

Hours are revolutions divided by speed, which is arithmetic, and the 6205's ratings are the input.

```bash
python3 -c "import bench; print(bench.hours_markdown(bench.hours_table()))"
```
```
<!-- hours:start -->
| radial load | C0 / P | life at 500 rpm | life at 1500 rpm | life at 3000 rpm |
| ---: | ---: | ---: | ---: | ---: |
| 100 N | 78.0 | 1.08e+08 h | 3.6e+07 h | 1.8e+07 h |
| 250 N | 31.2 | 6.92e+06 h | 2.31e+06 h | 1.15e+06 h |
| 500 N | 15.6 | 8.64e+05 h | 2.88e+05 h | 1.44e+05 h |
| 1000 N | 7.8 | 1.08e+05 h | 3.6e+04 h | 1.8e+04 h |
| 2000 N | 3.9 | 1.35e+04 h | 4.5e+03 h | 2.25e+03 h |

Hours are revolutions divided by speed, so the speed column is a factor of six from end to
end while the load column is a factor of 20: the 6205 at 100 N is 3.6e+07 hours at 1500 rpm
and at 2000 N it is 4.5e+03. The load is what a design has to get right; the speed is
arithmetic. The static safety column is the other half of the same sentence - the load at
which the balls brinell the race rather than fatigue it - and it reaches 1.0 at 7800 N,
which is C0 and 0.53 times the dynamic rating.
<!-- hours:end -->
```

## Stiffness, which is a property of the duty

A ball bearing's stiffness is not a catalogue constant. The Hertz contact makes the load go as
`delta^(3/2)`, so the stiffness goes as the cube root of the load, and a bearing is softest exactly
where a machine is quietest.

```bash
python3 -c "import bench; print(bench.stiffness_markdown(bench.stiffness_table()))"
```
```
<!-- stiffness:start -->
| radial load | 6203, MN/m | 6205, MN/m | 6208, MN/m |
| ---: | ---: | ---: | ---: |
| 100 N | 69.8 | 81.3 | 95.1 |
| 250 N | 94.7 | 110.4 | 129.1 |
| 500 N | 119.3 | 139.1 | 162.6 |
| 1000 N | 150.4 | 175.2 | 204.9 |
| 2000 N | 189.4 | 220.8 | 258.2 |

20 times the load - 100 N to 2000 N - buys 2.71 times the stiffness on every one of the
three, and 20^(1/3) is 2.71: the Hertz exponent showing itself. So a bearing's stiffness is
a property of the duty and not of the part, and the catalogue number a supplier quotes is a
stiffness at some load. The bigger bearing is stiffer at every load - 1.36 times at 2000 N -
but not by the ratio of their ratings (3.27), because the ball count and the ball size enter
as well as the rating.
<!-- stiffness:end -->
```

## Clearance, which moves the sharing

The Limits say the stiffness is a zero-clearance number, and that a clearance or a preload moves it. It
moves by the sharing, and the sharing is an integral: the most heavily loaded ball carries
`Fr / (Z J_r(eps))`, where `eps` is the load-distribution factor - `0.5` at zero clearance, below it the
bearing has clearance and only part of the ring is in contact, and `1` is where the loaded arc has
closed into the whole circle.

```bash
python3 -c "import bench; print(bench.clearance_markdown(bench.clearance_table()))"
```
```
<!-- clearance:start -->
| load distribution | the sharing integral J_r | the worst ball carries | stiffness | against zero clearance |
| ---: | ---: | ---: | ---: | ---: |
| 0.10 | 0.11557 | 0.961 Fr | 88.2 MN/m | 0.634x |
| 0.20 | 0.15904 | 0.699 Fr | 109.1 MN/m | 0.785x |
| 0.35 | 0.20122 | 0.552 Fr | 127.7 MN/m | 0.918x |
| 0.50 | 0.22883 | 0.486 Fr | 139.1 MN/m | 1.000x |
| 0.75 | 0.25367 | 0.438 Fr | 149.0 MN/m | 1.071x |
| 1.00 | 0.25465 | 0.436 Fr | 149.4 MN/m | 1.074x |

At zero clearance the integral is 0.22883 against the catalogue's 0.2288, which is the
control: this is the number the stiffness table above was always using. Give the same
bearing clearance and the arc shrinks: at 0.10 the worst ball carries 0.961 of the radial
load against 0.486 at zero clearance, so the bearing is 0.63 times as stiff and the shaft's
critical speed falls with the square root of that. Take it the other way and load the whole
ring - 1.07 of the zero-clearance number, which is the most a closed arc can buy. A preload
is not the next row of this table: past the point where the arc closes the load is carried
by the difference between the balls' deflections rather than by the arc, which is the
external load superimposed on the preload and a different calculation.
<!-- clearance:end -->
```

So a bearing with clearance is a softer bearing than the catalogue's stiffness says, by a fifth at a
sharing factor of 0.2 and by a third at 0.1, and the whole-ring limit is worth 7% the other way. The
zero-clearance row is the control: the integral reproduces the catalogue's 0.2288 from the geometry
alone, which is what makes the rest of the column worth reading. A preload is not on this table and is
not the same calculation - past the point where the arc closes, the external load is carried by the
difference between the balls' deflections, which is the preload with the load superimposed on it.

## The fit, which is a clearance the drawing does not show

The Limits say the fits are not modelled. A fit is a tolerance on a drawing, and it is not a mounting
detail: press an inner ring onto a journal and the ring's bore grows, the shaft's surface sinks, and
what is left between the ring and the balls is less than the bearing was made with. That difference is
the bearing's internal clearance, so the fit reaches every stiffness in this file. It needs two
published tables and nothing else - ISO 286-2's deviations for the journal and ISO 492's for the
bearing's own bore - and the rest is Lamé, because the ring is a thick cylinder and the shaft is a
solid one.

```bash
python3 -c "from bearinglab import bearing as B; print(B.fit_markdown(B.fit_rows()))"
```
```
<!-- fit:start -->
| shaft class | the shaft | the bearing's bore | interference | after the press | clearance it takes | left of a CN minimum | left of a CN maximum |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| h6, tightest | +0 µm | -10 µm | 10.0 µm | 9.3 µm | 7.1 µm | -2.1 µm | +12.9 µm |
| h6, loosest | -13 µm | +0 µm | -13.0 µm | -13.0 µm | 0.0 µm | +5.0 µm | +20.0 µm |
| k6, tightest | +15 µm | -10 µm | 25.0 µm | 23.1 µm | 17.8 µm | -12.8 µm | +2.2 µm |
| k6, loosest | +2 µm | +0 µm | 2.0 µm | 1.9 µm | 1.4 µm | +3.6 µm | +18.6 µm |
| m6, tightest | +21 µm | -10 µm | 31.0 µm | 28.7 µm | 22.1 µm | -17.1 µm | -2.1 µm |
| m6, loosest | +8 µm | +0 µm | 8.0 µm | 7.4 µm | 5.7 µm | -0.7 µm | +14.3 µm |
| n6, tightest | +28 µm | -10 µm | 38.0 µm | 35.2 µm | 27.0 µm | -22.0 µm | -7.0 µm |
| n6, loosest | +15 µm | +0 µm | 15.0 µm | 13.9 µm | 10.7 µm | -5.7 µm | +9.3 µm |

The bearing is a 6205: its bore is 25 mm and its inner ring's wall runs from 12.50 to 15.28
mm, so the reduction factor is 0.768 - computed from Lamé and not taken from a rule of
thumb. It lands inside the 0.7 to 0.9 the catalogues print, just under the 0.8 they give as
general, and that 0.8 is not a constant of the arithmetic: the same calculation gives 0.712
for the 6203 and 0.801 for the 6208, because a bigger bearing has a thinner ring for its
bore. The controls are the two limits of the factor - a vanishingly thin ring gives 1 and an
infinitely thick one gives Poisson's ratio, 0.30 - and no bearing can be outside them.

The corners are the ends of the stack and nobody gets both at once. The bearing's own bore
is 0 to -10 µm, so the bore at its lower limit is worth 10 µm of interference on its own,
before the shaft class is counted - half the clearance band this table is spending, and the
reason the tightest corner of even the loosest class is not free. Read the n6 block: at its
tightest corner the fit takes 27.0 µm out of a clearance that starts at 5 and ends at 20, so
the bearing has none left before it turns. It is not only the tight class - h6 at 7.1 µm, k6
at 17.8 µm and m6 at 22.1 µm. The control is the other end of the loosest class: h6 at its
loosest corner takes 0.0 µm, because there the shaft is smaller than the bore and the fit is
a clearance, and its last two columns are the catalogue's own 5 and 20. Nothing here says
which class a design should have. It says what each one costs, and what it costs is the
bearing's clearance: a tolerance on a drawing is a term in the stiffness.
<!-- fit:end -->
```

## What the clearance the fit leaves does to the stiffness

The clearance table above is indexed by the load-distribution factor, and nobody measures that. A fit
is measured in micrometres, and the two are the same relation read in opposite directions: a ball
carries nothing until its approach beats the clearance, so the arc ends at `c = delta_max (1/eps - 2)`,
with `delta_max` itself a function of `eps` through the sharing. It is solved rather than rearranged,
and it is what turns a tolerance on a drawing into the number the tables above quote.

```bash
python3 -c "from bearinglab import bearing as B; print(B.clearance_stiffness_markdown(B.clearance_stiffness_rows()))"
```
```
<!-- fit_stiffness:start -->
| what is left of the clearance | the load distribution factor | the stiffness at 500 N | against zero clearance |
| ---: | ---: | ---: | ---: |
| 20.0 µm | 0.203 | 109.6 MN/m | 0.788 |
| 12.5 µm | 0.253 | 116.9 MN/m | 0.840 |
| 5.0 µm | 0.351 | 127.7 MN/m | 0.918 |
| 2.0 µm | 0.424 | 134.0 MN/m | 0.963 |
| 0.0 µm | 0.500 | 139.1 MN/m | 1.000 |
| -5.0 µm, the arc closed | 1.000 | 149.4 MN/m | 1.074 |

The zero row is the control: no clearance is ``eps = 0.5``, which is the number the
stiffness table has always quoted - 139.1 MN/m at 500 N - and it comes back out of the
bisection rather than being put in. The last row is the other end, the arc just closed at
5.0 µm of preload, and it reproduces the clearance table's own 1.074x. Between them a
clearance is worth what the section above says it is worth, now in the micrometres a drawing
produces: 20.0 µm leaves 109.6 MN/m, 79% of the zero-clearance number, and that 20.0 µm is
``eps`` 0.203, which is the clearance table's own 0.20 row. Every clearance a fit can leave
is in this part of the table, between 20 µm and nothing. Past the last row the ring is
preloaded and the stiffness stops falling - a preload is stiffer than no clearance, not
softer - which is a different calculation and the reason this table stops here.
<!-- fit_stiffness:end -->
```

## The housing's half of the fit

The fit section priced one end of the bearing. The other end loses clearance the same way and by a
different number: press an outer ring into a housing and the ring compresses inward while the housing's
bore grows outward, and the raceway shrinks by the share of the interference the ring takes. It is the
same Lamé arithmetic with the boundary conditions the other way round, and it comes out as a pure
number in the ring's wall and the housing's:

    f = 2 a b / (b^2 - a^2)  /  ( (b^2 + a^2)/(b^2 - a^2) + (c^2 + b^2)/(c^2 - b^2) )

with `a` the outer raceway radius, `b` the bearing's outside radius and `c` the housing's. The two
limits are the controls and neither is fitted: a vanishingly thin ring gives 1, and a rigid housing
gives `a/b`, the raceway over the outside radius. What is supplied rather than derived is the
interference itself, because which housing class a drawing calls out is a decision; the table says
what each micrometre of it costs.

```bash
python3 -c "from bearinglab import bearing as B; print(B.housing_fit_markdown(B.housing_fit_rows()))"
```
```
<!-- housing_fit:start -->
| housing wall, of the outside radius | interference | the outer ring's factor | clearance it takes | the inner ring, same interference |
| ---: | ---: | ---: | ---: | ---: |
| 1.5x | 5 µm | 0.769 | 3.8 µm | 3.8 µm |
| 1.5x | 10 µm | 0.769 | 7.7 µm | 7.7 µm |
| 1.5x | 20 µm | 0.769 | 15.4 µm | 15.4 µm |
| 1.5x | 30 µm | 0.769 | 23.1 µm | 23.1 µm |
| 2.0x | 5 µm | 0.837 | 4.2 µm | 3.8 µm |
| 2.0x | 10 µm | 0.837 | 8.4 µm | 7.7 µm |
| 2.0x | 20 µm | 0.837 | 16.7 µm | 15.4 µm |
| 2.0x | 30 µm | 0.837 | 25.1 µm | 23.1 µm |
| 3.0x | 5 µm | 0.871 | 4.4 µm | 3.8 µm |
| 3.0x | 10 µm | 0.871 | 8.7 µm | 7.7 µm |
| 3.0x | 20 µm | 0.871 | 17.4 µm | 15.4 µm |
| 3.0x | 30 µm | 0.871 | 26.1 µm | 23.1 µm |
| 10.0x | 5 µm | 0.891 | 4.5 µm | 3.8 µm |
| 10.0x | 10 µm | 0.891 | 8.9 µm | 7.7 µm |
| 10.0x | 20 µm | 0.891 | 17.8 µm | 15.4 µm |
| 10.0x | 30 µm | 0.891 | 26.7 µm | 23.1 µm |

The outer ring is the inner ring's arithmetic run the other way round, and it is not its
mirror. The inner ring's factor is bracketed by Poisson's ratio and one; the outer ring's is
bracketed by zero and the raceway radius over the outside radius, 0.8931 here, because the
housing's own growth can only ever take a share. A housing of ten times the outside radius -
as good as rigid - gives 0.891, within 0.20% of that ceiling: the bore cannot move, so the
ring takes all of the interference and gives it up at its raceway. Thin the housing and the
factor falls - 0.769 at one and a half times the outside radius - because the bore grows and
absorbs some of it, and a vanishingly thin housing would absorb all of it. The other end of
the bracket is the ring itself: a vanishingly thin outer ring gives 1.000.

So the housing's half is not a small correction, and the wall is the reason. The same 20 µm
of interference costs 17.8 µm of clearance in a rigid housing and 15.4 µm at a wall of one
and a half, and the catalogue's rule of thumb for an outer ring - 0.7 - is a housing wall of
about 1.3 times the outside radius, thinner than any row here: the 0.7 is a thin housing and
not a property of the ring. The inner ring's column is the same interference for comparison,
not the same fit, because the two halves are different tolerance zones on different
diameters; what this table gives is what each costs per micrometre, which is the number a
clearance budget adds up. It does not say which housing class to call out on the drawing,
because that is a decision and not an arithmetic.
<!-- housing_fit:end -->
```

## A preloaded pair, which is the difference between two bearings

The clearance section says a preload is not the next row of that table, and it is not: past the point
where the arc closes, the load is carried by the difference between the two bearings' deflections. That
difference is the whole model. Two bearings set against each other at a preload `F0` each approach their
rings by `d0`; an external axial load moves the pair by `u`, taking one bearing to `d0 + u` and the other
to `d0 - u`, and since a Hertz contact goes as `approach^(3/2)` the external load is the difference of the
two forces. Nothing new is needed: `d0` comes from the same stiffness the table above uses, because
`k0 = 1.5 F0 / d0`.

```bash
python3 -c "import bench; print(bench.preload_markdown(bench.preload_table()))"
```
```
<!-- preload:start -->
| preload | of C0 | external load | of the preload | what the other bearing carries | the pair's stiffness | one bearing at that load | against it | the pair |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 78 N | 1% | 0 N | 0.00 | 78 N | 149.72 MN/m | 0.00 MN/m | - | both |
| 78 N | 1% | 78 N | 1.00 | 42 N | 147.55 MN/m | 74.86 MN/m | 1.97x | both |
| 78 N | 1% | 156 N | 2.00 | 14 N | 139.33 MN/m | 94.32 MN/m | 1.48x | both |
| 78 N | 1% | 221 N | 2.83 | 0 N | 105.87 MN/m | 105.87 MN/m | 1.00x | lift-off |
| 78 N | 1% | 312 N | 4.00 | 0 N | 118.84 MN/m | 118.84 MN/m | 1.00x | one only |
| 156 N | 2% | 0 N | 0.00 | 156 N | 188.64 MN/m | 0.00 MN/m | - | both |
| 156 N | 2% | 156 N | 1.00 | 85 N | 185.90 MN/m | 94.32 MN/m | 1.97x | both |
| 156 N | 2% | 312 N | 2.00 | 28 N | 175.55 MN/m | 118.84 MN/m | 1.48x | both |
| 156 N | 2% | 441 N | 2.83 | 0 N | 133.39 MN/m | 133.39 MN/m | 1.00x | lift-off |
| 156 N | 2% | 624 N | 4.00 | 0 N | 149.72 MN/m | 149.72 MN/m | 1.00x | one only |
| 390 N | 5% | 0 N | 0.00 | 390 N | 256.03 MN/m | 0.00 MN/m | - | both |
| 390 N | 5% | 390 N | 1.00 | 212 N | 252.30 MN/m | 128.01 MN/m | 1.97x | both |
| 390 N | 5% | 780 N | 2.00 | 70 N | 238.26 MN/m | 161.29 MN/m | 1.48x | both |
| 390 N | 5% | 1103 N | 2.83 | 0 N | 181.04 MN/m | 181.04 MN/m | 1.00x | lift-off |
| 390 N | 5% | 1560 N | 4.00 | 0 N | 203.21 MN/m | 203.21 MN/m | 1.00x | one only |

Read the 2% block: a pair set against each other at 156 N is 188.64 MN/m at no external
load, against 94.32 MN/m for one bearing carrying the same preload - exactly twice, which is
the control, because the load path goes through both bearings and both are deflecting. The
second bearing carries less as the load rises: at 2.00 times the preload it is down to 28 N,
and at 2.83 times the preload - 2*sqrt(2), exactly - it carries nothing at all. Up to that
point the pair is stiffer than one bearing at the same load by the factor in the table,
2.00x at the preload and 1.00x at lift-off. Past it the pair is one bearing and nothing
more: at 4.0 times the preload the two stiffnesses are equal, which is the other half of the
point. A preload buys stiffness for loads of the order of the preload and not for loads far
above it, and it stops buying anything at 2*sqrt(2) times the preload whatever the bearing
is.

Every preload in the table gives the same shape, because the model is scale-free in the
external load over the preload: the preload sets the newton value of the stiffness and
nothing else. That is checked rather than asserted - the ratio column has to agree across
the three preloads.
<!-- preload:end -->
```


## What the bearing does to the shaft's critical speed

A shaft between two bearings is two springs in series. The critical speed is `sqrt(k/m)/2 pi` on the
series combination, and because the bearing's half of it depends on the load, so does the answer.

```bash
python3 -c "import bench; print(bench.critical_markdown(bench.critical_table()))"
```
```
<!-- critical:start -->
| shaft stiffness | bearing at 500 N | in series | critical speed | rigid bearings | the bearing's share of the deflection |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 MN/m | 139 MN/m | 0.99 MN/m | 6728 rpm | 6752 rpm | 0.7% |
| 5 MN/m | 139 MN/m | 4.83 MN/m | 14834 rpm | 15099 rpm | 3.5% |
| 20 MN/m | 139 MN/m | 17.49 MN/m | 28235 rpm | 30198 rpm | 12.6% |
| 80 MN/m | 139 MN/m | 50.79 MN/m | 48120 rpm | 60395 rpm | 36.5% |
| 320 MN/m | 139 MN/m | 96.94 MN/m | 66482 rpm | 120790 rpm | 69.7% |

The 6205 at 500 N is 139 MN/m, and whether that is stiff or soft is the shaft's answer. On a
1 MN/m shaft the bearing carries 1% of the deflection: the critical speed is 6728 rpm
against 6752 with rigid bearings, a tenth of a percent. On a 320 MN/m shaft it carries 70%
and the same shaft takes 120790 rpm on rigid bearings but 66482 on these, a factor of 1.8.
So the bearing is not a rotor-dynamic term on an ordinary shaft - it is one on a short stiff
shaft, where the span is short enough that the shaft is stiffer than the bearing it turns
in, and that is the case a design has to notice.

None of the speeds above the bearing's own limiting speed is reachable: the 6205 is rated to
18000 rpm, so on the stiff shafts where the bearing matters the lubrication binds long
before the whirl does, and the critical speed in those rows is a number about a shaft nobody
can spin that fast.
<!-- critical:end -->
```

## The shaft's own mass, which the lumped model leaves out

`sqrt(k/m)/2 pi` treats everything but the load as massless, and a shaft is not: 25 mm of steel at
300 mm is 1.16 kg against the 5 kg the model was given, and it is moving. Rayleigh's method asks what
single mass on the same spring has the same kinetic energy at the same deflection, and for a uniform
shaft on simple supports carrying a central load the answer is 17/35 of the shaft's mass - a property
of the deflection curve, which the checks integrate rather than take on trust.

```bash
python3 -c "import bench; print(bench.shaft_mass_markdown(bench.shaft_mass_table()))"
```
```
<!-- shaft_mass:start -->
| span | shaft stiffness | in series with the bearing | shaft mass | critical, load only | with the shaft's own mass | the drop |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.2 m | 24.2 MN/m | 20.6 MN/m | 0.77 kg | 19375 rpm | 18689 rpm | 3.5% |
| 0.3 m | 7.2 MN/m | 6.8 MN/m | 1.16 kg | 11143 rpm | 10565 rpm | 5.2% |
| 0.4 m | 3.0 MN/m | 3.0 MN/m | 1.54 kg | 7342 rpm | 6847 rpm | 6.7% |
| 0.6 m | 0.9 MN/m | 0.9 MN/m | 2.31 kg | 4027 rpm | 3639 rpm | 9.6% |
<!-- shaft_mass:end -->
```

A 300 mm shaft at 25 mm costs 5% of the critical speed and 600 mm costs 10%, and the shorter the shaft
the less it costs - 3.5% at 200 mm. That is the opposite way from the bearing's share, which grows as
the shaft gets stiffer, so on the short stiff shafts where the bearing matters most the lumped number
is at its most accurate, and the two corrections do not pile up.

What is still missing is the distribution itself: this is one equivalent mass, not a mode shape, so a
shaft whose mass is not spread evenly, an overhung rotor, or anything where the second mode is close
behind the first is outside it. Gyroscopics are still absent too.

## The DN limit, which is what a limiting speed really is

A catalogue's limiting speed is not a property of the steel. It is the speed at which the lubrication
the bearing is meant for stops doing its job, and it scales with the bore - so the number that carries
into a design is `bore x rpm`, and the speed is that divided by whatever bore you have.

```bash
python3 -c "import bench; print(bench.dn_markdown(bench.dn_table()))"
```
```
<!-- dn:start -->
| bearing | bore | limiting speed | DN at that speed |
| --- | ---: | ---: | ---: |
| 6203 | 17 mm | 24000 rpm | 408000 mm rpm |
| 6205 | 25 mm | 18000 rpm | 450000 mm rpm |
| 6208 | 40 mm | 13000 rpm | 520000 mm rpm |

The three limiting speeds differ by a factor of 1.8 and the three DN values by 1.27, so the
catalogue's limiting speed is a DN limit with the bore divided out: 408 thousand for the
6203 and 520 thousand for the 6208. That is why the number to carry into a design is the DN
and not the rpm - a bigger bearing is not faster, it is slower by exactly the ratio of its
bore, and the lubrication decides the constant.
<!-- dn:end -->
```

## A radial load with a thrust load beside it

The Limits say the tables are radial only, `X = 1` and `Y = 0` throughout, because which factors apply
depends on the contact angle and on `Fa/Fr` against the bearing's own `e`. That rule is small enough to
put in: below `Fa/Fr = e` the thrust does nothing to the life and `P = Fr`, and above it
`P = 0.56 Fr + Y Fa`, with `e` and `Y` from the catalogue's table against `Fa/C0`. The load is held at
1 kN radial and the thrust swept from none to twice it.

<!-- combined:start -->
| thrust over radial | thrust (N) | e | Y | which rule applies | equivalent load | over the radial load | life | against the radial-only life |
| ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 0.00 | 0 | 0.220 | 2.000 | radial only | 1000 N | 1.000 | 3.24e+03 Mrev | 1.000 |
| 0.10 | 100 | 0.220 | 2.000 | radial only | 1000 N | 1.000 | 3.24e+03 Mrev | 1.000 |
| 0.25 | 250 | 0.229 | 1.906 | 0.56 Fr + Y Fa | 1036 N | 1.036 | 2.91e+03 Mrev | 0.898 |
| 0.50 | 500 | 0.264 | 1.639 | 0.56 Fr + Y Fa | 1380 N | 1.380 | 1.23e+03 Mrev | 0.381 |
| 1.00 | 1000 | 0.309 | 1.406 | 0.56 Fr + Y Fa | 1966 N | 1.966 | 427 Mrev | 0.132 |
| 2.00 | 2000 | 0.372 | 1.195 | 0.56 Fr + Y Fa | 2950 N | 2.950 | 126 Mrev | 0.039 |

The first row is the control: no thrust, the radial load exactly, and the radial table's own
life - 1.000 of it. The thrust does nothing at all until it reaches ``e`` times the radial
load, and then it does a great deal: at equal radial and thrust loads the equivalent load is
97% higher and the life 13% of the radial-only one, and at twice the radial load the
equivalent load is 2.95 times the radial one and the life is 3.9% of it. A radial-only table
does not understate that by a little - it overstates the life by a factor of 26. The
crossing is the other thing worth seeing: ``e`` is not a constant but rises from 0.22 to
0.37 as the thrust grows against the static rating, so a bearing carrying more thrust also
waits for more radial load before it counts it, and the first row past the crossing is 0.25,
not a fixed number. What is supplied is the whole of the factor table; what is absent is a
contact angle other than the deep groove's, and a combined load on the preloaded pair.
<!-- combined:end -->

The first row is the control: no thrust, the radial load exactly, the radial table's own life. What the
thrust does above the crossing is the point - at half the radial load the equivalent load is 38% higher
and the life 38% of what a radial-only table would have said, and at twice it the life is under 4% of
it. The crossing itself is not a constant: `e` rises from 0.22 to 0.37 as the thrust grows against the
static rating, so a bearing carrying more thrust also waits for more radial load before it counts it.
Both `e` and `Y` are supplied from the catalogue, which is the same limitation the section above
carries, and the rule is a step rather than a curve - at the crossing the equivalent load jumps, which
is why the table says which side of it each row is on.

## Where the rotor actually is, which the critical-speed table assumes it is in the middle

The Limits say what the critical-speed entry still lacks: "the distribution itself (one equivalent
mass is not a mode shape), any overhung rotor, and the gyroscopics". The overhung rotor is the one of
those that needs no new constant - the same shaft, the same bearing span, the rotor somewhere other
than the middle - and it is the arrangement most small machines actually have. Two standard beam
results cover it: between the bearings a load at `a` from one and `b` from the other deflects the shaft
by `F a^2 b^2 / (3 E I L)`, so the stiffness is `3 E I L / (a^2 b^2)`, and beyond the bearing an
overhang `c` deflects by `F c^2 (L + c) / (3 E I L)`.

```bash
python3 -c "from bearinglab import bearing as B; print(B.rotor_position_markdown(B.rotor_position_rows()))"
```
```
<!-- rotor_position:start -->
| the rotor is | from the left bearing | the shaft's stiffness there | the critical speed | with the shaft's own mass | of the mid-span stiffness |
| --- | ---: | ---: | ---: | ---: | ---: |
| between the bearings | 50 mm | 23.19 MN/m | 32519 rpm | 28735 rpm | 3.24 |
| between the bearings | 100 mm | 9.06 MN/m | 20325 rpm | 17959 rpm | 1.27 |
| between the bearings | 150 mm | 7.16 MN/m | 18066 rpm | 15964 rpm | 1.00 |
| between the bearings | 200 mm | 9.06 MN/m | 20325 rpm | 17959 rpm | 1.27 |
| between the bearings | 250 mm | 23.19 MN/m | 32519 rpm | 28735 rpm | 3.24 |
| overhung 25 mm | 325 mm | 17.84 MN/m | 28521 rpm | 25202 rpm | 2.49 |
| overhung 50 mm | 350 mm | 4.14 MN/m | 13742 rpm | 12143 rpm | 0.58 |
| overhung 100 mm | 400 mm | 0.91 MN/m | 6427 rpm | 5679 rpm | 0.13 |
| overhung 200 mm | 500 mm | 0.18 MN/m | 2874 rpm | 2540 rpm | 0.03 |

The mid-span row is the control and it reproduces the table above: 7.16 MN/m and 18066 rpm,
which is what ``48 E I / L^3`` and ``sqrt(k/m)`` give. Every other row is the same shaft
with the same rotor somewhere else, and the range is wide: the rotor is 3.24 times as stiff
a spring 50 mm from a bearing and 3.24 times as stiff 250 mm from it, both between the
bearings, because the stiffness goes as ``1 / (a^2 b^2)`` and that is smallest in the
middle. Overhung, it is another thing: 200 mm past the bearing leaves 0.03 times the mid-
span stiffness and 2874 rpm against the mid-span's 18066, so a critical speed quoted for a
rotor at mid-span is the lowest the supported arrangement can do and not a number for the
machine. The shaft's own mass column is the same comparison with Rayleigh's share in it,
which for an off-centre or an overhung rotor is an approximation of the wrong deflection
curve - it is 12% of the answer here, which is why the column is printed rather than folded
in.
<!-- rotor_position:end -->
```

The mid-span row is the control: it reproduces `48 E I / L^3` and the critical speed the table above
quotes, to the last digit. What the rest of the table says is that the published number is the lowest
the supported arrangement can do and not a number for a machine - the rotor is 3.2 times as stiff a
spring a fifth of the way along the span, because the stiffness goes as `1 / (a^2 b^2)` and that is
smallest in the middle - and that overhung it stops being the same question at all: 25 mm past the
bearing is 2.5 times the mid-span stiffness and 200 mm is 0.03 of it, 2874 rpm against 18066. The
shaft's own mass is carried in its own column rather than folded in, because Rayleigh's 17/35 is the
share for a load at mid-span and an overhung or off-centre rotor is a different deflection curve: it
takes 12% off the mid-span number and it is an approximation in every other row.

## The gyroscopics, which the lumped model leaves out

The Limits name two things the critical speed above leaves out: the mode shape, and the gyroscopics.
The second is one number and it is worth pricing, because a spinning disc resists being tilted and
that turns a single critical speed into two.

For a rigid disc on a spring the whirl equation is ``(k - m w^2)^2 = (w W I_p)^2``, with ``w`` the
whirl and ``W`` the spin, so ``m w^2 -+ w W I_p - k = 0``. At synchronism, ``w = W``, it collapses to
``W^2 (m -+ I_p) = k``: the forward critical is raised by the disc's polar inertia and the backward
one lowered by the same amount. Everything is in the ratio ``I_p / m``, which for a thin disc is
``R^2 / 2`` and nothing else - the disc's thickness does not enter, only how big it is for its mass.

```sh
python3 -c "from bearinglab import bearing as B; print(B.whirl_markdown(B.whirl_rows()))"
```

<!-- whirl:start -->
| rotor radius, mm | I_p, kg m2 | I_p / m, m2 | the critical without it, rpm | forward whirl, rpm | backward whirl, rpm | the split |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 20 | 4.0e-04 | 0.0002 | 18066 | 18068 | 18065 | 0.02% |
| 50 | 2.5e-03 | 0.0013 | 18066 | 18078 | 18055 | 0.13% |
| 100 | 1.0e-02 | 0.0050 | 18066 | 18112 | 18021 | 0.50% |
| 200 | 4.0e-02 | 0.0200 | 18066 | 18250 | 17888 | 2.00% |

The split is the whole answer. A 50 mm rotor moves the critical by 11 rpm up and 11 down -
0.13% of it - so the single critical speed the table above publishes is the number to use
and the gyroscopics are not what limits this model. At 200 mm the split is 2.0%, and
reaching 10% would take a rotor of about 436 mm at this mass. The forward critical is the
one a run-up passes through; the backward one is a whirl the rotor can be pushed into rather
than a synchronous speed, which is why a split this small is worth stating and not worth
modelling further.
<!-- whirl:end -->
```

The controls are in the arithmetic rather than the table: with ``I_p = 0`` both roots collapse to
``sqrt(k/m)``, which is the published critical speed exactly, and ``1/W_f^2 + 1/W_b^2 = 2 m / k``
holds for every row. The second is the one worth keeping, because it is what makes the split a
property of the inertia and not of a fit.


## A second mode, which one equivalent mass cannot have

The Limits end on the other half of the rotor-dynamic omission: one equivalent mass is not a mode
shape. This is the smallest thing that is one - a two-mode Rayleigh-Ritz on the shaft's own first and
third shapes, with the rotor at mid-span added to both masses and to their coupling, because
``sin(3 pi / 2) = -1`` and the two shapes see the rotor with opposite signs. The generalised problem
is 2x2 and symmetric, so the two frequencies are the roots of a quadratic and nothing is iterated.

```sh
python3 -c "from bearinglab import bearing as B; print(B.mode_markdown(B.mode_rows()))"
```

<!-- modes:start -->
| rotor mass | first mode | second mode | the bare shaft's first | second over first |
| ---: | ---: | ---: | ---: | ---: |
| 0.0 kg | 33852 rpm | 304667 rpm | 33852 rpm | 9.00 |
| 0.5 kg | 24755 rpm | 252153 rpm | 33852 rpm | 10.19 |
| 1.0 kg | 20437 rpm | 238957 rpm | 33852 rpm | 11.69 |
| 2.0 kg | 15970 rpm | 229480 rpm | 33852 rpm | 14.37 |
| 5.0 kg | 10843 rpm | 222337 rpm | 33852 rpm | 20.50 |

The first row is the control and it is exact: with no rotor at all the two modes are the
bare shaft's own, 33852 rpm and 304667 rpm, because two shapes do not couple through
nothing. The bare shaft's second mode, 304667 rpm, is not in the table - a mass at mid-span
sits on that mode's node and cannot excite it, so the second frequency here is the third
mode pulled down rather than the second. Adding mass lowers both and separates them: at 5.0
kg the first is 10843 rpm, 0.32 of the bare shaft's, and the two are 20.50 apart where the
single-mass model has only one. The row at 2 kg is the other check, and it is the
interesting one: its first mode is 15970 rpm against the 15964 rpm the 17/35 equivalent mass
gives in the table above, a -0.04% agreement between two different approximations of the
same omission - which is what makes the single-mass number trustworthy to that accuracy
rather than merely stated.
<!-- modes:end -->

The second mode is the third mode pulled down, not the second, and that is a result rather than a
choice: a mass at mid-span sits on the node of the shaft's even modes and cannot excite them. It is
also why the ratio the table prints is a ratio to the third mode, and why a rotor with a mid-span
bearing would need a different pair of shapes entirely.

## Limits

- **A model, not a machine.** No bearing was run and nothing was measured. The ratings are SKF's
  published `C` and `C0` for three sizes, and the ball counts and ball diameters are SKF's published
  geometry for those sizes.
- **The X and Y factors are the catalogue's, not derived.** `equivalent_load_n` is the arithmetic
  `P = X Fr + Y Fa`; which `X` and `Y` apply depends on the contact angle and on `Fa/Fr` against the
  bearing's own `e`. A combined load is in now (`deep_groove_factors`, `combined_load_n`, the section
  above): below `Fa/Fr = e` the thrust is ignored and above it `P = 0.56 Fr + Y Fa`, with `e` and `Y`
  from SKF's deep-groove table against `Fa/C0` - so a thrust equal to the radial load costs 87% of the
  life, and twice it costs 96% of it. The factor table is supplied and is the whole of that section's
  limit; what is still absent is any contact angle but the deep groove's, and a combined load on the
  preloaded pair below.
- **Zero clearance, and one ball's worth of contact.** The stiffness uses the Stribeck load sharing
  `Q_max = Fr / (Z J_r(0))` at zero clearance and takes the ring's deflection as that ball's contact
  approach. Clearance is in now (`stribeck_integral`, `clearance_table`, the section above): the sharing
  is an integral of the load over the loaded arc, and a bearing with clearance is 0.63 times as stiff at
  a load-distribution factor of 0.1 and 0.79 at 0.2, against 1.07 for a ring loaded all the way round -
  the zero-clearance row reproduces the catalogue's 0.2288 from the geometry, which is the control. A preloaded pair
  is in now (`preload_table`, the section above): at zero external load it is exactly twice as stiff as
  one bearing at the same preload, because both bearings deflect, and the second bearing lifts off at
  2*sqrt(2) times the preload - 1.97x one bearing at the preload's own load, 1.48x at twice it, exactly
  1.00x at lift-off and past it, where the pair is one bearing again. The combined load is in now (the
  section above), so what is still absent from the pair is a preload set by an axial displacement the
  housing does not hold rigid, and a pair carrying thrust as well as the preload.
- **The critical speed is a lumped mass on a spring.** One mass, two springs, so it is a first
  estimate and not a rotor-dynamic analysis. The shaft's own mass is in now
  (`shaft_stiffness_n_per_m`, `rayleigh_equivalent_mass_kg`, the section above), as Rayleigh's single
  equivalent mass - 17/35 of the shaft's, which is what the deflection curve integrates to: a 300 mm
  shaft at 25 mm takes 5% off the critical speed and 600 mm takes 10%. An overhung rotor is in now
  (`rotor_position_rows`, the section below): the rotor's position sets the stiffness as
  `3 E I L / (a^2 b^2)` between the bearings, so mid-span is the softest supported position and the
  published number is the lowest the supported arrangement can do - a rotor a fifth of the way along
  is 3.2 times as stiff a spring - and past the bearing it falls away fast, 25 mm of overhang at 2.5
  times the mid-span stiffness and 200 mm at 0.03 of it, 2874 rpm against 18066. What is still absent
  is the distribution itself, and a second mode is in now (`mode_rows`, the section below): a two-mode
  Rayleigh-Ritz on the first and third shapes puts the first mode at 15970 rpm on the 2 kg rotor,
  within 0.04% of the 17/35 equivalent-mass number above, and gives the second mode the single-mass
  model cannot have - 229480 rpm at that mass, 14.4 times the first, and 9.0 times it with no rotor at
  all. The gyroscopics are in now
  (`whirl_rows`, the section below): the disc's polar inertia splits the critical into a forward and a
  backward whirl, and on this shaft a 50 mm rotor moves it by 0.13% either way, so the published
  number stands and it would take a 436 mm rotor at this mass to reach a 10% split.
- **No lubrication, no temperature, and half a fit.** The DN limit is quoted as `bore x rpm` against the
  classes of lubrication it is usually compared with; the film thickness and the viscosity at
  temperature are not modelled. The fit is in now (`ring_reduction_factor`, `fit_rows`, the section
  above): the journal's tolerance zone against the bearing's own bore, through Lamé to the clearance
  the bearing is left with, and the tightest corner of an n6 journal takes more out of a CN bearing
  than a CN bearing has. The housing's half is in now
  (`housing_reduction_factor`, `housing_fit_rows`, the section above): the outer ring's share of an
  interference is a pure number in its wall and the housing's, bracketed by zero and the raceway
  radius over the outside radius - 0.893 on this bearing - and the 20 µm a housing fit might cost is
  15.4 to 17.8 µm of clearance depending on how thick the housing is, so the catalogue's 0.7 for an
  outer ring is a housing about 1.3 times the outside radius rather than a property of the bearing.
  What is still absent is the temperature difference between the rings, which is the third term in
  the same budget.

## Reproduce it

```sh
python3 bench.py                    # every table, the results files and the page
python3 bench.py --only stiffness   # one section: its rows, its results file, its README block
python3 bench.py --only page        # the page, from the committed results
python3 tests/test_bearinglab.py    # the checks
```

The workflow in `.github/workflows/ci.yml` runs the generator and the checks on every push: it deletes
`results/` and `docs/`, rebuilds them, requires the README and the page back byte for byte and each
results file back to a relative 1e-9, then runs the 88 checks. The badge above is that run.

A section writes its own block between the markers in this file, so a number here that the code can
no longer produce fails the tests rather than sitting there.

## Layout

```
bearinglab/bearing.py   the closed forms: Hertz, stiffness, life, static safety, DN, the shaft
bench.py                every table in this file, and the page
tests/test_bearinglab.py the checks, no pytest needed
docs/index.html         the page bench.py writes
```

## Licence

MIT, see [LICENSE](LICENSE).
