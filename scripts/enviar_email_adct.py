#!/usr/bin/env python3
"""Gera o relatório HTML UTF-8 (Art. 42 do ADCT) e envia por e-mail via SMTP do Gmail.

Usa exclusivamente a biblioteca padrão do Python 3 (sem dependências externas)
e preserva precisão monetária com `decimal.Decimal`.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import smtplib
import ssl
import sys
from decimal import Decimal, ROUND_HALF_UP
from email.message import EmailMessage
from pathlib import Path

STAGES: list[tuple[str, str]] = [
    ("inicial", "LOA Inicial"),
    ("atualizada", "Dotação Atualizada"),
    ("empenhado", "Empenhado"),
    ("pago", "Pago"),
]

PANEL_URL = "https://welles-abreu.github.io/painel-irrigacao-midr-2026/"


def to_decimal(value: object) -> Decimal:
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def fmt_brl(value: object, signed: bool = False) -> str:
    d = to_decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    neg = d < 0
    abs_d = abs(d)
    formatted = f"{abs_d:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    if neg:
        return f"-R$ {formatted}"
    if signed and d > 0:
        return f"+R$ {formatted}"
    return f"R$ {formatted}"


def fmt_pct(value: object) -> str:
    d = to_decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return f"{d:.2f}".replace(".", ",") + "%"


def status_badge(ok: bool) -> str:
    if ok:
        return (
            '<span style="display:inline-block; padding:3px 8px; border-radius:4px; '
            'background-color:#dcfce7; color:#166534; font-weight:bold; font-size:11px;">'
            "Atende</span>"
        )
    return (
        '<span style="display:inline-block; padding:3px 8px; border-radius:4px; '
        'background-color:#fee2e2; color:#991b1b; font-weight:bold; font-size:11px;">'
        "Não atende</span>"
    )


def format_stage_list(items: list[str]) -> str:
    if not items:
        return "nenhuma etapa"
    if len(items) == 1:
        return items[0]
    return ", ".join(items[:-1]) + " e " + items[-1]


def build_synthesis_items(adct: dict) -> tuple[list[str], list[str]]:
    """Retorna (itens_html, itens_texto) para a Síntese Objetiva."""
    ne_tg_ok: list[str] = []
    ne_tg_no: list[str] = []
    co_tg_ok: list[str] = []
    co_tg_no: list[str] = []
    both_tg: list[str] = []
    both_reg: list[str] = []

    ne_details: list[str] = []
    co_details: list[str] = []

    for key, label in STAGES:
        st = adct[key]
        ne = st["nordeste"]
        co = st["centroOeste"]

        ne_ok_tg = bool(ne["atendeTotalGeral"])
        ne_ok_reg = bool(ne["atendeRegionalizado"])
        co_ok_tg = bool(co["atendeTotalGeral"])
        co_ok_reg = bool(co["atendeRegionalizado"])

        (ne_tg_ok if ne_ok_tg else ne_tg_no).append(label)
        (co_tg_ok if co_ok_tg else co_tg_no).append(label)
        if ne_ok_tg and co_ok_tg:
            both_tg.append(label)
        if ne_ok_reg and co_ok_reg:
            both_reg.append(label)

        ne_diff = to_decimal(ne["diferencaValorTotalGeral"])
        ne_diff_lbl = "superávit" if ne_diff >= 0 else "déficit"
        ne_details.append(
            f"{label}: {fmt_pct(ne['pctSobreTotalGeral'])} TG / "
            f"{fmt_pct(ne['pctSobreRegionalizado'])} Reg "
            f"({ne_diff_lbl} de {fmt_brl(abs(ne_diff))})"
        )

        co_diff = to_decimal(co["diferencaValorTotalGeral"])
        co_diff_lbl = "superávit" if co_diff >= 0 else "déficit"
        co_details.append(
            f"{label}: {fmt_pct(co['pctSobreTotalGeral'])} TG / "
            f"{fmt_pct(co['pctSobreRegionalizado'])} Reg "
            f"({co_diff_lbl} de {fmt_brl(abs(co_diff))})"
        )

    ne_summary_txt = (
        f"Nordeste (mínimo de 50%): atende no Total Geral em {format_stage_list(ne_tg_ok)} "
        f"e não atende em {format_stage_list(ne_tg_no)}. "
        + "; ".join(ne_details)
        + "."
    )
    co_summary_txt = (
        f"Centro-Oeste (mínimo de 20%): atende no Total Geral em {format_stage_list(co_tg_ok)} "
        f"e não atende em {format_stage_list(co_tg_no)}. "
        + "; ".join(co_details)
        + "."
    )
    joint_summary_txt = (
        f"Panorama conjunto: sobre o Total Geral, atendimento simultâneo dos dois pisos em "
        f"{format_stage_list(both_tg)}; sobre o Regionalizado, em {format_stage_list(both_reg)}."
    )

    ne_summary_html = (
        f"<strong>Nordeste (mínimo de 50%):</strong> atende no Total Geral em "
        f"<strong>{html.escape(format_stage_list(ne_tg_ok))}</strong> e não atende em "
        f"<strong>{html.escape(format_stage_list(ne_tg_no))}</strong>. "
        + html.escape("; ".join(ne_details))
        + "."
    )
    co_summary_html = (
        f"<strong>Centro-Oeste (mínimo de 20%):</strong> atende no Total Geral em "
        f"<strong>{html.escape(format_stage_list(co_tg_ok))}</strong> e não atende em "
        f"<strong>{html.escape(format_stage_list(co_tg_no))}</strong>. "
        + html.escape("; ".join(co_details))
        + "."
    )
    joint_summary_html = (
        f"<strong>Panorama conjunto:</strong> sobre o Total Geral, atendimento simultâneo dos dois "
        f"pisos em <strong>{html.escape(format_stage_list(both_tg))}</strong>; sobre o "
        f"Regionalizado, em <strong>{html.escape(format_stage_list(both_reg))}</strong>."
    )

    return (
        [ne_summary_html, co_summary_html, joint_summary_html],
        [ne_summary_txt, co_summary_txt, joint_summary_txt],
    )


def render_html(data: dict) -> tuple[str, str, str, str]:
    """Retorna (subject, html_body, text_body, summary_md)."""
    meta = data["metadata"]
    adct = data["adctArt42"]

    atualizado_br = str(meta.get("atualizadoEmBr", "")).strip()
    date_br = atualizado_br.split(" ")[0] if atualizado_br else ""
    total_registros = str(meta.get("totalRegistros", ""))

    subject = (
        f"LOA 2026 - Subfuncao 607 (Irrigacao): Atendimento ao Art. 42 do ADCT ({date_br})"
    )

    rows_html: list[str] = []
    text_lines: list[str] = [
        "Mensagem automática enviada por IA, favor não responder!",
        "",
        "MIDR (Órgão 53000) • Subfunção 607 (Irrigação) • LOA 2026",
        "=> Atendimento aos Mínimos Constitucionais — Art. 42 do ADCT",
        f"Atualizado em: {atualizado_br} (America/Sao_Paulo) | Registros: {total_registros}",
        "",
    ]
    md_rows: list[str] = []

    for idx, (key, label) in enumerate(STAGES):
        st = adct[key]
        tg_str = fmt_brl(st["totalGeral"])
        tr_str = fmt_brl(st["totalRegionalizado"])
        group_bg = "#f8fafc" if idx % 2 == 0 else "#f1f5f9"

        for r_idx, (reg_key, reg_label, row_bg) in enumerate(
            [
                ("nordeste", "Nordeste (50%)", "#ffffff"),
                ("centroOeste", "Centro-Oeste (20%)", "#f9fafb"),
            ]
        ):
            reg = st[reg_key]
            val_str = fmt_brl(reg["valor"])
            pct_tg_str = fmt_pct(reg["pctSobreTotalGeral"])
            pct_reg_str = fmt_pct(reg["pctSobreRegionalizado"])
            diff_val = to_decimal(reg["diferencaValorTotalGeral"])
            diff_str = fmt_brl(diff_val, signed=True)
            diff_color = "#15803d" if diff_val >= 0 else "#b91c1c"
            ok_tg = bool(reg["atendeTotalGeral"])
            ok_reg = bool(reg["atendeRegionalizado"])

            if r_idx == 0:
                stage_cells = (
                    f'<td rowspan="2" style="padding:9px 8px; border:1px solid #cbd5e1; '
                    f'font-weight:bold; vertical-align:middle; background-color:{group_bg};">'
                    f"{html.escape(label)}</td>"
                )
                totals_cells = (
                    f'<td rowspan="2" style="padding:9px 8px; border:1px solid #cbd5e1; '
                    f'text-align:right; vertical-align:middle; background-color:{group_bg};">'
                    f"{html.escape(tg_str)}</td>"
                    f'<td rowspan="2" style="padding:9px 8px; border:1px solid #cbd5e1; '
                    f'text-align:right; vertical-align:middle; background-color:{group_bg};">'
                    f"{html.escape(tr_str)}</td>"
                )
            else:
                stage_cells = ""
                totals_cells = ""

            rows_html.append(
                f'<tr style="background-color:{row_bg};">'
                f"{stage_cells}"
                f'<td style="padding:9px 8px; border:1px solid #cbd5e1;">{html.escape(reg_label)}</td>'
                f"{totals_cells}"
                f'<td style="padding:9px 8px; border:1px solid #cbd5e1; text-align:right;">{html.escape(val_str)}</td>'
                f'<td style="padding:9px 8px; border:1px solid #cbd5e1; text-align:right;">{html.escape(pct_tg_str)}</td>'
                f'<td style="padding:9px 8px; border:1px solid #cbd5e1; text-align:right;">{html.escape(pct_reg_str)}</td>'
                f'<td style="padding:9px 8px; border:1px solid #cbd5e1; text-align:right; '
                f'color:{diff_color}; font-weight:bold;">{html.escape(diff_str)}</td>'
                f'<td style="padding:9px 8px; border:1px solid #cbd5e1; text-align:center;">{status_badge(ok_tg)}</td>'
                f'<td style="padding:9px 8px; border:1px solid #cbd5e1; text-align:center;">{status_badge(ok_reg)}</td>'
                f"</tr>"
            )

            st_tg_txt = "Atende" if ok_tg else "Não atende"
            st_reg_txt = "Atende" if ok_reg else "Não atende"
            text_lines.append(
                f"- {label} | {reg_label}: {val_str} | Total Geral {tg_str} ({pct_tg_str}, {st_tg_txt}) "
                f"| Regionalizado {tr_str} ({pct_reg_str}, {st_reg_txt}) | Superávit/Déficit: {diff_str}"
            )
            md_rows.append(
                f"| {label} | {reg_label} | {tg_str} | {tr_str} | {val_str} | {pct_tg_str} ({st_tg_txt}) "
                f"| {pct_reg_str} ({st_reg_txt}) | {diff_str} |"
            )

    synth_html, synth_txt = build_synthesis_items(adct)
    synth_li = "\n".join(
        f'          <li style="margin-bottom:6px;">{item}</li>' for item in synth_html
    )

    text_lines.extend(
        [
            "",
            "Síntese Objetiva:",
            *[f"- {line}" for line in synth_txt],
            "",
            "Nota Metodológica — Agricultura Familiar (Parágrafo Único do Art. 42 do ADCT):",
            "Este relatório audita a distribuição regional dos recursos da Subfunção 607 (Irrigação) "
            "do MIDR (Órgão 53000) em 2026 frente aos pisos de 50% para o Nordeste (preferencialmente "
            "no Semiárido) e 20% para o Centro-Oeste (Art. 42 do ADCT / EC nº 89/2015, vigente até "
            "05/10/2028). A exigência do parágrafo único do Art. 42 do ADCT (mínimo de 50% desses "
            "recursos em agricultura familiar) depende de classificação programática/PO específica "
            "não detalhada isoladamente pela Subfunção 607 no SIOP.",
            "",
            f"Painel interativo: {PANEL_URL}",
        ]
    )

    html_body = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8">
  <title>{html.escape(subject)}</title>
</head>
<body style="margin:0; padding:20px; background-color:#f4f6f9; font-family:Arial, Helvetica, sans-serif; color:#1f2937; line-height:1.5;">
  <div style="max-width:980px; margin:0 auto; background-color:#ffffff; border:1px solid #d1d5db; border-radius:8px; overflow:hidden;">
    <div style="background-color:#fef3c7; border-bottom:1px solid #f59e0b; color:#92400e; padding:10px 24px; font-size:13px; text-align:center;">
      <strong>Mensagem automática enviada por IA, favor não responder!</strong>
    </div>
    <div style="background-color:#0b3c5d; color:#ffffff; padding:20px 24px;">
      <p style="margin:0 0 6px 0; font-size:12px; letter-spacing:0.6px; text-transform:uppercase; color:#cbd5e1;">
        MIDR (Órgão 53000) • Subfunção 607 (Irrigação) • LOA 2026
      </p>
      <h1 style="margin:0; font-size:20px; font-weight:bold; color:#ffffff;">
        =&gt; Atendimento aos Mínimos Constitucionais — Art. 42 do ADCT
      </h1>
      <p style="margin:8px 0 0 0; font-size:13px; color:#e2e8f0;">
        Atualizado em: <strong>{html.escape(atualizado_br)}</strong> (America/Sao_Paulo) • Fonte: SIOP / Dados Abertos do Orçamento Federal (SPARQL) • Total de registros: {html.escape(total_registros)}
      </p>
    </div>

    <div style="padding:20px 24px;">
      <p style="margin:0 0 16px 0; font-size:13px; color:#374151;">
        <strong>Base normativa:</strong> Art. 42 do ADCT (CF/1988, redação EC nº 89/2015 — vigente até 05/10/2028): aplicação mínima de <strong>50%</strong> na Região <strong>Nordeste</strong> (preferencialmente no Semiárido) e <strong>20%</strong> na Região <strong>Centro-Oeste</strong>. A apuração apresenta os dois denominadores: <em>Total Geral</em> (inclui dotações <code>0001 - Nacional</code>) e <em>Total Regionalizado</em> (exclui <code>0001 - Nacional</code>).
      </p>

      <table cellpadding="0" cellspacing="0" border="0" style="width:100%; border-collapse:collapse; font-size:12px; margin-bottom:20px; border:1px solid #cbd5e1;">
        <thead>
          <tr style="background-color:#1e3a5f; color:#ffffff;">
            <th style="padding:10px 8px; text-align:left; border:1px solid #cbd5e1;">Etapa Orçamentária</th>
            <th style="padding:10px 8px; text-align:left; border:1px solid #cbd5e1;">Região (Mínimo)</th>
            <th style="padding:10px 8px; text-align:right; border:1px solid #cbd5e1;">Total Geral (R$)</th>
            <th style="padding:10px 8px; text-align:right; border:1px solid #cbd5e1;">Total Regionalizado (R$)</th>
            <th style="padding:10px 8px; text-align:right; border:1px solid #cbd5e1;">Valor Região (R$)</th>
            <th style="padding:10px 8px; text-align:right; border:1px solid #cbd5e1;">% Total Geral</th>
            <th style="padding:10px 8px; text-align:right; border:1px solid #cbd5e1;">% Regionalizado</th>
            <th style="padding:10px 8px; text-align:right; border:1px solid #cbd5e1;">Superávit / Déficit (Total Geral)</th>
            <th style="padding:10px 8px; text-align:center; border:1px solid #cbd5e1;">Status Total Geral</th>
            <th style="padding:10px 8px; text-align:center; border:1px solid #cbd5e1;">Status Regionalizado</th>
          </tr>
        </thead>
        <tbody>
          {"".join(rows_html)}
        </tbody>
      </table>

      <div style="background-color:#f8fafc; border:1px solid #cbd5e1; border-left:4px solid #0b3c5d; border-radius:4px; padding:14px 16px; margin-bottom:16px;">
        <h2 style="margin:0 0 8px 0; font-size:15px; color:#0b3c5d;">Síntese Objetiva</h2>
        <ul style="margin:0; padding-left:20px; font-size:13px; color:#1f2937;">
{synth_li}
        </ul>
      </div>

      <div style="background-color:#fffbeb; border:1px solid #fde68a; border-left:4px solid #d97706; border-radius:4px; padding:12px 16px;">
        <h3 style="margin:0 0 6px 0; font-size:13px; color:#92400e;">Nota Metodológica — Agricultura Familiar (Parágrafo Único do Art. 42 do ADCT)</h3>
        <p style="margin:0; font-size:12px; color:#78350f;">
          Este relatório audita a <strong>distribuição regional</strong> dos recursos da <strong>Subfunção 607 (Irrigação)</strong> do MIDR (Órgão 53000) em 2026 frente aos pisos de <strong>50% para o Nordeste</strong> (preferencialmente no Semiárido) e <strong>20% para o Centro-Oeste</strong>, nos termos do Art. 42 do ADCT (EC nº 89/2015, vigente até 05/10/2028). A exigência adicional do <strong>parágrafo único do Art. 42 do ADCT</strong> (aplicação de no mínimo 50% desses recursos em projetos voltados à <strong>agricultura familiar</strong>) depende de classificação programática/Plano Orçamentário (PO) específica, não detalhada isoladamente pela Subfunção 607 no endpoint SPARQL do SIOP.
        </p>
      </div>
    </div>

    <div style="background-color:#f1f5f9; border-top:1px solid #cbd5e1; padding:12px 24px; font-size:11px; color:#475569; text-align:center;">
      Painel de Irrigação 2026 — MIDR (Órgão 53000) • Subfunção 607 • Atualizado em {html.escape(atualizado_br)} •
      <a href="{PANEL_URL}" style="color:#0b3c5d; text-decoration:underline;">Acessar painel interativo</a>
    </div>
  </div>
</body>
</html>
"""

    summary_md = "\n".join(
        [
            "### => Atendimento aos Mínimos Constitucionais — Art. 42 do ADCT",
            f"- **Atualizado em:** `{atualizado_br}` (America/Sao_Paulo) • **Registros:** `{total_registros}`",
            "",
            "| Etapa | Região | Total Geral | Total Regionalizado | Valor Região | % Total Geral | % Regionalizado | Superávit / Déficit (TG) |",
            "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
            *md_rows,
            "",
        ]
    )

    return subject, html_body, "\n".join(text_lines), summary_md


def write_step_summary(markdown: str) -> None:
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY", "").strip()
    if not summary_path:
        return
    with open(summary_path, "a", encoding="utf-8") as fh:
        fh.write(markdown + "\n")


def parse_recipients(raw: str) -> list[str]:
    return [part.strip() for part in re.split(r"[,;\n]+", raw) if part.strip()]


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Gera relatório HTML (Art. 42 ADCT) e envia via SMTP do Gmail."
    )
    parser.add_argument(
        "--data-file",
        default="data/irrigacao_2026.json",
        help="Caminho do arquivo irrigacao_2026.json",
    )
    parser.add_argument(
        "--html-out",
        default="",
        help="Caminho opcional para salvar o HTML UTF-8 gerado",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Gera o HTML e valida os dados sem enviar e-mail",
    )
    args = parser.parse_args()

    data_path = Path(args.data_file)
    raw_json = data_path.read_text(encoding="utf-8")
    data = json.loads(raw_json, parse_float=Decimal, parse_int=Decimal)

    subject, html_body, text_body, summary_md = render_html(data)

    if args.html_out:
        out_path = Path(args.html_out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(html_body, encoding="utf-8")
        print(f"HTML UTF-8 salvo em: {out_path}")

    print(f"Assunto: {subject}")

    if args.dry_run:
        write_step_summary(summary_md + "- **E-mail:** modo `--dry-run` (envio ignorado).\n")
        print("Modo dry-run concluído (nenhum e-mail enviado).")
        return 0

    username = os.environ.get("GMAIL_USERNAME", "").strip()
    app_password = re.sub(r"\s+", "", os.environ.get("GMAIL_APP_PASSWORD", ""))
    email_to_raw = os.environ.get("EMAIL_TO", "").strip()
    recipients = parse_recipients(email_to_raw)

    missing: list[str] = []
    if not username:
        missing.append("GMAIL_USERNAME")
    if not app_password:
        missing.append("GMAIL_APP_PASSWORD")
    if not recipients:
        missing.append("EMAIL_TO")

    if missing:
        missing_str = ", ".join(missing)
        msg = (
            f"Envio de e-mail ignorado: Secret(s) ausente(s) no repositório GitHub: {missing_str}. "
            "Configure em Settings → Secrets and variables → Actions."
        )
        print(f"::warning::{msg}")
        write_step_summary(summary_md + f"- **E-mail:** não enviado — {msg}\n")
        return 0

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = f"Painel Irrigacao MIDR 2026 <{username}>"
    message["To"] = ", ".join(recipients)
    message.set_content(text_body, subtype="plain", charset="utf-8")
    message.add_alternative(html_body, subtype="html", charset="utf-8")

    context = ssl.create_default_context()
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context, timeout=30) as smtp:
        smtp.login(username, app_password)
        smtp.send_message(message, from_addr=username, to_addrs=recipients)

    print(f"E-mail enviado com sucesso para {len(recipients)} destinatário(s).")
    write_step_summary(
        summary_md
        + f"- **E-mail:** enviado com sucesso para **{len(recipients)}** destinatário(s).\n"
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except smtplib.SMTPAuthenticationError as exc:
        print(
            "::error::Falha de autenticação no SMTP do Gmail. Verifique GMAIL_USERNAME e "
            "se GMAIL_APP_PASSWORD é uma Senha de app válida de 16 caracteres.",
            file=sys.stderr,
        )
        raise SystemExit(1) from exc
