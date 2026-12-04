"""Перечисления доменной области (Тема №6: Подача заявления и получение патента)."""

from enum import Enum


class Role(str, Enum):
    APPLICANT = "APPLICANT"
    OFFICER = "OFFICER"


class PaymentStatus(str, Enum):
    PENDING = "PENDING"
    CONFIRMED = "CONFIRMED"
    FAILED = "FAILED"


class ApplicationStatus(str, Enum):
    SUBMITTED = "SUBMITTED"
    UNDER_REVIEW = "UNDER_REVIEW"
    NEEDS_REVISION = "NEEDS_REVISION"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class DocumentType(str, Enum):
    PASSPORT_TRANSLATION = "PASSPORT_TRANSLATION"
    MIGRATION_CARD = "MIGRATION_CARD"
    MEDICAL_CERTIFICATE = "MEDICAL_CERTIFICATE"
    LANGUAGE_CERTIFICATE = "LANGUAGE_CERTIFICATE"
    NDFL_RECEIPT = "NDFL_RECEIPT"


class TypoRequestStatus(str, Enum):
    NEW = "NEW"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
