"""Builds CHE211F_Raw_Water_Pumping.ipynb from the cells below.

Run:  python build_barebones.py
Then: python -m nbconvert --to notebook --execute --inplace CHE211F_Raw_Water_Pumping.ipynb
"""
import nbformat as nbf

cells = []
def md(s): cells.append(nbf.v4.new_markdown_cell(s.strip()))
def code(s): cells.append(nbf.v4.new_code_cell(s.strip()))


md(r"""
# CHE211F Mini-Design: Raw Water Pumping Station, Devon AB
**Team 36**: Leo, Khue, Simon, Nayeon & Daniel

Calculation appendix for the raw water pipeline from the North Saskatchewan River to the Devon WTP clarifiers.

1. Inputs and assumptions
2. Pipe sizing and pipeline segmentation
3. Major and minor head losses
4. Pump curves, system curves and operating points
5. Costs and the recommended design
6. Cavitation check (NPSHA)
7. HGL and EGL for the recommended design
8. Summary

All inputs are in Section 1. Change a value there and run all cells again.
""")

# ---------------------------------------------------------------------------
md("## 1. Inputs and assumptions")
code(r"""
import math
import pandas as pd
import matplotlib.pyplot as plt

# ----- Water at 20 C -----
g = 9.81          # m/s^2
rho = 998.2       # kg/m^3
mu = 1.002e-3     # Pa.s
P_atm = 101300    # Pa (given)
P_v = 2339        # Pa, vapour pressure of water at 20 C

# ----- Pipe roughness in m (memo Q&A #10), constant over 20 years (Q&A #17) -----
eps_HDPE = 0.0015e-3
eps_CS = 0.045e-3

# ----- Flows in m^3/s -----
Q_avg = 0.050
Q_peak = 0.150
velocities = [0.5, 1.0, 2.0, 3.0, 5.0]    # candidate design velocities, m/s

# ----- Elevations in m -----
z_river = 630       # minimum river level, the design condition (memo Q&A #1)
z_pump = 632        # initial pump centreline (Q&A #24). Section 6 checks if it must be lowered.
z_clarifier = 658

# ----- Suction lines (3 lines, one per pump, HDPE) -----
L_suction = 5       # m
V_suction = 1.5     # m/s at 50 L/s per pump
K_entrance = 0.50
K_suction_other = 2*0.39 + 0.10     # 2 elbows + 1 gate valve

# ----- Table 1: horizontal distance x and elevation z of locations 0 to 13 -----
x = [0,   10,  13,  15,  19,  22,  26,  32,  35,  39,  42,  45,  55,  67]
z = [632, 637, 638, 639, 640, 641, 642, 643, 644, 645, 646, 650, 651, 658]

# Segment i goes from location i to location i+1 (13 segments).
# Materials (memo Q&A #16): suction lines HDPE, pumps to the WTP wall (locations 0-11) carbon steel,
# inside the WTP (locations 11-13) HDPE.
material = ["CS", "CS", "CS", "CS", "CS", "CS", "CS", "CS", "CS", "CS",
            "CS", "HDPE", "HDPE"]
# Segments 0-11 are the main line (full flow). Segments 11-13 are a clarifier branch (half the flow).
in_branch = [False, False, False, False, False, False, False, False, False, False,
             False, True, True]

# ----- Table 2: fittings along the discharge line -----
fitting_loc = [1,           2,      4,      6,      10,     11,    12,              13]
fitting_K   = [0.51 + 0.62, 2*0.39, 2*0.39, 2*0.39, 2*0.39, 0.51,  6*0.39 + 3*0.10, 6*0.39 + 2*0.10]
fitting_in_branch = [False, False,  False,  False,  False,  True,  True,            True]
# ASSUMPTION: the location 11 reducer uses the branch (downstream) velocity (Q&A #21 leaves this to us)
K_exit = 1.0        # clarifier is a large open tank (Q&A #5), so the exit velocity head is lost

# ----- Table 3: one pump -----
pump_Q = [0, 0.010, 0.020, 0.030, 0.040, 0.050, 0.060, 0.065, 0.070, 0.075]   # m^3/s
pump_H = [100, 98, 96, 85, 69, 52, 31, 20, 8, 0]                               # m
eta = 0.608         # used for both brake and electrical power (memo Q&A #47)
NPSHR = 8           # m
NPSH_margin = 0     # m, meeting NPSHR is enough (memo Q&A #37)
pump_step = 0.5     # m, ASSUMPTION: if the pump must be lowered, round down to the next 0.5 m

# ----- Costs -----
cost_HDPE = 250         # $/m per m^2 of diameter (cost per m = D^2 * 250)
cost_CS = 300
elec_price = 0.0288     # $/kWh
annual_volume = 805000  # m^3/yr
years = 20
""")

# ---------------------------------------------------------------------------
md(r"""
## 2. Pipe sizing and pipeline segmentation

Diameter from continuity: $D = \sqrt{4Q/(\pi V)}$. The main line is sized at 150 L/s, each clarifier branch at 75 L/s,
and each suction line at 50 L/s and 1.5 m/s.

Actual segment length: $L = \sqrt{\Delta x^2 + \Delta z^2}$.
""")
code(r"""
def diameter(Q, V):
    return math.sqrt(4 * Q / (math.pi * V))

def roughness(mat):
    if mat == "HDPE":
        return eps_HDPE
    else:
        return eps_CS

D_suction = diameter(Q_avg, V_suction)

# Main line and branch diameter for each design velocity
D_main = []
D_branch = []
for V in velocities:
    D_main.append(diameter(Q_peak, V))
    D_branch.append(diameter(Q_peak / 2, V))

# Actual length of each segment
L = []
for i in range(13):
    dx = x[i+1] - x[i]
    dz = z[i+1] - z[i]
    L.append(math.sqrt(dx**2 + dz**2))

print(f"Suction line diameter: {D_suction:.3f} m (3 lines, {L_suction} m each, HDPE)")

sizes = pd.DataFrame({
    "V (m/s)": velocities,
    "D_main (m)": D_main,
    "D_branch (m)": D_branch,
})
display(sizes.round(3))

segment_names = []
section_names = []
eps_mm = []
for i in range(13):
    segment_names.append(f"{i}-{i+1}")
    eps_mm.append(roughness(material[i]) * 1000)
    if in_branch[i]:
        section_names.append("branch (75 L/s at peak)")
    else:
        section_names.append("main (150 L/s at peak)")

segments = pd.DataFrame({
    "segment": segment_names,
    "dx (m)": [x[i+1] - x[i] for i in range(13)],
    "dz (m)": [z[i+1] - z[i] for i in range(13)],
    "L (m)": L,
    "material": material,
    "roughness (mm)": eps_mm,
    "section": section_names,
})
display(segments.round(4))

fittings = pd.DataFrame({
    "location": fitting_loc,
    "total K": fitting_K,
    "velocity used": ["branch" if b else "main" for b in fitting_in_branch],
})
display(fittings.round(2))
print(f"Suction line: K = {K_entrance} (entrance) + {K_suction_other:.2f} (2 elbows + gate valve). Exit K = {K_exit}")
""")

# ---------------------------------------------------------------------------
md(r"""
## 3. Major and minor head losses

- Major (friction) loss, Darcy–Weisbach: $h_f = f\,\dfrac{L}{D}\,\dfrac{V^2}{2g}$, with $f$ from the Colebrook equation
  (solved by repeating it until it settles), or $f = 64/Re$ if the flow is laminar.
- Minor (fitting) loss: $h_m = K\,\dfrac{V^2}{2g}$, using the velocity in that pipe.
- One flow path is counted: 1 suction line + main line + 1 clarifier branch + exit loss.
- System head: $H_{sys} = (z_{clarifier} - z_{river}) + h_{L,suction} + h_{L,discharge}$
""")
code(r"""
def friction_factor(Re, eps, D):
    if Re < 2300:
        return 64 / Re
    f = 0.02                 # first guess
    for k in range(30):      # repeat Colebrook until f stops changing
        f = 1 / (-2 * math.log10(eps / (3.7 * D) + 2.51 / (Re * math.sqrt(f))))**2
    return f

def friction_loss(Q, D, length, eps):
    V = Q / (math.pi * D**2 / 4)
    Re = rho * V * D / mu
    f = friction_factor(Re, eps, D)
    return f * (length / D) * V**2 / (2 * g)

def minor_loss(Q, D, K):
    V = Q / (math.pi * D**2 / 4)
    return K * V**2 / (2 * g)

def suction_loss(Q_per_pump):
    hf = friction_loss(Q_per_pump, D_suction, L_suction, eps_HDPE)
    hm = minor_loss(Q_per_pump, D_suction, K_entrance + K_suction_other)
    return hf + hm

def discharge_friction(Q, Dm, Db):
    total = 0
    for i in range(13):
        if in_branch[i]:
            total = total + friction_loss(Q / 2, Db, L[i], roughness(material[i]))
        else:
            total = total + friction_loss(Q, Dm, L[i], roughness(material[i]))
    return total

def discharge_minor(Q, Dm, Db):
    total = 0
    for k in range(len(fitting_loc)):
        if fitting_in_branch[k]:
            total = total + minor_loss(Q / 2, Db, fitting_K[k])
        else:
            total = total + minor_loss(Q, Dm, fitting_K[k])
    total = total + minor_loss(Q / 2, Db, K_exit)      # exit into the clarifier
    return total

H_static = z_clarifier - z_river

def system_head(Q, Dm, Db, n_pumps):
    return (H_static + suction_loss(Q / n_pumps)
            + discharge_friction(Q, Dm, Db) + discharge_minor(Q, Dm, Db))

# Losses at peak flow (150 L/s, 3 pumps) for each design
h_suction = []
h_major = []
h_minor = []
h_system = []
for j in range(5):
    hs = suction_loss(Q_peak / 3)
    hf = discharge_friction(Q_peak, D_main[j], D_branch[j])
    hm = discharge_minor(Q_peak, D_main[j], D_branch[j])
    h_suction.append(hs)
    h_major.append(hf)
    h_minor.append(hm)
    h_system.append(H_static + hs + hf + hm)

losses = pd.DataFrame({
    "V (m/s)": velocities,
    "suction loss (m)": h_suction,
    "discharge major loss (m)": h_major,
    "discharge minor loss (m)": h_minor,
    "static head (m)": H_static,
    "system head at 150 L/s (m)": h_system,
})
display(losses.round(3))
""")

# ---------------------------------------------------------------------------
md(r"""
## 4. Pump curves, system curves and operating points

Pumps in parallel: each pump carries $Q/n$ at the same head, so $H_n(Q) = H_1(Q/n)$. Head between the Table 3 points
is found by linear interpolation.

The operating point is where pump head = system head. It is found by bisection: start with a low and a high flow,
check the middle, keep the half where the curves cross, and repeat.

Brake power: $P = \rho g Q H / \eta$.
""")
code(r"""
def pump_head(Q, n_pumps):
    q = Q / n_pumps                       # flow through each pump
    if q >= pump_Q[-1]:
        return 0
    for k in range(len(pump_Q) - 1):
        if pump_Q[k] <= q <= pump_Q[k+1]:
            fraction = (q - pump_Q[k]) / (pump_Q[k+1] - pump_Q[k])
            return pump_H[k] + fraction * (pump_H[k+1] - pump_H[k])

def operating_point(Dm, Db, n_pumps):
    low = 0.001                           # pump head is above system head here
    high = n_pumps * pump_Q[-1]           # pump head is 0 here, below system head
    for k in range(60):
        mid = (low + high) / 2
        if pump_head(mid, n_pumps) > system_head(mid, Dm, Db, n_pumps):
            low = mid
        else:
            high = mid
    Q = (low + high) / 2
    return Q, pump_head(Q, n_pumps)

# Q_op[j][n-1] = operating flow of design j with n pumps running (same for H_op and P_op)
Q_op = []
H_op = []
P_op = []
table_V = []
table_n = []
for j in range(5):
    Q_list = []
    H_list = []
    P_list = []
    for n in [1, 2, 3]:
        Q, H = operating_point(D_main[j], D_branch[j], n)
        P = rho * g * Q * H / eta / 1000          # kW
        Q_list.append(Q)
        H_list.append(H)
        P_list.append(P)
        table_V.append(velocities[j])
        table_n.append(n)
    Q_op.append(Q_list)
    H_op.append(H_list)
    P_op.append(P_list)

all_Q = []
all_H = []
all_P = []
for j in range(5):
    for n in [1, 2, 3]:
        all_Q.append(Q_op[j][n-1] * 1000)
        all_H.append(H_op[j][n-1])
        all_P.append(P_op[j][n-1])

operating = pd.DataFrame({
    "V (m/s)": table_V,
    "pumps running": table_n,
    "Q (L/s)": all_Q,
    "Q per pump (L/s)": [all_Q[k] / table_n[k] for k in range(15)],
    "pump head (m)": all_H,
    "brake power (kW)": all_P,
    "meets 50 L/s": [q >= 50 for q in all_Q],
    "meets 150 L/s": [q >= 150 for q in all_Q],
})
display(operating.round(2))
""")
code(r"""
# Pump curves vs. system curves for all five designs (appendix figure)
plt.figure(figsize=(11, 6))

line_styles = ["-", "--", ":"]
for n in [1, 2, 3]:
    Q_curve = []
    H_curve = []
    for k in range(101):
        Q = n * 0.075 * k / 100
        Q_curve.append(Q * 1000)
        H_curve.append(pump_head(Q, n))
    plt.plot(Q_curve, H_curve, color="black", linestyle=line_styles[n-1], linewidth=2, label=f"{n} pump(s)")

colors = ["tab:purple", "tab:blue", "tab:green", "tab:orange", "tab:red"]
for j in range(5):
    Q_curve = []
    H_curve = []
    for k in range(1, 201):
        Q = 0.001 * k
        Q_curve.append(Q * 1000)
        H_curve.append(system_head(Q, D_main[j], D_branch[j], 3))
    plt.plot(Q_curve, H_curve, color=colors[j],
             label=f"System, V = {velocities[j]} m/s (D = {D_main[j]:.3f} m)")
    for n in [1, 2, 3]:
        plt.plot(Q_op[j][n-1] * 1000, H_op[j][n-1], "o", color=colors[j])

plt.axvline(50, color="grey", linewidth=0.8)
plt.axvline(150, color="grey", linewidth=0.8)
plt.text(51, 103, "avg 50 L/s", color="grey")
plt.text(151, 103, "peak 150 L/s", color="grey")
plt.xlabel("Total flow Q (L/s)")
plt.ylabel("Head (m)")
plt.title("Pump curves (1, 2, 3 in parallel) vs. system curves, all designs")
plt.xlim(0, 230)
plt.ylim(0, 110)
plt.grid(alpha=0.3)
plt.legend(fontsize=8, loc="upper left", bbox_to_anchor=(1.01, 1))
plt.tight_layout()
plt.savefig("pump_system_curves_all.png", dpi=200)
plt.show()
""")
md(r"""
*Note:* system curves are drawn with 3 pumps running. With fewer pumps the suction loss per line is a little higher;
the operating points (dots and table) use the right suction loss for each number of pumps.
""")

# ---------------------------------------------------------------------------
md(r"""
## 5. Costs and the recommended design

- **Pipe capital:** cost per m $= D^2 \times 250$ (HDPE) or $\times 300$ (CS), times the length. Includes the 3 suction
  lines, the main line and **both** clarifier branches.
- **Pump capital:** $\$1{,}000\sqrt{HP}$ per pump, where HP is the largest brake horsepower one pump needs in any
  operating configuration (normal or peak). All 3 installed pumps are priced (memo Q&A #45, #46).
- **Electricity:** run the fewest pumps that give at least 50 L/s. Hours per year $= 805{,}000\ \text{m}^3 / Q_{op}$.
  Energy = power × hours.
- **20-year total** = pipe capital + pump capital + 20 × annual electricity (no inflation or discounting).
- **Recommended design:** the lowest 20-year total among the designs that meet both 50 L/s and 150 L/s.
""")
code(r"""
def pipe_capital(Dm, Db):
    cost = 3 * cost_HDPE * D_suction**2 * L_suction          # 3 suction lines
    for i in range(13):
        if material[i] == "HDPE":
            rate = cost_HDPE
        else:
            rate = cost_CS
        if in_branch[i]:
            cost = cost + 2 * rate * Db**2 * L[i]           # 2 identical branches
        else:
            cost = cost + rate * Dm**2 * L[i]
    return cost

n_normal = []         # pumps running at normal (average) demand
pipe_cost = []
pump_cost = []
hours = []
energy = []
elec_cost = []
total_cost = []
feasible = []

for j in range(5):
    # Fewest pumps that give at least 50 L/s
    n_avg = 0
    for n in [1, 2, 3]:
        if Q_op[j][n-1] >= Q_avg:
            n_avg = n
            break
    meets_peak = Q_op[j][2] >= Q_peak
    ok = meets_peak and n_avg > 0

    pipe = pipe_capital(D_main[j], D_branch[j])
    # Largest power one pump needs: normal demand (n_avg pumps) or peak demand (3 pumps)
    kW_per_pump_peak = P_op[j][2] / 3
    if n_avg > 0:
        kW_per_pump_normal = P_op[j][n_avg-1] / n_avg
    else:
        kW_per_pump_normal = 0
    kW_per_pump = max(kW_per_pump_peak, kW_per_pump_normal)
    HP_per_pump = kW_per_pump * 1000 / 745.7
    pumps = 3 * 1000 * math.sqrt(HP_per_pump)

    if n_avg > 0:
        hrs = annual_volume / Q_op[j][n_avg-1] / 3600
        kwh = P_op[j][n_avg-1] * hrs
    else:
        hrs = float("nan")
        kwh = float("nan")
    elec = kwh * elec_price

    n_normal.append(n_avg)
    pipe_cost.append(pipe)
    pump_cost.append(pumps)
    hours.append(hrs)
    energy.append(kwh)
    elec_cost.append(elec)
    total_cost.append(pipe + pumps + years * elec)
    feasible.append(ok)

costs = pd.DataFrame({
    "V (m/s)": velocities,
    "pumps at normal demand": n_normal,
    "hours/yr": hours,
    "energy (kWh/yr)": energy,
    "pipe capital ($)": pipe_cost,
    "pump capital ($)": pump_cost,
    "electricity ($/yr)": elec_cost,
    "20-yr total ($)": total_cost,
    "meets both flows": feasible,
})
display(costs.round(2))

# Pick the cheapest feasible design
best = -1
for j in range(5):
    if feasible[j]:
        if best == -1 or total_cost[j] < total_cost[best]:
            best = j
print(f"Recommended design: V = {velocities[best]} m/s, D_main = {D_main[best]:.3f} m, "
      f"D_branch = {D_branch[best]:.3f} m, 20-yr total = ${total_cost[best]:,.0f}")
""")
code(r"""
# Design comparison table (same layout as the suggested table in the report requirements)
def yes_no(value):
    if value:
        return "Y"
    else:
        return "N"

rows = {
    "Main pipe diameter (m)":            [round(D_main[j], 3) for j in range(5)],
    "Clarifier branch diameter (m)":     [round(D_branch[j], 3) for j in range(5)],
    "Pumps operating, normal demand":    n_normal,
    "Actual normal operating flow (L/s)": [round(Q_op[j][n_normal[j]-1] * 1000, 1) for j in range(5)],
    "Pumps operating, peak demand":      [3, 3, 3, 3, 3],
    "Actual peak operating flow (L/s)":  [round(Q_op[j][2] * 1000, 1) for j in range(5)],
    "Pump head, normal demand (m)":      [round(H_op[j][n_normal[j]-1], 1) for j in range(5)],
    "Pump head, peak demand (m)":        [round(H_op[j][2], 1) for j in range(5)],
    "Total pumping power, normal (kW)":  [round(P_op[j][n_normal[j]-1], 1) for j in range(5)],
    "Total pumping power, peak (kW)":    [round(P_op[j][2], 1) for j in range(5)],
    "Pipe capital cost ($)":             [round(pipe_cost[j]) for j in range(5)],
    "Pump capital cost ($)":             [round(pump_cost[j]) for j in range(5)],
    "Annual electricity cost ($/yr)":    [round(elec_cost[j]) for j in range(5)],
    "Total 20-year cost ($)":            [round(total_cost[j]) for j in range(5)],
    "Meets flow requirements? (Y/N)":    [yes_no(feasible[j]) for j in range(5)],
}
column_names = []
for V in velocities:
    column_names.append(f"{V} m/s")

comparison = pd.DataFrame.from_dict(rows, orient="index", columns=column_names)
display(comparison)
""")
code(r"""
# 20-year cost breakdown
labels = []
for j in range(5):
    labels.append(f"{velocities[j]} m/s\nD={D_main[j]:.3f} m")
electricity_20yr = []
bottom_of_elec = []
for j in range(5):
    electricity_20yr.append(years * elec_cost[j])
    bottom_of_elec.append(pipe_cost[j] + pump_cost[j])

plt.figure(figsize=(8, 5))
plt.bar(labels, pipe_cost, label="Pipe capital")
plt.bar(labels, pump_cost, bottom=pipe_cost, label="Pump capital")
plt.bar(labels, electricity_20yr, bottom=bottom_of_elec, label=f"Electricity ({years} yr)")
plt.ylabel("Cost ($)")
plt.title("20-year cost of each design")
plt.ylim(0, 1.25 * max(total_cost))
plt.legend(loc="upper center", ncol=3)
plt.grid(axis="y", alpha=0.3)
plt.tight_layout()
plt.savefig("cost_comparison.png", dpi=200)
plt.show()
""")
code(r"""
# Pump curves vs. system curve for the recommended design only (main report figure)
plt.figure(figsize=(11, 6))
for n in [1, 2, 3]:
    Q_curve = []
    H_curve = []
    for k in range(101):
        Q = n * 0.075 * k / 100
        Q_curve.append(Q * 1000)
        H_curve.append(pump_head(Q, n))
    plt.plot(Q_curve, H_curve, color="black", linestyle=line_styles[n-1], linewidth=2, label=f"{n} pump(s)")

Q_curve = []
H_curve = []
for k in range(1, 201):
    Q = 0.001 * k
    Q_curve.append(Q * 1000)
    H_curve.append(system_head(Q, D_main[best], D_branch[best], 3))
plt.plot(Q_curve, H_curve, color="tab:blue", linewidth=2,
         label=f"System curve, V = {velocities[best]} m/s (D = {D_main[best]:.3f} m)")

n = n_normal[best]
plt.plot(Q_op[best][n-1] * 1000, H_op[best][n-1], "o", color="tab:green", markersize=9,
         label=f"Normal: {n} pump, {Q_op[best][n-1]*1000:.1f} L/s at {H_op[best][n-1]:.1f} m")
plt.plot(Q_op[best][2] * 1000, H_op[best][2], "s", color="tab:red", markersize=9,
         label=f"Peak: 3 pumps, {Q_op[best][2]*1000:.1f} L/s at {H_op[best][2]:.1f} m")

plt.axvline(50, color="grey", linewidth=0.8)
plt.axvline(150, color="grey", linewidth=0.8)
plt.text(51, 103, "avg 50 L/s", color="grey")
plt.text(151, 103, "peak 150 L/s", color="grey")
plt.xlabel("Total flow Q (L/s)")
plt.ylabel("Head (m)")
plt.title(f"Pump and system curves, recommended design (V = {velocities[best]} m/s)")
plt.xlim(0, 230)
plt.ylim(0, 110)
plt.grid(alpha=0.3)
plt.legend(fontsize=9, loc="upper left", bbox_to_anchor=(1.01, 1))
plt.tight_layout()
plt.savefig("pump_system_curves.png", dpi=200)
plt.show()
""")

# ---------------------------------------------------------------------------
md(r"""
## 6. Cavitation check (NPSHA)

$$NPSHA = \frac{P_{atm} - P_v}{\rho g} - (z_{pump} - z_{river}) - h_{L,suction}$$

Evaluated at peak flow (3 pumps) for the recommended design (memo Q&A #36). If NPSHA is below NPSHR, the highest
allowed pump centreline is

$$z_{pump,max} = z_{river} + \frac{P_{atm}-P_v}{\rho g} - h_{L,suction} - NPSHR$$

and the final elevation is rounded down to the next 0.5 m.
*(ASSUMPTION: lowering the pump only changes NPSHA. The river-to-clarifier static head and the 5 m suction lines
stay the same, so the system curve does not change.)*
""")
code(r"""
Q_per_pump = Q_op[best][2] / 3
h_atm = (P_atm - P_v) / (rho * g)
h_suct = suction_loss(Q_per_pump)
NPSHA = h_atm - (z_pump - z_river) - h_suct

print(f"Flow per pump at peak:  {Q_per_pump*1000:.1f} L/s")
print(f"(P_atm - P_v)/(rho g):  {h_atm:.2f} m")
print(f"Suction lift:           {z_pump - z_river:.2f} m")
print(f"Suction losses:         {h_suct:.3f} m")
print(f"NPSHA:                  {NPSHA:.2f} m  vs  NPSHR = {NPSHR} m")

if NPSHA >= NPSHR + NPSH_margin:
    z_pump_final = z_pump
    print("OK: NPSHA meets NPSHR, the pumps can stay at 632 m.")
else:
    z_pump_max = z_river + h_atm - h_suct - (NPSHR + NPSH_margin)
    z_pump_final = math.floor(z_pump_max / pump_step) * pump_step
    NPSHA_final = h_atm - (z_pump_final - z_river) - h_suct
    print(f"Cavitation risk: NPSHA < NPSHR.")
    print(f"Highest allowed pump centreline: {z_pump_max:.2f} m")
    print(f"Recommended pump centreline:     {z_pump_final:.2f} m ({z_pump - z_pump_final:.2f} m lower)")
    print(f"NPSHA at the new elevation:      {NPSHA_final:.2f} m  vs  NPSHR = {NPSHR} m")
""")

# ---------------------------------------------------------------------------
md(r"""
## 7. HGL and EGL for the recommended design at peak flow

Drawn at the actual peak operating point with the pumps at their final elevation from Section 6 (memo Q&A #38, #40).
Start at the river surface (EGL = HGL = 630 m). Walk along the path, subtracting each friction and fitting loss and
adding the pump head at the pump. $HGL = EGL - V^2/2g$, and the pressure head is $p/\rho g = HGL - z$.
Fitting losses show as vertical drops. The suction line is drawn at negative distance.
""")
code(r"""
Q = Q_op[best][2]
H_pump = H_op[best][2]
Dm = D_main[best]
Db = D_branch[best]
q_s = Q / 3                         # flow in one suction line

def velocity_head(Q, D):
    V = Q / (math.pi * D**2 / 4)
    return V**2 / (2 * g)

point_name = []
dist = []
EGL = []
HGL = []
elev = []

def add_point(name, d, E, v_head, zz):
    point_name.append(name)
    dist.append(d)
    EGL.append(E)
    HGL.append(E - v_head)
    elev.append(zz)

E = z_river
add_point("River surface", -L_suction, E, 0, z_river)

E = E - minor_loss(q_s, D_suction, K_entrance)
add_point("After suction entrance", -L_suction, E, velocity_head(q_s, D_suction), z_river)

E = E - friction_loss(q_s, D_suction, L_suction, eps_HDPE) - minor_loss(q_s, D_suction, K_suction_other)
add_point("Pump inlet", 0, E, velocity_head(q_s, D_suction), z_pump_final)

E = E + H_pump
add_point("Pump outlet", 0, E, velocity_head(Q, Dm), z_pump_final)
add_point("Location 0 (pump discharge)", 0, E, velocity_head(Q, Dm), z[0])

for i in range(13):
    if in_branch[i]:
        q = Q / 2
        D = Db
    else:
        q = Q
        D = Dm
    E = E - friction_loss(q, D, L[i], roughness(material[i]))
    add_point(f"Location {i+1}", x[i+1], E, velocity_head(q, D), z[i+1])

    if (i + 1) in fitting_loc:
        k = fitting_loc.index(i + 1)
        if fitting_in_branch[k]:
            E = E - minor_loss(Q / 2, Db, fitting_K[k])
        else:
            E = E - minor_loss(Q, Dm, fitting_K[k])
        # after the fitting the water is in the next pipe (branch from location 11 on)
        if i + 1 >= 11:
            v_head_after = velocity_head(Q / 2, Db)
        else:
            v_head_after = velocity_head(Q, Dm)
        add_point(f"After fittings at {i+1}", x[i+1], E, v_head_after, z[i+1])

E = E - minor_loss(Q / 2, Db, K_exit)
add_point("Clarifier (after exit loss)", x[13], E, 0, z_clarifier)

print(f"Pump head added: {H_pump:.2f} m at Q = {Q*1000:.1f} L/s")
print(f"EGL after the exit loss: {E:.3f} m (should equal the clarifier level, {z_clarifier} m)")

pressure_head = []
for k in range(len(HGL)):
    pressure_head.append(HGL[k] - elev[k])

grade_lines = pd.DataFrame({
    "point": point_name,
    "distance (m)": dist,
    "pipe elevation (m)": elev,
    "EGL (m)": EGL,
    "HGL (m)": HGL,
    "pressure head (m)": pressure_head,
})
display(grade_lines.round(3))

# Pressure check along the discharge line (memo Q&A #41): HGL should stay above the pipe
lowest = 0
for k in range(len(point_name)):
    if dist[k] >= 0 and point_name[k] != "Pump inlet":
        if lowest == 0 or pressure_head[k] < pressure_head[lowest]:
            lowest = k
print(f"Lowest pressure head on the discharge side: {round(pressure_head[lowest], 2) + 0.0:.2f} m "
      f"at {point_name[lowest]} (atmospheric at the open outlet)")
""")
code(r"""
plt.figure(figsize=(10, 5.5))
plt.plot(dist, EGL, "r-", linewidth=2, label="EGL")
plt.plot(dist, HGL, "b--", linewidth=2, label="HGL")
plt.plot(dist, elev, "k-", linewidth=1.5, label="Pipe elevation")
plt.axhline(z_river, color="c", linewidth=0.8)
plt.text(-L_suction, z_river - 2, "River 630 m", color="c")
plt.annotate("Pump adds head", xy=(0, z_pump + 0.6 * H_pump), xytext=(8, z_pump + 0.85 * H_pump),
             arrowprops={"arrowstyle": "->"})
plt.xlabel("Horizontal distance from pump station (m)")
plt.ylabel("Elevation / head (m)")
plt.title(f"HGL and EGL at peak flow, V = {velocities[best]} m/s design (3 pumps, pump at {z_pump_final} m)")
plt.grid(alpha=0.3)
plt.legend()
plt.tight_layout()
plt.savefig("hgl_egl.png", dpi=200)
plt.show()
""")

# ---------------------------------------------------------------------------
md("## 8. Summary")
code(r"""
n = n_normal[best]
print(f"Recommended design velocity: {velocities[best]} m/s")
print(f"  Main line D:        {D_main[best]:.3f} m")
print(f"  Clarifier branch D: {D_branch[best]:.3f} m")
print(f"  Suction line D:     {D_suction:.3f} m")
print(f"  Normal demand:      {n} pump, {Q_op[best][n-1]*1000:.1f} L/s at {H_op[best][n-1]:.1f} m")
print(f"  Peak demand:        3 pumps, {Q_op[best][2]*1000:.1f} L/s at {H_op[best][2]:.1f} m")
print(f"  20-year total:      ${total_cost[best]:,.0f}")
print(f"  NPSHA at peak:      {NPSHA:.2f} m at 632 m (NPSHR = {NPSHR} m)")
print(f"  Pump centreline:    {z_pump_final:.2f} m")
""")

nb = nbf.v4.new_notebook()
nb["cells"] = cells
nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nbf.write(nb, "CHE211F_Raw_Water_Pumping.ipynb")
print("written")
