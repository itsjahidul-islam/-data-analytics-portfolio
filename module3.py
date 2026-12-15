"""CodeWithJahid - Data Analyst Module 3: Statistics for Analysts
Cells run in order (they share variables). Needs: pandas numpy scipy"""

# ===== c31 =====
import numpy as np
import pandas as pd

rng = np.random.default_rng(3)                       # fixed seed: same data for everyone
n = 500
orders = pd.DataFrame({
    "order_id": np.arange(1, n + 1),
    "channel": rng.choice(["walk-in", "WhatsApp"], n, p=[0.7, 0.3]),
    "area":    rng.choice(["Town", "Market", "Village"], n, p=[0.5, 0.3, 0.2]),
    "payment": rng.choice(["cash", "credit", "bKash"], n, p=[0.5, 0.3, 0.2]),
    "items":   rng.poisson(4, n) + 1,
})
price_per_item = rng.lognormal(mean=4.5, sigma=0.45, size=n)         # skewed, like real prices
boost = np.where(orders["channel"] == "WhatsApp", 1.2, 1.0)          # WhatsApp baskets are bigger
orders["order_value"] = (orders["items"] * price_per_item * boost).round(-1)

orders.loc[[10, 77, 230, 301, 402, 455, 470, 498], "order_value"] = np.nan   # missing values
orders.loc[120, "order_value"] = 52000                                      # typo: 520 typed as 52000

def summarize(s):
    q1, q3 = s.quantile(0.25), s.quantile(0.75)
    return pd.Series({"count": s.count(), "mean": s.mean(), "median": s.median(),
                      "std": s.std(), "min": s.min(), "q1": q1, "q3": q3, "max": s.max(),
                      "IQR": q3 - q1, "skew": s.skew()}).round(1)

vals = orders["order_value"]
fence = vals.quantile(0.75) + 1.5 * (vals.quantile(0.75) - vals.quantile(0.25))
clean_vals = vals[vals < 10000]                                      # drop the typo after checking it
print(pd.DataFrame({"with typo": summarize(vals), "typo removed": summarize(clean_vals)}))
print()
print("Upper outlier fence (Q3 + 1.5 x IQR):", round(fence))
print("Orders above the fence:", int((vals > fence).sum()),
      "| of which above 10,000:", int((vals > 10000).sum()))

# ===== c32 =====
from scipy import stats

x = clean_vals.dropna()                                    # order values without the typo
logx = np.log(x)

print(f"Skewness of order value     : {x.skew():.2f}   (0 = symmetric; > 1 = strongly right-skewed)")
print(f"Skewness of log(order value): {logx.skew():.2f}")

z = (logx - logx.mean()) / logx.std()
print("\nShare of log-values within k standard deviations (normal curve says 68 / 95 / 99.7):")
for k in (1, 2, 3):
    print(f"  within {k} sd: {(z.abs() < k).mean() * 100:5.1f}%   normal: "
          f"{(stats.norm.cdf(k) - stats.norm.cdf(-k)) * 100:5.1f}%")

# Binomial: each customer pays on credit with probability 0.3. Out of 10 customers, P(5 or more)?
print("\nP(at least 5 of 10 customers use credit):", round(stats.binom.sf(4, 10, 0.3), 3))
# Poisson: about 6 orders arrive per hour. P(10 or more in one hour)?
print("P(10 or more orders in an hour)          :", round(stats.poisson.sf(9, 6), 3))

# ===== c33 =====
d = orders.dropna(subset=["order_value"])
d = d[d["order_value"] < 10000]
r, p = stats.pearsonr(d["items"], d["order_value"])
rho, p2 = stats.spearmanr(d["items"], d["order_value"])
print(f"items vs order value  Pearson r = {r:.2f}   Spearman rho = {rho:.2f}")

# A confounder: temperature drives BOTH cold-drink sales and fan sales (52 weeks, simulated)
rng2 = np.random.default_rng(11)
weeks = 52
temp = 27 + 6 * np.sin(np.linspace(0, 2 * np.pi, weeks)) + rng2.normal(0, 1.2, weeks)
cold_drinks = 40 + 6 * temp + rng2.normal(0, 12, weeks)
fans = 5 + 1.2 * temp + rng2.normal(0, 3, weeks)

print(f"\ncold drinks vs fans            r = {np.corrcoef(cold_drinks, fans)[0, 1]:.2f}")

def residuals(y, t):                                       # what is left of y after removing temperature
    slope, intercept = np.polyfit(t, y, 1)
    return y - (slope * t + intercept)

r_partial = np.corrcoef(residuals(cold_drinks, temp), residuals(fans, temp))[0, 1]
print(f"same, holding temperature fixed r = {r_partial:.2f}")

# ===== c34 =====
rng3 = np.random.default_rng(8)
N = 20000
channel = rng3.choice(["walk-in", "WhatsApp"], N, p=[0.7, 0.3])
spend = rng3.lognormal(mean=6.0, sigma=0.8, size=N) * np.where(channel == "WhatsApp", 1.5, 1.0)
population = pd.DataFrame({"channel": channel, "spend": spend})
mu, sigma = population["spend"].mean(), population["spend"].std(ddof=0)
print(f"Population: mean = {mu:.0f}, sd = {sigma:.0f}, skew = {population['spend'].skew():.2f}")

print("\nMean of 2,000 sample means, and spread of those means (standard error):")
for size in (5, 30, 200):
    means = np.array([population["spend"].sample(size, random_state=i).mean() for i in range(2000)])
    print(f"  n = {size:>3}: mean of means = {means.mean():6.0f} | SE observed = {means.std():5.1f}"
          f" | sigma/sqrt(n) = {sigma / np.sqrt(size):5.1f}"
          f" | skew of means = {pd.Series(means).skew():.2f}")

random_sample = population["spend"].sample(300, random_state=1).mean()
wa_users = population[population["channel"] == "WhatsApp"]["spend"]
whatsapp_only = wa_users.sample(300, random_state=1).mean()
print(f"\nTrue mean                      : {mu:.0f}")
print(f"Random sample of 300           : {random_sample:.0f}")
print(f"'Survey' of WhatsApp users     : {whatsapp_only:.0f}   <- biased: one kind of customer")

# ===== c35 =====
sample = clean_vals.dropna().sample(40, random_state=5)
m, se = sample.mean(), sample.std() / np.sqrt(len(sample))
lo, hi = stats.t.interval(0.95, df=len(sample) - 1, loc=m, scale=se)
print(f"Mean order value (n=40): {m:.0f}  95% CI [{lo:.0f}, {hi:.0f}]")

k, total = int((orders["payment"] == "credit").sum()), len(orders)
ci = stats.binomtest(k, total).proportion_ci(confidence_level=0.95, method="wilson")
print(f"Credit share: {k}/{total} = {k / total:.1%}  95% CI [{ci.low:.1%}, {ci.high:.1%}]")

rng4 = np.random.default_rng(2)
boot = [np.median(rng4.choice(sample.values, len(sample), replace=True)) for _ in range(5000)]
print(f"Median order value: {sample.median():.0f}  bootstrap 95% CI "
      f"[{np.percentile(boot, 2.5):.0f}, {np.percentile(boot, 97.5):.0f}]")

hits = 0
for i in range(1000):                                      # does the 95% interval really capture mu?
    s = population["spend"].sample(30, random_state=100 + i)
    a, b = stats.t.interval(0.95, df=29, loc=s.mean(), scale=s.std() / np.sqrt(30))
    hits += (a <= mu <= b)
print(f"\nCoverage check: {hits / 10:.1f}% of 1,000 intervals contained the true mean (target 95%)")

# ===== c36 =====
w = d.loc[d["channel"] == "WhatsApp", "order_value"]
f = d.loc[d["channel"] == "walk-in", "order_value"]
print(f"WhatsApp: n={len(w)}, mean={w.mean():.0f}, median={w.median():.0f}")
print(f"Walk-in : n={len(f)}, mean={f.mean():.0f}, median={f.median():.0f}")

t, p_t = stats.ttest_ind(w, f, equal_var=False)            # Welch: does not assume equal spread
u, p_u = stats.mannwhitneyu(w, f, alternative="two-sided") # rank-based, robust to skew
pooled = np.sqrt((w.var() + f.var()) / 2)
print(f"\nWelch t-test       : t = {t:.2f}, p = {p_t:.4f}")
print(f"Mann-Whitney U test: p = {p_u:.4f}")
print(f"Effect size (Cohen's d) = {(w.mean() - f.mean()) / pooled:.2f}"
      "  (0.2 small, 0.5 medium, 0.8 large)")

table = pd.crosstab(d["payment"], d["area"])
chi2, p_c, dof, _ = stats.chi2_contingency(table)
print("\nPayment type by area:")
print(table)
print(f"Chi-square test of independence: chi2 = {chi2:.2f}, dof = {dof}, p = {p_c:.3f}")

# ===== c37 =====
def sample_size_per_group(p1, p2, alpha=0.05, power=0.80):
    z_a = stats.norm.ppf(1 - alpha / 2)                    # 1.96 for a 5% two-sided test
    z_b = stats.norm.ppf(power)                            # 0.84 for 80% power
    p_bar = (p1 + p2) / 2
    top = (z_a * np.sqrt(2 * p_bar * (1 - p_bar)) + z_b * np.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2
    return int(np.ceil(top / (p2 - p1) ** 2))

print("Customers needed PER GROUP (alpha = 5%, power = 80%):")
for p1, p2 in [(0.10, 0.12), (0.10, 0.11), (0.10, 0.15)]:
    print(f"  baseline {p1:.0%} -> {p2:.0%}: {sample_size_per_group(p1, p2):,}")

# A/A test: both groups identical (10% conversion), so ANY "win" is a false alarm.
rng5 = np.random.default_rng(4)
sims, looks, batch, p0 = 4000, 5, 200, 0.10
a = rng5.binomial(batch, p0, size=(sims, looks)).cumsum(axis=1)       # conversions so far, group A
b = rng5.binomial(batch, p0, size=(sims, looks)).cumsum(axis=1)       # conversions so far, group B
n_each = batch * np.arange(1, looks + 1)
pool = (a + b) / (2 * n_each)
with np.errstate(divide="ignore", invalid="ignore"):
    z = (b / n_each - a / n_each) / np.sqrt(2 * pool * (1 - pool) / n_each)
pvals = 2 * (1 - stats.norm.cdf(np.abs(z)))
print("\nFalse-positive rate in 4,000 A/A tests:")
print(f"  one look, at the planned end      : {(pvals[:, -1] < 0.05).mean():.1%}")
print(f"  five looks, stop at first p < .05 : {(pvals < 0.05).any(axis=1).mean():.1%}")

# ===== c38 =====
simpson = pd.DataFrame({
    "offer":    ["A", "A", "B", "B"],
    "segment":  ["Regular", "Wholesale", "Regular", "Wholesale"],
    "targeted": [87, 263, 270, 80],
    "bought":   [81, 192, 234, 55],
})
simpson["rate_%"] = (simpson["bought"] / simpson["targeted"] * 100).round(1)
overall = simpson.groupby("offer")[["targeted", "bought"]].sum()
overall["rate_%"] = (overall["bought"] / overall["targeted"] * 100).round(1)
print(simpson.to_string(index=False))
print("\nOverall:")
print(overall)

# p-hacking: 20 metrics where NOTHING is really different between two groups of 100
rng6 = np.random.default_rng(6)
p_all = [stats.ttest_ind(rng6.normal(size=100), rng6.normal(size=100)).pvalue for _ in range(20)]
hits = sum(p < 0.05 for p in p_all)
print(f"\n20 tests of pure noise: {hits} have p < 0.05 (smallest p = {min(p_all):.3f})")
bonf = 0.05 / 20
print(f"With a Bonferroni threshold (0.05 / 20 = {bonf:.4f}): {sum(p < bonf for p in p_all)} survive")

# base-rate trap: 1% of orders are fraudulent; the check catches 90% and wrongly flags 5% of honest ones
prevalence, sensitivity, false_pos = 0.01, 0.90, 0.05
flagged_true = prevalence * sensitivity
flagged_false = (1 - prevalence) * false_pos
ppv = flagged_true / (flagged_true + flagged_false)
print(f"\nOf all flagged orders, only {ppv:.1%} are really fraud")

# ===== case =====
rng7 = np.random.default_rng(21)
m = 2400
ab = pd.DataFrame({"customer_id": np.arange(5001, 5001 + m),
                   "group": rng7.choice(["control", "treatment"], m)})    # random assignment
ab["purchased"] = (rng7.random(m) < np.where(ab["group"] == "treatment", 0.125, 0.10)).astype(int)
ab.loc[[5, 50, 500], "group"] = ["Control", "TREATMENT ", " control"]      # messy labels
ab = pd.concat([ab, ab.iloc[[10, 10, 99]]], ignore_index=True)             # duplicate rows

# 1. clean
ab["group"] = ab["group"].str.strip().str.lower()
ab = ab.drop_duplicates(subset="customer_id")
print("Customers after cleaning:", len(ab), "\n")

# 2. results by group
g = ab.groupby("group")["purchased"].agg(customers="count", buyers="sum")
g["rate_%"] = (g["buyers"] / g["customers"] * 100).round(2)
print(g)

# 3. difference, 95% CI, and two-proportion z-test
c, t_ = g.loc["control"], g.loc["treatment"]
p_c, p_t = c["buyers"] / c["customers"], t_["buyers"] / t_["customers"]
diff = p_t - p_c
se = np.sqrt(p_c * (1 - p_c) / c["customers"] + p_t * (1 - p_t) / t_["customers"])
pool = (c["buyers"] + t_["buyers"]) / (c["customers"] + t_["customers"])
z = diff / np.sqrt(pool * (1 - pool) * (1 / c["customers"] + 1 / t_["customers"]))
p_value = 2 * (1 - stats.norm.cdf(abs(z)))
print(f"\nDifference: {diff * 100:.2f} percentage points  (95% CI {(diff - 1.96 * se) * 100:.2f} "
      f"to {(diff + 1.96 * se) * 100:.2f})")
print(f"Relative lift: {diff / p_c:.1%} | z = {z:.2f} | p-value = {p_value:.4f}")

print(f"Planned effect (10% -> 12.5%) needs {sample_size_per_group(0.10, 0.125):,} per group; "
      f"we had about {len(ab) // 2:,}.")

# 4. is it worth the money? (assumptions: 85 BDT profit per order, 10 BDT cashback, 0.40 BDT per SMS)
profit_per_order, cashback, sms_cost = 85, 10, 0.40
gain = diff * profit_per_order                             # extra profit per messaged customer
cost = sms_cost + cashback * p_t                           # cashback is paid to ALL treated buyers
print(f"\nExtra profit per messaged customer: {gain:.2f} BDT | cost: {cost:.2f} BDT"
      f" | net: {gain - cost:+.2f} BDT")

# bootstrap the net value per customer to see how uncertain it is
rng8 = np.random.default_rng(9)
tv = ab.loc[ab["group"] == "treatment", "purchased"].values
cv = ab.loc[ab["group"] == "control", "purchased"].values
nets = []
for _ in range(4000):
    bt, bc = rng8.choice(tv, len(tv)).mean(), rng8.choice(cv, len(cv)).mean()
    nets.append((bt - bc) * profit_per_order - sms_cost - cashback * bt)
print(f"Net per customer, bootstrap 95% interval: [{np.percentile(nets, 2.5):+.2f}, "
      f"{np.percentile(nets, 97.5):+.2f}] BDT | chance net > 0: {(np.array(nets) > 0).mean():.0%}")

# ===== pdata =====
rng9 = np.random.default_rng(12)
rows = []
for courier, p_long in (("Courier A", 0.7), ("Courier B", 0.3)):
    for i in range(150):
        far = rng9.random() < p_long
        km = rng9.uniform(6, 15) if far else rng9.uniform(1, 5)
        skill = 6 if courier == "Courier A" else 0                 # A is 6 minutes faster per trip
        minutes = 15 + 4 * km + rng9.normal(0, 6) - skill
        rows.append([courier, round(km, 1), round(minutes)])
deliveries = pd.DataFrame(rows, columns=["courier", "distance_km", "minutes"])
deliveries.insert(0, "delivery_id", np.arange(1, len(deliveries) + 1))

deliveries.loc[[4, 120], "courier"] = ["courier a ", "COURIER B"]          # inconsistent labels
deliveries.loc[[9, 33, 201], "minutes"] = np.nan                           # missing times
deliveries.loc[[15, 250], "minutes"] = -1                                  # impossible values
deliveries.loc[77, "minutes"] = 1440                                       # 24 hours: default value?
deliveries = pd.concat([deliveries, deliveries.iloc[[8, 8, 160]]], ignore_index=True)  # duplicates
print(deliveries.shape)
print(deliveries.head(4).to_string(index=False))

# ===== psol =====
def fmt_p(p):
    return "<0.0001" if p < 0.0001 else f"{p:.4f}"

# 1. clean: labels, duplicates, impossible values (decisions are printed so you can report them)
dv = deliveries.copy()
dv["courier"] = dv["courier"].str.strip().str.title()
dv = dv.drop_duplicates(subset="delivery_id")
bad = (dv["minutes"] <= 0) | (dv["minutes"] >= 1440) | dv["minutes"].isna()
print(f"Rows: {len(dv)} | removed as invalid or missing: {int(bad.sum())}")
dv = dv[~bad].copy()
dv["band"] = np.where(dv["distance_km"] <= 5, "short (<=5 km)", "long (>5 km)")

# 2. describe each courier
print("\nOverall, per courier:")
print(dv.groupby("courier")["minutes"].agg(["count", "mean", "median", "std"]).round(1))

# 3. overall comparison: Welch t-test and Mann-Whitney
a = dv.loc[dv["courier"] == "Courier A", "minutes"]
b = dv.loc[dv["courier"] == "Courier B", "minutes"]
print(f"\nOverall: A mean {a.mean():.1f} vs B mean {b.mean():.1f}, "
      f"Welch p = {fmt_p(stats.ttest_ind(a, b, equal_var=False).pvalue)}")

# 4. the same comparison within distance bands
print("\nWithin distance bands:")
for band, grp in dv.groupby("band"):
    ga = grp.loc[grp["courier"] == "Courier A", "minutes"]
    gb = grp.loc[grp["courier"] == "Courier B", "minutes"]
    p = stats.ttest_ind(ga, gb, equal_var=False).pvalue
    print(f"  {band:<15} A: n={len(ga):>3}, mean {ga.mean():5.1f} | B: n={len(gb):>3}, "
          f"mean {gb.mean():5.1f}")
    print(f"  {'':<15} difference A - B = {ga.mean() - gb.mean():+5.1f} min, p = {fmt_p(p)}")

# 5. share of long-distance deliveries, and the distance-time correlation
long_share = dv.groupby("courier")["band"].apply(lambda s: (s == "long (>5 km)").mean())
print("\nShare of long deliveries:", long_share.round(2).to_dict())
print(f"Correlation of distance and minutes: r = {dv['distance_km'].corr(dv['minutes']):.2f}")

# 6. adjust for distance: minutes = intercept + (per-km cost) x distance + (Courier A effect)
X = np.column_stack([np.ones(len(dv)), dv["distance_km"], (dv["courier"] == "Courier A").astype(float)])
coef, *_ = np.linalg.lstsq(X, dv["minutes"].values, rcond=None)
print(f"\nAdjusted for distance: each km adds {coef[1]:.1f} min; Courier A is {coef[2]:+.1f} min vs B")

# ===== x_income =====
# EXTRA: the "average income" trick in a village
daily_income = np.array([300, 320, 350, 380, 400, 420, 450, 9000])   # 7 families + 1 big landowner
print("Mean  :", daily_income.mean(), "BDT per day")
print("Median:", np.median(daily_income), "BDT per day")
print("Families earning less than the mean:", int((daily_income < daily_income.mean()).sum()), "of", len(daily_income))

# ===== x_ci =====
# EXTRA: how the confidence interval shrinks as the sample grows (sd = 610 BDT, from the course shop)
for n_ in (25, 100, 400, 1600):
    se_ = 610 / np.sqrt(n_)
    print(f"n = {n_:>4}  SE = {se_:5.1f}  95% margin of error = +/- {1.96 * se_:6.1f} BDT")

# ===== x_base =====
# EXTRA: the base-rate trap, with different fraud rates (check: 90% catch rate, 5% false alarms)
for prev in (0.001, 0.01, 0.10, 0.30):
    tp, fp = prev * 0.90, (1 - prev) * 0.05
    print(f"fraud rate {prev:>5.1%}: share of flagged orders that are really fraud = {tp / (tp + fp):.1%}")

# ===== x_dice =====
# EXTRA: Central Limit Theorem with a dice-like skewed game (win 0 most days, 100 rarely)
rng10 = np.random.default_rng(1)
game = rng10.choice([0, 0, 0, 0, 0, 0, 0, 0, 0, 100], 300000)         # mean 10, very lumpy
for n_ in (1, 10, 100):
    means_ = game[: n_ * 3000].reshape(3000, n_).mean(axis=1)
    print(f"average of {n_:>3} plays: mean {means_.mean():5.1f}, spread {means_.std():5.1f}, skew {pd.Series(means_).skew():5.2f}")
