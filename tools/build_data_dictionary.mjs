import fs from "node:fs/promises";
import path from "node:path";
import { SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const projectRoot = "D:/工作/用户运营SQL实战题";
const outputDir = path.join(projectRoot, "outputs", "sql_practice");
await fs.mkdir(outputDir, { recursive: true });

const workbook = Workbook.create();
const overview = workbook.worksheets.add("表概览");
const dictionary = workbook.worksheets.add("字段字典");

const overviewRows = [
  ["表名", "中文含义", "行数", "主键", "分析用途"],
  ["channels", "渠道维表", 5, "channel_id", "渠道名称、类型、投放费用"],
  ["courses", "课程维表", 15, "course_id", "课程品类、难度、标价"],
  ["users", "用户漏斗表", 12000, "user_id", "曝光、点击、注册、激活漏斗"],
  ["orders", "订单明细表", 1245, "order_id", "付费、退款、复购和收入"],
  ["user_events", "用户行为事件表", 27988, "event_id", "DAU、留存、连续活跃"],
  ["experiment_assignments", "实验分组表", 2334, "experiment_name + user_id", "A/B测试分组和曝光时间"],
];
overview.getRange("A1:E7").values = overviewRows;
overview.getRange("A1:E1").format = {
  fill: "#1F4E78",
  font: { bold: true, color: "#FFFFFF" },
  horizontalAlignment: "center",
};
overview.getRange("A2:E7").format.borders = {
  preset: "inside",
  style: "thin",
  color: "#D9E2F3",
};
overview.getRange("C2:C7").format.numberFormat = "#,##0";
overview.getRange("A1:E7").format.autofitColumns();
overview.getRange("B:B").format.columnWidth = 18;
overview.getRange("E:E").format.columnWidth = 32;
overview.freezePanes.freezeRows(1);
overview.showGridLines = false;

const fields = [
  ["表名", "字段名", "数据类型", "可空", "字段含义", "示例/口径"],
  ["channels", "channel_id", "VARCHAR(10)", "否", "渠道ID", "CH01"],
  ["channels", "channel_name", "VARCHAR(50)", "否", "渠道名称", "搜索广告"],
  ["channels", "channel_type", "VARCHAR(20)", "否", "渠道类型", "PAID/ORGANIC/REFERRAL"],
  ["channels", "total_spend", "DECIMAL(12,2)", "否", "观察期总投放费用", "单位：元"],
  ["courses", "course_id", "VARCHAR(10)", "否", "课程ID", "C001"],
  ["courses", "course_name", "VARCHAR(100)", "否", "课程名称", "MySQL窗口函数实战"],
  ["courses", "category", "VARCHAR(30)", "否", "课程品类", "数据分析/运营/大数据等"],
  ["courses", "difficulty", "VARCHAR(20)", "否", "课程难度", "BEGINNER/INTERMEDIATE/ADVANCED"],
  ["courses", "list_price", "DECIMAL(10,2)", "否", "课程标价", "单位：元"],
  ["users", "user_id", "VARCHAR(20)", "否", "用户ID", "本练习为简化模型，曝光时已分配"],
  ["users", "anonymous_id", "VARCHAR(20)", "否", "匿名访客ID", "用于理解注册前身份"],
  ["users", "channel_id", "VARCHAR(10)", "否", "首次获客渠道", "关联channels"],
  ["users", "exposure_time", "DATETIME", "否", "首次曝光时间", "漏斗起点"],
  ["users", "click_time", "DATETIME", "是", "首次点击时间", "未点击为空"],
  ["users", "register_time", "DATETIME", "是", "注册时间", "未注册为空"],
  ["users", "activate_time", "DATETIME", "是", "完成核心激活时间", "未激活为空"],
  ["users", "city", "VARCHAR(30)", "否", "城市", "成都等"],
  ["users", "device_type", "VARCHAR(20)", "否", "设备类型", "Android/iOS/Windows/macOS"],
  ["orders", "order_id", "VARCHAR(20)", "否", "订单ID", "O000000001"],
  ["orders", "user_id", "VARCHAR(20)", "否", "下单用户", "关联users"],
  ["orders", "course_id", "VARCHAR(10)", "否", "购买课程", "关联courses"],
  ["orders", "order_time", "DATETIME", "否", "下单时间", "用于首购、复购和实验窗口"],
  ["orders", "amount", "DECIMAL(10,2)", "否", "折扣后订单金额", "收入只统计PAID"],
  ["orders", "discount_amount", "DECIMAL(10,2)", "否", "优惠金额", "单位：元"],
  ["orders", "order_status", "VARCHAR(20)", "否", "订单状态", "PAID/REFUNDED/CANCELLED"],
  ["orders", "payment_method", "VARCHAR(20)", "否", "支付方式", "WECHAT/ALIPAY/BANK_CARD"],
  ["user_events", "event_id", "VARCHAR(20)", "否", "事件ID", "E000000001"],
  ["user_events", "user_id", "VARCHAR(20)", "否", "行为用户", "关联users"],
  ["user_events", "course_id", "VARCHAR(10)", "是", "行为涉及课程", "打开App、搜索时可为空"],
  ["user_events", "event_name", "VARCHAR(30)", "否", "事件名称", "register/activate/app_open/search/course_view/trial_start/lesson_complete/purchase"],
  ["user_events", "event_time", "DATETIME", "否", "事件时间", "用于DAU和留存"],
  ["experiment_assignments", "experiment_name", "VARCHAR(50)", "否", "实验名称", "new_course_detail_page"],
  ["experiment_assignments", "user_id", "VARCHAR(20)", "否", "实验用户", "同一实验只能进入一个组"],
  ["experiment_assignments", "group_name", "VARCHAR(20)", "否", "实验分组", "control/treatment"],
  ["experiment_assignments", "exposure_time", "DATETIME", "否", "实验曝光时间", "转化窗口从此时开始"],
];

dictionary.getRangeByIndexes(0, 0, fields.length, 6).values = fields;
dictionary.getRange("A1:F1").format = {
  fill: "#1F4E78",
  font: { bold: true, color: "#FFFFFF" },
  horizontalAlignment: "center",
};
dictionary.getRangeByIndexes(1, 0, fields.length - 1, 6).format.borders = {
  preset: "inside",
  style: "thin",
  color: "#D9E2F3",
};
dictionary.getRangeByIndexes(0, 0, fields.length, 6).format.autofitColumns();
dictionary.getRange("A:A").format.columnWidth = 25;
dictionary.getRange("B:B").format.columnWidth = 24;
dictionary.getRange("E:E").format.columnWidth = 28;
dictionary.getRange("F:F").format.columnWidth = 38;
dictionary.getRangeByIndexes(0, 0, fields.length, 6).format.wrapText = true;
dictionary.freezePanes.freezeRows(1);
dictionary.showGridLines = false;

const preview = await workbook.render({
  sheetName: "表概览",
  range: "A1:E7",
  scale: 1.5,
  format: "png",
});
await fs.writeFile(path.join(outputDir, "数据字典预览.png"), new Uint8Array(await preview.arrayBuffer()));

const inspected = await workbook.inspect({
  kind: "table",
  range: "表概览!A1:E7",
  include: "values,formulas",
  tableMaxRows: 10,
  tableMaxCols: 8,
});
console.log(inspected.ndjson);

const errors = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 100 },
  summary: "final formula error scan",
});
console.log(errors.ndjson);

const output = await SpreadsheetFile.exportXlsx(workbook);
await output.save(path.join(outputDir, "数据字典.xlsx"));
