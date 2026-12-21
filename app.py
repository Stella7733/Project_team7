import re
from html import escape as _escape

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from dashboard_data import (load_data, select_batch, at_time, snapshot, batch_info,
    status_at, paa_history, standardized_now, online_history, event_history,
    format_value, STRATEGIES, STATES, PAA_LCL, PAA_UCL)


# 숫자와 바로 뒤 단위·단어가 다른 줄로 떨어지지 않도록 사이 공백을 줄바꿈 없는 공백으로 바꿈
# 예) "1,800 초과", "7.0 L/h", "63.2h 주의", "24.84 °C", "59 h"
_NUM_GAP = re.compile(r"(\d[\d,.]*[A-Za-z°%/]*) +(?=\S)")


def nb(text):
    return _NUM_GAP.sub("\\1\u00a0", str(text))


def escape(text):
    return _escape(nb(text))

st.set_page_config(page_title="페니실린 공정 | 운전자 대시보드", page_icon="🧪",
                   layout="wide", initial_sidebar_state="expanded")

COLORS = {"정상": "#23856B", "주의": "#D58A19", "경보": "#D34C48",
          "종료": "#8996A3", "관찰 중": "#23856B", "추가 점검": "#D34C48",
          "미적용": "#8996A3", "판정 없음": "#8996A3",
          "기준 아래 (경보 아님)": "#D58A19", "한계 밖 (경보 아님)": "#D58A19"}
ICONS = {"정상":"●", "주의":"▲", "경보":"×", "종료":"■", "관찰 중":"●",
         "추가 점검":"×", "미적용":"–", "판정 없음":"–"}
EMOJI = {"정상":"🟢", "주의":"🟠", "경보":"🔴", "종료":"⚪"}
PAGES = ["전체 배치 현황", "배치 상세", "현장 운전 모니터링"]

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700;900&display=swap');
html, body, [class*="css"], .stApp, .stApp button, .stApp input, .stApp select, .stApp textarea,
.stMarkdown, [data-testid="stSidebar"] {font-family:'Noto Sans KR', 'Malgun Gothic', Arial, sans-serif !important;}
.stApp {color:#182C3B;}
/* 한글 줄바꿈: 글자 단위가 아니라 띄어쓰기 기준으로 (칸보다 긴 한 단어만 예외적으로 끊음) */
.stApp, .stApp p, .stApp div, .stApp span, .stApp label, .stApp button, .stApp li, .stApp td, .stApp th,
.stApp h1, .stApp h2, .stApp h3 {word-break:keep-all; overflow-wrap:break-word;}
.block-container {padding-top: 2.2rem; padding-bottom: 2.5rem; padding-left:2.6rem; padding-right:2.6rem; max-width: 1900px;}
h1 {font-size: 2.35rem !important; font-weight:800 !important; letter-spacing:-.03em; line-height:1.45 !important; padding:.2rem 0 0 !important;}
h2 {font-size: 1.55rem !important; font-weight:750 !important; letter-spacing:-.02em; line-height:1.45 !important; padding:.1rem 0 .2rem !important;}
h3 {font-size: 1.3rem !important; font-weight:700 !important;}
[data-testid="stHeaderActionElements"], h1 a, h2 a, h3 a {display:none !important;}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {color:#526574 !important; font-size:1rem;}
[data-testid="stSidebar"] {border-right:1px solid #DDE5EB; background:#fff; min-width:330px !important; max-width:330px !important;}
[data-testid="stSidebarHeader"] {height:2.2rem; padding-top:.6rem; padding-bottom:0;}
[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {padding-top:.4rem;}
.st-key-steps, .st-key-jumps {flex-wrap:wrap !important;}
.block-container h1 + div, .stMainBlockContainer [data-testid="stCaptionContainer"] {margin-top:.15rem;}
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {font-size:1rem; font-weight:600; color:#30485A;}
[data-testid="stSidebar"] [role="radiogroup"] label p {font-size:1.12rem;}
[data-testid="stSidebar"] hr {margin:.6rem 0;}
.side-title {font-size:1.5rem;font-weight:800;color:#182C3B;margin:0;letter-spacing:-.02em;}
.side-cap {font-size:1rem;color:#526574;margin:.2rem 0 0;}
.hourval {font-size:1.65rem;font-weight:800;color:#176B78;line-height:1.4;margin:.1rem 0 .3rem;}
[class*="st-key-step_"] button, [class*="st-key-jump_"] button {min-height:2.1rem !important; padding:.15rem .7rem !important;
  font-size:.95rem !important; border-radius:8px; border-color:#C9D5DE;}
[class*="st-key-jump_"] button p {font-size:.88rem !important;}
div.stButton > button {min-height: 2.85rem; padding: .3rem .6rem; border-radius:8px; border-color:#C9D5DE; color:#182C3B;}
div.stButton > button p {font-size:1.1rem; font-weight:600;}
div.stButton > button:hover {border-color:#176B78; color:#176B78;}
div.stButton > button[kind="primary"], div.stButton > button[data-testid="stBaseButton-primary"] {color:#fff; background:#176B78; border-color:#176B78;}
div.stButton > button[data-testid="stBaseButton-primary"]:hover {background:#125862; color:#fff;}
[class*="st-key-box_"] {background:#fff; border:1px solid #DDE5EB !important; border-radius:12px !important; padding:1.15rem 1.25rem !important;}
.signal-card {border:1px solid #DDE5EB; border-top: 5px solid var(--accent);
background:#fff;border-radius:10px;padding:12px 14px;min-height:132px;}
.signal-name {color:#526574;font-size:.95rem;font-weight:600;}
.signal-state {font-size:1.32rem;font-weight:800;color:var(--accent);margin:4px 0;}
.signal-val {font-size:.95rem;color:#182C3B;overflow-wrap:break-word;}
.kpi {border:1px solid #DDE5EB;background:#fff;border-radius:10px;padding:14px 16px;min-height:112px;}
.kpi-name {font-size:1rem;font-weight:600;color:#526574;}
.kpi-value {font-size:2rem;line-height:1.45;font-weight:750;margin:4px 0;overflow-wrap:break-word;}
.kpi-note {font-size:.94rem;color:#526574;overflow-wrap:break-word;}
/* 현장 운전 모니터링 상단 KPI: 텍스트 길이와 관계없이 같은 높이로 고정 */
.kpi-fixed {height:150px;min-height:150px;overflow:hidden;display:flex;flex-direction:column;}
.kpi-fixed .kpi-value {white-space:nowrap;overflow:hidden;text-overflow:ellipsis;flex:none;font-size:clamp(1.35rem,1.75vw,2rem) !important;}
.kpi-fixed.kpi-compact .kpi-value {font-size:clamp(.95rem,1.05vw,1.25rem) !important;}
.kpi-fixed.kpi-compact .kpi-value {white-space:normal;display:-webkit-box;-webkit-box-orient:vertical;
  -webkit-line-clamp:2;line-height:1.4;}
.kpi-fixed .kpi-note {display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden;}
.kpi-fixed.kpi-compact .kpi-note {-webkit-line-clamp:1;}
.group-label {font-size:.94rem;font-weight:750;color:#526574;padding:.55rem 0 .3rem;}
.dot {width:11px;height:11px;border-radius:6px;display:inline-block;vertical-align:middle;margin-right:4px;}
.legend-line {font-size:1rem;color:#526574;margin:.25rem 0 .1rem;}
.big-num {font-size:1.9rem;font-weight:700;line-height:1.4;margin:.1rem 0 .5rem;}
.klist-it {padding:9px 0;border-bottom:1px solid #E8EEF3;}
.klist-it b {font-weight:650;font-size:1.05rem;}
.klist-it span {float:right;font-weight:750;font-size:1.05rem;}
.klist-it div {font-size:.88rem;color:#526574;}
.sigt {font-weight:700;font-size:1.06rem;margin:.6rem 0 .1rem;}
[class*="st-key-batch_"] button {min-height:2.3rem !important; padding:0 !important; font-weight:600;}
[class*="st-key-batch_"] button p {font-size:.95rem !important;}
[class*="st-key-batch_"] button p::before {content:""; width:11px; height:11px; border-radius:6px;
  display:inline-block; margin-right:6px; vertical-align:middle; position:relative; top:-1px; background:var(--dot,#8996A3);}
[data-testid="stExpander"] details {border-color:#DDE5EB; border-radius:10px; background:#fff;}
[data-testid="stExpander"] summary p {font-size:1rem; font-weight:600; color:#30485A;}
</style>
""", unsafe_allow_html=True)


@st.cache_data(show_spinner="공정 데이터를 불러오는 중...")
def get_data():
    return load_data()


FONT = "Noto Sans KR, Malgun Gothic, Arial, sans-serif"
# 발표 시연본과 같은 주요 시점 바로가기 (해당 배치에서만 표시)
JUMPS = {9: [(19,"19h 온도 주의"),(64,"64h PAA 주의·감량"),(88,"88h UCL 초과"),(122,"122h 배기가스 경보"),(252,"252h 종료")],
         57: [(100,"100h 정상 운전"),(180,"180h 생산기"),(222,"222h 온도 주의"),(234,"234h 종료"),(240,"240h 종료 후")],
         94: [(21,"21h 배기가스 경보"),(64,"64h PAA 주의·온도 경보"),(112,"112h PAA 경보"),(160,"160h 다중 경보"),(230,"230h 종료")]}


def kpi(label, value, note="", color="#182C3B", compact=False, fixed=False):
    size = "1.25rem" if compact else "2rem"
    cls = "kpi kpi-fixed" + (" kpi-compact" if compact else "") if fixed else "kpi"
    tip = f' title="{escape(str(value))} · {escape(str(note))}"' if fixed else ""
    st.markdown(f'<div class="{cls}"{tip}><div class="kpi-name">{escape(str(label))}</div>'
                f'<div class="kpi-value" style="color:{color};font-size:{size}">{escape(str(value))}</div>'
                f'<div class="kpi-note">{escape(str(note))}</div></div>', unsafe_allow_html=True)


def dot_legend(states):
    st.markdown('<div class="legend-line">' + "&nbsp;&nbsp;&nbsp;".join(
        f'<span class="dot" style="background:{COLORS.get(s,"#8996A3")}"></span>{escape(s)}' for s in states)
        + '</div>', unsafe_allow_html=True)


def signal_card(row):
    color = COLORS.get(row["상태"], "#8996A3")
    st.markdown(f'<div class="signal-card" style="--accent:{color}">'
                f'<div class="signal-name">{escape(row["신호"])}</div>'
                f'<div class="signal-state">{escape(row["상태_표시"])}</div>'
                f'<div class="signal-val">{escape(str(row["값_표시"]))}</div></div>',
                unsafe_allow_html=True)


def chart_style(fig, height, xlabel=None, ylabel=None, legend=True):
    fig.update_layout(height=height, margin=dict(l=10,r=20,t=16,b=10),
                      paper_bgcolor="#fff", plot_bgcolor="#fff",
                      font=dict(family=FONT,color="#30485A",size=14),
                      hovermode="closest", showlegend=legend,
                      hoverlabel=dict(font=dict(family=FONT)),
                      legend=dict(orientation="h", yanchor="bottom",y=1.02,x=0),
                      xaxis=dict(title=xlabel, showgrid=True, gridcolor="#F0F3F6", zeroline=False,
                                 showline=True, linecolor="#DDE5EB", mirror=True,
                                 tickfont=dict(color="#526574")),
                      yaxis=dict(title=ylabel, showgrid=True, gridcolor="#E8EEF3", zeroline=False,
                                 showline=True, linecolor="#DDE5EB", mirror=True,
                                 tickfont=dict(color="#526574")))
    return fig


def plot(fig, key):
    st.plotly_chart(fig, key=key,  # 1.50·1.68 모두 기본값이 가로폭 채움
                    config={"displaylogo":False,"scrollZoom":False,
                            "modeBarButtonsToRemove":["lasso2d","select2d"]})


def set_page(page):
    st.session_state.page = page


def set_batch(batch):
    st.session_state.batch = int(batch)


def set_hour(hour):
    st.session_state.hour = max(1, min(290, int(hour)))


def step_hour(delta):
    set_hour(st.session_state.hour + delta)


def page_buttons():
    a,b,c = st.columns([1,1,1.45])
    for col, name in zip((a,b,c), PAGES):
        with col:
            st.button(name, key=f"nav_{name}", width="stretch",
                      type="primary" if st.session_state.page==name else "secondary",
                      on_click=set_page, args=(name,))


def status_table(signals, key):
    if signals.empty:
        st.info("선택한 시점에 운전 신호가 없습니다. 종료 전 시점으로 이동하면 확인할 수 있습니다.")
        return
    cols = st.columns(len(signals))
    for col, (_, row) in zip(cols, signals.iterrows()):
        with col:
            signal_card(row)
    with st.expander("신호별 판정 기준 · 점검 방향"):
        st.dataframe(signals[["신호","상태","값_표시","기준","할일"]],
                     hide_index=True, width="stretch", key=key,
                     column_config={"값_표시":"현재 값","할일":"점검 방향"})


def overview_page(data, batch, hour):
    snap = snapshot(data,hour)
    counts = snap["현재상태"].value_counts()
    for col, state in zip(st.columns(4, gap="medium"), STATES):
        with col:
            kpi(f"{ICONS[state]} {state}", f"{counts.get(state,0)}개", "전체 100개 배치 기준", COLORS[state])
    st.write("")
    # 배치 버튼 앞의 상태 점 색상 (버튼 key 기반 CSS)
    rules = []
    for state in STATES:
        keys = snap.loc[snap["현재상태"].eq(state), "batch_id"].astype(int)
        if len(keys):
            rules.append(",".join(f".st-key-batch_{b} button p" for b in keys) + f"{{--dot:{COLORS[state]}}}")
    st.markdown(f"<style>{''.join(rules)}</style>", unsafe_allow_html=True)
    left,right = st.columns([2.4,1],gap="medium")
    with left:
        with st.container(border=True, key="box_map"):
            st.subheader("전체 배치 지도")
            f1,f2 = st.columns(2)
            with f1:
                strat = st.pills("운전 전략",STRATEGIES,selection_mode="multi",default=STRATEGIES,key="strategy_filter")
            with f2:
                states = st.pills("현재 상태",STATES,selection_mode="multi",default=STATES,key="state_filter")
            strat, states = list(strat or []), list(states or [])
            shown = snap[snap["전략"].isin(strat)&snap["현재상태"].isin(states)]
            st.markdown(f'<div class="legend-line">{len(shown)} / 100개 표시 · ' + "&nbsp;&nbsp;".join(
                f'<span class="dot" style="background:{COLORS[s]}"></span>{s}' for s in STATES)
                + ' · 배치 버튼을 클릭해 선택</div>', unsafe_allow_html=True)
            if shown.empty:
                st.info("필터 조건에 맞는 배치가 없습니다.")
            for strategy in STRATEGIES:
                subset=snap[snap["전략"].eq(strategy)]
                if strategy not in strat or subset.empty:
                    continue
                st.markdown(f'<div class="group-label">{escape(strategy)} · Batch {subset.batch_id.min():02d}–{subset.batch_id.max():02d}</div>',
                            unsafe_allow_html=True)
                for _, group in subset.groupby((subset["batch_id"]-1)//10):
                    cols = st.columns(10,gap="small")
                    for col, (_,row) in zip(cols,group.iterrows()):
                        bid=int(row["batch_id"])
                        if row["현재상태"] not in states:
                            col.markdown('<div style="text-align:center;color:#526574;line-height:2.3rem">—</div>',
                                         unsafe_allow_html=True)
                            continue
                        col.button(f'{bid:02d}',
                                   key=f"batch_{bid}",width="stretch",
                                   type="primary" if bid==batch else "secondary",
                                   help=f'Batch {bid:02d} · {row["현재상태"]} · {row["원인"]}',
                                   on_click=set_batch,args=(bid,))
    with right:
        with st.container(border=True, key="box_sel"):
            row,end,phase = batch_info(data,batch,hour)
            state=row["현재상태"]
            st.subheader(f"Batch {batch:02d} · {row['전략']}")
            kpi("현재 상태", f"{ICONS[state]} {state}", phase, COLORS[state])
            st.markdown(f'<div style="margin-top:.8rem"><div class="legend-line">경보 누적</div>'
                        f'<div class="big-num">{escape(str(row["경보누적_h"]))} h</div>'
                        f'<div class="legend-line">원인: {escape(str(row["원인"]))}</div></div>',
                        unsafe_allow_html=True)
            if state=="종료":
                st.info(f"{end}h에 종료 · 종료 시각 이하로 이동하면 운전 기록이 표시됩니다.")
            st.button("선택 배치 상세 보기",key="overview_detail",on_click=set_page,
                      args=(PAGES[1],),width="stretch",type="primary")
            st.button("현장 운전 모니터링",key="overview_d01",on_click=set_page,
                      args=(PAGES[2],),width="stretch")
        with st.container(border=True, key="box_kpi"):
            st.subheader("선택 배치 KPI")
            signals=status_at(data,batch,hour)
            if signals.empty:
                st.caption("현재 시점 운전 데이터 없음")
            items=[]
            for _,r in signals.iterrows():
                color=COLORS.get(r["상태"],"#8996A3")
                items.append(f'<div class="klist-it"><b>{escape(r["신호"])}</b>'
                             f'<span style="color:{color}">{escape(r["상태_표시"])}</span>'
                             f'<div>{escape(str(r["값_표시"]))}</div></div>')
            if items:
                st.markdown("".join(items), unsafe_allow_html=True)


def paa_chart(data,batch,hour):
    frame=paa_history(data,batch,hour)
    valid=frame.dropna(subset=["표시_PAA"])
    ymax=max([2000]+valid["표시_PAA"].tolist())*1.08
    fig=go.Figure()
    fig.add_hrect(y0=PAA_LCL,y1=PAA_UCL,fillcolor="#B9E6D7",opacity=.4,line_width=0,layer="below")
    fig.add_hline(y=PAA_LCL,line_dash="dot",line_color="#23856B",line_width=1.5,
                  annotation_text="LCL 600",annotation_position="bottom left",
                  annotation_font=dict(color="#23856B",size=14))
    fig.add_hline(y=PAA_UCL,line_dash="dot",line_color="#D34C48",line_width=1.5,
                  annotation_text="UCL 1,800",annotation_position="top left",
                  annotation_font=dict(color="#D34C48",size=14))
    if frame["P90"].notna().any():
        fig.add_trace(go.Scatter(x=frame["t_h"],y=frame["P90"],name="주의선 (P90)",
                                 mode="lines",line=dict(color="#D58A19",width=2,dash="dash",shape="hv"),
                                 hovertemplate="%{x}h · P90 %{y:,.1f}<extra></extra>"))
    if not valid.empty:
        fig.add_trace(go.Scatter(x=valid["t_h"],y=valid["표시_PAA"],
                                 mode="lines+markers",name="PAA 실측 (도착분)",
                                 line=dict(color="#176B78",width=2.5),
                                 marker=dict(size=10,color="#176B78"), customdata=valid["실측도착시각"]-.8,
                                 hovertemplate="측정 구간 %{x}h<br>PAA %{y:,.1f} mg/L<br>결과 도착 %{customdata:.1f}h<extra></extra>"))
    fig.add_vline(x=hour,line_dash="dash",line_color="#8996A3",
                  annotation_text=f"현재 {hour}h",annotation_position="top right",
                  annotation_font=dict(color="#526574",size=14))
    if valid.empty:
        fig.add_annotation(x=.5,y=.92,xref="paper",yref="paper",text="아직 도착한 PAA 측정 결과 없음",
                           showarrow=False,font=dict(size=16,color="#526574"))
    chart_style(fig,360,"공정 시간 (h)","PAA (mg/L)",False)
    fig.update_xaxes(range=[0,max(hour+5,10)])
    fig.update_yaxes(range=[0,ymax],tickformat=",")
    return fig


def now_chart(frame):
    n=len(frame)
    fig=go.Figure()
    fig.add_vrect(x0=-3,x1=3,fillcolor="#D5EFE6",opacity=.65,line_width=0,layer="below")
    for v in [-5,-3,0,3,5]:
        fig.add_vline(x=v,line_color="#A4B0BA" if v==0 else "#8996A3",line_dash="dot",line_width=1)
    for state in frame["상태"].unique():
        d=frame[frame["상태"].eq(state)]
        fig.add_trace(go.Scatter(x=d["표시이탈도"],y=d["변수"],mode="markers+text",name=state,
                                 text=[format_value(v,x) for v,x in zip(d["변수"],d["값"])],
                                 textposition="top right",textfont=dict(size=13,color="#30485A"),
                                 marker=dict(size=18,color=COLORS.get(state,"#8996A3")),
                                 customdata=np.column_stack([d["값"],d["하한"],d["상한"],d["이탈도"]]),
                                 hovertemplate="%{y}<br>값 %{customdata[0]:.4f}<br>하한 %{customdata[1]:.4f}<br>상한 %{customdata[2]:.4f}<br>이탈도 %{customdata[3]:.2f}<extra></extra>"))
    chart_style(fig,n*44+70,"표준화 이탈도 (관리 한계 ±3)",None,False)
    fig.update_xaxes(range=[-5.5,5.5],tickvals=[-5,-3,0,3,5],showgrid=False)
    fig.update_yaxes(categoryorder="array",categoryarray=frame["변수"].tolist(),autorange="reversed",
                     gridcolor="#EEF2F5",tickfont=dict(size=15,color="#182C3B"),ticksuffix="  ")
    return fig


def field_page(data,batch,hour):
    row,end,phase=batch_info(data,batch,hour)
    d01=at_time(data["d01"],batch,hour)
    c1,c2,c3,c4=st.columns([0.8,1,1,2.2],gap="medium")
    with c1: kpi("선택 배치",f"{batch:02d}",row["전략"],fixed=True)
    if d01.empty:
        with c2: kpi("최근 도착 PAA (mg/L)","—","현재 시점 데이터 없음",fixed=True)
        with c3: kpi("공정 상태","종료",f"{end}h 종료",COLORS["종료"],fixed=True)
        with c4: kpi("PAA 감량 안내","—","종료 시점 이전 기록을 확인하세요.",compact=True,fixed=True)
        st.info(f"배치 {batch:02d}은 {end}h에 종료되었습니다. 아래 관리도는 종료까지의 기록입니다.")
    else:
        d=d01.iloc[0]
        val=d["PAA_도착최근"]
        note=(f"측정 {d['PAA_측정시각']:.1f}h" if pd.notna(d["PAA_측정시각"]) else "측정 결과 도착 전")
        with c2: kpi("최근 도착 PAA (mg/L)","—" if pd.isna(val) else f"{val:,.0f}",note,fixed=True)
        with c3: kpi("공정 상태",d["진단상태"],d["진단근거"],COLORS.get(d["진단상태"],"#8996A3"),fixed=True)
        with c4: kpi("PAA 감량 안내",d["감량안내"] if pd.notna(d["감량안내"]) else "—",
                     "원본 진단 기준 · 첫 주의 1회, 재감량 없음",compact=True,fixed=True)
    st.write("")
    with st.container(border=True, key="box_paa"):
        st.subheader("PAA 관리도")
        st.caption("측정 결과 도착분만 표시 · 관리 구간 600–1,800 mg/L · 비 APC 배치의 시간별 P90 주의선")
        plot(paa_chart(data,batch,hour),"paa")
        st.markdown('<div class="legend-line"><span style="color:#176B78;font-weight:700">━ PAA 실측 (도착분)</span>'
                    '&nbsp;&nbsp;&nbsp;<span style="color:#D58A19;font-weight:700">╍ 주의선 (P90)</span>'
                    '&nbsp;&nbsp;&nbsp;<span style="color:#23856B">▬ 관리 구간 600–1,800</span></div>',
                    unsafe_allow_html=True)
    with st.container(border=True, key="box_now"):
        st.subheader("온라인 신호 요약 (1h 평균)")
        st.caption("±3은 표준화한 관리 한계 · 빨강은 경보, 주황은 한계 이탈이지만 경보 조건 미충족 · 표시 위치 ±5 제한")
        frame=standardized_now(data,batch,hour)
        if frame.empty:
            st.caption("현재 시점에 해당하는 온라인 신호가 없습니다.")
        else:
            dot_legend(list(dict.fromkeys(frame["상태"])))
            plot(now_chart(frame),"now")
            with st.expander("온라인 신호 수치 · 관리 한계"):
                table=frame[["변수","값","하한","상한","이탈도","상태"]].copy()
                table["이탈도"]=table["이탈도"].round(3)
                for col in ["값","하한","상한"]:
                    table[col]=[format_value(v,x) for v,x in zip(table["변수"],table[col])]
                # 상태 글자색 = 그래프 점 색
                # 이탈도 왼쪽 정렬: Streamlit 1.51 이상은 alignment 옵션 사용,
                # 그 이전 버전(Python 3.9 환경 등)은 문자열로 바꿔 왼쪽 정렬
                try:
                    dev_col=st.column_config.NumberColumn("이탈도",format="%.3f",alignment="left")
                except TypeError:
                    table["이탈도"]=table["이탈도"].map(lambda v:"" if pd.isna(v) else f"{v:.3f}")
                    dev_col=st.column_config.TextColumn("이탈도")
                styled=table.style.map(lambda v:f"color:{COLORS.get(v,'#8996A3')};font-weight:700",
                                       subset=["상태"])
                st.dataframe(styled,hide_index=True,width="stretch",column_config={"이탈도":dev_col})
    if not d01.empty:
        st.caption(nb(f"원본 점검 방향: {d01.iloc[0]['점검방향']}"))


def online_chart(frame,hour):
    frame=frame.sort_values("t_h")
    fig=go.Figure()
    x=frame["t_h"]
    if frame["상한"].notna().any():
        fig.add_trace(go.Scatter(x=x,y=frame["상한"],mode="lines",name="상한",
                                 line=dict(color="#9CBEB3",width=1),hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=x,y=frame["하한"],mode="lines",name="관리 구간",
                                 fill="tonexty",fillcolor="rgba(157,215,193,.32)",
                                 line=dict(color="#9CBEB3",width=1),hoverinfo="skip"))
    else:
        fig.add_trace(go.Scatter(x=x,y=frame["하한"],mode="lines",name="하한",
                                 line=dict(color="#8996A3",dash="dot",width=1.5)))
    fig.add_trace(go.Scatter(x=x,y=frame["값"],mode="lines",name="실측 (1h 평균)",
                             line=dict(color="#176B78",width=2),
                             hovertemplate="%{x}h · %{y:.4f}<extra></extra>"))
    raw=frame["값"].lt(frame["하한"])|frame["값"].gt(frame["상한"])
    # The pH group's base-feed signal is a supporting indicator, not an independent breach line.
    if frame["신호코드"].iloc[0]!="염기":
        out=raw|raw.shift(1,fill_value=False)|raw.shift(-1,fill_value=False)
        if out.any():
            fig.add_trace(go.Scatter(x=x,y=frame["값"].where(out),mode="lines",name="한계 밖 구간",
                                     line=dict(color="#D58A19",width=2.6),connectgaps=False,hoverinfo="skip"))
    alarms=frame[frame["경보_02"].eq(1)]
    if not alarms.empty:
        fig.add_trace(go.Scatter(x=alarms["t_h"],y=alarms["값"],mode="markers",name="경보",
                                 marker=dict(size=7,color="#D34C48"),
                                 hovertemplate="%{x}h · 경보 · %{y:.4f}<extra></extra>"))
    chart_style(fig,220,"시간 (h)",None,False)
    fig.update_layout(margin=dict(l=10,r=16,t=8,b=6))
    fig.add_vline(x=hour,line_color="#8996A3",line_dash="dot")
    fig.update_xaxes(range=[0,max(5,hour+3)])
    return fig


def penicillin_chart(data,batch,hour):
    frame=select_batch(data["series"],batch)
    frame=frame[frame["t_h"].le(hour)].dropna(subset=["페니실린_gL"]).sort_values("t_h")
    fig=go.Figure(go.Scatter(x=frame["t_h"],y=frame["페니실린_gL"],mode="lines+markers",
                             name="페니실린 실측",line=dict(color="#176B78",width=2.5),
                             marker=dict(size=5),hovertemplate="%{x}h · %{y:.2f} g/L<extra></extra>"))
    chart_style(fig,290,"시간 (h)","g/L",False)
    fig.update_xaxes(range=[0,max(5,hour+3)])
    ymax=frame["페니실린_gL"].max() if not frame.empty else 0
    fig.update_yaxes(range=[0,(ymax*1.1) or 1])
    if frame.empty:
        fig.add_annotation(x=.5,y=.5,xref="paper",yref="paper",text="도착한 페니실린 측정 결과 없음",
                           showarrow=False,font=dict(size=16,color="#526574"))
    return fig


def detail_page(data,batch,hour):
    row,end,phase=batch_info(data,batch,hour)
    if row["현재상태"]=="종료":
        st.info(f"배치 {batch:02d}은 {end}h에 종료되었습니다. 과거 기록은 전체 그래프 보기에서 확인하세요.")
    st.subheader("지금 신호 상태")
    status_table(status_at(data,batch,hour),"detail_status")
    st.write("")
    left,right=st.columns([1.3,1],gap="medium")
    with left:
        with st.container(border=True, key="box_online"):
            st.subheader("온라인 신호 추이")
            graph_mode=st.radio("그래프 보기",["한계 밖만","전체"],horizontal=True,key="graph_mode",
                                label_visibility="collapsed")
            st.caption("1h 평균 · 음영: 관리 구간 · 청록: 실측 · 주황: 한계 밖 · 빨강: 경보")
            frame=online_history(data,batch,hour,graph_mode=="한계 밖만")
            if frame.empty:
                st.success("현재 시점에 표시할 한계 밖/경보 신호가 없습니다." if hour<=end else
                           "종료 후 현재 신호가 없습니다. 전체 보기로 과거 기록을 확인하세요.")
            else:
                for signal,group in frame.groupby("신호",sort=False):
                    st.markdown(f'<div class="sigt">{escape(str(signal))}</div>', unsafe_allow_html=True)
                    plot(online_chart(group,hour),f"online_{signal}")
    with right:
        with st.container(border=True, key="box_events"):
            st.subheader("경보·주의 이력")
            events=event_history(data,batch,hour)
            if events.empty:
                st.info("현재 시점까지 기록된 경보·주의 이력이 없습니다.")
            else:
                st.caption(f"진행 중 {sum(events['상태'].eq('진행 중'))}건 · 해소됨 {sum(events['상태'].eq('해소됨'))}건")
                styled=events.style.map(lambda v:"color:#D34C48;font-weight:700" if v=="진행 중"
                                        else "color:#526574;font-weight:700",subset=["상태"])
                st.dataframe(styled,hide_index=True,width="stretch",height=330,
                             column_config={"발생 (h)":st.column_config.NumberColumn(format="%.1f")})
                st.download_button("경보 이력 CSV 받기",events.to_csv(index=False).encode("utf-8-sig"),
                                   file_name=f"batch_{batch}_events_{hour}h.csv",mime="text/csv",width="stretch")
        with st.container(border=True, key="box_pen"):
            st.subheader("페니실린 농도")
            st.caption("원본 도착 시점 반영값 · 현재 시점까지만 표시")
            plot(penicillin_chart(data,batch,hour),"penicillin")


data=get_data()
if "batch" not in st.session_state: st.session_state.batch=94
if "hour" not in st.session_state: st.session_state.hour=146
if "page" not in st.session_state: st.session_state.page=PAGES[2]
strategy_of = (data["overview"].drop_duplicates("batch_id").set_index("batch_id")["전략"].to_dict())

with st.sidebar:
    st.markdown('<p class="side-title">페니실린 공정</p><p class="side-cap">IndPenSim · 100개 배치</p>',
                unsafe_allow_html=True)
    st.divider()
    st.radio("화면 이동",PAGES,key="page")
    st.divider()
    st.selectbox("배치 선택 (1~100)",list(range(1,101)),key="batch",
                 format_func=lambda n:f"Batch {n:02d} · {strategy_of.get(n,'')}")
    st.slider("현재 시점 (h)",min_value=1,max_value=290,step=1,key="hour")
    st.markdown(f'<div class="hourval">{st.session_state.hour}h</div>', unsafe_allow_html=True)
    with st.container(horizontal=True,gap="small",key="steps"):
        for delta in (-12,-1,1,12):
            st.button(f"{delta:+d}".replace("-","−"),key=f"step_{delta}",width="content",
                      on_click=step_hour,args=(delta,))
    jumps=JUMPS.get(st.session_state.batch,[])
    if jumps:
        with st.container(horizontal=True,gap="small",key="jumps"):
            for h,label in jumps:
                st.button(label,key=f"jump_{h}",width="content",on_click=set_hour,args=(h,))
    st.caption("배치와 시점은 세 화면에 공통 적용됩니다.")
    st.divider()
    st.caption("시뮬레이션 데이터 기반 재생형 모니터링입니다. 실제 생산 설비를 제어하거나 실시간으로 연결하지 않습니다.")

batch,hour,page=st.session_state.batch,st.session_state.hour,st.session_state.page
row,end,phase=batch_info(data,batch,hour)
st.title(page)
st.caption(nb(f"Batch {batch:02d}  ·  {row['전략']}  ·  현재 {hour}h  ·  {phase}"))
page_buttons()
st.write("")
if page==PAGES[0]:
    overview_page(data,batch,hour)
elif page==PAGES[1]:
    detail_page(data,batch,hour)
else:
    field_page(data,batch,hour)
