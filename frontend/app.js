const API = '/api/v1';
const CHAVE_SESSAO = 'mf.sessao';
const CHAVE_CODIGO = 'mf.codigo';

const PODE = {
  criarVeiculo: ['administrador', 'gestor'],
  inativarVeiculo: ['administrador', 'gestor'],
  historicoVeiculo: ['administrador', 'gestor', 'portaria'],
  solicitar: ['solicitante'],
  aprovar: ['portaria'],
  recusar: ['portaria'],
  iniciarViagem: ['solicitante'],
  encerrarViagem: ['solicitante'],
  confirmarEntrega: ['portaria'],
  cancelar: ['solicitante', 'portaria'],
  anotar: ['portaria'],
  verAnotacao: ['administrador', 'gestor', 'portaria', 'solicitante'],
  marcarAtrasadas: ['portaria'],
  vistoriar: ['administrador', 'portaria'],
  abastecer: ['administrador', 'gestor', 'solicitante'],
  registrarOcorrencia: ['administrador', 'solicitante'],
  vincularOcorrencia: ['administrador', 'portaria'],
  statusOcorrencia: ['administrador', 'portaria'],
  anexoOcorrencia: ['administrador', 'solicitante'],
  manutencao: ['administrador', 'gestor'],
  gerenciarDestinos: ['administrador'],
  verDestino: ['administrador', 'gestor', 'portaria', 'solicitante'],
};

const ABAS_POR_PERFIL = {
  administrador: ['painel', 'veiculos', 'movimentacoes', 'vistorias', 'abastecimentos', 'ocorrencias', 'manutencoes'],
  gestor: ['painel', 'veiculos', 'movimentacoes', 'abastecimentos', 'ocorrencias', 'manutencoes'],
  portaria: ['veiculos', 'movimentacoes', 'vistorias'],
  solicitante: ['veiculos', 'movimentacoes', 'ocorrencias'],
};

const ABAS_FIXAS = ['painel', 'veiculos', 'movimentacoes', 'vistorias', 'abastecimentos', 'ocorrencias', 'manutencoes'];

const estado = {
  sessao: null,
  codigo: '',
  aba: 'painel',
  veiculos: { itens: [], todos: [], pagina: 1, tamanho: 20, total: 0 },
  movimentacoes: { itens: [], pagina: 1, tamanho: 20, total: 0 },
  abastecimentos: { itens: [], pagina: 1, tamanho: 20, total: 0 },
  ocorrencias: { itens: [], pagina: 1, tamanho: 20, total: 0, selecionada: null },
  manutencoes: { itens: [], pagina: 1, tamanho: 20, total: 0, selecionada: null },
  vistorias: { movimentacaoId: null, itens: [] },
  registros: [],
};

const $ = (seletor, raiz = document) => raiz.querySelector(seletor);
const $$ = (seletor, raiz = document) => Array.from(raiz.querySelectorAll(seletor));

function texto(valor) {
  return valor === null || valor === undefined || valor === '' ? '-' : String(valor);
}

function dataHora(valor) {
  if (!valor) return '-';
  const data = new Date(valor);
  if (Number.isNaN(data.getTime())) return String(valor);
  return data.toLocaleString('pt-BR', { dateStyle: 'short', timeStyle: 'short' });
}

function horaRetorno(movimentacao) {
  if (!movimentacao || !movimentacao.encerrada_em) return '-';
  const retorno = new Date(movimentacao.encerrada_em);
  if (Number.isNaN(retorno.getTime())) return String(movimentacao.encerrada_em);
  const solicitada = new Date(movimentacao.solicitada_em);
  const mesmoDia = solicitada.toLocaleDateString('pt-BR') === retorno.toLocaleDateString('pt-BR');
  if (mesmoDia) return retorno.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' });
  return retorno.toLocaleString('pt-BR', { dateStyle: 'short', timeStyle: 'short' });
}

function moeda(valor) {
  const numero = Number(valor);
  if (!Number.isFinite(numero)) return texto(valor);
  return numero.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
}

function selo(valor) {
  const elemento = document.createElement('span');
  elemento.className = `selo ${valor || ''}`;
  elemento.textContent = String(valor || '-').replace(/\_/g, ' ');
  return elemento;
}

function pode(acao) {
  if (!estado.sessao) return false;
  if (estado.sessao.perfil === 'administrador') return true;
  const perfis = PODE[acao];
  if (!perfis) return false;
  return perfis.includes(estado.sessao.perfil);
}

function telaEstreita() {
  return window.matchMedia('(max-width: 720px)').matches;
}

function revelar(elemento) {
  if (!elemento || !telaEstreita()) return;
  elemento.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

function abrirPopCartao(cartao) {
  if (!cartao) return;
  if (!suportaDialogo()) {
    cartao.hidden = false;
    revelar(cartao);
    return;
  }
  let dialogo = cartao.closest('dialog');
  if (!dialogo) {
    dialogo = document.createElement('dialog');
    dialogo.className = 'modal';
    dialogo.style.width = 'min(760px, calc(100vw - 2rem))';
    const fechar = document.createElement('button');
    fechar.type = 'button';
    fechar.className = 'secundario';
    fechar.textContent = 'Fechar';
    fechar.addEventListener('click', () => dialogo.close());
    cartao.appendChild(fechar);
    dialogo.appendChild(cartao);
    document.body.appendChild(dialogo);
  }
  cartao.hidden = false;
  if (!dialogo.open) dialogo.showModal();
}

function fecharPopDoCartao(cartao) {
  const dialogo = cartao ? cartao.closest('dialog') : null;
  if (dialogo && dialogo.open) dialogo.close();
}

let modal = null;

function suportaDialogo() {
  return typeof HTMLDialogElement !== 'undefined' && typeof HTMLDialogElement.prototype.showModal === 'function';
}

function montarModal() {
  if (modal) return modal;
  const dialogo = document.createElement('dialog');
  dialogo.className = 'modal';
  dialogo.innerHTML = `
    <form method="dialog" class="modal-cartao">
      <h2 class="modal-titulo"></h2>
      <p class="modal-texto" hidden></p>
      <label class="modal-campo" hidden>
        <span class="modal-rotulo"></span>
        <input class="modal-entrada" type="text" autocomplete="off" />
      </label>
      <p class="modal-erro" hidden></p>
      <div class="modal-acoes">
        <button type="button" class="secundario modal-cancelar">Cancelar</button>
        <button type="submit" class="modal-confirmar">Confirmar</button>
      </div>
    </form>`;
  document.body.appendChild(dialogo);
  modal = dialogo;
  return dialogo;
}

function abrirModal(opcoes) {
  const titulo = opcoes.titulo || '';
  const mensagem = opcoes.texto || '';
  const rotulo = opcoes.rotulo || '';
  const valorInicial = opcoes.valor === undefined || opcoes.valor === null ? '' : String(opcoes.valor);
  const tipo = opcoes.tipo || 'text';
  const validar = opcoes.validar;

  if (!suportaDialogo()) {
    if (rotulo) {
      const bruto = window.prompt(`${titulo}\n${rotulo}`, valorInicial);
      if (bruto === null) return Promise.resolve(null);
      if (validar) {
        const aviso = validar(bruto);
        if (aviso) {
          window.alert(aviso);
          return Promise.resolve(null);
        }
      }
      return Promise.resolve(bruto);
    }
    return Promise.resolve(window.confirm(`${titulo}\n${mensagem}`) ? '' : null);
  }

  const dialogo = montarModal();
  const campo = $('.modal-campo', dialogo);
  const entrada = $('.modal-entrada', dialogo);
  const erro = $('.modal-erro', dialogo);
  const paragrafo = $('.modal-texto', dialogo);
  const confirmar = $('.modal-confirmar', dialogo);
  const cancelar = $('.modal-cancelar', dialogo);

  $('.modal-titulo', dialogo).textContent = titulo;
  paragrafo.textContent = mensagem;
  paragrafo.hidden = !mensagem;
  campo.hidden = !rotulo;
  $('.modal-rotulo', dialogo).textContent = rotulo;
  entrada.type = tipo;
  entrada.value = valorInicial;
  entrada.inputMode = tipo === 'number' ? 'numeric' : 'text';
  erro.hidden = true;
  erro.textContent = '';
  confirmar.textContent = opcoes.confirmar || 'Confirmar';
  cancelar.textContent = opcoes.cancelar || 'Cancelar';

  return new Promise((resolver) => {
    let encerrado = false;

    const fechar = (resultado) => {
      if (encerrado) return;
      encerrado = true;
      dialogo.onclick = null;
      dialogo.oncancel = null;
      cancelar.onclick = null;
      confirmar.onclick = null;
      if (dialogo.open) dialogo.close();
      resolver(resultado);
    };

    cancelar.onclick = () => fechar(null);

    confirmar.onclick = (evento) => {
      evento.preventDefault();
      const bruto = entrada.value;
      if (validar) {
        const aviso = validar(bruto);
        if (aviso) {
          erro.textContent = aviso;
          erro.hidden = false;
          entrada.focus();
          return;
        }
      }
      fechar(bruto);
    };

    dialogo.oncancel = (evento) => {
      evento.preventDefault();
      fechar(null);
    };

    dialogo.onclick = (evento) => {
      if (evento.target === dialogo) fechar(null);
    };

    dialogo.showModal();
    if (rotulo) {
      entrada.focus();
      entrada.select();
    }
  });
}

function validarInteiro(bruto) {
  const numero = Number(bruto);
  if (!Number.isInteger(numero) || numero < 0) return 'Informe um numero inteiro e nao negativo.';
  return '';
}

function registrar(metodo, caminho, status, dados) {
  estado.registros.unshift({ metodo, caminho, status, dados, hora: new Date() });
  estado.registros = estado.registros.slice(0, 40);
  renderRegistros();
}

function renderRegistros() {
  const lista = $('#registros');
  if (!lista) return;
  lista.innerHTML = '';
  estado.registros.forEach((item) => {
    const li = document.createElement('li');
    const classe = item.status >= 500 ? 'erro' : item.status >= 400 ? 'aviso' : 'ok';
    li.className = `registro ${classe}`;
    const topo = document.createElement('div');
    topo.className = 'registro-topo';
    const metodo = document.createElement('span');
    metodo.className = 'metodo';
    metodo.textContent = item.metodo;
    const caminho = document.createElement('span');
    caminho.className = 'caminho';
    caminho.textContent = item.caminho;
    const hora = document.createElement('span');
    hora.className = 'hora';
    hora.textContent = item.hora.toLocaleTimeString('pt-BR');
    const status = document.createElement('span');
    status.className = 'status';
    status.textContent = String(item.status);
    topo.append(metodo, caminho, hora, status);
    const corpo = document.createElement('pre');
    corpo.textContent = typeof item.dados === 'string' ? item.dados : JSON.stringify(item.dados, null, 2);
    li.append(topo, corpo);
    lista.appendChild(li);
  });
}

const ROTULOS_CAMPO = {
  nome: 'Nome', perfil: 'Perfil', cpf: 'CPF', cnh_numero: 'Numero da CNH',
  cnh_categoria: 'Categoria da CNH', cnh_validade: 'Validade da CNH',
  telefone: 'Telefone', placa: 'Placa', renavam: 'Renavam', marca: 'Marca',
  modelo: 'Modelo', cor: 'Cor', tipo: 'Tipo', hodometro_atual: 'Hodometro',
  hodometro_saida: 'Hodometro de saida', hodometro_retorno: 'Hodometro de retorno',
  litros: 'Litros', valor_total: 'Valor total', veiculo_id: 'Veiculo',
  movimentacao_id: 'Movimentacao', descricao: 'Descricao', status: 'Status',
  emissao: 'Emissao', validade: 'Validade', preco: 'Preco', momento: 'Momento',
  ocorrencia_id: 'Ocorrencia', observacao: 'Observacao', numero: 'Numero',
  abastecido_em: 'Data do abastecimento',
};

function limparMotivo(motivo) {
  return String(motivo || '').replace(/^Value error,\s*/i, '').trim();
}

function mensagemDeErro(dados, resposta) {
  if (dados && typeof dados === 'object') {
    if (typeof dados.detalhe === 'string' && dados.detalhe) return dados.detalhe;
    if (typeof dados.detail === 'string' && dados.detail) return dados.detail;
    if (Array.isArray(dados.detail)) {
      const partes = dados.detail.map((item) => {
        const local = (item.loc || []).filter((parte) => parte !== 'body');
        const chave = String(local[local.length - 1] || '');
        const rotulo = ROTULOS_CAMPO[chave] || chave;
        const bruto = String(item.msg || '');
        if (/field required/i.test(bruto)) return rotulo ? `${rotulo}: campo obrigatorio` : 'Campo obrigatorio nao informado.';
        if (/input should be a valid/i.test(bruto)) return rotulo ? `${rotulo}: valor invalido` : 'Valor invalido.';
        return limparMotivo(bruto) || 'Valor invalido.';
      });
      return partes.join(' | ');
    }
  }
  return `Falha na solicitacao (${resposta.status}).`;
}

function avisarErro(mensagem) {
  if (!mensagem) return;
  let aviso = document.querySelector('.aviso-erro');
  if (!aviso) {
    aviso = document.createElement('div');
    aviso.className = 'aviso-erro';
    aviso.setAttribute('role', 'alert');
    aviso.style.cssText = [
      'position:fixed', 'top:12px', 'left:50%', 'transform:translateX(-50%)',
      'z-index:9999', 'max-width:min(92vw,560px)', 'display:flex', 'gap:12px',
      'align-items:flex-start', 'background:#7f1d1d', 'color:#ffffff',
      'padding:12px 14px', 'border-radius:10px', 'box-shadow:0 10px 24px rgba(0,0,0,0.35)',
      'font:600 14px/1.45 system-ui,-apple-system,sans-serif',
    ].join(';');
    const textoAviso = document.createElement('span');
    const fechar = document.createElement('button');
    fechar.type = 'button';
    fechar.textContent = 'x';
    fechar.setAttribute('aria-label', 'Fechar aviso');
    fechar.style.cssText = 'background:none;border:none;color:#fecaca;font-size:18px;line-height:1;cursor:pointer;padding:0;';
    fechar.addEventListener('click', () => aviso.remove());
    aviso.append(textoAviso, fechar);
    document.body.appendChild(aviso);
  }
  aviso.querySelector('span').textContent = mensagem;
  clearTimeout(avisarErro.cronometro);
  avisarErro.cronometro = setTimeout(() => aviso.remove(), 8000);
}

async function requisitar(metodo, caminho, corpo) {
  const cabecalhos = { 'X-Codigo-Acesso': estado.codigo };
  let carga;
  if (corpo instanceof FormData) {
    carga = corpo;
  } else if (corpo !== undefined && corpo !== null) {
    cabecalhos['Content-Type'] = 'application/json';
    carga = JSON.stringify(corpo);
  }
  const resposta = await fetch(`${API}${caminho}`, { method: metodo, headers: cabecalhos, body: carga });
  const tipo = resposta.headers.get('content-type') || '';
  const dados = tipo.includes('application/json') ? await resposta.json() : await resposta.text();
  registrar(metodo, caminho, resposta.status, dados);
  if (!resposta.ok) {
    throw new Error(mensagemDeErro(dados, resposta));
  }
  return dados;
}

function linha(valores) {
  const tr = document.createElement('tr');
  valores.forEach((valor) => {
    const td = document.createElement('td');
    if (valor instanceof Node) td.appendChild(valor);
    else td.textContent = texto(valor);
    tr.appendChild(td);
  });
  return tr;
}

function rotularTabela(tabela) {
  if (!tabela) return;
  const cabecalhos = $$('thead th', tabela).map((th) => th.textContent.trim());
  $$('tbody tr', tabela).forEach((tr) => {
    const celulas = $$('td', tr);
    celulas.forEach((td, indice) => {
      if (cabecalhos[indice]) td.dataset.rotulo = cabecalhos[indice];
    });
    const preenchidas = celulas.filter((td) => {
      const conteudo = td.textContent.trim();
      return conteudo !== '' && conteudo !== '-';
    });
    if (celulas.length > 1 && preenchidas.length === 1) {
      tr.classList.add('vazia');
      preenchidas[0].classList.add('mensagem');
    }
  });
}

function observarTabelas() {
  const corpos = $$('.tabela tbody');
  corpos.forEach((corpo) => rotularTabela(corpo.closest('table')));
  if (typeof MutationObserver === 'undefined') return;
  const observador = new MutationObserver((registros) => {
    registros.forEach((registro) => {
      const tabela = registro.target.closest('table');
      if (tabela) rotularTabela(tabela);
    });
  });
  corpos.forEach((corpo) => observador.observe(corpo, { childList: true }));
}

function celulaAcoes(botoes) {
  const td = document.createElement('td');
  td.className = 'acoes';
  botoes.forEach((definicao) => {
    if (definicao.acao && !pode(definicao.acao)) return;
    const botao = document.createElement('button');
    botao.type = 'button';
    botao.className = 'secundario';
    botao.textContent = definicao.rotulo;
    botao.addEventListener('click', definicao.aoClicar);
    td.appendChild(botao);
  });
  if (!td.children.length) td.textContent = '-';
  return td;
}

function renderPaginacao(chave, carregar) {
  const alvo = $(`#paginacao-${chave}`);
  if (!alvo) return;
  const dados = estado[chave];
  const paginas = Math.max(1, Math.ceil(dados.total / dados.tamanho));
  alvo.innerHTML = '';
  const anterior = document.createElement('button');
  anterior.type = 'button';
  anterior.className = 'secundario';
  anterior.textContent = 'Anterior';
  anterior.disabled = dados.pagina <= 1;
  anterior.addEventListener('click', () => carregar(dados.pagina - 1));
  const proxima = document.createElement('button');
  proxima.type = 'button';
  proxima.className = 'secundario';
  proxima.textContent = 'Proxima';
  proxima.disabled = dados.pagina >= paginas;
  proxima.addEventListener('click', () => carregar(dados.pagina + 1));
  const resumo = document.createElement('span');
  resumo.textContent = `pagina ${dados.pagina} de ${paginas} - ${dados.total} registro(s)`;
  alvo.append(anterior, resumo, proxima);
}

function preencherSelects() {
  $$('[data-select-veiculo]').forEach((select) => {
    const atual = select.value;
    select.innerHTML = 'selecione';
    estado.veiculos.todos.forEach((veiculo) => {
      const opcao = document.createElement('option');
      opcao.value = String(veiculo.id);
      opcao.textContent = `${veiculo.placa} - ${veiculo.marca} ${veiculo.modelo}`;
      select.appendChild(opcao);
    });
    if (atual) select.value = atual;
  });
}

async function carregarVeiculosSelect() {
  try {
    const dados = await requisitar('GET', '/veiculos?tamanho=100');
    estado.veiculos.todos = dados.itens;
    preencherSelects();
  } catch (erro) {
    console.warn('Falha ao carregar veiculos para os selects:', erro.message);
  }
}

async function carregarVeiculos(pagina = 1) {
  const filtros = new URLSearchParams({ pagina: String(pagina), tamanho: String(estado.veiculos.tamanho) });
  const status = $('#filtro-veiculo-status').value;
  const ativo = $('#filtro-veiculo-ativo').value;
  const placa = $('#filtro-veiculo-placa').value.trim();
  if (status) filtros.set('status', status);
  if (ativo) filtros.set('ativo', ativo);
  if (placa) filtros.set('placa', placa);
  const dados = await requisitar('GET', `/veiculos?${filtros.toString()}`);
  estado.veiculos.itens = dados.itens;
  estado.veiculos.pagina = dados.pagina;
  estado.veiculos.total = dados.total;
  renderVeiculos();
  renderPaginacao('veiculos', carregarVeiculos);
}

function renderVeiculos() {
  const corpo = $('#corpo-veiculos');
  corpo.innerHTML = '';
  if (!estado.veiculos.itens.length) {
    corpo.appendChild(linha(['-', 'nenhum veiculo', '-', '-', '-', '-', '-', '-']));
    return;
  }
  estado.veiculos.itens.forEach((veiculo) => {
    const acoes = celulaAcoes([
      {
        rotulo: 'Hodometro',
        acao: 'criarVeiculo',
        aoClicar: async () => {
          const valor = await abrirModal({
            titulo: `Hodometro de ${veiculo.placa}`,
            rotulo: 'Novo hodometro (km)',
            valor: veiculo.hodometro_atual,
            tipo: 'number',
            confirmar: 'Salvar',
            validar: validarInteiro,
          });
          if (valor === null) return;
          try {
            await requisitar('PATCH', `/veiculos/${veiculo.id}`, { hodometro_atual: Number(valor) });
            await carregarVeiculos(estado.veiculos.pagina);
            await carregarVeiculosSelect();
          } catch (erro) {
            avisarErro(erro.message);
          }
        },
      },
      {
        rotulo: 'Historico',
        acao: 'historicoVeiculo',
        aoClicar: () => abrirHistoricoHodometro(veiculo),
      },
      {
        rotulo: 'Inativar',
        acao: 'inativarVeiculo',
        aoClicar: async () => {
          const confirmado = await abrirModal({
            titulo: 'Inativar veiculo',
            texto: `O veiculo ${veiculo.placa} deixara de ficar disponivel para novas solicitacoes.`,
            confirmar: 'Inativar',
          });
          if (confirmado === null) return;
          try {
            await requisitar('DELETE', `/veiculos/${veiculo.id}`);
            await carregarVeiculos(estado.veiculos.pagina);
            await carregarVeiculosSelect();
          } catch (erro) {
            avisarErro(erro.message);
          }
        },
      },
    ]);
    corpo.appendChild(linha([
      veiculo.id,
      veiculo.placa,
      `${veiculo.marca} ${veiculo.modelo}`,
      veiculo.ano_modelo || veiculo.ano_fabricacao || '-',
      veiculo.hodometro_atual,
      selo(veiculo.status),
      veiculo.ativo ? 'sim' : 'nao',
      acoes,
    ]));
  });
}

async function abrirHistoricoHodometro(veiculo) {
  const dialogo = document.createElement('dialog');
  dialogo.className = 'modal';
  dialogo.innerHTML = [
    '<div class="modal-cartao">',
    `<h2 class="modal-titulo">Hodometro de ${veiculo.placa}</h2>`,
    '<p class="modal-texto"></p>',
    '<div class="modal-historico"></div>',
    '<div class="modal-acoes"><button type="button" class="secundario modal-cancelar">Fechar</button></div>',
    '</div>',
  ].join('');
  document.body.appendChild(dialogo);

  const fechar = () => dialogo.remove();
  $('.modal-cancelar', dialogo).addEventListener('click', fechar);
  dialogo.addEventListener('cancel', (evento) => {
    evento.preventDefault();
    fechar();
  });
  dialogo.addEventListener('click', (evento) => {
    if (evento.target === dialogo) fechar();
  });
  dialogo.showModal();

  const alvo = $('.modal-historico', dialogo);
  alvo.style.cssText = 'max-height:50vh;overflow:auto;';
  alvo.textContent = 'Carregando...';

  try {
    const dados = await requisitar('GET', `/veiculos/${veiculo.id}/hodometro`);
    $('.modal-texto', dialogo).textContent = `Hodometro atual: ${dados.hodometro_atual} km`;
    const ROTULO_ORIGEM = { saida: 'Saida', retorno: 'Retorno', abastecimento: 'Abastecimento', ajuste: 'Ajuste', cadastro: 'Cadastro' };
    const tabela = document.createElement('table');
    tabela.className = 'tabela';
    tabela.innerHTML = '<thead><tr><th>Quando</th><th>Origem</th><th>Km</th><th>Referencia</th></tr></thead>';
    const corpo = document.createElement('tbody');
    if (!dados.leituras.length) {
      corpo.appendChild(linha(['-', 'nenhuma leitura', '-', '-']));
    } else {
      dados.leituras.forEach((leitura) => {
        corpo.appendChild(linha([
          dataHora(leitura.momento),
          ROTULO_ORIGEM[leitura.origem] || leitura.origem,
          leitura.valor,
          `#${leitura.referencia_id}`,
        ]));
      });
    }
    tabela.appendChild(corpo);
    alvo.innerHTML = '';
    alvo.appendChild(tabela);
  } catch (erro) {
    alvo.textContent = '';
    avisarErro(erro.message);
  }
}

async function carregarMovimentacoes(pagina = 1) {
  const filtros = new URLSearchParams({ pagina: String(pagina), tamanho: String(estado.movimentacoes.tamanho) });
  const status = $('#filtro-movimentacao-status').value;
  const atrasada = $('#filtro-movimentacao-atrasada').value;
  if (status) filtros.set('status', status);
  if (atrasada) filtros.set('atrasada', atrasada);
  const dados = await requisitar('GET', `/movimentacoes?${filtros.toString()}`);
  estado.movimentacoes.itens = dados.itens;
  estado.movimentacoes.pagina = dados.pagina;
  estado.movimentacoes.total = dados.total;
  renderMovimentacoes();
  renderPaginacao('movimentacoes', carregarMovimentacoes);
  carregarDestaqueMovimentacoes().catch((erro) => avisarErro(erro.message));
}

function acoesMovimentacao(movimentacao) {
  if (movimentacao.status === 'pendente') {
    const botoes = [
      {
        rotulo: 'Aprovar',
        acao: 'aprovar',
        aoClicar: async () => {
          const confirmado = await abrirModal({
            titulo: 'Aprovar solicitacao',
            texto: `Aprovar o pedido #${movimentacao.id} do veiculo ${movimentacao.veiculo_placa || movimentacao.veiculo_id}? O veiculo fica vinculado ao solicitante.`,
            confirmar: 'Aprovar',
            cancelar: 'Voltar',
          });
          if (confirmado === null) return;
          try {
            await requisitar('POST', `/movimentacoes/${movimentacao.id}/aprovar`);
            await carregarMovimentacoes(estado.movimentacoes.pagina);
            await carregarVeiculos(estado.veiculos.pagina);
          } catch (erro) {
            avisarErro(erro.message);
          }
        },
      },
      {
        rotulo: 'Recusar',
        acao: 'recusar',
        aoClicar: async () => {
          const confirmado = await abrirModal({
            titulo: 'Recusar solicitacao',
            texto: `Recusar a solicitacao #${movimentacao.id}? O veiculo segue disponivel para outras solicitacoes.`,
            confirmar: 'Recusar',
            cancelar: 'Voltar',
          });
          if (confirmado === null) return;
          try {
            await requisitar('POST', `/movimentacoes/${movimentacao.id}/recusar`);
            await carregarMovimentacoes(estado.movimentacoes.pagina);
          } catch (erro) {
            avisarErro(erro.message);
          }
        },
      },
    ];
    if (estado.sessao && (estado.sessao.perfil === 'solicitante' || estado.sessao.perfil === 'administrador')) {
      botoes.push({
        rotulo: 'Cancelar',
        acao: 'cancelar',
        aoClicar: async () => {
          const confirmado = await abrirModal({
            titulo: 'Cancelar solicitacao',
            texto: `Cancelar a solicitacao ${movimentacao.id}?`,
            confirmar: 'Cancelar solicitacao',
            cancelar: 'Voltar',
          });
          if (confirmado === null) return;
          try {
            await requisitar('POST', `/movimentacoes/${movimentacao.id}/cancelar`);
            await carregarMovimentacoes(estado.movimentacoes.pagina);
          } catch (erro) {
            avisarErro(erro.message);
          }
        },
      });
    }
    return botoes;
  }
  if (movimentacao.status === 'aprovada') {
    return [
      {
        rotulo: 'Hodometro inicial',
        acao: 'iniciarViagem',
        aoClicar: async () => {
          const valor = await abrirModal({
            titulo: `Iniciar viagem - movimentacao #${movimentacao.id}`,
            rotulo: 'Hodometro inicial (km atual do veiculo)',
            tipo: 'number',
            confirmar: 'Iniciar viagem',
            validar: validarInteiro,
          });
          if (valor === null) return;
          try {
            await requisitar('POST', `/movimentacoes/${movimentacao.id}/iniciar`, { hodometro_inicial: Number(valor) });
            await carregarMovimentacoes(estado.movimentacoes.pagina);
            await carregarVeiculos(estado.veiculos.pagina);
          } catch (erro) {
            avisarErro(erro.message);
          }
        },
      },
    ];
  }
  if (movimentacao.status === 'ativo') {
    return [
      {
        rotulo: 'Encerrar',
        acao: 'encerrarViagem',
        aoClicar: async () => {
          const valor = await abrirModal({
            titulo: `Encerrar viagem - movimentacao #${movimentacao.id}`,
            rotulo: 'Hodometro final (km na devolucao)',
            tipo: 'number',
            confirmar: 'Encerrar viagem',
            validar: validarInteiro,
          });
          if (valor === null) return;
          try {
            await requisitar('POST', `/movimentacoes/${movimentacao.id}/encerrar`, { hodometro_retorno: Number(valor) });
            await carregarMovimentacoes(estado.movimentacoes.pagina);
            await carregarVeiculos(estado.veiculos.pagina);
          } catch (erro) {
            avisarErro(erro.message);
          }
        },
      },
    ];
  }
  if (movimentacao.status === 'aguardando_entrega') {
    return [
      {
        rotulo: 'Entregue',
        acao: 'confirmarEntrega',
        aoClicar: async () => {
          const confirmado = await abrirModal({
            titulo: 'Confirmar entrega',
            texto: `Confirmar a entrega do veiculo ${movimentacao.veiculo_placa || movimentacao.veiculo_id} na portaria? Ele volta a ficar disponivel.`,
            confirmar: 'Entregue',
            cancelar: 'Voltar',
          });
          if (confirmado === null) return;
          try {
            await requisitar('POST', `/movimentacoes/${movimentacao.id}/confirmar-entrega`);
            await carregarMovimentacoes(estado.movimentacoes.pagina);
            await carregarVeiculos(estado.veiculos.pagina);
          } catch (erro) {
            avisarErro(erro.message);
          }
        },
      },
    ];
  }
  if (movimentacao.tem_anotacao) {
    return [
      {
        rotulo: 'Anotacao',
        acao: 'verAnotacao',
        aoClicar: () => abrirAnotacoes(movimentacao),
      },
    ];
  }
  if (movimentacao.status === 'recusada') {
    return [
      {
        rotulo: 'Anotar',
        acao: 'anotar',
        aoClicar: () => escolherMotivoRecusa(movimentacao),
      },
    ];
  }
  return [];
}

const MOTIVOS_RECUSA = [
  'Carro indisponivel',
  'Carro nao liberado pelo gestor',
  'Carro em manutencao',
];

function escolherMotivoRecusa(movimentacao) {
  const dialogo = document.createElement('dialog');
  dialogo.className = 'modal';
  dialogo.innerHTML = [
    '<div class="modal-cartao">',
    `<h2 class="modal-titulo">Motivo da recusa - #${movimentacao.id}</h2>`,
    '<p class="modal-texto">Escolha o motivo pre-definido da recusa.</p>',
    '<div class="modal-motivos"></div>',
    '<div class="modal-acoes"><button type="button" class="secundario modal-cancelar">Cancelar</button></div>',
    '</div>',
  ].join('');
  document.body.appendChild(dialogo);

  const fechar = () => dialogo.remove();
  $('.modal-cancelar', dialogo).addEventListener('click', fechar);
  dialogo.addEventListener('click', (evento) => {
    if (evento.target === dialogo) fechar();
  });
  dialogo.showModal();

  const acoes = $('.modal-motivos', dialogo);
  acoes.style.cssText = 'display:flex;flex-direction:column;gap:8px;';
  MOTIVOS_RECUSA.forEach((motivo) => {
    const botao = document.createElement('button');
    botao.type = 'button';
    botao.textContent = motivo;
    botao.addEventListener('click', async () => {
      try {
        await requisitar('POST', `/movimentacoes/${movimentacao.id}/anotacoes`, { texto: motivo });
        fechar();
        await carregarMovimentacoes(estado.movimentacoes.pagina);
      } catch (erro) {
        fechar();
        avisarErro(erro.message);
      }
    });
    acoes.appendChild(botao);
  });
}

async function abrirAnotacoes(movimentacao) {
  const dialogo = document.createElement('dialog');
  dialogo.className = 'modal';
  dialogo.innerHTML = [
    '<div class="modal-cartao">',
    `<h2 class="modal-titulo">Anotacao - movimentacao #${movimentacao.id}</h2>`,
    '<p class="modal-texto">Motivo registrado pela portaria.</p>',
    '<div class="modal-historico"></div>',
    '<div class="modal-acoes"><button type="button" class="secundario modal-cancelar">Fechar</button></div>',
    '</div>',
  ].join('');
  document.body.appendChild(dialogo);

  const fechar = () => dialogo.remove();
  $('.modal-cancelar', dialogo).addEventListener('click', fechar);
  dialogo.addEventListener('cancel', (evento) => {
    evento.preventDefault();
    fechar();
  });
  dialogo.addEventListener('click', (evento) => {
    if (evento.target === dialogo) fechar();
  });
  dialogo.showModal();

  const alvo = $('.modal-historico', dialogo);
  alvo.style.cssText = 'max-height:50vh;overflow:auto;';
  alvo.textContent = 'Carregando...';

  try {
    const anotacoes = await requisitar('GET', `/movimentacoes/${movimentacao.id}/anotacoes`);
    alvo.innerHTML = '';
    if (!anotacoes.length) {
      alvo.textContent = 'Nenhuma anotacao registrada.';
    }
    anotacoes.forEach((anotacao) => {
      const item = document.createElement('p');
      item.className = 'modal-texto';
      item.textContent = `[${dataHora(anotacao.criado_em)}] ${anotacao.usuario_nome || 'Portaria'}: ${anotacao.texto}`;
      alvo.appendChild(item);
    });
  } catch (erro) {
    alvo.textContent = '';
    avisarErro(erro.message);
  }
}

function acoesComDestino(movimentacao) {
  const botoes = acoesMovimentacao(movimentacao);
  const viagemEncerrada =
    movimentacao.status === 'entregue' || movimentacao.status === 'encerrada';
  if (viagemEncerrada) {
    botoes.push({
      rotulo: 'Destino',
      acao: 'verDestino',
      aoClicar: () => abrirDestino(movimentacao),
    });
  }
  return botoes;
}

async function abrirDestino(movimentacao) {
  const lista = Array.isArray(movimentacao.destinos)
    ? movimentacao.destinos.filter(Boolean)
    : [];
  const texto = lista.length
    ? lista.join(' | ')
    : 'Nenhum destino informado nesta solicitacao.';
  try {
    await abrirModal({
      titulo: `Destino - movimentacao #${movimentacao.id}`,
      texto,
      confirmar: 'Fechar',
    });
  } catch (erro) {
    window.alert(`Destino - movimentacao #${movimentacao.id}\n${texto}`);
  }
}

function ocultarVincularOcorrencia() {
  const ehSolicitante = !!(estado.sessao && estado.sessao.perfil === 'solicitante');
  const campo = document.getElementById('ocorrencia-movimentacao');
  if (!campo) return;
  const alvo = campo.closest('label') || campo;
  alvo.hidden = ehSolicitante;
}

function renderMovimentacoes() {
  const corpo = $('#corpo-movimentacoes');
  corpo.innerHTML = '';
  if (!estado.movimentacoes.itens.length) {
    corpo.appendChild(linha(['-', 'nenhuma movimentacao', '-', '-', '-', '-', '-', '-', '-', '-']));
    return;
  }
  estado.movimentacoes.itens.forEach((movimentacao) => {
    const acoes = celulaAcoes(acoesComDestino(movimentacao));
    corpo.appendChild(linha([
      movimentacao.id,
      movimentacao.veiculo_placa || movimentacao.veiculo_id,
      movimentacao.veiculo_marca_modelo || '-',
      movimentacao.motorista_nome || movimentacao.motorista_id,
      selo(movimentacao.status),
      dataHora(movimentacao.solicitada_em),
      movimentacao.hodometro_saida === null ? '-' : movimentacao.hodometro_saida,
      movimentacao.hodometro_retorno === null ? '-' : movimentacao.hodometro_retorno,
      horaRetorno(movimentacao),
      acoes,
    ]));
  });
}

const STATUS_DESTAQUE = ['pendente', 'aprovada', 'ativo', 'aguardando_entrega'];

async function carregarDestaqueMovimentacoes() {
  const cartao = $('#destaque-movimentacoes');
  const corpo = $('#corpo-destaque-mov');
  const contagem = $('#destaque-mov-contagem');
  if (!cartao || !corpo) return;
  const respostas = await Promise.all(
    STATUS_DESTAQUE.map((situacao) =>
      requisitar('GET', '/movimentacoes?status=' + situacao + '&pagina=1&tamanho=100').catch(() => null)
    )
  );
  const itens = respostas.filter(Boolean).flatMap((dados) => (dados && dados.itens) || []);
  itens.sort((a, b) => b.id - a.id);
  cartao.hidden = itens.length === 0;
  if (!itens.length) {
    if (contagem) contagem.innerHTML = '';
    corpo.innerHTML = '';
    return;
  }
  if (contagem) {
    contagem.innerHTML = '';
    STATUS_DESTAQUE.forEach((situacao) => {
      const qtd = itens.filter((item) => item.status === situacao).length;
      if (!qtd) return;
      const pildora = document.createElement('span');
      pildora.className = 'destaque-item ' + situacao;
      pildora.textContent = qtd + ' ' + situacao.replace(/_/g, ' ');
      contagem.appendChild(pildora);
    });
  }
  corpo.innerHTML = '';
  itens.forEach((movimentacao) => {
    corpo.appendChild(linha([
      movimentacao.id,
      movimentacao.veiculo_placa || movimentacao.veiculo_id,
      movimentacao.motorista_nome || movimentacao.motorista_id,
      selo(movimentacao.status),
      dataHora(movimentacao.solicitada_em),
      movimentacao.destinos && movimentacao.destinos.length
        ? movimentacao.destinos.join(', ')
        : '-',
      celulaAcoes(acoesComDestino(movimentacao))
    ]));
  });
}

async function carregarVistorias() {
  const campo = $('#vistoria-movimentacao');
  const id = Number(campo.value);
  if (!Number.isInteger(id) || id < 1) {
    window.alert('Informe o id da movimentacao.');
    return;
  }
  const dados = await requisitar('GET', `/movimentacoes/${id}/vistorias`);
  estado.vistorias.movimentacaoId = id;
  estado.vistorias.itens = dados;
  renderVistorias();
}

function renderVistorias() {
  const corpo = $('#corpo-vistorias');
  corpo.innerHTML = '';
  if (!estado.vistorias.itens.length) {
    corpo.appendChild(linha(['-', 'nenhuma vistoria', '-', '-', '-', '-', '-', '-']));
    return;
  }
  estado.vistorias.itens.forEach((vistoria) => {
    const tanque = vistoria.tanque_cheio ? 'cheio' : String(vistoria.fracao_tanque || '-').replace('_', '/');
    corpo.appendChild(linha([
      vistoria.id,
      vistoria.momento,
      vistoria.pneus_ok ? 'ok' : 'nao',
      vistoria.luzes_ok ? 'ok' : 'nao',
      vistoria.fluidos_ok ? 'ok' : 'nao',
      vistoria.tem_avarias ? vistoria.avarias_descricao || 'sim' : 'nao',
      tanque,
      dataHora(vistoria.criado_em),
    ]));
  });
}

async function carregarAbastecimentos(pagina = 1) {
  const filtros = new URLSearchParams({ pagina: String(pagina), tamanho: String(estado.abastecimentos.tamanho) });
  const veiculo = $('#filtro-abastecimento-veiculo').value;
  if (veiculo) filtros.set('veiculo_id', veiculo);
  const dados = await requisitar('GET', `/abastecimentos?${filtros.toString()}`);
  estado.abastecimentos.itens = dados.itens;
  estado.abastecimentos.pagina = dados.pagina;
  estado.abastecimentos.total = dados.total;
  renderAbastecimentos();
  renderPaginacao('abastecimentos', carregarAbastecimentos);
}

function renderAbastecimentos() {
  const corpo = $('#corpo-abastecimentos');
  corpo.innerHTML = '';
  if (!estado.abastecimentos.itens.length) {
    corpo.appendChild(linha(['-', 'nenhum abastecimento', '-', '-', '-', '-', '-']));
    return;
  }
  estado.abastecimentos.itens.forEach((item) => {
    corpo.appendChild(linha([
      item.id,
      item.veiculo_id,
      item.litros,
      moeda(item.valor_total),
      item.hodometro,
      dataHora(item.abastecido_em),
    ]));
  });
}

async function carregarOcorrencias(pagina = 1) {
  const filtros = new URLSearchParams({ pagina: String(pagina), tamanho: String(estado.ocorrencias.tamanho) });
  const tipo = $('#filtro-ocorrencia-tipo').value;
  const status = $('#filtro-ocorrencia-status').value;
  if (tipo) filtros.set('tipo', tipo);
  if (status) filtros.set('status', status);
  const dados = await requisitar('GET', `/ocorrencias?${filtros.toString()}`);
  estado.ocorrencias.itens = dados.itens;
  estado.ocorrencias.pagina = dados.pagina;
  estado.ocorrencias.total = dados.total;
  renderOcorrencias();
  renderPaginacao('ocorrencias', carregarOcorrencias);
}

const ROTULOS_TIPO_OCORRENCIA = {
  arranhao: 'Arranhao',
  batida_leve: 'Batida leve',
  batida_grave: 'Batida grave',
  outro: 'Outros',
};

function rotuloTipoOcorrencia(tipo) {
  return ROTULOS_TIPO_OCORRENCIA[tipo] || texto(tipo);
}

function renderOcorrencias() {
  const corpo = $('#corpo-ocorrencias');
  corpo.innerHTML = '';
  if (!estado.ocorrencias.itens.length) {
    corpo.appendChild(linha(['-', 'nenhuma ocorrencia', '-', '-', '-', '-', '-', '-']));
    return;
  }
  estado.ocorrencias.itens.forEach((ocorrencia) => {
    const acoes = celulaAcoes([
      {
        rotulo: 'Detalhe',
        aoClicar: () => abrirOcorrencia(ocorrencia.id),
      },
    ]);
    corpo.appendChild(linha([
      ocorrencia.id,
      ocorrencia.veiculo_placa || ocorrencia.veiculo_id,
      ocorrencia.veiculo_marca_modelo || '-',
      rotuloTipoOcorrencia(ocorrencia.tipo),
      selo(ocorrencia.status),
      ocorrencia.movimentacao_id === null ? '-' : ocorrencia.movimentacao_id,
      dataHora(ocorrencia.registrada_em),
      acoes,
    ]));
  });
}

function abrirDetalheOcorrencia(id) {
  const painel = $('#ocorrencia-detalhe');
  $('#ocorrencia-detalhe-id').textContent = `#${id}`;
  if (suportaDialogo()) {
    let dialogo = $('#dialogo-ocorrencia');
    if (!dialogo) {
      dialogo = document.createElement('dialog');
      dialogo.id = 'dialogo-ocorrencia';
      dialogo.className = 'modal';
      dialogo.style.width = 'min(900px, calc(100vw - 2rem))';
      dialogo.addEventListener('click', (evento) => {
        if (evento.target === dialogo) dialogo.close();
      });
      const fechar = document.createElement('button');
      fechar.type = 'button';
      fechar.className = 'secundario';
      fechar.textContent = 'Fechar';
      fechar.addEventListener('click', () => dialogo.close());
      painel.appendChild(fechar);
      dialogo.appendChild(painel);
      document.body.appendChild(dialogo);
    }
    painel.hidden = false;
    if (!dialogo.open) dialogo.showModal();
    return;
  }
  painel.hidden = false;
  revelar(painel);
}

async function abrirOcorrencia(id) {
  estado.ocorrencias.selecionada = id;
  abrirDetalheOcorrencia(id);
  ocultarVincularOcorrencia();
  $('#ocorrencia-movimentacao').value = '';
  await listarAnexosOcorrencia();
}

async function listarAnexosOcorrencia() {
  const lista = $('#lista-anexos-ocorrencia');
  lista.innerHTML = '';
  if (!estado.ocorrencias.selecionada) return;
  try {
    const anexos = await requisitar('GET', `/ocorrencias/${estado.ocorrencias.selecionada}/anexos`);
    if (!anexos.length) {
      const vazio = document.createElement('li');
      vazio.className = 'vazio';
      vazio.textContent = 'nenhum anexo';
      lista.appendChild(vazio);
      return;
    }
    anexos.forEach((anexo) => {
      const li = document.createElement('li');
      li.className = 'registro ok';
      li.textContent = `${anexo.nome_arquivo} - ${dataHora(anexo.criado_em)}`;
      lista.appendChild(li);
    });
  } catch (erro) {
    const li = document.createElement('li');
    li.className = 'registro erro';
    li.textContent = erro.message;
    lista.appendChild(li);
  }
}

async function carregarManutencoes(pagina = 1) {
  const filtros = new URLSearchParams({ pagina: String(pagina), tamanho: String(estado.manutencoes.tamanho) });
  const status = $('#filtro-manutencao-status').value;
  if (status) filtros.set('status', status);
  const dados = await requisitar('GET', `/manutencoes?${filtros.toString()}`);
  estado.manutencoes.itens = dados.itens;
  estado.manutencoes.pagina = dados.pagina;
  estado.manutencoes.total = dados.total;
  renderManutencoes();
  renderPaginacao('manutencoes', carregarManutencoes);
}

function renderManutencoes() {
  const corpo = $('#corpo-manutencoes');
  corpo.innerHTML = '';
  if (!estado.manutencoes.itens.length) {
    corpo.appendChild(linha(['-', 'nenhuma ordem', '-', '-', '-', '-', '-']));
    return;
  }
  estado.manutencoes.itens.forEach((ordem) => {
    const acoes = celulaAcoes([
      {
        rotulo: 'Detalhe',
        acao: 'manutencao',
        aoClicar: () => abrirManutencao(ordem.id),
      },
    ]);
    corpo.appendChild(linha([
      ordem.id,
      ordem.veiculo_id,
      ordem.veiculo_modelo || '-',
      selo(ordem.status),
      moeda(ordem.valor_total),
      dataHora(ordem.aberta_em),
      acoes,
    ]));
  });
}

function abrirDetalheManutencao(id) {
  const painel = $('#manutencao-detalhe');
  $('#manutencao-detalhe-id').textContent = `#${id}`;
  if (suportaDialogo()) {
    let dialogo = $('#dialogo-manutencao');
    if (!dialogo) {
      dialogo = document.createElement('dialog');
      dialogo.id = 'dialogo-manutencao';
      dialogo.className = 'modal';
      dialogo.style.width = 'min(900px, calc(100vw - 2rem))';
      dialogo.addEventListener('click', (evento) => {
        if (evento.target === dialogo) dialogo.close();
      });
      const fechar = document.createElement('button');
      fechar.type = 'button';
      fechar.className = 'secundario';
      fechar.textContent = 'Fechar';
      fechar.addEventListener('click', () => dialogo.close());
      painel.appendChild(fechar);
      dialogo.appendChild(painel);
      document.body.appendChild(dialogo);
    }
    painel.hidden = false;
    if (!dialogo.open) dialogo.showModal();
    return;
  }
  painel.hidden = false;
  revelar(painel);
}

async function abrirManutencao(id) {
  estado.manutencoes.selecionada = id;
  abrirDetalheManutencao(id);
  await listarItens();
  await listarAnexosManutencao();
}

async function listarItens() {
  const corpo = $('#corpo-itens');
  corpo.innerHTML = '';
  if (!estado.manutencoes.selecionada) return;
  try {
    const itens = await requisitar('GET', `/manutencoes/${estado.manutencoes.selecionada}/itens`);
    if (!itens.length) {
      corpo.appendChild(linha(['-', '-', 'nenhum item', '-', '-']));
      return;
    }
    itens.forEach((item) => {
      const acoes = celulaAcoes([
        {
          rotulo: 'Remover',
          acao: 'manutencao',
          aoClicar: async () => {
            const confirmado = await abrirModal({
              titulo: 'Remover item',
              texto: `Remover o item ${item.id} desta ordem?`,
              confirmar: 'Remover',
            });
            if (confirmado === null) return;
            try {
              await requisitar('DELETE', `/manutencoes/${estado.manutencoes.selecionada}/itens/${item.id}`);
              await listarItens();
              await carregarManutencoes(estado.manutencoes.pagina);
            } catch (erro) {
              avisarErro(erro.message);
            }
          },
        },
      ]);
      corpo.appendChild(linha([item.id, item.tipo, item.descricao, moeda(item.preco), acoes]));
    });
  } catch (erro) {
    corpo.appendChild(linha(['-', '-', erro.message, '-', '-']));
  }
}

async function listarAnexosManutencao() {
  const lista = $('#lista-anexos-manutencao');
  lista.innerHTML = '';
  if (!estado.manutencoes.selecionada) return;
  try {
    const anexos = await requisitar('GET', `/manutencoes/${estado.manutencoes.selecionada}/anexos`);
    if (!anexos.length) {
      const vazio = document.createElement('li');
      vazio.className = 'vazio';
      vazio.textContent = 'nenhum anexo';
      lista.appendChild(vazio);
      return;
    }
    anexos.forEach((anexo) => {
      const li = document.createElement('li');
      li.className = 'registro ok';
      li.textContent = `${anexo.nome_arquivo} - ${dataHora(anexo.criado_em)}`;
      lista.appendChild(li);
    });
  } catch (erro) {
    const li = document.createElement('li');
    li.className = 'registro erro';
    li.textContent = erro.message;
    lista.appendChild(li);
  }
}

function ativarAba(nome) {
  estado.aba = nome;
  $$('.aba').forEach((botao) => botao.classList.toggle('ativa', botao.dataset.aba === nome));
  $$('.painel').forEach((painel) => painel.classList.toggle('ativo', painel.id === `aba-${nome}`));
  const carregadores = {
    painel: () => {
      if (typeof carregarPainel === 'function') carregarPainel();
      return Promise.resolve();
    },
    veiculos: () => carregarVeiculos(estado.veiculos.pagina),
    movimentacoes: () => carregarMovimentacoes(estado.movimentacoes.pagina),
    vistorias: () => Promise.resolve(),
    abastecimentos: () => carregarAbastecimentos(estado.abastecimentos.pagina),
    ocorrencias: () => carregarOcorrencias(estado.ocorrencias.pagina),
    manutencoes: () => carregarManutencoes(estado.manutencoes.pagina),
  };
  const carregar = carregadores[nome];
  if (carregar) carregar().catch((erro) => avisarErro(erro.message));
  if (telaEstreita()) window.scrollTo({ top: 0, behavior: 'smooth' });
}

function aplicarPermissoes() {
  $$('[data-acao]').forEach((elemento) => {
    elemento.hidden = !pode(elemento.dataset.acao);
  });
  const permitidas = ABAS_POR_PERFIL[estado.sessao ? estado.sessao.perfil : ''] || null;
  $$('.aba').forEach((botao) => {
    const nome = botao.dataset.aba;
    if (!ABAS_FIXAS.includes(nome)) return;
    if (nome === 'manutencoes') {
      botao.hidden = !pode('manutencao');
      return;
    }
    botao.hidden = !(permitidas && permitidas.includes(nome));
  });

  ocultarVincularOcorrencia();

  const secaoMovimentacoes =
    $('#aba-movimentacoes') ||
    ($('#form-movimentacao') ? $('#form-movimentacao').closest('section') : null);
  if (secaoMovimentacoes) {
    secaoMovimentacoes.classList.toggle(
      'so-solicitar',
      !!(estado.sessao && estado.sessao.perfil === 'solicitante')
    );
  }

  if (typeof window.revelarCartaoDestinos === 'function') {
    window.revelarCartaoDestinos();
  }
}

function ligarEventos() {
  $$('.aba').forEach((botao) => botao.addEventListener('click', () => ativarAba(botao.dataset.aba)));
  $$('.abrir-form').forEach((botao) => botao.addEventListener('click', () => abrirPopCartao($('#' + botao.dataset.form))));

  $('#sair').addEventListener('click', () => {
    sessionStorage.removeItem(CHAVE_SESSAO);
    sessionStorage.removeItem(CHAVE_CODIGO);
    window.location.replace('/login.html');
  });


  $('#filtrar-veiculos').addEventListener('click', () => carregarVeiculos(1).catch((erro) => avisarErro(erro.message)));
  $('#filtrar-movimentacoes').addEventListener('click', () => carregarMovimentacoes(1).catch((erro) => avisarErro(erro.message)));
  $('#filtrar-abastecimentos').addEventListener('click', () => carregarAbastecimentos(1).catch((erro) => avisarErro(erro.message)));
  $('#filtrar-ocorrencias').addEventListener('click', () => carregarOcorrencias(1).catch((erro) => avisarErro(erro.message)));
  $('#filtrar-manutencoes').addEventListener('click', () => carregarManutencoes(1).catch((erro) => avisarErro(erro.message)));
  $('#carregar-vistorias').addEventListener('click', () => carregarVistorias().catch((erro) => avisarErro(erro.message)));

  $('#form-veiculo').addEventListener('submit', async (evento) => {
    evento.preventDefault();
    const dados = new FormData(evento.target);
    const corpo = { placa: dados.get('placa'), marca: dados.get('marca'), modelo: dados.get('modelo') };
    ['renavam', 'cor', 'tipo'].forEach((campo) => {
      const valor = (dados.get(campo) || '').trim();
      if (valor) corpo[campo] = valor;
    });
    ['ano_fabricacao', 'ano_modelo'].forEach((campo) => {
      const valor = dados.get(campo);
      if (valor) corpo[campo] = Number(valor);
    });
    corpo.hodometro_atual = Number(dados.get('hodometro_atual') || 0);
    try {
      await requisitar('POST', '/veiculos', corpo);
      fecharPopDoCartao(evento.target);
      evento.target.reset();
      await carregarVeiculos(1);
      await carregarVeiculosSelect();
    } catch (erro) {
      avisarErro(erro.message);
    }
  });

  $('#form-movimentacao').addEventListener('submit', async (evento) => {
    evento.preventDefault();
    const dados = new FormData(evento.target);
    try {
      await requisitar('POST', '/movimentacoes', {
        veiculo_id: Number(dados.get('veiculo_id')),
        destinos: $$('#checks-destinos input:checked').map((item) => item.value),
      });
      evento.target.reset();
      aplicarPermissoes();
      await carregarMovimentacoes(1);
      await carregarVeiculos(estado.veiculos.pagina);
    } catch (erro) {
      avisarErro(erro.message);
    }
  });

  $('#marcar-atrasadas').addEventListener('click', async () => {
    try {
      const dados = await requisitar('POST', '/movimentacoes/marcar-atrasadas');
      window.alert(`Movimentacoes marcadas: ${dados.marcadas}`);
      await carregarMovimentacoes(estado.movimentacoes.pagina);
    } catch (erro) {
      avisarErro(erro.message);
    }
  });

  $('#vistoria-tem-avarias').addEventListener('change', (evento) => {
    $('#campo-avarias').hidden = !evento.target.checked;
  });

  $('#vistoria-tanque-cheio').addEventListener('change', (evento) => {
    $('#campo-fracao').hidden = evento.target.checked;
  });

  $('#form-vistoria').addEventListener('submit', async (evento) => {
    evento.preventDefault();
    if (!estado.vistorias.movimentacaoId) {
      window.alert('Carregue uma movimentacao antes de registrar a vistoria.');
      return;
    }
    const dados = new FormData(evento.target);
    const temAvarias = dados.get('tem_avarias') !== null;
    const tanqueCheio = dados.get('tanque_cheio') !== null;
    const corpo = {
      momento: dados.get('momento'),
      pneus_ok: dados.get('pneus_ok') !== null,
      luzes_ok: dados.get('luzes_ok') !== null,
      fluidos_ok: dados.get('fluidos_ok') !== null,
      tem_avarias: temAvarias,
      avarias_descricao: temAvarias ? (dados.get('avarias_descricao') || '').trim() : null,
      tanque_cheio: tanqueCheio,
      fracao_tanque: tanqueCheio ? null : dados.get('fracao_tanque'),
    };
    try {
      await requisitar('POST', `/movimentacoes/${estado.vistorias.movimentacaoId}/vistorias`, corpo);
      evento.target.reset();
      $('#vistoria-tem-avarias').checked = false;
      $('#vistoria-tanque-cheio').checked = true;
      $('#campo-avarias').hidden = true;
      $('#campo-fracao').hidden = true;
      await carregarVistorias();
    } catch (erro) {
      avisarErro(erro.message);
    }
  });

  $('#form-abastecimento').addEventListener('submit', async (evento) => {
    evento.preventDefault();
    const dados = new FormData(evento.target);
    const corpo = new FormData();
    ['litros', 'valor_total', 'hodometro', 'abastecido_em'].forEach((campo) => {
      corpo.append(campo, dados.get(campo));
    });
    const arquivos = dados.getAll('arquivos').filter((arquivo) => arquivo && arquivo.name);
    arquivos.forEach((arquivo) => corpo.append('arquivos', arquivo));
    try {
      await requisitar('POST', '/abastecimentos', corpo);
      fecharPopDoCartao(evento.target);
      evento.target.reset();
      await carregarAbastecimentos(1);
    } catch (erro) {
      avisarErro(erro.message);
    }
  });

  $('#form-ocorrencia').addEventListener('submit', async (evento) => {
    evento.preventDefault();
    const dados = new FormData(evento.target);
    try {
      const ocorrencia = await requisitar('POST', '/ocorrencias', {
        veiculo_id: Number(dados.get('veiculo_id')),
        tipo: dados.get('tipo'),
        descricao: (dados.get('descricao') || '').trim(),
      });
      fecharPopDoCartao(evento.target);
      evento.target.reset();
      aplicarPermissoes();
      await carregarOcorrencias(1);
      await abrirOcorrencia(ocorrencia.id);
    } catch (erro) {
      avisarErro(erro.message);
    }
  });

  $('#vincular-ocorrencia').addEventListener('click', async () => {
    if (!estado.ocorrencias.selecionada) return;
    const valor = Number($('#ocorrencia-movimentacao').value);
    if (!Number.isInteger(valor) || valor < 1) {
      window.alert('Informe o id da movimentacao.');
      return;
    }
    try {
      await requisitar('POST', `/ocorrencias/${estado.ocorrencias.selecionada}/vincular`, { movimentacao_id: valor });
      await carregarOcorrencias(estado.ocorrencias.pagina);
    } catch (erro) {
      avisarErro(erro.message);
    }
  });

  $('#alterar-status-ocorrencia').addEventListener('click', async () => {
    if (!estado.ocorrencias.selecionada) return;
    try {
      await requisitar('PATCH', `/ocorrencias/${estado.ocorrencias.selecionada}/status`, { status: $('#ocorrencia-status').value });
      await carregarOcorrencias(estado.ocorrencias.pagina);
    } catch (erro) {
      avisarErro(erro.message);
    }
  });

  $('#enviar-anexos-ocorrencia').addEventListener('click', async () => {
    if (!estado.ocorrencias.selecionada) return;
    const campo = $('#ocorrencia-arquivos');
    const arquivos = Array.from(campo.files || []);
    if (!arquivos.length) {
      window.alert('Selecione ao menos um arquivo.');
      return;
    }
    const corpo = new FormData();
    arquivos.forEach((arquivo) => corpo.append('arquivos', arquivo));
    try {
      await requisitar('POST', `/ocorrencias/${estado.ocorrencias.selecionada}/anexos`, corpo);
      campo.value = '';
      await listarAnexosOcorrencia();
    } catch (erro) {
      avisarErro(erro.message);
    }
  });

  $('#form-manutencao').addEventListener('submit', async (evento) => {
    evento.preventDefault();
    const dados = new FormData(evento.target);
    const corpo = { veiculo_id: Number(dados.get('veiculo_id')) };
    const ocorrencia = (dados.get('ocorrencia_id') || '').trim();
    if (ocorrencia) corpo.ocorrencia_id = Number(ocorrencia);
    const observacao = (dados.get('observacao') || '').trim();
    if (observacao) corpo.observacao = observacao;
    try {
      const ordem = await requisitar('POST', '/manutencoes', corpo);
      fecharPopDoCartao(evento.target);
      evento.target.reset();
      aplicarPermissoes();
      await carregarManutencoes(1);
      await abrirManutencao(ordem.id);
    } catch (erro) {
      avisarErro(erro.message);
    }
  });

  $('#alterar-status-manutencao').addEventListener('click', async () => {
    if (!estado.manutencoes.selecionada) return;
    try {
      await requisitar('PATCH', `/manutencoes/${estado.manutencoes.selecionada}/status`, { status: $('#manutencao-status').value });
      await carregarManutencoes(estado.manutencoes.pagina);
    } catch (erro) {
      avisarErro(erro.message);
    }
  });

  $('#adicionar-item').addEventListener('click', async () => {
    if (!estado.manutencoes.selecionada) return;
    const descricao = $('#item-descricao').value.trim();
    const preco = $('#item-preco').value;
    if (!descricao || preco === '') {
      window.alert('Informe descricao e preco do item.');
      return;
    }
    try {
      await requisitar('POST', `/manutencoes/${estado.manutencoes.selecionada}/itens`, {
        tipo: $('#item-tipo').value,
        descricao,
        preco: Number(preco),
      });
      $('#item-descricao').value = '';
      $('#item-preco').value = '';
      await listarItens();
      await carregarManutencoes(estado.manutencoes.pagina);
    } catch (erro) {
      avisarErro(erro.message);
    }
  });

  $('#enviar-anexos-manutencao').addEventListener('click', async () => {
    if (!estado.manutencoes.selecionada) return;
    const campo = $('#manutencao-arquivos');
    const arquivos = Array.from(campo.files || []);
    if (!arquivos.length) {
      window.alert('Selecione ao menos um arquivo.');
      return;
    }
    const corpo = new FormData();
    arquivos.forEach((arquivo) => corpo.append('arquivos', arquivo));
    try {
      await requisitar('POST', `/manutencoes/${estado.manutencoes.selecionada}/anexos`, corpo);
      campo.value = '';
      await listarAnexosManutencao();
    } catch (erro) {
      avisarErro(erro.message);
    }
  });
}

async function iniciar() {
  const bruto = sessionStorage.getItem(CHAVE_SESSAO);
  const codigo = sessionStorage.getItem(CHAVE_CODIGO) || '';
  if (!bruto || !codigo) {
    window.location.replace('/login.html');
    return;
  }
  estado.codigo = codigo;
  try {
    estado.sessao = await requisitar('GET', '/sessao');
  } catch (erro) {
    sessionStorage.removeItem(CHAVE_SESSAO);
    sessionStorage.removeItem(CHAVE_CODIGO);
    window.location.replace('/login.html');
    return;
  }
  $('#usuario-nome').textContent = estado.sessao.nome;
  const perfil = $('#usuario-perfil');
  perfil.className = `selo ${estado.sessao.perfil}`;
  perfil.textContent = estado.sessao.perfil;
  $('#usuario').hidden = false;
  $('#abas').hidden = false;
  $('#conteudo').hidden = false;
  $('#carregando').hidden = true;
  ligarEventos();
  observarTabelas();
  aplicarPermissoes();
  const agora = new Date();
  agora.setMinutes(agora.getMinutes() - agora.getTimezoneOffset());
  const campoData = $('#form-abastecimento [name="abastecido_em"]');
  if (campoData) campoData.value = agora.toISOString().slice(0, 16);

  if (estado.sessao.perfil === 'solicitante') {
    ['#filtro-movimentacao-status'].forEach((seletor) => {
      const filtro = $(seletor);
      ['entregue', 'recusada', 'cancelada'].forEach((valor) => {
        const opcao = filtro.querySelector(`option[value="${valor}"]`);
        if (opcao) opcao.remove();
      });
    });
  }

  await carregarVeiculosSelect();
  await carregarOpcoesDestinos();
  const permitidas = ABAS_POR_PERFIL[estado.sessao.perfil] || ['painel'];
  const inicial = permitidas.find((nome) => $(`[data-aba="${nome}"]`)) || 'painel';
  ativarAba(inicial);
}

document.addEventListener('DOMContentLoaded', iniciar);

/* === Cadastros: usuarios e motoristas === */
(function () {
  const PERFIS_USUARIOS = ['administrador'];
  const PERFIS = [
    { valor: 'administrador', texto: 'Administrador' },
    { valor: 'gestor', texto: 'Gestor' },
    { valor: 'portaria', texto: 'Portaria' },
    { valor: 'solicitante', texto: 'Solicitante' },
  ];
  const CATEGORIAS_CNH = ['A', 'B', 'C', 'D', 'E', 'AB', 'AC', 'AD', 'AE'];

  estado.usuarios = { itens: [], pagina: 1, tamanho: 20, total: 0 };

  function elemento(tag, classe, conteudo) {
    const no = document.createElement(tag);
    if (classe) no.className = classe;
    if (conteudo !== undefined && conteudo !== null) no.textContent = conteudo;
    return no;
  }

  function rotuloCampo(textoRotulo, controle) {
    const etiqueta = elemento('label');
    etiqueta.appendChild(elemento('span', null, textoRotulo));
    etiqueta.appendChild(controle);
    return etiqueta;
  }

  function entrada(tipo, valor, atributos) {
    const campo = elemento('input');
    campo.type = tipo;
    campo.value = valor === null || valor === undefined ? '' : String(valor);
    Object.entries(atributos || {}).forEach(([chave, conteudo]) => campo.setAttribute(chave, conteudo));
    return campo;
  }

  function selecao(opcoes, valor) {
    const select = elemento('select');
    opcoes.forEach((opcao) => {
      const item = elemento('option', null, opcao.texto);
      item.value = opcao.valor;
      select.appendChild(item);
    });
    select.value = valor === null || valor === undefined ? '' : String(valor);
    return select;
  }

  function dataCurta(valor) {
    if (!valor) return '-';
    const partes = String(valor).split('-');
    if (partes.length === 3) return `${partes[2]}/${partes[1]}/${partes[0]}`;
    return String(valor);
  }

  function podeGerenciarUsuarios() {
    return !!estado.sessao && PERFIS_USUARIOS.includes(estado.sessao.perfil);
  }

  function injetarEstilos() {
    if (document.getElementById('estilo-cadastros')) return;
    const estilo = elemento('style');
    estilo.id = 'estilo-cadastros';
    estilo.textContent =
      '.selo.regular{color:var(--ok);border-color:var(--ok)}' +
      '.selo.alerta{color:var(--alerta);border-color:var(--alerta)}' +
      '.selo.vencida{color:var(--erro);border-color:var(--erro)}';
    document.head.appendChild(estilo);
  }

  function abrirFormulario(config) {
    if (!suportaDialogo()) return Promise.resolve(null);
    const dialogo = elemento('dialog', 'modal');
    const formulario = elemento('form', 'modal-cartao');
    formulario.method = 'dialog';
    formulario.appendChild(elemento('h2', 'modal-titulo', config.titulo));
    if (config.texto) formulario.appendChild(elemento('p', 'modal-texto', config.texto));

    const grade = elemento('div', 'grade');
    const controles = {};
    (config.campos || []).forEach((definicao) => {
      let controle;
      if (definicao.tipo === 'select') {
        const atual = config.valores ? config.valores[definicao.nome] : '';
        controle = selecao(definicao.opcoes || [], atual);
      } else {
        const atual = config.valores ? config.valores[definicao.nome] : '';
        controle = entrada(definicao.tipo || 'text', atual, definicao.atributos);
      }
      controles[definicao.nome] = controle;
      grade.appendChild(rotuloCampo(definicao.rotulo, controle));
    });
    formulario.appendChild(grade);

    const erro = elemento('p', 'modal-erro');
    erro.hidden = true;
    formulario.appendChild(erro);

    const acoes = elemento('div', 'modal-acoes');
    const cancelar = elemento('button', 'secundario', config.cancelar || 'Cancelar');
    cancelar.type = 'button';
    const confirmar = elemento('button', null, config.confirmar || 'Salvar');
    confirmar.type = 'submit';
    acoes.append(cancelar, confirmar);
    formulario.appendChild(acoes);
    dialogo.appendChild(formulario);
    document.body.appendChild(dialogo);

    return new Promise((resolver) => {
      let encerrado = false;
      const fechar = (resultado) => {
        if (encerrado) return;
        encerrado = true;
        if (dialogo.open) dialogo.close();
        dialogo.remove();
        resolver(resultado);
      };
      cancelar.addEventListener('click', () => fechar(null));
      dialogo.addEventListener('cancel', (evento) => {
        evento.preventDefault();
        fechar(null);
      });
      dialogo.addEventListener('click', (evento) => {
        if (evento.target === dialogo) fechar(null);
      });
      formulario.addEventListener('submit', (evento) => {
        evento.preventDefault();
        const valores = {};
        (config.campos || []).forEach((definicao) => {
          const bruto = controles[definicao.nome].value;
          valores[definicao.nome] = definicao.tipo === 'number' ? bruto : bruto.trim();
        });
        const aviso = config.validar ? config.validar(valores) : '';
        if (aviso) {
          erro.textContent = aviso;
          erro.hidden = false;
          return;
        }
        fechar(valores);
      });
      dialogo.showModal();
      const primeiro = formulario.querySelector('input, select');
      if (primeiro) primeiro.focus();
    });
  }

  function validarMotorista(dados) {
    if (!dados.nome) return 'Informe o nome.';
    if (!dados.cpf) return 'Informe o CPF.';
    if (!dados.cnh_numero) return 'Informe o numero da CNH.';
    if (!dados.cnh_validade) return 'Informe a validade da CNH.';
    return '';
  }

  function corpoMotorista(valores) {
    return {
      nome: valores.nome,
      cpf: valores.cpf,
      cnh_numero: valores.cnh_numero,
      cnh_categoria: valores.cnh_categoria,
      cnh_validade: valores.cnh_validade,
      telefone: valores.telefone ? valores.telefone : null,
    };
  }

  async function carregarUsuarios(pagina) {
    const alvo = pagina || 1;
    const filtros = new URLSearchParams({ pagina: String(alvo), tamanho: String(estado.usuarios.tamanho) });
    const nome = document.getElementById('filtro-usuario-nome').value.trim();
    const perfil = document.getElementById('filtro-usuario-perfil').value;
    const ativo = document.getElementById('filtro-usuario-ativo').value;
    if (nome) filtros.set('nome', nome);
    if (perfil) filtros.set('perfil', perfil);
    if (ativo) filtros.set('ativo', ativo);
    const dados = await requisitar('GET', `/usuarios?${filtros.toString()}`);
    estado.usuarios.itens = dados.itens;
    estado.usuarios.pagina = dados.pagina;
    estado.usuarios.total = dados.total;
    renderUsuarios();
    renderPaginacao('usuarios', carregarUsuarios);
  }

  function renderUsuarios() {
    const corpo = document.getElementById('corpo-usuarios');
    corpo.innerHTML = '';
    if (!estado.usuarios.itens.length) {
      corpo.appendChild(linha(['-', 'nenhum usuario', '-', '-', '-', '-', '-', '-', '-', '-', '-', '-']));
      return;
    }
    estado.usuarios.itens.forEach((usuario) => {
      const motorista = usuario.motorista || null;
      const acoes = celulaAcoes([
        { rotulo: 'Editar', aoClicar: () => editarUsuario(usuario) },
        { rotulo: usuario.ativo ? 'Inativar' : 'Reativar', aoClicar: () => alternarUsuario(usuario) },
      ]);
      corpo.appendChild(linha([
        usuario.id,
        usuario.nome,
        selo(usuario.perfil),
        usuario.codigo_acesso,
        motorista ? motorista.cpf : '-',
        motorista ? motorista.cnh_numero : '-',
        motorista ? motorista.cnh_categoria : '-',
        motorista ? dataCurta(motorista.cnh_validade) : '-',
        motorista ? selo(motorista.cnh_situacao) : '-',
        motorista && motorista.telefone ? motorista.telefone : '-',
        usuario.ativo ? 'ativo' : 'inativo',
        acoes,
      ]));
    });
  }

  async function editarUsuario(usuario) {
    const valores = await abrirFormulario({
      titulo: `Editar ${usuario.nome}`,
      campos: [
        { nome: 'nome', rotulo: 'Nome', tipo: 'text', atributos: { maxlength: '120' } },
        { nome: 'perfil', rotulo: 'Perfil', tipo: 'select', opcoes: PERFIS },
      ],
      valores: { nome: usuario.nome, perfil: usuario.perfil },
      validar: (dados) => (dados.nome ? '' : 'Informe o nome.'),
      confirmar: 'Salvar',
    });
    if (!valores) return;
    try {
      await requisitar('PATCH', `/usuarios/${usuario.id}`, {
        nome: valores.nome,
        perfil: valores.perfil,
      });
      await carregarUsuarios(estado.usuarios.pagina);
    } catch (erro) {
      avisarErro(erro.message);
    }
  }

  async function alternarUsuario(usuario) {
    if (usuario.ativo) {
      const confirmado = await abrirModal({
        titulo: 'Inativar usuario',
        texto: `${usuario.nome} perdera o acesso ao sistema. O historico permanece.`,
        confirmar: 'Inativar',
      });
      if (confirmado === null) return;
      try {
        await requisitar('DELETE', `/usuarios/${usuario.id}`);
        await carregarUsuarios(estado.usuarios.pagina);
      } catch (erro) {
        avisarErro(erro.message);
      }
      return;
    }
    try {
      await requisitar('POST', `/usuarios/${usuario.id}/reativar`);
      await carregarUsuarios(estado.usuarios.pagina);
    } catch (erro) {
      avisarErro(erro.message);
    }
  }

  function montarAbaUsuarios() {
    const painel = elemento('section', 'painel');
    painel.id = 'aba-usuarios';

    const cartaoLista = elemento('div', 'cartao');
    cartaoLista.appendChild(elemento('h2', null, 'Usuarios'));
    cartaoLista.appendChild(elemento('p', 'nota', 'O codigo de acesso tem oito digitos e e gerado pelo sistema. Os dados do solicitante vinculado aparecem na lista para controle.'));

    const filtros = elemento('div', 'grade');
    const filtroNome = entrada('search', '', { placeholder: 'Nome', id: 'filtro-usuario-nome' });
    const filtroPerfil = selecao([{ valor: '', texto: 'todos' }].concat(PERFIS), '');
    filtroPerfil.id = 'filtro-usuario-perfil';
    const filtroAtivo = selecao([
      { valor: '', texto: 'todos' },
      { valor: 'true', texto: 'sim' },
      { valor: 'false', texto: 'nao' },
    ], '');
    filtroAtivo.id = 'filtro-usuario-ativo';
    filtros.append(
      rotuloCampo('Nome', filtroNome),
      rotuloCampo('Perfil', filtroPerfil),
      rotuloCampo('Ativo', filtroAtivo)
    );
    cartaoLista.appendChild(filtros);

    const bloco = elemento('div', 'bloco');
    const botao = elemento('button', null, 'Filtrar');
    botao.type = 'button';
    bloco.appendChild(botao);
    cartaoLista.appendChild(bloco);

    const tabela = elemento('table', 'tabela');
    tabela.innerHTML = '<thead><tr><th>ID</th><th>Nome</th><th>Perfil</th><th>Codigo</th><th>CPF</th><th>CNH</th><th>Categoria</th><th>Validade CNH</th><th>Situacao CNH</th><th>Telefone</th><th>Situacao</th><th>Acoes</th></tr></thead>';
    const corpo = elemento('tbody');
    corpo.id = 'corpo-usuarios';
    tabela.appendChild(corpo);
    cartaoLista.appendChild(tabela);

    const paginacao = elemento('div', 'paginacao');
    paginacao.id = 'paginacao-usuarios';
    cartaoLista.appendChild(paginacao);

    const botaoNovoUsuario = elemento('button', null, '+ Novo usuario');
    botaoNovoUsuario.type = 'button';
    botaoNovoUsuario.style.marginBottom = '0.75rem';
    painel.insertBefore(botaoNovoUsuario, painel.firstChild);
    botaoNovoUsuario.addEventListener('click', () => abrirPopCartao(cartaoForm));

    const cartaoForm = elemento('div', 'cartao');
    cartaoForm.appendChild(elemento('h2', null, 'Novo usuario'));
    cartaoForm.appendChild(elemento('p', 'nota', 'No perfil Solicitante, os dados da CNH sao obrigatorios: o solicitante e criado e vinculado no mesmo cadastro.'));
    const formulario = elemento('form');
    const grade = elemento('div', 'grade');
    const nomeNovo = entrada('text', '', { maxlength: '120', required: 'required' });
    const perfilNovo = selecao(PERFIS, 'solicitante');
    grade.append(
      rotuloCampo('Nome', nomeNovo),
      rotuloCampo('Perfil', perfilNovo)
    );
    formulario.appendChild(grade);

    const blocoMotorista = elemento('div', 'grade');
    const cpfNovo = entrada('text', '', { inputmode: 'numeric', maxlength: '14' });
    const cnhNovo = entrada('text', '', { maxlength: '20' });
    const categoriaNova = selecao(CATEGORIAS_CNH.map((item) => ({ valor: item, texto: item })), 'B');
    const validadeNova = entrada('date', '');
    const telefoneNovo = entrada('text', '', { maxlength: '20' });
    blocoMotorista.append(
      rotuloCampo('CPF', cpfNovo),
      rotuloCampo('Numero da CNH', cnhNovo),
      rotuloCampo('Categoria da CNH', categoriaNova),
      rotuloCampo('Validade da CNH', validadeNova),
      rotuloCampo('Telefone', telefoneNovo)
    );
    formulario.appendChild(blocoMotorista);

    const salvar = elemento('button', null, 'Cadastrar usuario');
    salvar.type = 'submit';
    formulario.appendChild(salvar);
    cartaoForm.appendChild(formulario);
    cartaoForm.hidden = true;
    painel.appendChild(cartaoLista);

    const alternarDadosMotorista = () => {
      blocoMotorista.hidden = perfilNovo.value !== 'solicitante';
    };
    perfilNovo.addEventListener('change', alternarDadosMotorista);
    alternarDadosMotorista();

    botao.addEventListener('click', () => carregarUsuarios(1).catch((erro) => avisarErro(erro.message)));
    formulario.addEventListener('submit', async (evento) => {
      evento.preventDefault();
      const corpoRequisicao = { nome: nomeNovo.value.trim(), perfil: perfilNovo.value };
      if (!corpoRequisicao.nome) {
        avisarErro('Informe o nome.');
        return;
      }
      if (corpoRequisicao.perfil === 'solicitante') {
        const valores = {
          nome: corpoRequisicao.nome,
          cpf: cpfNovo.value.trim(),
          cnh_numero: cnhNovo.value.trim(),
          cnh_categoria: categoriaNova.value,
          cnh_validade: validadeNova.value,
          telefone: telefoneNovo.value.trim(),
        };
        const aviso = validarMotorista(valores);
        if (aviso) {
          avisarErro(aviso);
          return;
        }
        corpoRequisicao.motorista = corpoMotorista(valores);
      }
      try {
        await requisitar('POST', '/usuarios', corpoRequisicao);
        fecharPopDoCartao(formulario);
        formulario.reset();
        perfilNovo.value = 'solicitante';
        alternarDadosMotorista();
        await carregarUsuarios(1);
      } catch (erro) {
        avisarErro(erro.message);
      }
    });

    return painel;
  }

  function montarAbas() {
    const barra = document.getElementById('abas');
    const conteudo = document.getElementById('conteudo');
    if (!barra || !conteudo || document.getElementById('aba-usuarios')) return;

    const abaUsuarios = elemento('button', 'aba', 'Usuarios');
    abaUsuarios.type = 'button';
    abaUsuarios.dataset.aba = 'usuarios';
    abaUsuarios.hidden = true;

    barra.append(abaUsuarios);
    conteudo.append(montarAbaUsuarios());

    abaUsuarios.addEventListener('click', () => {
      ativarAba('usuarios');
      carregarUsuarios(estado.usuarios.pagina).catch((erro) => avisarErro(erro.message));
    });
  }

  function revelarAbas() {
    if (podeGerenciarUsuarios()) {
      const abaUsuarios = document.querySelector('[data-aba="usuarios"]');
      if (abaUsuarios) abaUsuarios.hidden = false;
    } else {
      const abaUsuarios = document.querySelector('[data-aba="usuarios"]');
      if (abaUsuarios) abaUsuarios.remove();
      const secaoUsuarios = document.getElementById('aba-usuarios');
      if (secaoUsuarios) secaoUsuarios.remove();
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    injetarEstilos();
    montarAbas();
    const alvo = document.getElementById('usuario');
    if (!alvo) return;
    const aplicar = () => {
      if (alvo.hidden) return;
      revelarAbas();
    };
    if (typeof MutationObserver !== 'undefined') {
      new MutationObserver(aplicar).observe(alvo, { attributes: true, attributeFilter: ['hidden'] });
    }
    aplicar();
  });
})();

/* === Documentos do veiculo === */
(function () {
  const PERFIS_DOCUMENTO = ['administrador', 'gestor'];
  const TIPOS_DOCUMENTO = [
    { valor: 'crlv', texto: 'CRLV' },
    { valor: 'seguro', texto: 'Seguro' },
    { valor: 'ipva', texto: 'IPVA' },
    { valor: 'licenciamento', texto: 'Licenciamento' },
    { valor: 'outro', texto: 'Outro' },
  ];

  PODE.documento = PERFIS_DOCUMENTO;
  estado.documentos = { itens: [], pagina: 1, tamanho: 20, total: 0, selecionado: null };

  let filtroVeiculo = null;
  let veiculoNovo = null;

  function preencherVeiculosDisponiveis() {
    if (!filtroVeiculo || !veiculoNovo) return;
    const filtroAtual = filtroVeiculo.value;
    const veiculoAtual = veiculoNovo.value;
    filtroVeiculo.innerHTML = '';
    [{ valor: '', texto: 'todos' }].concat(opcoesVeiculo()).forEach((opcao) => {
      const item = el('option', null, opcao.texto);
      item.value = opcao.valor;
      filtroVeiculo.appendChild(item);
    });
    filtroVeiculo.value = filtroAtual || '';
    veiculoNovo.innerHTML = '';
    [{ valor: '', texto: 'selecione' }].concat(opcoesVeiculo()).forEach((opcao) => {
      const item = el('option', null, opcao.texto);
      item.value = opcao.valor;
      veiculoNovo.appendChild(item);
    });
    veiculoNovo.value = veiculoAtual || '';
  }

  function el(tag, classe, conteudo) {
    const no = document.createElement(tag);
    if (classe) no.className = classe;
    if (conteudo !== undefined && conteudo !== null) no.textContent = conteudo;
    return no;
  }

  function rotulo(textoRotulo, controle) {
    const etiqueta = el('label');
    etiqueta.appendChild(el('span', null, textoRotulo));
    etiqueta.appendChild(controle);
    return etiqueta;
  }

  function campo(tipo, valor, atributos) {
    const entrada = el('input');
    entrada.type = tipo;
    entrada.value = valor === null || valor === undefined ? '' : String(valor);
    Object.entries(atributos || {}).forEach(([chave, conteudo]) => entrada.setAttribute(chave, conteudo));
    return entrada;
  }

  function selecao(opcoes, valor) {
    const caixa = el('select');
    opcoes.forEach((opcao) => {
      const item = el('option', null, opcao.texto);
      item.value = opcao.valor;
      caixa.appendChild(item);
    });
    caixa.value = valor === null || valor === undefined ? '' : String(valor);
    return caixa;
  }

  function dataBr(valor) {
    if (!valor) return '-';
    const partes = String(valor).split('-');
    if (partes.length === 3) return `${partes[2]}/${partes[1]}/${partes[0]}`;
    return String(valor);
  }

  function isoLimite(dias) {
    const alvo = new Date();
    alvo.setDate(alvo.getDate() + dias);
    alvo.setMinutes(alvo.getMinutes() - alvo.getTimezoneOffset());
    return alvo.toISOString().slice(0, 10);
  }

  function situacao(validade) {
    if (!validade) return { texto: 'sem validade', classe: 'encerrada' };
    const alvo = new Date(`${validade}T00:00:00`);
    if (Number.isNaN(alvo.getTime())) return { texto: validade, classe: 'encerrada' };
    const hoje = new Date();
    hoje.setHours(0, 0, 0, 0);
    const dias = Math.round((alvo.getTime() - hoje.getTime()) / 86400000);
    if (dias < 0) return { texto: 'vencido', classe: 'vencida' };
    if (dias <= 30) return { texto: `vence em ${dias} dia(s)`, classe: 'alerta' };
    return { texto: 'regular', classe: 'regular' };
  }

  function placaDe(veiculoId) {
    const veiculo = estado.veiculos.todos.find((item) => item.id === veiculoId);
    return veiculo ? veiculo.placa : String(veiculoId);
  }

  function opcoesVeiculo() {
    return estado.veiculos.todos.map((veiculo) => ({
      valor: String(veiculo.id),
      texto: `${veiculo.placa} - ${veiculo.marca} ${veiculo.modelo}`,
    }));
  }

  function injetarEstilo() {
    if (document.getElementById('estilo-documentos')) return;
    const estilo = el('style');
    estilo.id = 'estilo-documentos';
    estilo.textContent =
      '.selo.regular{color:var(--ok);border-color:var(--ok)}' +
      '.selo.alerta{color:var(--alerta);border-color:var(--alerta)}' +
      '.selo.vencida{color:var(--erro);border-color:var(--erro)}' +
      '#documento-detalhe{scroll-margin-top:calc(var(--altura-abas) + 0.75rem)}';
    document.head.appendChild(estilo);
  }

  function abrirFormulario(config) {
    if (!suportaDialogo()) return Promise.resolve(null);
    const dialogo = el('dialog', 'modal');
    const formulario = el('form', 'modal-cartao');
    formulario.method = 'dialog';
    formulario.appendChild(el('h2', 'modal-titulo', config.titulo));

    const grade = el('div', 'grade');
    const controles = {};
    config.campos.forEach((definicao) => {
      const atual = config.valores ? config.valores[definicao.nome] : '';
      const controle = definicao.tipo === 'select'
        ? selecao(definicao.opcoes || [], atual)
        : campo(definicao.tipo || 'text', atual, definicao.atributos);
      controles[definicao.nome] = controle;
      grade.appendChild(rotulo(definicao.rotulo, controle));
    });
    formulario.appendChild(grade);

    const erro = el('p', 'modal-erro');
    erro.hidden = true;
    formulario.appendChild(erro);

    const acoes = el('div', 'modal-acoes');
    const cancelar = el('button', 'secundario', 'Cancelar');
    cancelar.type = 'button';
    const confirmar = el('button', null, config.confirmar || 'Salvar');
    confirmar.type = 'submit';
    acoes.append(cancelar, confirmar);
    formulario.appendChild(acoes);
    dialogo.appendChild(formulario);
    document.body.appendChild(dialogo);

    return new Promise((resolver) => {
      let encerrado = false;
      const fechar = (resultado) => {
        if (encerrado) return;
        encerrado = true;
        if (dialogo.open) dialogo.close();
        dialogo.remove();
        resolver(resultado);
      };
      cancelar.addEventListener('click', () => fechar(null));
      dialogo.addEventListener('cancel', (evento) => {
        evento.preventDefault();
        fechar(null);
      });
      dialogo.addEventListener('click', (evento) => {
        if (evento.target === dialogo) fechar(null);
      });
      formulario.addEventListener('submit', (evento) => {
        evento.preventDefault();
        const valores = {};
        config.campos.forEach((definicao) => {
          const bruto = controles[definicao.nome].value;
          valores[definicao.nome] = definicao.tipo === 'number' ? bruto : bruto.trim();
        });
        const aviso = config.validar ? config.validar(valores) : '';
        if (aviso) {
          erro.textContent = aviso;
          erro.hidden = false;
          return;
        }
        fechar(valores);
      });
      dialogo.showModal();
      const primeiro = formulario.querySelector('input, select');
      if (primeiro) primeiro.focus();
    });
  }

  async function carregarDocumentos(pagina) {
    preencherVeiculosDisponiveis();
    const alvo = pagina || 1;
    const filtros = new URLSearchParams({ pagina: String(alvo), tamanho: String(estado.documentos.tamanho) });
    const veiculo = document.getElementById('filtro-documento-veiculo').value;
    const tipo = document.getElementById('filtro-documento-tipo').value;
    const vencer = document.getElementById('filtro-documento-vencer').checked;
    if (veiculo) filtros.set('veiculo_id', veiculo);
    if (tipo) filtros.set('tipo', tipo);
    if (vencer) filtros.set('validade_ate', isoLimite(30));
    const dados = await requisitar('GET', `/documentos?${filtros.toString()}`);
    estado.documentos.itens = dados.itens;
    estado.documentos.pagina = dados.pagina;
    estado.documentos.total = dados.total;
    renderDocumentos();
    renderPaginacao('documentos', carregarDocumentos);
  }

  function renderDocumentos() {
    const corpo = document.getElementById('corpo-documentos');
    corpo.innerHTML = '';
    if (!estado.documentos.itens.length) {
      corpo.appendChild(linha(['-', 'nenhum documento', '-', '-', '-', '-', '-', '-', '-']));
      return;
    }
    estado.documentos.itens.forEach((documento) => {
      const atual = situacao(documento.validade);
      const acoes = celulaAcoes([
        { rotulo: 'Anexos', acao: 'documento', aoClicar: () => abrirAnexos(documento) },
        { rotulo: 'Editar', acao: 'documento', aoClicar: () => editarDocumento(documento) },
        {
          rotulo: documento.ativo ? 'Inativar' : 'Reativar',
          acao: 'documento',
          aoClicar: () => alternarDocumento(documento),
        },
      ]);
      corpo.appendChild(linha([
        documento.id,
        placaDe(documento.veiculo_id),
        documento.tipo,
        documento.numero || '-',
        dataBr(documento.emissao),
        dataBr(documento.validade),
        el('span', `selo ${atual.classe}`, atual.texto),
        documento.ativo ? 'sim' : 'nao',
        acoes,
      ]));
    });
  }

  async function abrirAnexos(documento) {
    estado.documentos.selecionado = documento.id;
    const painel = document.getElementById('documento-detalhe');
    painel.hidden = false;
    document.getElementById('documento-detalhe-id').textContent = `#${documento.id} - ${placaDe(documento.veiculo_id)}`;
    revelar(painel);
    await listarAnexos();
  }

  async function listarAnexos() {
    const lista = document.getElementById('lista-anexos-documento');
    lista.innerHTML = '';
    if (!estado.documentos.selecionado) return;
    try {
      const anexos = await requisitar('GET', `/documentos/${estado.documentos.selecionado}/anexos`);
      if (!anexos.length) {
        lista.appendChild(el('li', 'vazio', 'nenhum anexo'));
        return;
      }
      anexos.forEach((anexo) => {
        lista.appendChild(el('li', 'registro ok', `${anexo.nome_arquivo} - ${dataHora(anexo.criado_em)}`));
      });
    } catch (erro) {
      lista.appendChild(el('li', 'registro erro', erro.message));
    }
  }

  async function enviarAnexos() {
    if (!estado.documentos.selecionado) return;
    const entrada = document.getElementById('documento-arquivos');
    const arquivos = Array.from(entrada.files || []);
    if (!arquivos.length) {
      window.alert('Selecione ao menos um arquivo.');
      return;
    }
    const corpo = new FormData();
    arquivos.forEach((arquivo) => corpo.append('arquivos', arquivo));
    try {
      await requisitar('POST', `/documentos/${estado.documentos.selecionado}/anexos`, corpo);
      entrada.value = '';
      await listarAnexos();
    } catch (erro) {
      avisarErro(erro.message);
    }
  }

  function camposDocumento() {
    return [
      { nome: 'veiculo_id', rotulo: 'Veiculo', tipo: 'select', opcoes: opcoesVeiculo() },
      { nome: 'tipo', rotulo: 'Tipo', tipo: 'select', opcoes: TIPOS_DOCUMENTO },
      { nome: 'numero', rotulo: 'Numero / apolice', tipo: 'text', atributos: { maxlength: '60' } },
      { nome: 'emissao', rotulo: 'Emissao', tipo: 'date' },
      { nome: 'validade', rotulo: 'Validade', tipo: 'date' },
    ];
  }

  function corpoDocumento(valores) {
    return {
      veiculo_id: Number(valores.veiculo_id),
      tipo: valores.tipo,
      numero: valores.numero ? valores.numero : null,
      emissao: valores.emissao ? valores.emissao : null,
      validade: valores.validade ? valores.validade : null,
    };
  }

  function validarPeriodo(valores) {
    if (!valores.veiculo_id) return 'Selecione o veiculo.';
    if (valores.emissao && valores.validade && valores.validade < valores.emissao) {
      return 'Validade nao pode ser anterior a emissao.';
    }
    return '';
  }

  async function editarDocumento(documento) {
    const valores = await abrirFormulario({
      titulo: `Editar documento #${documento.id}`,
      campos: camposDocumento(),
      valores: {
        veiculo_id: documento.veiculo_id,
        tipo: documento.tipo,
        numero: documento.numero || '',
        emissao: documento.emissao || '',
        validade: documento.validade || '',
      },
      validar: validarPeriodo,
      confirmar: 'Salvar',
    });
    if (!valores) return;
    try {
      await requisitar('PATCH', `/documentos/${documento.id}`, corpoDocumento(valores));
      await carregarDocumentos(estado.documentos.pagina);
    } catch (erro) {
      avisarErro(erro.message);
    }
  }

  async function alternarDocumento(documento) {
    if (documento.ativo) {
      const confirmado = await abrirModal({
        titulo: 'Inativar documento',
        texto: `O documento #${documento.id} deixara de contar nos alertas de validade. O historico permanece.`,
        confirmar: 'Inativar',
      });
      if (confirmado === null) return;
      try {
        await requisitar('DELETE', `/documentos/${documento.id}`);
        await carregarDocumentos(estado.documentos.pagina);
      } catch (erro) {
        avisarErro(erro.message);
      }
      return;
    }
    try {
      await requisitar('POST', `/documentos/${documento.id}/reativar`);
      await carregarDocumentos(estado.documentos.pagina);
    } catch (erro) {
      avisarErro(erro.message);
    }
  }

  function montarAbaDocumentos() {
    const painel = el('section', 'painel');
    painel.id = 'aba-documentos';

    const cartaoLista = el('div', 'cartao');
    cartaoLista.appendChild(el('h2', null, 'Documentos dos veiculos'));
    cartaoLista.appendChild(el('p', 'nota', 'Validades com alerta de 30 dias. Os anexos ficam no armazenamento local do servidor.'));

    const filtros = el('div', 'grade');
    filtroVeiculo = selecao([{ valor: '', texto: 'todos' }].concat(opcoesVeiculo()), '');
    filtroVeiculo.id = 'filtro-documento-veiculo';
    const filtroTipo = selecao([{ valor: '', texto: 'todos' }].concat(TIPOS_DOCUMENTO), '');
    filtroTipo.id = 'filtro-documento-tipo';
    filtros.append(rotulo('Veiculo', filtroVeiculo), rotulo('Tipo', filtroTipo));
    cartaoLista.appendChild(filtros);

    const checks = el('div', 'checks');
    const etiquetaVencer = el('label');
    const vencer = campo('checkbox', '', { id: 'filtro-documento-vencer' });
    etiquetaVencer.append(vencer, el('span', null, 'Somente vencidos ou a vencer'));
    checks.appendChild(etiquetaVencer);
    cartaoLista.appendChild(checks);

    const bloco = el('div', 'bloco');
    const botao = el('button', null, 'Filtrar');
    botao.type = 'button';
    bloco.appendChild(botao);
    cartaoLista.appendChild(bloco);

    const tabela = el('table', 'tabela');
    tabela.innerHTML = '<thead><tr><th>ID</th><th>Veiculo</th><th>Tipo</th><th>Numero</th><th>Emissao</th><th>Validade</th><th>Situacao</th><th>Ativo</th><th>Acoes</th></tr></thead>';
    const corpo = el('tbody');
    corpo.id = 'corpo-documentos';
    tabela.appendChild(corpo);
    cartaoLista.appendChild(tabela);

    const paginacao = el('div', 'paginacao');
    paginacao.id = 'paginacao-documentos';
    cartaoLista.appendChild(paginacao);

    const botaoNovoDocumento = el('button', null, '+ Novo documento');
    botaoNovoDocumento.type = 'button';
    botaoNovoDocumento.style.marginBottom = '0.75rem';
    painel.insertBefore(botaoNovoDocumento, painel.firstChild);
    botaoNovoDocumento.addEventListener('click', () => abrirPopCartao(cartaoForm));

    const cartaoForm = el('div', 'cartao');
    cartaoForm.appendChild(el('h2', null, 'Novo documento'));
    cartaoForm.appendChild(el('p', 'nota', 'O arquivo digitalizado pode ser enviado junto com o cadastro.'));
    const formulario = el('form');
    const grade = el('div', 'grade');
    veiculoNovo = selecao([{ valor: '', texto: 'selecione' }].concat(opcoesVeiculo()), '');
    const tipoNovo = selecao(TIPOS_DOCUMENTO, 'crlv');
    const numeroNovo = campo('text', '', { maxlength: '60' });
    const emissaoNova = campo('date', '');
    const validadeNova = campo('date', '');
    grade.append(
      rotulo('Veiculo', veiculoNovo),
      rotulo('Tipo', tipoNovo),
      rotulo('Numero / apolice', numeroNovo),
      rotulo('Emissao', emissaoNova),
      rotulo('Validade', validadeNova)
    );
    formulario.appendChild(grade);
    const arquivosNovos = campo('file', '', { multiple: 'multiple', accept: 'image/*,application/pdf' });
    formulario.appendChild(rotulo('Anexos', arquivosNovos));
    const salvar = el('button', null, 'Salvar documento');
    salvar.type = 'submit';
    formulario.appendChild(salvar);
    cartaoForm.appendChild(formulario);
    cartaoForm.hidden = true;
    painel.appendChild(cartaoLista);

    const cartaoDetalhe = el('div', 'cartao');
    cartaoDetalhe.id = 'documento-detalhe';
    cartaoDetalhe.hidden = true;
    const tituloDetalhe = el('h2', null, 'Anexos do documento ');
    const idDetalhe = el('span', 'nota', '');
    idDetalhe.id = 'documento-detalhe-id';
    tituloDetalhe.appendChild(idDetalhe);
    cartaoDetalhe.appendChild(tituloDetalhe);
    cartaoDetalhe.appendChild(el('p', 'nota', 'Envie o arquivo digitalizado do documento selecionado.'));
    const lista = el('ul');
    lista.id = 'lista-anexos-documento';
    cartaoDetalhe.appendChild(lista);
    const arquivosDetalhe = campo('file', '', { id: 'documento-arquivos', multiple: 'multiple', accept: 'image/*,application/pdf' });
    cartaoDetalhe.appendChild(rotulo('Arquivos', arquivosDetalhe));
    const enviar = el('button', null, 'Enviar anexos');
    enviar.type = 'button';
    enviar.id = 'enviar-anexos-documento';
    cartaoDetalhe.appendChild(enviar);
    painel.appendChild(cartaoDetalhe);

    botao.addEventListener('click', () => carregarDocumentos(1).catch((erro) => avisarErro(erro.message)));
    enviar.addEventListener('click', () => enviarAnexos());

    formulario.addEventListener('submit', async (evento) => {
      evento.preventDefault();
      const valores = {
        veiculo_id: veiculoNovo.value,
        tipo: tipoNovo.value,
        numero: numeroNovo.value.trim(),
        emissao: emissaoNova.value,
        validade: validadeNova.value,
      };
      const aviso = validarPeriodo(valores);
      if (aviso) {
        window.alert(aviso);
        return;
      }
      try {
        const criado = await requisitar('POST', '/documentos', corpoDocumento(valores));
        const arquivos = Array.from(arquivosNovos.files || []);
        if (arquivos.length) {
          const corpo = new FormData();
          arquivos.forEach((arquivo) => corpo.append('arquivos', arquivo));
          await requisitar('POST', `/documentos/${criado.id}/anexos`, corpo);
        }
        fecharPopDoCartao(formulario);
        formulario.reset();
        tipoNovo.value = 'crlv';
        await carregarDocumentos(1);
        await abrirAnexos(criado);
      } catch (erro) {
        avisarErro(erro.message);
      }
    });
    preencherVeiculosDisponiveis();

    return painel;
  }

  function montarAba() {
    const barra = document.getElementById('abas');
    const conteudo = document.getElementById('conteudo');
    if (!barra || !conteudo || document.getElementById('aba-documentos')) return;
    const botao = el('button', 'aba', 'Documentos');
    botao.type = 'button';
    botao.dataset.aba = 'documentos';
    botao.hidden = true;
    barra.appendChild(botao);
    conteudo.appendChild(montarAbaDocumentos());
    botao.addEventListener('click', async () => {
      ativarAba('documentos');
      if (!estado.veiculos.todos.length) {
        await carregarVeiculosSelect().catch((erro) => avisarErro(erro.message));
      }
      carregarDocumentos(estado.documentos.pagina).catch((erro) => avisarErro(erro.message));
    });
  }

  function revelarAba() {
    if (!estado.sessao || !PERFIS_DOCUMENTO.includes(estado.sessao.perfil)) return;
    const botao = document.querySelector('[data-aba="documentos"]');
    if (botao) botao.hidden = false;
  }

  document.addEventListener('DOMContentLoaded', () => {
    injetarEstilo();
    montarAba();
    const alvo = document.getElementById('usuario');
    if (!alvo) return;
    const aplicar = () => {
      if (alvo.hidden) return;
      revelarAba();
    };
    if (typeof MutationObserver !== 'undefined') {
      new MutationObserver(aplicar).observe(alvo, { attributes: true, attributeFilter: ['hidden'] });
    }
    aplicar();
  });
})();

/* === Atualizacao automatica: recarrega a aba ativa sem F5 === */
(function () {
  'use strict';

  const INTERVALO_ATUALIZACAO_MS = 15000;

  function tick() {
    if (typeof estado === 'undefined' || !estado.sessao) return;
    if (document.hidden) return;
    if (document.querySelector('dialog[open]')) return;
    const aba = estado.aba;
    if (aba === 'movimentacoes') {
      carregarMovimentacoes(estado.movimentacoes.pagina).catch(() => {});
    } else if (aba === 'veiculos') {
      carregarVeiculos(estado.veiculos.pagina).catch(() => {});
    } else if (aba === 'abastecimentos') {
      carregarAbastecimentos(estado.abastecimentos.pagina).catch(() => {});
    } else if (aba === 'ocorrencias') {
      carregarOcorrencias(estado.ocorrencias.pagina).catch(() => {});
    } else if (aba === 'manutencoes') {
      carregarManutencoes(estado.manutencoes.pagina).catch(() => {});
    } else if (aba === 'painel') {
      if (typeof carregarPainel === 'function') carregarPainel();
    }
  }

  document.addEventListener('visibilitychange', () => {
    if (!document.hidden) tick();
  });

  setInterval(tick, INTERVALO_ATUALIZACAO_MS);
})();
/* === Destinos: catalogo do administrador e checkboxes da solicitacao === */
async function carregarOpcoesDestinos() {
  const caixa = $('#checks-destinos');
  if (!caixa) return;
  try {
    const lista = await requisitar('GET', '/destinos');
    estado.destinos = Array.isArray(lista) ? lista : [];
    caixa.innerHTML = '';
    if (!estado.destinos.length) {
      const vazio = document.createElement('span');
      vazio.className = 'vazio';
      vazio.textContent = 'Nenhum destino cadastrado.';
      caixa.appendChild(vazio);
      return;
    }
    estado.destinos.forEach((destino) => {
      const etiqueta = document.createElement('label');
      const item = document.createElement('input');
      item.type = 'checkbox';
      item.name = 'destinos';
      item.value = destino.nome;
      const descritivo = document.createElement('span');
      descritivo.textContent = destino.nome;
      etiqueta.append(item, descritivo);
      caixa.appendChild(etiqueta);
    });
  } catch (erro) {
    caixa.innerHTML = '<span class="vazio">Destinos indisponiveis.</span>';
  }
}

(function () {
  'use strict';

  function linhaSimples(valores) {
    const tr = document.createElement('tr');
    valores.forEach((valor) => {
      const td = document.createElement('td');
      if (valor instanceof Node) td.appendChild(valor);
      else td.textContent = valor === null || valor === undefined ? '-' : String(valor);
      tr.appendChild(td);
    });
    return tr;
  }

  async function renderDestinos() {
    const corpo = document.getElementById('corpo-destinos');
    if (!corpo) return;
    const lista = await requisitar('GET', '/destinos');
    corpo.innerHTML = '';
    if (!lista.length) {
      corpo.appendChild(linhaSimples(['-', 'nenhum destino', '-']));
      return;
    }
    lista.forEach((destino) => {
      const acoes = celulaAcoes([
        {
          rotulo: 'Editar',
          acao: 'gerenciarDestinos',
          aoClicar: async () => {
            let novoNome = null;
            try {
              novoNome = await abrirModal({
                titulo: 'Renomear destino',
                texto: `Nome atual: ${destino.nome}`,
                rotulo: 'Novo nome',
                confirmar: 'Salvar',
                validar: (bruto) => (bruto.trim() ? '' : 'Informe o novo nome.'),
              });
            } catch (erroModal) {
              novoNome = window.prompt(`Renomear o destino "${destino.nome}" para:`);
            }
            if (novoNome === null) return;
            const limpo = String(novoNome).trim();
            if (!limpo) return;
            try {
              await requisitar('PATCH', `/destinos/${destino.id}`, { nome: limpo });
              await renderDestinos();
              await carregarOpcoesDestinos();
            } catch (erroSalvar) {
              avisarErro(erroSalvar.message);
            }
          },
        },
        {
          rotulo: 'Remover',
          acao: 'gerenciarDestinos',
          aoClicar: async () => {
            let confirmado = false;
            try {
              const resposta = await abrirModal({
                titulo: 'Remover destino',
                texto: `Remover o destino "${destino.nome}"? Movimentacoes antigas mantem o destino gravado.`,
                confirmar: 'Remover',
                cancelar: 'Cancelar',
              });
              confirmado = resposta !== null;
            } catch (erro) {
              confirmado = window.confirm(`Remover o destino "${destino.nome}"?`);
            }
            if (!confirmado) return;
            try {
              await requisitar('DELETE', `/destinos/${destino.id}`);
              await renderDestinos();
              await carregarOpcoesDestinos();
            } catch (erro) {
              avisarErro(erro.message);
            }
          },
        },
      ]);
      corpo.appendChild(linhaSimples([destino.id, destino.nome, acoes]));
    });
  }

  function montarCartaoDestinos() {
    const secao = document.getElementById('aba-movimentacoes');
    if (!secao || document.getElementById('cartao-destinos')) return;
    const cartao = document.createElement('div');
    cartao.className = 'cartao';
    cartao.id = 'cartao-destinos';
    cartao.hidden = true;

    const titulo = document.createElement('h2');
    titulo.textContent = 'Destinos das solicitacoes';
    cartao.appendChild(titulo);

    const nota = document.createElement('p');
    nota.className = 'nota';
    nota.textContent = 'Opcoes que aparecem como checkboxes na hora de solicitar o veiculo.';
    cartao.appendChild(nota);

    const bloco = document.createElement('div');
    bloco.style.cssText = 'display:flex;gap:8px;align-items:flex-end;flex-wrap:wrap;';
    const entrada = document.createElement('input');
    entrada.id = 'novo-destino-nome';
    entrada.maxLength = 120;
    entrada.placeholder = 'Ex.: Loja 07';
    entrada.style.maxWidth = '260px';
    const botao = document.createElement('button');
    botao.type = 'button';
    botao.id = 'adicionar-destino';
    botao.textContent = 'Adicionar';
    bloco.append(entrada, botao);
    cartao.appendChild(bloco);

    const tabela = document.createElement('table');
    tabela.className = 'tabela';
    tabela.innerHTML = '<thead><tr><th>ID</th><th>Destino</th><th>Acoes</th></tr></thead>';
    const corpo = document.createElement('tbody');
    corpo.id = 'corpo-destinos';
    tabela.appendChild(corpo);
    cartao.appendChild(tabela);

    secao.appendChild(cartao);

    botao.addEventListener('click', async () => {
      const nome = entrada.value.trim();
      if (!nome) {
        window.alert('Informe o nome do destino.');
        return;
      }
      try {
        await requisitar('POST', '/destinos', { nome });
        entrada.value = '';
        await renderDestinos();
        await carregarOpcoesDestinos();
      } catch (erro) {
        avisarErro(erro.message);
      }
    });
  }

  function revelarCartaoDestinos() {
    const cartao = document.getElementById('cartao-destinos');
    if (!cartao) return;
    cartao.hidden = !pode('gerenciarDestinos');
    if (!cartao.hidden) renderDestinos().catch((erro) => avisarErro(erro.message));
  }

  function montar() {
    montarCartaoDestinos();
    revelarCartaoDestinos();
    window.revelarCartaoDestinos = revelarCartaoDestinos;
    const alvo = document.getElementById('aba-movimentacoes');
    if (alvo && typeof MutationObserver !== 'undefined') {
      new MutationObserver(revelarCartaoDestinos).observe(alvo, {
        attributes: true,
        attributeFilter: ['hidden'],
      });
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', montar);
  } else {
    montar();
  }
})();
/* Pop-up: Destinos das solicitacoes */
(function montarPopDestinos() {
  let instalado = false;

  function acharCartao() {
    const secao = document.getElementById('aba-movimentacoes');
    if (!secao) return null;
    return Array.from(secao.querySelectorAll('.cartao')).find((elemento) => {
      const titulo = elemento.querySelector('h2, h3');
      return titulo && /destinos das solicitac/i.test(titulo.textContent || '');
    });
  }

  function instalar() {
    if (instalado || !suportaDialogo()) return;
    const cartao = acharCartao();
    if (!cartao) return;

    const botao = document.createElement('button');
    botao.type = 'button';
    botao.id = 'botao-destinos';
    const modelo = document.querySelector('.abrir-form');
    botao.className = modelo ? modelo.className : 'secundario';
    botao.textContent = 'Destinos das solicitacoes';
    botao.hidden = !pode('gerenciarDestinos');
    cartao.parentNode.insertBefore(botao, cartao);

    const dialogo = document.createElement('dialog');
    dialogo.className = 'modal';
    dialogo.style.width = 'min(900px, calc(100vw - 2rem))';
    const fechar = document.createElement('button');
    fechar.type = 'button';
    fechar.className = 'secundario';
    fechar.textContent = 'Fechar';
    fechar.addEventListener('click', () => dialogo.close());
    cartao.appendChild(fechar);
    dialogo.appendChild(cartao);
    document.body.appendChild(dialogo);

    botao.addEventListener('click', () => {
      cartao.hidden = false;
      if (!dialogo.open) dialogo.showModal();
    });
    dialogo.addEventListener('click', (evento) => {
      if (evento.target === dialogo) dialogo.close();
    });

    instalado = true;
  }

  const gatilho = () => {
    instalar();
    if (!instalado) {
      [400, 1000, 2000, 3500].forEach((atraso) => window.setTimeout(instalar, atraso));
      window.setTimeout(() => {
        if (!instalado) console.warn('pop destinos: cartao nao encontrado');
      }, 4500);
    }
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', gatilho);
  } else {
    gatilho();
  }
})();
