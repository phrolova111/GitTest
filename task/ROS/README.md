# ROS 作业：模拟目标检测与节点通信

![ROS2 蓝色圆检测与三个节点通信示意图](../../assets/tasks/ros-node-flow-v2.png)

*任务流程示意图，非实际运行结果。*

使用 **Ubuntu 22.04 + ROS2 Humble**，选择 **Python 或 C++**，创建名为 `rm_vision_sim` 的功能包，包含以下三个节点。

## 1. 节点功能

### `camera_node`：图像发布者

- 使用 OpenCV 创建 640×480 像素的黑色背景图像，无需真实摄像头。
- 绘制半径为 20 像素的蓝色实心圆，使其在图像范围内随机缓慢移动。
- 以 10 Hz 向 `/image_raw` 发布图像，消息类型为 `sensor_msgs/msg/Image`。

### `detector_node`：目标检测器

- 订阅 `/image_raw`，接收 `sensor_msgs/msg/Image` 图像。
- 使用 OpenCV 将 BGR 图像转换为 HSV，通过颜色阈值分割找出蓝色区域，并计算其轮廓的几何中心。
- 向 `/target_position` 发布 `geometry_msgs/msg/PointStamped` 消息，将中心的像素坐标填入 `point.x`、`point.y`，并填写 `header` 中的时间戳。

### `logger_node`：日志记录器

- 订阅 `/target_position`，接收 `geometry_msgs/msg/PointStamped` 消息。
- 每收到一条消息，在终端打印目标坐标，例如：`Target detected at: [x=320.5, y=240.1]`。

## 2. 启动与测试

- 编写 `tracking_sim.launch.py`，一次启动上述三个节点。
- 提供 `test.sh` 或带 `test` 目标的 `Makefile`，完成 `colcon build`、加载环境和 `ros2 launch rm_vision_sim tracking_sim.launch.py`。运行时应能看到日志节点持续打印坐标。
- 在 README 中写明环境配置、构建和运行方法，以及手动验证步骤。系统启动后，应能在加载了 ROS2 和工作空间环境的新终端中执行以下命令，查看目标位置：

```bash
ros2 topic echo /target_position
```

## 作业效果

运行后，应能观察到以下结果：

- **图像内容**：查看 `/image_raw` 图像时，能看到 640×480 的黑色画面中有一个蓝色实心圆，蓝圆在画面内缓慢移动。
- **坐标输出**：终端持续打印检测到的圆心坐标，明确标出 `x`、`y`，单位为像素。坐标以图像左上角为原点，向右 x 增大，向下 y 增大。
- **图像与坐标对应**：蓝圆向右移动时，输出的 x 随之增大；向下移动时，y 随之增大。例如圆心在画面中央附近时，检测坐标应接近 `(320, 240)`。日志中的坐标应来自实际检测结果，并随蓝圆位置变化。
- **话题通信**：在另一个已加载环境的终端执行 `ros2 topic echo /target_position`，能持续收到坐标消息，其中 `point.x`、`point.y` 与日志打印的同一条消息对应。

展示测试结果时，可以把蓝圆画面和坐标日志放在同一张截图或一段录屏中，让查看者直接看懂“目标在哪里、程序检测到了什么位置”。

## 思考

如果图像中出现剧烈的光照变化，简单的颜色阈值分割可能会变得不稳定。完成作业后，可以进一步思考原因以及如何提升检测的鲁棒性。

## 代码与目录规范

- 以 `task/ROS/` 为工作空间，功能包放在其 `src/rm_vision_sim/` 下，包含节点源码、包声明、构建配置和 Launch 文件。
- 三个节点分工清楚，关键步骤有必要注释，话题和消息遵循任务要求。
- 依赖和文件路径配置清楚，确保能按 README 构建和启动；引用开源代码时注明来源并保留必要的许可证声明。

## 提交要求

- 提交功能包源码、构建配置、Launch 文件、`test.sh` 或带 `test` 目标的 `Makefile`，以及任务 README。
- README 写明环境、依赖、构建和测试命令及执行目录，展示图像与坐标对应的实际结果，说明未完成项。
- 用 `.gitignore` 排除构建产物、日志、虚拟环境和缓存。Git 提交说明具体改动，提交前按 README 检查能否复现。
- 提交时提供姓名或昵称、仓库链接、分支、提交号和结果材料位置，验收以该版本为准。

环境配置见[环境准备](../../ENV_SETUP.md)，相关教程见[学习资料与路径](../../LEARNING_RESOURCES.md)。

[返回培训考核首页](../../README.md)






## 实现与运行说明

### 运行环境

- Ubuntu 22.04.5 LTS
- ROS2 Humble
- Python 3.10.12
- OpenCV 4.5.4
- CPU：4 核
- ROS 中间件：CycloneDDS
- 图像分辨率：640×480
- 图像编码：bgr8

### 依赖安装

```bash
sudo apt update
sudo apt install -y \
  ros-humble-cv-bridge \
  ros-humble-rmw-cyclonedds-cpp \
  python3-opencv \
  python3-colcon-common-extensions
```

### 功能包结构

```text
task/ROS/
├── src/
│   └── rm_vision_sim/
│       ├── launch/
│       │   └── tracking_sim.launch.py
│       ├── rm_vision_sim/
│       │   ├── __init__.py
│       │   ├── camera_node.py
│       │   ├── detector_node.py
│       │   └── logger_node.py
│       ├── resource/rm_vision_sim
│       ├── package.xml
│       ├── setup.cfg
│       └── setup.py
├── docs/
│   └── ros_demo.webm
├── test.sh
└── README.md
```

### 节点与话题

| 节点 | 功能 | 话题 | 消息类型 |
| --- | --- | --- | --- |
| `camera_node` | 生成并发布蓝圆图像 | `/image_raw` | `sensor_msgs/msg/Image` |
| `detector_node` | 检测蓝圆并计算中心 | `/image_raw` 订阅 | `sensor_msgs/msg/Image` |
| `detector_node` | 发布蓝圆中心坐标 | `/target_position` | `geometry_msgs/msg/PointStamped` |
| `logger_node` | 打印目标坐标 | `/target_position` 订阅 | `geometry_msgs/msg/PointStamped` |

### 实现思路

`camera_node` 创建 640×480 的黑色 BGR 图像，绘制半径 20 的蓝色实心圆，并通过定时器以约 10 Hz 发布到 `/image_raw`。蓝圆每次移动少量像素，碰到图像边界时改变方向。

`detector_node` 使用 `cv_bridge` 将 ROS2 图像转换为 OpenCV BGR 图像，再转换为 HSV。蓝色区域使用以下阈值提取：

```python
lower_blue = np.array([100, 100, 80])
upper_blue = np.array([140, 255, 255])
```

随后使用形态学开闭运算去除噪点，查找所有轮廓并选择面积最大的轮廓。通过图像矩计算轮廓中心，并发布带有原始图像时间戳的 `PointStamped` 消息。

`logger_node` 订阅 `/target_position`，持续打印：

```text
Target detected at: [x=..., y=...]
```

### 构建

执行目录：

```bash
cd task/ROS
```

命令：

```bash
source /opt/ros/humble/setup.bash
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp

colcon build --symlink-install --packages-select rm_vision_sim
source install/setup.bash
```

### 分别运行节点

每个终端都需要加载环境：

```bash
source /opt/ros/humble/setup.bash
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
source ~/code/GitTest/task/ROS/install/setup.bash
```

运行相机：

```bash
ros2 run rm_vision_sim camera_node
```

运行检测器：

```bash
ros2 run rm_vision_sim detector_node
```

运行日志节点：

```bash
ros2 run rm_vision_sim logger_node
```

### 统一启动

```bash
cd task/ROS
source /opt/ros/humble/setup.bash
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
source install/setup.bash

ros2 launch rm_vision_sim tracking_sim.launch.py
```

也可以直接运行：

```bash
cd task/ROS
bash test.sh
```

`test.sh` 会构建功能包、加载工作空间，并启动三个节点。测试结束后使用 `Ctrl+C` 停止。

### 验证方法

统一启动成功后，在另一个加载了相同环境的终端执行：

```bash
ros2 node list
ros2 topic list
ros2 topic info /image_raw
ros2 topic info /target_position
ros2 topic echo /target_position --field point
```

预期节点：

```text
/camera_node
/detector_node
/logger_node
```

预期话题消息类型：

```text
/image_raw: sensor_msgs/msg/Image
/target_position: geometry_msgs/msg/PointStamped
```

### 实际运行结果

camera 节点内部发布频率稳定在约 10 Hz，实际日志示例：

```text
internal publish rate: 9.90 Hz, x=237.0, y=200.0
internal publish rate: 10.00 Hz, x=137.0, y=250.0
internal publish rate: 10.01 Hz, x=213.0, y=204.0
internal publish rate: 9.98 Hz, x=233.0, y=120.0
```

三个节点通过统一 Launch 启动成功，logger 持续收到并打印坐标：

```text
Target detected at: [x=317.0, y=238.0]
Target detected at: [x=314.0, y=236.0]
Target detected at: [x=311.0, y=234.0]
Target detected at: [x=308.0, y=232.0]
Target detected at: [x=305.0, y=230.0]
Target detected at: [x=302.0, y=228.0]
```

坐标持续变化，说明检测结果来自移动蓝圆，且三个节点通信正常。

### 运行录屏

[ROS2 蓝圆检测与通信运行录屏](docs/ros_demo.webm)

### 已知问题

在当前 VMware Ubuntu 环境中，`ros2 topic hz /image_raw` 的统计数据低于 camera 内部发布频率。每帧图像约占用 0.9 MB，Python 版 `ros2 topic hz` 处理大型 `Image.data` 时容易积压。camera 内部定时器日志稳定在约 10 Hz，detector 能持续接收图像并输出变化的坐标。

`rqt_image_view` 连续处理大图像时可能出现停止刷新或意外退出。验收录屏中包含蓝圆画面、三个节点运行日志以及持续变化的坐标输出。

### 参考资料

- ROS2 Humble 官方教程：https://docs.ros.org/en/humble/Tutorials.html
- 动手学 ROS2：https://fishros.com/d2lros2/#/
- OpenCV：https://docs.opencv.org/4.x/
- cv_bridge：https://github.com/ros-perception/vision_opencv/tree/humble/cv_bridge