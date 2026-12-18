# FEKRY synthetic intent and routing benchmark

Accepted examples: 30,000. Human-reviewed examples: 0. Review queue: 648.

The test split is a synthetic development benchmark.

## Validation

- exact_duplicates: 0
- normalized_duplicates: 0
- semantic_group_split_conflicts: 0
- template_family_split_conflicts: 0
- conversation_history_split_conflicts: 0
- near_duplicate_candidates_across_splits: 0
- generated: 30153
- reused_seed_rows: 650
- duplicate_rejections: 153
- review_queue: 648
- accepted: 30000

## Category

- email: 2,500
- reminders: 2,500
- youtube: 1,500
- music: 1,500
- messages: 1,800
- calls: 1,800
- alarms: 2,000
- weather: 1,200
- calendar: 2,500
- tasks: 2,200
- study: 1,800
- memory: 1,200
- conversation: 1,000
- device: 1,500
- multi_step: 2,000
- context: 1,000
- ambiguous: 800
- unsupported: 1,200

## Language

- egyptian_arabic: 12,000
- arabic_english_mixed: 9,000
- arabizi: 6,000
- english: 3,000

## Complexity

- simple: 18,000
- moderate: 7,500
- complex: 4,500

## Intent

- draft_email: 2,458
- request_send_email: 42
- set_reminder: 3,300
- youtube.search: 1,500
- music.play_song: 1,500
- message.compose: 1,800
- call.make: 1,800
- alarm.create: 2,000
- weather.forecast: 1,200
- create_event: 2,444
- check_availability: 56
- create_task: 2,088
- list_tasks: 56
- complete_task: 56
- generate_study_plan: 1,800
- save_preference: 1,096
- get_preferences: 56
- disable_memory: 48
- conversation.general_question: 1,000
- device.adjust_volume: 1,500
- system.multi_intent: 2,000
- update_reminder: 1,000
- system.out_of_scope: 1,200

## Route

- small_llm: 4,329
- clarification_handler: 6,208
- hybrid_pipeline: 1,526
- lightweight_ml: 4,437
- unsupported_handler: 12,500
- context_resolver: 1,000

## Split

- train: 21,000
- validation: 4,500
- test: 4,500

## Support status

- planned: 12,700
- unsupported: 12,500
- experimental: 4,800

## Source

- synthetic_fekry_seed: 650
- synthetic_controlled: 29,350

## Requires llm

- True: 5,855
- False: 24,145

## Requires clarification

- False: 23,792
- True: 6,208

## Requires context

- False: 29,000
- True: 1,000

## Human reviewed

- False: 30,000

## Entity types

- email_subject: 98
- activity: 17,066
- date_expression: 28,662
- time_expression: 3,745
- recipient_email: 42
- email_body: 42
- task_title: 112
- media: 3,000
- person: 1,800
- city: 1,200
- availability_period: 112
- event_title: 56
- reference: 56
- subject: 2,800
- preference: 1,040
- preference_key: 112
- preference_value: 56
- app: 1,500
