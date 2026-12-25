#ifndef A_STAR_CPP__A_STAR_PLANNER_HPP_
#define A_STAR_CPP__A_STAR_PLANNER_HPP_

#include <cstdint>
#include <vector>

namespace a_star_cpp
{

struct Point
{
  double x{0.0};
  double y{0.0};
};

struct GridMap
{
  int width{0};
  int height{0};
  double resolution{1.0};
  double origin_x{0.0};
  double origin_y{0.0};

  // 1 表示障碍，0 表示可通行。
  std::vector<std::uint8_t> occupied;

  int index(int x, int y) const
  {
    return y * width + x;
  }

  bool contains(int x, int y) const
  {
    return (
      x >= 0 &&
      y >= 0 &&
      x < width &&
      y < height
    );
  }

  bool isOccupied(int x, int y) const
  {
    if (!contains(x, y)) {
      return true;
    }

    return occupied[index(x, y)] != 0;
  }
};

class AStarPlanner
{
public:
  explicit AStarPlanner(GridMap map);

  std::vector<Point> plan(
    const Point & start,
    const Point & goal
  ) const;

private:
  GridMap map_;

  bool worldToGrid(
    const Point & point,
    int & x,
    int & y
  ) const;

  Point gridToWorld(int x, int y) const;

  static double heuristic(int x1, int y1, int x2, int y2);
};

}  // namespace a_star_cpp

#endif  // A_STAR_CPP__A_STAR_PLANNER_HPP_