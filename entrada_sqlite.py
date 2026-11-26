"""Cria e popula o inventário simulado do desafio."""

from contextlib import closing
import sqlite3

from consulta_sqlite import BANCO

GPUS = [
    ("NVIDIA A100", 4, 80),
    ("NVIDIA L40S", 6, 48),
    ("NVIDIA RTX 4090", 3, 24),
    ("NVIDIA H100", 2, 80),
    ("NVIDIA A40", 4, 48),
]


def criar_banco():
    with closing(sqlite3.connect(BANCO)) as conexao, conexao:
        conexao.execute("""
            CREATE TABLE IF NOT EXISTS gpus (
                modelo TEXT PRIMARY KEY,
                quantidade INTEGER NOT NULL CHECK (quantidade >= 0),
                memoria_gb INTEGER NOT NULL CHECK (memoria_gb > 0)
            )
        """)
        # Uma nova execução restaura os dados do desafio sem duplicar linhas.
        conexao.executemany("""
            INSERT INTO gpus (modelo, quantidade, memoria_gb) VALUES (?, ?, ?)
            ON CONFLICT(modelo) DO UPDATE SET
                quantidade = excluded.quantidade,
                memoria_gb = excluded.memoria_gb
        """, GPUS)


if __name__ == "__main__":
    criar_banco()
    print(f"Inventário pronto em {BANCO}")
