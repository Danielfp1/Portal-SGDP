# Imports de terceiros
import pyodbc
import pandas as pd
from flask import jsonify
from datetime import date, datetime
from sqlalchemy import create_engine
from sqlalchemy import text, bindparam
from time import sleep
import os
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports locais
from app.config.db import db
from app.services.sistema_de_licenca_premio.calculo_vinculo_lp import (
    proxima_ordem_quinquenio,
)
from app.models.base.Vinculo import Vinculo
from app.models.base.Servidor import Servidor
from app.config.config import create_context
# 

vinculos_ids_erros = list()
vinculos_ids_sucesso = list()


class TratamentoLicencaPremioORM:
    def __init__(self, access_path, db_session):
        self.access_path = access_path
        self.db = db_session  # Sessão do SQLAlchemy
        self.conn_access = None
        
    def conectar_access(self):
        """Conecta ao MS Access"""
        try:
            conn_string = (
                f"DRIVER={{Microsoft Access Driver (*.mdb, *.accdb)}};"
                f"DBQ={self.access_path};"
            )
            
            self.conn_access = pyodbc.connect(conn_string)
            print(" Conectado ao MS Access com sucesso!")
            return True
            
        except Exception as e:
            print(f" Erro ao conectar MS Access: {e}")
            return False

    def buscar_vinculos_sql_server(self):
        """
        Busca vínculos do SQL Server
        """
        try:
            # Query para buscar os processos que precisam de fix
            query = (
                """
                select
                    distinct v.vinculo, v.id
                from
                    SGDP_SISTEMA_LP_PROCESSOS lp
                    join SGDP_VINCULOS v on v.id = lp.vinculo_id
                where
                    lp.status_id = :placeholder_status_id
                    and lp.invalidado = :placeholder_invalidado
                    and lp.processo not in :placeholder_processos_teste
                    and lp.vinculo_id is not null
                """
            )

            query = db.session.execute(text(query).bindparams(
                bindparam("placeholder_processos_teste", expanding=True)
            ), {
                "placeholder_processos_teste": ("202500006057372", "202400006072677", "202600006083562"),
                "placeholder_invalidado": 0,
                "placeholder_status_id": 8
            }).fetchall()

            response = [(data[0], data[1]) for data in query]

        except Exception as e:
            print(f" Erro ao buscar vínculos SQL Server: {e}")
            return None
        else:
            return response
        finally:
            db.session.rollback()

    def buscar_tabela_access(self, vinculo):
        """Busca tabela do MS Access"""
        try:
            query = "SELECT DATA_INICIO_QUINQUENIO, DATA_FIM_QUINQUENIO, STATUS, OBS, GOZADO FROM QUINQUENIOS_GERAL WHERE VINCULO = ? ORDER BY DATA_INICIO_QUINQUENIO ASC"
            df = pd.read_sql(query, self.conn_access, params=(vinculo,))
            
            print(f" Carregada tabela de registros.")
            return df
            
        except Exception as e:
            print(f" Erro ao carregar tabela.")
            return None

    def atualizar_linha_sql_server(self, registro_linha_atualizada):
        """
        Busca vínculos do SQL Server
        """
        try:
            status_operacao = False

            try:
                query = (
                    """
                        select 
                            count (*)
                        from 
                            SGDP_SISTEMA_LP_QUINQUENIOS
                        where
                            vinculo_id = :placeholder_vinculo_id
                    """
                )
                query = db.session.execute(text(query), {
                    "placeholder_vinculo_id": registro_linha_atualizada[1]["vinculo_id_calculado"]
                }).fetchone()
                quantia_registros = query[0] if query else 0

                # ============================= #
                # ====== BREAKPOINT AQUI ====== #
                if quantia_registros > 8:
                    confirm_continuar = False
                    if not confirm_continuar:
                        return False
                # ============================= #

                db.session.rollback()

                if quantia_registros > 0:
                    query = (
                        """
                            delete
                            from
                                SGDP_SISTEMA_LP_QUINQUENIOS
                            where
                                vinculo_id = :placeholder_vinculo_id
                        """
                    )

                    data = db.session.execute(text(query), {
                        "placeholder_vinculo_id": registro_linha_atualizada[1]["vinculo_id_calculado"]
                    })
                    db.session.flush()

            except Exception as e:
                db.session.rollback()
                status_operacao = False
                return status_operacao
            else:
                query = (
                    """
                        insert into
                            SGDP_SISTEMA_LP_REGISTROS_CALCULO (usuario_id, data_calculo, vinculo_id_calculado, descricao)
                        output 
                            inserted.id
                        values
                            (:placeholder_usuario_id, :placeholder_data_calculo, :placeholder_vinculo_id_calculado, :placeholder_descricao)
                    """
                )

                data = db.session.execute(text(query), {
                    "placeholder_usuario_id": registro_linha_atualizada[1]["usuario_id"],
                    "placeholder_data_calculo": registro_linha_atualizada[1]["data_calculo"],
                    "placeholder_vinculo_id_calculado": registro_linha_atualizada[1]["vinculo_id_calculado"],
                    "placeholder_descricao": registro_linha_atualizada[1]["descricao"]
                })
                data = data.fetchone()
                registro_id = data[0]

                db.session.flush()

        except Exception as e:
            db.session.rollback()
            print(f" Erro ao atualizar linha do SQL server; transação recuperada.")
            status_operacao = False
            return status_operacao
        else:
            try:
                for entry in registro_linha_atualizada[0]:
                    retry = 0
                    while retry < 5:
                        try:
                            query = (
                                """
                                    insert into
                                        SGDP_SISTEMA_LP_QUINQUENIOS (vinculo_id, ordem_quinquenio, inicio, fim, status_q, justificativa, registro_id, usufruida, meses_usufruidos)
                                    values
                                        (:placeholder_vinculo_id, :placeholder_ordem_quinquenio, :placeholder_inicio, :placeholder_fim, :placeholder_status_q, :placeholder_justificativa, :placeholder_registro_id, :placeholder_usufruida, :placeholder_meses_usufruidos)
                                """
                            )

                            data = db.session.execute(text(query), {
                                "placeholder_vinculo_id": entry["vinculo_id"],
                                "placeholder_ordem_quinquenio": entry["ordem_quinquenio"],
                                "placeholder_inicio": entry["inicio"],
                                "placeholder_fim": entry["fim"],
                                "placeholder_status_q": entry["status_q"],
                                "placeholder_justificativa": entry["justificativa"],
                                "placeholder_registro_id": registro_id,
                                "placeholder_usufruida": entry["usufruida"],
                                "placeholder_meses_usufruidos": 3 if entry["usufruida"] else 0,
                            })
                    
                        except Exception as e:
                            print(f"Erro inserção de quinquenio; Vínculo: {entry["vinculo_id"]}; Tentativa: {retry}")
                            retry = retry + 1
                            if retry >= 5:
                                raise
                            sleep(2)
                        else:
                            retry = 5

            except Exception as e:
                db.session.rollback()
                print(f" Erro ao atualizar linha do SQL server; transação recuperada.")
                status_operacao = False
                return status_operacao
            else:
                db.session.commit()
                status_operacao = True
                return status_operacao
            finally:
                if status_operacao == False:
                    global vinculos_ids_erros
                    vinculos_ids_erros.append(registro_linha_atualizada[1]["vinculo_id_calculado"])
                else:
                    global vinculos_ids_sucesso
                    vinculos_ids_sucesso.append(registro_linha_atualizada[1]["vinculo_id_calculado"])


    def processar_todas_tabelas(self):
        """Processa todas as tabelas problemáticas"""
        try:
            data_calculo = datetime.now()

            # Conecta ao Access
            if not self.conectar_access():
                return False
            
            # Busca vínculos do SQL
            sql_vinculos_distintos = self.buscar_vinculos_sql_server()
            if not sql_vinculos_distintos:
                print(f" Não foi possível consultar os vinculos no SQL Server.")
                return False

            dados_atualizados = list()
            for vinculo in sql_vinculos_distintos:
                response = self.buscar_tabela_access(vinculo[0])
                response = response.to_dict(orient="records")

                quinquenios = []
                ordem = 0
                for df_row in response:
                    inicio = df_row["DATA_INICIO_QUINQUENIO"].date()
                    fim = df_row["DATA_FIM_QUINQUENIO"].date()
                    ordem, ordem_gravada = proxima_ordem_quinquenio(
                        ordem, df_row["STATUS"], inicio, fim
                    )
                    quinquenios.append({
                        "vinculo_id": vinculo[1],
                        "ordem_quinquenio": ordem_gravada,
                        "inicio": inicio,
                        "fim": fim,
                        "status_q": df_row["STATUS"],
                        "justificativa": df_row["OBS"],
                        "usufruida": 0 if df_row["GOZADO"] is False else 1,
                    })

                dados_atualizados.append(
                    (quinquenios,
                    {
                        "usuario_id": 147,
                        "data_calculo": data_calculo,
                        "vinculo_id_calculado": vinculo[1],
                        "descricao": "IMPORTADO - ACCESS"
                    })
                )
            del sql_vinculos_distintos
            del data_calculo

            for registro in dados_atualizados:
                response = self.atualizar_linha_sql_server(registro_linha_atualizada=registro)

        except Exception as e:
            print(f" Erro no processamento: {e}")
            return False
        else:
            return True
        finally:
            # Fecha conexão Access
            if self.conn_access:
                self.conn_access.close()


if __name__ == "__main__":

    # Inicialização
    driver = None
    app = create_context()

    # Cria o contexto do app
    with app.app_context():
        try:
            # Caminho do arquivo Access
            access_path = r"Z:\SUPGDP\SISTEMA_SGDP\Samuel\ALTERADOS\CÁLCULO LICENÇA PRÊMIO.accdb"
        
            # Cria instância do tratamento
            tratamento = TratamentoLicencaPremioORM(access_path, db.session)
        
            print(" Iniciando tratamento dos dados...")
            response = tratamento.processar_todas_tabelas()
            print("# =============================================== #")
            print("# RESULTADO: #")
            # print(response)
            
        except Exception as e:
            print(f" Erro na função principal: {e}")
            print(jsonify({
                "status": "error",
                "message": f"Erro ao corrigir vínculos: {str(e)}"
            }), 500)
        finally:
            print("# =============================================== #")
            print("# SUCESSOS: #")
            print(vinculos_ids_sucesso)
            print("# =============================================== #")
            print("# =============================================== #")
            print("# ERROS: #")
            print(vinculos_ids_erros)
            print("# =============================================== #")
