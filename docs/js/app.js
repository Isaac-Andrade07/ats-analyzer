"use strict";

const tela = document.getElementById("tela");
const CATEGORIAS = {
  tecnologia: "Tecnologia", ferramenta: "Ferramenta", competencia: "Competência",
  comportamental: "Comportamental", idioma: "Idioma", formacao: "Formação",
  metodo: "Método", "termo da vaga": "Termo da vaga",
};
const COMPONENTES = {
  palavras_chave: "Palavras-chave", cargo: "Cargo", secoes: "Seções", formato: "Formato",
};

function el(tag, texto, classe) {
  const e = document.createElement(tag);
  if (texto !== undefined && texto !== null) e.textContent = texto;
  if (classe) e.className = classe;
  return e;
}

function montar(id) {
  tela.replaceChildren(document.getElementById(id).content.cloneNode(true));
  tela.focus({ preventScroll: true });
  window.scrollTo({ top: 0 });
  return tela;
}

const $ = (sel) => tela.querySelector(sel);

let tempoAviso;
function avisar(texto) {
  const aviso = document.getElementById("aviso");
  aviso.textContent = texto;
  aviso.classList.add("ativo");
  clearTimeout(tempoAviso);
  tempoAviso = setTimeout(() => aviso.classList.remove("ativo"), 3500);
}

function carregando(botao, ativo) {
  botao.disabled = ativo;
  botao.classList.toggle("carregando", ativo);
}

function dinheiro(valor) {
  return Number(valor).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
}

function dataCurta(iso) {
  return new Date(iso).toLocaleDateString("pt-BR", { day: "2-digit", month: "short", year: "numeric" });
}

function atualizarMenu() {
  document.body.classList.toggle("logado", Api.logado());
}

// ---------- Estrutura da área logada ----------

function classeNota(n) {
  return n >= 80 ? "" : n >= 45 ? "media" : "baixa";
}

function nivelTexto(n) {
  return n >= 80 ? "Alta" : n >= 45 ? "Média" : "Baixa";
}

// Monta a faixa de título, o menu lateral e devolve o espaço do conteúdo.
function montarArea(rota, titulo, idConteudo) {
  montar("t-area");
  $("[data-titulo]").textContent = titulo;
  tela.querySelectorAll(".lateral [data-rota]").forEach((a) => a.classList.toggle("ativo", a.dataset.rota === rota));
  const conteudo = $("[data-conteudo]");
  if (idConteudo) conteudo.append(document.getElementById(idConteudo).content.cloneNode(true));
  return conteudo;
}

function status(texto, valor, classe = "") {
  const s = $("[data-status]");
  s.replaceChildren(texto + " ", el("b", valor, classe));
}

function marcarMenu(rota) {
  document.querySelectorAll(".menu [data-rota]").forEach((a) => a.classList.toggle("ativo", a.dataset.rota === rota));
}

let contaCache = null;
// Arquivo usado em cada análise desta sessão, para gerar o currículo sem pedir de novo.
const arquivosDaSessao = new Map();
async function carregarConta() {
  contaCache = await Api.conta();
  const iniciais = contaCache.nome.split(/\s+/).filter(Boolean).slice(0, 2).map((p) => p[0].toUpperCase()).join("");
  document.getElementById("avatar").textContent = iniciais || "?";
  return contaCache;
}

function statusPlano(conta) {
  status("Plano:", conta.plano === "pro" ? "Pro" : "Grátis");
}

function negrito(...partes) {
  const p = el("p");
  partes.forEach((x, i) => p.append(i % 2 ? el("b", x) : x));
  return p;
}

// ---------- Telas ----------

function telaInicio() {
  if (Api.logado()) return irPara("#/painel");
  marcarMenu("");
  montar("t-inicio");
}

function telaAuth(registro) {
  if (Api.logado()) return irPara("#/painel");
  marcarMenu("");
  montar("t-auth");
  $("[data-titulo]").textContent = registro ? "Criar conta" : "Entrar";
  $("[data-botao]").textContent = registro ? "Criar conta" : "Entrar";
  tela.querySelectorAll("[data-so-registro]").forEach((e) => { e.hidden = !registro; });
  const troca = $("[data-troca]");
  troca.append(registro ? "Já tem conta? " : "Ainda não tem conta? ");
  const link = el("a", registro ? "Entrar" : "Criar conta");
  link.href = registro ? "#/entrar" : "#/criar-conta";
  troca.append(link);
  $("[name=senha]").autocomplete = registro ? "new-password" : "current-password";

  $("#formAuth").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const f = ev.target;
    const erro = $("[data-erro]");
    const botao = $("[data-botao]");
    const email = f.email.value.trim();
    const senha = f.senha.value;
    erro.textContent = "";
    if (registro && f.nome.value.trim().length < 2) return (erro.textContent = "Informe seu nome.");
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return (erro.textContent = "Informe um e-mail válido.");
    if (!senha) return (erro.textContent = "Informe a senha.");
    carregando(botao, true);
    try {
      if (registro) await Api.registrar(f.nome.value.trim(), email, senha);
      else await Api.entrar(email, senha);
      atualizarMenu();
      irPara("#/painel");
    } catch (e) {
      erro.textContent = e.message;
    } finally {
      carregando(botao, false);
    }
  });
}

async function telaPainel() {
  if (!Api.logado()) return irPara("#/entrar");
  marcarMenu("painel");
  montarArea("painel", "Painel", "t-painel");
  try {
    const [conta, lista] = await Promise.all([carregarConta(), Api.historico()]);
    $("[data-titulo]").textContent = `Olá, ${conta.nome.split(" ")[0]}`;
    statusPlano(conta);

    $("[data-k-mes]").textContent = `${conta.analises_no_mes} ${conta.analises_no_mes === 1 ? "análise" : "análises"}`;
    $("[data-k-mes-txt]").replaceWith(negrito("Limite do plano: ", `${conta.limite_mes} por mês`));

    const notas = lista.map((a) => a.nota);
    const media = notas.length ? Math.round(notas.reduce((s, n) => s + n, 0) / notas.length) : 0;
    const melhor = lista.reduce((m, a) => (!m || a.nota > m.nota ? a : m), null);
    $("[data-k-media]").textContent = notas.length ? `${media} pontos` : "—";
    $("[data-k-media-txt]").replaceWith(notas.length ? negrito("Nível ", nivelTexto(media).toLowerCase()) : el("p", "Sem análises"));
    $("[data-k-melhor]").textContent = melhor ? `${melhor.nota} pontos` : "—";
    $("[data-k-melhor-txt]").replaceWith(melhor ? negrito("", melhor.cargo || "Vaga sem título") : el("p", "Sem análises"));
    $("[data-k-total]").textContent = `${lista.length} ${lista.length === 1 ? "análise" : "análises"}`;
    const ultima = lista[0];
    $("[data-k-total-txt]").replaceWith(ultima ? negrito("Última em ", dataCurta(ultima.criado_em)) : el("p", "Sem análises"));

    const ultimas = $("[data-ultimas]");
    if (!lista.length) ultimas.replaceChildren(el("p", "Nenhuma análise ainda.", "vazio"));
    else ultimas.replaceChildren(listaAnalises(lista.slice(0, 5)));

    const evol = $("[data-evolucao]");
    if (!lista.length) evol.replaceChildren(el("p", "Nenhuma análise ainda.", "vazio"));
    else evol.replaceChildren(...lista.slice(0, 6).reverse().map((a) => barraLinha(a.cargo || dataCurta(a.criado_em), a.nota)));
  } catch (e) {
    avisar(e.message);
  }
}

function listaAnalises(lista) {
  const caixa = el("div", null, "lista-analises");
  lista.forEach((a) => {
    const item = el("a", null, "item-analise");
    item.href = `#/analise/${a.id}`;
    const info = el("span");
    info.append(el("strong", a.cargo || "Vaga sem título"));
    info.append(el("small", [a.empresa, dataCurta(a.criado_em)].filter(Boolean).join(" · ")));
    item.append(info, el("span", String(a.nota), `nota-pilula ${classeNota(a.nota)}`));
    caixa.append(item);
  });
  return caixa;
}

function barraLinha(rotulo, pct, classe) {
  const linha = el("div", null, "barra-linha");
  const nome = el("span", rotulo);
  nome.title = rotulo;
  const trilho = el("i", null, "trilho");
  const cheio = el("i", null, classe ?? (pct >= 80 ? "" : pct >= 45 ? "media" : "baixa"));
  trilho.append(cheio);
  linha.append(nome, el("b", `${Math.round(pct)}%`), trilho);
  requestAnimationFrame(() => requestAnimationFrame(() => { cheio.style.width = `${Math.max(0, Math.min(100, pct))}%`; }));
  return linha;
}

async function telaNova() {
  if (!Api.logado()) return irPara("#/entrar");
  marcarMenu("nova");
  montarArea("nova", "Nova análise", "t-nova");
  const form = $("#formAnalise");
  const soltar = $("#soltar");
  const entrada = form.arquivo;
  let arquivo = null;

  carregarConta().then((c) => {
    status("Análises no mês:", `${c.analises_no_mes} de ${c.limite_mes}`, c.analises_no_mes >= c.limite_mes ? "ruim" : "");
  }).catch((e) => avisar(e.message));

  function escolher(a) {
    if (!a) return;
    if (!/\.(pdf|docx|txt)$/i.test(a.name)) return avisar("Use um arquivo PDF, DOCX ou TXT.");
    if (a.size > 2 * 1024 * 1024) return avisar("O arquivo passa de 2 MB.");
    arquivo = a;
    $("[data-arquivo]").textContent = a.name;
    soltar.classList.add("com-arquivo");
  }
  entrada.addEventListener("change", () => escolher(entrada.files[0]));
  ["dragenter", "dragover"].forEach((t) => soltar.addEventListener(t, (e) => {
    e.preventDefault();
    soltar.classList.add("arrastando");
  }));
  ["dragleave", "drop"].forEach((t) => soltar.addEventListener(t, (e) => {
    e.preventDefault();
    soltar.classList.remove("arrastando");
  }));
  soltar.addEventListener("drop", (e) => escolher(e.dataTransfer.files[0]));

  form.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const erro = $("[data-erro]");
    const botao = $("[data-botao]");
    erro.textContent = "";
    if (!arquivo) return (erro.textContent = "Escolha o arquivo do currículo.");
    if (form.vaga.value.trim().length < 50) return (erro.textContent = "Cole a descrição completa da vaga.");
    const dados = new FormData();
    dados.append("arquivo", arquivo);
    dados.append("vaga", form.vaga.value.trim());
    dados.append("cargo", form.cargo.value.trim());
    dados.append("empresa", form.empresa.value.trim());
    carregando(botao, true);
    try {
      const r = await Api.analisar(dados);
      arquivosDaSessao.set(String(r.id), arquivo);
      irPara(`#/analise/${r.id}`);
    } catch (e) {
      erro.textContent = e.message;
    } finally {
      carregando(botao, false);
    }
  });
}

async function telaHistorico() {
  if (!Api.logado()) return irPara("#/entrar");
  marcarMenu("historico");
  montarArea("historico", "Histórico", "t-historico");
  try {
    const lista = await Api.historico();
    status("Total:", `${lista.length} ${lista.length === 1 ? "análise" : "análises"}`);
    const corpo = $("[data-linhas]");
    if (!lista.length) {
      const tr = el("tr");
      const td = el("td", "Nenhuma análise ainda.", "vazio");
      td.colSpan = 5;
      tr.append(td);
      corpo.replaceChildren(tr);
      return;
    }
    corpo.replaceChildren(...lista.map((a) => {
      const tr = el("tr");
      tr.tabIndex = 0;
      tr.append(
        el("td", a.cargo || "Vaga sem título", "cargo"),
        el("td", a.empresa || "—"),
        el("td", a.arquivo || "—"),
        el("td", dataCurta(a.criado_em)),
        el("td", String(a.nota), `dir ${classeNota(a.nota)}`)
      );
      const abrir = () => irPara(`#/analise/${a.id}`);
      tr.addEventListener("click", abrir);
      tr.addEventListener("keydown", (e) => { if (e.key === "Enter") abrir(); });
      return tr;
    }));
  } catch (e) {
    avisar(e.message);
  }
}

async function telaAnalise(id) {
  if (!Api.logado()) return irPara("#/entrar");
  marcarMenu("historico");
  montarArea("historico", "Análise", "t-resultado");
  let a;
  try {
    a = await Api.analise(id);
  } catch (e) {
    avisar(e.message);
    return irPara("#/historico");
  }
  const r = a.resultado;
  $("[data-titulo]").textContent = a.cargo || "Análise do currículo";
  $("[data-sub]").textContent = [a.empresa, a.arquivo, dataCurta(a.criado_em)].filter(Boolean).join(" · ");
  status("Resultado:", r.nivel, classeNota(r.nota) === "media" ? "alerta" : classeNota(r.nota) === "baixa" ? "ruim" : "");

  animarNota(r.nota);
  $("[data-nivel]").replaceWith(negrito("Nível ", String(r.nivel).toLowerCase()));

  const total = r.encontradas.length + r.faltando.length;
  $("[data-q-enc]").textContent = `${r.encontradas.length} de ${total}`;
  $("[data-q-enc-txt]").replaceWith(negrito("Termos da vaga no currículo", ""));
  $("[data-q-falta]").textContent = `${r.faltando.length} ${r.faltando.length === 1 ? "palavra" : "palavras"}`;
  $("[data-q-falta-txt]").replaceWith(r.faltando.length ? negrito("Principal: ", r.faltando[0].termo) : el("p", "Nenhuma faltando"));
  const okCheck = r.checagens.filter((c) => c.ok).length;
  $("[data-q-check]").textContent = `${okCheck} de ${r.checagens.length}`;
  const pendente = r.checagens.find((c) => !c.ok);
  $("[data-q-check-txt]").replaceWith(pendente ? negrito("Ajustar: ", pendente.titulo) : el("p", "Tudo certo"));

  $("[data-componentes]").replaceChildren(...Object.entries(r.componentes).map(([chave, c]) =>
    barraLinha(COMPONENTES[chave] || chave, c.maximo ? (c.pontos / c.maximo) * 100 : 0)));

  const leg = $("[data-legenda]");
  const pctOk = total ? r.encontradas.length / total : 0;
  const itemLeg = (classe, nome, n) => {
    const li = el("li", null, classe);
    li.append(el("i"), el("span", nome), el("b", String(n)));
    return li;
  };
  leg.replaceChildren(itemLeg("ok", "Encontradas", r.encontradas.length), itemLeg("falta", "Faltando", r.faltando.length));
  const rosca = $("[data-rosca]");
  requestAnimationFrame(() => requestAnimationFrame(() => { rosca.style.strokeDashoffset = String(276.46 * (1 - pctOk)); }));

  const chip = (t) => {
    const li = el("li", t.termo);
    li.title = CATEGORIAS[t.categoria] || t.categoria;
    return li;
  };
  const faltando = $("[data-faltando]");
  const encontradas = $("[data-encontradas]");
  if (r.faltando.length) faltando.replaceChildren(...r.faltando.map(chip));
  else faltando.replaceWith(el("p", "Nenhuma palavra faltando.", "vazio"));
  if (r.encontradas.length) encontradas.replaceChildren(...r.encontradas.map(chip));
  else encontradas.replaceWith(el("p", "Nenhuma palavra encontrada.", "vazio"));

  const sug = $("[data-sugestoes]");
  if (r.sugestoes.length) sug.replaceChildren(...r.sugestoes.map((s) => el("li", s)));
  else sug.replaceWith(el("p", "Nada a corrigir.", "vazio"));

  montarPlanoVaga(r);
  montarCurriculo(a, r);

  $("[data-checagens]").replaceChildren(...r.checagens.map((c) => {
    const li = el("li", null, c.ok ? "sim" : "nao");
    const texto = el("span");
    texto.append(el("strong", c.titulo), el("small", c.detalhe));
    li.append(el("b", c.ok ? "✓" : "!"), texto);
    return li;
  }));

  $("[data-excluir]").addEventListener("click", async (ev) => {
    if (!confirm("Excluir esta análise?")) return;
    const botao = ev.currentTarget;
    carregando(botao, true);
    try {
      await Api.excluirAnalise(a.id);
      avisar("Análise excluída.");
      irPara("#/historico");
    } catch (e) {
      avisar(e.message);
      carregando(botao, false);
    }
  });
}

function montarPlanoVaga(r) {
  const itens = r.plano || [];
  if (!itens.length) return $("[data-cartao-plano]").remove();
  $("[data-plano-vaga]").replaceChildren(...itens.map((i) => {
    const li = el("li");
    const topo = el("div", null, "plano-topo");
    const classe = i.prioridade === "alta" ? "alta" : i.prioridade === "média" ? "media" : "";
    topo.append(el("strong", i.termo), el("span", `Prioridade ${i.prioridade}`, `prioridade ${classe}`));
    li.append(topo, el("p", i.acao));
    if (i.estudar && i.estudar.length) {
      const ul = el("ul");
      i.estudar.forEach((x) => ul.append(el("li", x)));
      li.append(ul);
    }
    return li;
  }));
}

const CATEGORIAS_CV = ["tecnologia", "ferramenta", "metodo", "competencia", "idioma"];

function montarCurriculo(a, r) {
  const form = $("#formCurriculo");
  const opcoes = r.faltando.filter((t) => CATEGORIAS_CV.includes(t.categoria));
  if (opcoes.length) {
    $("[data-dominios]").replaceChildren(...opcoes.map((t) => {
      const rotulo = el("label");
      const caixa = el("input");
      caixa.type = "checkbox";
      caixa.value = t.termo;
      rotulo.append(caixa, t.termo);
      return rotulo;
    }));
  } else {
    $("[data-dominios-area]").remove();
  }
  const guardado = arquivosDaSessao.get(String(a.id));
  if (guardado) $("[data-cv-campo]").hidden = true;

  carregarConta().then((c) => {
    $("[data-cv-uso]").textContent = c.plano === "pro" ? "" : `${c.curriculos_no_mes} de ${c.limite_curriculos} no mês`;
    if (c.plano !== "pro" && c.curriculos_no_mes >= c.limite_curriculos) $("[data-cv-pro]").hidden = false;
  }).catch(() => {});

  form.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const erro = form.querySelector("[data-erro]");
    const botao = form.querySelector("[data-botao]");
    erro.textContent = "";
    const arquivo = guardado || form.arquivo.files[0];
    if (!arquivo) return (erro.textContent = "Escolha o arquivo do currículo.");
    const marcados = [...form.querySelectorAll("[data-dominios] input:checked")].map((c) => c.value);
    const dados = new FormData();
    dados.append("arquivo", arquivo);
    dados.append("confirmados", JSON.stringify(marcados));
    carregando(botao, true);
    try {
      const blob = await Api.curriculo(a.id, dados);
      const nome = `curriculo-${(a.cargo || "ajustado").normalize("NFD").replace(/[\u0300-\u036f]/g, "")
        .toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") || "ajustado"}.docx`;
      const link = el("a");
      link.href = URL.createObjectURL(blob);
      link.download = nome;
      document.body.append(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(link.href), 5000);
      carregarConta().then((c) => {
        $("[data-cv-uso]").textContent = c.plano === "pro" ? "" : `${c.curriculos_no_mes} de ${c.limite_curriculos} no mês`;
      }).catch(() => {});
    } catch (e) {
      erro.textContent = e.message;
      if (/limite/i.test(e.message)) $("[data-cv-pro]").hidden = false;
    } finally {
      carregando(botao, false);
    }
  });
}

function animarNota(nota) {
  const numero = $("[data-nota]");
  const inicio = performance.now();
  const duracao = 1000;
  function passo(t) {
    const p = Math.min(1, (t - inicio) / duracao);
    numero.textContent = `${Math.round(nota * (1 - Math.pow(1 - p, 3)))} pontos`;
    if (p < 1 && numero.isConnected) requestAnimationFrame(passo);
  }
  requestAnimationFrame(passo);
}

async function telaPlanos() {
  marcarMenu("planos");
  if (Api.logado()) {
    montarArea("planos", "Planos", "t-planos");
    carregarConta().then(statusPlano).catch(() => {});
  } else {
    montar("t-area");
    $("[data-titulo]").textContent = "Planos";
    tela.querySelector(".lateral").remove();
    $(".area").classList.add("sem-lateral");
    $("[data-conteudo]").append(document.getElementById("t-planos").content.cloneNode(true));
  }
  if (Api.logado()) $("[data-gratis]").remove();
  const assinar = $("[data-assinar]");
  Api.planos().then((p) => {
    $("[data-preco]").replaceChildren(dinheiro(p.pro.preco), el("small", `/${p.pro.dias} dias`));
    $("[data-g-analises]").textContent = `${p.gratis.analises_mes} análises por mês`;
    $("[data-g-curriculos]").textContent = p.gratis.curriculos_mes === 1
      ? "1 currículo ajustado por mês" : `${p.gratis.curriculos_mes} currículos ajustados por mês`;
    $("[data-p-analises]").textContent = `${p.pro.analises_mes} análises por mês`;
    if (!p.pagamentos_ativos) {
      assinar.disabled = true;
      assinar.textContent = "Em breve";
    }
  }).catch(() => {});
  if (contaCache && contaCache.plano === "pro") {
    assinar.textContent = "Renovar o Pro";
  }
  assinar.addEventListener("click", async () => {
    if (!Api.logado()) return irPara("#/criar-conta");
    carregando(assinar, true);
    try {
      const { url } = await Api.checkout();
      if (!/^https:\/\/([a-z0-9-]+\.)*mercadopago\.com(\.br)?\//i.test(url)) throw new Error("Link de pagamento inválido.");
      location.href = url;
    } catch (e) {
      avisar(e.message);
      carregando(assinar, false);
    }
  });
}

async function telaConta() {
  if (!Api.logado()) return irPara("#/entrar");
  marcarMenu("");
  montarArea("conta", "Conta", "t-conta");
  try {
    const c = await carregarConta();
    $("[data-nome]").textContent = c.nome;
    $("[data-email]").textContent = c.email;
    $("[data-plano]").textContent = c.plano === "pro" && c.pro_ate
      ? `Pro até ${new Date(c.pro_ate).toLocaleDateString("pt-BR")}` : "Grátis";
    statusPlano(c);
  } catch (e) {
    avisar(e.message);
  }
  $("[data-sair]").addEventListener("click", () => {
    Api.sair();
    contaCache = null;
    atualizarMenu();
    irPara("#/");
  });
  $("[data-sair-todos]").addEventListener("click", async (ev) => {
    if (!confirm("Encerrar a sessão em todos os aparelhos?")) return;
    const botao = ev.currentTarget;
    carregando(botao, true);
    try {
      await Api.sairDeTodos();
      atualizarMenu();
      avisar("Sessões encerradas.");
      irPara("#/entrar");
    } catch (e) {
      avisar(e.message);
      carregando(botao, false);
    }
  });
  $("#formExcluir").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const erro = $("#formExcluir [data-erro]");
    const senha = ev.target.senha.value;
    if (!senha) return (erro.textContent = "Confirme sua senha.");
    if (!confirm("Excluir a conta? Isso não pode ser desfeito.")) return;
    try {
      await Api.excluirConta(senha);
      atualizarMenu();
      avisar("Conta excluída.");
      irPara("#/");
    } catch (e) {
      erro.textContent = e.message;
    }
  });
}

// ---------- Rotas ----------

function irPara(hash) {
  if (location.hash === hash) rotear();
  else location.hash = hash;
}

function rotear() {
  atualizarMenu();
  if (Api.logado() && !contaCache) carregarConta().catch(() => {});
  const hash = location.hash || "#/";
  const analise = hash.match(/^#\/analise\/(\d+)$/);
  if (analise) return telaAnalise(analise[1]);
  const rotas = {
    "#/": telaInicio,
    "#/entrar": () => telaAuth(false),
    "#/criar-conta": () => telaAuth(true),
    "#/painel": telaPainel,
    "#/nova": telaNova,
    "#/historico": telaHistorico,
    "#/planos": telaPlanos,
    "#/conta": telaConta,
  };
  (rotas[hash] || telaInicio)();
}

window.addEventListener("hashchange", rotear);
window.addEventListener("sessao-expirada", () => {
  atualizarMenu();
  avisar("Sua sessão expirou. Entre novamente.");
  irPara("#/entrar");
});
rotear();
