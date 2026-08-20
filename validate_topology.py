"""
위상구조(EXPRESSWAYS) 정밀 검증
  각 "직접 연결" 도로 구간의 실제 OSRM 주행 경로선을 받아서, 그 경로가
  목록에 없는 다른 허브 도시 근처(THRESHOLD_KM 이내)를 지나가는지 확인.
  지나간다면 -> 그 구간은 사실 "직접"이 아니라 중간 도시를 거치는 경로이므로
  위상구조 오류 후보로 보고한다. (사람이 만든 EXPRESSWAYS를 실제 도로 데이터로 검증)
"""
import json
import math
import os
from itertools import combinations

from osrm import real_route_geometry
from build_data import EXPRESSWAYS

DATA_FILE = os.path.join(os.path.dirname(__file__), "real_data.json")
REPORT_FILE = os.path.join(os.path.dirname(__file__), "topology_report.json")
THRESHOLD_KM = 12  # 경로선과 도시 중심 사이 이 거리 이내면 "지나간다"고 판단

with open(DATA_FILE, "r", encoding="utf-8") as f:
    REAL_DATA = json.load(f)
CITIES = {name: tuple(latlon) for name, latlon in REAL_DATA["cities"].items()}


def haversine_km(p1, p2):
    lat1, lon1 = p1
    lat2, lon2 = p2
    R = 6371.0
    a1, a2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    h = math.sin(dphi / 2) ** 2 + math.cos(a1) * math.cos(a2) * math.sin(dlmb / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def min_dist_to_route(city_latlon, route_points, stride=3):
    return min(haversine_km(city_latlon, p) for p in route_points[::stride])


def edge_key(a, b):
    return " - ".join(sorted([a, b]))


def main():
    if os.path.exists(REPORT_FILE):
        with open(REPORT_FILE, "r", encoding="utf-8") as f:
            report = json.load(f)
    else:
        report = {}

    direct_neighbors = set()
    for a, b in EXPRESSWAYS:
        direct_neighbors.add((a, b))
        direct_neighbors.add((b, a))

    print(f"검증 대상 구간: {len(EXPRESSWAYS)}개, 기준거리: {THRESHOLD_KM}km\n")

    for a, b in EXPRESSWAYS:
        key = edge_key(a, b)
        if key in report:
            continue
        lat1, lon1 = CITIES[a]
        lat2, lon2 = CITIES[b]
        points, dist_km, dur_min = real_route_geometry(lat1, lon1, lat2, lon2)
        if points is None:
            print(f"  {key}: 경로 조회 실패")
            continue

        passthrough = []
        for city, latlon in CITIES.items():
            if city in (a, b):
                continue
            d = min_dist_to_route(latlon, points)
            if d <= THRESHOLD_KM:
                passthrough.append((city, round(d, 1)))

        report[key] = {"distance_km": dist_km, "passthrough": passthrough}
        flag = " <-- 경유 도시 존재" if passthrough else ""
        print(f"  {key} ({dist_km:.1f}km){flag}: {passthrough}")

        with open(REPORT_FILE, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)

    print("\n" + "=" * 60)
    print("[검증 결과 요약] 실제로는 '직접 연결'이 아닌 것으로 보이는 구간")
    print("=" * 60)
    suspicious = {k: v for k, v in report.items() if v["passthrough"]}
    if not suspicious:
        print("없음 - 모든 EXPRESSWAYS 구간이 실제로도 직접 경로에 가깝습니다.")
    for key, v in suspicious.items():
        via = ", ".join(f"{c}({d}km)" for c, d in v["passthrough"])
        print(f"  {key}: 실제 경로가 {via} 근처를 지나감 -> 위상구조 재검토 필요")


if __name__ == "__main__":
    main()
