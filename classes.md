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

    class User {
        -int id
        -string phone
        -Role role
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
        -datetime expiresAt
        +verify(code) bool
    }

    class NdflPayment {
        -int id
        -int applicantId
        -decimal amount
        -int paidMonthsCount
        -string receiptNumber
        -string receiptFileUrl
        -string paymentStatus
        -datetime paymentDate
        -bool isUsed
        +isAvailableForApplication(applicantId) bool
        +markAsUsed() void
        +release() void
    }

    class PatentApplication {
        -int id
        -int applicantId
        -int officerId
        -int ndflPaymentId
        -string divisionType
        -string divisionAddress
        -date entryDate
        -date submissionDeadline
        -ApplicationStatus currentStatus
        -bool isOverdue
        -string decisionComment
        -datetime submittedAt
        -datetime updatedAt
        +createSubmitted(applicantId, command, deadlineInfo) ChangeBundle
        +startReview(officerId) ChangeBundle
        +requestRevision(officerId, instructions) ChangeBundle
        +resubmitWithRevision(revisionId, newDocs) ChangeBundle
        +approve(officerId, patent) ChangeBundle
        +reject(officerId, reason) ChangeBundle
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
        +recordPickup(verified, isCorrect) void
    }

    class TypoCorrectionRequest {
        -int id
        -int patentId
        -int applicantId
        -int officerId
        -string typoDescription
        -string status
        -string officerResponse
        -datetime createdAt
        -datetime resolvedAt
        +resolve(approved, responseText) void
    }

    class PatentApplicationForm {
        -SubmitApplicationCommand command
        +submitApplication(sessionToken, command) SubmitResult
        +showSubmissionResult(result) void
        +showValidationErrors(errors) void
    }

    class PatentController {
        +submitApplication(sessionToken, command) SubmitResult
        +submitRevision(sessionToken, command) SubmitResult
        +getApplicantApplications(sessionToken) PatentApplication[]
        +getPatentDetails(sessionToken, patentId) PatentDetailsView
        +reportTypo(sessionToken, command) TypoResult
    }

    class OfficerController {
        +listPendingApplications(sessionToken, division) ApplicationSummaryView[]
        +getApplicationCard(sessionToken, appId) ApplicationCardView
        +startReview(sessionToken, appId) ReviewResult
        +requestRevision(sessionToken, appId, instructions) ReviewResult
        +approveApplication(sessionToken, appId) DecisionResult
        +rejectApplication(sessionToken, appId, reason) DecisionResult
        +resolveTypoRequest(sessionToken, typoId, isApproved, comment) TypoResult
    }

    class AuthService {
        +register(phone, smsCode) AuthResult
        +login(phone, smsCode) AuthResult
        +requireApplicant(sessionToken) AuthResult
        +requireOfficer(sessionToken) AuthResult
    }

    class PatentApplicationService {
        +submit(applicantId, command) SubmitResult
        +submitRevision(applicantId, command) SubmitResult
    }

    class PatentOfficerService {
        +getPendingQueue(division) ApplicationSummaryView[]
        +getApplicationDetails(appId) ApplicationCardView
        +startReview(officerId, appId) ReviewResult
        +requestRevision(officerId, appId, instructions) ReviewResult
        +approve(officerId, appId) DecisionResult
        +reject(officerId, appId, reason) DecisionResult
    }

    class PatentRulesPolicy {
        +checkEligibility(profile) EligibilityResult
        +calculateDeadline(entryDate, currentDate) DeadlineInfo
        +calculatePatentPickupDeadline(entryDate) date
    }

    class ApplicationValidator {
        +validate(command) ValidationResult
        +validateRevision(command) ValidationResult
    }

    class PatentRepository {
        +findApplicantById(id) User
        +findOfficerById(id) User
        +findUsableNdflPayment(paymentId, applicantId) NdflPayment
        +getById(id) PatentApplication
        +getDocumentsByAppId(appId) ApplicationDocument[]
        +getHistoryByAppId(appId) StatusHistory[]
        +getPendingQueue(division) PatentApplication[]
        +saveBundle(bundle) SaveResult
        +savePatent(patent) void
        +saveTypoRequest(request) void
        +getTypoById(id) TypoCorrectionRequest
        +beginTransaction() void
        +commit() void
        +rollback() void
    }

    class SubmitApplicationCommand {
        +int paymentId
        +string divisionType
        +string divisionAddress
        +NewDocument[] documents
    }

    class SubmitRevisionCommand {
        +int applicationId
        +int revisionRequestId
        +NewDocument[] newDocuments
    }

    class ReportTypoCommand {
        +int patentId
        +string typoDescription
    }

    class NewDocument {
        +DocumentType docType
        +string fileName
        +bytes content
    }

    class ChangeBundle {
        +PatentApplication application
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

    class AuthResult {
        +bool isSuccess
        +int userId
        +Role role
        +string errorMessage
    }

    class ValidationResult {
        +bool isValid
        +string[] fieldErrors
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

    User "1" -- "0..*" Session : holds
    User "1" -- "0..*" SmsConfirmation : verifies
    User "1" -- "0..*" NdflPayment : pays
    User "1" -- "0..*" PatentApplication : submits
    User "1" -- "0..*" PatentApplication : reviews
    User "1" -- "0..*" StatusHistory : initiates
    User "1" -- "0..*" Patent : owns
    User "1" -- "0..*" TypoCorrectionRequest : reports

    PatentApplication "1" *-- "1..*" ApplicationDocument : contains
    PatentApplication "1" *-- "1..*" StatusHistory : tracks
    PatentApplication "1" *-- "0..*" RevisionRequest : requires
    PatentApplication "1" o-- "0..1" Patent : results in
    PatentApplication "0..1" -- "1" NdflPayment : bound to
    Patent "1" *-- "0..*" TypoCorrectionRequest : has

    PatentApplicationForm ..> PatentController : calls
    PatentApplicationForm ..> SubmitApplicationCommand : creates

    PatentController ..> AuthService : verifies session
    PatentController ..> PatentApplicationService : delegates
    PatentController ..> SubmitApplicationCommand : passes
    PatentController ..> SubmitRevisionCommand : passes
    PatentController ..> ReportTypoCommand : passes
    PatentController ..> PatentRepository : reads views

    OfficerController ..> AuthService : verifies session
    OfficerController ..> PatentOfficerService : delegates

    PatentApplicationService ..> PatentRulesPolicy : checks rules
    PatentApplicationService ..> ApplicationValidator : validates input
    PatentApplicationService ..> PatentRepository : persists data
    PatentApplicationService ..> PatentApplication : creates and updates
    PatentApplicationService ..> ChangeBundle : prepares

    PatentOfficerService ..> PatentRulesPolicy : checks deadlines
    PatentOfficerService ..> PatentRepository : accesses and saves
    PatentOfficerService ..> PatentApplication : reviews and decides
    PatentOfficerService ..> ChangeBundle : prepares

    AuthService ..> PatentRepository : queries users
    AuthService ..> Session : manages
    AuthService ..> SmsConfirmation : confirms

    PatentApplication ..> ChangeBundle : generates
    PatentRepository ..> ChangeBundle : saves atomically

    User ..> Role
    PatentApplication ..> ApplicationStatus
    ApplicationDocument ..> DocumentType
```

## 1. Границы модели и нотация

Диаграмма классов приложения определяет структуру объектно-ориентированной модели информационной системы предоставления государственной услуги по теме № 6 «Подача заявления и получение патента» (пункты 6.1–6.3 раздела 6 дорожной карты):

- **Пункт 6.1.** Внесение первого авансового платежа НДФЛ за первый месяц действия патента и получение подтверждающего банковского документа до подачи заявления.
- **Пункт 6.2.** Подача заявления на выдачу патента и комплекта документов в подразделение МВД или ФГУП «ПВС» МВД России по месту пребывания в течение 30 календарных дней со дня въезда в Российскую Федерацию.
- **Пункт 6.3.** Обращение за готовым патентом, получение результата услуги и проверка правильности указанных в нём персональных данных в течение 45 календарных дней со дня въезда в РФ.

Модель полностью согласована с предыдущими артефактами проекта:
- с [диаграммой прецедентов](use_case.md) (`lab01`), реализуя сценарии входа по телефону и SMS, подачи заявления (`UC_Apply`), прикрепления документов и квитанции НДФЛ (`UC_AttachDocs`), проверки инспектором (`UC_Review`), запроса доработки (`UC_RequestFix`), исправления анкеты и файлов (`UC_FixApp`), вынесения решения (`UC_Decision`), получения патента (`UC_GetPatent`) и подачи запроса об опечатках (`UC_ReportError`);
- с [ER-диаграммой](er.md) (`lab02`), где девять предметных классов (`User`, `SmsConfirmation`, `NdflPayment`, `PatentApplication`, `ApplicationDocument`, `RevisionRequest`, `StatusHistory`, `Patent`, `TypoCorrectionRequest`) строго соответствуют сущностям реляционной схемы;
- с [системной последовательностью](system_sequence.md) (`lab03`) и [диаграммой последовательностей классов](class_sequence.md) (`lab04`), сохраняя имена классов-участников, сигнатуры операций, контракты возвращаемых типов и управление транзакциями.

В нотации Mermaid `+` обозначает открытый член (метод или свойство DTO), `-` — закрытое поле. Сплошная линия со стрелкой (`--`) обозначает ассоциацию с указанием кратности на обоих концах, закрашенный ромб (`*--`) — композицию (сильная связь владения частью целым), прозрачный ромб (`o--`) — агрегацию (патент формируется по заявлению, но имеет независимый жизненный цикл), пунктирная стрелка (`..>`) — зависимость использования при передаче параметров или вызове интерфейсов.

## 2. Распределение ответственности классов

Архитектура системы выстроена в соответствии с принципами многоуровневого проектирования (Layered Architecture) и шаблонами GRASP (Controller, Information Expert, Low Coupling, High Cohesion):

| Класс / Слой | Назначение и распределение ответственности |
| --- | --- |
| `PatentApplicationForm` | Экранный компонент пользовательского интерфейса заявителя. Собирает параметры подразделения, идентификатор платежа НДФЛ и файлы документов, формирует объект `SubmitApplicationCommand` и передает его в контроллер. Отображает результат регистрации либо перечень ошибок валидации. |
| `PatentController` | Прикладной контроллер операций заявителя (GRASP Controller). Принимает внешние запросы, валидирует сеанс заявителя через `AuthService`, изолирует доменный слой от транспортных протоколов и передает исполнение в `PatentApplicationService`. |
| `OfficerController` | Прикладной контроллер сотрудника ведомства МВД / ПВС МВД. Обеспечивает авторизованный доступ инспектора к очереди необработанных заявлений своего подразделения, детальной карточке заявления, операциям рецензирования, запроса доработки, одобрения и отклонения. |
| `AuthService`, `Session`, `SmsConfirmation` | Подсистема аутентификации и сеансового контроля. Реализует регистрацию и вход по номеру телефона с одноразовым кодом (в учебной реализации принят фиксированный проверочный код `123456`). Обеспечивает верификацию прав доступа (`requireApplicant`, `requireOfficer`) и выдачу идентификатора пользователя без доверия клиентским параметрам. |
| `PatentApplicationService` | Сервис сценариев заявителя. Координирует процесс подачи первичного заявления и повторной отправки комплекта после доработки: загружает профиль заявителя, запрашивает проверку предметных правил в `PatentRulesPolicy`, проводит валидацию через `ApplicationValidator`, инициирует создание доменного пакета и сохраняет его в репозитории в рамках транзакции. |
| `PatentOfficerService` | Сервис сценариев сотрудника ведомства. Формирует выборку заявлений для очереди инспектора, предоставляет полные данные карточки (включая анкету, платеж НДФЛ, вложения и историю), координирует выставление требований по доработке, а также утверждение выдачи патента или формирование мотивированного отказа. |
| `PatentRulesPolicy` | Эксперт предметных правил раздела 6 дорожной карты (GRASP Information Expert). Проверяет применимость услуги к заявителю по гражданству и отсутствию льготных признаков (п. 6.1), вычисляет крайний срок подачи заявки (`дата_въезда + 30 дней`, п. 6.2), признак просрочки `isOverdue`, а также крайний срок явки за готовым патентом (`дата_въезда + 45 дней`, п. 6.3). |
| `ApplicationValidator` | Компонент форматно-логического контроля (GRASP High Cohesion). Проверяет заполнение обязательных реквизитов заявления (выбор подразделения МВД/ПВС), допустимость форматов и размеров файлов документов, а также обязательное наличие квитанции об уплате НДФЛ. |
| `PatentRepository` | Слой доступа к данным и репозиторий (Repository / Unit of Work). Инкапсулирует операции чтения и записи таблиц БД, проверку доступности платежа НДФЛ и атомарную фиксацию доменных пакетов изменений `ChangeBundle` с управлением транзакциями (`beginTransaction`, `commit`, `rollback`). |
| `User` | Доменная сущность пользователя системы (заявителя или сотрудника ведомства). Хранит анкетные и паспортные данные, дату въезда в РФ, адрес пребывания и флаги льготных статусов (ВКС, переселение). |
| `NdflPayment` | Доменная сущность предварительного авансового платежа НДФЛ (п. 6.1). Хранит сумму, число оплаченных месяцев, номер и URL банковской квитанции, статус оплаты и признак привязки `isUsed`. Защищает платеж от параллельного или повторного связывания с активными заявками. |
| `PatentApplication` | Корень агрегата заявления на патент (п. 6.2). Управляет текущим статусом заявления, фиксирует дату подачи, крайний срок и признак просрочки. Содержит фабричные и переходные методы (`createSubmitted`, `startReview`, `requestRevision`, `resubmitWithRevision`, `approve`, `reject`), порождающие атомарный пакет изменений `ChangeBundle`. |
| `ApplicationDocument` | Документ комплекта заявления. Содержит тип документа, ссылку на загруженный файл и признак проверки инспектором. При доработке по запросу связывается с соответствующим `RevisionRequest`. |
| `RevisionRequest` | Запрос сотрудника ведомства на доработку заявления и устранение выявленных замечаний. Содержит текстовые инструкции инспектора и дату формирования. |
| `StatusHistory` | Неизменяемая запись журнала аудита изменений статуса заявления. Фиксирует старый и новый статусы, идентификатор инициатора перехода (заявитель или сотрудник), комментарий и временную метку. |
| `Patent` | Доменная сущность готового патента (п. 6.3). Содержит серию и номер бланка, субъект действия, дату выдачи и предельный срок обращения заявителя. Содержит атрибуты очной выдачи и контроля качества персональных данных заявителем. |
| `TypoCorrectionRequest` | Заявление об обнаружении технической ошибки или опечатки в реквизитах выданного патента (ФИО, дата рождения, паспорт) для последующего исправления инспектором МВД. |

Разделение между `PatentRulesPolicy` и `ApplicationValidator` обеспечивает низкую связность (Low Coupling): правила федерального законодательства и дорожной карты (перечень стран, льготные категории, сроки) изолированы от правил валидации веб-форм и загрузки файлов.

## 3. Контракты взаимодействия и соответствие lab04

Сигнатуры методов и типы данных полностью согласованы со сценарием `submitApplication`, реализованным в диаграмме последовательностей [lab04](class_sequence.md):

1. **Входная точка заявителя:**
   - `PatentController.submitApplication(sessionToken, command)` вызывает `AuthService.requireApplicant(sessionToken)`. При успешной аутентификации извлекается проверенный `applicantId`, после чего управление передается в `PatentApplicationService.submit(applicantId, command)`.
2. **Проверка применимости и платежа:**
   - Сервис считывает профиль заявителя через `PatentRepository.findApplicantById(applicantId)` и передает его в `PatentRulesPolicy.checkEligibility(profile)`.
   - Сервис запрашивает платеж методом `PatentRepository.findUsableNdflPayment(command.paymentId, applicantId)`. Платеж допускается к привязке только при выполнении трех критериев: он принадлежит текущему заявителю, имеет статус оплаты `CONFIRMED` и не привязан к другому активному заявлению или уже выданному патенту (`isUsed == false`).
3. **Валидация и расчет срока:**
   - `ApplicationValidator.validate(command)` проверяет обязательные поля подразделения и наличие файлов комплекта.
   - `PatentRulesPolicy.calculateDeadline(profile.entryDate, currentDate)` возвращает `DeadlineInfo`, содержащий расчетную дату `dueDate = entryDate + 30 дней` и булев флаг `isOverdue` (просрочено ли обращение на момент подачи).
4. **Формирование доменного пакета и транзакция:**
   - `PatentApplication.createSubmitted(...)` создает новое заявление со статусом `SUBMITTED`, прикрепляет первичные записи `ApplicationDocument` и формирует начальную запись `StatusHistory`.
   - `PatentRepository.beginTransaction()` открывает атомарную транзакцию в СУБД.
   - `PatentRepository.saveBundle(bundle)` выполняет сохранение всех записей. При возникновении исключения вызывается `rollback()`, исключающий частичную фиксацию заявки без документов или истории. При успехе вызывается `commit()`, а заявителю возвращается `SubmitResult` с присвоенным номером заявления и крайним сроком.

Для сценариев инспектора МВД определен симметричный контракт:
- `OfficerController.listPendingApplications` и `getApplicationCard` позволяют инспектору получить очередь заявлений своего подразделения и полную карточку заявителя с прикрепленными документами и квитанцией НДФЛ.
- `OfficerController.requestRevision` через `PatentOfficerService.requestRevision` формирует `RevisionRequest`, переводит заявку в статус `NEEDS_REVISION` и сохраняет комментарий в историю статусов.
- `OfficerController.approveApplication` переводит заявку в статус `APPROVED`, генерирует сущность `Patent` с установкой срока явки `pickupDeadline = entryDate + 45 дней` и фиксирует результат.

## 4. Реализация процессов раздела 6 дорожной карты

### Пункт 6.1. Авансовый платеж НДФЛ
В соответствии с п. 6.1 дорожной карты патент оформляется только для граждан Азербайджана, Таджикистана, Узбекистана, Молдовы и Украины, за исключением высококвалифицированных специалистов (ВКС) и членов их семей, а также участников государственной программы переселения соотечественников и членов их семей. До подачи заявления гражданин обязан внести авансовый платеж за первый месяц действия патента.
- Метод `PatentRulesPolicy.checkEligibility(profile)` анализирует поля `citizenship`, `isHqs`, `isHqsFamily`, `isResettlement`, `isResettlementFamily`. При несоответствии возвращается `EligibilityResult` с запретом подачи заявления.
- Сущность `NdflPayment` инкапсулирует статус оплаты. Метод `markAsUsed()` блокирует платеж от повторного использования в других заявлениях. В случае отклонения заявления инспектором метод `release()` освобождает платеж, позволяя заявителю повторно использовать внесенные средства.

### Пункт 6.2. Принятое заявление на выдачу патента
В соответствии с п. 6.2 дорожной карты заявление подается в подразделение МВД или ФГУП «ПВС» МВД России по месту пребывания в течение 30 календарных дней со дня въезда в РФ:
- Метод `PatentRulesPolicy.calculateDeadline` строго вычисляет крайнюю дату подачи: `submissionDeadline = entryDate + 30 дней`.
- Если текущая дата превышает расчетный срок, система не блокирует отправку документа (что соответствовало бы отказу в доступе к госуслуге), а выставляет флаг `isOverdue = true` в объекте `PatentApplication` и вносит соответствующую отметку в `StatusHistory`. Окончательное правовое решение относительно уважительности причин пропуска срока принимает инспектор при рассмотрении.
- В сценарии доработки инспектор формирует замечания (`RevisionRequest`), заявка переходит в статус `NEEDS_REVISION`. Заявитель через `PatentController.submitRevision` отправляет недостающие документы (`SubmitRevisionCommand`), после чего заявление возвращается в статус `SUBMITTED` для повторного рассмотрения.

### Пункт 6.3. Патент, получение и проверка данных
В соответствии с п. 6.3 дорожной карты заявитель обращается за готовым патентом и проверяет правильность персональных данных в течение 45 календарных дней со дня въезда в РФ:
- При вынесении положительного решения инспектором создается объект `Patent`. Поле `pickupDeadline` рассчитывается как `entryDate + 45 дней`.
- Поле `pickedUpAt` (дата фактического получения) определено как опциональное (nullable): в момент вынесения решения сотрудником МВД оно равно `null`, так как патент ожидает очной явки заявителя.
- При очном визите заявителя в подразделение вызывается операция `Patent.recordPickup(verified, isCorrect)`. В системе фиксируется время фактической выдачи `pickedUpAt`, а также флаги `isVerifiedByApplicant = true` и `isDataCorrect`.
- Если заявитель обнаружил опечатку в выданном патенте (несовпадение букв в ФИО, ошибка в дате рождения или номере паспорта), прецедент `UC_ReportError` инициирует создание объекта `TypoCorrectionRequest` через `PatentController.reportTypo`. Инспектор рассматривает запрос через `OfficerController.resolveTypoRequest` и вносит исправление в бланк патента.

## 5. Жизненный цикл заявки, статусы и правила согласованности данных

Жизненный цикл заявления управляется перечислением `ApplicationStatus`:

| Текущий статус | Допустимый следующий статус | Инициатор | Вызываемый метод / Событие |
| --- | --- | --- | --- |
| *(Новое)* | `SUBMITTED` | Заявитель | `PatentApplication.createSubmitted(...)` — первичная подача заявления с комплектом документов и чеком НДФЛ. |
| `SUBMITTED` | `UNDER_REVIEW` | Сотрудник МВД | `PatentApplication.startReview(...)` — инспектор открыл карточку заявления и начал проверку документов. |
| `UNDER_REVIEW` | `NEEDS_REVISION` | Сотрудник МВД | `PatentApplication.requestRevision(...)` — обнаружены ошибки или неполный комплект, сформирован запрос доработки. |
| `NEEDS_REVISION` | `SUBMITTED` | Заявитель | `PatentApplication.resubmitWithRevision(...)` — заявитель прикрепил исправленные документы, заявка снова готова к проверке. |
| `UNDER_REVIEW` | `APPROVED` | Сотрудник МВД | `PatentApplication.approve(...)` — проверка завершена успешно, сгенерирован готовый `Patent` со сроком получения 45 дней. |
| `UNDER_REVIEW` | `REJECTED` | Сотрудник МВД | `PatentApplication.reject(...)` — вынесено мотивированное решение об отказе в выдаче патента. Платеж НДФЛ освобождается. |

Правила обеспечения целостности модели:
1. **Неизменяемость аудиторского следа:** записи `StatusHistory` доступны только для добавления (append-only) и формируются одновременно со сменой статуса `PatentApplication` в одной транзакции.
2. **Целостность привязки документов:** каждый документ `ApplicationDocument` жестко привязан к родительскому заявлению (`applicationId`). Документы, добавленные в рамках устранения замечаний, дополнительно ссылаются на породивший их `revisionRequestId`.
3. **Изоляция сеансов:** токен сеанса проверяется при каждом обращении к контроллерам. Идентификатор пользователя никогда не принимается из недоверенного тела клиентского запроса, а извлекается исключительно из проверенного объекта `Session`.
4. **Транзакционная согласованность:** операции создания и модификации агрегатов происходят через объект `ChangeBundle`, который атомарно фиксируется в `PatentRepository`. При ошибке ввода-вывода или сбое СУБД база данных откатывается до исходного состояния без создания частичных сущностей.

## 6. Основания и соответствие регламенту курса

- Структура артефакта строго отвечает спецификации курса [labs.json](https://github.com/ekabardinsky/pis_2026_10/blob/master/labs.json): файл `classes.md` расположен в корне проекта, содержит ровно один блок Mermaid типа `classDiagram` и подробное текстовое описание архитектурных решений.
- Диаграмма не является копией таблиц базы данных: в ней промоделировано поведение прикладного уровня, распределение обязанностей по GRASP, интерфейсы контроллеров, прикладных служб, валидаторов и фабричные методы доменных сущностей.
- Модель предметной области точно отражает требования раздела 6 дорожной карты (пункты 6.1–6.3), включая вход по SMS, проверку оплаты первого месяца НДФЛ, контроль 30-дневного срока подачи заявления, обработку доработок и опечаток, а также очную выдачу патента с контролем 45 дней.
