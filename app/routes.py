from flask import Blueprint, request, jsonify
from bson import ObjectId
from bson.errors import InvalidId

from .auth import requires_auth, requires_permission, get_user_email
from .database import get_properties_collection
from .models import PropertyStatus, build_property, serialize_property

properties_bp = Blueprint("properties", __name__, url_prefix="/properties")


@properties_bp.route("", methods=["GET"])
@requires_auth
@requires_permission("read:properties")
def list_properties():
    coll = get_properties_collection()
    items = [serialize_property(doc) for doc in coll.find().sort("dataCadastro", -1)]
    return jsonify(items), 200


@properties_bp.route("", methods=["POST"])
@requires_auth
@requires_permission("create:properties")
def create_property():
    data = request.get_json(silent=True) or {}

    codigo = data.get("codigo")
    preco = data.get("preco")
    status = data.get("status", PropertyStatus.DISPONIVEL.value)

    errors = []
    if not codigo or not isinstance(codigo, str):
        errors.append("'codigo' é obrigatório e deve ser uma string")
    if preco is None or not isinstance(preco, (int, float)) or preco < 0:
        errors.append("'preco' é obrigatório e deve ser um número >= 0")
    if status not in PropertyStatus.values():
        errors.append(f"'status' deve ser um de {PropertyStatus.values()}")
    if errors:
        return jsonify({"errors": errors}), 400

    doc = build_property(
        codigo=codigo,
        preco=float(preco),
        status=status,
        email_admin=get_user_email(),
    )
    result = get_properties_collection().insert_one(doc)
    doc["_id"] = result.inserted_id
    return jsonify(serialize_property(doc)), 201


@properties_bp.route("/<string:property_id>", methods=["DELETE"])
@requires_auth
@requires_permission("delete:properties")
def delete_property(property_id):
    try:
        oid = ObjectId(property_id)
    except InvalidId:
        return jsonify({"message": "ID inválido"}), 400

    result = get_properties_collection().delete_one({"_id": oid})
    if result.deleted_count == 0:
        return jsonify({"message": "Imóvel não encontrado"}), 404
    return "", 204
