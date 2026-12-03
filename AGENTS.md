# AGENTS.md — Guia de Operação Multiagente

Este arquivo define a arquitetura de agentes, responsabilidades, regras técnicas e fluxos de atualização do projeto **Painel de Irrigação 2026 — Dados do MIDR (Órgão 53000) • Subfunção 607**.

---

## 1. Contexto e Escopo do Projeto

- **Objetivo:** Coletar, auditar e publicar de forma acessível para cidadãos leigos os dados orçamentários da **Subfunção 607 (Irrigação)** no Orçamento Federal de **2026**, verificando o atendimento aos mínimos constitucionais regionais do **Art. 42 do ADCT** (EC nº 89/2015, vigente até 05/10/2028).
- **Escopo Institucional (MIDR — Órgão 53000):** Em 2026, 100% da Subfunção 607 pertence ao **Ministério da Integração e do Desenvolvimento Regional (MIDR)** e suas unidades vinculadas:
  - `53101` — MIDR Administração Direta
  - `53201` — CODEVASF (Companhia de Desenvolvimento dos Vales do São Francisco e do Parnaíba)
  - `53204` — DNOCS (Departamento Nacional de Obras Contra as Secas)
  - `53207` — SUDECO (Superintendência do Desenvolvimento do Centro-Oeste)
- **Fonte Oficial:** Endpoint SPARQL do SIOP (`https://www1.siop.planejamento.gov.br/sparql/`), grafo `GRAPH <http://orcamento.dados.gov.br/2026/>`.
- **Publicação Pública:**
  - Repositório: `https://github.com/welles-abreu/painel-irrigacao-midr-2026`
  - Painel Web (GitHub Pages): `https://welles-abreu.github.io/painel-irrigacao-midr-2026/`
  - Infográfico do Processo: `https://welles-abreu.github.io/painel-irrigacao-midr-2026/infografico.html`

---

## 2. Arquitetura Multiagente (Papéis e Responsabilidades)

### 2.1. Agente Coordenador (Orquestração, Extração e Publicação)
- **Responsabilidades:**
  - Consultar o endpoint SPARQL do SIOP e manter o script `fetch_siop_2026.ps1`.
  - Classificar cada item por macrorregião a partir do código e rótulo do `loa:Subtitulo` (`001x` Norte, `002x` Nordeste, `003x` Sudeste, `004x` Sul, `005x` Centro-Oeste, `0001` Nacional, `0002` Exterior).
  - Orquestrar os subagentes de auditoria e design em paralelo ou em sequência.
  - Gerenciar a automação diária às **09:00 (`America/Sao_Paulo`)** e publicar atualizações no GitHub via `gh`.

### 2.2. Subagente Auditor de Dados Orçamentários (`research` / somente leitura)
- **Responsabilidades:**
  - Conferir a consistência matemática entre `itens`, `regioes`, `unidadesOrcamentarias` e `totais` nas 7 métricas (`ploa`, `autografo`, `inicial`, `atualizada`, `empenhado`, `liquidado`, `pago`).
  - Validar os cálculos do **Art. 42 do ADCT**:
    - **Nordeste:** mínimo de **50%** (preferencialmente no Semiárido).
    - **Centro-Oeste:** mínimo de **20%**.
    - Avaliar sob dois denominadores: **Total Geral** (inclui `0001 - Nacional`) e **Somente Regionalizado** (exclui `0001 - Nacional`).
  - Identificar divergências entre etapas (ex.: Autógrafo vs. LOA Inicial vs. Dotação Atualizada vs. Pago) e apontar notas de transparência necessárias para o público leigo.

### 2.3. Subagente Designer e Desenvolvedor Front-End Cívico (`self`)
- **Responsabilidades:**
  - Manter `index.html`, `infografico.html` e `README.md` com linguagem clara, acessível para leigos e identidade explícita do **MIDR (Órgão 53000)**.
  - Garantir que todas as visualizações (gráficos SVG, cartões KPI, medidores ADCT e tabelas) sejam **100% autônomas**, sem dependências externas de CDN, funcionando tanto via `https://` (GitHub Pages) quanto via `file://`.
  - Traduzir termos técnicos (`LOA Inicial`, `Dotação Atualizada`, `Empenhado`, `Pago`, `Art. 42 do ADCT`) diretamente na interface.

---

## 3. Estrutura de Arquivos

| Arquivo | Função |
| :--- | :--- |
| `fetch_siop_2026.ps1` | Script PowerShell oficial de coleta no SIOP, classificação regional, cálculo ADCT e geração dos dados. |
| `data/irrigacao_2026.json` | Base estruturada em JSON com metadados, totais, verificação ADCT, regiões, UOs e itens agrupados. |
| `data/irrigacao_2026.js` | Wrapper JavaScript (`window.IRRIGACAO_DATA = ...`) para compatibilidade offline e `file://`. |
| `data/historico_atualizacoes.csv` | Registro histórico diário das execuções automatizadas. |
| `index.html` | Painel público interativo (KPIs, Art. 42 ADCT, comparativo conjunto 4 etapas, gráficos e tabela filtrável). |
| `infografico.html` | Infográfico visual do processo de criação e da arquitetura multiagente. |
| `README.md` | Documentação pública do projeto no GitHub. |
| `AGENTS.md` | Este guia de operação para agentes de IA. |

---

## 4. Regras Obrigatórias para Qualquer Agente

1. **Precisão Monetária:** No PowerShell (`fetch_siop_2026.ps1`), utilizar sempre `[decimal]` (nunca `[double]`) para somas e diferenças em reais, evitando erros de arredondamento de centavos em ponto flutuante.
2. **Transparência Metodológica (Agricultura Familiar):** Sempre deixar explícito que o painel audita a distribuição regional na Subfunção 607 (`50% NE` / `20% CO`). A exigência do parágrafo único do Art. 42 do ADCT (mínimo de 50% desses recursos em agricultura familiar) depende de classificação programática/PO específica não detalhada apenas pela subfunção no SIOP.
3. **Autonomia Front-End:** Não adicionar bibliotecas via CDN externa (`cdn.jsdelivr.net`, `unpkg.com`, etc.) em `index.html` ou `infografico.html`. Manter SVG/CSS/JS inline e compatibilidade com `file://`.
4. **Atualização Padrão dos Dados:**
   ```powershell
   powershell -ExecutionPolicy Bypass -File ".\fetch_siop_2026.ps1"
   ```
5. **Publicação no GitHub:** Após atualizar dados ou interface, publicar os arquivos modificados na branch `main` do repositório `welles-abreu/painel-irrigacao-midr-2026` para atualização automática do GitHub Pages.
