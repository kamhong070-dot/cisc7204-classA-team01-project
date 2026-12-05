from pathlib import Path
import json, hashlib
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from statsmodels.stats.diagnostic import acorr_ljungbox, het_breuschpagan
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'results';OUT.mkdir(exist_ok=True)
d=pd.read_csv(ROOT/'data/RQ1.csv');d['date']=pd.to_datetime(d.year_month)
assert not d.isna().any().any()
assert not d.date.duplicated().any()
d=d.sort_values('date').reset_index(drop=True)
assert list(d.date)==list(pd.date_range('2018-01-01','2024-12-01',freq='MS'))
assert (d[['visitor_arrivals','gaming_revenue']]>0).all().all()
assert d.hotel_occupancy.between(0,100).all()
d['lv']=np.log(d.visitor_arrivals);d['ly']=np.log(d.gaming_revenue)
d['post']=(d.date.dt.year>=2023).astype(int);d['month']=d.date.dt.month
d['period']=np.select([d.date.dt.year<=2019,d.date.dt.year>=2023],['pre','post'],default='pandemic')
r=d[d.period!='pandemic'].copy()
models={
 'pooled':smf.ols('ly ~ lv',r).fit(),
 'interaction':smf.ols('ly ~ lv * post',r).fit(),
 'seasonal':smf.ols('ly ~ lv * post + C(month)',r).fit(),
 'pre':smf.ols('ly ~ lv',r[r.period=='pre']).fit(),
 'post':smf.ols('ly ~ lv',r[r.period=='post']).fit(),
 'all_months':smf.ols('ly ~ lv',d).fit(),
}
rows=[];diags=[]
for name,m in models.items():
 h=m.get_robustcov_results(cov_type='HAC',maxlags=3)
 ci=h.conf_int()
 for i,term in enumerate(m.params.index):
  rows.append(dict(model=name,term=term,estimate=m.params.iloc[i],hac_se=h.bse[i],hac_p=h.pvalues[i],ci_low=ci[i,0],ci_high=ci[i,1],n=int(m.nobs),r2=m.rsquared,adjusted_r2=m.rsquared_adj))
 (OUT/f'{name}_summary.txt').write_text(h.summary().as_text())
 lb=acorr_ljungbox(m.resid,lags=[3],return_df=True)
 diags.append(dict(model=name,ljung_box_lag3_p=float(lb.lb_pvalue.iloc[0]),breusch_pagan_p=het_breuschpagan(m.resid,m.model.exog)[1]))
pd.DataFrame(rows).to_csv(OUT/'coefficients.csv',index=False)
pd.DataFrame(diags).to_csv(OUT/'diagnostics.csv',index=False)
m=models['interaction'];h=m.get_robustcov_results(cov_type='HAC',maxlags=3)
v=np.zeros(len(m.params));v[list(m.params.index).index('lv')]=1;v[list(m.params.index).index('lv:post')]=1
(OUT/'post_elasticity_test.txt').write_text(str(h.t_test(v)))
# Evaluation uses observed contemporaneous arrivals: conditional prediction, not advance forecasting.
metrics=[];predictions=[]
def evaluate(label,train,test,formula):
 fit=smf.ols(formula,train).fit() if formula else None
 if fit is None: pred=np.repeat(train.gaming_revenue.mean(),len(test));smear=np.nan
 else:
  smear=np.exp(fit.resid).mean();pred=np.exp(fit.predict(test))*smear
 y=test.gaming_revenue.to_numpy();err=y-np.asarray(pred)
 metrics.append(dict(split=label,model=formula or 'training_mean',n_train=len(train),n_test=len(test),MAE=np.abs(err).mean(),RMSE=np.sqrt(np.mean(err**2)),R2=1-np.sum(err**2)/np.sum((y-y.mean())**2),smearing_factor=smear))
 for date,a,p in zip(test.year_month,y,pred):predictions.append(dict(split=label,model=formula or 'training_mean',date=date,actual=a,predicted=p))
for period,trainyear,testyear in [('pre',2018,2019),('post',2023,2024)]:
 sub=r[r.period==period];tr=sub[sub.date.dt.year==trainyear];te=sub[sub.date.dt.year==testyear]
 for f in [None,'ly ~ lv']:evaluate(f'{trainyear}->{testyear}',tr,te,f)
tr=r[r.date.dt.year<=2023];te=r[r.date.dt.year==2024]
for f in [None,'ly ~ lv','ly ~ lv * post','ly ~ lv * post + C(month)']:evaluate('2018-2019+2023->2024',tr,te,f)
# Frozen pre-regime model exposes cross-regime transfer error.
evaluate('pre->post transfer',r[r.period=='pre'],r[r.period=='post'],'ly ~ lv')
pd.DataFrame(metrics).to_csv(OUT/'test_metrics.csv',index=False)
pd.DataFrame(predictions).to_csv(OUT/'test_predictions.csv',index=False)
# Robustness to individual months, reported as descriptive sensitivity.
sensitivity=[]
for idx in r.index:
 fit=smf.ols('ly ~ lv * post',r.drop(idx)).fit()
 sensitivity.append(dict(removed=r.loc[idx,'year_month'],pre=fit.params['lv'],post=fit.params['lv']+fit.params['lv:post'],change=fit.params['lv:post']))
pd.DataFrame(sensitivity).to_csv(OUT/'leave_one_month_out.csv',index=False)
r.groupby('period').agg(n=('ly','size'),mean_visitors=('visitor_arrivals','mean'),mean_ggr=('gaming_revenue','mean')).to_csv(OUT/'period_summary.csv')
fig,axs=plt.subplots(2,2,figsize=(11,8))
for period,color in [('pre','tab:blue'),('post','tab:orange')]:
 sub=r[r.period==period];axs[0,0].scatter(sub.lv,sub.ly,label=period,color=color)
 x=np.linspace(sub.lv.min(),sub.lv.max(),100);axs[0,0].plot(x,models[period].predict(pd.DataFrame({'lv':x})),color=color)
axs[0,0].set(xlabel='log(visitor arrivals)',ylabel='log(GGR, million MOP)');axs[0,0].legend()
axs[0,1].scatter(m.fittedvalues,m.resid);axs[0,1].axhline(0,color='grey');axs[0,1].set(xlabel='Fitted log GGR',ylabel='Residual')
axs[1,0].plot(r.year_month,m.resid,marker='.',linewidth=.6);axs[1,0].set_xticks(range(0,len(r),6));axs[1,0].tick_params(axis='x',rotation=45);axs[1,0].set(ylabel='Residual',xlabel='Observed month (2020-2022 excluded)')
import statsmodels.api as sm
sm.qqplot(m.resid,line='45',fit=True,ax=axs[1,1]);fig.tight_layout();fig.savefig(OUT/'diagnostics.png',dpi=170);plt.close(fig)
(OUT/'audit.json').write_text(json.dumps({'rows':len(d),'missing':int(d.isna().sum().sum()),'primary_n':len(r),'excluded':'2020-2022','sha256':hashlib.sha256((ROOT/'data/RQ1.csv').read_bytes()).hexdigest(),'hac_lags':3},indent=2))
print(pd.DataFrame(metrics).to_string(index=False));print(pd.DataFrame(rows).query("model == 'interaction'").to_string(index=False))
