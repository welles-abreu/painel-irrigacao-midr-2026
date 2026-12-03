# Coleta automatizada dos dados orcamentarios da Subfuncao 607 (Irrigacao) - LOA 2026 (SIOP)
# Fonte oficial: https://www1.siop.planejamento.gov.br/sparql/

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$BaseDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$DataDir = Join-Path $BaseDir "data"
if (-not (Test-Path $DataDir)) {
    New-Item -ItemType Directory -Path $DataDir -Force | Out-Null
}

$Endpoint = "https://www1.siop.planejamento.gov.br/sparql/"

$SparqlQuery = @"
PREFIX loa: <http://vocab.e.gov.br/2013/09/loa#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>

SELECT
  ?uoCod ?uoLabel
  ?progCod ?progLabel
  ?acCod ?acLabel
  ?stCod ?stLabel
  ?gndCod ?gndLabel
  ?rpCod
  (SUM(xsd:decimal(?ploa)) AS ?sPloa)
  (SUM(xsd:decimal(?auto)) AS ?sAuto)
  (SUM(xsd:decimal(?ini)) AS ?sIni)
  (SUM(xsd:decimal(?atu)) AS ?sAtu)
  (SUM(xsd:decimal(?emp)) AS ?sEmp)
  (SUM(xsd:decimal(?liq)) AS ?sLiq)
  (SUM(xsd:decimal(?pag)) AS ?sPag)
WHERE {
  GRAPH <http://orcamento.dados.gov.br/2026/> {
    ?i a loa:ItemDespesa ;
       loa:temSubfuncao ?sf ;
       loa:temUnidadeOrcamentaria ?uo ;
       loa:temPrograma ?prog ;
       loa:temAcao ?ac ;
       loa:temSubtitulo ?st ;
       loa:temGND ?gnd ;
       loa:temResultadoPrimario ?rp ;
       loa:valorProjetoLei ?ploa ;
       loa:valorAutografo ?auto ;
       loa:valorDotacaoInicial ?ini ;
       loa:valorLeiMaisCredito ?atu ;
       loa:valorEmpenhado ?emp ;
       loa:valorLiquidado ?liq ;
       loa:valorPago ?pag .
    ?sf loa:codigo "607" .
    ?uo loa:codigo ?uoCod ; rdfs:label ?uoLabel .
    ?prog loa:codigo ?progCod ; rdfs:label ?progLabel .
    ?ac loa:codigo ?acCod ; rdfs:label ?acLabel .
    ?st loa:codigo ?stCod ; rdfs:label ?stLabel .
    ?gnd loa:codigo ?gndCod ; rdfs:label ?gndLabel .
    ?rp loa:codigo ?rpCod .
  }
}
GROUP BY ?uoCod ?uoLabel ?progCod ?progLabel ?acCod ?acLabel ?stCod ?stLabel ?gndCod ?gndLabel ?rpCod
ORDER BY DESC(?sAtu) DESC(?sIni)
"@

Write-Host "Consultando endpoint SPARQL do SIOP (LOA 2026 - Subfuncao 607)..."
$csvRaw = Invoke-RestMethod -Uri $Endpoint -Method Post -Body @{ query = $SparqlQuery } -Headers @{ Accept = "text/csv" } -TimeoutSec 60

# Parse CSV com UTF-8
$rows = $csvRaw | ConvertFrom-Csv

function Get-RegiaoFromSubtitulo {
    param([string]$stCod, [string]$stLabel)

    if ($stCod -eq "0001") { return "Nacional" }
    if ($stCod -eq "0002") { return "Exterior" }

    # Faixas oficiais de localizador no SIOP/IBGE:
    # 0010..0019 = Norte; 0020..0029 = Nordeste; 0030..0039 = Sudeste; 0040..0049 = Sul; 0050..0059 = Centro-Oeste
    if ($stCod -match "^001\d$") { return "Norte" }
    if ($stCod -match "^002\d$") { return "Nordeste" }
    if ($stCod -match "^003\d$") { return "Sudeste" }
    if ($stCod -match "^004\d$") { return "Sul" }
    if ($stCod -match "^005\d$") { return "Centro-Oeste" }

    # Fallback por texto do subtitulo (caso haja localizador municipal ou especial)
    $lbl = $stLabel.ToLowerInvariant()
    if ($lbl -match "nordeste|maranh|piau|cear|rio grande do norte|para[ií]ba|pernambuco|alagoas|sergipe|bahia|semi[aá]rido") { return "Nordeste" }
    if ($lbl -match "centro-oeste|mato grosso do sul|mato grosso|goi[aá]s|distrito federal") { return "Centro-Oeste" }
    if ($lbl -match "norte|rond[oô]nia|acre|amazonas|roraima|par[aá]|amap[aá]|tocantins") { return "Norte" }
    if ($lbl -match "sudeste|minas gerais|esp[ií]rito santo|rio de janeiro|s[aã]o paulo") { return "Sudeste" }
    if ($lbl -match "sul|paran[aá]|santa catarina|rio grande do sul") { return "Sul" }
    if ($lbl -match "nacional") { return "Nacional" }
    return "Outras / Nao Classificado"
}

$items = @()
$regioesMap = @{}
$uoMap = @{}

$metrics = @("ploa", "autografo", "inicial", "atualizada", "empenhado", "liquidado", "pago")
$totais = @{}
foreach ($m in $metrics) { $totais[$m] = [decimal]0 }

foreach ($r in $rows) {
    $regiao = Get-RegiaoFromSubtitulo -stCod $r.stCod -stLabel $r.stLabel
    $ploa = [decimal]$r.sPloa
    $auto = [decimal]$r.sAuto
    $ini  = [decimal]$r.sIni
    $atu  = [decimal]$r.sAtu
    $emp  = [decimal]$r.sEmp
    $liq  = [decimal]$r.sLiq
    $pag  = [decimal]$r.sPag

    $item = [ordered]@{
        uoCod      = $r.uoCod
        uoLabel    = $r.uoLabel
        progCod    = $r.progCod
        progLabel  = $r.progLabel
        acCod      = $r.acCod
        acLabel    = $r.acLabel
        stCod      = $r.stCod
        stLabel    = $r.stLabel
        regiao     = $regiao
        gndCod     = $r.gndCod
        gndLabel   = $r.gndLabel
        rpCod      = $r.rpCod
        ploa       = [Math]::Round($ploa, 2)
        autografo  = [Math]::Round($auto, 2)
        inicial    = [Math]::Round($ini, 2)
        atualizada = [Math]::Round($atu, 2)
        empenhado  = [Math]::Round($emp, 2)
        liquidado  = [Math]::Round($liq, 2)
        pago       = [Math]::Round($pag, 2)
    }
    $items += $item

    $totais.ploa       += $ploa
    $totais.autografo  += $auto
    $totais.inicial    += $ini
    $totais.atualizada += $atu
    $totais.empenhado  += $emp
    $totais.liquidado  += $liq
    $totais.pago       += $pag

    if (-not $regioesMap.ContainsKey($regiao)) {
        $regioesMap[$regiao] = [ordered]@{
            regiao     = $regiao
            ploa       = 0.0
            autografo  = 0.0
            inicial    = 0.0
            atualizada = 0.0
            empenhado  = 0.0
            liquidado  = 0.0
            pago       = 0.0
        }
    }
    $regioesMap[$regiao].ploa       += $ploa
    $regioesMap[$regiao].autografo  += $auto
    $regioesMap[$regiao].inicial    += $ini
    $regioesMap[$regiao].atualizada += $atu
    $regioesMap[$regiao].empenhado  += $emp
    $regioesMap[$regiao].liquidado  += $liq
    $regioesMap[$regiao].pago       += $pag

    if (-not $uoMap.ContainsKey($r.uoCod)) {
        $uoMap[$r.uoCod] = [ordered]@{
            uoCod      = $r.uoCod
            uoLabel    = $r.uoLabel
            inicial    = 0.0
            atualizada = 0.0
            empenhado  = 0.0
            liquidado  = 0.0
            pago       = 0.0
        }
    }
    $uoMap[$r.uoCod].inicial    += $ini
    $uoMap[$r.uoCod].atualizada += $atu
    $uoMap[$r.uoCod].empenhado  += $emp
    $uoMap[$r.uoCod].liquidado  += $liq
    $uoMap[$r.uoCod].pago       += $pag
}

foreach ($k in $totais.Keys | ForEach-Object { $_ }) {
    $totais[$k] = [Math]::Round($totais[$k], 2)
}

$regioesList = @()
foreach ($rk in ($regioesMap.Keys | Sort-Object)) {
    $entry = $regioesMap[$rk]
    foreach ($m in $metrics) { $entry[$m] = [Math]::Round($entry[$m], 2) }
    $regioesList += $entry
}

$uoList = @()
foreach ($uk in $uoMap.Keys) {
    $entry = $uoMap[$uk]
    foreach ($m in @("inicial", "atualizada", "empenhado", "liquidado", "pago")) {
        $entry[$m] = [Math]::Round($entry[$m], 2)
    }
    $uoList += $entry
}
$uoList = $uoList | Sort-Object -Property atualizada -Descending

function Test-AdctArt42 {
    param([string]$metricKey)

    $totalGeral = $totais[$metricKey]
    $nac = if ($regioesMap.ContainsKey("Nacional")) { [decimal]$regioesMap["Nacional"][$metricKey] } else { [decimal]0 }
    $ne  = if ($regioesMap.ContainsKey("Nordeste")) { [decimal]$regioesMap["Nordeste"][$metricKey] } else { [decimal]0 }
    $co  = if ($regioesMap.ContainsKey("Centro-Oeste")) { [decimal]$regioesMap["Centro-Oeste"][$metricKey] } else { [decimal]0 }
    $totalRegionalizado = [Math]::Round($totalGeral - $nac, 2)

    $pctNeGeral = if ($totalGeral -gt 0) { [Math]::Round(($ne / $totalGeral) * 100, 2) } else { 0.0 }
    $pctCoGeral = if ($totalGeral -gt 0) { [Math]::Round(($co / $totalGeral) * 100, 2) } else { 0.0 }
    $pctNeReg   = if ($totalRegionalizado -gt 0) { [Math]::Round(($ne / $totalRegionalizado) * 100, 2) } else { 0.0 }
    $pctCoReg   = if ($totalRegionalizado -gt 0) { [Math]::Round(($co / $totalRegionalizado) * 100, 2) } else { 0.0 }

    return [ordered]@{
        base = $metricKey
        totalGeral = $totalGeral
        totalRegionalizado = $totalRegionalizado
        nordeste = [ordered]@{
            valor = [Math]::Round($ne, 2)
            minimoPct = 50.0
            pctSobreTotalGeral = $pctNeGeral
            atendeTotalGeral = ($pctNeGeral -ge 50.0)
            diferencaValorTotalGeral = [Math]::Round($ne - ($totalGeral * 0.50), 2)
            pctSobreRegionalizado = $pctNeReg
            atendeRegionalizado = ($pctNeReg -ge 50.0)
        }
        centroOeste = [ordered]@{
            valor = [Math]::Round($co, 2)
            minimoPct = 20.0
            pctSobreTotalGeral = $pctCoGeral
            atendeTotalGeral = ($pctCoGeral -ge 20.0)
            diferencaValorTotalGeral = [Math]::Round($co - ($totalGeral * 0.20), 2)
            pctSobreRegionalizado = $pctCoReg
            atendeRegionalizado = ($pctCoReg -ge 20.0)
        }
    }
}

$adct = [ordered]@{
    norma = "Art. 42 do ADCT (CF/1988, redacao EC 89/2015 - vigente ate 05/10/2028)"
    regra = "50% na Regiao Nordeste (preferencialmente Semiarido) e 20% na Regiao Centro-Oeste; minimo de 50% destes em agricultura familiar."
    inicial    = Test-AdctArt42 -metricKey "inicial"
    atualizada = Test-AdctArt42 -metricKey "atualizada"
    empenhado  = Test-AdctArt42 -metricKey "empenhado"
    pago       = Test-AdctArt42 -metricKey "pago"
}

$nowIso = (Get-Date).ToString("yyyy-MM-ddTHH:mm:ssK")
$nowBr  = (Get-Date).ToString("dd/MM/yyyy HH:mm:ss")

$payload = [ordered]@{
    metadata = [ordered]@{
        exercicio = 2026
        subfuncao = "607 - Irrigacao"
        fonte = "SIOP / Dados Abertos do Orcamento Federal (SPARQL)"
        endpoint = $Endpoint
        atualizadoEmIso = $nowIso
        atualizadoEmBr  = $nowBr
        totalRegistros = $items.Count
    }
    totais = $totais
    adctArt42 = $adct
    regioes = $regioesList
    unidadesOrcamentarias = $uoList
    itens = $items
}

$json = $payload | ConvertTo-Json -Depth 6
$jsonPath = Join-Path $DataDir "irrigacao_2026.json"
$jsPath   = Join-Path $DataDir "irrigacao_2026.js"

[System.IO.File]::WriteAllText($jsonPath, $json, [System.Text.UTF8Encoding]::new($false))
[System.IO.File]::WriteAllText($jsPath, "window.IRRIGACAO_DATA = $json;", [System.Text.UTF8Encoding]::new($false))

# Log historico diario
$histPath = Join-Path $DataDir "historico_atualizacoes.csv"
if (-not (Test-Path $histPath)) {
    "data_hora,inicial_total,atualizada_total,empenhado_total,pago_total,ne_ini_pct,co_ini_pct,ne_atu_pct,co_atu_pct" | Out-File -FilePath $histPath -Encoding utf8
}
$logLine = "$nowIso,$($totais.inicial),$($totais.atualizada),$($totais.empenhado),$($totais.pago),$($adct.inicial.nordeste.pctSobreTotalGeral),$($adct.inicial.centroOeste.pctSobreTotalGeral),$($adct.atualizada.nordeste.pctSobreTotalGeral),$($adct.atualizada.centroOeste.pctSobreTotalGeral)"
Add-Content -Path $histPath -Value $logLine -Encoding utf8

Write-Host "Dados atualizados com sucesso em $nowBr"
Write-Host "LOA Inicial: R$ $($totais.inicial) | NE: $($adct.inicial.nordeste.pctSobreTotalGeral)% | CO: $($adct.inicial.centroOeste.pctSobreTotalGeral)%"
Write-Host "Atualizada : R$ $($totais.atualizada) | NE: $($adct.atualizada.nordeste.pctSobreTotalGeral)% | CO: $($adct.atualizada.centroOeste.pctSobreTotalGeral)%"
