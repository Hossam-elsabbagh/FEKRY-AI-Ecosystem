# FEKRY Milestone 6 — SRS-aligned PlantUML sources

Aligned with final SRS (07-Dec-2026). Eleven diagram sources. Render with PlantUML locally; syntax/render verification remains pending in this environment.

## 01_architecture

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
component "C-10 Media adapters" as media
 }
}
component "Android OS / Spotify / YouTube" as os
cloud "Google Calendar / Gmail / OAuth" as api
cloud "YouTube Data API" as yt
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
gate --> media : validated media request
media --> yt : HTTPS search
media --> os : official app / URL handoff
media --> store : query / status
@enduml
```

## 02_erd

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

## 03_use_cases

```plantuml
@startuml
skinparam shadowing false
left to right direction
actor "User" as u
actor "Voice-first user" as v
actor "Android notification scheduler" as n
actor "Google Calendar API" as c
actor "Gmail API" as m
actor "Android storage" as s
actor "Android microphone/audio service" as a
actor "Android photos" as p
actor "Android OS" as o
actor "Spotify app or web player" as sp
actor "YouTube Data API" as y
actor "YouTube app or browser" as yp
rectangle FEKRY {
usecase "UC-01 Manage tasks and reminders" as U1
usecase "UC-02 Plan daily activities and manage calendar" as U2
usecase "UC-03 Draft and send email" as U3
usecase "UC-04 Resolve contextual and compound requests" as U4
usecase "UC-05 Control memory and connected accounts" as U5
usecase "UC-06 Use voice or multilingual text" as U6
usecase "UC-07 Extract selected image text" as U7
usecase "UC-08 Operate without a FEKRY server" as U8
usecase "UC-09 Search and play music on Spotify" as U9
usecase "UC-10 Search and play videos on YouTube" as U10
usecase "Clarify missing details" as U11
usecase "Review and confirm external write" as U12
usecase "Check permission / scope" as U13
}
u -- U1
u -- U2
u -- U3
u -- U4
u -- U5
u -- U7
u -- U8
u -- U9
u -- U10
v -- U6
u -- U6
U1 -- n
U2 -- c
U3 -- m
U4 -- c
U4 -- m
U5 -- s
U6 -- a
U7 -- p
U8 -- o
U8 -- c
U8 -- m
U9 -- o
U9 -- sp
U10 -- o
U10 -- y
U10 -- yp
U3 ..> U12 : <<include>>
U2 ..> U13 : <<include>>
U3 ..> U13 : <<include>>
U11 ..> U1 : <<extend>>
U11 ..> U4 : <<extend>>
U11 ..> U10 : <<extend>>
U12 ..> U2 : <<extend>>
U12 ..> U4 : <<extend>>
@enduml
```

## 04a_task

```plantuml
@startuml
skinparam shadowing false
actor "User" as p0
participant "C-01 UI" as p1
participant "C-02/03 Input
& router" as p2
participant "C-05/06 Plan
& gateway" as p3
participant "C-07 Task" as p4
participant "C-09 DB / OS" as p5
p0 -> p1: Voice or text task
p1 -> p2: Capture / normalize / route
p2 -> p3: Intent and slots
p3 -> p1: Ask if date/time unclear
p1 -> p3: Corrected details
p3 -> p1: Preview task / reminder time
p0 -> p1: Confirm scheduling
p1 -> p3: Confirmed details
p3 -> p4: Validated task + reminder
p4 -> p5: Save task; schedule notification
p5 -> p4: Stored / permission status
p4 -> p1: Task ID and reminder status
p1 -> p0: Show result; no false success
@enduml
```

## 04b_calendar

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

## 04c_email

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

## 04d_spotify

```plantuml
@startuml
skinparam shadowing false
actor "User" as p0
participant "C-01 UI" as p1
participant "C-06 Gateway" as p2
participant "C-10 Media" as p3
participant "Android OS" as p4
participant "Spotify" as p5
p0 -> p1: Tap Spotify shortcut
p1 -> p2: Request native handoff
p2 -> p3: Validate official destination
p3 -> p4: Open Spotify app / web player
p4 -> p3: Handoff result / failure
p3 -> p1: Report handoff only
p1 -> p0: Show status / fallback
p0 -> p5: Search and select music
p0 -> p5: Start playback in Spotify
@enduml
```

## 04e_youtube

```plantuml
@startuml
skinparam shadowing false
actor "User" as p0
participant "C-01 UI" as p1
participant "C-03 Router" as p2
participant "C-06 Gateway" as p3
participant "C-10 Media" as p4
participant "YouTube / API" as p5
p0 -> p1: Submit video query
p1 -> p2: Reviewed text
p2 -> p4: Extract query or clarify
p4 -> p5: Search official API if online
p5 -> p4: Video IDs / titles / channels
p4 -> p1: Attributed results or fallback
p0 -> p1: Select video
p1 -> p3: Selected video ID
p3 -> p4: Validate ID / official URL
p4 -> p5: Open watch page via Android
p5 -> p4: Handoff status (not playback)
p4 -> p1: Report result or fallback
@enduml
```

## 05_class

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
class MediaAdapter {
  + openSpotify()
  + searchVideos(query)
  + openVideo(id)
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
ActionGateway ..> MediaAdapter
MediaAdapter ..> LocalRepository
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
```plantuml
@startuml
skinparam dpi 192
hide empty members
hide circle
hide stereotype
skinparam shadowing false
skinparam backgroundColor white
skinparam defaultFontName SansSerif
skinparam defaultFontColor #193149
skinparam classAttributeIconSize 0
skinparam roundCorner 10
skinparam nodesep 62
skinparam ranksep 46
skinparam padding 2
skinparam ArrowColor #506780
skinparam ArrowThickness 1.3
skinparam class {
  FontStyle bold
  FontSize 15
  AttributeFontSize 13
  BackgroundColor white
  BorderColor #5085B9
  HeaderBackgroundColor #DFEFFF
  BorderColor<<Planning>> #7665AE
  HeaderBackgroundColor<<Planning>> #EDE8FC
  BorderColor<<Service>> #168377
  HeaderBackgroundColor<<Service>> #D8F5EE
  BorderColor<<Storage>> #B5802E
  HeaderBackgroundColor<<Storage>> #FFF0CC
  BorderColor<<Entity>> #758CA6
  HeaderBackgroundColor<<Entity>> #E6EDF6
}
title <size:21>Personal Assistant</size>\n<size:13><color:#506780>Class diagram</color></size>\n

' Interface and input
class AssistantUI {
  - state: UiState
  + submit(input)
  + approve(version)
}
class InputProcessor {
  + transcribe(audio)
  + extractText(image)
}

' Routing and planning
class DecisionRouter <<Planning>> {
  - threshold: float
  + route(text, context)
}
class ModelRuntime <<Planning>> {
  + infer(text)
  + generatePlan(context)
}
class Planner <<Planning>> {
  - context: SessionState
  + plan(result)
  + revise(text)
}

' Actions and integrations
class ActionGateway <<Service>> {
  + preview(plan)
  + execute(approval)
}
class TaskService <<Service>> {
  + save(task)
  + schedule(reminder)
}
class GoogleAdapter <<Service>> {
  + freeBusy(range)
  + execute(draft)
}
class MediaAdapter <<Service>> {
  + openSpotify()
  + searchVideos(query)
  + openVideo(id)
}

' Persistence
class LocalRepository <<Storage>> {
  + save(entity)
  + load(id)
  + delete(id)
}

' Domain entities
class Profile <<Entity>> {
  - id: UUID PK
  - memory_enabled: bool
}
class Task <<Entity>> {
  - id: UUID PK
  - profile_id: UUID FK
  - title: text
  - due_at: instant?
  - status: enum
}
class Reminder <<Entity>> {
  - id: UUID PK
  - task_id: UUID FK
  - fire_at: instant
  - status: enum
}
class Preference <<Entity>> {
  - id: UUID PK
  - profile_id: UUID FK
  - key: text
  - value: text
}
class ActionDraft <<Entity>> {
  - id: UUID PK
  - profile_id: UUID FK
  - kind: enum
  - payload: JSON
  - version: int
  - status: enum
}
class ActionReceipt <<Entity>> {
  - id: UUID PK
  - draft_id: UUID FK
  - step_key: text
  - status: enum
  - provider_id: text?
}
class Connection <<Entity>> {
  - id: UUID PK
  - profile_id: UUID FK
  - provider: text
  - scopes: text
  - credential_ref: text
}

' Application dependencies
AssistantUI .right.> InputProcessor
InputProcessor .right.> DecisionRouter
DecisionRouter .right.> ModelRuntime
DecisionRouter ..> Planner
ModelRuntime ..> Planner
Planner ..> ActionGateway
ActionGateway ..> TaskService
ActionGateway ..> GoogleAdapter
ActionGateway ..> MediaAdapter

' Persistence dependencies
Planner ..> LocalRepository
ActionGateway ..> LocalRepository
TaskService ..> LocalRepository
GoogleAdapter ..> LocalRepository
MediaAdapter ..> LocalRepository
LocalRepository ..> Profile
LocalRepository ..> ActionDraft

' One-to-many associations
Profile "<back:white>1</back>" -- "<back:white>0..*</back>" Task
Task "<back:white>1</back>" -- "<back:white>0..*</back>" Reminder
Profile "<back:white>1</back>" -- "<back:white>0..*</back>" Preference
Profile "<back:white>1</back>" -- "<back:white>0..*</back>" Connection
Profile "<back:white>1</back>" -right- "<back:white>0..*</back>" ActionDraft
ActionDraft "<back:white>1</back>" -- "<back:white>0..*</back>" ActionReceipt
@enduml
```

## 06_pipeline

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

## 09_gantt

```plantuml
@startuml
skinparam shadowing false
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
[R Media handoffs (A/H)] as [R] starts 2027-03-08
[R] lasts 14 days
[J] -> [R]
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

@enduml
```

