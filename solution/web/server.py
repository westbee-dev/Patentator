"""HTTP-сервер (stdlib http.server) поверх прикладных контроллеров."""

from __future__ import annotations

import json
from dataclasses import asdict, is_dataclass
from datetime import date, datetime, timezone
from enum import Enum
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Optional
from urllib.parse import urlparse

from solution.application.controllers import AuthController, OfficerController, PatentController
from solution.application.services import (
    AuthService,
    PatentApplicationService,
    PatentOfficerService,
    RegisterProfileCommand,
)
from solution.domain.entities import (
    NewDocument,
    RegisterNdflPaymentCommand,
    ReportTypoCommand,
    SubmitApplicationCommand,
    SubmitRevisionCommand,
)
from solution.domain.enums import DocumentType
from solution.infrastructure.repository import PatentRepository

INDEX_HTML_PATH = Path(__file__).resolve().parent / "index.html"


def _to_jsonable(value: Any) -> Any:
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if is_dataclass(value):
        return {k: _to_jsonable(v) for k, v in asdict(value).items()}
    if isinstance(value, dict):
        return {k: _to_jsonable(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_to_jsonable(v) for v in value]
    return value


class PatentAppContext:
    """Сборка зависимостей приложения и контроллеров."""

    def __init__(self, db_path: str | Path):
        self.repo = PatentRepository(db_path)
        self.auth_service = AuthService(self.repo)
        self.app_service = PatentApplicationService(self.repo)
        self.officer_service = PatentOfficerService(self.repo)
        self.auth_controller = AuthController(self.auth_service)
        self.patent_controller = PatentController(self.auth_service, self.app_service, self.repo)
        self.officer_controller = OfficerController(self.auth_service, self.officer_service, self.repo)


def create_handler_class(ctx: PatentAppContext):
    class RequestHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:
            return

        def _send_json(self, status: int, payload: Any) -> None:
            body = json.dumps(_to_jsonable(payload), ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _read_json_body(self) -> dict:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            return json.loads(raw.decode("utf-8"))

        def _get_token(self) -> str:
            auth_header = self.headers.get("Authorization", "")
            if auth_header.startswith("Bearer "):
                return auth_header[7:].strip()
            return auth_header.strip()

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            try:
                if path == "/" or path == "/index.html":
                    html = INDEX_HTML_PATH.read_bytes()
                    self.send_response(HTTPStatus.OK)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(html)))
                    self.end_headers()
                    self.wfile.write(html)
                    return

                if path == "/api/divisions":
                    self._send_json(HTTPStatus.OK, ctx.patent_controller.list_divisions())
                    return

                token = self._get_token()
                if path == "/api/me":
                    auth_app = ctx.auth_service.require_applicant(token)
                    auth_off = ctx.auth_service.require_officer(token)
                    auth = auth_app if auth_app.is_success else auth_off
                    if not auth.is_success or auth.user_id is None:
                        self._send_json(HTTPStatus.UNAUTHORIZED, {"error": "Требуется вход"})
                        return
                    user = (
                        ctx.repo.find_applicant_by_id(auth.user_id)
                        or ctx.repo.find_officer_by_id(auth.user_id)
                    )
                    self._send_json(HTTPStatus.OK, user)
                    return

                if path == "/api/applicant/payments":
                    self._send_json(HTTPStatus.OK, ctx.patent_controller.get_applicant_payments(token))
                    return

                if path == "/api/applicant/applications":
                    self._send_json(HTTPStatus.OK, ctx.patent_controller.get_applicant_applications(token))
                    return

                if path == "/api/applicant/patents":
                    patents = ctx.patent_controller.get_applicant_patents(token)
                    details = [ctx.patent_controller.get_patent_details(token, p.id) for p in patents if p.id]
                    self._send_json(HTTPStatus.OK, details)
                    return

                if path == "/api/officer/queue":
                    self._send_json(HTTPStatus.OK, ctx.officer_controller.list_pending_applications(token))
                    return

                if path.startswith("/api/officer/applications/"):
                    app_id = int(path.rsplit("/", 1)[-1])
                    self._send_json(HTTPStatus.OK, ctx.officer_controller.get_application_card(token, app_id))
                    return

                if path == "/api/officer/typos":
                    self._send_json(HTTPStatus.OK, ctx.officer_controller.list_division_typos(token))
                    return

                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Маршрут не найден"})
            except PermissionError as exc:
                self._send_json(HTTPStatus.FORBIDDEN, {"error": str(exc)})
            except Exception as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})

        def do_POST(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            try:
                data = self._read_json_body()
                token = self._get_token()

                if path == "/api/auth/request-sms":
                    res = ctx.auth_controller.request_sms_code(data.get("phone", ""))
                    self._send_json(HTTPStatus.OK, res)
                    return

                if path == "/api/auth/register":
                    cmd = RegisterProfileCommand(
                        phone=data["phone"],
                        sms_code=data["sms_code"],
                        full_name=data["full_name"],
                        birth_date=date.fromisoformat(data["birth_date"]),
                        citizenship=data["citizenship"],
                        passport_series=data["passport_series"],
                        passport_number=data["passport_number"],
                        is_hqs=bool(data.get("is_hqs", False)),
                        is_hqs_family=bool(data.get("is_hqs_family", False)),
                        is_resettlement=bool(data.get("is_resettlement", False)),
                        is_resettlement_family=bool(data.get("is_resettlement_family", False)),
                        entry_date=date.fromisoformat(data["entry_date"]),
                        stay_address=data["stay_address"],
                    )
                    res = ctx.auth_controller.register(cmd)
                    self._send_json(HTTPStatus.OK if res.is_success else HTTPStatus.BAD_REQUEST, res)
                    return

                if path == "/api/auth/login":
                    res = ctx.auth_controller.login(data.get("phone", ""), data.get("sms_code", ""))
                    self._send_json(HTTPStatus.OK if res.is_success else HTTPStatus.BAD_REQUEST, res)
                    return

                if path == "/api/applicant/payments":
                    cmd = RegisterNdflPaymentCommand(
                        amount=float(data["amount"]),
                        paid_months_count=int(data.get("paid_months_count", 1)),
                        receipt_number=data["receipt_number"],
                        receipt_file_name=data["receipt_file_name"],
                        payment_date=datetime.now(timezone.utc),
                    )
                    res = ctx.patent_controller.register_ndfl_payment(token, cmd)
                    self._send_json(HTTPStatus.OK if res.is_success else HTTPStatus.BAD_REQUEST, res)
                    return

                if path == "/api/applicant/applications":
                    docs = [
                        NewDocument(doc_type=DocumentType(d["doc_type"]), file_name=d["file_name"])
                        for d in data.get("documents", [])
                    ]
                    cmd = SubmitApplicationCommand(
                        payment_id=int(data["payment_id"]),
                        division_id=int(data["division_id"]),
                        division_type="",
                        division_address="",
                        entry_date=date.fromisoformat(data["entry_date"]),
                        stay_address=data["stay_address"],
                        passport_series=data["passport_series"],
                        passport_number=data["passport_number"],
                        documents=docs,
                    )
                    res = ctx.patent_controller.submit_application(token, cmd)
                    self._send_json(HTTPStatus.OK if res.is_success else HTTPStatus.BAD_REQUEST, res)
                    return

                if path == "/api/applicant/revisions":
                    docs = [
                        NewDocument(doc_type=DocumentType(d["doc_type"]), file_name=d["file_name"])
                        for d in data.get("new_documents", [])
                    ]
                    cmd = SubmitRevisionCommand(
                        application_id=int(data["application_id"]),
                        revision_request_id=int(data["revision_request_id"]),
                        updated_division_id=int(data["updated_division_id"]),
                        updated_division_type="",
                        updated_division_address="",
                        updated_entry_date=date.fromisoformat(data["updated_entry_date"]),
                        updated_stay_address=data["updated_stay_address"],
                        updated_passport_series=data["updated_passport_series"],
                        updated_passport_number=data["updated_passport_number"],
                        applicant_comment=data.get("applicant_comment", ""),
                        new_documents=docs,
                    )
                    res = ctx.patent_controller.submit_revision(token, cmd)
                    self._send_json(HTTPStatus.OK if res.is_success else HTTPStatus.BAD_REQUEST, res)
                    return

                if path == "/api/applicant/typos":
                    cmd = ReportTypoCommand(
                        patent_id=int(data["patent_id"]),
                        field_name=data["field_name"],
                        expected_value=data["expected_value"],
                        typo_description=data.get("typo_description", ""),
                    )
                    res = ctx.patent_controller.report_typo(token, cmd)
                    self._send_json(HTTPStatus.OK if res.is_success else HTTPStatus.BAD_REQUEST, res)
                    return

                if path == "/api/officer/start-review":
                    res = ctx.officer_controller.start_review(token, int(data["application_id"]))
                    self._send_json(HTTPStatus.OK if res.is_success else HTTPStatus.BAD_REQUEST, res)
                    return

                if path == "/api/officer/request-revision":
                    res = ctx.officer_controller.request_revision(
                        token, int(data["application_id"]), data.get("instructions", "")
                    )
                    self._send_json(HTTPStatus.OK if res.is_success else HTTPStatus.BAD_REQUEST, res)
                    return

                if path == "/api/officer/approve":
                    res = ctx.officer_controller.approve_application(token, int(data["application_id"]))
                    self._send_json(HTTPStatus.OK if res.is_success else HTTPStatus.BAD_REQUEST, res)
                    return

                if path == "/api/officer/reject":
                    res = ctx.officer_controller.reject_application(
                        token, int(data["application_id"]), data.get("reason", "")
                    )
                    self._send_json(HTTPStatus.OK if res.is_success else HTTPStatus.BAD_REQUEST, res)
                    return

                if path == "/api/officer/pickup":
                    res = ctx.officer_controller.record_patent_pickup(
                        token,
                        int(data["patent_id"]),
                        bool(data.get("is_verified_by_applicant", True)),
                        bool(data.get("is_data_correct", True)),
                    )
                    self._send_json(HTTPStatus.OK if res.is_success else HTTPStatus.BAD_REQUEST, res)
                    return

                if path == "/api/officer/resolve-typo":
                    res = ctx.officer_controller.resolve_typo_request(
                        token,
                        int(data["typo_id"]),
                        bool(data.get("is_approved", True)),
                        data.get("comment", ""),
                    )
                    self._send_json(HTTPStatus.OK if res.is_success else HTTPStatus.BAD_REQUEST, res)
                    return

                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Маршрут не найден"})
            except Exception as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})

    return RequestHandler


def run_server(host: str = "127.0.0.1", port: int = 8000, db_path: str | Path = "solution/data/patentator.db") -> None:
    ctx = PatentAppContext(db_path)
    handler = create_handler_class(ctx)
    server = ThreadingHTTPServer((host, port), handler)
    print(f"Сервер ПИС (Тема №6: Патент) запущен: http://{host}:{port}")
    print(f"База данных SQLite: {Path(db_path).resolve()}")
    print("Демо-инспекторы для входа (SMS-код: 123456):")
    print("  1) +79001110001 — ОВМ УМВД по г. Тюмени")
    print("  2) +79001110002 — Филиал ФГУП «ПВС» МВД России")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nОстановка сервера...")
    finally:
        server.server_close()
        ctx.repo.close()
