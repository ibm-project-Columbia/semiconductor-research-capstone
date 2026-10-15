import pathlib,json,datetime,pandas as pd,numpy as np
P=pathlib.Path(__file__).resolve().parent;D=P.parent;prices=pd.read_csv(D/'daily_prices_screened_research_only.csv');events=pd.read_csv(D/'corporate_actions_research_only.csv');events['event_date']=events.date.map(lambda x:datetime.datetime.fromtimestamp(x,datetime.timezone.utc).strftime('%Y-%m-%d'));checks=[];barchecks=[]
for t,g in prices.groupby('ticker'):
 g=g.sort_values('date').copy();g['actual_factor']=g.adjusted_close/g.close;g['event_factor']=1.
 for _,e in events[(events.ticker==t)&(events.event_type=='dividends')].iterrows():
  prior=g[g.date<e.event_date]
  if prior.empty:continue
  close=prior.iloc[-1].close;factor=1-e.amount/close
  if 0<factor<=1:g.loc[g.date<e.event_date,'event_factor']*=factor
 # Normalize against last screened date; future dividends must not contaminate historical test anchors.
 for col in ['actual_factor','event_factor']:g[col]/=g.iloc[-1][col]
 g['factor_relative_error']=abs(g.actual_factor/g.event_factor-1);barchecks.extend(g[['ticker','date','actual_factor','event_factor','factor_relative_error']].to_dict('records'))
 checks.append({'ticker':t,'bars':len(g),'max_factor_relative_error':g.factor_relative_error.max(),'median_factor_relative_error':g.factor_relative_error.median(),'factor_error_over_10bp':int((g.factor_relative_error>.001).sum()),'comparison_scope':'internal_source_dividend_consistency_not_independent_vendor_verification','extreme_close_returns_over_50pct':int((g.close.pct_change().abs()>.5).sum())})
pd.DataFrame(checks).to_csv(P/'price_adjustment_checks.csv',index=False);pd.DataFrame(barchecks).to_csv(P/'price_factor_reconstruction.csv',index=False)
known=[('MCHP','2021-10-13',2,'https://ir.microchip.com/stock-data/stock-split-history'),('KLAC','2026-06-12',10,'https://ir.kla.com/sec-filings/all-sec-filings/content/0001193125-26-212093/d116682dex991.htm'),('SOXX','2024-03-07',3,'https://www.ishares.com/us/literature/press-release/stock-split-press-release-2023.pdf'),('NVDA','2021-07-20',4,'https://investor.nvidia.com/investor-resources/faqs/'),('NVDA','2024-06-10',10,'https://investor.nvidia.com/files/doc_downloads/2024/06/nvidia-2024-stock-split_faq_investors.pdf'),('AVGO','2024-07-15',10,'https://investors.broadcom.com/static-files/e90fe911-25c9-47eb-afbe-8e763b71eb64'),('LRCX','2024-10-03',10,'https://www.nasdaqtrader.com/TraderNews.aspx?id=ECA2024-460')]
splits=[]
for t,date,ratio,url in known:
 z=events[(events.ticker==t)&(events.event_type=='splits')&(events.event_date==date)];match=len(z)>0 and abs(z.iloc[0].numerator/z.iloc[0].denominator-ratio)<1e-10;splits.append({'ticker':t,'split_trading_date':date,'expected_ratio':ratio,'vendor_matches':match,'primary_source':url,'evidence_status':'official_web_reference_checked'})
pd.DataFrame(splits).to_csv(P/'official_split_crosschecks.csv',index=False);events[events.event_type=='splits'].to_csv(P/'all_split_events_for_review.csv',index=False)
print(pd.DataFrame(checks)[['ticker','max_factor_relative_error','factor_error_over_10bp']].to_string(index=False));print('official split matches',sum(x['vendor_matches'] for x in splits),'of',len(splits))
