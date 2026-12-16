from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(page_title='Supply Chain Analytics', layout='wide', initial_sidebar_state='expanded')
ROOT = Path(__file__).resolve().parent
COLORS = ['#8174F2', '#20B8A6', '#F29B45', '#4C9DE8', '#DB70B5', '#D5AA35']
METRICS = [('Sales','Tổng doanh thu'), ('Cost','Tổng chi phí sản phẩm'), ('Gross Profit','Tổng lợi nhuận gộp'), ('Margin','Biên lợi nhuận gộp')]
REQUIRED = ['Order Date','Ship Date','Sales','Cost','Gross Profit','Units','Factory','Region','Product Name','Ship Mode']

@st.cache_data
def load_data(source):
    df = pd.read_csv(source)
    missing = set(REQUIRED) - set(df.columns)
    if missing:
        raise ValueError('Thiếu cột: ' + ', '.join(sorted(missing)))
    for c in ['Order Date','Ship Date']:
        df[c] = pd.to_datetime(df[c], errors='coerce')
    for c in ['Sales','Cost','Gross Profit','Units']:
        df[c] = pd.to_numeric(df[c], errors='coerce')
    return df

def money(v):
    return f'${v:,.0f}'

def metrics(df):
    s = df['Sales'].sum()
    return {'Sales':s,'Cost':df['Cost'].sum(),'Gross Profit':df['Gross Profit'].sum(), 'Margin':df['Gross Profit'].sum()/s*100 if s else None}

def monthly(df):
    return df.groupby(df['Order Date'].dt.to_period('M'))[['Sales','Cost','Gross Profit','Units']].sum().sort_index()

def card(title, caption):
    st.markdown(f'**{title}**')
    st.caption(caption)

def render(option, height, key, select=False):
    option.setdefault('color', COLORS)
    return st.echarts_chart(option, height=height, key=key, on_select='rerun' if select else 'ignore', alt=key)

with st.sidebar:
    st.title('◈ Supply Chain')
    st.caption('Operations & Profit Analytics')
    st.divider()
    st.markdown('**PHÂN TÍCH**')
    st.markdown(':material/dashboard: **Tổng quan**')
    st.caption('Các trang vận hành, logistics, lợi nhuận và AI sẽ được phát triển tiếp.')
    st.divider()
    st.markdown('**NGUỒN DỮ LIỆU**')
    upload = st.file_uploader('Tải CSV', type=['csv'])
    path = ROOT / 'data' / 'data_cleaned.csv'
    if upload is None and not path.exists():
        st.info('Tải CSV hoặc đặt data_cleaned.csv vào thư mục data/.')
        st.stop()
    try:
        df = load_data(upload if upload is not None else str(path))
    except Exception as exc:
        st.error(str(exc)); st.stop()
    invalid = df['Order Date'].isna().sum()
    df = df.dropna(subset=['Order Date'])
    if df.empty:
        st.error('Không có ngày đặt hàng hợp lệ.'); st.stop()
    if invalid: st.warning(f'Bỏ {invalid} dòng có ngày đặt hàng không hợp lệ.')
    st.markdown('**BỘ LỌC**')
    filtered = df
    for column, label in [('Region','Khu vực'),('Factory','Nhà máy'),('Product Name','Sản phẩm'),('Ship Mode','Phương thức vận chuyển')]:
        options = sorted(df[column].dropna().astype(str).unique())
        selected = st.multiselect(label, options, default=[], placeholder='Tất cả', key=column)
        if selected: filtered = filtered[filtered[column].isin(selected)]
    end = df['Order Date'].max().normalize()
    period = st.radio('Khoảng thời gian', ['3 tháng','6 tháng','12 tháng','24 tháng','Tất cả'], index=4)
    n = {'3 tháng':3,'6 tháng':6,'12 tháng':12,'24 tháng':24}.get(period)
    if n:
        start = (end.to_period('M') - (n-1)).start_time
        previous_start = (start.to_period('M') - n).start_time
    else:
        start = df['Order Date'].min().normalize(); previous_start = None
    current = filtered[(filtered['Order Date'] >= start) & (filtered['Order Date'] < end + pd.Timedelta(days=1))]
    previous = filtered[(filtered['Order Date'] >= previous_start) & (filtered['Order Date'] < start)] if previous_start is not None else None
    st.caption(f'Dữ liệu đến {end:%d/%m/%Y}')

st.title('Tổng quan chuỗi cung ứng')
st.caption(f'{start:%d/%m/%Y} – {end:%d/%m/%Y} | {len(current):,} dòng dữ liệu | Dữ liệu lịch sử')
st.download_button('Xuất CSV', current.to_csv(index=False).encode('utf-8-sig'), 'supply_chain_filtered.csv', 'text/csv', icon=':material/download:')
if current.empty:
    st.warning('Không có dữ liệu phù hợp với bộ lọc.'); st.stop()
if current[['Sales','Cost','Gross Profit','Units']].isna().any().any():
    st.warning('Một số giá trị số bị thiếu hoặc không hợp lệ; phép tổng bỏ qua chúng.')

@st.fragment(parallel=True)
def kpi(key, label, current, previous):
    with st.skeleton(height=186):
        v = metrics(current)[key]
        m = monthly(current)
        trend = (m['Gross Profit']/m['Sales'].where(m['Sales'] != 0)*100 if key == 'Margin' else m[key]).dropna().tolist()
        delta = None
        if previous is not None and not previous.empty:
            p = metrics(previous)[key]
            if v is not None and p is not None:
                if key == 'Margin': delta = f'{v-p:+.2f} điểm %'
                elif p != 0: delta = f'{(v-p)/abs(p)*100:+.1f}%'
        st.metric(label, 'N/A' if v is None else (f'{v:.1f}%' if key == 'Margin' else money(v)), delta, delta_color='off' if key=='Cost' else 'normal', chart_data=trend or None, chart_type='area', border=True, height=186)

@st.fragment(parallel=True)
def trend_card(d):
    with st.container(border=True):
        card('Xu hướng tài chính','Doanh thu, chi phí và lợi nhuận theo tháng đặt hàng')
        with st.skeleton(height=320):
            m = monthly(d)
            render({'tooltip':{'trigger':'axis'},'legend':{'top':0},'grid':{'top':40,'bottom':32,'left':70,'right':20},'xAxis':{'type':'category','data':m.index.astype(str).tolist()},'yAxis':{'type':'value'},'series':[{'name':label,'type':'line','data':m[key].tolist(),'smooth':False,'showSymbol':False} for key,label in METRICS[:3]]},320,'financial_trend')

@st.fragment(parallel=True)
def bridge_card(d):
    with st.container(border=True):
        card('Cơ cấu doanh thu – chi phí','Waterfall đối chiếu lợi nhuận gộp')
        with st.skeleton(height=320):
            v = metrics(d); sales,cost,profit = v['Sales'],v['Cost'],v['Gross Profit']; difference = sales-cost-profit
            if abs(difference)>0.01 or min(sales,cost,profit)<0:
                st.warning('Không thỏa doanh thu − chi phí = lợi nhuận gộp hoặc có tổng âm; hiển thị các giá trị gốc.')
                series=[{'type':'bar','data':[sales,cost,profit]}]
            else:
                series=[{'type':'bar','stack':'total','silent':True,'itemStyle':{'color':'transparent'},'data':[0,profit,0]},{'type':'bar','stack':'total','data':[{'value':sales,'itemStyle':{'color':COLORS[0]}},{'value':cost,'itemStyle':{'color':COLORS[2]}},{'value':profit,'itemStyle':{'color':COLORS[1]}}],'label':{'show':True,'position':'top'}}]
            render({'tooltip':{'trigger':'axis'},'grid':{'top':35,'left':65,'bottom':35,'right':15},'xAxis':{'type':'category','data':['Doanh thu','Chi phí','Lợi nhuận']},'yAxis':{'type':'value'},'series':series},320,'financial_bridge')

@st.fragment(parallel=True)
def heatmap_card(d):
    with st.container(border=True):
        card('Heatmap sản lượng bán','Tổng Units theo ngày trong tuần và tháng đặt hàng')
        with st.skeleton(height=260):
            x=d.assign(weekday=d['Order Date'].dt.dayofweek, month=d['Order Date'].dt.month)
            p=x.groupby(['weekday','month'])['Units'].sum()
            vals=[[m-1,w,float(p.get((w,m),0))] for w in range(7) for m in range(1,13)]
            render({'tooltip':{'position':'top'},'grid':{'top':12,'bottom':60,'left':55,'right':20},'xAxis':{'type':'category','data':[f'T{i}' for i in range(1,13)]},'yAxis':{'type':'category','data':['T2','T3','T4','T5','T6','T7','CN'],'inverse':True},'visualMap':{'min':min(0,min(v[2] for v in vals)),'max':max(1,max(v[2] for v in vals)),'orient':'horizontal','left':'center','bottom':0,'inRange':{'color':['#25274A','#6558D3','#C1B8FF']}},'series':[{'type':'heatmap','data':vals}]},260,'units_heatmap')

@st.fragment
def factory_drilldown(d):
    mix, table = st.columns([2,3])
    g=d.groupby('Factory')['Gross Profit'].sum().sort_values(ascending=False)
    names=g.index.astype(str).tolist()
    selected=[]
    with mix.container(border=True):
        card('Lợi nhuận theo nhà máy','Chọn nhà máy trên biểu đồ để lọc bảng sản phẩm')
        if g.empty:
            st.info('Không có dữ liệu nhà máy.')
        else:
            if (g>=0).all() and g.sum()>0:
                series={'type':'pie','radius':['52%','74%'],'selectedMode':'single','data':[{'name':str(k),'value':float(v)} for k,v in g.items()],'label':{'show':False}}
                option={'tooltip':{'trigger':'item'},'legend':{'bottom':0,'type':'scroll'},'series':[series]}
            else:
                option={'tooltip':{},'xAxis':{'type':'category','data':names},'yAxis':{'type':'value'},'series':[{'type':'bar','selectedMode':'single','data':g.tolist()}]}
            event=render(option,360,'factory_profit',True)
            selected=[names[i] for group in event.selection.selected for i in group['data_indices'] if 0<=i<len(names)]
    with table.container(border=True):
        card('Top 10 sản phẩm theo lợi nhuận', ', '.join(selected) if selected else 'Tất cả nhà máy')
        sub=d[d['Factory'].astype(str).isin(selected)] if selected else d
        t=sub.groupby('Product Name')[['Sales','Cost','Gross Profit','Units']].sum()
        t['Margin %']=t['Gross Profit']/t['Sales'].where(t['Sales']!=0)*100
        t=t.nlargest(10,'Gross Profit').reset_index()
        st.dataframe(t,hide_index=True,height=360,column_config={'Product Name':'Sản phẩm','Sales':st.column_config.NumberColumn('Doanh thu',format='$ %.2f'),'Cost':st.column_config.NumberColumn('Chi phí',format='$ %.2f'),'Gross Profit':st.column_config.NumberColumn('Lợi nhuận',format='$ %.2f'),'Units':'Sản lượng','Margin %':st.column_config.NumberColumn('Biên LN (%)',format='%.1f')})

st.subheader('Hiệu quả kinh doanh')
for col,(key,label) in zip(st.columns(4),METRICS):
    with col: kpi(key,label,current,previous)
a,b=st.columns([3,2])
with a: trend_card(current)
with b: bridge_card(current)
heatmap_card(current)
factory_drilldown(current)
st.caption('Cost là chi phí theo dữ liệu nguồn, chưa xác nhận bao gồm vận chuyển. Units là lượng bán, không phải sản lượng sản xuất thực tế. Ký hiệu $ giả định dữ liệu dùng USD; hãy xác nhận đơn vị nguồn.')
