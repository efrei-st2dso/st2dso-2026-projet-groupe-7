const status = document.querySelector('#status');
async function api(path, options = {}) {
  const identity = porteluneAuth.snapshot();
  const response = await fetch(path, {...options, headers: {
    'Authorization': `Bearer ${await porteluneAuth.token()}`,
    'Content-Type': 'application/json', ...options.headers
  }});
  if (identity !== porteluneAuth.snapshot()) throw new Error('Compte modifié.');
  if (!response.ok) throw new Error(`Requête refusée (${response.status}).`);
  return response;
}
function button(text, action) {
  const node = document.createElement('button'); node.textContent = text;
  node.addEventListener('click', () => action().catch(error => {status.textContent = error.message;}));
  return node;
}
async function refresh() {
  const identity = porteluneAuth.snapshot();
  const cases = await (await api('/api/cases')).json();
  if (identity !== porteluneAuth.snapshot()) return;
  const root = document.querySelector('#cases'); root.replaceChildren();
  for (const item of cases) {
    const card = document.createElement('article');
    const title = document.createElement('h2'); title.textContent = `Dossier ${item.id.slice(0, 8)}`;
    card.append(title);
    const decision = document.createElement('p'); decision.textContent = item.decision || 'En attente';
    card.append(decision);
    for (const [index, file] of item.files.entries()) {
      card.append(button(`Document ${index + 1}`, async () => {
        const identity = porteluneAuth.snapshot();
        const blob = await (await api(`/api/cases/${item.id}/documents/${file.id}`)).blob();
        if (identity !== porteluneAuth.snapshot()) return;
        const url = URL.createObjectURL(blob); const a = document.createElement('a');
        a.href = url; a.download = `document.${file.extension}`; a.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
      }));
    }
    if (!item.decision) for (const [label, value] of [['Retenu', 'retained'], ['Non retenu', 'rejected']]) {
      card.append(button(label, async () => {
        await api(`/api/cases/${item.id}/decision`, {method: 'POST', body: JSON.stringify({decision: value})});
        await refresh();
      }));
    }
    root.append(card);
  }
  status.textContent = `${cases.length} dossier(s).`;
}
document.querySelector('#refresh').addEventListener('click', () => refresh().catch(e => {status.textContent = e.message;}));
document.querySelector('#create').addEventListener('click', async () => {
  const identity = porteluneAuth.snapshot();
  try {
    const item = await (await api('/api/cases', {method: 'POST', body: '{}'})).json();
    if (identity !== porteluneAuth.snapshot()) return;
    const link = document.querySelector('#deposit-link'); link.href = item.deposit_path;
    link.textContent = `Lien de dépôt : ${location.origin}${item.deposit_path}`; link.hidden = false;
    await refresh();
  } catch (e) {status.textContent = e.message;}
});

window.porteluneRefresh = refresh;
