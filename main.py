import json
import math
import os
import networkx as nx
from itertools import combinations
from osrm import real_route
from build_data import EXPRESSWAYS

# ============================================================
# Step 1. 대한민국 주요 도시 (약 50개)
#   좌표: OpenStreetMap Nominatim 실제 지오코딩 결과 (real_data.json, build_data.py 생성)
#   도로 위상구조(EXPRESSWAYS): build_data.py에 정의 (중복 방지를 위해 여기서 import) -
#     validate_topology.py로 OSRM 실제 경로선을 검사해 명백한 오류 4건을 수정 완료
#     (자세한 내용은 build_data.py의 주석 참고). 간선의 "거리/시간"은 OSRM 실제
#     도로 라우팅 결과를 사용합니다.
# ============================================================
DATA_FILE = os.path.join(os.path.dirname(__file__), "real_data.json")
with open(DATA_FILE, "r", encoding="utf-8") as f:
    REAL_DATA = json.load(f)

CITIES = {name: tuple(latlon) for name, latlon in REAL_DATA["cities"].items()}

def haversine_km(a, b):
    lat1, lon1 = CITIES[a]
    lat2, lon2 = CITIES[b]
    R = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    h = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))

def edge_key(a, b):
    return " - ".join(sorted([a, b]))

G = nx.Graph()
for name, (lat, lon) in CITIES.items():
    G.add_node(name, pos=(lat, lon))

for a, b in EXPRESSWAYS:
    real = REAL_DATA["edges"].get(edge_key(a, b))
    if real is None:
        raise SystemExit(f"real_data.json에 {a}-{b} 구간이 없습니다. build_data.py를 먼저 실행하세요.")
    G.add_edge(a, b, weight=real["distance_km"], distance_km=real["distance_km"],
               duration_min=real["duration_min"])

assert nx.is_connected(G), "그래프가 끊어져 있습니다 - 간선을 더 추가하세요."

# ============================================================
# 케빈-베이컨 수(Bacon number) = 그래프상 두 도시 사이의 최단 '홉' 수
# ============================================================
def bacon_numbers(graph, source):
    """source 도시로부터 다른 모든 도시까지의 홉(hop) 수."""
    return nx.shortest_path_length(graph, source=source)

def average_bacon_number(graph):
    """전체 네트워크의 평균 홉 수 (= 평균 케빈-베이컨 수)."""
    return nx.average_shortest_path_length(graph)

print("=" * 60)
print("[Step 2] 현재 교통망의 케빈-베이컨 수 분석")
print("=" * 60)
print(f"도시(노드) 수: {G.number_of_nodes()}, 도로(간선) 수: {G.number_of_edges()}")
avg_bacon = average_bacon_number(G)
print(f"전체 평균 케빈-베이컨 수(평균 홉 수): {avg_bacon:.3f}")

hub = "서울"
bn = bacon_numbers(G, hub)
farthest = sorted(bn.items(), key=lambda x: -x[1])[:5]
print(f"\n'{hub}' 기준 케빈-베이컨 수가 가장 큰(멀리 떨어진) 도시 5곳:")
for city, n in farthest:
    print(f"  {city}: {n}")

# ============================================================
# [Step 4] 작은 세상 이론(Small-World) 분석
#   - 평균 최단경로 길이(L)와 군집계수(C)를 같은 크기의
#     무작위 그래프(Random)와 비교 -> sigma > 1 이면 small-world 특성
# ============================================================
print("\n" + "=" * 60)
print("[Step 4] 작은 세상 이론(Small-World) 지표")
print("=" * 60)
C = nx.average_clustering(G)
L = nx.average_shortest_path_length(G)
print(f"평균 군집계수 C = {C:.4f}")
print(f"평균 경로길이 L = {L:.4f}")
try:
    sigma = nx.sigma(G, niter=20, nrand=5, seed=42)
    print(f"Small-world sigma = {sigma:.3f} (>1 이면 작은 세상 특성 있음)")
except Exception as e:
    print(f"sigma 계산 생략(노드 수/연결성 제약): {e}")

# ============================================================
# [Step 4-5] 최적 지름길(추가 도로) 후보 탐색
#   현재 직접 연결되지 않은 도시 쌍 중, 지리적으로 현실적인 거리
#   (<= MAX_KM)에 있는 쌍을 새 도로 후보로 놓고, 그 도로를 추가했을 때
#   전체 평균 케빈-베이컨 수/평균 경로길이가 얼마나 줄어드는지 계산
# ============================================================
print("\n" + "=" * 60)
print("[Step 4-5] 최적 지름길 후보 탐색 (작은 세상 이론 + 케빈-베이컨 수 활용)")
print("=" * 60)

MAX_KM = 120  # 신설 도로로 현실적인 최대 거리(km) - 필요시 조정
candidates = []
for a, b in combinations(CITIES.keys(), 2):
    if G.has_edge(a, b):
        continue
    dist = haversine_km(a, b)
    if dist > MAX_KM:
        continue
    H = G.copy()
    H.add_edge(a, b, weight=dist)
    new_L = nx.average_shortest_path_length(H)
    new_avg_bacon = average_bacon_number(H)
    improvement = L - new_L
    candidates.append({
        "road": (a, b),
        "distance_km": dist,
        "new_avg_path_length": new_L,
        "improvement": improvement,
        "new_avg_bacon": new_avg_bacon,
    })

candidates.sort(key=lambda c: -c["improvement"])
TOP_N = 5
top_candidates = candidates[:TOP_N]

print(f"(검토한 신설 도로 후보 {len(candidates)}개 중 개선 효과 상위 {TOP_N}개)\n")
for i, c in enumerate(top_candidates, 1):
    a, b = c["road"]
    print(f"{i}. {a} - {b}  (직선거리 {c['distance_km']:.1f}km)")
    print(f"   평균 경로길이: {L:.3f} -> {c['new_avg_path_length']:.3f} "
          f"(개선 {c['improvement']:.4f})")
    print(f"   신설 후 평균 케빈-베이컨 수: {c['new_avg_bacon']:.3f}\n")

# ============================================================
# [Step 6] 후보 도로들의 교통 효율 비교 (시간 / 거리 / 비용 / 인원)
#   - 거리/시간: OSRM 실제 도로망 라우팅 결과 (직선거리가 아닌 실제 주행 경로 기준)
#   - 비용: 공공데이터포털 "한국도로공사_고속도로 건설공사" 현재 시행중 12개 노선의
#     실제 총사업비/연장 데이터로 계산한 중앙값 557억원/km 사용
#     (범위 371~1030억원/km, 도심 인접·용지비에 따라 편차 큼)
#     출처: data.go.kr, 파일ID FILE_000000003187915 (한국도로공사_건설중 노선현황)
#   - 인원(교통수요 proxy): 도로 신설 후 두 도시의 매개중심성(betweenness)
#     증가폭 -> 그 도로를 이용할 가능성이 있는 경로가 얼마나 늘었는지 지표
# ============================================================
print("=" * 60)
print("[Step 6] 후보 도로 3~5개 교통 효율 비교 (거리/시간: OSRM 실측, 비용: 도로공사 실제 사업비 기반)")
print("=" * 60)

COST_PER_KM_100M_WON = 557  # 억원/km, 도로공사 건설중 12개 노선 실제 사업비의 중앙값

candidate_export = []  # webapp_data.json 저장용 (아래 Step 7)
for i, c in enumerate(top_candidates, 1):
    a, b = c["road"]
    lat1, lon1 = CITIES[a]
    lat2, lon2 = CITIES[b]
    # OSRM 실제 주행거리/시간 = "아직 신설 도로가 없는 현재 상태"에서
    # 기존 도로만 이용해 두 도시를 오갈 때의 우회 경로 -> 신설 도로 개통 전 기준선(baseline)
    current_detour_km, current_detour_min = real_route(lat1, lon1, lat2, lon2)
    new_road_km = c["distance_km"]  # 신설 도로 자체의 예상 길이는 직선거리로 근사
    cost_100m_won = new_road_km * COST_PER_KM_100M_WON

    H = G.copy()
    H.add_edge(a, b, weight=new_road_km)
    bc_after = nx.edge_betweenness_centrality(H, weight="weight")
    demand_proxy = bc_after.get((a, b), bc_after.get((b, a), 0))

    print(f"{i}. {a}-{b}")
    print(f"   신설 도로 예상 길이(직선거리 근사): {new_road_km:.1f} km")
    if current_detour_km is not None:
        print(f"   [신설 전] 기존 도로로 우회 시 실제 주행거리(OSRM): "
              f"{current_detour_km:.1f} km, {current_detour_min:.0f}분")
        saved_km = current_detour_km - new_road_km
        print(f"   -> 도로 신설 시 우회 거리 대비 약 {saved_km:.1f}km 단축 예상")
    else:
        print(f"   [신설 전] 우회 경로: OSRM 조회 실패로 계산 불가")
    print(f"   예상 건설비: 약 {cost_100m_won:.0f}억원 (가정 단가 {COST_PER_KM_100M_WON}억원/km)")
    print(f"   교통수요 proxy(매개중심성): {demand_proxy:.4f}")
    print(f"   평균 경로길이 개선 효과(홉 수 기준): {c['improvement']:.4f}\n")

    candidate_export.append({
        "a": a, "b": b,
        "new_road_km": round(new_road_km, 1),
        "detour_km": round(current_detour_km, 1) if current_detour_km is not None else None,
        "detour_min": round(current_detour_min) if current_detour_min is not None else None,
        "cost_100m_won": round(cost_100m_won),
        "demand_proxy": round(demand_proxy, 4),
        "improvement": round(c["improvement"], 4),
        "new_L": round(c["new_avg_path_length"], 3),
    })

# ============================================================
# [Step 7] 웹 대시보드용 데이터 저장 (webapp_data.json)
#   대시보드/보고서 아티팩트가 읽는 원본 데이터. main.py를 다시 돌릴 때마다
#   최신 위상구조/후보 순위로 갱신됨 (예전에는 이 파일을 수동으로 만들었었음).
# ============================================================
webapp_data = {
    "stats": {
        "n_cities": G.number_of_nodes(),
        "n_edges": G.number_of_edges(),
        "avg_bacon": round(avg_bacon, 3),
        "clustering": round(C, 4),
        "sigma": round(sigma, 3) if isinstance(sigma, (int, float)) else None,
    },
    "cities": {
        name: {"lat": lat, "lon": lon, "bacon_from_seoul": bn[name]}
        for name, (lat, lon) in CITIES.items()
    },
    "edges": [
        {"a": a, "b": b, "distance_km": round(G[a][b]["distance_km"], 1),
         "duration_min": round(G[a][b]["duration_min"])}
        for a, b in G.edges()
    ],
    "candidates": candidate_export,
}
with open("webapp_data.json", "w", encoding="utf-8") as f:
    json.dump(webapp_data, f, ensure_ascii=False, indent=2)
print("저장 완료: webapp_data.json")
