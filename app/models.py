from datetime import datetime, timezone
from enum import Enum


class PropertyStatus(str, Enum):
    DISPONIVEL = "DISPONIVEL"
    VENDIDO = "VENDIDO"
    CANCELADO = "CANCELADO"

    @classmethod
    def values(cls):
        return [s.value for s in cls]


def serialize_property(doc):
    """Converte um documento do Mongo para um dict serializável em JSON."""
    if not doc:
        return None
    return {
        "id": str(doc["_id"]),
        "codigo": doc.get("codigo"),
        "dataCadastro": doc["dataCadastro"].isoformat() if doc.get("dataCadastro") else None,
        "preco": doc.get("preco"),
        "status": doc.get("status"),
        "emailAdmin": doc.get("emailAdmin"),
    }


def build_property(*, codigo, preco, status, email_admin):
    return {
        "codigo": codigo,
        "dataCadastro": datetime.now(timezone.utc),
        "preco": preco,
        "status": status,
        "emailAdmin": email_admin,
    }
