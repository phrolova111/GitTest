"""
A* 栅格规划算法（纯 Python 版）

设计目标：
1. 尽量复用原始 a_star.py 的算法结构；
2. 不依赖 ROS2，便于在不同上层节点中复用；
3. 代码注释清晰，适合学习与调试。
"""

from __future__ import annotations

import math
from typing import Dict, List, Tuple


class AStarPlanner:
    """
    A* 栅格规划器（二维）。

    注意：
    - 该实现会**根据障碍物坐标自动推断地图边界**。
      因此上层在构造 `ox, oy` 时，应确保边界处也有点
      （或手动添加“边界锚点”），避免地图边界被缩小。
    """

    class Node:
        """
        栅格节点结构，用于 A* 搜索。

        说明：
        - x, y       : 栅格索引（整数）
        - cost       : 从起点到当前节点的累计代价 g(n)
        - parent_idx : 父节点索引，用于回溯路径
        """

        def __init__(self, x: int, y: int, cost: float, parent_idx: int) -> None:
            self.x = x                              # 栅格索引 x
            self.y = y                              # 栅格索引 y
            self.cost = cost                        # 从起点到当前节点的累计代价 g(n)
            self.parent_index = parent_idx          # 父节点索引，用于回溯路径

        def __str__(self) -> str:
            """
            返回节点的字符串表示
            """
            return f"{self.x},{self.y},{self.cost},{self.parent_index}"

    def __init__(self, ox: List[float], oy: List[float], resolution: float, rr: float) -> None:
        """
        初始化 A* 规划器。

        参数：
        - ox, oy     : 障碍物坐标列表（世界坐标系）
        - resolution: 栅格分辨率（米/格）
        - rr        : 机器人半径（用于障碍膨胀）
        """

        self.resolution = resolution                # 栅格分辨率（米/格）
        self.rr = rr                                # 机器人半径（用于障碍膨胀）  
        self.min_x, self.min_y = 0, 0               # 地图边界（由障碍物推断）最小 x 和 y 坐标
        self.max_x, self.max_y = 0, 0               # 最大 x 和 y 坐标
        self.x_width, self.y_width = 0, 0           # 栅格宽高（以“格子数量”为单位）
        self.obstacle_map: List[List[bool]] = []    # 障碍物栅格地图：True 表示有障碍，False 表示可通行
        self.motion = self.get_motion_model()       # 8 邻域移动模型
        self.calc_obstacle_map(ox, oy)              # 根据障碍物生成地图

    def planning(
        self,
        sx: float,
        sy: float,
        gx: float,
        gy: float,
    ) -> Tuple[List[float], List[float]]:
        """
        使用八邻域 A* 搜索从起点到目标的路径。

        返回顺序为：目标点 → 起点。
        上层节点会反转列表后再发布。
        """
        start_node = self.Node(
            self.calc_xy_index(sx, self.min_x),
            self.calc_xy_index(sy, self.min_y),
            0.0,
            -1,
        )

        goal_node = self.Node(
            self.calc_xy_index(gx, self.min_x),
            self.calc_xy_index(gy, self.min_y),
            0.0,
            -1,
        )

        if not self.verify_node(start_node):
            return [], []

        if not self.verify_node(goal_node):
            return [], []

        open_set: Dict[int, AStarPlanner.Node] = {}
        closed_set: Dict[int, AStarPlanner.Node] = {}

        start_index = self.calc_grid_index(start_node)
        open_set[start_index] = start_node

        found = False

        while open_set:
            # 从待扩展集合中选择 f = g + h 最小的节点。
            current_index = min(
                open_set,
                key=lambda index: (
                    open_set[index].cost
                    + self.calc_heuristic(
                        open_set[index],
                        goal_node,
                    )
                ),
            )

            current_node = open_set[current_index]

            # 找到目标后记录目标节点信息。
            if (
                current_node.x == goal_node.x
                and current_node.y == goal_node.y
            ):
                goal_node.x = current_node.x
                goal_node.y = current_node.y
                goal_node.cost = current_node.cost
                goal_node.parent_index = current_node.parent_index
                found = True
                break

            # 将当前节点从 open_set 移到 closed_set。
            open_set.pop(current_index)
            closed_set[current_index] = current_node

            # 扩展八个相邻节点。
            for motion_x, motion_y, move_cost in self.motion:
                candidate = self.Node(
                    current_node.x + int(motion_x),
                    current_node.y + int(motion_y),
                    current_node.cost + move_cost,
                    current_index,
                )

                # 排除越界节点和障碍节点。
                if not self.verify_node(candidate):
                    continue

                candidate_index = self.calc_grid_index(candidate)

                # 已扩展节点不再处理。
                if candidate_index in closed_set:
                    continue

                # 如果节点尚未出现，或者发现更短路径，则更新。
                if (
                    candidate_index not in open_set
                    or candidate.cost
                    < open_set[candidate_index].cost
                ):
                    open_set[candidate_index] = candidate

        if not found:
            return [], []

        return self.calc_final_path(
            goal_node,
            closed_set,
        )

    def calc_final_path(
        self,
        goal_node: Node,
        closed_set: Dict[int, Node],
    ) -> Tuple[List[float], List[float]]:
        rx: List[float] = []
        ry: List[float] = []

        node = goal_node

        while True:
            rx.append(
                self.calc_grid_position(
                    node.x,
                    self.min_x,
                )
            )
            ry.append(
                self.calc_grid_position(
                    node.y,
                    self.min_y,
                )
            )

            if node.parent_index == -1:
                break

            parent_node = closed_set.get(node.parent_index)

            if parent_node is None:
                return [], []

            node = parent_node

        return rx, ry

    @staticmethod
    def calc_heuristic(n1: Node, n2: Node) -> float:
        """使用欧氏距离估计两个节点之间的距离。"""
        return math.hypot(
            n1.x - n2.x,
            n1.y - n2.y,
        )
    

    def calc_grid_position(self, index: int, min_position: float) -> float:
        """
        将栅格索引转换为世界坐标。

        注意：
        - 该实现使用“栅格左下角”坐标，而非中心坐标。
        - 若需要中心坐标，可在外部加 0.5 * resolution。
        """

        return index * self.resolution + min_position

    def calc_xy_index(self, position: float, min_pos: float) -> int:
        """
        将世界坐标转换为栅格索引。
        """

        return round((position - min_pos) / self.resolution)

    def calc_grid_index(self, node: Node) -> int:
        """
        计算节点的唯一索引。

        说明：
        - 该索引只用于在 open/closed set 中做字典键；
        - 与 obstacle_map 的索引无直接关系。
        """

        return (node.y - self.min_y) * self.x_width + (node.x - self.min_x)

    def verify_node(self, node: Node) -> bool:
        """
        检查节点是否可用（边界 + 碰撞）。
        """

        px = self.calc_grid_position(node.x, self.min_x)
        py = self.calc_grid_position(node.y, self.min_y)

        # 边界检查
        if px < self.min_x or py < self.min_y or px >= self.max_x or py >= self.max_y:
            return False

        # 碰撞检查
        if self.obstacle_map[node.x][node.y]:
            return False

        return True

    def calc_obstacle_map(self, ox: List[float], oy: List[float]) -> None:
        """
        根据障碍物坐标生成栅格地图。

        关键点：
        - 地图边界由障碍物的最小/最大坐标推断；
        - 若障碍物不包含边界点，地图范围会被“缩小”。
        """

        self.min_x = round(min(ox))
        self.min_y = round(min(oy))
        self.max_x = round(max(ox))
        self.max_y = round(max(oy))

        self.x_width = round((self.max_x - self.min_x) / self.resolution)
        self.y_width = round((self.max_y - self.min_y) / self.resolution)

        # 初始化障碍栅格
        self.obstacle_map = [[False for _ in range(self.y_width)] for _ in range(self.x_width)]

        # 对每个栅格点，判断是否与障碍物距离 <= rr
        for ix in range(self.x_width):
            x = self.calc_grid_position(ix, self.min_x)
            for iy in range(self.y_width):
                y = self.calc_grid_position(iy, self.min_y)
                for iox, ioy in zip(ox, oy):
                    d = math.hypot(iox - x, ioy - y)
                    if d <= self.rr:
                        self.obstacle_map[ix][iy] = True
                        break

    @staticmethod
    def get_motion_model() -> List[List[float]]:
        """
        8 邻域动作模型（dx, dy, cost）。
        """

        return [
            [1, 0, 1],
            [0, 1, 1],
            [-1, 0, 1],
            [0, -1, 1],
            [-1, -1, math.sqrt(2)],
            [-1, 1, math.sqrt(2)],
            [1, -1, math.sqrt(2)],
            [1, 1, math.sqrt(2)],
        ]

