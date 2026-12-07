
// Data hasil DES: [ID, kedatangan, server, mulai, selesai].
const DATA = {};


// Konfigurasi, indikator, visualisasi, dan kontrol animasi.
const cfg = { S1: [2, false], S2: [3, false], S3: [4, false], S4: [2, true], S5: [3, true], S6: [4, true] };
const fmt = (v, n = 0) => v.toLocaleString('id-ID', { minimumFractionDigits: n, maximumFractionDigits: n });
const $ = id => document.getElementById(id);
let t = 0, running = false, last = 0;
let horizon = 9000;
const stats = {};
function prepareDES() {
    horizon = Math.max(9000, ...Object.values(DATA).flat().map(r => r[4]));
    $('seek').max = horizon;
    for (const [s, rows] of Object.entries(DATA)) {
    let wait = rows.map(r => r[3] - r[1]), events = rows.flatMap(r => r[3] > r[1] ? [[r[1], 1], [r[3], -1]] : []).sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    let q = 0, peak = 0;
    for (const e of events) {
        q += e[1];
        peak = Math.max(q, peak);
    }
    let samples = Array.from({ length: 301 }, (_, i) => rows.filter(r => r[1] <= i * horizon / 300 && r[3] > i * horizon / 300).length);
    stats[s] = { mean: wait.reduce((a, b) => a + b, 0) / rows.length, sl: 100 * wait.filter(w => w < 180).length / rows.length, peak, samples };
}
}
function make(i, s) { let el = document.createElement('section'); el.className = 'panel'; el.innerHTML = `<h2><select id="sel${i}">${Object.keys(cfg).map(k => `<option ${k === s ? 'selected' : ''}>${k}</option>`).join('')}</select> <span id="label${i}"></span></h2><div class="stats" id="stats${i}"></div><svg class="stage" id="stage${i}" viewBox="0 0 560 300"></svg><div class="metric" id="metric${i}"></div><svg class="chart" id="chart${i}" viewBox="0 0 560 110"></svg>`; $('panels').append(el); $('sel' + i).onchange = render; }
make(0, 'S1');
make(1, 'S5');
const circle = (x, y, c, id, r = 4.6) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${c}"><title>Penonton ${id}</title></circle>`;
function draw(i) {
    let s = $('sel' + i).value, rows = DATA[s], [c, shared] = cfg[s], a = rows.filter(r => r[1] <= t), q = a.filter(r => r[3] > t), busy = a.filter(r => r[3] <= t && r[4] > t), done = a.filter(r => r[4] <= t);
    $('label' + i).textContent = `${c} petugas · ${shared ? 'Tunggal' : 'Terpisah'}`;
    $('stats' + i).innerHTML = [['Datang', a.length], ['Menunggu', q.length], ['Dilayani', busy.length], ['Selesai', done.length]].map(([k, v]) => `<div class="stat">${k}<b>${fmt(v)}</b></div>`).join('');
    let svg = `<text x="16" y="20" font-size="12" fill="#52647b">AREA ANTREAN</text><text x="405" y="20" font-size="12" fill="#52647b">TURNSTILE</text><text x="514" y="20" font-size="12" fill="#52647b">KELUAR</text>`;
    for (let j = 0; j < 4; j++) {
        let y = 42 + j * 64;
        svg += `<rect x="412" y="${y}" width="65" height="47" rx="6" fill="${j < c ? '#dbeafe' : '#e5e7eb'}" stroke="${j < c ? '#176bba' : '#a5adba'}"/><text x="444" y="${y + 17}" text-anchor="middle" font-size="11" fill="#142d4c">T${j + 1}</text><text x="444" y="${y + 34}" text-anchor="middle" font-size="10" fill="#52647b">${j < c ? (busy.some(r => r[2] === j + 1) ? 'Sibuk' : 'Kosong') : 'Nonaktif'}</text>`;
        if (j < c && !shared) {
            svg += `<rect x="14" y="${y}" width="380" height="47" rx="5" fill="white" stroke="#d6e0eb"/>`;
            let lane = q.filter(r => r[2] === j + 1);
            lane.forEach((r, k) => { svg += circle(383 - (k % 36) * 10, y + 10 + Math.floor(k / 36) * 11, '#e28b23', r[0], 4); });
        }
    }
    if (shared) {
        svg += `<rect x="14" y="42" width="380" height="${c * 64 - 17}" rx="5" fill="white" stroke="#d6e0eb"/>`;
        q.forEach((r, k) => { svg += circle(383 - (k % 36) * 10, 56 + Math.floor(k / 36) * 12, '#e28b23', r[0], 4); });
        for (let j = 0; j < c; j++)
            svg += `<path d="M395 ${65 + j * 64} H411" stroke="#8197ad"/>`;
    }
    busy.forEach(r => { let p = (t - r[3]) / (r[4] - r[3]); svg += circle(414 + 61 * p, 42 + (r[2] - 1) * 64 + 23, '#176bba', r[0], 6); });
    done.filter(r => t - r[4] < 12).forEach(r => { svg += circle(480 + 65 * (t - r[4]) / 12, 65 + (r[2] - 1) * 64, '#16956a', r[0], 4); });
    $('stage' + i).innerHTML = svg;
    let m = stats[s];
    $('metric' + i).innerHTML = `<div>Mean tunggu akhir<b>${fmt(m.mean, 2)} s</b></div><div>Service Level akhir<b>${fmt(m.sl, 2)}%</b></div><div>Antrean maksimum<b>${m.peak}</b></div>`;
    let scale = Math.max(1, ...m.samples), pts = m.samples.map((v, k) => `${35 + k / 300 * 510},${90 - v / scale * 63}`).join(' '), x = 35 + t / horizon * 510;
    $('chart' + i).innerHTML = `<text x="35" y="13" font-size="11" fill="#52647b">Panjang antrean (orang) · maksimum ${m.peak}</text><path d="M35 22 V90 H545" stroke="#a5b4c4" fill="none"/><polyline points="${pts}" fill="none" stroke="#176bba" stroke-width="2"/><line x1="${x}" x2="${x}" y1="20" y2="90" stroke="#d97706" stroke-width="2"/><text x="35" y="105" font-size="10">−120 menit</text><text x="545" y="105" text-anchor="end" font-size="10">Akhir sesi</text>`;
}
function render() { if (!DATA.S1) return; let rel = t - 7200, abs = Math.floor(Math.abs(rel)); $('clock').textContent = `${rel < 0 ? '−' : '+'}${Math.floor(abs / 60)}:${String(abs % 60).padStart(2, '0')} relatif kickoff`; $('seek').value = t; draw(0); draw(1); }
function jump(v) { t = Math.min(horizon, Math.max(0, v)); render(); }
function toggle(v) { running = v; $('play').textContent = v ? 'Ⅱ Jeda' : '▶ Putar'; last = 0; }
$('play').onclick = () => { if (t >= horizon)
    t = 0; toggle(!running); };
$('reset').onclick = () => { toggle(false); jump(0); };
$('peak').onclick = () => jump(5400);
$('kick').onclick = () => jump(7200);
$('finish').onclick = () => { toggle(false); jump(horizon); };
$('seek').oninput = e => jump(+e.target.value);
$('full').onclick = () => document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen();
function frame(now) { if (running) {
    if (last && now - last >= 33) {
        t = Math.min(horizon, t + (now - last) / 1000 * +$('speed').value);
        last = now;
        render();
        if (t >= horizon)
            toggle(false);
    }
    else if (!last)
        last = now;
} requestAnimationFrame(frame); }
requestAnimationFrame(frame);


// Membaca CSV numerik yang sudah dihasilkan program Python.
let convergence = [], sensitivity = [], recommendations = [], parameters = {}, raw = [];
const histograms = {};
let checkpointTimer;
function csv(text) {
    const lines = text.trim().replace(/^\uFEFF/, '').split(/\r?\n/);
    const keys = lines.shift().split(',');
    return lines.filter(Boolean).map(line => {
        const values = line.split(',');
        return Object.fromEntries(keys.map((key, i) => {
            const v = values[i];
            return [key, v !== '' && Number.isFinite(Number(v)) ? Number(v) : v];
        }));
    });
}
async function loadProject(read) {
    for (const k of Object.keys(cfg)) {
        const rows = csv(await read(`results/03_des_scenarios/${k}_detail.csv`));
        DATA[k] = rows.map(r => [r.id, r.arrival_s, r.server, r.start_s, r.end_s]);
        histograms[k] = csv(await read(`results/04_monte_carlo/${k}_histogram.csv`));
        if (!DATA[k].length || DATA[k].some(r => r.some(v => !Number.isFinite(v)))) throw Error('CSV DES tidak valid: ' + k);
    }
    convergence = csv(await read('results/05_final_analysis/convergence.csv'));
    sensitivity = csv(await read('results/06_sensitivity/summary.csv'));
    recommendations = csv(await read('results/06_sensitivity/recommendation.csv'));
    parameters = JSON.parse(await read('results/06_sensitivity/parameters.json'));
    raw = csv(await read('data/raw_single_session.csv'));
    $('reps').innerHTML = [...new Set(convergence.map(r => r.reps))].map(n => `<option value="${n}">${fmt(n)}</option>`).join('');
    $('histselect').innerHTML = Object.keys(cfg).map(k => `<option>${k}</option>`).join('');
    prepareDES();
    toggle(false);
    jump(0);
    drawMC();
    drawSensitivity();
    $('rawcount').textContent = fmt(raw.length) + ' penonton sintetis';
    $('rawtable').innerHTML = table(['ID','Kedatangan','Selang','Pelayanan'], raw.map(r => [r.id,fmt(r.arrival_s,4),fmt(r.interarrival_s,4),fmt(r.service_s,4)]));
    $('tabs').hidden = false;
    $('loadstatus').textContent = 'CSV berhasil dibaca. Tidak ada simulasi ulang.';
    showTab('des');
}
function table(headers, rows) {
    return '<table><thead><tr>' + headers.map(v => `<th>${v}</th>`).join('') + '</tr></thead><tbody>' + rows.map(row => '<tr>' + row.map(v => `<td>${v}</td>`).join('') + '</tr>').join('') + '</tbody></table>';
}
function resultTable(rows) {
    return table(['Skenario','Petugas','Mean (s)','Risiko (%)','SL (%)','Target'], rows.map(r => [r.scenario,r.staff,fmt(r.mean_wait_s,2),fmt(r.risk_wait_180_pct,6),fmt(r.service_level_pct,6),r.meets_target === 'True' ? '<b class="good">Lolos</b>' : '<b class="bad">Gagal</b>']));
}
function bars(rows, id) {
    const max = Math.max(180,...rows.map(r => r.mean_wait_s));
    $(id).innerHTML = rows.map(r => `<div class="barrow"><b>${r.scenario}</b><div style="position:relative;background:#eef2f7"><div class="bar" style="width:${100*r.mean_wait_s/max}%;background:${r.meets_target==='True'?'#16956a':'#c24132'}"></div><span style="position:absolute;left:${100*180/max}%;top:0;height:16px;border-left:2px dashed #d97706"></span></div><span>${fmt(r.mean_wait_s,2)} s</span></div>`).join('') + '<small>Garis jingga: batas mean 180 detik.</small>';
}
function drawMC() {
    const n = Number($('reps').value);
    const rows = convergence.filter(r => r.reps === n);
    $('mccount').textContent = `${fmt(n)} replikasi per skenario · ${fmt(n*rows.length)} eksekusi kumulatif`;
    $('mctable').innerHTML = resultTable(rows);
    bars(rows,'mcbars');
    const points = convergence.filter(r => r.scenario==='S1').sort((a,b)=>a.reps-b.reps);
    const min = Math.floor(Math.min(...points.map(r=>r.mean_wait_s))-2), max = Math.ceil(Math.max(...points.map(r=>r.mean_wait_s))+2);
    const xy = (r,i) => [70+i*340/Math.max(1,points.length-1),170-(r.mean_wait_s-min)/(max-min)*140];
    let svg = '<path d="M55 20 V180 H450" fill="none" stroke="#94a3b8"/>';
    for(let i=0;i<=4;i++){const v=min+(max-min)*i/4,y=170-i*35;svg+=`<text x="48" y="${y+4}" text-anchor="end" font-size="11">${fmt(v,1)}</text><path d="M55 ${y} H450" stroke="#e2e8f0"/>`;}
    const shown = points.filter(r=>r.reps<=n);
    svg += `<polyline points="${shown.map(xy).map(p=>p.join(',')).join(' ')}" fill="none" stroke="#176bba" stroke-width="3"/>`;
    points.forEach((r,i)=>{const [x,y]=xy(r,i);svg+=`<text x="${x}" y="199" text-anchor="middle" font-size="12">${fmt(r.reps)}</text>`;if(r.reps<=n)svg+=`<circle cx="${x}" cy="${y}" r="5" fill="#176bba"/><text x="${x}" y="${y-12}" text-anchor="middle" font-size="12">${fmt(r.mean_wait_s,2)}</text>`;});
    $('conv').innerHTML=svg;
    drawHistogram();
}
function drawHistogram() {
    const k=$('histselect').value, all=histograms[k];
    const last=all.reduce((idx,r,i)=>r.count>0?i:idx,0);
    const rows=all.slice(0,Math.max(18,last+1));
    const max=Math.max(1,...rows.map(r=>r.count)), w=800/rows.length;
    $('histtitle').textContent=`Histogram ${k} — eksperimen akhir (${fmt(all.reduce((a,r)=>a+r.count,0))} penonton)`;
    let svg='<path d="M65 15 V190 H865" fill="none" stroke="#94a3b8"/>';
    rows.forEach((r,i)=>{const h=165*r.count/max;svg+=`<rect x="${65+i*w}" y="${190-h}" width="${Math.max(1,w-1)}" height="${h}" fill="${r.bin_left_s>=180?'#c24132':'#176bba'}"><title>${r.bin_left_s}–${r.bin_right_s} s: ${r.count}</title></rect>`;});
    svg+=`<text x="58" y="24" text-anchor="end" font-size="11">${fmt(max)}</text><text x="65" y="207" font-size="11">0 s</text><text x="865" y="207" text-anchor="end" font-size="11">${rows.at(-1).bin_right_s} s</text><text x="465" y="225" text-anchor="middle" font-size="12">Waktu tunggu (detik), merah ≥ 180 detik</text>`;
    $('hist').innerHTML=svg;
}
function drawSensitivity() {
    const c=$('condition').value, p=parameters.conditions[c];
    $('sensparam').textContent=`Normal terpotong: μ=${p.mu} s, σ=${p.sigma} s, batas ${p.min}–${p.max} s · ${fmt(parameters.reps_per_scenario)} replikasi per skenario`;
    const rows=sensitivity.filter(r=>r.condition===c);
    $('senstable').innerHTML=resultTable(rows);
    bars(rows,'sensbars');
    const k=recommendations.find(r=>r.condition===c).recommended;
    const robust=recommendations.find(r=>r.condition==='semua kondisi').recommended;
    $('recommend').textContent=`Rekomendasi ${c}: ${k} · lintas kondisi: ${robust}`;
}
function showTab(tab) {
    toggle(false);
    clearInterval(checkpointTimer);
    for(const id of ['des','mc','sens','raw']) $(id).hidden=id!==tab;
    document.querySelectorAll('nav button').forEach(b=>b.classList.toggle('active',b.dataset.tab===tab));
}
$('reps').onchange=drawMC;
$('histselect').onchange=drawHistogram;
$('condition').onchange=drawSensitivity;
$('mcplay').onclick=()=>{
    clearInterval(checkpointTimer);
    const options=[...$('reps').options];let i=0;
    $('reps').value=options[i].value;drawMC();
    checkpointTimer=setInterval(()=>{if(++i>=options.length){clearInterval(checkpointTimer);return;}$('reps').value=options[i].value;drawMC();},1300);
};
document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>showTab(b.dataset.tab));
$('folder').onchange=async e=>{
    const files=[...e.target.files];
    try {
        await loadProject(async path=>{
            const f=files.find(f=>f.webkitRelativePath.endsWith('/'+path));
            if(!f)throw Error('File tidak ditemukan: '+path);
            return f.text();
        });
    } catch(err) { $('loadstatus').textContent=err.message+' — pilih folder project yang lengkap.'; }
};
// Opsional: jika dibuka lewat server lokal, CSV dimuat otomatis.
if(location.protocol==='http:' || location.protocol==='https:') {
    loadProject(async path=>{const r=await fetch('../'+path);if(!r.ok)throw Error(path);return r.text();}).catch(err=>$('loadstatus').textContent='Pilih folder project secara manual: '+err.message);
}
