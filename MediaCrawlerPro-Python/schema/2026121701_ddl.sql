alter table xhs_note add column `creator_avatar` varchar(1024) DEFAULT '' COMMENT '用户头像URL' AFTER `user_id`;
alter table xhs_note modify column `nickname` varchar(64) DEFAULT NULL COMMENT '用户昵称';

alter table xhs_note_comment add column `creator_avatar` varchar(1024) DEFAULT '' COMMENT '评论者头像URL' AFTER `user_id`;
alter table xhs_note_comment modify column `nickname` varchar(64) DEFAULT NULL COMMENT '用户昵称';
