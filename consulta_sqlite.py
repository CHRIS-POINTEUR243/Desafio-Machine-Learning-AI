"""Executa consultas de leitura sobre a tabela do inventário."""

from contextlib import closing
from pathlib import Path
import sqlite3

BANCO = Path(__file__).with_name("inventario.db")
FUNCOES = {"count", "sum", "min", "max", "avg", "round", "lower", "upper",
           "coalesce", "like", "total", "group_concat", "nullif", "trim"}


def autorizar(acao, nome, detalhe, banco, origem):
    # O próprio SQLite controla quais operações a consulta pode realizar.
    if acao == sqlite3.SQLITE_SELECT:
        return sqlite3.SQLITE_OK
    if acao == sqlite3.SQLITE_READ and banco == "main" and nome == "gpus":
        return sqlite3.SQLITE_OK
    if acao == sqlite3.SQLITE_FUNCTION and detalhe in FUNCOES:
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def consultar(sql):
    with closing(sqlite3.connect(f"{BANCO.as_uri()}?mode=ro", uri=True)) as conexao:
        conexao.row_factory = sqlite3.Row
        conexao.set_authorizer(autorizar)

        # Interrompe consultas que exigem trabalho demais para um inventário pequeno.
        passos = 0

        def limitar_consulta():
            nonlocal passos
            passos += 1
            return passos > 100

        conexao.set_progress_handler(limitar_consulta, 1000)
        linhas = conexao.execute(sql).fetchmany(101)
        if len(linhas) > 100:
            raise ValueError("A consulta retornou mais de 100 linhas.")
        return [dict(linha) for linha in linhas]
