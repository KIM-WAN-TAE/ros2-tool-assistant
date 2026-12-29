import unittest
from llm_node.llm_node.commands import command_payload, parse_length_cm, _eulreul


class CommandTests(unittest.TestCase):
    def test_lengths(self):
        for text, expected in [("10 점 6 센티", 10.6), ("10~12cm", 11), ("1,200.5 CM", 1200.5), ("7", 7)]:
            self.assertEqual(parse_length_cm(text), expected)

    def test_not_lengths(self):
        for text in ["M3", "조명 3", "3mm", "2 5", "-5cm", "1,2", "10.3.6cm", None]:
            self.assertIsNone(parse_length_cm(text))

    def test_tool_alias(self):
        for name in ["니뻐", "니퍼", "needle-nose"]:
            self.assertEqual(command_payload(dict(mode="DELIVER", tool_final=name)),
                             dict(mode="DELIVER", tool="nipper", section=0))

    def test_reject_invalid_commands(self):
        for request in [dict(mode="DELIVER"), dict(mode="OTHER"), dict(mode="LIGHT_ON", section=7),
                        dict(mode="RETURN", tool_final="unknown")]:
            self.assertIsNone(command_payload(request))

    def test_lighting_and_speech(self):
        self.assertEqual(command_payload(dict(mode="LIGHT_ON"))["section"], 1)
        self.assertEqual(_eulreul("니퍼"), "를")
        self.assertEqual(_eulreul("펜"), "을")
