const {test} = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');

function setup() {
  const nodes = new Map();
  for (const id of ['cases', 'deposit-link', 'status', 'identity', 'signin', 'signout']) {
    nodes.set(`#${id}`, {
      hidden: false, textContent: '', handlers: {}, href: 'old-private-link',
      addEventListener(name, fn) { this.handlers[name] = fn; },
      replaceChildren() { this.textContent = ''; },
      removeAttribute(name) { delete this[name]; }
    });
  }
  let config; let resolveToken; let deferToken = false; let cleared = false;
  const context = {
    document: {querySelector: selector => nodes.get(selector) || null},
    location: {origin: 'https://projet-g7-portelune.synthetic.azurecontainerapps.io'},
    fetch: async () => ({json: async () => ({mode: 'entra', clientId: 'approved-client',
      authority: 'https://login.microsoftonline.com/approved-tenant',
      scope: 'api://approved-client/access_as_agent'})}),
    msal: {PublicClientApplication: class {
      constructor(value) { config = value; }
      async initialize() {}
      async loginPopup() { return {account: {homeAccountId: 'agent-a'}}; }
      setActiveAccount() {}
      async acquireTokenSilent() {
        if (deferToken) return new Promise(resolve => {resolveToken = resolve;});
        return {accessToken: 'private-access-token'};
      }
      async clearCache() { cleared = true; }
    }},
    porteluneRefresh: async () => {}
  };
  context.window = context;
  vm.createContext(context);
  vm.runInContext(fs.readFileSync('portelune/static/agent-auth.js', 'utf8'), context);
  return {context, nodes, config: () => config, cleared: () => cleared,
    delayToken: () => {deferToken = true;},
    finishToken: () => resolveToken({accessToken: 'stale-private-token'})};
}

test('requires Microsoft sign-in and keeps the token out of displayed data', async () => {
  const {context, nodes, config} = setup();
  await assert.rejects(context.porteluneAuth.token(), /Connectez-vous/);
  await nodes.get('#signin').handlers.click();
  assert.equal(config().cache.cacheLocation, 'memoryStorage');
  assert.equal(config().system.loggerOptions.piiLoggingEnabled, false);
  assert.equal(await context.porteluneAuth.token(), 'private-access-token');
  for (const node of nodes.values()) assert.doesNotMatch(node.textContent, /private-access-token/);
});

test('logout clears the cases, candidate link and Microsoft application cache', async () => {
  const {context, nodes, cleared} = setup();
  await nodes.get('#signin').handlers.click();
  nodes.get('#cases').textContent = 'private-case';
  nodes.get('#deposit-link').href = '/deposit/private#secret';
  const generation = context.porteluneAuth.snapshot();
  await nodes.get('#signout').handlers.click();
  assert.notEqual(context.porteluneAuth.snapshot(), generation);
  assert.equal(nodes.get('#cases').textContent, '');
  assert.equal(nodes.get('#deposit-link').href, undefined);
  assert.equal(nodes.get('#deposit-link').hidden, true);
  assert.equal(cleared(), true);
  await assert.rejects(context.porteluneAuth.token(), /Connectez-vous/);
});

test('an in-flight token cannot be used after logout', async () => {
  const fixture = setup();
  await fixture.nodes.get('#signin').handlers.click();
  fixture.delayToken();
  const pending = fixture.context.porteluneAuth.token();
  await Promise.resolve();
  await fixture.nodes.get('#signout').handlers.click();
  fixture.finishToken();
  await assert.rejects(pending, /Compte modifié/);
});
