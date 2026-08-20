"""
UXsim의 network_fancy() 애니메이션 기능으로 교통 흐름을 실제로 "움직이는 그림"으로 확인.
  - uxsim_test.py의 build_world()를 그대로 재사용 (같은 도로망/수요 조건)
  - 신설 전(baseline) / 신설 후(candidate) 시나리오를 각각 GIF로 저장해서 비교
  - 6시간 전체 대신 앞쪽 ANIM_TMAX초만 시뮬레이션 - 뒤쪽은 차가 거의 다 빠져나가서
    (수요는 0~7200초에만 발생) 움직이는 게 안 보이는 빈 애니메이션이 됨
"""
import os
from uxsim_test import build_world

ANIM_TMAX = 9000  # 애니메이션용 시뮬레이션 길이(초). 수요 발생 구간(0~7200s) + 여유
OUT_DIR = os.path.join(os.path.dirname(__file__), "out_animations")
os.makedirs(OUT_DIR, exist_ok=True)

SCENARIOS = {
    "baseline": [],
    "with_suwon_nonsan": [("수원", "논산")],
    "with_suwon_daejeon": [("수원", "대전")],
}

if __name__ == "__main__":
    for name, extra_edges in SCENARIOS.items():
        print(f"\n### {name} 시뮬레이션 + 애니메이션 생성 ###", flush=True)
        W = build_world(extra_edges, name=name, tmax=ANIM_TMAX)
        W.exec_simulation()

        gif_path = os.path.join(OUT_DIR, f"{name}.gif")
        W.analyzer.network_fancy(
            animation_speed_inverse=15,  # 클수록 재생이 느려짐(체감 배속 조절)
            sample_ratio=0.15,           # 전체 차량 중 화면에 그릴 비율(너무 빽빽하면 낮추기)
            interval=10,                 # 몇 초마다 한 프레임을 그릴지(작을수록 부드럽지만 용량 커짐)
            trace_length=3,              # 차량 뒤에 남는 궤적 길이
            file_name=gif_path,
        )
        print(f"저장 완료: {gif_path}")
