# 理想汽车 · 真实能耗账本

一个本地优先的车辆能耗统计软件。它从理想汽车 App 的里程 / 充电接口同步真实车辆数据，再严格按下面的公式计算综合能耗：

```text
能耗 = (总充电量 − 车辆剩余电量) ÷ 总公里数
```

界面同时显示 `kWh/km` 和更常用的 `kWh/100km`。所有数据、令牌、接口快照都保存在本机，不上传任何第三方服务器。

> 本项目是个人自用、非官方工具。接口资料来自 [理想汽车里程能耗与充电记录接口笔记](理想汽车里程能耗与充电记录接口笔记.md)，登录与签名实现参考了 MIT 许可的 [C3H3-AI/ha-lixiang](https://github.com/C3H3-AI/ha-lixiang)。请只用于本人账号、本人车辆，保持低频同步。

## 下载与安装

- **Windows 原生版**：[`LiEnergyLedger.exe`](https://github.com/zdn-lll/li_energy/releases/download/v1.3.6/LiEnergyLedger.exe)（Windows 10/11，64 位）。双击后直接在原生窗口里显示界面，不打开浏览器；首次启动会在 EXE 同目录创建 `li-energy-data` 保存数据和加密密钥。
- **Android 版**：[`LiEnergyLedger-android.apk`](https://github.com/zdn-lll/li_energy/releases/download/v1.3.6/LiEnergyLedger-android.apk)（Android 7.0+，arm64-v8a / x86_64）。安装后界面直接显示在 App 内；数据保存在应用私有目录。仅官方 H5 短信验证页、文件选择与 CSV 下载会调用系统组件。
- 两个原生包都与本仓库的 Python 前端/后端使用同一套界面与公式；Windows 版已在本机 Windows 11 验证，Android 版已在 Android 11（API 30）模拟器验证。Android 侧载 APK 使用调试证书签名，正式上架需替换自己的发布签名。
- 如需沿用源码模式已有的本机数据：关闭软件后，把 `data/li_energy.sqlite3` 和 `data/.vault.key` 复制到 EXE 同目录的 `li-energy-data` 文件夹，再启动 EXE。安装包本身不包含任何用户账号、令牌或数据库；Android 版使用独立的应用私有数据。
- 生成的 CSV 在 Android 上保存到系统 `Download` 目录；在 Windows 浏览器源运行时由浏览器下载。

![总览](screenshots/overview.png)

## 功能

- **总览**：按你指定的公式给出全周期真实综合能耗，并用可核对的算式展示「累计充电量 / 剩余电量 / 累计里程」三个分项。
- **月度账本**：逐月里程、充电量、官方驱动电耗、**百公里充电量**；点击月份可看每日里程与官方驱动电耗。悬停或点按图表可查看单日里程、官方驱动电耗与驱动电耗（kWh/100km，键盘聚焦同样可用）；异常日会被标记但**不会自动删除**。
- **充电记录**：合并 `chargingType=1/2/3/4`（直流快充、交流慢充、5C 超充、理想超充）四类月度统计；可按月拉取单次充电明细。
- **数据源**：展示登录状态、同步进度、累计里程缓存、最近 160 份原始 JSON 快照；支持导出月度 CSV、导入每日 CSV。
- **设置**：车辆 VIN、平台分支、电池容量、SOC / 剩余 kWh 口径、手动校准累计值、手机号登录、短信验证引导、令牌导入、退出与清空。同步时会自动读取车辆 SOC（VSS 信号）；手动填写仍作为接口不可用时的后备。
- **凭据保护**：密码不写入本地数据库；触发新设备短信验证时仅在内存中暂存（最长 15 分钟），成功、取消或到期立即清除。access_token、refresh_token、cookie 与 x-chj 签名身份用 Fernet 加密后存入本地 SQLite。
- **演示数据**：没有账号也可以先点「先看演示数据」；数据按接口笔记中的 2026 年口径构造，界面会明确标注为演示。

| 月度账本 | 充电记录 |
| --- | --- |
| ![月度账本](screenshots/monthly.png) | ![充电记录](screenshots/charges.png) |

| 设置 | Android 界面（模拟器实测） |
| --- | --- |
| ![设置](screenshots/settings.png) | ![Android 界面](screenshots/mobile_overview.png) |

## 启动（源码 / 浏览器模式）

要求 Python 3.10+（本机用 Python 3.14 验证）。若只需要独立软件，直接下载上面的 EXE 或 APK，不需要安装 Python。

```powershell
python -m pip install -r requirements.txt
python run.py
```

Windows 用户也可以直接双击 [`启动理想能耗统计.bat`](启动理想能耗统计.bat)：脚本会优先使用项目内 `.venv`（如果存在），并在缺少依赖时自动执行一次 `pip install -r requirements.txt`。

启动后会自动打开 <http://127.0.0.1:8765/>；端口被占用时会自动顺延到 8766–8785。只监听 `127.0.0.1`，不暴露到局域网。

```powershell
python run.py --port 9000        # 指定端口
python run.py --no-browser       # 不自动打开浏览器
```

## 构建原生安装包

### Windows EXE

```powershell
powershell -ExecutionPolicy Bypass -File scripts\build_windows.ps1
```

脚本安装 PyInstaller / pywebview 后调用 `desktop.py`，生成 `dist\LiEnergyLedger.exe`。程序通过本地 Flask 提供接口，用系统 WebView2 在原生窗口中显示同一套界面；不需要打开浏览器。数据保存在 EXE 同目录的 `li-energy-data`（若目录只读则回退到 `%LOCALAPPDATA%\LiEnergyLedger`）。

### Android APK

构建机需要 JDK 17+、Android SDK Platform 34，以及 **Python 3.12** 作为 Chaquopy 的构建解释器（Chaquopy 17.2 在 3.14 上暂无 `cryptography` 的 Android wheel；应用内嵌解释器为 3.12，源码仍兼容 3.10+）。

```powershell
$env:JAVA_HOME = "C:\Program Files\Android\Android Studio\jbr"
$env:ANDROID_HOME = "$env:LOCALAPPDATA\Android\Sdk"
$env:LI_ENERGY_BUILD_PYTHON = "C:\Path\To\Python312\python.exe"
powershell -ExecutionPolicy Bypass -File scripts\build_android.ps1
```

脚本调用 `android\gradlew.bat assembleRelease`，并把产物复制为 `dist\LiEnergyLedger-android.apk`。`android/local.properties` 由脚本按本机 SDK 路径生成，不纳入版本库。工程使用 AGP 9.3.1、Gradle 9.6.1、Chaquopy 17.2.0；`minSdk 24`、`targetSdk 34`，只打包 `arm64-v8a` 与 `x86_64` 两种 ABI。仓库内的 Android 登录/同步逻辑由 Gradle 在构建前从根目录 `li_energy/` 同步到 `android/app/build/python-src`，避免复制第二份源码。

Windows 侧账号、Cookie、VIN 与数据库只保存在本机；Android 侧保存在应用私有目录（不备份）。仓库本身不包含任何用户账号、VIN、令牌、数据库或本地路径。

## 使用真实车辆

1. 打开「设置」，填写 **17 位 VIN**。文档中的理想 i6 选「新平台（L / i / X）」；理想 ONE 等 M 系选「M 系」。不确认时可用「自动判断」。
2. 在「账号连接」里选择一种方式：
   - **手机号 / 短信验证**：走 App 的 PAKE 流程；新设备触发短信风控时，会弹出引导，在所选身份对应的理想官方 H5 页面完成滑块与短信验证，软件检测到设备受信任后自动继续登录。登录前可选择「理想同学」独立登录位：首次在新设备登录仍需完成一次官方短信验证，但验证页使用理想同学自己的入口，不占用手机「理想汽车」App 的登录位。
   - **令牌导入**：粘贴 `access_token`，可选 `refresh_token`、`device_id`。没有 `hac_key/key_id` 时会调用 keySuite 自动派生本设备签名身份；来自理想同学的 `LISA-` 令牌请选择对应的登录身份。
3. 在「剩余电量口径」里填写电池额定容量（只需一次，接口只返回 SOC 百分比，不返回 kWh），然后选择：
   - `SOC × 电池容量`：打开页面或同步时会自动从车辆接口读取当前 SOC（%），软件折算成 kWh；
   - `直接填写剩余 kWh`：若你已知道 BMS 剩余电量，直接填写。
4. 点击右上角「同步车辆数据」。同步成功后回到「总览」，电池卡片会显示 SOC 与车辆最近上报时间。
5. 平时可以只做低频同步，SOC 会随同步自动更新；接口不可用或登录会话过期时，仍可在「更新电量」中手动覆盖。

> 自动 SOC 从哪里来？travel / chargeRecords 不提供当前电量；软件额外调用官方 App 的 VSS 信号批量接口，读取 `Vehicle.Powertrain.Battery.ResidueBattery`（百分比）。该通道需要密码登录生成的会话 cookie 换取短时 OAuth scope，所以仅导入 access_token 时不能自动读取；登录会话失效后，需要重新用手机号 + 密码登录（可能触发短信验证）。软件会用同一 cookie 依次尝试「理想汽车」与「理想同学」两个 OAuth client：实测手机 App 顶掉主 App 会话后，主 client 返回 `login_required`，但理想同学 client 仍能换取 VSS scope 并读到 SOC。两者都失败时仅提示重新登录，不会把 SOC 清零。界面显示车辆最近一次上报时间；电池容量仍需手动填写一次。

### 新设备短信验证

手机号登录如果返回 `require=SMS_CODE`（新设备风控），软件不会只报错，而是打开一个验证引导：

1. 点击「打开官方验证页」，在所选登录身份对应的理想官方 H5 页面用同一手机号登录，完成滑块验证并输入短信验证码。
2. 回到原窗口，软件用**同一个 `device_id`** 尝试 PAKE 登录；设备被标记为受信任后，自动派生签名身份、保存 token 并继续同步。
3. 验证码只在官方页面输入，本软件不读取、不保存验证码。为了完成同一设备的 token 换取，手机号与密码会短暂保存在服务进程内存中；验证成功、取消或 15 分钟到期后立即清除，不写入 SQLite。

- 选择「理想汽车」时，引导页使用主 App 的 `/app-auth` H5 入口。
- 选择「理想同学」时，引导页改用理想同学自己的 `/app-auth/livis` 入口（`client_id=40amUDKOdqQTaGDONZC1oY`、`scope=iam:client:type:lisa`、`prompt=login`）；它会把同一个 `device_id` 绑定到理想同学登录流程，不会再通过主 App 的 H5 登录，因此不会占用/挤掉手机「理想汽车」App 的登录位。
- **首次在新设备上使用理想同学登录位，官方风控仍会要求完成一次短信验证**；这一步无法从软件侧绕过。完成一次设备信任后，同一 `device_id` 后续登录通常不再要求验证码，软件会复用已保存的登录态，只有手动重新登录或会话过期才会重新验证。

![短信验证引导](screenshots/sms_verify.png)

> 说明：滑块验证码由理想官方页面负责，无法在服务端自动完成；PAKE 换取 token 仍需要账号密码。只有短信验证码、没有密码的账号，请先在官方 App 设置密码，或使用「令牌导入」。

### 和手机 App 同时登录

「理想汽车」登录位与手机 App 共用同一个 OAuth client，重复密码登录可能把手机 App 挤下线。要同时在线，请在登录表单的「登录身份」选择 **理想同学 · 独立登录位**：

- 使用独立的 OAuth client（`LISA-` 会话，参考实现实测约 90 天）和独立的 keySuite 签名身份，因此不占用手机「理想汽车」App 的登录位。
- 上游参考项目在同一辆车上实测，理想同学登录位的实时状态、车控、充电统计/明细、里程统计等功能与主 App 一致；本软件使用它登录后同样会读取 travel / chargeRecords 与 VSS SOC。
- 新设备首次登录仍可能需要先在**理想同学自己的 H5** 完成滑块 + 短信；设备信任按 `device_id` 全局生效，完成验证后软件才会按所选身份走 PAKE，不会通过主 App 的 H5 进行登录。
- 切换登录位需先点右上「退出」，再用另一身份登录。登录后软件只使用 refresh_token 免密续期，不会反复密码登录；只有手动重新登录才可能影响对应登录位。
- 家人/授权账号可能缺少部分服务权限；若无法换到 VSS scope，软件会回退到主 client 重试，仍失败则保留手动 SOC 后备。

### 能耗口径

- **总充电量**：`chargeRecords/monthlyStatistics` 的 1/2/3/4 四类充电逐月求和。四类全部成功才写入；任何一类失败都不会用旧数据或部分数据悄悄覆盖。
- **百公里充电量**（原来的“充电口径”）：本月充电量 ÷ 本月里程 × 100，单位 kWh/100km。它把当月充进电池的电（含充电损耗）摊到里程上，**不是官方驱动电耗，也不是按电池放电测得的实际日耗**；CSV 列名同步改为“百公里充电量(kWh/100km)”。
- **总公里数**：优先用 `travel/all/aggregate` 的累计里程；如果该字段缺失，会回退到月度里程合计，并在首页标明来源。可在设置里手动校准。
- **车辆剩余电量**：`SOC% × 电池容量`，或直接填写的 kWh。可在设置里手动校准累计值。
- 两个换算：`kWh/km = (总充电量 − 剩余电量) / 总公里数`；界面主数字为 `kWh/100km`，即再乘 100。

这个公式回答的是「累计充入的电，扣掉现在还留在电池里的电，平均每公里用掉多少」。如果统计区间不是车辆交付起点，或初始电量不为 0，结果会受到统计口径影响；请用「累计值校准」或把口径理解为当前账本的区间估算。软件不会替换成官方驱动电耗，也不会静默剔除 5/2 这类异常日。

### 每日「实际电量消耗」能直接拿吗？

不能。官方 travel 接口的日 / 月 `elecEnergy` 是**驱动电耗**（车辆行驶产生的驱动用电），不含空调、车机、哨兵/待机、电池保温等非驱动用电，也不含充电损耗。现有接口同时没有历史 SOC 序列：VSS 只给当前 SOC，`chargeRecords` 只有充电事件和充电量。因此历史每一天的实际消耗无法从现有接口补算。

如果每天固定时刻（或多次）记录 SOC，并按充电事件汇总当天充入电量，可以估算：

```text
当日实际消耗 ≈ 当日充入电量 + (前一天末剩余电量 − 当日末剩余电量)
剩余电量 = SOC% × 可用电池容量
```

这需要持续采样（软件常开或系统计划任务）并处理车辆休眠、采样时刻与充电量口径，属于估算值，不是官方实测。本软件目前在打开页面或每次同步时读取当前 SOC，不保存连续历史，所以不会伪造每日实耗；逐日拆解图明确标注为「官方驱动电耗」。顶部主指标仍按你指定的 `(总充电量 − 剩余电量) ÷ 总公里数` 计算，不受这个限制影响。

## 接口与实现

新平台（i6 / L / i / X）：

```text
GET /ssp-travel-x-service/v1-0/travel/months/{VIN}
GET /ssp-travel-x-service/v1-0/travel/monthly/{YYYY}/{M}/{VIN}
GET /ssp-travel-x-service/v1-0/travel/all/aggregate/{VIN}
GET /ssp-travel-x-service/v1-0/travel/daily/aggregate/{VIN}?startDate=YYYY-MM-DD&endDate=YYYY-MM-DD
```

充电记录：

```text
GET /bsp-vcp-message/v1/app/vehicle/chargeRecords/monthlyStatistics?vin={VIN}&chargingType={1..4}
GET /bsp-vcp-message/v1/app/vehicle/chargeRecords/monthly?vin={VIN}&dt={YYYY}-{M}&chargingType={1..4}
```

车辆当前 SOC（VSS 实时信号，可选）：

```text
POST /ssp-cloud-vss-service/mobile/vss/get-batch
Authorization: Bearer <vss:get-batch scope token>
body: {"vin": "{VIN}", "paths": ["Vehicle.Powertrain.Battery.ResidueBattery"]}
```

scope token 需要登录会话 cookie 向 `https://id.lixiang.com/api/auth` 换取（`response_type=token`、`audience=1j0vgTqagJUHuT6nLmbTGx`），与 travel / chargeRecords 使用的主 token 分开。软件在打开页面或同步时读取一次，不常驻轮询。

M 系（理想 ONE 等，通用解析、未实车验证）：

```text
GET /ssp-as-mobile-api/v3-0/vehicles/energy-cost/list/{VIN}
GET /ssp-as-mobile-api/v3-0/vehicles/energy-cost/total/{VIN}
GET /ssp-as-mobile-api/v3-0/vehicles/energy-cost/monthly/{YYYY}/{M}/{VIN}
```

实测的 `/travel/months` 返回不是扁平数组，而是 `data.yearEnergyList[].monthlyEnergyList[]`，月行只有 `month` 和 `travelMil`；解析器会补全年份并展平。`/travel/all/aggregate` 的 `day` 与字符串形式的 `travelMileage` 也已兼容。

请求签名实现了 ha-lixiang 的 x-chj 配方：`Content-MD5 = base64(MD5(body))`，11 段字段用换行拼接后再补一个换行，`x-chj-sign = base64(HMAC-SHA256(hac_key, data))`。`x-chj-app-version` 与签名第 2 段必须一致，默认 `8.25.4-10463`，可在设置里调整。登录流程为 PAKE（`/api/idps` → `/api/login` → `/api/token`），随后调用 `/ddes/v1-1/app/key-suite` 派生 `hac_key/key_id`。若服务端返回 `100105`，会先用 `refresh_token` 续期，再重试一次。

## 数据与安全

- 数据目录：`data/li_energy.sqlite3`。
- 加密密钥：`data/.vault.key`；凭据使用 Fernet 加密后存表。密钥与数据库同机存放，能防止明文落盘，但不能防御已经以同一 Windows 用户运行的恶意程序。
- 原始响应快照：`snapshots` 表，最多保留 160 份，便于 App 版本变化时排查字段问题。
- 退出账号只清除令牌和签名身份；「清空全部数据与登录态」会同时删除里程、充电、快照、凭据和设置，且不可恢复。
- 修改 VIN 时，软件会清空旧的里程 / 充电数据，防止两辆车的数据混账。

## 测试

```powershell
python -m unittest discover -s tests -v
```

共 82 个测试，覆盖：

- 公式计算、单位换算、数据缺失与异常日标记；
- 充电 4 类聚合、充电明细、月度 / 每日 / 累计里程解析、CSV 中英文表头；
- HMAC 11 段签名、`dt=YYYY-M` 不补零、4 类充电请求；
- 登录 PAKE 原语、keySuite 密钥加载、加密 Vault；理想同学独立 OAuth client、LISA 身份派生、refresh 使用对应 client；
- 新设备短信验证：H5 引导 URL 参数、同一 `device_id` 复用、挑战成功 / 取消 / 过期 / 限流、密码清除；
- 同步成功写入、鉴权过期自动续期、失败不覆盖旧账本；VSS SOC 自动读取、双 OAuth client scope 回退、`/api/battery/refresh` 免完整同步刷新、会话缺失时的后备；
- Flask API 的演示数据、CSV 导入、VIN 变更清库、敏感字段不泄漏、导出与重置。

> 说明：真实账号的 travel / chargeRecords 同步与 VSS SOC 读取已在本机验证；M 系实车、H5 滑块 + 短信的完整端到端流程仍建议按需复核。自动化测试使用伪造客户端覆盖请求编排、错误处理与写入原子性。

## 已知限制

- 非官方接口，App 版本升级后路径、字段或签名规则可能变化；可在「数据源」查看快照，在设置里调整 App 版本。
- M 系 energy-cost 接口只在代码层实现了通用解析，尚未用实车样本验证。
- 自动 SOC 依赖手机号 + 密码登录产生的会话 cookie；仅导入令牌或会话过期时无法自动读取，只能手动填写。VSS 返回的是车辆最近一次上报值，车辆休眠时可能不是秒级实时；SOC 折算成 kWh 仍需要手动填写一次电池容量。
- 短信验证依赖理想官方 H5 页面的滑块/验证码；本软件不绕过滑块，也不接触验证码。PAKE 换取 token 仍需要密码；纯短信、无密码登录请使用令牌导入。
- 使用「理想汽车」登录位重复密码登录可能让手机 App 下线；要同时在线请改用「理想同学」独立登录位。首次在新设备使用理想同学登录位仍需一次官方短信验证（验证页使用理想同学 client，不占用主 App 登录位），完成设备信任后同一设备通常不再要求验证码。无论哪种身份，都应低频登录/同步，避免触发账号风控。
- 密码登录的 PAKE 流程无法用短信验证码替代；只有短信、没有密码的账号请先在官方 App 设置密码，或使用「令牌导入」（理想同学的 `LISA-` 令牌请选择对应身份）。
- 每日 / 每月 `elecEnergy` 是官方**驱动电耗**，不是包含空调、车机、待机和充电损耗的实际总耗电；每日值只有 0.1 kWh 精度，月度合计优先，不拿每日值反推月度总额。
- 当前为手动触发同步，没有后台定时任务。需要定时运行时可用系统计划任务调用同一接口；不要高频轮询。

## 目录

```text
run.py                         启动器（源码 / 浏览器模式）
desktop.py                     Windows 原生窗口入口（pywebview）
启动理想能耗统计.bat             Windows 双击启动（源码模式）
assets/                        EXE / APK 图标源文件
android/                       Chaquopy + WebView Android 工程
scripts/                       build_windows.ps1 / build_android.ps1
dist/                          本地构建输出（安装包不提交，发布到 GitHub Releases）
li_energy/
  web.py                       Flask 路由与静态页面
  auth.py                      登录 / 短信验证引导 / 令牌导入 / 刷新 / 退出
  sms_auth.py                  新设备短信验证的内存挑战与自动检测
  pake_login.py                PAKE 登录实现（改编自 ha-lixiang）
  key_suite.py                 keySuite 签名身份派生（改编自 ha-lixiang）
  li_client.py                 x-chj 签名与接口客户端
  vss.py                       当前 SOC（VSS 信号）读取与解析
  sync.py                      后台同步、续期重试、充电明细
  parsers.py                   容忍字段差异的响应解析
  core.py                      公式 / 异常日 / 官方对照
  service.py                   总览与导出组装
  db.py                        SQLite 持久化
  vault.py                     Fernet 本地加密
  demo.py                      演示数据
  static/                      中文仪表盘（原生 HTML/CSS/JS，无 CDN）
tests/                         82 个单元 / 集成测试
screenshots/                   本次构建的界面截图
THIRD_PARTY_NOTICES.md         ha-lixiang MIT 许可与署名
```

第三方署名与 MIT 许可文本见 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。
