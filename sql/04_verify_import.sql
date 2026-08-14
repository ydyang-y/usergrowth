USE course_growth_lab;

-- 导入成功后，行数应分别为：5、15、12000、1245、27988、2334。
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

-- 抽样查看数据，不代表正式题目答案。
SELECT * FROM users ORDER BY exposure_time LIMIT 5;
SELECT * FROM orders ORDER BY order_time LIMIT 5;
SELECT * FROM user_events ORDER BY event_time LIMIT 5;

