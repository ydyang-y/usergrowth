-- 自动生成的模拟数据，仅用于个人SQL练习。
USE `course_growth_lab`;
SET NAMES utf8mb4;
START TRANSACTION;

INSERT INTO `channels` (`channel_id`, `channel_name`, `channel_type`, `total_spend`) VALUES
('CH01', '搜索广告', 'PAID', 36000.00),
('CH02', '短视频广告', 'PAID', 42000.00),
('CH03', '内容社区', 'PAID', 23000.00),
('CH04', '应用商店', 'ORGANIC', 9000.00),
('CH05', '老用户邀请', 'REFERRAL', 15000.00);

INSERT INTO `courses` (`course_id`, `course_name`, `category`, `difficulty`, `list_price`) VALUES
('C001', 'SQL数据分析基础', '数据分析', 'BEGINNER', 129.00),
('C002', 'MySQL窗口函数实战', '数据分析', 'INTERMEDIATE', 199.00),
('C003', 'Python数据清洗', '数据分析', 'INTERMEDIATE', 179.00),
('C004', '用户增长指标体系', '运营', 'BEGINNER', 149.00),
('C005', 'A/B测试与实验分析', '运营', 'INTERMEDIATE', 219.00),
('C006', '电商运营数据分析', '运营', 'INTERMEDIATE', 189.00),
('C007', 'Excel商业分析', '办公效率', 'BEGINNER', 99.00),
('C008', 'Power BI可视化', '数据分析', 'INTERMEDIATE', 169.00),
('C009', '统计学入门', '数据分析', 'BEGINNER', 139.00),
('C010', 'Hadoop离线计算', '大数据', 'INTERMEDIATE', 249.00),
('C011', 'Hive数仓开发', '大数据', 'INTERMEDIATE', 269.00),
('C012', 'Spark核心原理', '大数据', 'ADVANCED', 299.00),
('C013', 'Java编程基础', '开发', 'BEGINNER', 159.00),
('C014', 'Scala函数式编程', '开发', 'INTERMEDIATE', 209.00),
('C015', '产品运营方法论', '运营', 'BEGINNER', 119.00);

COMMIT;
