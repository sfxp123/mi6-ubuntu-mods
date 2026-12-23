# 内核改动记录

基线：`6.0.0-mi6-suspend1`（msm8998 / 小米 6 sagit），针对 DSI 面板刷新率与 Venus 硬编。

## DSI 60Hz

原厂/默认面板驱动为 1080x1920@30Hz 左右，以下三处配合后实测 60.16Hz：

1. `drivers/gpu/drm/msm/dsi/dsi_host.c`
   - 双倍请求补偿 `out_div`（DSI 时钟分频补偿），使链路速率满足 60Hz 时序。

2. `drivers/gpu/drm/msm/disp/dpu1/dpu_encoder_phys_cmd.c`
   - 将 `vsync_count` 调整为 `82`（匹配面板 60Hz 帧周期）。

3. `drivers/gpu/drm/msm/dsi/panel-jdi-fhd-r63452.c`
   - mode 改为 `1080x1920@60`，像素时钟 `145444 kHz`。

验证：`vbtest` 测得 60.16Hz，`glxgears` 约 68fps，Xorg glamor 使用 freedreno FD540。

## Venus 视频编码（v4l2m2m）

- 内核启用 `venus_enc` / `venus_dec`，编码设备为 `/dev/video1`（NV12 → H264/HEVC）。
- Sunshine 需使用带 v4l2m2m 编码器支持的构建（本仓库 `bin/sunshine-v4l2m2m`）。
- **Venus 要求编码宽度为 128 的整数倍**（否则 stride 对齐不一致导致花屏）：
  - 1280x720、1920x1080 正常
  - 1600x720、1080x1920 花屏
- 使用 `encoder = v4l2m2m` 时，Moonlight 客户端分辨率必须满足 128 对齐。

## GPU 白名单

设备上 `/usr/local/sbin/mi6-graphics-guard` 维护允许启用 GPU 硬件加速的内核 build-id 与 MSM 模块 id；
更换内核后需把新 build-id 加入 `KERNEL_IDS`，否则 Xorg 可能回退到软件渲染。
