alter table douyin_aweme add column `creator_unique_id` varchar(64) DEFAULT '' COMMENT '作者抖音号' AFTER `creator_uid`;
alter table douyin_aweme_comment add column `creator_unique_id` varchar(64) DEFAULT '' COMMENT '评论者抖音号' AFTER `creator_uid`;
