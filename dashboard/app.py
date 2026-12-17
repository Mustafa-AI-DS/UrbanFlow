"""UrbanFlow V2: professional, read-only analytics over the existing pipeline."""
import json
import os
from pathlib import Path
import sys
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(HERE))
from v2_helpers import (dataset_paths,read_json,read_csv,safe_ratio,compact,select_months,
                        summarize,query_spec,normalize_geojson,benchmark_metrics,GEO_URL,GEO_SOURCE)

st.set_page_config(page_title='UrbanFlow | Mobility Intelligence',page_icon='🚕',layout='wide',initial_sidebar_state='expanded')
TEAL='#2DD4BF'; BLUE='#60A5FA'; AMBER='#FBBF24'; RED='#FB7185'; MUTED='#94A3B8'
COLORS=[TEAL,BLUE,AMBER,'#A78BFA',RED,'#38BDF8','#64748B']
st.markdown('''<style>
.block-container {max-width: 1550px; padding-top: 2.3rem; padding-bottom: 3rem;}
[data-testid="stSidebar"] {border-right: 1px solid #334155;}
[data-testid="stMetric"] {background:#132034; border:1px solid #2b3b51; border-radius:14px; padding:15px 16px; min-height:112px;}
[data-testid="stMetricLabel"] {color:#a7b8cc; font-size:.82rem; letter-spacing:.015em;}
[data-testid="stMetricValue"] {font-size:clamp(1.25rem,2.2vw,2rem); font-weight:650;}
[data-testid="stVerticalBlockBorderWrapper"] {border-color:#2b3b51;}
.uf-brand {font-size:1.55rem;font-weight:800;letter-spacing:-.06em;color:#e6edf7;}
.uf-brand span {color:#2dd4bf;} .uf-kicker {font-size:.72rem;letter-spacing:.15em;color:#94a3b8;font-weight:650;text-transform:uppercase;}
.uf-hero {background:linear-gradient(115deg,#13263a,#102c35);border:1px solid #284556;border-radius:18px;padding:24px 28px;margin:0 0 10px;}
.uf-hero h1 {margin:5px 0 3px;font-size:2rem;letter-spacing:-.045em;padding:0;color:#e6edf7;}
.uf-hero p {margin:0;color:#afc1d3;font-size:.91rem;}
.uf-section {color:#2dd4bf;font-size:.72rem;font-weight:700;letter-spacing:.14em;text-transform:uppercase;}
.uf-job {background:#132034;border:1px solid #2b3b51;border-radius:10px;padding:10px 12px;min-height:76px;}
.uf-job strong {color:#e6edf7;font-size:.85rem;} .uf-job small {color:#94a3b8;}
</style>''',unsafe_allow_html=True)

@st.cache_data(show_spinner=False,max_entries=100)
def cached_csv(path,stamp): return read_csv(path)
@st.cache_data(show_spinner=False,max_entries=60)
def cached_json(path,stamp): return read_json(path)
@st.cache_data(show_spinner=False,max_entries=24)
def warehouse_query(db,stamp,run_id,name,months,borough):
    import duckdb
    query,params=query_spec(name,months,borough)
    con=duckdb.connect(db,read_only=True)
    try:
        con.execute("SET threads=2")
        con.execute("SET memory_limit='2GB'")
        return con.execute(query,params).fetchdf()
    finally: con.close()
@st.cache_data(show_spinner=False,ttl=86400,max_entries=2)
def fetch_geometry():
    import requests
    response=requests.get(GEO_URL,params={'$limit':5000},timeout=(8,35))
    response.raise_for_status()
    return normalize_geojson(response.json())

def file_csv(relative):
    p=reports/relative; return cached_csv(str(p),p.stat().st_mtime_ns)
def file_json(relative):
    p=reports/relative; return cached_json(str(p),p.stat().st_mtime_ns)
def optional(relative,kind='csv'):
    try: return file_csv(relative) if kind=='csv' else file_json(relative)
    except (OSError,ValueError) as exc:
        st.caption(f'Report unavailable: {relative}'); return None

def filtered(name): return select_months(file_csv('analytics/dashboard_'+name+'.csv'),selected)
def query(name,borough='All boroughs'):
    try:
        with st.spinner('Reading analytical warehouse…'):
            return warehouse_query(str(db),db.stat().st_mtime_ns,status.get('run_id',''),name,tuple(selected),borough)
    except Exception as exc:
        st.warning('Additional warehouse query unavailable. Existing report views remain usable. Close any running pipeline or rebuild the catalog if the project was moved.')
        with st.expander('Technical details'): st.code(str(exc))
        return None

def chart(fig,height=350):
    fig.update_layout(template='plotly_dark',paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',
                      font=dict(family='Arial',size=12,color='#D6E3F1'),height=height,
                      margin=dict(l=12,r=16,t=26,b=18),legend_title_text='',
                      colorway=COLORS,hoverlabel=dict(bgcolor='#1E293B',font_color='#F1F5F9'))
    fig.update_xaxes(gridcolor='#243448',zerolinecolor='#334155')
    fig.update_yaxes(gridcolor='#243448',zerolinecolor='#334155')
    st.plotly_chart(fig,width='stretch',config={'displaylogo':False,'responsive':True})
def section(title,desc=None):
    st.subheader(title)
    if desc: st.caption(desc)
def download(df,name):
    st.download_button('Export CSV',df.to_csv(index=False).encode('utf-8-sig'),name+'.csv','text/csv',key='export_'+name)
def money(v): return compact(v,True)
def rate(v): return '—' if v is None else f'{v:.2f}%'
def duration(v): return '—' if v is None else f'{v:.1f} min'
def status_label(s): return {'SUCCESS':'Passed','FAILED':'Failed','RUNNING':'Running','PENDING':'Pending'}.get(s,str(s))

st.sidebar.markdown('<div class="uf-brand">Urban<span>Flow</span> <small>02</small></div><div class="uf-kicker">Mobility intelligence</div>',unsafe_allow_html=True)
st.sidebar.divider()
mode=st.sidebar.radio('Dataset',['Real data','Synthetic demo'],index=int(os.environ.get('URBANFLOW_DEMO')=='1'))
sample=st.sidebar.checkbox('Development sample',value=False)
synthetic=mode=='Synthetic demo'; reports,db=dataset_paths(ROOT,synthetic,sample)
try:
    status=file_json('pipeline_status.json'); quality=file_json('data_quality/summary.json'); daily=file_csv('analytics/dashboard_daily.csv'); q_all=file_csv('data_quality/trips_quality.csv')
except (OSError,ValueError) as exc:
    st.title('UrbanFlow | Workspace not built')
    flags=(' --demo' if synthetic else ' --include-incremental')+(' --sample' if sample else '')
    st.info('This dataset mode has no completed reports. Run the command below from the project folder.')
    st.code('python run_pipeline.py'+flags,language='powershell'); st.stop()
if status.get('status')!='SUCCESS':
    st.warning('The latest pipeline is '+str(status.get('status'))+'. Finish or repair that run before using its analytics.'); st.stop()
if bool(status.get('synthetic'))!=synthetic or bool(quality.get('synthetic'))!=synthetic or quality.get('mode')!=('sample' if sample else 'full'):
    st.error('Dataset mode does not match the generated reports. Rebuild this dataset mode.'); st.stop()
months=sorted(daily.source_month.astype(str).unique().tolist())
selected=st.sidebar.multiselect('Pickup month',months,default=months,key=f'month_{mode}_{sample}_{"_".join(months)}')
if not selected: st.info('Choose at least one month to display analytics.'); st.stop()
pages=['Executive overview','Mobility explorer','Weather intelligence','Data quality center','Pipeline & performance','SQL explorer','Architecture & catalog']
page=st.sidebar.radio('WORKSPACE',pages)
st.sidebar.divider(); st.sidebar.caption('Local analytics • no paid cloud services')
if synthetic: st.sidebar.caption('Synthetic fixture — not NYC observations.')
else: st.sidebar.caption('Sources: NYC TLC and Open-Meteo')
if st.sidebar.button('Refresh dashboard cache'):
    st.cache_data.clear(); st.rerun()

st.markdown('<div class="uf-hero"><div class="uf-kicker">UrbanFlow / Analytics workspace</div><h1>'+page+'</h1><p>NYC yellow taxi · hourly weather · end-to-end data engineering</p></div>',unsafe_allow_html=True)
st.caption(f'{mode} · {"Development sample" if sample else "Full dataset"} · Selected months: {", ".join(selected)}')
if synthetic: st.warning('SYNTHETIC DEMO — generated fixture, not real NYC observations.')
if sample: st.warning('DEVELOPMENT SAMPLE — counts and fares are not population estimates.')
sub=select_months(daily,selected); sub['date_key']=pd.to_datetime(sub.date_key); sub=sub.sort_values('date_key')
q=select_months(q_all,selected,'month'); m=summarize(daily,q_all,selected)
if not m['reconciled']: st.error('Report counts do not reconcile for the selected months. Review the pipeline output.')

if page==pages[0]:
    a,b,c,d=st.columns(4)
    a.metric('Accepted trips',compact(m['trips']),help=f"Exact count: {m['trips']:,}")
    b.metric('Recorded base fares',money(m['fares']),help=f"Exact amount: ${m['fares']:,.2f}. Not total revenue or profit.")
    c.metric('Mean trip duration',duration(m['duration']))
    d.metric('Acceptance rate',rate(m['rate']),help='Accepted / input records; not a measure of all possible data errors.')
    st.caption(f"Exact accepted count: {m['trips']:,}  ·  Mean distance: {m['distance']:.2f} miles" if m['distance'] is not None else f"Exact accepted count: {m['trips']:,}")
    with st.container(border=True):
        section('Daily mobility demand','Accepted trips by local pickup date; rolling average uses available daily observations.')
        # Daily line and rolling mean must not bridge unselected months or missing days.
        dense=sub.set_index('date_key').trips.asfreq('D'); rolling=dense.rolling(7,min_periods=7).mean()
        fig=go.Figure(); fig.add_trace(go.Scatter(x=dense.index,y=dense,name='Daily trips',mode='lines',connectgaps=False,line=dict(color=TEAL,width=2),fill='tozeroy',fillcolor='rgba(45,212,191,.11)'))
        fig.add_trace(go.Scatter(x=rolling.index,y=rolling,name='7-day mean',mode='lines',line=dict(color=BLUE,width=2,dash='dot'))); fig.update_layout(hovermode='x unified'); chart(fig,380)
    left,right=st.columns(2)
    with left:
        with st.container(border=True):
            section('Monthly demand'); f=sub.groupby('source_month',as_index=False).trips.sum(); chart(px.bar(f,x='source_month',y='trips',color_discrete_sequence=[TEAL],labels={'source_month':'Month','trips':'Trips'}),300)
    with right:
        with st.container(border=True):
            section('Payment mix'); f=filtered('payment').groupby('payment_name',as_index=False).trips.sum(); fig=px.pie(f,names='payment_name',values='trips',hole=.66,color_discrete_sequence=COLORS); fig.update_traces(textinfo='percent',textposition='inside'); chart(fig,300)
    with st.container(border=True):
        section('Pickup boroughs'); f=filtered('borough').groupby('borough',as_index=False).trips.sum().sort_values('trips'); chart(px.bar(f,x='trips',y='borough',orientation='h',color_discrete_sequence=[BLUE]),320)
    st.caption('Fare figures are recorded base fares, including flagged financial adjustments; not total amount or profit.')

elif page==pages[1]:
    boroughs=sorted(filtered('borough').borough.dropna().unique().tolist()); borough=st.selectbox('Pickup borough (mobility charts only)',['All boroughs']+boroughs)
    f=query('zones',borough)
    if f is not None and not f.empty:
        a,b,c=st.columns(3); a.metric('Trips in scope',compact(f.trips.sum()),help=f'{int(f.trips.sum()):,}'); b.metric('Pickup zone IDs',f'{len(f):,}'); c.metric('Recorded base fares',money(f.fares.sum()))
        with st.container(border=True):
            section('Zone demand map','Official NYC taxi-zone polygons; pickup counts aggregated by LocationID.')
            if synthetic: st.info('Map disabled for synthetic fixtures because fixture IDs do not establish real geography.')
            else:
                map_metric=st.radio('Map measure',['Trips','Recorded base fares'],horizontal=True); col='trips' if map_metric=='Trips' else 'fares'
                if st.button('Load official zone boundaries',key='load_map'): st.session_state['uf_map_loaded']=True
                if st.session_state.get('uf_map_loaded'):
                    try:
                        local=HERE/'assets'/'nyc_taxi_zones.geojson'
                        geo,ids=normalize_geojson(read_json(local)) if local.exists() else fetch_geometry()
                        mapped=f.copy(); mapped['locationid']=mapped.zone_key.astype(int).astype(str); mapped=mapped[mapped.locationid.isin(ids)]
                        if mapped.empty: st.warning('No zone IDs matched the downloaded boundaries.')
                        else:
                            fig=px.choropleth(mapped,geojson=geo,locations='locationid',featureidkey='id',color=col,hover_name='zone_name',hover_data={'borough':True,'locationid':False,'trips':':,','fares':':,.2f'},color_continuous_scale=['#172E49','#176B87','#2DD4BF','#FDE68A'])
                            fig.update_geos(fitbounds='locations',visible=False,bgcolor='rgba(0,0,0,0)'); chart(fig,550)
                            coverage=safe_ratio(100*mapped.trips.sum(),f.trips.sum()); st.caption(f'Mapped trip coverage: {coverage:.2f}% · {int(f.trips.sum()-mapped.trips.sum()):,} trips have no displayed polygon. Boundaries are current published reference, not a verified 2024 snapshot.')
                    except Exception as exc:
                        st.warning('Map boundaries could not be loaded. Zone rankings remain available; no coordinates were fabricated.')
                        with st.expander('Map diagnostics'): st.code(str(exc))
                st.markdown(f'[NYC Open Data — Taxi Zones]({GEO_SOURCE})')
        left,right=st.columns(2)
        with left:
            with st.container(border=True):
                section('Top pickup zones'); top=f.head(15).sort_values('trips'); chart(px.bar(top,x='trips',y='zone_name',orientation='h',color_discrete_sequence=[TEAL],hover_data=['borough']),470)
        with right:
            with st.container(border=True):
                section('Top zones by base fare'); top=f.nlargest(15,'fares').sort_values('fares'); chart(px.bar(top,x='fares',y='zone_name',orientation='h',color_discrete_sequence=[BLUE],hover_data=['borough']),470)
        with st.expander('All pickup zones & export'): st.dataframe(f,width='stretch',hide_index=True); download(f,'pickup_zones')
    with st.container(border=True):
        section('Demand heatmap','Trip count by local hour and weekday. Totals, not normalized daily averages.')
        h=query('heatmap',borough)
        if h is not None:
            matrix=h.pivot_table(index='day_of_week',columns='pickup_hour',values='trips',aggfunc='sum',fill_value=0).reindex(index=range(1,8),columns=range(24),fill_value=0).fillna(0)
            fig=go.Figure(go.Heatmap(z=matrix.to_numpy(),x=list(range(24)),y=['Mon','Tue','Wed','Thu','Fri','Sat','Sun'],colorscale=[[0,'#152235'],[.45,'#19778A'],[1,'#FDE68A']],hovertemplate='%{y} · %{x}:00<br>%{z:,} trips<extra></extra>')); fig.update_yaxes(autorange='reversed'); fig.update_xaxes(dtick=1,title='Local pickup hour'); chart(fig,350)
    with st.container(border=True):
        section('Most frequent routes','Top 20 origin-to-destination zone pairs in the selected scope.'); r=query('routes',borough)
        if r is not None:
            if not r.empty:
                top=r.head(12).copy(); top['route']=top.pickup+' → '+top.dropoff; chart(px.bar(top.sort_values('trips'),x='trips',y='route',orientation='h',color_discrete_sequence=[BLUE]),420)
            st.dataframe(r,width='stretch',hide_index=True); download(r,'popular_routes')

elif page==pages[2]:
    st.info('Weather is a city-reference hourly series, not a measurement at each taxi zone. Associations do not establish causation.')
    w=filtered('weather').groupby('weather_condition',as_index=False)[['trips','observed_hours']].sum(); w['avg_trips_per_hour']=w.trips/w.observed_hours.replace(0,float('nan'))
    dur=filtered('duration_weather').groupby('weather_condition',as_index=False)[['trips','duration_sum']].sum(); dur['avg_duration']=dur.duration_sum/dur.trips.replace(0,float('nan'))
    a,b,c=st.columns(3); a.metric('Observed weather hours',f'{int(w.observed_hours.sum()):,}'); b.metric('Weather-matched trips',compact(w.trips.sum()),help=f'{int(w.trips.sum()):,}'); c.metric('Unmatched trips',f'{int(m["trips"]-w.trips.sum()):,}')
    l,r=st.columns(2)
    with l:
        with st.container(border=True):
            section('Hourly demand by weather','Includes observed hours with zero trips.'); chart(px.bar(w,x='weather_condition',y='avg_trips_per_hour',color='weather_condition',color_discrete_sequence=COLORS,hover_data=['observed_hours','trips']),350)
    with r:
        with st.container(border=True):
            section('Trip duration by weather','Trip-weighted average in minutes.'); chart(px.bar(dur,x='weather_condition',y='avg_duration',color='weather_condition',color_discrete_sequence=COLORS,hover_data=['trips']),350)
    with st.container(border=True):
        section('Temperature and demand','Average trips per observed hour across temperature bands (°C).'); t=query('temperature')
        if t is not None:
            chart(px.bar(t,x='temperature_band',y='avg_trips',color_discrete_sequence=[AMBER],hover_data=['observed_hours','trips']),340); st.dataframe(t,width='stretch',hide_index=True)
    st.dataframe(w,width='stretch',hide_index=True); download(w,'weather_demand')

elif page==pages[3]:
    a,b,c,d=st.columns(4); a.metric('Input records',compact(m['input']),help=f'{m["input"]:,}'); b.metric('Accepted',compact(m['accepted']),help=f'{m["accepted"]:,}'); c.metric('Quarantined',f'{m["rejected"]:,}'); d.metric('Duplicates removed',f'{m["duplicates"]:,}')
    if m['reconciled']: st.success(f"Reconciled: {m['accepted']:,} accepted + {m['rejected']:,} quarantined + {m['duplicates']:,} duplicates = {m['input']:,} input records.")
    l,r=st.columns(2)
    with l:
        with st.container(border=True):
            section('Acceptance rate by month'); ff=q.copy(); ff['acceptance_pct']=100*ff.accepted/ff.input_rows.replace(0,float('nan')); fig=px.bar(ff,x='month',y='acceptance_pct',color_discrete_sequence=[TEAL]); fig.update_yaxes(range=[0,100],ticksuffix='%'); chart(fig,310)
    with r:
        with st.container(border=True):
            section('Exceptions by month','Separate scale so small exception counts remain visible.'); chart(px.bar(q,x='month',y=['quarantined','duplicates_removed'],barmode='group',color_discrete_sequence=[RED,AMBER]),310)
    with st.container(border=True):
        section('Quality rule results','Violations can overlap. Flagged records are not necessarily rejected. Reference rules span the entire loaded run.')
        rules=file_csv('data_quality/rule_results.csv'); rules=rules[rules.dataset.astype(str).isin(selected+['weather','zones'])]; scope=st.selectbox('Rule scope',['All','Trip records','Reference data']); rr=rules if scope=='All' else rules[rules.dataset.astype(str).isin(selected if scope=='Trip records' else ['weather','zones'])]
        chart(px.bar(rr.groupby('rule',as_index=False).violations.sum().sort_values('violations'),x='violations',y='rule',orientation='h',color_discrete_sequence=[AMBER]),420); st.dataframe(rr,width='stretch',hide_index=True); download(rr,'quality_rules')
    with st.container(border=True):
        section('Missing values in raw inputs','Source-file profiling covers complete raw inputs, even when this view is a sample.')
        missing=optional('profiling/missing_values.csv')
        if missing is not None:
            missing=missing[missing.file.astype(str).isin([f'yellow_tripdata_{x}.parquet' for x in selected])]; miss=missing[missing.null_count>0].sort_values('null_percentage',ascending=False); chart(px.bar(miss.head(24),x='null_percentage',y='column',color='file',barmode='group',color_discrete_sequence=COLORS),420); st.dataframe(miss,width='stretch',hide_index=True); download(miss,'missing_values')
    with st.expander('Monthly reconciliation & reference quality'):
        st.dataframe(q, width='stretch', hide_index=True)
        ref = optional('data_quality/reference_quality.csv')
        if ref is not None:
            st.dataframe(ref, width='stretch', hide_index=True)

elif page==pages[4]:
    st.caption('Operational reports refer to the entire latest run, not the selected month filter.')
    jobs=pd.DataFrame(status.get('jobs',[])); checks=optional('validation/checks.json','json') or []; passed=sum(bool(x.get('passed')) for x in checks)
    a,b,c=st.columns(3); a.metric('Latest workflow',status_label(status['status'])); b.metric('Validation checks',f'{passed}/{len(checks)}'); c.metric('Total workflow time',f"{status.get('seconds',0):.2f} s")
    section('Workflow execution','Each stage uses actual status and elapsed time from the orchestrator.')
    for start in range(0,len(jobs),4):
        cols=st.columns(4)
        for col,job in zip(cols,jobs.iloc[start:start+4].to_dict('records')):
            with col:
                st.metric(str(job['name']).title(),status_label(job['status']),help=f"Elapsed: {job.get('seconds','—')} s")
    if 'seconds' in jobs:
        with st.container(border=True):
            section('Job duration'); chart(px.bar(jobs,x='seconds',y='name',orientation='h',color_discrete_sequence=[TEAL]),330)
    with st.expander('All validation checks', expanded=True):
        # Arrow needs one column type. Format the display copy, keeping the JSON intact.
        check_table = pd.DataFrame(checks)
        if 'detail' in check_table:
            def detail_text(value):
                if value is None:
                    return ''
                if isinstance(value, (list, dict)):
                    return json.dumps(value, ensure_ascii=False)
                return str(value)
            check_table['detail'] = [detail_text(row.get('detail')) for row in checks]
        st.dataframe(check_table, width='stretch', hide_index=True)
    with st.container(border=True):
        section('Incremental processing & cache reuse','Cleaning-stage time and latest-run cache status by month.'); st.dataframe(q_all,width='stretch',hide_index=True)
        history=[]
        for p in sorted((reports/'logs').glob('*_summary.json'))[-20:]:
            try:
                old=read_json(p); job=next((j for j in old.get('jobs',[]) if j.get('name')=='cleaning'),{}); history.append(dict(run=old.get('run_id'),status=old.get('status'),incremental=old.get('incremental'),cleaning_seconds=job.get('seconds'),total_seconds=old.get('seconds')))
            except (OSError,ValueError): continue
        if history:
            hh=pd.DataFrame(history); chart(px.bar(hh,x='run',y='cleaning_seconds',color='incremental',hover_data=['status','total_seconds'],color_discrete_sequence=COLORS),320); st.dataframe(hh,width='stretch',hide_index=True)
    with st.container(border=True):
        section('Performance benchmark','Median of three trials per thread configuration; not whole-pipeline duration.')
        bench=optional('benchmarks/summary.csv'); details=optional('benchmarks/details.json','json')
        if bench is not None and details is not None:
            latest=any(j.get('name')=='benchmark' and j.get('status')=='SUCCESS' for j in status.get('jobs',[]))
            if not latest or details.get('months')!=quality.get('months'): st.warning('Saved benchmark from a different or earlier run. Re-run with --benchmark for current evidence.')
            bm=benchmark_metrics(bench)
            if bm:
                a,b,c=st.columns(3); a.metric('2 threads',f"{bm['two']*1000:.2f} ms"); b.metric('4 threads',f"{bm['four']*1000:.2f} ms"); c.metric('Speedup (2 / 4)',f"{bm['speedup']:.2f}×",help=f"Time reduction: {bm['reduction']:.2f}%")
            chart(px.bar(bench.assign(threads=bench.threads.astype(str)),x='threads',y='median_seconds',color='threads',color_discrete_sequence=[BLUE,TEAL]),300)
            trials=optional('benchmarks/trials.csv');
            if trials is not None: st.dataframe(trials,width='stretch',hide_index=True)
            with st.expander('Benchmark method & query'): st.json(details)
    with st.container(border=True):
        section('Micro-batch simulation','Local replay demonstration, not a live external stream.'); batch=optional('streaming/batch_history.csv')
        if batch is not None:
            if not any(j.get('name')=='streaming' and j.get('status')=='SUCCESS' for j in status.get('jobs',[])): st.caption('Saved simulation from an earlier run.')
            batch=batch.copy(); batch['step']=range(1,len(batch)+1); chart(px.line(batch,x='step',y='total_events',markers=True,hover_data=['batch','status'],color_discrete_sequence=[TEAL]),260); st.dataframe(batch,width='stretch',hide_index=True)

elif page==pages[5]:
    st.info('These ten original SQL outputs use all months in the latest dataset run, independent of the sidebar filter. No arbitrary SQL execution is enabled.')
    files=sorted((reports/'analytics').glob('[0-9][0-9]_*.csv'))
    labels=['Top pickup zones','Rain vs dry demand','Peak hours','Zone base fares','Duration by weather','Popular routes','Fare per mile','Payment methods','Credit-card tips','Temperature demand']
    if files:
        chosen=st.selectbox('Business question',files,format_func=lambda p:f'{p.stem[:2]} · '+(labels[int(p.stem[:2])-1] if 1<=int(p.stem[:2])<=len(labels) else p.stem)); data=file_csv('analytics/'+chosen.name); a,b=st.columns(2); a.metric('Result rows',len(data)); b.metric('Available queries',len(files)); st.dataframe(data,width='stretch',hide_index=True); download(data,chosen.stem)
        with st.expander('SQL query',expanded=True): st.code((ROOT/'sql'/'queries'/f'{chosen.stem}.sql').read_text(encoding='utf-8'),language='sql')
    else: st.info('No SQL result files found.')

else:
    st.caption('Technical architecture, source lineage and schema metadata for the complete loaded run.')
    a,b,c=st.columns(3); a.metric('Raw','3 formats'); b.metric('Clean','Parquet'); c.metric('Curated','Star schema')
    for title,name in [('Pipeline architecture','architecture.png'),('Dimensional model','star_schema.png')]:
        with st.container(border=True):
            section(title); p=ROOT/'docs'/name
            if p.exists(): st.image(str(p),width='stretch')
            else: st.caption('Original architecture asset is not present.')
    warehouse=optional('warehouse/validation.json','json')
    if warehouse:
        section('Warehouse verification'); st.json(warehouse)
    cat=optional('catalog/data_catalog.csv')
    if cat is not None:
        section('Data catalog'); zone=st.selectbox('Data zone',['All zones']+sorted(cat.zone.unique().tolist())); cc=cat if zone=='All zones' else cat[cat.zone==zone]; term=st.text_input('Search table, column or type');
        if term: cc=cc[cc.astype(str).apply(lambda col:col.str.contains(term,case=False,regex=False)).any(axis=1)]
        st.dataframe(cc,width='stretch',hide_index=True); download(cc,'data_catalog')
    manifest=optional('profiling/ingestion_manifest.json','json')
    if manifest is not None:
        section('Ingestion manifest','Files, source, record counts, size, cached status and SHA-256 fingerprint.'); mf=pd.DataFrame(manifest); st.dataframe(mf.drop(columns=['parameters'],errors='ignore'),width='stretch',hide_index=True); st.download_button('Export manifest JSON',(reports/'profiling'/'ingestion_manifest.json').read_bytes(),'ingestion_manifest.json','application/json')

st.divider(); st.caption('UrbanFlow V2 · Read-only analytics · Python / DuckDB / Parquet / Streamlit · Data engineering course project')
