// Configuration
const AGENTS_DATA_PATH = 'results/agents/';
const RESULTS_DATA_PATH = 'data/';

// State
let allPredictions = [];
let filteredPredictions = [];
let availableAgents = new Set();
let lotteryResults = {
    'Power655': {},
    'Mega645': {},
    'Max3DPro': {}
};
let currentTab = 'latest'; // 'latest' or 'history'

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    Promise.all([loadPredictions(), loadResults()]).then(() => {
        filterPredictions();
    });
    setupEventListeners();
});

// Event Listeners
function setupEventListeners() {
    // Tab buttons
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
            e.target.classList.add('active');
            currentTab = e.target.dataset.tab;
            filterPredictions();
        });
    });

    // Game filter buttons
    document.querySelectorAll('.filter-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
            e.target.classList.add('active');
            filterPredictions();
        });
    });

    // Agent filter
    document.getElementById('agentFilter').addEventListener('change', filterPredictions);

    // Date filters
    document.getElementById('fromDate').addEventListener('change', filterPredictions);
    document.getElementById('toDate').addEventListener('change', filterPredictions);
}

// ... (existing code) ...

// Filter predictions
function filterPredictions() {
    const gameFilter = document.querySelector('.filter-btn.active').dataset.game;
    const agentFilter = document.getElementById('agentFilter').value;
    const fromDateVal = document.getElementById('fromDate').value;
    const toDateVal = document.getElementById('toDate').value;
    const dateFilters = document.getElementById('dateFilters');

    // Show/Hide date filters based on tab
    if (currentTab === 'history') {
        dateFilters.style.display = 'flex';
    } else {
        dateFilters.style.display = 'none';
    }

    // Find latest date across all predictions
    let maxDate = 0;
    allPredictions.forEach(pred => {
        const d = parseDate(pred.prediction_date).getTime();
        if (d > maxDate) maxDate = d;
    });

    filteredPredictions = allPredictions.filter(pred => {
        const predDate = parseDate(pred.prediction_date).getTime();

        // Tab filtering
        if (currentTab === 'latest') {
            if (predDate !== maxDate) return false;
        } else {
            // History tab logic
            if (predDate === maxDate) return false;

            // Date range filtering
            if (fromDateVal) {
                const from = new Date(fromDateVal).getTime();
                if (predDate < from) return false;
            }
            if (toDateVal) {
                const to = new Date(toDateVal).getTime();
                if (predDate > to) return false;
            }
        }

        const matchesGame = gameFilter === 'all' || pred.lottery_game === gameFilter;
        const matchesAgent = agentFilter === 'all' || pred.agent === agentFilter;
        return matchesGame && matchesAgent;
    });

    displayPredictions();
    displayLatestResults();
}

// Load predictions from JSON files
async function loadPredictions() {
    const loading = document.getElementById('loading');
    const results = document.getElementById('results');
    const emptyState = document.getElementById('emptyState');

    loading.style.display = 'block';
    results.style.display = 'none';
    emptyState.style.display = 'none';

    try {
        const agentFiles = [
            'GPT-4o-mini.json',
            'gemini-2.5-flash.json',
            'gpt-5-mini.json',
            'gpt-5.json'
        ];

        const promises = agentFiles.map(file =>
            fetch(`${AGENTS_DATA_PATH}${file}`)
                .then(res => res.ok ? res.json() : null)
                .catch(() => null)
        );

        const results_data = await Promise.all(promises);

        allPredictions = results_data
            .filter(data => data !== null)
            .flatMap((data, idx) => {
                const agentName = agentFiles[idx].replace('.json', '');
                availableAgents.add(agentName);

                return data.map(pred => ({
                    ...pred,
                    agent: agentName
                }));
            });

        if (allPredictions.length === 0) {
            loading.style.display = 'none';
            emptyState.style.display = 'block';
            return;
        }

        populateAgentFilter();

    } catch (error) {
        console.error('Error loading predictions:', error);
        loading.style.display = 'none';
        emptyState.style.display = 'block';
    }
}

// Load lottery results from CSV
async function loadResults() {
    try {
        const [megaRes, powerRes, max3dRes] = await Promise.all([
            fetch(`${RESULTS_DATA_PATH}mega645_results.csv`).then(r => r.text()),
            fetch(`${RESULTS_DATA_PATH}power655_results.csv`).then(r => r.text()),
            fetch(`${RESULTS_DATA_PATH}max3dpro_results.csv`).then(r => r.text())
        ]);

        parseCSV(megaRes, 'Mega645');
        parseCSV(powerRes, 'Power655');
        parseCSV(max3dRes, 'Max3DPro');
    } catch (error) {
        console.error('Error loading results:', error);
    }
}

function parseCSV(csvText, type) {
    const lines = csvText.split('\n');
    // Skip header
    for (let i = 1; i < lines.length; i++) {
        const line = lines[i].trim();
        if (!line) continue;

        const parts = line.split(',');
        // Date format in CSV is DD/MM/YYYY
        const date = parts[0];

        // Convert to DD-MM-YYYY to match JSON
        const normalizedDate = date.replace(/\//g, '-');

        if (type === 'Mega645') {
            // Mega 6/45: bonus column seems to be one of the numbers based on observation
            // Columns: date,jackpot1,jackpot2,bonus,n1,n2,n3,n4,n5
            // Numbers are at indices 3, 4, 5, 6, 7, 8
            const numbers = parts.slice(3, 9).map(n => parseInt(n));
            lotteryResults['Mega645'][normalizedDate] = numbers;
        } else if (type === 'Max3DPro') {
            // Max 3D Pro: date,n1,n2,n3,...,n330
            // Just take first 6 numbers for display (indices 1-6)
            const numbers = parts.slice(1, 7).map(n => parseInt(n));
            lotteryResults['Max3DPro'][normalizedDate] = numbers;
        } else {
            // Power 6/55: date,jackpot1,jackpot2,bonus,n1,n2,n3,n4,n5,n6
            // Main numbers: n1-n6 (indices 4-9)
            // Bonus: index 3
            const mainNumbers = parts.slice(4, 10).map(n => parseInt(n));
            const bonus = parseInt(parts[3]);
            lotteryResults['Power655'][normalizedDate] = { main: mainNumbers, bonus: bonus };
        }
    }
}

// Populate agent filter dropdown
function populateAgentFilter() {
    const select = document.getElementById('agentFilter');
    select.innerHTML = '<option value="all">Tất cả AI</option>';
    Array.from(availableAgents).sort().forEach(agent => {
        const option = document.createElement('option');
        option.value = agent;
        option.textContent = agent;
        select.appendChild(option);
    });
}

// Convert date string (DD-MM-YYYY) to Date object for comparison
function parseDate(dateStr) {
    const [day, month, year] = dateStr.split('-').map(Number);
    return new Date(year, month - 1, day);
}

// Filter predictions
function filterPredictions() {
    const gameFilter = document.querySelector('.filter-btn.active').dataset.game;
    const agentFilter = document.getElementById('agentFilter').value;

    // Find latest date across all predictions
    let maxDate = 0;
    allPredictions.forEach(pred => {
        const d = parseDate(pred.prediction_date).getTime();
        if (d > maxDate) maxDate = d;
    });

    filteredPredictions = allPredictions.filter(pred => {
        const predDate = parseDate(pred.prediction_date).getTime();

        // Tab filtering
        if (currentTab === 'latest') {
            if (predDate !== maxDate) return false;
        } else {
            if (predDate === maxDate) return false;
        }

        const matchesGame = gameFilter === 'all' || pred.lottery_game === gameFilter;
        const matchesAgent = agentFilter === 'all' || pred.agent === agentFilter;
        return matchesGame && matchesAgent;
    });

    displayPredictions();
    displayLatestResults();
}

// Display latest lottery results
function displayLatestResults() {
    const container = document.getElementById('latestResults');

    if (currentTab !== 'latest') {
        container.style.display = 'none';
        return;
    }

    container.style.display = 'grid';

    // Get latest results for each game
    const games = ['Mega645', 'Power655', 'Max3DPro'];
    let html = '';

    games.forEach(game => {
        const results = lotteryResults[game];
        const dates = Object.keys(results).sort((a, b) => parseDate(b) - parseDate(a));

        if (dates.length > 0) {
            const latestDate = dates[0];
            const result = results[latestDate];
            const gameName = game === 'Power655' ? 'Power 6/55' : (game === 'Mega645' ? 'Mega 6/45' : 'Max 3D Pro');
            const badgeClass = game.toLowerCase();

            let ballsHtml = '';
            if (game === 'Mega645' || game === 'Max3DPro') {
                ballsHtml = result.map(n => `<div class="result-ball">${String(n).padStart(2, '0')}</div>`).join('');
            } else {
                ballsHtml = result.main.map(n => `<div class="result-ball">${String(n).padStart(2, '0')}</div>`).join('');
                ballsHtml += `<div class="result-ball bonus">${String(result.bonus).padStart(2, '0')}</div>`;
            }

            html += `
                <div class="result-card">
                    <div class="result-header">
                        <span class="game-badge ${badgeClass}">${gameName}</span>
                        <span class="result-date">📅 ${latestDate}</span>
                    </div>
                    <div class="result-balls">
                        ${ballsHtml}
                    </div>
                </div>
            `;
        }
    });

    container.innerHTML = html;
}

// Display filtered predictions
function displayPredictions() {
    const loading = document.getElementById('loading');
    const results = document.getElementById('results');
    const emptyState = document.getElementById('emptyState');

    loading.style.display = 'none';

    if (filteredPredictions.length === 0) {
        results.style.display = 'none';
        emptyState.style.display = 'block';
        return;
    }

    results.style.display = 'grid';
    emptyState.style.display = 'none';

    // Sort by date (descending), then game, then agent
    const sorted = filteredPredictions.sort((a, b) => {
        const dateA = parseDate(a.prediction_date);
        const dateB = parseDate(b.prediction_date);
        if (dateB - dateA !== 0) return dateB - dateA;

        if (a.lottery_game !== b.lottery_game) {
            return a.lottery_game.localeCompare(b.lottery_game);
        }
        return a.agent.localeCompare(b.agent);
    });

    results.innerHTML = sorted.map(pred => createPredictionCard(pred)).join('');
}

// Create prediction card HTML
function createPredictionCard(prediction) {
    const gameBadgeClass = prediction.lottery_game.toLowerCase();
    const gameDisplayName = prediction.lottery_game === 'Power655' ? 'Power 6/55' : (prediction.lottery_game === 'Mega645' ? 'Mega 6/45' : 'Max 3D Pro');

    let reasoning = prediction.reasoning || 'Không có lý do phân tích';
    reasoning = reasoning.replace(/^\[.*?\]\s*/, '');

    // Calculate accuracy if in history mode
    let accuracyHtml = '';
    if (currentTab === 'history') {
        const result = lotteryResults[prediction.lottery_game][prediction.prediction_date];
        if (result) {
            let matches = 0;
            let isBonusMatch = false;

            if (prediction.lottery_game === 'Mega645' || prediction.lottery_game === 'Max3DPro') {
                // Result is array of 6 numbers
                matches = prediction.numbers.filter(n => result.includes(n)).length;
            } else {
                // Power 6/55: result has { main: [], bonus: n }
                matches = prediction.numbers.filter(n => result.main.includes(n)).length;
                if (prediction.numbers.includes(result.bonus)) {
                    isBonusMatch = true; // Bonus match logic varies, usually 5+1 is special
                }
            }

            let badgeClass = 'accuracy-low';
            if (matches >= 5) badgeClass = 'accuracy-high';
            else if (matches >= 3) badgeClass = 'accuracy-medium';

            const percentage = Math.round((matches / 6) * 100);
            accuracyHtml = `<div class="accuracy-badge ${badgeClass}">${matches}/6 (${percentage}%)</div>`;
        } else {
            accuracyHtml = `<div class="accuracy-badge accuracy-low">Chưa có KQ</div>`;
        }
    }

    return `
        <div class="prediction-card">
            <div class="card-header">
                <span class="game-badge ${gameBadgeClass}">${gameDisplayName}</span>
                <span class="agent-name">${prediction.agent}</span>
            </div>
            
            <div class="meta-info">
                <div class="strategy-tag">${prediction.strategy}</div>
                <div class="prediction-date">
                    📅 ${prediction.prediction_date}
                    ${accuracyHtml}
                </div>
            </div>
            
            <div class="numbers">
                ${prediction.numbers.map(num => {
        let isMatched = false;
        if (currentTab === 'history') {
            const result = lotteryResults[prediction.lottery_game][prediction.prediction_date];
            if (result) {
                if (prediction.lottery_game === 'Mega645' || prediction.lottery_game === 'Max3DPro') {
                    isMatched = result.includes(num);
                } else {
                    isMatched = result.main.includes(num) || result.bonus === num;
                }
            }
        }
        const matchedClass = isMatched ? 'matched' : '';
        return `<div class="number-ball ${matchedClass}">${String(num).padStart(2, '0')}</div>`;
    }).join('')}
            </div>
            
            <div class="reasoning">
                <div class="reasoning-label">💡 Lý do phân tích:</div>
                <div class="reasoning-text">${reasoning}</div>
            </div>
        </div>
    `;
}
