from dataclasses import dataclass
from typing import List


@dataclass(frozen=True)
class DQRule:
    rule_id: str
    name: str
    severity: str  # CRITICAL, MAJOR, MINOR
    description: str
    sql: str
    impact_col: str | None = None


DQ_RULES: List[DQRule] = [
    DQRule(
        rule_id="DQ-01",
        name="Duplicate SUCCESS Payments",
        severity="CRITICAL",
        description="동일 주문에 대해 SUCCESS 상태의 결제가 2건 이상 중복 승인된 건",
        impact_col="excess_amount",
        sql="""
            SELECT
                order_id,
                COUNT(*) AS success_payment_count,
                SUM(paid_amount) AS total_paid,
                MIN(paid_amount) AS expected_paid,
                (SUM(paid_amount) - MIN(paid_amount)) AS excess_amount
            FROM payments
            WHERE status = 'SUCCESS'
            GROUP BY order_id
            HAVING COUNT(*) > 1
            ORDER BY excess_amount DESC
        """,
    ),
    DQRule(
        rule_id="DQ-02",
        name="Order Total vs Item Sum Mismatch",
        severity="CRITICAL",
        description="orders.total_amount와 order_items(수량*단가) 합계 금액이 불일치하는 건",
        impact_col="diff_amount",
        sql="""
            WITH item_totals AS (
                SELECT
                    order_id,
                    SUM(quantity * unit_price) AS calculated_total
                FROM order_items
                GROUP BY order_id
                HAVING MIN(quantity) > 0
            )
            SELECT
                o.order_id,
                o.status,
                o.total_amount AS recorded_total,
                it.calculated_total,
                ABS(o.total_amount - it.calculated_total) AS diff_amount
            FROM orders o
            INNER JOIN item_totals it ON o.order_id = it.order_id
            WHERE o.total_amount != it.calculated_total
            ORDER BY diff_amount DESC
        """,
    ),
    DQRule(
        rule_id="DQ-03",
        name="Orphan Orders (Missing User)",
        severity="MAJOR",
        description="users 테이블에 존재하지 않는 user_id를 참조하는 고아 주문 레코드",
        impact_col="total_amount",
        sql="""
            SELECT
                o.order_id,
                o.user_id AS missing_user_id,
                o.status,
                o.total_amount,
                o.ordered_at
            FROM orders o
            LEFT JOIN users u ON o.user_id = u.user_id
            WHERE u.user_id IS NULL
            ORDER BY o.order_id ASC
        """,
    ),
    DQRule(
        rule_id="DQ-04",
        name="NULL or Blank User Email",
        severity="MINOR",
        description="users.email 컬럼이 NULL이거나 공백으로만 채워진 필수값 누락 건",
        impact_col=None,
        sql="""
            SELECT
                user_id,
                username,
                tier,
                email,
                created_at
            FROM users
            WHERE email IS NULL OR TRIM(email) = ''
            ORDER BY user_id ASC
        """,
    ),
    DQRule(
        rule_id="DQ-05",
        name="Invalid Order Item Quantity (<= 0)",
        severity="MAJOR",
        description="order_items.quantity가 0 이하(음수 포함)로 적재된 비정상 수량 건",
        impact_col=None,
        sql="""
            SELECT
                item_id,
                order_id,
                product_id,
                quantity,
                unit_price
            FROM order_items
            WHERE quantity <= 0
            ORDER BY item_id ASC
        """,
    ),
    DQRule(
        rule_id="DQ-06",
        name="Cancelled Order with SUCCESS Payment",
        severity="CRITICAL",
        description="주문 상태가 CANCELLED임에도 결제 상태가 SUCCESS로 남아 있는 건",
        impact_col="paid_amount",
        sql="""
            SELECT
                o.order_id,
                o.status AS order_status,
                p.payment_id,
                p.status AS payment_status,
                p.paid_amount,
                p.paid_at
            FROM orders o
            INNER JOIN payments p ON o.order_id = p.order_id
            WHERE o.status = 'CANCELLED'
              AND p.status = 'SUCCESS'
            ORDER BY p.paid_amount DESC
        """,
    ),
]
