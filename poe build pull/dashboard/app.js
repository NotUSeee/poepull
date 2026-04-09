/* PoE Builds Dashboard — Shared utilities */

function fmt(n) {
  if (n === null || n === undefined) return '0';
  return Number(n).toLocaleString();
}

function pct(n) {
  if (!n) return '0%';
  return parseFloat(n).toFixed(1) + '%';
}

function setLoading(el) {
  el.innerHTML = '<div class="loading">Loading...</div>';
}

function setEmpty(el, msg) {
  el.innerHTML = '<div class="empty">' + (msg || 'No data available') + '</div>';
}

function buildTable(cols, rows) {
  if (!rows || rows.length === 0) return '<div class="empty">No data</div>';
  var html = '<table class="data-table"><thead><tr>';
  cols.forEach(function(c) {
    html += '<th' + (c.align === 'right' ? ' class="num"' : '') + '>' + c.label + '</th>';
  });
  html += '</tr></thead><tbody>';
  rows.forEach(function(row) {
    html += '<tr>';
    cols.forEach(function(c) {
      var val = row[c.key];
      if (val === null || val === undefined) val = '-';
      var cls = c.align === 'right' ? ' class="num"' : '';
      if (c.tag) {
        val = '<span class="tag ' + (c.tagClass || '') + '">' + val + '</span>';
      }
      if (c.format === 'number') val = fmt(val);
      if (c.format === 'pct') val = pct(val);
      html += '<td' + cls + '>' + val + '</td>';
    });
    html += '</tr>';
  });
  html += '</tbody></table>';
  return html;
}

/* Simple bar chart (pure CSS, no library needed) */
function buildBarChart(data, colorClass) {
  if (!data || !data.labels) return '';
  var max = Math.max.apply(null, data.values) || 1;
  var html = '<div style="display:flex;align-items:flex-end;gap:4px;height:200px;padding-top:20px;">';
  for (var i = 0; i < data.labels.length; i++) {
    var h = Math.max(2, (data.values[i] / max) * 180);
    html += '<div style="flex:1;display:flex;flex-direction:column;align-items:center;gap:4px;">';
    html += '<span style="font-size:0.7rem;color:var(--muted);">' + fmt(data.values[i]) + '</span>';
    html += '<div style="width:100%;height:' + h + 'px;background:var(--' + (colorClass || 'gold') + ');border-radius:3px 3px 0 0;opacity:0.8;"></div>';
    html += '<span style="font-size:0.65rem;color:var(--muted);white-space:nowrap;">' + data.labels[i] + '</span>';
    html += '</div>';
  }
  html += '</div>';
  return html;
}

/* Donut chart (pure SVG) */
function buildDonutChart(segments) {
  if (!segments || segments.length === 0) return '';
  var total = segments.reduce(function(s, d) { return s + (d.value || 0); }, 0) || 1;
  var size = 180, cx = 90, cy = 90, r = 70, sw = 24;
  var circ = 2 * Math.PI * r;
  var offset = 0;
  var html = '<div style="display:flex;align-items:center;gap:1.5rem;justify-content:center;">';
  html += '<svg width="' + size + '" height="' + size + '" viewBox="0 0 ' + size + ' ' + size + '">';
  segments.forEach(function(seg) {
    var pctVal = seg.value / total;
    var dash = pctVal * circ;
    html += '<circle cx="' + cx + '" cy="' + cy + '" r="' + r + '" fill="none" ';
    html += 'stroke="' + seg.color + '" stroke-width="' + sw + '" ';
    html += 'stroke-dasharray="' + dash + ' ' + (circ - dash) + '" ';
    html += 'stroke-dashoffset="' + (-offset) + '" ';
    html += 'transform="rotate(-90 ' + cx + ' ' + cy + ')" opacity="0.85"/>';
    offset += dash;
  });
  html += '<text x="' + cx + '" y="' + cy + '" text-anchor="middle" dy="0.35em" ';
  html += 'fill="var(--text)" font-size="1.5rem" font-weight="700">' + fmt(total) + '</text>';
  html += '</svg>';
  html += '<div style="display:flex;flex-direction:column;gap:0.4rem;">';
  segments.forEach(function(seg) {
    var p = ((seg.value / total) * 100).toFixed(1);
    html += '<div style="display:flex;align-items:center;gap:0.5rem;font-size:0.8rem;">';
    html += '<div style="width:10px;height:10px;border-radius:2px;background:' + seg.color + ';"></div>';
    html += '<span>' + seg.label + '</span>';
    html += '<span style="color:var(--muted);margin-left:auto;">' + p + '%</span>';
    html += '</div>';
  });
  html += '</div></div>';
  return html;
}
