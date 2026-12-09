// GitHub handles credentials. Only the short-lived Portelune session stays in memory.
window.porteluneAuth = (() => {
  const local = document.querySelector('#access');
  const status = document.querySelector('#status');
  let session = null; let generation = 0; let expiresAt = 0;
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
  const signIn = document.querySelector('#signin');
  const signOut = document.querySelector('#signout');
  const panel = document.querySelector('#github-login');
  const code = document.querySelector('#github-code');
  const identity = document.querySelector('#identity');
  async function post(path, body = {}, bearer = null) {
    const headers = {'Content-Type': 'application/json', 'X-Portelune-Request': '1'};
    if (bearer) headers.Authorization = `Bearer ${bearer}`;
    const response = await fetch(path, {method: 'POST', headers, body: JSON.stringify(body)});
    const data = response.status === 204 ? {} : await response.json();
    return {response, data};
  }
  async function revoke(token) {
    if (token) await post('/auth/logout', {}, token);
  }
  signIn.addEventListener('click', async () => {
    const previous = session; session = null; clear();
    const current = generation;
    signIn.disabled = true; signOut.hidden = false;
    identity.textContent = 'Préparation de la connexion GitHub…';
    try {
      await revoke(previous);
      const started = await post('/auth/device');
      if (!started.response.ok) throw new Error('Connexion GitHub indisponible. Réessayez plus tard.');
      if (current !== generation) return;
      const challenge = started.data.challenge;
      const deadline = Date.now() + started.data.expires_in * 1000;
      let interval = started.data.interval;
      code.textContent = started.data.user_code; panel.hidden = false;
      identity.textContent = 'Validez le code sur GitHub pour ouvrir vos dossiers.';
      while (current === generation && Date.now() < deadline) {
        await new Promise(resolve => setTimeout(resolve, interval * 1000));
        if (current !== generation) return;
        const result = await post('/auth/device/poll', {challenge});
        if (current !== generation) {
          if (result.data.session) await revoke(result.data.session);
          return;
        }
        if ([409, 429, 503].includes(result.response.status)) {
          interval = Math.max(5, Number(result.response.headers.get('Retry-After')) || 10);
          continue;
        }
        if (!result.response.ok) throw new Error('Connexion refusée, expirée ou compte non autorisé.');
        if (result.data.status === 'pending') {
          interval = result.data.interval; continue;
        }
        if (result.data.status !== 'connected' || !result.data.session) throw new Error('Connexion invalide.');
        session = result.data.session; expiresAt = result.data.expires_at * 1000;
        panel.hidden = true; code.textContent = '';
        identity.textContent = 'Compte agent connecté avec GitHub.';
        await window.porteluneRefresh();
        return;
      }
      if (current === generation) throw new Error('Le code a expiré. Recommencez la connexion.');
    } catch (error) {
      if (current !== generation) return;
      session = null; clear(); panel.hidden = true; code.textContent = '';
      identity.textContent = 'Compte non connecté.';
      status.textContent = error.message; signIn.disabled = false;
    } finally {
      if (current === generation) signIn.disabled = false;
    }
  });
  signOut.addEventListener('click', async () => {
    const previous = session; session = null; expiresAt = 0; clear();
    panel.hidden = true; code.textContent = ''; signOut.hidden = true; signIn.disabled = false;
    identity.textContent = 'Déconnecté de Portelune.';
    try { await revoke(previous); }
    catch (_) { status.textContent = 'Session effacée de cette page ; révocation distante non confirmée.'; }
  });
  return {
    snapshot: () => generation,
    token: async () => {
      if (!session) throw new Error('Connectez-vous avec GitHub.');
      if (Date.now() >= expiresAt) {
        session = null; clear();
        throw new Error('Session expirée : reconnectez-vous avec GitHub.');
      }
      return session;
    }
  };
})();
