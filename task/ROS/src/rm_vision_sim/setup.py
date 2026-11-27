import os
from setuptools import find_packages, setup

package_name = 'rm_vision_sim'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
    (
        "share/ament_index/resource_index/packages",
        ["resource/" + package_name],
    ),
    (
        "share/" + package_name,
        ["package.xml"],
    ),
    (
        os.path.join("share", package_name, "launch"),
        ["launch/tracking_sim.launch.py"],
    ),
],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='phrolova',
    maintainer_email='guo2052532984@outlook.com',
    description='TODO: Package description',
    license='TODO: License declaration',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
    "console_scripts": [
        "camera_node = rm_vision_sim.camera_node:main",
        "logger_node = rm_vision_sim.logger_node:main",
        "detector_node = rm_vision_sim.detector_node:main",
    ],
},)