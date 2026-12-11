import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import {
  Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, Legend, Line, LineChart,
  Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts'
import {
  Activity, Bell, Boxes, ChartNoAxesCombined, Download,
  LayoutDashboard, Menu, Search, Settings, SlidersHorizontal,
  Users, Warehouse, X,
} from 'lucide-react'

type Page = 'overview'|'sales'|'customers'|'demand'|'inventory'|'actions'|'simulator'|'warehouse'|'health'

const pages: {id:Page;label:string;icon:any}[] = [
  {id:'overview',label:'Executive Overview',icon:LayoutDashboard},
  {id:'sales',label:'Sales Intelligence',icon:ChartNoAxesCombined},
  {id:'customers',label:'Customer Intelligence',icon:Users},
  {id:'demand',label:'Demand Forecasting',icon:Activity},
  {id:'inventory',label:'Inventory Intelligence',icon:Boxes},
  {id:'actions',label:'Business Actions',icon:Bell},
  {id:'simulator',label:'Inventory Simulator',icon:SlidersHorizontal},
  {id:'warehouse',label:'Warehouse Explorer',icon:Warehouse},
  {id:'health',label:'Model & System Health',icon:Settings},
]

async function api(path:string) {
  const response = await fetch(`/api/v1/${path}`)
  if (!response.ok) throw new Error(`Warehouse request failed (${response.status})`)
  return response.json()
}

function useApi(path:string) {
  return useQuery({queryKey:[path],queryFn:()=>api(path),staleTime:30000})
}

const colors=['#8b5cf6','#22d3ee','#10b981','#f59e0b','#f43f5e','#64748b']
const brl=(value:number)=>new Intl.NumberFormat('pt-BR',{style:'currency',currency:'BRL',maximumFractionDigits:0}).format(value||0)
const integer=(value:number)=>new Intl.NumberFormat('en-IN').format(value||0)

function ChartTooltip({active,payload,label}:any) {
  if (!active || !payload?.length) return null
  return <div className="card" style={{padding:'8px 10px',fontSize:12}}>
    <div style={{color:'#94a3b8',marginBottom:4}}>{label}</div>
    {payload.map((item:any)=><div key={item.name} style={{color:item.color||'#cbd5e1'}}>{item.name}: {typeof item.value==='number'?integer(item.value):item.value}</div>)}
  </div>
}

function PageCard({title,children,className=''}:{title:string;children:any;className?:string}) {
  return <section className={`card ${className}`}><h2>{title}</h2>{children}</section>
}

function EmptyOrError({query}:{query:any}) {
  if (query.isLoading) return <div className="grid kpis">{[1,2,3,4].map(i=><div className="card skeleton" style={{height:108}} key={i}/>)}</div>
  if (query.isError) return <div className="error-box">Warehouse data could not be loaded. <button className="outline-button" style={{marginLeft:8}} onClick={()=>query.refetch()}>Retry</button></div>
  return null
}

function downloadCsv(filename:string, rows:any[], columns:string[]) {
  if (!rows.length) return
  const csv=[columns.join(','),...rows.map(row=>columns.map(column=>`"${String(row[column]??'').replaceAll('"','""')}"`).join(','))].join('\n')
  const link=document.createElement('a')
  link.href=URL.createObjectURL(new Blob([csv],{type:'text/csv'}))
  link.download=filename
  link.click()
  URL.revokeObjectURL(link.href)
}

export default function App() {
  const [page,setPage]=useState<Page>('overview')
  const [sidebar,setSidebar]=useState(false)
  const [query,setQuery]=useState('')
  const [drawer,setDrawer]=useState<any>(null)
  const overview=useApi('dashboard/overview')
  const readiness=useApi('dashboard/readiness')
  const kpis=useApi('dashboard/kpis')
  const risk=useApi('customers/risk?page_size=500')
  const demand=useApi('dashboard/demand')
  const demandEval=useApi('dashboard/demand-evaluation')
  const inventory=useApi('inventory/status?page_size=500')
  const actions=useApi('recommendations?page_size=500')
  const sales=useApi('dashboard/sales-analytics')
  const warehouse=useApi('dashboard/warehouse')
  const model=useApi('models/evaluation')
  const systemHealth=useApi('health')

  const go=(next:Page)=>{setPage(next);setSidebar(false);setQuery('')}
  const pageTitle=pages.find(item=>item.id===page)?.label||'Overview'

  const navFiltered=pages.filter(item=>item.label.toLowerCase().includes(query.toLowerCase()))

  return <div className="app-shell">
    {sidebar&&<button aria-label="Close navigation" onClick={()=>setSidebar(false)} style={{position:'fixed',inset:0,zIndex:15,background:'rgba(2,6,23,.5)',border:0}}/>}
    <aside className={`sidebar ${sidebar?'open':''}`}>
      <div className="brand"><span className="brand-mark"><Warehouse size={18}/></span><span>Midnight Intelligence</span></div>
      <nav className="nav" aria-label="Application">
        {navFiltered.map(item=>{
          const Icon=item.icon
          return <button key={item.id} className={page===item.id?'active':''} onClick={()=>go(item.id)}><Icon size={16}/>{item.label}</button>
        })}
      </nav>
      <div className="sidebar-foot">Olist retail warehouse<br/>Historical academic dataset</div>
    </aside>
    <main className="main">
      <header className="topbar">
        <div style={{display:'flex',alignItems:'center',gap:10}}>
          <button className="icon-button mobile-menu" onClick={()=>setSidebar(true)} aria-label="Open navigation"><Menu size={17}/></button>
          <div><div className="breadcrumb">Smart Retail / {pageTitle}</div><h1>{pageTitle}</h1></div>
        </div>
        <div className="top-actions">
          <div className="search-wrap"><Search size={16}/><input className="search" value={query} onChange={event=>setQuery(event.target.value)} placeholder="Search pages..." aria-label="Search pages"/></div>
          <button className="icon-button" title="Refresh all data" onClick={()=>{overview.refetch();readiness.refetch();kpis.refetch();risk.refetch();demand.refetch();demandEval.refetch();inventory.refetch();actions.refetch();sales.refetch();warehouse.refetch();model.refetch();systemHealth.refetch()}}><Activity size={16}/></button>
        </div>
      </header>

      {page==='overview'&&<Overview overview={overview} kpis={kpis} risk={risk} inventory={inventory} actions={actions}/>}
      {page==='sales'&&<Sales sales={sales} />}
      {page==='customers'&&<Customers risk={risk} drawer={drawer} setDrawer={setDrawer}/>}
      {page==='demand'&&<Demand demand={demand} evaluation={demandEval}/>}
      {page==='inventory'&&<Inventory inventory={inventory} setDrawer={setDrawer} drawer={drawer}/>}
      {page==='actions'&&<Actions actions={actions}/>}
      {page==='simulator'&&<Simulator/>}
      {page==='warehouse'&&<WarehousePage warehouse={warehouse}/>}
      {page==='health'&&<Health model={model} demand={demandEval} readiness={readiness} warehouse={warehouse} systemHealth={systemHealth}/>}
    </main>
  </div>
}

function Overview({overview,kpis,risk,inventory,actions}:any) {
  const riskItems=risk.data?.items||[]
  const inventoryItems=inventory.data?.items||[]
  const actionItems=actions.data?.items||[]
  const trend=(overview.data?.totals?overview.data.trend:[])||[]
  const cards=overview.data?.totals
  const riskCounts=riskItems.reduce((a:any,r:any)=>({...a,[r.risk_category]:((a[r.risk_category]||0)+1)}),{})
  const inventoryCounts=inventoryItems.reduce((a:any,r:any)=>({...a,[r.classification]:((a[r.classification]||0)+1)}),{})
  const q=[overview,kpis,risk,inventory,actions].find((item:any)=>item.isLoading||item.isError)
  if(q) return <EmptyOrError query={q}/>
  return <>
    <div className="grid kpis">
      <Kpi label="Historical revenue" value={brl(cards?.revenue||0)} detail={`${overview.data?.totals?.first_sale||''} – ${overview.data?.totals?.last_sale||''}`}/>
      <Kpi label="Delivered orders" value={integer(cards?.orders||0)} detail="Observed Olist orders"/>
      <Kpi label="Purchasing customers" value={integer(cards?.customers||0)} detail="Distinct warehouse customers"/>
      <Kpi label="Products sold" value={integer(cards?.products||0)} detail="Distinct observed products"/>
      <Kpi label="Inventory recommendations" value={integer(kpis.data?.inventory_recommendations||0)} detail="Synthetic/derived records"/>
    </div>
    <div className="grid two" style={{marginTop:14}}>
      <PageCard title="Revenue overview">
        <div className="chart-wrap"><ResponsiveContainer><AreaChart data={trend}><defs><linearGradient id="revenue" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#8b5cf6" stopOpacity={.7}/><stop offset="95%" stopColor="#8b5cf6" stopOpacity={0}/></linearGradient></defs><CartesianGrid stroke="#252c40" strokeDasharray="3 3"/><XAxis dataKey="month" tickFormatter={v=>v?.toString()}/><YAxis tickFormatter={v=>`R$${Math.round(v/1000)}k`}/><Tooltip content={<ChartTooltip/>}/><Area type="monotone" dataKey="revenue" name="Revenue" stroke="#8b5cf6" fill="url(#revenue)" /></AreaChart></ResponsiveContainer></div>
      </PageCard>
      <PageCard title="Customer risk">
        <div className="chart-wrap small"><ResponsiveContainer><PieChart><Pie data={Object.entries(riskCounts).map(([name,value])=>({name,value}))} dataKey="value" nameKey="name" innerRadius={48} outerRadius={78} paddingAngle={3}>{Object.keys(riskCounts).map((_,i)=><Cell key={i} fill={['#10b981','#f59e0b','#f43f5e'][i]||colors[i]}/>)}</Pie><Tooltip/><Legend/></PieChart></ResponsiveContainer></div>
      </PageCard>
    </div>
    <div className="grid three" style={{marginTop:14}}>
      <PageCard title="Inventory health"><Table rows={Object.entries(inventoryCounts).slice(0,6).map(([name,count])=>[name,integer(Number(count))])} headers={['Classification','Products']}/></PageCard>
      <PageCard title="Priority actions"><Table rows={actionItems.slice(0,7).map((row:any)=>[row.product_key,row.recommended_order_quantity])} headers={['Product','Order units']}/></PageCard>
      <PageCard title="Warehouse readiness"><div className="status-row"><span className="status-pill live">Database connected</span><span className="status-pill">Observed historical data</span><span className="status-pill">Synthetic inventory</span></div><p style={{color:'#94a3b8',marginTop:14,fontSize:12}}>Data is historical. No live operational feed or real-time purchase activity is implied.</p></PageCard>
    </div>
  </>
}

function Kpi({label,value,detail}:{label:string,value:string,detail:string}) {
  return <div className="card kpi"><div className="kpi-label">{label}</div><div className="kpi-value">{value}</div><div className="kpi-detail">{detail}</div></div>
}

function Table({headers,rows}:{headers:string[];rows:(string|number)[][]}) {
  if(!rows.length)return <div className="empty">No records</div>
  return <div className="table-wrap"><table><thead><tr>{headers.map(h=><th key={h}>{h}</th>)}</tr></thead><tbody>{rows.map((row,i)=><tr key={i}>{row.map((cell,j)=><td key={j}>{cell}</td>)}</tr>)}</tbody></table></div>
}

function Sales({sales}:any) {
  const [view,setView]=useState<'categories'|'sellers'|'payments'>('categories')
  const q=sales
  if(q.isLoading||q.isError)return <EmptyOrError query={q}/>
  const data=sales.data||{}
  const rows=view==='payments'?data.payments||[]:view==='sellers'?data.sellers||[]:data.categories||[]
  const title=view==='payments'?'Payment method totals':view==='sellers'?'Seller performance':'Category performance'
  const labels=view==='payments'?['Payment method','Payment records','Amount (BRL)']:view==='sellers'?['Seller','City','Revenue (BRL)','Sales lines']:['Category','Revenue (BRL)','Sales lines']
  const values=rows.map((r:any)=>view==='payments'?[r.payment_type,integer(r.payment_rows),brl(r.amount)]:view==='sellers'?[r.seller_id,r.seller_city,brl(r.revenue),integer(r.sales_lines)]:[r.category,brl(r.revenue),integer(r.sales_lines)])
  return <>
    <div className="toolbar"><div className="tabs"><button className={view==='categories'?'active':''} onClick={()=>setView('categories')}>Category</button><button className={view==='sellers'?'active':''} onClick={()=>setView('sellers')}>Seller</button><button className={view==='payments'?'active':''} onClick={()=>setView('payments')}>Payment</button></div><button className="outline-button" onClick={()=>downloadCsv(view==='payments'?'sales-payments.csv':view==='sellers'?'sales-sellers.csv':'sales-categories.csv',view==='payments'?data.payments||[]:view==='sellers'?data.sellers||[]:data.categories||[],view==='payments'?['payment_type','payment_rows','amount']:view==='sellers'?['seller_id','seller_city','seller_state','revenue','sales_lines']:['category','revenue','sales_lines'])}><Download size={15}/>Export CSV</button></div>
    <div className="grid two">
      <PageCard title={title}><div className="chart-wrap"><ResponsiveContainer>{view==='payments'?<PieChart><Pie data={rows} dataKey="amount" nameKey="payment_type" innerRadius={48} outerRadius={82}>{rows.map((_:any,i:number)=><Cell key={i} fill={colors[i%colors.length]}/>)}</Pie><Tooltip/><Legend/></PieChart>:<BarChart data={rows}><CartesianGrid stroke="#252c40" strokeDasharray="3 3"/><XAxis dataKey={view==='sellers'?'seller_id':'category'} hide/><YAxis/><Tooltip content={<ChartTooltip/>}/><Bar dataKey="revenue" name="Revenue (BRL)" fill="#8b5cf6" radius={[5,5,0,0]}/></BarChart>}</ResponsiveContainer></div></PageCard>
      <PageCard title={`${title} · records`}><Table headers={labels} rows={values}/></PageCard>
    </div>
  </>
}

function Customers({risk,drawer,setDrawer}:any) {
  const [filter,setFilter]=useState('')
  if(risk.isLoading||risk.isError)return <EmptyOrError query={risk}/>
  const items=(risk.data?.items||[]).filter((r:any)=>!filter||r.risk_category===filter)
  return <>
    <div className="toolbar"><div className="filters"><select value={filter} onChange={e=>setFilter(e.target.value)}><option value="">All risk levels</option><option>HIGH</option><option>MEDIUM</option><option>LOW</option></select></div><button className="outline-button" onClick={()=>downloadCsv('customer-risk.csv',items,['customer_key','churn_probability','risk_category','model_version'])}><Download size={15}/>Export CSV</button></div>
    <PageCard title="Churn score records"><div className="table-wrap"><table><thead><tr><th>Customer</th><th>Inactivity probability</th><th>Risk</th><th>Model</th><th></th></tr></thead><tbody>{items.slice(0,100).map((row:any)=><tr key={row.customer_key}><td>{row.customer_key}</td><td>{(row.churn_probability*100).toFixed(1)}%</td><td><span className={`badge ${row.risk_category.toLowerCase()}`}>{row.risk_category}</span></td><td>{row.model_version}</td><td><button className="outline-button" onClick={()=>setDrawer(row)}>Details</button></td></tr>)}</tbody></table></div></PageCard>
    {drawer&&<div className="drawer-backdrop" onClick={()=>setDrawer(null)}><aside className="drawer" onClick={e=>e.stopPropagation()}><button className="icon-button" onClick={()=>setDrawer(null)}><X size={16}/></button><h2>Customer {drawer.customer_key}</h2><p>Inactivity probability: <strong>{(drawer.churn_probability*100).toFixed(1)}%</strong></p><p><span className={`badge ${drawer.risk_category?.toLowerCase()}`}>{drawer.risk_category}</span></p><p style={{color:'#94a3b8'}}>This score is a historical inactivity proxy, not verified cancellation intent.</p></aside></div>}
  </>
}

function Demand({demand,evaluation}:any) {
  if(demand.isLoading||demand.isError||evaluation.isLoading||evaluation.isError)return <EmptyOrError query={demand.isLoading||demand.isError?demand:evaluation}/>
  const history=demand.data?.history||[]
  const forecast=demand.data?.forecast||[]
  const actual=new Map(history.map((r:any)=>[`${r.year}-${String(r.month).padStart(2,'0')}`,Number(r.units)]))
  const future=new Map(forecast.map((r:any)=>[String(r.forecast_date).slice(0,7),Number(r.units)]))
  const keys=[...new Set([...actual.keys(),...future.keys()])].sort()
  const metric=evaluation.data||{}
  const chart=keys.map(key=>({month:key,actual:actual.get(key)??null,forecast:future.get(key)??null}))
  return <>
    <div className="grid kpis">
      <Kpi label="Forecast model" value={metric.model||metric.version||'Unavailable'} detail="Validated on historical cutoff"/>
      <Kpi label="Eligible products" value={integer(metric.products||0)} detail="Forecast coverage"/>
      <Kpi label="Test MAE" value={typeof metric.test?.mae==='number'?metric.test.mae.toFixed(4):'—'} detail="Units per product-week"/>
      <Kpi label="Test RMSE" value={typeof metric.test?.rmse==='number'?metric.test.rmse.toFixed(4):'—'} detail="Units"/>
      <Kpi label="Test WAPE" value={typeof metric.test?.wape==='number'?`${(metric.test.wape*100).toFixed(2)}%`:'—'} detail="Can exceed 100%"/>
    </div>
    <div style={{marginTop:14}}><PageCard title="Observed sales versus demand forecast"><div className="chart-wrap"><ResponsiveContainer><LineChart data={chart}><CartesianGrid stroke="#252c40" strokeDasharray="3 3"/><XAxis dataKey="month"/><YAxis/><Tooltip content={<ChartTooltip/>}/><Legend/><Line type="monotone" dataKey="actual" name="Observed units" stroke="#22d3ee" strokeWidth={2}/><Line type="monotone" dataKey="forecast" name="Forecast units" stroke="#8b5cf6" strokeDasharray="6 4" strokeWidth={2}/></LineChart></ResponsiveContainer></div></PageCard></div>
  </>
}

function Inventory({inventory,setDrawer,drawer}:any) {
  const [classification,setClassification]=useState('')
  if(inventory.isLoading||inventory.isError)return <EmptyOrError query={inventory}/>
  const items=(inventory.data?.items||[]).filter((r:any)=>!classification||r.classification===classification)
  return <>
    <div className="toolbar"><div className="filters"><select value={classification} onChange={e=>setClassification(e.target.value)}><option value="">All classifications</option><option>HEALTHY</option><option>LOW_STOCK</option><option>STOCKOUT_RISK</option><option>OVERSTOCK</option><option>SLOW_MOVING</option></select></div><button className="outline-button" onClick={()=>downloadCsv('inventory.csv',items,['product_key','on_hand','inventory_position','reorder_point','lead_time_days','classification','model_version'])}><Download size={15}/>Export CSV</button></div>
    <PageCard title="Synthetic inventory position"><div className="table-wrap"><table><thead><tr><th>Product</th><th>On hand</th><th>Position</th><th>Days cover</th><th>Reorder point</th><th>Classification</th><th></th></tr></thead><tbody>{items.slice(0,150).map((row:any)=><tr key={row.product_key}><td>{row.product_key}</td><td>{row.opening_stock}</td><td>{row.inventory_position}</td><td>{row.days_of_cover??'—'}</td><td>{row.reorder_point}</td><td><span className={`badge ${row.classification.toLowerCase()}`}>{row.classification.replaceAll('_',' ')}</span></td><td><button className="outline-button" onClick={()=>setDrawer(row)}>Details</button></td></tr>)}</tbody></table></div></PageCard>
    {drawer&&<div className="drawer-backdrop" onClick={()=>setDrawer(null)}><aside className="drawer" onClick={e=>e.stopPropagation()}><button className="icon-button" onClick={()=>setDrawer(null)}><X size={16}/></button><h2>Product {drawer.product_key}</h2><p>Source: <strong>{drawer.source_product_id}</strong></p><p>Safety stock: {drawer.safety_stock}</p><p>Lead time: {drawer.lead_time_days} days</p><p style={{color:'#94a3b8'}}>Synthetic inventory position. The historical sales proxy is not live stock.</p></aside></div>}
  </>
}

function Actions({actions}:any) {
  if(actions.isLoading||actions.isError)return <EmptyOrError query={actions}/>
  const items=actions.data?.items||[]
  return <>
    <div className="toolbar"><p style={{color:'#94a3b8',fontSize:12}}>Recommendations are decision support only. No order or customer action is executed automatically.</p><button className="outline-button" onClick={()=>downloadCsv('business-recommendations.csv',items,['product_key','recommended_order_quantity','forecast_quantity','reorder_point','reason'])}><Download size={15}/>Export CSV</button></div>
    <PageCard title="Inventory action center"><Table headers={['Product','Order units','Planning units','Reorder point','Reason']} rows={items.map((r:any)=>[r.product_key,r.recommended_order_quantity,r.forecast_quantity,r.reorder_point,String(r.reason).replaceAll('|',' · ')])}/></PageCard>
  </>
}

function Simulator() {
  const [values,setValues]=useState({on_hand:120,incoming:20,reserved:10,expected_demand:8,lead_time:14,safety_stock:12})
  const [result,setResult]=useState<any>(null)
  const [error,setError]=useState('')
  const [loading,setLoading]=useState(false)
  const calculate=async()=>{
    setLoading(true);setError('')
    try{
      const response=await fetch('/api/v1/dashboard/inventory/simulate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(values)})
      if(!response.ok)throw new Error(`Simulation failed (${response.status})`)
      setResult(await response.json())
    }catch(e:any){setError(e.message)}
    finally{setLoading(false)}
  }
  const update=(key:string,value:string)=>setValues(v=>({...v,[key]:Number(value)}))
  return <div className="grid two">
    <PageCard title="What-if inputs"><div className="sim-grid">
      {[
        ['on_hand','Current stock'],['incoming','Incoming stock'],['reserved','Reserved stock'],
        ['expected_demand','Expected weekly demand'],['lead_time','Supplier lead time (days)'],['safety_stock','Safety stock'],
      ].map(([key,label])=><label key={key}>{label}<input type="number" min="0" value={(values as any)[key]} onChange={e=>update(key,e.target.value)}/></label>)}
    </div><div style={{marginTop:14,display:'flex',gap:8}}><button className="primary-button" onClick={calculate} disabled={loading}>{loading?'Calculating...':'Run simulation'}</button><button className="outline-button" onClick={()=>{setValues({on_hand:120,incoming:20,reserved:10,expected_demand:8,lead_time:14,safety_stock:12});setResult(null)}}>Reset</button></div></PageCard>
    <PageCard title="Simulation result">{error&&<div className="error-box">{error}</div>}<div className="tabs" style={{marginBottom:12}}>{[['Low stock',80,0,10,12,14,15],['Healthy',120,20,10,8,14,12],['Stockout',0,0,0,8,14,12],['Overstock',500,0,0,2,14,5],['Zero demand',50,0,0,0,14,0]].map(s=><button key={String(s[0])} onClick={()=>setValues({on_hand:s[1] as number,incoming:s[2] as number,reserved:s[3] as number,expected_demand:s[4] as number,lead_time:s[5] as number,safety_stock:s[6] as number})}>{String(s[0])}</button>)}</div>{result?<div className="sim-result"><div>Inventory position<strong>{result.inventory_position}</strong></div><div>Reorder point<strong>{result.reorder_point}</strong></div><div>Coverage<strong>{result.stock_coverage_weeks==null?'No demand':`${result.stock_coverage_weeks} weeks`}</strong></div><div>Suggested order<strong>{result.suggested_order_quantity}</strong></div><div style={{gridColumn:'1/-1'}}>Classification<strong>{result.classification}</strong></div></div>:<div className="empty">Run a simulation to calculate an isolated scenario.</div>}</PageCard>
  </div>
}

function WarehousePage({warehouse}:any) {
  const [dimension,setDimension]=useState('month')
  const [measure,setMeasure]=useState('revenue')
  const olapQuery=useQuery({queryKey:['olap',dimension,measure],queryFn:()=>api(`dashboard/olap?dimension=${dimension}&measure=${measure}`)})
  if(warehouse.isLoading||warehouse.isError)return <EmptyOrError query={warehouse}/>
  const data=warehouse.data||{}
  const tables=data.tables||[]
  const olapRows=olapQuery.data||[]
  return <>
    <div className="grid kpis">
      <Kpi label="Warehouse tables" value={integer(tables.length)} detail="Actual information_schema tables"/>
      <Kpi label="Staging tables" value={integer((data.staging||[]).length)} detail="PHASE 13 tables"/>
      <Kpi label="ETL runs" value={integer((data.etl_runs||[]).length)} detail="Recorded executions"/>
      <Kpi label="DQ checks" value={integer((data.quality||[]).length)} detail="Latest run results"/>
      <Kpi label="Data source" value="OLIST" detail="UCI remains separate"/>
    </div>
    <div style={{marginTop:14}}><PageCard title="OLAP Studio"><div className="toolbar"><div className="filters"><select value={dimension} onChange={e=>setDimension(e.target.value)}><option value="month">Month</option><option value="category">Product category</option><option value="customer_state">Customer state</option><option value="seller">Seller</option></select><select value={measure} onChange={e=>setMeasure(e.target.value)}><option value="revenue">Revenue</option><option value="quantity">Quantity</option><option value="orders">Distinct orders</option></select></div></div>{olapQuery.isError?<div className="error-box">OLAP query failed.</div>:<div className="chart-wrap"><ResponsiveContainer><BarChart data={olapRows}><CartesianGrid stroke="#252c40" strokeDasharray="3 3"/><XAxis dataKey="label" tickFormatter={v=>String(v).slice(0,14)} /><YAxis/><Tooltip content={<ChartTooltip/>}/><Bar dataKey="value" name={measure} fill="#22d3ee" radius={[5,5,0,0]}/></BarChart></ResponsiveContainer></div>}</PageCard></div>
    <div className="grid two" style={{marginTop:14}}>
      <PageCard title="Warehouse tables"><Table headers={['Table','Rows','Kind']} rows={tables.slice(0,30).map((r:any)=>[r.table_name,integer(r.rows),r.table_name.startsWith('stg_')?'Staging':r.table_name.startsWith('fact_')?'Fact':r.table_name.startsWith('dim_')?'Dimension':r.table_name.startsWith('prediction_')?'Prediction':'Metadata'])}/></PageCard>
      <PageCard title="ETL execution history"><Table headers={['Status','Pipeline','Loaded','Rejected']} rows={(data.etl_runs||[]).map((r:any)=>[r.execution_status,r.pipeline,r.loaded_rows,r.rejected_rows])}/></PageCard>
    </div>
    <div style={{marginTop:14}}><PageCard title="Star schema"><div style={{display:'flex',justifyContent:'space-around',alignItems:'center',minHeight:180,flexWrap:'wrap',gap:12}}><div className="badge">Dimensions</div><div style={{textAlign:'center'}}><div style={{width:96,height:96,borderRadius:'50%',display:'grid',placeItems:'center',background:'#25184a',border:'1px solid #8b5cf6'}}>fact_sales</div><div style={{color:'#94a3b8',fontSize:12,marginTop:8}}>110,197 observed lines</div></div><div className="badge">Predictions</div><div className="badge">Staging</div></div></PageCard></div>
  </>
}

function Health({model,demand,readiness,warehouse,systemHealth}:any) {
  if(model.isLoading||demand.isLoading||readiness.isLoading||warehouse.isLoading||systemHealth.isLoading)return <EmptyOrError query={model.isLoading?model:demand.isLoading?demand:readiness.isLoading?readiness:warehouse.isLoading?warehouse:systemHealth}/>
  const m=model.data||{}
  const dm=demand.data||{}
  return <>
    <div className="grid kpis">
      <Kpi label="API health" value={systemHealth.isError?'Unavailable':'Connected'} detail="FastAPI and warehouse probe"/>
      <Kpi label="Churn ROC-AUC" value={typeof m.test_roc_auc==='number'?m.test_roc_auc.toFixed(4):'Unavailable'} detail="Weak discriminative performance"/>
      <Kpi label="Active recall" value={typeof m.active_recall==='number'?`${(m.active_recall*100).toFixed(2)}%`:'Unavailable'} detail="Minority class recall"/>
      <Kpi label="Demand MAE" value={typeof dm.test?.mae==='number'?dm.test.mae.toFixed(4):'Unavailable'} detail="Units"/>
      <Kpi label="Demand WAPE" value={typeof dm.test?.wape==='number'?`${(dm.test.wape*100).toFixed(2)}%`:'Unavailable'} detail="Sparse demand limitation"/>
    </div>
    <div className="grid two" style={{marginTop:14}}>
      <PageCard title="Model observability"><Table headers={['Model','Version','Metric']} rows={[['Churn',m.model_version||'Unavailable',`ROC-AUC ${m.test_roc_auc??'—'}`],['Demand',dm.version||'Unavailable',`MAE ${dm.test?.mae??'—'} · WAPE ${dm.test?.wape??'—'}`],['Inventory','inventory-v1','Historical sales proxy']]}/></PageCard>
      <PageCard title="Known limitations"><Table headers={['Area','Verified limitation']} rows={[['Churn','Historical inactivity proxy; weak active-customer recall'],['Demand','Sparse product weeks; 120%+ WAPE'],['Inventory','Synthetic stock and unavailable on-order/reserved quantities'],['Warehouse','Primary port 33316 remains separate from isolated Phase 13 port 33317']]}/></PageCard>
    </div>
  </>
}
