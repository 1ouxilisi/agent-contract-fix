"""修复版：工具契约加上终态标识，循环按契约收敛。

改动只有三处：
1. 工具返回体新增 status（枚举）与 terminal（布尔）两个必填字段。
2. 循环遇到缺字段的返回不再重试，直接判定契约违例并终止。
3. 超时单独计数，超过重试上限就放弃，不再靠轮次上限兜底。
"""

MAX_TURNS = 8
MAX_TOOL_RETRIES = 2

ORDER_DB = {
    'A1001': {'id': 'A1001', 'amount': 99.0, 'state': 'refunded'},
    'A1002': {'id': 'A1002', 'amount': 218.0, 'state': 'paid'},
}

TERMINAL_STATUS = ('refunded', 'closed', 'rejected')


def query_order(order_id):
    """返回体带终态标识，模型据此判断是否结束。"""
    if not order_id or not order_id.startswith('A'):
        raise ValueError('invalid order id: %s' % order_id)
    order = ORDER_DB.get(order_id)
    if order is None:
        return {'status': 'not_found', 'terminal': True, 'order': None}
    return {'status': order['state'], 'terminal': order['state'] in TERMINAL_STATUS, 'order': dict(order)}


def run_agent(task):
    retries = 0
    for turn in range(1, MAX_TURNS + 1):
        try:
            result = query_order(task.get('order_id'))
        except ValueError as exc:
            return {'terminated': True, 'reason': 'invalid_argument', 'detail': str(exc), 'turns': turn}

        if result.get('error') == 'timeout':
            retries += 1
            if retries > MAX_TOOL_RETRIES:
                return {'terminated': True, 'reason': 'tool_timeout', 'turns': turn}
            continue

        if 'status' not in result or 'terminal' not in result:
            return {'terminated': True, 'reason': 'contract_violation', 'turns': turn}

        if result['terminal']:
            return {'terminated': True, 'reason': 'completed', 'status': result['status'], 'turns': turn}

    return {'terminated': True, 'reason': 'max_turns_exceeded', 'turns': MAX_TURNS}
