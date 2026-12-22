# Passa: análise de currículo para ATS

Aplicação web (SaaS) que mostra se um currículo passa pelos filtros automáticos de recrutamento (ATS). A pessoa envia o currículo em PDF, DOCX ou TXT, cola a descrição da vaga e recebe uma nota de 0 a 100, as palavras-chave encontradas e faltando, as seções reconhecidas e sugestões de correção. Para cada vaga, o sistema também monta um plano do que estudar e gera um currículo reorganizado para ela, em DOCX. Cada conta tem histórico de análises e limite mensal conforme o plano, e o plano Pro é vendido pelo Mercado Pago.

**Site:** https://isaac-andrade07.github.io/ats-analyzer/

## Como a nota é calculada

O motor de análise foi escrito do zero em Python, sem serviços de IA externos.

| Critério | Peso | O que verifica |
|---|---|---|
| Palavras-chave | 50 | Ferramentas, tecnologias, competências, idiomas e formação citados na vaga, com sinônimos (ex.: "PROCV" e "PROCX"), e termos que se repetem na descrição |
| Cargo | 10 | Se o título da vaga aparece no currículo |
| Seções | 20 | Resumo, experiência, formação, competências e contato com títulos que um ATS reconhece |
| Formato | 20 | Número de páginas, quantidade de texto, caracteres ilegíveis e presença de datas |

Os termos têm pesos diferentes: uma tecnologia ou ferramenta exigida pesa mais que uma competência comportamental. O texto é normalizado (minúsculas, sem acentos) e a busca é por palavra inteira, para que "SQL" não seja encontrado dentro de "MySQL".

## Plano de estudos e currículo ajustado

- **Para ter mais chances:** cada termo que a vaga pede e o currículo não mostra vira uma recomendação, com prioridade (tecnologias e ferramentas primeiro), o que fazer no currículo e onde estudar, sempre em fontes gratuitas conhecidas.
- **Currículo para esta vaga:** a pessoa marca o que já domina entre os termos faltando e baixa um DOCX em uma coluna, com as seções na ordem que o ATS espera, o cargo da vaga no título e as competências completadas. Só entra no arquivo o que já estava no currículo ou o que a pessoa marcou: a API recusa qualquer termo que não tenha saído da própria análise.

## Pagamentos

O plano Pro é um passe de 30 dias, pago uma vez por Pix ou cartão no Checkout Pro do Mercado Pago, sem renovação automática.

- A API cria o checkout com uma referência aleatória ligada à conta.
- O Mercado Pago avisa o webhook, que confere a assinatura `x-signature` (HMAC-SHA256) e depois consulta o pagamento na API do Mercado Pago. O status, o valor e a moeda vêm sempre dessa consulta, nunca da notificação.
- Notificações repetidas não somam dias, valores menores não liberam o plano e estornos retiram o Pro.

## Arquitetura

```
docs/        front-end em HTML, CSS e JavaScript (GitHub Pages)
analisador/  motor de análise: leitura de arquivos, normalização e cálculo da nota
app/         API em FastAPI: autenticação, análises, conta e pagamentos
alembic/     migrações do banco PostgreSQL
tests/       testes do motor e da API
```

- **API:** FastAPI, SQLAlchemy 2, Alembic, PostgreSQL (Neon), autenticação JWT e senhas com bcrypt.
- **Leitura de arquivos:** pypdf e python-docx, com validação pela assinatura do arquivo.
- **Front-end:** JavaScript puro, sem frameworks, com rotas por hash, arrastar e soltar e animações em CSS.
- **Deploy:** Docker no Render, banco no Neon e site no GitHub Pages.

## Privacidade e segurança

- O arquivo do currículo não é armazenado: apenas o resultado da análise.
- Cada usuário acessa somente as próprias análises.
- Limite de tentativas de login, de cadastros e de análises por minuto, usando o IP real informado pelo Cloudflare (o `X-Forwarded-For` não é usado porque pode ser forjado).
- O plano Pro só é liberado por pagamento confirmado na API do Mercado Pago.
- Sessões invalidadas ao trocar a senha ou ao sair de todos os aparelhos.
- Cabeçalhos de segurança, Content Security Policy e documentação da API desativada em produção.
- CodeQL, Dependabot e pip-audit no repositório. Detalhes em [SECURITY.md](SECURITY.md).

Os planos Grátis e Pro funcionam em modo demonstração: nenhum pagamento é processado.

## Como executar

```bash
pip install -r requirements-dev.txt
alembic upgrade head
uvicorn app.main:app --reload

# Em outro terminal, o front-end
python -m http.server 5500 --directory docs
```

Acesse http://127.0.0.1:5500.

## Testes

```bash
pytest -q
ruff check .
```

## Tecnologias

Python, FastAPI, SQLAlchemy, Alembic, PostgreSQL, pypdf, python-docx, pytest, JavaScript, HTML, CSS, Docker, GitHub Actions.

## Licença

MIT
