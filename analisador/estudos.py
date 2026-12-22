"""Plano de melhoria: o que fazer com cada termo que a vaga pede e o currículo não mostra."""

# Termo -> o que estudar. Só fontes conhecidas e gratuitas (ou com versão gratuita).
ESTUDOS: dict[str, list[str]] = {
    "Excel": ["Cursos gratuitos de Excel da Fundação Bradesco (Escola Virtual)",
              "Treinamentos de Excel no Microsoft Learn"],
    "Excel avançado": ["Excel intermediário e avançado da Fundação Bradesco (Escola Virtual)",
                       "Praticar fórmulas como SOMASES, CONT.SES e PROCX em planilhas reais"],
    "Tabela dinâmica": ["Módulo de tabelas dinâmicas nos cursos de Excel da Fundação Bradesco"],
    "PROCV/PROCX": ["Praticar PROCV e PROCX com uma base de clientes ou produtos"],
    "VBA": ["Introdução a macros e VBA no Microsoft Learn"],
    "Power BI": ["Trilhas de Power BI no Microsoft Learn (preparatório PL-300)"],
    "Tableau": ["Tableau Public e os vídeos de treinamento gratuitos da Tableau"],
    "Looker Studio": ["Central de ajuda e tutoriais do Looker Studio, do Google"],
    "Google Sheets": ["Treinamentos do Google Workspace sobre Planilhas"],
    "Pacote Office": ["Cursos de Word, Excel e PowerPoint da Fundação Bradesco (Escola Virtual)"],
    "Word": ["Curso de Word da Fundação Bradesco (Escola Virtual)"],
    "PowerPoint": ["Curso de PowerPoint da Fundação Bradesco (Escola Virtual)"],
    "SAP": ["Cursos introdutórios do SAP Learning (learning.sap.com)"],
    "TOTVS": ["Conteúdos da TOTVS e vídeos sobre o Protheus"],
    "ERP": ["Curso introdutório de sistemas de gestão (ERP) do SENAI ou do Sebrae"],
    "CRM": ["Trilhas gratuitas da HubSpot Academy ou do Salesforce Trailhead"],
    "Jira": ["Cursos gratuitos da Atlassian University sobre Jira"],
    "Python": ["Curso de Python do Curso em Vídeo (YouTube)",
               "Exercícios práticos com projetos pequenos no GitHub"],
    "SQL": ["Curso de MySQL do Curso em Vídeo (YouTube)", "Exercícios de SQL com dados públicos"],
    "PostgreSQL": ["Documentação oficial do PostgreSQL, com o tutorial inicial"],
    "MySQL": ["Curso de MySQL do Curso em Vídeo (YouTube)"],
    "SQL Server": ["Trilhas de SQL Server no Microsoft Learn"],
    "JavaScript": ["Curso de JavaScript do Curso em Vídeo (YouTube)", "Certificações do freeCodeCamp"],
    "TypeScript": ["Documentação oficial do TypeScript (TypeScript Handbook)"],
    "HTML": ["Curso de HTML5 e CSS3 do Curso em Vídeo (YouTube)"],
    "CSS": ["Curso de HTML5 e CSS3 do Curso em Vídeo (YouTube)"],
    "React": ["Documentação oficial do React (react.dev), com os tutoriais"],
    "Node.js": ["Documentação oficial do Node.js e um projeto de API simples"],
    "Java": ["Curso de Java do Curso em Vídeo (YouTube)"],
    "C#": ["Trilhas de C# e .NET no Microsoft Learn"],
    "PHP": ["Curso de PHP do Curso em Vídeo (YouTube)"],
    "APIs REST": ["Criar e documentar uma API simples e publicar no GitHub"],
    "Git": ["Curso de Git e GitHub do Curso em Vídeo (YouTube)"],
    "Docker": ["Guia oficial Get Started do Docker"],
    "Cloud": ["Treinamentos gratuitos AWS Skill Builder ou Microsoft Learn (Azure Fundamentals)"],
    "Pandas": ["Tutoriais oficiais do pandas e análise de uma base pública"],
    "Machine Learning": ["Curso de Machine Learning do Google (Machine Learning Crash Course)"],
    "Inteligência artificial": ["Trilhas de IA no Microsoft Learn ou no Google"],
    "Testes automatizados": ["Documentação do pytest ou do Jest, com testes em um projeto próprio"],
    "Scrum/Ágil": ["Guia do Scrum oficial em português (scrumguides.org)"],
    "Análise de dados": ["Trilhas de análise de dados no Microsoft Learn",
                         "Um projeto com dados públicos em Excel ou Power BI"],
    "Indicadores (KPIs)": ["Conteúdos de gestão por indicadores do Sebrae"],
    "Dashboards": ["Montar um painel em Power BI ou Looker Studio com dados públicos"],
    "Relatórios": ["Praticar relatórios no Excel com tabela dinâmica e gráficos"],
    "Melhoria contínua": ["Cursos de Lean e melhoria de processos do SENAI"],
    "Gestão de processos": ["Cursos de mapeamento de processos do Sebrae ou do SENAI"],
    "Controle de custos": ["Cursos de gestão financeira e de custos do Sebrae"],
    "Faturamento": ["Cursos de rotinas administrativas e financeiras do SENAI ou do Sebrae"],
    "Atendimento ao cliente": ["Cursos de atendimento ao cliente do Sebrae"],
    "Customer Success": ["Cursos gratuitos de Customer Success da HubSpot Academy"],
    "Logística": ["Cursos de logística do SENAI"],
    "Planejamento": ["Cursos de planejamento e controle da produção do SENAI"],
    "Qualidade": ["Cursos de gestão da qualidade e ISO 9001 do SENAI"],
    "Financeiro": ["Cursos de contas a pagar e receber e rotinas financeiras do Sebrae ou do SENAI"],
    "Negociação": ["Cursos de negociação do Sebrae"],
    "Gestão de fornecedores": ["Cursos de compras e gestão de fornecedores do Sebrae ou do SENAI"],
    "Inglês": ["Prática diária com aplicativos gratuitos de idiomas e conteúdo em inglês"],
    "Espanhol": ["Prática diária com aplicativos gratuitos de idiomas e conteúdo em espanhol"],
    "Ensino superior": ["Graduação, inclusive tecnólogo EaD; informe no currículo se já estiver cursando"],
}

POR_CATEGORIA = {
    "ferramenta": "Cursos introdutórios da ferramenta e prática com exemplos reais",
    "tecnologia": "Documentação oficial e um projeto pequeno publicado no GitHub",
    "competencia": "Cursos gratuitos do Sebrae ou do SENAI na área",
    "metodo": "Material oficial do método e aplicação em uma rotina de trabalho",
    "idioma": "Prática diária com aplicativos gratuitos de idiomas",
    "formacao": "Verificar a formação pedida e informar no currículo se já estiver cursando",
}

PRIORIDADE_CATEGORIA = {"tecnologia": 1, "ferramenta": 1, "competencia": 1, "formacao": 2,
                        "idioma": 2, "metodo": 2, "comportamental": 3, "termo da vaga": 3}
NOME_PRIORIDADE = {1: "alta", 2: "média", 3: "baixa"}


def acao_para(termo: str, categoria: str) -> str:
    if categoria == "comportamental":
        return f"Mostre {termo.lower()} com um exemplo concreto em uma experiência, em vez de só citar."
    if categoria == "termo da vaga":
        return f"A vaga repete \"{termo}\". Se isso faz parte da sua rotina, use essa palavra no currículo."
    if categoria == "formacao":
        return "Informe sua formação, inclusive se estiver cursando, com instituição e previsão de conclusão."
    return f"Se você já usa {termo}, cite no currículo com um exemplo. Se ainda não, vale estudar."


def plano_de_melhoria(faltando: list[dict]) -> list[dict]:
    """Uma recomendação por termo faltando, das mais importantes para as menos importantes."""
    itens = []
    for item in faltando:
        termo, categoria = item["termo"], item["categoria"]
        prioridade = PRIORIDADE_CATEGORIA.get(categoria, 3)
        estudar = ESTUDOS.get(termo) or ([POR_CATEGORIA[categoria]] if categoria in POR_CATEGORIA else [])
        itens.append({
            "termo": termo,
            "categoria": categoria,
            "prioridade": NOME_PRIORIDADE[prioridade],
            "acao": acao_para(termo, categoria),
            "estudar": estudar,
        })
    itens.sort(key=lambda i: {"alta": 0, "média": 1, "baixa": 2}[i["prioridade"]])
    return itens[:12]
