"""在线课程平台用户运营分析 Streamlit 看板。

公开部署环境无法访问本机 MySQL，因此页面读取与 MySQL 同源的原始 CSV，
并严格按照练习题 SQL 的业务口径计算指标。
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots


ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data" / "raw"
CUTOFF_DATE = pd.Timestamp("2026-05-31")
COLORS = ["#2563EB", "#14B8A6", "#F59E0B", "#8B5CF6", "#EF4444"]


st.set_page_config(
    page_title="在线课程平台｜用户运营分析",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


st.markdown(
    """
    <style>
    .stApp { background: #f6f8fc; }
    [data-testid="stSidebar"] { background: #ffffff; border-right: 1px solid #e8edf5; }
    .block-container { padding-top: 1.4rem; padding-bottom: 3rem; max-width: 1480px; }
    .hero {
        padding: 1.55rem 1.8rem;
        border-radius: 18px;
        color: white;
        background: linear-gradient(120deg, #153b7d 0%, #2563eb 55%, #0f9f92 100%);
        box-shadow: 0 14px 34px rgba(37, 99, 235, .18);
        margin-bottom: 1rem;
    }
    .hero h1 { margin: 0; font-size: 2rem; letter-spacing: .02em; }
    .hero p { margin: .55rem 0 0; opacity: .9; font-size: 1rem; }
    [data-testid="stMetric"] {
        background: #ffffff;
        border: 1px solid #e8edf5;
        border-radius: 14px;
        padding: .85rem 1rem;
        box-shadow: 0 5px 18px rgba(15, 23, 42, .04);
    }
    [data-testid="stMetricLabel"] { color: #64748b; }
    [data-testid="stMetricValue"] { color: #0f172a; }
    div[data-testid="stDataFrame"] { border: 1px solid #e8edf5; border-radius: 12px; }
    .section-note {
        color: #64748b; background: #eef4ff; border-left: 4px solid #2563eb;
        padding: .7rem .9rem; border-radius: 8px; margin: .3rem 0 1rem;
    }
    .footer { color: #94a3b8; text-align: center; font-size: .85rem; margin-top: 2rem; }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def load_data() -> dict[str, pd.DataFrame]:
    """读取六张业务表，并统一解析日期字段。"""
    users = pd.read_csv(
        DATA_DIR / "users.csv",
        parse_dates=["exposure_time", "click_time", "register_time", "activate_time"],
    )
    orders = pd.read_csv(DATA_DIR / "orders.csv", parse_dates=["order_time"])
    events = pd.read_csv(DATA_DIR / "user_events.csv", parse_dates=["event_time"])
    experiments = pd.read_csv(
        DATA_DIR / "experiment_assignments.csv", parse_dates=["exposure_time"]
    )
    channels = pd.read_csv(DATA_DIR / "channels.csv")
    courses = pd.read_csv(DATA_DIR / "courses.csv")
    return {
        "users": users,
        "orders": orders,
        "events": events,
        "experiments": experiments,
        "channels": channels,
        "courses": courses,
    }


def divide(numerator: float, denominator: float) -> float:
    """安全除法：分母为0时返回空值。"""
    return numerator / denominator if denominator else np.nan


def build_channel_summary(
    users: pd.DataFrame, paid_orders: pd.DataFrame, channels: pd.DataFrame
) -> pd.DataFrame:
    """构建渠道漏斗、获客成本和投入产出汇总。"""
    user_channel = users.merge(channels, on="channel_id", how="left")
    funnel = (
        user_channel.groupby(
            ["channel_id", "channel_name", "channel_type", "total_spend"],
            as_index=False,
        )
        .agg(
            exposure_users=("exposure_time", "count"),
            click_users=("click_time", "count"),
            register_users=("register_time", "count"),
            activate_users=("activate_time", "count"),
        )
    )

    paid_detail = paid_orders.merge(
        users[["user_id", "channel_id"]], on="user_id", how="left"
    )
    paid = (
        paid_detail.groupby("channel_id", as_index=False)
        .agg(
            paid_users=("user_id", "nunique"),
            paid_orders=("order_id", "count"),
            revenue=("amount", "sum"),
        )
    )
    result = funnel.merge(paid, on="channel_id", how="left")
    result[["paid_users", "paid_orders", "revenue"]] = result[
        ["paid_users", "paid_orders", "revenue"]
    ].fillna(0)

    result["click_rate"] = result["click_users"] / result["exposure_users"]
    result["register_rate"] = result["register_users"] / result["click_users"]
    result["activate_rate"] = result["activate_users"] / result["register_users"]
    result["paid_rate"] = result["paid_users"] / result["activate_users"]
    result["register_cac"] = result["total_spend"] / result["register_users"]
    result["paid_cac"] = result["total_spend"] / result["paid_users"]
    result["arppu"] = result["revenue"] / result["paid_users"]
    result["roas"] = result["revenue"] / result["total_spend"]
    return result.sort_values("roas", ascending=False).reset_index(drop=True)


def build_daily_metrics(
    users: pd.DataFrame, events: pd.DataFrame, paid_orders: pd.DataFrame
) -> pd.DataFrame:
    """基于完整自然日骨架计算每日指标、环比、累计和7日均值。"""
    start_date = users["exposure_time"].min().normalize()
    dates = pd.DataFrame({"stat_date": pd.date_range(start_date, CUTOFF_DATE, freq="D")})

    registered = users.dropna(subset=["register_time"]).copy()
    registered["stat_date"] = registered["register_time"].dt.normalize()
    daily_register = registered.groupby("stat_date")["user_id"].nunique()

    active = events.loc[events["event_name"].ne("register")].copy()
    active["stat_date"] = active["event_time"].dt.normalize()
    daily_active = active.groupby("stat_date")["user_id"].nunique()

    payment = paid_orders.copy()
    payment["stat_date"] = payment["order_time"].dt.normalize()
    daily_payment = payment.groupby("stat_date").agg(
        paid_users=("user_id", "nunique"),
        paid_orders=("order_id", "count"),
        revenue=("amount", "sum"),
    )

    daily = dates.set_index("stat_date")
    daily["new_users"] = daily_register
    daily["dau"] = daily_active
    daily = daily.join(daily_payment, how="left").fillna(0).reset_index()
    count_columns = ["new_users", "dau", "paid_users", "paid_orders"]
    daily[count_columns] = daily[count_columns].astype(int)

    daily["previous_revenue"] = daily["revenue"].shift(1)
    daily["revenue_change"] = daily["revenue"] - daily["previous_revenue"]
    daily["revenue_growth"] = np.where(
        daily["previous_revenue"].gt(0),
        daily["revenue_change"] / daily["previous_revenue"],
        np.nan,
    )
    daily["cumulative_users"] = daily["new_users"].cumsum()
    daily["cumulative_revenue"] = daily["revenue"].cumsum()
    daily["dau_ma7"] = daily["dau"].rolling(7, min_periods=1).mean()
    daily["revenue_ma7"] = daily["revenue"].rolling(7, min_periods=1).mean()
    return daily


def build_user_value(
    paid_orders: pd.DataFrame, users: pd.DataFrame, channels: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, float]]:
    """构建付费用户明细、NTILE四分层及复购指标。"""
    ordered = paid_orders.sort_values(["user_id", "order_time", "order_id"]).copy()
    ordered["order_rank"] = ordered.groupby("user_id").cumcount() + 1
    ordered["previous_order_time"] = ordered.groupby("user_id")["order_time"].shift(1)
    ordered["purchase_gap_days"] = (
        ordered["order_time"].dt.normalize()
        - ordered["previous_order_time"].dt.normalize()
    ).dt.days

    user_value = (
        ordered.groupby("user_id", as_index=False)
        .agg(
            total_paid=("amount", "sum"),
            paid_order_count=("order_id", "count"),
            last_purchase_time=("order_time", "max"),
        )
        .merge(users[["user_id", "channel_id", "city"]], on="user_id", how="left")
        .merge(channels[["channel_id", "channel_name"]], on="channel_id", how="left")
        .sort_values(["total_paid", "user_id"], ascending=[False, True])
        .reset_index(drop=True)
    )

    # 模拟 MySQL NTILE(4)：余数优先分配给排名靠前的分组。
    user_count = len(user_value)
    base_size, remainder = divmod(user_count, 4)
    bucket_sizes = [base_size + (1 if i < remainder else 0) for i in range(4)]
    user_value["value_bucket"] = np.concatenate(
        [np.repeat(i + 1, size) for i, size in enumerate(bucket_sizes)]
    )
    labels = {
        1: "Q1 高价值",
        2: "Q2 中高价值",
        3: "Q3 中等价值",
        4: "Q4 低价值",
    }
    user_value["value_level"] = user_value["value_bucket"].map(labels)

    tier_summary = (
        user_value.groupby(["value_bucket", "value_level"], as_index=False)
        .agg(
            users=("user_id", "nunique"),
            average_paid=("total_paid", "mean"),
            revenue=("total_paid", "sum"),
        )
        .sort_values("value_bucket")
    )
    tier_summary["revenue_share"] = tier_summary["revenue"] / tier_summary[
        "revenue"
    ].sum()

    first_users = user_value["user_id"].nunique()
    repeat_users = user_value.loc[user_value["paid_order_count"].ge(2), "user_id"].nunique()
    second_orders = ordered.loc[ordered["order_rank"].eq(2)]
    repeat_metrics = {
        "first_users": first_users,
        "repeat_users": repeat_users,
        "repeat_rate": divide(repeat_users, first_users),
        "average_second_gap": second_orders["purchase_gap_days"].mean(),
    }
    return user_value, tier_summary, repeat_metrics


def build_retention(users: pd.DataFrame, events: pd.DataFrame) -> pd.DataFrame:
    """按注册周计算D1/D7/D30留存，并对观察窗口不足的指标返回空值。"""
    registered = users.dropna(subset=["register_time"])[
        ["user_id", "register_time"]
    ].copy()
    registered["register_date"] = registered["register_time"].dt.normalize()
    registered["cohort_week"] = registered["register_date"] - pd.to_timedelta(
        registered["register_date"].dt.weekday, unit="D"
    )

    active = events.loc[events["event_name"].ne("register"), ["user_id", "event_time"]].copy()
    active["active_date"] = active["event_time"].dt.normalize()
    active = active[["user_id", "active_date"]].drop_duplicates()
    activity = registered.merge(active, on="user_id", how="left")
    activity["day_number"] = (activity["active_date"] - activity["register_date"]).dt.days

    cohort = (
        registered.groupby("cohort_week", as_index=False)
        .agg(
            new_users=("user_id", "nunique"),
            last_register_date=("register_date", "max"),
        )
        .sort_values("cohort_week")
    )
    for day in (1, 7, 30):
        retained = (
            activity.loc[activity["day_number"].eq(day)]
            .groupby("cohort_week")["user_id"]
            .nunique()
        )
        cohort[f"d{day}_users"] = cohort["cohort_week"].map(retained).fillna(0).astype(int)
        observable = cohort["last_register_date"] + pd.Timedelta(days=day) <= CUTOFF_DATE
        cohort[f"d{day}_rate"] = np.where(
            observable,
            cohort[f"d{day}_users"] / cohort["new_users"],
            np.nan,
        )
    return cohort


def calculate_ab_test(
    experiments: pd.DataFrame, paid_orders: pd.DataFrame
) -> tuple[pd.DataFrame, dict[str, float | bool]]:
    """按曝光后7×24小时窗口计算实验转化，并执行双侧比例Z检验。"""
    assignments = experiments.loc[
        experiments["experiment_name"].eq("new_course_detail_page")
    ].copy()
    pairs = assignments.merge(
        paid_orders[["user_id", "order_time"]], on="user_id", how="left"
    )
    valid = pairs["order_time"].ge(pairs["exposure_time"]) & pairs["order_time"].lt(
        pairs["exposure_time"] + pd.Timedelta(days=7)
    )
    converted_users = set(pairs.loc[valid, "user_id"])
    assignments["converted"] = assignments["user_id"].isin(converted_users).astype(int)
    summary = (
        assignments.groupby("group_name", as_index=False)
        .agg(users=("user_id", "nunique"), converted_users=("converted", "sum"))
    )
    summary["conversion_rate"] = summary["converted_users"] / summary["users"]
    summary["ci95"] = 1.96 * np.sqrt(
        summary["conversion_rate"]
        * (1 - summary["conversion_rate"])
        / summary["users"]
    )

    indexed = summary.set_index("group_name")
    if not {"control", "treatment"}.issubset(indexed.index):
        return summary, {}
    control = indexed.loc["control"]
    treatment = indexed.loc["treatment"]
    pooled_rate = (control["converted_users"] + treatment["converted_users"]) / (
        control["users"] + treatment["users"]
    )
    standard_error = math.sqrt(
        pooled_rate
        * (1 - pooled_rate)
        * (1 / control["users"] + 1 / treatment["users"])
    )
    z_score = (
        treatment["conversion_rate"] - control["conversion_rate"]
    ) / standard_error
    p_value = math.erfc(abs(z_score) / math.sqrt(2))
    result = {
        "control_rate": float(control["conversion_rate"]),
        "treatment_rate": float(treatment["conversion_rate"]),
        "absolute_lift": float(
            treatment["conversion_rate"] - control["conversion_rate"]
        ),
        "relative_uplift": float(
            treatment["conversion_rate"] / control["conversion_rate"] - 1
        ),
        "z_score": float(z_score),
        "p_value": float(p_value),
        "significant": bool(p_value < 0.05),
    }
    return summary, result


def style_figure(fig: go.Figure, height: int = 420) -> go.Figure:
    """统一图表样式。"""
    fig.update_layout(
        height=height,
        margin=dict(l=20, r=20, t=55, b=20),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Microsoft YaHei, Arial", color="#334155"),
        hoverlabel=dict(bgcolor="white"),
        legend_title_text="",
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="#e9eef6")
    return fig


data = load_data()
users_all = data["users"]
orders_all = data["orders"]
events_all = data["events"]
experiments_all = data["experiments"]
channels_all = data["channels"]
courses_all = data["courses"]


with st.sidebar:
    st.markdown("### 分析筛选")
    channel_options = channels_all["channel_name"].tolist()
    selected_channel_names = st.multiselect(
        "获客渠道",
        options=channel_options,
        default=channel_options,
        help="渠道筛选会同步影响全站指标与实验样本。",
    )
    if not selected_channel_names:
        st.warning("请至少选择一个渠道")
        st.stop()
    selected_channel_ids = channels_all.loc[
        channels_all["channel_name"].isin(selected_channel_names), "channel_id"
    ]
    trend_range = st.date_input(
        "趋势日期范围",
        value=(users_all["exposure_time"].min().date(), CUTOFF_DATE.date()),
        min_value=users_all["exposure_time"].min().date(),
        max_value=CUTOFF_DATE.date(),
    )
    st.divider()
    st.caption("分析截止日期")
    st.markdown("**2026-05-31**")
    st.caption("数据规模")
    st.markdown(
        f"**{len(users_all):,}** 用户 · **{len(events_all):,}** 事件 · "
        f"**{len(orders_all):,}** 订单"
    )


users = users_all.loc[users_all["channel_id"].isin(selected_channel_ids)].copy()
selected_user_ids = set(users["user_id"])
orders = orders_all.loc[orders_all["user_id"].isin(selected_user_ids)].copy()
paid_orders = orders.loc[orders["order_status"].eq("PAID")].copy()
events = events_all.loc[events_all["user_id"].isin(selected_user_ids)].copy()
experiments = experiments_all.loc[
    experiments_all["user_id"].isin(selected_user_ids)
].copy()
channels = channels_all.loc[
    channels_all["channel_id"].isin(selected_channel_ids)
].copy()

channel_summary = build_channel_summary(users, paid_orders, channels)
daily = build_daily_metrics(users, events, paid_orders)
user_value, tier_summary, repeat_metrics = build_user_value(
    paid_orders, users, channels
)
retention = build_retention(users, events)
ab_summary, ab_result = calculate_ab_test(experiments, paid_orders)


st.markdown(
    """
    <div class="hero">
      <h1>在线课程平台 · 用户运营分析</h1>
      <p>从获客漏斗、渠道投入产出到用户复购、同期群留存与 A/B 实验的一体化分析看板</p>
    </div>
    """,
    unsafe_allow_html=True,
)

overview_tab, channel_tab, trend_tab, value_tab, retention_tab, ab_tab = st.tabs(
    ["经营总览", "渠道分析", "增长趋势", "用户价值", "同期群留存", "A/B 实验"]
)


with overview_tab:
    exposure_users = users["exposure_time"].notna().sum()
    register_users = users["register_time"].notna().sum()
    paid_users = paid_orders["user_id"].nunique()
    total_revenue = paid_orders["amount"].sum()
    total_spend = channels["total_spend"].sum()
    overall_roas = divide(total_revenue, total_spend)

    cols = st.columns(5)
    cols[0].metric("曝光用户", f"{exposure_users:,}")
    cols[1].metric("注册用户", f"{register_users:,}", f"转化率 {divide(register_users, exposure_users):.1%}")
    cols[2].metric("付费用户", f"{paid_users:,}", f"注册付费率 {divide(paid_users, register_users):.1%}")
    cols[3].metric("有效支付收入", f"¥{total_revenue / 10000:.2f}万")
    cols[4].metric("整体 ROAS", f"{overall_roas:.2f}", "收入 / 投放费用")

    left, right = st.columns([1, 1.45])
    with left:
        funnel_data = pd.DataFrame(
            {
                "stage": ["曝光", "点击", "注册", "激活", "付费"],
                "users": [
                    exposure_users,
                    users["click_time"].notna().sum(),
                    register_users,
                    users["activate_time"].notna().sum(),
                    paid_users,
                ],
            }
        )
        # 使用单条 Funnel 轨迹，确保 percentInitial 相对第一层曝光人数计算。
        funnel_fig = go.Figure(
            go.Funnel(
                y=funnel_data["stage"],
                x=funnel_data["users"],
                texttemplate="%{value:,}<br>%{percentInitial:.1%}",
                marker={"color": COLORS},
                hovertemplate="%{y}<br>用户数 %{x:,}<br>相对曝光 %{percentInitial:.1%}<extra></extra>",
            )
        )
        funnel_fig.update_layout(title="全链路用户转化漏斗")
        st.plotly_chart(style_figure(funnel_fig), use_container_width=True)

    with right:
        overview_daily = daily.loc[
            daily["stat_date"].between(
                pd.Timestamp(trend_range[0]), pd.Timestamp(trend_range[-1])
            )
        ]
        trend_fig = make_subplots(specs=[[{"secondary_y": True}]])
        trend_fig.add_trace(
            go.Scatter(
                x=overview_daily["stat_date"],
                y=overview_daily["dau_ma7"],
                name="DAU 7日均值",
                mode="lines",
                line=dict(color="#2563EB", width=3),
            ),
            secondary_y=False,
        )
        trend_fig.add_trace(
            go.Scatter(
                x=overview_daily["stat_date"],
                y=overview_daily["revenue_ma7"],
                name="收入 7日均值",
                mode="lines",
                line=dict(color="#14B8A6", width=3),
                fill="tozeroy",
                fillcolor="rgba(20,184,166,.10)",
            ),
            secondary_y=True,
        )
        trend_fig.update_layout(title="核心指标7日趋势")
        trend_fig.update_yaxes(title_text="DAU", secondary_y=False)
        trend_fig.update_yaxes(title_text="收入（元）", secondary_y=True)
        st.plotly_chart(style_figure(trend_fig), use_container_width=True)

    best_channel = channel_summary.iloc[0]
    st.markdown(
        f"<div class='section-note'>当前渠道中 <b>{best_channel['channel_name']}</b> 的 ROAS 最高，"
        f"达到 <b>{best_channel['roas']:.2f}</b>；高价值用户贡献了 "
        f"<b>{tier_summary.iloc[0]['revenue_share']:.1%}</b> 的付费收入。</div>",
        unsafe_allow_html=True,
    )


with channel_tab:
    st.subheader("渠道获客质量与投入产出")
    st.caption("付费人数按用户去重；收入只统计 PAID 订单；用户收入归因至首次获客渠道。")
    left, right = st.columns([1, 1])
    with left:
        roas_fig = px.bar(
            channel_summary,
            x="channel_name",
            y="roas",
            color="roas",
            color_continuous_scale=["#dbeafe", "#2563eb"],
            text_auto=".2f",
            title="各渠道 ROAS",
            labels={"channel_name": "渠道", "roas": "ROAS"},
        )
        roas_fig.update_coloraxes(showscale=False)
        st.plotly_chart(style_figure(roas_fig), use_container_width=True)
    with right:
        efficiency_fig = px.scatter(
            channel_summary,
            x="paid_cac",
            y="roas",
            size="revenue",
            color="channel_name",
            text="channel_name",
            color_discrete_sequence=COLORS,
            title="渠道效率矩阵",
            labels={"paid_cac": "付费 CAC（元）", "roas": "ROAS"},
        )
        efficiency_fig.update_traces(textposition="top center")
        st.plotly_chart(style_figure(efficiency_fig), use_container_width=True)

    display_channel = channel_summary[
        [
            "channel_name",
            "exposure_users",
            "click_users",
            "register_users",
            "activate_users",
            "paid_users",
            "paid_cac",
            "revenue",
            "arppu",
            "roas",
        ]
    ].rename(
        columns={
            "channel_name": "渠道",
            "exposure_users": "曝光人数",
            "click_users": "点击人数",
            "register_users": "注册人数",
            "activate_users": "激活人数",
            "paid_users": "付费人数",
            "paid_cac": "付费CAC",
            "revenue": "有效收入",
            "arppu": "ARPPU",
            "roas": "ROAS",
        }
    )
    st.dataframe(
        display_channel.style.format(
            {"付费CAC": "¥{:.2f}", "有效收入": "¥{:,.2f}", "ARPPU": "¥{:.2f}", "ROAS": "{:.2f}"}
        ),
        use_container_width=True,
        hide_index=True,
    )


with trend_tab:
    st.subheader("每日增长指标及移动趋势")
    filtered_daily = daily.loc[
        daily["stat_date"].between(
            pd.Timestamp(trend_range[0]), pd.Timestamp(trend_range[-1])
        )
    ]
    cols = st.columns(4)
    cols[0].metric("期间新增注册", f"{filtered_daily['new_users'].sum():,}")
    cols[1].metric("平均 DAU", f"{filtered_daily['dau'].mean():,.0f}")
    cols[2].metric("付费订单", f"{filtered_daily['paid_orders'].sum():,}")
    cols[3].metric("期间收入", f"¥{filtered_daily['revenue'].sum():,.0f}")

    active_fig = px.line(
        filtered_daily,
        x="stat_date",
        y=["new_users", "dau", "dau_ma7"],
        title="新增注册、DAU与7日移动平均",
        labels={"stat_date": "日期", "value": "用户数", "variable": "指标"},
        color_discrete_sequence=["#14B8A6", "#93C5FD", "#2563EB"],
    )
    active_fig.for_each_trace(
        lambda trace: trace.update(
            name={"new_users": "新增注册", "dau": "DAU", "dau_ma7": "DAU 7日均值"}.get(
                trace.name, trace.name
            )
        )
    )
    st.plotly_chart(style_figure(active_fig, 430), use_container_width=True)

    revenue_fig = px.bar(
        filtered_daily,
        x="stat_date",
        y="revenue",
        title="每日有效支付收入",
        labels={"stat_date": "日期", "revenue": "收入（元）"},
        color_discrete_sequence=["#14B8A6"],
    )
    revenue_fig.add_trace(
        go.Scatter(
            x=filtered_daily["stat_date"],
            y=filtered_daily["revenue_ma7"],
            name="收入7日均值",
            line=dict(color="#F59E0B", width=3),
        )
    )
    st.plotly_chart(style_figure(revenue_fig, 410), use_container_width=True)

    with st.expander("查看每日指标明细"):
        daily_table = filtered_daily[
            [
                "stat_date",
                "new_users",
                "dau",
                "paid_users",
                "paid_orders",
                "revenue",
                "revenue_change",
                "revenue_growth",
            ]
        ].rename(
            columns={
                "stat_date": "日期",
                "new_users": "新增注册",
                "dau": "DAU",
                "paid_users": "付费用户",
                "paid_orders": "付费订单",
                "revenue": "有效收入",
                "revenue_change": "收入变化额",
                "revenue_growth": "收入日环比",
            }
        )
        st.dataframe(
            daily_table.style.format(
                {"有效收入": "¥{:,.2f}", "收入变化额": "¥{:,.2f}", "收入日环比": "{:.2%}"},
                na_rep="—",
            ),
            use_container_width=True,
            hide_index=True,
        )


with value_tab:
    st.subheader("付费用户复购与价值分层")
    cols = st.columns(4)
    cols[0].metric("首购用户", f"{repeat_metrics['first_users']:,}")
    cols[1].metric("复购用户", f"{repeat_metrics['repeat_users']:,}")
    cols[2].metric("复购率", f"{repeat_metrics['repeat_rate']:.2%}")
    cols[3].metric("首购至二购平均间隔", f"{repeat_metrics['average_second_gap']:.2f} 天")

    left, right = st.columns([1, 1])
    with left:
        tier_fig = px.bar(
            tier_summary,
            x="value_level",
            y="revenue",
            color="value_level",
            text=tier_summary["revenue_share"].map(lambda value: f"{value:.1%}"),
            color_discrete_sequence=COLORS,
            title="四分层收入及贡献率",
            labels={"value_level": "价值层级", "revenue": "收入（元）"},
        )
        tier_fig.update_traces(textposition="outside")
        st.plotly_chart(style_figure(tier_fig), use_container_width=True)
    with right:
        course_revenue = (
            paid_orders.merge(courses_all, on="course_id", how="left")
            .groupby(["course_name", "category"], as_index=False)
            .agg(revenue=("amount", "sum"), orders=("order_id", "count"))
            .nlargest(8, "revenue")
            .sort_values("revenue")
        )
        course_fig = px.bar(
            course_revenue,
            x="revenue",
            y="course_name",
            orientation="h",
            color="category",
            title="课程收入 Top 8",
            labels={"course_name": "课程", "revenue": "收入（元）", "category": "类别"},
            color_discrete_sequence=COLORS,
        )
        st.plotly_chart(style_figure(course_fig), use_container_width=True)

    st.markdown("#### 高价值用户明细")
    top_users = user_value.head(20)[
        [
            "user_id",
            "channel_name",
            "city",
            "total_paid",
            "paid_order_count",
            "last_purchase_time",
            "value_level",
        ]
    ].rename(
        columns={
            "user_id": "用户ID",
            "channel_name": "获客渠道",
            "city": "城市",
            "total_paid": "累计支付金额",
            "paid_order_count": "付费订单数",
            "last_purchase_time": "最近购买时间",
            "value_level": "价值层级",
        }
    )
    st.dataframe(
        top_users.style.format({"累计支付金额": "¥{:,.2f}"}),
        use_container_width=True,
        hide_index=True,
    )


with retention_tab:
    st.subheader("注册同期群留存")
    st.caption("按注册周周一划分同期群；同一用户同一天多次行为只计一次；观察期不足显示为空。")
    retention_display = retention.copy()
    retention_display["cohort_label"] = retention_display["cohort_week"].dt.strftime("%m-%d")
    heatmap_data = retention_display.set_index("cohort_label")[
        ["d1_rate", "d7_rate", "d30_rate"]
    ].T
    heatmap_data.index = ["D1", "D7", "D30"]
    heatmap_fig = px.imshow(
        heatmap_data,
        aspect="auto",
        color_continuous_scale=["#eff6ff", "#60a5fa", "#153b7d"],
        text_auto=".1%",
        labels=dict(x="注册周（周一）", y="留存周期", color="留存率"),
        title="同期群留存热力图",
    )
    st.plotly_chart(style_figure(heatmap_fig, 360), use_container_width=True)

    cohort_table = retention[
        ["cohort_week", "new_users", "d1_rate", "d7_rate", "d30_rate"]
    ].rename(
        columns={
            "cohort_week": "注册周一",
            "new_users": "新增注册用户",
            "d1_rate": "D1留存率",
            "d7_rate": "D7留存率",
            "d30_rate": "D30留存率",
        }
    )
    st.dataframe(
        cohort_table.style.format(
            {"D1留存率": "{:.2%}", "D7留存率": "{:.2%}", "D30留存率": "{:.2%}"},
            na_rep="观察期不足",
        ),
        use_container_width=True,
        hide_index=True,
    )


with ab_tab:
    st.subheader("新课程详情页 A/B 实验")
    st.caption("转化定义：用户在实验曝光后7×24小时内至少产生一笔有效支付订单。")
    if not ab_result:
        st.warning("当前渠道筛选后缺少完整的对照组或实验组，无法进行Z检验。")
    else:
        cols = st.columns(5)
        cols[0].metric("对照组转化率", f"{ab_result['control_rate']:.2%}")
        cols[1].metric("实验组转化率", f"{ab_result['treatment_rate']:.2%}")
        cols[2].metric("相对提升", f"{ab_result['relative_uplift']:.2%}")
        cols[3].metric("Z值", f"{ab_result['z_score']:.3f}")
        cols[4].metric(
            "P值",
            f"{ab_result['p_value']:.4f}",
            "统计显著" if ab_result["significant"] else "未达显著",
        )

        left, right = st.columns([1.2, 1])
        with left:
            ab_plot = ab_summary.copy()
            ab_plot["组别"] = ab_plot["group_name"].map(
                {"control": "对照组", "treatment": "实验组"}
            )
            ab_fig = go.Figure(
                go.Bar(
                    x=ab_plot["组别"],
                    y=ab_plot["conversion_rate"],
                    error_y=dict(type="data", array=ab_plot["ci95"], visible=True),
                    marker_color=["#94a3b8", "#2563eb"],
                    text=ab_plot["conversion_rate"].map(lambda value: f"{value:.2%}"),
                    textposition="outside",
                    customdata=ab_plot[["users", "converted_users"]],
                    hovertemplate="%{x}<br>转化率 %{y:.2%}<br>实验人数 %{customdata[0]:,}<br>转化人数 %{customdata[1]:,}<extra></extra>",
                )
            )
            ab_fig.update_layout(title="两组转化率与95%置信区间")
            ab_fig.update_yaxes(tickformat=".0%", range=[0, ab_plot["conversion_rate"].max() + 0.06])
            st.plotly_chart(style_figure(ab_fig), use_container_width=True)
        with right:
            st.markdown("#### 实验结论")
            if ab_result["significant"]:
                st.success(
                    f"实验组转化率相对对照组提升 {ab_result['relative_uplift']:.2%}，"
                    f"双侧 P 值为 {ab_result['p_value']:.4f}，小于0.05，"
                    "差异达到95%统计显著。"
                )
                st.markdown(
                    "**建议动作**：逐步扩大新页面流量，同时持续监控有效收入、退款率和长期留存，避免只依据单一转化指标全量上线。"
                )
            else:
                st.info("当前差异尚未达到95%统计显著，建议继续积累样本后再作决策。")
            ab_table = ab_summary.rename(
                columns={
                    "group_name": "实验分组",
                    "users": "实验人数",
                    "converted_users": "转化人数",
                    "conversion_rate": "转化率",
                }
            )[["实验分组", "实验人数", "转化人数", "转化率"]]
            st.dataframe(
                ab_table.style.format({"转化率": "{:.2%}"}),
                use_container_width=True,
                hide_index=True,
            )


st.markdown(
    "<div class='footer'>数据为模拟业务数据 · 指标口径与 MySQL 分析题一致 · 仅用于个人学习与作品集展示</div>",
    unsafe_allow_html=True,
)
