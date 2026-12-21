# 페니실린 공정 운전자 대시보드 — Streamlit

Tableau 파일 `7팀_운전자_대시보드_김혜민수정.twbx`에 내장된 7개 CSV를 그대로 추출해 Python/Streamlit/Plotly로 재구성한 프로젝트입니다.

## 실행 방법

### Windows (권장)

1. ZIP 파일을 **압축 해제**합니다.
2. Python 3.9 이상이 설치되어 있는지 확인합니다. (설치 시 PATH 추가 옵션 권장, 3.12 이상 권장)
3. 압축을 푼 폴더의 `run.bat`를 더블 클릭합니다. 첫 실행은 패키지 설치에 인터넷이 필요합니다.
4. 브라우저에서 로컬 대시보드가 열립니다. 자동으로 열리지 않으면 터미널의 Local URL 또는 `http://localhost:8501`을 열어 주세요.

### VS Code / 터미널

압축을 푼 프로젝트 폴더에서 터미널을 열고 실행하세요.

```bash
python -m pip install --prefer-binary -r requirements.txt
python -m streamlit run app.py
```

macOS/Linux에서 `python` 실행 명령이 없다면 `python3`로 대체합니다. 서버를 종료하려면 터미널에서 Ctrl+C를 누릅니다.

## 화면 구성

- **전체 배치 현황**: 100개 배치 상태 KPI, 10열 배치 지도, 전략 및 상태 필터, 배치 클릭 선택, 신호별 상태 요약
- **배치 상세**: 종합/PAA/pH/온도/DO·배기가스 상태, 온라인 신호의 관리 한계 및 경보 구간, 현재 한계 밖만/전체 그래프 필터, 경보·주의 이력과 지속 시간, 페니실린 농도 추이, 경보 이력 CSV 다운로드
- **현장 운전 모니터링**: 최근 도착 PAA 실측, 공정 상태 및 감량 안내, PAA 관리도(600~1,800 mg/L와 비 APC 배치 P90), 온라인 8개 신호 표준화 이탈도 및 관리 한계
- 전체 페이지 동일 배치(1~100), 현재 시점(1~290h) 선택. 원본 초기값인 Batch 94, 146h, 현장 운전 모니터링 화면으로 시작합니다.
- 배치 종료 후에는 현재 시점에 없는 신호를 정상으로 표시하지 않으며, 시간 슬라이더로 종료 이전 데이터를 볼 수 있습니다.

- 화면 디자인은 발표 통합본(최종본)의 대시보드 시연 화면에 맞췄습니다: Noto Sans KR 글꼴, 흰 카드형 패널, 상태 색 점이 붙은 배치 버튼, 칩 형태 필터, 사이드바 시점 이동 버튼(±1h·±12h)과 Batch 09·57·94 주요 시점 바로가기, 하단 범례가 붙은 PAA 관리도, 변수명이 왼쪽에 크게 표시되는 온라인 신호 요약.

## 프로젝트 파일

| 파일 | 역할 |
|---|---|
| app.py | Streamlit 화면 구현과 Plotly 차트 |
| dashboard_data.py | 원본 계산식, 데이터 조회 및 시간별 필터 |
| data/ | Tableau 내장 CSV 7개 (원본 파일명 및 데이터 유지) |
| requirements.txt | Python 패키지 |
| .streamlit/config.toml | 테마, 서버 설정 |
| run.bat | Windows 실행 스크립트 |
| test_dashboard.py | 데이터 계산 및 UI 동작 확인용 테스트 |

## 구현 범위와 원본 대비 변경 사항

- 3개 대시보드의 구성과 주요 계산 기준을 유지했습니다. Tableau 전용 계산식은 Pandas로 옮겼고, 배치 지도는 클릭 가능한 버튼, 온라인 신호는 관리 한계 영역을 포함한 개별 Plotly 차트로 바꿨습니다.
- PAA 실측 도착 조건은 원본의 `실측도착시각 - 0.8 <= 현재 시점`, 주의선은 원본 시간별 P90 값을 사용합니다. 진단 및 감량 안내는 CSV 원본 제공값을 그대로 표시합니다.
- 상태 이력, 현재 표준화 이탈도, 온라인 그래프 필터는 TWB 계산식에 맞췄습니다. Tableau 원본 레이아웃과 시각적으로 완전히 일치하는 복제는 아닙니다.
- 데이터는 IndPenSim 모의 공정 자료입니다. 실제 생산 장비와 연결되지 않으며 실시간 공정 제어·자동 감량 기능을 수행하지 않습니다.
- 앱은 로컬 실행용이며 외부 서비스에 배포하지 않았습니다.

## 테스트

```bash
python test_dashboard.py
```

테스트는 다음 두 환경에서 수행했습니다.

- Python 3.12 · Streamlit 1.68.0 · pandas 3.1.2 · Plotly 6.9.0
- Python 3.9 · Streamlit 1.50.0 · pandas 2.3.3 · Plotly 6.9.0 (Python 3.9에서 설치 가능한 최신 Streamlit)

## 설치·실행 오류 해결

- **`pandas` 설치 중 `meson`, `vswhere.exe`, `metadata-generation-failed` 오류 (Windows)**
  pandas를 소스에서 빌드하려다 C++ 컴파일러가 없어 난 오류입니다. 최신 Python(3.14·3.15)은 pandas 3.x만 미리 빌드된 설치 파일을 제공하므로, 이 버전의 `requirements.txt`(pandas 3 허용)로 다시 설치하면 해결됩니다.
  `python -m pip install --upgrade pip` 후 `python -m pip install --prefer-binary -r requirements.txt`
- **`NumberColumn() got an unexpected keyword argument 'alignment'` 등 Streamlit 인자 오류**
  이전 배포본을 오래된 Streamlit(Python 3.9 환경의 1.50 등)에서 실행할 때 난 오류입니다. 현재 `app.py`는 Streamlit 1.50~1.68에서 모두 동작하도록 수정되어 있습니다. 압축 파일을 새로 받아 덮어쓴 뒤 실행하세요.
- 이미 실행 중인 Streamlit 창이 있으면 터미널에서 Ctrl+C로 종료한 뒤 다시 실행하세요.
