"""The hedge maze for short 10, in metres north/east of home. Shared by the flight and the render."""
OUTER = [(-6, -6), (-6, 56), (56, 56), (56, -6)]
T = 2.0   # hedge thickness (thicker than 0.71 x OA_MARGIN_MAX, or Dijkstra drops the hedge-end nodes)
def hwall(n, e0, e1): return [(n - T / 2, e0), (n - T / 2, e1), (n + T / 2, e1), (n + T / 2, e0)]
def vwall(e, n0, n1): return [(n0, e - T / 2), (n1, e - T / 2), (n1, e + T / 2), (n0, e + T / 2)]
# Hedges poke 1 m past the outer fence so no corner sits exactly on it. Four rows make a serpentine.
WALLS = [hwall(10, -7, 40), hwall(22, 12, 57), hwall(34, -7, 40), hwall(44, 12, 57)]
START, GOAL = (0, 0), (50, 50)

# The same maze as one inclusion polygon (the corridor outline), which is how ArduPilot's own path-planning
# autotest builds its maze. Dijkstra can't plan with hedges that touch the outer fence, so the flight uses this.
h = T / 2
FENCE = [(-6, -6), (-6, 56), (22 - h, 56), (22 - h, 12), (22 + h, 12), (22 + h, 56), (44 - h, 56), (44 - h, 12),
         (44 + h, 12), (44 + h, 56), (56, 56), (56, -6), (34 + h, -6), (34 + h, 40), (34 - h, 40), (34 - h, -6),
         (10 + h, -6), (10 + h, 40), (10 - h, 40), (10 - h, -6)]
