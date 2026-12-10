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
        -string receiptNumber
        -string receiptFileUrl
        -PaymentStatus paymentStatus
        -datetime paymentDate
        -int activeApplicationId
        +createConfirmed(applicantId, command, receiptFileUrl) NdflPayment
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
        +createSubmitted(applicantId, command, ndflPaymentId, deadlineInfo) ChangeBundle
        +startReview(officerId) ChangeBundle
        +requestRevision(officerId, instructions) ChangeBundle
        +resubmitWithRevision(revisionId, command, deadlineInfo) ChangeBundle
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
        +registerNdflPayment(sessionToken, command) PaymentRegistrationResult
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
        +registerNdflPayment(sessionToken, command) PaymentRegistrationResult
        +getApplicantPayments(sessionToken) NdflPayment[]
        +submitApplication(sessionToken, command) SubmitResult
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
        +registerNdflPayment(applicantId, command) PaymentRegistrationResult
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
        +resolveTypo(officerId, typoId, isApproved, comment) TypoResult
    }

    class PaymentGatewayClient {
        +verifyReceipt(receiptNumber, amount) bool
    }

    class PatentRulesPolicy {
        +checkEligibility(profile) EligibilityResult
        +calculateDeadline(entryDate, currentDate) DeadlineInfo
        +calculatePatentPickupDeadline(entryDate) date
    }

    class ApplicationValidator {
        +validatePaymentReceipt(command) ValidationResult
        +validate(command) ValidationResult
        +validateRevision(command) ValidationResult
    }

    class PatentRepository {
        +findDivisionById(id) Division
        +findApplicantById(id) User
        +findOfficerById(id) User
        +findUsableNdflPayment(paymentId, applicantId) NdflPayment
        +findPaymentById(paymentId) NdflPayment
        +getPaymentsByApplicantId(applicantId) NdflPayment[]
        +saveNdflPayment(payment) NdflPayment
        +getById(id) PatentApplication
        +getApplicationsByApplicantId(applicantId) PatentApplication[]
        +getDocumentsByAppId(appId) ApplicationDocument[]
        +getHistoryByAppId(appId) StatusHistory[]
        +getRevisionRequestsByAppId(appId) RevisionRequest[]
        +getPendingQueueByDivision(divisionId) PatentApplication[]
        +saveBundle(bundle) SaveResult
        +getPatentById(patentId) Patent
        +savePatent(patent) void
        +saveTypoRequest(request) void
        +getTypoById(id) TypoCorrectionRequest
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

    class RegisterNdflPaymentCommand {
        +decimal amount
        +int paidMonthsCount
        +string receiptNumber
        +string receiptFileName
        +bytes receiptContent
        +datetime paymentDate
    }

    class SubmitApplicationCommand {
        +int paymentId
        +int divisionId
        +string divisionType
        +string divisionAddress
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
        +string updatedDivisionType
        +string updatedDivisionAddress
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

    class PaymentRegistrationResult {
        +bool isSuccess
        +int paymentId
        +PaymentStatus paymentStatus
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
        +RevisionRequest[] revisionRequests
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
    PatentApplicationForm ..> RegisterNdflPaymentCommand : creates
    PatentApplicationForm ..> SubmitApplicationCommand : creates
    PatentApplicationForm ..> SubmitRevisionCommand : creates

    AuthController ..> AuthService : delegates
    AuthController ..> RegisterProfileCommand : passes

    PatentController ..> AuthService : verifies session
    PatentController ..> PatentApplicationService : delegates
    PatentController ..> RegisterNdflPaymentCommand : passes
    PatentController ..> SubmitApplicationCommand : passes
    PatentController ..> SubmitRevisionCommand : passes
    PatentController ..> ReportTypoCommand : passes
    PatentController ..> PatentRepository : reads views

    OfficerController ..> AuthService : verifies session
    OfficerController ..> PatentOfficerService : delegates

    PatentApplicationService ..> PatentRulesPolicy : checks rules
    PatentApplicationService ..> ApplicationValidator : validates input
    PatentApplicationService ..> PaymentGatewayClient : confirms receipt
    PatentApplicationService ..> PatentRepository : persists data
    PatentApplicationService ..> NdflPayment : registers and binds
    PatentApplicationService ..> PatentApplication : creates and updates
    PatentApplicationService ..> TypoCorrectionRequest : creates
    PatentApplicationService ..> ChangeBundle : prepares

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

    User ..> Role
    NdflPayment ..> PaymentStatus
    PatentApplication ..> ApplicationStatus
    ApplicationDocument ..> DocumentType
    TypoCorrectionRequest ..> TypoRequestStatus
```

## 1. Границы модели и нотация

Диаграмма классов приложения определяет структуру объектно-ориентированной модели информационной системы предоставления государственной услуги по теме № 6 «Подача заявления и получение патента» (пункты 6.1–6.3 раздела 6 дорожной карты):

- **Пункт 6.1.** Внесение первого авансового платежа НДФЛ за первый месяц действия патента, подтверждение банковской квитанции через платёжный шлюз и сохранение подтверждённого платежа `NdflPayment` за заявителем до подачи заявления.
- **Пункт 6.2.** Подача заявления на выдачу патента с комплектом документов и выбранным свободным платежом НДФЛ в выбранное подразделение МВД или ФГУП «ПВС» МВД России (`Division`) в течение 30 календарных дней со дня въезда в РФ, рассмотрение заявления сотрудником своего подразделения и обработка доработки как по файлам, так и по анкетным данным самого заявления.
- **Пункт 6.3.** Очная выдача готового патента в подразделении, подтверждение получения и проверка персональных данных в течение 45 календарных дней со дня въезда в РФ, а также обработка запросов на исправление опечаток.

Модель полностью согласована с предыдущими артефактами проекта:
- с [диаграммой прецедентов](use_case.md) (`lab01`), реализуя сценарии входа по телефону и SMS (`UC_Auth`, `UC_SMS`), регистрации подтверждённого платежа НДФЛ (`UC_PayNDFL`), подачи заявления (`UC_Apply`), прикрепления документов и квитанции (`UC_AttachDocs`), проверки инспектором (`UC_Review`), запроса доработки (`UC_RequestFix`), исправления анкеты и файлов (`UC_FixApp`), просмотра истории (`UC_History`), вынесения решения (`UC_Decision`), очного получения патента и сверки данных (`UC_GetPatent`, `UC_CheckData`) и запроса об опечатках (`UC_ReportError`);
- с [ER-диаграммой](er.md) (`lab02`), сохраняя соответствие доменных сущностей и связей, включая кратность `1` к `0..*` между платежом НДФЛ и заявлениями (`Авансовый_платеж_НДФЛ ||--o{ Заявление_на_патент`);
- с [системной последовательностью](system_sequence.md) (`lab03`) и [диаграммой последовательностей классов](class_sequence.md) (`lab04`), сохраняя имена классов-участников, сигнатуры операций, контракты возвращаемых типов и управление транзакциями.

В нотации Mermaid `+` обозначает открытый член (метод или свойство DTO), `-` — закрытое поле. Сплошная линия (`--`) обозначает ассоциацию с указанием кратности на обоих концах, закрашенный ромб (`*--`) — композицию (сильная связь владения частью целым), прозрачный ромб (`o--`) — агрегацию, пунктирная стрелка (`..>`) — зависимость использования.

## 2. Распределение ответственности классов и исправление архитектурных ограничений

Архитектура выстроена по слоистой схеме (UI/Form → Controllers → Application Services → Domain & Policies → Repository) с применением шаблонов GRASP:

| Класс / Слой | Назначение и распределение ответственности |
| --- | --- |
| `PatentApplicationForm` | Экранный компонент заявителя: оформляет оплату НДФЛ (`registerNdflPayment`), подаёт первичное заявление (`submitApplication`) и исправленную версию после возврата (`submitRevision`). |
| `AuthController`, `AuthService`, `Session`, `SmsConfirmation` | Регистрация и вход по номеру телефона и SMS-коду (`123456` в учебной реализации), проверка ролевой принадлежности (`requireApplicant`, `requireOfficer`) и извлечение идентификатора пользователя исключительно из проверенной сессии. На первом шаге первичной регистрации (`requestSmsCode`) запись `SmsConfirmation` временно создаётся по номеру `phone` с `userId = null` (кратность `0..1` со стороны `User`), а после подтверждения кода и создания профиля `User` в `AuthService.register(command)` привязывается к новому пользователю через `attachToUser(userId)`. |
| `PatentController` | Входная точка операций заявителя: регистрация подтверждённого платежа НДФЛ по п. 6.1, просмотр списка своих платежей, подача заявления, отправка доработки (с исправлением полей заявления и файлов), просмотр своих заявлений и истории статусов, просмотр патента и подача запроса об опечатках. |
| `OfficerController` | Входная точка сотрудника МВД / ПВС МВД: получение очереди своего подразделения без передачи подразделения от клиента, просмотр карточки заявления, взятие в проверку (`startReview`), запрос доработки, одобрение/отказ, фиксация очной выдачи патента и сверки данных (`recordPatentPickup`), рассмотрение запросов об опечатках. |
| `PatentApplicationService` | Координирует сценарии заявителя: регистрацию подтверждённого платежа НДФЛ, подачу заявления, повторную подачу при доработке и создание запроса на исправление опечаток. |
| `PatentOfficerService` | Координирует сценарии сотрудника: загружает профиль инспектора и фильтрует очередь строго по его `officer.divisionId`, проверяет принадлежность заявления этому подразделению при проверке/решении/выдаче и управляет блокировкой или освобождением платежа НДФЛ при решении. |
| `PaymentGatewayClient` | Адаптер интеграции с внешним платёжным шлюзом (`PaymentSystem` из `lab01`) для проверки и подтверждения банковской квитанции авансового платежа НДФЛ по п. 6.1. |
| `PatentRulesPolicy` | Эксперт предметных правил раздела 6: проверяет применимость услуги по гражданству и льготным статусам (ВКС, переселение), рассчитывает `submissionDeadline = entryDate + 30 дней` (п. 6.2) и `pickupDeadline = entryDate + 45 дней` (п. 6.3). |
| `ApplicationValidator` | Проверяет формат и полноту квитанции при регистрации платежа (`validatePaymentReceipt`), реквизитов первичной подачи (`validate`) и данных/документов при доработке (`validateRevision`). |
| `PatentRepository` | Слой доступа к БД (Repository / Unit of Work): читает и сохраняет сущности, проверяет доступность платежа НДФЛ, фильтрует очередь по `divisionId` инспектора и атомарно фиксирует `ChangeBundle` в транзакции. |
| `Division` | Справочник подразделений МВД и ПВС МВД, к которым приписаны инспекторы и в которые подаются заявления. |
| `User` | Пользователь системы (`APPLICANT` или `OFFICER`). Для сотрудника хранится привязка `divisionId` к его подразделению, определяющая доступную очередь заявлений. |
| `NdflPayment` | Подтверждённый авансовый платёж НДФЛ (п. 6.1). Связан с одним заявителем (`applicantId`) и хранит `activeApplicationId` для контроля блокировки: исторически на один платёж могут ссылаться несколько заявлений (`0..*`), но одновременно заблокирован платёж может быть только одним активным или одобренным заявлением. |
| `PatentApplication` | Корень агрегата заявления на патент (п. 6.2). Поле `officerId` остаётся `null` до вызова `startReview` (кратность `0..1` со стороны сотрудника), пока заявка ожидает в очереди (`SUBMITTED`). Хранит редактируемые при доработке поля заявления (`divisionId`, `divisionType`, `divisionAddress`, `entryDate`, `stayAddress`, `passportSeries`, `passportNumber`), `ndflPaymentId` и статус. |
| `ApplicationDocument`, `RevisionRequest`, `StatusHistory` | Вложения заявления (с опциональной привязкой к `revisionRequestId`), замечания сотрудника по доработке и неизменяемый журнал аудита переходов статусов. |
| `Patent`, `TypoCorrectionRequest` | Готовый патент (п. 6.3) со сроком явки 45 дней, фиксацией очной выдачи (`recordPickup`) и обработкой заявлений об опечатках. |

## 3. Ключевые сценарии и соответствие этапам 6.1–6.3

### 3.1. Пункт 6.1: Регистрация подтверждённого платежа НДФЛ и переход к подаче
1. Заявитель нажимает оплату/регистрацию квитанции НДФЛ и передаёт `RegisterNdflPaymentCommand` (сумма, число оплаченных месяцев, номер квитанции, скан квитанции, дата оплаты) в `PatentController.registerNdflPayment(sessionToken, command)`.
2. `AuthService.requireApplicant(sessionToken)` возвращает `applicantId` из проверенной сессии.
3. `PatentApplicationService.registerNdflPayment(applicantId, command)` загружает профиль заявителя, проверяет применимость услуги в `PatentRulesPolicy.checkEligibility(profile)` (исключая ВКС, переселенцев и нецелевые гражданства), валидирует квитанцию в `ApplicationValidator.validatePaymentReceipt(command)` и подтверждает платёж во внешнем шлюзе `PaymentGatewayClient.verifyReceipt(...)`.
4. Фабрика `NdflPayment.createConfirmed(applicantId, command, receiptFileUrl)` создаёт запись со статусом `CONFIRMED`, привязанную к `applicantId` и свободную для подачи (`activeApplicationId = null`), после чего `PatentRepository.saveNdflPayment(payment)` сохраняет её в БД.
5. Полученный `paymentId` заявитель затем выбирает в `SubmitApplicationCommand.paymentId` при подаче заявления по п. 6.2 (также список своих доступных платежей можно запросить через `PatentController.getApplicantPayments`).

### 3.2. Подача заявления (`lab04`), очередь подразделения и назначение инспектора
1. Контракт `PatentController.submitApplication(sessionToken, command)` и внутренняя цепочка в `PatentApplicationService.submit(applicantId, command)` полностью сохраняют последовательность из [lab04](class_sequence.md).
2. При подаче заявления `PatentApplicationService.submit(applicantId, command)` вызывает фабричный метод `PatentApplication.createSubmitted(applicantId, command, ndflPayment.id, deadlineInfo)`:
   - в созданном `PatentApplication` устанавливается статус `SUBMITTED`, а поле `officerId` остаётся пустым (`null` — кратность `0..1` со стороны проверяющего), отражая нахождение заявки в общей очереди подразделения `command.divisionId`;
   - полученный ранее из `PatentRepository.findUsableNdflPayment(...)` объект `NdflPayment` связывает с новым заявлением сам сервис `PatentApplicationService`: он вызывает `ndflPayment.bindToApplication(bundle.application.id)` и помещает обновлённый платёж в `bundle.updatedPayment`, чтобы сохранение заявления и блокировка платежа прошли в одной транзакции (`PatentRepository.saveBundle(bundle)`).
3. Инспектор запрашивает очередь через `OfficerController.listPendingApplications(sessionToken)` **без передачи `division` в параметрах**. `PatentOfficerService.getPendingQueue(officerId)` загружает запись сотрудника (`findOfficerById(officerId)`), считывает закреплённый за ним `officer.divisionId` и запрашивает только заявки этого подразделения (`PatentRepository.getPendingQueueByDivision(officer.divisionId)`).
4. Когда инспектор открывает заявку и запускает проверку (`OfficerController.startReview(sessionToken, appId)`), `PatentApplication.startReview(officerId)` заполняет `officerId` и переводит заявку из `SUBMITTED` в `UNDER_REVIEW`.

### 3.3. Повторное использование платежа НДФЛ после отказа (целостность связей)
- На диаграмме связь `NdflPayment "1" -- "0..*" PatentApplication : funds` разрешает одному платежу фигурировать в истории нескольких заявлений, при этом каждое заявление всегда сохраняет обязательную ссылку `ndflPaymentId`.
- Правило «один платёж — только одно активное или одобренное заявление» обеспечивается полем `NdflPayment.activeApplicationId` (и проверкой в `PatentRepository.findUsableNdflPayment(paymentId, applicantId)`, требующей `paymentStatus == CONFIRMED`, `applicantId == caller`, `activeApplicationId == null`):
  - при подаче заявления (`PatentApplicationService.submit`) сервис после создания заявки через `createSubmitted` вызывает `ndflPayment.bindToApplication(bundle.application.id)`, что блокирует платёж от параллельного использования;
  - при одобрении (`approve`) блокировка сохраняется навсегда (платёж реализован в выданном патенте);
  - при отказе (`PatentApplication.reject(officerId, reason, ndflPayment)`) ссылка `ndflPaymentId` в отклонённом `PatentApplication` **не стирается и не разрывается**, но вызывается `ndflPayment.releaseLockOnReject(app.id)`, сбрасывающий `activeApplicationId` обратно в `null`. В результате история отказа остаётся полностью аудируемой, а заявитель может повторно привязать тот же `paymentId` к новому заявлению.

### 3.4. Доработка заявления с исправлением и полей анкеты, и файлов
- При выявлении ошибок инспектор вызывает `OfficerController.requestRevision(sessionToken, appId, instructions)` → создаётся `RevisionRequest`, статус переходит в `NEEDS_REVISION`.
- Заявитель исправляет замечания через `PatentController.submitRevision(sessionToken, command)`, передавая `SubmitRevisionCommand`, который содержит **как новые/исправленные документы (`newDocuments`), так и редактируемые поля самого заявления**: `updatedDivisionId`, `updatedDivisionType`, `updatedDivisionAddress`, `updatedEntryDate`, `updatedStayAddress`, `updatedPassportSeries`, `updatedPassportNumber`, `applicantComment`.
- `PatentApplicationService.submitRevision(applicantId, command)` валидирует команду через `ApplicationValidator.validateRevision(command)`, пересчитывает `DeadlineInfo` через `PatentRulesPolicy.calculateDeadline(command.updatedEntryDate, currentDate)` (на случай исправления даты въезда), а `PatentApplication.resubmitWithRevision(revisionId, command, deadlineInfo)` перезаписывает исправленные поля в самом `PatentApplication`, сохраняет новые `ApplicationDocument`, закрывает `RevisionRequest.markResolved()`, записывает `StatusHistory` и возвращает заявку в статус `SUBMITTED` в единой транзакции.

### 3.5. Пункт 6.3: Одобрение, очная выдача (`recordPickup`) и исправление опечаток
- При положительном решении `OfficerController.approveApplication(sessionToken, appId)` создаёт `Patent` с `pickupDeadline = entryDate + 45 дней` и `pickedUpAt = null`.
- **Очная выдача патента:** когда заявитель является в подразделение МВД за готовым бланком в пределах 45 дней от даты въезда, он предъявляет документ и сверяет свои персональные данные на бланке, а сотрудник ведомства, выдающий патент, фиксирует факт выдачи и результат сверки через **`OfficerController.recordPatentPickup(sessionToken, patentId, isVerifiedByApplicant, isDataCorrect)`** → `PatentOfficerService.recordPatentPickup(...)` → **`Patent.recordPickup(officerId, verified, isCorrect)`** (устанавливает `pickedUpAt`, `isVerifiedByApplicant`, `isDataCorrect`) и сохраняет изменения в `PatentRepository.savePatent(patent)`.
- Если при проверке (в том числе после выдачи) обнаружена опечатка в ФИО, дате рождения или паспорте, заявитель подаёт `ReportTypoCommand` через `PatentController.reportTypo(sessionToken, command)`, после чего сотрудник через `OfficerController.resolveTypoRequest(...)` подтверждает или отклоняет правку в бланке (`Patent.applyTypoCorrection`).

## 4. Жизненный цикл заявки и инварианты целостности

| Текущий статус | Допустимый следующий статус | Инициатор | Метод и эффект для платежа НДФЛ |
| --- | --- | --- | --- |
| *(Новое)* | `SUBMITTED` | Заявитель | `PatentApplication.createSubmitted(...)`: `officerId = null`, заявка в очереди `divisionId`; `PatentApplicationService` вызывает `NdflPayment.bindToApplication`, блокируя платёж. |
| `SUBMITTED` | `UNDER_REVIEW` | Сотрудник МВД своего подразделения | `PatentApplication.startReview(officerId)`: назначается `officerId`, платеж остаётся заблокирован. |
| `UNDER_REVIEW` | `NEEDS_REVISION` | Сотрудник МВД | `PatentApplication.requestRevision(...)`: создаётся `RevisionRequest`, платеж остаётся заблокирован. |
| `NEEDS_REVISION` | `SUBMITTED` | Заявитель | `PatentApplication.resubmitWithRevision(...)`: обновляются поля заявления и документы, пересчитывается срок; платеж остаётся заблокирован. |
| `UNDER_REVIEW` | `APPROVED` | Сотрудник МВД | `PatentApplication.approve(...)`: генерируется `Patent` (`pickupDeadline = entryDate + 45 дн.`); платеж остаётся окончательно связан. |
| `UNDER_REVIEW` | `REJECTED` | Сотрудник МВД | `PatentApplication.reject(...)`: в заявке сохраняется `ndflPaymentId`, но `ndflPayment.releaseLockOnReject` снимает активную блокировку для повторного использования. |

