/* BI do Minha Frota.
   Le o codigo de acesso da sessao e desenha KPIs, graficos e tabelas. */

(function () {
  const API = '/api/v1';
  const CHAVE_SESSAO = 'mf.sessao';
  const CHAVE_CODIGO = 'mf.codigo';
  const PERFIS = ['administrador', 'gestor'];
  const MOEDA = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' });
  const INTEIRO = new Intl.NumberFormat('pt-BR');
  const CORES = ['#4f9cf9', '#f2a541', '#e05c5c', '#4fbf8b', '#9b7bf0', '#8a8f98'];

  const estado = { dados: null, inicio: '', fim: '', veiculoId: '' };

  function $(seletor) {
    return document.querySelector(seletor);
  }

  function escapar(valor) {
    const mapa = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
    return String(valor === null || valor === undefined ? '' : valor)
      .replace(/[&<>"']/g, function (c) { return mapa[c]; });
  }

  function num(valor) {
    const n = Number(valor);
    return Number.isFinite(n) ? n : 0;
  }

  function inteiro(valor) {
    return INTEIRO.format(num(valor));
  }

  function moeda(valor) {
    return MOEDA.format(num(valor));
  }

  function decimal(valor, casas) {
    if (valor === null || valor === undefined || valor === '') return '-';
    return num(valor).toLocaleString('pt-BR', {
      minimumFractionDigits: casas,
      maximumFractionDigits: casas,
    });
  }

  function dataCurta(iso) {
    const partes = String(iso || '').split('-');
    return partes.length === 3 ? partes[2] + '/' + partes[1] : String(iso || '');
  }

  function isoHoje() {
    const agora = new Date();
    agora.setMinutes(agora.getMinutes() - agora.getTimezoneOffset());
    return agora.toISOString().slice(0, 10);
  }

  function isoMenos(dias) {
    const alvo = new Date();
    alvo.setDate(alvo.getDate() - (dias - 1));
    alvo.setMinutes(alvo.getMinutes() - alvo.getTimezoneOffset());
    return alvo.toISOString().slice(0, 10);
  }

  function criar(tag, atributos) {
    const no = document.createElementNS('http://www.w3.org/2000/svg', tag);
    Object.keys(atributos || {}).forEach(function (chave) {
      no.setAttribute(chave, atributos[chave]);
    });
    return no;
  }

  function legenda(series) {
    const caixa = document.createElement('div');
    caixa.className = 'bi-legenda';
    series.forEach(function (serie) {
      const item = document.createElement('span');
      item.className = 'bi-legenda-item';
      const cor = document.createElement('span');
      cor.className = 'bi-legenda-cor';
      cor.style.background = serie.cor;
      const rotulo = document.createElement('span');
      rotulo.textContent = serie.rotulo;
      item.append(cor, rotulo);
      caixa.appendChild(item);
    });
    return caixa;
  }

  function barrasAgrupadas(pontos, series) {
    const largura = 720;
    const altura = 260;
    const margem = { topo: 18, direita: 12, base: 34, esquerda: 46 };
    const larg = largura - margem.esquerda - margem.direita;
    const alt = altura - margem.topo - margem.base;
    let maximo = 1;
    pontos.forEach(function (ponto) {
      series.forEach(function (serie) {
        maximo = Math.max(maximo, num(ponto.valores[serie.chave]));
      });
    });

    const svg = criar('svg', {
      viewBox: '0 0 ' + largura + ' ' + altura,
      class: 'bi-svg',
      role: 'img',
    });

    for (let passo = 0; passo <= 4; passo += 1) {
      const y = margem.topo + (alt * passo) / 4;
      svg.appendChild(criar('line', {
        x1: margem.esquerda, y1: y,
        x2: largura - margem.direita, y2: y,
        class: 'bi-grade-linha',
      }));
      const rotulo = criar('text', {
        x: margem.esquerda - 8, y: y + 4,
        class: 'bi-eixo', 'text-anchor': 'end',
      });
      rotulo.textContent = inteiro(Math.round(maximo - (maximo * passo) / 4));
      svg.appendChild(rotulo);
    }

    const passo = larg / Math.max(1, pontos.length);
    const larguraBarra = Math.max(2, (passo * 0.7) / series.length);
    const salto = Math.max(1, Math.ceil(pontos.length / 12));

    pontos.forEach(function (ponto, indice) {
      const base = margem.esquerda + passo * indice;
      series.forEach(function (serie, ordem) {
        const valor = num(ponto.valores[serie.chave]);
        const alturaBarra = (valor / maximo) * alt;
        svg.appendChild(criar('rect', {
          x: base + passo * 0.15 + larguraBarra * ordem,
          y: margem.topo + alt - alturaBarra,
          width: larguraBarra,
          height: valor > 0 ? Math.max(alturaBarra, 1) : 0,
          fill: serie.cor,
          rx: 2,
        }));
      });
      if (indice % salto === 0) {
        const rotulo = criar('text', {
          x: base + passo / 2, y: altura - 12,
          class: 'bi-eixo', 'text-anchor': 'middle',
        });
        rotulo.textContent = ponto.rotulo;
        svg.appendChild(rotulo);
      }
    });

    return svg;
  }

  function areaSimples(pontos, series) {
    const largura = 720;
    const altura = 260;
    const margem = { topo: 18, direita: 12, base: 34, esquerda: 56 };
    const larg = largura - margem.esquerda - margem.direita;
    const alt = altura - margem.topo - margem.base;
    let maximo = 1;
    pontos.forEach(function (ponto) {
      series.forEach(function (serie) {
        maximo = Math.max(maximo, num(ponto.valores[serie.chave]));
      });
    });

    const svg = criar('svg', {
      viewBox: '0 0 ' + largura + ' ' + altura,
      class: 'bi-svg',
      role: 'img',
    });

    for (let passo = 0; passo <= 4; passo += 1) {
      const y = margem.topo + (alt * passo) / 4;
      svg.appendChild(criar('line', {
        x1: margem.esquerda, y1: y,
        x2: largura - margem.direita, y2: y,
        class: 'bi-grade-linha',
      }));
      const rotulo = criar('text', {
        x: margem.esquerda - 8, y: y + 4,
        class: 'bi-eixo', 'text-anchor': 'end',
      });
      rotulo.textContent = inteiro(Math.round(maximo - (maximo * passo) / 4));
      svg.appendChild(rotulo);
    }

    const passo = pontos.length > 1 ? larg / (pontos.length - 1) : larg;
    const salto = Math.max(1, Math.ceil(pontos.length / 12));

    series.forEach(function (serie) {
      const coordenadas = pontos.map(function (ponto, indice) {
        const valor = num(ponto.valores[serie.chave]);
        return {
          x: margem.esquerda + passo * indice,
          y: margem.topo + alt - (valor / maximo) * alt,
        };
      });
      if (!coordenadas.length) return;

      const linha = coordenadas
        .map(function (ponto, indice) {
          return (indice === 0 ? 'M' : 'L') + ponto.x + ' ' + ponto.y;
        })
        .join(' ');
      const fechamento = 'L' + coordenadas[coordenadas.length - 1].x + ' '
        + (margem.topo + alt) + ' L' + coordenadas[0].x + ' '
        + (margem.topo + alt) + ' Z';

      svg.appendChild(criar('path', {
        d: linha + ' ' + fechamento,
        fill: serie.cor,
        opacity: '0.16',
      }));
      svg.appendChild(criar('path', {
        d: linha,
        fill: 'none',
        stroke: serie.cor,
        'stroke-width': '2',
      }));
    });

    pontos.forEach(function (ponto, indice) {
      if (indice % salto !== 0) return;
      const rotulo = criar('text', {
        x: margem.esquerda + passo * indice,
        y: altura - 12,
        class: 'bi-eixo',
        'text-anchor': 'middle',
      });
      rotulo.textContent = ponto.rotulo;
      svg.appendChild(rotulo);
    });

    return svg;
  }

  function barrasHorizontais(itens) {
    const caixa = document.createElement('div');
    caixa.className = 'bi-barras';
    const maximo = Math.max(1, ...itens.map(function (item) { return num(item.valor); }));
    itens.forEach(function (item, indice) {
      const linha = document.createElement('div');
      linha.className = 'bi-barra-linha';

      const rotulo = document.createElement('span');
      rotulo.textContent = item.rotulo;

      const trilho = document.createElement('span');
      trilho.className = 'bi-barra-trilho';
      const preenchida = document.createElement('span');
      preenchida.className = 'bi-barra-preenchida';
      preenchida.style.width = ((num(item.valor) / maximo) * 100) + '%';
      preenchida.style.background = CORES[indice % CORES.length];
      trilho.appendChild(preenchida);

      const valor = document.createElement('span');
      valor.className = 'bi-barra-valor';
      valor.textContent = inteiro(item.valor);

      linha.append(rotulo, trilho, valor);
      caixa.appendChild(linha);
    });
    return caixa;
  }

  function kpi(rotulo, valor, detalhe) {
    return '<article class="bi-kpi">'
      + '<span class="bi-kpi-rotulo">' + escapar(rotulo) + '</span>'
      + '<strong class="bi-kpi-valor">' + escapar(valor) + '</strong>'
      + '<span class="bi-kpi-detalhe">' + escapar(detalhe) + '</span>'
      + '</article>';
  }

  function renderKpis(dados) {
    const r = dados.resumo;
    $('#bi-kpis').innerHTML = [
      kpi('Movimentacoes', inteiro(r.movimentacoes_total), r.dias + ' dia(s) no periodo'),
      kpi('Km rodados', inteiro(r.km_rodados), 'movimentacoes encerradas'),
      kpi('Litros', decimal(r.litros_total, 1), r.abastecimentos_total + ' abastecimento(s)'),
      kpi('Combustivel', moeda(r.valor_abastecimento), 'preco medio ' + moeda(r.preco_medio_litro)),
      kpi('Km por litro', decimal(r.km_por_litro, 2), 'media do periodo'),
      kpi('Manutencao', moeda(r.valor_manutencao), r.ordens_concluidas + ' ordem(ns) concluida(s)'),
      kpi('Custo por km', moeda(r.custo_por_km), 'total ' + moeda(r.custo_total)),
    ].join('');
  }

  function renderGraficos(dados) {
    const pontos = dados.serie.map(function (ponto) {
      return {
        rotulo: dataCurta(ponto.dia),
        valores: {
          saidas: ponto.saidas,
          retornos: ponto.retornos,
          abastecimento: ponto.valor_abastecimento,
          ordens: ponto.ordens_concluidas,
        },
      };
    });

    const alvoMov = $('#grafico-movimentacoes');
    alvoMov.innerHTML = '';
    const seriesMov = [
      { chave: 'saidas', rotulo: 'Saidas', cor: CORES[0] },
      { chave: 'retornos', rotulo: 'Retornos', cor: CORES[3] },
    ];
    alvoMov.append(barrasAgrupadas(pontos, seriesMov), legenda(seriesMov));

    const alvoCusto = $('#grafico-custo');
    alvoCusto.innerHTML = '';
    const seriesCusto = [
      { chave: 'abastecimento', rotulo: 'Abastecimento (R$)', cor: CORES[1] },
    ];
    alvoCusto.append(areaSimples(pontos, seriesCusto), legenda(seriesCusto));

    const alvoOcorrencias = $('#grafico-ocorrencias');
    alvoOcorrencias.innerHTML = '';
    alvoOcorrencias.appendChild(barrasHorizontais([
      { rotulo: 'Arranhao', valor: dados.por_tipo_ocorrencia.arranhao },
      { rotulo: 'Batida leve', valor: dados.por_tipo_ocorrencia.batida_leve },
      { rotulo: 'Batida grave', valor: dados.por_tipo_ocorrencia.batida_grave },
      { rotulo: 'Outros', valor: dados.por_tipo_ocorrencia.outro },
    ]));

    const alvoOrdens = $('#grafico-ordens');
    alvoOrdens.innerHTML = '';
    alvoOrdens.appendChild(barrasHorizontais([
      { rotulo: 'Aberta', valor: dados.por_status_ordem.aberta },
      { rotulo: 'Em andamento', valor: dados.por_status_ordem.em_andamento },
      { rotulo: 'Concluida', valor: dados.por_status_ordem.concluida },
      { rotulo: 'Cancelada', valor: dados.por_status_ordem.cancelada },
    ]));
  }

  function celulas(valores) {
    return valores.map(function (valor) {
      return '<td>' + escapar(valor) + '</td>';
    }).join('');
  }

  function marcaModelo(item) {
    return [item.marca, item.modelo].filter(Boolean).join(' ') || '-';
  }

  function renderTabelas(dados) {
    const consumo = $('#corpo-consumo');
    if (!dados.consumo_por_veiculo.length) {
      consumo.innerHTML = '<tr><td colspan="9">nenhum abastecimento no periodo</td></tr>';
    } else {
      consumo.innerHTML = dados.consumo_por_veiculo.map(function (item) {
        return '<tr>' + celulas([
          item.veiculo_id,
          item.placa,
          marcaModelo(item),
          item.abastecimentos,
          decimal(item.litros, 1),
          moeda(item.valor),
          inteiro(item.km_rodados),
          decimal(item.km_por_litro, 2),
          moeda(item.custo_por_km),
        ]) + '</tr>';
      }).join('');
    }

    const custo = $('#corpo-custo');
    if (!dados.custo_por_veiculo.length) {
      custo.innerHTML = '<tr><td colspan="6">nenhum custo no periodo</td></tr>';
    } else {
      custo.innerHTML = dados.custo_por_veiculo.map(function (item) {
        return '<tr>' + celulas([
          item.veiculo_id,
          item.placa,
          marcaModelo(item),
          moeda(item.abastecimento),
          moeda(item.manutencao),
          moeda(item.total),
        ]) + '</tr>';
      }).join('');
    }

    const hodometro = $('#corpo-hodometro');
    if (!dados.hodometro_por_veiculo || !dados.hodometro_por_veiculo.length) {
      hodometro.innerHTML = '<tr><td colspan="4">nenhum veiculo ativo</td></tr>';
    } else {
      hodometro.innerHTML = dados.hodometro_por_veiculo.map(function (item) {
        return '<tr>' + celulas([
          item.veiculo_id,
          item.placa,
          marcaModelo(item),
          inteiro(item.hodometro_atual),
        ]) + '</tr>';
      }).join('');
    }
  }

  function render(dados) {
    renderKpis(dados);
    renderGraficos(dados);
    renderTabelas(dados);
  }

  function parametros() {
    const params = new URLSearchParams();
    if (estado.inicio) params.set('inicio', estado.inicio);
    if (estado.fim) params.set('fim', estado.fim);
    if (estado.veiculoId) params.set('veiculo_id', estado.veiculoId);
    return params;
  }

  async function carregar() {
    const alvo = $('#bi-estado');
    alvo.textContent = 'Carregando...';
    try {
      const resposta = await fetch(API + '/bi?' + parametros().toString(), {
        headers: { 'X-Codigo-Acesso': sessionStorage.getItem(CHAVE_CODIGO) || '' },
      });
      const dados = await resposta.json();
      if (!resposta.ok) {
        throw new Error(dados && dados.detalhe ? dados.detalhe : String(resposta.status));
      }
      estado.dados = dados;
      render(dados);
      alvo.textContent = 'Periodo de ' + dataCurta(dados.resumo.inicio)
        + ' a ' + dataCurta(dados.resumo.fim)
        + ' - ' + dados.resumo.dias + ' dia(s).';
    } catch (erro) {
      alvo.textContent = 'Falha ao carregar o BI: ' + erro.message;
    }
  }

  async function exportar() {
    const alvo = $('#bi-estado');
    try {
      const resposta = await fetch(API + '/bi/exportar.csv?' + parametros().toString(), {
        headers: { 'X-Codigo-Acesso': sessionStorage.getItem(CHAVE_CODIGO) || '' },
      });
      if (!resposta.ok) {
        const dados = await resposta.json();
        throw new Error(dados && dados.detalhe ? dados.detalhe : String(resposta.status));
      }
      const blob = await resposta.blob();
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = 'bi_' + estado.inicio + '_' + estado.fim + '.csv';
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
      alvo.textContent = 'CSV gerado para o periodo selecionado.';
    } catch (erro) {
      alvo.textContent = 'Falha ao exportar: ' + erro.message;
    }
  }

  async function carregarVeiculos() {
    const seletor = $('#filtro-veiculo');
    if (!seletor) return;
    try {
      const resposta = await fetch(API + '/veiculos?pagina=1&tamanho=100', {
        headers: { 'X-Codigo-Acesso': sessionStorage.getItem(CHAVE_CODIGO) || '' },
      });
      const dados = await resposta.json();
      if (!resposta.ok) {
        throw new Error(dados && dados.detalhe ? dados.detalhe : String(resposta.status));
      }
      const itens = dados.itens || [];
      seletor.innerHTML = '<option value="">TODOS</option>' + itens.map(function (item) {
        var nome = [item.marca, item.modelo].filter(Boolean).join(' ') || '-';
        return '<option value="' + item.id + '">' + escapar(item.placa + ' - ' + nome) + '</option>';
      }).join('');
      seletor.value = estado.veiculoId;
    } catch (erro) {
      seletor.innerHTML = '<option value="">TODOS</option>';
      seletor.value = '';
    }
  }

  function dataBR(iso) {
    if (!iso || iso.length < 10) return iso || '';
    const partes = iso.split('-');
    return partes[2] + '/' + partes[1] + '/' + partes[0];
  }

  function atualizarPeriodo(inicio, fim) {
    const texto = 'Periodo: ' + dataBR(inicio) + ' a ' + dataBR(fim);
    $('#bi-periodo-atual').textContent = texto;
    $('#bi-impressao-periodo').textContent = texto;
  }

  function aplicarPeriodo(inicio, fim) {
    estado.inicio = inicio;
    estado.fim = fim;
    $('#filtro-inicio').value = inicio;
    $('#filtro-fim').value = fim;
    atualizarPeriodo(inicio, fim);
    carregar();
  }

  function ligarEventos() {
    const modalPeriodo = $('#modal-periodo');
    $('#abrir-periodo').addEventListener('click', function () {
      modalPeriodo.showModal();
    });
    $('#fechar-periodo').addEventListener('click', function () {
      modalPeriodo.close();
    });
    modalPeriodo.addEventListener('click', function (evento) {
      if (evento.target === modalPeriodo) modalPeriodo.close();
    });
    $('#aplicar').addEventListener('click', function () {
      const inicio = $('#filtro-inicio').value;
      const fim = $('#filtro-fim').value;
      if (!inicio || !fim) {
        window.alert('Informe as duas datas do periodo.');
        return;
      }
      aplicarPeriodo(inicio, fim);
      modalPeriodo.close();
    });

    document.querySelectorAll('[data-dias]').forEach(function (botao) {
      botao.addEventListener('click', function () {
        const dias = Number(botao.dataset.dias);
        aplicarPeriodo(isoMenos(dias), isoHoje());
        modalPeriodo.close();
      });
    });

    document.querySelectorAll('[data-mes]').forEach(function (botao) {
      botao.addEventListener('click', function () {
        const hoje = isoHoje();
        aplicarPeriodo(hoje.slice(0, 8) + '01', hoje);
        modalPeriodo.close();
      });
    });

    $('#exportar').addEventListener('click', exportar);
    $('#imprimir').addEventListener('click', function () { window.print(); });

    $('#filtro-veiculo').addEventListener('change', function () {
      estado.veiculoId = $('#filtro-veiculo').value;
      carregar();
    });

    $('#sair').addEventListener('click', function () {
      sessionStorage.removeItem(CHAVE_SESSAO);
      sessionStorage.removeItem(CHAVE_CODIGO);
      window.location.replace('/login.html');
    });
  }

  async function iniciar() {
    const sessao = sessionStorage.getItem(CHAVE_SESSAO);
    const codigo = sessionStorage.getItem(CHAVE_CODIGO);
    if (!sessao || !codigo) {
      window.location.replace('/login.html');
      return;
    }
    try {
      const resposta = await fetch(API + '/sessao', {
        headers: { 'X-Codigo-Acesso': codigo },
      });
      if (!resposta.ok) throw new Error('sessao invalida');
      const usuario = await resposta.json();
      if (!PERFIS.includes(usuario.perfil)) {
        $('#carregando').textContent = 'BI disponivel apenas para administrador e gestor.';
        return;
      }
      $('#usuario-nome').textContent = usuario.nome;
      const perfil = $('#usuario-perfil');
      perfil.className = 'selo ' + usuario.perfil;
      perfil.textContent = usuario.perfil;
      $('#usuario').hidden = false;
      $('#conteudo').hidden = false;
      $('#carregando').hidden = true;
      ligarEventos();
      carregarVeiculos();
      aplicarPeriodo(isoMenos(30), isoHoje());
    } catch (erro) {
      sessionStorage.removeItem(CHAVE_SESSAO);
      sessionStorage.removeItem(CHAVE_CODIGO);
      window.location.replace('/login.html');
    }
  }

  document.addEventListener('DOMContentLoaded', iniciar);
})();