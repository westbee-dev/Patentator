# Лабораторная работа № 5. Диаграмма классов приложения

**Тема №6:** Подача заявления и получение патента.

```mermaid
classDiagram
    direction TB

    class Role {
        <<enumeration>>
        APPLICANT
        OFFICER
    }

    class PaymentStatus {
        <<enumeration>>
        PENDING
        CONFIRMED
        FAILED
    }

    class ApplicationStatus {
        <<enumeration>>
        SUBMITTED
        UNDER_REVIEW
        NEEDS_REVISION
        APPROVED
        REJECTED
    }

    class DocumentType {
        <<enumeration>>
        PASSPORT_TRANSLATION
        MIGRATION_CARD
        MEDICAL_CERTIFICATE
        LANGUAGE_CERTIFICATE
        NDFL_RECEIPT
    }

    class TypoRequestStatus {
        <<enumeration>>
        NEW
        APPROVED
        REJECTED
    }

    class Division {
        -int id
        -string divisionType
        -string name
        -string address
        -string servicedTerritory
        +servesAddress(stayAddress) bool
    }

    class User {
        -int id
        -string phone
        -Role role
        -int divisionId
        -string fullName
        -date birthDate
        -string citizenship
        -string passportSeries
        -string passportNumber
        -bool isHqs
        -bool isHqsFamily
        -bool isResettlement
        -bool isResettlementFamily
        -date entryDate
        -string stayAddress
        -datetime registeredAt
        +isEligibleForPatent() bool
        +isEntryWithin30Days(currentDate) bool
        +belongsToDivision(divisionId) bool
    }

    class Session {
        -string tokenHash
        -int userId
        -Role role
        -datetime expiresAt
        +isValid(now) bool
    }

    class SmsConfirmation {
        -int id
        -int userId
        -string phone
        -string code
        -bool isConfirmed
        -datetime createdAt
        -datetime expiresAt
        +verify(code) bool
        +attachToUser(userId) void
    }

    class NdflPayment {
        -int id
        -int applicantId
        -decimal amount
        -int paidMonthsCount
        -string externalTxId
        -string receiptNumber
        -string receiptFileUrl
        -PaymentStatus paymentStatus
        -datetime paymentDate
        -int activeApplicationId
        +createPending(applicantId, amount, paidMonthsCount) NdflPayment$
        +attachExternalTx(externalTxId) void
        +markConfirmed(receiptNumber, receiptFileUrl, paymentDate) void
        +markFailed() void
        +isAvailableForApplication(applicantId) bool
        +bindToApplication(applicationId) void
        +releaseLockOnReject(applicationId) void
    }

    class PatentApplication {
        -int id
        -int applicantId
        -int officerId
        -int ndflPaymentId
        -int divisionId
        -string divisionType
        -string divisionAddress
        -date entryDate
        -string stayAddress
        -string passportSeries
        -string passportNumber
        -date submissionDeadline
        -ApplicationStatus currentStatus
        -bool isOverdue
        -string decisionComment
        -datetime submittedAt
        -datetime updatedAt
        +createSubmitted(applicantId, command, division, ndflPaymentId, deadlineInfo) ChangeBundle$
        +startReview(officerId) ChangeBundle
        +requestRevision(officerId, instructions) ChangeBundle
        +resubmitWithRevision(revisionRequest, command, division, deadlineInfo) ChangeBundle
        +approve(officerId, patent) ChangeBundle
        +reject(officerId, reason, ndflPayment) ChangeBundle
    }

    class ApplicationDocument {
        -int id
        -int applicationId
        -int revisionRequestId
        -DocumentType docType
        -string fileName
        -string fileUrl
        -bool isVerified
        -datetime uploadedAt
        +markVerified(verified) void
    }

    class RevisionRequest {
        -int id
        -int applicationId
        -int officerId
        -string requiredChanges
        -bool isResolved
        -datetime requestedAt
        -datetime resolvedAt
        +markResolved() void
    }

    class StatusHistory {
        -int id
        -int applicationId
        -int initiatorId
        -ApplicationStatus previousStatus
        -ApplicationStatus newStatus
        -string comment
        -datetime changedAt
    }

    class Patent {
        -int id
        -int applicationId
        -int applicantId
        -int issuedOfficerId
        -string series
        -string number
        -string fullName
        -date birthDate
        -string citizenship
        -string passportData
        -string territory
        -date issueDate
        -date pickupDeadline
        -datetime pickedUpAt
        -bool isVerifiedByApplicant
        -bool isDataCorrect
        +recordPickup(officerId, verified, isCorrect) void
        +applyTypoCorrection(fieldName, expectedValue) void
    }

    class TypoCorrectionRequest {
        -int id
        -int patentId
        -int applicantId
        -int officerId
        -string fieldName
        -string currentValue
        -string expectedValue
        -string typoDescription
        -TypoRequestStatus status
        -string officerResponse
        -datetime createdAt
        -datetime resolvedAt
        +resolve(officerId, approved, responseText) void
    }

    class PatentApplicationForm {
        -SubmitApplicationCommand command
        +initiateNdflPayment(sessionToken, command) PaymentInitiationResult
        +confirmNdflPayment(sessionToken, paymentId) PaymentRegistrationResult
        +loadRevisionRequest(sessionToken, appId) RevisionRequest
        +submitApplication(sessionToken, command) SubmitResult
        +submitRevision(sessionToken, command) SubmitResult
        +showSubmissionResult(result) void
        +showValidationErrors(errors) void
    }

    class AuthController {
        +requestSmsCode(phone) SmsRequestResult
        +register(command) AuthResult
        +login(phone, smsCode) AuthResult
    }

    class PatentController {
        +initiateNdflPayment(sessionToken, command) PaymentInitiationResult
        +confirmNdflPayment(sessionToken, paymentId) PaymentRegistrationResult
        +getApplicantPayments(sessionToken) NdflPayment[]
        +listDivisionsByStayAddress(sessionToken, stayAddress) Division[]
        +submitApplication(sessionToken, command) SubmitResult
        +getApplicationCard(sessionToken, appId) ApplicationCardView
        +getOpenRevisionRequest(sessionToken, appId) RevisionRequest
        +submitRevision(sessionToken, command) SubmitResult
        +getApplicantApplications(sessionToken) PatentApplication[]
        +getApplicationHistory(sessionToken, appId) StatusHistory[]
        +getPatentDetails(sessionToken, patentId) PatentDetailsView
        +reportTypo(sessionToken, command) TypoResult
    }

    class OfficerController {
        +listPendingApplications(sessionToken) ApplicationSummaryView[]
        +getApplicationCard(sessionToken, appId) ApplicationCardView
        +startReview(sessionToken, appId) ReviewResult
        +requestRevision(sessionToken, appId, instructions) ReviewResult
        +approveApplication(sessionToken, appId) DecisionResult
        +rejectApplication(sessionToken, appId, reason) DecisionResult
        +recordPatentPickup(sessionToken, patentId, isVerifiedByApplicant, isDataCorrect) DecisionResult
        +listOpenTypoRequests(sessionToken) TypoCorrectionRequest[]
        +resolveTypoRequest(sessionToken, typoId, isApproved, comment) TypoResult
    }

    class AuthService {
        +requestSmsCode(phone) SmsRequestResult
        +register(command) AuthResult
        +login(phone, smsCode) AuthResult
        +requireApplicant(sessionToken) AuthResult
        +requireOfficer(sessionToken) AuthResult
    }

    class PatentApplicationService {
        +initiateNdflPayment(applicantId, command) PaymentInitiationResult
        +confirmNdflPayment(applicantId, paymentId) PaymentRegistrationResult
        +listDivisionsByStayAddress(stayAddress) Division[]
        +getApplicationCard(applicantId, appId) ApplicationCardView
        +getOpenRevisionRequest(applicantId, appId) RevisionRequest
        +submit(applicantId, command) SubmitResult
        +submitRevision(applicantId, command) SubmitResult
        +reportTypo(applicantId, command) TypoResult
    }

    class PatentOfficerService {
        +getPendingQueue(officerId) ApplicationSummaryView[]
        +getApplicationDetails(officerId, appId) ApplicationCardView
        +startReview(officerId, appId) ReviewResult
        +requestRevision(officerId, appId, instructions) ReviewResult
        +approve(officerId, appId) DecisionResult
        +reject(officerId, appId, reason) DecisionResult
        +recordPatentPickup(officerId, patentId, isVerifiedByApplicant, isDataCorrect) DecisionResult
        +getOpenTypoRequests(officerId) TypoCorrectionRequest[]
        +resolveTypo(officerId, typoId, isApproved, comment) TypoResult
    }

    class PaymentGatewayClient {
        +createPaymentSession(paymentId, amount, applicantId) PaymentSessionInfo
        +fetchReceipt(externalTxId) GatewayReceiptResult
    }

    class PatentRulesPolicy {
        +checkEligibility(profile) EligibilityResult
        +calculateDeadline(entryDate, referenceDate) DeadlineInfo
        +calculatePatentPickupDeadline(entryDate) date
    }

    class ApplicationValidator {
        +validatePaymentInitiation(command) ValidationResult
        +validate(command) ValidationResult
        +validateRevision(command) ValidationResult
    }

    class PatentRepository {
        +findDivisionById(id) Division
        +findDivisionsByTerritory(stayAddress) Division[]
        +findUserByPhone(phone) User
        +saveUser(user) User
        +saveSmsConfirmation(sms) SmsConfirmation
        +findLatestSmsConfirmation(phone) SmsConfirmation
        +saveSession(session) void
        +findSessionByTokenHash(tokenHash) Session
        +findApplicantById(id) User
        +findOfficerById(id) User
        +findUsableNdflPayment(paymentId, applicantId) NdflPayment
        +findPaymentById(paymentId) NdflPayment
        +findPaymentByExternalTxId(externalTxId) NdflPayment
        +findPaymentByReceiptNumber(receiptNumber) NdflPayment
        +getPaymentsByApplicantId(applicantId) NdflPayment[]
        +saveNdflPayment(payment) NdflPayment
        +tryBindPaymentToApplication(paymentId, applicationId) bool
        +getById(id) PatentApplication
        +getApplicationsByApplicantId(applicantId) PatentApplication[]
        +getDocumentsByAppId(appId) ApplicationDocument[]
        +getHistoryByAppId(appId) StatusHistory[]
        +getRevisionRequestsByAppId(appId) RevisionRequest[]
        +findOpenRevisionRequestByAppId(appId) RevisionRequest
        +getPendingQueueByDivision(divisionId) PatentApplication[]
        +saveBundle(bundle) SaveResult
        +getPatentById(patentId) Patent
        +findPatentByApplicationId(appId) Patent
        +savePatent(patent) void
        +saveTypoRequest(request) void
        +getTypoById(id) TypoCorrectionRequest
        +getTyposByPatentId(patentId) TypoCorrectionRequest[]
        +getOpenTyposByDivision(divisionId) TypoCorrectionRequest[]
        +beginTransaction() void
        +commit() void
        +rollback() void
    }

    class RegisterProfileCommand {
        +string phone
        +string smsCode
        +string fullName
        +date birthDate
        +string citizenship
        +string passportSeries
        +string passportNumber
        +bool isHqs
        +bool isHqsFamily
        +bool isResettlement
        +bool isResettlementFamily
        +date entryDate
        +string stayAddress
    }

    class InitiateNdflPaymentCommand {
        +decimal amount
        +int paidMonthsCount
    }

    class SubmitApplicationCommand {
        +int paymentId
        +int divisionId
        +date entryDate
        +string stayAddress
        +string passportSeries
        +string passportNumber
        +NewDocument[] documents
    }

    class SubmitRevisionCommand {
        +int applicationId
        +int revisionRequestId
        +int updatedDivisionId
        +date updatedEntryDate
        +string updatedStayAddress
        +string updatedPassportSeries
        +string updatedPassportNumber
        +string applicantComment
        +NewDocument[] newDocuments
    }

    class ReportTypoCommand {
        +int patentId
        +string fieldName
        +string expectedValue
        +string typoDescription
    }

    class NewDocument {
        +DocumentType docType
        +string fileName
        +bytes content
    }

    class ChangeBundle {
        +PatentApplication application
        +NdflPayment updatedPayment
        +ApplicationDocument[] documents
        +StatusHistory historyRecord
        +RevisionRequest revisionRequest
        +Patent generatedPatent
    }

    class DeadlineInfo {
        +date dueDate
        +bool isOverdue
    }

    class EligibilityResult {
        +bool isApplicable
        +string refusalReason
    }

    class SmsRequestResult {
        +bool isSuccess
        +string message
    }

    class AuthResult {
        +bool isSuccess
        +int userId
        +Role role
        +string sessionToken
        +string errorMessage
    }

    class ValidationResult {
        +bool isValid
        +string[] fieldErrors
    }

    class PaymentSessionInfo {
        +string externalTxId
        +string paymentUrl
    }

    class GatewayReceiptResult {
        +bool isPaid
        +string receiptNumber
        +string receiptFileUrl
        +datetime paidAt
    }

    class PaymentInitiationResult {
        +bool isSuccess
        +int paymentId
        +string paymentUrl
        +string errorMessage
    }

    class PaymentRegistrationResult {
        +bool isSuccess
        +int paymentId
        +PaymentStatus paymentStatus
        +string receiptNumber
        +string receiptFileUrl
        +string errorMessage
    }

    class SubmitResult {
        +bool isSuccess
        +int applicationId
        +date dueDate
        +string status
        +bool isOverdue
        +string errorMessage
    }

    class ReviewResult {
        +bool isSuccess
        +ApplicationStatus newStatus
        +string message
    }

    class DecisionResult {
        +bool isSuccess
        +int patentId
        +string status
        +string message
    }

    class TypoResult {
        +bool isSuccess
        +string message
    }

    class SaveResult {
        +bool isSuccess
        +int applicationId
        +int patentId
        +string errorMessage
    }

    class ApplicationSummaryView {
        +int applicationId
        +string applicantFullName
        +string citizenship
        +date entryDate
        +date submissionDeadline
        +bool isOverdue
        +ApplicationStatus status
        +datetime submittedAt
    }

    class ApplicationCardView {
        +PatentApplication application
        +User applicantProfile
        +NdflPayment payment
        +ApplicationDocument[] documents
        +StatusHistory[] history
        +RevisionRequest openRevisionRequest
        +RevisionRequest[] revisionRequests
        +int patentId
    }

    class PatentDetailsView {
        +Patent patent
        +bool canReportTypo
        +TypoCorrectionRequest[] typoRequests
    }

    Division "0..1" -- "0..*" User : employs
    Division "1" -- "0..*" PatentApplication : receives

    User "1" -- "0..*" Session : holds
    User "0..1" -- "0..*" SmsConfirmation : verifies
    User "1" -- "0..*" NdflPayment : pays
    User "1" -- "0..*" PatentApplication : submits
    User "0..1" -- "0..*" PatentApplication : reviews
    User "1" -- "0..*" StatusHistory : initiates
    User "1" -- "0..*" Patent : owns
    User "1" -- "0..*" TypoCorrectionRequest : reports
    User "0..1" -- "0..*" TypoCorrectionRequest : resolves

    NdflPayment "1" -- "0..*" PatentApplication : funds

    PatentApplication "1" *-- "1..*" ApplicationDocument : contains
    PatentApplication "1" *-- "1..*" StatusHistory : tracks
    PatentApplication "1" *-- "0..*" RevisionRequest : requires
    PatentApplication "1" o-- "0..1" Patent : results in
    Patent "1" *-- "0..*" TypoCorrectionRequest : has

    PatentApplicationForm ..> PatentController : calls
    PatentApplicationForm ..> InitiateNdflPaymentCommand : creates
    PatentApplicationForm ..> SubmitApplicationCommand : creates
    PatentApplicationForm ..> SubmitRevisionCommand : creates

    AuthController ..> AuthService : delegates
    AuthController ..> RegisterProfileCommand : passes

    PatentController ..> AuthService : verifies session
    PatentController ..> PatentApplicationService : delegates
    PatentController ..> InitiateNdflPaymentCommand : passes
    PatentController ..> SubmitApplicationCommand : passes
    PatentController ..> SubmitRevisionCommand : passes
    PatentController ..> ReportTypoCommand : passes
    PatentController ..> PatentRepository : reads views

    OfficerController ..> AuthService : verifies session
    OfficerController ..> PatentOfficerService : delegates

    PatentApplicationService ..> PatentRulesPolicy : checks rules
    PatentApplicationService ..> ApplicationValidator : validates input
    PatentApplicationService ..> PaymentGatewayClient : initiates and fetches receipt
    PatentApplicationService ..> PatentRepository : persists data
    PatentApplicationService ..> NdflPayment : creates and binds
    PatentApplicationService ..> PatentApplication : creates and updates
    PatentApplicationService ..> TypoCorrectionRequest : creates
    PatentApplicationService ..> ChangeBundle : prepares

    PaymentGatewayClient ..> PaymentSessionInfo : returns
    PaymentGatewayClient ..> GatewayReceiptResult : returns

    PatentOfficerService ..> PatentRulesPolicy : checks deadlines
    PatentOfficerService ..> PatentRepository : accesses and saves
    PatentOfficerService ..> PatentApplication : reviews and decides
    PatentOfficerService ..> NdflPayment : locks or releases
    PatentOfficerService ..> Patent : issues and records pickup
    PatentOfficerService ..> TypoCorrectionRequest : resolves
    PatentOfficerService ..> ChangeBundle : prepares

    AuthService ..> PatentRepository : queries users
    AuthService ..> Session : manages
    AuthService ..> SmsConfirmation : confirms

    PatentApplication ..> ChangeBundle : generates
    PatentRepository ..> ChangeBundle : saves atomically
    PatentRepository ..> SaveResult : returns

    User ..> Role
    NdflPayment ..> PaymentStatus
    PatentApplication ..> ApplicationStatus
    ApplicationDocument ..> DocumentType
    TypoCorrectionRequest ..> TypoRequestStatus
```

## 1. Границы модели и нотация

Диаграмма классов приложения определяет структуру объектно-ориентированной модели информационной системы предоставления государственной услуги по теме № 6 «Подача заявления и получение патента» (пункты 6.1–6.3 раздела 6 дорожной карты):

- **Пункт 6.1.** Инициация первого авансового платежа НДФЛ за первый месяц действия патента, переход во внешний платёжный шлюз (`PaymentGatewayClient`), проведение оплаты в банке, получение банковского документа об оплате (`receiptNumber`, `receiptFileUrl`) и сохранение подтверждённого платежа `NdflPayment` за заявителем до подачи заявления.
- **Пункт 6.2.** Подача заявления на выдачу патента с комплектом документов и выбранным свободным платежом НДФЛ в выбранное подразделение МВД или ФГУП «ПВС» МВД России (`Division`) в течение 30 календарных дней со дня въезда в РФ, рассмотрение заявления сотрудником своего подразделения и обработка доработки как по файлам, так и по анкетным данным самого заявления.
- **Пункт 6.3.** Очная выдача готового патента в подразделении, подтверждение получения и проверка персональных данных в течение 45 календарных дней со дня въезда в РФ, а также обработка запросов на исправление опечаток.

Модель полностью согласована с предыдущими артефактами проекта:
- с [диаграммой прецедентов](use_case.md) (`lab01`), реализуя сценарии входа по телефону и SMS (`UC_Auth`, `UC_SMS`), регистрации подтверждённого платежа НДФЛ (`UC_PayNDFL`), подачи заявления (`UC_Apply`), прикрепления документов и квитанции (`UC_AttachDocs`), проверки инспектором (`UC_Review`), запроса доработки (`UC_RequestFix`), исправления анкеты и файлов (`UC_FixApp`), просмотра истории (`UC_History`), вынесения решения (`UC_Decision`), очного получения патента и сверки данных (`UC_GetPatent`, `UC_CheckData`) и запроса об опечатках (`UC_ReportError`);
- с [ER-диаграммой](er.md) (`lab02`), сохраняя соответствие доменных сущностей и связей, включая кратность `1` к `0..*` между платежом НДФЛ и заявлениями (`Авансовый_платеж_НДФЛ ||--o{ Заявление_на_патент`);
- с [системной последовательностью](system_sequence.md) (`lab03`) и [диаграммой последовательностей классов](class_sequence.md) (`lab04`), сохраняя имена классов-участников, сигнатуры операций, контракты возвращаемых типов и управление транзакциями.

В нотации Mermaid `+` обозначает открытый член (метод или свойство DTO), `-` — закрытое поле, `$` в конце сигнатуры — статический метод (фабрику класса). Сплошная линия (`--`) обозначает ассоциацию с указанием кратности на обоих концах, закрашенный ромб (`*--`) — композицию (сильная связь владения частью целым), прозрачный ромб (`o--`) — агрегацию, пунктирная стрелка (`..>`) — зависимость использования.

## 2. Распределение ответственности классов и исправление архитектурных ограничений

Архитектура выстроена по слоистой схеме (UI/Form → Controllers → Application Services → Domain & Policies → Repository) с применением шаблонов GRASP:

| Класс / Слой | Назначение и распределение ответственности |
| --- | --- |
| `PatentApplicationForm` | Экранный компонент заявителя: инициирует оплату НДФЛ (`initiateNdflPayment`) и подтверждает получение банковской квитанции (`confirmNdflPayment`), загружает открытый запрос на доработку (`loadRevisionRequest`), подаёт первичное заявление (`submitApplication`) и исправленную версию после возврата (`submitRevision`). |
| `AuthController`, `AuthService`, `Session`, `SmsConfirmation` | Регистрация и вход по номеру телефона и SMS-коду (`123456` в учебной реализации), проверка ролевой принадлежности (`requireApplicant`, `requireOfficer`) и извлечение идентификатора пользователя исключительно из проверенной сессии. При запросе кода (`requestSmsCode(phone)`) создаётся и сохраняется через `PatentRepository.saveSmsConfirmation` запись `SmsConfirmation` с `userId = null` (кратность `0..1` со стороны `User`). При входе (`login(phone, smsCode)`) `AuthService` загружает последнюю запись через `PatentRepository.findLatestSmsConfirmation(phone)`, проверяет код через `sms.verify(smsCode)`, **находит профиль пользователя по подтверждённому номеру телефона через `PatentRepository.findUserByPhone(phone)`**, создаёт новый `Session` (`userId = user.id`, `role = user.role`, `tokenHash`, `expiresAt`) и сохраняет его через `PatentRepository.saveSession(session)`, возвращая `AuthResult` с токеном сессии. При регистрации (`register(command)`) `AuthService` после проверки кода и отсутствия существующего профиля по `findUserByPhone` создаёт и сохраняет `User` (`saveUser`), привязывает `SmsConfirmation` через `attachToUser(user.id)` и аналогично создаёт и сохраняет новую `Session`. Проверка токена в `requireApplicant` и `requireOfficer` выполняется через `findSessionByTokenHash(tokenHash)` и `session.isValid(now)`. |
| `PatentController` | Входная точка операций заявителя: инициация оплаты и подтверждение квитанции НДФЛ по п. 6.1, просмотр списка своих платежей (`getApplicantPayments` → `PatentRepository.getPaymentsByApplicantId`), подача заявления, просмотр карточки заявления (`getApplicationCard`) и открытого запроса на доработку (`getOpenRevisionRequest`), отправка доработки (с исправлением полей заявления и файлов), просмотр списка своих заявлений (`getApplicantApplications` → `PatentRepository.getApplicationsByApplicantId`) и истории статусов (`getApplicationHistory` с проверкой владельца и загрузкой через `PatentRepository.getHistoryByAppId`), просмотр патента (`getPatentDetails` с проверкой владельца) и подача запроса об опечатках. |
| `OfficerController` | Входная точка сотрудника МВД / ПВС МВД: получение очереди своего подразделения без передачи подразделения от клиента, просмотр карточки заявления, взятие в проверку (`startReview`), запрос доработки, одобрение/отказ, фиксация очной выдачи патента и сверки данных (`recordPatentPickup`), просмотр открытых обращений об опечатках своего подразделения (`listOpenTypoRequests`) и рассмотрение запросов об опечатках (`resolveTypoRequest`). |
| `PatentApplicationService` | Координирует сценарии заявителя: инициацию оплаты и получение банковской квитанции НДФЛ, загрузку карточки заявления и открытого запроса на доработку (с проверкой владельца), подачу заявления (с подстановкой реквизитов `Division` по `divisionId`), повторную подачу при доработке и создание запроса на исправление опечаток. |
| `PatentOfficerService` | Координирует сценарии сотрудника: загружает профиль инспектора и фильтрует очередь строго по его `officer.divisionId`, проверяет принадлежность заявления этому подразделению при проверке/решении/выдаче, при одобрении формирует объект `Patent` (с расчётом `pickupDeadline` через `PatentRulesPolicy`) и передаёт его в `PatentApplication.approve(officerId, patent)`, при отказе освобождает платёж НДФЛ, а также загружает открытые обращения об опечатках своего подразделения (`getOpenTypoRequests` → `PatentRepository.getOpenTyposByDivision(officer.divisionId)`). |
| `PaymentGatewayClient` | Адаптер интеграции с внешним платёжным шлюзом (`PaymentSystem` из `lab01`): создаёт платёжную сессию с URL оплаты (`createPaymentSession`) и получает от банка данные и файл сформированной квитанции (`fetchReceipt`) по п. 6.1. |
| `PatentRulesPolicy` | Эксперт предметных правил раздела 6: проверяет применимость услуги по гражданству и льготным статусам (ВКС, переселение), рассчитывает `submissionDeadline = entryDate + 30 дней` и признак просрочки `isOverdue` через `calculateDeadline(entryDate, referenceDate)` (при первичной подаче передаётся текущая дата подачи `currentDate`, а при доработке — дата первоначальной подачи `app.submittedAt`) и `pickupDeadline = entryDate + 45 дней` (п. 6.3). |
| `ApplicationValidator` | Проверяет параметры инициации оплаты (`validatePaymentInitiation`), реквизиты первичной подачи (`validate`) и данные/документы при доработке (`validateRevision`). |
| `PatentRepository` | Слой доступа к БД (Repository / Unit of Work): читает и сохраняет сущности, проверяет уникальность и доступность платежа НДФЛ, выполняет атомарную условную привязку платежа в БД (`tryBindPaymentToApplication(paymentId, applicationId)` с условием `activeApplicationId IS NULL`), фильтрует очередь по `divisionId` инспектора, находит открытый `RevisionRequest` по заявлению, загружает обращения об опечатках по патенту (`getTyposByPatentId`) и открытые обращения по подразделению (`getOpenTyposByDivision`) и атомарно фиксирует `ChangeBundle` в транзакции. Метод `saveBundle(bundle)` возвращает `SaveResult` — контракт исхода транзакции (`isSuccess`, присвоенный или обновлённый `applicationId`, `patentId` при наличии сгенерированного патента в пакете и `errorMessage` при откате), по которому вызывающий сервис формирует `SubmitResult`, `ReviewResult` или `DecisionResult` (а при первичной подаче использует `saveResult.applicationId` для последующей атомарной привязки платежа НДФЛ в той же транзакции). |
| `Division` | Справочник подразделений МВД и ПВС МВД, к которым приписаны инспекторы и из которого сервер подставляет `divisionType` и `address` в заявление по выбранному `divisionId`. |
| `User` | Пользователь системы (`APPLICANT` или `OFFICER`). Для сотрудника хранится привязка `divisionId` к его подразделению, определяющая доступную очередь заявлений (`belongsToDivision(divisionId)` проверяет принадлежность сотрудника подразделению). Методы `isEligibleForPatent()` и `isEntryWithin30Days(currentDate)` выполняют базовую доменную самопроверку профиля заявителя, дополняя `PatentRulesPolicy`, которая формирует детальные `EligibilityResult` и `DeadlineInfo`. |
| `NdflPayment` | Авансовый платёж НДФЛ (п. 6.1). Связан с одним заявителем (`applicantId`), хранит уникальный идентификатор банковской операции `externalTxId`, уникальный номер квитанции `receiptNumber`, ссылку на банковский документ `receiptFileUrl` и `activeApplicationId` для контроля блокировки: исторически на один платёж могут ссылаться несколько заявлений (`0..*`), но одновременно заблокирован платёж может быть только одним активным или одобренным заявлением. |
| `PatentApplication` | Корень агрегата заявления на патент (п. 6.2). Поле `officerId` остаётся `null` до вызова `startReview` (кратность `0..1` со стороны сотрудника), пока заявка ожидает в очереди (`SUBMITTED`). Хранит редактируемые при доработке поля заявления (`divisionId`, `divisionType`, `divisionAddress`, `entryDate`, `stayAddress`, `passportSeries`, `passportNumber`), `ndflPaymentId` и статус. |
| `ApplicationDocument`, `RevisionRequest`, `StatusHistory` | Вложения заявления (с опциональной привязкой к `revisionRequestId` и отметкой проверки инспектором `markVerified(verified)`), замечания сотрудника по доработке и неизменяемый журнал аудита переходов статусов. |
| `Patent`, `TypoCorrectionRequest` | Готовый патент (п. 6.3) со сроком явки 45 дней, фиксацией очной выдачи (`recordPickup`) и обработкой заявлений об опечатках. |

## 3. Ключевые сценарии и соответствие этапам 6.1–6.3

### 3.1. Пункт 6.1: Внесение аванса НДФЛ, получение банковской квитанции и переход к подаче
1. Заявитель нажимает «Оплатить аванс НДФЛ» на форме `PatentApplicationForm`, указывая сумму и количество оплачиваемых месяцев (`InitiateNdflPaymentCommand`), и вызывает `PatentController.initiateNdflPayment(sessionToken, command)`.
2. `AuthService.requireApplicant(sessionToken)` возвращает `applicantId` из проверенной сессии.
3. `PatentApplicationService.initiateNdflPayment(applicantId, command)` загружает профиль заявителя, проверяет применимость услуги в `PatentRulesPolicy.checkEligibility(profile)` (исключая ВКС, переселенцев и нецелевые гражданства) и валидирует параметры платежа в `ApplicationValidator.validatePaymentInitiation(command)`.
4. Присвоение `paymentId` и создание сессии оплаты выполняются в следующем порядке:
   - сначала фабрика `NdflPayment.createPending(applicantId, command.amount, command.paidMonthsCount)` создаёт локальную запись в статусе `PENDING`, и `PatentRepository.saveNdflPayment(payment)` сохраняет её в БД, **присваивая новый `payment.id` (`paymentId`)**;
   - затем сервис передаёт уже присвоенный `payment.id` в `PaymentGatewayClient.createPaymentSession(payment.id, command.amount, applicantId)`, получая от внешнего банка (`PaymentSystem` из `lab01`) `PaymentSessionInfo` (`externalTxId`, `paymentUrl`);
   - метод `payment.attachExternalTx(sessionInfo.externalTxId)` связывает внешний идентификатор операции `externalTxId` с сохранённым `payment.id`, и `PatentRepository.saveNdflPayment(payment)` фиксирует эту связку в БД. Сервис возвращает `PaymentInitiationResult` со ссылкой `paymentUrl` и `payment.id`.
5. Заявитель переходит по `paymentUrl` на страницу банка и вносит авансовый платёж. Банк проводит операцию и формирует банковский документ об оплате.
6. После возврата из банка (или по нажатию «Проверить оплату») `PatentApplicationForm` вызывает `PatentController.confirmNdflPayment(sessionToken, paymentId)` → `PatentApplicationService.confirmNdflPayment(applicantId, paymentId)`.
7. `PatentApplicationService` загружает платёж через `PatentRepository.findPaymentById(paymentId)` (проверяя `payment.applicantId == applicantId`), запрашивает у шлюза результат оплаты `PaymentGatewayClient.fetchReceipt(payment.externalTxId)` и получает `GatewayReceiptResult` (`isPaid`, `receiptNumber`, `receiptFileUrl`, `paidAt`). При `isPaid == true` вызывается `payment.markConfirmed(receiptNumber, receiptFileUrl, paidAt)` (статус переходит в `CONFIRMED`, `activeApplicationId = null`), а при отказе банка — `payment.markFailed()`, и `PatentRepository.saveNdflPayment(payment)` фиксирует платёж. В результате заявитель получает подтверждённый `paymentId` и банковскую квитанцию (`receiptNumber`, `receiptFileUrl`), которые затем использует при подаче заявления по п. 6.2 (доступные платежи и квитанции можно также запросить через `PatentController.getApplicantPayments`).

### 3.2. Подача заявления (`lab04`), очередь подразделения и назначение инспектора
1. Контракт `PatentController.submitApplication(sessionToken, command)` и внутренняя цепочка в `PatentApplicationService.submit(applicantId, command)` полностью сохраняют последовательность из [lab04](class_sequence.md). Перед подачей заявления форма запрашивает доступные подразделения по месту пребывания заявителя (`PatentController.listDivisionsByStayAddress(sessionToken, stayAddress)` → `PatentRepository.findDivisionsByTerritory(stayAddress)`), чтобы заявитель выбрал подразделение МВД или ПВС МВД, обслуживающее его адрес пребывания по п. 6.2. В команде `SubmitApplicationCommand` клиент передаёт только `divisionId` выбранного подразделения; `PatentApplicationService.submit` загружает `Division` через `PatentRepository.findDivisionById(command.divisionId)`, проверяет его существование и обслуживание указанного места пребывания (`division.servesAddress(command.stayAddress)`), вычисляет `deadlineInfo = PatentRulesPolicy.calculateDeadline(command.entryDate, currentDate)` (сравнивая предельный срок с датой подачи `currentDate`, сохраняемой в `submittedAt`), после чего передаёт найденный объект `division` в статическую фабрику `PatentApplication.createSubmitted(...)` (исключая рассинхронизацию или подмену реквизитов со стороны клиента).
2. При подаче заявления `PatentApplicationService.submit(applicantId, command)` вызывает статический фабричный метод класса `PatentApplication.createSubmitted(applicantId, command, division, ndflPayment.id, deadlineInfo)` (в сокращённой записи диаграммы `lab04` аргумент `division` опущен):
   - фабрика извлекает из переданного `division` идентификатор `division.id`, тип `division.divisionType` и адрес `division.address`, заполняя ими поля `divisionId`, `divisionType` и `divisionAddress` создаваемого `PatentApplication`, устанавливает статус `SUBMITTED`, а поле `officerId` оставляет пустым (`null` — кратность `0..1` со стороны проверяющего), отражая нахождение заявки в общей очереди подразделения `division.id`;
   - полученный ранее из `PatentRepository.findUsableNdflPayment(...)` объект `NdflPayment` сервис связывает с заявлением внутри открытой транзакции (`PatentRepository.beginTransaction()`): сначала `PatentApplicationService` вызывает `saveResult = PatentRepository.saveBundle(bundle)` (сохраняя заявку, документы и первую запись `StatusHistory` с `bundle.updatedPayment = null` и получая присвоенный БД `saveResult.applicationId`), затем обновляет доменный объект `ndflPayment.bindToApplication(saveResult.applicationId)` и выполняет в БД атомарную условную привязку `PatentRepository.tryBindPaymentToApplication(ndflPayment.id, saveResult.applicationId)`, которая обновляет строку платежа **только при `activeApplicationId IS NULL` (и `paymentStatus == CONFIRMED`)**. Если две одновременные подачи прошли предварительную проверку `findUsableNdflPayment` до транзакции, вторая транзакция при конфликте (когда `activeApplicationId` уже занят первой) получает `false` от `tryBindPaymentToApplication`, вызывает `PatentRepository.rollback()` — **сохранение второго заявления полностью откатывается**, а сервис возвращает ошибку занятости платежа; при `true` выполняется `PatentRepository.commit()`.
3. Инспектор запрашивает очередь через `OfficerController.listPendingApplications(sessionToken)` **без передачи `division` в параметрах**. `PatentOfficerService.getPendingQueue(officerId)` загружает запись сотрудника (`findOfficerById(officerId)`), считывает закреплённый за ним `officer.divisionId` и запрашивает только заявки этого подразделения (`PatentRepository.getPendingQueueByDivision(officer.divisionId)`).
4. Когда инспектор открывает заявку и запускает проверку (`OfficerController.startReview(sessionToken, appId)`), `PatentApplication.startReview(officerId)` заполняет `officerId` и переводит заявку из `SUBMITTED` в `UNDER_REVIEW`.

### 3.3. Повторное использование платежа НДФЛ после отказа и защита от дублей (целостность связей)
- На диаграмме связь `NdflPayment "1" -- "0..*" PatentApplication : funds` разрешает одному платежу фигурировать в истории нескольких заявлений, при этом каждое заявление всегда сохраняет обязательную ссылку `ndflPaymentId`.
- **Единственность записи на одну банковскую операцию:** поля `NdflPayment.externalTxId` и `NdflPayment.receiptNumber` имеют ограничение уникальности (проверяются через `PatentRepository.findPaymentByExternalTxId` и `findPaymentByReceiptNumber`). При повторном обращении к `confirmNdflPayment` по тому же `externalTxId` или попытке повторно учесть уже зарегистрированный `receiptNumber` система распознаёт существующую запись `NdflPayment` и возвращает её исходный `paymentId` (идемпотентность при повторном callback) либо отклоняет попытку дублирования. Таким образом, одна банковская операция всегда сохраняет ровно один `paymentId`, и обойти блокировку `activeApplicationId` повторной регистрацией квитанции невозможно.
- Правило «один платёж — только одно активное или одобренное заявление» обеспечивается полем `NdflPayment.activeApplicationId` (доменной проверкой `NdflPayment.isAvailableForApplication(applicantId)` и запросом `PatentRepository.findUsableNdflPayment(paymentId, applicantId)`, требующими `paymentStatus == CONFIRMED`, `applicantId == caller`, `activeApplicationId == null`):
  - предварительная проверка `PatentRepository.findUsableNdflPayment` до транзакции служит только ранним отсевом; при подаче заявления (`PatentApplicationService.submit`) внутри транзакции после `saveResult = PatentRepository.saveBundle(bundle)` (присваивающего `applicationId`) сервис вызывает `ndflPayment.bindToApplication(saveResult.applicationId)` и выполняет в БД условную привязку `PatentRepository.tryBindPaymentToApplication(ndflPayment.id, saveResult.applicationId)` строго при `activeApplicationId IS NULL` до `commit()`. Если две одновременные подачи прошли предварительную проверку, вторая при конфликте получает `false`, вызывает `PatentRepository.rollback()`, и сохранение второго заявления откатывается;
  - при одобрении (`approve`) блокировка сохраняется навсегда (платёж реализован в выданном патенте);
  - при отказе (`OfficerController.rejectApplication` → `PatentOfficerService.reject` → `PatentApplication.reject(officerId, reason, ndflPayment)`) ссылка `ndflPaymentId` в отклонённом `PatentApplication` **не стирается и не разрывается**, но вызывается `ndflPayment.releaseLockOnReject(app.id)`, сбрасывающий `activeApplicationId` обратно в `null`, и пакет сохраняется через `PatentRepository.saveBundle(bundle)`. В результате история отказа остаётся полностью аудируемой, а заявитель может повторно привязать тот же `paymentId` к новому заявлению.

### 3.4. Доработка заявления с исправлением и полей анкеты, и файлов
- При выявлении ошибок инспектор вызывает `OfficerController.requestRevision(sessionToken, appId, instructions)` → создаётся `RevisionRequest` (`isResolved = false`, `requiredChanges = instructions`), статус переходит в `NEEDS_REVISION`.
- **Получение открытого запроса заявителем:** когда заявитель открывает своё заявление в статусе `NEEDS_REVISION`, `PatentApplicationForm.loadRevisionRequest(sessionToken, appId)` запрашивает карточку заявления через `PatentController.getApplicationCard(sessionToken, appId)` (или напрямую открытый запрос через `PatentController.getOpenRevisionRequest(sessionToken, appId)`). `PatentApplicationService` проверяет принадлежность заявления текущему заявителю (`app.applicantId == applicantId`) и возвращает через `PatentRepository.findOpenRevisionRequestByAppId(appId)` активный `RevisionRequest` (с его `id` и текстом замечаний `requiredChanges`). Форма показывает заявителю указания инспектора `requiredChanges` и автоматически подставляет полученный `revisionRequest.id` в `SubmitRevisionCommand.revisionRequestId`.
- Заявитель исправляет замечания и отправляет ответ на этот конкретный запрос через `PatentController.submitRevision(sessionToken, command)`, передавая `SubmitRevisionCommand`, который содержит `applicationId`, `revisionRequestId`, **новые/исправленные документы (`newDocuments`) и редактируемые поля самого заявления**: `updatedDivisionId`, `updatedEntryDate`, `updatedStayAddress`, `updatedPassportSeries`, `updatedPassportNumber`, `applicantComment` (если подразделение или адрес пребывания изменены, список доступных подразделений снова выбирается через `listDivisionsByStayAddress`, а сервис загружает `division = PatentRepository.findDivisionById(command.updatedDivisionId)` и проверяет `division.servesAddress(command.updatedStayAddress)`).
- `PatentApplicationService.submitRevision(applicantId, command)` загружает заявление `app = PatentRepository.getById(command.applicationId)` (проверяя `app.applicantId == applicantId` и статус `NEEDS_REVISION`) и открытый запрос `revisionRequest = PatentRepository.findOpenRevisionRequestByAppId(command.applicationId)` (проверяя соответствие `revisionRequest.id == command.revisionRequestId`), валидирует команду через `ApplicationValidator.validateRevision(command)`, пересчитывает `DeadlineInfo` через `PatentRulesPolicy.calculateDeadline(command.updatedEntryDate, app.submittedAt)` (при исправлении даты въезда новый предельный срок `updatedEntryDate + 30 дней` сравнивается с датой первоначальной подачи `app.submittedAt`, а не с текущей датой доработки, поэтому поданное вовремя заявление не получит ложную отметку `isOverdue = true` после 30-го дня) и вызывает `app.resubmitWithRevision(revisionRequest, command, division, deadlineInfo)`. Доменный метод перезаписывает исправленные поля в `PatentApplication` (включая `divisionId`, `divisionType`, `divisionAddress` из переданного `division`), **очищает `officerId = null` при возврате в очередь (`SUBMITTED`), снимая назначение прежнего инспектора** (чтобы заявку, в том числе при смене подразделения, мог взять в работу сотрудник актуального `divisionId`), формирует новые `ApplicationDocument` (с `revisionRequestId = revisionRequest.id`), закрывает переданный `revisionRequest` вызовом `revisionRequest.markResolved()`, добавляет запись `StatusHistory` и возвращает `ChangeBundle`. Далее `PatentApplicationService` атомарно сохраняет весь `ChangeBundle` в транзакции через `PatentRepository.beginTransaction()`, `saveBundle(bundle)` и `commit()` (или `rollback()` при ошибке).

### 3.5. Пункт 6.3: Одобрение, просмотр патента, очная выдача (`recordPickup`) и исправление опечаток
- При положительном решении `OfficerController.approveApplication(sessionToken, appId)` делегирует операцию в `PatentOfficerService.approve(officerId, appId)`. Сервис загружает заявление и профиль заявителя, вычисляет `pickupDeadline = PatentRulesPolicy.calculatePatentPickupDeadline(app.entryDate)` (`entryDate + 45 дней`), **создаёт экземпляр `Patent`** (с `pickedUpAt = null`, паспортными и анкетными данными) и передаёт его в `PatentApplication.approve(officerId, patent)`. Доменный метод `approve` проверяет статус и назначение инспектора, переводит заявление в `APPROVED`, включает переданный `patent` в `ChangeBundle.generatedPatent` и добавляет запись `StatusHistory`, а `PatentRepository.saveBundle(bundle)` сохраняет всё атомарно и возвращает `SaveResult` с присвоенным `patentId`.
- В карточке одобренного заявления `ApplicationCardView` (`PatentController.getApplicationCard(sessionToken, appId)`) поле `patentId` заполняется идентификатором созданного патента (через `PatentRepository.findPatentByApplicationId(appId)`), по которому заявитель открывает сведения о выданном патенте через **`PatentController.getPatentDetails(sessionToken, card.patentId)`**. Контроллер проверяет сессию через `AuthService.requireApplicant(sessionToken)`, загружает патент через `PatentRepository.getPatentById(patentId)`, проверяет принадлежность патента текущему заявителю (`patent.applicantId == applicantId`), загружает **список обращений об опечатках именно по этому патенту через `PatentRepository.getTyposByPatentId(patentId)`** (заполняя `PatentDetailsView.typoRequests`) и устанавливает `canReportTypo = true` (для владельца патента подача обращения об опечатке доступна при выявлении неточности в бланке).
- **Очная выдача патента:** когда заявитель является в подразделение МВД за готовым бланком в пределах 45 дней от даты въезда, сотрудник открывает карточку одобренного заявления по номеру через `OfficerController.getApplicationCard(sessionToken, appId)` → `PatentOfficerService.getApplicationDetails(officerId, appId)` (с проверкой принадлежности заявления подразделению сотрудника; `ApplicationCardView.patentId` заполняется через `PatentRepository.findPatentByApplicationId(appId)`), предъявляет бланк для сверки персональных данных и фиксирует факт выдачи и результат сверки через **`OfficerController.recordPatentPickup(sessionToken, card.patentId, isVerifiedByApplicant, isDataCorrect)`** → `PatentOfficerService.recordPatentPickup(...)` → **`Patent.recordPickup(officerId, verified, isCorrect)`** (устанавливает `pickedUpAt`, `isVerifiedByApplicant`, `isDataCorrect`) и сохраняет изменения в `PatentRepository.savePatent(patent)`.
- Если при проверке (в том числе после выдачи) обнаружена опечатка в ФИО, дате рождения или паспорте, заявитель подаёт `ReportTypoCommand` через `PatentController.reportTypo(sessionToken, command)`. Сотрудник подразделения получает список открытых обращений об опечатках своего подразделения через **`OfficerController.listOpenTypoRequests(sessionToken)`** → `PatentOfficerService.getOpenTypoRequests(officerId)` → `PatentRepository.getOpenTyposByDivision(officer.divisionId)` (получая идентификатор `typoId`), после чего через `OfficerController.resolveTypoRequest(sessionToken, typoId, isApproved, comment)` → `PatentOfficerService.resolveTypo(...)` загружает обращение через `PatentRepository.getTypoById(typoId)`, проверяет принадлежность подразделению сотрудника, вызывает `TypoCorrectionRequest.resolve(...)`, а при подтверждении применяет правку к бланку (`Patent.applyTypoCorrection(fieldName, expectedValue)`), сохраняя обращение и патент в транзакции (`beginTransaction()`, `saveTypoRequest`, `savePatent`, `commit()`).

## 4. Жизненный цикл заявки и инварианты целостности

| Текущий статус | Допустимый следующий статус | Инициатор | Метод и эффект для платежа НДФЛ |
| --- | --- | --- | --- |
| *(Новое)* | `SUBMITTED` | Заявитель | `PatentApplication.createSubmitted(...)` формирует `ChangeBundle` (`officerId = null`, заявка в очереди `divisionId`); внутри открытой транзакции `PatentApplicationService` вызывает `saveResult = PatentRepository.saveBundle(bundle)`, затем `ndflPayment.bindToApplication(saveResult.applicationId)` и условную привязку в БД `PatentRepository.tryBindPaymentToApplication(ndflPayment.id, saveResult.applicationId)` (при `activeApplicationId IS NULL`); при успехе выполняется `commit()`, при конфликте — `rollback()`. |
| `SUBMITTED` | `UNDER_REVIEW` | Сотрудник МВД своего подразделения | `PatentApplication.startReview(officerId)`: назначается `officerId`, платеж остаётся заблокирован. |
| `UNDER_REVIEW` | `NEEDS_REVISION` | Сотрудник МВД | `PatentApplication.requestRevision(...)`: создаётся `RevisionRequest`, платеж остаётся заблокирован. |
| `NEEDS_REVISION` | `SUBMITTED` | Заявитель | `PatentApplication.resubmitWithRevision(revisionRequest, ...)`: обновляются поля заявления (включая реквизиты `Division`), формируются новые документы, закрывается `revisionRequest.markResolved()`, пересчитывается срок, `officerId` сбрасывается в `null`; `PatentApplicationService` сохраняет `ChangeBundle` через `PatentRepository.saveBundle`, платёж остаётся заблокирован. |
| `UNDER_REVIEW` | `APPROVED` | Сотрудник МВД | `PatentOfficerService.approve(...)` создаёт `Patent` (`pickupDeadline = entryDate + 45 дн.`) и передаёт его в `PatentApplication.approve(officerId, patent)`; заявка переходит в `APPROVED`, `Patent` сохраняется в `ChangeBundle`, платёж остаётся окончательно связан. |
| `UNDER_REVIEW` | `REJECTED` | Сотрудник МВД | `PatentApplication.reject(...)`: в заявке сохраняется `ndflPaymentId`, но `ndflPayment.releaseLockOnReject` снимает активную блокировку для повторного использования. |



