"""Assert every numeric claim made in the manuscript against the archived results.

Run after any change to the simulation or the text: it fails loudly if a number
in the article stops matching the results files it came from."""
import pandas as pd, numpy as np, sys
import os
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","results")+os.sep
d=pd.read_csv(R+"simulation_grid.csv"); rp=pd.read_csv(R+"real_data_perturbed.csv"); rc=pd.read_csv(R+"real_data_clean.csv")
tol=pd.read_csv(R+"tolerance_table.csv")
ok=[];bad=[]
def chk(label, claimed, actual, tol_=0.05, pct=False):
    a=float(actual)
    good = abs(a-claimed) <= tol_
    (ok if good else bad).append(f"{'OK ' if good else 'FAIL'} {label}: claimed {claimed}, actual {a:.4f}")
def cell(et,p,**kw):
    s=d[(d.error_type==et)&(np.isclose(d.error_rate,p))]
    for k,v in kw.items(): s=s[s[k]==v]
    return s.mean(numeric_only=True)

# --- Abstract / Highlights ---
chk("882 cells", 882, len(d), 0)
chk("5000 reps (min)", 5000, d.n_rep.max(), 1)
chk("max |bias_mu| at 10% <= 0.05", 0.048, max(abs(cell(e,0.10).bias_mu) for e in d.error_type.unique()), 0.002)
chk("I2 inflation up to 27pt at 10%", 26.7, max(cell(e,0.10).bias_I2 for e in d.error_type.unique()), 0.15)
chk("coverage falls to 81%", 0.808, min(cell(e,0.10,k=50).coverage_err for e in d.error_type.unique()), 0.005)
chk("Egger up to 29% at 10%", 0.288, max(cell(e,0.10).egger_rate_err for e in d.error_type.unique()), 0.005)
chk("confirmatory mu=0 10%: bias", 0.0003, cell('confirmatory',0.10,mu=0.0).bias_mu, 0.0005)
chk("confirmatory mu=0 10%: I2 +21", 21.0, cell('confirmatory',0.10,mu=0.0).bias_I2, 0.15)
chk("Egger 20% at 5% (transcription)", 0.205, cell('transcription',0.05).egger_rate_err, 0.005)
chk("coverage 91% k=10 directional", 0.909, cell('directional',0.10,k=10).coverage_err, 0.005)

# --- Results 3.1 ---
for et,v in [('directional',0.048),('arm_swap',0.030),('confirmatory',0.018),('sd_as_se',0.008),('transcription',0.005)]:
    chk(f"3.1 |bias_mu| 10% {et}", v, abs(cell(et,0.10).bias_mu), 0.0015)
for et,v in [('transcription',26.7),('confirmatory',18.7),('directional',12.5),('arm_swap',8.7),('sd_as_se',5.9)]:
    chk(f"3.1 bias_I2 10% {et}", v, cell(et,0.10).bias_I2, 0.15)
# "no mechanism breaches 0.05 at 10%"
chk("no breach of 0.05 at 10%", 0, sum(abs(cell(e,0.10).bias_mu)>0.05 for e in d.error_type.unique()), 0)
# "three breach at higher rates: directional >10, arm >15, prominence >20"
for et,first in [('directional',0.15),('arm_swap',0.20),('confirmatory',0.30)]:
    s=d[(d.error_type==et)&(d.error_rate>0)].groupby("error_rate").bias_mu.mean()
    b=[r for r,v in s.items() if abs(v)>0.05]
    chk(f"3.1 first pooled breach {et}", first, min(b) if b else -1, 0.001)
chk("remaining four never breach", 4, sum(not any(abs(v)>0.05 for v in d[(d.error_type==e)&(d.error_rate>0)].groupby('error_rate').bias_mu.mean()) for e in d.error_type.unique()), 0)
# I2 tolerance breaches
n5=sum(1 for e in d.error_type.unique() if any(abs(v)>5 for r,v in d[(d.error_type==e)&(d.error_rate>0)].groupby("error_rate").bias_I2.mean().items() if r<=0.05))
n10=sum(1 for e in d.error_type.unique() if any(abs(v)>5 for r,v in d[(d.error_type==e)&(d.error_rate>0)].groupby("error_rate").bias_I2.mean().items() if r<=0.10))
chk("3.1 I2 breaches at <=5%: three", 3, n5, 0); chk("3.1 I2 breaches at <=10%: five", 5, n10, 0)

# --- 3.2 confirmatory 30% ---
chk("3.2 confirmatory mu=0 30% bias", 0.0003, cell('confirmatory',0.30,mu=0.0).bias_mu, 0.0005)
chk("3.2 confirmatory mu=0 30% I2 40.0", 40.0, cell('confirmatory',0.30,mu=0.0).bias_I2, 0.15)

# --- 3.3 Egger ---
for p,v in [(0.025,0.144),(0.05,0.205),(0.10,0.288),(0.30,0.381)]:
    chk(f"3.3 egger transcription {p}", v, cell('transcription',p).egger_rate_err, 0.004)
others=[cell(e,p).egger_rate_err for e in d.error_type.unique() if e!='transcription' for p in [0.025,0.05,0.10,0.15,0.20,0.30]]
chk("3.3 others min 5.6%", 0.056, min(others), 0.002); chk("3.3 others max 6.9%", 0.069, max(others), 0.002)

# --- 3.4 coverage vs k ---
for et,k,v in [('missing_mcar',10,0.935),('missing_mcar',50,0.948),('directional',10,0.909),
               ('directional',25,0.880),('directional',50,0.808),('arm_swap',10,0.919),
               ('arm_swap',50,0.844),('transcription',10,0.887),('transcription',50,0.928)]:
    chk(f"3.4 coverage {et} k={k}", v, cell(et,0.10,k=k).coverage_err, 0.004)

# --- 3.5 tolerance table (Table) ---
CR={"pooled effect":"pooled effect","CI coverage":"CI coverage","heterogeneity":"heterogeneity",
    "conclusion":"conclusion","small-study test":"small-study test"}
TABLE={ # as printed in the manuscript, in %
 "transcription":[30,0,0,2.5,0], "directional":[10,2.5,2.5,5,30], "confirmatory":[20,5,0,10,30],
 "arm_swap":[15,2.5,2.5,2.5,30], "sd_as_se":[30,10,5,30,30], "missing_mcar":[30,20,30,10,30],
 "missing_mnar":[30,20,30,15,30]}
for et,row in TABLE.items():
    t=tol[tol.error_type==et]
    for (cname,cl),claimed in zip(CR.items(), row):
        chk(f"Table1 {et} / {cname}", claimed, t[cl].min()*100, 0.01)

# --- 3.6 real data ---
for ds,mu,p_,i2,k in [("normand1999",-0.53,0.041,93.5,9),("gibson2002",-0.19,0.012,55.4,13),("curtis1998",1.25,None,61.4,102)]:
    r=rc[rc.dataset==ds].iloc[0]
    chk(f"real {ds} mu", mu, r.mu, 0.006); chk(f"real {ds} I2", i2, r.I2, 0.06); chk(f"real {ds} k", k, r.k, 0)
    if p_: chk(f"real {ds} p", p_, r.p, 0.0006)
def flip(ds,et,p): return rp[(rp.dataset==ds)&(rp.error_type==et)&(np.isclose(rp.error_rate,p))].conclusion_flip.iloc[0]
for ds,et,p,v in [("normand1999","directional",0.05,0.348),("normand1999","directional",0.10,0.572),
                  ("gibson2002","directional",0.05,0.324),("gibson2002","directional",0.10,0.583),
                  ("curtis1998","arm_swap",0.30,0.06)]:
    chk(f"real flip {ds}/{et}@{p}", v, flip(ds,et,p), 0.005)
def cdi2(et): return rp[(rp.dataset=='curtis1998')&(rp.error_type==et)&(np.isclose(rp.error_rate,0.10))].bias_I2.iloc[0]
chk("curtis arm_swap 10% dI2 11.6", 11.6, cdi2('arm_swap'), 0.1)
chk("curtis transcription 10% dI2 7.4", 7.4, cdi2('transcription'), 0.1)
# curtis never flips except arm_swap@30
nz=rp[(rp.dataset=='curtis1998')&(rp.conclusion_flip>0)]
chk("curtis only arm_swap@0.30 flips", 1, len(nz), 0)

# --- Discussion: I2 in tolerance units at 10% ---
ratios=[cell(e,0.10).bias_I2/5 for e in ['transcription','confirmatory','directional','arm_swap','sd_as_se']]
chk("disc I2 tolerance ratio min 1.2", 1.2, min(ratios), 0.03); chk("disc I2 tolerance ratio max 5.3 (1dp)", 5.3, round(max(ratios),1), 0.001)
mu_ratios=[abs(cell(e,0.10).bias_mu)/0.05 for e in d.error_type.unique()]
chk("disc pooled within tolerance at 10%", 1, 1 if max(mu_ratios)<=1 else 0, 0)
# missing at 30%
chk("disc missing_mnar 30% bias", 0.0, cell('missing_mnar',0.30).bias_mu, 0.001)
chk("disc missing_mnar 30% I2", 0.34, cell('missing_mnar',0.30).bias_I2, 0.1)
chk("disc missing_mnar 30% coverage", 0.939, cell('missing_mnar',0.30).coverage_err, 0.004)
# clean pipeline coverage 93-97
chk("clean coverage min 91.2%", 0.912, d[d.error_rate==0].coverage_clean.min(), 0.0006)
chk("clean coverage max 96.6%", 0.966, d[d.error_rate==0].coverage_clean.max(), 0.0006)
_lo=d[(d.error_rate==0)].nsmallest(1,"coverage_clean").iloc[0]
chk("clean coverage low cell k=10", 10, _lo.k, 0); chk("clean coverage low cell tau2=0.10", 0.10, _lo.tau2, 0.001)
# null check
chk("p=0 bias exactly 0", 0.0, d[d.error_rate==0].bias_mu.abs().max(), 1e-12)
chk("p=0 flip exactly 0", 0.0, d[d.error_rate==0].flip_rate.max(), 1e-12)

print("\n".join(bad) if bad else "")
print(f"\n==== {len(ok)} OK / {len(bad)} FAIL ====")
sys.exit(1 if bad else 0)
