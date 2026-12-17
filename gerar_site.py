#!/usr/bin/env python3
"""Gera as páginas .qmd do site ALEAC a partir dos CSVs de coleta_aleac.py.
Uso: python3 gerar_site.py   (depois: quarto render na pasta site/)
"""
from __future__ import annotations

import csv
import html
import json
import shutil
import datetime as dt
from collections import Counter, defaultdict
from pathlib import Path

SITE = Path(__file__).resolve().parent
DADOS = SITE.parent


def ler(nome: str) -> list[dict]:
    with open(DADOS / nome, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def num(x: str) -> float:
    try:
        return float(str(x).replace(",", "."))
    except Exception:  # noqa: BLE001
        return 0.0


def fmt_data(iso: str) -> str:
    if not iso:
        return ""
    a, m, d = iso[:10].split("-")
    return f"{d}/{m}/{a}"


def barra(pct: float, cor: str = "#8b0000") -> str:
    pct = max(0.0, min(100.0, pct))
    return (f'<div class="bar"><span style="width:{pct:.1f}%;background:{cor}"></span>'
            f'<em>{pct:.1f}%</em></div>')


def br(x: float, dec: int = 0) -> str:
    """Número no formato pt-BR: 1.234,5"""
    return f"{x:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def tabela(cab: list[str], linhas: list[list[str]], classes: str = "") -> str:
    th = "".join(f"<th>{c}</th>" for c in cab)
    trs = "\n".join("<tr>" + "".join(f"<td>{c}</td>" for c in l) + "</tr>" for l in linhas)
    return f'<div class="tab-wrap {classes}"><table class="dados">\n<thead><tr>{th}</tr></thead>\n<tbody>\n{trs}\n</tbody></table></div>'


def main() -> None:
    part = ler("participacao_deputados.csv")
    votos = ler("votos_nominais.csv")
    sessoes = ler("sessoes.csv")
    matriz = ler("matriz_votos.csv")
    res = json.loads((DADOS / "resumo.json").read_text(encoding="utf-8"))
    reg_raw = json.loads((DADOS / "votacoes_raw.json").read_text(encoding="utf-8"))
    ultima_vot_registrada = max((r.get("data_hora") or "")[:10] for r in reg_raw)
    LEG = f"{res['legislatura_numero']}ª legislatura ({res['legislatura_inicio'][:4]}–{res['legislatura_fim'][:4]})"
    hoje = dt.date.today().strftime("%d/%m/%Y")
    n_reg = res["votacoes_registradas"]
    primeira_nominal = min(v["data"] for v in votos)

    # ordena deputados pelo índice
    part.sort(key=lambda p: -num(p["indice_participacao_pct"]))
    nomes = [p["deputado"] for p in part]
    primeiro_nome = {n: n.split()[0].title() for n in nomes}

    com_lista = [s for s in sessoes if s["tem_lista_presenca"] == "sim"]
    ini, fim = com_lista[0]["data"], com_lista[-1]["data"]
    ultima_sessao = sessoes[-1]["data"]
    n_nominais = len({v["votacao_id"] for v in votos})
    placar = Counter(v["voto"] for v in votos)
    tipos_mat = Counter(v["materia"].split(" nº")[0] for v in {(v["votacao_id"], v["materia"]): v for v in votos}.values())
    dur = [int(s["duracao_min"]) for s in sessoes if s["duracao_min"]]
    horas_total = sum(dur) / 60
    mediana_dur = sorted(dur)[len(dur) // 2] if dur else 0
    ord_lista = [int(s["presentes"]) for s in sessoes if s["tem_lista_presenca"] == "sim" and s["tipo"] == "Ordinária"]
    media_pres = sum(ord_lista) / len(ord_lista) if ord_lista else 0
    n_sem_lista_depois = sum(1 for s in sessoes if s["data"] > fim)
    ultima_nominal = max(v["data"] for v in votos)

    # ------------------------------------------------------------------ index
    top = part[:3]
    fundo = part[-3:]
    cards = f"""
<div class="cards">
  <div class="card"><b>25</b><span>deputados na legislatura</span></div>
  <div class="card"><b>{len(sessoes)}</b><span>sessões registradas</span></div>
  <div class="card"><b>{n_nominais}</b><span>votações nominais</span></div>
  <div class="card"><b>{len(votos)}</b><span>votos individuais</span></div>
  <div class="card"><b>{len(com_lista)}</b><span>sessões com lista de presença</span></div>
</div>
"""
    ranking_mini = tabela(
        ["Deputado", "Partido", "Índice de participação"],
        [[html.escape(p["deputado"]).title(),
          html.escape(p["partido"]), barra(num(p["indice_participacao_pct"]))] for p in part[:10]],
    )
    index = f"""---
title: "ALEAC: como vota cada deputado"
subtitle: "Votações nominais, presença e tempo de sessão na Assembleia Legislativa do Acre — {LEG}"
---

Registro público montado a partir do SAPL da ALEAC (sapl.al.ac.leg.br). Cobre de {fmt_data(ini)} a {fmt_data(fim)} (listas de presença) e de {fmt_data(primeira_nominal)} a {fmt_data(ultima_nominal)} (votos individuais) — todo o período com dados no SAPL.

{cards}

## O que o painel mostra

- **[Participação](participacao.qmd)** — presenças, faltas, tempo de sessão e índice de participação de cada deputado.
- **[Custo por deputado](custo.qmd)** — o bloco "deputados" do portal, por ano e por cadeira, e o custo por presença.
- **[Votações nominais](votacoes.qmd)** — quem votou o quê em cada uma das {n_nominais} votações com voto individual registrado.
- **[Sessões](sessoes.qmd)** — as {len(sessoes)} sessões, duração e número de presentes.
- **[Metodologia](metodologia.qmd)** — fonte, definições e os limites do dado.

## Ranking de participação (primeiros 10)

{ranking_mini}

<p class="nota">Índice = (presenças em sessões com lista + votos registrados em nominal) ÷ (sessões com lista + votações nominais no período). Últimos: {", ".join(html.escape(p["deputado"]).title() + " (" + p["indice_participacao_pct"] + "%)" for p in fundo)}.</p>

## Descarregar

- [Planilha completa (xlsx)](downloads/aleac_deputados.xlsx)
- [Votos nominais (csv)](downloads/votos_nominais.csv) · [Matriz deputado × votação (csv)](downloads/matriz_votos.csv) · [Participação (csv)](downloads/participacao_deputados.csv) · [Custo por deputado (csv)](downloads/custo_por_deputado.csv) · [Composição do custo (csv)](downloads/custo_rubricas_ano.csv) · [Sessões (csv)](downloads/sessoes.csv) · [Faltas (csv)](downloads/faltas_sessoes.csv)

<p class="nota">Atualização: o SAPL registra o voto individual apenas em votação nominal. Nas demais ({n_reg - n_nominais} das {n_reg} votações registradas, até {fmt_data(ultima_vot_registrada)}) só existe o resultado, sem voto por deputado. As listas de presença param em {fmt_data(fim)} ({n_sem_lista_depois} sessões posteriores ainda sem lista).</p>
"""
    (SITE / "index.qmd").write_text(index, encoding="utf-8")

    # ----------------------------------------------------------- participação
    linhas_part = []
    for i, p in enumerate(part, 1):
        linhas_part.append([
            str(i), html.escape(p["deputado"]).title(), html.escape(p["partido"]),
            p["presencas"], p["faltas"], barra(num(p["taxa_presenca_pct"])),
            f'{p["votos_sim"]} / {p["votos_nao"]} / {p["abstencoes"]} / {p["nao_votou"]}',
            barra(num(p["indice_participacao_pct"])),
            f'{p["horas_presente"]} de {p["horas_sessao_periodo"]}',
        ])
    total_faltas = sum(int(p["faltas"]) for p in part)
    faltas_fmt = f"{total_faltas:,}".replace(",", ".")
    janelas_esp = [p for p in part if p["janela_inicio"] != ini or p["janela_fim"] != fim]
    janela_nota = (" Janelas individuais: " + "; ".join(
        f'{html.escape(p["deputado"]).title()} de {fmt_data(p["janela_inicio"])} a {fmt_data(p["janela_fim"])}'
        for p in janelas_esp) + ".") if janelas_esp else ""
    part_qmd = f"""---
title: "Participação por deputado"
subtitle: "{LEG} · {fmt_data(ini)} a {fmt_data(fim)} · {len(com_lista)} sessões com lista de presença e {n_nominais} votações nominais"
---

{tabela(["#", "Deputado", "Partido", "Presenças", "Faltas", "Taxa de presença", "Sim / Não / Abst. / Não votou", "Índice de participação", "Horas presente (de horas de sessão)"], linhas_part, "full")}

<p class="nota">Presenças e faltas contam apenas sessões com lista de presença publicada no SAPL ({len(com_lista)} sessões; {faltas_fmt} faltas no total). Horas = soma das durações das sessões (hora de encerramento − hora de abertura, incluindo suspensões).{janela_nota} Definições completas em <a href="metodologia.qmd">Metodologia</a>.</p>
"""
    (SITE / "participacao.qmd").write_text(part_qmd, encoding="utf-8")

    # -------------------------------------------------------------- votações
    vids = sorted({v["votacao_id"] for v in votos}, key=lambda x: next(v["data"] for v in votos if v["votacao_id"] == x))
    meta = {}
    for v in votos:
        meta[v["votacao_id"]] = {"data": v["data"], "materia": v["materia"], "sessao": v["sessao"],
                                 "ementa": v["ementa"]}
    por_vot = defaultdict(dict)
    for v in votos:
        por_vot[v["votacao_id"]][v["deputado"]] = v["voto"]

    # placar por votação
    rows_placar = []
    for vid in vids:
        m = meta[vid]
        c = Counter(por_vot[vid].values())
        contra = sorted(n.title() for n, vt in por_vot[vid].items() if vt == "Não")
        nv = sorted(n.title() for n, vt in por_vot[vid].items() if vt == "Não Votou")
        rows_placar.append([
            fmt_data(m["data"]), html.escape(m["materia"]),
            f'<span title="{html.escape(m["ementa"][:300], quote=True)}">{html.escape(m["ementa"][:110])}{"…" if len(m["ementa"]) > 110 else ""}</span>',
            str(c.get("Sim", 0)), str(c.get("Não", 0)), str(c.get("Abstenção", 0)), str(c.get("Não Votou", 0)),
            ", ".join(contra) or "—",
            ", ".join(nv) or "—",
        ])

    classe = {"Sim": "s", "Não": "n", "Abstenção": "a", "Não Votou": "nv", "": "z"}
    sigla = {"Sim": "S", "Não": "N", "Abstenção": "A", "Não Votou": "–", "": ""}
    cab_mat = ["Data", "Matéria"] + [f'<span title="{html.escape(n).title()}">{html.escape(primeiro_nome[n])}</span>' for n in nomes]
    rows_mat = []
    for vid in vids:
        m = meta[vid]
        linha = [fmt_data(m["data"]), html.escape(m["materia"])]
        for n in nomes:
            v = por_vot[vid].get(n, "")
            linha.append(f'<span class="v v-{classe[v]}" title="{html.escape(n).title()}: {v or "sem registro"}">{sigla[v]}</span>')
        rows_mat.append(linha)

    vot_qmd = f"""---
title: "Votações nominais"
subtitle: "{n_nominais} votações com voto individual · {fmt_data(primeira_nominal)} a {fmt_data(ultima_nominal)}"
---

O SAPL registra voto por deputado apenas em **votação nominal** — {n_nominais} de {n_reg} votações registradas ({', '.join(f'{v} de {html.escape(k)}' for k, v in tipos_mat.most_common())}). Total: {placar['Sim']} Sim, {placar['Não']} Não, {placar['Não Votou']} "Não Votou", {placar['Abstenção']} abstenção.

## Matriz deputado × votação

<span class="v v-s">S</span> Sim · <span class="v v-n">N</span> Não · <span class="v v-a">A</span> Abstenção · <span class="v v-nv">–</span> Não Votou · célula vazia = sem registro naquela votação

{tabela(cab_mat, rows_mat, "matriz")}

## Placar de cada votação

{tabela(["Data", "Matéria", "Ementa", "Sim", "Não", "Abst.", "Não votou", "Quem votou Não", "Quem não votou"], rows_placar, "full")}
"""
    (SITE / "votacoes.qmd").write_text(vot_qmd, encoding="utf-8")

    # ---------------------------------------------------------------- sessões
    por_mes = defaultdict(list)
    for s in sessoes:
        por_mes[s["data"][:7]].append(s)
    linhas_mes = []
    for m in sorted(por_mes):
        ss = por_mes[m]
        cl = [int(s["presentes"]) for s in ss if s["tem_lista_presenca"] == "sim" and s["presentes"] != ""]
        dd = [int(s["duracao_min"]) for s in ss if s["duracao_min"] != ""]
        linhas_mes.append([
            f"{m[5:]}/{m[:4]}", str(len(ss)), str(len(cl)),
            f"{sum(cl) / len(cl):.1f}" if cl else "—",
            f"{sum(dd) / len(dd):.0f} min" if dd else "—",
        ])

    linhas_sess = []
    for s in sorted(sessoes, key=lambda x: x["data"], reverse=True):
        dur = f'{int(s["duracao_min"]) // 60}h{int(s["duracao_min"]) % 60:02d}' if s["duracao_min"] else "—"
        lst = "sim" if s["tem_lista_presenca"] == "sim" else "não publicada"
        linhas_sess.append([fmt_data(s["data"]), f'{s["numero"]}ª {s["tipo"]}', s["hora_inicio"] or "—",
                            s["hora_fim"] or "—", dur,
                            s["presentes"] if s["tem_lista_presenca"] == "sim" else "—", lst])

    sess_qmd = f"""---
title: "Sessões da legislatura"
subtitle: "{len(sessoes)} sessões · {len(com_lista)} com lista de presença · {len(dur)} com horário registrado"
---

Duração = hora de encerramento − hora de abertura (inclui suspensões). "Presentes" é o número de deputados com registro de presença na sessão. Total de horas registradas: {horas_total:.1f} h; mediana de {mediana_dur} min por sessão; média de {media_pres:.1f} presentes nas sessões ordinárias com lista (de 24 cadeiras).

## Por mês

{tabela(["Mês", "Sessões", "Com lista de presença", "Média de presentes", "Duração média"], linhas_mes, "")}

## Todas as sessões

{tabela(["Data", "Sessão", "Início", "Fim", "Duração", "Presentes", "Lista de presença"], linhas_sess, "full tall")}

<p class="nota">Sessões de {fmt_data(fim)} em diante ({n_sem_lista_depois}) ainda estão sem lista de presença publicada no SAPL — o número de presentes fica em branco até a publicação.</p>
"""
    (SITE / "sessoes.qmd").write_text(sess_qmd, encoding="utf-8")

    custos = ler("custo_por_deputado.csv")
    rubricas = ler("custo_rubricas_ano.csv")
    cres = json.loads((DADOS / "custo_resumo.json").read_text(encoding="utf-8"))

    # ------------------------------------------------------------------ custo
    tot_rub = defaultdict(float)
    for r in rubricas:
        tot_rub[r["rubrica"]] += float(r["pago"])
    tot_pago = sum(tot_rub.values())
    rows_rub = [[html.escape(k), f"R$ {br(v)}",
                 f"{br(100 * v / tot_pago, 1)}%", f"R$ {br(v / 24)}"]
                for k, v in sorted(tot_rub.items(), key=lambda kv: -kv[1])]
    rows_ano = []
    for ano in ("2023", "2024", "2025", "2026"):
        v = cres["por_ano"][ano]
        rows_ano.append([ano, f"R$ {br(v['empenhado'])}",
                         f"R$ {br(v['pago'])}",
                         f"R$ {br(v['pago_por_cadeira'])}",
                         v["ultimo_empenho"]])
    cp = [float(x["custo_por_presenca"]) for x in custos]
    cp_med = sorted(cp)[len(cp) // 2]
    custos_ord = sorted(custos, key=lambda x: -float(x["custo_por_presenca"]))
    rows_custo = [[html.escape(x["deputado"]).title(), html.escape(x["partido"]),
                   f"R$ {br(float(x['custo_legislatura']))}",
                   x["presencas"],
                   f"R$ {br(float(x['custo_por_presenca']))}",
                   x["horas_presente"],
                   f"R$ {br(float(x['custo_por_hora']))}",
                   x["indice_participacao_pct"] + "%"] for x in custos_ord]
    cards_custo = f"""
<div class="cards">
  <div class="card"><b>R$ {br(cres['legislatura_total_pago'] / 1e6, 1)} mi</b><span>custo direto pago na legislatura</span></div>
  <div class="card"><b>R$ {br(cres['legislatura_por_cadeira'] / 1e6, 2)} mi</b><span>por cadeira (2023–2026)</span></div>
  <div class="card"><b>R$ {br(cp_med / 1000, 1)} mil</b><span>custo por presença (mediana)</span></div>
  <div class="card"><b>R$ {br(cres['por_ano']['2025']['pago_por_cadeira'] / 1000)} mil</b><span>por cadeira em 2025</span></div>
</div>
"""
    custo_qmd = f"""---
title: "Custo por deputado"
subtitle: "{LEG} · bloco 'deputados' do portal da ALEAC · pago até 09/12/2026"
---

Custo direto registrado no orçamento para as 24 cadeiras: folha de subsídios, auxílio-saúde, auxílio-interiorização, ajuda de custo e encargos patronais (INSS e previdência). O portal publica esse bloco só no agregado das 24 cadeiras — **não existe valor individual por deputado**. Por isso o custo por cadeira é o mesmo para todos; o que muda de um para outro é o que cada um produziu por esse dinheiro (presenças, horas de sessão e votos).

{cards_custo}

## Por ano

{tabela(["Ano", "Empenhado", "Pago", "Pago por cadeira", "Último empenho"], rows_ano, "")}

<p class="nota">"Pago" é o valor efetivamente desembolsado dos empenhos daquele ano (inclusive restos a pagar). 2026 vai só até 09/12/2026 e ainda pode ter pagamento em dezembro. "Empenhado" inclui empenhos estimativos, por isso fica acima do pago.</p>

## Composição do bloco (2023–2026, pago)

{tabela(["Rubrica", "Pago no período", "% do bloco", "Por cadeira"], rows_rub, "")}

## Custo por deputado

Ordenado do maior para o menor custo por presença. "Custo do período" = pagamentos do bloco entre 01/02/2024 e 25/08/2026 (a janela em que há lista de presença) divididos entre as 24 cadeiras: R$ {br(cres['janela_presenca']['por_cadeira'])} por cadeira. José Luis e Marcus Cavalcante (cadeira do PDT) entram com o rateio pelos meses em que ocuparam a cadeira.

{tabela(["Deputado", "Partido", "Custo da legislatura", "Presenças", "Custo por presença", "Horas presente", "Custo por hora", "Índice de participação"], rows_custo, "full")}

<p class="nota">Exemplo: Maria Antônia (161 presenças) custa R$ 20,7 mil por presença; Antonia Sales (73 presenças), R$ 45,6 mil. O custo por presença usa só a janela com lista publicada (01/02/2024 a 25/08/2026): pagamentos de set–dez/2026 e sessões sem lista ficam fora dos dois lados da conta.</p>

## O que fica fora deste número

- **Pessoal de gabinete.** A folha de comissionados da ALEAC foi de R$ 150,3 mi em 2026 e 1.958 servidores estão lotados no setor GABINETE — o portal não diz de qual deputado é cada um. Não entra no custo por cadeira.
- **Verba indenizatória.** A base do portal tem 16.343 linhas, mas as datas estão corrompidas e quase tudo é de 2020–2022; não há registro de execução confiável para 2023–2026.
- **Emendas estaduais.** São indicação de gasto, não custo do mandato.
- Por isso o custo real de um mandato é maior do que o valor mostrado aqui — este é o piso verificável no portal.
""".replace("R$ 150,3", "R$ 150,3")
    (SITE / "custo.qmd").write_text(custo_qmd, encoding="utf-8")

    # ------------------------------------------------------------ metodologia
    metod = f"""---
title: "Metodologia e limites"
---

## Fonte

Todos os dados vêm do **SAPL da Assembleia Legislativa do Acre** (`sapl.al.ac.leg.br/api`, consulta pública) e do relatório de votações nominais do próprio sistema. Coleta em {hoje}.

| Endpoint | Uso |
|---|---|
| `sessao/registrovotacao` | lista de votações e resultado ({n_reg} registros no período) |
| `sessao/votoparlamentar` | voto individual por deputado ({len(votos)} registros) |
| `sessao/sessaoplenaria` | sessões, horário e tipo |
| `sessao/sessaoplenariapresenca` | lista de presença por sessão |
| `parlamentares/legislatura/{res['legislatura_api_id']}/parlamentares` | os {len(part)} parlamentares da legislatura |
| `materia/materialegislativa/{{id}}` | ementa e número da matéria votada |

## Definições

- **Votação nominal**: única em que o sistema registra o voto de cada deputado. Ocorreu em {n_nominais} votações ({', '.join(f'{v} {k}' for k, v in tipos_mat.most_common())}). As outras {n_reg - n_nominais} votações registradas no período foram simbólicas e não têm voto individual em nenhuma fonte pública.
- **Presença**: deputado com registro na lista de presença da sessão. Faltas = sessões com lista publicada menos presenças. Só entram sessões em que a lista foi publicada ({len(com_lista)} de {len(sessoes)}).
- **Taxa de presença** = presenças ÷ sessões com lista no período do deputado.
- **Comparecimento em nominal** = votos registrados (Sim, Não ou Abstenção) ÷ votações nominais no período. "Não Votou" é registro explícito de presença sem voto.
- **Índice de participação** = (presenças + votos registrados em nominal) ÷ (sessões com lista + votações nominais no período).
- **Horas**: duração da sessão = hora de encerramento − hora de abertura, incluindo suspensões. "Horas presente" = soma das durações das sessões em que o deputado consta na lista.
- **Período**: {fmt_data(ini)} a {fmt_data(fim)} para sessões/presença; {fmt_data(primeira_nominal)} a {fmt_data(ultima_nominal)} para votos nominais. O SAPL não tem sessões de 2023 (1ª sessão legislativa) — os dados começam em {fmt_data(ini)}.
- **Legislatura**: {LEG} — a legislatura em curso no SAPL.
{('- **Janelas individuais**: ' + '; '.join(f'{html.escape(p["deputado"]).title()} de {fmt_data(p["janela_inicio"])} a {fmt_data(p["janela_fim"])}' for p in janelas_esp) + '.') if janelas_esp else ''}

## Limites

1. Só existe voto individual em votação nominal. Como a maioria é simbólica, não há como saber, por deputado, o voto nas demais.
2. As listas de presença param em {fmt_data(fim)}; as {n_sem_lista_depois} sessões seguintes não têm lista publicada. As votações registradas param em {fmt_data(ultima_vot_registrada)}.
3. A presença é a assinatura registrada; faltas não distinguem ausência de afastamento ou licença.
4. O partido exibido é o vínculo atual na legislatura — houve trocas de partido no mandato.
5. A duração da sessão inclui intervalos e suspensões.
"""

    (SITE / "metodologia.qmd").write_text(metod, encoding="utf-8")

    # --------------------------------------------------------------- downloads
    (SITE / "downloads").mkdir(exist_ok=True)
    for f in ["aleac_deputados.xlsx", "votos_nominais.csv", "matriz_votos.csv",
              "participacao_deputados.csv", "sessoes.csv", "faltas_sessoes.csv",
              "custo_por_deputado.csv", "custo_rubricas_ano.csv"]:
        shutil.copy(DADOS / f, SITE / "downloads" / f)

    print("qmd gerados:", sorted(p.name for p in SITE.glob("*.qmd")))


if __name__ == "__main__":
    main()
