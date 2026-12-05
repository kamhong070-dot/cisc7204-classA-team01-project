from pathlib import Path
import runpy
import numpy as np,pandas as pd
import statsmodels.formula.api as smf
from scipy.stats import t
R=Path(__file__).resolve().parent
v=runpy.run_path(str(R/'analyze.py'));d=v['d'];r=v['r'].copy();O=R/'results'
r['trend']=r.groupby('period').cumcount()
rows=[]
def estimate(name,formula,data):
 m=smf.ols(formula,data).fit()
 # Newey-West score covariance summed within contiguous regimes, never across 2019/2023 gap.
 X=m.model.exog;e=np.asarray(m.resid);scores=X*e[:,None];S=np.zeros((X.shape[1],X.shape[1]))
 for p in data.period.unique():
  g=scores[np.asarray(data.period==p)];S+=g.T@g
  for lag in range(1,min(3,len(g)-1)+1):
   cross=g[lag:].T@g[:-lag];S+=(1-lag/4)*(cross+cross.T)
 cov=m.normalized_cov_params.to_numpy()@S@m.normalized_cov_params.to_numpy()*len(data)/m.df_resid
 for term in ['lv','lv:post','hotel_occupancy','trend','trend:post','dv','dv:post']:
  if term in m.params.index:
   i=list(m.params.index).index(term);se=np.sqrt(cov[i,i]);coef=m.params.iloc[i];p=2*t.sf(abs(coef/se),m.df_resid);q=t.ppf(.975,m.df_resid)
   rows.append(dict(model=name,term=term,n=len(data),estimate=coef,se=se,p=p,low=coef-q*se,high=coef+q*se,r2=m.rsquared,adjusted_r2=m.rsquared_adj))
 return m
specs={'interaction':'ly ~ lv * post','seasonal':'ly ~ lv * post + C(month)','period_trends':'ly ~ lv * post + trend * post','occupancy':'ly ~ lv * post + hotel_occupancy','trends_occupancy':'ly ~ lv * post + trend * post + hotel_occupancy'}
for name,f in specs.items():estimate(name,f,r)
estimate('exclude_restart_JanFeb2023',specs['interaction'],r[~r.year_month.isin(['2023-01','2023-02'])])
# Differencing done inside regimes; excludes the temporal gap explicitly.
g=r.copy();g['dv']=g.groupby('period').lv.diff();g['dy']=g.groupby('period').ly.diff();g=g.dropna()
estimate('within_period_log_changes','dy ~ dv * post',g)
pd.DataFrame(rows).to_csv(O/'extended_coefficients.csv',index=False)
metrics=[]
for label,tr,te in [('2018->2019',r[r.date.dt.year==2018],r[r.date.dt.year==2019]),('2023->2024',r[r.date.dt.year==2023],r[r.date.dt.year==2024]),('pre+2023->2024',r[r.date.dt.year<=2023],r[r.date.dt.year==2024])]:
 for name,f in {'visitors':'ly ~ lv','visitors_occupancy':'ly ~ lv + hotel_occupancy','last_training_value':None}.items():
  if f:
   m=smf.ols(f,tr).fit();pred=np.exp(m.predict(te))*np.exp(m.resid).mean()
  else:pred=np.repeat(tr.gaming_revenue.iloc[-1],len(te))
  y=te.gaming_revenue.to_numpy();err=y-np.asarray(pred)
  metrics.append(dict(split=label,model=name,n_train=len(tr),n_test=len(te),MAE=np.abs(err).mean(),RMSE=np.sqrt(np.mean(err**2)),R2=1-np.sum(err**2)/np.sum((y-y.mean())**2)))
pd.DataFrame(metrics).to_csv(O/'extended_test_metrics.csv',index=False)
print(pd.DataFrame(rows).to_string(index=False));print(pd.DataFrame(metrics).to_string(index=False))
