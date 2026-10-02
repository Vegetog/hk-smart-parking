# 演示材料

- `narration.md`：按九个一分钟章节编排的可编辑中文讲解稿。
- `parking-technical-demo-draft.mp4`：由 scripts/build_video.py 生成，九分钟技术草稿；系统合成旁白，需组员复核。
- `browser-flow.webm`、`settlement-flow.webm`：实际浏览器操作的原始录屏。原始录屏包含操作间停留，不是最终剪辑。
- `manifest.json`：视频分段长度、旁白原时长与速度调整。

超过十分钟停车的开始和结束使用真实系统时间。等待时间未在技术草稿中完整播放；真实开始/结束、706 秒时长及付款/收入由 docs/evidence/real-settlement.json 支撑。自动测试中的可控时间仅用于测试库，不伪装成实时演示。

视频文件未上传、未获得课程提交回执。最终小组视频可按此稿重新配音或替换合成旁白，并补充真实成员贡献及可访问链接。视频大文件不纳入源码 Git 默认提交。

真实最后一位容量竞争使用 HTTP API，证据为 docs/evidence/live-capacity-race.json。该实验通过正常模拟停车把 26 个准确外部空位降至 1 个有效名额；并发请求分别返回 201 与 409，随后正常结算并退出临时玩家。视频图卡引用该证据，不把它描述为浏览器录屏。
