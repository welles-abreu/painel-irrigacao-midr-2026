# Painel Orçamentário de Irrigação 2026 — Dados do MIDR (Subfunção 607)

🌐 **Painel publicado:** [https://welles-abreu.github.io/painel-irrigacao-midr-2026/](https://welles-abreu.github.io/painel-irrigacao-midr-2026/)

Painel público interativo para acompanhar os recursos da **Subfunção 607 (Irrigação)** na **Lei Orçamentária Anual (LOA) de 2026** e verificar o cumprimento dos mínimos constitucionais regionais previstos no **Art. 42 do ADCT** (Emenda Constitucional nº 89/2015, vigente até 05/10/2028).

Em 2026, **100% da Subfunção 607 (Irrigação)** no Orçamento Federal está concentrada no **Ministério da Integração e do Desenvolvimento Regional (MIDR — Órgão 53000)** e em suas unidades vinculadas:

- **`53101`** — MIDR (Administração Direta)
- **`53201`** — Companhia de Desenvolvimento dos Vales do São Francisco e do Parnaíba (**CODEVASF**)
- **`53204`** — Departamento Nacional de Obras Contra as Secas (**DNOCS**)
- **`53207`** — Superintendência do Desenvolvimento do Centro-Oeste (**SUDECO**)

---

## Fonte Oficial dos Dados

- **Sistema:** SIOP — Sistema Integrado de Planejamento e Orçamento / Dados Abertos do Orçamento Federal
- **Endpoint público SPARQL:** `https://www1.siop.planejamento.gov.br/sparql/`
- **Recorte:** Exercício `2026`, Subfunção `607 - Irrigação`

---

## Como Interpretar os Dados

### 1. Etapas do Orçamento
- **Autógrafo:** Valor aprovado pelo Congresso Nacional antes da sanção presidencial.
- **LOA Inicial:** Orçamento aprovado no início do ano após a sanção da lei.
- **Dotação Atualizada:** Valor corrigido ao longo do ano com créditos adicionais e remanejamentos.
- **Empenhado:** Valor reservado para contratos, convênios ou obras específicas.
- **Pago:** Dinheiro efetivamente desembolsado e transferido após a entrega do bem, obra ou serviço.

### 2. Regra Constitucional (Art. 42 do ADCT)
A Constituição Federal determina que, até **05/10/2028**, os recursos destinados à irrigação devem obedecer à seguinte distribuição regional mínima:
- **50% na Região Nordeste** (preferencialmente no Semiárido);
- **20% na Região Centro-Oeste**.

### 3. Denominadores no Painel
- **Total Geral (incl. Nacional):** Calcula os percentuais do Nordeste e do Centro-Oeste sobre todo o orçamento da Subfunção 607 (incluindo dotações classificadas como `Nacional`, sem região fixa).
- **Somente Regionalizado (excl. Nacional):** Calcula os percentuais considerando apenas as dotações já regionalizadas por localizador/subtítulo no SIOP.

### 4. Nota de Transparência (Agricultura Familiar)
O parágrafo único do Art. 42 do ADCT estabelece ainda que ao menos **50% dos recursos regionais** sejam aplicados em **agricultura familiar**. Este painel audita o recorte regional na Subfunção 607 a partir do Localizador/Subtítulo oficial do SIOP; a verificação específica de agricultura familiar depende de classificação programática detalhada (Plano Orçamentário / ação específica) não disponibilizada apenas pelo recorte da subfunção no SIOP.

---

## Como Usar e Atualizar

O painel foi desenvolvido sem dependências externas de CDN (100% autônomo), funcionando tanto publicado no **GitHub Pages** quanto aberto localmente via **`file://`**.

### Estrutura do Projeto
- `index.html` — Interface web completa (HTML, CSS, SVG inline e JavaScript).
- `data/irrigacao_2026.json` — Base estruturada em JSON gerada a partir do SIOP.
- `data/irrigacao_2026.js` — Espelho JS (`window.IRRIGACAO_DATA`) para permitir abertura local via `file://` sem bloqueios de CORS.
- `data/historico_atualizacoes.csv` — Histórico das coletas realizadas.
- `fetch_siop_2026.ps1` — Script PowerShell de extração SPARQL e atualização dos arquivos de dados.

### Atualização Manual
Para atualizar os dados diretamente do SIOP em ambiente Windows/PowerShell:

```powershell
.\fetch_siop_2026.ps1
```

---

## Créditos de Automação

- Coleta automatizada diária (09:00) via `fetch_siop_2026.ps1` consultando o endpoint SPARQL oficial do SIOP, com geração automática de `data/irrigacao_2026.json`, `data/irrigacao_2026.js` e registro em `data/historico_atualizacoes.csv`.

---

## Licença

Distribuído sob a licença **MIT** — veja o arquivo [LICENSE](LICENSE) para detalhes. Copyright (c) 2026 Welles Matias de Abreu.
