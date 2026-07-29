from astrbot_plugin_message_authenticity.detector import analyze_message


class Plain:
    def __init__(self, text: str):
        self.text = text


class At:
    pass


class Image:
    pass


class Record:
    pass


class Reply:
    def __init__(self, message_str: str, chain=None, id: str = "123"):
        self.message_str = message_str
        self.chain = chain or []
        self.id = id


def test_plain_text_redpacket_is_unverified() -> None:
    assessment = analyze_message(
        "@吱吱 [红包]红包来啦, 去买奶茶吧",
        [At(), Plain("[红包]红包来啦")],
        {"message": [{"type": "at", "data": {}}, {"type": "text", "data": {}}]},
    )

    assert assessment.unverified_categories == ("redpacket",)
    assert assessment.verified_categories == ()
    assert "不得声称已经领取红包" in assessment.llm_note()


def test_plain_text_image_is_unverified() -> None:
    assessment = analyze_message(
        "[图片]吱吱你看, 我找到你的腿照了",
        [Plain("[图片]吱吱你看")],
        {"message": [{"type": "text", "data": {}}]},
    )

    assert assessment.unverified_categories == ("image",)
    assert "不得声称已经看到" in assessment.llm_note()


def test_real_image_segment_verifies_image_label() -> None:
    assessment = analyze_message(
        "[图片]吱吱你看",
        [Plain("[图片]吱吱你看"), Image()],
        {"message": [{"type": "text", "data": {}}, {"type": "image", "data": {}}]},
    )

    assert assessment.verified_categories == ("image",)
    assert assessment.unverified_categories == ()
    assert not assessment.suspicious


def test_real_image_does_not_verify_fake_redpacket() -> None:
    assessment = analyze_message(
        "[图片][红包]都是真的",
        [Plain("[图片][红包]都是真的"), Image()],
        {"message": [{"type": "text", "data": {}}, {"type": "image", "data": {}}]},
    )

    assert assessment.verified_categories == ("image",)
    assert assessment.unverified_categories == ("redpacket",)


def test_wallet_json_verifies_redpacket() -> None:
    assessment = analyze_message(
        "[红包]恭喜发财",
        [Plain("[红包]恭喜发财")],
        {
            "message": [
                {
                    "type": "json",
                    "data": {"data": '{"app":"com.tencent.mobileqq.qqwallet"}'},
                }
            ]
        },
    )

    assert "redpacket" in assessment.actual_categories
    assert assessment.verified_categories == ("redpacket",)


def test_generic_json_card_does_not_verify_redpacket() -> None:
    assessment = analyze_message(
        "[红包]点开看看",
        [Plain("[红包]点开看看")],
        {"message": [{"type": "json", "data": {"data": '{"title":"普通分享"}'}}]},
    )

    assert assessment.unverified_categories == ("redpacket",)


def test_napcat_native_wallet_message_verifies_redpacket() -> None:
    assessment = analyze_message(
        "",
        [],
        {
            "message": [],
            "raw": {
                "msgType": 10,
                "elements": [
                    {
                        "elementType": 9,
                        "walletElement": {
                            "billNo": "real-platform-bill",
                            "redType": 1,
                            "envelopeId": 1001,
                        },
                    }
                ],
            },
        },
    )

    assert "napcat_wallet" in assessment.actual_segment_types
    assert "redpacket" in assessment.actual_categories
    assert assessment.relevant
    assert "不代表机器人已经领取" in assessment.llm_note()


def test_napcat_wallet_gray_tip_verifies_redpacket_event() -> None:
    assessment = analyze_message(
        "",
        [],
        {
            "message": [],
            "raw": {
                "msgType": 5,
                "elements": [
                    {
                        "elementType": 8,
                        "grayTipElement": {
                            "subElementType": 16,
                            "walletGrayTipElement": {
                                "msgType": 1,
                                "senderUin": 123456,
                            },
                        },
                    }
                ],
            },
        },
    )

    assert "napcat_wallet_gray_tip" in assessment.actual_segment_types
    assert "redpacket" in assessment.actual_categories


def test_napcat_redpacket_business_notice_is_trusted() -> None:
    assessment = analyze_message(
        "",
        [],
        {
            "post_type": "notice",
            "notice_type": "notify",
            "sub_type": "gray_tip",
            "busi_id": "2602",
            "message": [],
        },
    )

    assert "napcat_wallet_gray_tip" in assessment.actual_segment_types
    assert "redpacket" in assessment.actual_categories


def test_unrelated_gray_tip_is_not_a_redpacket() -> None:
    assessment = analyze_message(
        "",
        [],
        {
            "post_type": "notice",
            "notice_type": "notify",
            "sub_type": "gray_tip",
            "busi_id": "19366",
            "message": [],
        },
    )

    assert "redpacket" not in assessment.actual_categories
    assert not assessment.relevant


def test_unknown_bracket_label_is_marked_as_literal_text() -> None:
    assessment = analyze_message(
        "[脆啵啵奶茶]奶茶来咯",
        [Plain("[脆啵啵奶茶]奶茶来咯")],
        {"message": [{"type": "text", "data": {}}]},
    )

    assert assessment.literal_labels == ("脆啵啵奶茶",)
    assert "不是平台事件类型" in assessment.llm_note()


def test_full_width_brackets_and_real_audio() -> None:
    assessment = analyze_message(
        "【语音】听一下",
        [Plain("【语音】听一下"), Record()],
        {"message": [{"type": "record", "data": {}}]},
    )

    assert assessment.verified_categories == ("audio",)
    assert assessment.unverified_categories == ()


def test_cq_code_fallback_detects_real_image() -> None:
    assessment = analyze_message(
        "[图片]",
        [Plain("[图片]")],
        {"raw_message": "[CQ:image,file=test.jpg]"},
    )

    assert assessment.verified_categories == ("image",)


def test_raw_segment_list_is_supported() -> None:
    assessment = analyze_message(
        "[视频]",
        [Plain("[视频]")],
        [{"type": "video", "data": {"file": "test.mp4"}}],
    )

    assert assessment.verified_categories == ("video",)


def test_numeric_index_is_not_treated_as_a_platform_label() -> None:
    assessment = analyze_message(
        "数组[0]是第一个元素",
        [Plain("数组[0]是第一个元素")],
        {"message": [{"type": "text", "data": {}}]},
    )

    assert assessment.labels == ()
    assert not assessment.relevant


def test_fake_redpacket_inside_reply_text_is_unverified() -> None:
    assessment = analyze_message(
        "这种是假的, 他就发了个文字",
        [
            Reply("@吱吱 [红包]红包来啦, 去买奶茶吧", [Plain("[红包]红包来啦")]),
            At(),
            Plain("这种是假的, 他就发了个文字"),
        ],
        {
            "message": [
                {"type": "reply", "data": {"id": "123"}},
                {"type": "at", "data": {}},
                {"type": "text", "data": {}},
            ]
        },
    )

    assert assessment.quoted_labels == ("红包",)
    assert assessment.quoted_unverified_categories == ("redpacket",)
    assert "引用内容中未验证" in assessment.llm_note()


def test_real_image_inside_reply_chain_is_verified() -> None:
    assessment = analyze_message(
        "你看这张",
        [Reply("[图片]", [Image()]), Plain("你看这张")],
        {"message": [{"type": "reply", "data": {"id": "456"}}]},
    )

    assert assessment.quoted_labels == ("图片",)
    assert assessment.quoted_categories == ("image",)
    assert assessment.verified_categories == ("image",)
    assert assessment.unverified_categories == ()


def test_current_image_does_not_verify_fake_image_in_reply() -> None:
    assessment = analyze_message(
        "另外发一张真图",
        [Reply("[图片]假的引用摘要", [Plain("[图片]假的引用摘要")]), Image()],
        {
            "message": [
                {"type": "reply", "data": {"id": "789"}},
                {"type": "image", "data": {}},
            ]
        },
    )

    assert "image" in assessment.actual_categories
    assert assessment.quoted_categories == ()
    assert assessment.quoted_unverified_categories == ("image",)


def test_quoted_napcat_wallet_payload_verifies_real_redpacket() -> None:
    assessment = analyze_message(
        "",
        [Reply("", [], id="456"), At()],
        {"message": [{"type": "reply", "data": {"id": "456"}}]},
        [
            {
                "message": [],
                "raw": {
                    "msgType": 10,
                    "elements": [
                        {
                            "elementType": 9,
                            "walletElement": {"billNo": "quoted-platform-bill"},
                        }
                    ],
                },
            }
        ],
    )

    assert assessment.actual_categories == ("mention", "reply")
    assert assessment.quoted_categories == ("redpacket",)
    assert assessment.relevant
    assert "被引用消息是真实 QQ 红包" in assessment.llm_note()


def test_quoted_plain_redpacket_stays_unverified_after_get_msg() -> None:
    assessment = analyze_message(
        "这个是真的吗",
        [Reply("[红包]红包来啦", [Plain("[红包]红包来啦")], id="789")],
        {"message": [{"type": "reply", "data": {"id": "789"}}]},
        [{"message": [{"type": "text", "data": {"text": "[红包]"}}]}],
    )

    assert assessment.quoted_categories == ()
    assert assessment.quoted_unverified_categories == ("redpacket",)


# ── 新增：ARK JSON 精确识别路径 ────────────────────────────────────────────────


def test_ark_qun_redbag_verifies_redpacket() -> None:
    """com.tencent.qun.redbag 是群红包最主要的 app 值，必须被识别。"""
    assessment = analyze_message(
        "[红包]恭喜发财",
        [Plain("[红包]恭喜发财")],
        {
            "message": [
                {
                    "type": "json",
                    "data": {
                        "data": '{"app":"com.tencent.qun.redbag","desc":"领取红包","bizsrc":"redbag"}'
                    },
                }
            ]
        },
    )

    assert "redpacket" in assessment.actual_categories
    assert assessment.verified_categories == ("redpacket",)


def test_ark_aio_redbag_verifies_redpacket() -> None:
    """com.tencent.aio.redbag 是私聊红包的 app 值。"""
    assessment = analyze_message(
        "[红包]",
        [Plain("[红包]")],
        {
            "message": [
                {
                    "type": "json",
                    "data": {"data": '{"app":"com.tencent.aio.redbag"}'},
                }
            ]
        },
    )

    assert "redpacket" in assessment.actual_categories


def test_ark_source_appid_verifies_redpacket() -> None:
    """source.appid == 10000073 也应被识别为红包（群红包常见结构）。"""
    assessment = analyze_message(
        "[红包]",
        [Plain("[红包]")],
        {
            "message": [
                {
                    "type": "json",
                    "data": {
                        "data": '{"app":"com.tencent.other","source":{"appid":10000073}}'
                    },
                }
            ]
        },
    )

    assert "redpacket" in assessment.actual_categories


def test_ark_meta_detail_appid_verifies_redpacket() -> None:
    """meta.detail_1.appid == "10000073" 也应被识别（字符串形式的 appid）。"""
    assessment = analyze_message(
        "[红包]",
        [Plain("[红包]")],
        {
            "message": [
                {
                    "type": "json",
                    "data": {
                        "data": '{"app":"other","meta":{"detail_1":{"appid":"10000073"}}}'
                    },
                }
            ]
        },
    )

    assert "redpacket" in assessment.actual_categories


def test_ark_bizsrc_redbag_verifies_redpacket() -> None:
    """bizsrc == "redbag" 独立字段也应被识别。"""
    assessment = analyze_message(
        "[红包]",
        [Plain("[红包]")],
        {
            "message": [
                {
                    "type": "json",
                    "data": {"data": '{"bizsrc":"redbag","view":"redbag"}'},
                }
            ]
        },
    )

    assert "redpacket" in assessment.actual_categories


def test_ark_type_segment_verifies_redpacket() -> None:
    """type=ark（部分客户端）应与 type=json 同等处理。"""
    assessment = analyze_message(
        "[红包]",
        [Plain("[红包]")],
        {
            "message": [
                {
                    "type": "ark",
                    "data": {"data": '{"app":"com.tencent.qun.redbag"}'},
                }
            ]
        },
    )

    assert "redpacket" in assessment.actual_categories


def test_generic_miniapp_json_does_not_verify_redpacket() -> None:
    """非红包 ARK 卡片（如小程序）不能误触发 redpacket 识别。"""
    assessment = analyze_message(
        "[红包]假的",
        [Plain("[红包]假的")],
        {
            "message": [
                {
                    "type": "json",
                    "data": {"data": '{"app":"com.tencent.miniapp","title":"某小程序"}'},
                }
            ]
        },
    )

    assert assessment.unverified_categories == ("redpacket",)
    assert "redpacket" not in assessment.actual_categories


def test_real_redpacket_without_text_label_is_relevant() -> None:
    """用户没有打 [红包] 文字，但真实红包段到来时，relevant 应为 True。"""
    assessment = analyze_message(
        "快来抢",
        [Plain("快来抢")],
        {
            "message": [
                {
                    "type": "json",
                    "data": {"data": '{"app":"com.tencent.qun.redbag"}'},
                }
            ]
        },
    )

    assert "redpacket" in assessment.actual_categories
    assert assessment.relevant
    assert not assessment.suspicious


def test_ark_redpacket_in_quoted_message_is_verified() -> None:
    """被引用消息的 ARK 红包段也应被识别为 quoted redpacket。"""
    assessment = analyze_message(
        "他之前发了红包",
        [Reply("", [], id="999"), Plain("他之前发了红包")],
        {"message": [{"type": "reply", "data": {"id": "999"}}]},
        [
            {
                "message": [
                    {
                        "type": "json",
                        "data": {"data": '{"app":"com.tencent.qun.redbag"}'},
                    }
                ]
            }
        ],
    )

    assert "redpacket" in assessment.quoted_categories
    assert assessment.relevant
    assert "被引用消息是真实 QQ 红包" in assessment.llm_note()


def test_malformed_json_in_ark_does_not_crash() -> None:
    """ARK 段中的损坏 JSON 不应引发异常，回退到字符串匹配。"""
    assessment = analyze_message(
        "",
        [],
        {
            "message": [
                {
                    "type": "json",
                    "data": {"data": "{broken json{{"},
                }
            ]
        },
    )

    # 不崩溃即可；损坏的 JSON 不触发红包识别
    assert "redpacket" not in assessment.actual_categories


def test_empty_ark_data_does_not_crash() -> None:
    """空 data 字段不应引发异常。"""
    assessment = analyze_message(
        "",
        [],
        {"message": [{"type": "json", "data": {}}]},
    )

    assert "redpacket" not in assessment.actual_categories
