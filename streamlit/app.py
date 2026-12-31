"""RetailPulse: single-file Streamlit dashboard."""
import csv
from pathlib import Path
from html import escape
from io import StringIO
from datetime import date
import streamlit as st

st.set_page_config(page_title="RetailPulse · Streamlit", layout="wide")
ROOT = Path(__file__).resolve().parent
PAGES = ["Overview","Stores","Products","Transactions"]
ALL = "All stores"
CATS = "All categories"
FIRST,LAST = date(2026,12,1),date(2026,12,7)
COLORS = ["#0c9986","#6886ed","#ffa849","#ad82e8","#ec718c"]

@st.cache_resource
def load():
    with (ROOT/"sales.csv").open(encoding="utf-8-sig",newline="") as f:
        rows = csv.reader(f)
        next(rows)
        data = [(t,s,p,c,int(q),int(q)*int(price),ts,int(ts[8:10]),int(ts[11:13]))
                for t,s,_,p,c,q,price,ts in rows]
    totals = dict(line.split("\t") for line in (ROOT/"results.txt").read_text().splitlines())
    if len(data)!=int(totals["TOTAL|Transactions"]) or sum(r[5] for r in data)!=int(totals["TOTAL|Revenue"]):
        raise ValueError("Transaction count or revenue does not match the reducer output.")
    return data,sorted({r[1] for r in data}),sorted({r[3] for r in data})

def group(rows,index):
    out={}
    for r in rows:
        g=out.setdefault(r[index],[0,0,0])
        g[0]+=1
        g[1]+=r[4]
        g[2]+=r[5]
    return out

def amount(n):
    if n>=10000000:return f"₹{n/10000000:.2f} Cr"
    if n>=100000:return f"₹{n/100000:.2f} L"
    return f"₹{n:,.0f}"

def html(markup):
    st.markdown(markup,unsafe_allow_html=True)

def reset():
    # Assign defaults instead of deleting keys, so the widgets on screen reset too.
    st.session_state.update({"dates":(FIRST,LAST),"category":CATS,"store":ALL,**{"find"+v:"" for v in PAGES}})

def download(names,rows,tag):
    f=StringIO()
    w=csv.writer(f)
    w.writerow(names)
    w.writerows(rows)
    st.download_button("Export CSV",f.getvalue(),f"RetailPulse-{tag}.csv","text/csv",type="primary",on_click="ignore")

dark=st.session_state.get("dark",False)
bg,paper,ink,mut,edge,accent=("#0b1420","#152234","#edf4fd","#b3c3d6","#2a394c","#51d2b9") if dark else ("#f5f8fa","#ffffff","#16243a","#5c6e84","#e1e8ef","#087f70")
html(f"""<style>
.stApp,.stMain{{background:{bg};color:{ink}}}
header[data-testid=stHeader]{{height:0;background:transparent}}
.stMainBlockContainer,.block-container{{padding:1.7rem 4% 3rem;max-width:1430px}}
[data-testid=stWidgetLabel] p,[data-testid=stRadio] p,[data-testid=stCaptionContainer] p,[data-testid=stExpander] p,[data-testid=stMarkdownContainer] p{{color:{ink}}}
[data-testid=stDateInputField],[data-testid=stSelectbox] [role=group],[data-testid=stSelectbox] button,[data-testid=stTextInputRootElement],[data-testid=stNumberInputContainer],[data-testid=stNumberInputContainer] button,input,button[kind=secondary],button[kind=secondary] p{{background:{paper}!important;color:{ink}!important;border-color:{edge}!important}}
[data-testid=stDateInputField] :not([data-focused]){{color:{ink}!important}}input::placeholder{{color:{mut}!important;opacity:1}}
button[kind=primary],button[kind=primary] p{{background:#078674!important;color:white!important}}
.rp{{color:{ink};font-family:Inter,'Segoe UI',sans-serif;font-variant-numeric:tabular-nums}}
.brand{{display:flex;align-items:center;gap:10px;font-size:25px;letter-spacing:-1px;font-weight:750}}
.logo{{display:flex;align-items:end;justify-content:center;gap:3px;background:#078674;border-radius:11px;box-sizing:border-box;padding:8px;width:36px;height:36px}}
.logo b{{background:white;width:4px;border-radius:4px;height:11px;transform:skew(-9deg)}}.logo b:nth-child(2){{height:20px}}.logo b:last-child{{height:15px}}
.rpgrid{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px;margin-bottom:16px}}
.rpbox{{background:{paper};border:1px solid {edge};border-radius:16px;padding:21px;min-width:0;box-shadow:0 2px 4px #11284704}}
.stat{{color:{mut};font-size:15px}}.stat strong{{display:block;font-size:clamp(20px,2.2vw,32px);color:{ink};letter-spacing:-.9px;margin-top:9px}}
.rp i{{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:10px}}
.rptitle{{font-size:29px;font-weight:720;letter-spacing:-1px}}.sub{{font-size:14px;color:{mut}}}
.rphead{{font-weight:680;letter-spacing:-.45px;font-size:18px;margin:0 0 15px}}
.charts{{grid-template-columns:1.4fr 1fr}}.pair{{grid-template-columns:1fr 1fr}}
.rank{{display:flex;gap:10px;align-items:center;border-top:1px solid {edge};padding:12px 0;font-size:14px}}.rank b{{margin-left:auto}}
.track{{margin-left:auto;width:35%;background:{edge};border-radius:8px}}.track div{{height:7px;border-radius:8px}}.track+b{{margin-left:0;min-width:92px;text-align:right}}
.donut{{width:44%;aspect-ratio:1;border-radius:50%;display:grid;place-items:center}}
.center{{width:71%;height:71%;background:{paper};display:grid;place-content:center;text-align:center;border-radius:50%;font-size:clamp(14px,1.5vw,22px)}}
.donbody{{display:flex;gap:5%;align-items:center;min-height:230px}}.legend{{flex:1}}.legend .rank{{border:0;padding:9px 0;gap:0}}
.rp table{{width:100%;font-size:14px;white-space:nowrap}}.rp th,.rp td{{padding:12px!important;border:0!important;border-bottom:1px solid {edge}!important;text-align:left}}.rp th{{color:{mut};background:{bg}}}
.rp tbody tr:hover{{background:{bg}}}.rp svg{{display:block;width:100%;max-height:280px}}.rp circle:hover{{fill:{accent};r:7}}
@media(max-width:1000px){{.charts{{grid-template-columns:1fr}}.donut{{max-width:200px}}.donbody{{min-height:180px}}}}
@media(max-width:760px){{.rpgrid{{grid-template-columns:repeat(2,minmax(0,1fr));gap:9px}}.charts,.pair{{grid-template-columns:1fr}}.rpbox{{padding:14px}}.track{{width:20%}}.stat{{font-size:13px}}.legend .rank{{font-size:13px}}.rp svg{{min-width:470px}}}}
</style>""")
a,b,c=st.columns([2.5,5.8,1.35],vertical_alignment="center")
with a:html('<div class="rp brand"><span class="logo"><b></b><b></b><b></b></span>RetailPulse</div>')
with b:view=st.radio("Page",PAGES,horizontal=True,label_visibility="collapsed")
with c:st.toggle("Dark mode",key="dark")
try:
    data,stores,categories=load()
except (OSError,ValueError,KeyError) as error:
    st.error(f"Unable to read the sales data. {error}")
    st.stop()
a,b=st.columns([5,1],vertical_alignment="center")
with a:html(f'<div class="rp rptitle">{"Sales overview" if view=="Overview" else view}</div>')
with b:st.button("Reset filters",on_click=reset,width="stretch")
st.session_state.setdefault("dates",(FIRST,LAST))
a,b,c=st.columns([1.4,1,1])
with a:dates=st.date_input("Date range",min_value=FIRST,max_value=LAST,key="dates",format="DD/MM/YYYY")
with b:cat=st.selectbox("Category",[CATS]+categories,key="category")
with c:store=st.selectbox("Store",[ALL]+stores,key="store")
if not dates:
    st.info("Select a date to start.")
    st.stop()
lo,hi=dates[0].day,dates[-1].day
rows=[r for r in data if lo<=r[7]<=hi and (cat==CATS or r[3]==cat) and (store==ALL or r[1]==store)]
if not rows:
    st.info("No sales match these filters. Reset filters to see all sales.")
    st.stop()
rev=sum(r[5] for r in rows)
units=sum(r[4] for r in rows)
stats=[("Total revenue",amount(rev)),("Transactions",f"{len(rows):,}"),("Units sold",f"{units:,}"),("Avg. order value",f"₹{rev/len(rows):,.0f}")]
html('<div class="rp rpgrid">'+''.join(f'<div class="rpbox stat" title="{f'₹{rev:,}' if name=='Total revenue' else name}"><i style="background:{color}"></i>{name}<strong>{v}</strong></div>' for (name,v),color in zip(stats,COLORS))+'</div>')
store_data=group(rows,1)
products=group(rows,2)
names=["Transaction","Store","Product","Category","Units","Revenue (INR)","Timestamp"]
if view=="Overview":
    interval=st.radio("Revenue trend",["Daily","Hourly"],horizontal=True,index=int(hi==lo),disabled=hi==lo,label_visibility="collapsed")
    hourly=interval=="Hourly" or hi==lo
    series=group(rows,8 if hourly else 7)
    ticks=range(24) if hourly else range(lo,hi+1)
    labels=[f"{i:02}:00" if hourly else f"Dec {i}" for i in ticks]
    vals=[series.get(i,[0,0,0])[2] for i in ticks]
    spread=max(vals)-min(vals) or max(vals)
    low=max(0,min(vals)-spread*.15)
    high=max(vals)+spread*.15
    pts=[(90+i*528/(len(vals)-1),212-(v-low)*186/(high-low)) for i,v in enumerate(vals)]
    path="M"+" L".join(f"{x:.2f} {y:.2f}" for x,y in pts)
    graph='<svg viewBox="0 0 650 254" role="img" aria-label="Revenue over time"><defs><linearGradient id="tint" x1="0%" y1="0%" x2="0%" y2="100%"><stop stop-color="#0caa90" stop-opacity=".25"/><stop offset="100%" stop-color="#0caa90" stop-opacity=".01"/></linearGradient></defs>'
    for i in range(5):
        y=26+46.5*i
        graph+=f'<path d="M90 {y}H618" stroke="{edge}" stroke-dasharray="4 4"/><text x="80" y="{y+5}" text-anchor="end" fill="{mut}" font-size="13">{amount(high-i*(high-low)/4)}</text>'
    graph+=f'<path d="{path} L618 212H90Z" fill="url(#tint)"/><path d="{path}" fill="none" stroke="{accent}" stroke-width="3" stroke-linejoin="round"/>'
    for i,((x,y),value,label) in enumerate(zip(pts,vals,labels)):
        graph+=f'<circle cx="{x}" cy="{y}" r="4" stroke="{accent}" stroke-width="2" fill="{paper}"><title>{label} · ₹{value:,}</title></circle>'
        if not hourly or i%4==0 or i==23:graph+=f'<text x="{x}" y="240" text-anchor="middle" fill="{mut}" font-size="13">{label}</text>'
    graph+="</svg>"
    parts,legend,pos=[],[],0
    for (name,(_,_,value)),color in zip(sorted(group(rows,3).items(),key=lambda item:-item[1][2]),COLORS):
        end=pos+100*value/rev
        parts.append(f"{color} {pos}% {end}%")
        legend.append(f'<div class="rank" title="₹{value:,}"><i style="background:{color}"></i>{escape(name)}<b>{end-pos:.1f}%</b></div>')
        pos=end
    html(f'<div class="rp rpgrid charts"><div class="rpbox"><div class="rphead">Revenue trend</div><div style="overflow:auto">{graph}</div></div><div class="rpbox"><div class="rphead">Revenue by category</div><div class="donbody"><div class="donut" style="background:conic-gradient({",".join(parts)})"><div class="center"><span class="sub">Revenue</span><b>{amount(rev)}</b></div></div><div class="legend">{"".join(legend)}</div></div></div></div>')
    panels=[]
    for title,g,k,color in [("Top stores",store_data,2,COLORS[0]),("Top products",products,1,COLORS[1])]:
        best=sorted(g.items(),key=lambda x:-x[1][k])[:5]
        block=f'<div class="rpbox"><div class="rphead">{title}</div>'
        for name,v in best:
            value=amount(v[k]) if k==2 else f"{v[k]:,} units"
            block+=f'<div class="rank">{escape(name)}<span class="track"><div style="width:{100*v[k]/best[0][1][k]}%;background:{color}"></div></span><b>{value}</b></div>'
        panels.append(block+"</div>")
    html('<div class="rp rpgrid pair">'+''.join(panels)+'</div>')
    daily=group(rows,7)
    for i in range(lo+1,hi+1):
        prev=daily.get(i-1,[0,0,0])[2]
        now=daily.get(i,[0,0,0])[2]
        if prev and now<=.9*prev:st.warning(f"Dec {i}: revenue dropped {1-now/prev:.1%} compared with the previous day.")
    download(names,(r[:7] for r in rows),"sales")
else:
    if view=="Transactions":table=[r[:7] for r in rows]
    else:
        names=[view[:-1],"Transactions","Units","Revenue (INR)"]
        table=[(name,*v) for name,v in (store_data if view=="Stores" else products).items()]
    a,b,c=st.columns([2,1,1])
    with a:q=st.text_input("Search",placeholder="Enter a name or ID",key="find"+view).strip().lower()
    with b:sort=st.selectbox("Sort by",names,index=names.index("Units" if view=="Products" else "Revenue (INR)"),key="sort"+view)
    with c:order=st.selectbox("Order",["Descending","Ascending"])
    if q:table=[r for r in table if any(q in v.lower() for v in r if isinstance(v,str))]
    table.sort(key=lambda r:r[names.index(sort)],reverse=order=="Descending")
    if table:
        pages=(len(table)+19)//20
        st.caption(f"{len(table):,} matching rows · {pages:,} pages")
        n=st.number_input("Page number",1,pages,1,key=f"{view}-{pages}") if pages>1 else 1
        header="".join(f"<th>{k}</th>" for k in names)
        body="".join("<tr>"+"".join("<td>"+(escape(v) if isinstance(v,str) else f"{v:,}")+"</td>" for v in r)+"</tr>" for r in table[(n-1)*20:n*20])
        html(f'<div class="rp rpbox" style="overflow:auto"><table><thead><tr>{header}</tr></thead><tbody>{body}</tbody></table></div>')
        download(names,table,view.lower())
    else:st.info("No matching entries. Try a different search.")
with st.expander("Data and methodology"):
    st.write("100,000 simulated purchases from 1–7 December 2026. The dataset uses seed 42. Each purchase represents one order. Revenue is quantity multiplied by price. Cr means crore and L means lakh. The app checks the full dataset against the reproduced MapReduce totals. Filters update the whole dashboard. Search affects the table and its CSV only.")
    st.download_button("Download MapReduce totals",(ROOT/"results.txt").read_bytes(),"results.txt","text/plain")
