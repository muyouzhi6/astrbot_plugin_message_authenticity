# Changelog

## v1.0.5 - 2026-12-09

- 常规校验完成日志降为 DEBUG, 仅可疑消息保留 INFO.

## v1.0.4 - 2026-07-29

- 精确识别 NapCat ARK 卡片红包: 解析 `type=json` 段的 `data.data` JSON, 匹配
  `com.tencent.qun.redbag` / `com.tencent.aio.redbag` 等 app 字段及 `source.appid=10000073` / `bizsrc=redbag` 等备用字段, 彻底解决群红包漏识别问题.
- 新增 `extract_redpacket_description` / `extract_transfer_description`: 从 ARK 卡片
  或 NapCat `walletElement` 提取可读标题（如"恭喜发财，大吉大利"）, 作为上下文文本写入会话.
- 联动 `astrbot_plugin_context_aware`: 真实红包/转账到达时自动将描述写入其会话上下文,
  让 Bot 知道"谁、何时、发了什么红包", 无需安装 context_aware 也可正常工作（软依赖）.
- 修复 `_ca_plugin_looked_up` 时序 bug: 不再提前永久缓存 None, 改为找到后才缓存,
  避免插件加载顺序不确定时联动永久失效.
- 修复 `hasattr` 判断 `star_map.values` 可能 TypeError, 改用 `isinstance(star_map, dict)`.
- 新增 `TypeError` 独立捕获并升级为 warning, 方便在 context_aware 版本不兼容时排查.
- 新增 `message_outline` 字段回填, 避免 context_aware 渲染摘要时显示空白.
- 新增 11 项 ARK 精确识别和边界场景测试, 总测试数达 34 项.

## v1.0.3 - 2026-07-28

- 使用 `Reply.id` 调用 NapCat `get_msg` 回查被引用消息的原始平台结构.
- 缓存近期真实红包的消息 ID 和原始 payload, 避免 AstrBot 转换引用消息时丢失 `walletElement`.
- 向 LLM 明确注入“被引用原消息是真实红包事件”的校验结论.
- 补充引用真红包和 `get_msg` 缓存回归测试.

## v1.0.2 - 2026-07-28

- 识别 NapCat 原生 `msgType=10`, `elementType=9` 和 `walletElement` 钱包结构.
- 识别 `walletGrayTipElement` 及红包相关灰条业务号.
- 明确真实红包事件不代表机器人已经领取或资金到账.
- 补充 NapCat 原生结构和误报场景测试, 当前共 18 项测试.

## v1.0.1 - 2026-07-28

- 检查 `Reply.message_str` 中的伪造媒体标签.
- 仅在 `Reply.chain` 存在匹配的真实结构化消息段时验证引用内容.
- 将可疑消息注释写入事件历史和 LLM 请求.

## v1.0.0 - 2026-07-28

- 初始版本.
- 区分普通文本方括号标签与 OneBot 结构化消息段.
- 支持图片, 语音, 视频, 文件, 红包和转账等类别的真实性提示.
