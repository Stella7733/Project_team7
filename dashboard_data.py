"""Original Tableau data and calculations, without a Tableau runtime."""
from pathlib import Path

import numpy as np
import pandas as pd

_HERE = Path(__file__).resolve().parent
DATA_DIR = _HERE / "data" if (_HERE / "data").exists() else _HERE
FILES = {
    "overview": "v2_overview.csv", "status": "v2_op_status.csv",
    "series": "v3_op_ts.csv", "online": "v6_online_long.csv",
    "events": "v2_events.csv", "d01": "v4_d01_ts.csv",
    "now": "v3_now.csv",
}
STRATEGIES = ["Recipe", "Operator", "APC", "Fault"]
STATES = ["정상", "주의", "경보", "종료"]
P90 = dict(enumerate([795.90,1129.26,1336.08,1379.46,1456.16,1500.76,
                     1522.73,1603.09,1650.84,1776.12,1949.15,2054.73,
                     2187.78,2219.40,1956.00,1802.35], 4))
PAA_LCL, PAA_UCL = 600, 1800


def load_data(data_dir=DATA_DIR):
    return {key: pd.read_csv(Path(data_dir) / file) for key, file in FILES.items()}


def select_batch(frame, batch):
    return frame.loc[frame["batch_id"].eq(batch)].copy()


def at_time(frame, batch, hour):
    return frame.loc[frame["batch_id"].eq(batch) & frame["t_h"].eq(hour)].copy()


def snapshot(data, hour):
    return data["overview"].loc[data["overview"]["t_h"].eq(hour)].sort_values("batch_id")


def batch_info(data, batch, hour):
    row = at_time(data["overview"], batch, hour).iloc[0]
    history = select_batch(data["overview"], batch)
    end = history.loc[history["현재상태"].ne("종료"), "t_h"].max()
    phase = ("P4 수확·종료" if row["현재상태"] == "종료" else
             "P1 초기 성장 (0~40h)" if hour <= 40 else
             "P2 전환·유가 공급 (40~120h)" if hour <= 120 else
             "P3 생산 (120h~)")
    return row, int(end), phase


def status_at(data, batch, hour):
    frame = at_time(data["status"], batch, hour)
    return frame.loc[frame["신호"].ne("질소")].sort_values("신호순서")


def paa_history(data, batch, hour):
    frame = select_batch(data["d01"], batch)
    frame = frame.loc[frame["t_h"].le(hour)].sort_values("t_h").copy()
    # Tableau meas_v: hide values until measurement result is available.
    frame["표시_PAA"] = frame["PAA_실측"].where(frame["실측도착시각"].sub(0.8).le(hour))
    frame["P90"] = (frame["t_h"] // 12).map(P90).where(frame["전략"].ne("APC"))
    return frame


def standardized_now(data, batch, hour):
    frame = at_time(data["now"], batch, hour).sort_values("순서")
    ph = frame["변수"].eq("pH")
    base = frame["변수"].eq("염기 공급 (L/h)")
    center = np.select([ph, base], [6.5, 2*frame["하한"]],
                       default=(frame["하한"] + frame["상한"])/2)
    sigma = np.select([ph, base], [0.1, frame["하한"]/3],
                      default=(frame["상한"] - frame["하한"])/6)
    frame["이탈도"] = (frame["값"] - center) / np.where(sigma != 0, sigma, np.nan)
    frame["표시이탈도"] = frame["이탈도"].clip(-5, 5)
    single_side = ph | base
    outside = (single_side & frame["이탈도"].lt(-3)) | (~single_side & frame["이탈도"].abs().gt(3))
    frame["상태"] = np.select(
        [frame["경보"].eq(1), frame["하한"].isna(),
         outside & single_side, outside],
        ["경보", "판정 없음", "기준 아래 (경보 아님)", "한계 밖 (경보 아님)"],
        default="정상")
    return frame


def online_history(data, batch, hour, only_out=True):
    frame = select_batch(data["online"], batch)
    current = frame.loc[frame["t_h"].eq(hour)]
    main = current.loc[current["판정그룹"].eq(current["신호코드"])]
    out = main["경보_02"].eq(1) | main["값"].lt(main["하한"]) | main["값"].gt(main["상한"])
    relevant = set(main.loc[out, "판정그룹"])
    frame = frame.loc[frame["t_h"].le(hour)]
    if only_out:
        frame = frame.loc[frame["판정그룹"].isin(relevant)]
    return frame.sort_values(["순서", "t_h"])


def event_history(data, batch, hour):
    frame = select_batch(data["events"], batch)
    frame = frame.loc[frame["시각_h"].le(hour)].copy()
    rows = []
    for _, e in frame.iterrows():
        start, resolved, end = e["시각_h"], e["해소_h"], e["종료_h"]
        if pd.isna(end):
            state, duration = "해소됨", "—"
        elif pd.notna(resolved) and resolved <= hour:
            state, duration = "해소됨", f"{resolved-start:.1f}h 후 해소"
        elif hour > end:
            state, duration = "해소됨", f"종료까지 {end-start:.1f}h"
        else:
            state, duration = "진행 중", f"진행 중 {hour-start:.1f}h"
        rows.append({"상태": state, "발생 (h)": start, "이벤트": e["이벤트"], "지속": duration})
    result = pd.DataFrame(rows, columns=["상태", "발생 (h)", "이벤트", "지속"])
    if not result.empty:
        result["_sort"] = result["상태"].ne("진행 중")
        result = result.sort_values(["_sort", "발생 (h)"], ascending=[True, False]).drop(columns="_sort")
    return result


def format_value(variable, value):
    if pd.isna(value):
        return "—"
    digits = (4 if variable == "배기 O2 (%)" else 3 if variable in
              ["배기 CO2 (%)", "CER (g/h)", "OUR (g/min)"] else
              1 if variable == "염기 공급 (L/h)" else 2)
    return f"{value:,.{digits}f}"
