"""四类回归用例：正常完成、工具超时、返回缺字段、参数非法。

前半部分验证修复版按契约收敛；后半部分复现缺陷版的行为，证明根因。
运行：python3 test_regression.py
"""

import unittest
from unittest import mock

import loop_after
import loop_before


class TestFixedLoop(unittest.TestCase):
    def test_normal_completion(self):
        out = loop_after.run_agent({'order_id': 'A1001'})
        self.assertTrue(out['terminated'])
        self.assertEqual(out['reason'], 'completed')
        self.assertEqual(out['status'], 'refunded')
        self.assertLessEqual(out['turns'], 2)

    def test_tool_timeout_gives_up(self):
        def fake(_):
            return {'error': 'timeout'}

        with mock.patch.object(loop_after, 'query_order', fake):
            out = loop_after.run_agent({'order_id': 'A1001'})
        self.assertTrue(out['terminated'])
        self.assertEqual(out['reason'], 'tool_timeout')
        self.assertLessEqual(out['turns'], loop_after.MAX_TOOL_RETRIES + 1)

    def test_missing_status_is_contract_violation(self):
        def fake(_):
            return {'order': {'id': 'A1001', 'amount': 99.0}}

        with mock.patch.object(loop_after, 'query_order', fake):
            out = loop_after.run_agent({'order_id': 'A1001'})
        self.assertTrue(out['terminated'])
        self.assertEqual(out['reason'], 'contract_violation')
        self.assertLessEqual(out['turns'], 1)

    def test_invalid_argument_stops_immediately(self):
        out = loop_after.run_agent({'order_id': 'bad-id'})
        self.assertTrue(out['terminated'])
        self.assertEqual(out['reason'], 'invalid_argument')
        self.assertEqual(out['turns'], 1)


class TestDefectReproduction(unittest.TestCase):
    """缺陷版：同样四类场景下的表现，用于证明根因在契约不在模型。"""

    def test_normal_completion_exhausts_turns(self):
        out = loop_before.run_agent({'order_id': 'A1001'})
        self.assertFalse(out['terminated'])
        self.assertEqual(out['reason'], 'max_turns_exceeded')
        self.assertEqual(out['turns'], loop_before.MAX_TURNS)

    def test_missing_status_never_converges(self):
        def fake(_):
            return {'order': {'id': 'A1001', 'amount': 99.0}}

        with mock.patch.object(loop_before, 'query_order', fake):
            out = loop_before.run_agent({'order_id': 'A1001'})
        self.assertFalse(out['terminated'])
        self.assertEqual(out['reason'], 'max_turns_exceeded')

    def test_timeout_silently_burns_turns(self):
        def fake(_):
            return {'error': 'timeout'}

        with mock.patch.object(loop_before, 'query_order', fake):
            out = loop_before.run_agent({'order_id': 'A1001'})
        self.assertFalse(out['terminated'])
        self.assertEqual(out['reason'], 'max_turns_exceeded')

    def test_invalid_argument_does_not_terminate_cleanly(self):
        out = loop_before.run_agent({'order_id': 'bad-id'})
        self.assertFalse(out['terminated'])
        self.assertIn('raised', out['reason'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
