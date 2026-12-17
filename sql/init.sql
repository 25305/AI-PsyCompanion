-- =====================================================================
-- 《AI心理咨询与情感陪伴助手》数据库初始化脚本(任务 3-01/3-02)
-- MySQL 8.0,统一 utf8mb4 字符集;可重复执行不报错(IF NOT EXISTS)
-- 执行方式:mysql -u root -p < sql/init.sql
-- =====================================================================

CREATE DATABASE IF NOT EXISTS psy_assistant DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE psy_assistant;
SET NAMES utf8mb4;
SET time_zone = '+08:00';  -- 时间字段统一存东八区时间

-- 用户表
CREATE TABLE IF NOT EXISTS users (
    id            BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
    username      VARCHAR(50)  NOT NULL COMMENT '用户名(唯一)',
    password_hash VARCHAR(255) NOT NULL COMMENT 'bcrypt 加盐哈希',
    nickname      VARCHAR(50)  NOT NULL DEFAULT '' COMMENT '昵称',
    avatar        VARCHAR(255)          DEFAULT NULL COMMENT '头像地址',
    role          VARCHAR(20)  NOT NULL DEFAULT 'user' COMMENT '角色: user/counselor/admin',
    status        TINYINT      NOT NULL DEFAULT 1 COMMENT '1 正常 / 0 禁用',
    created_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间(东八区)',
    updated_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uk_users_username (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户';

-- 咨询师表
CREATE TABLE IF NOT EXISTS counselors (
    id         BIGINT       NOT NULL AUTO_INCREMENT,
    user_id    BIGINT       NOT NULL COMMENT '关联用户',
    real_name  VARCHAR(50)  NOT NULL COMMENT '真实姓名',
    title      VARCHAR(50)  NOT NULL DEFAULT '心理咨询师',
    specialty  VARCHAR(200) NOT NULL DEFAULT '' COMMENT '擅长领域',
    intro      TEXT         NULL COMMENT '简介',
    status     TINYINT      NOT NULL DEFAULT 1,
    created_at DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uk_counselors_user (user_id),
    CONSTRAINT fk_counselors_user FOREIGN KEY (user_id) REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='咨询师';

-- 会话表
CREATE TABLE IF NOT EXISTS sessions (
    id           BIGINT      NOT NULL AUTO_INCREMENT,
    user_id      BIGINT      NOT NULL COMMENT '所属用户',
    title        VARCHAR(100) NOT NULL DEFAULT '新的对话',
    session_type VARCHAR(20) NOT NULL DEFAULT 'chat' COMMENT 'chat/counseling',
    counselor_id BIGINT               DEFAULT NULL COMMENT '咨询会话的咨询师',
    status       TINYINT     NOT NULL DEFAULT 1 COMMENT '1 进行中 / 0 已结束',
    created_at   DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at   DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_sessions_user_time (user_id, created_at),
    CONSTRAINT fk_sessions_user FOREIGN KEY (user_id) REFERENCES users (id),
    CONSTRAINT fk_sessions_counselor FOREIGN KEY (counselor_id) REFERENCES counselors (id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='会话';

-- 消息表
CREATE TABLE IF NOT EXISTS messages (
    id                BIGINT      NOT NULL AUTO_INCREMENT,
    session_id        BIGINT      NOT NULL,
    user_id           BIGINT      NOT NULL,
    role              VARCHAR(20) NOT NULL COMMENT 'user/assistant',
    content           TEXT        NOT NULL,
    content_type      VARCHAR(20) NOT NULL DEFAULT 'text',
    referenced_chunks JSON        NULL COMMENT '引用的知识片段 [{title, source, score}]',
    created_at        DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_messages_session_time (session_id, created_at),
    CONSTRAINT fk_messages_session FOREIGN KEY (session_id) REFERENCES sessions (id) ON DELETE CASCADE,
    CONSTRAINT fk_messages_user FOREIGN KEY (user_id) REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='消息';

-- 情绪日记表
CREATE TABLE IF NOT EXISTS mood_diaries (
    id             BIGINT      NOT NULL AUTO_INCREMENT,
    user_id        BIGINT      NOT NULL,
    title          VARCHAR(100) NOT NULL DEFAULT '',
    content        TEXT        NOT NULL,
    mood_type      VARCHAR(20) NOT NULL COMMENT 'happy/calm/sad/anxious/angry/tired',
    mood_intensity TINYINT     NOT NULL COMMENT '情绪强度 1-10',
    weather        VARCHAR(20) NULL,
    created_at     DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at     DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_diaries_user_time (user_id, created_at),
    KEY idx_diaries_user_mood (user_id, mood_type),
    CONSTRAINT fk_diaries_user FOREIGN KEY (user_id) REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='情绪日记';

-- 情绪记录表(快速打卡)
CREATE TABLE IF NOT EXISTS mood_records (
    id             BIGINT       NOT NULL AUTO_INCREMENT,
    user_id        BIGINT       NOT NULL,
    mood_type      VARCHAR(20)  NOT NULL,
    mood_intensity TINYINT      NOT NULL,
    note           VARCHAR(255) NOT NULL DEFAULT '',
    recorded_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '记录时间(东八区)',
    created_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_mood_records_user_time (user_id, recorded_at),
    CONSTRAINT fk_mood_records_user FOREIGN KEY (user_id) REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='情绪记录';

-- 心理资源表
CREATE TABLE IF NOT EXISTS psych_resources (
    id         BIGINT       NOT NULL AUTO_INCREMENT,
    title      VARCHAR(200) NOT NULL,
    category   VARCHAR(50)  NOT NULL COMMENT '科普文章/音频/视频/自助练习',
    content    TEXT         NULL,
    cover      VARCHAR(255) NULL,
    status     TINYINT      NOT NULL DEFAULT 1 COMMENT '1 上架 / 0 下架',
    view_count INT          NOT NULL DEFAULT 0,
    created_at DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_resources_category (category, status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='心理资源';

-- 练习记录表
CREATE TABLE IF NOT EXISTS exercise_records (
    id               BIGINT      NOT NULL AUTO_INCREMENT,
    user_id          BIGINT      NOT NULL,
    resource_id      BIGINT      NULL COMMENT '关联心理资源(可空)',
    exercise_type    VARCHAR(50) NOT NULL COMMENT '呼吸练习/正念冥想/肌肉放松/情绪日记',
    duration_minutes SMALLINT    NOT NULL DEFAULT 0,
    done_at          DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    note             VARCHAR(255) NOT NULL DEFAULT '',
    created_at       DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_exercise_records_user (user_id, done_at),
    CONSTRAINT fk_exercise_user FOREIGN KEY (user_id) REFERENCES users (id),
    CONSTRAINT fk_exercise_resource FOREIGN KEY (resource_id) REFERENCES psych_resources (id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='练习记录';

-- 收藏表
CREATE TABLE IF NOT EXISTS favorites (
    id            BIGINT      NOT NULL AUTO_INCREMENT,
    user_id       BIGINT      NOT NULL,
    favorite_type VARCHAR(20) NOT NULL COMMENT 'message(回复)/resource(资源)',
    target_id     BIGINT      NOT NULL,
    created_at    DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uk_fav_user_type_target (user_id, favorite_type, target_id),
    KEY idx_favorites_user (user_id, created_at),
    CONSTRAINT fk_favorites_user FOREIGN KEY (user_id) REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='收藏';

-- 提醒表
CREATE TABLE IF NOT EXISTS reminders (
    id          BIGINT       NOT NULL AUTO_INCREMENT,
    user_id     BIGINT       NOT NULL,
    title       VARCHAR(100) NOT NULL,
    remind_at   DATETIME     NOT NULL,
    repeat_type VARCHAR(20)  NOT NULL DEFAULT 'none' COMMENT 'none/daily/weekly',
    status      TINYINT      NOT NULL DEFAULT 1 COMMENT '1 待提醒 / 0 已完成或取消',
    created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_reminders_user_time (user_id, remind_at),
    CONSTRAINT fk_reminders_user FOREIGN KEY (user_id) REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='提醒';

-- 知识文档表
CREATE TABLE IF NOT EXISTS knowledge_docs (
    id          BIGINT       NOT NULL AUTO_INCREMENT,
    title       VARCHAR(200) NOT NULL,
    source      VARCHAR(100) NOT NULL COMMENT '来源(内置资料/用户上传)',
    category    VARCHAR(50)  NOT NULL COMMENT '心理科普/校园咨询流程/压力情境/自助练习',
    content     LONGTEXT     NOT NULL COMMENT '全文,供重建索引',
    status      VARCHAR(20)  NOT NULL DEFAULT 'pending' COMMENT '解析状态 pending/ready/failed',
    error_msg   VARCHAR(500) NOT NULL DEFAULT '',
    chunk_count INT          NOT NULL DEFAULT 0,
    file_name   VARCHAR(255) NOT NULL DEFAULT '',
    file_size   INT          NOT NULL DEFAULT 0,
    created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uk_doc_source_title (source, title),
    KEY idx_docs_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='知识文档';

-- 知识切片表
CREATE TABLE IF NOT EXISTS knowledge_chunks (
    id          BIGINT  NOT NULL AUTO_INCREMENT,
    doc_id      BIGINT  NOT NULL,
    chunk_index INT     NOT NULL COMMENT '切片序号,从 0 开始',
    content     TEXT    NOT NULL,
    embedding   JSON    NULL COMMENT '向量(JSON 数组,MySQL 8.0 无原生向量类型,相似度由应用层计算)',
    char_count  INT     NOT NULL DEFAULT 0,
    created_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uk_chunk_doc_index (doc_id, chunk_index),
    KEY idx_chunks_doc (doc_id),
    CONSTRAINT fk_chunks_doc FOREIGN KEY (doc_id) REFERENCES knowledge_docs (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='知识切片';
