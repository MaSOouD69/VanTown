const el = id => document.getElementById(id)
const {stops, snapshot, roads} = JSON.parse(el('pack').textContent)
const states = {new:'Not checked', pending:'Needs review', revisit:'Revisit',
  corroborated:'Corroborated', aside:'Set aside', unavailable:'Storage unavailable'}
const reasons = {
  witnessed:'Corroborated · I checked all four on site',
  independent:'Corroborated · Independently confirmed all four',
  unclear:'Revisit · Insufficient evidence',
  conflict:'Revisit · Reports disagree',
  different:'Set aside · Location mismatch',
}
const sources = {onsite:'On site', driver:'Driver report'}
const answers = {yes:'Yes', no:'No', unknown:'Unknown'}
const questions = ['Does the building match this address?', 'Was a delivery entrance located?',
  'Does this lane serve the building?', 'Does the posted sign match the meter label?']
const brief = ['Address matches', 'Entrance located', 'Lane serves building', 'Sign matches label']
const displayTime = new Intl.DateTimeFormat('en-CA', {
  timeZone:'America/Vancouver', dateStyle:'medium', timeStyle:'short',
})
const nameOf = s => s.toLowerCase().replace(/\b[a-z]/g, x => x.toUpperCase())
function node(tag, text='', cls=''){
  const n = document.createElement(tag)
  n.className = cls
  n.textContent = text
  return n
}
const map = L.map('map',{attributionControl:false,zoomControl:false,minZoom:14,maxZoom:21,zoomSnap:.25})
L.control.zoom({position:'bottomright'}).addTo(map)
L.geoJSON(roads.map(r=>r.geometry),{weight:6,color:'#ccd6d5',interactive:false}).addTo(map)
const marks = L.layerGroup().addTo(map)
const names = L.layerGroup().addTo(map)
const latlng = pair => [pair[1],pair[0]]
function icon(html,size,cls='symbol'){
  return L.divIcon({html, className:cls, iconSize:[size,size]})
}
function streetNames(){
  names.clearLayers()
  const pixel = pair => map.latLngToContainerPoint(latlng(pair))
  const taken = [pixel(stop.point),pixel(stop.post.point)]
  const size = map.getSize(), used = new Set()
  for(const r of roads){
    const g = r.geometry
    for(const path of (g.type==='LineString'?[g.coordinates]:g.coordinates)){
      const a = pixel(path[0]), b = pixel(path.at(-1)), p = a.add(b).divideBy(2)
      if(used.has(r.name) || a.distanceTo(b)<45 || p.x<35 || p.y<28 ||
        p.x>size.x-35 || p.y>size.y-28 || taken.some(q=>q.distanceTo(p)<53))continue
      const span = node('span',nameOf(r.name))
      const angle = Math.atan2(b.y-a.y,b.x-a.x)*180/Math.PI
      span.style.transform = 'translate(-50%,-50%) rotate('+(angle+270)%180+'deg) rotate(-90deg) translateY(-12px)'
      L.marker(map.containerPointToLatLng(p),{
        icon:icon(span,0,'road'),interactive:false,keyboard:false,zIndexOffset:-1000,
      }).addTo(names)
      used.add(r.name)
      taken.push(p)
    }
  }
}
map.on('moveend', streetNames)
function fit(){
  map.fitBounds([stop.point, stop.post.point, ...stop.lane.line].map(latlng),
    {paddingTopLeft:[26,36],paddingBottomRight:[36,35],maxZoom:19,animate:false})
}
function draw(){
  marks.clearLayers()
  L.polyline(stop.lane.line.map(latlng),{color:'#246ad1',weight:5}).addTo(marks)
  const labels = el('labels')
  labels.replaceChildren()
  function legend(symbol,title,note){
    const row = node('div','','legend'), wrap = node('div','','icon'), text = node('div')
    wrap.append(symbol)
    text.append(node('b',title), node('p',note))
    row.append(wrap,text)
    labels.append(row)
  }
  const dot = node('span',stop.rank,'dot'), square = node('span','M','meter')
  L.marker(latlng(stop.point),{icon:icon(dot.cloneNode(true),30),title:nameOf(stop.name)}).addTo(marks)
  L.marker(latlng(stop.post.point),{icon:icon(square.cloneNode(true),23),title:stop.post.name}).addTo(marks)
  legend(dot,'City address point','Find the actual delivery entrance on site.')
  legend(node('span','','stripe'),nameOf(stop.lane.name)+' · Lane',stop.lane.metres+' m from the address')
  legend(square,stop.post.name+' · '+stop.post.label,stop.post.metres+' m away · Meter '+stop.post.meters)
  fit()
}
el('fit').onclick = fit
el('help').onclick = () => el('guide').showModal()
el('close').onclick = () => el('guide').close()
el('print').onclick = () => window.print()

// The printable sheet uses only the original map, never answers or review history.
for(let i=0;i<stops.length;i+=10){
  const page = node('section'), table = node('table'), head = table.createTHead().insertRow()
  page.append(node('h2','LoadMap · Downtown driver checks · '+(i+1)+'–'+Math.min(i+10,stops.length)),
    node('p','Vancouver date __________  Use only while safely parked. Access remains unknown.'),
    node('p','Time and source (O = on site, D = driver report). Mark Y, N or ? for each question. Does the address match? Did you find the delivery door? Does this lane serve the building? Does the posted sign match the listed label?'))
  for(const t of ['Address · lane · meter post','Time / source','Address','Door','Lane','Sign']) head.append(node('th',t))
  const body = table.createTBody()
  for(const s of stops.slice(i,i+10)){
    const row = body.insertRow(), label = row.insertCell()
    label.append(node('b',s.rank+' · '+nameOf(s.name)),node('small',nameOf(s.lane.name)+' · '+s.lane.metres+' m'),
      node('small',s.post.name+' · '+s.post.label+' · '+s.post.metres+' m'))
    for(let j=0;j<5;j++)row.insertCell()
  }
  page.append(table, node('p','Keep completed sheets private. Omit personal details and entry codes. Review each finding separately.'),
    node('p','LM-017 · '+snapshot.slice(0,10)+' · Contains information licensed under the Open Government Licence – Vancouver.'))
  el('paper').append(page)
}

let stop = stops[0], logs = new Map(), stale = false, busy = false
const state = s => logs.get(s.id)?.state() ?? 'unavailable'
function load(){
  logs = new Map()
  for(const s of stops){
    try { logs.set(s.id,driverLog(window.localStorage,snapshot,s)) }
    catch { /* Keep unreadable data intact and disable writes to this stop. */ }
  }
}
function warning(text){
  el('failure').textContent = text
  el('failure').hidden = !text
  el('save').disabled = !!text || busy
  if(el('decide'))el('decide').disabled = !!text || busy
}
function refreshList(){
  const visited = stops.filter(s=>!['new','unavailable'].includes(state(s))).length
  el('bar').max = stops.length
  el('bar').value = visited
  el('count').textContent = logs.size===stops.length ? visited+' of '+stops.length+' reported' : 'Some history unavailable'
  const mobile = el('mobile'), list = el('list'), value = el('filter').value
  const term = el('find').value.trim().toLowerCase()
  mobile.replaceChildren()
  list.replaceChildren()
  for(const s of stops){
    const title = nameOf(s.name), label = states[state(s)]
    mobile.append(new Option(s.rank+' · '+title+' · '+label,s.id,false,s===stop))
    if(value && state(s)!==value)continue
    if(![title,s.lane.name,s.post.meters,s.post.name].some(t=>t.toLowerCase().includes(term)))continue
    const button = node('button'), caption = node('span',title), tag = node('small',label)
    button.setAttribute('aria-current',String(stop===s))
    tag.dataset.state = state(s)
    caption.append(tag)
    button.append(node('span',s.rank,'rank'),caption)
    button.onclick = () => choose(s)
    list.append(button)
  }
  if(!list.childElementCount)list.append(node('p','No matching stops. Try another search or filter.'))
  el('badge').textContent = states[state(stop)]
}
el('filter').append(new Option('All stops',''))
for(const [k,title] of Object.entries(states))el('filter').append(new Option(title,k))
el('filter').onchange = el('find').oninput = refreshList
el('mobile').onchange = () => choose(stops.find(s=>s.id===el('mobile').value))
el('next').onclick = () => choose(stops[stop.rank % stops.length])
function group(name,question,choices){
  const box = node('fieldset'), options = node('div','','choices')
  for(const [value,title] of Object.entries(choices)){
    const label = node('label',title), input = node('input')
    Object.assign(input,{type:'radio',name,value,required:true})
    label.append(input)
    options.append(label)
  }
  box.append(node('legend',question),options)
  el('fields').append(box)
}
group('source','Who checked this location?',sources)
questions.forEach((q,i)=>group('q'+i,q,answers))

function review(){
  const panel = el('timeline')
  panel.replaceChildren()
  const log = logs.get(stop.id)
  if(!log)return
  if(!log.entries.length){
    panel.append(node('p','No reports yet. Record a check before owner review.'))
    return
  }
  const last = log.entries.at(-1)
  for(const e of [...log.entries].reverse()){
    const box = node('section'), time = node('time','Logged '+displayTime.format(new Date(e.utc))+' · Vancouver')
    time.dateTime = e.utc
    box.append(node('h3',e.type==='check'?sources[e.source]:'Owner review'),time)
    if(e.type==='check'){
      e.answers.forEach((a,i)=>{
        const row = node('div',brief[i],'pair')
        row.append(node('b',answers[a]))
        box.append(row)
      })
    }else box.append(node('p',reasons[e.reason]))
    panel.append(box)
  }
  if(last.type!=='check')return
  const form = node('form'), select = node('select'), submit = node('button','Save owner review','primary')
  submit.id = 'decide'
  select.required = true
  select.setAttribute('aria-label','Review decision')
  select.append(new Option('Choose the owner’s decision',''))
  for(const [value,title] of Object.entries(reasons)){
    if(['witnessed','independent'].includes(value) && !last.answers.every(x=>x==='yes'))continue
    if(value==='witnessed' && last.source!=='onsite')continue
    if(value==='different' && !last.answers.includes('no'))continue
    select.append(new Option(title,value))
  }
  form.append(node('h3','Owner review'),node('p','Compare the evidence, including earlier reports below. Resolve conflicts first. Corroboration covers only these four checks. Loading rights remain unknown.'),select,submit)
  form.onsubmit = event => {
    event.preventDefault()
    commit({type:'review',check:last.id,reason:select.value})
  }
  panel.firstElementChild.after(form)
}
function tab(history){
  el('form').hidden = history
  el('timeline').hidden = !history
  el('checkTab').setAttribute('aria-pressed',String(!history))
  el('reviewTab').setAttribute('aria-pressed',String(history))
}
el('checkTab').onclick = () => tab(false)
el('reviewTab').onclick = () => tab(true)
function choose(next){
  if(busy || (next!==stop && el('fields').querySelector(':checked')
     && !confirm('Discard this unsaved check and change stops?'))){
    el('mobile').value = stop.id
    return
  }
  if(stop!==next)el('form').reset()
  stop = next
  el('number').textContent = 'Stop '+stop.rank+' / '+stops.length
  el('address').textContent = nameOf(stop.name)
  el('message').textContent = ''
  el('next').textContent = stop===stops.at(-1)?'First stop':'Next stop →'
  refreshList()
  review()
  tab(false)
  warning(stale ? 'Checks changed in another tab. Reload before saving.' :
    !logs.has(stop.id) ? 'This browser cannot read the local history. Keep existing data and use the blank sheet.' : '')
  draw()
  document.querySelector('article').scrollTop = 0
}
async function commit(entry){
  if(busy || stale || !logs.has(stop.id))return
  busy = true
  warning('')
  el('message').textContent = ''
  const write = () => logs.get(stop.id).save(entry)
  try {
    if(navigator.locks)await navigator.locks.request('lm018.'+snapshot,write)
    else write()
  }catch{
    stale = true
    busy = false
    warning('Save could not be confirmed. Keep your answers on paper and reload to check the history.')
    return
  }
  busy = false
  if(entry.type==='check')el('form').reset()
  refreshList()
  review()
  tab(true)
  warning('')
  el('message').textContent = entry.type==='check'?'Saved locally. Owner review pending.':'Owner review saved locally. Access remains unknown.'
}
el('form').onsubmit = event => {
  event.preventDefault()
  const form = new FormData(el('form'))
  commit({type:'check',source:form.get('source'),answers:questions.map((q,i)=>form.get('q'+i))})
}
window.addEventListener('storage', event=>{
  if(event.key===null || event.key.startsWith('loadmap.lm018.v1.'+snapshot+'.')){
    stale = true
    warning('Checks changed in another tab. Reload before saving.')
  }
})
load()
choose(stop)
