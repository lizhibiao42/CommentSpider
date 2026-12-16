## 免责声明

本仓库的所有内容仅供学习使用，禁止用于商业用途。任何人或组织不得将本仓库的内容用于非法用途或侵犯他人合法权益。

我们提供的爬虫仅能获取抖音、快手、哔哩哔哩、小红书、百度贴吧、微博平台上**公开的信息**，

我们强烈反对任何形式的隐私侵犯行为。如果你使用本项目进行了侵犯他人隐私的行为，我们将与你保持距离，并支持受害者通过法律手段维护自己的权益。<br>

对于因使用本仓库内容而引起的任何法律责任，本仓库不承担任何责任。使用本仓库的内容即表示您同意本免责声明的所有条款和条件<br>

## MediaCrawlerSignSrv 平台请求签名服务
将请求签名的功能从MediaCrawler中独立出来，作为一个独立的服务，方便调用。
另外，这个服务也可以作为一个独立的服务，供其他项目调用。

## 项目部署安装

### 本地安装
> python推荐版本：3.12，项目依赖由 uv 根据 `pyproject.toml` 和 `uv.lock` 管理。
> 
> 本地安装签名服务时，需要 Node.js 环境（版本 >= 22，SecSDK 运行时依赖打包版 jsdom）

#### 1、新建Pro版本目录
```shell
# 新建目录MediaCrawlerPro并进入
mkdir MediaCrawlerPro
cd MediaCrawlerPro
```

##### 2、克隆签名服务仓库并安装依赖
```shell
# 先克隆签名服务仓库并安装依赖
git clone https://github.com/MediaCrawlerPro/MediaCrawlerPro-SignSrv
cd MediaCrawlerPro-SignSrv

# 使用 uv 创建虚拟环境并安装锁定依赖
uv sync
```

##### 3、启动签名服务
> 本地安装签名服务时，需要 Node.js 环境（版本 >= 22，SecSDK 运行时依赖打包版 jsdom）
```shell
uv run app.py
```

### Docker安装
```shell
docker build -t mediacrawler_signsrv .
docker run -p 8989:8989 -e LOGGER_LEVEL=INFO mediacrawler_signsrv
```

## 抖音 Web 端组合签名（a_bogus + SecSDK）

抖音当前对 `aweme/detail`、`aweme/post` 等接口要求同时携带 `a_bogus` 与 SecSDK 的
`x-secsdk-web-signature`（以及 `uifid` / `timestamp`）。为此新增了组合签名接口：

- `POST /signsrv/v1/douyin/web_sign`
- 入参与 `/signsrv/v1/douyin/sign` 相同：`uri`、`query_params`（urlencode 后的参数，
  只包含 `a_bogus` 之前的参数）、`user_agent`、`cookies`
- 返回：`a_bogus`、`final_query`、`headers`
- 调用方使用 `{host}{uri}?{final_query}` 发起请求即可，**不要重排参数顺序**。

原有的 `/signsrv/v1/douyin/sign` 保持不变，仍只返回 `a_bogus`。

### 运行要求

- 只需要 Node.js（>=22）和 Python 环境。SecSDK 运行时与打包版 jsdom 已内置在
  `pkg/js/douyin_secsdk/`，**无需 `npm install`，也不需要浏览器**。
- Node 不在默认 PATH 时可设置环境变量 `NODE_BIN`；签名超时可用
  `SECSDK_SIGN_TIMEOUT`（秒，默认 30）调整。

## 项目目录结构说明
[MediaCrawlerPro-SignSrv 目录结构说明](./project_tree.md)
