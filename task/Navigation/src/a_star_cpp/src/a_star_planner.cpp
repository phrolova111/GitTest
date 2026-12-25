#include "a_star_cpp/a_star_planner.hpp"

#include <algorithm>
#include <cmath>
#include <limits>
#include <queue>
#include <utility>

namespace
{

constexpr double kInfinity =
  std::numeric_limits<double>::infinity();

constexpr double kDiagonalCost =
  1.4142135623730951;

struct QueueItem
{
  double f;
  double g;
  int x;
  int y;
};

struct QueueCompare
{
  bool operator()(
    const QueueItem & a,
    const QueueItem & b
  ) const
  {
    return a.f > b.f;
  }
};

}  // namespace

namespace a_star_cpp
{

AStarPlanner::AStarPlanner(GridMap map)
: map_(std::move(map))
{
}

bool AStarPlanner::worldToGrid(
  const Point & point,
  int & x,
  int & y
) const
{
  if (map_.resolution <= 0.0) {
    return false;
  }

  x = static_cast<int>(
    std::floor(
      (point.x - map_.origin_x)
      / map_.resolution
    )
  );

  y = static_cast<int>(
    std::floor(
      (point.y - map_.origin_y)
      / map_.resolution
    )
  );

  return map_.contains(x, y);
}

Point AStarPlanner::gridToWorld(int x, int y) const
{
  // 使用栅格中心作为路径点，便于在 RViz 中查看。
  return Point{
    map_.origin_x + (x + 0.5) * map_.resolution,
    map_.origin_y + (y + 0.5) * map_.resolution,
  };
}

double AStarPlanner::heuristic(
  int x1,
  int y1,
  int x2,
  int y2
)
{
  return std::hypot(
    static_cast<double>(x1 - x2),
    static_cast<double>(y1 - y2)
  );
}

std::vector<Point> AStarPlanner::plan(
  const Point & start,
  const Point & goal
) const
{
  if (
    map_.width <= 0 ||
    map_.height <= 0 ||
    map_.occupied.size() !=
      static_cast<std::size_t>(
        map_.width * map_.height
      )
  ) {
    return {};
  }

  int start_x = 0;
  int start_y = 0;
  int goal_x = 0;
  int goal_y = 0;

  if (!worldToGrid(start, start_x, start_y)) {
    return {};
  }

  if (!worldToGrid(goal, goal_x, goal_y)) {
    return {};
  }

  if (
    map_.isOccupied(start_x, start_y) ||
    map_.isOccupied(goal_x, goal_y)
  ) {
    return {};
  }

  const int start_index =
    map_.index(start_x, start_y);
  const int goal_index =
    map_.index(goal_x, goal_y);

  if (start_index == goal_index) {
    return {
      gridToWorld(start_x, start_y),
    };
  }

  const int cell_count =
    map_.width * map_.height;

  std::vector<double> best_g(
    cell_count,
    kInfinity
  );
  std::vector<int> parent(
    cell_count,
    -1
  );
  std::vector<std::uint8_t> closed(
    cell_count,
    0
  );

  std::priority_queue<
    QueueItem,
    std::vector<QueueItem>,
    QueueCompare
  > open_queue;

  best_g[start_index] = 0.0;

  open_queue.push(
    QueueItem{
      heuristic(
        start_x,
        start_y,
        goal_x,
        goal_y
      ),
      0.0,
      start_x,
      start_y,
    }
  );

  constexpr int directions[8][3] = {
    {1, 0, 1},
    {0, 1, 1},
    {-1, 0, 1},
    {0, -1, 1},
    {-1, -1, 1},
    {-1, 1, 1},
    {1, -1, 1},
    {1, 1, 1},
  };

  bool found_goal = false;

  while (!open_queue.empty()) {
    const QueueItem current =
      open_queue.top();

    open_queue.pop();

    const int current_index =
      map_.index(current.x, current.y);

    if (closed[current_index]) {
      continue;
    }

    closed[current_index] = 1;

    if (current_index == goal_index) {
      found_goal = true;
      break;
    }

    for (const auto & direction : directions) {
      const int dx = direction[0];
      const int dy = direction[1];

      const int next_x = current.x + dx;
      const int next_y = current.y + dy;

      if (map_.isOccupied(next_x, next_y)) {
        continue;
      }

      const int next_index =
        map_.index(next_x, next_y);

      if (closed[next_index]) {
        continue;
      }

      // 斜向移动时，不允许从两个障碍之间穿过去。
      if (dx != 0 && dy != 0) {
        if (
          map_.isOccupied(
            current.x + dx,
            current.y
          ) ||
          map_.isOccupied(
            current.x,
            current.y + dy
          )
        ) {
          continue;
        }
      }

      const double movement_cost =
        (dx != 0 && dy != 0)
        ? kDiagonalCost
        : 1.0;

      const double next_g =
        current.g + movement_cost;

      if (next_g >= best_g[next_index]) {
        continue;
      }

      best_g[next_index] = next_g;
      parent[next_index] = current_index;

      const double next_f =
        next_g +
        heuristic(
          next_x,
          next_y,
          goal_x,
          goal_y
        );

      open_queue.push(
        QueueItem{
          next_f,
          next_g,
          next_x,
          next_y,
        }
      );
    }
  }

  if (!found_goal) {
    return {};
  }

  std::vector<Point> path;
  int current_index = goal_index;

  while (current_index != -1) {
    const int x =
      current_index % map_.width;
    const int y =
      current_index / map_.width;

    path.push_back(
      gridToWorld(x, y)
    );

    if (current_index == start_index) {
      break;
    }

    current_index =
      parent[current_index];
  }

  if (
    path.empty() ||
    parent[start_index] != -1
  ) {
    return {};
  }

  // parent 记录的是“起点 → 目标”，
  // 当前回溯得到“目标 → 起点”，需要反转。
  std::reverse(
    path.begin(),
    path.end()
  );

  return path;
}

}  // namespace a_star_cpp