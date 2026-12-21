import unittest
from pathlib import Path

from dashboard_data import (load_data, snapshot, batch_info, status_at,
    standardized_now, paa_history, online_history, event_history)


class DataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load_data()

    def test_overview(self):
        for hour in [1,40,120,146,230,290]:
            s = snapshot(self.data,hour)
            self.assertEqual(s.batch_id.nunique(),100)
        row,end,phase=batch_info(self.data,94,146)
        self.assertEqual((row["현재상태"],row["경보누적_h"],end),("경보",59,230))
        self.assertEqual(batch_info(self.data,94,290)[0]["현재상태"],"종료")
        self.assertTrue(status_at(self.data,94,290).empty)

    def test_signal_and_limits(self):
        d = standardized_now(self.data,94,146)
        self.assertEqual(len(d),8)
        self.assertEqual(set(d.loc[d["상태"].eq("경보"),"변수"]),
            {"배기 O2 (%)","배기 CO2 (%)","OUR (g/min)","CER (g/h)"})
        self.assertLessEqual(d["표시이탈도"].abs().max(),5)
        on = online_history(self.data,94,146)
        self.assertEqual(set(on["신호코드"]),{"O2","CO2","OUR","CER"})
        self.assertEqual(online_history(self.data,94,146,False)["신호코드"].nunique(),8)

    def test_paa(self):
        p=paa_history(self.data,1,1)
        self.assertTrue(p["표시_PAA"].isna().all())
        p=paa_history(self.data,1,5)
        self.assertEqual(p["표시_PAA"].dropna().iloc[0],1488)
        self.assertTrue(paa_history(self.data,61,150)["P90"].isna().all())

    def test_events(self):
        e=event_history(self.data,94,146)
        self.assertEqual(len(e),11)
        self.assertEqual((e["상태"]=="진행 중").sum(),6)
        self.assertLessEqual(e["발생 (h)"].max(),146)
        self.assertTrue(event_history(self.data,94,1).empty)


class AppTests(unittest.TestCase):
    def test_navigation_and_filters(self):
        from streamlit.testing.v1 import AppTest
        at=AppTest.from_file(str(Path(__file__).with_name("app.py")),default_timeout=40).run()
        self.assertEqual(len(at.exception),0)
        self.assertEqual(len(at.get("plotly_chart")),2)
        at.radio(key="page").set_value("전체 배치 현황").run()
        self.assertEqual(len(at.exception),0)
        self.assertEqual(len([b for b in at.button if b.key and b.key.startswith("batch_")]),100)
        at.button_group(key="strategy_filter").set_value(["Recipe"]).run()
        self.assertEqual(len([b for b in at.button if b.key and b.key.startswith("batch_")]),30)
        at.button(key="batch_1").click().run()
        self.assertEqual(at.session_state["batch"],1)
        at.button(key="overview_detail").click().run()
        self.assertEqual(at.session_state["page"],"배치 상세")
        at.radio(key="graph_mode").set_value("전체").run()
        self.assertEqual(len(at.get("plotly_chart")),9)
        at.slider(key="hour").set_value(290).run()
        self.assertEqual(len(at.exception),0)
        at.radio(key="page").set_value("현장 운전 모니터링").run()
        self.assertEqual(len(at.exception),0)
        at.slider(key="hour").set_value(1).run()
        self.assertEqual(len(at.exception),0)


if __name__=="__main__":
    unittest.main(verbosity=2)
