# FEKRY Milestone 6 – PlantUML source code

Nine diagrams. Save each fenced block to the corresponding `.puml` file. The Gantt dates are schematic. PlantUML rendering has not been verified; the document contains equivalent locally generated images.

## 01_architecture.puml

```plantuml
@startuml
skinparam shadowing false
actor User as user
node "Android device" {
 package "FEKRY app" {
component "C-01 Mobile UI" as ui
component "C-02 Input & speech" as input
component "C-03 Decision router" as router
component "C-04 Model runtimes" as models
component "C-05 Context & planner" as orch
component "C-06 Action gateway" as gate
component "C-07 Tasks & reminders" as task
component "C-08 Google adapters" as google
database "C-09 Local data store" as store
 }
}
component "Android OS" as os
cloud "Google Calendar / Gmail / OAuth" as api
user --> ui
ui --> input : voice / text / image
input --> router : reviewed text
router --> models : specialist / LLM
models --> orch : intent / slots / plan
router --> orch : direct route
orch --> gate : validated proposal
gate --> ui : preview / status
ui --> gate : approval
gate --> task : local actions
gate --> google : authorized calls
task --> store : CRUD
orch --> store : opt-in memory
gate --> store : status / audit
google --> store : draft metadata
task --> os : notification
google --> api : OAuth / HTTPS
@enduml
```

## 02_erd.puml

```plantuml
@startuml
skinparam shadowing false
hide circle
entity Profile {
  id: UUID PK
  memory_enabled: bool
}
entity Task {
  id: UUID PK
  profile_id: UUID FK
  title: text
  due_at: instant?
  status: enum
}
entity Reminder {
  id: UUID PK
  task_id: UUID FK
  fire_at: instant
  status: enum
}
entity Preference {
  id: UUID PK
  profile_id: UUID FK
  key: text
  value: text
}
entity ActionDraft {
  id: UUID PK
  profile_id: UUID FK
  kind: enum
  payload: JSON
  version: int
  status: enum
}
entity ActionReceipt {
  id: UUID PK
  draft_id: UUID FK
  step_key: text
  status: enum
  provider_id: text?
}
entity Connection {
  id: UUID PK
  profile_id: UUID FK
  provider: text
  scopes: text
  credential_ref: text
}
Profile ||--o{ Task
Task ||--o{ Reminder
Profile ||--o{ Preference
Profile ||--o{ ActionDraft
ActionDraft ||--o{ ActionReceipt
Profile ||--o{ Connection
@enduml
```

## 03_use_cases.puml

```plantuml
@startuml
skinparam shadowing false
left to right direction
actor User as u
actor "Google APIs" as a
actor "Android OS" as os
rectangle FEKRY {
usecase "F1 Manage tasks / reminders" as U1
usecase "F2 Read availability" as U2
usecase "F2 Propose / revise study plan" as U3
usecase "F2 Create / reschedule event" as U4
usecase "F3 Draft / revise email" as U5
usecase "F3 Send email" as U6
usecase "F4 Contextual multi-step request" as U7
usecase "F5 Manage memory / connections" as U8
usecase "F6 Voice / text / OCR input" as U9
usecase "Clarify missing details" as U10
usecase "Review and confirm write" as U11
usecase "Check permissions" as U12
}
u -- U1
u -- U2
u -- U3
u -- U4
u -- U5
u -- U6
u -- U7
u -- U8
u -- U9
U2 -- a
U4 -- a
U6 -- a
U8 -- a
U1 -- os
U9 -- os
U4 ..> U11 : <<include>>
U6 ..> U11 : <<include>>
U4 ..> U12 : <<include>>
U6 ..> U12 : <<include>>
U2 ..> U12 : <<include>>
U10 ..> U7 : <<extend>>
U10 ..> U3 : <<extend>>
U10 ..> U5 : <<extend>>
@enduml
```

## 04a_task.puml

```plantuml
@startuml
skinparam shadowing false
actor "User" as p0
participant "C-01 UI" as p1
participant "C-02/03 Input\n& router" as p2
participant "C-05/06 Plan\n& gateway" as p3
participant "C-07 Task" as p4
participant "C-09 DB / OS" as p5
p0 -> p1: Voice or text task
p1 -> p2: Capture / normalize / route
p2 -> p3: Intent and slots
p3 -> p1: Ask if date/time unclear
p1 -> p3: Corrected details
p3 -> p4: Validated task + reminder
p4 -> p5: Save task; schedule notification
p5 -> p4: Stored / permission status
p4 -> p1: Task ID and reminder status
p1 -> p0: Show result; no false success
@enduml
```

## 04b_calendar.puml

```plantuml
@startuml
skinparam shadowing false
actor "User" as p0
participant "C-01 UI" as p1
participant "C-03/04 AI" as p2
participant "C-05 Planner" as p3
participant "C-06 Gateway" as p4
participant "C-08 Google" as p5
p0 -> p1: Request study plan
p1 -> p2: Reviewed text
p2 -> p3: Intent / constraints
p3 -> p5: Read allowed availability
p5 -> p3: Busy slots or error
p3 -> p1: Proposed sessions / clarify
p0 -> p1: Revise second session
p1 -> p3: Follow-up + context
p3 -> p4: Revised structured plan
p4 -> p1: Show exact action preview
p0 -> p1: Approve displayed version
p1 -> p4: Approval bound to payload
p4 -> p5: Check scope; create event
p5 -> p4: Provider status per step
p4 -> p1: Results / retain failed draft
@enduml
```

## 04c_email.puml

```plantuml
@startuml
skinparam shadowing false
actor "User" as p0
participant "C-01 UI" as p1
participant "C-03/04 AI" as p2
participant "C-05 Planner" as p3
participant "C-06 Gateway" as p4
participant "C-08 Gmail" as p5
p0 -> p1: Request email draft
p1 -> p2: Reviewed text
p2 -> p3: Email intent / draft text
p3 -> p4: Recipient / subject / body
p4 -> p1: Preview or missing fields
p0 -> p1: Edit draft
p1 -> p4: New payload; invalidate approval
p4 -> p1: Show revised preview
p0 -> p1: Confirm exact version
p1 -> p4: Approval
note over p4: Reject if stale / no scope / offline
p4 -> p5: Send only if checks pass
p5 -> p4: Sent / failed / unknown
p4 -> p1: Report actual result
@enduml
```

## 05_class.puml

```plantuml
@startuml
skinparam shadowing false
hide empty members
class AssistantUI {
  - state: UiState
  + submit(input)
  + approve(version)
}
class InputProcessor {
  + transcribe(audio)
  + extractText(image)
}
class DecisionRouter {
  - threshold: float
  + route(text, context)
}
class ModelRuntime {
  + infer(text)
  + generatePlan(context)
}
class Planner {
  - context: SessionState
  + plan(result)
  + revise(text)
}
class ActionGateway {
  + preview(plan)
  + execute(approval)
}
class TaskService {
  + save(task)
  + schedule(reminder)
}
class GoogleAdapter {
  + freeBusy(range)
  + execute(draft)
}
class LocalRepository {
  + save(entity)
  + load(id)
  + delete(id)
}
class Profile <<entity>> {
  - id: UUID PK
  - memory_enabled: bool
}
class Task <<entity>> {
  - id: UUID PK
  - profile_id: UUID FK
  - title: text
  - due_at: instant?
  - status: enum
}
class Reminder <<entity>> {
  - id: UUID PK
  - task_id: UUID FK
  - fire_at: instant
  - status: enum
}
class Preference <<entity>> {
  - id: UUID PK
  - profile_id: UUID FK
  - key: text
  - value: text
}
class ActionDraft <<entity>> {
  - id: UUID PK
  - profile_id: UUID FK
  - kind: enum
  - payload: JSON
  - version: int
  - status: enum
}
class ActionReceipt <<entity>> {
  - id: UUID PK
  - draft_id: UUID FK
  - step_key: text
  - status: enum
  - provider_id: text?
}
class Connection <<entity>> {
  - id: UUID PK
  - profile_id: UUID FK
  - provider: text
  - scopes: text
  - credential_ref: text
}
AssistantUI ..> InputProcessor
InputProcessor ..> DecisionRouter
DecisionRouter ..> ModelRuntime
DecisionRouter ..> Planner
ModelRuntime ..> Planner
Planner ..> ActionGateway
Planner ..> LocalRepository
ActionGateway ..> TaskService
ActionGateway ..> GoogleAdapter
ActionGateway ..> LocalRepository
TaskService ..> LocalRepository
GoogleAdapter ..> LocalRepository
Profile "1" -- "0..*" Task
Task "1" -- "0..*" Reminder
Profile "1" -- "0..*" Preference
Profile "1" -- "0..*" ActionDraft
ActionDraft "1" -- "0..*" ActionReceipt
Profile "1" -- "0..*" Connection
LocalRepository ..> Profile
LocalRepository ..> ActionDraft
@enduml
```

## 06_pipeline.puml

```plantuml
@startuml
skinparam shadowing false
start
:P1 Acquire & license\nversion datasets;
:P2 Clean / annotate\nintent, slots, transcripts;
:P3 Grouped split\nspeaker / template disjoint;
:P4 Train / tune on\ntrain + validation only;
:P5 Export / quantize\nfreeze model + thresholds;
:P6 Held-out evaluation\nWER, CER, F1, task success;
:P7 Device evaluation\nlatency, RAM, failure cases;
:P8 Analysis & selection\nper language, ablation;
stop
@enduml
```

## 09_gantt.puml

```plantuml
@startgantt
project starts 2026-12-14
printscale weekly
' Dates are schematic; replace with approved academic calendar.
[A Design review / PoC (All)] as [A] starts 2026-12-14
[A] lasts 7 days
[B Refine report (All)] as [B] starts 2026-12-14
[B] lasts 14 days
[C SP1 defense prep (All)] as [C] starts 2026-12-28
[C] lasts 14 days
[B] -> [C]
[D Android / DB base (A)] as [D] starts 2027-01-11
[D] lasts 14 days
[C] -> [D]
[E Data / NLU baseline (H)] as [E] starts 2027-01-11
[E] lasts 21 days
[C] -> [E]
[F Speech / OCR baseline (M)] as [F] starts 2027-01-11
[F] lasts 21 days
[C] -> [F]
[G Integrate local runtime (A/H)] as [G] starts 2027-01-25
[G] lasts 14 days
[D] -> [G]
[H Router + planner (H/M)] as [H] starts 2027-02-01
[H] lasts 14 days
[E] -> [H]
[I Tasks / reminders (A)] as [I] starts 2027-02-08
[I] lasts 14 days
[G] -> [I]
[J Calendar / Gmail adapters (A)] as [J] starts 2027-02-22
[J] lasts 14 days
[I] -> [J]
[K Speech / OCR integration (M)] as [K] starts 2027-02-15
[K] lasts 21 days
[F] -> [K]
[L MVP integration (All)] as [L] starts 2027-03-08
[L] lasts 7 days
[J] -> [L]
[M Midterm + eval (All)] as [M] starts 2027-03-15
[M] lasts 14 days
[L] -> [M]
[N Release fixes (All)] as [N] starts 2027-03-29
[N] lasts 7 days
[M] -> [N]
[O Report / guide (All)] as [O] starts 2027-04-05
[O] lasts 14 days
[N] -> [O]
[P Poster / video (All)] as [P] starts 2027-04-05
[P] lasts 14 days
[N] -> [P]
[Q Final defense prep (All)] as [Q] starts 2027-04-19
[Q] lasts 14 days
[O] -> [Q]
[SP1-6] happens 2026-12-14
[SP1-7] happens 2026-12-21
[SP1-8] happens 2027-01-04
[SP2-1] happens 2027-02-01
[SP2-2] happens 2027-03-08
[SP2-3] happens 2027-03-15
[SP2-4] happens 2027-03-22
[SP2-5] happens 2027-03-29
[SP2-6/7] happens 2027-04-12
[SP2-8] happens 2027-05-03

@endgantt
```
