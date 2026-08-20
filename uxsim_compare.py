"""
지름길 후보의 실제 효율을 3단계로 비교:
  1) 실제(OSRM) 예상시간   - 지금 있는 도로만으로 실제 라우팅 엔진 기준 (webapp_data.json에 이미 계산됨)
  2) 시뮬레이션 - 기존망   - UXsim으로 계산한, 현재 도로망에서의 예상 통행시간
  3) 시뮬레이션 - 신설도로 - UXsim으로 계산한, 후보 도로 개통 후 예상 통행시간
  (2)가 (1)과 비슷하게 나오면 "시뮬레이션이 현실을 잘 반영한다"는 신뢰도 근거가 되고,
  (3)은 아직 없는 도로라 현실과 직접 비교할 수는 없지만 (2)와의 정합성으로 신뢰도를 담보한다.

혼잡도(교통량 외 변수) 지표도 같이 계산:
  - 네트워크 전체 총 지체시간(total_delay) 변화
  - 신설도로 자체의 delay_ratio(평균통행시간/자유통행시간. 1.0=안 막힘, 클수록 정체)
  - 신설도로와 맞닿은 기존 구간들의 delay_ratio 변화 (브레스의 역설을 숫자로 확인)

자연 발생(중력모형) 수요만으로는 도시쌍에 따라 표본이 0대라 비교 자체가 불가능했던
문제(예: 수원-논산)를, build_world()의 probe_od/probe_volume으로 관측용 차량을
직접 투입해서 모든 후보를 동일 조건으로 비교할 수 있게 고쳤다.
"""
import json
from build_data import EXPRESSWAYS
from uxsim_test import build_world, od_travel_time, link_volume

PROBE_VOLUME = 300  # 후보 도시쌍에 직접 투입하는 관측용 차량 대수(편도)

with open("webapp_data.json", "r", encoding="utf-8") as f:
    WEBAPP = json.load(f)

TOP_CANDIDATES = WEBAPP["candidates"][:3]


def link_delay_ratio(W, a, b):
    """a-b 구간(양방향 합산)의 통행량 가중 평균 delay_ratio. 지나간 차가 없으면 None."""
    df = W.analyzer.link_to_pandas()
    rows = df[df["link"].isin([f"{a}-{b}", f"{b}-{a}"])]
    rows = rows[rows["traffic_volume"] > 0]
    if rows.empty:
        return None
    return float((rows["delay_ratio"] * rows["traffic_volume"]).sum() / rows["traffic_volume"].sum())


def fmt_min(sec):
    return f"{sec/60:.1f}분" if sec else "표본없음"


if __name__ == "__main__":
    results = []
    for cand in TOP_CANDIDATES:
        a, b = cand["a"], cand["b"]
        print(f"\n{'='*60}\n{a} - {b}\n{'='*60}", flush=True)

        print("  [1/2] 기존 도로망 시뮬레이션...", flush=True)
        W_base = build_world([], name=f"base_{a}_{b}", probe_od=(a, b), probe_volume=PROBE_VOLUME)
        W_base.exec_simulation()

        print("  [2/2] 신설 도로 포함 시뮬레이션...", flush=True)
        W_new = build_world([(a, b)], name=f"new_{a}_{b}", probe_od=(a, b), probe_volume=PROBE_VOLUME)
        W_new.exec_simulation()

        real_min = cand.get("detour_min")
        sim_before_sec = od_travel_time(W_base, a, b)
        sim_after_sec = od_travel_time(W_new, a, b)

        new_road_delay_ratio = link_delay_ratio(W_new, a, b)
        new_road_volume = link_volume(W_new, a, b)

        # 신설도로와 맞닿은 기존 구간들 - 브레스의 역설(주변이 오히려 더 막히는지) 확인용
        incident = [(x, y) for (x, y) in EXPRESSWAYS if a in (x, y) or b in (x, y)]
        adjacent = []
        for x, y in incident:
            adjacent.append({
                "link": f"{x}-{y}",
                "delay_ratio_before": link_delay_ratio(W_base, x, y),
                "delay_ratio_after": link_delay_ratio(W_new, x, y),
            })

        row = {
            "route": f"{a}-{b}",
            "real_osrm_min": real_min,
            "sim_before_min": sim_before_sec / 60 if sim_before_sec else None,
            "sim_after_min": sim_after_sec / 60 if sim_after_sec else None,
            "network_total_delay_before": W_base.analyzer.total_delay,
            "network_total_delay_after": W_new.analyzer.total_delay,
            "new_road_delay_ratio": new_road_delay_ratio,
            "new_road_volume": new_road_volume,
            "adjacent_links": adjacent,
        }
        results.append(row)

        print(f"  1) 실제(OSRM) 예상시간:     {real_min:.0f}분" if real_min else "  1) 실제(OSRM): 자료없음")
        print(f"  2) 시뮬레이션-기존망:       {fmt_min(sim_before_sec)}")
        print(f"  3) 시뮬레이션-신설도로:     {fmt_min(sim_after_sec)}")
        if new_road_delay_ratio:
            print(f"  신설도로 자체 혼잡도(delay_ratio): {new_road_delay_ratio:.2f} (1.0=안막힘)")
        print(f"  네트워크 총 지체시간: {row['network_total_delay_before']:.0f}초 -> {row['network_total_delay_after']:.0f}초")

    with open("comparison_result.json", "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print("\n저장 완료: comparison_result.json")
