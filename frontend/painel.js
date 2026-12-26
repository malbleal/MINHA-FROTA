/* Painel de indicadores do Minha Frota.
   Carrega sozinho sempre que a aba do painel fica visivel e mostra o
   botao BI apenas para os perfis administrador e gestor. */

const PAINEL_API = '/api/v1/painel';
const PAINEL_CHAVE_CODIGO = 'mf.codigo';
const PAINEL_PERFIS_BI = ['administrador', 'gestor'];

const PAINEL_MOEDA = new Intl.NumberFormat('pt-BR', {
  style: 'currency',
  currency: 'BRL',
});

let painelUltimaTentativa = 0;

function painelCodigo() {
  const direto = sessionStorage.getItem(PAINEL_CHAVE_CODIGO);
  if (direto && /^\d{8}$/.test(direto)) return direto;
  for (let indice = 0; indice < sessionStorage.length; indice += 1) {
    const valor = sessionStorage.getItem(sessionStorage.key(indice));
    if (valor && /^\d{8}$/.test(valor)) return valor;
  }
  return null;
}

function painelTexto(valor) {
  const mapa = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
  return String(valor ?? '').replace(/[&<>"']/g, (caractere) => mapa[caractere]);
}

function painelCartao(rotulo, valor, detalhe) {
  return `<article class="painel-cartao">
    <span class="painel-rotulo">${painelTexto(rotulo)}</span>
    <strong class="painel-valor">${painelTexto(valor)}</strong>
    <span class="painel-detalhe">${painelTexto(detalhe)}</span>
  </article>`;
}

function painelLista(titulo, itens, formatar) {
  if (!itens.length) return '';
  const linhas = itens.map((item) => `<li>${formatar(item)}</li>`).join('');
  return `<div class="painel-bloco"><h3>${painelTexto(titulo)}</h3><ul>${linhas}</ul></div>`;
}

function painelRender(dados) {
  const indicadores = dados.indicadores || {};
  const cartoes = [
    painelCartao('Veiculos ativos', indicadores.veiculos_ativos, 'frota em operacao'),
    painelCartao('Disponiveis', indicadores.veiculos_disponiveis, 'prontos para reserva'),
    painelCartao('Reservados', indicadores.veiculos_reservados, 'aguardando liberacao'),
    painelCartao('Em uso', indicadores.veiculos_em_uso, 'na rua agora'),
    painelCartao('Em manutencao', indicadores.veiculos_em_manutencao, 'fora de operacao'),
    painelCartao('Saidas hoje', indicadores.saidas_hoje, 'liberacoes da portaria'),
    painelCartao('Retornos hoje', indicadores.retornos_hoje, 'encerramentos do dia'),
    painelCartao('Retornos atrasados', indicadores.retornos_atrasados, 'em uso vencido'),
    painelCartao('Combustivel no mes', PAINEL_MOEDA.format(Number(indicadores.combustivel_no_mes || 0)), 'abastecimentos'),
    painelCartao('Manutencao no mes', PAINEL_MOEDA.format(Number(indicadores.manutencao_concluida_no_mes || 0)), 'ordens concluidas'),
    painelCartao('Ordens em andamento', indicadores.ordens_em_andamento, 'manutencao aberta'),
    painelCartao('Ocorrencias abertas', indicadores.ocorrencias_abertas, 'sem resolucao'),
  ];
  document.getElementById('painel-cartoes').innerHTML = cartoes.join('');

  const alertas = [
    painelLista('CNH a vencer', dados.alertas_cnh || [], (motorista) =>
      `${painelTexto(motorista.nome)} - categoria ${painelTexto(motorista.cnh_categoria)} vence em ${painelTexto(motorista.cnh_validade)} (${painelTexto(motorista.cnh_situacao)})`),
    painelLista('Documentos a vencer', dados.alertas_documentos || [], (documento) =>
      `Veiculo ${painelTexto(documento.veiculo_id)} - ${painelTexto(documento.tipo)} valido ate ${painelTexto(documento.validade)}`),
    painelLista('Movimentacoes recentes', dados.movimentacoes_recentes || [], (movimentacao) =>
      `#${painelTexto(movimentacao.id)} veiculo ${painelTexto(movimentacao.veiculo_id)} - ${painelTexto(movimentacao.status)}`),
  ];
  document.getElementById('painel-alertas').innerHTML = alertas.join('');

  const atualizado = new Date(dados.atualizado_em).toLocaleString('pt-BR');
  document.getElementById('painel-estado').textContent = `Atualizado em ${atualizado}`;
}

async function carregarPainel() {
  painelUltimaTentativa = Date.now();
  const estado = document.getElementById('painel-estado');
  const codigo = painelCodigo();
  if (!codigo) {
    estado.textContent = 'Sessao sem codigo de acesso. Entre novamente.';
    return;
  }
  estado.textContent = 'Carregando indicadores...';
  try {
    const resposta = await fetch(PAINEL_API, {
      headers: { 'X-Codigo-Acesso': codigo },
    });
    if (!resposta.ok) {
      estado.textContent = `Falha ao carregar o painel (${resposta.status}).`;
      return;
    }
    painelRender(await resposta.json());
  } catch (erro) {
    estado.textContent = 'Falha de rede ao carregar o painel.';
  }
}

function painelVisivel() {
  const conteudo = document.getElementById('conteudo');
  const secao = document.getElementById('aba-painel');
  if (!secao || secao.hidden) return false;
  if (conteudo && conteudo.hidden) return false;
  return true;
}

function painelTentarCarregar() {
  if (!painelVisivel()) return;
  if (Date.now() - painelUltimaTentativa < 1000) return;
  carregarPainel();
}

function painelAtualizarBotaoBi() {
  const botao = document.getElementById('botao-bi');
  if (!botao) return;
  const selo = document.getElementById('usuario-perfil');
  const perfil = (selo ? selo.textContent : '').trim().toLowerCase();
  botao.hidden = !PAINEL_PERFIS_BI.includes(perfil);
}

document.addEventListener('DOMContentLoaded', () => {
  const botao = document.getElementById('painel-atualizar');
  if (botao) botao.addEventListener('click', carregarPainel);

  painelAtualizarBotaoBi();
  painelTentarCarregar();

  if (typeof MutationObserver === 'undefined') {
    window.setTimeout(painelTentarCarregar, 1200);
    return;
  }

  const observador = new MutationObserver(() => {
    painelAtualizarBotaoBi();
    painelTentarCarregar();
  });

  ['conteudo', 'aba-painel', 'usuario'].forEach((id) => {
    const alvo = document.getElementById(id);
    if (alvo) observador.observe(alvo, { attributes: true, attributeFilter: ['hidden', 'class', 'style'] });
  });

  const selo = document.getElementById('usuario-perfil');
  if (selo) observador.observe(selo, { childList: true, characterData: true, subtree: true });
});