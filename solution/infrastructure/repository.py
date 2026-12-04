"""SQLite-репозиторий (Unit of Work) и клиент платёжного шлюза."""

from __future__ import annotations

import sqlite3
from datetime import date, datetime, timezone
from pathlib import Path
from typing import List, Optional

from solution.domain.entities import (
    ApplicationDocument,
    ChangeBundle,
    Division,
    NdflPayment,
    Patent,
    PatentApplication,
    RevisionRequest,
    Session,
    SmsConfirmation,
    StatusHistory,
    TypoCorrectionRequest,
    User,
)
from solution.domain.enums import (
    ApplicationStatus,
    DocumentType,
    PaymentStatus,
    Role,
    TypoRequestStatus,
)


class PaymentGatewayClient:
    """Учебная имитация подтверждения банковской квитанции внешним шлюзом (п. 6.1)."""

    @staticmethod
    def verify_receipt(receipt_number: str, amount: float) -> bool:
        return bool(receipt_number.strip()) and amount > 0


class PatentRepository:
    """Хранилище данных информационной системы на базе SQLite."""

    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON;")
        self._init_schema()
        self._seed_defaults()

    def close(self) -> None:
        self.conn.close()

    def begin_transaction(self) -> None:
        if not self.conn.in_transaction:
            self.conn.execute("BEGIN;")

    def commit(self) -> None:
        self.conn.commit()

    def rollback(self) -> None:
        self.conn.rollback()

    def _init_schema(self) -> None:
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS divisions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                division_type TEXT NOT NULL,
                name TEXT NOT NULL,
                address TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                phone TEXT NOT NULL UNIQUE,
                role TEXT NOT NULL,
                division_id INTEGER REFERENCES divisions(id),
                full_name TEXT NOT NULL,
                birth_date TEXT NOT NULL,
                citizenship TEXT NOT NULL,
                passport_series TEXT NOT NULL,
                passport_number TEXT NOT NULL,
                is_hqs INTEGER NOT NULL DEFAULT 0,
                is_hqs_family INTEGER NOT NULL DEFAULT 0,
                is_resettlement INTEGER NOT NULL DEFAULT 0,
                is_resettlement_family INTEGER NOT NULL DEFAULT 0,
                entry_date TEXT NOT NULL,
                stay_address TEXT NOT NULL,
                registered_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS sms_confirmations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER REFERENCES users(id),
                phone TEXT NOT NULL,
                code TEXT NOT NULL,
                is_confirmed INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id),
                role TEXT NOT NULL,
                expires_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS ndfl_payments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                applicant_id INTEGER NOT NULL REFERENCES users(id),
                amount REAL NOT NULL,
                paid_months_count INTEGER NOT NULL,
                receipt_number TEXT NOT NULL UNIQUE,
                receipt_file_url TEXT NOT NULL,
                payment_status TEXT NOT NULL,
                payment_date TEXT NOT NULL,
                active_application_id INTEGER
            );

            CREATE TABLE IF NOT EXISTS patent_applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                applicant_id INTEGER NOT NULL REFERENCES users(id),
                officer_id INTEGER REFERENCES users(id),
                ndfl_payment_id INTEGER NOT NULL REFERENCES ndfl_payments(id),
                division_id INTEGER NOT NULL REFERENCES divisions(id),
                division_type TEXT NOT NULL,
                division_address TEXT NOT NULL,
                entry_date TEXT NOT NULL,
                stay_address TEXT NOT NULL,
                passport_series TEXT NOT NULL,
                passport_number TEXT NOT NULL,
                submission_deadline TEXT NOT NULL,
                current_status TEXT NOT NULL,
                is_overdue INTEGER NOT NULL DEFAULT 0,
                decision_comment TEXT NOT NULL DEFAULT '',
                submitted_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS revision_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                application_id INTEGER NOT NULL REFERENCES patent_applications(id),
                officer_id INTEGER NOT NULL REFERENCES users(id),
                required_changes TEXT NOT NULL,
                is_resolved INTEGER NOT NULL DEFAULT 0,
                requested_at TEXT NOT NULL,
                resolved_at TEXT
            );

            CREATE TABLE IF NOT EXISTS application_documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                application_id INTEGER NOT NULL REFERENCES patent_applications(id),
                revision_request_id INTEGER REFERENCES revision_requests(id),
                doc_type TEXT NOT NULL,
                file_name TEXT NOT NULL,
                file_url TEXT NOT NULL,
                is_verified INTEGER NOT NULL DEFAULT 0,
                uploaded_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS status_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                application_id INTEGER NOT NULL REFERENCES patent_applications(id),
                initiator_id INTEGER NOT NULL REFERENCES users(id),
                previous_status TEXT,
                new_status TEXT NOT NULL,
                comment TEXT NOT NULL,
                changed_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS patents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                application_id INTEGER NOT NULL UNIQUE REFERENCES patent_applications(id),
                applicant_id INTEGER NOT NULL REFERENCES users(id),
                issued_officer_id INTEGER NOT NULL REFERENCES users(id),
                series TEXT NOT NULL,
                number TEXT NOT NULL UNIQUE,
                full_name TEXT NOT NULL,
                birth_date TEXT NOT NULL,
                citizenship TEXT NOT NULL,
                passport_data TEXT NOT NULL,
                territory TEXT NOT NULL,
                issue_date TEXT NOT NULL,
                pickup_deadline TEXT NOT NULL,
                picked_up_at TEXT,
                is_verified_by_applicant INTEGER NOT NULL DEFAULT 0,
                is_data_correct INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS typo_correction_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patent_id INTEGER NOT NULL REFERENCES patents(id),
                applicant_id INTEGER NOT NULL REFERENCES users(id),
                officer_id INTEGER REFERENCES users(id),
                field_name TEXT NOT NULL,
                current_value TEXT NOT NULL,
                expected_value TEXT NOT NULL,
                typo_description TEXT NOT NULL,
                status TEXT NOT NULL,
                officer_response TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                resolved_at TEXT
            );
            """
        )
        self.conn.commit()

    def _seed_defaults(self) -> None:
        count = self.conn.execute("SELECT COUNT(*) FROM divisions").fetchone()[0]
        if count == 0:
            self.conn.executemany(
                "INSERT INTO divisions (id, division_type, name, address) VALUES (?, ?, ?, ?)",
                [
                    (1, "Подразделение МВД", "ОВМ УМВД по г. Тюмени", "г. Тюмень, ул. Республики, д. 55"),
                    (2, "ФГУП «ПВС» МВД России", "Филиал ФГУП «ПВС» МВД России", "г. Тюмень, ул. 50 лет Октября, д. 63"),
                ],
            )
            now_iso = datetime.now(timezone.utc).isoformat()
            self.conn.executemany(
                """
                INSERT INTO users (
                    phone, role, division_id, full_name, birth_date, citizenship,
                    passport_series, passport_number, is_hqs, is_hqs_family,
                    is_resettlement, is_resettlement_family, entry_date, stay_address, registered_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, 0, 0, 0, ?, ?, ?)
                """,
                [
                    (
                        "+79001110001",
                        Role.OFFICER.value,
                        1,
                        "Сергеев Виктор Николаевич (Инспектор ОВМ МВД)",
                        "1985-04-12",
                        "Россия",
                        "7105",
                        "112233",
                        "2020-01-01",
                        "г. Тюмень, ул. Республики, д. 55",
                        now_iso,
                    ),
                    (
                        "+79001110002",
                        Role.OFFICER.value,
                        2,
                        "Ковалёва Анна Петровна (Специалист ПВС МВД)",
                        "1990-09-23",
                        "Россия",
                        "7110",
                        "445566",
                        "2020-01-01",
                        "г. Тюмень, ул. 50 лет Октября, д. 63",
                        now_iso,
                    ),
                ],
            )
            self.conn.commit()

    # ---------- Divisions & Users ----------

    def list_divisions(self) -> List[Division]:
        rows = self.conn.execute("SELECT * FROM divisions ORDER BY id").fetchall()
        return [self._row_to_division(r) for r in rows]

    def find_division_by_id(self, division_id: int) -> Optional[Division]:
        row = self.conn.execute("SELECT * FROM divisions WHERE id = ?", (division_id,)).fetchone()
        return self._row_to_division(row) if row else None

    def find_user_by_phone(self, phone: str) -> Optional[User]:
        row = self.conn.execute("SELECT * FROM users WHERE phone = ?", (phone,)).fetchone()
        return self._row_to_user(row) if row else None

    def find_applicant_by_id(self, applicant_id: int) -> Optional[User]:
        row = self.conn.execute(
            "SELECT * FROM users WHERE id = ? AND role = ?",
            (applicant_id, Role.APPLICANT.value),
        ).fetchone()
        return self._row_to_user(row) if row else None

    def find_officer_by_id(self, officer_id: int) -> Optional[User]:
        row = self.conn.execute(
            "SELECT * FROM users WHERE id = ? AND role = ?",
            (officer_id, Role.OFFICER.value),
        ).fetchone()
        return self._row_to_user(row) if row else None

    def save_user(self, user: User) -> User:
        cur = self.conn.execute(
            """
            INSERT INTO users (
                phone, role, division_id, full_name, birth_date, citizenship,
                passport_series, passport_number, is_hqs, is_hqs_family,
                is_resettlement, is_resettlement_family, entry_date, stay_address, registered_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user.phone,
                user.role.value,
                user.division_id,
                user.full_name,
                user.birth_date.isoformat(),
                user.citizenship,
                user.passport_series,
                user.passport_number,
                int(user.is_hqs),
                int(user.is_hqs_family),
                int(user.is_resettlement),
                int(user.is_resettlement_family),
                user.entry_date.isoformat(),
                user.stay_address,
                user.registered_at.isoformat(),
            ),
        )
        self.conn.commit()
        user.id = cur.lastrowid
        return user

    # ---------- SMS & Sessions ----------

    def save_sms_confirmation(self, sms: SmsConfirmation) -> SmsConfirmation:
        if sms.id is None:
            cur = self.conn.execute(
                """
                INSERT INTO sms_confirmations (user_id, phone, code, is_confirmed, created_at, expires_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    sms.user_id,
                    sms.phone,
                    sms.code,
                    int(sms.is_confirmed),
                    sms.created_at.isoformat(),
                    sms.expires_at.isoformat(),
                ),
            )
            sms.id = cur.lastrowid
        else:
            self.conn.execute(
                "UPDATE sms_confirmations SET user_id = ?, is_confirmed = ? WHERE id = ?",
                (sms.user_id, int(sms.is_confirmed), sms.id),
            )
        self.conn.commit()
        return sms

    def get_latest_sms_for_phone(self, phone: str) -> Optional[SmsConfirmation]:
        row = self.conn.execute(
            "SELECT * FROM sms_confirmations WHERE phone = ? ORDER BY id DESC LIMIT 1",
            (phone,),
        ).fetchone()
        return self._row_to_sms(row) if row else None

    def save_session(self, session: Session) -> None:
        self.conn.execute(
            "INSERT OR REPLACE INTO sessions (token_hash, user_id, role, expires_at) VALUES (?, ?, ?, ?)",
            (session.token_hash, session.user_id, session.role.value, session.expires_at.isoformat()),
        )
        self.conn.commit()

    def get_session(self, token_hash: str) -> Optional[Session]:
        row = self.conn.execute("SELECT * FROM sessions WHERE token_hash = ?", (token_hash,)).fetchone()
        if not row:
            return None
        return Session(
            token_hash=row["token_hash"],
            user_id=row["user_id"],
            role=Role(row["role"]),
            expires_at=datetime.fromisoformat(row["expires_at"]),
        )

    # ---------- NDFL Payments ----------

    def save_ndfl_payment(self, payment: NdflPayment) -> NdflPayment:
        if payment.id is None:
            cur = self.conn.execute(
                """
                INSERT INTO ndfl_payments (
                    applicant_id, amount, paid_months_count, receipt_number,
                    receipt_file_url, payment_status, payment_date, active_application_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    payment.applicant_id,
                    payment.amount,
                    payment.paid_months_count,
                    payment.receipt_number,
                    payment.receipt_file_url,
                    payment.payment_status.value,
                    payment.payment_date.isoformat(),
                    payment.active_application_id,
                ),
            )
            payment.id = cur.lastrowid
        else:
            self.conn.execute(
                "UPDATE ndfl_payments SET active_application_id = ? WHERE id = ?",
                (payment.active_application_id, payment.id),
            )
        self.conn.commit()
        return payment

    def find_payment_by_id(self, payment_id: int) -> Optional[NdflPayment]:
        row = self.conn.execute("SELECT * FROM ndfl_payments WHERE id = ?", (payment_id,)).fetchone()
        return self._row_to_payment(row) if row else None

    def find_usable_ndfl_payment(self, payment_id: int, applicant_id: int) -> Optional[NdflPayment]:
        payment = self.find_payment_by_id(payment_id)
        if payment and payment.is_available_for_application(applicant_id):
            return payment
        return None

    def get_payments_by_applicant_id(self, applicant_id: int) -> List[NdflPayment]:
        rows = self.conn.execute(
            "SELECT * FROM ndfl_payments WHERE applicant_id = ? ORDER BY id DESC",
            (applicant_id,),
        ).fetchall()
        return [self._row_to_payment(r) for r in rows]

    # ---------- Applications & Atomic Bundles ----------

    def get_by_id(self, app_id: int) -> Optional[PatentApplication]:
        row = self.conn.execute("SELECT * FROM patent_applications WHERE id = ?", (app_id,)).fetchone()
        return self._row_to_application(row) if row else None

    def get_applications_by_applicant_id(self, applicant_id: int) -> List[PatentApplication]:
        rows = self.conn.execute(
            "SELECT * FROM patent_applications WHERE applicant_id = ? ORDER BY id DESC",
            (applicant_id,),
        ).fetchall()
        return [self._row_to_application(r) for r in rows]

    def get_pending_queue_by_division(self, division_id: int) -> List[PatentApplication]:
        rows = self.conn.execute(
            """
            SELECT * FROM patent_applications
            WHERE division_id = ? AND current_status IN (?, ?, ?, ?)
            ORDER BY id DESC
            """,
            (
                division_id,
                ApplicationStatus.SUBMITTED.value,
                ApplicationStatus.UNDER_REVIEW.value,
                ApplicationStatus.NEEDS_REVISION.value,
                ApplicationStatus.APPROVED.value,
            ),
        ).fetchall()
        return [self._row_to_application(r) for r in rows]

    def get_documents_by_app_id(self, app_id: int) -> List[ApplicationDocument]:
        rows = self.conn.execute(
            "SELECT * FROM application_documents WHERE application_id = ? ORDER BY id ASC",
            (app_id,),
        ).fetchall()
        return [self._row_to_doc(r) for r in rows]

    def get_history_by_app_id(self, app_id: int) -> List[StatusHistory]:
        rows = self.conn.execute(
            "SELECT * FROM status_history WHERE application_id = ? ORDER BY id ASC",
            (app_id,),
        ).fetchall()
        return [self._row_to_history(r) for r in rows]

    def get_revision_requests_by_app_id(self, app_id: int) -> List[RevisionRequest]:
        rows = self.conn.execute(
            "SELECT * FROM revision_requests WHERE application_id = ? ORDER BY id DESC",
            (app_id,),
        ).fetchall()
        return [self._row_to_revision(r) for r in rows]

    def save_bundle(self, bundle: ChangeBundle) -> int:
        app = bundle.application
        self.begin_transaction()
        try:
            if app.id is None:
                cur = self.conn.execute(
                    """
                    INSERT INTO patent_applications (
                        applicant_id, officer_id, ndfl_payment_id, division_id,
                        division_type, division_address, entry_date, stay_address,
                        passport_series, passport_number, submission_deadline,
                        current_status, is_overdue, decision_comment, submitted_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        app.applicant_id,
                        app.officer_id,
                        app.ndfl_payment_id,
                        app.division_id,
                        app.division_type,
                        app.division_address,
                        app.entry_date.isoformat(),
                        app.stay_address,
                        app.passport_series,
                        app.passport_number,
                        app.submission_deadline.isoformat(),
                        app.current_status.value,
                        int(app.is_overdue),
                        app.decision_comment,
                        app.submitted_at.isoformat(),
                        app.updated_at.isoformat(),
                    ),
                )
                app.id = cur.lastrowid
            else:
                self.conn.execute(
                    """
                    UPDATE patent_applications
                    SET officer_id = ?, division_id = ?, division_type = ?, division_address = ?,
                        entry_date = ?, stay_address = ?, passport_series = ?, passport_number = ?,
                        submission_deadline = ?, current_status = ?, is_overdue = ?,
                        decision_comment = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (
                        app.officer_id,
                        app.division_id,
                        app.division_type,
                        app.division_address,
                        app.entry_date.isoformat(),
                        app.stay_address,
                        app.passport_series,
                        app.passport_number,
                        app.submission_deadline.isoformat(),
                        app.current_status.value,
                        int(app.is_overdue),
                        app.decision_comment,
                        app.updated_at.isoformat(),
                        app.id,
                    ),
                )

            if bundle.updated_payment is not None:
                payment = bundle.updated_payment
                if app.current_status == ApplicationStatus.SUBMITTED and payment.active_application_id is None:
                    payment.bind_to_application(app.id)
                self.conn.execute(
                    "UPDATE ndfl_payments SET active_application_id = ? WHERE id = ?",
                    (payment.active_application_id, payment.id),
                )

            if bundle.revision_request is not None:
                rev = bundle.revision_request
                rev.application_id = app.id
                if rev.id is None:
                    cur = self.conn.execute(
                        """
                        INSERT INTO revision_requests (
                            application_id, officer_id, required_changes, is_resolved, requested_at, resolved_at
                        ) VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (
                            rev.application_id,
                            rev.officer_id,
                            rev.required_changes,
                            int(rev.is_resolved),
                            rev.requested_at.isoformat(),
                            rev.resolved_at.isoformat() if rev.resolved_at else None,
                        ),
                    )
                    rev.id = cur.lastrowid
                else:
                    self.conn.execute(
                        "UPDATE revision_requests SET is_resolved = ?, resolved_at = ? WHERE id = ?",
                        (int(rev.is_resolved), rev.resolved_at.isoformat() if rev.resolved_at else None, rev.id),
                    )

            for doc in bundle.documents:
                doc.application_id = app.id
                cur = self.conn.execute(
                    """
                    INSERT INTO application_documents (
                        application_id, revision_request_id, doc_type, file_name,
                        file_url, is_verified, uploaded_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        doc.application_id,
                        doc.revision_request_id,
                        doc.doc_type.value,
                        doc.file_name,
                        doc.file_url,
                        int(doc.is_verified),
                        doc.uploaded_at.isoformat(),
                    ),
                )
                doc.id = cur.lastrowid

            if bundle.history_record is not None:
                h = bundle.history_record
                h.application_id = app.id
                cur = self.conn.execute(
                    """
                    INSERT INTO status_history (
                        application_id, initiator_id, previous_status, new_status, comment, changed_at
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        h.application_id,
                        h.initiator_id,
                        h.previous_status.value if h.previous_status else None,
                        h.new_status.value,
                        h.comment,
                        h.changed_at.isoformat(),
                    ),
                )
                h.id = cur.lastrowid

            if bundle.generated_patent is not None:
                p = bundle.generated_patent
                p.application_id = app.id
                cur = self.conn.execute(
                    """
                    INSERT INTO patents (
                        application_id, applicant_id, issued_officer_id, series, number,
                        full_name, birth_date, citizenship, passport_data, territory,
                        issue_date, pickup_deadline, picked_up_at, is_verified_by_applicant, is_data_correct
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        p.application_id,
                        p.applicant_id,
                        p.issued_officer_id,
                        p.series,
                        p.number,
                        p.full_name,
                        p.birth_date.isoformat(),
                        p.citizenship,
                        p.passport_data,
                        p.territory,
                        p.issue_date.isoformat(),
                        p.pickup_deadline.isoformat(),
                        p.picked_up_at.isoformat() if p.picked_up_at else None,
                        int(p.is_verified_by_applicant),
                        int(p.is_data_correct),
                    ),
                )
                p.id = cur.lastrowid

            self.commit()
            return app.id
        except Exception:
            self.rollback()
            raise

    # ---------- Patents & Typo Requests ----------

    def get_patent_by_id(self, patent_id: int) -> Optional[Patent]:
        row = self.conn.execute("SELECT * FROM patents WHERE id = ?", (patent_id,)).fetchone()
        return self._row_to_patent(row) if row else None

    def get_patent_by_application_id(self, app_id: int) -> Optional[Patent]:
        row = self.conn.execute("SELECT * FROM patents WHERE application_id = ?", (app_id,)).fetchone()
        return self._row_to_patent(row) if row else None

    def get_patents_by_applicant_id(self, applicant_id: int) -> List[Patent]:
        rows = self.conn.execute(
            "SELECT * FROM patents WHERE applicant_id = ? ORDER BY id DESC",
            (applicant_id,),
        ).fetchall()
        return [self._row_to_patent(r) for r in rows]

    def save_patent(self, patent: Patent) -> None:
        self.conn.execute(
            """
            UPDATE patents
            SET issued_officer_id = ?, full_name = ?, birth_date = ?, citizenship = ?,
                passport_data = ?, territory = ?, picked_up_at = ?,
                is_verified_by_applicant = ?, is_data_correct = ?
            WHERE id = ?
            """,
            (
                patent.issued_officer_id,
                patent.full_name,
                patent.birth_date.isoformat(),
                patent.citizenship,
                patent.passport_data,
                patent.territory,
                patent.picked_up_at.isoformat() if patent.picked_up_at else None,
                int(patent.is_verified_by_applicant),
                int(patent.is_data_correct),
                patent.id,
            ),
        )
        self.conn.commit()

    def save_typo_request(self, request: TypoCorrectionRequest) -> TypoCorrectionRequest:
        if request.id is None:
            cur = self.conn.execute(
                """
                INSERT INTO typo_correction_requests (
                    patent_id, applicant_id, officer_id, field_name, current_value,
                    expected_value, typo_description, status, officer_response, created_at, resolved_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    request.patent_id,
                    request.applicant_id,
                    request.officer_id,
                    request.field_name,
                    request.current_value,
                    request.expected_value,
                    request.typo_description,
                    request.status.value,
                    request.officer_response,
                    request.created_at.isoformat(),
                    request.resolved_at.isoformat() if request.resolved_at else None,
                ),
            )
            request.id = cur.lastrowid
        else:
            self.conn.execute(
                """
                UPDATE typo_correction_requests
                SET officer_id = ?, status = ?, officer_response = ?, resolved_at = ?
                WHERE id = ?
                """,
                (
                    request.officer_id,
                    request.status.value,
                    request.officer_response,
                    request.resolved_at.isoformat() if request.resolved_at else None,
                    request.id,
                ),
            )
        self.conn.commit()
        return request

    def get_typo_by_id(self, typo_id: int) -> Optional[TypoCorrectionRequest]:
        row = self.conn.execute("SELECT * FROM typo_correction_requests WHERE id = ?", (typo_id,)).fetchone()
        return self._row_to_typo(row) if row else None

    def get_typos_by_patent_id(self, patent_id: int) -> List[TypoCorrectionRequest]:
        rows = self.conn.execute(
            "SELECT * FROM typo_correction_requests WHERE patent_id = ? ORDER BY id DESC",
            (patent_id,),
        ).fetchall()
        return [self._row_to_typo(r) for r in rows]

    def get_open_typos_by_division(self, division_id: int) -> List[TypoCorrectionRequest]:
        rows = self.conn.execute(
            """
            SELECT t.* FROM typo_correction_requests t
            JOIN patents p ON t.patent_id = p.id
            JOIN patent_applications a ON p.application_id = a.id
            WHERE a.division_id = ?
            ORDER BY t.id DESC
            """,
            (division_id,),
        ).fetchall()
        return [self._row_to_typo(r) for r in rows]

    # ---------- Row Mappers ----------

    @staticmethod
    def _row_to_division(r: sqlite3.Row) -> Division:
        return Division(id=r["id"], division_type=r["division_type"], name=r["name"], address=r["address"])

    @staticmethod
    def _row_to_user(r: sqlite3.Row) -> User:
        return User(
            id=r["id"],
            phone=r["phone"],
            role=Role(r["role"]),
            division_id=r["division_id"],
            full_name=r["full_name"],
            birth_date=date.fromisoformat(r["birth_date"]),
            citizenship=r["citizenship"],
            passport_series=r["passport_series"],
            passport_number=r["passport_number"],
            is_hqs=bool(r["is_hqs"]),
            is_hqs_family=bool(r["is_hqs_family"]),
            is_resettlement=bool(r["is_resettlement"]),
            is_resettlement_family=bool(r["is_resettlement_family"]),
            entry_date=date.fromisoformat(r["entry_date"]),
            stay_address=r["stay_address"],
            registered_at=datetime.fromisoformat(r["registered_at"]),
        )

    @staticmethod
    def _row_to_sms(r: sqlite3.Row) -> SmsConfirmation:
        return SmsConfirmation(
            id=r["id"],
            user_id=r["user_id"],
            phone=r["phone"],
            code=r["code"],
            is_confirmed=bool(r["is_confirmed"]),
            created_at=datetime.fromisoformat(r["created_at"]),
            expires_at=datetime.fromisoformat(r["expires_at"]),
        )

    @staticmethod
    def _row_to_payment(r: sqlite3.Row) -> NdflPayment:
        return NdflPayment(
            id=r["id"],
            applicant_id=r["applicant_id"],
            amount=float(r["amount"]),
            paid_months_count=r["paid_months_count"],
            receipt_number=r["receipt_number"],
            receipt_file_url=r["receipt_file_url"],
            payment_status=PaymentStatus(r["payment_status"]),
            payment_date=datetime.fromisoformat(r["payment_date"]),
            active_application_id=r["active_application_id"],
        )

    @staticmethod
    def _row_to_application(r: sqlite3.Row) -> PatentApplication:
        return PatentApplication(
            id=r["id"],
            applicant_id=r["applicant_id"],
            officer_id=r["officer_id"],
            ndfl_payment_id=r["ndfl_payment_id"],
            division_id=r["division_id"],
            division_type=r["division_type"],
            division_address=r["division_address"],
            entry_date=date.fromisoformat(r["entry_date"]),
            stay_address=r["stay_address"],
            passport_series=r["passport_series"],
            passport_number=r["passport_number"],
            submission_deadline=date.fromisoformat(r["submission_deadline"]),
            current_status=ApplicationStatus(r["current_status"]),
            is_overdue=bool(r["is_overdue"]),
            decision_comment=r["decision_comment"],
            submitted_at=datetime.fromisoformat(r["submitted_at"]),
            updated_at=datetime.fromisoformat(r["updated_at"]),
        )

    @staticmethod
    def _row_to_doc(r: sqlite3.Row) -> ApplicationDocument:
        return ApplicationDocument(
            id=r["id"],
            application_id=r["application_id"],
            revision_request_id=r["revision_request_id"],
            doc_type=DocumentType(r["doc_type"]),
            file_name=r["file_name"],
            file_url=r["file_url"],
            is_verified=bool(r["is_verified"]),
            uploaded_at=datetime.fromisoformat(r["uploaded_at"]),
        )

    @staticmethod
    def _row_to_history(r: sqlite3.Row) -> StatusHistory:
        return StatusHistory(
            id=r["id"],
            application_id=r["application_id"],
            initiator_id=r["initiator_id"],
            previous_status=ApplicationStatus(r["previous_status"]) if r["previous_status"] else None,
            new_status=ApplicationStatus(r["new_status"]),
            comment=r["comment"],
            changed_at=datetime.fromisoformat(r["changed_at"]),
        )

    @staticmethod
    def _row_to_revision(r: sqlite3.Row) -> RevisionRequest:
        return RevisionRequest(
            id=r["id"],
            application_id=r["application_id"],
            officer_id=r["officer_id"],
            required_changes=r["required_changes"],
            is_resolved=bool(r["is_resolved"]),
            requested_at=datetime.fromisoformat(r["requested_at"]),
            resolved_at=datetime.fromisoformat(r["resolved_at"]) if r["resolved_at"] else None,
        )

    @staticmethod
    def _row_to_patent(r: sqlite3.Row) -> Patent:
        return Patent(
            id=r["id"],
            application_id=r["application_id"],
            applicant_id=r["applicant_id"],
            issued_officer_id=r["issued_officer_id"],
            series=r["series"],
            number=r["number"],
            full_name=r["full_name"],
            birth_date=date.fromisoformat(r["birth_date"]),
            citizenship=r["citizenship"],
            passport_data=r["passport_data"],
            territory=r["territory"],
            issue_date=date.fromisoformat(r["issue_date"]),
            pickup_deadline=date.fromisoformat(r["pickup_deadline"]),
            picked_up_at=datetime.fromisoformat(r["picked_up_at"]) if r["picked_up_at"] else None,
            is_verified_by_applicant=bool(r["is_verified_by_applicant"]),
            is_data_correct=bool(r["is_data_correct"]),
        )

    @staticmethod
    def _row_to_typo(r: sqlite3.Row) -> TypoCorrectionRequest:
        return TypoCorrectionRequest(
            id=r["id"],
            patent_id=r["patent_id"],
            applicant_id=r["applicant_id"],
            officer_id=r["officer_id"],
            field_name=r["field_name"],
            current_value=r["current_value"],
            expected_value=r["expected_value"],
            typo_description=r["typo_description"],
            status=TypoRequestStatus(r["status"]),
            officer_response=r["officer_response"],
            created_at=datetime.fromisoformat(r["created_at"]),
            resolved_at=datetime.fromisoformat(r["resolved_at"]) if r["resolved_at"] else None,
        )
