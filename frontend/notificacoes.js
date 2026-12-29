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
  const LIMITE_HISTORICO = 50;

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
  let historico = [];
  let painel = null;
  let permissaoPedida = false;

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
    botao.title = 'Notificacoes: clique para ver o painel.';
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

  async function aoClicarSino(evento) {
    evento.stopPropagation();
    desbloquearSom();
    naoVistas = 0;
    atualizarSino();
    if (painel && !painel.hidden) {
      fecharPainel();
      return;
    }
    abrirPainel();
    pedirPermissao();
  }

  async function pedirPermissao() {
    if (!('Notification' in window)) return;
    if (Notification.permission !== 'default') return;
    if (permissaoPedida) return;
    permissaoPedida = true;
    const resultado = await Notification.requestPermission();
    if (resultado === 'granted') {
      registrarLocal('Notificacoes ativadas', 'Voce sera avisado quando chegar algo para o seu perfil.');
    }
  }

  function avisoDePermissao() {
    if (!('Notification' in window) || Notification.permission !== 'denied') return null;
    return {
      titulo: 'Notificacoes bloqueadas',
      corpo: 'Libere a permissao do site nas configuracoes do navegador para receber avisos.',
    };
  }

  function montarPainel() {
    if (painel) return painel;
    painel = document.createElement('div');
    painel.id = 'mf-notif-painel';
    painel.hidden = true;
    document.body.appendChild(painel);
    injetarEstilosPainel();
    return painel;
  }

  function injetarEstilosPainel() {
    if (document.getElementById('mf-notif-estilos')) return;
    const estilo = document.createElement('style');
    estilo.id = 'mf-notif-estilos';
    estilo.textContent = [
      '#mf-notif-painel{position:fixed;z-index:9998;width:min(92vw,380px);max-height:min(70vh,520px);',
      'overflow:auto;background:#10161d;color:#e8edf2;border:1px solid rgba(255,255,255,0.14);',
      'border-radius:12px;box-shadow:0 16px 40px rgba(0,0,0,0.45);padding:10px;',
      'font:14px/1.45 system-ui,-apple-system,sans-serif}',
      '#mf-notif-painel .mf-notif-topo{display:flex;align-items:center;justify-content:space-between;',
      'gap:8px;padding:2px 2px 8px;border-bottom:1px solid rgba(255,255,255,0.12)}',
      '#mf-notif-painel .mf-notif-fechar{background:none;border:none;color:#9fb0c0;font-size:16px;cursor:pointer;padding:2px 6px}',
      '#mf-notif-painel .mf-notif-vazio{margin:10px 2px;color:#9fb0c0}',
      '#mf-notif-painel .mf-notif-item{padding:8px 2px;border-bottom:1px solid rgba(255,255,255,0.08)}',
      '#mf-notif-painel .mf-notif-item:last-child{border-bottom:none}',
      '#mf-notif-painel .mf-notif-item-titulo{font-weight:600;margin:0 0 2px}',
      '#mf-notif-painel .mf-notif-item-corpo{margin:0 0 2px;color:#c9d4de}',
      '#mf-notif-painel .mf-notif-item-quando{margin:0;font-size:12px;color:#8b9bab}',
      '#mf-notif-painel .mf-notif-aviso{margin:8px 2px;padding:8px 10px;border:1px solid rgba(250,204,21,0.45);',
      'border-radius:8px;background:rgba(250,204,21,0.08);color:#fde047;font-size:13px}',
      '@media (max-width:480px){#mf-notif-painel{left:10px;right:10px;width:auto;max-height:60vh;max-height:60dvh}}',
    ].join('');
    document.head.appendChild(estilo);
  }

  function registrarLocal(titulo, corpo) {
    historico.unshift({ titulo, corpo, quando: new Date().toISOString() });
    historico = historico.slice(0, LIMITE_HISTORICO);
    if (painel && !painel.hidden) renderPainel();
  }

  function renderPainel() {
    const caixa = montarPainel();
    caixa.innerHTML = '';
    const topo = document.createElement('div');
    topo.className = 'mf-notif-topo';
    const titulo = document.createElement('strong');
    titulo.textContent = 'Notificacoes';
    const fechar = document.createElement('button');
    fechar.type = 'button';
    fechar.className = 'mf-notif-fechar';
    fechar.textContent = 'x';
    fechar.setAttribute('aria-label', 'Fechar notificacoes');
    fechar.addEventListener('click', fecharPainel);
    topo.append(titulo, fechar);
    caixa.appendChild(topo);
    const bloqueio = avisoDePermissao();
    if (bloqueio) {
      const faixa = document.createElement('p');
      faixa.className = 'mf-notif-aviso';
      faixa.textContent = bloqueio.titulo + ': ' + bloqueio.corpo;
      caixa.appendChild(faixa);
    }
    if (!historico.length) {
      const vazio = document.createElement('p');
      vazio.className = 'mf-notif-vazio';
      vazio.textContent = 'Nenhuma notificacao ate agora.';
      caixa.appendChild(vazio);
      return;
    }
    historico.forEach((item) => {
      const cartao = document.createElement('div');
      cartao.className = 'mf-notif-item';
      const rotulo = document.createElement('p');
      rotulo.className = 'mf-notif-item-titulo';
      rotulo.textContent = item.titulo;
      const descricao = document.createElement('p');
      descricao.className = 'mf-notif-item-corpo';
      descricao.textContent = item.corpo;
      const quando = new Date(item.quando);
      const momento = document.createElement('p');
      momento.className = 'mf-notif-item-quando';
      momento.textContent = Number.isNaN(quando.getTime())
        ? '-'
        : quando.toLocaleString('pt-BR', { dateStyle: 'short', timeStyle: 'short' });
      cartao.append(rotulo, descricao, momento);
      caixa.appendChild(cartao);
    });
  }

  function abrirPainel() {
    const caixa = montarPainel();
    renderPainel();
    const botao = document.getElementById('mf-sino');
    if (botao) {
      const area = botao.getBoundingClientRect();
      caixa.style.top = `${Math.max(8, Math.min(window.innerHeight - 120, area.bottom + 8))}px`;
      if (window.innerWidth <= 480) {
        caixa.style.left = '10px';
        caixa.style.right = '10px';
      } else {
        caixa.style.left = '';
        caixa.style.right = `${Math.max(8, window.innerWidth - area.right)}px`;
      }
    }
    caixa.hidden = false;
    document.addEventListener('click', aoClicarFora, true);
  }

  function fecharPainel() {
    if (painel) painel.hidden = true;
    document.removeEventListener('click', aoClicarFora, true);
  }

  function aoClicarFora(evento) {
    if (!painel || painel.hidden) return;
    const botao = document.getElementById('mf-sino');
    if (painel.contains(evento.target) || (botao && botao.contains(evento.target))) return;
    fecharPainel();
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
      const pendentes = await chamar('GET', '/movimentacoes?status=pendente&pagina=1&tamanho=100');
      const devolvidos = await chamar('GET', '/movimentacoes?status=aguardando_entrega&pagina=1&tamanho=100');
      if (!pendentes || !devolvidos) return null;
      return {
        tipo: 'equipe',
        pendentes: pendentes.itens.map((m) => ({ id: m.id, veiculo_id: m.veiculo_id })),
        aguardando: devolvidos.itens.map((m) => ({ id: m.id, veiculo_id: m.veiculo_id })),
      };
    }
    if (sessao.perfil === 'solicitante' && sessao.motorista_id) {
      const dados = await chamar('GET', `/movimentacoes?motorista_id=${sessao.motorista_id}&pagina=1&tamanho=100`);
      if (!dados) return null;
      const movs = {};
      dados.itens.forEach((m) => {
        movs[m.id] = { status: m.status, veiculo_id: m.veiculo_id };
      });
      return { tipo: 'solicitante', movs };
    }
    return null;
  }

  function comparar(antes, agora) {
    if (antes.tipo !== agora.tipo) return;
    if (agora.tipo === 'equipe') {
      const conhecidasP = new Set((antes.pendentes || []).map((item) => item.id));
      agora.pendentes.forEach((item) => {
        if (conhecidasP.has(item.id)) return;
        avisar(
          'Nova solicitacao de veiculo',
          `Movimentacao #${item.id} - ${textoPlaca(item.veiculo_id)} aguardando aprovacao da portaria.`,
          `mf-sol-${item.id}`
        );
      });
      const conhecidasA = new Set((antes.aguardando || []).map((item) => item.id));
      agora.aguardando.forEach((item) => {
        if (conhecidasA.has(item.id)) return;
        avisar(
          'Veiculo devolvido',
          `Movimentacao #${item.id} - ${textoPlaca(item.veiculo_id)} aguardando conferencia da portaria.`,
          `mf-dev-${item.id}`
        );
      });
      return;
    }
    Object.keys(agora.movs).forEach((id) => {
      const antesDe = (antes.movs || {})[id];
      const depois = agora.movs[id];
      if (!antesDe || typeof antesDe !== 'object' || antesDe.status === depois.status) return;
      const placa = textoPlaca(depois.veiculo_id);
      if (antesDe.status === 'pendente' && depois.status === 'aprovada') {
        avisar('Solicitacao aprovada', `Movimentacao #${id} - ${placa}. Registre o hodometro inicial para iniciar a viagem.`, `mf-mov-${id}`);
      }
      if (antesDe.status === 'aprovada' && depois.status === 'ativo') {
        avisar('Viagem iniciada', `Movimentacao #${id} - ${placa}.`, `mf-mov-${id}`);
      }
      if (antesDe.status === 'ativo' && depois.status === 'aguardando_entrega') {
        avisar('Retorno registrado', `Movimentacao #${id} - ${placa}. Aguardando a conferencia da portaria.`, `mf-mov-${id}`);
      }
    });
    Object.keys(antes.movs || {}).forEach((id) => {
      if (agora.movs[id]) return;
      chamar('GET', `/movimentacoes/${id}`).then((mov) => {
        if (!mov) return;
        const placa = textoPlaca(mov.veiculo_id);
        if (mov.status === 'recusada') {
          avisar('Solicitacao recusada', `Movimentacao #${id} - ${placa}. Fale com a portaria.`, `mf-mov-${id}`);
        }
        if (mov.status === 'cancelada') {
          avisar('Solicitacao cancelada', `Movimentacao #${id} - ${placa}.`, `mf-mov-${id}`);
        }
        if (mov.status === 'entregue') {
          avisar('Entrega confirmada', `Movimentacao #${id} - ${placa}. A portaria recebeu o veiculo.`, `mf-mov-${id}`);
        }
      }).catch(() => {});
    });
  }

  function avisar(titulo, corpo, tag) {
    registrarLocal(titulo, corpo);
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