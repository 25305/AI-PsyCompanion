-- ============================================================================
-- AI 心理咨询与情感陪伴助手 —— 示例种子数据
--
-- 前提：已执行 database/init.sql 完成建表
-- 执行：mysql -u root -p emotion_companion < database/seed.sql
--
-- 可重复执行：全部使用 INSERT ... ON DUPLICATE KEY UPDATE，
-- 按主键 / username / source 判重，不会产生重复数据。
--
-- 账号说明（占位 bcrypt 哈希，仅用于本地开发与演示）：
--   admin       / admin123456   管理员
--   counselor01 / 123456        咨询师
--   counselor02 / 123456        咨询师
--   student01   / 123456        学生
--   student02   / 123456        学生
--   student03   / 123456        学生
--   ⚠ 下方 password_hash 为固定占位串，无法用于真实登录；
--     请执行 `python -m scripts.seed_db` 生成可用的 bcrypt 哈希后覆盖。
--
-- 数据均为虚构示例，不包含任何真实个人信息。
-- ============================================================================

SET NAMES utf8mb4;

-- ----------------------------------------------------------------------------
-- 用户：1 名管理员 + 2 名咨询师 + 3 名学生
-- ----------------------------------------------------------------------------
INSERT INTO users (id, username, password_hash, nickname, email, phone, role, gender, age, status)
VALUES
  (1, 'admin',       '$2b$12$abcdefghijklmnopqrstuv0123456789abcdefghijklmnopqrstu', '系统管理员', 'admin@example.com',      NULL, 'admin',     0, NULL, 1),
  (2, 'counselor01', '$2b$12$abcdefghijklmnopqrstuv0123456789abcdefghijklmnopqrstu', '林老师',     'counselor01@example.com', NULL, 'counselor', 2, 35,   1),
  (3, 'counselor02', '$2b$12$abcdefghijklmnopqrstuv0123456789abcdefghijklmnopqrstu', '陈老师',     'counselor02@example.com', NULL, 'counselor', 1, 41,   1),
  (4, 'student01',   '$2b$12$abcdefghijklmnopqrstuv0123456789abcdefghijklmnopqrstu', '小夏',       'student01@example.com',   NULL, 'student',   2, 20,   1),
  (5, 'student02',   '$2b$12$abcdefghijklmnopqrstuv0123456789abcdefghijklmnopqrstu', '小舟',       'student02@example.com',   NULL, 'student',   1, 22,   1),
  (6, 'student03',   '$2b$12$abcdefghijklmnopqrstuv0123456789abcdefghijklmnopqrstu', '小满',       'student03@example.com',   NULL, 'student',   2, 19,   1)
ON DUPLICATE KEY UPDATE
  nickname = VALUES(nickname),
  role     = VALUES(role),
  status   = VALUES(status);

-- ----------------------------------------------------------------------------
-- 咨询师档案
-- ----------------------------------------------------------------------------
INSERT INTO counselors (id, user_id, real_name, title, specialty, introduction, available_time, status)
VALUES
  (1, 2, '林老师', '国家二级心理咨询师',
   '考试焦虑、人际交往、情绪调节',
   '从业 8 年，擅长认知行为疗法，累计个体咨询时长 2000 小时以上，风格温和稳定。',
   '周一至周五 14:00-18:00', 1),
  (2, 3, '陈老师', '心理健康教育讲师',
   '压力管理、睡眠困扰、自我认同',
   '高校心理健康中心专职教师，关注学生成长性议题，擅长正念与放松训练指导。',
   '周二、周四 09:00-12:00', 1)
ON DUPLICATE KEY UPDATE
  real_name      = VALUES(real_name),
  specialty      = VALUES(specialty),
  introduction   = VALUES(introduction),
  available_time = VALUES(available_time),
  status         = VALUES(status);

-- ----------------------------------------------------------------------------
-- 心理资源
-- ----------------------------------------------------------------------------
INSERT INTO resources (id, title, category, type, summary, content, duration, tags, view_count, status)
VALUES
  (1, '考前焦虑的五种自我调节方法', '情绪调节', 'article',
   '从呼吸、认知重评到行为激活，帮助你缓解考前紧张。',
   '一、4-7-8 呼吸法：吸气 4 秒、屏息 7 秒、呼气 8 秒，重复 5 轮。\n二、认知重评：把"我必须考好"改为"我会尽力准备"。\n三、行为激活：把复习任务拆成 25 分钟的小块。\n四、身体放松：肩颈拉伸 3 分钟。\n五、睡眠保障：固定作息，睡前 1 小时远离屏幕。',
   0, '焦虑,考试,呼吸法', 128, 1),
  (2, '三分钟呼吸空间练习', '压力管理', 'audio',
   '正念减压中的经典短练习，随时随地可用。',
   '第 1 分钟：觉察当下的想法与身体感受；第 2 分钟：把注意力集中到呼吸；第 3 分钟：把觉察扩展到全身。',
   180, '正念,呼吸,放松', 264, 1),
  (3, '如何与室友沟通生活习惯差异', '人际关系', 'article',
   '用"我信息"表达需求，减少冲突升级。',
   '1. 描述事实而非评价：把"你太吵了"换成"晚上 12 点后音响声比较大"。\n2. 表达感受：我很难入睡。\n3. 提出具体请求：能否戴耳机或把音量调小。\n4. 共同约定：一起制定作息与卫生值日表。',
   0, '沟通,宿舍,冲突', 96, 1),
  (4, '改善睡眠的睡前routine', '睡眠改善', 'article',
   '建立稳定的睡前程序，帮助身体进入休息状态。',
   '睡前 1 小时：调暗灯光；睡前 30 分钟：写下明天的待办，把担心的事"寄存"到纸上；睡前 10 分钟：做 10 次缓慢腹式呼吸。躺下 20 分钟睡不着就先离开床，做安静的事再回来。',
   0, '睡眠,作息,睡前', 187, 1),
  (5, '当身边同学出现危机信号时该怎么做', '危机干预', 'article',
   '识别求助信号，及时转介专业人员。',
   '值得警惕的信号：谈及死亡或告别、情绪突然极度平静、赠送贵重物品、明显的社会退缩。\n你可以做的：认真倾听、不评判、不保密承诺、陪同联系辅导员或心理中心、必要时拨打心理援助热线。',
   0, '危机,求助,转介', 75, 1),
  (6, '每天十分钟自我关怀练习', '自我成长', 'exercise',
   '用自我关怀日记培养稳定的内在支持。',
   '每天睡前回答三个问题：今天我做对了什么？我今天感受到的情绪是什么？如果好朋友遇到同样的事，我会对他说什么？把答案写下来，不需要评判好坏。',
   600, '自我关怀,日记,情绪', 143, 1)
ON DUPLICATE KEY UPDATE
  title    = VALUES(title),
  category = VALUES(category),
  summary  = VALUES(summary),
  content  = VALUES(content),
  status   = VALUES(status);

-- ----------------------------------------------------------------------------
-- 知识库文档与切片（embedding_json 留空，由 scripts/rebuild_knowledge_index.py 重新向量化）
-- ----------------------------------------------------------------------------
INSERT INTO knowledge_documents (id, title, source, category, status)
VALUES
  (1, '认知行为疗法基础科普', 'knowledge/raw/cbt_basics.md',   'cbt',      'ready'),
  (2, '大学生常见压力与应对', 'knowledge/raw/stress_guide.md', 'general',  'ready'),
  (3, '心理危机识别与转介指南', 'knowledge/raw/crisis_guide.md', 'crisis', 'ready')
ON DUPLICATE KEY UPDATE
  title    = VALUES(title),
  category = VALUES(category),
  status   = VALUES(status);

INSERT INTO knowledge_chunks (id, document_id, chunk_index, content, embedding_json)
VALUES
  (1, 1, 0, '认知行为疗法（CBT）认为，影响情绪的不是事件本身，而是我们对事件的解释。识别自动化思维是第一步。', NULL),
  (2, 1, 1, '常见的认知歪曲包括：非黑即白、灾难化、以偏概全、应该式思维。可以用三栏表记录情境、想法与证据。', '[]'),
  (3, 2, 0, '大学生的主要压力来源包括学业负担、人际关系、未来就业与家庭期待，压力过载时会出现失眠、注意力下降等信号。', NULL),
  (4, 2, 1, '应对压力的有效方式：规律运动、社会支持、任务分解、正念放松；避免用熬夜与逃避来缓解焦虑。', '[]'),
  (5, 3, 0, '危机干预的第一原则是安全优先。发现自伤自杀念头时，应立即联系学校心理中心或拨打心理援助热线。', NULL),
  (6, 3, 1, '转介流程：倾听陪伴 → 评估风险 → 告知保密例外 → 陪同联系辅导员或专业机构 → 后续跟进。', '[]')
ON DUPLICATE KEY UPDATE
  content        = VALUES(content),
  embedding_json = VALUES(embedding_json);

-- ----------------------------------------------------------------------------
-- 情绪日记示例
-- ----------------------------------------------------------------------------
INSERT INTO emotion_diaries
  (id, user_id, title, content, emotion_primary, emotion_secondary, intensity, stress_source,
   support_need, trigger_event, tags, diary_date)
VALUES
  (1, 4, '期末复习有点顶不住', '今天连续复习了六个小时，越看书越慌，晚上还失眠了。', '焦虑', '疲惫', 0.72,
   '学业压力', '情绪疏导', '期末考试临近', '考试,失眠', '2026-12-10'),
  (2, 5, '和室友聊开了', '把心里的不舒服说出来后，关系好像缓和了一些，晚上睡得很安稳。', '平静', '轻松', 0.35,
   '人际关系', '沟通建议', '宿舍作息冲突', '室友,沟通', '2026-12-11'),
  (3, 6, '一个人待着也挺好', '周末没有出门，看书、散步，觉得独处也没有那么难熬。', '平静', NULL, 0.45,
   NULL, '自我探索', NULL, '独处', '2026-12-12')
ON DUPLICATE KEY UPDATE
  content         = VALUES(content),
  emotion_primary = VALUES(emotion_primary),
  intensity       = VALUES(intensity);

-- ----------------------------------------------------------------------------
-- 情绪记录示例
-- ----------------------------------------------------------------------------
INSERT INTO emotion_records
  (id, user_id, diary_id, conversation_id, message_id, emotion, intensity, stress_source, support_need, source, recorded_at)
VALUES
  (1, 4, 1,    NULL, NULL, '焦虑', 0.72, '学业压力', '情绪疏导', 'diary', '2026-12-10 22:10:00'),
  (2, 5, 2,    NULL, NULL, '平静', 0.35, '人际关系', '沟通建议', 'diary', '2026-12-11 21:30:00'),
  (3, 6, 3,    NULL, NULL, '平静', 0.45, NULL,       '自我探索', 'diary', '2026-12-12 20:05:00'),
  (4, 4, NULL, NULL, NULL, '焦虑', 0.65, '学业压力', '情绪疏导', 'chat',  '2026-12-13 10:20:00'),
  (5, 5, NULL, NULL, NULL, '低落', 0.55, '人际冲突', '倾听陪伴', 'chat',  '2026-12-13 19:45:00')
ON DUPLICATE KEY UPDATE
  emotion     = VALUES(emotion),
  intensity   = VALUES(intensity),
  recorded_at = VALUES(recorded_at);

-- ----------------------------------------------------------------------------
-- 提醒示例
-- ----------------------------------------------------------------------------
INSERT INTO reminders (id, user_id, title, content, remind_type, remind_at, repeat_rule, status)
VALUES
  (1, 4, '睡前写情绪日记', '记录今天最强烈的一种情绪', 'diary',    '2026-12-16 22:00:00', 'daily',  'pending'),
  (2, 5, '做三分钟呼吸练习', '感到紧张时使用呼吸空间练习', 'exercise', '2026-12-16 08:30:00', 'daily',  'pending'),
  (3, 6, '周三线上团体辅导', '心理中心团体活动，记得提前十分钟进入会议', 'exercise', '2026-12-17 19:00:00', 'weekly', 'pending')
ON DUPLICATE KEY UPDATE
  title     = VALUES(title),
  content   = VALUES(content),
  remind_at = VALUES(remind_at),
  status    = VALUES(status);
