"""生成“在线课程平台用户运营 SQL 实战题”的模拟原始数据。

Python 只负责生成原始数据和 MySQL INSERT 脚本；
项目中的业务分析题要求使用 MySQL 8.0 SQL 完成。

运行方式：
    python src/generate_practice_data.py
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
SEED_SQL_DIR = PROJECT_ROOT / "sql" / "seed"

RANDOM_SEED = 20260811
USER_COUNT = 12_000
EXPOSURE_START = pd.Timestamp("2026-01-01 00:00:00")
EXPOSURE_END = pd.Timestamp("2026-03-31 23:59:59")
OBSERVATION_END = pd.Timestamp("2026-05-31 23:59:59")


def random_time_after(
    rng: np.random.Generator,
    base_time: pd.Timestamp,
    min_minutes: int,
    max_minutes: int,
) -> pd.Timestamp:
    """在基准时间之后随机增加若干分钟。"""
    minutes = int(rng.integers(min_minutes, max_minutes + 1))
    return base_time + pd.Timedelta(minutes=minutes)


def build_channels() -> pd.DataFrame:
    """创建获客渠道表。"""
    return pd.DataFrame(
        [
            ["CH01", "搜索广告", "PAID", 36000.00],
            ["CH02", "短视频广告", "PAID", 42000.00],
            ["CH03", "内容社区", "PAID", 23000.00],
            ["CH04", "应用商店", "ORGANIC", 9000.00],
            ["CH05", "老用户邀请", "REFERRAL", 15000.00],
        ],
        columns=["channel_id", "channel_name", "channel_type", "total_spend"],
    )


def build_courses() -> pd.DataFrame:
    """创建课程维表。"""
    rows = [
        ["C001", "SQL数据分析基础", "数据分析", "BEGINNER", 129.00],
        ["C002", "MySQL窗口函数实战", "数据分析", "INTERMEDIATE", 199.00],
        ["C003", "Python数据清洗", "数据分析", "INTERMEDIATE", 179.00],
        ["C004", "用户增长指标体系", "运营", "BEGINNER", 149.00],
        ["C005", "A/B测试与实验分析", "运营", "INTERMEDIATE", 219.00],
        ["C006", "电商运营数据分析", "运营", "INTERMEDIATE", 189.00],
        ["C007", "Excel商业分析", "办公效率", "BEGINNER", 99.00],
        ["C008", "Power BI可视化", "数据分析", "INTERMEDIATE", 169.00],
        ["C009", "统计学入门", "数据分析", "BEGINNER", 139.00],
        ["C010", "Hadoop离线计算", "大数据", "INTERMEDIATE", 249.00],
        ["C011", "Hive数仓开发", "大数据", "INTERMEDIATE", 269.00],
        ["C012", "Spark核心原理", "大数据", "ADVANCED", 299.00],
        ["C013", "Java编程基础", "开发", "BEGINNER", 159.00],
        ["C014", "Scala函数式编程", "开发", "INTERMEDIATE", 209.00],
        ["C015", "产品运营方法论", "运营", "BEGINNER", 119.00],
    ]
    return pd.DataFrame(
        rows,
        columns=["course_id", "course_name", "category", "difficulty", "list_price"],
    )


def build_users(rng: np.random.Generator) -> pd.DataFrame:
    """生成曝光、点击、注册、激活漏斗用户。"""
    channel_ids = np.array(["CH01", "CH02", "CH03", "CH04", "CH05"])
    channel_weights = np.array([0.25, 0.30, 0.17, 0.13, 0.15])
    click_prob = {"CH01": 0.74, "CH02": 0.62, "CH03": 0.58, "CH04": 0.51, "CH05": 0.70}
    register_prob = {"CH01": 0.48, "CH02": 0.37, "CH03": 0.44, "CH04": 0.51, "CH05": 0.61}
    activate_prob = {"CH01": 0.67, "CH02": 0.58, "CH03": 0.63, "CH04": 0.69, "CH05": 0.75}
    cities = np.array(["成都", "重庆", "武汉", "西安", "长沙", "贵阳"])
    devices = np.array(["Android", "iOS", "Windows", "macOS"])

    exposure_range_seconds = int((EXPOSURE_END - EXPOSURE_START).total_seconds())
    rows: list[dict[str, Any]] = []

    for index in range(1, USER_COUNT + 1):
        channel_id = str(rng.choice(channel_ids, p=channel_weights))
        exposure_time = EXPOSURE_START + pd.Timedelta(
            seconds=int(rng.integers(0, exposure_range_seconds + 1))
        )

        click_time = pd.NaT
        register_time = pd.NaT
        activate_time = pd.NaT

        if rng.random() < click_prob[channel_id]:
            click_time = random_time_after(rng, exposure_time, 1, 2 * 24 * 60)
            if rng.random() < register_prob[channel_id]:
                register_time = random_time_after(rng, click_time, 3, 3 * 24 * 60)
                if rng.random() < activate_prob[channel_id]:
                    activate_time = random_time_after(rng, register_time, 5, 2 * 24 * 60)

        rows.append(
            {
                "user_id": f"U{index:07d}",
                "anonymous_id": f"A{index:07d}",
                "channel_id": channel_id,
                "exposure_time": exposure_time,
                "click_time": click_time,
                "register_time": register_time,
                "activate_time": activate_time,
                "city": str(rng.choice(cities)),
                "device_type": str(rng.choice(devices, p=[0.48, 0.29, 0.16, 0.07])),
            }
        )

    return pd.DataFrame(rows).sort_values("exposure_time").reset_index(drop=True)


def build_experiments(rng: np.random.Generator, users: pd.DataFrame) -> pd.DataFrame:
    """生成课程详情页A/B实验分组；转化结果需与订单表关联后计算。"""
    cutoff = OBSERVATION_END - pd.Timedelta(days=14)
    eligible = users[
        users["activate_time"].notna() & (users["activate_time"] <= cutoff)
    ].copy()
    sample_size = min(3_000, len(eligible))
    sampled = eligible.sample(sample_size, random_state=RANDOM_SEED)

    rows: list[dict[str, Any]] = []
    for user in sampled.itertuples(index=False):
        exposure_time = random_time_after(
            rng,
            pd.Timestamp(user.activate_time),
            30,
            10 * 24 * 60,
        )
        group_name = "treatment" if rng.random() < 0.5 else "control"
        rows.append(
            {
                "experiment_name": "new_course_detail_page",
                "user_id": user.user_id,
                "group_name": group_name,
                "exposure_time": exposure_time,
            }
        )
    return pd.DataFrame(rows)


def choose_course(rng: np.random.Generator, courses: pd.DataFrame) -> pd.Series:
    """按设定热度随机选择一门课程。"""
    weights = np.array([0.12, 0.11, 0.10, 0.09, 0.07, 0.07, 0.08, 0.08, 0.07, 0.05, 0.05, 0.03, 0.04, 0.02, 0.02])
    return courses.iloc[int(rng.choice(len(courses), p=weights))]


def build_orders(
    rng: np.random.Generator,
    users: pd.DataFrame,
    courses: pd.DataFrame,
    experiments: pd.DataFrame,
) -> pd.DataFrame:
    """生成普通订单与实验曝光后订单。"""
    rows: list[dict[str, Any]] = []
    order_number = 1

    activated = users[users["activate_time"].notna()]
    channel_pay_prob = {"CH01": 0.27, "CH02": 0.17, "CH03": 0.22, "CH04": 0.25, "CH05": 0.32}

    def append_order(user_id: str, course: pd.Series, order_time: pd.Timestamp, force_paid: bool = False) -> None:
        nonlocal order_number
        discount = float(rng.choice([0, 0, 0, 10, 20, 30, 50]))
        amount = max(float(course["list_price"]) - discount, 19.0)
        if force_paid:
            status = "PAID"
        else:
            status = str(rng.choice(["PAID", "REFUNDED", "CANCELLED"], p=[0.82, 0.10, 0.08]))
        rows.append(
            {
                "order_id": f"O{order_number:09d}",
                "user_id": user_id,
                "course_id": course["course_id"],
                "order_time": order_time,
                "amount": round(amount, 2),
                "discount_amount": round(discount, 2),
                "order_status": status,
                "payment_method": str(rng.choice(["WECHAT", "ALIPAY", "BANK_CARD"], p=[0.52, 0.38, 0.10])),
            }
        )
        order_number += 1

    for user in activated.itertuples(index=False):
        if rng.random() >= channel_pay_prob[user.channel_id]:
            continue
        order_count = 1 + int(rng.random() < 0.30) + int(rng.random() < 0.10)
        base_time = pd.Timestamp(user.activate_time)
        for purchase_index in range(order_count):
            min_days = 1 if purchase_index == 0 else 10
            max_days = 30 if purchase_index == 0 else 50
            candidate = base_time + pd.Timedelta(
                days=int(rng.integers(min_days, max_days + 1)),
                minutes=int(rng.integers(0, 24 * 60)),
            )
            if candidate > OBSERVATION_END:
                break
            course = choose_course(rng, courses)
            append_order(user.user_id, course, candidate)
            base_time = candidate

    # 为实验用户模拟曝光后7日内的增量转化：实验组概率更高。
    for assignment in experiments.itertuples(index=False):
        probability = 0.205 if assignment.group_name == "treatment" else 0.155
        if rng.random() < probability:
            order_time = random_time_after(
                rng,
                pd.Timestamp(assignment.exposure_time),
                10,
                7 * 24 * 60,
            )
            if order_time <= OBSERVATION_END:
                append_order(assignment.user_id, choose_course(rng, courses), order_time, force_paid=True)

    return pd.DataFrame(rows).sort_values("order_time").reset_index(drop=True)


def build_events(
    rng: np.random.Generator,
    users: pd.DataFrame,
    courses: pd.DataFrame,
    orders: pd.DataFrame,
) -> pd.DataFrame:
    """生成注册、激活、访问、课程行为及购买事件。"""
    rows: list[dict[str, Any]] = []
    course_event_names = np.array(["course_view", "trial_start", "lesson_complete"])

    for user in users[users["register_time"].notna()].itertuples(index=False):
        rows.append(
            {
                "user_id": user.user_id,
                "course_id": None,
                "event_name": "register",
                "event_time": pd.Timestamp(user.register_time),
            }
        )
        if pd.notna(user.activate_time):
            rows.append(
                {
                    "user_id": user.user_id,
                    "course_id": None,
                    "event_name": "activate",
                    "event_time": pd.Timestamp(user.activate_time),
                }
            )
            days_available = max((OBSERVATION_END.normalize() - pd.Timestamp(user.activate_time).normalize()).days, 1)
            event_count = int(rng.poisson(7)) + 2
            for _ in range(event_count):
                day_offset = int(rng.integers(0, days_available + 1))
                event_time = pd.Timestamp(user.activate_time).normalize() + pd.Timedelta(
                    days=day_offset,
                    minutes=int(rng.integers(0, 24 * 60)),
                )
                if event_time < pd.Timestamp(user.activate_time):
                    event_time = pd.Timestamp(user.activate_time)
                if event_time > OBSERVATION_END:
                    continue
                if rng.random() < 0.28:
                    rows.append(
                        {
                            "user_id": user.user_id,
                            "course_id": None,
                            "event_name": str(rng.choice(["app_open", "search"])),
                            "event_time": event_time,
                        }
                    )
                else:
                    course = choose_course(rng, courses)
                    rows.append(
                        {
                            "user_id": user.user_id,
                            "course_id": course["course_id"],
                            "event_name": str(rng.choice(course_event_names, p=[0.58, 0.24, 0.18])),
                            "event_time": event_time,
                        }
                    )

    for order in orders[orders["order_status"] == "PAID"].itertuples(index=False):
        rows.append(
            {
                "user_id": order.user_id,
                "course_id": order.course_id,
                "event_name": "purchase",
                "event_time": pd.Timestamp(order.order_time),
            }
        )

    events = pd.DataFrame(rows).sort_values("event_time").reset_index(drop=True)
    events.insert(0, "event_id", [f"E{i:09d}" for i in range(1, len(events) + 1)])
    return events


def sql_literal(value: Any) -> str:
    """把Python/Pandas值转换为安全的SQL字面量。"""
    if value is None or pd.isna(value):
        return "NULL"
    if isinstance(value, (pd.Timestamp, np.datetime64)):
        return "'" + pd.Timestamp(value).strftime("%Y-%m-%d %H:%M:%S") + "'"
    if isinstance(value, (int, np.integer)):
        return str(int(value))
    if isinstance(value, (float, np.floating)):
        return f"{float(value):.2f}"
    escaped = str(value).replace("\\", "\\\\").replace("'", "''")
    return f"'{escaped}'"


def write_insert_statements(
    handle: Any,
    table_name: str,
    frame: pd.DataFrame,
    batch_size: int = 500,
) -> None:
    """按批次写入INSERT语句，避免单条SQL过大。"""
    columns = ", ".join(f"`{column}`" for column in frame.columns)
    for start in range(0, len(frame), batch_size):
        batch = frame.iloc[start : start + batch_size]
        values = []
        for row in batch.itertuples(index=False, name=None):
            values.append("(" + ", ".join(sql_literal(value) for value in row) + ")")
        handle.write(f"INSERT INTO `{table_name}` ({columns}) VALUES\n")
        handle.write(",\n".join(values))
        handle.write(";\n\n")


def write_seed_file(
    file_name: str,
    table_batches: list[tuple[str, pd.DataFrame]],
) -> Path:
    """为一组数据生成独立事务脚本，便于DataGrip分文件运行。"""
    path = SEED_SQL_DIR / file_name
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write("-- 自动生成的模拟数据，仅用于个人SQL练习。\n")
        handle.write("USE `course_growth_lab`;\n")
        handle.write("SET NAMES utf8mb4;\n")
        handle.write("START TRANSACTION;\n\n")
        for table_name, frame in table_batches:
            write_insert_statements(handle, table_name, frame)
        handle.write("COMMIT;\n")
    return path


def write_seed_sql(tables: dict[str, pd.DataFrame]) -> list[Path]:
    """生成多个小于DataGrip限制的数据装载SQL。"""
    SEED_SQL_DIR.mkdir(parents=True, exist_ok=True)

    reset_path = SEED_SQL_DIR / "02_00_reset_tables.sql"
    with reset_path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write("-- 重新导入前清空练习表。该脚本会删除表内全部旧数据。\n")
        handle.write("USE `course_growth_lab`;\n")
        handle.write("SET NAMES utf8mb4;\n")
        handle.write("SET FOREIGN_KEY_CHECKS = 0;\n")
        for table_name in ["experiment_assignments", "user_events", "orders", "users", "courses", "channels"]:
            handle.write(f"TRUNCATE TABLE `{table_name}`;\n")
        handle.write("SET FOREIGN_KEY_CHECKS = 1;\n")

    paths = [reset_path]
    paths.append(
        write_seed_file(
            "02_01_seed_dimensions.sql",
            [("channels", tables["channels"]), ("courses", tables["courses"])],
        )
    )
    paths.append(write_seed_file("02_02_seed_users.sql", [("users", tables["users"])]))
    paths.append(write_seed_file("02_03_seed_orders.sql", [("orders", tables["orders"])]))

    events = tables["user_events"]
    event_chunk_size = 14_000
    for part_number, start in enumerate(range(0, len(events), event_chunk_size), start=1):
        chunk = events.iloc[start : start + event_chunk_size]
        paths.append(
            write_seed_file(
                f"02_04_seed_user_events_part{part_number:02d}.sql",
                [("user_events", chunk)],
            )
        )

    paths.append(
        write_seed_file(
            "02_05_seed_experiments.sql",
            [("experiment_assignments", tables["experiment_assignments"])],
        )
    )
    return paths


def validate_tables(tables: dict[str, pd.DataFrame]) -> None:
    """在输出前校验主键、关联关系和业务时间。"""
    channels = tables["channels"]
    courses = tables["courses"]
    users = tables["users"]
    orders = tables["orders"]
    events = tables["user_events"]
    experiments = tables["experiment_assignments"]

    assert channels["channel_id"].is_unique
    assert courses["course_id"].is_unique
    assert users["user_id"].is_unique and users["anonymous_id"].is_unique
    assert orders["order_id"].is_unique
    assert events["event_id"].is_unique
    assert not experiments.duplicated(["experiment_name", "user_id"]).any()
    assert users["channel_id"].isin(channels["channel_id"]).all()
    assert orders["user_id"].isin(users["user_id"]).all()
    assert orders["course_id"].isin(courses["course_id"]).all()
    assert events["user_id"].isin(users["user_id"]).all()
    assert events.loc[events["course_id"].notna(), "course_id"].isin(courses["course_id"]).all()
    assert experiments["user_id"].isin(users["user_id"]).all()

    clicked = users[users["click_time"].notna()]
    registered = users[users["register_time"].notna()]
    activated = users[users["activate_time"].notna()]
    assert (clicked["click_time"] >= clicked["exposure_time"]).all()
    assert (registered["register_time"] >= registered["click_time"]).all()
    assert (activated["activate_time"] >= activated["register_time"]).all()
    assert len(users) >= len(clicked) >= len(registered) >= len(activated)


def main() -> None:
    """生成CSV、校验并输出DataGrip可执行的种子SQL。"""
    rng = np.random.default_rng(RANDOM_SEED)
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    channels = build_channels()
    courses = build_courses()
    users = build_users(rng)
    experiments = build_experiments(rng, users)
    orders = build_orders(rng, users, courses, experiments)
    events = build_events(rng, users, courses, orders)

    tables = {
        "channels": channels,
        "courses": courses,
        "users": users,
        "orders": orders,
        "user_events": events,
        "experiment_assignments": experiments,
    }
    validate_tables(tables)

    for table_name, frame in tables.items():
        path = RAW_DIR / f"{table_name}.csv"
        frame.to_csv(path, index=False, encoding="utf-8-sig")
        print(f"{table_name}: {len(frame):,} 行 -> {path}")

    seed_paths = write_seed_sql(tables)
    for seed_path in seed_paths:
        print(f"MySQL种子脚本 -> {seed_path}")


if __name__ == "__main__":
    main()
