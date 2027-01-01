# 智控面板（FACET Manager）

[English](README.md) · [FACET Panel 固件](https://github.com/HerbertHe/facet-panel)

面向 JC3248W535 / JC3248W535C ESP32-S3 智能家居控制屏的 Home Assistant HACS 集成。智控面板（FACET Panel）负责设备端的触屏 UI；智控面板（FACET Manager） 负责从 HA 中选择、整理及同步每块面板真正需要的信息。两个项目均以 GPL-3.0-only 开源，独立发布、不需要额外 Docker、数据库或 HA 长期访问令牌。

![管理器示意](docs/manager-desktop-zh.png)

*通过实际管理器前端和虚构实体渲染的界面示意，右侧为触屏目录预览，不是硬件实拍。*

## 功能

- 按已配对的 ESPHome 配置条目绑定面板，支持多面板独立配置。
- 通过 HA 区域、设备与实体注册表归类，设置房间及实体显示、别名、排序、收藏、房间覆盖；默认过滤诊断、配置、技术区、敏感操作和面板自身实体。
- HAIR 遥控按钮需手动选择；管理器按关联设备分组，面板固件仍以房间内实体列表显示。
- 保留天气、和风天气 Pro 预警、Mesh 状态以及原有天气预报方式；可指定数据源。
- 状态变化合并同步，未变化的快照不发送；v2 完整快照协议避免缺失数据清空旧目录。
- 支持发送任务反馈文字通知；仅在面板点击扬声器、明确配置 TTS 引擎和本面板媒体播放器时播报。不自动播放声音或娱乐媒体，不使用 TF 卡。

## 安装

建议使用 Home Assistant 2026.12.2 或更高版本（已核对该版本官方接口）、FACET Panel 0.2.0-beta.1 或更高版本；旧版 0.1.22 仅支持目录同步和原通知。

1. 在 HA 的「设置 → 设备与服务 → ESPHome」添加并配对 FACET Panel。若需控制家庭设备，启用 ESPHome 的「允许设备执行 Home Assistant 操作」。
2. **停用原有 FACET companion YAML 的目录同步自动化**，保留其他配置。每块面板只能由一个目录提供者同步，检测到原始 `facet_panel_area_catalog` 自动化启用时管理器会拒绝同步。
3. HACS → 自定义存储库 → 添加 `HerbertHe/ha-facet-panel`，类别选择「集成」，下载并重启 HA。也可手动将 `custom_components/facet_panel` 复制到 HA 配置目录下的 `custom_components` 后重启。
4. 「设置 → 设备与服务 → 添加集成」搜索 FACET Manager，选择实际配对的 ESPHome 面板。
5. HA 管理员侧边栏打开智控面板，配置数据源、房间和实体，预览后保存并同步。

注意：管理器控制的是设备端目录与交互体验，不是 ESPHome 已配对设备的权限隔离层。HA 自身服务权限仍生效。

## 任务通知

HA 自动化或脚本可调用：

```yaml
action: facet_panel.send_notice
data:
  panel: "<管理器界面显示的配置条目 ID>"
  message: "任务已完成"
```

文字上限 500 字符，新版固件进入有限通知列表而不抢占交互。选择 TTS 和该面板自己的媒体播放器后，用户点击扬声器才播报实际发给该设备的最近通知，限制最近 20 条和播报频率。可指定播报语言（例如 zh-CN），自动模式下谷歌翻译遇到中文使用普通话，其他引擎按默认语言。只有引擎与面板自己的公告播放器均可用时才允许语音，返回结果仅代表 HA 接受请求，不代表真实播放已经完成。旧固件延用原通知页面，不支持点击播报。

任务接收不等于实际完成。空调、窗帘、灯等应以 HA 状态观察为结果；IR/RF 若没有独立反馈传感器，仅能表示信号已发送，而非验证真实设备已执行。

## 开发

```sh
python3 -m unittest discover -s tests -v
python3 -m compileall -q custom_components
node --check custom_components/facet_panel/frontend/panel.js
```

[同步协议](docs/protocol.md)包含测试用例。当前为 0.1.x 开发版，已通过隔离的模拟测试，仍需真实 HA 与硬件联合验收后才能宣称稳定 1.0。

## 协议

[GPL-3.0-only](LICENSE)。
