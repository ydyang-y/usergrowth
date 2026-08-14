"""第12题：根据SQL汇总结果完成双侧两样本比例Z检验。"""

from __future__ import annotations

import math


# 下面四个数字来自第12题SQL的分组汇总结果。
control_users = 1160
control_converted = 222
treatment_users = 1174
treatment_converted = 279


def calculate_ab_test() -> dict[str, float | bool]:
    """计算转化率、相对提升率、Z值、双侧P值和95%显著性。"""
    if control_users <= 0 or treatment_users <= 0:
        raise ValueError("实验组和对照组人数必须大于0")

    control_rate = control_converted / control_users
    treatment_rate = treatment_converted / treatment_users

    # 原假设认为两组真实转化率相同，因此先估计共同的合并转化率。
    pooled_rate = (control_converted + treatment_converted) / (
        control_users + treatment_users
    )

    # 标准误衡量“实验实际无效时，两组转化率差值的随机波动大小”。
    standard_error = math.sqrt(
        pooled_rate
        * (1 - pooled_rate)
        * (1 / control_users + 1 / treatment_users)
    )
    if standard_error == 0:
        raise ValueError("标准误为0，当前样本无法进行比例Z检验")

    z_score = (treatment_rate - control_rate) / standard_error

    # erfc(|Z| / sqrt(2)) 等价于 2 * (1 - Phi(|Z|))，即双侧P值。
    p_value = math.erfc(abs(z_score) / math.sqrt(2))
    relative_uplift = treatment_rate / control_rate - 1

    return {
        "control_rate": control_rate,
        "treatment_rate": treatment_rate,
        "relative_uplift": relative_uplift,
        "z_score": z_score,
        "p_value": p_value,
        "is_significant_95": p_value < 0.05,
    }


def main() -> None:
    """在控制台打印便于核对和写业务结论的实验结果。"""
    result = calculate_ab_test()

    print("=" * 48)
    print("新课程详情页 A/B 测试结果")
    print("=" * 48)
    print(f"对照组：{control_converted}/{control_users}，转化率 {result['control_rate']:.2%}")
    print(
        f"实验组：{treatment_converted}/{treatment_users}，"
        f"转化率 {result['treatment_rate']:.2%}"
    )
    print(f"相对对照组提升率：{result['relative_uplift']:.2%}")
    print(f"Z值：{result['z_score']:.4f}")
    print(f"双侧P值：{result['p_value']:.6f}")
    print(
        "95%统计显著："
        + ("是（P值 < 0.05）" if result["is_significant_95"] else "否（P值 >= 0.05）")
    )


if __name__ == "__main__":
    main()
