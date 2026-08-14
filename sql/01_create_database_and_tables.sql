-- 在线课程平台用户运营SQL实战题
-- 适用版本：MySQL 8.0及以上（窗口函数需要8.0+）

CREATE DATABASE IF NOT EXISTS course_growth_lab
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_0900_ai_ci;

USE course_growth_lab;

-- 只删除本练习库中的同名表，便于重新初始化。
DROP TABLE IF EXISTS experiment_assignments;
DROP TABLE IF EXISTS user_events;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS courses;
DROP TABLE IF EXISTS channels;

CREATE TABLE channels (
    channel_id VARCHAR(10) PRIMARY KEY,
    channel_name VARCHAR(50) NOT NULL,
    channel_type VARCHAR(20) NOT NULL,
    total_spend DECIMAL(12, 2) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE courses (
    course_id VARCHAR(10) PRIMARY KEY,
    course_name VARCHAR(100) NOT NULL,
    category VARCHAR(30) NOT NULL,
    difficulty VARCHAR(20) NOT NULL,
    list_price DECIMAL(10, 2) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE users (
    user_id VARCHAR(20) PRIMARY KEY,
    anonymous_id VARCHAR(20) NOT NULL UNIQUE,
    channel_id VARCHAR(10) NOT NULL,
    exposure_time DATETIME NOT NULL,
    click_time DATETIME NULL,
    register_time DATETIME NULL,
    activate_time DATETIME NULL,
    city VARCHAR(30) NOT NULL,
    device_type VARCHAR(20) NOT NULL,
    CONSTRAINT fk_users_channel
        FOREIGN KEY (channel_id) REFERENCES channels(channel_id),
    INDEX idx_users_channel (channel_id),
    INDEX idx_users_register_time (register_time),
    INDEX idx_users_activate_time (activate_time)
) ENGINE=InnoDB;

CREATE TABLE orders (
    order_id VARCHAR(20) PRIMARY KEY,
    user_id VARCHAR(20) NOT NULL,
    course_id VARCHAR(10) NOT NULL,
    order_time DATETIME NOT NULL,
    amount DECIMAL(10, 2) NOT NULL,
    discount_amount DECIMAL(10, 2) NOT NULL,
    order_status VARCHAR(20) NOT NULL,
    payment_method VARCHAR(20) NOT NULL,
    CONSTRAINT fk_orders_user
        FOREIGN KEY (user_id) REFERENCES users(user_id),
    CONSTRAINT fk_orders_course
        FOREIGN KEY (course_id) REFERENCES courses(course_id),
    INDEX idx_orders_user_time (user_id, order_time),
    INDEX idx_orders_course_time (course_id, order_time),
    INDEX idx_orders_status_time (order_status, order_time)
) ENGINE=InnoDB;

CREATE TABLE user_events (
    event_id VARCHAR(20) PRIMARY KEY,
    user_id VARCHAR(20) NOT NULL,
    course_id VARCHAR(10) NULL,
    event_name VARCHAR(30) NOT NULL,
    event_time DATETIME NOT NULL,
    CONSTRAINT fk_events_user
        FOREIGN KEY (user_id) REFERENCES users(user_id),
    CONSTRAINT fk_events_course
        FOREIGN KEY (course_id) REFERENCES courses(course_id),
    INDEX idx_events_user_time (user_id, event_time),
    INDEX idx_events_name_time (event_name, event_time)
) ENGINE=InnoDB;

CREATE TABLE experiment_assignments (
    experiment_name VARCHAR(50) NOT NULL,
    user_id VARCHAR(20) NOT NULL,
    group_name VARCHAR(20) NOT NULL,
    exposure_time DATETIME NOT NULL,
    PRIMARY KEY (experiment_name, user_id),
    CONSTRAINT fk_experiments_user
        FOREIGN KEY (user_id) REFERENCES users(user_id),
    INDEX idx_experiment_group (experiment_name, group_name)
) ENGINE=InnoDB;

SELECT VERSION() AS mysql_version;
