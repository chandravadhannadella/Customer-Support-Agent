import aiohttp
from flask import current_app
from hindsight_client import Hindsight
from hindsight_client_api.exceptions import ApiException


class HindsightServiceError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.public_message = message


def customer_bank_id(account_id, customer_id):
    return f"account-{account_id}-customer-{customer_id}"


def _client():
    base_url = current_app.config["HINDSIGHT_API_URL"]
    api_key = current_app.config["HINDSIGHT_API_KEY"]
    if not base_url or not api_key:
        raise HindsightServiceError(
            "hindsight_not_configured",
            "Hindsight Cloud is not configured. Set HINDSIGHT_API_URL and "
            "HINDSIGHT_API_KEY in the project .env file.",
        )
    return Hindsight(
        base_url=base_url,
        api_key=api_key,
        timeout=current_app.config["HINDSIGHT_TIMEOUT_SECONDS"],
    )


def _api_error(error):
    status = error.status
    if error.status in (401, 403):
        return HindsightServiceError(
            f"hindsight_auth_failed_http_{status}",
            f"Hindsight Cloud rejected authentication (HTTP {status}). Check "
            "that the configured key is for the Hindsight Cloud memory API.",
        )
    if error.status == 404:
        return HindsightServiceError(
            "hindsight_http_404",
            "Hindsight Cloud returned HTTP 404. Check the memory API endpoint "
            "and customer memory bank.",
        )
    return HindsightServiceError(
        f"hindsight_http_{status}" if status else "hindsight_request_failed",
        f"Hindsight Cloud returned HTTP {status or 'unknown'}. Check the "
        "request format and Hindsight Cloud service status.",
    )


def _transport_error(error, operation):
    if isinstance(error, aiohttp.ClientResponseError):
        status = error.status
        code = f"hindsight_http_{status}"
        if status in (401, 403):
            message = (
                f"Hindsight Cloud rejected authentication (HTTP {status}) during "
                f"{operation}. Check that the key is for the Hindsight Cloud memory API."
            )
        elif status == 404:
            message = (
                f"Hindsight Cloud returned HTTP 404 during {operation}. Check "
                "the configured memory API endpoint and customer memory bank."
            )
        else:
            message = (
                f"Hindsight Cloud returned HTTP {status} during {operation}. "
                "Check the request format and Cloud service status."
            )
        current_app.logger.warning(
            "Hindsight request failed (operation=%s, code=%s)",
            operation,
            code,
        )
        return HindsightServiceError(code, message)

    error_number = getattr(getattr(error, "os_error", error), "errno", None)
    if isinstance(error, (TimeoutError, aiohttp.ServerTimeoutError)):
        code = "hindsight_timeout"
        detail = "request timed out"
    elif isinstance(error, aiohttp.ClientConnectorError):
        code = "hindsight_connection_error"
        detail = f"connection failed ({type(error).__name__}, errno={error_number})"
    else:
        code = "hindsight_transport_error"
        detail = f"network request failed ({type(error).__name__}, errno={error_number})"

    current_app.logger.warning(
        "Hindsight %s failed (code=%s)", operation, code
    )
    return HindsightServiceError(
        code,
        f"Hindsight Cloud {operation} {detail}. Check the configured endpoint "
        "and network; the MySQL ticket remains saved and can be retried.",
    )


def retain_ticket_memory(account_id, customer_id, ticket_id, content):
    operation = "bank creation"
    try:
        with _client() as client:
            bank_id = customer_bank_id(account_id, customer_id)
            client.create_bank(bank_id=bank_id)
            operation = "bank configuration"
            client.update_bank_config(
                bank_id,
                memory_defense={
                    "enabled": True,
                    "rules": [{"on": "sensitive_data", "action": "redact"}],
                },
            )
            operation = "ticket retain"
            client.retain(
                bank_id=bank_id,
                content=content,
                context=(
                    "Support ticket recorded by an agent. Customer statements and agent-entered "
                    "notes may be unverified; preserve their source and uncertainty."
                ),
                document_id=f"support-ticket-{ticket_id}",
                update_mode="replace",
                metadata={
                    "source": "support_ticket",
                    "ticket_id": str(ticket_id),
                },
            )
    except ApiException as error:
        raise _api_error(error) from error
    except (aiohttp.ClientError, TimeoutError, OSError) as error:
        raise _transport_error(error, operation) from error


def recall_customer_memories(account_id, customer_id, query):
    try:
        with _client() as client:
            response = client.recall(
                bank_id=customer_bank_id(account_id, customer_id),
                query=query,
                max_tokens=2000,
                budget="low",
            )
    except ApiException as error:
        raise _api_error(error) from error
    except (aiohttp.ClientError, TimeoutError, OSError) as error:
        raise _transport_error(error, "memory recall") from error

    return [
        {
            "text": item.text,
            "type": item.type,
            "context": item.context,
            "document_id": item.document_id,
        }
        for item in response.results or []
    ]
