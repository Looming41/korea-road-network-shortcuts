"""
1위 후보(수원-논산)를 서로 다른 난수 시드 10개로 반복 실행해서 평균±표준편차를 구함.
  한 번만 돌리면 그 시드에서 우연히 어떤 순서로 차가 몰렸는지 같은 무작위성이 결과에
  그대로 섞여서, "이 결과가 우연인지 일관된 경향인지" 구분할 수 없다. 그래서 서로 다른
  시드로 여러 번 반복해 평균과 표준편차를 함께 보고하면 결과의 신뢰도를 실제로 확인할
  수 있다 (표준편차가 작다 = 시드에 따른 우연 편차가 작다 = 결과가 안정적).
"""
import json
import statistics
from uxsim_test import build_world, od_travel_time

A, B = "수원", "논산"
SEEDS = list(range(1, 11))  # 10개 서로 다른 난수 시드
PROBE_VOLUME = 300

if __name__ == "__main__":
    before_list, after_list = [], []
    for seed in SEEDS:
        print(f"\n=== seed {seed} ===", flush=True)

        W_base = build_world([], name=f"ms_base_{seed}", seed=seed,
                              probe_od=(A, B), probe_volume=PROBE_VOLUME)
        W_base.exec_simulation()
        t_before = od_travel_time(W_base, A, B)

        W_new = build_world([(A, B)], name=f"ms_new_{seed}", seed=seed,
                             probe_od=(A, B), probe_volume=PROBE_VOLUME)
        W_new.exec_simulation()
        t_after = od_travel_time(W_new, A, B)

        before_list.append(t_before / 60)
        after_list.append(t_after / 60)
        print(f"  기존망: {t_before/60:.1f}분, 신설후: {t_after/60:.1f}분")

    summary = {
        "route": f"{A}-{B}",
        "n_runs": len(SEEDS),
        "seeds": SEEDS,
        "before_min_each": before_list,
        "after_min_each": after_list,
        "before_mean": statistics.mean(before_list),
        "before_std": statistics.stdev(before_list),
        "after_mean": statistics.mean(after_list),
        "after_std": statistics.stdev(after_list),
    }
    with open("multiseed_result.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print("\n" + json.dumps(summary, ensure_ascii=False, indent=2))
    print("\n저장 완료: multiseed_result.json")
