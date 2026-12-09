// Microsoft handles passwords and PKCE. Access tokens stay in memory.
window.porteluneAuth = (() => {
  const local = document.querySelector('#access');
  let client; let settings; let account; let generation = 0;
  const status = document.querySelector('#status');
  function clear() {
    generation += 1;
    document.querySelector('#cases').replaceChildren();
    const link = document.querySelector('#deposit-link');
    link.hidden = true; link.removeAttribute('href'); link.textContent = '';
    status.textContent = '';
  }
  if (local) {
    local.addEventListener('input', clear);
    return {snapshot: () => local.value, token: async () => local.value};
  }
  const ready = (async () => {
    settings = await (await fetch('/auth/config')).json();
    if (settings.mode !== 'entra') throw new Error('Connexion indisponible.');
    client = new msal.PublicClientApplication({
      auth: {clientId: settings.clientId, authority: settings.authority,
        redirectUri: `${location.origin}/auth/callback`},
      cache: {cacheLocation: 'memoryStorage'},
      system: {loggerOptions: {piiLoggingEnabled: false, loggerCallback: () => {}}}
    });
    await client.initialize();
  })();
  ready.catch(() => {status.textContent = 'Connexion Microsoft indisponible.';});
  document.querySelector('#signin').addEventListener('click', async () => {
    clear(); account = null;
    document.querySelector('#identity').textContent = 'Connexion en cours…';
    try {
      await ready;
      const result = await client.loginPopup({scopes: [settings.scope], prompt: 'select_account'});
      account = result.account; client.setActiveAccount(account);
      document.querySelector('#identity').textContent = 'Compte Microsoft connecté.';
      document.querySelector('#signout').hidden = false;
      await window.porteluneRefresh();
    } catch (_) {
      account = null; clear();
      document.querySelector('#identity').textContent = 'Connexion non terminée.';
      status.textContent = 'Connexion refusée ou interrompue. Vérifiez le compte autorisé.';
    }
  });
  document.querySelector('#signout').addEventListener('click', async () => {
    const previous = account; account = null; clear();
    document.querySelector('#signout').hidden = true;
    document.querySelector('#identity').textContent = 'Déconnecté de Portelune.';
    if (client) await client.clearCache({account: previous});
    // Do not sign the user out of unrelated Microsoft applications.
  });
  return {
    snapshot: () => generation,
    token: async () => {
      await ready;
      if (!account) throw new Error('Connectez-vous avec Microsoft.');
      const previous = generation;
      let result;
      try { result = await client.acquireTokenSilent({scopes: [settings.scope], account}); }
      catch (_) { throw new Error('Session expirée : reconnectez-vous avec Microsoft.'); }
      if (previous !== generation || !account) throw new Error('Compte modifié.');
      return result.accessToken;
    }
  };
})();
