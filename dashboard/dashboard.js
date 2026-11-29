const view = document.querySelector('#view');
const status = document.querySelector('#status');
const titles = {
  overview: 'Overview', customers: 'Customer intelligence', demand: 'Demand forecasting',
  inventory: 'Inventory intelligence', recommendations: 'Business recommendations',
  health: 'Data & model health'
};
const integer = new Intl.NumberFormat('en-IN');
const currency = new Intl.NumberFormat('en-BR', { style: 'currency', currency: 'BRL' });
const decimal = new Intl.NumberFormat('en-IN', { maximumFractionDigits: 1 });
const percent = new Intl.NumberFormat('en-IN', { style: 'percent', maximumFractionDigits: 1 });
const month = new Intl.DateTimeFormat('en', { month: 'short', year: 'numeric', timeZone: 'UTC' });
const day = new Intl.DateTimeFormat('en', { dateStyle: 'medium', timeZone: 'UTC' });
const timestamp = new Intl.DateTimeFormat('en', { dateStyle: 'medium', timeStyle: 'short', timeZone: 'UTC' });
const colors = ['#3157cb', '#946000', '#aa3556'];
const graphs = [];
let controller;
let page = 1;
let risk = '';
let category = '';
let product = '';
let section = '';

function escape(value) {
  return String(value ?? '—').replace(/[&<>"']/g, character => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  })[character]);
}
function label(value) {
  return String(value ?? 'Unavailable').replaceAll('_', ' ').toLowerCase().replace(/^./, letter => letter.toUpperCase());
}
const dateLabel = value => value ? day.format(new Date(value)) : 'Unavailable';
const timeLabel = value => value ? timestamp.format(new Date(value + 'Z')) + ' UTC' : 'Unavailable';
const period = row => month.format(new Date(Date.UTC(row.year, row.month - 1, 1)));
const badge = (value, style = '') => '<span class="badge ' + style + '">' + escape(label(value)) + '</span>';
const empty = message => '<p class="empty">' + escape(message) + '</p>';
const panel = (title, body) => '<article class="panel"><h2>' + escape(title) + '</h2>' + body + '</article>';
const cards = entries => '<div class="cards">' + entries.map(([name, value]) =>
  '<div class="card"><span>' + escape(name) + '</span><strong>' + escape(value) + '</strong></div>'
).join('') + '</div>';
function table(headers, rows, message) {
  if (!rows.length) return empty(message);
  return '<div class="table-wrap"><table><thead><tr>' +
    headers.map(header => '<th scope="col">' + escape(header) + '</th>').join('') +
    '</tr></thead><tbody>' + rows.map(row => '<tr>' + row.map(cell =>
      '<td>' + cell + '</td>').join('') + '</tr>').join('') + '</tbody></table></div>';
}
function pager({ page: current, page_size: size, total }) {
  const pages = Math.max(1, Math.ceil(total / size));
  return '<div class="pager"><span>' + integer.format(total) + ' records · Page ' + current + ' of ' + pages +
    '</span><div><button data-page="previous" ' + (current <= 1 ? 'disabled' : '') + '>Previous</button> ' +
    '<button data-page="next" ' + (current >= pages ? 'disabled' : '') + '>Next</button></div></div>';
}
function chartSlot(name, compact = false) {
  return '<div class="chart ' + (compact ? 'compact' : '') + '"><canvas role="img" aria-label="' + escape(name) + '"></canvas></div>';
}
function chart(canvas, type, labels, datasets) {
  graphs.push(new Chart(canvas, {
    type, data: { labels, datasets },
    options: {
      animation: false, responsive: true, maintainAspectRatio: false,
      plugins: { legend: { display: type === 'doughnut' || datasets.length > 1 } },
      ...(type === 'doughnut' ? {} : { scales: { y: { beginAtZero: true } } })
    }
  }));
}
const line = (name, data, color = colors[0]) => ({
  label: name, data, borderColor: color, backgroundColor: color, tension: .2, pointRadius: 2
});
async function api(path, signal, params = {}) {
  const response = await fetch('/api/v1/' + path + '?' + new URLSearchParams(params), { signal });
  if (!response.ok) throw new Error('The warehouse request returned HTTP ' + response.status + '.');
  return response.json();
}
async function optionalApi(path, signal) {
  try {
    return await api(path, signal);
  } catch (error) {
    if (error.message.includes('HTTP 404')) return null;
    throw error;
  }
}
const pageParams = () => ({ page, page_size: 15 });
const retention = [
  ['HIGH', 'Prioritize outreach to customers with high predicted inactivity.'],
  ['MEDIUM', 'Consider low-cost reactivation campaigns.'],
  ['LOW', 'Monitor through the regular retention program.']
];
function retentionTable(riskRows) {
  const counts = new Map(riskRows.map(row => [row.category, row.total]));
  if (!counts.size) return empty('Customer risk scores are unavailable.');
  return table(['Priority', 'Customers', 'Suggested action'], retention.map(([level, action]) =>
    [badge(level, level === 'HIGH' ? 'alert' : ''), integer.format(counts.get(level) ?? 0), escape(action)]
  ));
}
const render = {
  async overview(signal) {
    const { totals, trend } = await api('dashboard/overview', signal);
    return {
      html: cards([
        ['Gross sales · BRL', currency.format(totals.revenue)], ['Delivered orders', integer.format(totals.orders)],
        ['Purchasing customers', integer.format(totals.customers)], ['Products sold', integer.format(totals.products)]
      ]) + panel('Monthly gross sales', trend.length ?
        '<p class="muted">' + dateLabel(totals.first_sale) + ' to ' + dateLabel(totals.last_sale) + '</p>' +
        chartSlot('Monthly gross sales. A data table follows.') +
        '<details><summary>View monthly data</summary>' +
        table(['Month', 'Gross sales'], trend.map(row => [period(row), currency.format(row.revenue)])) + '</details>' :
        empty('No observed sales are available.')),
      draw: () => trend.length && chart(view.querySelector('canvas'), 'line', trend.map(period),
        [line('Gross sales (BRL)', trend.map(row => Number(row.revenue)))])
    };
  },
  async customers(signal) {
    const [readiness, result] = await Promise.all([
      api('dashboard/readiness', signal), api('customers/risk', signal, { ...pageParams(), ...(risk && { risk_category: risk }) })
    ]);
    const riskRows = readiness.risk;
    return {
      html: panel('Predicted customer inactivity', '<p class="muted">Churn scores estimate future inactivity from historical behavior.</p>' +
        (riskRows.length ? chartSlot('Customer churn-risk distribution. Exact counts follow.', true) : '') + retentionTable(riskRows)) +
        panel('Customer risk scores', '<div class="filters"><label>Risk category<select id="risk">' +
          ['', 'HIGH', 'MEDIUM', 'LOW'].map(level => '<option value="' + level + '"' +
            (risk === level ? ' selected' : '') + '>' + (level ? label(level) : 'All categories') + '</option>').join('') +
          '</select></label></div>' +
          table(['Customer', 'Inactivity probability', 'Risk', 'Model version'], result.items.map(row =>
            [integer.format(row.customer_key), percent.format(row.churn_probability), badge(row.risk_category,
              row.risk_category === 'HIGH' ? 'alert' : ''), escape(row.model_version)]), 'No customers match this filter.') + pager(result.pagination)),
      draw: () => riskRows.length && chart(view.querySelector('canvas'), 'doughnut', riskRows.map(row => label(row.category)),
        [{ data: riskRows.map(row => row.total), backgroundColor: riskRows.map(row =>
          ({ HIGH: colors[2], MEDIUM: colors[1], LOW: colors[0] })[row.category]) }])
    };
  },
  async demand(signal) {
    const filters = { ...(category && { category }), ...(product && { product }) };
    const [options, result] = await Promise.all([api('dashboard/demand-options', signal), api('dashboard/demand', signal, filters)]);
    const { history, forecast, horizon } = result;
    const models = [...new Set(forecast.map(row => row.model_version))];
    const forecastMonths = new Map();
    for (const row of forecast) {
      const key = row.forecast_date.slice(0, 7);
      const totals = forecastMonths.get(key) ?? {};
      totals[row.model_version] = (totals[row.model_version] ?? 0) + Number(row.units);
      forecastMonths.set(key, totals);
    }
    const keyFor = row => row.year + '-' + String(row.month).padStart(2, '0');
    const actual = new Map(history.map(row => [keyFor(row), Number(row.units)]));
    const months = [...new Set([...actual.keys(), ...forecastMonths.keys()])].sort();
    return {
      html: panel('Observed sales and forecast units', '<form id="demand-filters" class="filters">' +
        '<label>Category<select name="category"><option value="">All categories</option>' +
        options.map(({ category: option }) => '<option value="' + escape(option) + '"' +
          (category === option ? ' selected' : '') + '>' + escape(label(option)) + '</option>').join('') +
        '</select></label><label>Product key<input name="product" type="number" min="1" max="4294967295" step="1" value="' + escape(product) +
        '" placeholder="All products"></label><button type="submit">Apply filters</button></form>' +
        '<p class="muted">Delivered units are observed sales. Forecasts cover eligible products only and are grouped by the month of each forecast week end. Stock constraints can cause observed sales to understate true demand.</p>' +
        (horizon ? '<p>Forecast horizon · ' + dateLabel(horizon.start) + ' to ' + dateLabel(horizon.end) + '</p>' :
          empty('No forecast records match this selection.')) +
        (months.length ? chartSlot('Observed sales and forecast units by month. A data table follows.') +
          '<details><summary>View monthly data</summary>' + table(['Month', 'Observed units', ...models.map(model => 'Forecast · ' + model)],
            months.map(key => [escape(key), actual.has(key) ? integer.format(actual.get(key)) : '—',
              ...models.map(model => forecastMonths.get(key)?.[model] == null ? '—' : decimal.format(forecastMonths.get(key)[model]))])) +
            '</details>' : empty('No observed or forecast units for these filters.'))),
      draw: () => months.length && chart(view.querySelector('canvas'), 'line', months.map(key =>
        month.format(new Date(key + '-01T00:00:00Z'))), [
        line('Observed delivered units', months.map(key => actual.get(key) ?? null)),
        ...models.map(model => ({ ...line('Forecast · ' + model, months.map(key => forecastMonths.get(key)?.[model] ?? null), colors[2]), borderDash: [6, 4] }))
      ])
    };
  },
  async inventory(signal) {
    const result = await api('inventory/status', signal, pageParams());
    return { html: panel('Inventory position and alerts',
      '<p class="muted">Synthetic inventory. Inventory position uses on-hand stock because reserved and inbound quantities are unavailable. Days of cover uses the historical sales proxy.</p>' +
      table(['Product key', 'On hand', 'Position', 'Days of cover', 'Reorder point', 'Alert', 'Model'],
        result.items.map(row => [integer.format(row.product_key), integer.format(row.opening_stock),
          integer.format(row.inventory_position), row.days_of_cover == null ? 'Unavailable' : decimal.format(row.days_of_cover),
          integer.format(row.reorder_point), badge(row.classification, ({ STOCKOUT_RISK: 'alert', LOW_STOCK: 'alert', OVERSTOCK: 'warn' })[row.classification]),
          escape(row.model_version)]), 'No synthetic inventory results are available.') + pager(result.pagination)) };
  },
  async recommendations(signal) {
    const [result, readiness] = await Promise.all([
      api('recommendations', signal, pageParams()), api('dashboard/readiness', signal)
    ]);
    return { html: panel('Inventory actions',
      '<p class="muted">Simulated orders are ranked by recommended quantity. Planning demand is the historical sales proxy.</p>' +
      table(['Product key', 'Order units', 'Planning units', 'Reorder point', 'Supporting factors'],
        result.items.map(row => [integer.format(row.product_key), integer.format(row.recommended_order_quantity),
          decimal.format(row.forecast_quantity), integer.format(row.reorder_point),
          escape(row.reason.split('|').map(label).join(' · '))]), 'No positive reorder quantities for the current inventory run.') +
      pager(result.pagination)) + panel('Customer retention actions', retentionTable(readiness.risk)) };
  },
  async health(signal) {
    const [overview, readiness, model, demandModel] = await Promise.all([
      api('dashboard/overview', signal), api('dashboard/readiness', signal),
      optionalApi('models/evaluation', signal), optionalApi('dashboard/demand-evaluation', signal)
    ]);

    return { html: cards([
      ['Latest observed sale', dateLabel(overview.totals.last_sale)],
      ['Latest churn prediction', timeLabel(readiness.prediction?.last_prediction)],
      ['Inventory planning date', dateLabel(readiness.inventory.latest_planning_date)]
    ]) + panel('Dataset coverage', '<p>Observed Olist sales · ' + dateLabel(overview.totals.first_sale) + ' to ' +
      dateLabel(overview.totals.last_sale) + '.</p><p class="muted">The warehouse does not record an ingestion timestamp.</p>') +
      panel('Model versions', '<p>Churn · ' + escape(readiness.prediction?.model_version ?? model?.model_version ?? 'Unavailable') +
        ' · Inventory · ' + escape(readiness.inventory.model_version) + '</p>') +
      panel('Churn test metrics', model ? cards([
        ['ROC AUC', model.test_roc_auc], ['Macro F1', model.test_macro_f1],
        ['Balanced accuracy', model.test_balanced_accuracy], ['Active-customer recall', model.active_recall]
      ].map(([name, value]) => [name, value == null ? 'Unavailable' : percent.format(value)])) : empty('No churn test evaluation report is available.')) +
      panel('Demand forecast test metrics', demandModel ? cards([
        ['Model version', demandModel.version], ['Products', integer.format(demandModel.products)],
        ['MAE (units)', decimal.format(demandModel.test.mae)], ['WAPE', percent.format(demandModel.test.wape)]
      ]) : empty('No demand evaluation report is available.')) };
  }
};
async function load() {
  controller?.abort();
  controller = new AbortController();
  const { signal } = controller;
  view.setAttribute('aria-busy', 'true');
  status.textContent = 'Loading warehouse data…';
  status.classList.remove('error');
  try {
    const { html, draw } = await render[section](signal);
    if (signal.aborted) return;
    graphs.splice(0).forEach(graph => graph.destroy());
    view.innerHTML = html;
    draw?.();
    status.textContent = '';
  } catch (error) {
    if (signal.aborted) return;
    graphs.splice(0).forEach(graph => graph.destroy());
    view.innerHTML = empty('Check that the local warehouse is running, then select Refresh data.');
    status.textContent = error.message;
    status.classList.add('error');
  } finally {
    if (!signal.aborted) view.setAttribute('aria-busy', 'false');
  }
}
function navigate() {
  const hash = location.hash.slice(1);
  if (hash === 'content' && section) return;
  section = Object.hasOwn(titles, hash) ? hash : 'overview';
  page = 1;
  document.querySelector('#title').textContent = titles[section];
  for (const link of document.querySelectorAll('nav a')) {
    if (link.hash === '#' + section) link.setAttribute('aria-current', 'page');
    else link.removeAttribute('aria-current');
  }
  graphs.splice(0).forEach(graph => graph.destroy());
  view.replaceChildren();
  load();
}
view.addEventListener('click', event => {
  const direction = event.target.closest('[data-page]')?.dataset.page;
  if (!direction) return;
  page += direction === 'next' ? 1 : -1;
  load();
});
view.addEventListener('change', event => {
  if (event.target.id !== 'risk') return;
  risk = event.target.value;
  page = 1;
  load();
});
view.addEventListener('submit', event => {
  if (event.target.id !== 'demand-filters') return;
  event.preventDefault();
  const values = new FormData(event.target);
  category = values.get('category');
  product = values.get('product');
  load();
});
document.querySelector('#refresh').addEventListener('click', load);
window.addEventListener('hashchange', navigate);
navigate();
