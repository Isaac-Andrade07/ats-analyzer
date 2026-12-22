"use strict";

const Api = (() => {
  const CHAVE = "passa-token";
  let token = sessionStorage.getItem(CHAVE);

  function salvarToken(novo) {
    token = novo;
    if (novo) sessionStorage.setItem(CHAVE, novo);
    else sessionStorage.removeItem(CHAVE);
  }

  async function pedir(caminho, { metodo = "GET", json, form, binario = false } = {}) {
    const cabecalhos = {};
    if (token) cabecalhos.Authorization = `Bearer ${token}`;
    let corpo;
    if (json !== undefined) {
      cabecalhos["Content-Type"] = "application/json";
      corpo = JSON.stringify(json);
    } else if (form) {
      corpo = form;
    }
    let resposta;
    try {
      resposta = await fetch(window.API_URL + caminho, { method: metodo, headers: cabecalhos, body: corpo });
    } catch {
      throw new Error("Não foi possível conectar. Tente novamente em instantes.");
    }
    if (resposta.status === 401 && token) {
      salvarToken(null);
      window.dispatchEvent(new Event("sessao-expirada"));
    }
    if (resposta.status === 204) return null;
    if (binario && resposta.ok) return resposta.blob();
    const dados = await resposta.json().catch(() => ({}));
    if (!resposta.ok) throw new Error(mensagemDeErro(dados, resposta.status));
    return dados;
  }

  function mensagemDeErro(dados, status) {
    if (typeof dados.detail === "string") return dados.detail;
    if (Array.isArray(dados.detail) && dados.detail.length) {
      const msg = String(dados.detail[0].msg || "");
      return msg.replace(/^Value error, /, "") || "Confira os dados informados.";
    }
    return status === 429 ? "Muitas tentativas. Espere um pouco." : "Algo deu errado. Tente novamente.";
  }

  return {
    logado: () => Boolean(token),
    sair: () => salvarToken(null),
    async registrar(nome, email, senha) {
      salvarToken((await pedir("/api/auth/registro", { metodo: "POST", json: { nome, email, senha } })).access_token);
    },
    async entrar(email, senha) {
      salvarToken((await pedir("/api/auth/login", { metodo: "POST", json: { email, senha } })).access_token);
    },
    conta: () => pedir("/api/conta"),
    planos: () => pedir("/api/pagamentos/planos"),
    checkout: () => pedir("/api/pagamentos/checkout", { metodo: "POST" }),
    async sairDeTodos() {
      await pedir("/api/conta/sair-de-todos", { metodo: "POST" });
      salvarToken(null);
    },
    async excluirConta(senha) {
      await pedir("/api/conta/excluir", { metodo: "POST", json: { senha } });
      salvarToken(null);
    },
    analisar: (form) => pedir("/api/analises", { metodo: "POST", form }),
    historico: () => pedir("/api/analises"),
    analise: (id) => pedir(`/api/analises/${encodeURIComponent(id)}`),
    curriculo: (id, form) => pedir(`/api/analises/${encodeURIComponent(id)}/curriculo`, { metodo: "POST", form, binario: true }),
    excluirAnalise: (id) => pedir(`/api/analises/${encodeURIComponent(id)}`, { metodo: "DELETE" }),
  };
})();
