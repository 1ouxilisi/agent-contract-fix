"""缺陷版：客服 Agent 的退款流程循环。

问题：工具返回体只有订单主体，没有终态标识，模型无法判定任务是否完成，
于是一遍遍重新查询，8 轮后超时退出。
"""

MAX_TURNS = 8

ORDER_DB = {
    'A1001': {'id': 'A1001', 'amount': 99.0, 'state': 'refunded'},
    'A1002': {'id': 'A1002', 'amount': 218.0, 'state': 'paid'},
}


def query_order(order_id):
    """返回订单信息。注意：没有 status 或 terminal 字段。"""
    if not order_id.startswith('A'):
        raise ValueError('invalid order id: %s' % order_id)
    order = ORDER_DB.get(order_id)
    if order is None:
        return {'error': 'not_found'}
    return {'order': dict(order)}


def run_agent(task):
    """极简 agent 循环：模型靠返回值判断是否结束。"""
    history = []
    for turn in range(1, MAX_TURNS + 1):
        try:
            result = query_order(task['order_id'])
        except ValueError as exc:
            return {'terminated': False, 'reason': 'raised: %s' % exc, 'turns': turn}
        history.append(result)

        # 模型的判断逻辑：看不到终态标识，就认为还要再查一次
        if 'status' not in result:
            continue

        if result['status'] in ('refunded', 'closed'):
            return {'terminated': True, 'reason': 'completed', 'turns': turn}

    return {'terminated': False, 'reason': 'max_turns_exceeded', 'turns': MAX_TURNS}
