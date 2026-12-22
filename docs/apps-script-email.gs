/**
 * Envio de e-mail do Mega-Sena Stats via Google Apps Script (grátis, sem domínio).
 *
 * Este é um web app que roda na SUA conta Google e envia e-mail pelo seu Gmail.
 * O backend faz um POST com { token, to, subject, html } e este script dispara o e-mail.
 *
 * ── Como publicar (uma vez) ───────────────────────────────────────────────────
 * 1. Acesse https://script.google.com e crie um novo projeto.
 * 2. Apague o conteúdo padrão e cole TODO este arquivo.
 * 3. (Opcional) Ajuste REMETENTE_NOME abaixo.
 * 4. Em "Configurações do projeto" > "Propriedades do script", crie:
 *      GAS_TOKEN         = um valor aleatório longo (a senha deste script)
 *      EMAILS_PERMITIDOS = quem pode receber, separado por vírgula (os mesmos
 *                          e-mails de ALLOWED_EMAILS no Vercel)
 *    Sem as duas, o script não envia nada. Nunca escreva o token neste arquivo:
 *    o repositório é público.
 * 5. Clique em "Implantar" > "Nova implantação".
 *    - Tipo: "App da Web".
 *    - Executar como: "Eu (seu@gmail.com)".
 *    - Quem pode acessar: "Qualquer pessoa".
 * 6. Autorize o acesso quando o Google pedir (é a sua conta enviando e-mail).
 * 7. Copie a "URL do app da Web" (termina em /exec).
 * 8. No Vercel, em Settings > Environment Variables, crie:
 *      GOOGLE_SCRIPT_URL = a URL copiada
 *      GAS_TOKEN         = o mesmo valor do passo 4
 *    (e faça um novo deploy).
 *
 * ── Como atualizar uma implantação que já existe ─────────────────────────────
 * Publique antes o backend com GAS_TOKEN no Vercel; só depois troque o código
 * aqui, em "Implantar" > "Gerenciar implantações" > "Editar" > "Nova versão"
 * (a URL não muda). Na ordem inversa o login fica sem e-mail no intervalo.
 *
 * Cota grátis: ~100 e-mails/dia no Gmail comum — muito acima do necessário.
 */

var REMETENTE_NOME = 'Mega-Sena Stats';

function doPost(e) {
  try {
    var data = JSON.parse(e.postData.contents);

    // A URL aceita "Qualquer pessoa" (o Vercel chama sem login Google), então
    // quem protege é o token. A lista é a segunda barreira, se o token vazar.
    var props = PropertiesService.getScriptProperties();
    var esperado = props.getProperty('GAS_TOKEN');
    if (!esperado || data.token !== esperado) {
      return _json({ ok: false, error: 'não autorizado' });
    }

    if (!data.to || !data.subject) {
      return _json({ ok: false, error: 'to e subject são obrigatórios' });
    }

    var permitidos = (props.getProperty('EMAILS_PERMITIDOS') || '')
      .toLowerCase().split(',').map(function (s) { return s.trim(); });
    if (permitidos.indexOf(String(data.to).trim().toLowerCase()) === -1) {
      return _json({ ok: false, error: 'destinatário não autorizado' });
    }

    MailApp.sendEmail({
      to: data.to,
      subject: data.subject,
      htmlBody: data.html || '',
      name: REMETENTE_NOME,
    });
    return _json({ ok: true });
  } catch (err) {
    return _json({ ok: false, error: String(err) });
  }
}

// Permite um teste rápido abrindo a URL no navegador (deve responder "ok").
function doGet() {
  return _json({ ok: true, service: 'megasena-email' });
}

function _json(obj) {
  return ContentService
    .createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}
