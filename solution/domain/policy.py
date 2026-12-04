"""Предметные правила (раздел 6 дорожной карты) и формальная валидация."""

from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import List

from solution.domain.entities import (
    DeadlineInfo,
    EligibilityResult,
    RegisterNdflPaymentCommand,
    SubmitApplicationCommand,
    SubmitRevisionCommand,
    User,
)
from solution.domain.enums import DocumentType

REQUIRED_DOC_TYPES = {
    DocumentType.PASSPORT_TRANSLATION,
    DocumentType.MIGRATION_CARD,
    DocumentType.MEDICAL_CERTIFICATE,
    DocumentType.LANGUAGE_CERTIFICATE,
    DocumentType.NDFL_RECEIPT,
}


@dataclass
class ValidationResult:
    is_valid: bool
    field_errors: List[str] = field(default_factory=list)


class PatentRulesPolicy:
    """Эксперт предметных правил пунктов 6.1–6.3 дорожной карты."""

    @staticmethod
    def check_eligibility(profile: User) -> EligibilityResult:
        if profile.is_eligible_for_patent():
            return EligibilityResult(is_applicable=True)
        return EligibilityResult(
            is_applicable=False,
            refusal_reason=(
                "Услуга оформления патента по п. 6.1 применяется только к гражданам "
                "Азербайджана, Таджикистана, Узбекистана, Молдовы и Украины без статуса "
                "ВКС и не участвующим в программе переселения соотечественников."
            ),
        )

    @staticmethod
    def calculate_deadline(entry_date: date, current_date: date) -> DeadlineInfo:
        due_date = entry_date + timedelta(days=30)
        return DeadlineInfo(due_date=due_date, is_overdue=current_date > due_date)

    @staticmethod
    def calculate_patent_pickup_deadline(entry_date: date) -> date:
        return entry_date + timedelta(days=45)


class ApplicationValidator:
    """Форматно-логическая проверка квитанций, заявлений и доработок."""

    @staticmethod
    def validate_payment_receipt(command: RegisterNdflPaymentCommand) -> ValidationResult:
        errors: List[str] = []
        if command.amount <= 0:
            errors.append("Сумма авансового платежа НДФЛ должна быть положительной.")
        if command.paid_months_count < 1:
            errors.append("Количество оплаченных месяцев должно быть не меньше 1.")
        if not command.receipt_number.strip():
            errors.append("Укажите номер банковской квитанции.")
        if not command.receipt_file_name.strip():
            errors.append("Прикрепите файл подтверждающей квитанции.")
        return ValidationResult(is_valid=not errors, field_errors=errors)

    @staticmethod
    def validate(command: SubmitApplicationCommand) -> ValidationResult:
        errors: List[str] = []
        if command.payment_id <= 0:
            errors.append("Выберите подтверждённый авансовый платёж НДФЛ.")
        if command.division_id <= 0 or not command.division_address.strip():
            errors.append("Выберите подразделение МВД или ФГУП «ПВС» МВД России.")
        if not command.stay_address.strip():
            errors.append("Укажите адрес пребывания в РФ.")
        if not command.passport_series.strip() or not command.passport_number.strip():
            errors.append("Укажите серию и номер паспорта.")

        provided_types = {doc.doc_type for doc in command.documents if doc.file_name.strip()}
        missing = [doc_type.value for doc_type in sorted(REQUIRED_DOC_TYPES, key=lambda x: x.value)
                   if doc_type not in provided_types]
        if missing:
            errors.append("Отсутствуют обязательные документы: " + ", ".join(missing) + ".")

        return ValidationResult(is_valid=not errors, field_errors=errors)

    @staticmethod
    def validate_revision(command: SubmitRevisionCommand) -> ValidationResult:
        errors: List[str] = []
        if command.updated_division_id <= 0 or not command.updated_division_address.strip():
            errors.append("Подразделение подачи должно быть заполнено.")
        if not command.updated_stay_address.strip():
            errors.append("Адрес пребывания не может быть пустым.")
        if not command.updated_passport_series.strip() or not command.updated_passport_number.strip():
            errors.append("Серия и номер паспорта обязательны.")
        return ValidationResult(is_valid=not errors, field_errors=errors)
