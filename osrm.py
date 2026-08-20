"""OSRM(공개 라우팅 엔진) 기반 실제 도로 주행거리/시간/경로선 조회 유틸."""
import time
import requests

OSRM_URL = "http://router.project-osrm.org/route/v1/driving/{lon1},{lat1};{lon2},{lat2}?overview=false"
OSRM_GEOM_URL = ("http://router.project-osrm.org/route/v1/driving/"
                  "{lon1},{lat1};{lon2},{lat2}?overview=full&geometries=geojson")


def real_route(lat1, lon1, lat2, lon2, retries=3, polite_delay=0.6):
    """실제 도로망 기준 주행거리(km)와 소요시간(분)을 OSRM에서 조회."""
    url = OSRM_URL.format(lon1=lon1, lat1=lat1, lon2=lon2, lat2=lat2)
    for attempt in range(retries):
        try:
            r = requests.get(url, timeout=15)
            r.raise_for_status()
            data = r.json()
            if data.get("code") == "Ok":
                route = data["routes"][0]
                time.sleep(polite_delay)
                return route["distance"] / 1000.0, route["duration"] / 60.0
        except Exception:
            time.sleep(1.5 * (attempt + 1))
    return None, None


def real_route_geometry(lat1, lon1, lat2, lon2, retries=3, polite_delay=0.6):
    """실제 주행 경로선(위경도 점 리스트)과 거리(km)/시간(분)을 OSRM에서 조회."""
    url = OSRM_GEOM_URL.format(lon1=lon1, lat1=lat1, lon2=lon2, lat2=lat2)
    for attempt in range(retries):
        try:
            r = requests.get(url, timeout=20)
            r.raise_for_status()
            data = r.json()
            if data.get("code") == "Ok":
                route = data["routes"][0]
                coords = route["geometry"]["coordinates"]  # [[lon, lat], ...]
                points = [(lat, lon) for lon, lat in coords]
                time.sleep(polite_delay)
                return points, route["distance"] / 1000.0, route["duration"] / 60.0
        except Exception:
            time.sleep(1.5 * (attempt + 1))
    return None, None, None
