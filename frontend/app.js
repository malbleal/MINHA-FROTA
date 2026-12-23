const API = '/api/v1';
const CHAVE_SESSAO = 'mf.sessao';
const CHAVE_CODIGO = 'mf.codigo';

const PODE = {
  criarVeiculo: ['administrador', 'gestor'],
  inativarVeiculo: ['administrador', 'gestor'],
  solicitar: ['administrador', 'motorista'],
  liberar: ['administrador', 'portaria'],
  encerrar: ['administrador', 'portaria'],
  cancelar: ['administrador', 'motorista', 'portaria'],
  anotar: ['administrador', 'portaria'],
  marcarAtrasadas: ['administrador', 'portaria'],
  vistoriar: ['administrador', 'motorista', 'portaria'],
  abastecer: ['administrador', 'motorista'],
  registrarOcorrencia: ['administrador', 'motorista'],
  vincularOcorrencia: ['administrador', 'portaria'],
  statusOcorrencia: ['administrador', 'portaria'],
  anexoOcorrencia: ['administrador', 'motorista'],
  manutencao: ['administrador', 'gestor'],
};

const estado = {
  sessao: null,
  codigo: '',
  aba: 'veiculos',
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

function moeda(valor) {
  const numero = Number(valor);
  if (!Number.isFinite(numero)) return texto(valor);
  return numero.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
}

function selo(valor) {
  const elemento = document.createElement('span');
  elemento.className = `selo ${valor || ''}`;
  elemento.textContent = String(valor || '-').replace(/_/g, ' ');
  return elemento;
}

function pode(acao) {
  const perfis = PODE[acao];
  if (!perfis || !estado.sessao) return false;
  return perfis.includes(estado.sessao.perfil);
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
    const detalhe = dados && typeof dados === 'object' ? dados.detalhe || JSON.stringify(dados) : String(dados || resposta.statusText);
    throw new Error(detalhe);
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
    select.innerHTML = '<option value="">selecione</option>';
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
          const valor = window.prompt(`Novo hodometro de ${veiculo.placa}:`, String(veiculo.hodometro_atual));
          if (valor === null) return;
          const numero = Number(valor);
          if (!Number.isInteger(numero) || numero < 0) {
            window.alert('Informe um hodometro inteiro e nao negativo.');
            return;
          }
          try {
            await requisitar('PATCH', `/veiculos/${veiculo.id}`, { hodometro_atual: numero });
            await carregarVeiculos(estado.veiculos.pagina);
            await carregarVeiculosSelect();
          } catch (erro) {
            window.alert(erro.message);
          }
        },
      },
      {
        rotulo: 'Inativar',
        acao: 'inativarVeiculo',
        aoClicar: async () => {
          if (!window.confirm(`Inativar ${veiculo.placa}?`)) return;
          try {
            await requisitar('DELETE', `/veiculos/${veiculo.id}`);
            await carregarVeiculos(estado.veiculos.pagina);
            await carregarVeiculosSelect();
          } catch (erro) {
            window.alert(erro.message);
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
}

function renderMovimentacoes() {
  const corpo = $('#corpo-movimentacoes');
  corpo.innerHTML = '';
  if (!estado.movimentacoes.itens.length) {
    corpo.appendChild(linha(['-', 'nenhuma movimentacao', '-', '-', '-', '-', '-', '-', '-']));
    return;
  }
  estado.movimentacoes.itens.forEach((movimentacao) => {
    const acoes = celulaAcoes([
      {
        rotulo: 'Liberar',
        acao: 'liberar',
        aoClicar: async () => {
          const valor = window.prompt('Hodometro de saida:', '');
          if (valor === null) return;
          try {
            await requisitar('POST', `/movimentacoes/${movimentacao.id}/liberar`, { hodometro_saida: Number(valor) });
            await carregarMovimentacoes(estado.movimentacoes.pagina);
            await carregarVeiculos(estado.veiculos.pagina);
          } catch (erro) {
            window.alert(erro.message);
          }
        },
      },
      {
        rotulo: 'Encerrar',
        acao: 'encerrar',
        aoClicar: async () => {
          const valor = window.prompt('Hodometro de retorno:', '');
          if (valor === null) return;
          try {
            await requisitar('POST', `/movimentacoes/${movimentacao.id}/encerrar`, { hodometro_retorno: Number(valor) });
            await carregarMovimentacoes(estado.movimentacoes.pagina);
            await carregarVeiculos(estado.veiculos.pagina);
          } catch (erro) {
            window.alert(erro.message);
          }
        },
      },
      {
        rotulo: 'Anotar',
        acao: 'anotar',
        aoClicar: async () => {
          const valor = window.prompt('Anotacao da portaria:', '');
          if (valor === null || !valor.trim()) return;
          try {
            await requisitar('POST', `/movimentacoes/${movimentacao.id}/anotacoes`, { texto: valor.trim() });
          } catch (erro) {
            window.alert(erro.message);
          }
        },
      },
      {
        rotulo: 'Cancelar',
        acao: 'cancelar',
        aoClicar: async () => {
          if (!window.confirm(`Cancelar a movimentacao ${movimentacao.id}?`)) return;
          try {
            await requisitar('POST', `/movimentacoes/${movimentacao.id}/cancelar`);
            await carregarMovimentacoes(estado.movimentacoes.pagina);
            await carregarVeiculos(estado.veiculos.pagina);
          } catch (erro) {
            window.alert(erro.message);
          }
        },
      },
    ]);
    corpo.appendChild(linha([
      movimentacao.id,
      movimentacao.veiculo_id,
      movimentacao.motorista_id,
      selo(movimentacao.status),
      dataHora(movimentacao.solicitada_em),
      movimentacao.hodometro_saida === null ? '-' : movimentacao.hodometro_saida,
      movimentacao.hodometro_retorno === null ? '-' : movimentacao.hodometro_retorno,
      movimentacao.atrasada ? 'sim' : 'nao',
      acoes,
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
      item.posto,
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

function renderOcorrencias() {
  const corpo = $('#corpo-ocorrencias');
  corpo.innerHTML = '';
  if (!estado.ocorrencias.itens.length) {
    corpo.appendChild(linha(['-', 'nenhuma ocorrencia', '-', '-', '-', '-', '-']));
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
      ocorrencia.veiculo_id,
      ocorrencia.tipo,
      selo(ocorrencia.status),
      ocorrencia.movimentacao_id === null ? '-' : ocorrencia.movimentacao_id,
      dataHora(ocorrencia.registrada_em),
      acoes,
    ]));
  });
}

async function abrirOcorrencia(id) {
  estado.ocorrencias.selecionada = id;
  $('#ocorrencia-detalhe').hidden = false;
  $('#ocorrencia-detalhe-id').textContent = `#${id}`;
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
    corpo.appendChild(linha(['-', 'nenhuma ordem', '-', '-', '-', '-']));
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
      selo(ordem.status),
      moeda(ordem.valor_total),
      dataHora(ordem.aberta_em),
      acoes,
    ]));
  });
}

async function abrirManutencao(id) {
  estado.manutencoes.selecionada = id;
  $('#manutencao-detalhe').hidden = false;
  $('#manutencao-detalhe-id').textContent = `#${id}`;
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
            if (!window.confirm(`Remover o item ${item.id}?`)) return;
            try {
              await requisitar('DELETE', `/manutencoes/${estado.manutencoes.selecionada}/itens/${item.id}`);
              await listarItens();
              await carregarManutencoes(estado.manutencoes.pagina);
            } catch (erro) {
              window.alert(erro.message);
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
    veiculos: () => carregarVeiculos(estado.veiculos.pagina),
    movimentacoes: () => carregarMovimentacoes(estado.movimentacoes.pagina),
    vistorias: () => Promise.resolve(),
    abastecimentos: () => carregarAbastecimentos(estado.abastecimentos.pagina),
    ocorrencias: () => carregarOcorrencias(estado.ocorrencias.pagina),
    manutencoes: () => carregarManutencoes(estado.manutencoes.pagina),
  };
  const carregar = carregadores[nome];
  if (carregar) carregar().catch((erro) => window.alert(erro.message));
}

function aplicarPermissoes() {
  $$('[data-acao]').forEach((elemento) => {
    elemento.hidden = !pode(elemento.dataset.acao);
  });
  const abaManutencao = $('[data-aba="manutencoes"]');
  if (abaManutencao) abaManutencao.hidden = !pode('manutencao');
  const campoMotorista = $('#form-movimentacao [name="motorista_id"]');
  if (campoMotorista && estado.sessao.motorista_id) {
    campoMotorista.value = String(estado.sessao.motorista_id);
    if (estado.sessao.perfil === 'motorista') campoMotorista.readOnly = true;
  }
}

function ligarEventos() {
  $$('.aba').forEach((botao) => botao.addEventListener('click', () => ativarAba(botao.dataset.aba)));
  $('#sair').addEventListener('click', () => {
    sessionStorage.removeItem(CHAVE_SESSAO);
    sessionStorage.removeItem(CHAVE_CODIGO);
    window.location.replace('/login.html');
  });
  $('#limpar-registros').addEventListener('click', () => {
    estado.registros = [];
    renderRegistros();
  });
  $('#filtrar-veiculos').addEventListener('click', () => carregarVeiculos(1).catch((erro) => window.alert(erro.message)));
  $('#filtrar-movimentacoes').addEventListener('click', () => carregarMovimentacoes(1).catch((erro) => window.alert(erro.message)));
  $('#filtrar-abastecimentos').addEventListener('click', () => carregarAbastecimentos(1).catch((erro) => window.alert(erro.message)));
  $('#filtrar-ocorrencias').addEventListener('click', () => carregarOcorrencias(1).catch((erro) => window.alert(erro.message)));
  $('#filtrar-manutencoes').addEventListener('click', () => carregarManutencoes(1).catch((erro) => window.alert(erro.message)));
  $('#carregar-vistorias').addEventListener('click', () => carregarVistorias().catch((erro) => window.alert(erro.message)));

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
      evento.target.reset();
      await carregarVeiculos(1);
      await carregarVeiculosSelect();
    } catch (erro) {
      window.alert(erro.message);
    }
  });

  $('#form-movimentacao').addEventListener('submit', async (evento) => {
    evento.preventDefault();
    const dados = new FormData(evento.target);
    try {
      await requisitar('POST', '/movimentacoes', {
        veiculo_id: Number(dados.get('veiculo_id')),
        motorista_id: Number(dados.get('motorista_id')),
      });
      evento.target.reset();
      aplicarPermissoes();
      await carregarMovimentacoes(1);
      await carregarVeiculos(estado.veiculos.pagina);
    } catch (erro) {
      window.alert(erro.message);
    }
  });

  $('#marcar-atrasadas').addEventListener('click', async () => {
    try {
      const dados = await requisitar('POST', '/movimentacoes/marcar-atrasadas');
      window.alert(`Movimentacoes marcadas: ${dados.marcadas}`);
      await carregarMovimentacoes(estado.movimentacoes.pagina);
    } catch (erro) {
      window.alert(erro.message);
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
      window.alert(erro.message);
    }
  });

  $('#form-abastecimento').addEventListener('submit', async (evento) => {
    evento.preventDefault();
    const dados = new FormData(evento.target);
    const corpo = new FormData();
    ['litros', 'valor_total', 'posto', 'hodometro', 'abastecido_em'].forEach((campo) => {
      corpo.append(campo, dados.get(campo));
    });
    const valorLitro = (dados.get('valor_litro') || '').trim();
    if (valorLitro) corpo.append('valor_litro', valorLitro);
    const arquivos = dados.getAll('arquivos').filter((arquivo) => arquivo && arquivo.name);
    arquivos.forEach((arquivo) => corpo.append('arquivos', arquivo));
    try {
      await requisitar('POST', '/abastecimentos', corpo);
      evento.target.reset();
      await carregarAbastecimentos(1);
    } catch (erro) {
      window.alert(erro.message);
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
      evento.target.reset();
      aplicarPermissoes();
      await carregarOcorrencias(1);
      await abrirOcorrencia(ocorrencia.id);
    } catch (erro) {
      window.alert(erro.message);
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
      window.alert(erro.message);
    }
  });

  $('#alterar-status-ocorrencia').addEventListener('click', async () => {
    if (!estado.ocorrencias.selecionada) return;
    try {
      await requisitar('PATCH', `/ocorrencias/${estado.ocorrencias.selecionada}/status`, { status: $('#ocorrencia-status').value });
      await carregarOcorrencias(estado.ocorrencias.pagina);
    } catch (erro) {
      window.alert(erro.message);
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
      window.alert(erro.message);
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
      evento.target.reset();
      aplicarPermissoes();
      await carregarManutencoes(1);
      await abrirManutencao(ordem.id);
    } catch (erro) {
      window.alert(erro.message);
    }
  });

  $('#alterar-status-manutencao').addEventListener('click', async () => {
    if (!estado.manutencoes.selecionada) return;
    try {
      await requisitar('PATCH', `/manutencoes/${estado.manutencoes.selecionada}/status`, { status: $('#manutencao-status').value });
      await carregarManutencoes(estado.manutencoes.pagina);
    } catch (erro) {
      window.alert(erro.message);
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
      window.alert(erro.message);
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
      window.alert(erro.message);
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
  aplicarPermissoes();
  const agora = new Date();
  agora.setMinutes(agora.getMinutes() - agora.getTimezoneOffset());
  const campoData = $('#form-abastecimento [name="abastecido_em"]');
  if (campoData) campoData.value = agora.toISOString().slice(0, 16);
  await carregarVeiculosSelect();
  await carregarVeiculos(1);
}

document.addEventListener('DOMContentLoaded', iniciar);