"""The calls to the Automatio API. Nothing of Odoo is used here."""

import requests

API = "https://automatio.ai/api/v1"
TIMEOUT = 25
ENDED = ("completed", "failed", "cancelled", "awaiting_input")


class AutomatioError(Exception):
    """A refusal, in words a person can act on. `unsure`: the call may have arrived."""

    def __init__(self, message, unsure=False):
        super().__init__(message)
        self.unsure = unsure


def _words(status, body):
    remedy = body.get("remedy")
    action = remedy.get("action") if isinstance(remedy, dict) else None
    words = [body.get("error") or "Automatio answered with error %s." % status, action]
    return " ".join(word for word in words if isinstance(word, str) and word)


def _call(method, path, api_key, body=None):
    try:
        response = requests.request(
            method,
            API + path,
            json=body,
            headers={"Authorization": "Bearer %s" % api_key},
            timeout=TIMEOUT,
        )
    except requests.RequestException as error:
        raise AutomatioError("Automatio could not be reached.", unsure=True) from error
    try:
        answer = response.json()
    except ValueError:
        answer = {}
    if not isinstance(answer, dict):
        answer = {}
    if response.ok and answer:
        return answer
    unsure = response.ok or response.status_code >= 500 or response.status_code == 429
    raise AutomatioError(_words(response.status_code, answer), unsure=unsure)


def check_key(api_key):
    """Free. Raises when the key is refused."""
    return _call("GET", "/me", api_key)


def start_task(api_key, goal, idempotency_key):
    """The same key again gives the same task, so a repeat is never paid twice."""
    answer = _call("POST", "/agent", api_key, {"goal": goal, "idempotencyKey": idempotency_key})
    if not answer.get("jobId"):
        raise AutomatioError("Automatio gave no task number.", unsure=True)
    return answer["jobId"]


def read_task(api_key, job_id):
    return _call("GET", "/agent/%s" % requests.utils.quote(job_id, safe=""), api_key)
