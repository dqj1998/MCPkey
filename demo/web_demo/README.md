# MCPkey Web Demo

把 **MCPkey 的带外(out-of-band) Passkey 否决闸** 做成一个可点击的网页 Demo：
页面上方是一个"已登录"的普通应用会话（mock 银行首页），但每次执行高风险工具调用
（如转账）都要再用**硬件密钥**做一次独立验证 —— 两者互不相干。Demo 演示 4 个场景：
正常放行、参数篡改被拒、用户拒绝被拒、会话重放被拦。

> 安全说明：本 Demo **只新增** `demo/web_demo/` 下的桥接层与前端，**未改动**
> `mcpkey_core/`、`mcpkey_gateway/` 的任何安全逻辑。核心目录经核查未被触碰。

---

## 目录结构

```
MCPkey/demo/web_demo/
├── __init__.py            # 包标记
├── server.py              # Python 桥 (stdlib http.server，零依赖)
├── spike_verify_fido2.py  # Spike-0 验证脚本
├── e2e_verify.py          # 端到端自检 (Playwright)
├── run_demo.sh            # 一键启动 fido2-node + 本桥
└── static/
    ├── index.html
    ├── style.css
    └── app.js
```

依赖（同级的 fido2 服务，需自行存在）：
`/Users/example/HDD/MCPkeyPrj/fido2-node`（由 `run_demo.sh` 自动定位，
或用 `FIDO2_DIR` 覆盖）。

---

## 怎么跑

### 1. 一键启动

```bash
cd MCPkey
bash demo/web_demo/run_demo.sh
```

脚本会：
- 以内存模式启动 `fido2-node`（默认 `:3001`）；
- 启动本桥（默认 `:8000`）；
- 关键环境变量：`FIDO_ORIGIN=http://localhost:8000`
  （**必须等于 demo 源站**，否则 `/auth/verify-assertion` 会因 origin 不匹配拒绝断言）。

启动后访问 **http://localhost:8000**。

### 2. 注册 Passkey（首次使用）

在 Demo 页面点 **「注册 Passkey」** 按钮即可。

> 该按钮走本桥代理（`/api/register/options`、`/api/register/result`），
> 并强制 `attestation:"none"` —— **不查 FIDO Metadata Service**，
> 因此在沙箱/离线环境（MDS 被限流返回 429）也能注册成功。
>
> 备选：访问 `http://localhost:3001/fido2.html` 手动注册（使用默认 attestation，
> 需要能访问 FIDO Metadata Service 的网络）。

### 3. 跑场景

在页面选择场景（正常流 / 参数篡改 / 用户拒绝 / 会话重放），点
**「Transfer Funds $500 → Alice」**，观察带外面板的时间线与结果。

---

## 自检（端到端）

```bash
cd MCPkey
python3 demo/web_demo/e2e_verify.py
```

脚本会真实拉起 fido2-node + 桥，用 Playwright 挂载**虚拟认证器**，
通过 Demo 页面点「注册 Passkey」按钮完成注册，再真实驱动 4 个场景并断言结果。
退出码 **0 = 全绿**。

前置：已安装 Playwright Chromium

```bash
python3 -m pip install playwright
python3 -m playwright install chromium
```

也可单独运行 Spike-0 原始验证：

```bash
python3 demo/web_demo/spike_verify_fido2.py
```

---

## 数据流（一次正常转账）

```
浏览器 app.js
  └─ POST /api/intercept            (Round 1: 网关要求 challenge)
       └─ McpKeyGateway.intercept() → {challenge_required, challenge, rpId, argsHash}
  └─ navigator.credentials.get()   (硬件密钥签名，带外、独立于登录态)
  └─ POST /api/webauthn/assert      (转发 fido2-node /auth/verify-assertion)
       └─ 返回 proof_session
  └─ POST /api/intercept            (Round 2: 带上 proof_session + argsHash)
       └─ McpKeyGateway.intercept() → verified:true  → 转账执行
```

`/api/offline-replay` 直接调用 `McpKeyGateway` 的离线重放保护做演示。

---

## 已知限制

- **虚拟认证器**：自检用模拟 ctap2 设备，验证的是流程/集成逻辑，非真实硬件行为。
- **attestation:none**：Demo 注册刻意绕开 MDS；真实生产部署可用默认 attestation（需 MDS 可达）。
- **内存模式**：`run_demo.sh` 用 `STORAGE_TYPE=mem`，重启后已注册密钥丢失，需重新注册。
- 核心安全逻辑（`mcpkey_core/`、`mcpkey_gateway/`）未经本 Demo 改动，其正确性需独立审计。
