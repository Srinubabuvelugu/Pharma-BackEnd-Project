"""
Standard API response helpers.
Every response follows this envelope:

Success:
{
  "success": true,
  "message": "...",
  "data": {...} | [...],
  "meta": { "totalElements": N, "totalPages": N, "page": N, "size": N }
}

Error:
{
  "success": false,
  "message": "...",
  "error_code": "SNAKE_CASE_CODE",
  "errors": [...]
}
"""
import code
import math
from flask import jsonify
from datetime import datetime





# -------------------------------------------------------------------------------------------
#                                   Error Response Formatter
# -------------------------------------------------------------------------------------------     
#



def error_response(message="An error occurred", status=400,
          error_code: str = "VALIDATION_ERROR", errors=None):
    response = {
        "status": "error",
        "code": error_code,
        "message": message,
        "timestamp": datetime.utcnow().isoformat()
    }

    if errors:
        response["errors"] = errors

    return jsonify(response), status





# -------------------------------------------------------------------------------------------
#                                   Success Response Formatter
# -------------------------------------------------------------------------------------------     
# 

from flask import jsonify

def success_response(data=None, status_code: int = 200, **kwargs):
    response = {
        "status": "success",
    }
    if data is not None:
        response["data"] = data

    # add optional fields (message, count, pagination, etc.)
    for key, value in kwargs.items():
        if key not in ["status", "data"]:  # protect core keys
            response[key] = value

    return jsonify(response), status_code

    return result   # outside loop