"""Сервисный слой: аутентификация, сценарии заявителя и сценарии сотрудника МВД."""

from __future__ import annotations

import hashlib
import secrets
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from typing import List, Optional

from solution.domain.entities import (
    ApplicationDocument,
    ChangeBundle,
    NdflPayment,
    Patent,
    PatentApplication,
    RegisterNdflPaymentCommand,
    ReportTypoCommand,
    RevisionRequest,
    Session,
    SmsConfirmation,
    StatusHistory,
    SubmitApplicationCommand,
    SubmitRevisionCommand,
    TypoCorrectionRequest,
    User,
)
from solution.domain.enums import ApplicationStatus, Role, TypoRequestStatus
from solution.domain.policy import ApplicationValidator, PatentRulesPolicy
from solution.infrastructure.repository import PatentRepository, PaymentGatewayClient

DEMO_SMS_CODE = "123456"


@dataclass
class RegisterProfileCommand:
    phone: str
    sms_code: str
    full_name: str
    birth_date: date
    citizenship: str
    passport_series: str
    passport_number: str
    is_hqs: bool
    is_hqs_family: bool
    is_resettlement: bool
    is_resettlement_family: bool
    entry_date: date
    stay_address: str


@dataclass
class SmsRequestResult:
    is_success: bool
    message: str


@dataclass
class AuthResult:
    is_success: bool
    user_id: Optional[int] = None
    role: Optional[Role] = None
    session_token: str = ""
    error_message: str = ""


@dataclass
class PaymentRegistrationResult:
    is_success: bool
    payment_id: Optional[int] = None
    payment_status: str = ""
    error_message: str = ""


@dataclass
class SubmitResult:
    is_success: bool
    application_id: Optional[int] = None
    due_date: Optional[date] = None
    status: str = ""
    is_overdue: bool = False
    error_message: str = ""


@dataclass
class ReviewResult:
    is_success: bool
    new_status: str = ""
    message: str = ""


@dataclass
class DecisionResult:
    is_success: bool
    patent_id: Optional[int] = None
    status: str = ""
    message: str = ""


@dataclass
class TypoResult:
    is_success: bool
    typo_id: Optional[int] = None
    message: str = ""


@dataclass
class ApplicationSummaryView:
    application_id: int
    applicant_full_name: str
    citizenship: str
    entry_date: date
    submission_deadline: date
    is_overdue: bool
    status: str
    submitted_at: datetime


@dataclass
class ApplicationCardView:
    application: PatentApplication
    applicant_profile: User
    payment: NdflPayment
    documents: List[ApplicationDocument] = field(default_factory=list)
    history: List[StatusHistory] = field(default_factory=list)
    revision_requests: List[RevisionRequest] = field(default_factory=list)
    patent: Optional[Patent] = None


@dataclass
class PatentDetailsView:
    patent: Patent
    can_report_typo: bool
    typo_requests: List[TypoCorrectionRequest] = field(default_factory=list)


def _hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


class AuthService:
    """Регистрация, вход по номеру телефона и SMS-коду 123456, контроль сессий и ролей."""

    def __init__(self, repo: PatentRepository):
        self.repo = repo

    @staticmethod
    def _normalize_phone(phone: str) -> str:
        return phone.strip().replace(" ", "").replace("-", "")

    def request_sms_code(self, phone: str) -> SmsRequestResult:
        normalized = self._normalize_phone(phone)
        if not normalized:
            return SmsRequestResult(is_success=False, message="Укажите номер телефона.")
        now = datetime.now(timezone.utc)
        existing_user = self.repo.find_user_by_phone(normalized)
        sms = SmsConfirmation(
            id=None,
            user_id=existing_user.id if existing_user else None,
            phone=normalized,
            code=DEMO_SMS_CODE,
            is_confirmed=False,
            created_at=now,
            expires_at=now + timedelta(minutes=10),
        )
        self.repo.save_sms_confirmation(sms)
        return SmsRequestResult(
            is_success=True,
            message=f"SMS-код подтверждения отправлен на номер {normalized} (учебный код: {DEMO_SMS_CODE}).",
        )

    def _verify_sms(self, phone: str, sms_code: str) -> bool:
        now = datetime.now(timezone.utc)
        latest = self.repo.get_latest_sms_for_phone(phone)
        if latest is not None and latest.verify(sms_code.strip(), now):
            self.repo.save_sms_confirmation(latest)
            return True
        if sms_code.strip() == DEMO_SMS_CODE:
            sms = SmsConfirmation(
                id=None,
                user_id=None,
                phone=phone,
                code=DEMO_SMS_CODE,
                is_confirmed=True,
                created_at=now,
                expires_at=now + timedelta(minutes=10),
            )
            self.repo.save_sms_confirmation(sms)
            return True
        return False

    def _issue_session(self, user: User) -> AuthResult:
        raw_token = secrets.token_urlsafe(24)
        now = datetime.now(timezone.utc)
        session = Session(
            token_hash=_hash_token(raw_token),
            user_id=user.id if user.id is not None else 0,
            role=user.role,
            expires_at=now + timedelta(hours=12),
        )
        self.repo.save_session(session)
        return AuthResult(
            is_success=True,
            user_id=user.id,
            role=user.role,
            session_token=raw_token,
        )

    def register(self, command: RegisterProfileCommand) -> AuthResult:
        phone = self._normalize_phone(command.phone)
        if not phone:
            return AuthResult(is_success=False, error_message="Укажите номер телефона.")
        if self.repo.find_user_by_phone(phone) is not None:
            return AuthResult(is_success=False, error_message="Пользователь с таким телефоном уже зарегистрирован.")
        if not self._verify_sms(phone, command.sms_code):
            return AuthResult(is_success=False, error_message="Неверный или просроченный SMS-код.")
        if not command.full_name.strip() or not command.citizenship.strip():
            return AuthResult(is_success=False, error_message="Заполните ФИО и гражданство.")

        now = datetime.now(timezone.utc)
        user = User(
            id=None,
            phone=phone,
            role=Role.APPLICANT,
            division_id=None,
            full_name=command.full_name.strip(),
            birth_date=command.birth_date,
            citizenship=command.citizenship.strip(),
            passport_series=command.passport_series.strip(),
            passport_number=command.passport_number.strip(),
            is_hqs=command.is_hqs,
            is_hqs_family=command.is_hqs_family,
            is_resettlement=command.is_resettlement,
            is_resettlement_family=command.is_resettlement_family,
            entry_date=command.entry_date,
            stay_address=command.stay_address.strip(),
            registered_at=now,
        )
        saved = self.repo.save_user(user)
        return self._issue_session(saved)

    def login(self, phone: str, sms_code: str) -> AuthResult:
        normalized = self._normalize_phone(phone)
        user = self.repo.find_user_by_phone(normalized)
        if user is None:
            return AuthResult(is_success=False, error_message="Пользователь с таким номером не найден. Сначала зарегистрируйтесь.")
        if not self._verify_sms(normalized, sms_code):
            return AuthResult(is_success=False, error_message="Неверный или просроченный SMS-код.")
        return self._issue_session(user)

    def require_role(self, session_token: str, expected_role: Role) -> AuthResult:
        if not session_token:
            return AuthResult(is_success=False, error_message="Требуется авторизация.")
        session = self.repo.get_session(_hash_token(session_token))
        if session is None or not session.is_valid(datetime.now(timezone.utc)):
            return AuthResult(is_success=False, error_message="Сеанс недействителен или истёк.")
        if session.role != expected_role:
            return AuthResult(is_success=False, error_message="Недостаточно прав для выполнения операции.")
        return AuthResult(is_success=True, user_id=session.user_id, role=session.role, session_token=session_token)

    def require_applicant(self, session_token: str) -> AuthResult:
        return self.require_role(session_token, Role.APPLICANT)

    def require_officer(self, session_token: str) -> AuthResult:
        return self.require_role(session_token, Role.OFFICER)


class PatentApplicationService:
    """Сценарии заявителя: оплата НДФЛ, подача заявления, доработка, запросы об опечатках."""

    def __init__(self, repo: PatentRepository):
        self.repo = repo

    def register_ndfl_payment(
        self,
        applicant_id: int,
        command: RegisterNdflPaymentCommand,
    ) -> PaymentRegistrationResult:
        profile = self.repo.find_applicant_by_id(applicant_id)
        if profile is None:
            return PaymentRegistrationResult(is_success=False, error_message="Профиль заявителя не найден.")

        eligibility = PatentRulesPolicy.check_eligibility(profile)
        if not eligibility.is_applicable:
            return PaymentRegistrationResult(is_success=False, error_message=eligibility.refusal_reason)

        validation = ApplicationValidator.validate_payment_receipt(command)
        if not validation.is_valid:
            return PaymentRegistrationResult(is_success=False, error_message="; ".join(validation.field_errors))

        if not PaymentGatewayClient.verify_receipt(command.receipt_number, command.amount):
            return PaymentRegistrationResult(is_success=False, error_message="Платёжный шлюз не подтвердил квитанцию.")

        try:
            payment = NdflPayment.create_confirmed(
                applicant_id=applicant_id,
                command=command,
                receipt_file_url=f"/receipts/{command.receipt_file_name.strip()}",
            )
            saved = self.repo.save_ndfl_payment(payment)
        except Exception as exc:
            return PaymentRegistrationResult(
                is_success=False,
                error_message=f"Не удалось зарегистрировать платёж (возможно, номер квитанции уже использован): {exc}",
            )

        return PaymentRegistrationResult(
            is_success=True,
            payment_id=saved.id,
            payment_status=saved.payment_status.value,
        )

    def submit(
        self,
        applicant_id: int,
        command: SubmitApplicationCommand,
        current_date: Optional[date] = None,
    ) -> SubmitResult:
        profile = self.repo.find_applicant_by_id(applicant_id)
        if profile is None:
            return SubmitResult(is_success=False, error_message="Профиль заявителя не найден.")

        eligibility = PatentRulesPolicy.check_eligibility(profile)
        if not eligibility.is_applicable:
            return SubmitResult(is_success=False, error_message=eligibility.refusal_reason)

        payment = self.repo.find_usable_ndfl_payment(command.payment_id, applicant_id)
        if payment is None:
            return SubmitResult(
                is_success=False,
                error_message="Требуется свободный подтверждённый авансовый платёж НДФЛ, принадлежащий заявителю.",
            )

        division = self.repo.find_division_by_id(command.division_id)
        if division is None:
            return SubmitResult(is_success=False, error_message="Выбранное подразделение МВД/ПВС не найдено.")
        command.division_type = division.division_type
        command.division_address = division.address

        validation = ApplicationValidator.validate(command)
        if not validation.is_valid:
            return SubmitResult(is_success=False, error_message="; ".join(validation.field_errors))

        today = current_date or date.today()
        deadline_info = PatentRulesPolicy.calculate_deadline(command.entry_date, today)
        now = datetime.now(timezone.utc)
        bundle = PatentApplication.create_submitted(
            applicant_id=applicant_id,
            command=command,
            ndfl_payment=payment,
            deadline_info=deadline_info,
            now=now,
        )
        app_id = self.repo.save_bundle(bundle)
        return SubmitResult(
            is_success=True,
            application_id=app_id,
            due_date=deadline_info.due_date,
            status=bundle.application.current_status.value,
            is_overdue=deadline_info.is_overdue,
        )

    def submit_revision(
        self,
        applicant_id: int,
        command: SubmitRevisionCommand,
        current_date: Optional[date] = None,
    ) -> SubmitResult:
        app = self.repo.get_by_id(command.application_id)
        if app is None or app.applicant_id != applicant_id:
            return SubmitResult(is_success=False, error_message="Заявление не найдено или недоступно.")
        if app.current_status != ApplicationStatus.NEEDS_REVISION:
            return SubmitResult(is_success=False, error_message="Заявление не находится в статусе доработки.")

        division = self.repo.find_division_by_id(command.updated_division_id)
        if division is None:
            return SubmitResult(is_success=False, error_message="Указанное подразделение не найдено.")
        command.updated_division_type = division.division_type
        command.updated_division_address = division.address

        validation = ApplicationValidator.validate_revision(command)
        if not validation.is_valid:
            return SubmitResult(is_success=False, error_message="; ".join(validation.field_errors))

        revisions = self.repo.get_revision_requests_by_app_id(app.id)  # type: ignore[arg-type]
        target_revision = next(
            (r for r in revisions if r.id == command.revision_request_id and not r.is_resolved),
            next((r for r in revisions if not r.is_resolved), None),
        )
        if target_revision is None:
            return SubmitResult(is_success=False, error_message="Открытый запрос на доработку не найден.")

        today = current_date or date.today()
        deadline_info = PatentRulesPolicy.calculate_deadline(command.updated_entry_date, today)
        bundle = app.resubmit_with_revision(
            revision_request=target_revision,
            command=command,
            deadline_info=deadline_info,
            now=datetime.now(timezone.utc),
        )
        self.repo.save_bundle(bundle)
        return SubmitResult(
            is_success=True,
            application_id=app.id,
            due_date=app.submission_deadline,
            status=app.current_status.value,
            is_overdue=app.is_overdue,
        )

    def report_typo(self, applicant_id: int, command: ReportTypoCommand) -> TypoResult:
        patent = self.repo.get_patent_by_id(command.patent_id)
        if patent is None or patent.applicant_id != applicant_id:
            return TypoResult(is_success=False, message="Патент не найден или недоступен.")

        allowed = {
            "full_name": patent.full_name,
            "birth_date": patent.birth_date.isoformat(),
            "citizenship": patent.citizenship,
            "passport_data": patent.passport_data,
            "territory": patent.territory,
        }
        if command.field_name not in allowed:
            return TypoResult(is_success=False, message="Указанное поле не поддерживается для исправления.")
        if not command.expected_value.strip():
            return TypoResult(is_success=False, message="Укажите корректное (ожидаемое) значение поля.")

        req = TypoCorrectionRequest(
            id=None,
            patent_id=patent.id if patent.id is not None else 0,
            applicant_id=applicant_id,
            officer_id=None,
            field_name=command.field_name,
            current_value=allowed[command.field_name],
            expected_value=command.expected_value.strip(),
            typo_description=command.typo_description.strip(),
            status=TypoRequestStatus.NEW,
            officer_response="",
            created_at=datetime.now(timezone.utc),
        )
        saved = self.repo.save_typo_request(req)
        return TypoResult(is_success=True, typo_id=saved.id, message="Запрос на исправление опечатки зарегистрирован.")


class PatentOfficerService:
    """Сценарии сотрудника МВД/ПВС: очередь подразделения, проверка, решения и очная выдача."""

    def __init__(self, repo: PatentRepository):
        self.repo = repo

    def _require_officer_division(self, officer_id: int) -> User:
        officer = self.repo.find_officer_by_id(officer_id)
        if officer is None or officer.division_id is None:
            raise PermissionError("Профиль инспектора не найден или не привязан к подразделению.")
        return officer

    def get_pending_queue(self, officer_id: int) -> List[ApplicationSummaryView]:
        officer = self._require_officer_division(officer_id)
        apps = self.repo.get_pending_queue_by_division(officer.division_id)  # type: ignore[arg-type]
        views: List[ApplicationSummaryView] = []
        for app in apps:
            applicant = self.repo.find_applicant_by_id(app.applicant_id)
            views.append(
                ApplicationSummaryView(
                    application_id=app.id if app.id is not None else 0,
                    applicant_full_name=applicant.full_name if applicant else f"Заявитель #{app.applicant_id}",
                    citizenship=applicant.citizenship if applicant else "",
                    entry_date=app.entry_date,
                    submission_deadline=app.submission_deadline,
                    is_overdue=app.is_overdue,
                    status=app.current_status.value,
                    submitted_at=app.submitted_at,
                )
            )
        return views

    def get_application_details(self, officer_id: int, app_id: int) -> Optional[ApplicationCardView]:
        officer = self._require_officer_division(officer_id)
        app = self.repo.get_by_id(app_id)
        if app is None or app.division_id != officer.division_id:
            return None
        applicant = self.repo.find_applicant_by_id(app.applicant_id)
        payment = self.repo.find_payment_by_id(app.ndfl_payment_id)
        if applicant is None or payment is None:
            return None
        return ApplicationCardView(
            application=app,
            applicant_profile=applicant,
            payment=payment,
            documents=self.repo.get_documents_by_app_id(app_id),
            history=self.repo.get_history_by_app_id(app_id),
            revision_requests=self.repo.get_revision_requests_by_app_id(app_id),
            patent=self.repo.get_patent_by_application_id(app_id),
        )

    def start_review(self, officer_id: int, app_id: int) -> ReviewResult:
        officer = self._require_officer_division(officer_id)
        app = self.repo.get_by_id(app_id)
        if app is None or app.division_id != officer.division_id:
            return ReviewResult(is_success=False, message="Заявление не найдено в очереди вашего подразделения.")
        try:
            bundle = app.start_review(officer_id, datetime.now(timezone.utc))
            self.repo.save_bundle(bundle)
            return ReviewResult(is_success=True, new_status=app.current_status.value, message="Заявление взято в работу.")
        except ValueError as exc:
            return ReviewResult(is_success=False, message=str(exc))

    def request_revision(self, officer_id: int, app_id: int, instructions: str) -> ReviewResult:
        officer = self._require_officer_division(officer_id)
        app = self.repo.get_by_id(app_id)
        if app is None or app.division_id != officer.division_id:
            return ReviewResult(is_success=False, message="Заявление не найдено в очереди вашего подразделения.")
        if not instructions.strip():
            return ReviewResult(is_success=False, message="Укажите комментарий со списком замечаний для доработки.")
        try:
            bundle = app.request_revision(officer_id, instructions, datetime.now(timezone.utc))
            self.repo.save_bundle(bundle)
            return ReviewResult(
                is_success=True,
                new_status=app.current_status.value,
                message="Заявление возвращено заявителю на доработку.",
            )
        except ValueError as exc:
            return ReviewResult(is_success=False, message=str(exc))

    def approve(self, officer_id: int, app_id: int, current_date: Optional[date] = None) -> DecisionResult:
        officer = self._require_officer_division(officer_id)
        app = self.repo.get_by_id(app_id)
        if app is None or app.division_id != officer.division_id:
            return DecisionResult(is_success=False, message="Заявление не найдено в очереди вашего подразделения.")
        applicant = self.repo.find_applicant_by_id(app.applicant_id)
        if applicant is None:
            return DecisionResult(is_success=False, message="Профиль заявителя не найден.")

        issue_date = current_date or date.today()
        pickup_deadline = PatentRulesPolicy.calculate_patent_pickup_deadline(app.entry_date)
        patent = Patent(
            id=None,
            application_id=app.id if app.id is not None else 0,
            applicant_id=applicant.id if applicant.id is not None else 0,
            issued_officer_id=officer_id,
            series="72",
            number=f"{1000000 + (app.id or 0):07d}",
            full_name=applicant.full_name,
            birth_date=applicant.birth_date,
            citizenship=applicant.citizenship,
            passport_data=f"{app.passport_series} {app.passport_number}",
            territory="Тюменская область",
            issue_date=issue_date,
            pickup_deadline=pickup_deadline,
        )
        try:
            bundle = app.approve(officer_id, patent, datetime.now(timezone.utc))
            self.repo.save_bundle(bundle)
            return DecisionResult(
                is_success=True,
                patent_id=patent.id,
                status=app.current_status.value,
                message=f"Одобрено. Сформирован патент {patent.series} {patent.number}, срок явки до {pickup_deadline}.",
            )
        except ValueError as exc:
            return DecisionResult(is_success=False, message=str(exc))

    def reject(self, officer_id: int, app_id: int, reason: str) -> DecisionResult:
        officer = self._require_officer_division(officer_id)
        app = self.repo.get_by_id(app_id)
        if app is None or app.division_id != officer.division_id:
            return DecisionResult(is_success=False, message="Заявление не найдено в очереди вашего подразделения.")
        if not reason.strip():
            return DecisionResult(is_success=False, message="Укажите мотивированную причину отказа.")
        payment = self.repo.find_payment_by_id(app.ndfl_payment_id)
        if payment is None:
            return DecisionResult(is_success=False, message="Связанный платёж НДФЛ не найден.")
        try:
            bundle = app.reject(officer_id, reason, payment, datetime.now(timezone.utc))
            self.repo.save_bundle(bundle)
            return DecisionResult(
                is_success=True,
                status=app.current_status.value,
                message="По заявлению вынесен отказ. Блокировка платежа НДФЛ снята для повторной подачи.",
            )
        except ValueError as exc:
            return DecisionResult(is_success=False, message=str(exc))

    def record_patent_pickup(
        self,
        officer_id: int,
        patent_id: int,
        is_verified_by_applicant: bool,
        is_data_correct: bool,
    ) -> DecisionResult:
        officer = self._require_officer_division(officer_id)
        patent = self.repo.get_patent_by_id(patent_id)
        if patent is None:
            return DecisionResult(is_success=False, message="Патент не найден.")
        app = self.repo.get_by_id(patent.application_id)
        if app is None or app.division_id != officer.division_id:
            return DecisionResult(is_success=False, message="Патент относится к другому подразделению.")

        now = datetime.now(timezone.utc)
        patent.record_pickup(officer_id, is_verified_by_applicant, is_data_correct, now)
        self.repo.save_patent(patent)

        history = StatusHistory(
            id=None,
            application_id=app.id,
            initiator_id=officer_id,
            previous_status=app.current_status,
            new_status=app.current_status,
            comment=(
                f"Очная выдача патента {patent.series} {patent.number} зафиксирована. "
                f"Сверка заявителем: {'да' if is_verified_by_applicant else 'нет'}, "
                f"данные корректны: {'да' if is_data_correct else 'нет'}."
            ),
            changed_at=now,
        )
        self.repo.save_bundle(ChangeBundle(application=app, history_record=history))
        return DecisionResult(
            is_success=True,
            patent_id=patent.id,
            status="PICKED_UP",
            message="Факт очной выдачи патента и результат сверки данных сохранены.",
        )

    def resolve_typo(
        self,
        officer_id: int,
        typo_id: int,
        is_approved: bool,
        comment: str,
    ) -> TypoResult:
        officer = self._require_officer_division(officer_id)
        typo = self.repo.get_typo_by_id(typo_id)
        if typo is None:
            return TypoResult(is_success=False, message="Запрос на исправление опечатки не найден.")
        patent = self.repo.get_patent_by_id(typo.patent_id)
        if patent is None:
            return TypoResult(is_success=False, message="Связанный патент не найден.")
        app = self.repo.get_by_id(patent.application_id)
        if app is None or app.division_id != officer.division_id:
            return TypoResult(is_success=False, message="Патент относится к другому подразделению.")

        now = datetime.now(timezone.utc)
        if is_approved:
            patent.apply_typo_correction(typo.field_name, typo.expected_value)
            self.repo.save_patent(patent)
        typo.resolve(officer_id, is_approved, comment.strip(), now)
        self.repo.save_typo_request(typo)
        return TypoResult(
            is_success=True,
            typo_id=typo.id,
            message="Исправление опечатки подтверждено и внесено в патент." if is_approved else "Запрос отклонён.",
        )
