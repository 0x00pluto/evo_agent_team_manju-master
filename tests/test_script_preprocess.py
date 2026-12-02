"""脚本预处理：坏标题仍单独成段，单测不打外网。"""

from __future__ import annotations

import json
import sys
import unittest
from io import StringIO
from pathlib import Path
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from src.prompt_fill import read_template  # noqa: E402
from src.script_preprocess import load_prompt  # noqa: E402
from src.studio.compile_episode import parse_sections, prepare_script  # noqa: E402

BROKEN_CTA = """【0-20秒·钩子引入】
企业老板：入驻产业园以后，除了厂房，园区还能提供什么？

【47-57秒·格局升华】
企业老板：原来看园区，不能只看厂房好不好。

【57-70秒·收尾CTA]--
选址东湖高新区，欢迎到访光谷生物医药科创中心。
"""

WELL_FORMED = """【0-20秒·钩子】
企业老板：入驻产业园以后，除了厂房，园区还能提供什么？

【20-40秒·旁白】
东湖高新集团深耕园区运营三十多年。
"""

SCENE_SCRIPT = """《同一双手》截短样例

段落
0–16 秒
16–50 秒
50–88 秒

03 脚本正文
0–16 秒 ｜ 第一幕 · 好人
场 1 ｜ 小区 · 傍晚
人物：陈默、张阿姨
傍晚暖灰的光斜进老旧小区。一个穿着蓝马甲的年轻人码纸箱。
字幕：那天他二十四岁。

16–50 秒 ｜ 第二幕 · 空屋
场 3 ｜ 家里 · 玄关 / 楼下
人物：老周、女儿
楼下单元台阶上，女儿站在台阶上。
女儿：爸，你怎么坐楼下不上来？
老周：（撑着笑，拍裤子起身）在车里坐久了，腿麻。
字幕：妻子留下的拖鞋，三年没动过。
—— 从这一场起，观众从未见过她的真身。

50–88 秒 ｜ 第三幕 · 投喂
场 5 ｜ 家里 · 白天
人物：老周
老周坐在沙发上，看手机。"小满"发来一张照片。
老周眼神软下来，低头逐字打字："十一岁。"

292–300 秒 ｜ 第九幕 · 红榜与名单
场 22 ｜ 黑场 · 片尾字幕
人物：无
黑底，白字，无衬线，一个字一个字出现：
那个帮你搬货、拍亮楼道灯的蓝马甲，
就是屏幕后面的人。
停一秒。再一行：
他的名字，叫陈默。
片尾小字：遇到"无条件的好"，先打 96110。

04 表演与执行要点
第一幕 · 好人
温暖克制
陈默只露热心邻居的正面。
"""

def _standard_reply() -> str:
    return json.dumps(
        {
            "preamble": "",
            "sections": [
                {
                    "title": "0-20秒·钩子引入",
                    "lines": [
                        {
                            "speaker": "企业老板",
                            "text": "入驻产业园以后，除了厂房，园区还能提供什么？",
                        }
                    ],
                },
                {
                    "title": "47-57秒·格局升华",
                    "lines": [
                        {"speaker": "企业老板", "text": "原来看园区，不能只看厂房好不好。"}
                    ],
                },
                {
                    "title": "57-70秒·收尾CTA",
                    "lines": [
                        {
                            "speaker": "",
                            "text": "选址东湖高新区，欢迎到访光谷生物医药科创中心。",
                        }
                    ],
                },
            ],
        },
        ensure_ascii=False,
    )


class PreprocessTests(unittest.TestCase):
    def test_prompt_lives_in_its_own_template(self) -> None:
        text = read_template("script_normalize.md")
        self.assertIn("【57-70秒·收尾CTA]--", text)
        self.assertIn("分场剧本", text)
        self.assertIn("人物：", text)
        self.assertIn('"lines": []', text)
        self.assertEqual(load_prompt(), text.strip())

    def test_broken_cta_heading_stays_its_own_section(self) -> None:
        def chat(messages: list) -> str:
            self.assertEqual(messages[0]["content"], load_prompt())
            self.assertIn("【57-70秒·收尾CTA]--", messages[1]["content"])
            return _standard_reply()

        canonical = prepare_script(BROKEN_CTA, split_with="model", chat_fn=chat)[0]
        sections = parse_sections(canonical)
        self.assertEqual(
            [row["title"] for row in sections],
            ["0-20秒·钩子引入", "47-57秒·格局升华", "57-70秒·收尾CTA"],
        )
        self.assertEqual(sections[-1]["mode"], "voice")
        self.assertTrue(any("选址东湖高新区" in item["text"] for item in sections[-1]["items"]))
        self.assertFalse(any("选址东湖高新区" in item["text"] for item in sections[-2]["items"]))

    def test_program_path_skips_the_model(self) -> None:
        def chat(_messages: list) -> str:
            raise AssertionError("程序切段不应调用模型")

        canonical, sections = prepare_script(WELL_FORMED, chat_fn=chat)
        self.assertEqual([row["title"] for row in sections], ["0-20秒·钩子", "20-40秒·旁白"])
        self.assertIn("【0-20秒·钩子】", canonical)

    def test_program_path_drops_image_lines(self) -> None:
        script = WELL_FORMED + "\n![图片说明很长](https://feishu.cn/file/abc)\n"

        def chat(_messages: list) -> str:
            raise AssertionError("程序切段不应调用模型")

        canonical, sections = prepare_script(script, chat_fn=chat)
        self.assertEqual(len(sections), 2)
        self.assertNotIn("![", canonical)
        texts = [item["text"] for row in sections for item in row["items"]]
        self.assertFalse(any("https" in text for text in texts))

    def test_program_path_asks_to_switch_when_brackets_are_missing(self) -> None:
        with self.assertRaises(ValueError) as ctx:
            prepare_script("企业老板：这句没有标题。\n招商运营：另一句也没有。\n")
        self.assertIn("大模型", str(ctx.exception))

    def test_model_path_still_calls_the_model(self) -> None:
        calls = {"n": 0}

        def chat(_messages: list) -> str:
            calls["n"] += 1
            return json.dumps(
                {
                    "preamble": "",
                    "sections": [
                        {
                            "title": "0-20秒·钩子",
                            "lines": [
                                {
                                    "speaker": "企业老板",
                                    "text": "入驻产业园以后，除了厂房，园区还能提供什么？",
                                }
                            ],
                        },
                        {
                            "title": "20-40秒·旁白",
                            "lines": [
                                {"speaker": "", "text": "东湖高新集团深耕园区运营三十多年。"}
                            ],
                        },
                    ],
                },
                ensure_ascii=False,
            )

        sections = prepare_script(WELL_FORMED, split_with="model", chat_fn=chat)[1]
        self.assertEqual(calls["n"], 1)
        self.assertEqual([row["title"] for row in sections], ["0-20秒·钩子", "20-40秒·旁白"])

    def test_model_path_keeps_fail_and_inner_reason(self) -> None:
        def chat(_messages: list) -> str:
            return "这不是 JSON"

        with patch("src.script_preprocess.sys.stderr", StringIO()):
            with self.assertRaises(ValueError) as ctx:
                prepare_script(WELL_FORMED, split_with="model", chat_fn=chat)
        msg = str(ctx.exception)
        self.assertIn("没能把脚本整理成分段", msg)
        self.assertIn("模型没有返回 JSON", msg)

    def test_broken_json_keeps_parser_and_model_text(self) -> None:
        raw = '{"text": "他说"你好""}'

        def chat(_messages: list) -> str:
            return raw

        stderr = StringIO()
        with patch("src.script_preprocess.sys.stderr", stderr):
            with self.assertRaises(ValueError) as ctx:
                prepare_script(WELL_FORMED, split_with="model", chat_fn=chat)
        msg = str(ctx.exception)
        self.assertIn("没能把脚本整理成分段", msg)
        self.assertIn("返回的内容不是合法 JSON", msg)
        self.assertIn("Expecting", msg)
        self.assertIn("他说", msg)
        self.assertIn(raw, stderr.getvalue())

    def test_retries_when_first_json_is_broken(self) -> None:
        calls = {"n": 0}

        def chat(messages: list) -> str:
            calls["n"] += 1
            self.assertNotIn("上次输出", messages[1]["content"])
            self.assertIn("【0-20秒·钩子】", messages[1]["content"])
            if calls["n"] == 1:
                return '{"text": "他说"你好""}'
            return json.dumps(
                {
                    "preamble": "",
                    "sections": [
                        {
                            "title": "0-20秒·钩子",
                            "lines": [
                                {
                                    "speaker": "企业老板",
                                    "text": "入驻产业园以后，除了厂房，园区还能提供什么？",
                                }
                            ],
                        },
                        {
                            "title": "20-40秒·旁白",
                            "lines": [
                                {"speaker": "", "text": "东湖高新集团深耕园区运营三十多年。"}
                            ],
                        },
                    ],
                },
                ensure_ascii=False,
            )

        with patch("src.script_preprocess.sys.stderr", StringIO()):
            sections = prepare_script(WELL_FORMED, split_with="model", chat_fn=chat)[1]
        self.assertEqual(calls["n"], 2)
        self.assertEqual([row["title"] for row in sections], ["0-20秒·钩子", "20-40秒·旁白"])

    def test_scene_script_accepts_model_match_and_empty_act(self) -> None:
        """分场靠模型按提示词匹配；代码只保证空幕不被拒。"""

        def chat(messages: list) -> str:
            self.assertIn("分场剧本", messages[0]["content"])
            return json.dumps(
                {
                    "preamble": "《同一双手》截短样例",
                    "sections": [
                        {
                            "title": "0–16 秒 ｜ 第一幕 · 好人",
                            "lines": [{"speaker": "", "text": "那天他二十四岁。"}],
                        },
                        {
                            "title": "16–50 秒 ｜ 第二幕 · 空屋",
                            "lines": [
                                {"speaker": "女儿", "text": "爸，你怎么坐楼下不上来？"},
                                {"speaker": "老周", "text": "在车里坐久了，腿麻。"},
                                {"speaker": "", "text": "妻子留下的拖鞋，三年没动过。"},
                            ],
                        },
                        {"title": "50–88 秒 ｜ 第三幕 · 投喂", "lines": []},
                        {
                            "title": "292–300 秒 ｜ 第九幕 · 红榜与名单",
                            "lines": [
                                {
                                    "speaker": "",
                                    "text": "那个帮你搬货、拍亮楼道灯的蓝马甲，",
                                },
                                {"speaker": "", "text": "就是屏幕后面的人。"},
                                {"speaker": "", "text": "他的名字，叫陈默。"},
                                {
                                    "speaker": "",
                                    "text": '遇到"无条件的好"，先打 96110。',
                                },
                            ],
                        },
                    ],
                },
                ensure_ascii=False,
            )

        sections = prepare_script(SCENE_SCRIPT, split_with="model", chat_fn=chat)[1]
        self.assertEqual(
            [row["title"] for row in sections],
            [
                "0–16 秒 ｜ 第一幕 · 好人",
                "16–50 秒 ｜ 第二幕 · 空屋",
                "50–88 秒 ｜ 第三幕 · 投喂",
                "292–300 秒 ｜ 第九幕 · 红榜与名单",
            ],
        )
        self.assertEqual(
            [(item["speaker"], item["text"]) for item in sections[0]["items"]],
            [("", "那天他二十四岁。")],
        )
        self.assertEqual(
            [(item["speaker"], item["text"]) for item in sections[1]["items"]],
            [
                ("女儿", "爸，你怎么坐楼下不上来？"),
                ("老周", "在车里坐久了，腿麻。"),
                ("", "妻子留下的拖鞋，三年没动过。"),
            ],
        )
        self.assertEqual(sections[2]["items"], [])
        self.assertEqual(sections[2]["mode"], "voice")
        self.assertEqual(
            [item["text"] for item in sections[3]["items"]],
            [
                "那个帮你搬货、拍亮楼道灯的蓝马甲，",
                "就是屏幕后面的人。",
                "他的名字，叫陈默。",
                '遇到"无条件的好"，先打 96110。',
            ],
        )
