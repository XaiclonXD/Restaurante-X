"""Indexa el manual, las recetas y las notas de cierre para el RAG del asistente.

ESCRIBE en documento_chunk (reemplaza todo su contenido). Pide confirmación.
    python -m scripts.indexar_documentos
"""
from app.core.db import SessionLocal
from app.llm import rag


def main() -> None:
    with SessionLocal() as s:
        n = len(rag.construir_fragmentos(s))
        print(f"Se reemplazará el contenido de documento_chunk por {n} fragmentos.")
        if input('Escribe "INDEXAR" para continuar: ').strip() != "INDEXAR":
            raise SystemExit("Cancelado, no se escribió nada.")
        s.rollback()  # cierra la transacción de lectura implícita antes de la de escritura
        with s.begin():
            print(f"Indexados: {rag.indexar(s)}")


if __name__ == "__main__":
    main()
