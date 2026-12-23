"""Illustrative business case. Every input is an ASSUMPTION; edit and re-run."""
import json
from pathlib import Path

A = dict(complaints_per_circle=60000, triage_hours_week=8, staff_cost_hour=300,
         repeats_avoided=2500, cost_per_repeat=200, late_share=0.08, late_reduction=0.10,
         compensation=100, compensation_paid_share=0.5,
         pilot_cost=100000, licence=250000, integration=150000, client_staff=25000,
         circles=[1, 2, 3], ramp=[0.5, 0.8, 1.0],
         hosting_per_circle=60000, vendor_support=[300000, 400000, 500000])


def full_benefit(a):
    b1 = a["triage_hours_week"] * 52 * a["staff_cost_hour"]
    b2 = a["repeats_avoided"] * a["cost_per_repeat"]
    b3 = a["complaints_per_circle"] * a["late_share"] * a["late_reduction"] * a["compensation"] * a["compensation_paid_share"]
    return b1, b2, b3


def irr(flows):
    f = lambda r: sum(c / (1 + r) ** i for i, c in enumerate(flows))
    lo, hi = -0.99, 20.0
    if f(lo) * f(hi) > 0:
        return None
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(lo) * f(mid) > 0 else (lo, mid)
    return mid


def payback(flows):
    """Years after year 0 until cumulative net cash stays non-negative (linear within a year)."""
    cum = 0
    for i, c in enumerate(flows):
        if cum < 0 <= cum + c and all(x >= 0 for x in flows[i:]):
            return i - 1 + (-cum) / c
        cum += c
    return None


def case(scale=1.0, a=A):
    per = sum(full_benefit(a)) * scale
    benefit, cost = [0], [a["pilot_cost"]]
    prev = 0
    for y, n in enumerate(a["circles"]):
        benefit.append(per * sum(a["ramp"][: n][::-1]))
        cost.append(a["licence"] * n + a["integration"] * (n - prev) + a["client_staff"] * n)
        prev = n
    net = [b - c for b, c in zip(benefit, cost)]
    return dict(benefit=benefit, cost=cost, net=net, roi=(sum(benefit) - sum(cost)) / sum(cost),
                irr=irr(net), payback_years=payback(net))


def vendor(a=A):
    rev, cost, prev = [0], [a["pilot_cost"]], 0
    for y, n in enumerate(a["circles"]):
        rev.append(a["licence"] * n + a["integration"] * (n - prev))
        cost.append(a["hosting_per_circle"] * n + a["vendor_support"][y])
        prev = n
    return dict(revenue=rev, cost=cost, net=[r - c for r, c in zip(rev, cost)])


b1, b2, b3 = full_benefit(A)
out = dict(assumptions=A, drivers=dict(triage=b1, repeats=b2, compensation=b3),
           base=case(1.0), low=case(0.5), high=case(1.5), vendor=vendor())
# Share of assumed benefits needed for the three-year total to break even.
out["breakeven_share"] = sum(out["base"]["cost"]) / sum(out["base"]["benefit"])
Path("reports").mkdir(exist_ok=True)
Path("reports/business.json").write_text(json.dumps(out, indent=2))
if __name__ == "__main__":
    print(json.dumps({k: v for k, v in out.items() if k != "assumptions"}, indent=1))
