"""Интеграционные тесты полного жизненного цикла (Тема №6, SQLite)."""

from __future__ import annotations

import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from solution.application.services import RegisterProfileCommand
from solution.domain.entities import (
    NewDocument,
    RegisterNdflPaymentCommand,
    ReportTypoCommand,
    SubmitApplicationCommand,
    SubmitRevisionCommand,
)
from solution.domain.enums import ApplicationStatus, DocumentType, TypoRequestStatus
from solution.web.server import PatentAppContext


def _make_full_documents() -> list[NewDocument]:
    return [
        NewDocument(DocumentType.PASSPORT_TRANSLATION, "passport_trans.pdf"),
        NewDocument(DocumentType.MIGRATION_CARD, "migration_card.pdf"),
        NewDocument(DocumentType.MEDICAL_CERTIFICATE, "medical.pdf"),
        NewDocument(DocumentType.LANGUAGE_CERTIFICATE, "language.pdf"),
        NewDocument(DocumentType.NDFL_RECEIPT, "ndfl_receipt.pdf"),
    ]


class PatentSystemWorkflowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "test_patentator.db"
        self.ctx = PatentAppContext(self.db_path)

    def tearDown(self) -> None:
        self.ctx.repo.close()
        self.tmp.cleanup()

    def _register_applicant(self, phone="+79991112233", citizenship="Узбекистан", is_hqs=False) -> str:
        sms = self.ctx.auth_controller.request_sms_code(phone)
        self.assertTrue(sms.is_success)
        res = self.ctx.auth_controller.register(
            RegisterProfileCommand(
                phone=phone,
                sms_code="123456",
                full_name="Рахимов Алишер Закирович",
                birth_date=date(1995, 5, 10),
                citizenship=citizenship,
                passport_series="FA",
                passport_number="1234567",
                is_hqs=is_hqs,
                is_hqs_family=False,
                is_resettlement=False,
                is_resettlement_family=False,
                entry_date=date.today() - timedelta(days=10),
                stay_address="г. Тюмень, ул. Ленина, д. 1",
            )
        )
        self.assertTrue(res.is_success, res.error_message)
        return res.session_token

    def _login_officer(self, phone="+79001110001") -> str:
        res = self.ctx.auth_controller.login(phone, "123456")
        self.assertTrue(res.is_success, res.error_message)
        return res.session_token

    def test_full_cycle_revision_pickup_and_typo(self) -> None:
        app_token = self._register_applicant()
        off_token = self._login_officer("+79001110001")
        other_off_token = self._login_officer("+79001110002")

        pay_res = self.ctx.patent_controller.register_ndfl_payment(
            app_token,
            RegisterNdflPaymentCommand(
                amount=7500.0,
                paid_months_count=1,
                receipt_number="RCPT-001",
                receipt_file_name="ndfl.pdf",
                payment_date=datetime.now(timezone.utc),
            ),
        )
        self.assertTrue(pay_res.is_success, pay_res.error_message)

        sub_res = self.ctx.patent_controller.submit_application(
            app_token,
            SubmitApplicationCommand(
                payment_id=pay_res.payment_id,  # type: ignore[arg-type]
                division_id=1,
                division_type="",
                division_address="",
                entry_date=date.today() - timedelta(days=10),
                stay_address="г. Тюмень, старый адрес",
                passport_series="FA",
                passport_number="1234567",
                documents=_make_full_documents(),
            ),
        )
        self.assertTrue(sub_res.is_success, sub_res.error_message)
        self.assertFalse(sub_res.is_overdue)
        app_id = sub_res.application_id  # type: ignore[assignment]

        # Очередь ограничена подразделением сотрудника
        self.assertEqual(len(self.ctx.officer_controller.list_pending_applications(off_token)), 1)
        self.assertEqual(len(self.ctx.officer_controller.list_pending_applications(other_off_token)), 0)

        # Берём в работу и отправляем на доработку
        self.assertTrue(self.ctx.officer_controller.start_review(off_token, app_id).is_success)
        rev_res = self.ctx.officer_controller.request_revision(
            off_token, app_id, "Уточните адрес пребывания и обновите перевод паспорта"
        )
        self.assertTrue(rev_res.is_success)

        apps_before = self.ctx.patent_controller.get_applicant_applications(app_token)
        rev_id = apps_before[0]["revision_requests"][0].id

        # Заявитель исправляет поля заявления И прикладывает новый документ
        resub = self.ctx.patent_controller.submit_revision(
            app_token,
            SubmitRevisionCommand(
                application_id=app_id,
                revision_request_id=rev_id,
                updated_division_id=1,
                updated_division_type="",
                updated_division_address="",
                updated_entry_date=date.today() - timedelta(days=5),
                updated_stay_address="г. Тюмень, ул. Республики, д. 25",
                updated_passport_series="FA",
                updated_passport_number="7654321",
                applicant_comment="Исправил адрес и паспорт",
                new_documents=[NewDocument(DocumentType.PASSPORT_TRANSLATION, "passport_hd.pdf")],
            ),
        )
        self.assertTrue(resub.is_success, resub.error_message)
        updated_app = self.ctx.repo.get_by_id(app_id)
        self.assertIsNotNone(updated_app)
        self.assertEqual(updated_app.stay_address, "г. Тюмень, ул. Республики, д. 25")
        self.assertEqual(updated_app.passport_number, "7654321")
        self.assertEqual(updated_app.current_status, ApplicationStatus.SUBMITTED)

        # Повторное рассмотрение -> Одобрение -> Выпуск патента (срок 45 дней от обновлённой даты въезда)
        self.assertTrue(self.ctx.officer_controller.start_review(off_token, app_id).is_success)
        approve_res = self.ctx.officer_controller.approve_application(off_token, app_id)
        self.assertTrue(approve_res.is_success, approve_res.message)
        patent_id = approve_res.patent_id  # type: ignore[assignment]

        # Очная выдача патента сотрудником
        pickup_res = self.ctx.officer_controller.record_patent_pickup(off_token, patent_id, True, False)
        self.assertTrue(pickup_res.is_success)
        patent = self.ctx.repo.get_patent_by_id(patent_id)
        self.assertIsNotNone(patent.picked_up_at)
        self.assertTrue(patent.is_verified_by_applicant)
        self.assertFalse(patent.is_data_correct)

        # Запрос об опечатке и её исправление инспектором
        typo_res = self.ctx.patent_controller.report_typo(
            app_token,
            ReportTypoCommand(
                patent_id=patent_id,
                field_name="full_name",
                expected_value="Рахимов Алишер Закирович (испр.)",
                typo_description="Уточнение написания",
            ),
        )
        self.assertTrue(typo_res.is_success)
        resolve_res = self.ctx.officer_controller.resolve_typo_request(
            off_token, typo_res.typo_id, True, "Исправлено"
        )
        self.assertTrue(resolve_res.is_success)
        updated_patent = self.ctx.repo.get_patent_by_id(patent_id)
        self.assertEqual(updated_patent.full_name, "Рахимов Алишер Закирович (испр.)")
        self.assertEqual(self.ctx.repo.get_typo_by_id(typo_res.typo_id).status, TypoRequestStatus.APPROVED)

    def test_payment_reuse_after_rejection_and_overdue_flag(self) -> None:
        app_token = self._register_applicant(phone="+79990001122")
        off_token = self._login_officer("+79001110001")

        pay_res = self.ctx.patent_controller.register_ndfl_payment(
            app_token,
            RegisterNdflPaymentCommand(
                amount=7500.0,
                paid_months_count=1,
                receipt_number="RCPT-REUSE",
                receipt_file_name="ndfl.pdf",
                payment_date=datetime.now(timezone.utc),
            ),
        )
        self.assertTrue(pay_res.is_success)
        payment_id = pay_res.payment_id  # type: ignore[assignment]

        # Первая подача (с просрочкой 40 дней — не блокируется, фиксируется is_overdue=True)
        sub1 = self.ctx.patent_controller.submit_application(
            app_token,
            SubmitApplicationCommand(
                payment_id=payment_id,
                division_id=1,
                division_type="",
                division_address="",
                entry_date=date.today() - timedelta(days=40),
                stay_address="г. Тюмень",
                passport_series="AA",
                passport_number="111",
                documents=_make_full_documents(),
            ),
        )
        self.assertTrue(sub1.is_success)
        self.assertTrue(sub1.is_overdue)

        # Пока заявление активно, повторная привязка того же платежа запрещена
        sub_dup = self.ctx.patent_controller.submit_application(
            app_token,
            SubmitApplicationCommand(
                payment_id=payment_id,
                division_id=1,
                division_type="",
                division_address="",
                entry_date=date.today() - timedelta(days=5),
                stay_address="г. Тюмень",
                passport_series="AA",
                passport_number="111",
                documents=_make_full_documents(),
            ),
        )
        self.assertFalse(sub_dup.is_success)

        # Отказ освобождает блокировку платежа, но сохраняет ссылку в первом заявлении
        self.assertTrue(self.ctx.officer_controller.start_review(off_token, sub1.application_id).is_success)
        rej = self.ctx.officer_controller.reject_application(off_token, sub1.application_id, "Неполный скан")
        self.assertTrue(rej.is_success)
        self.assertEqual(self.ctx.repo.get_by_id(sub1.application_id).ndfl_payment_id, payment_id)

        # Повторное использование освобождённого платежа на новом заявлении проходит успешно
        sub2 = self.ctx.patent_controller.submit_application(
            app_token,
            SubmitApplicationCommand(
                payment_id=payment_id,
                division_id=1,
                division_type="",
                division_address="",
                entry_date=date.today() - timedelta(days=5),
                stay_address="г. Тюмень",
                passport_series="AA",
                passport_number="111",
                documents=_make_full_documents(),
            ),
        )
        self.assertTrue(sub2.is_success, sub2.error_message)

    def test_hqs_eligibility_refusal(self) -> None:
        hqs_token = self._register_applicant(phone="+79995556677", is_hqs=True)
        pay_res = self.ctx.patent_controller.register_ndfl_payment(
            hqs_token,
            RegisterNdflPaymentCommand(
                amount=7500.0,
                paid_months_count=1,
                receipt_number="RCPT-HQS",
                receipt_file_name="ndfl.pdf",
                payment_date=datetime.now(timezone.utc),
            ),
        )
        self.assertFalse(pay_res.is_success)


if __name__ == "__main__":
    unittest.main()
