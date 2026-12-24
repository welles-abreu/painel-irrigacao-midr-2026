/**
 * Disparador pontual (09:00 America/Sao_Paulo) no Google Apps Script
 * para acionar o workflow GitHub Actions do Painel de Irrigação 2026.
 *
 * Configuração (1 vez):
 * 1. Crie um Personal Access Token (Fine-grained) no GitHub com permissão
 *    `Actions: Read and write` somente no repositório `painel-irrigacao-midr-2026`.
 * 2. Em https://script.google.com, crie um novo projeto e cole este código.
 * 3. Em Configurações do projeto (ícone de engrenagem) -> Propriedades do script:
 *    adicione a propriedade `GITHUB_TOKEN` com o valor do token.
 * 4. Execute a função `instalarGatilhoDiario09h()` uma única vez e autorize.
 *
 * Não coloque o token diretamente neste arquivo.
 */

const REPO_OWNER = 'welles-abreu';
const REPO_NAME = 'painel-irrigacao-midr-2026';
const WORKFLOW_FILE = 'atualizar-siop.yml';
const DATA_ENCERRAMENTO = '2027-01-02'; // Desativa de 02/01/2027 em diante

function dispararPainelIrrigacao() {
  const hoje = Utilities.formatDate(new Date(), 'America/Sao_Paulo', 'yyyy-MM-dd');
  if (hoje >= DATA_ENCERRAMENTO) {
    Logger.log('Vigência encerrada em 01/01/2027 (hoje: ' + hoje + '). Removendo gatilhos.');
    removerGatilhos();
    return;
  }

  const token = PropertiesService.getScriptProperties().getProperty('GITHUB_TOKEN');
  if (!token) {
    throw new Error('Propriedade do script GITHUB_TOKEN não configurada.');
  }

  const url =
    'https://api.github.com/repos/' +
    REPO_OWNER +
    '/' +
    REPO_NAME +
    '/actions/workflows/' +
    WORKFLOW_FILE +
    '/dispatches';

  const response = UrlFetchApp.fetch(url, {
    method: 'post',
    contentType: 'application/json',
    headers: {
      Authorization: 'Bearer ' + token,
      Accept: 'application/vnd.github+json',
      'X-GitHub-Api-Version': '2022-11-28',
    },
    payload: JSON.stringify({
      ref: 'main',
      inputs: { enviar_email: true },
    }),
    muteHttpExceptions: true,
  });

  const code = response.getResponseCode();
  if (code !== 204) {
    throw new Error(
      'Falha ao disparar workflow GitHub (HTTP ' + code + '): ' + response.getContentText()
    );
  }
  Logger.log('Workflow disparado com sucesso em ' + hoje + ' (HTTP 204).');
}

function instalarGatilhoDiario09h() {
  removerGatilhos();
  ScriptApp.newTrigger('dispararPainelIrrigacao')
    .timeBased()
    .everyDays(1)
    .atHour(9)
    .nearMinute(0)
    .inTimezone('America/Sao_Paulo')
    .create();
  Logger.log('Gatilho diário criado para ~09:00 (America/Sao_Paulo).');
}

function removerGatilhos() {
  const triggers = ScriptApp.getProjectTriggers();
  triggers.forEach(function (trigger) {
    if (trigger.getHandlerFunction() === 'dispararPainelIrrigacao') {
      ScriptApp.deleteTrigger(trigger);
    }
  });
}
