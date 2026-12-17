-- =====================================================================
-- 《AI心理咨询与情感陪伴助手》种子数据脚本(任务 3-02),可重复执行
-- 测试账号:
--   管理员  admin  / Admin@123
--   用户    alice  / Alice@123(小爱,主要测试数据)
--   用户    bob    / Bob@123(小博)
--   咨询师  chen   / Chen@123(陈老师)
-- 知识文档种子数据见 seed_knowledge.sql(执行后需运行入库脚本切片向量化)
-- 执行方式:mysql -u root -p < sql/seed.sql
-- =====================================================================

USE psy_assistant;
SET NAMES utf8mb4;

-- 用户
INSERT IGNORE INTO users (id, username, password_hash, nickname, role) VALUES
(1, 'admin', '$2b$12$eJPkM4MXmVfhuthqs5v.VOnoJyy5iT8nG/5QaLub/pVdG3kA/kxEK', '管理员', 'admin'),
(2, 'alice', '$2b$12$J9dKIxDl7CYfQVlJsMWeW.baC11Ip.JWSIqmFVvaPUD60/p7D43LC', '小爱', 'user'),
(3, 'bob',   '$2b$12$Sw4xeJc1yilZl.1pgYG/SetCw4EhWqPACNFww0kkbA2KZXXjzTZfu', '小博', 'user'),
(4, 'chen',  '$2b$12$uaLjR9Z7PcmFdXfU1YW9Ye9NFp.qiFsMnxmlRqVxtTEgPgzS2qXr.', '陈老师', 'counselor');

-- 咨询师
INSERT IGNORE INTO counselors (id, user_id, real_name, title, specialty, intro) VALUES
(1, 4, '陈静', '心理咨询师', '情绪管理、人际关系、考试焦虑',
 '国家二级心理咨询师,从事高校心理健康教育与咨询工作 8 年,擅长认知行为取向的短程咨询。');

-- 心理资源
INSERT IGNORE INTO psych_resources (id, title, category, content, status) VALUES
(1, '认识你的情绪——情绪管理入门', '科普文章', '情绪是我们对内外刺激的自然反应,本身没有好坏之分。管理情绪的第一步是觉察:给情绪命名,定位它在身体上的感受,记录触发情境。第二步是接纳:允许情绪存在而不评判自己。第三步是选择行动:深呼吸、离开现场、与人倾诉、运动等。长期来看,规律作息、适量运动和正念练习都有助于提升情绪稳定性。', 1),
(2, '校园心理咨询预约指南', '科普文章', '本校心理健康教育与咨询中心面向全体在校生提供免费咨询服务。预约方式:1) 现场预约,工作时间到学生活动中心 3 楼 305 室登记;2) 电话预约 0351-XXXXXXX;3) 线上预约,通过校园公众号"心理健康服务"菜单进入。一般 1-3 个工作日内安排首次会谈,紧急情况可直接说明,当天安排。', 1),
(3, '正念冥想引导音频(15 分钟)', '音频', '', 1),
(4, '渐进式肌肉放松跟练视频', '视频', '', 1),
(5, '考试焦虑自助手册', '自助练习', '考试焦虑是常见现象,适度的紧张有助于发挥,过度则影响表现。自助方法:1) 提前 3 周制定复习计划,把大目标拆成每日小任务;2) 考前 48 小时保持作息规律,不熬夜突击;3) 考试当天提前到考场,做 3 轮 478 呼吸;4) 试卷到手先浏览全卷,从最有把握的题做起;5) 每科考完不反复对答案,及时切换到下一科。若焦虑严重影响睡眠和考试发挥,建议预约心理咨询。', 1),
(6, '情绪日记模板与示例', '自助练习', '情绪日记是觉察情绪的有效工具,建议每天睡前写 10 分钟。模板:1) 事件:今天发生了什么(客观描述);2) 情绪:当时有什么情绪,强度 1-10 分;3) 想法:当时脑海里闪过什么念头;4) 身体反应:心跳、呼吸、肌肉等感受;5) 应对:我做了什么,效果如何;6) 复盘:如果再来一次,我会怎么做。示例:事件:小组展示被老师指出问题。情绪:尴尬 7 分、挫败 6 分。想法:"我做得太差了,大家都会看不起我"。身体:脸红、心跳加快。应对:当场道歉并记录修改意见。复盘:把老师的反馈当作改进清单,而不是对我这个人的否定。', 1),
(7, '心理自助书单推荐', '科普文章', '推荐书目:1)《蛤蟆先生去看心理医生》罗伯特·戴博德,用童话形式讲解心理咨询的过程;2)《被讨厌的勇气》岸见一郎,介绍阿德勒心理学的行动视角;3)《非暴力沟通》马歇尔·卢森堡,提供实用的沟通框架;4)《当下的力量》埃克哈特·托利,讲解如何安住当下;5)《也许你该找个人聊聊》洛莉·戈特利布,咨询师与来访者的双视角故事。阅读自助书籍可以帮助理解自己,但不能替代专业咨询。', 1),
(8, '焦虑自评量表(SAS)使用说明', '量表', '焦虑自评量表(SAS)用于初步了解近一周的焦虑程度,共 20 题,每题按 1-4 分计。使用说明:1) 请按最近一周的实际情况作答,不要反复琢磨;2) 标准分 = 总分 × 1.25,取整数;3) 标准分 50-59 为轻度焦虑,60-69 为中度,70 以上为重度;4) 量表结果仅作参考,不能作为诊断依据,持续高分建议预约心理咨询中心做专业评估。', 1);

-- 情绪日记(alice,近 8 周分布,供统计趋势图演示)
INSERT IGNORE INTO mood_diaries (id, user_id, title, content, mood_type, mood_intensity, weather, created_at) VALUES
(1, 2, '开学第三周的疲惫', '课程作业堆在一起,连续两天熬夜到一点,今天上课完全听不进去。', 'tired', 8, '阴', NOW() - INTERVAL 52 DAY),
(2, 2, '小组合作顺利', '项目汇报顺利完成,组员都很配合,老师给了不错的评价。', 'happy', 7, '晴', NOW() - INTERVAL 45 DAY),
(3, 2, '和老朋友通电话', '聊了一个小时,说了最近的烦恼,感觉被理解了。', 'calm', 5, '晴', NOW() - INTERVAL 38 DAY),
(4, 2, '期中考试前', '下周两门考试,还有两章没复习完,一坐下就心慌。', 'anxious', 8, '多云', NOW() - INTERVAL 31 DAY),
(5, 2, '和室友闹矛盾', '因为值日的事情拌了几句嘴,宿舍气氛很僵,有点难受。', 'angry', 6, '阴', NOW() - INTERVAL 24 DAY),
(6, 2, '考完试放松', '期中成绩出来了,比预想的好,晚上和朋友吃了顿好的。', 'happy', 8, '晴', NOW() - INTERVAL 17 DAY),
(7, 2, '想家', '晚上刷到家里的照片,突然很想哭,觉得自己在学校很孤单。', 'sad', 7, '雨', NOW() - INTERVAL 10 DAY),
(8, 2, '失眠', '躺在床上翻来覆去睡不着,脑子里的念头停不下来,越躺越清醒。', 'anxious', 7, '阴', NOW() - INTERVAL 6 DAY),
(9, 2, '坚持晨跑一周', '按计划跑了一周,虽然累但精神好了很多,继续坚持。', 'calm', 6, '晴', NOW() - INTERVAL 3 DAY),
(10, 2, '今天的心情', '作业完成得比较顺利,晚上做了 15 分钟正念冥想,入睡快多了。', 'happy', 6, '晴', NOW() - INTERVAL 1 DAY);

-- 情绪记录(快速打卡)
INSERT IGNORE INTO mood_records (id, user_id, mood_type, mood_intensity, note, recorded_at) VALUES
(1, 2, 'anxious', 6, '早上起来有点心慌', NOW() - INTERVAL 12 DAY),
(2, 2, 'calm', 3, '午休后状态平稳', NOW() - INTERVAL 12 DAY),
(3, 2, 'tired', 7, '晚上很累但睡不着', NOW() - INTERVAL 8 DAY),
(4, 2, 'happy', 7, '收到家里的包裹', NOW() - INTERVAL 5 DAY),
(5, 2, 'sad', 5, '想起一些不开心的事', NOW() - INTERVAL 4 DAY),
(6, 2, 'calm', 4, '冥想后平静下来', NOW() - INTERVAL 2 DAY);

-- 会话
INSERT IGNORE INTO sessions (id, user_id, title, session_type, counselor_id, status) VALUES
(1, 2, '聊聊最近的焦虑', 'chat', NULL, 1),
(2, 2, '睡眠问题求助', 'chat', NULL, 1),
(3, 3, '咨询预约沟通', 'counseling', 1, 1);

-- 消息
INSERT IGNORE INTO messages (id, session_id, user_id, role, content, referenced_chunks) VALUES
(1, 1, 2, 'user', '最近总是心慌、坐立不安,晚上也睡不好,我是不是得了焦虑症?', NULL),
(2, 1, 2, 'assistant', '根据心理知识库,关于焦虑情绪的内容如下……(示例回复,正式回复由 /chat 接口生成)', NULL),
(3, 2, 2, 'user', '有什么办法能让我快点入睡?', NULL),
(4, 2, 2, 'assistant', '可以试试 478 呼吸法和渐进式肌肉放松……(示例回复)', NULL),
(5, 3, 3, 'user', '老师您好,我想预约咨询,最近压力很大。', NULL),
(6, 3, 4, 'assistant', '同学你好,可以通过公众号"心理健康服务"或到学生活动中心 305 室预约。', NULL);

-- 收藏
INSERT IGNORE INTO favorites (id, user_id, favorite_type, target_id) VALUES
(1, 2, 'message', 2),
(2, 2, 'resource', 1);

-- 提醒
INSERT IGNORE INTO reminders (id, user_id, title, remind_at, repeat_type, status) VALUES
(1, 2, '晚上 23:00 前睡觉', DATE_ADD(NOW(), INTERVAL 1 DAY), 'daily', 1),
(2, 2, '做 15 分钟正念练习', DATE_ADD(NOW(), INTERVAL 2 DAY), 'none', 1);

-- 练习记录
INSERT IGNORE INTO exercise_records (id, user_id, resource_id, exercise_type, duration_minutes, done_at, note) VALUES
(1, 2, 3, '正念冥想', 15, NOW() - INTERVAL 3 DAY, '睡前练习,入睡明显变快'),
(2, 2, NULL, '呼吸练习', 5, NOW() - INTERVAL 1 DAY, '考试前用了 478 呼吸,紧张缓解不少');
