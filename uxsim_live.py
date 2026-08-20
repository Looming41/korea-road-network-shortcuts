"""
시뮬레이션이 "계산되는 동안" 화면에 차량이 실시간으로 움직이는 걸 직접 보여주는 스크립트.

  UXsim 자체에는 계산과 동시에 보여주는 기능이 없다(network_fancy는 시뮬레이션이 다
  끝난 뒤에야 GIF를 만들 수 있음). 그래서 exec_simulation()을 CHUNK초씩 아주 잘게
  나눠서 반복 호출하고, 매번 그 시점 차량들의 위치를 계산해서 화면을 새로 그리는
  방식으로 "실시간 재생"을 직접 구현했다.

  실행하면 matplotlib 창이 뜨고, 도로망 위에서 점(차량)들이 실제로 움직이는 걸 볼 수 있다.
  점 색깔 = 그 순간 속도 (초록 = 자유속도로 쌩쌩, 빨강 = 정체로 거의 정지).
"""
import time
import matplotlib.pyplot as plt
plt.rcParams["font.family"] = "Malgun Gothic"  # 한글 깨짐(글자가 네모로 보이는 것) 방지 - Windows 기본 한글 폰트
plt.rcParams["axes.unicode_minus"] = False
from uxsim_test import build_world

CANDIDATE = [("수원", "논산")]   # 신설 도로 후보. 현재 도로망만 보려면 [] 로 바꾸기
TMAX = 9000                      # 시뮬레이션 길이(초). 수요는 0~7200초에 몰림
CHUNK = 30                       # 몇 초 계산할 때마다 화면을 갱신할지
PACE = 0.02                      # 화면 갱신마다 추가로 쉬는 시간(초). 0으로 하면 컴퓨터가 계산하는 속도 그대로

W = build_world(CANDIDATE, name="live", tmax=TMAX)

fig, ax = plt.subplots(figsize=(7, 9))
for link in W.LINKS:
    ax.plot([link.start_node.x, link.end_node.x], [link.start_node.y, link.end_node.y],
            color="#cccccc", linewidth=1, zorder=1)
for node in W.NODES:
    ax.plot(node.x, node.y, "o", color="#999999", markersize=2, zorder=1)
ax.set_xticks([])
ax.set_yticks([])
ax.set_aspect("equal")

scat = ax.scatter([], [], s=14, c=[], cmap="RdYlGn", vmin=0, vmax=1, zorder=2)
title = ax.set_title("")
fig.tight_layout()
plt.ion()
plt.show()

while W.check_simulation_ongoing():
    W.exec_simulation(duration_t=CHUNK)

    xy, speed_ratio = [], []
    for veh in W.VEHICLES_RUNNING.values():
        link = veh.link
        alpha = veh.x / link.length
        x = link.start_node.x * (1 - alpha) + link.end_node.x * alpha
        y = link.start_node.y * (1 - alpha) + link.end_node.y * alpha
        xy.append((x, y))
        speed_ratio.append(veh.v / link.u if link.u > 0 else 1)

    scat.set_offsets(xy)
    scat.set_array(speed_ratio)
    title.set_text(f"t = {W.TIME:.0f}초 / {TMAX}초   (주행중 {len(xy)}대)")
    plt.pause(0.001)
    if PACE:
        time.sleep(PACE)

plt.ioff()
title.set_text(f"시뮬레이션 종료 (t = {TMAX}초)")
plt.show()
