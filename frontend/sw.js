/* Minha Frota - service worker: base do PWA e das notificacoes. */
const CACHE = 'mf-v3';
const ARQUIVOS = [
  './',
  './index.html',
  './login.html',
  './bi.html',
  './styles.css',
  './app.js',
  './painel.js',
  './painel.css',
  './bi.js',
  './bi.css',
  './login.js',
  './notificacoes.js',
  './manifest.json',
  './icone-192.png',
  './icone-512.png',
];

self.addEventListener('install', (evento) => {
  evento.waitUntil(
    caches
      .open(CACHE)
      .then((cache) => Promise.allSettled(ARQUIVOS.map((arquivo) => cache.add(arquivo))))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (evento) => {
  evento.waitUntil(
    caches
      .keys()
      .then((chaves) =>
        Promise.all(chaves.filter((chave) => chave !== CACHE).map((chave) => caches.delete(chave)))
      )
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (evento) => {
  const pedido = evento.request;
  if (pedido.method !== 'GET') return;
  evento.respondWith(
    fetch(pedido)
      .then((resposta) => {
        if (resposta && resposta.status === 200 && resposta.type === 'basic') {
          const copia = resposta.clone();
          caches
            .open(CACHE)
            .then((cache) => cache.put(pedido, copia))
            .catch(() => {});
        }
        return resposta;
      })
      .catch(() => caches.match(pedido).then((cacheado) => cacheado || caches.match('./index.html')))
  );
});

self.addEventListener('push', (evento) => {
  let dados = {};
  try {
    dados = evento.data ? evento.data.json() : {};
  } catch (erro) {
    dados = {};
  }
  evento.waitUntil(
    self.registration.showNotification(dados.titulo || 'Minha Frota', {
      body: dados.corpo || 'Novidade na sua sessao.',
      tag: dados.tag || 'mf',
      icon: './icone-192.png',
      badge: './icone-192.png',
      data: { url: dados.url || './index.html' },
    })
  );
});

self.addEventListener('notificationclick', (evento) => {
  evento.notification.close();
  const url = (evento.notification.data && evento.notification.data.url) || './index.html';
  evento.waitUntil(
    self.clients
      .matchAll({ type: 'window', includeUncontrolled: true })
      .then((janelas) => {
        for (const janela of janelas) {
          if ('focus' in janela) return janela.focus();
        }
        return self.clients.openWindow(url);
      })
  );
});