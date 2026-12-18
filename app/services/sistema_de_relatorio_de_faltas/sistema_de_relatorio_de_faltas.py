# =================================================================================================================================================================
# Imports
# =================================================================================================================================

# Imports padrão
import logging
import os
import unicodedata
from collections import defaultdict
from datetime import date
from io import BytesIO

# Imports de terceiros
import pandas as pd
from app.config.requests import requests_session

# Imports locais
from app.services.sistema_de_relatorio_de_faltas.verificar_vinculos_duplicados import (
    verificar_vinculos_duplicados,
)


# ==================================================================================================================================================================
# Cliente API
# ==================================================================================================================================================================

def api_request(method: str, endpoint: str, json: dict = None) -> dict:
    url = f"{os.getenv('API_BASE_URL')}/api/sistema_de_relatorio_de_faltas/{endpoint.lstrip('/')}"
    headers = {"Content-Type": "application/json"}
    try:
        response = requests_session.request(method, url, json=json, headers=headers)
        if not response.ok:
            try:
                erro_json = response.json()
                mensagem = erro_json.get("mensagem") or erro_json.get("message") or f"HTTP {response.status_code}"
            except ValueError:
                mensagem = f"HTTP {response.status_code}"
            logging.error(f"Erro na requisição API [{method} {endpoint}]: {mensagem}")
            return {"status": "erro", "mensagem": mensagem}

        return response.json()
    except Exception as e:
        logging.error(f"Erro de comunicação API [{method} {endpoint}]: {str(e)}")
        return {"status": "erro", "mensagem": f"Erro de comunicação com o servidor API: {str(e)}"}


def obter_dados_dashboard_faltas_service(coordenacoes_ids: list[int] | None = None, unidades_ids: list[int] | None = None):
    """
    Busca os dados de faltas do maior mês de referência disponível via API,
    respeitando as restrições de coordenação ou unidades do nível do usuário.
    """
    json_payload = {"coordenacoes_ids": coordenacoes_ids, "unidades_ids": unidades_ids}

    return api_request("post", "obter_dados_dashboard_faltas", json_payload)

def obter_unidades_hierarquia_service(unidades_base_ids: list[int], profundidade_maxima: int = 1) -> list[int]:
    """
    Consulta na API todas as unidades subordinadas (por mdl/unidade_superior)
    às unidades base do usuário.
    """
    if not unidades_base_ids:
        return []

    resp = api_request(
        "post",
        "obter_unidades_hierarquia",
        {
            "unidades_base_ids": unidades_base_ids,
            "profundidade_maxima": profundidade_maxima,
        },
    )
    if resp.get("status") == "sucesso":
        return resp.get("unidades_ids") or []
    return list(unidades_base_ids)
    
# ==================================================================================================================================================================
# Atualização da Tabela (Pré-processamento no Portal + Envio para API)
# ==================================================================================================================================================================

def atualizar_tabela_service(caminho_arquivo: str) -> dict:
    """
    Lê a planilha .xls no Portal, consulta os vínculos na API em lotes,
    desempata múltiplos vínculos via Selenium e envia os registros consolidados
    para gravação na API.
    """
    try:
        # 1. Busca mês de referência
        df_topo = pd.read_excel(caminho_arquivo, engine="xlrd", nrows=0)
        mes_referencia = str(df_topo.columns[1]).strip()
        mes_referencia_date = _calcular_mes_referencia_date(mes_referencia)

        if not mes_referencia_date:
            return {"status": "erro", "mensagem": f"Mês de referência inválido na planilha: {mes_referencia}"}

        # 2. Lê e limpa os dados da planilha
        df = pd.read_excel(
            caminho_arquivo, engine="xlrd", skiprows=1, dtype={"CPF": str}
        )
        df = df.dropna(subset=["CPF"]).copy()

        df["CPF"] = df["CPF"].str.strip()
        df["Unidade"] = df["Unidade"].apply(_normalizar_espacos)

        cpfs_unicos = df["CPF"].unique().tolist()
        total_cpfs = len(cpfs_unicos)

        mapa_servidores_banco = defaultdict(list)
        mapa_vinculos_ativos_por_cpf = defaultdict(list)
        diagnostico_cpf_banco = defaultdict(list)

        # 3. Consulta todos os vínculos na API em uma única requisição
        resp_consulta = api_request(
            "post",
            "consultar_vinculos_planilha",
            {
                "mes_referencia": mes_referencia,
                "cpfs": cpfs_unicos,
            },
        )

        if resp_consulta.get("status") != "sucesso":
            return {
                "status": "erro",
                "mensagem": resp_consulta.get("mensagem") or "Falha ao consultar vínculos na API.",
            }

        resultados_completos = resp_consulta.get("registros_banco") or []

        linhas_por_vinculo = defaultdict(list)
        for dados in resultados_completos:
            cpf_limpo = dados["servidor_cpf"].strip()
            diagnostico_cpf_banco[cpf_limpo].append(dados)

            vinc_data_fim = (
                date.fromisoformat(dados["vinculo_data_fim"])
                if dados.get("vinculo_data_fim")
                else None
            )
            vinculo_ativo = dados.get("vinculo_id") is not None and (
                vinc_data_fim is None or vinc_data_fim > mes_referencia_date
            )
            if vinculo_ativo:
                linhas_por_vinculo[dados["vinculo_id"]].append(dados)

        for _, registros_vinculo in linhas_por_vinculo.items():
            mods_ativas_vinc = []
            for r in registros_vinculo:
                if r.get("modulacao_id") is None or r.get("mod_unidade_id") is None:
                    continue
                mod_fim = (
                    date.fromisoformat(r["mod_data_fim"])
                    if r.get("mod_data_fim")
                    else None
                )
                mod_ret = (
                    date.fromisoformat(r["mod_data_retirada"])
                    if r.get("mod_data_retirada")
                    else None
                )
                if (mod_fim is None or mod_fim > mes_referencia_date) and (
                    mod_ret is None or mod_ret > mes_referencia_date
                ):
                    mods_ativas_vinc.append(r)

            registros_escolhidos = (
                mods_ativas_vinc if mods_ativas_vinc else [registros_vinculo[0]]
            )

            for dados in registros_escolhidos:
                apto, u_id, u_nome, _ = _resolver_unidade_efetiva(
                    dados, mes_referencia_date
                )
                if apto and u_id is not None:
                    cpf_limpo = dados["servidor_cpf"].strip()
                    chave = (cpf_limpo, _normalizar_espacos(u_nome))
                    if not any(
                        v["vinculo_id"] == dados["vinculo_id"]
                        for v in mapa_servidores_banco[chave]
                    ):
                        mapa_servidores_banco[chave].append(dados)

                    if not any(
                        v["vinculo_id"] == dados["vinculo_id"]
                        for v in mapa_vinculos_ativos_por_cpf[cpf_limpo]
                    ):
                        mapa_vinculos_ativos_por_cpf[cpf_limpo].append(dados)

        itens_resolvidos = []
        itens_pendentes_sfr = []
        cpfs_para_verificar_sfr = set()

        # --- PASSAGEM 1: Triagem e separação dos casos com 2+ vínculos ---
        for linha in df.itertuples(index=False):
            atraso_str = (
                str(linha.Atraso).strip() if pd.notna(linha.Atraso) else "**:**"
            )
            faltas_int = int(linha.Faltas) if pd.notna(linha.Faltas) else 0
            cargo_planilha_norm = _normalizar_espacos(
                getattr(linha, "Cargo", "")
            ).upper()

            dados_servidor, _, _ = _buscar_vinculos_servidor_unidade(
                cpf=linha.CPF,
                unidade_planilha=linha.Unidade,
                mapa_servidores_banco=mapa_servidores_banco,
                mapa_vinculos_ativos_por_cpf=mapa_vinculos_ativos_por_cpf,
                mes_ref=mes_referencia_date,
                diagnostico_cpf_banco=diagnostico_cpf_banco,
            )

            if not dados_servidor:
                continue

            if len(dados_servidor) > 1:
                cargos_vinculos = [
                    _normalizar_espacos(d.get("cargo_descricao")).upper()
                    for d in dados_servidor
                ]
                cargos_distintos = len(set(cargos_vinculos)) > 1
                vinculos_cargo_correspondente = [
                    d
                    for d in dados_servidor
                    if _normalizar_espacos(d.get("cargo_descricao")).upper()
                    == cargo_planilha_norm
                ]

                if cargos_distintos and len(vinculos_cargo_correspondente) == 1:
                    dados_servidor = vinculos_cargo_correspondente
                else:
                    cpfs_para_verificar_sfr.add(linha.CPF)
                    itens_pendentes_sfr.append({
                        "cpf": linha.CPF,
                        "atraso_str": atraso_str,
                        "faltas_int": faltas_int,
                        "candidatos": dados_servidor,
                    })
                    continue

            itens_resolvidos.append({
                "atraso_str": atraso_str,
                "faltas_int": faltas_int,
                "dados": dados_servidor[0],
            })

        # --- CONSULTA EM LOTE NO SFR (SELENIUM NO PORTAL) PARA VÍNCULOS DUPLICADOS ---
        if cpfs_para_verificar_sfr:
            resultado_sfr = (
                verificar_vinculos_duplicados(list(cpfs_para_verificar_sfr)) or {}
            )

            for item in itens_pendentes_sfr:
                candidatos = item["candidatos"]
                info_sfr = resultado_sfr.get(item["cpf"], {})
                vinculo_ativo_sfr = info_sfr.get("vinculo_ativo")

                if vinculo_ativo_sfr is not None:
                    matches_sfr = [
                        d
                        for d in candidatos
                        if d.get("vinculo_num") is not None
                        and int(d["vinculo_num"]) == int(vinculo_ativo_sfr)
                    ]
                    if len(matches_sfr) == 1:
                        itens_resolvidos.append({
                            "atraso_str": item["atraso_str"],
                            "faltas_int": item["faltas_int"],
                            "dados": matches_sfr[0],
                        })

        # --- PASSAGEM 2: Consolida separadamente por (vinculo_id, unidade_id) ---
        registros_consolidados = {}
        for item in itens_resolvidos:
            dados = item["dados"]
            _, u_id, _, coord_id = _resolver_unidade_efetiva(dados, mes_referencia_date)

            if u_id is None:
                continue

            chave_vinculo_unidade = (dados["vinculo_id"], u_id)
            registros_consolidados[chave_vinculo_unidade] = {
                "servidor_id": dados["servidor_id"],
                "vinculo_id": dados["vinculo_id"],
                "unidade_id": u_id,
                "coordenacao_regional_id": coord_id,
                "atraso": item["atraso_str"],
                "faltas": item["faltas_int"],
            }

        # 4. Envia payload consolidado para gravação definitiva na API
        return api_request(
            "post",
            "salvar_faltas_processadas",
            {
                "mes_referencia": mes_referencia,
                "registros": list(registros_consolidados.values()),
            },
        )

    except Exception as e:
        return {
            "status": "erro",
            "mensagem": f"Erro ao processar planilha de faltas: {str(e)}",
        }


# ==================================================================================================================================================================
# Funções Auxiliares
# ==================================================================================================================================================================

def _calcular_mes_referencia_date(mes_ref: str):
    if not mes_ref or "/" not in mes_ref:
        return None
    try:
        mes_str, ano_str = mes_ref.strip().split("/")
        mes = int(mes_str)
        ano = int(ano_str)

        mes_date = date.today()
        mes_date = mes_date.replace(year=ano, month=mes, day=1)

        return mes_date
    except (ValueError, TypeError):
        return None


def _normalizar_espacos(texto: str) -> str:
    """Remove espaços nas pontas e reduz múltiplos espaços/quebras internos a um único espaço."""
    if not texto or pd.isna(texto):
        return ""
    return " ".join(str(texto).split())


def _resolver_unidade_efetiva(
    dados: dict, mes_ref: date
) -> tuple[bool, int | None, str | None, int | None]:
    """
    Determina se o registro possui modulação ativa; caso contrário, faz fallback para Vinculo.unidade_id.
    Retorna: (apto, unidade_id, unidade_nome, coord_id)
    """
    mod_fim = date.fromisoformat(dados["mod_data_fim"]) if dados.get("mod_data_fim") else None
    mod_ret = (
        date.fromisoformat(dados["mod_data_retirada"])
        if dados.get("mod_data_retirada")
        else None
    )

    modulacao_ativa = (
        dados.get("modulacao_id") is not None
        and (mod_fim is None or mod_fim > mes_ref)
        and (mod_ret is None or mod_ret > mes_ref)
    )

    if modulacao_ativa and dados.get("mod_unidade_id") is not None:
        return (
            True,
            dados["mod_unidade_id"],
            dados["mod_unidade_nome"],
            dados["mod_coord_id"],
        )

    if dados.get("vinc_unidade_id") is not None:
        return (
            True,
            dados["vinc_unidade_id"],
            dados["vinc_unidade_nome"],
            dados["vinc_coord_id"],
        )

    return False, None, None, None


def _buscar_vinculos_servidor_unidade(
    cpf: str,
    unidade_planilha: str,
    mapa_servidores_banco: dict,
    mapa_vinculos_ativos_por_cpf: dict,
    mes_ref: date,
    diagnostico_cpf_banco: dict,
) -> tuple[list, bool, bool]:
    chave_exata = (cpf, unidade_planilha)
    exatos = mapa_servidores_banco.get(chave_exata, [])
    if exatos:
        return exatos, False, False

    if len(unidade_planilha) >= 30:
        candidatos_por_unidade = defaultdict(list)
        for dados in diagnostico_cpf_banco.get(cpf, []):
            vinc_fim = (
                date.fromisoformat(dados["vinculo_data_fim"])
                if dados.get("vinculo_data_fim")
                else None
            )
            vinculo_ativo = dados.get("vinculo_id") is not None and (
                vinc_fim is None or vinc_fim > mes_ref
            )
            if not vinculo_ativo:
                continue

            apto, u_id, u_nome, _ = _resolver_unidade_efetiva(dados, mes_ref)
            if not apto or u_id is None:
                continue

            nome_banco_norm = _normalizar_espacos(u_nome)
            if nome_banco_norm.startswith(unidade_planilha):
                if not any(
                    v["vinculo_id"] == dados["vinculo_id"]
                    for v in candidatos_por_unidade[nome_banco_norm]
                ):
                    candidatos_por_unidade[nome_banco_norm].append(dados)

        if len(candidatos_por_unidade) == 1:
            unica_unidade_encontrada = next(iter(candidatos_por_unidade.values()))
            return unica_unidade_encontrada, True, False

    vinculos_cpf = mapa_vinculos_ativos_por_cpf.get(cpf, [])
    if vinculos_cpf:
        return vinculos_cpf, False, True

    return [], False, False

# ==================================================================================================================================================================
# Exportar Dados
# ==================================================================================================================================================================

def gerar_excel_dashboard_faltas_service(coordenacoes_restritas_ids: list[int] | None = None, unidades_restritas_ids: list[int] | None = None, filtros_ui: dict | None = None) -> tuple[BytesIO, str]:
    """
    Reaproveita obter_dados_dashboard_faltas_service, aplica os mesmos filtros
    ativos na interface e gera um arquivo Excel (.xlsx) contendo o resumo dos
    filtros aplicados no topo seguido da tabela filtrada.
    """
    filtros_ui = filtros_ui or {}
    dados_bi = obter_dados_dashboard_faltas_service(coordenacoes_ids=coordenacoes_restritas_ids, unidades_ids=unidades_restritas_ids)

    mes_referencia = dados_bi.get("mes_referencia") or "Sem_Registros"
    registros = dados_bi.get("registros") or []

    coord_id = str(filtros_ui.get("coordenacao_id") or "").strip()
    modo_coord = str(filtros_ui.get("modo_coordenacao") or "todos").strip()
    unidade_id = str(filtros_ui.get("unidade_id") or "").strip()
    termo_busca = str(filtros_ui.get("busca") or "").strip()
    termo_norm = _normalizar_texto_busca(termo_busca)

    apenas_atraso = bool(filtros_ui.get("apenas_atraso"))
    apenas_falta = bool(filtros_ui.get("apenas_falta"))
    so_atraso = bool(filtros_ui.get("so_atraso"))
    so_falta = bool(filtros_ui.get("so_falta"))

    # 1. Filtra por localização e termo de busca (mesma lógica de baseFiltrados no JS)
    base_filtrados = []
    for r in registros:
        if coord_id and str(r.get("coordenacao_regional_id")) != coord_id:
            continue
        if modo_coord == "escolas" and r.get("eh_sede"):
            continue
        if modo_coord == "sede" and not r.get("eh_sede"):
            continue
        if unidade_id and str(r.get("unidade_id")) != unidade_id:
            continue

        if termo_busca:
            match_nome = termo_norm in _normalizar_texto_busca(r.get("servidor_nome"))
            match_cpf = termo_busca.lower() in str(r.get("servidor_cpf") or "").lower()
            match_vinculo = termo_busca.lower() in str(r.get("vinculo_num") or "").lower()
            if not (match_nome or match_cpf or match_vinculo):
                continue

        base_filtrados.append(r)

    # 2. Filtra por ocorrência de atraso/falta (mesma lógica de filtrados no JS)
    filtrados = []
    for r in base_filtrados:
        tem_atraso = (r.get("atraso_minutos") or 0) > 0
        tem_falta = (r.get("falta") or 0) > 0

        if so_atraso:
            if not (tem_atraso and not tem_falta):
                continue
        elif so_falta:
            if not (tem_falta and not tem_atraso):
                continue
        elif apenas_atraso and apenas_falta:
            if not (tem_atraso or tem_falta):
                continue
        elif apenas_atraso:
            if not tem_atraso:
                continue
        elif apenas_falta:
            if not tem_falta:
                continue

        filtrados.append(r)

    # Ordena alfabeticamente pelo nome do servidor (igual à tabela na tela)
    filtrados.sort(key=lambda r: _normalizar_texto_busca(r.get("servidor_nome")))

    # 3. Monta descrição legível dos filtros utilizados
    label_coord = str(filtros_ui.get("coordenacao_label") or "").strip()
    if not label_coord:
        if coord_id:
            coord_encontrada = next(
                (c for c in dados_bi.get("coordenacoes", []) if str(c["id"]) == coord_id),
                None,
            )
            label_coord = coord_encontrada["nome"] if coord_encontrada else f"ID {coord_id}"
        else:
            label_coord = "Todas as Coordenações"

    mapa_modos = {
        "todos": "Todas as unidades (Sede e Escolas)",
        "sede": "Somente Sede",
        "escolas": "Somente Escolas",
    }
    label_modo = mapa_modos.get(modo_coord, modo_coord)

    label_unidade = str(filtros_ui.get("unidade_label") or "").strip()
    if not label_unidade:
        label_unidade = "Todas as unidades" if not unidade_id else f"ID {unidade_id}"

    filtros_ocorrencia = []
    if so_atraso:
        filtros_ocorrencia.append("Somente servidores só com atraso")
    elif so_falta:
        filtros_ocorrencia.append("Somente servidores só com falta")
    else:
        if apenas_atraso:
            filtros_ocorrencia.append("Servidores com atrasos")
        if apenas_falta:
            filtros_ocorrencia.append("Servidores com faltas")
    texto_ocorrencia = ", ".join(filtros_ocorrencia) if filtros_ocorrencia else "Todos (com atraso ou falta)"

    total_faltas_exportadas = sum(int(r.get("falta") or 0) for r in filtrados)
    total_unidades_exportadas = len({r.get("unidade_id") for r in filtrados if r.get("unidade_id")})

    linhas_metadados = [
        ("Relatório", "Painel de Faltas e Atrasos (SFR)"),
        ("Mês de Referência Desconto", mes_referencia),
        ("Filtro — Coordenação Regional", label_coord),
        ("Filtro — Tipo de Unidade", label_modo),
        ("Filtro — Unidade", label_unidade),
        ("Filtro — Busca por Servidor", termo_busca if termo_busca else "Nenhum"),
        ("Filtro — Ocorrência", texto_ocorrencia),
        ("Total de Registros Exportados", len(filtrados)),
        ("Total de Unidades nos Registros", total_unidades_exportadas),
        ("Soma de Faltas nos Registros", total_faltas_exportadas),
    ]

    # 4. Monta o DataFrame da tabela principal
    linhas_tabela = [
        {
            "Coordenação Regional": r.get("coordenacao_regional_nome") or "",
            "MDL": r.get("unidade_mdl") or "",
            "Unidade": r.get("unidade_nome") or "",
            "Servidor": r.get("servidor_nome") or "",
            "CPF": r.get("servidor_cpf") or "",
            "Cargo": r.get("cargo_descricao") or "Não informado",
            "Vínculo": r.get("vinculo_num") if r.get("vinculo_num") is not None else "",
            "Atrasos": r.get("atraso") or "00:00",
            "Faltas": int(r.get("falta") or 0),
        }
        for r in filtrados
    ]

    colunas = [
        "Coordenação Regional",
        "MDL",
        "Unidade",
        "Servidor",
        "CPF",
        "Cargo",
        "Vínculo",
        "Atrasos",
        "Faltas",
    ]
    df_export = pd.DataFrame(linhas_tabela, columns=colunas)

    # 5. Gera o arquivo Excel com formatação via openpyxl
    output = BytesIO()
    linha_inicio_tabela = len(linhas_metadados) + 2  # 1-indexed no openpyxl (deixa 1 linha em branco)

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df_export.to_excel(
            writer,
            sheet_name="Relatorio_Faltas",
            index=False,
            startrow=linha_inicio_tabela - 1,
        )

        ws = writer.sheets["Relatorio_Faltas"]

        from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

        thin_side = Side(style="thin", color="D0D7DE")
        borda = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

        fill_meta_label = PatternFill(start_color="F1F3F5", end_color="F1F3F5", fill_type="solid")
        fill_header = PatternFill(start_color="198754", end_color="198754", fill_type="solid")
        font_bold = Font(bold=True, color="212529")
        font_header = Font(bold=True, color="FFFFFF")

        # Escreve o bloco de filtros aplicados no topo da planilha
        for idx_meta, (chave, valor) in enumerate(linhas_metadados, start=1):
            cell_chave = ws.cell(row=idx_meta, column=1, value=chave)
            cell_valor = ws.cell(row=idx_meta, column=2, value=valor)

            cell_chave.font = font_bold
            cell_chave.fill = fill_meta_label
            cell_chave.border = borda
            cell_valor.border = borda
            cell_valor.alignment = Alignment(horizontal="left")

        # Estiliza o cabeçalho da tabela de dados
        for col_idx in range(1, len(colunas) + 1):
            cell = ws.cell(row=linha_inicio_tabela, column=col_idx)
            cell.fill = fill_header
            cell.font = font_header
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = borda

        # Formata células de dados (CPF como texto e alinhamentos)
        for row_idx in range(linha_inicio_tabela + 1, linha_inicio_tabela + 1 + len(df_export)):
            for col_idx in range(1, len(colunas) + 1):
                cell = ws.cell(row=row_idx, column=col_idx)
                cell.border = borda
                if col_idx in (2, 5, 7, 8, 9):  # MDL, CPF, Vínculo, Atrasos, Faltas
                    cell.alignment = Alignment(horizontal="center")
                if col_idx == 5:  # Garante preservação de zeros à esquerda no CPF
                    cell.number_format = "@"

        # Ajusta largura automática das colunas
        for col in ws.columns:
            col_letter = col[0].column_letter
            max_len = 0
            for cell in col:
                val_str = str(cell.value or "")
                if len(val_str) > max_len:
                    max_len = len(val_str)
            ws.column_dimensions[col_letter].width = min(max(max_len + 4, 14), 55)

        ws.freeze_panes = f"A{linha_inicio_tabela + 1}"

    output.seek(0)
    mes_arquivo = mes_referencia.replace("/", "-")
    nome_arquivo = f"Relatorio_Faltas_{mes_arquivo}.xlsx"
    return output, nome_arquivo

def _normalizar_texto_busca(texto: str) -> str:
    """Remove acentos e converte para minúsculas (espelha normalizarTexto do JS)."""
    if not texto:
        return ""
    nfd = unicodedata.normalize("NFD", str(texto).strip())
    sem_acentos = "".join(c for c in nfd if unicodedata.category(c) != "Mn")
    return sem_acentos.lower()

def atualizar_data_limite_service(data_limite: str) -> dict:
    """Envia a nova data limite (DD/MM/AAAA) para gravação na API."""
    return api_request(
        "post",
        "atualizar_data_limite",
        {"data_limite": data_limite},
    )