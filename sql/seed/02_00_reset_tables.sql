-- 重新导入前清空练习表。该脚本会删除表内全部旧数据。
USE `course_growth_lab`;
SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;
TRUNCATE TABLE `experiment_assignments`;
TRUNCATE TABLE `user_events`;
TRUNCATE TABLE `orders`;
TRUNCATE TABLE `users`;
TRUNCATE TABLE `courses`;
TRUNCATE TABLE `channels`;
SET FOREIGN_KEY_CHECKS = 1;
