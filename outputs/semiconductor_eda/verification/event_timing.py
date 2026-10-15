import pathlib,pandas as pd,json
P=pathlib.Path(__file__).resolve().parent;D=P.parent;events=pd.read_csv(P/'earnings_filing_candidates.csv').fillna('');prices=pd.read_csv(D/'daily_prices_screened_research_only.csv');sessions=sorted(prices[prices.ticker=='SPY'].date.unique());rows=[]
for _,r in events.iterrows():
 try:
  ts=pd.Timestamp(r.accepted);ts=ts.tz_localize('UTC') if ts.tzinfo is None else ts;date=ts.tz_convert('America/New_York').strftime('%Y-%m-%d')
 except Exception:date=r.filed
 nxt=next((s for s in sessions if s>date),'')
 rows.append({**r.to_dict(),'accepted_date_us_eastern':date,'conservative_next_observed_session':nxt,'window_20_sessions_available':nxt!='' and len([x for x in sessions if x>=nxt])>=21,'event_definition':'SEC_8K_Item_2_02_dissemination; not first issuer release','first_public_release_certified':False})
pd.DataFrame(rows).to_csv(D/'earnings_filing_events_conservative.csv',index=False)
f=pd.read_csv(D.parent/'semiconductor_data_audit/filing_index.csv');gaps=[]
for t,g in f[~f.ticker.isin(['GFS','SNDK'])&f.form.isin(['10-K','10-Q'])&(f.report_date>='2020-01-01')].drop_duplicates(['ticker','report_date']).groupby('ticker'):
 g=g.sort_values('report_date');dates=pd.to_datetime(g.report_date);ds=dates.diff().dt.days
 for i in ds[ds>120].index:gaps.append({'ticker':t,'report_date':g.loc[i,'report_date'],'gap_days':int(ds[i]),'status':'fiscal_calendar_review_required_no_interpolation'})
pd.DataFrame(gaps,columns=['ticker','report_date','gap_days','status']).to_csv(P/'filing_calendar_gap_checks.csv',index=False);print('Earnings filing candidates',len(rows),'calendar gaps',len(gaps))
