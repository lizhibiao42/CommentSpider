## 配置文件说明

### base_config.py
基础配置文件，包含了一些通用的配置项，如关键词参数、指定帖子ID、存储数据类型等<br>
每一个配置变量都标注的有中文注释，查看即可，这一部分跟MediaCrawler的配置是一样的


### 关键词来源（KEYWORD_SOURCE）

`config/base_config.py` 中的 `KEYWORD_SOURCE` 支持两种取值：

- `CONFIG_FILE`：使用 `base_config.py` 中的 `KEYWORDS`
- `DATABASE`：从 `keywords` 表读取 `platform=当前平台` 且 `enable=1` 的关键词

`keywords` 表结构：

| 字段 | 说明 |
|------|------|
| `id` | 自增主键 |
| `platform` | 平台，例如 `dy`、`xhs` |
| `keyword` | 关键词 |
| `enable` | 是否启用：0 否，1 是 |
| `status` | 0 未抓取，1 抓取成功，-1 抓取出错（有数据但不完整），-2 无数据 |
| `sort_type_dy` | 抖音排序：0 综合，1 最多点赞，2 最新发布 |
| `publish_time_dy` | 抖音发布时间：0 不限，1 一天内，7 七天内，180 半年内 |
| `sort_type_xhs` | 小红书排序：general、time_descending、popularity_descending、comment_descending、collect_descending |
| `filter_note_time_xhs` | 小红书笔记时间：不限、一天内、一周内、半年内 |

示例：

```sql
INSERT INTO `keywords`
    (`platform`, `keyword`, `enable`, `status`,
     `sort_type_dy`, `publish_time_dy`, `sort_type_xhs`, `filter_note_time_xhs`)
VALUES
    ('dy', '北京家教', 1, 0, 1, 7, 'general', '不限');

UPDATE `keywords` SET `enable` = 1 WHERE `platform` = 'dy' AND `keyword` = '北京家教';
```

### 搜索过滤来源（SEARCH_FILTER）

`config/base_config.py` 中的 `SEARCH_FILTER` 支持两种取值：

- `DEFAULT`：程序内置默认过滤
  - 抖音：`sort_type=0`（综合）、`publish_time=PUBLISH_TIME_TYPE`
  - 小红书：`sort_type=general`、`filter_note_time=一周内`
- `DATABASE`：使用 `keywords` 表中每个关键词对应行的过滤字段

注意：

- `SEARCH_FILTER=DATABASE` 需要 `KEYWORD_SOURCE=DATABASE`；否则会回退到默认过滤并打印警告。
- `DATABASE` 模式只对 `--type search` 生效；抖音和小红书的搜索任务会在关键词结束时自动回写 `status`。


### 账号池管理
> 由于把Playwright移除了，所以登录大家自行在浏览器登录提取cookies放到`excel`或者`mysql`中。<br>
> 这里给大家一个cookies提取的谷歌插件，非常好用。[Cookie-Editor](https://chromewebstore.google.com/detail/cookie-editor/hlkenndednhfkekhgcdicdfddnkalmdm) <br>
> 推荐使用Chrome浏览器，插件安装好之后，登录账号，点击插件，复制cookies即可。 <br>
>
> 提醒1：zhihu的cookies要用搜索结果页面的，否则搜索接口无法使用
> 
> 提醒2：weibo的cookies要是H5页面：https://m.weibo.cn/ （可以在PC地址：https://www.weibo.com/ 登录后F12然后选择手机模式刷新面就进入H5了）

Cookie-Editor 工具提取示意图：
<br>

![img.png](../static/img5.png)


![img.png](../static/img6.png)

#### excel存储账号信息
excel中的每一个sheet对应一个平台的账号列表信息，打开模板文件查看即可<br>
账号池文件，用于存储各个平台的账号信息，包括账号序号ID、账号名、登录成功的cookies以及其他（账号名和cookies必填）<br>
![img.png](../static/img.png) <br>

备注：如果是excel存储账号信息，请注意每个sheet代表不同平台的账号信息，sheet name就对应着平台平台名

#### mysql存储账号信息
mysql中的每一个表对应一个平台的账号列表信息，表名为：`crawler_cookies_account`，定义在：schemas/tables.sql中 <br>
![img.png](../static/img4.png)

#### 如何设置账号池存储类型
在`base_config.py`中设置`ACCOUNT_POOL_SAVE_TYPE`变量即可，支持`excel`和`mysql`两种存储类型，设置为`xlsx`即使用excel存储，设置为`mysql`即使用mysql存储


### 数据库配置
配置文件所在位置：`config/db_config.py`<br>

#### mysql数据库配置
数据存储选择mysql时，需要配置mysql数据库的连接信息，包括数据库地址、数据库端口、数据库名、数据库用户名、数据库密码
- 强力推荐使用`mysql`存储数据，因为`mysql`的数据存储更加稳定，高效，后期可以基于元数据进行更多的数据分析和数据挖掘
- 默认程序启动时会自动初始化数据库表结构，不需要手动创建表结构，程序会自动创建表结构
- 如果需要手动创建表结构，可以参考schemas/tables.sql文件，里面包含了所有的表结构信息

#### redis数据库配置
redis数据库配置，用于配置redis数据库的连接信息，包括redis地址、redis端口、redis密码、redis数据库名等信息
- redis数据库主要用于缓存IP代理池信息，用于IP代理的管理，不需要手动操作，程序会自动进行IP代理的管理


### proxy_config.py
IP代理池配置文件，用于控制IP代理池信息，主要是IP代理池数量、IP代理池的类型、IP代理池提供商的账号密码等信息<br>
目前仓库集成了[快代理的API](https://www.kuaidaili.com/?ref=ldwkjqipvz6c)，可以直接使用，如果有其他IP代理提供商，需要自行实现对应的SDK API<br>
代码会自动进行代理IP的管理，不需要手动操作，只需要配置好即可，代码会自动进行IP的切换和重试，另外代码默认使用的缓存是Redis，所以需要安装Redis服务并设置好Redis的连接信息

#### 快代理代理说明
> 之前我也是薅免费的用，但是太不稳定了，现在买了私密代理，稳定性非常好，价格也非常便宜.<br>
> 购买**私密代理**即可，价格是最便宜的, 购买地址：[快代理](https://www.kuaidaili.com/?ref=ldwkjqipvz6c)<br>
> 有了快代理的私密代理订单之后，把订单中的四个参数填入到`proxy_config.py`中即可（这一步不知道怎么填的，可以看MediaCrawler中的[说明文档](https://github.com/NanmiCoder/MediaCrawler/blob/main/docs/%E4%BB%A3%E7%90%86%E4%BD%BF%E7%94%A8.md)）


经过我的大量测试，百度贴吧一个IP的存活时间是1分钟，所以购买快代理IP时，建议购买1分钟存活的IP，这样可以保证IP的稳定性，价格也非常便宜
![img_1.png](../static/img_1.png)

其他平台，例如小红书和微博，我测试的30分钟没有问题，所以如果是这两者可以购买30分钟存活的IP，价格也非常便宜
![img_2.png](../static/img_2.png)




### sign_config.py
签名服务配置文件，签名服务的地址、签名服务的端口等信息