const API = '/api/v1';
const CHAVE_SESSAO = 'mf.sessao';
const CHAVE_CODIGO = 'mf.codigo';

const $ = (seletor) => document.querySelector(seletor);

function mostrarErro(mensagem) {
  const alvo = $('#login-erro');
  if (alvo) alvo.textContent = mensagem || '';
}

async function verificarApi() {
  const alvo = $('#login-api');
  if (!alvo) return;
  try {
    const resposta = await fetch('/saude');
    alvo.textContent = resposta.ok ? 'API respondendo.' : `API com status ${resposta.status}.`;
    alvo.className = resposta.ok ? 'login-api ok' : 'login-api erro';
  } catch (erro) {
    alvo.textContent = 'API indisponivel.';
    alvo.className = 'login-api erro';
  }
}

async function entrar(evento) {
  evento.preventDefault();
  const campo = $('#codigo');
  const botao = $('#entrar');
  const codigo = (campo.value || '').replace(/\D/g, '');
  if (codigo.length !== 8) {
    mostrarErro('Informe os 8 digitos do codigo de acesso.');
    campo.focus();
    return;
  }
  mostrarErro('');
  botao.disabled = true;
  try {
    const resposta = await fetch(`${API}/sessao`, { headers: { 'X-Codigo-Acesso': codigo } });
    const dados = await resposta.json().catch(() => ({}));
    if (!resposta.ok) {
      mostrarErro(dados.detalhe || `Falha ao entrar (${resposta.status}).`);
      return;
    }
    sessionStorage.setItem(CHAVE_SESSAO, JSON.stringify(dados));
    sessionStorage.setItem(CHAVE_CODIGO, codigo);
    window.location.replace('/');
  } catch (erro) {
    mostrarErro('Nao foi possivel falar com a API.');
  } finally {
    botao.disabled = false;
  }
}

function iniciar() {
  const campo = $('#codigo');
  if (campo) {
    campo.addEventListener('input', () => {
      campo.value = campo.value.replace(/\D/g, '').slice(0, 8);
    });
    campo.focus();
  }
  $('#form-login').addEventListener('submit', entrar);
  verificarApi();
}

document.addEventListener('DOMContentLoaded', iniciar);