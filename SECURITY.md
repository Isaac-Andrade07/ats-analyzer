# Segurança

## Como relatar uma vulnerabilidade

Se encontrar uma falha de segurança, não abra uma issue pública. Use a opção **Report a vulnerability** na aba Security deste repositório. Responderei assim que possível.

## Medidas adotadas

- Senhas com bcrypt e regras contra senhas fracas; e-mail não pode ser usado como senha.
- Tokens JWT com audiência, expiração e versão: trocar a senha ou usar "Sair de todos os aparelhos" invalida as sessões antigas.
- Limite de tentativas de login por e-mail e por IP, de cadastros por IP e de análises por minuto.
- O IP do cliente só é lido dos cabeçalhos do proxy quando a hospedagem é configurada para isso, evitando falsificação.
- Arquivos validados pela assinatura (não só pela extensão), limite de 2 MB e de páginas; corpo das requisições limitado a 3 MB.
- O currículo enviado não é armazenado: apenas o resultado da análise.
- Cada usuário só acessa as próprias análises.
- Cabeçalhos de segurança (CSP, X-Frame-Options, HSTS, nosniff) e documentação da API desativada em produção.
- Front-end sem `innerHTML` com dados do usuário e com Content Security Policy.
- CodeQL, Dependabot e pip-audit no repositório.
