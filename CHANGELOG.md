# Changelog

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
