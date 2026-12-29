# 收藏夹同步

> 把 Chromium 系浏览器（Edge / Chrome / Brave / Vivaldi / Opera 等）的收藏夹自动同步到你自己的飞牛 OS（fnOS）NAS。浏览器侧是 Manifest V3 插件，NAS 侧是零第三方依赖的 Python 标准库服务，打包为 `.fpk`。数据只存在本机 SQLite，多用户各自独立空间。

| | |
| --- | --- |
| 当前版本 | **v1.0.0**（配置最简：内网自动填、外网填域名+端口、账号插件自填 · 端口提醒 · 面板一体化） |
| 开发者 | **oldkevin** |
| 协议 | MIT（见 [LICENSE](LICENSE)） |
| 产品名 | 收藏夹同步 |

---

## 特性亮点

| 特性 | 说明 |
| --- | --- |
| 账号体系 | 首次注册管理员，管理员增删用户 / 重置密码；用户名 + 密码登录，PBKDF2-HMAC-SHA256 加盐迭代哈希，30 天会话，兼容 HTTP Basic；数据按 `user_id` 完全隔离 |
| 一键连接 | 管理端「连接浏览器插件」卡片只剩两个输入框：**内网地址**按检测结果自动填好（含 8765 端口）、**外网地址**填域名 + 端口（如 https://fav.example.com:8765）；账号密码由用户在插件面板自填，管理端不保存也不下发 |
| 内外网自动切换 | 插件按「内网 → 外网 → 当前页 → 局域网枚举」顺序探测，哪个通就用哪个，换网络不用改设置 |
| 自动去重 | 忽略协议 / 大小写 / 默认端口 / 末尾斜杠 / `#锚点` / `utm_*` 跟踪参数 / 查询串顺序；`bookmarks(user_id, url_key)` 唯一，`bookmark_sources` 记录来源设备 |
| 设备管理 | 点进单台设备保留原目录树，文件夹勾选联动子项 + 半选、全选、批量改文件夹（转手动维护）、批量删除、回收站一键清空；支持合并重复设备 |
| 书签浏览 | 只读视图，设备 chips 筛选、目录树、多设备来源角标 |
| 书签管理 | 增删改查、分页、搜索、回收站恢复 |
| 快照 | 每台设备保留最近 10 份；管理端按设备筛选 / 分页 / 目录树预览 / 删除；插件可一键拉回本机历史备份（跳过已存在 URL） |
| 插件能力 | 立即同步、定时 / 变动触发（收藏夹一改 3 秒内上传）、按设备标签拉取其他设备书签、同步策略独立保存、内外网多地址探测降级（不再需要粘贴解析配置） |
| 多格式导出 | HTML（Netscape 书签）/ CSV（UTF-8 BOM）/ JSON；设备、浏览、快照均支持 |
| 三条通道 | TCP 8765 直连、Unix Socket `app.sock` 走飞牛统一网关（带 NAS 会话 Cookie）、自建反代前缀 |
| 多浏览器 | UA 识别真实浏览器品牌命名设备，MV3 service worker，最低内核 91 |

### 界面预览

> 插件面板一屏设置（780px 三列，示例数据）：![插件面板](docs/插件面板预览.png)

---

## 快速开始

### 1. NAS 安装

1. 应用中心搜索并安装官方 **`python312`** 运行时（fnOS 默认不预装 Python 3）。
2. 应用中心 →「手动安装」→ 上传 `dist/fn-bookmark-sync_1.0.0_all.fpk` → 选择安装空间 → 启动。
   - 若因端口声明安装失败，改用 `fn-bookmark-sync_1.0.0_all_noport.fpk` 对照包。
   - 系统不识别 `platform=all` 时改用 `fn-bookmark-sync_1.0.0_x86.fpk` / `fn-bookmark-sync_1.0.0_arm.fpk`。
3. 桌面只保留**一个**图标「收藏夹同步」，点开自动弹出新页面。

> 安装报错见 [安装失败排查](docs/安装失败排查.md)；装好了点图标没反应见 [点开无反应排查](docs/点开无反应排查.md)。

### 2. 注册管理员

第一次打开显示「首次使用 · 注册管理员」，填写用户名、显示名、密码（2–32 位用户名，6–128 位密码），创建后自动登录。注册入口只在没有任何用户时出现，且只能成功一次。之后在「用户管理」给其他人开账号。

### 3. 浏览器安装插件

1. 解压 `dist/fn-bookmark-sync-extension_1.0.0.zip` 到**固定目录**（不要放在临时目录，加载后不能移动）。
2. `chrome://extensions`（Edge 亦支持 `edge://extensions`）→ 开启「开发人员模式」→「加载解压缩的扩展」→ 选择解压目录。Vivaldi / Opera 用 `vivaldi://extensions` / `opera://extensions`。各浏览器入口与注意点见 [多浏览器支持](docs/多浏览器支持.md)。

### 4. 确认内外网地址

管理端「连接浏览器插件」卡片**常显**，只有两个输入框：

- **内网地址**：打开页面时已按本机检测结果**自动填好**（如 `http://192.168.1.10:8765`，端口沿用 8765），确认无误点「保存地址」即可；
- **外网地址**：在外网访问时用，填**域名 + 端口**（如 `https://fav.example.com:8765`），端口要跟实际对外端口一致；只有走 80/443 反代时才可省略端口。漏写端口时插件会自动再按 `:8765` 探测一次。

地址按「配置的内网地址 → 配置的外网地址 → 当前管理页地址 → 局域网自动枚举」排列；都没配时主地址就是你地址栏里的那个地址。插件按「上次可用 → 主地址 → 备用地址 → 其余候选」逐个探测 `/api/v1/health`，任一返回 JSON 即用，无需用户判断该填哪个。

> 账号密码不在管理端保存、也不下发，全部由用户在插件面板里自己填。`<br>`![连接卡片](docs/连接卡片预览.png)

### 5. 首次同步

打开插件栏 → 填**内网地址**（含 8765 端口）与**外网地址**（可留空）→ 填自己的**应用账号与密码** →「保存并同步」。成功后显示「已同步」，管理端「设备」页出现这台设备。插件默认**不会**定时或变动自动同步，需要时在面板里打开对应开关。

---

## 核心概念

### 去重规则

| 判定 | 例子 |
| --- | --- |
| 视为同一网址 | `https://github.com/`、`http://github.com#top`、`HTTPS://GITHUB.COM` |
| 视为同一网址 | `https://example.com/?utm_source=mail` 与 `https://example.com/` |
| 视为同一网址 | `https://example.com/?b=2&a=1` 与 `https://example.com/?a=1&b=2` |
| 视为不同网址 | `https://example.com/?a=1` 与 `https://example.com/?a=2`；不同路径或非默认端口 |

- 同步时先对单次上传去重，再与云端合并；已存在的记录不覆盖标题，只刷新时间。
- 浏览器里删掉的书签，云端同步后镜像移除；手动添加的不受影响。
- 删除设备只清理「没有其他设备提供」的书签，不会误删共用网址。

### 设备

每个浏览器配置文件是一台独立设备，UA 识别出的真实浏览器品牌作为默认名，插件面板里可手动改名。一台电脑装 Edge + Chrome 会出现两条，这是设计如此。

设备身份不再只靠随机 clientId：插件按「浏览器品牌 + 平台 + 屏幕 + 时区」算出一枚稳定指纹一并上报，重装或重新加载扩展后服务端自动认回原来那台设备，并把旧记录合并过去，不会多出一台。万一还是出现了重复，设备卡片上的「合并」可以手动选目标设备并入，备份与快照都会迁移过去。

### 快照

每次同步自动生成一份该设备的完整书签树快照，每台设备保留最近 10 份。可预览 / 下载 / 删除；插件面板底部「历史备份」选一份 →「拉回」，把该份本机历史备份整棵还原到浏览器，自动跳过已存在网址。

### 手动维护

在管理端新增、编辑、批量改文件夹的书签会转为 `manual` 来源，浏览器下次同步不会覆盖。删除进回收站，可恢复；「彻底移除」后允许下次同步重新带回。

---

## 界面导览

| 菜单 | 作用 |
| --- | --- |
| 连接浏览器插件 | 常显卡片：内网地址自动填入检测结果（端口沿用 8765），外网地址填域名 + 端口（反代才可省）；下方常驻端口与反代提醒，候选地址可展开查看 |
| 设备 | 设备列表 → 点进单台设备管理页：目录树勾选、全选、批量改文件夹、批量删除、单条编辑、设备视角回收站、导出 |
| 书签浏览 | **只读**：设备 chips 筛选 + 目录树，每条书签标注来源设备（多台来源显示多个角标） |
| 书签管理 | 全局增删改查、搜索、分页、新增、编辑、单条 / 批量删除、回收站恢复与一键清空 |
| 快照 | 按设备筛选 / 分页 / 目录树预览 / HTML·CSV·JSON 下载 / 单份·批量·按设备·全部删除；顶栏快照数可点击直达 |
| 用户管理 | 仅管理员可见：增删用户、重置密码、角色管理 |
| 设置 | 同步策略说明、历史快照入口、使用提示（同步策略在插件面板里调整，改动即时保存） |

顶栏是一条合并统计：设备数 / 书签数 / 快照数 / 最近同步时间。

---

## 网络与网关

服务同时监听三条通道，数据完全一致：

| 通道 | 基址 | 使用者 | 鉴权 |
| --- | --- | --- | --- |
| TCP 直连 | `http://<NAS-IP>:8765` | 插件、局域网访问 | Bearer 会话令牌（兼容 Basic） |
| 飞牛统一网关 | `https://<飞牛域名>/app/fn-bookmark-sync` | 桌面 Web 界面；插件也可候选 | 会话令牌 + 飞牛 NAS 登录态（插件带 Cookie） |
| 自建反代 | `https://<统一登录地址>/fn-api` | 插件（复用统一登录地址时） | Bearer 会话令牌 |

- 统一网关路径 `/app/fn-bookmark-sync` 由飞牛 nginx 管理，转发前校验 NAS 登录会话；未登录时网关返回 `invalid token`，插件判探测失败并自动降级局域网直连。
- **内外网地址**：管理端一次填好内网 / 外网地址后，插件在家走内网、在外走外网，自动探测切换。
- **对外端口**：外网同步必须让 `8765/tcp` 可达——路由器端口映射到本机，或反代到 `127.0.0.1:8765`。飞牛 FN Connect 只转发系统端口，**不会转发 8765**。
- 反代不限定工具：能把域名（+ 端口）转到 `127.0.0.1:8765` 并透传 Host / X-Forwarded-Proto / X-Forwarded-Prefix 即可。外网地址要写「域名 + 端口」，只有 80/443 反代才可省。写法见 [反向代理与统一登录地址](docs/反向代理与统一登录地址.md)。
- 通道拓扑、前缀注入、身份头信任边界见 [统一网关与内外网](docs/统一网关与内外网.md) 与 [API](docs/API.md)。

> 安全提醒：直连通道在 HTTP 上明文传输凭据，公网暴露 8765 前建议套 HTTPS 反代或限制来源 IP。

---

## FAQ

| 现象 | 处理 |
| --- | --- |
| 点图标没反应 / 白屏 | 先 `http://<NAS-IP>:8765` 直接打开确认服务正常，再看 [点开无反应排查](docs/点开无反应排查.md)；整页白屏多为旧缓存，`Ctrl+F5` 强刷 |
| 安装报「无法创建应用程序目录」 | 先确认已装 `python312`，再看 [安装失败排查](docs/安装失败排查.md) |
| 设备树是空的 | 同步时浏览器里没有书签，或已被删除 / 进回收站；用「书签浏览 → 全部」核对 |
| 修改文件夹后同步又变回去 | 改过的书签已转手动维护，正常不会覆盖；若被改回，检查是否又恢复了旧快照 |
| 插件提示 `invalid token` | 先在浏览器里打开并登录飞牛桌面再试；插件随后会自动尝试局域网直连 |
| 插件所有地址不可达 | 确认 8765 已放行、电脑与 NAS 同网段；外网需映射 8765 或配独立反代 |
| 旧插件提示 410 | 卸载旧插件，加载 `fn-bookmark-sync-extension_1.0.0.zip` |
| 还原后多出「本机历史备份」目录 | 预期行为，按时间命名；确认内容无误后可手动删掉该目录 |
| Firefox / Safari 能用吗 | 不能。仅支持 Chromium 内核（≥ 91），见 [多浏览器支持](docs/多浏览器支持.md) |

---

## 开发、构建与测试

```bash
# 构建
python tools/make_icons.py                            # 重新生成 LOGO
python tools/make_previews.py                          # 起本地服务 + Edge 无头截屏，重出 docs 两张界面预览
python tools/make_store_images.py                      # 由预览图生成商店 logo / promo / 截图（1280×800 与 1920×1080）
python tools/build_fpk.py                             # 主包 + 插件 zip（输出到 dist/）
python tools/build_fpk.py --platform x86 --no-zip     # 单架构包
python tools/build_fpk.py --platform arm --no-zip
python tools/build_fpk.py --no-port-config --no-zip   # 对照包（resource={}、无 .sc）

# 5 套自动化测试
python tests/smoke_test.py          # 227 项：端到端注册/登录/同步/去重/CRUD/设备树/浏览/隔离/地址识别
python tests/gateway_test.py        # 265 项：网关与反代前缀、内外网地址配置、设备指纹与合并、静态检查
node tests/endpoint_test.mjs        #  61 项：插件端点探测、内外网单填、网关降级、会话失效重登与凭证复用
node tests/config_import_test.mjs   #  27 项：地址手工填写、端口补全与多候选自动探测
python tests/fpk_lifecycle_test.py  # FPK 安装/启动/停止生命周期模拟、包内资源（需先构建 1.0.0 主包）
```

合计 580 项断言。前四套无需打包即可运行；`fpk_lifecycle` 需先执行 `python tools/build_fpk.py` 生成 `dist/fn-bookmark-sync_1.0.0_all.fpk`（需 bash）。

更多贡献指引见 [CONTRIBUTING.md](CONTRIBUTING.md)，版本变更见 [CHANGELOG.md](CHANGELOG.md)。

### 目录结构

```
server/
  server.py              HTTP + SQLite + 去重 + CRUD + 设备树 + 内外网地址（零第三方依赖）
  web/                   管理界面（设备管理 / 只读浏览 / 书签 CRUD / 快照）
extension/               浏览器插件（Manifest V3）
  shared.js              配置解析、账号登录、端点探测、书签工具
  background.js          定时/变动同步、其他设备回灌、本机历史备份还原
  popup.*                插件面板（连接 / 策略 / 状态 / 备份，全部功能一屏内）
fpk/
  manifest               版本 / 端口 / 桌面入口（内部标识不可改）
  cmd/main               安装钩子零副作用；start 负责启动与探活
  app/ui/config          唯一桌面图标（type=url，自动弹新页面）
  config/resource        port-config → fn-bookmark-sync.sc（放行 8765/tcp）
tools/build_fpk.py       同步源码 → app.tgz → 校验 checksum → 打 .fpk / 插件 zip
tools/make_icons.py      生成 LOGO（16 / 32 / 48 / 64 / 128 / 256）
tests/                   5 套自动化测试
docs/                    部署、API、排障文档
dist/                    发布产物（FPK 与插件 zip）
```

### 产物

| 文件 | 用途 |
| --- | --- |
| `fn-bookmark-sync_1.0.0_all.fpk` | 主安装包（纯 Python，通吃 x86 / ARM，含端口放行） |
| `fn-bookmark-sync_1.0.0_all_noport.fpk` | 对照包：`resource={}`、无 `.sc`；仅当主包因端口声明安装失败时使用 |
| `fn-bookmark-sync_1.0.0_x86.fpk` / `..._arm.fpk` | 单架构包，系统不识别 `platform=all` 时换用 |
| `fn-bookmark-sync-extension_1.0.0.zip` | 浏览器插件分发包（Chromium 系通用） |

### 接口速览

完整接口参考见 [docs/API.md](docs/API.md)。除注册与登录外均需 `Authorization: Bearer <会话令牌>`（兼容 HTTP Basic）。

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/api/v1/setup/register` | 首次注册管理员 |
| POST | `/api/v1/auth/login` | 用户名密码登录 |
| GET | `/api/v1/plugin-config` | 插件地址（内外网配置、内网检测结果、端口与反代提醒，不含账号） |
| GET / POST | `/api/v1/network` | 读 / 写内外网地址（写入仅管理员，值为空表示自动识别） |
| GET | `/api/v1/devices/tree?clientId=` | 单设备信息 + 保结构目录树 + 快照 |
| POST | `/api/v1/devices/merge` | 合并重复设备 `{from,to}`：备份与指纹并到目标，源设备移除 |
| GET | `/api/v1/browse?device=` | 只读书签浏览（带设备标记） |
| POST | `/api/v1/bookmarks/batch` | 批量改文件夹 `{ids, path}` |
| GET / POST | `/api/v1/bookmarks` | 列表（`q` / `limit` / `offset`）/ 新增 |
| PUT / PATCH | `/api/v1/bookmarks` | 编辑书签 |
| DELETE | `/api/v1/bookmarks?id=` 或 `?ids=` | 删除（进回收站） |
| GET | `/api/v1/bookmarks/trash` | 回收站列表 |
| DELETE | `/api/v1/bookmarks/trash?all=1` | 一键清空回收站 |
| POST | `/api/v1/bookmarks/restore` | 从回收站恢复 |
| GET | `/api/v1/snapshots?clientId=` | 该设备快照列表（插件还原用） |
| GET | `/api/v1/snapshots/manage?device=` | 管理端快照列表（带设备名与体积） |
| GET | `/api/v1/snapshot?id=` | 预览目录树；`&format=html\|csv\|json` 直接下载 |
| DELETE | `/api/v1/snapshot?id=\|ids=\|device=\|all=1` | 删除快照 |
| GET | `/api/v1/incoming?exclude=&device=` | 按设备拉取其他设备书签 |
| GET | `/api/v1/export?format=html\|csv\|json&device=` | 导出书签，`device` 按设备过滤 |
| POST | `/api/v1/sync` | 插件全量同步（自动去重） |

---

## 许可证

MIT License —— 详见 [LICENSE](LICENSE)。开发者：**oldkevin**。

