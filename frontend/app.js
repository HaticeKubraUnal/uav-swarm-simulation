// --- ACCESS GUARD ---
if (!localStorage.getItem("jwt_token")) { window.location.href = "login.html"; }

// UTC saati
function updateClock() {
    const now = new Date();
    document.getElementById('clock').textContent = now.toISOString().slice(11, 19);
}
updateClock();
setInterval(updateClock, 1000);

const canvas = document.getElementById('radarCanvas');
const ctx = canvas.getContext('2d');

const connStatusEl = document.getElementById('connection-status');
const simStatusEl = document.getElementById('sim-status');
const uavCountEl = document.getElementById('uav-count');
const targetCountEl = document.getElementById('target-count');
const uavListEl = document.getElementById('uav-list');

let autoStopTriggered = false;

function sysLog(msg) {
    const term = document.getElementById('terminal-log');
    if (!term) return;
    const time = new Date().toISOString().substr(11, 8);
    term.innerHTML += `\n[${time}] ${msg}`;
    term.scrollTop = term.scrollHeight; 
}

const ws = new WebSocket("ws://127.0.0.1:8000/ws/radar");

ws.onopen = () => {
    connStatusEl.textContent = "SECURE";
    connStatusEl.style.color = "#34d399";
    sysLog("SYSTEM: Telemetry uplink established.");
};

ws.onclose = () => {
    connStatusEl.textContent = "OFFLINE";
    connStatusEl.style.color = "#f87171";
    simStatusEl.textContent = "LINK LOST";
    simStatusEl.style.color = "#f87171";
    sysLog("SYSTEM ERROR: Telemetry link severed.");
};

function renderUAVList(uavs) {
    if (!uavs || uavs.length === 0) {
        uavListEl.innerHTML = '<div class="no-data">NO ACTIVE AIRFRAMES</div>';
        return;
    }
    
    let html = '';
    uavs.forEach(u => {
        let batColor = "#34d399"; 
        if (u.battery <= 20) batColor = "#f87171"; 
        else if (u.battery <= 50) batColor = "#fbbf24"; 

        const ammo = u.ammo !== undefined ? u.ammo : 0;
        const stateStr = u.force_rtb ? "RETURN TO BASE" : "NOMINAL";
        const stateColor = u.force_rtb ? "#38bdf8" : "#94a3b8";

        html += `
            <div class="uav-card">
                <div class="uav-info">
                    <span class="uav-name">DF-UAS-${u.id}</span>
                    <span style="color:${batColor}">${u.battery.toFixed(1)}%</span>
                </div>
                <div class="bat-bar-bg">
                    <div class="bat-bar-fill" style="width:${Math.max(0, u.battery)}%; background-color:${batColor};"></div>
                </div>
                <div class="uav-stats">
                    <span>PAYLOAD: ${ammo}</span>
                    <span style="color:${stateColor}">${stateStr}</span>
                </div>
            </div>
        `;
    });
    uavListEl.innerHTML = html;
}

ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    const uavs = data.ihalar || [];
    const targets = data.targets || [];

    const activeTargetsCount = targets.filter(t => t.is_active).length;

    renderUAVList(uavs);

    if (data.is_running) {
        simStatusEl.textContent = "ACTIVE ENGAGEMENT";
        simStatusEl.style.color = "#34d399"; 
        uavCountEl.textContent = uavs.length;
        targetCountEl.textContent = activeTargetsCount;

        let isMissionOver = true;
        if (uavs.length > 0) {
            uavs.forEach(u => {
                const distToHome = Math.sqrt(Math.pow(u.x - (canvas.width / 2), 2) + Math.pow(u.y - (canvas.height / 2), 2));
                if (distToHome > 25) isMissionOver = false;
            });
        }

        if (!autoStopTriggered && isMissionOver) {
            autoStopTriggered = true;
            sysLog("SYSTEM: Fleet returned or was destroyed. Auto-abort initiated.");
            stopOperation(data.scenario_id);
        }
    } else {
        simStatusEl.textContent = "STANDBY";
        simStatusEl.style.color = "#fbbf24"; 
        uavCountEl.textContent = "0"; 
        targetCountEl.textContent = "0"; 
        autoStopTriggered = false;
    }

    if (data.map_width && data.map_height) {
        if (canvas.width !== data.map_width) canvas.width = data.map_width;
        if (canvas.height !== data.map_height) canvas.height = data.map_height;
    }

    ctx.clearRect(0, 0, canvas.width, canvas.height);
    const baseX = canvas.width / 2;
    const baseY = canvas.height / 2;
    
    ctx.beginPath();
    ctx.arc(baseX, baseY, 34, 0, 2 * Math.PI); 
    ctx.fillStyle = 'rgba(56, 189, 248, 0.2)'; 
    ctx.fill();
    ctx.lineWidth = 2;
    ctx.strokeStyle = '#38bdf8';
    ctx.stroke();
    ctx.fillStyle = '#e2e8f0';
    ctx.font = 'bold 20px Courier New';
    ctx.fillText("HQ", baseX - 14, baseY + 7);

    if (!data.is_running) return;

    targets.forEach(target => {
        if (!target.is_active) return; 
        if (target.is_critical) {
            ctx.strokeStyle = '#fbbf24'; 
            ctx.lineWidth = 2;
            ctx.strokeRect(target.x - 30, target.y - 30, 60, 60); 
        }
        ctx.fillStyle = '#f87171'; 
        ctx.fillRect(target.x - 15, target.y - 15, 30, 30); 
        ctx.fillStyle = '#cbd5e1';
        ctx.font = 'bold 20px Courier New';
        ctx.fillText("HDF-" + target.id, target.x - 31, target.y - 24);
    });

    uavs.forEach(uav => {
        ctx.beginPath();
        ctx.moveTo(uav.x + 28, uav.y);
        ctx.lineTo(uav.x - 19, uav.y - 20);
        ctx.lineTo(uav.x - 19, uav.y + 20);
        ctx.closePath();
        ctx.fillStyle = '#34d399'; 
        ctx.fill();
        ctx.strokeStyle = '#fff';
        ctx.lineWidth = 2;
        ctx.stroke();

        ctx.fillStyle = '#94a3b8';
        ctx.font = 'bold 20px Courier New'; 
        ctx.fillText(`UAV-${uav.id}`, uav.x + 36, uav.y + 8);
        
        ctx.beginPath();
        ctx.arc(uav.x, uav.y, 78, 0, 2 * Math.PI);
        ctx.strokeStyle = 'rgba(52, 211, 153, 0.15)';
        ctx.stroke();
    });
};

// --- API AND MODAL FUNCTIONS ---

async function startOperation() {
    autoStopTriggered = false; 
    const scenarioId = document.getElementById('input-scenario-id').value;
    const token = localStorage.getItem("jwt_token");
    if (!scenarioId) return sysLog("ERR: Scenario ID required.");

    try {
        const response = await fetch(`http://127.0.0.1:8000/scenarios/${scenarioId}/start`, {
            method: "POST", headers: { "Authorization": `Bearer ${token}` }
        });
        if (response.ok) sysLog(`CMD: Mission ${scenarioId} executed.`);
        else { const err = await response.json(); sysLog(`ERR: ${err.detail}`); }
    } catch (error) { sysLog("SYS ERR: Connection failure."); }
}

async function stopOperation(autoId = null) {
    const scenarioId = autoId || document.getElementById('input-scenario-id').value;
    const token = localStorage.getItem("jwt_token");
    if (!scenarioId) return sysLog("ERR: Scenario ID required.");

    try {
        const response = await fetch(`http://127.0.0.1:8000/scenarios/${scenarioId}/stop`, {
            method: "POST", headers: { "Authorization": `Bearer ${token}` }
        });
        
        if(response.ok) {
            const data = await response.json();
            const rep = data.report;
            sysLog(`CMD: Mission ${scenarioId} aborted. Generating report...`);
            
            const modal = document.getElementById('db-modal');
            document.getElementById('modal-title').textContent = "AAR: AFTER ACTION REPORT";
            document.getElementById('modal-body').innerHTML = `
                <table class="db-table" style="width: 100%;">
                    <tr><th style="color:#38bdf8;">METRIC</th><th style="color:#38bdf8;">VALUE</th></tr>
                    <tr><td>HOSTILES NEUTRALIZED</td><td style="color:#34d399; font-weight:bold;">${rep.destroyed_targets}</td></tr>
                    <tr><td>HOSTILES REMAINING</td><td style="color:#fbbf24; font-weight:bold;">${rep.remaining_targets}</td></tr>
                    <tr><td>AIRFRAMES LOST</td><td style="color:#f87171; font-weight:bold;">${rep.crashed_uavs}</td></tr>
                    <tr><td>AIRFRAMES RTB</td><td style="color:#38bdf8; font-weight:bold;">${rep.rtb_uavs}</td></tr>
                    <tr><td>PAYLOAD EXPENDED</td><td style="color:#cbd5e1;">${rep.total_ammo_used} UNITS</td></tr>
                    <tr><td>DISTANCE TRAVELED</td><td style="color:#cbd5e1;">${rep.total_distance.toLocaleString('en-US')} UNITS</td></tr>
                    <tr><td>MISSION DURATION</td><td style="color:#cbd5e1;">${rep.mission_duration_seconds} SEC</td></tr>
                </table>
            `;
            modal.style.display = 'flex';
        }
        else sysLog("ERR: No active simulation found.");
    } catch (error) { sysLog("SYS ERR: Connection failure."); }
}

async function forceRTB() {
    const scenarioId = document.getElementById('input-scenario-id').value;
    const ihaId = document.getElementById('input-iha-id').value;
    const token = localStorage.getItem("jwt_token");
    if (!ihaId) return sysLog("ERR: Target UAV ID required.");

    try {
        const response = await fetch(`http://127.0.0.1:8000/scenarios/${scenarioId}/ihalar/${ihaId}/rtb`, {
            method: "PATCH", headers: { "Authorization": `Bearer ${token}` }
        });
        if(response.ok) sysLog(`CMD: Overriding UAS-${ihaId} -> RTB`);
        else sysLog(`ERR: UAS-${ihaId} not found.`);
    } catch(err) { sysLog("SYS ERR: Connection failure."); }
}

async function crashIHA() {
    const scenarioId = document.getElementById('input-scenario-id').value;
    const ihaId = document.getElementById('input-iha-id').value;
    const token = localStorage.getItem("jwt_token");
    if (!ihaId) return sysLog("ERR: Target UAV ID required.");

    try {
        const response = await fetch(`http://127.0.0.1:8000/scenarios/${scenarioId}/ihalar/${ihaId}/crash`, {
            method: "DELETE", headers: { "Authorization": `Bearer ${token}` }
        });
        if(response.ok) sysLog(`CMD: Initiating FTS on UAS-${ihaId}. Signal lost.`);
        else sysLog(`ERR: UAS-${ihaId} not found.`);
    } catch(err) { sysLog("SYS ERR: Connection failure."); }
}

function closeModal() { document.getElementById('db-modal').style.display = 'none'; }

function openModal(type, param1 = null, param2 = null) {
    const modal = document.getElementById('db-modal');
    const title = document.getElementById('modal-title');
    const body = document.getElementById('modal-body');
    
    if (type === 'create') {
        title.textContent = "DB INGRESS: NEW SCENARIO";
        body.innerHTML = `
            <div class="plan-inputs">
                <label>DESIGNATION:</label><input type="text" id="modal-plan-name" value="ALPHA-STRIKE">
                <label>UAV COUNT:</label><input type="number" id="modal-plan-iha" value="5">
                <label>TARGET COUNT:</label><input type="number" id="modal-plan-target" value="3">
                <button onclick="submitCreate()" class="btn btn-db" style="margin-top:15px; width:100%;">COMMIT TO DB</button>
            </div>
        `;
    } else if (type === 'update') {
        title.textContent = "DB UPDATE: OVERWRITE SCENARIO";
        body.innerHTML = `
            <div class="plan-inputs">
                <label style="color:#fbbf24;">TARGET SCENARIO ID:</label><input type="number" id="modal-update-id" style="border-color:#d97706;">
                <label>NEW DESIGNATION:</label><input type="text" id="modal-update-name" placeholder="(Optional)">
                <label>NEW UAV COUNT:</label><input type="number" id="modal-update-iha" placeholder="(Optional)">
                <label>NEW TARGET COUNT:</label><input type="number" id="modal-update-target" placeholder="(Optional)">
                <button onclick="submitUpdate()" class="btn btn-warn" style="margin-top:15px; width:100%;">UPDATE RECORD</button>
            </div>
        `;
    } else if (type === 'delete') {
        title.textContent = "DB PURGE: DELETE SCENARIO";
        body.innerHTML = `
            <div class="plan-inputs">
                <label style="color:#f87171;">PURGE TARGET ID:</label><input type="number" id="modal-delete-id" style="border-color:#dc2626;">
                <button onclick="submitDelete()" class="btn btn-danger" style="margin-top:15px; width:100%;">EXECUTE PURGE</button>
            </div>
        `;
    } else if (type === 'report') {
        title.textContent = "DB QUERY: FETCH ARCHIVES";
        body.innerHTML = `
            <div class="plan-inputs">
                <label style="color:#38bdf8;">QUERY SCENARIO ID:</label><input type="number" id="modal-report-id" style="border-color:#0284c7;">
                <button onclick="fetchAndShowReport()" class="btn btn-db" style="margin-top:15px; width:100%;">RETRIEVE LOGS</button>
            </div>
        `;
    } else if (type === 'logout') {
        title.textContent = "SYSTEM LOGOUT";
        body.innerHTML = `
            <div style="text-align:center; padding: 20px;">
                <h3 style="color:#f87171; margin-bottom:20px; font-weight:normal;">Terminate secure session?</h3>
                <div style="display:flex; justify-content:center; gap:15px;">
                    <button onclick="executeLogout()" class="btn btn-danger">CONFIRM TERMINATION</button>
                    <button onclick="closeModal()" class="btn btn-db">ABORT</button>
                </div>
            </div>
        `;
    } else if (type === 'confirm-delete-report') {
        title.textContent = "DB PURGE: REPORT ENTRY";
        body.innerHTML = `
            <div style="text-align:center; padding: 20px;">
                <h3 style="color:#f87171; margin-bottom:20px; font-weight:normal;">Irreversibly delete archive #${param1}?</h3>
                <div style="display:flex; justify-content:center; gap:15px;">
                    <button onclick="executeDeleteReport(${param1}, ${param2})" class="btn btn-danger">EXECUTE</button>
                    <button onclick="fetchAndShowReport(${param2})" class="btn btn-db">ABORT</button>
                </div>
            </div>
        `;
    } else if (type === 'confirm-delete-scenario') {
        title.textContent = "DB PURGE: SCENARIO RECORD";
        body.innerHTML = `
            <div style="text-align:center; padding: 20px;">
                <h3 style="color:#f87171; margin-bottom:20px; font-weight:normal;">Irreversibly delete scenario #${param1}?</h3>
                <div style="display:flex; justify-content:center; gap:15px;">
                    <button onclick="executeDeleteScenario(${param1})" class="btn btn-danger">EXECUTE</button>
                    <button onclick="closeModal()" class="btn btn-db">ABORT</button>
                </div>
            </div>
        `;
    }
    modal.style.display = 'flex';
}

function getUsernameFromToken() {
    const token = localStorage.getItem("jwt_token");
    if (!token) return "SYS";
    try { return JSON.parse(atob(token.split('.')[1])).sub; } catch(e) { return "SYS"; }
}

async function submitCreate() {
    const token = localStorage.getItem("jwt_token");
    const nameVal = document.getElementById('modal-plan-name').value;
    const ihaVal = document.getElementById('modal-plan-iha').value;
    const targetVal = document.getElementById('modal-plan-target').value;
    const activeUser = getUsernameFromToken(); 

    try {
        const response = await fetch(`http://127.0.0.1:8000/scenarios/`, {
            method: "POST", headers: { "Authorization": `Bearer ${token}`, "Content-Type": "application/json" },
            body: JSON.stringify({ name: nameVal, iha_count: parseInt(ihaVal), target_count: parseInt(targetVal), map_width: 1600, map_height: 900, creator_username: activeUser })
        });
        if (response.ok) {
            const data = await response.json();
            sysLog(`DB: Scenario (${data.scenario.name}) stored by ${activeUser}.`);
            document.getElementById('input-scenario-id').value = data.scenario.id;
            closeModal();
        } else { sysLog("DB ERR: Creation failed."); }
    } catch (error) { sysLog("SYS ERR: Database unreachable."); }
}

async function submitUpdate() {
    const token = localStorage.getItem("jwt_token");
    const sId = document.getElementById('modal-update-id').value;
    const newName = document.getElementById('modal-update-name').value;
    const newIha = document.getElementById('modal-update-iha').value;
    const newTarget = document.getElementById('modal-update-target').value;
    const activeUser = getUsernameFromToken(); 
    
    if (!sId) return sysLog("ERR: Target ID required.");
    const updatePayload = {};
    if (newName) updatePayload.name = newName;
    if (newIha) updatePayload.iha_count = parseInt(newIha);
    if (newTarget) updatePayload.target_count = parseInt(newTarget);
    if (Object.keys(updatePayload).length === 0) return sysLog("ERR: No parameters provided.");

    updatePayload.last_updated_by = activeUser; 

    try {
        const response = await fetch(`http://127.0.0.1:8000/scenarios/${sId}`, {
            method: "PATCH", headers: { "Authorization": `Bearer ${token}`, "Content-Type": "application/json" },
            body: JSON.stringify(updatePayload)
        });
        if (response.ok) {
            sysLog(`DB: Scenario ${sId} updated by ${activeUser}.`);
            closeModal(); listScenarios(); 
        } else { sysLog("DB ERR: Update rejected."); }
    } catch (error) { sysLog("SYS ERR: Database unreachable."); }
}

async function listScenarios() {
    const token = localStorage.getItem("jwt_token");
    try {
        const response = await fetch(`http://127.0.0.1:8000/scenarios/`, {
            method: "GET", headers: { "Authorization": `Bearer ${token}` }
        });
        if (response.ok) {
            const scenarios = await response.json();
            const modal = document.getElementById('db-modal');
            document.getElementById('modal-title').textContent = "DB: SCENARIO INDEX";
            
            if (scenarios.length === 0) {
                document.getElementById('modal-body').innerHTML = "<p style='color:#94a3b8;'>NO RECORDS FOUND.</p>";
            } else {
                let html = `<table class="db-table" style="width:100%;"><tr><th>ID</th><th>DESIGNATION</th><th>UAV</th><th>TGT</th><th>AUTHOR</th><th>EDITOR</th></tr>`;
                scenarios.forEach(s => {
                    const updater = s.last_updated_by ? s.last_updated_by : "N/A";
                    html += `<tr><td>${s.id}</td><td>${s.name}</td><td>${s.iha_count}</td><td>${s.target_count}</td><td style="color:#cbd5e1;">${s.creator_username || "SYS"}</td><td style="color:#cbd5e1;">${updater}</td></tr>`;
                });
                html += `</table>`;
                document.getElementById('modal-body').innerHTML = html;
            }
            modal.style.display = 'flex';
        } else { sysLog("DB ERR: Query failed."); }
    } catch (error) { sysLog("SYS ERR: Database unreachable."); }
}

async function submitDelete() {
    const sId = document.getElementById('modal-delete-id').value;
    if (!sId) return sysLog("ERR: Target ID required.");
    openModal('confirm-delete-scenario', sId);
}

async function executeDeleteScenario(sId) {
    const token = localStorage.getItem("jwt_token");
    try {
        const response = await fetch(`http://127.0.0.1:8000/scenarios/${sId}`, {
            method: "DELETE", headers: { "Authorization": `Bearer ${token}` }
        });
        if (response.ok) {
            sysLog(`DB: Scenario ${sId} purged.`);
            if (document.getElementById('input-scenario-id').value == sId) document.getElementById('input-scenario-id').value = ""; 
        } else { sysLog(`DB ERR: Foreign key constraint or not found.`); }
        closeModal(); 
    } catch (error) { sysLog("SYS ERR: Execution failed."); closeModal(); }
}

async function fetchAndShowReport(overrideId = null) {
    const scenarioId = overrideId || document.getElementById('modal-report-id').value;
    const token = localStorage.getItem("jwt_token");
    if (!scenarioId) return sysLog("ERR: Query ID required.");

    try {
        const response = await fetch(`http://127.0.0.1:8000/scenarios/${scenarioId}/report`, {
            method: "GET", headers: { "Authorization": `Bearer ${token}` }
        });
        
        if (response.ok) {
            const reports = await response.json(); 
            sysLog(`DB: Retrived ${reports.length} logs for ID ${scenarioId}.`);
            
            const modal = document.getElementById('db-modal');
            document.getElementById('modal-title').textContent = `DB: AAR LOGS FOR SCENARIO ${scenarioId}`;
            
            // max-height eklendi ve buton izolasyonu sağlandı
            let html = `<div style="max-height: 55vh; overflow-y: auto; padding-right: 15px; display: flex; flex-direction: column; gap: 20px;">`;
            reports.forEach(rep => {
                html += `
                <div class="report-entry" style="margin: 0; padding: 20px; border: 1px solid var(--panel-border); border-radius: 11px; background: rgba(0, 0, 0, .2);">
                    
                    <div class="report-entry-header" style="display: flex; flex-direction: row; justify-content: space-between; align-items: center; flex-wrap: nowrap; margin-bottom: 20px;">
                        <h4 class="report-entry-title" style="margin: 0; font-size: 1.15rem; color: var(--text); font-weight: 600;">LOG IDENTIFIER #${rep.id}</h4>
                        <button onclick="openModal('confirm-delete-report', ${rep.id}, ${scenarioId})" style="flex-shrink: 0; min-height: 32px; padding: 6px 14px; border-radius: 6px; font-size: 0.75rem; letter-spacing: 0.08em; font-weight: bold; background: rgba(255, 127, 120, 0.1); color: #ffaaa5; border: 1px solid rgba(255, 127, 120, 0.42); cursor: pointer; text-transform: uppercase;">PURGE</button>
                    </div>

                    <table class="db-table" style="width: 100%; border-collapse: separate; border-spacing: 0; border: 1px solid var(--line); border-radius: 8px;">
                        <tr><td style="padding: 12px; border-right: 1px solid var(--line); border-bottom: 1px solid var(--line);">HOSTILES NEUTRALIZED</td><td style="color:#34d399; padding: 12px; border-bottom: 1px solid var(--line);">${rep.destroyed_targets}</td></tr>
                        <tr><td style="padding: 12px; border-right: 1px solid var(--line); border-bottom: 1px solid var(--line);">HOSTILES REMAINING</td><td style="color:#fbbf24; padding: 12px; border-bottom: 1px solid var(--line);">${rep.remaining_targets}</td></tr>
                        <tr><td style="padding: 12px; border-right: 1px solid var(--line); border-bottom: 1px solid var(--line);">AIRFRAMES LOST</td><td style="color:#f87171; padding: 12px; border-bottom: 1px solid var(--line);">${rep.crashed_uavs}</td></tr>
                        <tr><td style="padding: 12px; border-right: 1px solid var(--line); border-bottom: 1px solid var(--line);">AIRFRAMES RTB</td><td style="color:#38bdf8; padding: 12px; border-bottom: 1px solid var(--line);">${rep.rtb_uavs}</td></tr>
                        <tr><td style="padding: 12px; border-right: 1px solid var(--line); border-bottom: 1px solid var(--line);">PAYLOAD EXPENDED</td><td style="color:var(--text-soft); padding: 12px; border-bottom: 1px solid var(--line);">${rep.total_ammo_used}</td></tr>
                        <tr><td style="padding: 12px; border-right: 1px solid var(--line); border-bottom: 1px solid var(--line);">DISTANCE TRAVELED</td><td style="color:var(--text-soft); padding: 12px; border-bottom: 1px solid var(--line);">${rep.total_distance.toLocaleString('en-US')}</td></tr>
                        <tr><td style="padding: 12px; border-right: 1px solid var(--line);">MISSION DURATION</td><td style="color:var(--text-soft); padding: 12px;">${rep.mission_duration_seconds}s</td></tr>
                    </table>
                </div>`;
            });
            html += `</div>`;
            document.getElementById('modal-body').innerHTML = html;
            modal.style.display = 'flex';
        } else { 
            sysLog(`ERR: No records found for ${scenarioId}.`); 
            const modal = document.getElementById('db-modal');
            document.getElementById('modal-title').textContent = "DB: 404 NOT FOUND";
            document.getElementById('modal-body').innerHTML = `<p style="color:#f87171;">No archives matching the query criteria.</p>`;
            modal.style.display = 'flex';
        }
    } catch (error) { sysLog("SYS ERR: Database unreachable."); }
}

async function executeDeleteReport(reportId, scenarioId) {
    const token = localStorage.getItem("jwt_token");
    try {
        const response = await fetch(`http://127.0.0.1:8000/scenarios/reports/${reportId}`, {
            method: "DELETE", headers: { "Authorization": `Bearer ${token}` }
        });
        if (response.ok) { sysLog(`DB: Log #${reportId} purged.`); fetchAndShowReport(scenarioId); } 
        else { sysLog("DB ERR: Purge failed."); }
    } catch (error) { sysLog("SYS ERR: Execution failed."); }
}

function executeLogout() { localStorage.removeItem("jwt_token"); window.location.href = "login.html"; }