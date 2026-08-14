-- 姓名：
-- 完成日期：
-- MySQL版本：
-- 要求：每道题保留SQL、结果截图或关键结果，并在复杂SQL前写简短思路。

USE course_growth_lab;

-- ============================================================
-- 第1题：基础数据质量检查
-- ============================================================

-- 1.1 六张表总行数
select 'channels',count(*) from channels
union all
select 'courses',count(*) from courses
union all
select 'experiment_assignments',count(*) from experiment_assignments
union all
select 'orders',count(*) from orders
union all
select 'user_events',count(*) from user_events
union all
select  'users',count(*) from users;


-- 1.2 主键和联合主键重复检查
select 'channels.channel_id' as key_check ,count(*) from (select channel_id,count(*) as number
                                                          from channels
                                                          group by channel_id
                                                          having count(*)>1
                                                         )as t
union all
select 'courses.course.id',count(*) from (select course_id,count(*) as number
                                          from courses
                                          group by course_id
                                          having count(*)>1) as t
union all
select 'experiment_assignments.联合主键',count(*) from (select experiment_name,user_id,count(*) as number
                                                        from experiment_assignments
                                                        group by experiment_name,user_id
                                                        having count(*)>1) as t
union all
select 'orders.order_id',count(*) from (select order_id,count(*) as number
                                        from orders
                                        group by order_id
                                        having count(*)>1) as t
union all
select 'user_events.event_id',count(*) from (select event_id,count(*) as number
                                             from user_events
                                             group by event_id
                                             having count(*)>1) as t
union all
select 'users.user_id',count(*) from (select user_id,count(*) as number
                                      from users
                                      group by user_id
                                      having count(*)>1) as t;


-- 1.3 孤儿记录检查
select 'orphan_user_channel_count' as check_item,count(*)from users u
                                                                  left join channels c
                                                                            on u.channel_id = c.channel_id
where c.channel_id is null
union all
select 'orphan_order_user_count',count(*) from orders o
                                                   left join users u
                                                             on o.user_id = u.user_id
where u.user_id is null
union all
select 'orphan_order_course_count',count(*) from orders o
                                                     left join courses c
                                                               on o.course_id = c.course_id
where c.course_id is null
union all
select 'orphan_user_event_count',count(*) from user_events ue
                                                   left join users u
                                                             on ue.user_id=u.user_id
where u.user_id is null
union all
select 'orphan_user_event_count',count(*) from user_events ue
                                                   left join courses c
                                                             on ue.course_id=c.course_id
where ue.course_id is not null and c.course_id is null
union all
select 'orphan_experimentuser_count',count(*) from experiment_assignments e
                                                       left join users u
                                                                 on e.user_id = u.user_id
where u.user_id is null;


-- 1.4 时间顺序检查
select '异常时间记录',count(*) as number  from users u
where u.click_time<u.exposure_time or u.register_time < u.click_time or u.activate_time < u.register_time;

-- 1.5 漏斗人数合理性检查
select '曝光人数' as '人数分布',count(*) as number from users u
where u.exposure_time is not null
union all
select '点击人数',count(*) from users u
where u.click_time is not null
union all
select '注册人数',count(*) from users u
where u.register_time is not null
union all
select '活跃人数',count(*) from users u
where u.activate_time is not null;

-- ============================================================
-- 第2题：全链路转化漏斗
-- ============================================================

-- 全平台曝光人数
select count(*) as '全平台曝光人数'
from users u
         left join channels c
                   on u.channel_id = c.channel_id
where u.exposure_time is not null;

-- 点击人数及曝光到点击率
select count(*) as '全平台点击人数'
from users u
         left join channels c
                   on u.channel_id = c.channel_id
where u.click_time is not null;

select t1.全平台曝光人数,t2.全平台点击人数,concat(round((t2.全平台点击人数/nullif(t1.全平台曝光人数,0))*100,2),'%') as '点击率'
from (select count(*) as '全平台曝光人数'
      from users u
               left join channels c
                         on u.channel_id = c.channel_id
      where u.exposure_time is not null) as t1
         cross join (select count(*) as '全平台点击人数'
                     from users u
                              left join channels c
                                        on u.channel_id = c.channel_id
                     where u.click_time is not null) as t2;


-- 注册人数及点击到注册率
select count(*) as '全平台注册人数'
from users u
         left join channels c
                   on u.channel_id = c.channel_id
where u.register_time is not null;


select t1.全平台点击人数,t2.全平台注册人数,concat(round((t2.全平台注册人数/nullif(t1.全平台点击人数,0))*100,2),'%') as '注册率'
from (select count(*) as '全平台点击人数'
      from users u
               left join channels c
                         on u.channel_id = c.channel_id
      where u.click_time is not null) as t1
         cross join (select count(*) as '全平台注册人数'
                     from users u
                              left join channels c
                                        on u.channel_id = c.channel_id
                     where u.register_time is not null) as t2;


-- 激活人数及注册到激活率
select count(*) as '全平台激活人数'
from users u
         left join channels c
                   on u.channel_id = c.channel_id
where u.activate_time is not null;

select t1.全平台注册人数,t2.全平台激活人数,concat(round((t2.全平台激活人数/nullif(t1.全平台注册人数,0))*100,2),'%') as '激活率'
from (select count(*) as '全平台注册人数'
      from users u
               left join channels c
                         on u.channel_id = c.channel_id
      where u.register_time is not null) as t1
         cross join (select count(*) as '全平台激活人数'
                     from users u
                              left join channels c
                                        on u.channel_id = c.channel_id
                     where u.activate_time is not null) as t2;



-- 付费人数及激活到付费率
select sum(case
               when o.order_status='PAID' then 1
               else 0
    end) as '全平台付费人数'
from orders o
         left join (select u.user_id,c.channel_name
                    from users u
                             left join channels c
                                       on u.channel_id=c.channel_id) t1
                   on o.user_id=t1.user_id;


select t1.全平台激活人数,t2.全平台付费人数,concat(round((t2.全平台付费人数/nullif(t1.全平台激活人数,0))*100,2),'%') as '付费率'
from (select count(*) as '全平台激活人数'
      from users u
               left join channels c
                         on u.channel_id = c.channel_id
      where u.activate_time is not null) as t1
         cross join (select sum(case
                                    when o.order_status='PAID' then 1
                                    else 0
    end) as '全平台付费人数'
                     from orders o
                              left join (select u.user_id,c.channel_name
                                         from users u
                                                  left join channels c
                                                            on u.channel_id=c.channel_id) t1
                                        on o.user_id=t1.user_id) as t2;

-- ============================================================
-- 第3题：渠道获客质量与投入产出
-- ============================================================
-- 各渠道曝光人数
select c.channel_name as '平台',count(*) as '各平台曝光人数'
from users u
         left join channels c
                   on u.channel_id = c.channel_id
group by u.channel_id;

-- 点击人数及曝光到点击率
select c.channel_name as '平台',count(u.click_time) as '各平台点击人数'
from users u
         left join channels c
                   on u.channel_id = c.channel_id
group by u.channel_id;

select * , concat(round((t2.各平台点击人数/nullif(t1.各平台曝光人数,0))*100,2),'%') as '各平台点击率'
from (select c.channel_name as '平台',count(*) as '各平台曝光人数'
      from users u
               left join channels c
                         on u.channel_id = c.channel_id
      group by u.channel_id) as t1
         left join (select c.channel_name as '平台',count(u.click_time) as '各平台点击人数'
                    from users u
                             left join channels c
                                       on u.channel_id = c.channel_id
                    group by u.channel_id) as t2
                   on t1.平台 = t2.平台;


-- 注册人数及点击到注册率
select c.channel_name as '平台',count(u.register_time) as '各平台注册人数'
from users u
         left join channels c
                   on u.channel_id = c.channel_id
group by u.channel_id;


select * , concat(round((t2.各平台注册人数/nullif(t1.各平台点击人数,0))*100,2),'%') as '各平台注册率'
from (select c.channel_name as '平台',count(u.click_time) as '各平台点击人数'
      from users u
               left join channels c
                         on u.channel_id = c.channel_id
      group by u.channel_id) as t1
         left join (select c.channel_name as '平台',count(u.register_time) as '各平台注册人数'
                    from users u
                             left join channels c
                                       on u.channel_id = c.channel_id
                    group by u.channel_id) as t2
                   on t1.平台 = t2.平台;


-- 激活人数及注册到激活率
select c.channel_name as '平台',count(u.activate_time) as '各平台激活人数'
from users u
         left join channels c
                   on u.channel_id = c.channel_id
group by u.channel_id;

select * , concat(round((t2.各平台激活人数/nullif(t1.各平台注册人数,0))*100,2),'%') as '各平台激活率'
from (select c.channel_name as '平台',count(u.register_time) as '各平台注册人数'
      from users u
               left join channels c
                         on u.channel_id = c.channel_id
      group by u.channel_id) as t1
         left join (select c.channel_name as '平台',count(u.activate_time) as '各平台激活人数'
                    from users u
                             left join channels c
                                       on u.channel_id = c.channel_id
                    group by u.channel_id) as t2
                   on t1.平台 = t2.平台;


-- 付费人数及激活到付费率
select t1.channel_name as '平台',
       sum(case
               when o.order_status='PAID' then 1
               else 0
           end) as '各平台付费人数'
from orders o
         left join (select u.user_id,c.channel_name
                    from users u
                             left join channels c
                                       on u.channel_id=c.channel_id) t1
                   on o.user_id=t1.user_id
group by t1.channel_name;


select * , concat(round((t2.各平台付费人数/nullif(t1.各平台激活人数,0))*100,2),'%') as '各平台付费率'
from (select c.channel_name as '平台',count(u.activate_time) as '各平台激活人数'
      from users u
               left join channels c
                         on u.channel_id = c.channel_id
      group by u.channel_id) as t1
         left join (select t1.channel_name as '平台',
                           sum(case
                                   when o.order_status='PAID' then 1
                                   else 0
                               end) as '各平台付费人数'
                    from orders o
                             left join (select u.user_id,c.channel_name
                                        from users u
                                                 left join channels c
                                                           on u.channel_id=c.channel_id) t1
                                       on o.user_id=t1.user_id
                    group by t1.channel_name) as t2
                   on t1.平台 = t2.平台;

-- 各渠道注册获客成本
select t1.平台,round((c.total_spend/nullif(t1.各平台注册人数,0)),2) as '注册获客成本'
from (select c.channel_name as '平台',count(u.register_time) as '各平台注册人数'
      from users u
               left join channels c
                         on u.channel_id = c.channel_id
      group by u.channel_id) t1
         left join channels c
                   on t1.平台 = c.channel_name;

-- 各渠道注册获客成本
select t1.平台,round((c.total_spend/nullif(t1.各平台注册人数,0)),2) as '注册获客成本'
from (select c.channel_name as '平台',count(u.register_time) as '各平台注册人数'
      from users u
               left join channels c
                         on u.channel_id = c.channel_id
      group by u.channel_id) t1
         left join channels c
                   on t1.平台 = c.channel_name;

-- 付费CAC
select t2.平台,round((c.total_spend/nullif(t2.各平台付费人数,0)),2) as '付费CAC'
from(select t1.channel_name as '平台',
            count(distinct case
                               when o.order_status='PAID' then o.user_id
                               else null
                end) as '各平台付费人数'
     from orders o
              left join (select u.user_id,c.channel_name
                         from users u
                                  left join channels c
                                            on u.channel_id=c.channel_id) t1
                        on o.user_id=t1.user_id
     group by t1.channel_name) t2
        left join channels c
                  on t2.平台 = c.channel_name;


-- 有效支付收入
select c.channel_name as '渠道名称',sum(t1.各用户有效支付收入) as '各渠道有效收入'
from(select sum(case
                    when o.order_status = 'PAID' then o.amount
                    else 0
    end ) as '各用户有效支付收入',
            u.channel_id
     from orders o
              left join users u
                        on o.user_id = u.user_id
     group by o.user_id
    ) t1
        left join channels c
                  on  t1.channel_id = c.channel_id
group by c.channel_name;



-- ARPPU：收入 / 付费人数
select t2.平台,
       round(t4.各渠道有效收入/nullif(t2.各平台付费人数,0),2) as 'ARPPU'
from(select t1.channel_name as '平台',
            count(distinct case
                               when o.order_status='PAID' then o.user_id
                               else null
                end) as '各平台付费人数'
     from orders o
              left join (select u.user_id,c.channel_name
                         from users u
                                  left join channels c
                                            on u.channel_id=c.channel_id) t1
                        on o.user_id=t1.user_id
     group by t1.channel_name) t2
        left join (select c.channel_name as '渠道名称',sum(t3.各用户有效支付收入) as '各渠道有效收入'
                   from(select sum(case
                                       when o.order_status = 'PAID' then o.amount
                                       else 0
                       end ) as '各用户有效支付收入',
                               u.channel_id
                        from orders o
                                 left join users u
                                           on o.user_id = u.user_id
                        group by o.user_id
                       ) t3
                           left join channels c
                                     on  t3.channel_id = c.channel_id
                   group by c.channel_name) t4
                  on t2.平台 = t4.渠道名称;


-- ROAS：收入 / 总投放费用
select t2.渠道名称,round(t2.各渠道有效收入/nullif(t2.各渠道投放费用,0),2)  as 'ROAS'
from (select c.channel_name as '渠道名称',c.total_spend as '各渠道投放费用',sum(t1.各用户有效支付收入) as '各渠道有效收入'
      from(select sum(case
                          when o.order_status = 'PAID' then o.amount
                          else 0
          end ) as '各用户有效支付收入',
                  u.channel_id
           from orders o
                    left join users u
                              on o.user_id = u.user_id
           group by o.user_id
          ) t1
              left join channels c
                        on  t1.channel_id = c.channel_id
      group by c.channel_id,c.channel_name,c.total_spend) t2
order by ROAS DESC;

-- 优化建议
    -- 1.短视频广告应适当缩减投放支出费用，并尝试找出广告制作中无法吸引用户的问题

-- ============================================================
-- 第4题：每日增长指标及环比（LAG）
-- ============================================================

WITH RECURSIVE date_spine AS (
    SELECT min(date(exposure_time)) AS stat_date
    from users

    UNION ALL

    SELECT stat_date + INTERVAL 1 DAY
    FROM date_spine
    WHERE stat_date < DATE('2026-05-31')
),

               daily_register as (select date(register_time) as '注册日期',
                                         count(distinct user_id) as '注册人数'
                                  from users
                                  where register_time is not null
                                  group by date(register_time)
               ),

               daily_active as (
                   select date(event_time) as '日期',
                          count(distinct user_id) as 'DAU'
                   from user_events
                   where user_events.event_name <> 'register'
                   group by date(event_time)
               ),

               daily_payment as (
                   select date(order_time) as '付费日期',
                          count(distinct user_id) as '付费用户数',
                          count(order_id) as '付费订单数',
                          sum(amount) as '有效支付收入'
                   from orders o
                   where o.order_status = 'PAID'
                   group by date(o.order_time)
               ),
               previous as (
                   select lag(daily_payment.有效支付收入) over (order by daily_payment.付费日期) as 'prerevenue',
                          daily_payment.付费日期
                   from daily_payment
               )

select d.stat_date,
       coalesce(dr.注册人数,0) as '新增注册用户数',
       coalesce(da.DAU,0) as 'DAU',
       coalesce(dp.付费用户数,0) as '付费用户数',
       coalesce(dp.付费用户数,0) as '付费订单数',
       coalesce(dp.有效支付收入,0) as '有效支付收入',
       coalesce(p.prerevenue,0) as 'prerevenue',
       concat(coalesce(round((有效支付收入-prerevenue)/nullif(prerevenue,0),2),0),'%') as '日环比'
from date_spine d
         left join daily_register dr on d.stat_date = dr.注册日期
         left join daily_active da on d.stat_date = da.日期
         left join daily_payment dp on d.stat_date = dp.付费日期
         left join previous p on d.stat_date = p.付费日期;


-- ============================================================
-- 第5题：7日移动平均与累计指标（窗口范围、SUM OVER）
-- ============================================================
WITH RECURSIVE date_spine AS (SELECT min(date(exposure_time)) AS stat_date
                              from users

                              UNION ALL

                              SELECT stat_date + INTERVAL 1 DAY
                              FROM date_spine
                              WHERE stat_date < DATE('2026-05-31')),

               daily_register as (select date(register_time)     as '注册日期',
                                         count(distinct user_id) as '注册人数'
                                  from users
                                  where register_time is not null
                                  group by date(register_time)),

               daily_active as (select date(event_time)        as '日期',
                                       count(distinct user_id) as 'DAU'
                                from user_events
                                where user_events.event_name <> 'register'
                                group by date(event_time)),

               daily_payment as (select date(order_time)        as '付费日期',
                                        count(distinct user_id) as '付费用户数',
                                        count(order_id)         as '付费订单数',
                                        sum(amount)             as '有效支付收入'
                                 from orders o
                                 where o.order_status = 'PAID'
                                 group by date(o.order_time)),

               previous as (select lag(daily_payment.有效支付收入) over (order by daily_payment.付费日期) as 'prerevenue',
                                   daily_payment.付费日期
                            from daily_payment)

select d.stat_date,
       coalesce(dr.注册人数, 0)                                                                as '新增注册用户数',
       coalesce(da.DAU, 0)                                                                     as 'DAU',
       coalesce(dp.付费用户数, 0)                                                              as '付费用户数',
       coalesce(dp.付费用户数, 0)                                                              as '付费订单数',
       coalesce(dp.有效支付收入, 0)                                                            as '有效支付收入',
       coalesce(p.prerevenue, 0)                                                               as 'prerevenue',
       concat(coalesce(round((有效支付收入 - prerevenue) / nullif(prerevenue, 0), 2), 0), '%') as '日环比',
       coalesce(sum(dr.注册人数) over (order by stat_date rows between unbounded preceding and current row ),0) as '累积注册用户',
       coalesce(sum(dp.有效支付收入) over (order by stat_date rows between unbounded preceding and current row ),0) as '累积收入',
       coalesce(ceil(avg(da.DAU) over (order by stat_date rows between 6 preceding and current row )),0) as 'DAU7日移动平均',
       coalesce(avg(dp.有效支付收入) over (order by stat_date rows between 6 preceding and current row ),0) as '收入的7日移动平均'
from date_spine d
         left join daily_register dr on d.stat_date = dr.注册日期
         left join daily_active da on d.stat_date = da.日期
         left join daily_payment dp on d.stat_date = dp.付费日期
         left join previous p on d.stat_date = p.付费日期;

-- ============================================================
-- 第6题：用户首购、复购顺序及购买间隔（ROW_NUMBER、LAG）
-- ============================================================
with paidorder as (
    select *
    from orders
    where order_status = 'paid'
),
     order_sequence as (
         select *,
                row_number() over (partition by user_id order by order_time) as '有效订单排序',
                lag(order_time) over (partition by user_id order by order_time) as '上笔订单时间'
         from paidorder  p
     ),
     order_detail as (
         select *,
                datediff(os.order_time,os.上笔订单时间) as '相邻两次购买间隔天数'
         from order_sequence os
     )

select *,
       sum(有效订单排序 = 1) over () as '首购用户数',
       sum(有效订单排序 = 2) over () as '复购用户数',
       round(sum(有效订单排序 = 2) over ()/ nullif(sum(有效订单排序 = 1) over (),0),2) as '复购率',
       round(avg(case
                     when 有效订单排序 = 2 then 相邻两次购买间隔天数
                     end
             ) over (),2) as '复购用户从首购到第二次购买的平均间隔天数'
from order_detail od;

-- ============================================================
-- 第7题：每月课程收入排行榜（DENSE_RANK）
-- ============================================================
with ordermonth as (
    select *,
           date_format(order_time,'%y-%m') as month
    from orders
    where order_status = 'PAID'),

     revenuemonth as (
         select month,
                course_name,
                sum(ordermonth.amount) as '有效收入',
                count(*) as '有效订单量'
         from ordermonth left join courses c on ordermonth.course_id = c.course_id
         group by month,course_name
     ),
     ranking as (
         select *,
                dense_rank() over (partition by month order by 有效收入 desc ) as '月度排名'
         from revenuemonth rm
     )

select month,
       course_name,
       有效收入,
       有效订单量,
       月度排名
from ranking r
where 月度排名<=3
order by month,月度排名;

-- ============================================================
-- 第8题：渠道内部高价值用户排名（RANK）
-- ============================================================
with userpaid as (select user_id,
                         sum(amount)       as '用户有效支付金额',
                         count(*)          as '用户订单数',
                         max(o.order_time) as '最后一次购买时间'
                  from orders o
                  where order_status = 'PAID'
                  group by user_id),
     rankuserpaid as (
         select c.channel_name,
                up.*,
                rank() over (partition by c.channel_name order by 用户有效支付金额 desc ) as '各渠道用户排名'
         from userpaid up
                  left join users u on up.user_id = u.user_id
                  left join channels c on u.channel_id = c.channel_id
     )

select *
from rankuserpaid rup
where 各渠道用户排名<=10;

-- 为何用rank：
    -- 这里使用rank原因为，存在消费金额相同的用户同时处于前10名内，此时他们虽为同一名次，但占据两个名额，denserank会导致排名10以内的人数超过10人


-- ============================================================
-- 第9题：付费用户价值四分层（NTILE）
-- ============================================================
with userpaid as (select user_id,
                         sum(amount)       as '用户有效支付金额'
                  from orders o
                  where order_status = 'PAID'
                  group by user_id
),
     userquality as (
         select *,
                ntile(4) over (order by 用户有效支付金额 desc) as quality
         from userpaid up
     ),
     value as (
         select uq.*,
                case
                    when uq.quality = 1 then 'Q1：高价值'
                    when uq.quality = 2 then 'Q2：中高价值'
                    when uq.quality = 3 then 'Q3：中等价值'
                    when uq.quality = 4 then 'Q4：低价值'
                    end as value
         from userquality uq
     )

select *,
       count(*) over (partition by value ) as '用户数',
       round(avg(用户有效支付金额) over (partition by value),2) as '平均支付金额',
       sum(用户有效支付金额) over (partition by value) as '总收入',
       round(sum(用户有效支付金额) over (partition by value) / nullif(sum(用户有效支付金额) over (),0),2) as '收入贡献率'
from value;





-- ============================================================
-- 第10题：注册同期群D1、D7、D30留存
-- ============================================================
with registerdate as (
    select user_id,
           date (register_time) as '注册时间',
           date_sub(date (register_time) ,interval weekday(register_time) day ) as '同期群周一'
    from users u
    where register_time is not null
),
     summary as (
         select rd.同期群周一,
                count(distinct rd.user_id) as '同期注册人数',
                count(distinct case
                                   when datediff(ue.event_time,rd.注册时间) = 1 then rd.user_id
                    end) as 'd1_users',
                count(distinct case
                                   when datediff(ue.event_time,rd.注册时间) = 7 then rd.user_id
                    end) as 'd7_users',
                count(distinct case
                                   when datediff(ue.event_time,rd.注册时间) = 30 then rd.user_id
                    end) as 'd30_users'
         from registerdate rd left join user_events ue on rd.user_id = ue.user_id and ue.event_name <>'register'
         group by 同期群周一
     )

select 同期群周一,
       同期注册人数,
       round(d1_users/nullif(同期注册人数,0),2) as 'D1留存率',
       round(d7_users/nullif(同期注册人数,0),2) as 'D7留存率',
       round(d30_users/nullif(同期注册人数,0),2) as 'D30留存率'
from summary;


-- ============================================================
-- 第11题：连续活跃天数挑战题
-- ============================================================
with activedate as (
    select distinct user_id,
                    date (event_time) as 'activedate'
    from user_events
    where event_name <> 'register'
),
     numberdate as (
         select user_id,
                activedate,
                row_number() over (partition by user_id order by activedate) as 'rank'
         from activedate
     ),
     streak as (
         select user_id,
                activedate,
                date_sub(activedate,interval `rank` day ) as streak
         from numberdate
     ),
     streaksummary as (
         select user_id,
                streak,
                min(activedate) as 'streak_start_date',
                max(activedate) as 'streak_end_date',
                count(*) as streakdays
         from streak
         group by user_id, streak
     ),
     rankstreak as (
         select ss.*,
                row_number() over (partition by user_id order by streakdays desc ,streak_end_date desc ) as streakrank
         from streaksummary ss
     )
SELECT
    user_id,
    streak_start_date,
    streak_end_date,
    streakdays AS longest_streak_days
FROM rankstreak
WHERE streakrank = 1
ORDER BY
    longest_streak_days DESC,
    user_id
LIMIT 20;


-- ============================================================
-- 第12题：A/B测试分组转化结果
-- ============================================================
with experimentnumber as (select group_name,
                                 count(*) as '实验人数'
                          from experiment_assignments ea
                          group by group_name),
     transition as (select o.user_id,
                           exposure_time                       as '曝光时间',
                           order_time                          as '下单时间',
                           datediff(order_time, exposure_time) as '曝光日期与下单日期天数差7天内'
                    from experiment_assignments ea2
                             left join orders o on ea2.user_id = o.user_id
                    where o.order_status = 'PAID'
                      and o.order_time >= ea2.exposure_time
                      and o.order_time < ea2.exposure_time + interval 7 day),
     groupresult as (select ea3.group_name,
                            实验人数,
                            count(distinct t.user_id)                                 as '两组曝光后7天内购买人数',
                            round(count(distinct t.user_id) / nullif(实验人数, 0), 2) as '转化率'
                     from transition t
                              left join experiment_assignments ea3 on t.user_id = ea3.user_id
                              left join experimentnumber en on ea3.group_name = en.group_name
                     group by ea3.group_name)

select group_name,
       实验人数,
       两组曝光后7天内购买人数,
       ROUND(转化率, 2) AS 转化率百分比,

       CASE
           WHEN group_name = 'treatment' THEN
               ROUND(
                       (
                           转化率
                               -
                           MAX(
                                   CASE
                                       WHEN group_name = 'control'
                                           THEN 转化率
                                       END
                           ) OVER ()
                           )
                           /
                       NULLIF(
                               MAX(
                                       CASE
                                           WHEN group_name = 'control'
                                               THEN 转化率
                                           END
                               ) OVER (),
                               0
                       ) ,
                       2
               )
           ELSE NULL
           END                AS 相对提升率
from groupresult gr;



-- ============================================================
-- 业务结论：至少写3条，并说明证据指标
-- ============================================================

-- 1.实验组转化率相对对照组提升约26%，并且P值小于0.05，说明本次转化率差异在95%置信水平下具有统计显著性，不太可能只是普通的随机波动。
-- 2.使用p值，z值检验指标作为证据
-- 3.可以使用新型页面作为转型，能实质提升有效收入