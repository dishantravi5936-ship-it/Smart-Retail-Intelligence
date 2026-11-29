import assert from 'node:assert/strict';
const tabs = await fetch('http://127.0.0.1:9227/json/list').then(r => r.json());
const socket = new WebSocket(tabs.find(tab => tab.type === 'page').webSocketDebuggerUrl);
await new Promise(resolve => socket.addEventListener('open', resolve, { once: true }));
let id = 0;
const replies = new Map();
socket.addEventListener('message', event => {
  const message = JSON.parse(event.data);
  if (replies.has(message.id)) replies.get(message.id)(message);
});
async function send(method, params = {}) {
  const next = ++id;
  const reply = new Promise(resolve => replies.set(next, resolve));
  socket.send(JSON.stringify({ id: next, method, params }));
  const message = await reply;
  replies.delete(next);
  if (message.error) throw Error(JSON.stringify(message.error));
  return message.result;
}
async function evaluate(expression) {
  const result = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
  if (result.exceptionDetails) throw Error(JSON.stringify(result.exceptionDetails));
  return result.result.value;
}
async function until(expression) {
  for (let n = 0; n < 100; n++) {
    if (await evaluate(expression)) return;
    await new Promise(resolve => setTimeout(resolve, 100));
  }
  throw Error('Timed out: ' + expression + '\n' + await evaluate('document.body.innerText'));
}
const ready = "document.querySelector('#view')?.getAttribute('aria-busy') === 'false'";
const has = text => "document.querySelector('#view').innerText.includes(" + JSON.stringify(text) + ")";
async function check(fragment, contents) {
  await evaluate('location.hash=' + JSON.stringify(fragment));
  await until(ready + ' && ' + has(contents));
}
try {
  await send('Page.enable');
  await send('Page.navigate', { url: 'http://127.0.0.1:8000/dashboard/' });
  await until(ready + ' && ' + has('Monthly gross sales'));
  assert.equal(await evaluate("!!Chart.getChart(document.querySelector('canvas'))"), true);
  await check('customers', 'Customer risk scores');
  await evaluate("document.querySelector('#risk').value='LOW'; document.querySelector('#risk').dispatchEvent(new Event('change',{bubbles:true}))");
  await until(ready + " && document.querySelector('#risk')?.value === 'LOW' && [...document.querySelectorAll('article:last-child tbody .badge')].every(x=>x.innerText==='Low')");
  await evaluate("document.querySelector('[data-page=next]').click()");
  await until(ready + ' && ' + has('Page 2'));
  await check('demand', 'Forecast horizon');
  await evaluate("const f=document.querySelector('form'); f.elements.category.value='telefonia'; f.requestSubmit()");
  await until(ready + " && document.querySelector('[name=category]')?.value==='telefonia'");
  await evaluate("document.querySelector('form').elements.product.value='4294967295'; document.querySelector('form').requestSubmit()");
  await until(ready + ' && ' + has('No observed or forecast units'));
  await check('inventory', 'Inventory position and alerts');
  await check('recommendations', 'Customer retention actions');
  await check('health', 'Demand forecast test metrics');
  await send('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
  await check('inventory', 'Inventory position and alerts');
  assert.equal(await evaluate('document.documentElement.scrollWidth <= innerWidth'), true);
  await send('Network.enable');
  await send('Network.setBlockedURLs', { urls: ['*api/v1/*'] });
  await evaluate("document.querySelector('#refresh').click()");
  await until(ready + " && document.querySelector('#status').classList.contains('error')");
  await send('Network.setBlockedURLs', { urls: [] });
  await evaluate("document.querySelector('#refresh').click()");
  await until(ready + ' && ' + has('Inventory position and alerts'));
  console.log('Browser checks passed for all six sections, charts, filters, pagination, mobile layout, and error recovery.');
} finally {
  socket.close();
}

