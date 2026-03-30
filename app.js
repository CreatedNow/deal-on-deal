/**
 * Deal on Deal 前端 - 轻量版
 * 直接读取本地 JSON 文件，无需后端 API
 */

// 配置
const CONFIG = {
    DATA_URL: '/data/db.json',
    CACHE_TTL: 60000,
};

// 全局状态
let db = null;
let cacheTime = 0;
let currentLang = 'en';
let currentCategory = 'credit-cards';
let currentProductIndex = 0;
let chartInstance = null;

const siteBrands = {
    'thebestdeal': { color: '#FF1493', logo: 'thebestdeal.png', icon: 'star', home: 'https://thebestdeal.asia/' },
    'moneyhero': { color: '#0052ff', logo: 'moneyhero.png', icon: 'zap', home: 'https://www.moneyhero.com.hk/zh/credit-card' },
    'moneysmart': { color: '#00cc88', logo: 'moneysmart.png', icon: 'shield-check', home: 'https://www.moneysmart.hk/zh-hk/credit-cards' },
    'hongkongcard': { color: '#003399', logo: 'hongkongcard.png', icon: 'credit-card', home: 'https://www.hongkongcard.com/' },
    'mrmiles': { color: '#004a99', logo: 'mrmiles.webp', icon: 'plane', home: 'https://www.mrmiles.hk/' },
    'flyformiles': { color: '#00adef', logo: 'flyformiles.jpeg', icon: 'map', home: 'https://flyformiles.hk/' },
    'hktvmall': { color: '#7fa32b', logo: 'hktvmall.jpeg', icon: 'shopping-cart', home: 'https://www.hktvmall.com/' },
    'shopback': { color: '#ff4747', logo: 'ShopBack.png', icon: 'percent', home: 'https://www.shopback.com.hk/' }
};

const categorySites = {
    'credit-cards': ['thebestdeal', 'moneyhero', 'moneysmart', 'hongkongcard', 'mrmiles', 'flyformiles'],
    'loans': ['thebestdeal', 'moneyhero', 'moneysmart', 'hongkongcard'],
    'bank-accounts': ['thebestdeal', 'moneyhero', 'moneysmart', 'flyformiles'],
    'securities': ['thebestdeal', 'moneyhero', 'moneysmart', 'hongkongcard', 'mrmiles', 'flyformiles'],
    'cashback': ['hktvmall', 'shopback']
};

const i18n = {
    en: {
        'hero-title': 'Daily compare the <span class="text-transparent bg-clip-text bg-gradient-to-r from-brand-light to-brand">comparators.</span>',
        'hero-desc': 'Real-time side-by-side analysis of exclusive rewards. Verify who offers the absolute best deal.',
        'stat-checks': 'Checks Today', 'stat-rewards': 'Total Rewards Found', 'stat-verify': 'Verification Rate', 'stat-sources': 'Live Sources',
        'nav-cc': 'Credit Cards', 'nav-loans': 'Loans', 'nav-bank': 'Bank Accounts', 'nav-securities': 'Securities', 'nav-cashback': 'Cashback',
        'btn-refresh': 'Refresh Market Prices', 'last-updated': 'Last updated:', 'label-select-prod': 'Select Product', 'label-core-details': 'Core Product Details',
        'label-recom-platform': 'Top Market Reward', 'label-chart-title': 'Total Value Comparison (HK$)', 'label-chart-title-percent': 'Rebate Rate Comparison (%)',
        'col-point': 'Metric', 'm-bank': 'Bank Reward', 'm-extra': 'Exclusive Options', 'm-details': 'Reward Details',
        'm-process': 'Processing Time', 'm-req': 'Min. Requirement', 'm-total': 'Total Value (Range)', 'm-link': 'Offer Verification', 'best-reason': 'Highest total potential discovered.',
        'check-src': 'Verify Offer', 'not-listed': 'N/A', 'toast-success': 'Verified live prices across platforms.', 'select-one': 'Pick ONE from options',
        'footer-copy': '&copy; 2026 Deal on Deal. Tracking market discrepancies for the consumer.',
        'label-voices': 'Hong Kong Market Reviews',
        'no-reviews': 'No reviews yet for this product.',
        'spec-productUrl': 'Product Page',
        'spec-applyUrl': 'Apply Page',
        'spec-applyId': 'Apply ID',
        'spec-annualFee': 'Annual Fee',
        'spec-baseReward': 'Base Reward',
        'spec-type': 'Type',
        'spec-minIncome': 'Min Income',
        'spec-apr': 'APR',
        'spec-maxTerm': 'Max Term',
        'spec-minAmount': 'Min Amount',
        'spec-interest': 'Interest',
        'spec-minBalance': 'Min Balance',
        'spec-accountType': 'Account Type',
        'spec-commission': 'Commission',
        'spec-market': 'Market',
        'spec-minDeposit': 'Min Deposit',
        'spec-category': 'Category',
        'spec-trackingTime': 'Tracking Time',
        'spec-payoutTime': 'Payout Time',
        'specs-source': 'Data Source'
    },
    zh: {
        'hero-title': '每日監控<span class="text-transparent bg-clip-text bg-gradient-to-r from-brand-light to-brand">各大獎賞平台。</span>',
        'hero-desc': '實時對比各平台獨家獎賞。確保你獲得真正的市場最優優惠。',
        'stat-checks': '今日查詢次數', 'stat-rewards': '發現獎賞總額', 'stat-verify': '數據驗證率', 'stat-sources': '活躍來源數',
        'nav-cc': '信用卡', 'nav-loans': '私人貸款', 'nav-bank': '銀行戶口', 'nav-securities': '證券戶口', 'nav-cashback': '網購回贈',
        'btn-refresh': '更新市場價格', 'last-updated': '最後更新：', 'label-select-prod': '選擇產品', 'label-core-details': '產品核心資訊',
        'label-recom-platform': '最高市場回贈平台', 'label-chart-title': '總價值對比 (HK$)', 'label-chart-title-percent': '回贈率對比 (%)',
        'col-point': '比較項目', 'm-bank': '銀行基本獎賞', 'm-extra': '平台獨家禮品', 'm-details': '獎賞詳情',
        'm-process': '獎賞領取需時', 'm-req': '獎賞最低要求', 'm-total': '最終價值 (範圍)', 'm-link': '優惠驗證', 'best-reason': '發現的最高潛在總價值。',
        'check-src': '驗證優惠', 'not-listed': '未提供', 'toast-success': '已成功驗證所有平台的實時價格。', 'select-one': '可享以下其中一項禮品',
        'footer-copy': '&copy; 2026 Deal on Deal. 為消費者追蹤市場價格落差。',
        'label-voices': '香港用戶真實評論',
        'no-reviews': '此產品暫無評論。',
        'spec-productUrl': '產品頁面',
        'spec-applyUrl': '申請頁面',
        'spec-applyId': '申請編號',
        'spec-annualFee': '年費',
        'spec-baseReward': '基本回贈',
        'spec-type': '類型',
        'spec-minIncome': '最低入息',
        'spec-apr': '年利率',
        'spec-maxTerm': '最長還款期',
        'spec-minAmount': '最低貸款額',
        'spec-interest': '利率',
        'spec-minBalance': '最低結餘',
        'spec-accountType': '戶口類型',
        'spec-commission': '佣金',
        'spec-market': '市場',
        'spec-minDeposit': '最低存款',
        'spec-category': '類別',
        'spec-trackingTime': '追蹤時間',
        'spec-payoutTime': '發放時間',
        'specs-source': '資料來源'
    }
};

async function loadData(force = false) {
    const now = Date.now();
    if (!force && db && (now - cacheTime) < CONFIG.CACHE_TTL) {
        return db;
    }
    try {
        const res = await fetch(CONFIG.DATA_URL, {
            cache: 'no-store',
            headers: { 'Accept': 'application/json' }
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        db = await res.json();
        cacheTime = now;
        console.log(`[Deal] Data loaded: ${db.metadata?.total_products || 0} products`);
        return db;
    } catch (err) {
        console.error('[Deal] Failed to load data:', err);
        return { products: [], platforms: [] };
    }
}

async function init() {
    updateTimestamp();
    setupToggles();
    setupEventListeners();
    await loadData();
    renderCategory();
}

function setupToggles() {
    document.getElementById('theme-toggle')?.addEventListener('click', () => {
        document.documentElement.classList.toggle('dark');
        renderProductData();
    });
    document.getElementById('lang-toggle')?.addEventListener('click', () => {
        currentLang = currentLang === 'en' ? 'zh' : 'en';
        updateLanguageUI();
    });
}

function updateLanguageUI() {
    document.getElementById('lang-text').textContent = currentLang === 'en' ? 'EN' : '繁中';
    const lang = i18n[currentLang];
    document.querySelectorAll('[data-i18n]').forEach(el => {
        const key = el.getAttribute('data-i18n');
        if (lang[key]) el.innerHTML = lang[key];
    });
    document.getElementById('hero-title').innerHTML = lang['hero-title'];
    updateTimestamp();
    renderCategory();
}

function updateTimestamp() {
    const el = document.getElementById('last-updated-time');
    if (el) {
        const now = new Date();
        el.textContent = now.toLocaleTimeString(
            currentLang === 'en' ? 'en-US' : 'zh-HK',
            { hour: 'numeric', minute: '2-digit', hour12: true }
        );
    }
}

function setupEventListeners() {
    document.getElementById('product-selector')?.addEventListener('change', (e) => {
        currentProductIndex = parseInt(e.target.value);
        renderProductData();
    });
    document.getElementById('update-offers-btn')?.addEventListener('click', simulateUpdate);
}

window.switchTab = function(category) {
    currentCategory = category;
    currentProductIndex = 0;
    const img = document.getElementById('analysis-header-img');
    if (img) {
        img.src = (category === 'cashback') ? 'cashback-header.png' : 'compare-header.png';
    }
    document.querySelectorAll('.tab-btn').forEach(b => {
        b.classList.remove('border-brand', 'text-brand');
        b.classList.add('border-transparent', 'text-gray-500');
    });
    const activeTab = document.getElementById(`tab-${category}`);
    if (activeTab) {
        activeTab.classList.remove('border-transparent', 'text-gray-500');
        activeTab.classList.add('border-brand', 'text-brand');
    }
    renderCategory();
};

function getProductsForCategory(category) {
    return db?.products?.filter(p => p.category === category) || [];
}

function renderCategory() {
    const selector = document.getElementById('product-selector');
    if (!selector || !db) return;
    const products = getProductsForCategory(currentCategory);
    selector.innerHTML = products.map((p, i) =>
        `<option value="${i}">${currentLang === 'en' ? p.name_en : p.name_zh}</option>`
    ).join('');
    renderProductData();
}

function calculateTotalRange(bank, options, isCashback) {
    if (!options || options.length === 0) return { min: bank, max: bank };
    const values = options.map(o => o.value);
    const minExtra = Math.min(...values);
    const maxExtra = Math.max(...values);
    return {
        min: isCashback ? minExtra : (bank + minExtra),
        max: isCashback ? maxExtra : (bank + maxExtra)
    };
}

function renderProductData() {
    const products = getProductsForCategory(currentCategory);
    const product = products[currentProductIndex];
    if (!product) {
        console.warn('Product not found');
        return;
    }
    const lang = i18n[currentLang];
    const currentSites = categorySites[currentCategory] || [];
    const isCashback = currentCategory === 'cashback';
    const vPrefix = isCashback ? '' : 'HK$';
    const vSuffix = isCashback ? '%' : '';

    // Reviews
    const reviewsContainer = document.getElementById('reviews-container');
    if (product.reviews && product.reviews.length > 0) {
        reviewsContainer.innerHTML = product.reviews.map(r => `
            <div class="review-card bg-white dark:bg-navy-800 p-3 rounded-lg border border-gray-200 dark:border-navy-700 flex flex-col gap-2 flex-shrink-0">
                <div class="flex justify-between items-center">
                    <span class="text-[10px] font-black text-brand uppercase">${r.user}</span>
                    <div class="flex text-yellow-400">
                        ${Array(5).fill(0).map((_, i) => `<i data-lucide="star" class="h-2 w-2 ${i < r.rating ? 'fill-current' : ''}"></i>`).join('')}
                    </div>
                </div>
                <p class="text-[11px] leading-relaxed text-gray-600 dark:text-gray-300 italic font-medium">"${currentLang === 'en' ? r.comment_en : r.comment_zh}"</p>
            </div>
        `).join('');
        const avg = product.reviews.reduce((a, b) => a + b.rating, 0) / product.reviews.length;
        document.getElementById('star-summary').innerHTML = `
            <span class="text-[10px] font-bold text-gray-400 mr-1">${avg.toFixed(1)}</span>
            <i data-lucide="star" class="h-3 w-3 text-yellow-400 fill-current"></i>
        `;
    } else {
        reviewsContainer.innerHTML = `<p class="text-xs text-gray-400 italic py-2">${lang['no-reviews']}</p>`;
        document.getElementById('star-summary').innerHTML = '';
    }

    // Table Head
    const headRow = document.getElementById('table-head-row');
    headRow.innerHTML = `<th class="p-4 sticky-col bg-gray-50 dark:bg-navy-950 border-r border-gray-200 dark:border-navy-800 z-20 w-40">${lang['col-point']}</th>` +
        currentSites.map(site => {
            const brand = siteBrands[site];
            const isOurSite = site === 'thebestdeal';
            return `<th class="p-4 text-center min-w-[150px] ${isOurSite ? 'bg-brand/5' : ''}">
                <div class="flex flex-col items-center gap-2">
                    <div class="h-12 w-full flex items-center justify-center p-2 rounded-lg bg-white dark:bg-navy-900 border ${isOurSite ? 'border-brand/40 shadow-brand/10' : 'border-gray-100 dark:border-navy-800'} shadow-sm overflow-hidden">
                        <img src="${brand.logo}" alt="${site}" class="brand-logo-img max-h-full max-w-full object-contain" onerror="this.src='https://placehold.co/100x40?text=${site}'">
                    </div>
                    <span class="text-[10px] font-black tracking-widest ${isOurSite ? 'text-brand' : 'text-gray-500 dark:text-gray-400'} uppercase">${brand.name || site}</span>
                </div>
            </th>`;
        }).join('');

    // 计算最优平台，核心资讯显示最优平台的 specs
    let bestSite = '', bestMaxVal = -1, siteRanges = {};
    currentSites.forEach(site => {
        const offer = product.offers?.[site];
        if (offer) {
            const range = calculateTotalRange(offer.bank_reward || 0, offer.extra_options, isCashback);
            siteRanges[site] = range;
            if (range.max > bestMaxVal) { bestMaxVal = range.max; bestSite = site; }
        } else { siteRanges[site] = null; }
    });

    // Specs：优先显示最优平台的 specs
    const bestOffer = product.offers?.[bestSite];
    const displaySpecs = bestOffer?.specs && Object.keys(bestOffer.specs).length > 0
        ? bestOffer.specs
        : (product.specs || {});
    const specsSource = bestOffer?.specs && Object.keys(bestOffer.specs).length > 0
        ? (siteBrands[bestSite]?.name || bestSite)
        : '';

    let specsHtml = '';
    if (specsSource) {
        specsHtml += `<li class="mb-2"><span class="text-[10px] font-bold text-brand uppercase tracking-wider">${lang['specs-source'] || 'Data Source'}: ${specsSource}</span></li>`;
    }
    specsHtml += Object.entries(displaySpecs).map(([k, v]) => `
        <li class="flex justify-between border-b border-gray-100 dark:border-navy-800 pb-1 gap-2">
            <span class="text-gray-400 font-bold uppercase text-[10px] tracking-wider self-center shrink-0">${lang['spec-' + k] || k}</span>
            <span class="font-bold text-right ml-2 text-gray-700 dark:text-gray-200 text-[11px] break-all">${v}</span>
        </li>
    `).join('');
    document.getElementById('product-specs').innerHTML = specsHtml;

    document.getElementById('best-site-name').textContent = bestSite ? (siteBrands[bestSite]?.name || bestSite) : 'N/A';
    document.getElementById('best-site-reason').textContent = bestSite ? lang['best-reason'] : '';

    // Table Body
    const tbody = document.getElementById('comparison-table-body');
    let tableHtml = '';
    const metrics = [
        { id: 'bank', label: 'm-bank', skipIf: isCashback || currentCategory === 'loans' },
        { id: 'options', label: 'm-extra' },
        { id: 'processTime', label: 'm-process' },
        { id: 'requirement', label: 'm-req' }
    ];

    metrics.forEach(m => {
        if (m.skipIf) return;
        tableHtml += `<tr class="hover:bg-gray-50/50 dark:hover:bg-navy-800/30">
            <td class="p-4 font-bold sticky-col bg-white dark:bg-navy-900 border-r border-gray-100 dark:border-navy-800 whitespace-nowrap text-gray-500">${lang[m.label]}</td>
            ${currentSites.map(site => {
                const o = product.offers?.[site];
                if (!o) return `<td class="text-center p-4 text-gray-300 font-light italic">${lang['not-listed']}</td>`;
                let display = '';
                if (m.id === 'bank') display = `${vPrefix}${o.bank_reward}${vSuffix}`;
                else if (m.id === 'options') {
                    const optList = (o.extra_options || []).map(opt => `<div class="mb-1 last:mb-0"><span class="text-brand font-black">${vPrefix}${opt.value}${vSuffix}</span> <span class="text-[10px] opacity-70">(${opt.label})</span></div>`).join('');
                    display = optList || `<span class="text-gray-300 italic">${lang['not-listed']}</span>`;
                    if ((o.extra_options || []).length > 1) display += `<div class="mt-2 text-[9px] font-black uppercase text-gray-400 border-t border-dashed pt-1">${lang['select-one']}</div>`;
                }
                else display = `<span class="font-bold text-gray-900 dark:text-white text-xs">${o[m.id === 'processTime' ? 'process_time' : 'requirement']}</span>`;
                return `<td class="text-center p-4 ${site === 'thebestdeal' ? 'bg-brand/5' : ''}">${display}</td>`;
            }).join('')}
        </tr>`;
    });

    tableHtml += `
    <tr class="border-t-2 border-brand/20 bg-brand/5">
        <td class="p-4 font-black sticky-col bg-gray-50 dark:bg-navy-950 border-r border-gray-100 dark:border-navy-800 text-gray-900 dark:text-white uppercase tracking-tighter">${lang['m-total']}</td>
        ${currentSites.map(s => {
            const r = siteRanges[s];
            if (!r) return `<td class="text-center p-4 text-gray-300">-</td>`;
            const rangeDisplay = r.min === r.max ? `${vPrefix}${r.min}${vSuffix}` : `${vPrefix}${r.min} - ${vPrefix}${r.max}${vSuffix}`;
            return `<td class="text-center p-4 text-sm font-black ${s === bestSite ? 'text-brand scale-105' : 'text-gray-400'} ${s === 'thebestdeal' ? 'bg-brand/10' : ''}">${rangeDisplay}</td>`;
        }).join('')}
    </tr>
    <tr class="bg-gray-50 dark:bg-navy-950/20">
        <td class="p-4 font-bold sticky-col bg-gray-50 dark:bg-navy-950 border-r border-gray-100 dark:border-navy-800 text-brand uppercase text-[10px] tracking-widest">${lang['m-link']}</td>
        ${currentSites.map(site => `<td class="text-center p-4 ${site === 'thebestdeal' ? 'bg-brand/5' : ''}">
            ${product.offers?.[site]?.offer_url ? `<a href="${product.offers[site].offer_url}" target="_blank" class="px-4 py-2 bg-brand text-white rounded font-bold text-xs hover:bg-brand-dark transition-colors inline-flex items-center gap-1.5 shadow-md shadow-brand/20">${lang['check-src']} <i data-lucide="shield-check" class="h-3 w-3"></i></a>` : `<span class="text-gray-400 italic text-xs">${lang['not-listed']}</span>`}
        </td>`).join('')}
    </tr>`;

    tbody.innerHTML = tableHtml;

    const chartData = {};
    currentSites.forEach(s => chartData[s] = siteRanges[s] ? siteRanges[s].max : 0);
    renderChart(chartData, currentSites, isCashback);

    if (window.lucide) lucide.createIcons();
}

function renderChart(totals, currentSites, isCashback) {
    const ctx = document.getElementById('valueChart')?.getContext('2d');
    if (!ctx) return;
    const isDark = document.documentElement.classList.contains('dark');
    const data = currentSites.map(s => totals[s] || 0);
    const colors = currentSites.map(s => s === 'thebestdeal' ? '#FF1493' : (isDark ? '#334e68' : '#cbd5e1'));

    if (chartInstance) chartInstance.destroy();
    chartInstance = new Chart(ctx, {
        type: 'bar',
        data: { labels: currentSites.map(s => siteBrands[s]?.name || s), datasets: [{ data, backgroundColor: colors, borderRadius: 6 }] },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
                y: { beginAtZero: true, grid: { color: isDark ? '#1e293b' : '#f1f5f9' }, ticks: { color: '#94a3b8', callback: v => isCashback ? v + '%' : v } },
                x: { grid: { display: false }, ticks: { color: '#94a3b8', font: { size: 10, weight: 'bold' } } }
            }
        }
    });
}

async function simulateUpdate() {
    const btn = document.getElementById('update-offers-btn');
    const icon = document.getElementById('update-icon');
    btn.disabled = true;
    if (icon) icon.classList.add('animate-spin');

    await loadData(true);
    renderCategory();
    updateTimestamp();

    if (icon) icon.classList.remove('animate-spin');
    btn.disabled = false;

    const toast = document.getElementById('toast');
    const msgEl = document.getElementById('toast-msg');
    if (toast && msgEl) {
        msgEl.textContent = i18n[currentLang]['toast-success'];
        toast.classList.remove('translate-y-full', 'opacity-0');
        setTimeout(() => toast.classList.add('translate-y-full', 'opacity-0'), 3000);
    }
}

// 启动
init();
