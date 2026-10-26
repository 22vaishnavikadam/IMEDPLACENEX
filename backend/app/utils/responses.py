from flask import jsonify

# Every API returns the same JSON shape so the frontend can handle it in one place.


def success(data=None, status=200):
    return jsonify({"success": True, "data": data}), status


def error(message, status=400):
    return jsonify({"success": False, "error": message}), status
