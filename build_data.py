"""
실제 데이터 수집 스크립트
  1) 도시 좌표: OpenStreetMap Nominatim 지오코딩 (osmnx.geocode) - 실제 데이터
  2) 도로 간선 거리/시간: OSRM 공개 라우팅 엔진(실제 도로망 기반 주행 경로) - 실제 데이터
결과를 real_data.json 에 캐시해서, main.py 는 네트워크 호출 없이 이 파일을 읽어 사용.

※ 도시 사이를 "직접 연결"할지(EXPRESSWAYS 목록)는 여전히 사람이 정한 위상구조입니다.
   실제 고속도로 IC 연결 여부까지 완전 자동화하려면 국가 전체 고속도로 그래프를
   다운로드해 노선을 추적해야 하는데, Overpass 공개 서버가 국가 단위 쿼리에서
   타임아웃이 나서(테스트 완료) 이번엔 "좌표"와 "두 도시 간 실제 주행거리/시간"만
   실제 데이터로 정확히 계산하고, 어느 도시끼리 연결할지의 뼈대는 기존 근사를 사용합니다.
"""
import json
import os
import time
import osmnx as ox
from osrm import real_route

CACHE_FILE = os.path.join(os.path.dirname(__file__), "real_data.json")

CITY_NAMES = [
    "서울", "인천", "수원", "성남", "고양", "용인", "부천", "안산", "안양", "평택",
    "이천", "여주", "천안", "아산", "청주", "충주", "제천", "원주", "춘천", "강릉",
    "속초", "태백", "대전", "세종", "공주", "논산", "보령", "서산", "전주", "군산",
    "익산", "남원", "광주", "목포", "나주", "여수", "순천", "광양", "대구", "구미",
    "안동", "영주", "상주", "포항", "경주", "울산", "부산", "창원", "김해", "진주",
    "거창", "통영", "거제",
]

# validate_topology.py로 OSRM 실제 경로선을 검사해서 확인한 오류 수정 완료.
# 판정 기준: 경유 도시가 두 종점 사이 20~80% 지점(구간 중간)에 있으면 "진짜 경유",
#   종점에서 가까우면(<20%) 그냥 종점 근처 이웃도시로 보고 "오탐"으로 제외.
#   서울-인천 -> 부천-인천 (부천이 경로선과 0.1km, 구간의 24% 지점 - 진짜 경유)
#   대구-상주 -> 구미-상주 (구미가 경로선과 0.6km, 구간의 39% 지점 - 진짜 경유)
#   대전-천안 -> 제거 (세종 21%·공주 37% 지점에 위치, 대전-세종-천안 경로와 중복)
#   광주-논산 -> 광주-전주 (전주가 구간의 29% 지점 - 진짜 경유, 논산은 전주 다음 구간)
#   부산-창원 -> 김해-창원 (김해가 구간의 23% 지점 - 진짜 경유)
#   순천-여수 -> 광양-여수 (광양이 구간의 21% 지점 - 진짜 경유)
# 수도권 클러스터(서울/인천/부천/안양/안산/수원 등)에서 나온 6건은 비율상 "진짜 경유"로
# 나왔지만, 실제로 이 지역은 여러 갈래의 병렬 고속/간선도로가 촘촘히 존재해 하나의
# 우회 경로로 단정하기 어려워 그대로 둠 (topology_report.json에 원본 판정 기록 있음).
EXPRESSWAYS = [
    ("서울", "고양"), ("서울", "부천"),
    ("서울", "성남"), ("성남", "용인"), ("서울", "안양"),
    ("안양", "안산"), ("안산", "수원"), ("서울", "수원"),
    ("서울", "이천"), ("이천", "여주"), ("여주", "원주"),
    ("수원", "평택"), ("평택", "천안"), ("천안", "아산"),
    ("천안", "세종"), ("세종", "대전"),
    ("대전", "청주"), ("청주", "세종"), ("청주", "충주"),
    ("충주", "제천"), ("제천", "영주"), ("제천", "태백"),
    ("충주", "원주"), ("원주", "춘천"), ("서울", "춘천"),
    ("원주", "강릉"), ("강릉", "속초"), ("원주", "제천"),
    ("대전", "공주"), ("공주", "논산"), ("논산", "전주"),
    ("전주", "익산"), ("익산", "군산"), ("군산", "보령"),
    ("보령", "서산"), ("서산", "평택"), ("전주", "남원"),
    ("남원", "순천"), ("순천", "광양"),
    ("광주", "전주"), ("광주", "나주"), ("나주", "목포"),
    ("광주", "순천"), ("대전", "구미"), ("구미", "대구"),
    ("구미", "상주"), ("상주", "청주"), ("대구", "안동"),
    ("안동", "영주"), ("대구", "경주"), ("경주", "포항"),
    ("경주", "울산"), ("울산", "부산"), ("대구", "부산"),
    ("부산", "김해"), ("창원", "진주"),
    ("진주", "통영"), ("통영", "거제"), ("진주", "순천"),
    ("진주", "거창"), ("거창", "전주"), ("거창", "대구"),
    ("부천", "인천"), ("김해", "창원"), ("광양", "여수"),
]


def load_cache():
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"cities": {}, "edges": {}}


def save_cache(cache):
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)


def edge_key(a, b):
    return " - ".join(sorted([a, b]))


def main():
    cache = load_cache()

    print(f"[1/2] 도시 {len(CITY_NAMES)}개 실제 좌표 지오코딩 (OpenStreetMap Nominatim)")
    for name in CITY_NAMES:
        if name in cache["cities"]:
            continue
        try:
            lat, lon = ox.geocode(f"{name}, South Korea")
            cache["cities"][name] = [lat, lon]
            print(f"  {name}: ({lat:.4f}, {lon:.4f})")
        except Exception as e:
            print(f"  {name}: 지오코딩 실패 ({e}) - 건너뜀")
        time.sleep(1.1)  # Nominatim 이용 정책(초당 1회) 준수
        save_cache(cache)

    print(f"\n[2/2] 도로 간선 {len(EXPRESSWAYS)}개 실제 주행거리/시간 조회 (OSRM)")
    for a, b in EXPRESSWAYS:
        key = edge_key(a, b)
        if key in cache["edges"]:
            continue
        if a not in cache["cities"] or b not in cache["cities"]:
            print(f"  {key}: 좌표 없음 - 건너뜀")
            continue
        lat1, lon1 = cache["cities"][a]
        lat2, lon2 = cache["cities"][b]
        dist_km, dur_min = real_route(lat1, lon1, lat2, lon2)
        if dist_km is None:
            print(f"  {key}: OSRM 조회 실패 - 건너뜀")
            continue
        cache["edges"][key] = {"distance_km": dist_km, "duration_min": dur_min}
        print(f"  {key}: {dist_km:.1f}km, {dur_min:.0f}분")
        save_cache(cache)

    print(f"\n완료. {CACHE_FILE} 에 저장됨.")


if __name__ == "__main__":
    main()
