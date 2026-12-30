Set-Location C:\MINHA-FROTA
$utf8 = New-Object System.Text.UTF8Encoding($false)

function Trocar-Bloco($caminho, $alvo, $novo, $etiqueta) {
  $cheio = Join-Path (Get-Location).Path $caminho
  $texto = ([System.IO.File]::ReadAllText($cheio)).Replace("`r`n", "`n")
  $alvo = $alvo.Replace("`r`n", "`n")
  $novo = $novo.Replace("`r`n", "`n")
  if (!$texto.Contains($alvo)) { Write-Host "$etiqueta : ALVO NAO ENCONTRADO"; return }
  if ($texto.Contains($novo)) { Write-Host "$etiqueta : ja aplicado"; return }
  $texto = $texto.Replace($alvo, $novo)
  [System.IO.File]::WriteAllText($cheio, $texto, $utf8)
  Write-Host "$etiqueta : aplicado"
}

function Trocar-Regex($caminho, $padrao, $substituicao, $marcador, $etiqueta) {
  $cheio = Join-Path (Get-Location).Path $caminho
  $texto = ([System.IO.File]::ReadAllText($cheio)).Replace("`r`n", "`n")
  if ($marcador -and $texto.Contains($marcador)) { Write-Host "$etiqueta : ja aplicado"; return }
  if (-not [regex]::IsMatch($texto, $padrao)) { Write-Host "$etiqueta : PADRAO NAO ENCONTRADO"; return }
  $texto = [regex]::Replace($texto, $padrao, $substituicao)
  [System.IO.File]::WriteAllText($cheio, $texto, $utf8)
  Write-Host "$etiqueta : aplicado"
}

function Anexar-Se-Novo($caminho, $marcador, $conteudo, $etiqueta) {
  $cheio = Join-Path (Get-Location).Path $caminho
  $texto = ([System.IO.File]::ReadAllText($cheio)).Replace("`r`n", "`n")
  if ($texto.Contains($marcador)) { Write-Host "$etiqueta : ja presente"; return }
  [System.IO.File]::WriteAllText($cheio, $texto.TrimEnd() + "`n" + $conteudo + "`n", $utf8)
  Write-Host "$etiqueta : anexado"
}

# ---------- 0. rename do modulo da API (caso o Bloco A nao tenha rodado) ----------
$plural = Join-Path (Get-Location).Path 'backend\app\api\v1\destinos.py'
$unico = Join-Path (Get-Location).Path 'backend\app\api\v1\destino.py'
if ((Test-Path $plural) -and !(Test-Path $unico)) { Rename-Item $plural 'destino.py'; Write-Host 'modulo api : renomeado para destino.py' }
elseif (Test-Path $unico) { Write-Host 'modulo api : destino.py ja no lugar' }
else { Write-Host 'modulo api : NENHUM dos dois encontrado' }

# ---------- 1. backend: schemas e servico da movimentacao ----------
Trocar-Bloco 'backend\app\schemas\movimentacao.py' @'
class MovimentacaoSolicitar(SchemaEntrada):
    """Pedido de veiculo. O solicitante vem da sessao, nunca do corpo."""

    veiculo_id: int
'@ @'
class MovimentacaoSolicitar(SchemaEntrada):
    """Pedido de veiculo. O solicitante vem da sessao, nunca do corpo."""

    veiculo_id: int
    destinos: list[str] = Field(default_factory=list)
'@ 'schema movimentacao : entrada com destinos'

Trocar-Bloco 'backend\app\schemas\movimentacao.py' @'
    atrasada: bool
    tem_anotacao: bool = False
    criado_em: datetime
    atualizado_em: datetime
'@ @'
    atrasada: bool
    tem_anotacao: bool = False
    destinos: list[str] = Field(default_factory=list)
    criado_em: datetime
    atualizado_em: datetime
'@ 'schema movimentacao : saida com destinos'

Trocar-Bloco 'backend\app\services\movimentacao.py' @'
from app.schemas.movimentacao import (
    AnotacaoCriar,
    MovimentacaoEncerrar,
    MovimentacaoIniciar,
    MovimentacaoSolicitar,
)
'@ @'
from app.schemas.movimentacao import (
    AnotacaoCriar,
    MovimentacaoEncerrar,
    MovimentacaoIniciar,
    MovimentacaoSolicitar,
)
from app.services.destino import DestinoServico
'@ 'servico movimentacao : import DestinoServico'

Trocar-Bloco 'backend\app\services\movimentacao.py' @'
        movimentacao = self.movimentacoes.criar(
            {
                "veiculo_id": veiculo.id,
                "motorista_id": motorista.id,
                "usuario_solicitante_id": usuario_solicitante_id,
                "status": StatusMovimentacao.PENDENTE,
            }
        )
        self.db.commit()
        return movimentacao
'@ @'
        movimentacao = self.movimentacoes.criar(
            {
                "veiculo_id": veiculo.id,
                "motorista_id": motorista.id,
                "usuario_solicitante_id": usuario_solicitante_id,
                "status": StatusMovimentacao.PENDENTE,
            }
        )
        self.destinos.registrar_da_solicitacao(movimentacao.id, dados.destinos)
        self.db.commit()
        return movimentacao
'@ 'servico movimentacao : solicitar grava destinos'

Trocar-Bloco 'backend\app\services\movimentacao.py' @'
        for item in lista:
            item.motorista_nome = nomes.get(item.motorista_id)
            item.veiculo_placa = placas.get(item.veiculo_id)
            item.veiculo_marca_modelo = modelos.get(item.veiculo_id)
            item.tem_anotacao = item.id in com_anotacao
'@ @'
        destinos = self.destinos.nomes_por_movimentacoes(
            [item.id for item in lista]
        )

        for item in lista:
            item.motorista_nome = nomes.get(item.motorista_id)
            item.veiculo_placa = placas.get(item.veiculo_id)
            item.veiculo_marca_modelo = modelos.get(item.veiculo_id)
            item.tem_anotacao = item.id in com_anotacao
            item.destinos = destinos.get(item.id, [])
'@ 'servico movimentacao : rotular anexa destinos'

# ---------- 2. tema claro (styles.css) ----------
Trocar-Bloco 'frontend\styles.css' @'
:root {
  --fundo: #0f1419;
  --superficie: #171d24;
  --superficie-alta: #1f272f;
  --borda: #2b353f;
  --texto: #e6edf3;
  --texto-fraco: #93a1b0;
  --acento: #3d8bfd;
  --ok: #3fb950;
  --alerta: #d29922;
  --erro: #f85149;
  --toque: 44px;
  --raio: 8px;
  --altura-abas: 3.25rem;
}
'@ @'
:root {
  --fundo: #f5f7fa;
  --superficie: #ffffff;
  --superficie-alta: #eef1f5;
  --borda: #c9d2dc;
  --texto: #10161c;
  --texto-fraco: #5a6673;
  --acento: #2563eb;
  --laranja: #e8710a;
  --ok: #1a7f37;
  --alerta: #9a6700;
  --erro: #cf222e;
  --toque: 44px;
  --raio: 8px;
  --altura-abas: 3.25rem;
}
'@ 'tema claro : raiz aplicado'

Anexar-Se-Novo 'frontend\styles.css' 'Destaques do tema claro' @'
/* === Destaques do tema claro (azul e laranja) === */
.aba.ativa { border-color: var(--laranja); }
.destaque-mov {
  border: 1px solid var(--laranja);
  box-shadow: 0 6px 20px rgba(232, 113, 10, 0.18);
  background: linear-gradient(180deg, rgba(232, 113, 10, 0.10), rgba(232, 113, 10, 0.02));
}
.tabela tbody tr:hover { background: rgba(37, 99, 235, 0.07); }
.modal::backdrop { background: rgba(15, 23, 42, 0.45); }
.selo.solicitante { color: #2ea043; border-color: #2ea043; }
.checks { display: flex; flex-wrap: wrap; gap: 0.5rem 1.25rem; padding: 0.25rem 0; }
.checks label { display: inline-flex; align-items: center; gap: 0.4rem; font-weight: 500; }
'@ 'tema claro : overrides anexados'

# ---------- 3. index.html ----------
Trocar-Regex 'frontend\index.html' '<meta name="theme-color" content="[^"]*"' '<meta name="theme-color" content="#f5f7fa"' 'content="#f5f7fa"' 'html : theme-color claro'

Trocar-Bloco 'frontend\index.html' '<tr><th>ID</th><th>Veiculo</th><th>Solicitante</th><th>Status</th><th>Solicitada</th><th>Acoes</th></tr>' '<tr><th>ID</th><th>Veiculo</th><th>Solicitante</th><th>Status</th><th>Solicitada</th><th>Destino</th><th>Acoes</th></tr>' 'html : coluna Destino no cartaz'

Trocar-Bloco 'frontend\index.html' @'
        <div class="grade">
          <label>Veiculo
            <select name="veiculo_id" data-select-veiculo="" required=""></select>
          </label>
        </div>
        <button type="submit">Solicitar</button>
'@ @'
        <div class="grade">
          <label>Veiculo
            <select name="veiculo_id" data-select-veiculo="" required=""></select>
          </label>
        </div>
        <div class="grade" id="grade-destinos">
          <label>Destinos</label>
          <div class="checks" id="checks-destinos">
            <span class="vazio">Carregando destinos...</span>
          </div>
        </div>
        <button type="submit">Solicitar</button>
'@ 'html : checkboxes de destinos'

# ---------- 4. app.js ----------
$jsJaTem = ([System.IO.File]::ReadAllText((Join-Path (Get-Location).Path 'frontend\app.js'))).Contains('gerenciarDestinos')
if ($jsJaTem) {
  Write-Host 'js : permissoes de destino : ja aplicado'
} else {
  Trocar-Bloco 'frontend\app.js' @'
  manutencao: ['administrador', 'gestor'],
};
'@ @'
  manutencao: ['administrador', 'gestor'],
  gerenciarDestinos: ['administrador'],
  verDestino: ['administrador', 'gestor', 'portaria', 'solicitante'],
};
'@ 'js : permissoes de destino'
}

Trocar-Regex 'frontend\app.js' "solicitante:\s*\[[^\]]*abastecimentos[^\]]*\]" "solicitante: ['veiculos', 'movimentacoes', 'ocorrencias']," "solicitante: ['veiculos', 'movimentacoes', 'ocorrencias']," 'js : oculta Abastecimentos do solicitante'

Trocar-Bloco 'frontend\app.js' 'function renderMovimentacoes() {' @'
function acoesComDestino(movimentacao) {
  const botoes = acoesMovimentacao(movimentacao);
  botoes.push({
    rotulo: 'Destino',
    acao: 'verDestino',
    aoClicar: () => abrirDestino(movimentacao),
  });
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
'@ 'js : botoes Destino (helpers)'

Trocar-Bloco 'frontend\app.js' '    const acoes = celulaAcoes(acoesMovimentacao(movimentacao));' '    const acoes = celulaAcoes(acoesComDestino(movimentacao));' 'js : Destino na listagem'

Trocar-Bloco 'frontend\app.js' @'
      movimentacao.motorista_nome || movimentacao.motorista_id,
      selo(movimentacao.status),
      dataHora(movimentacao.solicitada_em),
      celulaAcoes(acoesMovimentacao(movimentacao))
    ]));
'@ @'
      movimentacao.motorista_nome || movimentacao.motorista_id,
      selo(movimentacao.status),
      dataHora(movimentacao.solicitada_em),
      movimentacao.destinos && movimentacao.destinos.length
        ? movimentacao.destinos.join(', ')
        : '-',
      celulaAcoes(acoesComDestino(movimentacao))
    ]));
'@ 'js : coluna Destino no cartaz'

Trocar-Bloco 'frontend\app.js' @'
      await requisitar('POST', '/movimentacoes', {
        veiculo_id: Number(dados.get('veiculo_id')),
      });
'@ @'
      await requisitar('POST', '/movimentacoes', {
        veiculo_id: Number(dados.get('veiculo_id')),
        destinos: $$('#checks-destinos input:checked').map((item) => item.value),
      });
'@ 'js : solicitacao envia destinos'

Trocar-Bloco 'frontend\app.js' @'
  await carregarVeiculosSelect();
  const permitidas = ABAS_POR_PERFIL[estado.sessao.perfil] || ['painel'];
'@ @'
  await carregarVeiculosSelect();
  await carregarOpcoesDestinos();
  const permitidas = ABAS_POR_PERFIL[estado.sessao.perfil] || ['painel'];
'@ 'js : inicializacao carrega destinos'

Trocar-Bloco 'frontend\app.js' @'
    botao.hidden = !(permitidas && permitidas.includes(nome));
  });
}
'@ @'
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
}
'@ 'js : aplicarPermissoes (vincular + so-solicitar)'

Trocar-Bloco 'frontend\app.js' @'
async function abrirOcorrencia(id) {
  estado.ocorrencias.selecionada = id;
  abrirDetalheOcorrencia(id);
  $('#ocorrencia-movimentacao').value = '';
  await listarAnexosOcorrencia();
}
'@ @'
async function abrirOcorrencia(id) {
  estado.ocorrencias.selecionada = id;
  abrirDetalheOcorrencia(id);
  ocultarVincularOcorrencia();
  $('#ocorrencia-movimentacao').value = '';
  await listarAnexosOcorrencia();
}
'@ 'js : abrirOcorrencia oculta vincular'

Anexar-Se-Novo 'frontend\app.js' 'cartao-destinos' @'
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
    const secao = document.getElementById('aba-usuarios');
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
    const alvo = document.getElementById('aba-usuarios');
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
'@ 'modulo destinos'