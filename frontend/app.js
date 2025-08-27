// app.js — modern UI logic for Quantimize operator

(() => {
  // helpers
  const $ = id => document.getElementById(id);
  const select = s => document.querySelector(s);
  const qs = s => document.querySelectorAll(s);

  const btnGenerate = $('btnGenerate');
  const btnGenerate2 = $('btnGenerate2');
  const btnClear = $('btnClear');
  const btnDownloadAll = $('btnDownloadAll');
  const btnOpenCombined = $('btnOpenCombined');
  const corrList = $('corrList');
  const summaryCount = $('summaryCount');
  const mapPreview = $('mapPreview');
  const previewStatus = $('previewStatus');
  const corrTableBody = document.querySelector('#corrTable tbody');
  const curSelected = $('curSelected');
  const uiPlaceLabel = $('uiPlaceLabel');

  let currentSummary = null;
  let currentHtmlUrl = null;
  let selectedIndex = -1;

  function setPreviewUrl(url) {
    if (!url) {
      mapPreview.src = '';
      previewStatus.innerText = 'idle';
      return;
    }
    mapPreview.src = url;
    previewStatus.innerText = 'previewing';
  }

  function parseLatLonOrPlace(input) {
    const s = input.trim();
    const parts = s.split(',').map(x => x.trim());
    if (parts.length === 2 && !isNaN(parseFloat(parts[0])) && !isNaN(parseFloat(parts[1]))) {
      return {lat: parseFloat(parts[0]), lon: parseFloat(parts[1])};
    }
    return null;
  }

  function normalizeHtmlUrl(p) {
    if (!p) return null;
    if (p.startsWith('/html/')) return p;
    const parts = p.split('/');
    const fname = parts[parts.length - 1];
    return '/html/' + fname;
  }

  async function generateCorridorsFromUI() {
    const place = $('place').value.trim();
    const startRaw = $('start').value.trim();
    const endRaw = $('end').value.trim();
    const k = parseInt($('k').value) || 5;
    const diversify = $('diversify').checked;
    const penalty = parseFloat($('penalty').value) || 2.0;

    uiPlaceLabel.innerText = place;

    // build payload
    const startLatLon = parseLatLonOrPlace(startRaw);
    const endLatLon = parseLatLonOrPlace(endRaw);

    const payload = {
      place: place,
      network: 'drive',
      k: k,
      diversify: diversify,
      penalty: penalty,
      show_times: true
    };

    if (startLatLon) {
      payload.start_lat = startLatLon.lat;
      payload.start_lon = startLatLon.lon;
    } else {
      payload.start_place = startRaw || '';
    }
    if (endLatLon) {
      payload.end_lat = endLatLon.lat;
      payload.end_lon = endLatLon.lon;
    } else {
      payload.end_place = endRaw || '';
    }

    // UI feedback
    btnGenerate.disabled = true;
    btnGenerate2.disabled = true;
    btnGenerate.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Working`;

    try {
      const res = await fetch('/corridors/generate', {
        method: 'POST',
        headers: {'Content-Type':'application/json'},
        body: JSON.stringify(payload)
      });

      if (!res.ok) {
        const text = await res.text();
        alert('Server error: ' + res.status + '\n' + text);
        return;
      }

      const data = await res.json();
      currentSummary = data.summary || data;
      currentHtmlUrl = normalizeHtmlUrl(data.html_url || data.html);
      selectedIndex = -1;
      renderSummary();
      if (currentHtmlUrl) {
        setPreviewUrl(currentHtmlUrl);
      }
    } catch (err) {
      console.error(err);
      alert('Network or server error. See console.');
    } finally {
      btnGenerate.disabled = false;
      btnGenerate2.disabled = false;
      btnGenerate.innerHTML = `<i class="fa-solid fa-play me-2"></i>Generate`;
    }
  }

  function renderSummary() {
    corrList.innerHTML = '';
    corrTableBody.innerHTML = '';
    if (!Array.isArray(currentSummary) || currentSummary.length === 0) {
      summaryCount.innerText = 'No corridors';
      return;
    }
    summaryCount.innerText = `${currentSummary.length} candidates`;

    currentSummary.forEach((c, i) => {
      const stats = c.stats || {};
      const mins = ((stats.total_travel_time_s||0)/60).toFixed(2);
      const km = ((stats.total_length_m||0)/1000).toFixed(2);
      const inter = stats.intersections || 0;
      const score = c.score === undefined ? 'N/A' : c.score.toFixed(3);
      // list card
      const card = document.createElement('div');
      card.className = 'p-2 border rounded corridor-card';
      card.style.display = 'flex';
      card.style.justifyContent = 'space-between';
      card.style.alignItems = 'center';
      card.innerHTML = `
        <div>
          <div style="font-weight:700">#${i+1} <span class="small-muted">• ${mins} min</span></div>
          <div class="small-muted">${km} km • ${inter} intersections • score ${score}</div>
        </div>
        <div style="display:flex; gap:8px; align-items:center">
          <button class="btn btn-sm btn-outline-primary" data-idx="${i}" title="Preview this corridor"><i class="fa-solid fa-eye"></i></button>
          <button class="btn btn-sm btn-outline-secondary" data-json="${i}" title="View raw JSON"><i class="fa-solid fa-code"></i></button>
        </div>
      `;
      corrList.appendChild(card);

      // table row
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>#${i+1}</td>
        <td>${mins}</td>
        <td>${km}</td>
        <td>${inter}</td>
        <td>${score}</td>
        <td>
          <button class="btn btn-sm btn-light me-1" data-idx="${i}"><i class="fa-solid fa-location-dot"></i> Preview</button>
          <button class="btn btn-sm btn-outline-secondary" data-json="${i}"><i class="fa-solid fa-file-lines"></i> JSON</button>
        </td>
      `;
      corrTableBody.appendChild(tr);
    });

    // attach events
    qs('[data-idx]').forEach(btn => {
      btn.onclick = (ev) => {
        const idx = parseInt(ev.currentTarget.getAttribute('data-idx'), 10);
        onSelectCorridor(idx);
      };
    });
    qs('[data-json]').forEach(btn => {
      btn.onclick = (ev) => {
        const idx = parseInt(ev.currentTarget.getAttribute('data-json'), 10);
        showJsonModal(idx);
      };
    });
  }

  function onSelectCorridor(idx) {
    selectedIndex = idx;
    curSelected.innerText = `Selected corridor #${idx+1}`;
    // create a small per-corridor temporary HTML to preview only that corridor? For now show the combined HTML (server side)
    if (currentHtmlUrl) {
      // to highlight selection we can append a query param (ignored by server) — keep simple
      setPreviewUrl(currentHtmlUrl + (currentHtmlUrl.includes('?') ? '&' : '?') + 'sel=' + idx);
    }
  }


  function showJsonModal(idx) {
    const modalJson = document.getElementById('modalJson');
    const m = new bootstrap.Modal(document.getElementById('jsonModal'));
    modalJson.innerText = JSON.stringify(currentSummary[idx], null, 2);
    m.show();
  }

  function downloadAll() {
    if (!currentSummary) { alert('No summary to download'); return; }
    const blob = new Blob([JSON.stringify(currentSummary, null, 2)], {type: 'application/json'});
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url; a.download = 'corridors_summary.json'; document.body.appendChild(a); a.click(); a.remove();
    URL.revokeObjectURL(url);
  }

  function openCombined() {
    if (!currentHtmlUrl) { alert('No map available'); return; }
    window.open(currentHtmlUrl, '_blank');
  }

  // wire UI
  btnGenerate.onclick = generateCorridorsFromUI;
  btnGenerate2.onclick = generateCorridorsFromUI;
  btnClear.onclick = () => {
    $('start').value = ''; $('end').value = ''; $('k').value = 5;
    currentSummary = null; currentHtmlUrl = null; renderSummary(); setPreviewUrl(null); uiPlaceLabel.innerText = $('place').value;
  };
  btnDownloadAll.onclick = downloadAll;
  btnOpenCombined.onclick = openCombined;

  // quick helpers to make initial page interactive if file open
  document.addEventListener('DOMContentLoaded', () => {
    // optionally auto-run on load by uncommenting:
    // generateCorridorsFromUI();
  });

})();
