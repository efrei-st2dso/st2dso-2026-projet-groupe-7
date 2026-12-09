const {test} = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');

async function flush() { for (let i=0; i<12; i++) await Promise.resolve(); }
function setup() {
  const nodes = new Map(); const timers = []; const requests = [];
  for (const id of ['cases','deposit-link','status','identity','signin','signout','github-login','github-code']) {
    nodes.set(`#${id}`, {hidden:false, textContent:'', handlers:{}, href:'old-private-link',
      addEventListener(name,fn){this.handlers[name]=fn;},
      replaceChildren(){this.textContent='';}, removeAttribute(name){delete this[name];}});
  }
  let finishPoll; let delayed = false;
  const connected = {status:'connected', session:'short-lived-private-session', expires_at:Date.now()/1000+3600};
  const response = (data,status=200) => ({ok:status<300,status,headers:{get:()=>null},json:async()=>data});
  const context = {
    document:{querySelector:selector=>nodes.get(selector)||null}, Date,
    setTimeout: fn=>{timers.push(fn);},
    fetch:async(path,options)=>{
      requests.push({path,options});
      if(path==='/auth/device') return response({challenge:'private-challenge',user_code:'ABCD-EFGH',interval:5,expires_in:900},201);
      if(path==='/auth/device/poll') {
        if(delayed) return new Promise(resolve=>{finishPoll=()=>resolve(response(connected));});
        return response(connected);
      }
      if(path==='/auth/logout') return response({},204);
      throw new Error('Unexpected request');
    },
    porteluneRefresh:async()=>{}
  };
  context.window=context;vm.createContext(context);
  vm.runInContext(fs.readFileSync('portelune/static/agent-auth.js','utf8'),context);
  return {context,nodes,requests,timers,delay:()=>{delayed=true;},finish:()=>finishPoll()};
}

test('requires OAuth and never displays the Portelune session',async()=>{
  const f=setup();await assert.rejects(f.context.porteluneAuth.token(),/Connectez-vous/);
  const pending=f.nodes.get('#signin').handlers.click();await flush();
  assert.equal(f.nodes.get('#github-code').textContent,'ABCD-EFGH');
  assert.equal(f.nodes.get('#github-login').hidden,false);
  f.timers.shift()();await pending;
  assert.equal(await f.context.porteluneAuth.token(),'short-lived-private-session');
  assert.equal(f.nodes.get('#github-login').hidden,true);
  for(const node of f.nodes.values()) assert.doesNotMatch(node.textContent,/short-lived-private-session|private-challenge/);
});

test('logout revokes the session and clears visible private data',async()=>{
  const f=setup();const pending=f.nodes.get('#signin').handlers.click();await flush();
  f.timers.shift()();await pending;
  f.nodes.get('#cases').textContent='private-case';f.nodes.get('#deposit-link').href='/deposit/private#secret';
  const generation=f.context.porteluneAuth.snapshot();
  await f.nodes.get('#signout').handlers.click();
  assert.notEqual(f.context.porteluneAuth.snapshot(),generation);
  assert.equal(f.nodes.get('#cases').textContent,'');
  assert.equal(f.nodes.get('#deposit-link').href,undefined);
  assert.equal(f.nodes.get('#deposit-link').hidden,true);
  assert.equal(f.requests.at(-1).path,'/auth/logout');
  assert.equal(f.requests.at(-1).options.headers.Authorization,'Bearer short-lived-private-session');
  await assert.rejects(f.context.porteluneAuth.token(),/Connectez-vous/);
});

test('a login finishing after cancellation is revoked and never becomes active',async()=>{
  const f=setup();f.delay();const pending=f.nodes.get('#signin').handlers.click();await flush();
  f.timers.shift()();await flush();
  await f.nodes.get('#signout').handlers.click();f.finish();await pending;
  await assert.rejects(f.context.porteluneAuth.token(),/Connectez-vous/);
  assert.equal(f.requests.at(-1).path,'/auth/logout');
  assert.equal(f.nodes.get('#github-code').textContent,'');
});
