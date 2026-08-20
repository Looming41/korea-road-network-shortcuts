
## 실행

```bash
python3 -m venv venv
./venv/bin/pip install -r requirements.txt
./venv/bin/python build_data.py      # 실제 좌표/거리 수집 (최초 1회, 몇 분 소요)
./venv/bin/python validate_topology.py
./venv/bin/python main.py            # 핵심 분석 실행
./venv/bin/python uxsim_test.py      # 동적 교통 시뮬레이션 검증
./venv/bin/python uxsim_animate.py   # 시뮬레이션을 움직이는 GIF로 저장 (out_animations/)
./venv/bin/python uxsim_live.py      # 시뮬레이션이 계산되는 동안 실시간으로 화면에 보기
```

`uxsim_animate.py`와 `uxsim_live.py`는 둘 다 UXsim의 실제 도로망 좌표를 그대로 써서
차량이 도로 위를 움직이는 모습을 보여준다. 차이는:

- `uxsim_animate.py` — 시뮬레이션을 다 계산한 뒤 UXsim 내장 기능(`network_fancy`)으로
  움직이는 GIF 파일을 만든다. 발표 자료에 넣거나 나중에 다시 돌려보기 좋음.
- `uxsim_live.py` — 계산과 동시에 matplotlib 창에 실시간으로 그려서 보여준다
  (UXsim에는 이 기능이 없어서 짧은 시간 단위로 나눠 계산 + 다시 그리기를 반복하는
  방식으로 직접 구현). "지금 컴퓨터가 계산하는 걸 그 자리에서 보고 싶을 때" 사용.

## 데이터 출처

- 도시 좌표: [OpenStreetMap Nominatim](https://nominatim.org/)
- 도로 실거리/시간: [OSRM](http://project-osrm.org/) 공개 라우팅 엔진
- 건설비: [공공데이터포털](https://www.data.go.kr/) 한국도로공사 건설중 노선현황(2025)
- 교통 시뮬레이션: [UXsim](https://github.com/toruseo/UXsim)

## 한계

- 도로 연결 구조(어느 도시끼리 직접 연결되는지)는 실제 IC 단위 데이터가 아닌 근사
- 시뮬레이션 통행수요는 공식 인구 통계가 아닌 근사치 기반 중력모형
- 상세 내용은 [연구보고서](https://claude.ai/code/artifact/39d8b854-3016-435e-961d-f523c66ade32) 참고
