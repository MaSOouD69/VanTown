// Synthetic checks in memory. Never use a browser profile or field data in tests.
const test = require('node:test')
const assert = require('node:assert/strict')
const driverLog = require('../scripts/driver_checks.js')

const location = {id:'mock', lane:{id:'lane'}, post:{id:'post'}}
const report = {type:'check',source:'driver',answers:['yes','yes','yes','yes']}
function memory() {
  const data = new Map()
  return {data, getItem:key => data.get(key) ?? null, setItem:(key,value)=>data.set(key,value)}
}
function review(log, reason) {
  log.save({type:'review',check:log.entries.at(-1)?.id,reason})
}

test('a driver report needs a separate decision even when all answers are yes', () => {
  const db = memory()
  const log = driverLog(db,'one',location)
  assert.equal(log.state(),'new')
  log.save(report)
  assert.equal(log.state(),'pending')
  assert.throws(()=>review(log,'witnessed'))
  assert.throws(()=>review(log,'different'))
  review(log,'independent')
  const reopened = driverLog(db,'one',location)
  assert.equal(reopened.state(),'corroborated')
  assert.equal(reopened.entries[1].check,reopened.entries[0].id)
  assert.throws(()=>review(reopened,'independent'))
  reopened.save({...report,answers:['yes','unknown','no','yes']})
  assert.equal(reopened.state(),'pending')
  assert.throws(()=>review(reopened,'independent'))
  review(reopened,'conflict')
  assert.equal(reopened.state(),'revisit')
  assert.equal(driverLog(db,'one',location).entries.length,4)
})

test('an owner can review a direct observation and must target its exact ID', () => {
  const log = driverLog(memory(),'one',location)
  log.save({...report,source:'onsite'})
  assert.throws(()=>log.save({type:'review',check:'other',reason:'witnessed'}))
  review(log,'witnessed')
  assert.equal(log.state(),'corroborated')
})

test('unknown stays distinct from a mismatch and neither can be corroborated', () => {
  for (const answer of ['unknown','no']) {
    const log = driverLog(memory(),'one',location)
    log.save({...report,answers:['yes',answer,'yes','yes']})
    assert.throws(()=>review(log,'independent'))
    if (answer==='unknown') assert.throws(()=>review(log,'different'))
    review(log,answer==='no'?'different':'unclear')
    assert.equal(log.state(),answer==='no'?'aside':'revisit')
  }
})

test('sharing a post or reusing a rank does not share an observation', () => {
  const db = memory()
  driverLog(db,'one',location).save(report)
  assert.equal(driverLog(db,'one',{...location,id:'second'}).state(),'new')
  assert.equal(driverLog(db,'two',location).state(),'new')
  assert.equal(driverLog(db,'one',{...location,lane:{id:'changed'}}).state(),'new')
  assert.equal(db.data.size,1)
})

test('incomplete, unsolicited or invalid fields are never saved', () => {
  const db = memory(), log = driverLog(db,'one',location)
  for (const change of [{note:'mock'},{source:'other'},{answers:['yes']},{answers:['yes','no',null,'yes']}]) {
    assert.throws(()=>log.save({...report,...change}))
  }
  assert.equal(db.data.size,0)
})

test('a stale tab cannot silently overwrite the current record', () => {
  const db = memory(), stale = driverLog(db,'one',location)
  driverLog(db,'one',location).save(report)
  assert.throws(()=>stale.save(report), /Stale/)
  assert.equal(driverLog(db,'one',location).entries.length,1)
})

test('unreadable and unwritable storage is never treated as a successful save', () => {
  for (const value of ['bad','null','[{}]','[{"type":"review"}]']) {
    assert.throws(()=>driverLog({getItem:()=>value},'one',location))
  }
  for (const setItem of [()=>{},()=>{throw new Error('blocked')}]) {
    const log = driverLog({getItem:()=>null,setItem},'one',location)
    assert.throws(()=>log.save(report))
    assert.equal(log.state(),'new')
  }
})
