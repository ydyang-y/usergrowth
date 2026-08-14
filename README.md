# 在线课程平台用户运营 SQL 实战题

这是一个用于巩固用户运营分析和 MySQL 8.0 窗口函数的个人练习项目。

## 技术边界

- Windows
- DataGrip
- MySQL 8.0+
- Python仅用于生成模拟原始数据及最终A/B测试P值
- 所有业务指标必须使用MySQL SQL完成
- 不使用Linux、HDFS、Hive或Spark

## 项目文件

- `题目说明.md`：业务背景、12道题及评分标准
- `sql/01_create_database_and_tables.sql`：建库建表
- `sql/seed/`：按DataGrip文件大小限制拆分的数据插入脚本
- `sql/03_your_answers.sql`：你的作答文件
- `data/raw/`：6张原始CSV
- `outputs/sql_practice/数据字典.xlsx`：字段说明和数据规模
- `src/generate_practice_data.py`：可重复生成数据的脚本
- `src/ab_test_your_answer.py`：第12题双侧比例Z检验及显著性判断
- `dashboard/app.py`：Streamlit用户运营分析看板
- `requirements.txt`：本地运行及Streamlit Cloud部署依赖

## Streamlit看板

公开部署环境无法访问电脑上的本地MySQL，因此看板读取与MySQL同源的
`data/raw/` CSV，并按照SQL题目的正确业务口径计算指标。SQL仍是分析练习的
主要成果，Streamlit负责把相同口径的结果可视化。

在项目根目录执行：

```powershell
python -m streamlit run dashboard/app.py
```

浏览器打开 `http://localhost:8501`。部署到Streamlit Community Cloud时，
主文件路径填写 `dashboard/app.py`。

## DataGrip初始化顺序

1. 确认数据库版本：`SELECT VERSION();`，需要MySQL 8.0或以上。
2. 在DataGrip中打开并完整执行 `sql/01_create_database_and_tables.sql`。
3. 按文件名顺序完整执行 `sql/seed/` 下的脚本：
   - `02_00_reset_tables.sql`
   - `02_01_seed_dimensions.sql`
   - `02_02_seed_users.sql`
   - `02_03_seed_orders.sql`
   - `02_04_seed_user_events_part01.sql`
   - `02_04_seed_user_events_part02.sql`
   - `02_05_seed_experiments.sql`
4. 在数据库窗口刷新Schema，确认出现 `course_growth_lab` 和6张表。
5. 执行下面的行数检查：

```sql
USE course_growth_lab;

SELECT 'channels' AS table_name, COUNT(*) AS row_count FROM channels
UNION ALL
SELECT 'courses', COUNT(*) FROM courses
UNION ALL
SELECT 'users', COUNT(*) FROM users
UNION ALL
SELECT 'orders', COUNT(*) FROM orders
UNION ALL
SELECT 'user_events', COUNT(*) FROM user_events
UNION ALL
SELECT 'experiment_assignments', COUNT(*) FROM experiment_assignments;
```

## 作答规则

1. 所有答案写进 `sql/03_your_answers.sql`。
2. 可以查MySQL函数文档，但先独立思考，不查看他人完整答案。
3. 第4至第9题必须使用题目指定的窗口函数。
4. 结果保留合理小数位：人数为整数、比率4位小数、金额2位小数。
5. 完成后把SQL文件交给我，我会运行、核对并按100分制评分。
