-- ============================================================================
-- AI 心理咨询与情感陪伴助手 —— 数据库结构初始化脚本
--
-- 说明：本文件只负责建表，建库与切库请先执行下面的语句：
--   CREATE DATABASE IF NOT EXISTS emotion_companion
--     DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;
--   USE emotion_companion;
--
-- 执行方式（Windows PowerShell / macOS 相同）：
--   mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS emotion_companion DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;"
--   mysql -u root -p emotion_companion < database/init.sql
--
-- 约定：字段名小写下划线；通用字段 id / created_at / updated_at；
--       所有表使用 InnoDB + utf8mb4_general_ci；建表均带 IF NOT EXISTS，可重复执行。
-- ============================================================================

SET NAMES utf8mb4;

-- ----------------------------------------------------------------------------
-- 1. 用户表
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
  id            BIGINT       NOT NULL AUTO_INCREMENT           COMMENT '主键',
  username      VARCHAR(64)  NOT NULL                          COMMENT '登录账号',
  password_hash VARCHAR(255) NOT NULL                          COMMENT '密码哈希（bcrypt）',
  nickname      VARCHAR(64)      NULL                          COMMENT '昵称',
  email         VARCHAR(128)     NULL                          COMMENT '邮箱',
  phone         VARCHAR(32)      NULL                          COMMENT '手机号',
  role          VARCHAR(20)  NOT NULL DEFAULT 'student'        COMMENT '角色：student-学生 counselor-咨询师 admin-管理员',
  avatar        VARCHAR(255)     NULL                          COMMENT '头像地址',
  gender        SMALLINT     NOT NULL DEFAULT 0                COMMENT '性别：0-未知 1-男 2-女',
  age           INT              NULL                          COMMENT '年龄',
  status        SMALLINT     NOT NULL DEFAULT 1                COMMENT '状态：1-正常 0-禁用',
  last_login_at DATETIME         NULL                          COMMENT '最后登录时间',
  created_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  updated_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (id),
  UNIQUE KEY uq_users_username (username),
  KEY idx_users_role (role)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='用户表';

-- ----------------------------------------------------------------------------
-- 2. 咨询师档案表
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS counselors (
  id             BIGINT       NOT NULL AUTO_INCREMENT          COMMENT '主键',
  user_id        BIGINT       NOT NULL                         COMMENT '关联用户 ID（users.id）',
  real_name      VARCHAR(64)      NULL                         COMMENT '真实姓名',
  title          VARCHAR(64)      NULL                         COMMENT '职称',
  specialty      VARCHAR(255)     NULL                         COMMENT '擅长领域',
  introduction   TEXT              NULL                        COMMENT '个人简介',
  avatar         VARCHAR(255)     NULL                         COMMENT '头像地址',
  available_time VARCHAR(255)     NULL                         COMMENT '可预约时间说明',
  status         SMALLINT     NOT NULL DEFAULT 1               COMMENT '状态：1-正常 0-停用',
  created_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  updated_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (id),
  UNIQUE KEY uq_counselor_user (user_id),
  CONSTRAINT fk_counselor_user FOREIGN KEY (user_id) REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='咨询师档案表';

-- ----------------------------------------------------------------------------
-- 3. 会话表
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS conversations (
  id              BIGINT       NOT NULL AUTO_INCREMENT         COMMENT '主键',
  user_id         BIGINT       NOT NULL                        COMMENT '所属学生用户 ID（users.id）',
  counselor_id    BIGINT           NULL                        COMMENT '关联咨询师 ID（counselors.id）',
  title           VARCHAR(128) NOT NULL DEFAULT '新的对话'      COMMENT '会话标题',
  type            VARCHAR(20)  NOT NULL DEFAULT 'normal'       COMMENT '会话类型：normal-普通 crisis-危机干预',
  status          SMALLINT     NOT NULL DEFAULT 1              COMMENT '状态：1-进行中 0-已归档',
  summary         TEXT             NULL                        COMMENT '会话摘要',
  message_count   INT          NOT NULL DEFAULT 0              COMMENT '消息条数',
  last_message_at DATETIME         NULL                        COMMENT '最后一条消息时间',
  created_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  updated_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (id),
  KEY idx_conv_user (user_id),
  KEY idx_conv_last (last_message_at),
  KEY idx_conv_counselor (counselor_id),
  CONSTRAINT fk_conv_user FOREIGN KEY (user_id) REFERENCES users (id),
  CONSTRAINT fk_conv_counselor FOREIGN KEY (counselor_id) REFERENCES counselors (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='会话表';

-- ----------------------------------------------------------------------------
-- 4. 消息表
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS messages (
  id               BIGINT      NOT NULL AUTO_INCREMENT         COMMENT '主键',
  conversation_id  BIGINT      NOT NULL                        COMMENT '所属会话 ID（conversations.id）',
  role             VARCHAR(20) NOT NULL                        COMMENT '角色：user-用户 assistant-助手 system-系统',
  content          TEXT        NOT NULL                        COMMENT '消息正文',
  emotion          VARCHAR(32)     NULL                        COMMENT '情绪标签',
  risk_level       VARCHAR(20)     NULL                        COMMENT '风险等级：none/low/medium/high/critical',
  tool_calls_json  TEXT            NULL                        COMMENT '工具调用记录（JSON 字符串）',
  tokens           INT         NOT NULL DEFAULT 0              COMMENT '消耗 token 数',
  created_at       DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  updated_at       DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (id),
  KEY idx_msg_conv (conversation_id),
  CONSTRAINT fk_msg_conv FOREIGN KEY (conversation_id) REFERENCES conversations (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='会话消息表';

-- ----------------------------------------------------------------------------
-- 5. 情绪日记表
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS emotion_diaries (
  id                BIGINT       NOT NULL AUTO_INCREMENT       COMMENT '主键',
  user_id           BIGINT       NOT NULL                      COMMENT '所属用户 ID（users.id）',
  title             VARCHAR(128) NOT NULL                      COMMENT '日记标题',
  content           TEXT         NOT NULL                      COMMENT '日记正文',
  emotion_primary   VARCHAR(32)      NULL                      COMMENT '主要情绪',
  emotion_secondary VARCHAR(32)      NULL                      COMMENT '次要情绪',
  intensity         FLOAT        NOT NULL DEFAULT 0.5          COMMENT '情绪强度（0-1）',
  stress_source     VARCHAR(64)      NULL                      COMMENT '压力来源',
  support_need      VARCHAR(64)      NULL                      COMMENT '希望获得的帮助',
  trigger_event     VARCHAR(255)     NULL                      COMMENT '触发事件',
  tags              VARCHAR(255)     NULL                      COMMENT '标签，逗号分隔',
  diary_date        DATE         NOT NULL                      COMMENT '日记归属日期',
  created_at        DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  updated_at        DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (id),
  KEY idx_diary_user_date (user_id, diary_date),
  CONSTRAINT fk_diary_user FOREIGN KEY (user_id) REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='情绪日记表';

-- ----------------------------------------------------------------------------
-- 6. 情绪记录表（AI 与日记分析的统一沉淀）
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS emotion_records (
  id              BIGINT      NOT NULL AUTO_INCREMENT          COMMENT '主键',
  user_id         BIGINT      NOT NULL                         COMMENT '所属用户 ID（users.id）',
  diary_id        BIGINT          NULL                         COMMENT '来源日记 ID（emotion_diaries.id）',
  conversation_id BIGINT          NULL                         COMMENT '来源会话 ID（conversations.id）',
  message_id      BIGINT          NULL                         COMMENT '来源消息 ID（messages.id）',
  emotion         VARCHAR(32) NOT NULL                         COMMENT '情绪标签',
  intensity       FLOAT       NOT NULL DEFAULT 0.5             COMMENT '情绪强度（0-1）',
  stress_source   VARCHAR(64)     NULL                         COMMENT '压力来源',
  support_need    VARCHAR(64)     NULL                         COMMENT '希望获得的帮助',
  source          VARCHAR(20) NOT NULL DEFAULT 'chat'          COMMENT '来源：chat-对话 diary-日记 exercise-练习 manual-手动',
  recorded_at     DATETIME    NOT NULL                         COMMENT '记录时间',
  created_at      DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  updated_at      DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (id),
  KEY idx_emotion_user_time (user_id, recorded_at),
  KEY idx_emotion_emotion (emotion),
  CONSTRAINT fk_emotion_user FOREIGN KEY (user_id) REFERENCES users (id),
  CONSTRAINT fk_emotion_diary FOREIGN KEY (diary_id) REFERENCES emotion_diaries (id) ON DELETE SET NULL,
  CONSTRAINT fk_emotion_conv FOREIGN KEY (conversation_id) REFERENCES conversations (id) ON DELETE SET NULL,
  CONSTRAINT fk_emotion_msg FOREIGN KEY (message_id) REFERENCES messages (id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='情绪记录表';

-- ----------------------------------------------------------------------------
-- 7. 心理资源表
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS resources (
  id         BIGINT       NOT NULL AUTO_INCREMENT              COMMENT '主键',
  title      VARCHAR(128) NOT NULL                             COMMENT '资源标题',
  category   VARCHAR(32)      NULL                             COMMENT '分类：情绪调节/压力管理/人际关系/睡眠改善/危机干预/自我成长等',
  type       VARCHAR(20)  NOT NULL DEFAULT 'article'           COMMENT '类型：article-图文 video-视频 audio-音频 exercise-练习',
  summary    VARCHAR(255)     NULL                             COMMENT '摘要',
  content    TEXT             NULL                             COMMENT '正文内容',
  cover_url  VARCHAR(255)     NULL                             COMMENT '封面图地址',
  url        VARCHAR(255)     NULL                             COMMENT '外部链接',
  duration   INT          NOT NULL DEFAULT 0                   COMMENT '时长（秒）',
  tags       VARCHAR(255)     NULL                             COMMENT '标签，逗号分隔',
  view_count INT          NOT NULL DEFAULT 0                   COMMENT '浏览次数',
  status     SMALLINT     NOT NULL DEFAULT 1                   COMMENT '状态：1-已上架 0-已下架',
  created_at DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP   COMMENT '创建时间',
  updated_at DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (id),
  KEY idx_res_category (category)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='心理资源表';

-- ----------------------------------------------------------------------------
-- 8. 心理练习记录表
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS exercise_records (
  id               BIGINT      NOT NULL AUTO_INCREMENT         COMMENT '主键',
  user_id          BIGINT      NOT NULL                        COMMENT '所属用户 ID（users.id）',
  exercise_type    VARCHAR(32) NOT NULL                        COMMENT '练习类型：breathing-呼吸 grounding-着陆 meditation-冥想 等',
  duration_seconds INT         NOT NULL DEFAULT 0              COMMENT '练习时长（秒）',
  completed        SMALLINT    NOT NULL DEFAULT 1               COMMENT '是否完成：1-完成 0-中断',
  feeling_before   SMALLINT        NULL                        COMMENT '练习前感受评分（1-5）',
  feeling_after    SMALLINT        NULL                        COMMENT '练习后感受评分（1-5）',
  remark           VARCHAR(255)    NULL                        COMMENT '备注',
  started_at       DATETIME        NULL                        COMMENT '开始时间',
  finished_at      DATETIME        NULL                        COMMENT '结束时间',
  created_at       DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  updated_at       DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (id),
  KEY idx_exercise_user (user_id),
  CONSTRAINT fk_exercise_user FOREIGN KEY (user_id) REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='心理练习记录表';

-- ----------------------------------------------------------------------------
-- 9. 收藏表
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS favorites (
  id          BIGINT       NOT NULL AUTO_INCREMENT             COMMENT '主键',
  user_id     BIGINT       NOT NULL                            COMMENT '所属用户 ID（users.id）',
  target_type VARCHAR(20)  NOT NULL                            COMMENT '收藏对象类型：resource-资源 message-消息 diary-日记',
  target_id   BIGINT       NOT NULL                            COMMENT '收藏对象 ID',
  title       VARCHAR(128)     NULL                            COMMENT '冗余标题，便于列表展示',
  content     TEXT             NULL                            COMMENT '冗余内容快照',
  remark      VARCHAR(255)     NULL                            COMMENT '个人备注',
  created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP   COMMENT '创建时间',
  updated_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (id),
  UNIQUE KEY uq_favorite_target (user_id, target_type, target_id),
  CONSTRAINT fk_favorite_user FOREIGN KEY (user_id) REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='收藏表';

-- ----------------------------------------------------------------------------
-- 10. 提醒表
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS reminders (
  id          BIGINT       NOT NULL AUTO_INCREMENT             COMMENT '主键',
  user_id     BIGINT       NOT NULL                            COMMENT '所属用户 ID（users.id）',
  title       VARCHAR(128) NOT NULL                            COMMENT '提醒标题',
  content     VARCHAR(255)     NULL                            COMMENT '提醒内容',
  remind_type VARCHAR(20)  NOT NULL DEFAULT 'exercise'         COMMENT '提醒类型：exercise-练习 diary-写日记',
  remind_at   DATETIME     NOT NULL                            COMMENT '提醒时间',
  repeat_rule VARCHAR(32)  NOT NULL DEFAULT 'none'             COMMENT '重复规则：none/daily/weekly',
  status      VARCHAR(20)  NOT NULL DEFAULT 'pending'          COMMENT '状态：pending-待提醒 done-已完成',
  created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP   COMMENT '创建时间',
  updated_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (id),
  KEY idx_reminder_user_time (user_id, remind_at),
  CONSTRAINT fk_reminder_user FOREIGN KEY (user_id) REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='提醒表';

-- ----------------------------------------------------------------------------
-- 11. 知识文档表
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS knowledge_documents (
  id         BIGINT       NOT NULL AUTO_INCREMENT              COMMENT '主键',
  title      VARCHAR(128) NOT NULL                             COMMENT '文档标题',
  source     VARCHAR(255) NOT NULL                             COMMENT '文件相对路径或来源标识',
  category   VARCHAR(32)  NOT NULL DEFAULT 'general'           COMMENT '分类：general/cbt/crisis 等',
  status     VARCHAR(20)  NOT NULL DEFAULT 'ready'             COMMENT '状态：ready-已就绪 processing-处理中 failed-失败',
  created_at DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP   COMMENT '创建时间',
  PRIMARY KEY (id),
  UNIQUE KEY uq_know_source (source)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='知识文档表';

-- ----------------------------------------------------------------------------
-- 12. 知识切片表
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS knowledge_chunks (
  id             BIGINT   NOT NULL AUTO_INCREMENT              COMMENT '主键',
  document_id    BIGINT   NOT NULL                             COMMENT '所属文档 ID（knowledge_documents.id）',
  chunk_index    INT      NOT NULL DEFAULT 0                   COMMENT '切片序号，从 0 开始',
  content        TEXT     NOT NULL                             COMMENT '切片文本',
  embedding_json TEXT         NULL                             COMMENT '向量（JSON 数组字符串）',
  created_at     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP   COMMENT '创建时间',
  PRIMARY KEY (id),
  KEY idx_chunk_doc (document_id),
  CONSTRAINT fk_chunk_doc FOREIGN KEY (document_id) REFERENCES knowledge_documents (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='知识切片表';
