const token = location.hash.slice(1);
history.replaceState(null, '', location.pathname);
document.querySelector('#upload').addEventListener('submit', async event => {
  event.preventDefault();
  const status = document.querySelector('#status');
  if (!token) { status.textContent = 'Lien incomplet. Demandez un nouveau lien à votre agent.'; return; }
  try {
    const response = await fetch(`/api/deposits/${document.querySelector('main').dataset.case}`, {
      method: 'POST', headers: {'X-Deposit-Token': token}, body: new FormData(event.target)
    });
    status.textContent = response.ok ? 'Document reçu.' : `Dépôt refusé (${response.status}).`;
    if (response.ok) event.target.reset();
  } catch { status.textContent = 'Service indisponible. Réessayez plus tard.'; }
});
