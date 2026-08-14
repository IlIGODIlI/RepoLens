let cy = null;

document.addEventListener('DOMContentLoaded', () => {
    initTabs();
    initEventListeners();
    // Initial status load
    loadRepoStatus();
});

function initTabs() {
    const tabBtns = document.querySelectorAll('.tab-btn');
    tabBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            tabBtns.forEach(b => b.classList.remove('active'));
            document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));

            btn.classList.add('active');
            const target = btn.getAttribute('data-tab');
            document.getElementById(target).classList.add('active');

            if (target === 'tabGraph' && cy) {
                cy.resize();
                cy.fit();
            }
        });
    });
}

function initEventListeners() {
    document.getElementById('btnScan').addEventListener('click', scanRepository);
    document.getElementById('btnSync').addEventListener('click', syncChanges);
    document.getElementById('btnInitGit').addEventListener('click', initializeGit);
    document.getElementById('btnAsk').addEventListener('click', askGemini);
    document.getElementById('qaInput').addEventListener('keypress', (e) => {
        if (e.key === 'Enter') askGemini();
    });
}

function getRepoPath() {
    return document.getElementById('repoPathInput').value.trim() || '.';
}

async function loadRepoStatus() {
    const path = getRepoPath();
    try {
        const res = await fetch(`/api/repositories/status?repository_path=${encodeURIComponent(path)}`);
        if (!res.ok) return;
        const data = await res.json();
        updateDashboardMetrics(data);
        loadGraphData();
    } catch (e) {
        console.error('Failed to load status:', e);
    }
}

async function scanRepository() {
    const path = getRepoPath();
    const btn = document.getElementById('btnScan');
    btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Scanning...';
    btn.disabled = true;

    try {
        const res = await fetch('/api/repositories/scan', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ repository_path: path }),
        });

        const data = await res.json();
        btn.innerHTML = '<i class="fa-solid fa-bolt"></i> Ingest & Scan';
        btn.disabled = false;

        if (!res.ok) {
            alert('Scan error: ' + (data.detail || 'Failed to scan'));
            return;
        }

        updateDashboardMetrics(data);
        loadGraphData();

        if (!data.git_detected) {
            document.getElementById('gitInitPrompt').classList.remove('hidden');
        } else {
            document.getElementById('gitInitPrompt').classList.add('hidden');
        }

    } catch (e) {
        btn.innerHTML = '<i class="fa-solid fa-bolt"></i> Ingest & Scan';
        btn.disabled = false;
        alert('Network error while scanning repository');
    }
}

async function syncChanges() {
    const path = getRepoPath();
    const btn = document.getElementById('btnSync');
    btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Syncing...';

    try {
        const res = await fetch('/api/repositories/sync', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ repository_path: path }),
        });

        const data = await res.json();
        btn.innerHTML = '<i class="fa-solid fa-arrows-rotate"></i> Sync Changes';

        if (res.ok) {
            alert(`Sync completed! ${data.total_changes} file changes processed (Created: ${data.created.length}, Modified: ${data.modified.length}, Deleted: ${data.deleted.length})`);
            loadRepoStatus();
        }
    } catch (e) {
        btn.innerHTML = '<i class="fa-solid fa-arrows-rotate"></i> Sync Changes';
    }
}

async function initializeGit() {
    const path = getRepoPath();
    try {
        const res = await fetch('/api/repositories/git-init', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ repository_path: path }),
        });
        const data = await res.json();
        if (res.ok) {
            alert('Git repository successfully initialized!');
            document.getElementById('gitInitPrompt').classList.add('hidden');
            loadRepoStatus();
        }
    } catch (e) {
        alert('Failed to initialize Git.');
    }
}

function updateDashboardMetrics(data) {
    if (data.graph_summary) {
        document.getElementById('valTotalNodes').innerText = data.graph_summary.total_nodes || 0;
        document.getElementById('valTotalEdges').innerText = data.graph_summary.total_edges || 0;

        const distList = document.getElementById('nodeDistList');
        distList.innerHTML = '';
        if (data.graph_summary.nodes_by_type) {
            for (const [type, count] of Object.entries(data.graph_summary.nodes_by_type)) {
                distList.innerHTML += `
                    <div class="dist-row">
                        <span>${type}</span>
                        <strong>${count}</strong>
                    </div>
                `;
            }
        }
    }

    if (data.git) {
        document.getElementById('gitBranchText').innerText = `Git: ${data.git.current_branch || 'Not a Git Repo'}`;
        document.getElementById('gitCommitVal').innerText = (data.git.current_commit || '-').substring(0, 7);
        document.getElementById('gitStatusVal').innerText = data.git.git_status_clean ? 'Clean' : 'Modified';
        document.getElementById('gitModVal').innerText = (data.git.modified_files || []).length;
        document.getElementById('gitUntrackedVal').innerText = (data.git.untracked_files || []).length;

        if (!data.git.is_git_repo) {
            document.getElementById('gitInitPrompt').classList.remove('hidden');
        } else {
            document.getElementById('gitInitPrompt').classList.add('hidden');
        }
    }
}

async function loadGraphData() {
    const path = getRepoPath();
    try {
        const res = await fetch(`/api/repositories/graph?repository_path=${encodeURIComponent(path)}`);
        if (!res.ok) return;
        const elements = await res.json();
        renderCytoscapeGraph(elements);
    } catch (e) {
        console.error('Failed to load graph:', e);
    }
}

function renderCytoscapeGraph(elements) {
    cy = cytoscape({
        container: document.getElementById('cy'),
        elements: elements,
        style: [
            {
                selector: 'node',
                style: {
                    'label': 'data(label)',
                    'color': '#f8fafc',
                    'font-size': '11px',
                    'text-valign': 'bottom',
                    'text-margin-y': 4,
                    'background-color': function(ele) {
                        const type = ele.data('type');
                        if (type === 'File') return '#38bdf8';
                        if (type === 'Class') return '#a855f7';
                        if (type === 'Function' || type === 'Method') return '#22c55e';
                        if (type === 'Endpoint') return '#f97316';
                        if (type === 'DatabaseModel') return '#eab308';
                        return '#64748b';
                    },
                    'width': 24,
                    'height': 24,
                }
            },
            {
                selector: 'edge',
                style: {
                    'width': 1.5,
                    'line-color': '#334155',
                    'target-arrow-color': '#334155',
                    'target-arrow-shape': 'triangle',
                    'curve-style': 'bezier',
                    'label': 'data(type)',
                    'font-size': '8px',
                    'color': '#64748b',
                }
            }
        ],
        layout: {
            name: 'cose',
            animate: false,
            padding: 30,
        }
    });
}

async function askGemini() {
    const input = document.getElementById('qaInput');
    const query = input.value.trim();
    if (!query) return;

    const path = getRepoPath();
    const msgContainer = document.getElementById('qaMessages');

    // Append user message
    msgContainer.innerHTML += `
        <div class="message user-msg">
            <div class="msg-body">${escapeHtml(query)}</div>
        </div>
    `;

    input.value = '';
    msgContainer.scrollTop = msgContainer.scrollHeight;

    // Append thinking placeholder
    const thinkingId = 'thinking_' + Date.now();
    msgContainer.innerHTML += `
        <div class="message system-msg" id="${thinkingId}">
            <i class="fa-solid fa-robot"></i>
            <div class="msg-body">
                <i class="fa-solid fa-spinner fa-spin"></i> Querying Repository Graph & Gemini reasoning...
            </div>
        </div>
    `;
    msgContainer.scrollTop = msgContainer.scrollHeight;

    try {
        const res = await fetch('/api/repositories/query', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ repository_path: path, query: query }),
        });

        const data = await res.json();
        const thinkingElem = document.getElementById(thinkingId);

        if (!res.ok) {
            thinkingElem.querySelector('.msg-body').innerHTML = `❌ Error: ${escapeHtml(data.detail || 'Query failed')}`;
            return;
        }

        let retrievedHtml = '';
        if (data.retrieved_files && data.retrieved_files.length > 0) {
            retrievedHtml = `
                <div class="retrieved-files-box">
                    <strong><i class="fa-solid fa-magnifying-glass"></i> Graph-guided Context (${data.matched_nodes_count} symbols, ${data.retrieved_files.length} files):</strong><br>
                    ${data.retrieved_files.map(f => `<span class="file-tag">${escapeHtml(f)}</span>`).join('')}
                </div>
            `;
        }

        thinkingElem.querySelector('.msg-body').innerHTML = `
            <div>${formatMarkdown(data.answer)}</div>
            ${retrievedHtml}
        `;

        msgContainer.scrollTop = msgContainer.scrollHeight;

    } catch (e) {
        const thinkingElem = document.getElementById(thinkingId);
        if (thinkingElem) {
            thinkingElem.querySelector('.msg-body').innerHTML = '❌ Failed to reach RepoLens API.';
        }
    }
}

function escapeHtml(str) {
    return str.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

function formatMarkdown(text) {
    return escapeHtml(text)
        .replace(/\n\n/g, '<br><br>')
        .replace(/\n/g, '<br>')
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/`([^`]+)`/g, '<code>$1</code>');
}
