'use strict';
// O painel desenha sempre a partir de C (o que o programa contou) e S (o que está na tela).
// Texto de outros jogadores só entra na página como texto: nada aqui usa innerHTML.

const DADOS = JSON.parse(document.getElementById('dados').textContent);
const $ = id => document.getElementById(id);
const agora = () => Date.now();

const C = {estado: 'desligado', meuIdioma: 'pt', deles: 'en', personas: [], chaves: [], gasto: {}, novidade: {}};
const S = {
  contato: null, tela: 'jogo', volta: 'jogo', ban: false, atualizar: false,
  falas: [], naFigurinha: null, vazioDesde: 0, avisou: false,
  aba: 'prontas', abaAuto: true, sug: null, diga: null, fecharDiga: false,
  dizendo: false, vez: 0, erroCampo: '', chave: {}, removendo: '', tom: null, erroTom: false, apagando: 0, naoSalvou: false,
};
const NOMES = {google: 'Google', claude: 'Claude', gpt: 'GPT'};
const PARAM = ['semchave', 'chave', 'credito', 'gasto', 'limite'];
const GUIA = ['conta', 'chaves', 'passo2', 'som'];

// textos
const textos = () => DADOS.textos[C.meuIdioma];
const encaixar = (texto, campos) => texto.replace(/\{(\w+)\}/g, (_, c) => campos[c] ?? '');
const T = (chave, campos = {}) => encaixar(textos().tela[chave], campos);
const maiuscula = texto => texto[0].toUpperCase() + texto.slice(1);
const prontas = () => textos().prontas[C.deles];
const erroDe = (codigo, quem = C.quemTraduz) => encaixar(textos().erros[codigo] ?? textos().erros.falha, {quem: NOMES[quem] ?? ''});

// peças
function el(marca, atributos, ...filhos) {
  const [nome, ...classes] = marca.split('.'), e = document.createElement(nome);
  if (classes.length) e.className = classes.join(' ');
  for (const [k, v] of Object.entries(atributos ?? {})) if (v != null && v !== false) e.setAttribute(k, v === true ? '' : v);
  e.append(...filhos.flat().filter(f => f != null && f !== false && f !== ''));
  return e;
}
function icone(nome, classe) {
  const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg'), u = document.createElementNS('http://www.w3.org/2000/svg', 'use');
  s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('aria-hidden', 'true'); if (classe) s.setAttribute('class', classe);
  u.setAttribute('href', '#i-' + nome); s.append(u);
  return s;
}
const botao = (texto, acao, dados = {}, classe = '') => el('button.botao' + classe, {type: 'button', 'data-acao': acao, 'data-foco': acao + (dados['data-v'] ?? ''), ...dados}, texto);
const sai = (texto, pagina, rotulo, classe) => botao([texto + ' ', icone('fora')], 'abrir', {'data-pagina': pagina, 'aria-label': rotulo, 'data-foco': pagina}, classe);
const voltar = (acao = 'voltar') => botao([icone('direita'), T('voltar')], acao, {}, '.volta');
const elo = (texto, acao, dados) => el('button.elo', {type: 'button', 'data-acao': acao, 'data-foco': acao, ...dados}, texto);
const medidor = () => el('span.medidor', {'aria-hidden': 'true'}, [0, 1, 2, 3, 4].map(() => el('i')));
const linha = (titulo, apoio, controle, classe = '.empilha') => el('li' + classe, null, el('div', null, el('b', null, titulo), apoio && el('small', null, apoio)), controle);
const dupla = (...b) => el('div.dupla.par', null, b);
const nota = (...f) => el('p.nota.solta', null, f);
const relogio = instante => el('time', {'data-desde': instante});
function escolha(nome, muda, opcoes, atual, rotulo) {
  return el('label.escolha', null, rotulo && el('span', null, rotulo),
    el('select', {'aria-label': nome, 'data-muda': muda, 'data-foco': muda}, opcoes.map(([v, t]) => el('option', {value: v, selected: String(v) === String(atual)}, t))),
    icone('baixo', 'seta'));
}

// troca o conteúdo de uma parte só quando ele muda, sem perder o foco nem o que foi digitado
const ultimo = new Map();
function por(alvo, ...nos) {
  nos = nos.flat().filter(Boolean);
  const html = nos.map(n => n.outerHTML ?? n).join('');
  if (ultimo.get(alvo) === html) return false;
  ultimo.set(alvo, html);
  const foco = alvo.contains(document.activeElement) ? document.activeElement.dataset.foco ?? '#' + document.activeElement.id : null;
  const campos = [...alvo.querySelectorAll('input[id],textarea[id]')].map(c => [c.id, c.value, c.selectionStart, c.selectionEnd]);
  const rolado = alvo.querySelector('.rolavel')?.scrollTop;
  alvo.replaceChildren(...nos);
  if (rolado) alvo.querySelector('.rolavel')?.scrollTo(0, rolado);
  for (const [id, valor, a, b] of campos) { const c = $(id); if (c) { c.value = valor; c.setSelectionRange(a, b); } }
  if (foco) (foco.startsWith('#') ? foco.length > 1 && $(foco.slice(1)) : alvo.querySelector(`[data-foco="${CSS.escape(foco)}"]`))?.focus?.({preventScroll: true});
  return true;
}
const escrever = (alvo, texto) => { if (alvo.textContent !== texto) alvo.textContent = texto; };
const focar = foco => document.querySelector(`[data-foco="${CSS.escape(foco)}"]`)?.focus();

// conversa com o programa
async function post(rota, dados = {}) {
  let r;
  try { r = await fetch(rota, {method: 'POST', body: JSON.stringify(dados)}); } catch { throw {codigo: 'contato', texto: T('semContatoGrande')}; }
  const corpo = await r.json().catch(() => ({}));
  if (!r.ok) throw {codigo: corpo.codigo, texto: corpo.erro ?? erroDe('falha')};
  return corpo;
}
const tentar = (rota, dados) => post(rota, dados).catch(() => {});
async function salvar(mudanca) {
  S.naoSalvou = false;
  try { aplicar(await post('/config', mudanca)); return true; } catch { S.naoSalvou = true; ultimo.clear(); return false; } finally { desenhar(); }
}
function aplicar(resumo) {
  const {sessao, estado, aparelho, feito, total, codigo, chegando, semsom, ...resto} = resumo;
  if (resto.meuIdioma !== C.meuIdioma) { // estavam no idioma anterior
    Object.assign(S, {erroCampo: '', sug: null, diga: null, fecharDiga: false, aba: 'prontas', abaAuto: true});
    if (S.chave.fase !== 'conferindo') S.chave = {};
  }
  Object.assign(C, resto);
  document.documentElement.lang = textos().lingua;
}

// situação
const parado = () => Boolean(C.parada) || !C.temChave && !C.semChave;
const noGuia = () => GUIA.includes(S.tela);
const ouvindo = () => C.estado === 'ouvindo';
const resolvida = f => f.traducao != null || f.codigo != null;
const naTela = () => S.falas.find(f => f.id === S.naFigurinha);
const chegaOutra = f => C.chegando || S.falas.some(x => x.id > f.id && !resolvida(x));
const por100 = () => C.total ? Math.floor(C.feito / C.total * 100) : 0;
function hora(iso) {
  const d = new Date(iso), h = d.getHours(), m = String(d.getMinutes()).padStart(2, '0');
  if (C.meuIdioma === 'en') return `${h % 12 || 12}:${m} ${h < 12 ? 'AM' : 'PM'}`;
  return C.meuIdioma === 'es' ? `${h === 1 ? 'la' : 'las'} ${h}:${m}` : m === '00' ? `${h}h` : `${h}h${m}`;
}
function tempo(desde) {
  const s = (agora() - desde) / 1000;
  if (s < 5) return T('agora');
  if (s < 60) return T('haSegundos', {n: s < 20 ? Math.floor(s / 5) * 5 : Math.floor(s / 10) * 10});
  return T('haMinutos', {n: Math.floor(s / 60)});
}
function esvaziar() {
  Object.assign(S, {falas: [], naFigurinha: null, vazioDesde: agora(), avisou: false, aba: 'prontas', abaAuto: true, sug: null,
    diga: null, fecharDiga: false, dizendo: false, erroCampo: '', vez: S.vez + 1});
  $('campo').value = '';
}

// o que o programa conta
const EVENTOS = {
  inicio(d) {
    if (S.sessao && S.sessao !== d.sessao) esvaziar(); // o programa foi reaberto: os números das falas recomeçam
    for (const f of S.falas) if (!resolvida(f)) f.codigo = 'falha'; // sem contato, a tradução pode ter se perdido
    if (C.atualizacao?.fase === 'instalando' && S.sessao !== d.sessao) { location.reload(); return; } // no Edge, esta página é a da versão anterior
    const primeira = S.contato === null;
    S.sessao = d.sessao; S.contato = true;
    EVENTOS.estado(d); C.chegando = d.chegando; C.semsom = d.semsom;
    aplicar(d);
    if (primeira && !C.configurado) S.tela = 'conta';
  },
  estado(d) {
    const antes = C.estado;
    Object.assign(C, {estado: d.estado, aparelho: d.aparelho, feito: d.feito, total: d.total, codigo: d.codigo});
    if (ouvindo() && antes !== 'ouvindo') S.vazioDesde = agora();
    if (!ouvindo() && !noGuia()) S.naFigurinha = null; // desligou: a última fala desce para as anteriores
    if (ouvindo() || C.estado === 'desligado') medir([0, 0, 0, 0, 0]);
  },
  som(d) { medir(d.niveis); return true; },
  semsom(d) { C.semsom = d.valor; },
  chegando(d) { C.chegando = d.valor; },
  fala(d) {
    S.falas.push({id: d.id, texto: d.texto, idioma: d.idioma, desde: agora(), pensando: d.sugerir && agora()});
    if (S.falas.length > 40) S.falas.shift();
    if (C.idioma === 'auto' && d.idioma !== C.meuIdioma) C.deles = d.idioma;
  },
  traducao(d) {
    const f = S.falas.find(x => x.id === d.id);
    if (!f) return;
    const nova = !(d.id < S.naFigurinha) && ouvindo();
    Object.assign(f, {desde: agora(), traducao: d.valor, codigo: d.codigo, quem: C.quemTraduz, refazendo: false});
    if (d.valor != null && !f.sugerida && (C.sugestoes === 'sempre' || C.sugestoes === 'auto' && d.pedeResposta)) f.pensando = agora();
    if (d.valor != null) S.avisou = false;
    else if (PARAM.includes(d.codigo) && !C.semChave) { f.motivo = !S.avisou; S.avisou = true; }
    if (!nova) return;
    S.naFigurinha = f.id;
    if (d.valor != null) { colar(); escrever($('anuncio'), d.valor); }
  },
  sugestoes(d) {
    const f = S.falas.find(x => x.id === d.id);
    if (!f) return;
    Object.assign(f, {pensando: 0, sugerida: true, semSugestao: d.valor == null});
    if (d.valor == null || S.sug && S.sug.id > d.id) return;
    S.sug = {id: d.id, idioma: f.idioma, lista: d.valor, desde: agora()};
    if (S.abaAuto) { S.aba = 'sugestoes'; S.abaAuto = false; }
    if (S.diga) S.fecharDiga = true;
  },
  parada(d) {
    C.parada = d.valor;
    if (d.valor) { S.aba = 'prontas'; S.abaAuto = true; } else S.avisou = false;
  },
  gasto(d) { C.gasto = {dolares: d.dolares, falasHoje: d.falasHoje}; },
  versao(d) { C.novidade = d.valor; },
  atualizacao(d) {
    const antes = C.atualizacao?.fase, fase = d.valor?.fase;
    C.atualizacao = d.valor;
    if (fase === antes) return;
    S.atualizar = false;
    const aviso = avisoDeVersao();
    if (aviso) escrever($('anuncio'), `${aviso.grande} ${aviso.apoio}`);
  },
  ajustes(d) { aplicar(d); }, // mudou aqui, na outra janela ou quando a chave terminou de ser conferida
  limpar() { esvaziar(); },
};
function medir(niveis) {
  for (const m of document.querySelectorAll('.medidor')) [...m.children].forEach((i, n) => i.style.setProperty('--v', Math.max(.16, niveis[n])));
}
function colar() {
  const m = $('mascote').classList;
  m.remove('cola'); void $('mascote').getBoundingClientRect(); m.add('cola');
}

// a figurinha
const ACAO_DO_CODIGO = {semchave: ['conectar', 'verQuem'], chave: ['trocarChave', 'verQuem'], credito: ['porCredito', 'credito'],
  gasto: ['abrirConta', 'credito'], limite: ['usarOutra', 'verQuem']};
function acaoDo(codigo, lima) {
  const [texto, acao] = ACAO_DO_CODIGO[codigo], classe = lima ? '.lima' : '';
  return acao === 'credito' ? botao(T(texto), 'abrir', {'data-pagina': C.quemTraduz + '-credito'}, classe) : botao(T(texto), acao, {}, classe);
}
function daFala(f) {
  const chega = chegaOutra(f), velha = agora() - f.desde > 15000, respondendo = S.diga?.desde > f.desde, original = el('span', {lang: f.idioma}, f.texto);
  const base = {quando: chega ? [el('b', null, T('chegandoOutra'))] : [relogio(f.desde)], classe: velha ? 'descansa' : ''};
  const espera = chega && {quando: base.quando, classe: 'descansa velha', rosto: 'traduzindo'}, cinza = parado() && {rosto: 'desligado'};
  if (f.traducao != null) return {...base, grande: f.traducao, apoio: original, rosto: respondendo || noGuia() ? 'pronto' : 'ouvindo',
    classe: respondendo || velha ? 'descansa' : '', maximo: noGuia() ? .62 : 1, ...espera, ...cinza};
  const emIngles = {...base, grande: f.texto, lingua: f.idioma, maximo: .46};
  const quando = (chave, campos) => { const [a, b] = T(chave, {quando: '\u0000', ...campos}).split('\u0000'); return [a, relogio(f.desde), b]; };
  const parou = PARAM.includes(f.codigo);
  if (parou && C.semChave) return {...emIngles, quando: quando('quandoEm', {lingua: textos().linguas[f.idioma]}), rosto: noGuia() ? 'pronto' : 'ouvindo', ...espera};
  if (parou && parado()) {
    const motivo = C.parada?.motivo ?? 'semchave', volta = C.parada?.volta; // o de agora: quem traduz pode ter sido trocado
    const aviso = {quando: volta ? quando('quandoAte', {hora: hora(volta)}) : quando('quandoSemTraducao'), rosto: 'desligado', acao: acaoDo(motivo, f.motivo)};
    return f.motivo ? {...base, grande: erroDe(motivo), apoio: original, maximo: .46, ...aviso, quando: volta ? aviso.quando : base.quando} : {...emIngles, ...aviso, ...espera, ...cinza};
  }
  return {...emIngles, quando: quando('quandoSemTraducao'), apoio: !parou && erroDe(f.codigo, f.quem), rosto: 'ouvindo', ...espera, ...cinza,
    acao: (noGuia() ? f.codigo !== 'recusa' : ['demora', 'falha'].includes(f.codigo)) && botao(T('tentar'), 'refazerFala', {disabled: f.refazendo})};
}
function avisoDeVersao() {
  const a = C.atualizacao, versao = C.novidade.versao, mb = n => Math.round(n / 1048576);
  const base = {rosto: 'traduzindo', classe: 'descansa', maximo: .46};
  const depois = (texto, lima) => botao(T(texto), 'depoisAtualizar', {}, lima);
  if (a?.fase === 'instalando') return {...base, grande: T('instalandoVersao'), apoio: T('instalandoVersaoApoio')};
  if (a?.fase === 'baixando') return {...base, grande: T('baixandoVersao', {versao}), barra: a.total ? Math.floor(a.feito / a.total * 100) : 0,
    apoio: a.total ? T('baixandoVersaoApoio', {feito: mb(a.feito), total: mb(a.total)}) : T('umSegundo'), acao: depois('cancelar')};
  if (a?.fase === 'erro') return {...base, rosto: 'desligado', grande: T('erroAtualizar'), apoio: T('erroAtualizarApoio'),
    acao: [botao(T('tentar'), 'atualizarAgora', {}, '.lima'), sai(T('baixarPeloSite'), 'versao'), depois('depois')]};
  return S.atualizar && {rosto: 'ouvindo', classe: 'centro', maximo: .5, grande: T('atualizarGrande', {versao}), apoio: T('atualizarApoio'),
    acao: [botao(T('atualizarAgora'), 'atualizarAgora', {}, '.lima'), depois('depois')]};
}
function figurinha() {
  const calma = {rosto: 'ouvindo', classe: 'centro', maximo: .5}, f = naTela(), espera = S.falas.findLast(x => !resolvida(x));
  if (C.atualizacao?.fase === 'instalando') return avisoDeVersao(); // o contato some porque o programa fechou para trocar
  if (!S.contato) return {grande: T('semContatoGrande'), apoio: T('semContatoApoio'), rosto: 'desligado', classe: 'descansa centro', maximo: .46};
  if (S.ban) return {...calma, grande: T('banGrande'), apoio: T('banApoio'), acao: botao(T('entendi'), 'ban', {'data-foco': 'entendi'})};
  const versao = avisoDeVersao();
  if (versao) return versao;
  if (S.tela === 'conta') return {...calma, grande: T('contaGrande'), apoio: T('contaApoio')};
  if (S.tela === 'chaves') return {...calma, grande: T('chavesGrande'), apoio: T('chavesApoio')};
  if (S.tela === 'passo2') return {...calma, grande: T('tomGrande'), apoio: T('tomApoio'), quando: C.temChave && T('conectou', {quem: NOMES[C.quemTraduz]})};
  if (C.estado === 'erro') {
    const baixar = C.codigo === 'download';
    return {grande: T(baixar ? 'erroDownload' : 'erroSom'), apoio: T(baixar ? 'erroDownloadApoio' : 'erroSomApoio'), rosto: 'desligado', classe: 'descansa',
      maximo: .46, acao: botao(T('tentar'), baixar ? 'preparar' : 'ligar', {}, '.lima')};
  }
  if (S.tela === 'som' && !f && !espera) return {...calma, grande: T('somGrande'), apoio: T(C.semChave ? 'somApoioSem' : 'somApoio'),
    acao: C.estado === 'desligado' ? botao(T('ligar'), 'ligar', {}, '.lima') :
      botao(C.estado === 'baixando' ? T('tocarBaixando', {por: por100()}) : T('tocar'), 'tocar', {disabled: !ouvindo()}, '.lima')};
  if (C.estado === 'baixando') return {grande: T('baixandoGrande'), rosto: 'traduzindo', classe: 'descansa', maximo: .46, barra: por100(),
    apoio: T('baixandoApoio', {feito: Math.floor(C.feito / 1048576), total: Math.round(C.total / 1048576)})};
  if (C.estado === 'ligando') return {grande: T('umSegundo'), rosto: 'desligado', classe: 'descansa centro', maximo: .62};
  if (C.estado === 'desligado') {
    const recado = C.novidade.recado;
    if (recado) return {grande: recado[C.meuIdioma], rosto: 'pronto', classe: 'centro', maximo: .46, acao: botao(T('entendi'), 'recado')};
    return {grande: T('boraJogar'), rosto: 'desligado', classe: 'descansa centro', maximo: .62,
      acao: [botao(T('ligar'), 'ligar', {}, '.lima'), C.atalhoLivre && el('span.tecla', null, T('ouAtalho', {atalho: C.atalho}))]};
  }
  if (f) return daFala(f);
  if (espera) return {grande: espera.texto, lingua: espera.idioma, quando: [el('b', null, T('traduzindo'))], rosto: 'traduzindo', classe: 'espera', maximo: .32};
  if (C.semsom && agora() - S.vazioDesde > 60000) return {grande: T('semSomGrande'), apoio: T('semSomApoio', {aparelho: C.aparelho}), rosto: 'desligado', classe: 'descansa',
    maximo: .46, acao: botao(T('abrirSom'), 'abrir', {'data-pagina': 'som'}, '.lima')};
  return {grande: T('podeJogar'), rosto: parado() ? 'desligado' : 'ouvindo', classe: 'descansa', maximo: .46};
}
const frases = texto => texto.trim().split(/(?<=[.!?…])\s+/).flatMap((f, i) => [i ? ' ' : '', el('span', null, f)]);
function desenharFigurinha() {
  const c = figurinha(), cartao = $('cartao');
  const classe = 'cartao ' + (c.classe ?? '');
  if (cartao.className !== classe) cartao.className = classe;
  if (cartao.getAttribute('aria-label') !== T('oQueFalaram')) cartao.setAttribute('aria-label', T('oQueFalaram'));
  if ($('rosto').getAttribute('href') !== '#rosto-' + c.rosto) $('rosto').setAttribute('href', '#rosto-' + c.rosto);
  por($('quando'), c.quando || []);
  $('fala').dataset.maximo = c.maximo;
  $('fala').classList.toggle('com-acao', Boolean(c.acao || c.barra != null));
  return por($('fala'), el('p.grande', {lang: c.lingua}, frases(c.grande)),
    c.barra != null && el('progress.barra', {max: 100, value: c.barra, 'aria-label': T('baixandoBarra')}),
    c.apoio && el('p.apoio' + (c.apoio.lang ? '.original' : ''), null, c.apoio), c.acao && el('p.acao', null, c.acao));
}
function desenharAntes() {
  const lista = S.falas.filter(f => resolvida(f) && f.id !== S.naFigurinha).reverse(), antes = $('antes');
  const esconder = noGuia() || !lista.length && (!S.contato || ['desligado', 'ligando'].includes(C.estado));
  antes.hidden = esconder; document.body.classList.toggle('sem-antes', esconder);
  antes.setAttribute('aria-label', T('anteriores'));
  return por(antes, lista.length ? lista.map(f => el('li' + (f.aberta ? '.aberta' : ''), {'data-acao': 'abrirFala', 'data-id': f.id}, relogio(f.desde),
    el('p', {lang: f.traducao == null && f.idioma}, f.traducao ?? f.texto))) : el('li.guarda', null, T('anterioresVazio')));
}

// a sua vez
const lerSom = som => som.replace(/\.$/, '').replaceAll('-', '-\u2060'); // o sinal invisível impede a linha de quebrar no meio da palavra
const cotacao = quem => T(`custo-${quem}-${C.qualidade}`) + '.';
function seletorDeTom() { return escolha(T('tom'), 'persona', C.personas.map((p, i) => [i, p.nome]), C.persona, T('tom')); }
function telaFalar() {
  const f = S.falas.findLast(resolvida), comAbas = C.sugestoes !== 'nunca' && !C.semChave;
  const aba = comAbas ? S.aba : 'prontas', sug = S.sug, atual = sug && f && sug.id === f.id;
  const vale = sug && (atual || !f || agora() - sug.desde < 30000), pensando = f?.pensando && agora() - f.pensando < 25000; // mais que isso, a resposta se perdeu
  const abaBotao = nome => el('button', {type: 'button', role: 'tab', id: 'aba-' + nome, 'aria-selected': String(aba === nome), tabindex: aba === nome ? 0 : -1,
    'aria-controls': 'conteudo', 'data-acao': 'aba', 'data-v': nome, 'data-foco': 'aba-' + nome}, T(nome));
  const recado = (texto, b) => el('div.bloco.recado', null, el('p', null, texto), b);
  let conteudo;
  if (aba === 'prontas') conteudo = el('ul.prontas' + (comAbas ? '' : '.alta'), null, prontas().map((p, i) => el('li', null,
    el('button', {type: 'button', 'data-acao': 'pronta', 'data-i': i, 'data-foco': 'pronta' + i}, el('span.pt', null, p.significado), el('span.som', null, lerSom(p.pronuncia))))));
  else if (f?.semSugestao) conteudo = recado(T('semSugestoes'), botao(T('tentar'), 'sugerir'));
  else if (vale) conteudo = el('ul.bloco.respostas', null, sug.lista.map((r, i) => el('li', null,
    el('button', {type: 'button', 'data-acao': 'resposta', 'data-i': i, 'data-foco': 'resposta' + i}, el('span.pt', null, r.significado),
      el('span.som', null, el('span', null, lerSom(r.pronuncia)), el('span.en', {lang: sug.idioma}, r.texto)), icone('direita', 'seta')))));
  else if (pensando) conteudo = recado(T('pensando'));
  else if (f?.traducao != null) conteudo = recado(T('semResposta'), botao(T('sugerirMesmo'), 'sugerir'));
  else conteudo = recado(T('esperandoFala'));
  const chave = aba === 'sugestoes' && vale && f && !atual && !f.semSugestao ? 'respondaAnterior' : C.idioma === 'auto' ? 'respondaEm' : 'responda';
  return {titulo: T(chave, {lingua: textos().linguas[aba === 'sugestoes' && vale ? sug.idioma : C.deles]}), lado: comAbas && seletorDeTom(),
    recheio: [comAbas && el('div.abas', {role: 'tablist', 'aria-labelledby': 'titulo'}, abaBotao('sugestoes'), abaBotao('prontas')),
      comAbas ? el('div.aba-aberta', {role: 'tabpanel', id: 'conteudo', 'aria-labelledby': 'aba-' + aba}, conteudo) : conteudo]};
}
function telaDiga() {
  const d = S.diga;
  return {titulo: T('digaAgora'), lado: voltar('fecharDiga'), recheio: el('div.cartaz', null, el('div.fala', {'data-maximo': '.7'},
    el('p.grande', null, frases(lerSom(d.pronuncia))), el('p.apoio.original', {lang: d.idioma}, d.texto),
    d.significado !== '' && el('p.apoio.quer', null, T('querDizer', {texto: d.significado ?? '…'}))))};
}
const seletorDeIdioma = () => escolha(T('meuIdioma'), 'meuIdioma', Object.entries(DADOS.textos).map(([v, t]) => [v, t.nome]), C.meuIdioma);
const perguntaBan = () => elo(T('ban'), 'ban', {'aria-expanded': String(S.ban)});
const TELAS = {
  ajustes() {
    const opcoes = nomes => nomes.map(([v, c]) => [v, T(c)]), quem = C.quemTraduz;
    return {titulo: T('ajustes'), lado: voltar(), recheio: el('div.rolavel', null, el('ul.bloco.ajustes', null,
      linha(T('meuIdioma'), T('meuIdiomaApoio'), seletorDeIdioma()),
      linha(T('idiomaDeles'), T('idiomaDelesApoio'), escolha(T('idiomaDeles'), 'idioma',
        [...Object.entries(textos().linguas).filter(([v]) => v !== C.meuIdioma).map(([v, nome]) => [v, maiuscula(nome)]), ['auto', T('detectar')]], C.idioma)),
      linha(T('sugerir'), T({auto: 'sugerirAutoApoio', sempre: 'sugerirSempreApoio', nunca: 'sugerirNuncaApoio'}[C.sugestoes]),
        escolha(T('sugerir'), 'sugestoes', opcoes([['auto', 'quandoPrecisa'], ['sempre', 'sempre'], ['nunca', 'nunca']]), C.sugestoes)),
      C.temChave && quem !== 'google' && linha(T('traducao'), T(`custo-${quem}-${C.qualidade}`), escolha(T('traducao'), 'qualidade', opcoes([['melhor', 'melhor'], ['economica', 'economica']]), C.qualidade)),
      linha(T('tons'), C.personas.map(p => p.nome).join(', '), botao(T('editar'), 'verTons', {'aria-label': `${T('tons')}: ${T('editar')}`}), ''),
      linha(T('somDoPc'), C.aparelho ?? T('somDesligado'), medidor(), ''),
      linha(T('quemTraduz'), C.temChave ? NOMES[quem] : T('ninguem'), botao(T(C.temChave ? 'trocar' : 'conectar'), 'verQuem', {'aria-label': `${T('quemTraduz')}: ${T(C.temChave ? 'trocar' : 'conectar')}`}), '')),
      S.naoSalvou && nota(T('naoSalvou')),
      !C.atalhoLivre && nota(T('atalhoOcupado', {atalho: C.atalho})),
      el('p.nota', null, T('soOuco') + ' ', perguntaBan(), ' ' + T('feitoPorFa', {versao: DADOS.versao})))};
  },
  quem() {
    const emUso = C.temChave ? C.quemTraduz : '', ordem = [emUso, ...C.chaves, 'google', 'claude', 'gpt'].filter((q, i, l) => q && l.indexOf(q) === i);
    const falasHoje = n => n === 1 ? T('falaHoje') : T('falasHoje', {n});
    const servico = q => {
      const quem = NOMES[q], tem = C.chaves.includes(q), custo = q === 'google' ? falasHoje(C.gasto.falasHoje ?? 0) : cotacao(q);
      const credito = q !== 'google' && sai(T('credito'), q + '-credito', T('abrirCredito', {quem}));
      if (S.removendo === q) return linha(quem, T('removerMesmo', {quem}), dupla(botao(T('simRemover'), 'removerSim', {'data-v': q}, '.perigo'), botao(T('cancelar'), 'removerNao', {'data-v': q})));
      const remover = botao(T('remover'), 'remover', {'data-v': q, 'aria-label': T('removerChave', {quem})});
      if (q === emUso) return linha(quem, T('emUso', {resto: custo}), credito ? dupla(credito, remover) : remover, credito ? '.empilha' : '');
      if (tem) return linha(quem, T('guardada', {resto: q === 'google' ? T('sobre-google') : custo}), dupla(botao(T('usar'), 'usar', {'data-v': q, 'aria-label': T('usarChave', {quem})}), remover));
      if (q === 'google') return linha(quem, T('sobre-google'), sai(T('pegarChave'), 'google-chave', T('abrirChaves', {quem})), '');
      return linha(quem, T('sobre-' + q), dupla(credito, sai(T('chave'), q + '-chave', T('abrirChaves', {quem}))));
    };
    return {titulo: T('quemTraduz'), lado: voltar(), recheio: el('div.rolavel', null,
      el('ul.bloco.ajustes.passos', null, ordem.map(servico), campoDaChave(T('cole'))), nota(T('reconheco')), nota(T('conta18')))};
  },
  tons() {
    const edicao = i => {
      const p = C.personas[i] ?? {nome: '', descricao: ''};
      return el('li.edicao', null,
        el('div', null, el('label.rotulo', {for: 'nome-' + i}, T('nomeDoTom')), el('input', {id: 'nome-' + i, type: 'text', maxlength: 40, value: p.nome, autocomplete: 'off'})),
        el('div', null, el('label.rotulo', {for: 'jeito-' + i}, T('comoFala')), el('textarea', {id: 'jeito-' + i, rows: 3, maxlength: 600}, p.descricao)),
        S.erroTom && el('p.recado-chave', {role: 'alert'}, T(S.naoSalvou ? 'naoSalvou' : 'tomIncompleto')),
        el('div.dupla', null, botao(T('salvar'), 'salvarTom', {}, '.lima'), botao(T('cancelar'), 'cancelarTom'),
          C.personas[i] && C.personas.length > 1 && botao(T(S.apagando ? 'simApagar' : 'apagarTom'), 'apagarTom', {}, S.apagando ? '.fim.perigo' : '.fim')));
    };
    const novo = S.tom === C.personas.length;
    return {titulo: T('tons'), lado: el('div.dupla', null, S.tom === null && C.personas.length < 30 && botao(T('criarTom'), 'editarTom', {'data-v': C.personas.length}, '.lima'), voltar()),
      recheio: el('div.rolavel', null, el('ul.bloco.ajustes.passos', null, novo && edicao(S.tom), C.personas.map((p, i) => i === S.tom ? edicao(i) :
        linha(p.nome, p.descricao, botao(T('editar'), 'editarTom', {'data-v': i, 'aria-label': T('editarTom', {nome: p.nome})}), ''))))};
  },
  conta() {
    return {titulo: T('contaTitulo'), recheio: [el('div.rolavel', null, el('ol.bloco.ajustes.passos', null,
      linha(T('conta1'), T('conta1Apoio'), sai(T('abrir'), 'google-chave', T('abrirChaves', {quem: 'Google'}), '.lima'), ''),
      linha(T('conta2'), T('conta2Apoio'), null, ''), campoDaChave(T('conta3'))),
      nota(T('contaOutras') + ' ', elo(T('comoPegar'), 'verChaves')), nota(T('conta18')), nota(T('soOuco') + ' ', perguntaBan())),
      C.temChave && !C.parada ? botao(T('continuarCom', {quem: NOMES[C.quemTraduz]}), 'passo2', {}, '.lima.segue') : botao(T('usarSem'), 'usarSem', {}, '.segue')]};
  },
  chaves() {
    const par = q => dupla(sai(T('credito'), q + '-credito', T('abrirCredito', {quem: NOMES[q]})), sai(T('chave'), q + '-chave', T('abrirChaves', {quem: NOMES[q]})));
    return {titulo: T('chavesTitulo'), lado: voltar('conta'), recheio: el('div.rolavel', null, el('ol.bloco.ajustes.passos', null,
      linha('Claude', T('chavesClaude'), par('claude')), linha('GPT', T('sobre-gpt'), par('gpt')), campoDaChave(T('cole'))), nota(T('chavesNota')))};
  },
  passo2() {
    return {titulo: T('tomTitulo'), lado: voltar('conta'), recheio: [el('div.rolavel', null, el('ul.bloco', null, C.personas.map((p, i) => el('li', null,
      el('label.opcao', null, el('input', {type: 'radio', name: 'tom', value: i, checked: i === C.persona, 'data-muda': 'persona', 'data-foco': 'tom' + i}),
        el('span', null, el('b', null, p.nome), el('small', null, p.descricao))))))), botao(T('continuar'), 'passo3', {}, '.lima.segue')]};
  },
  som() {
    const f = naTela(), certo = f && (f.traducao != null || C.semChave);
    return {titulo: T('somTitulo'), lado: voltar(C.semChave ? 'conta' : 'passo2'), recheio: [el('div.rolavel', null,
      el('div.bloco.som-grande', null, medidor(), el('div', null, el('b', null, T({ouvindo: 'estouOuvindo', desligado: 'desligado', erro: 'desligado'}[C.estado] ?? 'abrindoSom')), ouvindo() && el('small.nota', null, C.aparelho))),
      nota(T('ouveTudo')), nota(T('barrasParadas') + ' ', elo(T('abrirSom'), 'abrir', {'data-pagina': 'som', 'data-foco': 'som'}))),
      certo ? botao(T('prontoJogar'), 'comecar', {}, '.lima.segue') : botao(T('pularTeste'), 'comecar', {}, '.segue')]};
  },
};
function campoDaChave(rotulo) {
  const pagou = S.chave.pagina === C.quemTraduz + '-credito' && !C.parada; // o aviso de conta sem crédito não vale mais
  const c = pagou ? {} : S.chave, ocupado = c.fase === 'conferindo';
  const texto = c.demora ? T('chaveNova') : c.texto;
  return el('li.edicao', null, el('div', null, el('label.rotulo', {for: 'chave'}, rotulo), el('div.escrever', null,
    // password de propósito: campo de texto, mesmo com autocomplete=off, o Edge guarda sem criptografia no perfil dele
    el('input', {id: 'chave', type: 'password', placeholder: 'Ctrl + V', autocomplete: 'off', spellcheck: 'false', disabled: ocupado}),
    botao(T(ocupado ? 'conferindo' : 'conectar'), 'conectar', {disabled: ocupado}))),
    texto && el('div.recado-chave', {role: 'status'}, el('span', null, texto),
      c.fase === 'pergunta' && dupla(botao(T('simGpt'), 'simGpt'), botao(T('naoGpt'), 'naoGpt')),
      c.pagina && sai(T(c.botao), c.pagina, T('abrirCredito', {quem: NOMES[c.quem]}))));
}
function desenharVez() {
  const jogo = S.tela === 'jogo', v = !jogo ? TELAS[S.tela]() : S.diga ? telaDiga() : telaFalar();
  escrever($('titulo'), v.titulo);
  por($('lado'), v.lado || []);
  const mudou = por($('recheio'), v.recheio);
  // o campo de escrever nunca é refeito: quem está digitando não perde o texto quando chega fala nova
  const campo = $('campo'), volta = C.parada?.volta, travado = parado() || !C.temChave || !S.contato;
  $('escrever').hidden = $('gasto').hidden = !jogo;
  escrever($('rotulo'), T('escreva'));
  campo.disabled = travado;
  campo.placeholder = !travado || !S.contato ? T('exemplo') : !C.temChave || C.parada.motivo === 'chave' ? T('precisaDeChave') : volta ? T('voltaAs', {hora: hora(volta)}) : T('confiraConta');
  $('traduzir').disabled = travado || S.dizendo;
  $('traduzir').classList.toggle('lima', Boolean(campo.value.trim()) && !travado);
  escrever($('traduzir'), T('traduzir'));
  escrever($('erro-campo'), S.erroCampo);
  const g = C.gasto, n = g.falasHoje ?? 0;
  por($('gasto'), C.semChave ? [T('escolheuSem') + ' ', elo(T('pegarGratis'), 'verQuem')] :
    C.quemTraduz === 'google' ? n ? n === 1 ? T('gastoGoogleUma') : T('gastoGoogle', {n}) : [] :
      g.dolares >= .005 ? T('gastoSessao', {valor: g.dolares.toLocaleString({pt: 'pt-BR', es: 'es-CO', en: 'en-US'}[C.meuIdioma], {minimumFractionDigits: 2, maximumFractionDigits: 2})}) : []);
  return mudou;
}
function desenharTopo() {
  const situacao = () => {
    if (!S.contato) return T('semContato');
    if (noGuia()) {
      const passo = T('passo', {n: {conta: 1, chaves: 1, passo2: 2, som: 3}[S.tela]});
      return C.estado === 'baixando' ? [el('span', {'aria-hidden': 'true'}, T('baixando', {passo, por: por100()})), el('span.so-leitor', null, passo)] : passo;
    }
    if (!ouvindo()) return T({ligando: 'ligando', baixando: 'preparando'}[C.estado] ?? 'desligado');
    const texto = C.semsom ? T('semSom') : parado() ? T('semTraducao') : [T('ouvindo'), el('span.resto', null, T('oPc'))];
    return [medidor(), el('span' + (!C.semsom && parado() ? '.parado' : ''), null, texto)];
  };
  por($('situacao'), situacao());
  const aberto = ['ajustes', 'quem', 'tons'].includes(S.tela), ligado = ['ligando', 'ouvindo'].includes(C.estado);
  por($('botoes'), noGuia() ? seletorDeIdioma() : [
    S.contato && (S.falas.length > 0 || S.diga) && botao(T('limpar'), 'limpar', {}, '.limpar'), S.contato && ligado && botao(T('desligar'), 'desligar'),
    el('button.botao.icone', {type: 'button', 'data-acao': 'ajustes', 'data-foco': 'ajustes', 'aria-label': T('ajustes'), 'aria-expanded': String(aberto), disabled: !S.contato}, icone('ajustes'))]);
  const link = (texto, pagina, endereco) => el('a', {href: endereco, 'data-acao': 'abrir', 'data-pagina': pagina, 'data-foco': pagina}, texto);
  por($('creditos'), T('feitoPor') + ' ', link('@luucasviana', 'lucas', 'https://x.com/luucasviana'),
    el('span.convite', null, ' · ', link(T('seguir'), 'seguir', 'https://x.com/intent/follow?screen_name=luucasviana')), ' · ' + T('apoio') + ' ', link('Yowpi Tech', 'yowpi', 'https://yowpi.com'));
  const nova = !S.atualizar && (!C.atualizacao || C.atualizacao.fase === 'erro') && C.novidade.versao;
  por($('novidade'), nova ? el('button.atualizar', {type: 'button', 'data-acao': C.novidade.umClique ? 'atualizar' : 'abrir', 'data-pagina': 'versao', 'data-foco': 'atualizar', 'aria-label': T('atualizarPara', {versao: nova})}, T('atualizar')) : []);
}

// Na janela própria (moldura.py) não há barra do Windows: a dos créditos faz o papel dela, mesmo sem contato com o programa.
const JANELA = window.chrome?.webview;
function desenharJanela() {
  if (JANELA) por($('janela'), [['minimizar', 'minimizar'], [S.cheia ? 'restaurar' : 'maximizar', 'maximizar'], ['fechar', 'fechar']].map(([nome, pedido]) =>
    el('button', {type: 'button', tabindex: -1, 'data-janela': pedido, 'aria-label': T(nome)}, icone(nome))));
}

function desenhar() {
  desenharJanela();
  if (S.contato === null) return;
  if (S.diga && S.fecharDiga && agora() - S.diga.desde > S.diga.minimo) Object.assign(S, {diga: null, fecharDiga: false});
  desenharTopo();
  const mudou = [desenharFigurinha(), desenharAntes(), desenharVez()];
  for (const t of document.querySelectorAll('time[data-desde]')) escrever(t, tempo(Number(t.dataset.desde)));
  if (mudou.some(Boolean)) ajustar();
}

// botões
const irPara = (tela, volta) => { Object.assign(S, {tela, volta: volta ?? S.volta, chave: {}, removendo: '', tom: null, erroTom: false, apagando: 0, ban: false}); };
const titulo = () => { $('titulo').focus({preventScroll: true}); scrollTo(0, 0); document.querySelector('.rolavel')?.scrollTo(0, 0); }; // no celular a página rola: tela nova começa do alto
function dizer(frase, minimo) {
  S.diga = {...frase, desde: agora(), minimo}; S.fecharDiga = false;
}
// o tom aberto pode ter mudado de lugar se a lista mudou na outra janela
const ondeEsta = () => { const i = C.personas.findIndex(p => p.nome === S.era?.nome && p.descricao === S.era.descricao); return i < 0 ? C.personas.length : i; };
const cedo = () => agora() - S.apagando < 500; // clique duplo: a pessoa ainda não viu que os botões mudaram
const ACOES = {
  ligar() { if (['desligado', 'erro'].includes(C.estado)) C.estado = 'ligando'; tentar('/alternar', {ligar: true}); }, // já ligado, o programa não responde nada
  desligar() { tentar('/alternar', {ligar: false}); },
  preparar() { S.tela === 'som' ? ACOES.ligar() : tentar('/preparar'); },
  limpar() { esvaziar(); tentar('/limpar'); },
  ajustes() { if (S.tela === 'jogo') irPara('ajustes', 'jogo'); else irPara('jogo'); },
  voltar() { const sai = S.volta === 'jogo'; irPara(S.volta, 'jogo'); desenhar(); sai ? focar('ajustes') : titulo(); },
  verQuem() { if (noGuia()) return ACOES.conta(); irPara('quem', S.tela === 'ajustes' ? 'ajustes' : 'jogo'); desenhar(); titulo(); },
  verTons() { irPara('tons', 'ajustes'); desenhar(); titulo(); },
  ban() { S.ban = !S.ban; S.atualizar = false; desenhar(); focar('ban'); if (S.ban) { $('cartao').scrollIntoView({block: 'nearest'}); escrever($('anuncio'), `${T('banGrande')} ${T('banApoio')}`); } },
  atualizar() { // no erro, o aviso já está na tela, com o que fazer
    S.ban = false; S.atualizar = !C.atualizacao; desenhar(); focar('atualizarAgora'); $('cartao').scrollIntoView({block: 'nearest'});
    const aviso = avisoDeVersao(); escrever($('anuncio'), `${aviso.grande} ${aviso.apoio}`);
  },
  atualizarAgora() { S.atualizar = false; C.atualizacao = {fase: 'baixando', feito: 0, total: 0}; post('/atualizar').catch(() => { C.atualizacao = {fase: 'erro'}; desenhar(); }); desenhar(); focar('depoisAtualizar'); },
  depoisAtualizar() { S.atualizar = false; if (C.atualizacao) tentar('/atualizar/cancelar'); C.atualizacao = null; desenhar(); focar('atualizar'); },
  recado() { C.novidade = {...C.novidade, recado: null}; tentar('/recado'); },
  abrir(b) { tentar('/abrir', {pagina: b.dataset.pagina}); },
  abrirFala(b) { const f = S.falas.find(x => x.id === Number(b.dataset.id)); if (f) f.aberta = !f.aberta; },
  refazerFala() { const f = naTela(); if (f) { f.refazendo = true; post('/refazer', {id: f.id, oQue: 'traducao'}).catch(() => { f.refazendo = false; desenhar(); }); } },
  aba(b) { S.aba = b.dataset.v; S.abaAuto = false; desenhar(); focar('aba-' + S.aba); },
  sugerir() {
    const f = S.falas.findLast(resolvida);
    if (!f) return;
    Object.assign(f, {pensando: agora(), semSugestao: false}); S.sug = null;
    post('/refazer', {id: f.id, oQue: 'sugestoes'}).catch(() => { Object.assign(f, {pensando: 0, semSugestao: true}); desenhar(); });
  },
  resposta(b) {
    const r = S.sug.lista[b.dataset.i];
    dizer({...r, idioma: S.sug.idioma, foco: b.dataset.foco}, 8000); tentar('/escolher', {texto: r.texto}); desenhar(); focar('fecharDiga');
  },
  pronta(b) {
    const p = prontas()[b.dataset.i];
    dizer({...p, idioma: C.deles, foco: b.dataset.foco}, 8000); tentar('/escolher', {texto: p.texto}); desenhar(); focar('fecharDiga');
  },
  fecharDiga() { const foco = S.diga?.foco; S.diga = null; S.fecharDiga = false; desenhar(); if (foco) focar(foco); },
  // chaves
  conectar() { conectar(); },
  simGpt() { conectar('gpt'); },
  naoGpt() { S.chave = {fase: 'erro', texto: erroDe('outroservico')}; $('chave').value = ''; },
  usar(b) { trocarDe('/quem', b.dataset.v); },
  remover(b) { Object.assign(S, {removendo: b.dataset.v, apagando: agora()}); desenhar(); focar('removerNao' + b.dataset.v); },
  removerNao(b) { if (cedo()) return; S.removendo = ''; desenhar(); focar('remover' + b.dataset.v); },
  removerSim(b) { if (cedo()) return; S.removendo = ''; trocarDe('/chave/remover', b.dataset.v); },
  // tons
  editarTom(b) { Object.assign(S, {tom: Number(b.dataset.v), era: C.personas[b.dataset.v], erroTom: false, apagando: 0}); desenhar(); $('nome-' + S.tom)?.focus(); },
  cancelarTom() { const i = S.tom; Object.assign(S, {tom: null, erroTom: false, apagando: 0}); desenhar(); focar('editarTom' + i); },
  async salvarTom() {
    const i = S.tom, tom = {nome: $('nome-' + i).value.trim(), descricao: $('jeito-' + i).value.trim()};
    if (!tom.nome || !tom.descricao) { S.erroTom = true; return; }
    const personas = C.personas.slice(); personas[ondeEsta()] = tom;
    if (await salvar({personas})) { S.tom = null; S.erroTom = false; } else S.erroTom = true;
    desenhar(); focar('editarTom' + i);
  },
  async apagarTom() {
    if (!S.apagando) { S.apagando = agora(); return; }
    if (cedo()) return;
    const i = ondeEsta(), persona = C.persona > i ? C.persona - 1 : C.persona === i ? 0 : C.persona;
    if (await salvar({personas: C.personas.filter((_, n) => n !== i), persona})) S.tom = null;
    S.apagando = 0; desenhar(); titulo();
  },
  // primeira vez
  conta() { irPara('conta'); desenhar(); titulo(); },
  verChaves() { irPara('chaves'); desenhar(); titulo(); },
  passo2() { irPara('passo2'); desenhar(); titulo(); },
  async usarSem() { if (await salvar({semChave: true})) ACOES.passo3(); },
  passo3() { irPara('som'); esvaziar(); ACOES.ligar(); desenhar(); titulo(); },
  tocar() { new Audio(`/arquivos/fala-de-teste-${C.meuIdioma === 'en' ? 'pt' : 'en'}.wav`).play().catch(() => {}); },
  async comecar() { if (await salvar({configurado: true})) { irPara('jogo'); esvaziar(); tentar('/limpar'); desenhar(); titulo(); } },
};
async function trocarDe(rota, quem) {
  try { aplicar(await post(rota, {quem})); S.chave = {}; } catch (e) { S.chave = {fase: 'erro', texto: e.texto}; }
  desenhar(); titulo();
}
async function conectar(quem = '') {
  const campo = $('chave'), chave = campo.value.trim();
  if (!chave) { campo.focus(); return; }
  const minha = S.chave = {fase: 'conferindo'}, dono = chave.startsWith('A') ? 'google' : chave.startsWith('sk-ant-') ? 'claude' : 'gpt';
  desenhar();
  const demora = dono === 'google' && setTimeout(() => { if (S.chave === minha) { minha.demora = true; desenhar(); } }, 8000);
  try {
    const r = await post('/chave', {chave, quem});
    if (!r.pergunta) aplicar(r); // a chave já vale, mesmo que a pessoa tenha saído da tela enquanto conferia
    if (S.chave !== minha) return;
    if (r.pergunta) S.chave = {fase: 'pergunta', texto: T('ehDoGpt')};
    else {
      const nome = {quem: NOMES[r.conectou]}, conta = {fase: 'erro', pagina: r.conectou + '-credito', quem: r.conectou};
      if (r.aviso === 'credito') S.chave = {...conta, texto: T('certaSemCredito'), botao: 'porCredito'};
      else if (r.aviso === 'gasto') S.chave = {...conta, texto: T('certaNoGasto'), botao: 'abrirConta'};
      else if (r.aviso) S.chave = {fase: 'erro', texto: T('certaNoLimite')};
      else { S.chave = {fase: 'ok', texto: T('conectouPronto', nome)}; $('chave').value = ''; if (noGuia()) { ACOES.passo2(); return; } }
    }
  } catch (e) {
    if (S.chave !== minha) return;
    S.chave = {fase: 'erro', texto: e.codigo === 'chave' ? T('chaveRecusada', {quem: NOMES[dono]}) : e.codigo === 'falha' || e.codigo === 'recusa' ? T('naoConferi') : e.texto};
  } finally { clearTimeout(demora); desenhar(); }
  focar('conectar');
}
async function traduzirCampo() {
  const campo = $('campo'), texto = campo.value.trim();
  if (!texto || S.dizendo || campo.disabled) return;
  const minha = ++S.vez;
  S.dizendo = true; S.erroCampo = ''; desenhar();
  try {
    const r = await post('/responder', {texto});
    if (minha !== S.vez || r.descartada) return;
    dizer({texto: r.texto, pronuncia: r.pronuncia, idioma: r.idioma}, 15000);
    const semFoco = document.activeElement === document.body; // clicou em "Traduzir", e o botão travado perde o foco
    if ((semFoco || document.activeElement === campo) && campo.value.trim() === texto) { campo.focus({preventScroll: true}); campo.select(); } // já começou outra: não apaga
    const d = S.diga;
    post('/conferir', {texto: r.texto, idioma: r.idioma}).then(c => { d.significado = c.significado; }, () => { d.significado = ''; }).finally(desenhar);
  } catch (e) { if (minha === S.vez) S.erroCampo = e.texto; } finally { if (minha === S.vez) S.dizendo = false; desenhar(); }
}
document.addEventListener('click', e => {
  const b = e.target.closest('[data-acao]');
  if (!b || b.disabled) return;
  if (b.tagName === 'A') e.preventDefault(); // abre no navegador de sempre do jogador, não nesta janela
  ACOES[b.dataset.acao]?.(b); desenhar();
});
document.addEventListener('change', e => {
  const campo = e.target.dataset.muda;
  if (campo) salvar({[campo]: campo === 'persona' ? Number(e.target.value) : e.target.value});
});
document.addEventListener('keydown', e => {
  if (e.key === 'Escape' && !e.target.closest('select:open')) { // lista aberta: o Esc é dela
    if (S.ban) ACOES.ban(); else if (S.atualizar) ACOES.depoisAtualizar(); else if (S.tela === 'tons' && S.tom != null) ACOES.cancelarTom(); else if (['ajustes', 'quem', 'tons'].includes(S.tela)) ACOES.voltar(); else if (S.diga) ACOES.fecharDiga();
    desenhar();
  } else if (['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(e.key) && e.target.role === 'tab') {
    e.preventDefault(); ACOES.aba({dataset: {v: {Home: 'sugestoes', End: 'prontas'}[e.key] ?? (S.aba === 'sugestoes' ? 'prontas' : 'sugestoes')}});
  } else if (e.key === 'Enter' && e.target.id === 'chave') { e.preventDefault(); conectar(); }
});
addEventListener('focus', () => { if (['credito', 'gasto'].includes(C.parada?.motivo)) tentar('/credito'); }); // pode ter acabado de pagar
$('escrever').addEventListener('submit', e => { e.preventDefault(); traduzirCampo(); });
$('campo').addEventListener('input', () => { S.erroCampo = ''; desenhar(); });

// A maior letra que cabe. A fala nunca é cortada e a figurinha não muda de tamanho.
// Para cada letra, tenta o texto embaixo do mascote e depois ao lado dele. Se nem a menor couber, a figurinha rola. Se a letra ficar menor
// que a das respostas, primeiro as falas anteriores encolhem para uma linha, depois as frases passam a correr na mesma linha.
// O botão de um aviso nunca fica escondido: por último, as anteriores somem e o papel cresce o que faltar. Aí quem rola é a página.
const APERTOS = [[], ['aperta'], ['aperta', 'corrida']];
function mede(c, k) {
  const t = c.querySelector('.grande'), cabe = () => t.scrollWidth <= t.clientWidth + 1 && c.scrollHeight <= c.clientHeight;
  let n = Math.max(Math.min(260 * k, c.clientWidth * .3) * c.dataset.maximo, 30);
  for (; n > 18; n *= .94) {
    t.style.fontSize = n + 'px'; c.classList.toggle('longa', n < 74 * k);
    c.classList.remove('ao-lado'); if (cabe()) break;
    c.classList.add('ao-lado'); if (cabe()) break;
  }
  c.classList.toggle('sobra', !cabe());
  return n;
}
const letra = e => parseFloat(getComputedStyle(e).fontSize);
function ajustar() {
  const k = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--k')), b = document.body.classList, fala = $('fala'), papel = $('cartao');
  for (const s of document.querySelectorAll('.respostas .som,.prontas .som')) {
    s.classList.remove('duas'); s.style.fontSize = '';
    const cabe = s.clientWidth / (s.firstElementChild?.offsetWidth ?? s.scrollWidth), px = letra(s) * cabe;
    if (cabe >= 1) continue;
    s.classList.add('duas');
    if (s.closest('.prontas') && px > letra(s)) { s.classList.remove('duas'); s.style.fontSize = Math.floor(px) + 'px'; } // só um pouco menor, ainda cabe em uma linha
  }
  let n; papel.style.minHeight = '';
  for (const a of APERTOS) { b.remove('aperta', 'corrida', 'so-aviso'); b.add(...a); n = mede(fala, k); if (n >= 58 * k) break; }
  if (n < 45 * k && fala.matches('.com-acao')) {
    b.add('so-aviso'); n = mede(fala, k);
    for (let i = 0; i < 2 && n < 45 * k; i++) { // duas vezes: se a página passar a rolar, a barra dela estreita o texto
      fala.querySelector('.grande').style.fontSize = 48 * k + 'px'; // uma vez e meia a letra da explicação
      papel.style.minHeight = papel.offsetHeight + fala.scrollHeight - fala.clientHeight + 'px'; n = mede(fala, k);
    }
  }
  for (const c of document.querySelectorAll('.cartaz .fala')) mede(c, k);
  document.querySelectorAll(LISTAS).forEach(temMais);
}
// O fim da lista só fica apagado enquanto ainda há o que rolar. Até 10px é só o respiro do fim.
const LISTAS = '.rolavel,.respostas', temMais = e => e.classList.toggle('rola', e.scrollHeight - e.scrollTop > e.clientHeight + 10);
document.addEventListener('scroll', e => { if (e.target.matches?.(LISTAS)) temMais(e.target); }, true);

// começo
let fechando = false; // segundo clique em "Tom:": a lista já fechou por ser um clique fora dela, e o rótulo não pode abrir de novo
addEventListener('pointerdown', e => { fechando = Boolean(e.target.closest?.('.escolha>span')?.parentNode.querySelector('select:open')); }, true);
addEventListener('click', e => { if (fechando && e.target.closest?.('.escolha>span')) e.preventDefault(); }, true);
addEventListener('mousemove', e => e.target.closest?.('option')?.focus()); // na lista aberta, mouse e setas andam na mesma opção
if (JANELA) {
  document.body.classList.add('moldura');
  $('janela').addEventListener('mousedown', e => e.preventDefault()); // o foco fica onde estava: Enter depois de voltar não minimiza de novo
  $('janela').addEventListener('click', e => { const b = e.target.closest('button'); if (b) JANELA.postMessage(b.dataset.janela); });
  JANELA.addEventListener('message', e => { S.cheia = e.data === 'cheia'; desenhar(); });
  JANELA.postMessage('estado');
  addEventListener('contextmenu', e => { if (!e.target.closest('input,textarea') && getSelection().isCollapsed) e.preventDefault(); }); // "Salvar como" e "Imprimir" não são do painel
  desenharJanela();
}
const fonte = new EventSource('/eventos');
fonte.onmessage = e => { const d = JSON.parse(e.data); if (EVENTOS[d.tipo]?.(d) !== true) desenhar(); };
fonte.onerror = () => { if (S.contato === false) return; S.contato = false; S.aba = 'prontas'; S.abaAuto = true; C.gasto ??= {}; desenhar(); };
setInterval(() => { if (!document.hidden) desenhar(); }, 1000);
new ResizeObserver(() => { if (S.contato !== null) ajustar(); }).observe(document.body);
document.fonts.ready.then(() => { if (S.contato !== null) ajustar(); });
