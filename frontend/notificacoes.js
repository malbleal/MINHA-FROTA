/* Minha Frota - notificacoes: PWA, som e avisos por perfil.
   Registra o service worker, monta o sino no cabecalho e consulta a API
   em intervalos para avisar sobre requisicoes direcionadas ao perfil. */
(function () {
  'use strict';

  if (window.__mfNotif) return;
  window.__mfNotif = true;

  const API = '/api/v1';
  const CHAVE_CODIGO = 'mf.codigo';
  const CHAVE_FOTO = 'mf.notif.foto';
  const FOTO_VALIDADE_MS = 600000;
  const INTERVALO_VISIVEL_MS = 20000;
  const INTERVALO_OCULTO_MS = 60000;
  const PERFIS_EQUIPE = ['administrador', 'gestor', 'portaria'];

  let codigo = '';
  let sessao = null;
  let placas = {};
  let fotoAnterior = null;
  let naoVistas = 0;
  let temporizador = null;
  let ultimaRodada = 0;
  let audio = null;
  let piscaTimer = null;
  let tituloOriginal = null;
  let tituloAlternado = false;

  function textoPlaca(veiculoId) {
    return placas[veiculoId] || `veiculo ${veiculoId}`;
  }

  async function chamar(metodo, caminho) {
    const resposta = await fetch(`${API}${caminho}`, {
      method: metodo,
      headers: { 'X-Codigo-Acesso': codigo },
    });
    if (resposta.status === 401 || resposta.status === 403) {
      parar();
      return null;
    }
    if (!resposta.ok) throw new Error(`HTTP ${resposta.status}`);
    return resposta.json();
  }

  function montarSino() {
    const area = document.getElementById('usuario');
    if (!area || document.getElementById('mf-sino')) return;
    const botao = document.createElement('button');
    botao.type = 'button';
    botao.id = 'mf-sino';
    botao.className = 'secundario';
    botao.textContent = '🔔';
    botao.title = 'Notificacoes: clique para ativar o som e os avisos.';
    botao.addEventListener('click', aoClicarSino);
    const sair = document.getElementById('sair');
    if (sair && sair.parentNode === area) area.insertBefore(botao, sair);
    else area.appendChild(botao);
  }

  function atualizarSino() {
    const botao = document.getElementById('mf-sino');
    if (!botao) return;
    botao.textContent = naoVistas > 0 ? `🔔 ${naoVistas}` : '🔔';
  }

  async function aoClicarSino() {
    desbloquearSom();
    tocarSom();
    if (!('Notification' in window)) return;
    if (Notification.permission === 'default') {
      const resultado = await Notification.requestPermission();
      if (resultado === 'granted') {
        mostrarNotificacao('Minha Frota', 'Notificacoes ativadas neste dispositivo.', 'mf-teste');
      }
    } else if (Notification.permission === 'granted') {
      mostrarNotificacao('Minha Frota', 'Notificacoes ativas. Voce sera avisado das novidades do seu perfil.', 'mf-teste');
    } else {
      const botao = document.getElementById('mf-sino');
      if (botao) botao.title = 'Notificacoes bloqueadas. Libere nas configuracoes do navegador para este site.';
    }
  }

  function desbloquearSom() {
    try {
      if (!audio) {
        const Construtor = window.AudioContext || window.webkitAudioContext;
        if (Construtor) audio = new Construtor();
      }
      if (audio && audio.state === 'suspended') audio.resume();
    } catch (erro) {
      audio = null;
    }
  }

  function tocarSom() {
    try {
      if (!audio || audio.state !== 'running') return;
      const agora = audio.currentTime;
      [
        [880.0, 0.0],
        [1174.66, 0.18],
      ].forEach(([frequencia, atraso]) => {
        const oscilador = audio.createOscillator();
        const ganho = audio.createGain();
        oscilador.type = 'sine';
        oscilador.frequency.value = frequencia;
        ganho.gain.setValueAtTime(0.0001, agora + atraso);
        ganho.gain.exponentialRampToValueAtTime(0.22, agora + atraso + 0.02);
        ganho.gain.exponentialRampToValueAtTime(0.0001, agora + atraso + 0.35);
        oscilador.connect(ganho);
        ganho.connect(audio.destination);
        oscilador.start(agora + atraso);
        oscilador.stop(agora + atraso + 0.4);
      });
    } catch (erro) {
      /* sem som disponivel: o aviso continua pelos outros canais */
    }
  }

  function vibrar() {
    try {
      if (navigator.vibrate) navigator.vibrate([160, 80, 160]);
    } catch (erro) {
      /* dispositivo sem vibracao */
    }
  }

  function piscarTitulo() {
    if (piscaTimer) return;
    if (tituloOriginal === null) tituloOriginal = document.title;
    piscaTimer = setInterval(() => {
      tituloAlternado = !tituloAlternado;
      document.title = tituloAlternado ? '🔔 Minha Frota' : tituloOriginal;
    }, 1200);
  }

  function pararPiscar() {
    if (piscaTimer) {
      clearInterval(piscaTimer);
      piscaTimer = null;
    }
    if (tituloOriginal !== null) document.title = tituloOriginal;
    tituloAlternado = false;
  }

  async function mostrarNotificacao(titulo, corpo, tag) {
    if (!('Notification' in window)) return;
    if (Notification.permission !== 'granted') {
      if (document.hidden) piscarTitulo();
      return;
    }
    const opcoes = { body: corpo, tag, icon: './icone-192.png', badge: './icone-192.png' };
    try {
      const registro = await navigator.serviceWorker.getRegistration();
      if (registro && typeof registro.showNotification === 'function') {
        opcoes.renotify = true;
        await registro.showNotification(titulo, opcoes);
        return;
      }
      const aviso = new Notification(titulo, opcoes);
      aviso.onclick = () => {
        window.focus();
        aviso.close();
      };
    } catch (erro) {
      if (document.hidden) piscarTitulo();
    }
  }

  async function coletarFoto() {
    if (PERFIS_EQUIPE.includes(sessao.perfil)) {
      const dados = await chamar('GET', '/movimentacoes?status=reservada&pagina=1&tamanho=100');
      if (!dados) return null;
      return {
        tipo: 'equipe',
        reservadas: dados.itens.map((m) => ({ id: m.id, veiculo_id: m.veiculo_id })),
      };
    }
    if (sessao.perfil === 'motorista' && sessao.motorista_id) {
      const dados = await chamar('GET', `/movimentacoes?motorista_id=${sessao.motorista_id}&pagina=1&tamanho=100`);
      if (!dados) return null;
      const movs = {};
      dados.itens.forEach((m) => {
        movs[m.id] = { status: m.status, veiculo_id: m.veiculo_id };
      });
      return { tipo: 'motorista', movs };
    }
    return null;
  }

  function comparar(antes, agora) {
    if (antes.tipo !== agora.tipo) return;
    if (agora.tipo === 'equipe') {
      const conhecidas = new Set(
        (antes.reservadas || []).map((item) => (item && typeof item === 'object' ? item.id : item))
      );
      agora.reservadas.forEach((item) => {
        if (conhecidas.has(item.id)) return;
        avisar(
          'Nova solicitacao de veiculo',
          `Movimentacao #${item.id} - ${textoPlaca(item.veiculo_id)} aguardando liberacao da portaria.`,
          `mf-sol-${item.id}`
        );
      });
      return;
    }
    Object.keys(agora.movs).forEach((id) => {
      const antesDe = (antes.movs || {})[id];
      const depois = agora.movs[id];
      if (!antesDe || typeof antesDe !== 'object' || antesDe.status === depois.status) return;
      if (antesDe.status === 'reservada' && depois.status === 'em_uso') {
        avisar('Saida liberada', `Movimentacao #${id} - ${textoPlaca(depois.veiculo_id)}. Retire no patio.`, `mf-mov-${id}`);
      }
      if (antesDe.status === 'reservada' && depois.status === 'cancelada') {
        avisar('Solicitacao cancelada', `Movimentacao #${id} - ${textoPlaca(depois.veiculo_id)}.`, `mf-mov-${id}`);
      }
    });
  }

  function avisar(titulo, corpo, tag) {
    naoVistas += 1;
    atualizarSino();
    tocarSom();
    vibrar();
    mostrarNotificacao(titulo, corpo, tag);
    if (document.hidden) piscarTitulo();
  }

  async function rodada() {
    const agora = Date.now();
    if (document.hidden && agora - ultimaRodada < INTERVALO_OCULTO_MS) return;
    ultimaRodada = agora;
    try {
      const foto = await coletarFoto();
      if (foto === null) return;
      if (fotoAnterior) comparar(fotoAnterior, foto);
      fotoAnterior = foto;
      sessionStorage.setItem(CHAVE_FOTO, JSON.stringify({ quando: agora, foto }));
    } catch (erro) {
      /* API fora do ar ou resposta invalida: tenta na proxima rodada */
    }
  }

  function restaurarFoto() {
    try {
      const bruto = sessionStorage.getItem(CHAVE_FOTO);
      if (!bruto) return;
      const guardado = JSON.parse(bruto);
      if (!guardado || Date.now() - guardado.quando > FOTO_VALIDADE_MS) return;
      fotoAnterior = guardado.foto;
    } catch (erro) {
      sessionStorage.removeItem(CHAVE_FOTO);
    }
  }

  async function carregarPlacas() {
    try {
      const dados = await chamar('GET', '/veiculos?tamanho=100');
      if (!dados) return;
      placas = {};
      dados.itens.forEach((veiculo) => {
        placas[veiculo.id] = veiculo.placa;
      });
    } catch (erro) {
      placas = {};
    }
  }

  function parar() {
    if (temporizador) {
      clearInterval(temporizador);
      temporizador = null;
    }
    sessao = null;
  }

  function aoVisibilidade() {
    if (document.hidden) return;
    pararPiscar();
    naoVistas = 0;
    atualizarSino();
    rodada();
  }

  function registrarServiceWorker() {
    if (!('serviceWorker' in navigator)) return;
    navigator.serviceWorker.register('./sw.js').catch(() => {
      console.info('Minha Frota: service worker indisponivel (requer HTTPS ou localhost).');
    });
  }

  async function iniciar() {
    codigo = sessionStorage.getItem(CHAVE_CODIGO) || '';
    if (!codigo) return;
    try {
      const resposta = await fetch(`${API}/sessao`, { headers: { 'X-Codigo-Acesso': codigo } });
      if (!resposta.ok) return;
      sessao = await resposta.json();
    } catch (erro) {
      return;
    }
    if (!sessao || !sessao.perfil) return;
    montarSino();
    carregarPlacas();
    restaurarFoto();
    registrarServiceWorker();
    rodada();
    temporizador = setInterval(rodada, INTERVALO_VISIVEL_MS);
    document.addEventListener('visibilitychange', aoVisibilidade);
  }

  document.addEventListener('pointerdown', desbloquearSom, { once: true });

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', iniciar);
  } else {
    iniciar();
  }
})();