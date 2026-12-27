# 知运随包的开源组件

## 中国历法

[6tail/lunar-python 1.5.1](https://pypi.org/project/lunar-python/1.5.1/) 采用 MIT 许可，原文见 [LICENSE](LICENSE)。项目为 [6tail/lunar-python](https://github.com/6tail/lunar-python)。

从 PyPI 官方分发的 `lunar_python-1.5.1.tar.gz` 仅保留 `lunar_python/` 下的 Python 源文件及根目录的 LICENSE。模块内部存在相互导入，所以保留整套可导入源文件。未带上构建目录、安装脚本和测试。源码未改动。

原始发布包的 SHA-256 为 `e7e3d3acd07d9bf3703230dbbba736457a438899d2f32d9c5d654f8fd1dcabe2`。

## 时区数据库

[Python tzdata 2026.6](https://pypi.org/project/tzdata/2026.6/) 许可及归属见 [tzdata-LICENSE](tzdata-LICENSE) 与 [tzdata-LICENSE_APACHE](tzdata-LICENSE_APACHE)。

从 PyPI 的 `tzdata-2026.6-py2.py3-none-any.whl` 抽取 49 个常用地区的 `tzdata/zoneinfo/` 二进制时区记录。文件 [zones.json](zones.json) 的键是 IANA 名称，值是对应原始 TZif 文件的 Base64 文本。仅做筛选和编码，未改时区规则，不含安装程序。原始分发包的 SHA-256 为 `0a10eec6e13ef16b627fabed9a5f2ba61a62b1c67f327305f4e7e412a70b4aec`。

先用系统或 Python 可见的 IANA 数据。只有目标时区不可用时才读取随包记录。若两边都找不到该名称，会明确提示，绝不默认为东八区。更新政策时应跟随最新时区规则复查历史与未来时间。

## 计算约定

- 日签以用户指定的公历日期查中国黄历，返回原始宜忌和中国历日节气。海外地区的节气交接可能属于当地另一天。
- 中国农历使用正月序号和独立的闰月标记，先换算公历。未声明闰月标记会要求确认。
- 年柱和月柱依交节瞬间决定。用出生地时区把民用时刻换算到历法库使用的固定 UTC+8。日柱以出生地民用日期计算，零点换日。23 点的时柱保留库的晚子时口径，不作真太阳时修正。
- 未知时间保留各可能时刻都成立的年、月、日柱，不显示时柱。只知道分钟时会检查完整一分钟。交节落在该分钟内时，隐藏存在分歧的柱。时钟回拨时核对两个可能瞬间，跳时导致用户指定时间不存在时给出提示。
- 五行配色是知运的穿衣灵感。木青绿、火暖红、土黄棕、金银白、水蓝黑。通用色按当日天干，个人色按出生日期天干。它不代表五行强弱或运势概率。

## 出生城市近似位置

[cities.json](cities.json) 的地名、城市代表点和时区来自 [GeoNames](https://www.geonames.org/) 的 [cities15000 数据集](https://download.geonames.org/export/dump/)（2026-12-27 快照），依 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 使用。知运筛选部分常见城市，整理中文名和别名，坐标取到千分之一度并转换为紧凑表格。仅供离线估算上升星座，非精确出生地址。中文名或记录用时有歧义时请先核对。
