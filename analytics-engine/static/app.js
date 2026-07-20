// ── Enregistrement du plugin matrix pour Chart.js ──
try {
    Chart.register(MatrixController, MatrixElement);
} catch (e) {
    console.warn("Erreur d'enregistrement Chart Matrix:", e);
}

// ── Tab Navigation ──
document.querySelectorAll('.tab').forEach(btn => {
    btn.addEventListener('click', () => {
        document.querySelectorAll('.tab').forEach(b => b.classList.remove('active'));
        document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
        btn.classList.add('active');
        document.getElementById('tab-' + btn.dataset.tab).classList.add('active');
    });
});

// ── Helpers ──
function fmt(n) {
    if (n >= 1000000) return (n / 1000000).toFixed(1) + 'M';
    if (n >= 1000) return (n / 1000).toFixed(1) + 'k';
    return n;
}

function fmtRetention(sec) {
    if (!sec || sec === 0) return '—';
    const m = Math.floor(sec / 60);
    const s = Math.round(sec % 60);
    return m > 0 ? `${m}m ${s}s` : `${s}s`;
}

function fmtDate(dateStr) {
    if (!dateStr) return '—';
    const d = new Date(dateStr);
    return d.toLocaleDateString('fr-FR', { day: 'numeric', month: 'short', year: 'numeric' });
}

function showLoading(containerId) {
    document.getElementById(containerId).innerHTML = '<div class="loading">Chargement…</div>';
}

function showError(containerId, msg) {
    document.getElementById(containerId).innerHTML = `<div class="error">${msg}</div>`;
}

// ── API Calls ──
async function fetchJSON(url) {
    const res = await fetch(url);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return res.json();
}

// ── Overview ──
async function loadOverview() {
    const container = document.getElementById('overview-container');
    showLoading('overview-container');
    try {
        const data = await fetchJSON('/api/overview');
        const overview = data.overview;
        let html = '';
        for (const [channel, stats] of Object.entries(overview)) {
            html += `
                <div class="card">
                    <h3>${channel}</h3>
                    <div class="stat"><span class="label">Vues totales</span><span class="value">${fmt(stats.total_views)}</span></div>
                    <div class="stat"><span class="label">Rétention moyenne</span><span class="value">${fmtRetention(stats.avg_retention_seconds)}</span></div>
                    <div class="stat"><span class="label">Meilleure heure</span><span class="value">${stats.best_hour || '—'}</span></div>
                    <div class="stat"><span class="label">Meilleur format</span><span class="value">${stats.best_format || '—'}</span></div>
                </div>
            `;
        }
        container.innerHTML = html;
    } catch (e) {
        showError('overview-container', 'Erreur : ' + e.message);
    }
}

// ── Videos ──
async function loadVideos() {
    const select = document.getElementById('channel-select');
    const container = document.getElementById('videos-container');
    showLoading('videos-container');

    try {
        // populate channel selector
        const overviewData = await fetchJSON('/api/overview');
        const channels = Object.keys(overviewData.overview);
        select.innerHTML = channels.map(ch => `<option value="${ch}">${ch}</option>`).join('');

        async function loadForChannel() {
            const channel = select.value;
            showLoading('videos-container');
            try {
                const data = await fetchJSON(`/api/videos/${encodeURIComponent(channel)}`);
                const videos = data.videos || [];
                if (videos.length === 0) {
                    container.innerHTML = '<p>Aucune vidéo trouvée.</p>';
                    return;
                }
                let html = '';
                for (const v of videos) {
                    html += `
                        <div class="video-item">
                            <div class="title">${v.title}</div>
                            <div class="meta">
                                <span>📅 <span class="val">${fmtDate(v.published_at)}</span></span>
                                <span>👁️ <span class="val">${fmt(v.views)}</span></span>
                                <span>👍 <span class="val">${fmt(v.likes)}</span></span>
                                <span>💬 <span class="val">${v.comments}</span></span>
                                <span>🔄 <span class="val">${v.shares || 0}</span></span>
                                <span>⏱️ <span class="val">${fmtRetention(v.avg_retention_seconds)}</span></span>
                            </div>
                        </div>
                    `;
                }
                container.innerHTML = html;
            } catch (e) {
                showError('videos-container', 'Erreur : ' + e.message);
            }
        }

        select.addEventListener('change', loadForChannel);

        // Premier chargement des vidéos + graphes
        await loadForChannel();
        loadCharts(select.value);
    } catch (e) {
        showError('videos-container', 'Erreur : ' + e.message);
    }
}

// ── Trends ──
async function loadTrends() {
    const container = document.getElementById('trends-container');
    showLoading('trends-container');
    try {
        const data = await fetchJSON('/api/trends');
        const trends = data.trends || [];
        if (trends.length === 0) {
            container.innerHTML = '<p>Aucune tendance enregistrée.</p>';
            return;
        }
        let html = '<table><thead><tr><th>Mot-clé</th><th>Score</th><th>Source</th><th>Chaîne</th><th>Récupéré le</th></tr></thead><tbody>';
        for (const t of trends) {
            html += `<tr>
                <td><strong>${t.keyword}</strong></td>
                <td>${t.score !== undefined && t.score !== null ? t.score.toFixed(2) : '—'}</td>
                <td>${t.source === 'google_trends' ? '🔍 Google Trends' : t.source === 'youtube_search' ? '▶️ YouTube Search' : t.source || '—'}</td>
                <td>${t.channel_name || '—'}</td>
                <td>${t.fetched_at ? fmtDate(t.fetched_at) : '—'}</td>
            </tr>`;
        }
        html += '</tbody></table>';
        container.innerHTML = html;
    } catch (e) {
        showError('trends-container', 'Erreur : ' + e.message);
    }
}

// ── Recommendations ──
async function loadRecommendations() {
    const container = document.getElementById('recommendations-container');
    showLoading('recommendations-container');
    try {
        const data = await fetchJSON('/api/recommendations');
        const recs = data.recommendations || [];
        if (recs.length === 0) {
            container.innerHTML = '<p>Aucune recommandation.</p>';
            return;
        }
        let html = '<table><thead><tr><th>Mot-clé</th><th>Titre suggéré</th><th>Confiance</th></tr></thead><tbody>';
        for (const r of recs) {
            html += `<tr>
                <td><strong>${r.keyword}</strong></td>
                <td>${r.suggested_title}</td>
                <td><span class="badge">${(r.confidence_score * 100).toFixed(0)}%</span></td>
            </tr>`;
        }
        html += '</tbody></table>';
        container.innerHTML = html;
    } catch (e) {
        showError('recommendations-container', 'Erreur : ' + e.message);
    }
}

// ── Compare ──
async function loadCompare() {
    const container = document.getElementById('compare-container');
    showLoading('compare-container');
    try {
        const data = await fetchJSON('/api/compare');
        const compare = data.compare || {};
        const channels = Object.keys(compare);
        if (channels.length === 0) {
            container.innerHTML = '<p>Aucune donnée comparative.</p>';
            return;
        }
        let html = '<table><thead><tr><th>Métrique</th>';
        for (const ch of channels) {
            html += `<th>${ch}</th>`;
        }
        html += '</tr></thead><tbody>';
        const metrics = [
            { key: 'total_views', label: 'Vues totales', fmt: fmt },
            { key: 'avg_retention_seconds', label: 'Rétention moyenne', fmt: fmtRetention },
            { key: 'best_hour', label: 'Meilleure heure', fmt: v => v || '—' },
            { key: 'best_format', label: 'Meilleur format', fmt: v => v || '—' },
        ];
        for (const m of metrics) {
            html += `<tr><td><strong>${m.label}</strong></td>`;
            for (const ch of channels) {
                html += `<td>${m.fmt(compare[ch][m.key])}</td>`;
            }
            html += '</tr>';
        }
        html += '</tbody></table>';
        container.innerHTML = html;
    } catch (e) {
        showError('compare-container', 'Erreur : ' + e.message);
    }
}

// ── Chart.js ──
let chartInstances = {};

function destroyChart(key) {
    if (chartInstances[key]) {
        chartInstances[key].destroy();
        delete chartInstances[key];
    }
}

async function loadCharts(channel) {
    try {
        // Views Trend (line)
        const trendData = await fetchJSON(`/api/views_trend/${encodeURIComponent(channel)}`);
        destroyChart('viewsTrend');
        const ctx1 = document.getElementById('viewsTrendChart');
        if (ctx1 && trendData.trend) {
            const labels = Object.keys(trendData.trend).sort();
            const values = labels.map(d => trendData.trend[d]);
            chartInstances['viewsTrend'] = new Chart(ctx1, {
                type: 'line',
                data: {
                    labels: labels.map(d => fmtDate(d)),
                    datasets: [{
                        label: 'Vues',
                        data: values,
                        borderColor: '#e94560',
                        backgroundColor: 'rgba(233,69,96,0.1)',
                        fill: true,
                        tension: 0.4,
                    }]
                },
                options: {
                    responsive: true,
                    plugins: {
                        legend: { labels: { color: '#e0e0e0' } }
                    },
                    scales: {
                        x: { ticks: { color: '#888', maxTicksLimit: 10 } },
                        y: { ticks: { color: '#888' } }
                    }
                }
            });
        }

        // Retention Area
        const analyticsData = await fetchJSON(`/api/analytics_full/${encodeURIComponent(channel)}`);
        destroyChart('retentionArea');
        const ctx2 = document.getElementById('retentionAreaChart');
        if (ctx2 && analyticsData.retention) {
            const labels = Object.keys(analyticsData.retention).sort();
            const values = labels.map(d => analyticsData.retention[d]);
            chartInstances['retentionArea'] = new Chart(ctx2, {
                type: 'line',
                data: {
                    labels: labels.map(d => fmtDate(d)),
                    datasets: [{
                        label: 'Rétention (s)',
                        data: values,
                        borderColor: '#e94560',
                        backgroundColor: 'rgba(233,69,96,0.15)',
                        fill: true,
                        tension: 0.4,
                    }]
                },
                options: {
                    responsive: true,
                    plugins: {
                        legend: { labels: { color: '#e0e0e0' } }
                    },
                    scales: {
                        x: { ticks: { color: '#888', maxTicksLimit: 10 } },
                        y: { ticks: { color: '#888' } }
                    }
                }
            });
        }

        // Engagement Bar
        destroyChart('engagementBar');
        const ctx3 = document.getElementById('engagementBarChart');
        if (ctx3 && analyticsData.engagement) {
            const videoIds = Object.keys(analyticsData.engagement).slice(0, 10);
            const labels = videoIds.map(id => id.slice(0, 8) + '…');
            const likes = videoIds.map(id => analyticsData.engagement[id].likes || 0);
            const comments = videoIds.map(id => analyticsData.engagement[id].comments || 0);
            const shares = videoIds.map(id => analyticsData.engagement[id].shares || 0);
            chartInstances['engagementBar'] = new Chart(ctx3, {
                type: 'bar',
                data: {
                    labels: labels,
                    datasets: [
                        { label: '👍 Likes', data: likes, backgroundColor: '#e94560' },
                        { label: '💬 Comments', data: comments, backgroundColor: '#f5a623' },
                        { label: '🔄 Shares', data: shares, backgroundColor: '#4ecdc4' },
                    ]
                },
                options: {
                    responsive: true,
                    plugins: {
                        legend: { labels: { color: '#e0e0e0', boxWidth: 12 } }
                    },
                    scales: {
                        x: { ticks: { color: '#888' } },
                        y: { ticks: { color: '#888' } }
                    }
                }
            });
        }

        // Heatmap
        const pubStats = await fetchJSON(`/api/publication_stats/${encodeURIComponent(channel)}`);
        destroyChart('heatmap');
        const ctx4 = document.getElementById('heatmapChart');
        if (ctx4 && pubStats.heatmap) {
            const days = ['Dim', 'Lun', 'Mar', 'Mer', 'Jeu', 'Ven', 'Sam'];
            const hours = Array.from({ length: 24 }, (_, i) => `${i}h`);
            const data = [];
            for (let d = 0; d < 7; d++) {
                for (let h = 0; h < 24; h++) {
                    const val = (pubStats.heatmap && pubStats.heatmap[d]) ? pubStats.heatmap[d][h] : 0;
                    data.push(val || 0);
                }
            }
            const maxVal = Math.max(...data, 1);
            chartInstances['heatmap'] = new Chart(ctx4, {
                type: 'matrix',
                data: {
                    datasets: [{
                        label: 'Publications',
                        data: data.map((v, i) => ({
                            x: i % 24,
                            y: Math.floor(i / 24),
                            v: v,
                        })),
                        backgroundColor(ctx) {
                            const val = ctx.dataset.data[ctx.dataIndex].v;
                            const alpha = val / maxVal;
                            return `rgba(233, 69, 96, ${alpha})`;
                        },
                        borderColor: '#1a1a2e',
                        borderWidth: 1,
                        width(ctx) {
                            const chart = ctx.chart;
                            return chart.chartArea.width / 24 - 1;
                        },
                        height(ctx) {
                            const chart = ctx.chart;
                            return chart.chartArea.height / 7 - 1;
                        },
                    }]
                },
                options: {
                    responsive: true,
                    plugins: {
                        legend: { display: false },
                        tooltip: {
                            callbacks: {
                                title() { return ''; },
                                label(ctx) {
                                    const d = ctx.dataset.data[ctx.dataIndex];
                                    return `${days[d.y]} ${d.x}h: ${d.v} publication(s)`;
                                }
                            }
                        }
                    },
                    scales: {
                        x: {
                            type: 'linear',
                            offset: false,
                            min: -0.5, max: 23.5,
                            ticks: { color: '#888', stepSize: 3, callback: v => `${v}h` },
                            grid: { display: false }
                        },
                        y: {
                            type: 'linear',
                            offset: false,
                            min: -0.5, max: 6.5,
                            ticks: { color: '#888', stepSize: 1, callback: v => days[v] },
                            grid: { display: false }
                        }
                    }
                }
            });
        }
    } catch (e) {
        console.error('Chart error:', e);
    }
}

// ── Init ──
document.addEventListener('DOMContentLoaded', () => {
    loadOverview();
    loadVideos();
    loadTrends();
    loadRecommendations();
    loadCompare();
});

// ── Recharger les graphiques quand on change de chaîne ──
document.addEventListener('change', (e) => {
    if (e.target.id === 'channel-select') {
        loadCharts(e.target.value);
    }
});
