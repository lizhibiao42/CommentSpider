-- MediaCrawlerPro 完整数据库表结构
-- 此文件整合了原始表结构和所有后续的ALTER TABLE语句

DROP TABLE IF EXISTS `bilibili_video`;
CREATE TABLE `bilibili_video`
(
    `id`               int         NOT NULL AUTO_INCREMENT COMMENT '自增ID',
    `nickname`         varchar(64)  DEFAULT NULL COMMENT '脱敏用户昵称',
    `creator_hash`     varchar(64) DEFAULT '' COMMENT '匿名创作者哈希',
    `add_ts`           bigint      NOT NULL COMMENT '记录添加时间戳',
    `last_modify_ts`   bigint      NOT NULL COMMENT '记录最后修改时间戳',
    `video_id`         varchar(64) NOT NULL COMMENT '视频ID (aid)',
    `bvid`             varchar(64) DEFAULT NULL COMMENT '视频ID (bvid)',
    `video_type`       varchar(16) NOT NULL COMMENT '视频类型',
    `title`            varchar(500) DEFAULT NULL COMMENT '视频标题',
    `desc`             longtext COMMENT '视频描述',
    `create_time`      bigint      NOT NULL COMMENT '视频发布时间戳',
    `liked_count`      varchar(16)  DEFAULT NULL COMMENT '视频点赞数',
    `video_play_count` varchar(16)  DEFAULT NULL COMMENT '视频播放数量',
    `video_danmaku`    varchar(16)  DEFAULT NULL COMMENT '视频弹幕数量',
    `video_comment`    varchar(16)  DEFAULT NULL COMMENT '视频评论数量',
    `video_url`        varchar(512) DEFAULT NULL COMMENT '视频详情URL',
    `video_cover_url`  varchar(512) DEFAULT NULL COMMENT '视频封面图 URL',
    `source_keyword`   varchar(255) DEFAULT '' COMMENT '搜索来源关键字',
    `duration`         varchar(16)  DEFAULT NULL COMMENT '视频时长',
    PRIMARY KEY (`id`),
    KEY                `idx_bilibili_vi_video_i_31c36e` (`video_id`),
    KEY                `idx_bilibili_vi_create__73e0ec` (`create_time`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='B站视频';


DROP TABLE IF EXISTS `bilibili_video_comment`;
CREATE TABLE `bilibili_video_comment`
(
    `id`                int         NOT NULL AUTO_INCREMENT COMMENT '自增ID',
    `nickname`          varchar(64)  DEFAULT NULL COMMENT '脱敏用户昵称',
    `creator_hash`     varchar(64) DEFAULT '' COMMENT '匿名创作者哈希',
    `add_ts`            bigint      NOT NULL COMMENT '记录添加时间戳',
    `last_modify_ts`    bigint      NOT NULL COMMENT '记录最后修改时间戳',
    `comment_id`        varchar(64) NOT NULL COMMENT '评论ID',
    `video_id`          varchar(64) NOT NULL COMMENT '视频ID',
    `content`           longtext COMMENT '评论内容',
    `create_time`       bigint      NOT NULL COMMENT '评论时间戳',
    `sub_comment_count` varchar(16) NOT NULL COMMENT '评论回复数',
    `parent_comment_id` varchar(64) DEFAULT NULL COMMENT '父评论ID',
    `like_count`        varchar(255) NOT NULL DEFAULT '0' COMMENT '点赞数',
    `pictures`          longtext DEFAULT NULL COMMENT '评论图片链接列表，逗号分隔',
    PRIMARY KEY (`id`),
    KEY                 `idx_bilibili_vi_comment_41c34e` (`comment_id`),
    KEY                 `idx_bilibili_vi_video_i_f22873` (`video_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='B 站视频评论';




DROP TABLE IF EXISTS `douyin_aweme`;
CREATE TABLE `douyin_aweme`
(
    `id`              int         NOT NULL AUTO_INCREMENT COMMENT '自增ID',
    `nickname`        varchar(64)  DEFAULT NULL COMMENT '用户昵称',
    `creator_hash`     varchar(64) DEFAULT '' COMMENT '匿名创作者哈希',
    `sec_uid`         varchar(128) DEFAULT '' COMMENT '作者sec_uid',
    `creator_uid`     varchar(64)  DEFAULT '' COMMENT '作者UID',
    `creator_unique_id` varchar(64) DEFAULT '' COMMENT '作者抖音号',
    `creator_avatar`  varchar(1024) DEFAULT '' COMMENT '作者头像URL',
    `add_ts`          bigint      NOT NULL COMMENT '记录添加时间戳',
    `last_modify_ts`  bigint      NOT NULL COMMENT '记录最后修改时间戳',
    `aweme_id`        varchar(64) NOT NULL COMMENT '视频ID',
    `aweme_type`      varchar(16) NOT NULL COMMENT '视频类型',
    `title`           text COMMENT '视频标题',
    `desc`            longtext COMMENT '视频描述',
    `create_time`     bigint      NOT NULL COMMENT '视频发布时间戳',
    `liked_count`     varchar(16)  DEFAULT NULL COMMENT '视频点赞数',
    `comment_count`   varchar(16)  DEFAULT NULL COMMENT '视频评论数',
    `share_count`     varchar(16)  DEFAULT NULL COMMENT '视频分享数',
    `collected_count` varchar(16)  DEFAULT NULL COMMENT '视频收藏数',
    `aweme_url`       varchar(255) DEFAULT NULL COMMENT '视频详情页URL',
    `cover_url`       varchar(500) DEFAULT NULL COMMENT '视频封面图URL',
    `video_download_url` varchar(1024) DEFAULT NULL COMMENT '视频下载地址',
    `source_keyword`  varchar(255) DEFAULT '' COMMENT '搜索来源关键字',
    `ip_label`        varchar(64)  DEFAULT '' COMMENT '视频IP属地',
    `is_ai_generated` tinyint(1) NOT NULL DEFAULT '0' COMMENT '作者是否声明视频为AI生成',
    PRIMARY KEY (`id`),
    KEY               `idx_douyin_awem_aweme_i_6f7bc6` (`aweme_id`),
    KEY               `idx_douyin_awem_create__299dfe` (`create_time`),
    KEY               `idx_douyin_awem_sec_uid` (`sec_uid`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='抖音视频';


DROP TABLE IF EXISTS `douyin_aweme_comment`;
CREATE TABLE `douyin_aweme_comment`
(
    `id`                int         NOT NULL AUTO_INCREMENT COMMENT '自增ID',
    `nickname`          varchar(64)  DEFAULT NULL COMMENT '用户昵称',
    `creator_hash`     varchar(64) DEFAULT '' COMMENT '匿名创作者哈希',
    `add_ts`            bigint      NOT NULL COMMENT '记录添加时间戳',
    `last_modify_ts`    bigint      NOT NULL COMMENT '记录最后修改时间戳',
    `comment_id`        varchar(64) NOT NULL COMMENT '评论ID',
    `aweme_id`          varchar(64) NOT NULL COMMENT '视频ID',
    `content`           longtext COMMENT '评论内容',
    `sec_uid`           varchar(128) DEFAULT '' COMMENT '评论者sec_uid',
    `creator_uid`       varchar(64)  DEFAULT '' COMMENT '评论者UID',
    `creator_unique_id` varchar(64)  DEFAULT '' COMMENT '评论者抖音号',
    `creator_avatar`    varchar(1024) DEFAULT '' COMMENT '评论者头像URL',
    `ip_label`          varchar(64)  DEFAULT '' COMMENT '评论IP属地',
    `create_time`       bigint      NOT NULL COMMENT '评论时间戳',
    `sub_comment_count` varchar(16) NOT NULL COMMENT '评论回复数',
    `parent_comment_id` varchar(64) DEFAULT NULL COMMENT '父评论ID',
    `like_count`        varchar(255) NOT NULL DEFAULT '0' COMMENT '点赞数',
    `pictures`          varchar(500) NOT NULL DEFAULT '' COMMENT '评论图片列表',
    `reply_to_reply_id` varchar(64) DEFAULT NULL COMMENT '目标评论ID',
    PRIMARY KEY (`id`),
    KEY                 `idx_douyin_awem_comment_fcd7e4` (`comment_id`),
    KEY                 `idx_douyin_awem_aweme_i_c50049` (`aweme_id`),
    KEY                 `idx_douyin_awem_comment_sec_uid` (`sec_uid`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='抖音视频评论';




DROP TABLE IF EXISTS `kuaishou_video`;
CREATE TABLE `kuaishou_video`
(
    `id`              int         NOT NULL AUTO_INCREMENT COMMENT '自增ID',
    `nickname`        varchar(64)  DEFAULT NULL COMMENT '脱敏用户昵称',
    `creator_hash`     varchar(64) DEFAULT '' COMMENT '匿名创作者哈希',
    `add_ts`          bigint      NOT NULL COMMENT '记录添加时间戳',
    `last_modify_ts`  bigint      NOT NULL COMMENT '记录最后修改时间戳',
    `video_id`        varchar(64) NOT NULL COMMENT '视频ID',
    `video_type`      varchar(16) NOT NULL COMMENT '视频类型',
    `title`           varchar(500) DEFAULT NULL COMMENT '视频标题',
    `desc`            longtext COMMENT '视频描述',
    `create_time`     bigint      NOT NULL COMMENT '视频发布时间戳',
    `liked_count`     varchar(16)  DEFAULT NULL COMMENT '视频点赞数',
    `viewd_count`     varchar(16)  DEFAULT NULL COMMENT '视频浏览数量',
    `video_url`       varchar(512) DEFAULT NULL COMMENT '视频详情URL',
    `video_cover_url` text DEFAULT NULL COMMENT '视频封面图 URL',
    `video_play_url`  text DEFAULT NULL COMMENT '视频播放 URL',
    `source_keyword`  varchar(255) DEFAULT '' COMMENT '搜索来源关键字',
    PRIMARY KEY (`id`),
    KEY               `idx_kuaishou_vi_video_i_c5c6a6` (`video_id`),
    KEY               `idx_kuaishou_vi_create__a10dee` (`create_time`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='快手视频';


DROP TABLE IF EXISTS `kuaishou_video_comment`;
CREATE TABLE `kuaishou_video_comment`
(
    `id`                int         NOT NULL AUTO_INCREMENT COMMENT '自增ID',
    `nickname`          varchar(64)  DEFAULT NULL COMMENT '脱敏用户昵称',
    `creator_hash`     varchar(64) DEFAULT '' COMMENT '匿名创作者哈希',
    `add_ts`            bigint      NOT NULL COMMENT '记录添加时间戳',
    `last_modify_ts`    bigint      NOT NULL COMMENT '记录最后修改时间戳',
    `comment_id`        varchar(64) NOT NULL COMMENT '评论ID',
    `parent_comment_id`  varchar(64) DEFAULT NULL COMMENT '父评论ID',
    `video_id`          varchar(64) NOT NULL COMMENT '视频ID',
    `content`           longtext COMMENT '评论内容',
    `create_time`       bigint      NOT NULL COMMENT '评论时间戳',
    `sub_comment_count` varchar(16) NOT NULL COMMENT '评论回复数',
    `like_count`        varchar(255) NOT NULL DEFAULT '0' COMMENT '点赞数',
    PRIMARY KEY (`id`),
    KEY                 `idx_kuaishou_vi_comment_ed48fa` (`comment_id`),
    KEY                 `idx_kuaishou_vi_video_i_e50914` (`video_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='快手视频评论';



DROP TABLE IF EXISTS `weibo_note`;
CREATE TABLE `weibo_note`
(
    `id`               int         NOT NULL AUTO_INCREMENT COMMENT '自增ID',
    `nickname`         varchar(64)  DEFAULT NULL COMMENT '脱敏用户昵称',
    `creator_hash`     varchar(64) DEFAULT '' COMMENT '匿名创作者哈希',
    `add_ts`           bigint      NOT NULL COMMENT '记录添加时间戳',
    `last_modify_ts`   bigint      NOT NULL COMMENT '记录最后修改时间戳',
    `note_id`          varchar(64) NOT NULL COMMENT '帖子ID',
    `content`          longtext COMMENT '帖子正文内容',
    `create_time`      bigint      NOT NULL COMMENT '帖子发布时间戳',
    `create_date_time` varchar(32) NOT NULL COMMENT '帖子发布日期时间',
    `liked_count`      varchar(16)  DEFAULT NULL COMMENT '帖子点赞数',
    `comments_count`   varchar(16)  DEFAULT NULL COMMENT '帖子评论数量',
    `shared_count`     varchar(16)  DEFAULT NULL COMMENT '帖子转发数量',
    `note_url`         varchar(512) DEFAULT NULL COMMENT '帖子详情URL',
    `image_list`       longtext COMMENT '封面图片列表',
    `video_url`        longtext COMMENT '视频地址',
    `source_keyword`   varchar(255) DEFAULT '' COMMENT '搜索来源关键字',
    PRIMARY KEY (`id`),
    KEY                `idx_weibo_note_note_id_f95b1a` (`note_id`),
    KEY                `idx_weibo_note_create__692709` (`create_time`),
    KEY                `idx_weibo_note_create__d05ed2` (`create_date_time`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='微博帖子';


DROP TABLE IF EXISTS `weibo_note_comment`;
CREATE TABLE `weibo_note_comment`
(
    `id`                 int         NOT NULL AUTO_INCREMENT COMMENT '自增ID',
    `nickname`           varchar(64)  DEFAULT NULL COMMENT '脱敏用户昵称',
    `creator_hash`     varchar(64) DEFAULT '' COMMENT '匿名创作者哈希',
    `add_ts`             bigint      NOT NULL COMMENT '记录添加时间戳',
    `last_modify_ts`     bigint      NOT NULL COMMENT '记录最后修改时间戳',
    `comment_id`         varchar(64) NOT NULL COMMENT '评论ID',
    `note_id`            varchar(64) NOT NULL COMMENT '帖子ID',
    `content`            longtext COMMENT '评论内容',
    `create_time`        bigint      NOT NULL COMMENT '评论时间戳',
    `create_date_time`   varchar(32) NOT NULL COMMENT '评论日期时间',
    `sub_comment_count`  varchar(16) NOT NULL COMMENT '评论回复数',
    `parent_comment_id`  varchar(64) DEFAULT NULL COMMENT '父评论ID',
    `like_count`         varchar(255) NOT NULL DEFAULT '0' COMMENT '点赞数',
    PRIMARY KEY (`id`),
    KEY                  `idx_weibo_note__comment_c7611c` (`comment_id`),
    KEY                  `idx_weibo_note__note_id_24f108` (`note_id`),
    KEY                  `idx_weibo_note__create__667fe3` (`create_date_time`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='微博帖子评论';




DROP TABLE IF EXISTS `xhs_note`;
CREATE TABLE `xhs_note`
(
    `id`               int         NOT NULL AUTO_INCREMENT COMMENT '自增ID',
    `nickname`         varchar(64)  DEFAULT NULL COMMENT '用户昵称',
    `creator_hash`     varchar(64) DEFAULT '' COMMENT '匿名创作者哈希',
    `user_id`          varchar(64) DEFAULT '' COMMENT '用户ID',
    `creator_avatar`   varchar(1024) DEFAULT '' COMMENT '用户头像URL',
    `ip_location`      varchar(64) DEFAULT '' COMMENT 'IP属地',
    `add_ts`           bigint      NOT NULL COMMENT '记录添加时间戳',
    `last_modify_ts`   bigint      NOT NULL COMMENT '记录最后修改时间戳',
    `note_id`          varchar(64) NOT NULL COMMENT '笔记ID',
    `type`             varchar(16)  DEFAULT NULL COMMENT '笔记类型(normal | video)',
    `title`            varchar(255) DEFAULT NULL COMMENT '笔记标题',
    `desc`             longtext COMMENT '笔记描述',
    `video_url`        longtext COMMENT '视频地址',
    `time`             bigint      NOT NULL COMMENT '笔记发布时间戳',
    `last_update_time` bigint      NOT NULL COMMENT '笔记最后更新时间戳',
    `liked_count`      varchar(16)  DEFAULT NULL COMMENT '笔记点赞数',
    `collected_count`  varchar(16)  DEFAULT NULL COMMENT '笔记收藏数',
    `comment_count`    varchar(16)  DEFAULT NULL COMMENT '笔记评论数',
    `share_count`      varchar(16)  DEFAULT NULL COMMENT '笔记分享数',
    `image_list`       longtext COMMENT '笔记封面图片列表',
    `tag_list`         longtext COMMENT '标签列表',
    `note_url`         varchar(255) DEFAULT NULL COMMENT '笔记详情页的URL',
    `source_keyword`   varchar(255) DEFAULT '' COMMENT '搜索来源关键字',
    PRIMARY KEY (`id`),
    KEY                `idx_xhs_note_note_id_209457` (`note_id`),
    KEY                `idx_xhs_note_time_eaa910` (`time`),
    KEY                `idx_xhs_note_user_id` (`user_id`)
) ENGINE=InnoDB AUTO_INCREMENT=1 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='小红书笔记';


DROP TABLE IF EXISTS `xhs_note_comment`;
CREATE TABLE `xhs_note_comment`
(
    `id`                int         NOT NULL AUTO_INCREMENT COMMENT '自增ID',
    `nickname`          varchar(64)  DEFAULT NULL COMMENT '用户昵称',
    `creator_hash`     varchar(64) DEFAULT '' COMMENT '匿名创作者哈希',
    `user_id`           varchar(64) DEFAULT '' COMMENT '评论者用户ID',
    `creator_avatar`    varchar(1024) DEFAULT '' COMMENT '评论者头像URL',
    `ip_location`       varchar(64) DEFAULT '' COMMENT 'IP属地',
    `add_ts`            bigint      NOT NULL COMMENT '记录添加时间戳',
    `last_modify_ts`    bigint      NOT NULL COMMENT '记录最后修改时间戳',
    `comment_id`        varchar(64) NOT NULL COMMENT '评论ID',
    `create_time`       bigint      NOT NULL COMMENT '评论时间戳',
    `note_id`           varchar(64) NOT NULL COMMENT '笔记ID',
    `content`           longtext    NOT NULL COMMENT '评论内容',
    `sub_comment_count` varchar(64) NOT NULL COMMENT '子评论数量',
    `pictures`          longtext DEFAULT NULL COMMENT '图片链接列表，逗号分隔',
    `parent_comment_id` varchar(64) DEFAULT NULL COMMENT '父评论ID',
    `like_count`        varchar(255) NOT NULL DEFAULT '0' COMMENT '点赞数',
    `note_url`          varchar(255) NOT NULL DEFAULT '' COMMENT '所属的笔记链接',
    `target_comment_id` varchar(64) DEFAULT NULL COMMENT '目标评论ID',
    PRIMARY KEY (`id`),
    KEY                 `idx_xhs_note_co_comment_8e8349` (`comment_id`),
    KEY                 `idx_xhs_note_co_create__204f8d` (`create_time`),
    KEY                 `idx_xhs_note_comment_user_id` (`user_id`)
) ENGINE=InnoDB AUTO_INCREMENT=1 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='小红书笔记评论';


DROP TABLE IF EXISTS `tieba_note`;
CREATE TABLE tieba_note
(
    id                BIGINT AUTO_INCREMENT PRIMARY KEY,
    note_id           VARCHAR(644) NOT NULL COMMENT '帖子ID',
    title             VARCHAR(255) NOT NULL COMMENT '帖子标题',
    `desc`            TEXT COMMENT '帖子描述',
    note_url          VARCHAR(255) NOT NULL COMMENT '帖子链接',
    publish_time      VARCHAR(255) NOT NULL COMMENT '发布时间',
    user_nickname     VARCHAR(255) DEFAULT '' COMMENT '脱敏用户昵称',
    `creator_hash`     varchar(64) DEFAULT '' COMMENT '匿名创作者哈希',
    tieba_id          VARCHAR(255) DEFAULT '' COMMENT '贴吧ID',
    tieba_name        VARCHAR(255) NOT NULL COMMENT '贴吧名称',
    tieba_link        VARCHAR(255) NOT NULL COMMENT '贴吧链接',
    total_replay_num  INT          DEFAULT 0 COMMENT '帖子回复总数',
    total_replay_page INT          DEFAULT 0 COMMENT '帖子回复总页数',
    add_ts            BIGINT       NOT NULL COMMENT '添加时间戳',
    last_modify_ts    BIGINT       NOT NULL COMMENT '最后修改时间戳',
    source_keyword    VARCHAR(255) DEFAULT '' COMMENT '搜索来源关键字',
    KEY               `idx_tieba_note_note_id` (`note_id`),
    KEY               `idx_tieba_note_publish_time` (`publish_time`)
) ENGINE=InnoDB AUTO_INCREMENT=1 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='贴吧帖子表';

DROP TABLE IF EXISTS `tieba_comment`;
CREATE TABLE tieba_comment
(
    id                BIGINT AUTO_INCREMENT PRIMARY KEY,
    comment_id        VARCHAR(255) NOT NULL COMMENT '评论ID',
    parent_comment_id VARCHAR(255) DEFAULT '' COMMENT '父评论ID',
    content           TEXT         NOT NULL COMMENT '评论内容',
    user_nickname     VARCHAR(255) DEFAULT '' COMMENT '脱敏用户昵称',
    `creator_hash`     varchar(64) DEFAULT '' COMMENT '匿名创作者哈希',
    tieba_id          VARCHAR(255) DEFAULT '' COMMENT '贴吧ID',
    tieba_name        VARCHAR(255) NOT NULL COMMENT '贴吧名称',
    tieba_link        VARCHAR(255) NOT NULL COMMENT '贴吧链接',
    publish_time      VARCHAR(255) DEFAULT '' COMMENT '发布时间',
    sub_comment_count INT          DEFAULT 0 COMMENT '子评论数',
    note_id           VARCHAR(255) NOT NULL COMMENT '帖子ID',
    note_url          VARCHAR(255) NOT NULL COMMENT '帖子链接',
    add_ts            BIGINT       NOT NULL COMMENT '添加时间戳',
    last_modify_ts    BIGINT       NOT NULL COMMENT '最后修改时间戳',
    KEY               `idx_tieba_comment_comment_id` (`note_id`),
    KEY               `idx_tieba_comment_note_id` (`note_id`),
    KEY               `idx_tieba_comment_publish_time` (`publish_time`)
) ENGINE=InnoDB AUTO_INCREMENT=1 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='贴吧评论表';


CREATE TABLE `crawler_cookies_account`
(
    `id`                bigint(20) unsigned NOT NULL AUTO_INCREMENT COMMENT '自增ID',
    `account_name`      varchar(64) NOT NULL DEFAULT '' COMMENT '账号名称',
    `platform_name`     varchar(64) NOT NULL DEFAULT '' COMMENT '平台名称 (xhs | dy | ks | wb | bili | tieba)',
    `cookies`            text COMMENT '对应自媒体平台登录成功后的cookies',
    `create_time`       datetime             DEFAULT CURRENT_TIMESTAMP COMMENT '该条记录的创建时间',
    `update_time`       datetime             DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '该条记录的更新时间',
    `invalid_timestamp` bigint(20) unsigned NOT NULL DEFAULT '0' COMMENT '账号失效时间戳',
    `status`            tinyint     NOT NULL DEFAULT '0' COMMENT '账号状态枚举值(0：有效，-1：无效)',
    PRIMARY KEY (`id`),
    KEY                 idx_crawler_cookies_account_01(`update_time`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='爬虫采集账号表（cookies）';


DROP TABLE IF EXISTS `keywords`;
CREATE TABLE `keywords`
(
    `id`       int          NOT NULL AUTO_INCREMENT COMMENT '自增ID',
    `platform` varchar(32)  NOT NULL COMMENT '所属平台',
    `keyword`  varchar(255) NOT NULL COMMENT '关键词',
    `enable`   tinyint(1)   NOT NULL DEFAULT 1 COMMENT '是否启用：0否 1是',
    `status`   tinyint      NOT NULL DEFAULT 0 COMMENT '0未抓取 1抓取成功 -1抓取出错(有数据但不完整) -2无数据',
    `sort_type_dy`         tinyint     NOT NULL DEFAULT 0 COMMENT '抖音排序类型：0-综合排序，1-最多点赞，2-最新发布',
    `publish_time_dy`      int         NOT NULL DEFAULT 0 COMMENT '抖音发布时间范围：0-不限，1-一天内，7-七天内，180-半年内',
    `sort_type_xhs`        varchar(20) NOT NULL DEFAULT 'general' COMMENT '小红书排序类型：general-综合，time_descending-最新，popularity_descending-最多点赞，comment_descending-最多评论，collect_descending-最多收藏',
    `filter_note_time_xhs` varchar(20) NOT NULL DEFAULT '不限' COMMENT '小红书笔记时间筛选：不限，一天内，一周内，半年内',
    PRIMARY KEY (`id`),
    KEY        `idx_keywords_platform_enable` (`platform`, `enable`),
    KEY        `idx_keywords_platform_keyword` (`platform`, `keyword`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='关键词表';


CREATE TABLE `zhihu_content` (
    `id` int NOT NULL AUTO_INCREMENT COMMENT '自增ID',
    `content_id` varchar(64) NOT NULL COMMENT '内容ID',
    `content_type` varchar(16) NOT NULL COMMENT '内容类型(article | answer | zvideo)',
    `content_text` longtext COMMENT '内容文本, 如果是视频类型这里为空',
    `content_url` varchar(255) NOT NULL COMMENT '内容落地链接',
    `question_id` varchar(64) DEFAULT NULL COMMENT '问题ID, type为answer时有值',
    `title` varchar(255) NOT NULL COMMENT '内容标题',
    `desc` longtext COMMENT '内容描述',
    `created_time` varchar(32) NOT NULL COMMENT '创建时间',
    `updated_time` varchar(32) NOT NULL COMMENT '更新时间',
    `voteup_count` int NOT NULL DEFAULT '0' COMMENT '赞同人数',
    `comment_count` int NOT NULL DEFAULT '0' COMMENT '评论数量',
    `source_keyword` varchar(64) DEFAULT NULL COMMENT '来源关键词',
    `user_nickname` varchar(64) NOT NULL COMMENT '脱敏用户昵称',
    `creator_hash`     varchar(64) DEFAULT '' COMMENT '匿名创作者哈希',
    `add_ts` bigint NOT NULL COMMENT '记录添加时间戳',
    `last_modify_ts` bigint NOT NULL COMMENT '记录最后修改时间戳',
    PRIMARY KEY (`id`),
    KEY `idx_zhihu_content_content_id` (`content_id`),
    KEY `idx_zhihu_content_created_time` (`created_time`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='知乎内容（回答、文章、视频）';


CREATE TABLE `zhihu_comment` (
    `id` int NOT NULL AUTO_INCREMENT COMMENT '自增ID',
    `comment_id` varchar(64) NOT NULL COMMENT '评论ID',
    `parent_comment_id` varchar(64) DEFAULT NULL COMMENT '父评论ID',
    `content` text NOT NULL COMMENT '评论内容',
    `publish_time` varchar(32) NOT NULL COMMENT '发布时间',
    `sub_comment_count` int NOT NULL DEFAULT '0' COMMENT '子评论数',
    `like_count` int NOT NULL DEFAULT '0' COMMENT '点赞数',
    `dislike_count` int NOT NULL DEFAULT '0' COMMENT '踩数',
    `content_id` varchar(64) NOT NULL COMMENT '内容ID',
    `content_type` varchar(16) NOT NULL COMMENT '内容类型(article | answer | zvideo)',
    `user_nickname` varchar(64) NOT NULL COMMENT '脱敏用户昵称',
    `creator_hash`     varchar(64) DEFAULT '' COMMENT '匿名创作者哈希',
    `add_ts` bigint NOT NULL COMMENT '记录添加时间戳',
    `last_modify_ts` bigint NOT NULL COMMENT '记录最后修改时间戳',
    PRIMARY KEY (`id`),
    KEY `idx_zhihu_comment_comment_id` (`comment_id`),
    KEY `idx_zhihu_comment_content_id` (`content_id`),
    KEY `idx_zhihu_comment_publish_time` (`publish_time`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='知乎评论';




CREATE TABLE IF NOT EXISTS `reddit_creator`
(
    `id`                 bigint       NOT NULL AUTO_INCREMENT,
    `creator_hash`       varchar(64)  NOT NULL,
    `nickname`           varchar(128) NOT NULL DEFAULT '',
    `created_utc`        varchar(32)  NOT NULL DEFAULT '',
    `created_date_time`  varchar(32)  NOT NULL DEFAULT '',
    `total_karma`        varchar(32)  NOT NULL DEFAULT '0',
    `link_karma`         varchar(32)  NOT NULL DEFAULT '0',
    `comment_karma`      varchar(32)  NOT NULL DEFAULT '0',
    `awarder_karma`      varchar(32)  NOT NULL DEFAULT '0',
    `awardee_karma`      varchar(32)  NOT NULL DEFAULT '0',
    `is_gold`            tinyint(1)   NOT NULL DEFAULT 0,
    `is_mod`             tinyint(1)   NOT NULL DEFAULT 0,
    `is_employee`        tinyint(1)   NOT NULL DEFAULT 0,
    `is_suspended`       tinyint(1)   NOT NULL DEFAULT 0,
    `over_18`            tinyint(1)   NOT NULL DEFAULT 0,
    `add_ts`             bigint       NOT NULL,
    `last_modify_ts`     bigint       NOT NULL,
    PRIMARY KEY (`id`),
    UNIQUE KEY `idx_reddit_creator_hash` (`creator_hash`),
    KEY `idx_reddit_creator_created` (`created_utc`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='Reddit 匿名创作者统计';


CREATE TABLE IF NOT EXISTS `reddit_post`
(
    `id`                 bigint        NOT NULL AUTO_INCREMENT,
    `post_id`            varchar(32)   NOT NULL,
    `title`              text          NOT NULL,
    `self_text`          longtext      NOT NULL,
    `subreddit`          varchar(128)  NOT NULL DEFAULT '',
    `created_utc`        varchar(32)   NOT NULL DEFAULT '',
    `created_date_time`  varchar(32)   NOT NULL DEFAULT '',
    `score`              varchar(32)   NOT NULL DEFAULT '0',
    `upvote_ratio`       varchar(32)   NOT NULL DEFAULT '',
    `comment_count`      varchar(32)   NOT NULL DEFAULT '0',
    `post_url`           varchar(1024) NOT NULL DEFAULT '',
    `external_url`       text          NOT NULL,
    `post_type`          varchar(32)   NOT NULL DEFAULT '',
    `over_18`            tinyint(1)    NOT NULL DEFAULT 0,
    `spoiler`            tinyint(1)    NOT NULL DEFAULT 0,
    `locked`             tinyint(1)    NOT NULL DEFAULT 0,
    `creator_hash`       varchar(64)   NOT NULL DEFAULT '',
    `nickname`           varchar(128)  NOT NULL DEFAULT '',
    `source_keyword`     varchar(255)  NOT NULL DEFAULT '',
    `add_ts`             bigint        NOT NULL,
    `last_modify_ts`     bigint        NOT NULL,
    PRIMARY KEY (`id`),
    UNIQUE KEY `idx_reddit_post_id` (`post_id`),
    KEY `idx_reddit_post_keyword` (`source_keyword`),
    KEY `idx_reddit_post_created` (`created_utc`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='Reddit 帖子';


CREATE TABLE IF NOT EXISTS `reddit_comment`
(
    `id`                 bigint       NOT NULL AUTO_INCREMENT,
    `comment_id`         varchar(32)  NOT NULL,
    `post_id`            varchar(32)  NOT NULL,
    `content`            longtext     NOT NULL,
    `created_utc`        varchar(32)  NOT NULL DEFAULT '',
    `created_date_time`  varchar(32)  NOT NULL DEFAULT '',
    `score`              varchar(32)  NOT NULL DEFAULT '0',
    `parent_comment_id`  varchar(64)  NOT NULL DEFAULT '',
    `controversiality`   varchar(32)  NOT NULL DEFAULT '0',
    `creator_hash`       varchar(64)  NOT NULL DEFAULT '',
    `nickname`           varchar(128) NOT NULL DEFAULT '',
    `add_ts`             bigint       NOT NULL,
    `last_modify_ts`     bigint       NOT NULL,
    PRIMARY KEY (`id`),
    UNIQUE KEY `idx_reddit_comment_id` (`comment_id`),
    KEY `idx_reddit_comment_post` (`post_id`),
    KEY `idx_reddit_comment_created` (`created_utc`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='Reddit 一级评论';


DROP TABLE IF EXISTS `platform_hot_search_item`;
CREATE TABLE `platform_hot_search_item`
(
    `id`               bigint       NOT NULL AUTO_INCREMENT COMMENT '自增ID',
    `hot_item_id`      varchar(64)  NOT NULL COMMENT '热搜榜单项快照ID',
    `platform`         varchar(32)  NOT NULL COMMENT '平台名称',
    `board_name`       varchar(64)  NOT NULL DEFAULT 'hot_search' COMMENT '榜单名称',
    `board_type`       varchar(64)  NOT NULL DEFAULT '' COMMENT '榜单类型',
    `snapshot_date`    varchar(16)  NOT NULL COMMENT '采集日期',
    `snapshot_ts`      bigint       NOT NULL COMMENT '采集时间戳',
    `rank_no`          int          NOT NULL DEFAULT 0 COMMENT '榜单排名',
    `title`            varchar(500) NOT NULL DEFAULT '' COMMENT '热搜标题',
    `keyword`          varchar(500) NOT NULL DEFAULT '' COMMENT '检索关键词',
    `hot_value`        varchar(64)  NOT NULL DEFAULT '' COMMENT '热度值',
    `badge`            varchar(64)  NOT NULL DEFAULT '' COMMENT '热搜标签',
    `topic_id`         varchar(128) NOT NULL DEFAULT '' COMMENT '平台侧话题ID',
    `topic_url`        varchar(512) NOT NULL DEFAULT '' COMMENT '平台侧话题链接',
    `raw_json`         longtext COMMENT '平台原始榜单项JSON',
    `add_ts`           bigint       NOT NULL COMMENT '记录添加时间戳',
    `last_modify_ts`   bigint       NOT NULL COMMENT '记录最后修改时间戳',
    PRIMARY KEY (`id`),
    UNIQUE KEY `idx_hot_search_item_id` (`hot_item_id`),
    KEY `idx_hot_search_item_board` (`platform`, `board_name`, `snapshot_date`, `rank_no`),
    KEY `idx_hot_search_item_title` (`platform`, `title`(191))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='跨平台热搜榜单项快照';


DROP TABLE IF EXISTS `platform_hot_search_content_rel`;
CREATE TABLE `platform_hot_search_content_rel`
(
    `id`              bigint      NOT NULL AUTO_INCREMENT COMMENT '自增ID',
    `rel_id`          varchar(64) NOT NULL COMMENT '热搜内容关系ID',
    `hot_item_id`     varchar(64) NOT NULL COMMENT '热搜榜单项快照ID',
    `platform`        varchar(32) NOT NULL COMMENT '平台名称',
    `content_id`      varchar(128) NOT NULL COMMENT '内容ID',
    `content_type`    varchar(64) NOT NULL DEFAULT '' COMMENT '内容类型',
    `content_table`   varchar(64) NOT NULL DEFAULT '' COMMENT '内容表名',
    `rank_no`         int         NOT NULL DEFAULT 0 COMMENT '榜单排名',
    `source_keyword`  varchar(500) NOT NULL DEFAULT '' COMMENT '来源关键词',
    `add_ts`          bigint      NOT NULL COMMENT '记录添加时间戳',
    `last_modify_ts`  bigint      NOT NULL COMMENT '记录最后修改时间戳',
    PRIMARY KEY (`id`),
    UNIQUE KEY `idx_hot_search_rel_id` (`rel_id`),
    KEY `idx_hot_search_rel_item` (`hot_item_id`),
    KEY `idx_hot_search_rel_content` (`platform`, `content_table`, `content_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='热搜榜单项与内容关系';
