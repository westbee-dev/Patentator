"""Контроллеры прикладного уровня (AuthController, PatentController, OfficerController)."""

from __future__ import annotations

from dataclasses import asdict
from datetime import date, datetime
from typing import Any, Dict, List

from solution.application.services import (
    ApplicationCardView,
    ApplicationSummaryView,
    AuthResult,
    AuthService,
    DecisionResult,
    PatentApplicationService,
    PatentDetailsView,
    PatentOfficerService,
    PaymentRegistrationResult,
    RegisterProfileCommand,
    ReviewResult,
    SmsRequestResult,
    SubmitResult,
    TypoResult,
)
from solution.domain.entities import (
    Division,
    NdflPayment,
    Patent,
    PatentApplication,
    RegisterNdflPaymentCommand,
    ReportTypoCommand,
    StatusHistory,
    SubmitApplicationCommand,
    SubmitRevisionCommand,
    TypoCorrectionRequest,
)
from solution.infrastructure.repository import PatentRepository


class AuthController:
    """Входная точка регистрации и авторизации по номеру телефона и SMS."""

    def __init__(self, auth_service: AuthService):
        self.auth_service = auth_service

    def request_sms_code(self, phone: str) -> SmsRequestResult:
        return self.auth_service.request_sms_code(phone)

    def register(self, command: RegisterProfileCommand) -> AuthResult:
        return self.auth_service.register(command)

    def login(self, phone: str, sms_code: str) -> AuthResult:
        return self.auth_service.login(phone, sms_code)


class PatentController:
    """Прикладной контроллер операций заявителя."""

    def __init__(
        self,
        auth_service: AuthService,
        app_service: PatentApplicationService,
        repo: PatentRepository,
    ):
        self.auth_service = auth_service
        self.app_service = app_service
        self.repo = repo

    def list_divisions(self) -> List[Division]:
        return self.repo.list_divisions()

    def register_ndfl_payment(
        self,
        session_token: str,
        command: RegisterNdflPaymentCommand,
    ) -> PaymentRegistrationResult:
        auth = self.auth_service.require_applicant(session_token)
        if not auth.is_success or auth.user_id is None:
            return PaymentRegistrationResult(is_success=False, error_message=auth.error_message)
        return self.app_service.register_ndfl_payment(auth.user_id, command)

    def get_applicant_payments(self, session_token: str) -> List[NdflPayment]:
        auth = self.auth_service.require_applicant(session_token)
        if not auth.is_success or auth.user_id is None:
            raise PermissionError(auth.error_message)
        return self.repo.get_payments_by_applicant_id(auth.user_id)

    def submit_application(
        self,
        session_token: str,
        command: SubmitApplicationCommand,
        current_date: date | None = None,
    ) -> SubmitResult:
        auth = self.auth_service.require_applicant(session_token)
        if not auth.is_success or auth.user_id is None:
            return SubmitResult(is_success=False, error_message=auth.error_message)
        return self.app_service.submit(auth.user_id, command, current_date=current_date)

    def submit_revision(
        self,
        session_token: str,
        command: SubmitRevisionCommand,
        current_date: date | None = None,
    ) -> SubmitResult:
        auth = self.auth_service.require_applicant(session_token)
        if not auth.is_success or auth.user_id is None:
            return SubmitResult(is_success=False, error_message=auth.error_message)
        return self.app_service.submit_revision(auth.user_id, command, current_date=current_date)

    def get_applicant_applications(self, session_token: str) -> List[Dict[str, Any]]:
        auth = self.auth_service.require_applicant(session_token)
        if not auth.is_success or auth.user_id is None:
            raise PermissionError(auth.error_message)
        apps = self.repo.get_applications_by_applicant_id(auth.user_id)
        items: List[Dict[str, Any]] = []
        for app in apps:
            items.append(
                {
                    "application": app,
                    "documents": self.repo.get_documents_by_app_id(app.id),  # type: ignore[arg-type]
                    "history": self.repo.get_history_by_app_id(app.id),  # type: ignore[arg-type]
                    "revision_requests": self.repo.get_revision_requests_by_app_id(app.id),  # type: ignore[arg-type]
                    "patent": self.repo.get_patent_by_application_id(app.id),  # type: ignore[arg-type]
                }
            )
        return items

    def get_application_history(self, session_token: str, app_id: int) -> List[StatusHistory]:
        auth = self.auth_service.require_applicant(session_token)
        if not auth.is_success or auth.user_id is None:
            raise PermissionError(auth.error_message)
        app = self.repo.get_by_id(app_id)
        if app is None or app.applicant_id != auth.user_id:
            raise PermissionError("Заявление не найдено или недоступно.")
        return self.repo.get_history_by_app_id(app_id)

    def get_applicant_patents(self, session_token: str) -> List[Patent]:
        auth = self.auth_service.require_applicant(session_token)
        if not auth.is_success or auth.user_id is None:
            raise PermissionError(auth.error_message)
        return self.repo.get_patents_by_applicant_id(auth.user_id)

    def get_patent_details(self, session_token: str, patent_id: int) -> PatentDetailsView:
        auth = self.auth_service.require_applicant(session_token)
        if not auth.is_success or auth.user_id is None:
            raise PermissionError(auth.error_message)
        patent = self.repo.get_patent_by_id(patent_id)
        if patent is None or patent.applicant_id != auth.user_id:
            raise PermissionError("Патент не найден или недоступен.")
        typos = self.repo.get_typos_by_patent_id(patent_id)
        return PatentDetailsView(patent=patent, can_report_typo=True, typo_requests=typos)

    def report_typo(self, session_token: str, command: ReportTypoCommand) -> TypoResult:
        auth = self.auth_service.require_applicant(session_token)
        if not auth.is_success or auth.user_id is None:
            return TypoResult(is_success=False, message=auth.error_message)
        return self.app_service.report_typo(auth.user_id, command)


class OfficerController:
    """Прикладной контроллер сотрудника МВД / ПВС МВД."""

    def __init__(
        self,
        auth_service: AuthService,
        officer_service: PatentOfficerService,
        repo: PatentRepository,
    ):
        self.auth_service = auth_service
        self.officer_service = officer_service
        self.repo = repo

    def list_pending_applications(self, session_token: str) -> List[ApplicationSummaryView]:
        auth = self.auth_service.require_officer(session_token)
        if not auth.is_success or auth.user_id is None:
            raise PermissionError(auth.error_message)
        return self.officer_service.get_pending_queue(auth.user_id)

    def get_application_card(self, session_token: str, app_id: int) -> ApplicationCardView:
        auth = self.auth_service.require_officer(session_token)
        if not auth.is_success or auth.user_id is None:
            raise PermissionError(auth.error_message)
        card = self.officer_service.get_application_details(auth.user_id, app_id)
        if card is None:
            raise PermissionError("Заявление не найдено в вашем подразделении.")
        return card

    def start_review(self, session_token: str, app_id: int) -> ReviewResult:
        auth = self.auth_service.require_officer(session_token)
        if not auth.is_success or auth.user_id is None:
            return ReviewResult(is_success=False, message=auth.error_message)
        return self.officer_service.start_review(auth.user_id, app_id)

    def request_revision(self, session_token: str, app_id: int, instructions: str) -> ReviewResult:
        auth = self.auth_service.require_officer(session_token)
        if not auth.is_success or auth.user_id is None:
            return ReviewResult(is_success=False, message=auth.error_message)
        return self.officer_service.request_revision(auth.user_id, app_id, instructions)

    def approve_application(
        self,
        session_token: str,
        app_id: int,
        current_date: date | None = None,
    ) -> DecisionResult:
        auth = self.auth_service.require_officer(session_token)
        if not auth.is_success or auth.user_id is None:
            return DecisionResult(is_success=False, message=auth.error_message)
        return self.officer_service.approve(auth.user_id, app_id, current_date=current_date)

    def reject_application(self, session_token: str, app_id: int, reason: str) -> DecisionResult:
        auth = self.auth_service.require_officer(session_token)
        if not auth.is_success or auth.user_id is None:
            return DecisionResult(is_success=False, message=auth.error_message)
        return self.officer_service.reject(auth.user_id, app_id, reason)

    def record_patent_pickup(
        self,
        session_token: str,
        patent_id: int,
        is_verified_by_applicant: bool,
        is_data_correct: bool,
    ) -> DecisionResult:
        auth = self.auth_service.require_officer(session_token)
        if not auth.is_success or auth.user_id is None:
            return DecisionResult(is_success=False, message=auth.error_message)
        return self.officer_service.record_patent_pickup(
            auth.user_id, patent_id, is_verified_by_applicant, is_data_correct
        )

    def list_division_typos(self, session_token: str) -> List[TypoCorrectionRequest]:
        auth = self.auth_service.require_officer(session_token)
        if not auth.is_success or auth.user_id is None:
            raise PermissionError(auth.error_message)
        officer = self.repo.find_officer_by_id(auth.user_id)
        if officer is None or officer.division_id is None:
            raise PermissionError("Инспектор не привязан к подразделению.")
        return self.repo.get_open_typos_by_division(officer.division_id)

    def resolve_typo_request(
        self,
        session_token: str,
        typo_id: int,
        is_approved: bool,
        comment: str,
    ) -> TypoResult:
        auth = self.auth_service.require_officer(session_token)
        if not auth.is_success or auth.user_id is None:
            return TypoResult(is_success=False, message=auth.error_message)
        return self.officer_service.resolve_typo(auth.user_id, typo_id, is_approved, comment)
