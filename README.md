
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
