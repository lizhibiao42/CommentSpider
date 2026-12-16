alter table douyin_aweme add column `creator_uid` varchar(64) DEFAULT '' COMMENT '作者UID' AFTER `sec_uid`;
alter table douyin_aweme add column `creator_avatar` varchar(1024) DEFAULT '' COMMENT '作者头像URL' AFTER `creator_uid`;
alter table douyin_aweme modify column `nickname` varchar(64) DEFAULT NULL COMMENT '用户昵称';

alter table douyin_aweme_comment add column `creator_uid` varchar(64) DEFAULT '' COMMENT '评论者UID' AFTER `sec_uid`;
alter table douyin_aweme_comment add column `creator_avatar` varchar(1024) DEFAULT '' COMMENT '评论者头像URL' AFTER `creator_uid`;
alter table douyin_aweme_comment modify column `nickname` varchar(64) DEFAULT NULL COMMENT '用户昵称';
