"""
UXsim으로 후보 도로의 실제 효과를 동적 교통 시뮬레이션으로 검증.
  - 노드: 53개 도시 (실제 좌표를 평면거리(m)로 투영)
  - 링크: 기존 도로 65개 (양방향), 실제 OSRM 거리/속도 사용
  - 수요(OD): 인구 근사치 기반 중력모형(gravity model)
    ※ 도시별 인구는 공식 통계 API 대신 일반 지식 기반 근사치 사용 - 정확한 값이 아닌
      "상대적 규모"를 반영하기 위한 근사이며, 실제 대회 제출시 KOSIS 등 공식 통계로 교체 권장
  - 시나리오 A: 현재 도로망만
  - 시나리오 B: 현재 도로망 + 지름길 후보(수원-논산)
  두 시나리오의 평균 통행시간/총 지체시간을 비교.
"""
import json
import math
import os
from uxsim import World

DATA_FILE = os.path.join(os.path.dirname(__file__), "real_data.json")
with open(DATA_FILE, "r", encoding="utf-8") as f:
    REAL = json.load(f)
CITIES = {name: tuple(latlon) for name, latlon in REAL["cities"].items()}

from build_data import EXPRESSWAYS

# 도시별 대략적 인구(천 명 단위) - 일반 지식 기반 근사치. 상대적 통행수요 가중치 용도.
POP_K = {
    "서울": 9400, "인천": 3000, "수원": 1200, "성남": 930, "고양": 1075, "용인": 1080,
    "부천": 780, "안산": 650, "안양": 550, "평택": 570, "이천": 220, "여주": 115,
    "천안": 680, "아산": 330, "청주": 850, "충주": 210, "제천": 130, "원주": 360,
    "춘천": 285, "강릉": 210, "속초": 82, "태백": 40, "대전": 1440, "세종": 390,
    "공주": 105, "논산": 115, "보령": 100, "서산": 175, "전주": 650, "군산": 260,
    "익산": 280, "남원": 78, "광주": 1420, "목포": 220, "나주": 115, "여수": 280,
    "순천": 280, "광양": 150, "대구": 2380, "구미": 410, "안동": 155, "영주": 100,
    "상주": 95, "포항": 500, "경주": 250, "울산": 1110, "부산": 3300, "창원": 1010,
    "김해": 540, "진주": 340, "거창": 60, "통영": 125, "거제": 240,
}

lats = [c[0] for c in CITIES.values()]
lons = [c[1] for c in CITIES.values()]
lat0 = sum(lats) / len(lats)
KM_PER_DEG_LAT = 111.0
KM_PER_DEG_LON = 111.0 * math.cos(math.radians(lat0))
lon_min, lat_min = min(lons), min(lats)


def project_m(city):
    lat, lon = CITIES[city]
    x = (lon - lon_min) * KM_PER_DEG_LON * 1000
    y = (lat - lat_min) * KM_PER_DEG_LAT * 1000
    return x, y


def edge_key(a, b):
    return " - ".join(sorted([a, b]))


def haversine_km(a, b):
    lat1, lon1 = CITIES[a]
    lat2, lon2 = CITIES[b]
    R = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    h = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def build_world(extra_edges=None, name="scenario", tmax=21600, seed=42,
                 probe_od=None, probe_volume=0):
    extra_edges = extra_edges or []
    W = World(name=name, deltan=5, tmax=tmax, print_mode=0, show_mode=0, random_seed=seed)
    for city in CITIES:
        x, y = project_m(city)
        W.addNode(city, x, y)

    all_edges = list(EXPRESSWAYS)
    for a, b in extra_edges:
        all_edges.append((a, b))

    for a, b in all_edges:
        if (a, b) in EXPRESSWAYS or (b, a) in EXPRESSWAYS:
            real = REAL["edges"][edge_key(a, b)]
            dist_km, dur_min = real["distance_km"], real["duration_min"]
        else:
            dist_km = haversine_km(a, b)
            dur_min = dist_km / 90 * 60  # 신설 도로 가정 평균속도 90km/h
        length_m = dist_km * 1000
        speed_ms = (dist_km / (dur_min / 60)) / 3.6  # km/h -> m/s
        W.addLink(f"{a}-{b}", a, b, length=length_m, free_flow_speed=speed_ms,
                   number_of_lanes=2, auto_rename=True)
        W.addLink(f"{b}-{a}", b, a, length=length_m, free_flow_speed=speed_ms,
                   number_of_lanes=2, auto_rename=True)

    # 중력모형 기반 OD 수요: demand(i,j) ~ pop_i * pop_j / dist_ij^1.2
    # (지수를 2가 아닌 1.2로 완화 - 순수 역제곱 중력모형은 수도권 근거리 통행이
    #  압도적으로 커져서 장거리 통행 수요가 반올림 오차로 0이 되는 문제가 있었음)
    names = list(CITIES.keys())
    raw = {}
    total = 0
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            d = haversine_km(a, b)
            if d < 1:
                continue
            g = (POP_K[a] * POP_K[b]) / (d ** 1.2)
            raw[(a, b)] = g
            total += g

    TARGET_TOTAL_VEH = 30000  # 시뮬레이션 전체 투입 차량 대수(스케일 조정용)
    scale = TARGET_TOTAL_VEH / total
    for (a, b), g in raw.items():
        vol = g * scale
        if vol < 1:
            continue
        W.adddemand(a, b, 0, 7200, volume=vol)
        W.adddemand(b, a, 0, 7200, volume=vol)

    # 관측용 차량: 중력모형상 자연 수요가 거의 없는 도시쌍(예: 수원-논산)은
    # 표본이 0대라 신설 전/후 통행시간을 비교할 수 없는 문제가 있어, 비교하려는
    # 도시쌍에는 별도로 일정 대수를 직접 투입해 모든 후보를 동일 조건으로 잴 수 있게 함.
    if probe_od and probe_volume > 0:
        pa, pb = probe_od
        W.adddemand(pa, pb, 0, 3600, volume=probe_volume)
        W.adddemand(pb, pa, 0, 3600, volume=probe_volume)

    return W


def run(extra_edges, name):
    W = build_world(extra_edges, name=name)
    W.exec_simulation()
    return W


def od_travel_time(W, a, b):
    """a->b로 이동한 차량들의 평균 실제 통행시간(초). 완주한 차량만 집계."""
    times = [v.travel_time for v in W.VEHICLES.values()
             if v.orig.name == a and v.dest.name == b and v.state == "end"]
    return sum(times) / len(times) if times else None


def link_volume(W, a, b):
    df = W.analyzer.link_to_pandas()
    v1 = df.loc[df["link"] == f"{a}-{b}", "traffic_volume"]
    v2 = df.loc[df["link"] == f"{b}-{a}", "traffic_volume"]
    return int((v1.sum() if len(v1) else 0) + (v2.sum() if len(v2) else 0))


if __name__ == "__main__":
    with open("webapp_data.json", "r", encoding="utf-8") as f:
        WEBAPP = json.load(f)
    TOP_CANDIDATES = [(c["a"], c["b"]) for c in WEBAPP["candidates"][:2]]

    print("### 시나리오 A: 현재 도로망 (65개 구간) ###", flush=True)
    W_base = run([], "baseline")
    base_avg = W_base.analyzer.average_travel_time
    print(f"네트워크 전체 평균 통행시간: {base_avg:.1f}초 ({base_avg/60:.1f}분)")

    results = {"baseline": {"avg_travel_time": base_avg,
                             "total_delay": W_base.analyzer.total_delay}}

    for a, b in TOP_CANDIDATES:
        print(f"\n### 시나리오: 현재 도로망 + {a}-{b} 신설 ###")
        W = run([(a, b)], f"with_{a}_{b}")
        vol = link_volume(W, a, b)
        base_od_tt = od_travel_time(W_base, a, b)
        new_od_tt = od_travel_time(W, a, b)
        print(f"  신설도로 이용 차량(편성): {vol}")
        print(f"  {a}->{b} 평균 통행시간: {base_od_tt/60:.1f}분 -> {new_od_tt/60:.1f}분"
              if base_od_tt and new_od_tt else "  (해당 OD 통행 표본 부족)")
        print(f"  네트워크 전체 평균 통행시간: {base_avg/60:.1f}분 -> {W.analyzer.average_travel_time/60:.1f}분")
        results[f"{a}-{b}"] = {
            "avg_travel_time": W.analyzer.average_travel_time,
            "total_delay": W.analyzer.total_delay,
            "new_link_volume": vol,
            "od_travel_time_before_sec": base_od_tt,
            "od_travel_time_after_sec": new_od_tt,
        }

    with open("uxsim_result.json", "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print("\n저장 완료: uxsim_result.json")
