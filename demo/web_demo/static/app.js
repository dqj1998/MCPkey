const I18N = {
  zh: {
    banner: "● 已登录：Alice ｜ Session 有效期 7 天 ｜（普通应用会话，与下方硬件验证无关）",
    bank: "Mock Bank",
    accountHolder: "账户持有人",
    balance: "余额",
    account: "账号",
    recentTx: "近期交易",
    salary: "工资",
    takeout: "外卖",
    scenarioTitle: "选择演示场景",
    normal: "正常流",
    tamper: "参数篡改",
    reject: "用户拒绝",
    replay: "会话重放",
    descNormal: "正常执行转账操作，通过硬件密钥进行带外验证。",
    descTamper: "模拟恶意应用篡改转账参数（如金额改为 $9999），硬件验证将因参数哈希不匹配而拒绝。",
    descReject: "用户在硬件验证弹窗中点击取消/拒绝，操作终止。",
    descReplay: "模拟攻击者截获并重放已使用的硬件签名，系统将拦截重放攻击。",
    noteSession: "上方登录态是 App 已有会话；MCPkey 是叠加其外的硬件否决闸，两者互不相干。",
    registerBtn: "首次使用：注册 Passkey",
    noteFido2: "如需在 fido2 服务器手动注册，也可打开 fido2.html。",
    oobHeader: "⚠ 高风险操作 ｜ 需硬件密钥确认（out-of-band，独立于上方登录态与银行首页）",
    stepVerify: "设备验证",
    stepResult: "结果",
    transferBtn: "Transfer Funds $500 → Alice",
    transferReplayBtn: "执行会话重放测试",
    replayLegit: "合法调用已找到并消费",
    replayBlocked: "重放尝试已被拦截",
    resultOk: "已转账 $500 给 Alice（硬件验证通过）",
    resultFailed: "验证失败",
    resultReject: "用户拒绝，操作取消",
    errTamper: "参数哈希不匹配，疑似参数被篡改，请求已拦截。",
    errMissingProof: "缺少 proof_session，验证失败。",
    errChallengeExpired: "挑战票据未找到或已过期。",
    errFido2Verify: "FIDO2 会话验证失败。",
    regRegistering: "注册中…",
    regFailed: "注册失败: ",
    regOk: "✅ 已注册 Passkey，可执行转账场景",
    regError: "注册出错: ",
    regAlready: "✅ Passkey 已注册（重复注册已跳过）",
    regClearHint: "若仍看到多个 Passkey，请到 chrome://settings/passkeys 清理旧 Passkey 后重新注册。",
    txTransfer: "转账 Alice",
    callInputTitle: "攻击者输入",
    tamperOriginal: "原始调用",
    tamperModified: "篡改后",
    tamperNote: "参数哈希不匹配，请求被硬件否决闸拦截。",
    replayConsumed: "已消费的 proof_session",
    replayReused: "攻击者复用同一会话重放",
    replayNote: "一次性消费：同一 proof_session 不可重复使用，重放被拦截。"
  },
  en: {
    banner: "● Signed in: Alice ｜ Session valid 7 days ｜ (regular app session, unrelated to the hardware verification below)",
    bank: "Mock Bank",
    accountHolder: "Account holder",
    balance: "Balance",
    account: "Account",
    recentTx: "Recent transactions",
    salary: "Salary",
    takeout: "Takeout",
    scenarioTitle: "Select demo scenario",
    normal: "Normal",
    tamper: "Tampering",
    reject: "Reject",
    replay: "Replay",
    descNormal: "Execute a normal transfer, verified out-of-band via hardware key.",
    descTamper: "Simulates a malicious app tampering with transfer params (e.g. amount → $9999); hardware verification rejects due to argsHash mismatch.",
    descReject: "User clicks cancel/reject in the hardware verification prompt; operation aborts.",
    descReplay: "Simulates an attacker intercepting and replaying a used hardware signature; the system blocks the replay.",
    noteSession: "The sign-in above is the app's existing session; MCPkey is an extra hardware veto gate on top of it — the two are independent.",
    registerBtn: "First time? Register Passkey",
    noteFido2: "To register manually on the fido2 server, you can also open fido2.html.",
    oobHeader: "⚠ High-risk operation ｜ Hardware key confirmation required (out-of-band, independent of the sign-in state and bank home above)",
    stepVerify: "Device verify",
    stepResult: "Result",
    transferBtn: "Transfer Funds $500 → Alice",
    transferReplayBtn: "Run replay test",
    replayLegit: "Legitimate call found & consumed",
    replayBlocked: "Replay attempt blocked",
    resultOk: "Transferred $500 to Alice (hardware verification passed)",
    resultFailed: "Verification failed",
    resultReject: "User rejected, operation cancelled",
    errTamper: "Args hash mismatch; possible parameter tampering, request blocked.",
    errMissingProof: "Missing proof_session; verification failed.",
    errChallengeExpired: "Challenge ticket not found or expired.",
    errFido2Verify: "FIDO2 session verification failed.",
    regRegistering: "Registering…",
    regFailed: "Registration failed: ",
    regOk: "✅ Passkey registered — you can run a transfer scenario",
    regError: "Registration error: ",
    regAlready: "✅ Passkey already registered (re-registration skipped)",
    regClearHint: "If you still see multiple Passkeys, clear the old ones at chrome://settings/passkeys and register again.",
    txTransfer: "Transfer to Alice",
    callInputTitle: "Attacker Input",
    tamperOriginal: "Original call",
    tamperModified: "Tampered call",
    tamperNote: "Args hash mismatch → request blocked by the hardware veto gate.",
    replayConsumed: "Consumed proof_session",
    replayReused: "Attacker reuses the same session to replay",
    replayNote: "One-time consumption: the same proof_session cannot be reused → replay blocked."
  },
  ja: {
    banner: "● ログイン中：Alice ｜ セッション有効期間 7 日 ｜（通常のアプリセッション。下のハードウェア検証とは無関係）",
    bank: "Mock Bank",
    accountHolder: "口座名義人",
    balance: "残高",
    account: "口座番号",
    recentTx: "最近の取引",
    salary: "給与",
    takeout: "出前",
    scenarioTitle: "デモシナリオを選択",
    normal: "正常",
    tamper: "改ざん",
    reject: "拒否",
    replay: "リプレイ",
    descNormal: "通常の送金を実行。ハードウェアキーによる帯域外検証を経る。",
    descTamper: "悪意あるアプリが転送パラメータ（金額を $9999 になど）を改ざんするのをシミュレート。引数ハッシュ不一致によりハードウェア検証が拒否する。",
    descReject: "ユーザーがハードウェア検証ダイアログでキャンセル／拒否をクリックし、操作は中止される。",
    descReplay: "攻撃者が使用済みハードウェア署名を傍受・再送するのをシミュレート。システムがリプレイをブロックする。",
    noteSession: "上のログインはアプリ既存のセッション。MCPkey はその上に重なるハードウェア拒否ゲートであり、両者は無関係。",
    registerBtn: "初回は：Passkey を登録",
    noteFido2: "fido2 サーバーで手動登録する場合は fido2.html を開いてもよい。",
    oobHeader: "⚠ 高リスク操作 ｜ ハードウェアキー確認が必要（帯域外。上のログイン状態・銀行ホームとは独立）",
    stepVerify: "デバイス検証",
    stepResult: "結果",
    transferBtn: "送金 $500 → Alice",
    transferReplayBtn: "リプレイテストを実行",
    replayLegit: "正当な呼び出しを検出・消費しました",
    replayBlocked: "リプレイ試行をブロックしました",
    resultOk: "Alice へ $500 送金完了（ハードウェア検証通過）",
    resultFailed: "検証失敗",
    resultReject: "ユーザーが拒否、操作キャンセル",
    errTamper: "引数ハッシュ不一致、パラメータ改ざんの可能性あり。リクエストをブロックしました。",
    errMissingProof: "proof_session がありません。検証に失敗しました。",
    errChallengeExpired: "チャレンジチケットが見つからないか、期限切れです。",
    errFido2Verify: "FIDO2 セッション検証に失敗しました。",
    regRegistering: "登録中…",
    regFailed: "登録失敗: ",
    regOk: "✅ Passkey 登録済み — 送金シナリオを実行可",
    regError: "登録エラー: ",
    regAlready: "✅ Passkey は既に登録済み（再登録はスキップしました）",
    regClearHint: "それでも複数の Passkey が表示される場合は、chrome://settings/passkeys で古い Passkey を削除してから再登録してください。",
    txTransfer: "Alice へ送金",
    callInputTitle: "攻撃者の入力",
    tamperOriginal: "元の呼び出し",
    tamperModified: "改ざん後の呼び出し",
    tamperNote: "引数ハッシュ不一致 → ハードウェア拒否ゲートがリクエストをブロック。",
    replayConsumed: "消費済み proof_session",
    replayReused: "攻撃者が同一セッションを再利用してリプレイ",
    replayNote: "使い捨て消費：同一 proof_session の再使用は不可 → リプレイをブロック。"
  }
};

let lang = localStorage.getItem('mcpkey_lang') || 'zh';

function t(k) {
    return (I18N[lang] && I18N[lang][k] != null) ? I18N[lang][k] : I18N.zh[k];
}

// The protected core returns English errors regardless of UI language; map the
// known ones to localized text so the demo result area is fully translated.
const SERVER_ERROR_MAP = [
    { re: /hash mismatch|parameter tampering|request blocked/i, key: 'errTamper' },
    { re: /missing proof_session/i, key: 'errMissingProof' },
    { re: /challenge ticket not found or expired/i, key: 'errChallengeExpired' },
    { re: /fido2 session verification failed/i, key: 'errFido2Verify' },
];
function localizeServerError(msg) {
    for (const { re, key } of SERVER_ERROR_MAP) {
        if (re.test(msg)) return t(key);
    }
    return msg;
}

function applyLang() {
    document.documentElement.lang = lang;
    document.querySelectorAll('[data-i18n]').forEach(el => {
        const k = el.getAttribute('data-i18n');
        if (k) el.textContent = t(k);
    });
    
    if (currentScenario) {
        scenarioDesc.textContent = t('desc' + currentScenario.charAt(0).toUpperCase() + currentScenario.slice(1));
        btnTransfer.textContent = (currentScenario === 'replay') ? t('transferReplayBtn') : t('transferBtn');
    }
    
    updateToggleActive();
}

function updateToggleActive() {
    document.querySelectorAll('.lang-btn').forEach(btn => {
        if (btn.getAttribute('data-lang') === lang) {
            btn.classList.add('active');
        } else {
            btn.classList.remove('active');
        }
    });
}

// Utility for base64url decoding
function base64urlDecode(base64urlString) {
    // Add removed at end '='
    let padding = '='.repeat((4 - base64urlString.length % 4) % 4);
    let base64 = (base64urlString + padding)
        .replace(/\-/g, '+')
        .replace(/_/g, '/');

    let rawData = window.atob(base64);
    let outputArray = new Uint8Array(rawData.length);

    for (let i = 0; i < rawData.length; ++i) {
        outputArray[i] = rawData.charCodeAt(i);
    }
    return outputArray.buffer;
}

// Utility to convert ArrayBuffer to base64url (if needed for fallback)
function bufferToBase64url(buffer) {
    const bytes = new Uint8Array(buffer);
    let str = '';
    for (let charCode of bytes) {
        str += String.fromCharCode(charCode);
    }
    const base64String = btoa(str);
    return base64String.replace(/\+/g, '-').replace(/\//g, '_').replace(/=/g, '');
}

let accountBalance = 10000;

function escapeHtml(s){ return String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }

function showCallInput(titleKey, rowsHtml){
    const area = document.getElementById('call-input-area');
    document.getElementById('call-input-title').textContent = t(titleKey);
    document.getElementById('call-input-body').innerHTML = rowsHtml;
    area.classList.remove('hidden');
}

// State
let currentScenario = 'normal';

// DOM Elements
const btnNormal = document.getElementById('btn-normal');
const btnTamper = document.getElementById('btn-tamper');
const btnReject = document.getElementById('btn-reject');
const btnReplay = document.getElementById('btn-replay');
const scenarioDesc = document.getElementById('scenario-desc');
const btnTransfer = document.getElementById('btn-transfer');
const btnRegister = document.getElementById('btn-register');
const registerStatus = document.getElementById('register-status');
const oobPanel = document.getElementById('oob-panel');
const resultArea = document.getElementById('result-area');
const replayResultArea = document.getElementById('replay-result-area');
const resultIcon = document.getElementById('result-icon');
const resultText = document.getElementById('result-text');

const steps = [
    document.getElementById('step-1'),
    document.getElementById('step-2'),
    document.getElementById('step-3'),
    document.getElementById('step-4')
];

// Event Listeners
btnNormal.addEventListener('click', () => setScenario('normal', btnNormal));
btnTamper.addEventListener('click', () => setScenario('tamper', btnTamper));
btnReject.addEventListener('click', () => setScenario('reject', btnReject));
btnReplay.addEventListener('click', () => setScenario('replay', btnReplay));
btnTransfer.addEventListener('click', executeScenario);
btnRegister.addEventListener('click', registerPasskey);

document.querySelectorAll('.lang-btn').forEach(btn => {
    btn.addEventListener('click', () => {
        lang = btn.getAttribute('data-lang');
        localStorage.setItem('mcpkey_lang', lang);
        applyLang();
    });
});

applyLang();

function setScenario(scenario, btnElement) {
    currentScenario = scenario;
    
    // Update UI
    document.querySelectorAll('.scenario-btn').forEach(btn => btn.classList.remove('active'));
    btnElement.classList.add('active');
    scenarioDesc.textContent = t('desc' + scenario.charAt(0).toUpperCase() + scenario.slice(1));
    
    // Reset panel
    oobPanel.classList.add('hidden');
    
    // Update button text based on scenario
    if (scenario === 'replay') {
        btnTransfer.textContent = t('transferReplayBtn');
    } else {
        btnTransfer.textContent = t('transferBtn');
    }
}

function resetTimeline() {
    steps.forEach(step => {
        step.classList.remove('active', 'done', 'blocked');
    });
    resultArea.classList.add('hidden');
    replayResultArea.classList.add('hidden');
    document.getElementById('call-input-area').classList.add('hidden');
    oobPanel.classList.remove('hidden');
}

function setStep(stepIndex, state) {
    // state: 'active', 'done', 'blocked'
    const step = steps[stepIndex];
    step.classList.remove('active', 'done', 'blocked');
    if (state) {
        step.classList.add(state);
    }
}

function showResult(success, message) {
    resultArea.classList.remove('hidden');
    if (success) {
        resultIcon.textContent = '✅';
        resultText.textContent = message;
        resultText.className = 'result-text success';
        setStep(3, 'done');
    } else {
        resultIcon.textContent = '❌';
        resultText.textContent = message;
        resultText.className = 'result-text error';
        setStep(3, 'blocked');
    }
}

async function executeScenario() {
    resetTimeline();
    
    if (currentScenario === 'replay') {
        await executeReplay();
        return;
    }
    
    try {
        // Step 1: Round 1 (Intercept)
        setStep(0, 'active');
        
        const r1Payload = {
            tool: "transfer_funds",
            args: { amount: 500, recipient: "Alice" },
            proof: null
        };
        
        const r1Res = await fetch('/api/intercept', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(r1Payload)
        });
        
        if (!r1Res.ok) throw new Error(`Round 1 failed: ${r1Res.status}`);
        const r1 = await r1Res.json();
        
        if (r1.mcpkey_status !== 'challenge_required') {
            throw new Error('Expected challenge_required');
        }
        
        setStep(0, 'done');
        
        // Step 2: Device Verification
        setStep(1, 'active');
        
        let proof_session = null;
        
        if (currentScenario === 'reject') {
            // Simulate user rejection by not calling WebAuthn and proceeding to Round 2 without proof_session
            setStep(1, 'blocked');
            // Wait a bit for visual effect
            await new Promise(resolve => setTimeout(resolve, 1000));
        } else {
            // Normal WebAuthn flow
            const publicKey = {
                challenge: base64urlDecode(r1.challenge),
                rpId: r1.rpId,
                allowCredentials: (r1.allowCredentials && r1.allowCredentials.length) ? r1.allowCredentials.map(c => ({
                    type: 'public-key',
                    id: base64urlDecode(c.id),
                    transports: c.transports
                })) : [],
                userVerification: 'required',
                timeout: r1.timeout || 60000
            };
            
            try {
                const cred = await navigator.credentials.get({ publicKey });
                
                let assertion;
                if (typeof cred.toJSON === 'function') {
                    assertion = cred.toJSON();
                } else {
                    // Fallback
                    assertion = {
                        id: cred.id,
                        rawId: bufferToBase64url(cred.rawId),
                        type: cred.type,
                        response: {
                            authenticatorData: bufferToBase64url(cred.response.authenticatorData),
                            clientDataJSON: bufferToBase64url(cred.response.clientDataJSON),
                            signature: bufferToBase64url(cred.response.signature),
                            userHandle: cred.response.userHandle ? bufferToBase64url(cred.response.userHandle) : null
                        }
                    };
                }
                
                const assertRes = await fetch('/api/webauthn/assert', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        assertion: assertion,
                        origin: window.location.origin,
                        argsHash: r1.argsHash
                    })
                });
                
                if (!assertRes.ok) throw new Error(`Assert failed: ${assertRes.status}`);
                const assertData = await assertRes.json();
                proof_session = assertData.proof_session;
                
                setStep(1, 'done');
            } catch (e) {
                if (e.name === 'NotAllowedError') {
                    // User cancelled
                    setStep(1, 'blocked');
                } else {
                    throw e;
                }
            }
        }
        
        // Step 3: Round 2 (Submit)
        setStep(2, 'active');
        
        let r2Payload = {
            tool: "transfer_funds",
            args: { amount: 500, recipient: "Alice" },
            proof: {
                requestKey: r1.requestKey,
                argsHash: r1.argsHash
            }
        };
        
        if (proof_session) {
            r2Payload.proof.proof_session = proof_session;
        }
        
        if (currentScenario === 'tamper') {
            // Tamper with args and argsHash
            r2Payload.args = { amount: 9999, recipient: "Attacker" };
            r2Payload.proof.argsHash = "deadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeef";
        }
        
        const r2Res = await fetch('/api/intercept', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(r2Payload)
        });
        
        const r2 = await r2Res.json();
        setStep(2, 'done');
        
        // Step 4: Result
        setStep(3, 'active');
        
        if (r2.verified === true) {
            showResult(true, t('resultOk'));
            accountBalance -= r1Payload.args.amount;
            const balEl = document.querySelector('.account-balance strong');
            if (balEl) balEl.textContent = '$' + accountBalance.toLocaleString();
            const txList = document.querySelector('.transactions ul');
            if (txList) {
                const d = new Date();
                const mmdd = String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
                const li = document.createElement('li');
                li.innerHTML = '<span class="date">' + mmdd + '</span> <span class="desc">' + t('txTransfer') + '</span> <span class="amount negative">-$' + r1Payload.args.amount + '</span>';
                txList.insertBefore(li, txList.firstChild);
            }
        } else {
            let errorMsg = localizeServerError(r2.error || t('resultFailed'));
            if (currentScenario === 'reject') {
                errorMsg = t('resultReject') + " (" + errorMsg + ")";
            }
            showResult(false, errorMsg);
            
            if (currentScenario === 'tamper') {
                showCallInput('callInputTitle',
                  '<div class="call-input-row"><span class="call-input-label">' + t('tamperOriginal') + ':</span> <code class="call-input-code">transfer_funds({ "amount": 500, "recipient": "Alice" })</code></div>' +
                  '<div class="call-input-row"><span class="call-input-label">' + t('tamperModified') + ':</span> <code class="call-input-code">transfer_funds({ "amount": 9999, "recipient": "Attacker" })</code></div>' +
                  '<div class="call-input-note">' + t('tamperNote') + '</div>');
            }
        }
        
    } catch (e) {
        console.error(e);
        setStep(3, 'active');
        showResult(false, `Error: ${e.message}`);
    }
}

async function executeReplay() {
    setStep(0, 'done');
    setStep(1, 'done');
    setStep(2, 'done');
    setStep(3, 'active');
    
    try {
        const res = await fetch('/api/offline-replay', {
            method: 'POST'
        });
        
        if (!res.ok) throw new Error(`Replay failed: ${res.status}`);
        const data = await res.json();
        
        replayResultArea.classList.remove('hidden');
        
        const itemLegitimate = document.getElementById('replay-legitimate');
        const itemBlocked = document.getElementById('replay-blocked');
        
        if (data.legitimate) {
            itemLegitimate.innerHTML = '<span class="replay-icon">✅</span><span class="replay-text">' + t('replayLegit') + '</span>';
        } else {
            itemLegitimate.innerHTML = '<span class="replay-icon">❌</span><span class="replay-text">Legitimate call failed</span>';
        }
        
        if (data.replay) {
            itemBlocked.innerHTML = '<span class="replay-icon blocked-icon">❌</span><span class="replay-text">' + t('replayBlocked') + '</span>';
        } else {
            itemBlocked.innerHTML = '<span class="replay-icon">✅</span><span class="replay-text">Replay attempt not blocked</span>';
        }
        
        showCallInput('callInputTitle',
          '<div class="call-input-row"><span class="call-input-label">' + t('replayConsumed') + ':</span> <code class="call-input-code">' + escapeHtml(data.proof_session) + '</code></div>' +
          '<div class="call-input-row"><span class="call-input-label">' + t('replayReused') + ':</span> <code class="call-input-code">' + escapeHtml(data.proof_session) + '</code></div>' +
          '<div class="call-input-note">' + t('replayNote') + '</div>');
        
        setStep(3, 'done');
        
    } catch (e) {
        console.error(e);
        showResult(false, `Error: ${e.message}`);
    }
}

// Registration uses attestation:'none' (no FIDO MDS lookup) so it works in
// sandboxed/offline environments that rate-limit the FIDO Metadata Service.
async function registerPasskey() {
  registerStatus.textContent = t('regRegistering');
  try {
    // Unique label so multiple demo_user passkeys stay distinguishable in the
    // authenticator's account picker (username stays 'demo_user' to keep the
    // idempotent re-register skip and the assertion match working).
    const regLabel = 'demo_user @ ' + new Date().toISOString().replace('T', ' ').slice(0, 19)
      + ' ' + Math.random().toString(36).slice(2, 6);
    const optsResp = await fetch('/api/register/options', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        username: 'demo_user',
        displayName: regLabel,
        rp: { id: 'localhost' },
        attestation: 'none',
        authenticatorSelection: { userVerification: 'preferred', requireResidentKey: true }
      })
    }).then(r => r.json());
    if (optsResp.status === 'failed') {
      registerStatus.textContent = t('regFailed') + optsResp.errorMessage;
      return;
    }
    // fido2-node returns excludeCredentials when demo_user is already
    // registered. Re-registering would pile up duplicate passkeys in the
    // browser (forcing the user to pick "the latest" at assertion time) and
    // throw CTAP2_ERR_CREDENTIAL_EXCLUDED. Treat an existing registration as
    // success instead of creating another credential.
    if (optsResp.excludeCredentials && optsResp.excludeCredentials.length) {
      registerStatus.textContent = t('regAlready');
      return;
    }
    const pk = {
      challenge: base64urlDecode(optsResp.challenge),
      rp: optsResp.rp,
      user: {
        id: base64urlDecode(optsResp.user.id),
        name: optsResp.user.name,
        displayName: regLabel
      },
      pubKeyCredParams: optsResp.pubKeyCredParams,
      timeout: optsResp.timeout,
      attestation: optsResp.attestation,
      authenticatorSelection: optsResp.authenticatorSelection,
      excludeCredentials: (optsResp.excludeCredentials || []).map(c => ({
        type: 'public-key',
        id: base64urlDecode(c.id),
        transports: c.transports
      }))
    };
    const cred = await navigator.credentials.create({ publicKey: pk });
    const attResult = {
      id: cred.id,
      rawId: bufferToBase64url(cred.rawId),
      type: 'public-key',
      response: {
        clientDataJSON: bufferToBase64url(cred.response.clientDataJSON),
        attestationObject: bufferToBase64url(cred.response.attestationObject)
      }
    };
    const regResp = await fetch('/api/register/result', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(attResult)
    }).then(r => r.json());
    if (regResp.status === 'ok') {
      // Report the credential id so the bridge can scope later assertions to
      // this single credential (auto-select, no OS passkey picker).
      try {
        await fetch('/api/register/credid', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ credId: cred.id })
        });
      } catch (_) { /* non-fatal */ }
      registerStatus.textContent = t('regOk') + '  [' + regLabel + ']';
    } else {
      registerStatus.textContent = t('regFailed') + regResp.errorMessage;
    }
  } catch (e) {
    registerStatus.textContent = t('regError') + e.message;
  }
}
