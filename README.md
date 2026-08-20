# 작은 세상 이론과 케빈-베이컨 수를 활용한 대한민국 도로망 최적 지름길 탐색

과학탐구대회 프로젝트. 대한민국 주요 도시 53곳과 고속도로 65개 구간을 그래프로 모델링해
케빈-베이컨 수(홉 수)를 계산하고, 작은 세상 이론을 적용해 신설 시 전체 네트워크를 가장
효율적으로 만드는 지름길 후보를 찾은 뒤, 실제 지리 데이터·공공 통계·동적 교통
시뮬레이션(UXsim)으로 검증했다.

## 결과 요약

- 현재 도로망: 평균 케빈-베이컨 수 5.291, small-world σ = 1.228 (>1, 작은 세상 특성 확인)
- 최적 지름길 1위: **수원 – 논산** (118.0km, 평균 경로길이 개선효과 0.564)
- UXsim 동적 시뮬레이션: 천안-전주 직접 통행시간 190.1분 → 71.2분(−63%) 확인, 단 네트워크
  전체 평균은 62.9분 → 64.3분으로 소폭 상승 (브레스의 역설과 유사한 현상)

## 구성

| 파일 | 역할 |
|---|---|
| `build_data.py` | 도시 좌표(OSM Nominatim)·도로 구간(EXPRESSWAYS 정의)·OSRM 실거리/시간 수집, `real_data.json` 생성 |
| `main.py` | 케빈-베이컨 수, 작은 세상 지표(σ), 지름길 후보 탐색·순위, 교통 효율 비교 |
| `validate_topology.py` | OSRM 경로선으로 도로 연결 구조(위상)를 검증해 오류 구간 탐지 |
| `osrm.py` | OSRM 공개 라우팅 엔진 호출 유틸 (실거리/시간/경로선) |
| `uxsim_test.py` | UXsim 동적 교통 시뮬레이션 — 후보 도로 신설 전/후 통행시간·혼잡 비교 |
| `real_data.json` | 도시 좌표 + 도로 구간 실거리/시간 캐시 |
| `webapp_data.json` | 대시보드용 최종 집계 데이터 |
| `expressway_construction_cost.csv` | 공공데이터포털 한국도로공사 건설중 노선현황 원본(실제 건설비 산정용) |
| `topology_report.json` | 위상구조 검증 원본 판정 기록 |
| `uxsim_result.json` / `uxsim_summary.json` | UXsim 시뮬레이션 결과 |

## 실행

```bash
python3 -m venv venv
./venv/bin/pip install -r requirements.txt
./venv/bin/python build_data.py      # 실제 좌표/거리 수집 (최초 1회, 몇 분 소요)
./venv/bin/python validate_topology.py
./venv/bin/python main.py            # 핵심 분석 실행
./venv/bin/python uxsim_test.py      # 동적 교통 시뮬레이션 검증
```

## 데이터 출처

- 도시 좌표: [OpenStreetMap Nominatim](https://nominatim.org/)
- 도로 실거리/시간: [OSRM](http://project-osrm.org/) 공개 라우팅 엔진
- 건설비: [공공데이터포털](https://www.data.go.kr/) 한국도로공사 건설중 노선현황(2025)
- 교통 시뮬레이션: [UXsim](https://github.com/toruseo/UXsim)

## 한계

- 도로 연결 구조(어느 도시끼리 직접 연결되는지)는 실제 IC 단위 데이터가 아닌 근사
- 시뮬레이션 통행수요는 공식 인구 통계가 아닌 근사치 기반 중력모형
- 상세 내용은 [연구보고서](https://claude.ai/code/artifact/39d8b854-3016-435e-961d-f523c66ade32) 참고
